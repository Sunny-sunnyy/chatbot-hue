"""Tầng lọc ảnh ONNX thuần (`HueVision-OOD`) dùng `onnxruntime` + `PIL` + `numpy` (0 `torch`/`transformers`).

Tự đọc `preprocess.resize` (`224`/`336`) và `preprocess.norm` (`imagenet`/`siglip`) từ `calibration.json`
để chạy được cả `DINOv3-S`, `DINOv3-B` lẫn `SigLIP2`. Tương thích ngược cả `ood.combined_z_stats` (Pha 1)
lẫn `oof_fusion` tuyến tính / LogReg (Pha 2). 38 lớp `trong_55=False` làm lớp hấp thụ (`direct_reject`).
"""

from __future__ import annotations

import gc
import io
import json
import math
import os
import re
import threading
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import numpy as np
from core.schema import ComponentNotReadyError
from core.settings_loader import VISION_ONNX_DIR_ENV
from embedding.full_corpus import read_omp_threads, validate_onnx_filename
from PIL import Image, ImageOps

DEFAULT_VISION_ONNX_DIR = Path("/app/models/vision-ood")
DEFAULT_VISION_ONNX_FILE = "model_fp32.onnx"
DEFAULT_VISION_CALIBRATION_FILE = "calibration.json"
DEFAULT_VISION_GALLERY_FILE = "gallery.npz"
DEFAULT_VISION_SUBCENTERS_FILE = "subcenters.npy"
DEFAULT_VISION_VIM_FILE = "vim_params.npz"
DEFAULT_VISION_ALPHA_KEY = "alpha_0.05"
DEFAULT_VISION_TIMEOUT_S = 2.0

VISION_ONNX_FILE_ENV = "HUE_VISION_ONNX_FILE"

# Khớp `huan_luyen_v2.py:TB_CHUAN`.
VISION_NORMS: dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]] = {
    "imagenet": ((0.485, 0.456, 0.406), (0.229, 0.224, 0.225)),
    "siglip": ((0.5, 0.5, 0.5), (0.5, 0.5, 0.5)),
}

_KNN_POS_RE = re.compile(r"^knn_pos_k(\d+)$")
_KNN_MARGIN_RE = re.compile(r"^knn_margin_k(\d+)$")

CascadeDecision = Literal["direct_accept", "direct_reject", "escalate_vlm"]


@dataclass(frozen=True)
class VisionCascadeResult:
    """Kết quả nội bộ của tầng ONNX Vision (KHÔNG trả điểm nội bộ ra response người dùng)."""

    decision: CascadeDecision
    top_id: str | None
    top_name: str | None
    trong_55: bool | None
    set_size: int
    score_name: str
    ood_score: float
    latency_ms: float


@dataclass(frozen=True)
class _VimParams:
    mu: np.ndarray
    ns: np.ndarray
    alpha: float


@dataclass(frozen=True)
class _LinearFusion:
    name: str
    features: tuple[str, ...]
    weights: tuple[float, ...]
    means: tuple[float, ...]
    stds: tuple[float, ...]
    intercept: float
    output: Literal["logit", "prob"]


def parse_preprocess_config(calib: Mapping[str, Any]) -> tuple[tuple[int, int], str]:
    """Đọc `(height, width)` và `norm` (`imagenet` | `siglip`) từ `calibration.json` (fail-closed)."""
    meta = calib.get("meta") if isinstance(calib.get("meta"), Mapping) else {}
    prep = calib.get("preprocess") or (meta.get("preprocess") if isinstance(meta, Mapping) else None) or {}
    if not isinstance(prep, Mapping):
        raise ValueError("calibration.json preprocess must be a mapping")
    raw_resize = prep.get("resize", [224, 224])
    if isinstance(raw_resize, int) and not isinstance(raw_resize, bool):
        h = w = raw_resize
    elif isinstance(raw_resize, (list, tuple)) and len(raw_resize) == 2:
        h, w = raw_resize
    else:
        raise ValueError(f"Invalid preprocess.resize in calibration.json: {raw_resize!r}")
    if any(isinstance(v, bool) or not isinstance(v, int) or v < 16 for v in (h, w)):
        raise ValueError(f"preprocess.resize dimensions must be integers >= 16, got {(h, w)!r}")
    norm = str(prep.get("norm", "imagenet")).strip().lower()
    if norm not in VISION_NORMS:
        raise ValueError(f"Unsupported preprocess.norm {norm!r}; expected one of {tuple(VISION_NORMS)}")
    return (h, w), norm


def preprocess_image_bytes(image_bytes: bytes, resize: tuple[int, int], norm: str) -> np.ndarray:
    """Giải mã ảnh → RGB → resize `PIL.Image.Resampling.BILINEAR` → chuẩn hoá `(1, 3, H, W)` `float32`."""
    if norm not in VISION_NORMS:
        raise ValueError(f"Unsupported preprocess.norm: {norm!r}")
    height, width = resize
    mean_t, std_t = VISION_NORMS[norm]
    mean = np.asarray(mean_t, dtype=np.float32)
    std = np.asarray(std_t, dtype=np.float32)
    with Image.open(io.BytesIO(image_bytes)) as im:
        rgb = ImageOps.exif_transpose(im).convert("RGB").resize((width, height), Image.Resampling.BILINEAR)
    arr = np.asarray(rgb, dtype=np.float32) / 255.0
    arr = (arr - mean) / std
    return np.ascontiguousarray(np.transpose(arr, (2, 0, 1))[None, ...], dtype=np.float32)


def _softmax(logits: np.ndarray) -> np.ndarray:
    x = logits.astype(np.float64, copy=False)
    x = x - np.max(x)
    exp_x = np.exp(x)
    return exp_x / np.sum(exp_x)


def compute_neg_energy(logits: np.ndarray, temperature: float = 1.0) -> float:
    """`-E(x) = T * logsumexp(logits / T)` (cao hơn = giống ID hơn; khớp `huan_luyen_v2.diem_neg_energy`)."""
    temp = float(temperature)
    if not math.isfinite(temp) or temp <= 0:
        raise ValueError(f"energy temperature must be positive, got {temperature!r}")
    scaled = logits.astype(np.float64, copy=False) / temp
    max_v = float(np.max(scaled))
    return float(temp * (max_v + math.log(float(np.sum(np.exp(scaled - max_v))))))


def compute_knn_pos_from_sims(sim_pos: np.ndarray, k: int = 5) -> float:
    """Cosine tới láng giềng dương thứ `k` (khớp `export_onnx_calibrate.tinh_knn_scores`)."""
    if sim_pos.size == 0:
        return 0.0
    k_eff = max(1, min(int(k), int(sim_pos.size)))
    return float(np.min(np.partition(sim_pos, -k_eff)[-k_eff:]))


def compute_knn_pos(emb: np.ndarray, pos_emb: np.ndarray, k: int = 5) -> float:
    """Cosine tới láng giềng dương thứ `k`."""
    if pos_emb.size == 0:
        return 0.0
    return compute_knn_pos_from_sims(emb @ pos_emb.T, k=k)


def compute_knn_margin_from_sims(
    sim_pos: np.ndarray, sim_ood: np.ndarray, k: int = 1, *, reduce: Literal["mean", "kth"] = "mean"
) -> float:
    """Hiệu cosine dương − âm top-`k` (`k=1`: `max_pos - max_ood`, khớp `export_onnx_calibrate.tinh_knn_scores`)."""
    if sim_pos.size == 0:
        return 0.0
    kp = max(1, min(int(k), int(sim_pos.size)))
    top_pos = np.partition(sim_pos, -kp)[-kp:]
    pos_val = float(np.min(top_pos) if reduce == "kth" else np.mean(top_pos))
    if sim_ood.size == 0:
        return pos_val
    ko = max(1, min(int(k), int(sim_ood.size)))
    top_ood = np.partition(sim_ood, -ko)[-ko:]
    ood_val = float(np.min(top_ood) if reduce == "kth" else np.mean(top_ood))
    return pos_val - ood_val


def compute_knn_margin(
    emb: np.ndarray, pos_emb: np.ndarray, ood_emb: np.ndarray, k: int = 1, *, reduce: Literal["mean", "kth"] = "mean"
) -> float:
    """Hiệu cosine dương − âm top-`k` (`k=1/3/10`)."""
    sim_pos = emb @ pos_emb.T if pos_emb.size > 0 else np.empty((0,), dtype=np.float32)
    sim_ood = emb @ ood_emb.T if ood_emb.size > 0 else np.empty((0,), dtype=np.float32)
    return compute_knn_margin_from_sims(sim_pos, sim_ood, k=k, reduce=reduce)


def compute_vim(emb: np.ndarray, logits: np.ndarray, mu: np.ndarray, ns: np.ndarray, alpha: float) -> float:
    """ViM score `energy(T=1) - alpha * ||(x - mu) @ ns||_2` (khớp `export_onnx_calibrate.khop_vim`)."""
    vlogit = float(np.linalg.norm((emb - mu) @ ns)) * float(alpha)
    return compute_neg_energy(logits, 1.0) - vlogit


def compute_fdbd(
    emb: np.ndarray,
    logits: np.ndarray,
    subcenters: np.ndarray,
    *,
    train_mean: np.ndarray | None = None,
    scale: float = 1.0,
) -> float:
    """Fast Decision Boundary Distance (Liu & Qin, ICML 2024): cao hơn = xa biên quyết định hơn (giống ID hơn).

    Với Sub-center ArcFace `(K, M, D)`, chọn tâm phụ hoạt động `argmax_m (emb · w_{c,m})` của từng lớp `c`.
    """
    num_classes = int(logits.shape[0])
    if num_classes < 2:
        raise ValueError(f"fDBD requires at least 2 classes, got {num_classes}")
    if subcenters.ndim == 3:
        best_m = np.argmax(np.einsum("d,kmd->km", emb, subcenters), axis=1)
        weights = subcenters[np.arange(num_classes), best_m]
    elif subcenters.ndim == 2:
        weights = subcenters
    else:
        raise ValueError(f"subcenters must be 2D or 3D, got shape {subcenters.shape}")
    y_hat = int(np.argmax(logits))
    diff_w = np.linalg.norm(weights[y_hat] - weights, axis=1) * max(float(scale), 1e-6)
    mask = np.arange(num_classes) != y_hat
    margins = (logits[y_hat] - logits[mask]) / np.maximum(diff_w[mask], 1e-6)
    denom = float(np.linalg.norm(emb - train_mean)) if train_mean is not None else 1.0
    return float(np.mean(margins) / max(denom, 1e-6))


def _is_non_text_seq(value: Any) -> bool:
    return isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray))


def _parse_oof_fusion(fusion: Mapping[str, Any]) -> _LinearFusion:
    name = str(fusion.get("name") or "oof_fusion")
    output_raw = str(fusion.get("output") or "logit").strip().lower()
    if output_raw not in ("logit", "prob"):
        raise ValueError(f"Unsupported oof_fusion.output: {output_raw!r}")
    intercept = float(fusion.get("intercept", 0.0))
    raw_weights = fusion.get("weights")
    if isinstance(raw_weights, Mapping):
        features = tuple(str(k) for k in raw_weights)
        weights = tuple(float(raw_weights[k]) for k in features)
        stats = fusion.get("stats") or fusion.get("scaler") or {}
        means = tuple(float(stats[k]["mean"]) if isinstance(stats.get(k), Mapping) else 0.0 for k in features)
        stds = tuple(
            float(stats[k].get("std", stats[k].get("scale", 1.0))) if isinstance(stats.get(k), Mapping) else 1.0
            for k in features
        )
    else:
        raw_feats = fusion.get("features")
        coef = fusion.get("coef") if "coef" in fusion else raw_weights
        if not (_is_non_text_seq(raw_feats) and _is_non_text_seq(coef)) or len(raw_feats) != len(coef):
            raise ValueError("oof_fusion requires matching 'features' and 'coef'/'weights' sequences")
        features = tuple(str(k) for k in raw_feats)
        weights = tuple(float(v) for v in coef)
        raw_m = fusion.get("mean")
        raw_s = fusion.get("std") if "std" in fusion else fusion.get("scale")
        if raw_m is not None and not _is_non_text_seq(raw_m):
            raise ValueError("oof_fusion.mean must be a numeric sequence")
        if raw_s is not None and not _is_non_text_seq(raw_s):
            raise ValueError("oof_fusion.std must be a numeric sequence")
        means = tuple(float(v) for v in raw_m) if raw_m is not None else (0.0,) * len(features)
        stds = tuple(float(v) for v in raw_s) if raw_s is not None else (1.0,) * len(features)
        if len(means) != len(features) or len(stds) != len(features):
            raise ValueError("oof_fusion mean/std length mismatch")
    if not features:
        raise ValueError("oof_fusion feature list must be non-empty")
    if any(not math.isfinite(v) for v in (*weights, *means, *stds, intercept)) or any(s <= 0 for s in stds):
        raise ValueError("oof_fusion contains non-finite weights/stats or non-positive std")
    return _LinearFusion(
        name=name,
        features=features,
        weights=weights,
        means=means,
        stds=stds,
        intercept=intercept,
        output=output_raw,  # type: ignore[arg-type]
    )


def _resolve_scorer_spec(
    calib: Mapping[str, Any],
) -> tuple[str, _LinearFusion | None, dict[str, tuple[float, float]] | None, tuple[str, ...]]:
    ood = calib.get("ood") if isinstance(calib.get("ood"), Mapping) else {}
    scrc = calib.get("scrc") if isinstance(calib.get("scrc"), Mapping) else {}
    fusion_raw = calib.get("oof_fusion") or (ood.get("oof_fusion") if isinstance(ood, Mapping) else None)
    if isinstance(fusion_raw, Mapping) and fusion_raw.get("enabled", True):
        fusion = _parse_oof_fusion(fusion_raw)
        return fusion.name, fusion, None, fusion.features
    primary = (ood.get("primary_score") if isinstance(ood, Mapping) else None) or scrc.get("score_name")
    if isinstance(primary, str) and primary and primary not in ("combined", "combined_z"):
        return primary, None, None, (primary,)
    z_raw = ood.get("combined_z_stats") if isinstance(ood, Mapping) else None
    if isinstance(z_raw, Mapping) and z_raw:
        z_stats: dict[str, tuple[float, float]] = {}
        for k, st in z_raw.items():
            if not isinstance(st, Mapping):
                raise ValueError(f"Invalid combined_z_stats entry for {k!r}")
            mu = float(st["mean"])
            sd = float(st["std"])
            if not (math.isfinite(mu) and math.isfinite(sd)) or sd <= 0:
                raise ValueError(f"Invalid combined_z_stats mean/std for {k!r}")
            z_stats[str(k)] = (mu, sd)
        return "combined_z", None, z_stats, tuple(z_stats)
    raise ValueError("calibration.json must define oof_fusion, primary_score, or ood.combined_z_stats")


_ScorerSpec = tuple[str, _LinearFusion | None, dict[str, tuple[float, float]] | None, tuple[str, ...]]


def _score_with_spec(features: Mapping[str, float], spec: _ScorerSpec) -> tuple[str, float]:
    name, fusion, z_stats, required = spec
    missing = [k for k in required if k not in features]
    if missing:
        raise ValueError(f"Missing required OOD features: {missing}")
    if fusion is not None:
        total = fusion.intercept
        for feat, w, mu, sd in zip(fusion.features, fusion.weights, fusion.means, fusion.stds):
            total += w * ((float(features[feat]) - mu) / max(sd, 1e-6))
        if fusion.output == "prob":
            clipped = max(-60.0, min(60.0, total))
            return name, float(1.0 / (1.0 + math.exp(-clipped)))
        return name, float(total)
    if z_stats is not None:
        total = sum((float(features[k]) - mu) / max(sd, 1e-6) for k, (mu, sd) in z_stats.items())
        return name, float(total / len(z_stats))
    return name, float(features[name])


def combine_ood_score(features: Mapping[str, float], calib: Mapping[str, Any]) -> tuple[str, float]:
    """Gộp các điểm OOD thành 1 điểm vô hướng theo `calibration.json` (Pha 2 `oof_fusion` hoặc Pha 1 `combined_z`)."""
    return _score_with_spec(features, _resolve_scorer_spec(calib))


def _default_knn_k(calib: Mapping[str, Any]) -> int:
    ood = calib.get("ood") if isinstance(calib.get("ood"), Mapping) else {}
    kp = ood.get("knn_pos") if isinstance(ood, Mapping) else {}
    if isinstance(kp, Mapping):
        m = _KNN_POS_RE.match(str(kp.get("name", "")))
        if m:
            return max(1, int(m.group(1)))
    return 5


class VisionCascade:
    """Bộ phân loại & từ chối OOD cục bộ (ONNX FP32 + gallery `float32` + SCRC 3 nhánh)."""

    def __init__(
        self,
        model_dir: str | Path | None = None,
        *,
        model_file: str | None = None,
        alpha_key: str = DEFAULT_VISION_ALPHA_KEY,
        intra_op_num_threads: int | None = None,
        timeout_s: float = DEFAULT_VISION_TIMEOUT_S,
    ) -> None:
        if (
            isinstance(timeout_s, bool)
            or not isinstance(timeout_s, (int, float))
            or not math.isfinite(float(timeout_s))
            or timeout_s <= 0
        ):
            raise ValueError(f"timeout_s must be a finite positive number, got {timeout_s!r}")
        raw_dir = str(model_dir).strip() if model_dir is not None else os.getenv(VISION_ONNX_DIR_ENV, "").strip()
        self.model_dir = Path(raw_dir) if raw_dir else DEFAULT_VISION_ONNX_DIR
        self.model_file = validate_onnx_filename(
            model_file, env_var=VISION_ONNX_FILE_ENV, default=DEFAULT_VISION_ONNX_FILE
        )
        self.alpha_key = alpha_key
        self.intra_op_num_threads = read_omp_threads(intra_op_num_threads)
        self.timeout_s = float(timeout_s)

        self._lock = threading.RLock()
        self._session: Any | None = None
        self._input_name: str = "pixel_values"
        self._output_names: tuple[str, str] = ("embedding", "logits")
        self._calib: dict[str, Any] = {}
        self._resize: tuple[int, int] = (224, 224)
        self._norm: str = "imagenet"
        self._temperature: float = 1.0
        self._energy_temp: float = 1.0
        self._head_scale: float = 1.0
        self._knn_k: int = 5
        self._p_thresh: float = 0.0
        self._tau_accept: float = 0.0
        self._tau_reject: float = 0.0
        self._required_features: tuple[str, ...] = ()
        self._scorer_spec: _ScorerSpec | None = None
        self._knn_margin_reduce: Literal["mean", "kth"] = "mean"
        self._ids: tuple[str, ...] = ()
        self._trong_55: np.ndarray = np.empty((0,), dtype=bool)
        self._pos_emb: np.ndarray = np.empty((0, 0), dtype=np.float32)
        self._ood_emb: np.ndarray = np.empty((0, 0), dtype=np.float32)
        self._pos_y: np.ndarray = np.empty((0,), dtype=np.int32)
        self._train_mean: np.ndarray | None = None
        self._subcenters: np.ndarray | None = None
        self._vim: _VimParams | None = None

    def _load_gallery(self, calib: Mapping[str, Any], required: tuple[str, ...]) -> None:
        gal_cfg = calib.get("gallery") if isinstance(calib.get("gallery"), Mapping) else {}
        gal_name = validate_onnx_filename(
            str(gal_cfg.get("path") or DEFAULT_VISION_GALLERY_FILE),
            env_var="calibration.gallery.path",
            default=DEFAULT_VISION_GALLERY_FILE,
        )
        gal_path = self.model_dir / gal_name
        if not gal_path.is_file():
            raise FileNotFoundError(f"Vision gallery file not found: {gal_path}")
        with np.load(gal_path, allow_pickle=False) as g:
            for key in ("pos_emb", "ood_emb", "pos_y", "ids", "trong_55"):
                if key not in g.files:
                    raise ValueError(f"gallery.npz missing required key {key!r}")
            # Cast fp16 -> fp32 đúng 1 lần khi nạp.
            pos_emb = np.ascontiguousarray(g["pos_emb"], dtype=np.float32)
            ood_emb = np.ascontiguousarray(g["ood_emb"], dtype=np.float32)
            pos_y = np.asarray(g["pos_y"], dtype=np.int32)
            ids = tuple(str(x) for x in g["ids"].tolist())
            trong_55 = np.asarray(g["trong_55"], dtype=bool)
            subcenters = np.ascontiguousarray(g["subcenters"], dtype=np.float32) if "subcenters" in g.files else None
        if len(ids) == 0 or len(ids) != len(trong_55):
            raise ValueError(f"gallery.npz ids/trong_55 length mismatch: {len(ids)} vs {len(trong_55)}")
        if subcenters is None:
            sub_path = self.model_dir / DEFAULT_VISION_SUBCENTERS_FILE
            if sub_path.is_file():
                subcenters = np.ascontiguousarray(np.load(sub_path, allow_pickle=False), dtype=np.float32)
        if "fdbd" in required and subcenters is None:
            raise ValueError("OOD scorer requires 'fdbd' but subcenters (gallery.npz / subcenters.npy) is missing")

        vim_params: _VimParams | None = None
        vim_cfg = calib.get("vim") if isinstance(calib.get("vim"), Mapping) else {}
        vim_name = validate_onnx_filename(
            str(vim_cfg.get("params_file") or DEFAULT_VISION_VIM_FILE),
            env_var="calibration.vim.params_file",
            default=DEFAULT_VISION_VIM_FILE,
        )
        vim_path = self.model_dir / vim_name
        if vim_path.is_file():
            with np.load(vim_path, allow_pickle=False) as v:
                vim_params = _VimParams(
                    mu=np.ascontiguousarray(v["mu"], dtype=np.float32).reshape(-1),
                    ns=np.ascontiguousarray(v["ns"], dtype=np.float32),
                    alpha=float(np.asarray(v["alpha"], dtype=np.float32).reshape(-1)[0]),
                )
        elif "vim" in required:
            raise FileNotFoundError(f"OOD scorer requires 'vim' but {vim_path} is missing")

        self._pos_emb = pos_emb
        self._ood_emb = ood_emb
        self._pos_y = pos_y
        self._ids = ids
        self._trong_55 = trong_55
        self._train_mean = pos_emb.mean(axis=0).astype(np.float32) if pos_emb.shape[0] > 0 else None
        self._subcenters = subcenters
        self._vim = vim_params

    def load(self) -> VisionCascade:
        """Nạp `calibration.json`, `gallery.npz` (fp32), `vim_params.npz` (tùy chọn) và `model_fp32.onnx`."""
        with self._lock:
            if self._session is not None:
                return self
            calib_path = self.model_dir / DEFAULT_VISION_CALIBRATION_FILE
            model_path = self.model_dir / self.model_file
            if not calib_path.is_file():
                raise FileNotFoundError(f"Vision calibration file not found: {calib_path}")
            if not model_path.is_file():
                raise FileNotFoundError(f"Vision ONNX model file not found: {model_path}")

            calib = json.loads(calib_path.read_text(encoding="utf-8"))
            if not isinstance(calib, dict):
                raise ValueError("calibration.json root must be an object")
            resize, norm = parse_preprocess_config(calib)
            temp = float((calib.get("temperature_scaling") or {}).get("temperature", 1.0))
            if not math.isfinite(temp) or temp <= 0:
                raise ValueError(f"Invalid temperature_scaling.temperature: {temp!r}")
            scrc = calib.get("scrc")
            if not isinstance(scrc, Mapping) or self.alpha_key not in scrc:
                raise ValueError(f"calibration.json missing scrc[{self.alpha_key!r}]")
            alpha_cfg = scrc[self.alpha_key]
            p_thresh = float(alpha_cfg["p_thresh_lac"])
            tau_accept = float(alpha_cfg["tau_accept_scrc"])
            tau_reject = float(alpha_cfg.get("tau_reject", scrc["tau_reject_fnr03"]))
            if any(not math.isfinite(v) for v in (p_thresh, tau_accept, tau_reject)):
                raise ValueError("calibration.json SCRC thresholds must be finite")
            scorer_spec = _resolve_scorer_spec(calib)
            required = scorer_spec[3]
            fusion_cfg = calib.get("oof_fusion") or (calib.get("ood") or {}).get("oof_fusion") or {}
            reduce_raw = str(fusion_cfg.get("knn_margin_reduce", "mean")).lower()
            knn_reduce: Literal["mean", "kth"] = "kth" if reduce_raw == "kth" else "mean"

            import onnxruntime as ort

            opts = ort.SessionOptions()
            opts.intra_op_num_threads = self.intra_op_num_threads
            opts.inter_op_num_threads = 1
            opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            opts.enable_cpu_mem_arena = True
            session = ort.InferenceSession(str(model_path), sess_options=opts, providers=["CPUExecutionProvider"])
            inputs = session.get_inputs()
            if not inputs:
                raise ValueError(f"Vision ONNX model {model_path} defines no inputs")
            input_name = next((i.name for i in inputs if i.name == "pixel_values"), inputs[0].name)
            outputs = session.get_outputs()
            if len(outputs) < 2:
                raise ValueError(f"Vision ONNX model {model_path} must define at least 2 outputs (embedding, logits)")
            out_names_list = [o.name for o in outputs]
            emb_name = "embedding" if "embedding" in out_names_list else out_names_list[0]
            logit_name = "logits" if "logits" in out_names_list else out_names_list[1]

            self._load_gallery(calib, required)
            meta = calib.get("meta") if isinstance(calib.get("meta"), Mapping) else {}
            self._calib = calib
            self._resize = resize
            self._norm = norm
            self._temperature = temp
            self._energy_temp = float(meta.get("energy_temp", 1.0)) if isinstance(meta, Mapping) else 1.0
            self._head_scale = float(meta.get("scale", 1.0)) if isinstance(meta, Mapping) else 1.0
            self._knn_k = _default_knn_k(calib)
            self._p_thresh = p_thresh
            self._tau_accept = tau_accept
            self._tau_reject = tau_reject
            self._required_features = required
            self._scorer_spec = scorer_spec
            self._knn_margin_reduce = knn_reduce
            self._session = session
            self._input_name = input_name
            self._output_names = (emb_name, logit_name)
            return self

    def _validate_output_dims(self, emb_arr: np.ndarray, lg_arr: np.ndarray) -> None:
        if emb_arr.ndim != 2 or emb_arr.shape[0] < 1:
            raise ValueError(f"Vision embedding must be 2D (B, D), got {emb_arr.shape}")
        if lg_arr.ndim != 2 or lg_arr.shape[1] != len(self._ids):
            raise ValueError(f"Vision logits shape {lg_arr.shape} does not match {len(self._ids)} gallery ids")
        emb_dim = int(emb_arr.shape[1])
        if self._pos_emb.size > 0 and self._pos_emb.shape[-1] != emb_dim:
            raise ValueError(f"Vision emb_dim {emb_dim} != pos_emb dim {self._pos_emb.shape[-1]}")
        if self._ood_emb.size > 0 and self._ood_emb.shape[-1] != emb_dim:
            raise ValueError(f"Vision emb_dim {emb_dim} != ood_emb dim {self._ood_emb.shape[-1]}")
        if self._subcenters is not None and (
            self._subcenters.shape[0] != len(self._ids) or self._subcenters.shape[-1] != emb_dim
        ):
            raise ValueError(
                f"Vision subcenters shape {self._subcenters.shape} incompatible with ({len(self._ids)}, {emb_dim})"
            )
        if self._vim is not None and (self._vim.mu.shape[0] != emb_dim or self._vim.ns.shape[0] != emb_dim):
            raise ValueError(f"Vision vim_params dim incompatible with emb_dim {emb_dim}")

    def warm_up(self) -> None:
        """Nạp, chạy thử 1 tensor 0 `(1, 3, H, W)`, kiểm khớp chiều & tính thử OOD; lỗi ⇒ `ComponentNotReadyError`."""
        try:
            self.load()
            assert self._session is not None and self._scorer_spec is not None
            h, w = self._resize
            dummy = np.zeros((1, 3, h, w), dtype=np.float32)
            emb, logits = self._session.run(list(self._output_names), {self._input_name: dummy})
            emb_arr = np.asarray(emb, dtype=np.float32)
            lg_arr = np.asarray(logits, dtype=np.float32)
            if not (np.isfinite(emb_arr).all() and np.isfinite(lg_arr).all()):
                raise ValueError("Vision ONNX warm-up produced non-finite outputs")
            self._validate_output_dims(emb_arr, lg_arr)
            feats = self._compute_required_features(emb_arr[0], lg_arr[0])
            _, score = _score_with_spec(feats, self._scorer_spec)
            if not math.isfinite(score):
                raise ValueError("Vision ONNX warm-up produced non-finite OOD score")
        except ComponentNotReadyError:
            raise
        except Exception as exc:
            raise ComponentNotReadyError("VisionCascade warm-up failed") from exc

    def _compute_required_features(self, emb: np.ndarray, logits: np.ndarray) -> dict[str, float]:
        features: dict[str, float] = {}
        sim_pos: np.ndarray | None = None
        sim_ood: np.ndarray | None = None

        def _sims() -> tuple[np.ndarray, np.ndarray]:
            nonlocal sim_pos, sim_ood
            if sim_pos is None:
                sim_pos = emb @ self._pos_emb.T if self._pos_emb.size > 0 else np.empty((0,), dtype=np.float32)
                sim_ood = emb @ self._ood_emb.T if self._ood_emb.size > 0 else np.empty((0,), dtype=np.float32)
            assert sim_ood is not None
            return sim_pos, sim_ood

        for name in self._required_features:
            if name in ("energy", "neg_energy"):
                features[name] = compute_neg_energy(logits, self._energy_temp)
            elif name == "knn_pos":
                sp_arr, _ = _sims()
                features[name] = compute_knn_pos_from_sims(sp_arr, k=self._knn_k)
            elif (m_kp := _KNN_POS_RE.match(name)) is not None:
                sp_arr, _ = _sims()
                features[name] = compute_knn_pos_from_sims(sp_arr, k=int(m_kp.group(1)))
            elif name == "knn_margin":
                sp_arr, so_arr = _sims()
                features[name] = compute_knn_margin_from_sims(sp_arr, so_arr, k=1, reduce=self._knn_margin_reduce)
            elif (m_km := _KNN_MARGIN_RE.match(name)) is not None:
                sp_arr, so_arr = _sims()
                features[name] = compute_knn_margin_from_sims(
                    sp_arr, so_arr, k=int(m_km.group(1)), reduce=self._knn_margin_reduce
                )
            elif name == "vim":
                if self._vim is None:
                    raise ValueError("vim feature requested without vim_params.npz")
                features[name] = compute_vim(emb, logits, self._vim.mu, self._vim.ns, self._vim.alpha)
            elif name == "fdbd":
                if self._subcenters is None:
                    raise ValueError("fdbd feature requested without subcenters")
                features[name] = compute_fdbd(
                    emb, logits, self._subcenters, train_mean=self._train_mean, scale=self._head_scale
                )
            elif name == "msp":
                features[name] = float(np.max(_softmax(logits)))
            else:
                raise ValueError(f"Unsupported OOD feature in calibration.json: {name!r}")
        return features

    def predict(
        self,
        image_bytes: bytes,
        *,
        name_by_id: Mapping[str, str] | None = None,
    ) -> VisionCascadeResult:
        """Chạy SCRC 3 nhánh trên 1 ảnh JPEG/PNG/WEBP; không bao giờ `direct_accept` lớp `trong_55=False`."""
        t0 = time.perf_counter()
        with self._lock:
            if self._session is None:
                self.load()
            assert self._session is not None
            pv = preprocess_image_bytes(image_bytes, self._resize, self._norm)
            emb_raw, logits_raw = self._session.run(list(self._output_names), {self._input_name: pv})
            emb = np.asarray(emb_raw, dtype=np.float32)[0]
            logits = np.asarray(logits_raw, dtype=np.float32)[0]
            if not (np.isfinite(emb).all() and np.isfinite(logits).all()):
                raise ValueError("Vision ONNX inference produced non-finite outputs")
            if logits.shape[0] != len(self._ids):
                raise ValueError(f"Vision logits length {logits.shape[0]} != gallery ids {len(self._ids)}")

            probs_t = _softmax(logits / self._temperature)
            set_size = int(np.sum(probs_t >= self._p_thresh))
            top_idx = int(np.argmax(logits))
            top_id = self._ids[top_idx]
            is_in_55 = bool(self._trong_55[top_idx])

            features = self._compute_required_features(emb, logits)
            assert self._scorer_spec is not None
            score_name, ood_score = _score_with_spec(features, self._scorer_spec)
            if not math.isfinite(ood_score):
                raise ValueError("Computed non-finite OOD score")

            if set_size == 1 and ood_score >= self._tau_accept:
                if not is_in_55:
                    # 38 lớp Huế ngoài danh sách 55 đóng vai trò lớp hấp thụ ⇒ từ chối thẳng, không gọi VLM.
                    decision: CascadeDecision = "direct_reject"
                    top_name = None
                elif name_by_id is not None and top_id not in name_by_id:
                    decision = "escalate_vlm"
                    top_name = None
                else:
                    decision = "direct_accept"
                    top_name = name_by_id[top_id] if name_by_id is not None else top_id
            elif ood_score <= self._tau_reject or set_size == 0:
                decision = "direct_reject"
                top_name = None
            else:
                decision = "escalate_vlm"
                top_name = None

        return VisionCascadeResult(
            decision=decision,
            top_id=top_id,
            top_name=top_name,
            trong_55=is_in_55,
            set_size=set_size,
            score_name=score_name,
            ood_score=float(ood_score),
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )

    def close(self) -> None:
        """Giải phóng session ONNX và ma trận gallery khỏi RAM."""
        with self._lock:
            self._session = None
            self._scorer_spec = None
            self._pos_emb = np.empty((0, 0), dtype=np.float32)
            self._ood_emb = np.empty((0, 0), dtype=np.float32)
            self._subcenters = None
            self._vim = None
            gc.collect()
