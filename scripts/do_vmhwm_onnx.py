#!/usr/bin/env python3
"""Đo `VmRSS`, `VmHWM` (`/proc/self/status`) và độ trễ `p50/p95 ms` cho CPU ONNX (`G1-V3` / `G2`).

Hỗ trợ bất kỳ tổ hợp nào của `(e5, vision, rerank)` = `(OnnxE5Embedder, HueVision-OOD, HueRerank-Mini)`
trong một tiến trình Python sạch bằng `onnxruntime` CPU thuần + `sentencepiece` (tuyệt đối không import `torch`).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
import threading
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
BACKEND_DIR = REPO_ROOT / "backend"
for _p in (str(SCRIPT_DIR), str(BACKEND_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench_r60_rerank import (  # noqa: E402
    G2_P95_2VCPU_MS,
    G2_P95_4VCPU_MS,
    configure_thread_env,
    encode_xlmr_pair_sentencepiece,
    find_main_repo,
    guard_output_path,
    reject_sealed_path,
    resolve_sp_model_path,
    summarize_latency,
)

VALID_COMPONENTS = ("e5", "vision", "rerank")
VISION_NORMS: dict[str, tuple[tuple[float, float, float], tuple[float, float, float]]] = {
    "imagenet": ((0.485, 0.456, 0.406), (0.229, 0.224, 0.225)),
    "siglip": ((0.5, 0.5, 0.5), (0.5, 0.5, 0.5)),
}
DEFAULT_VISION_FILENAMES = ("model_fp32.onnx", "model_int8.onnx", "model.onnx")
DEFAULT_RERANK_FILENAMES = ("reranker_int8.onnx", "reranker_fp32.onnx", "model.onnx")
DEFAULT_SAMPLE_IMAGES = ("dai_noi.jpg", "chua_thien_mu.jpg", "cau_truong_tien.jpg", "cung_an_dinh.jpg")
DEFAULT_QUERIES_REL = Path("thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/questions_R60.json")
DEFAULT_CHUNKS_REL = Path("viet_bao_cao_datn/thuc_nghiem_v3/results/chunks_9540.jsonl")
G2_RERANK_VMHWM_GIB = 0.40
FALLBACK_QUERIES = (
    "Đại Nội Huế được xây dựng vào năm nào?",
    "So sánh kiến trúc lăng Tự Đức và lăng Khải Định",
    "Chùa Thiên Mụ nằm bên bờ sông nào ở Huế?",
    "Trời mưa ở Huế nên đi tham quan những điểm trong nhà nào?",
)
FALLBACK_PASSAGES = (
    "Đại Nội Huế nằm trong Kinh thành Huế, gồm Hoàng thành và Tử Cấm thành, khởi công năm 1804 dưới thời vua Gia Long.",
    "Lăng Tự Đức có bố cục hài hòa với thiên nhiên, hồ Lưu Khiêm rộng và nhiều công trình gỗ mang phong cách thơ mộng.",
    "Lăng Khải Định kết hợp kiến trúc Đông Tây, nổi bật với nghệ thuật khảm sành sứ tinh xảo trên sườn núi Châu Chữ.",
    "Chùa Thiên Mụ tọa lạc trên đồi Hà Khê, tả ngạn sông Hương, nổi tiếng với tháp Phước Duyên bảy tầng xây năm 1844.",
)


def parse_proc_status_mib(text: str) -> dict[str, float]:
    """Đọc `VmHWM`, `VmRSS`, `VmSize` (kB → MiB) từ nội dung `/proc/self/status`."""
    info: dict[str, float] = {}
    for line in text.splitlines():
        if line.startswith(("VmHWM:", "VmRSS:", "VmSize:")):
            key, rest = line.split(":", 1)
            tokens = rest.strip().split()
            if not tokens:
                continue
            val = float(tokens[0])
            unit = tokens[1].lower() if len(tokens) > 1 else "kb"
            if unit == "kb":
                info[key] = val / 1024.0
            elif unit == "mb":
                info[key] = val
            elif unit == "b":
                info[key] = val / (1024.0 * 1024.0)
            else:
                raise ValueError(f"Unsupported unit {unit!r} in {line!r}")
    return info


def read_mem_mib(status_path: Path = Path("/proc/self/status")) -> dict[str, float]:
    """Đọc `VmHWM`/`VmRSS` hiện tại của tiến trình từ `/proc/self/status` (Linux)."""
    if not status_path.is_file():
        raise RuntimeError(f"Memory status file not available (requires Linux /proc): {status_path}")
    info = parse_proc_status_mib(status_path.read_text(encoding="utf-8"))
    if "VmHWM" not in info or "VmRSS" not in info:
        raise RuntimeError(f"Missing VmHWM/VmRSS in {status_path}; got keys {sorted(info)}")
    return info


def assert_no_torch(stage: str) -> None:
    """Xác nhận `torch` và `transformers` chưa hề bị nạp vào `sys.modules`."""
    if "torch" in sys.modules:
        raise RuntimeError(f"torch detected in sys.modules at stage={stage!r}")
    if "transformers" in sys.modules:
        raise RuntimeError(f"transformers detected in sys.modules at stage={stage!r}")


def parse_components(raw: str | None, *, has_vision: bool, has_rerank: bool) -> list[str]:
    """Phân tích danh sách `--components` theo thứ tự chuẩn `(e5, vision, rerank)`."""
    if raw is None:
        chosen = ["e5"]
        if has_vision:
            chosen.append("vision")
        if has_rerank:
            chosen.append("rerank")
        return chosen
    parts = [p.strip().lower() for p in raw.split(",") if p.strip()]
    if not parts:
        raise ValueError("--components cannot be empty")
    unknown = [p for p in parts if p not in VALID_COMPONENTS]
    if unknown:
        raise ValueError(f"Unknown component(s): {unknown}; expected subset of {list(VALID_COMPONENTS)}")
    return [c for c in VALID_COMPONENTS if c in set(parts)]


def _make_ort_session(model_path: Path, *, threads: int, disable_arena: bool) -> Any:
    import onnxruntime as ort

    opts = ort.SessionOptions()
    opts.intra_op_num_threads = threads
    opts.inter_op_num_threads = 1
    opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    if disable_arena:
        opts.enable_cpu_mem_arena = False
    return ort.InferenceSession(str(model_path), sess_options=opts, providers=["CPUExecutionProvider"])


def _find_model_in_dir(base_dir: Path, names: Sequence[str], label: str) -> Path | None:
    checked = reject_sealed_path(base_dir, label)
    for name in names:
        for cand in (checked / name, checked / "onnx" / name):
            if cand.is_file():
                return reject_sealed_path(cand, label)
    return None


def _resolve_vision_path(args: argparse.Namespace) -> Path | None:
    if args.vision_model is not None:
        return reject_sealed_path(args.vision_model, "vision_model")
    if args.vision_dir is not None:
        found = _find_model_in_dir(args.vision_dir, DEFAULT_VISION_FILENAMES, "vision_dir")
        fallback = reject_sealed_path(args.vision_dir / DEFAULT_VISION_FILENAMES[0], "vision")
        return found if found is not None else fallback
    return None


def _resolve_rerank_path(args: argparse.Namespace) -> Path | None:
    if args.rerank_model is not None:
        return reject_sealed_path(args.rerank_model, "rerank_model")
    if args.rerank_dir is not None:
        found = _find_model_in_dir(args.rerank_dir, DEFAULT_RERANK_FILENAMES, "rerank_dir")
        fallback = reject_sealed_path(args.rerank_dir / DEFAULT_RERANK_FILENAMES[0], "rerank")
        return found if found is not None else fallback
    return None


def _read_vision_preprocess(model_path: Path, norm_arg: str, size_arg: int) -> tuple[str, int]:
    norm = norm_arg
    size = size_arg
    cal_path = reject_sealed_path(model_path.parent / "calibration.json", "calibration_json")
    if cal_path.is_file() and (norm == "auto" or size <= 0):
        cal = json.loads(cal_path.read_text(encoding="utf-8"))
        prep = cal.get("preprocess") or {}
        if norm == "auto" and isinstance(prep.get("norm"), str) and prep["norm"] in VISION_NORMS:
            norm = prep["norm"]
        if size <= 0 and isinstance(prep.get("resize"), list) and prep["resize"]:
            size = int(prep["resize"][0])
    return ("imagenet" if norm == "auto" else norm), (224 if size <= 0 else size)


def _load_queries(args: argparse.Namespace) -> tuple[list[str], str]:
    explicit = args.queries_path is not None
    path = reject_sealed_path(args.queries_path or (args.data_dir / DEFAULT_QUERIES_REL), "queries_path")
    if not path.is_file():
        if explicit:
            raise FileNotFoundError(f"Explicit --queries-path not found: {path}")
        return list(FALLBACK_QUERIES), "synthetic"
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw["queries"] if isinstance(raw, dict) and "queries" in raw else raw
    qs = [str(item["question"]).strip() for item in items if isinstance(item, dict) and item.get("question")]
    if not qs:
        raise ValueError(f"No queries loaded from {path}")
    return qs, "real"


def _extract_passages(obj: Any) -> list[str]:
    if not isinstance(obj, dict):
        return []
    if "candidates" in obj:
        out: list[str] = []
        for cand in obj["candidates"]:
            txt = cand.get("text") if "text" in cand else cand.get("search_text")
            if txt:
                out.append(str(txt).strip())
        return out
    txt = obj.get("search_text") if "search_text" in obj else obj.get("text")
    return [str(txt).strip()] if txt else []


def _load_passages(args: argparse.Namespace, *, limit: int) -> tuple[list[str], str]:
    explicit = args.rerank_text_source is not None
    path = reject_sealed_path(args.rerank_text_source or (args.data_dir / DEFAULT_CHUNKS_REL), "rerank_text_source")
    if not path.is_file():
        if explicit:
            raise FileNotFoundError(f"Explicit --rerank-text-source not found: {path}")
        return list(FALLBACK_PASSAGES), "synthetic"
    passages: list[str] = []
    if path.suffix.lower() == ".jsonl":
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    passages.extend(_extract_passages(json.loads(line)))
                if len(passages) >= limit:
                    break
    else:
        raw = json.loads(path.read_text(encoding="utf-8"))
        rows = raw.get("queries", []) if isinstance(raw, dict) else raw
        for obj in rows:
            passages.extend(_extract_passages(obj))
            if len(passages) >= limit:
                break
    if not passages:
        raise ValueError(f"No passages loaded from {path}")
    return passages[:limit], "real"


def _load_vision_images(args: argparse.Namespace) -> tuple[list[Path], str]:
    if args.vision_image:
        paths = [reject_sealed_path(p, "vision_image") for p in args.vision_image]
        missing = [str(p) for p in paths if not p.is_file()]
        if missing:
            raise FileNotFoundError(f"Explicit --vision-image not found: {missing}")
        return paths, "real"
    lich_dir = REPO_ROOT / "frontend/public/anh/lich"
    if lich_dir.is_dir():
        chosen = [lich_dir / name for name in DEFAULT_SAMPLE_IMAGES if (lich_dir / name).is_file()]
        if not chosen:
            chosen = sorted(p for p in lich_dir.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))[:4]
        if chosen:
            return chosen, "real"
    return [], "synthetic"


_FLOAT32_AUX_KEYS = frozenset({"pos_emb", "ood_emb", "subcenters", "emb", "embeddings", "mu", "ns", "alpha"})


def _load_vision_aux(
    model_dir: Path,
) -> tuple[list[str], float, dict[str, np.ndarray], dict[str, np.ndarray]]:
    """Nạp `gallery.npz` (`pos_emb`/`ood_emb`/`subcenters` fp16→fp32) và `vim_params.npz` đúng schema export."""
    loaded: list[str] = []
    kept: dict[str, np.ndarray] = {}
    gallery_mats: dict[str, np.ndarray] = {}
    legacy_mats: dict[str, np.ndarray] = {}
    for npz_name in ("gallery.npz", "vim_params.npz"):
        p = reject_sealed_path(model_dir / npz_name, npz_name)
        if not p.is_file():
            continue
        with np.load(p, allow_pickle=False) as data:
            for key in data.files:
                raw = data[key]
                dtype = np.float32 if key in _FLOAT32_AUX_KEYS else None
                arr = np.array(raw, dtype=dtype, copy=True)
                kept[f"{npz_name}:{key}"] = arr
                if npz_name == "gallery.npz" and arr.ndim == 2:
                    if key in ("pos_emb", "ood_emb"):
                        gallery_mats[key] = arr
                    elif key in ("emb", "embeddings"):
                        legacy_mats[key] = arr
        loaded.append(npz_name)
    if not gallery_mats:
        gallery_mats = legacy_mats
    sub_path = reject_sealed_path(model_dir / "subcenters.npy", "subcenters.npy")
    if sub_path.is_file() and "gallery.npz:subcenters" not in kept:
        kept["subcenters.npy"] = np.array(np.load(sub_path, allow_pickle=False), dtype=np.float32, copy=True)
        loaded.append("subcenters.npy")
    if not loaded:
        raise FileNotFoundError(
            f"--load-gallery requested but no gallery.npz/vim_params.npz/subcenters.npy in {model_dir}"
        )
    total_mib = sum(arr.nbytes for arr in kept.values()) / (1024.0 * 1024.0)
    return loaded, total_mib, gallery_mats, kept


def _build_e5_runner(args: argparse.Namespace, queries: Sequence[str]) -> tuple[Any, dict[str, Any]]:
    from embedding.full_corpus import DENSE_MODEL_SPECS, OnnxE5Embedder, find_onnx_e5_paths

    spec = next(s for s in DENSE_MODEL_SPECS if s.key == "e5-small-384")
    e5_dir = reject_sealed_path(args.e5_dir, "e5_dir") if args.e5_dir is not None else None
    pair = find_onnx_e5_paths(spec, onnx_dir=e5_dir, model_file=args.e5_file)
    if pair is None:
        raise FileNotFoundError("Could not locate OnnxE5Embedder artifacts; pass --e5-dir explicitly.")
    model_path, tok_path = reject_sealed_path(pair[0], "e5_model"), reject_sealed_path(pair[1], "e5_tokenizer")
    embedder = OnnxE5Embedder(spec, model_path, tok_path, intra_op_num_threads=args.threads)
    embedder.load()
    bs = args.e5_batch_size

    def run_one(idx: int) -> None:
        batch = [queries[(idx * bs + j) % len(queries)] for j in range(bs)]
        embedder.embed_queries(batch)

    info: dict[str, Any] = {
        "model_path": str(model_path),
        "tokenizer_path": str(tok_path),
        "batch_size": bs,
        "uses_internal_lock": True,
    }
    if args.disable_arena:
        info["arena_note"] = "OnnxE5Embedder always uses production SessionOptions (arena enabled)"
    return run_one, info


def _build_vision_runner(args: argparse.Namespace) -> tuple[Any, dict[str, Any]]:
    from PIL import Image

    model_path = _resolve_vision_path(args)
    if model_path is None or not model_path.is_file():
        raise FileNotFoundError(
            f"HueVision-OOD ONNX model not found: {model_path}; pass --vision-model or --vision-dir."
        )
    norm_key, img_size = _read_vision_preprocess(model_path, args.vision_norm, args.vision_size)
    mean_t, std_t = VISION_NORMS[norm_key]
    mean = np.array(mean_t, dtype=np.float32)
    std = np.array(std_t, dtype=np.float32)

    sess = _make_ort_session(model_path, threads=args.threads, disable_arena=args.disable_arena)
    inputs = sess.get_inputs()
    if not inputs:
        raise ValueError(f"Vision ONNX model defines no inputs: {model_path}")
    input_name = inputs[0].name
    img_paths, img_source = _load_vision_images(args)
    synth = np.zeros((1, 3, img_size, img_size), dtype=np.float32)
    lock = threading.RLock() if args.lock_sessions else None

    aux_files: list[str] = []
    aux_mib = 0.0
    gallery_mats: dict[str, np.ndarray] = {}
    kept_aux: dict[str, np.ndarray] = {}
    if args.load_gallery:
        aux_files, aux_mib, gallery_mats, kept_aux = _load_vision_aux(model_path.parent)
    vim_mu = kept_aux.get("vim_params.npz:mu")
    vim_ns = kept_aux.get("vim_params.npz:ns")
    check_idx0 = args.warmup == 0

    def _preprocess(idx: int) -> np.ndarray:
        if not img_paths:
            return synth
        with Image.open(img_paths[idx % len(img_paths)]) as im:
            rgb = im.convert("RGB").resize((img_size, img_size), Image.Resampling.BILINEAR)
            arr = (np.asarray(rgb, dtype=np.float32) / 255.0 - mean) / std
        return np.ascontiguousarray(np.transpose(arr, (2, 0, 1))[None, ...])

    def run_one(idx: int, *, check_finite: bool = False) -> None:
        verify = check_finite or (check_idx0 and idx == 0)
        pv = _preprocess(idx)
        if lock is not None:
            with lock:
                outs = sess.run(None, {input_name: pv})
        else:
            outs = sess.run(None, {input_name: pv})
        first = np.asarray(outs[0], dtype=np.float32)
        if verify and not np.all(np.isfinite(first)):
            raise RuntimeError(f"Non-finite output from vision model {model_path}")
        for gkey, mat in gallery_mats.items():
            if first.ndim != 2 or first.shape[1] != mat.shape[1]:
                if verify:
                    raise ValueError(f"Vision gallery {gkey} dim mismatch: {first.shape} vs {mat.shape}")
                continue
            _ = first @ mat.T
        if vim_mu is not None and vim_ns is not None and first.ndim == 2 and first.shape[1] == vim_mu.shape[0]:
            _ = np.linalg.norm((first - vim_mu) @ vim_ns, axis=1)
        _ = kept_aux

    info = {
        "model_path": str(model_path),
        "input_name": input_name,
        "output_names": [o.name for o in sess.get_outputs()],
        "norm": norm_key,
        "img_size": img_size,
        "input_source": img_source,
        "n_images": len(img_paths),
        "session_locked": args.lock_sessions,
        "aux_files": aux_files,
        "gallery_keys": sorted(gallery_mats.keys()),
        "aux_mib": round(aux_mib, 2),
    }
    return run_one, info


def _build_rerank_runner(
    args: argparse.Namespace,
    queries: Sequence[str],
    passages: Sequence[str],
    passage_source: str,
) -> tuple[Any, dict[str, Any]]:
    import sentencepiece as spm

    model_path = _resolve_rerank_path(args)
    if model_path is None or not model_path.is_file():
        raise FileNotFoundError(
            f"HueRerank-Mini ONNX model not found: {model_path}; pass --rerank-model or --rerank-dir."
        )
    sp_path = resolve_sp_model_path(model_path, args.rerank_sp_model)
    # Nạp InferenceSession TRƯỚC SentencePieceProcessor để không chồng đỉnh RAM protobuf tạm.
    sess = _make_ort_session(model_path, threads=args.threads, disable_arena=args.disable_arena)
    input_names = frozenset(inp.name for inp in sess.get_inputs())
    if not {"input_ids", "attention_mask"} <= input_names:
        raise ValueError(f"Reranker ONNX missing input_ids/attention_mask: {sorted(input_names)}")
    outputs = sess.get_outputs()
    if not outputs:
        raise ValueError(f"Reranker ONNX defines no outputs: {model_path}")
    out_name = next((o.name for o in outputs if o.name == "logits"), outputs[0].name)
    sp = spm.SentencePieceProcessor(model_file=str(sp_path))
    lock = threading.RLock() if args.lock_sessions else None
    pool = args.rerank_pool
    bs = args.rerank_batch_size
    max_len = args.rerank_max_length
    check_idx0 = args.warmup == 0

    def run_one(idx: int, *, check_finite: bool = False) -> None:
        verify = check_finite or (check_idx0 and idx == 0)
        q = queries[idx % len(queries)]
        offset = (idx * pool) % len(passages)
        pairs = [(q, passages[(offset + j) % len(passages)]) for j in range(pool)]
        for start in range(0, len(pairs), bs):
            ids, mask = encode_xlmr_pair_sentencepiece(sp, pairs[start : start + bs], max_length=max_len)
            feed: dict[str, np.ndarray] = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in input_names:
                feed["token_type_ids"] = np.zeros_like(ids, dtype=np.int64)
            if lock is not None:
                with lock:
                    out = sess.run([out_name], feed)[0]
            else:
                out = sess.run([out_name], feed)[0]
            if verify and not np.all(np.isfinite(out)):
                raise RuntimeError(f"Non-finite logit from reranker model {model_path}")

    info = {
        "model_path": str(model_path),
        "sp_model_path": str(sp_path),
        "output_name": out_name,
        "pool": pool,
        "batch_size": bs,
        "max_length": max_len,
        "input_source": passage_source,
        "n_passages_loaded": len(passages),
        "session_locked": args.lock_sessions,
    }
    return run_one, info


def _run_dry_run(args: argparse.Namespace, components: Sequence[str], m_start: dict[str, float]) -> dict[str, Any]:
    resolved: dict[str, Any] = {}
    if "e5" in components:
        from embedding.full_corpus import DENSE_MODEL_SPECS, find_onnx_e5_paths

        spec = next(s for s in DENSE_MODEL_SPECS if s.key == "e5-small-384")
        e5_dir = reject_sealed_path(args.e5_dir, "e5_dir") if args.e5_dir is not None else None
        try:
            pair = find_onnx_e5_paths(spec, onnx_dir=e5_dir, model_file=args.e5_file)
        except FileNotFoundError:
            pair = None
        resolved["e5"] = {"exists": pair is not None, "model_path": str(pair[0]) if pair else None}
    if "vision" in components:
        vp = _resolve_vision_path(args)
        resolved["vision"] = {"exists": bool(vp and vp.is_file()), "model_path": str(vp) if vp else None}
    if "rerank" in components:
        rp = _resolve_rerank_path(args)
        resolved["rerank"] = {"exists": bool(rp and rp.is_file()), "model_path": str(rp) if rp else None}
    assert_no_torch("dry_run")
    return {
        "dry_run": True,
        "cost_usd": 0.0,
        "components": list(components),
        "threads": args.threads,
        "concurrency": args.concurrency,
        "warmup": args.warmup,
        "iters_per_thread": args.iters,
        "max_app_gib": args.max_app_gib,
        "torch_loaded": "torch" in sys.modules,
        "transformers_loaded": "transformers" in sys.modules,
        "resolved": resolved,
        "start_rss_mib": round(m_start["VmRSS"], 2),
        "start_vmhwm_mib": round(m_start["VmHWM"], 2),
    }


def _run_concurrent_bench(
    components: Sequence[str],
    runners: dict[str, Any],
    *,
    concurrency: int,
    iters: int,
    timeout_s: float,
) -> tuple[dict[str, list[float]], list[float], list[str], float]:
    barrier = threading.Barrier(concurrency)
    comp_lat: dict[str, list[float]] = {c: [] for c in components}
    total_lat: list[float] = []
    errors: list[str] = []
    lat_lock = threading.Lock()
    err_lock = threading.Lock()

    def worker(tid: int) -> None:
        try:
            barrier.wait(timeout=60)
            for it in range(iters):
                idx = tid * iters + it
                t_req = time.perf_counter()
                local_ms: dict[str, float] = {}
                for comp in components:
                    t_c = time.perf_counter()
                    runners[comp](idx)
                    local_ms[comp] = (time.perf_counter() - t_c) * 1000.0
                req_ms = (time.perf_counter() - t_req) * 1000.0
                with lat_lock:
                    for comp, val in local_ms.items():
                        comp_lat[comp].append(val)
                    total_lat.append(req_ms)
        except Exception as exc:
            barrier.abort()
            with err_lock:
                errors.append(f"t{tid}: {type(exc).__name__}: {exc}")

    t_all = time.perf_counter()
    deadline = t_all + timeout_s
    workers = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(concurrency)]
    for t in workers:
        t.start()
    for i, t in enumerate(workers):
        t.join(timeout=max(0.0, deadline - time.perf_counter()))
        if t.is_alive():
            barrier.abort()
            with err_lock:
                errors.append(f"t{i}: TimeoutError after {timeout_s}s")
    return comp_lat, total_lat, errors, time.perf_counter() - t_all


def build_parser(main_repo: Path) -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Đo VmRSS/VmHWM (/proc/self/status) và p50/p95 CPU ONNX (G1-V3/G2).")
    ap.add_argument(
        "--components",
        default=None,
        help="Tổ hợp mô hình cách bởi dấu phẩy: e5,vision,rerank (mặc định: e5 + mô hình có truyền path).",
    )
    ap.add_argument("--data-dir", type=Path, default=main_repo / "data")
    ap.add_argument("--e5-dir", type=Path, default=None, help="Thư mục ONNX E5 (mặc định theo find_onnx_e5_paths).")
    ap.add_argument("--e5-file", default="model.onnx", help="Tên tệp ONNX E5 trong thư mục (vd: model.onnx).")
    ap.add_argument("--e5-batch-size", type=int, default=1)
    ap.add_argument("--vision-dir", type=Path, default=None, help="Thư mục xuất HueVision-OOD ONNX.")
    ap.add_argument("--vision-model", type=Path, default=None, help="Đường dẫn tường minh tới tệp ONNX vision.")
    ap.add_argument("--vision-norm", choices=["auto", "imagenet", "siglip"], default="auto")
    ap.add_argument("--vision-size", type=int, default=0, help="Kích thước ảnh (0 = đọc calibration.json hoặc 224).")
    ap.add_argument("--vision-image", action="append", default=[], help="Đường dẫn ảnh mẫu thật (có thể lặp).")
    ap.add_argument("--load-gallery", action="store_true", help="Nạp thêm gallery.npz/vim_params.npz/subcenters.npy.")
    ap.add_argument("--rerank-dir", type=Path, default=None, help="Thư mục xuất HueRerank-Mini ONNX.")
    ap.add_argument("--rerank-model", type=Path, default=None, help="Đường dẫn tường minh tới tệp ONNX reranker.")
    ap.add_argument("--rerank-sp-model", type=Path, default=None, help="Đường dẫn sentencepiece.bpe.model reranker.")
    ap.add_argument("--rerank-pool", type=int, default=30, help="Số đoạn ứng viên chấm mỗi truy vấn.")
    ap.add_argument("--rerank-batch-size", type=int, default=16)
    ap.add_argument("--rerank-max-length", type=int, default=512)
    ap.add_argument("--rerank-text-source", type=Path, default=None, help="JSONL chunks hoặc cache ứng viên.")
    ap.add_argument("--queries-path", type=Path, default=None, help="questions_R60.json hoặc qrels_R60.json.")
    ap.add_argument("--threads", type=int, default=2, help="Số luồng OMP/ORT intra-op (mặc định 2).")
    ap.add_argument("--concurrency", type=int, default=2, help="Số yêu cầu đồng thời (mặc định 2).")
    ap.add_argument("--warmup", type=int, default=2, help="Số lượt warm-up tuần tự cho mỗi thành phần.")
    ap.add_argument("--iters", type=int, default=10, help="Số lượt đo thật mỗi luồng.")
    ap.add_argument("--timeout-s", type=float, default=300.0, help="Giới hạn chờ mỗi luồng đo (giây).")
    ap.add_argument("--disable-arena", action="store_true", help="Tắt CPU memory arena của ORT cho vision/rerank.")
    ap.add_argument("--lock-sessions", action="store_true", help="Khóa RLock quanh sess.run() của vision/rerank.")
    ap.add_argument("--max-app-gib", type=float, default=3.2, help="Ngưỡng trần VmHWM GiB (G1-V3 = 3.2).")
    ap.add_argument("--dry-run", action="store_true", help="Kiểm đường dẫn & /proc/self/status không nạp model.")
    ap.add_argument("--out", type=Path, default=None, help="Tùy chọn: lưu báo cáo JSON.")
    return ap


def _validate_args(args: argparse.Namespace) -> None:
    for name in ("threads", "concurrency", "iters", "e5_batch_size", "rerank_pool", "rerank_batch_size"):
        if getattr(args, name) < 1:
            raise SystemExit(f"ERROR: --{name.replace('_', '-')} must be >= 1")
    if args.warmup < 0:
        raise SystemExit("ERROR: --warmup must be >= 0")
    if args.rerank_max_length < 4:
        raise SystemExit("ERROR: --rerank-max-length must be >= 4")
    if not (math.isfinite(args.max_app_gib) and args.max_app_gib > 0):
        raise SystemExit("ERROR: --max-app-gib must be a finite number > 0")
    if not (math.isfinite(args.timeout_s) and args.timeout_s > 0):
        raise SystemExit("ERROR: --timeout-s must be a finite number > 0")
    reject_sealed_path(args.data_dir, "data_dir")
    for opt in ("e5_dir", "vision_dir", "vision_model", "rerank_dir", "rerank_model", "rerank_sp_model",
                "rerank_text_source", "queries_path", "out"):
        val = getattr(args, opt)
        if val is not None:
            reject_sealed_path(val, opt)
    for img in args.vision_image:
        reject_sealed_path(img, "vision_image")
    if args.out is not None:
        guard_output_path(args.out, (args.queries_path, args.rerank_text_source), "out")


def _write_out(out_path: Path | None, payload: dict[str, Any]) -> None:
    if out_path is None:
        return
    checked = reject_sealed_path(out_path, "out")
    checked.parent.mkdir(parents=True, exist_ok=True)
    checked.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    main_repo = find_main_repo()
    args = build_parser(main_repo).parse_args(argv)
    _validate_args(args)
    components = parse_components(
        args.components,
        has_vision=args.vision_model is not None or args.vision_dir is not None,
        has_rerank=args.rerank_model is not None or args.rerank_dir is not None,
    )
    configure_thread_env(args.threads)
    assert_no_torch("startup")
    m_start = read_mem_mib()

    if args.dry_run:
        payload = _run_dry_run(args, components, m_start)
        _write_out(args.out, payload)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    queries, query_source = _load_queries(args) if ("e5" in components or "rerank" in components) else ([], "unused")
    passages: list[str] = []
    passage_source = "unused"
    if "rerank" in components:
        passages, passage_source = _load_passages(args, limit=max(args.rerank_pool * 4, 120))

    runners: dict[str, Any] = {}
    comp_info: dict[str, dict[str, Any]] = {}
    load_steps: list[dict[str, Any]] = []
    prev_rss = m_start["VmRSS"]
    for comp in components:
        t0 = time.perf_counter()
        if comp == "e5":
            runner, info = _build_e5_runner(args, queries)
        elif comp == "vision":
            runner, info = _build_vision_runner(args)
        else:
            runner, info = _build_rerank_runner(args, queries, passages, passage_source)
        load_ms = (time.perf_counter() - t0) * 1000.0
        snap = read_mem_mib()
        runners[comp] = runner
        comp_info[comp] = info
        load_steps.append({
            "component": comp,
            "load_ms": round(load_ms, 2),
            "rss_mib": round(snap["VmRSS"], 2),
            "delta_rss_mib": round(snap["VmRSS"] - prev_rss, 2),
            "vmhwm_mib": round(snap["VmHWM"], 2),
        })
        prev_rss = snap["VmRSS"]

    m_loaded = read_mem_mib()
    for w in range(args.warmup):
        for comp in components:
            if comp == "e5":
                runners[comp](w)
            else:
                runners[comp](w, check_finite=(w == 0))
    m_warmup = read_mem_mib()

    comp_lat, total_lat, errors, wall_s = _run_concurrent_bench(
        components, runners, concurrency=args.concurrency, iters=args.iters, timeout_s=args.timeout_s
    )
    m_after = read_mem_mib()
    assert_no_torch("after_run")

    if errors:
        print(json.dumps({"error": errors, "torch_loaded": "torch" in sys.modules}, ensure_ascii=False))
        return 1

    per_comp_summary = {comp: summarize_latency(vals) for comp, vals in comp_lat.items()}
    total_summary = summarize_latency(total_lat)
    hwm_gib = m_after["VmHWM"] / 1024.0
    pass_app = hwm_gib <= args.max_app_gib
    rerank_gates = None
    if "rerank" in per_comp_summary:
        rp95 = per_comp_summary["rerank"]["p95_ms"]
        rerank_gates = {
            "pass_p95_2vcpu_260ms": rp95 <= G2_P95_2VCPU_MS,
            "pass_p95_4vcpu_140ms": rp95 <= G2_P95_4VCPU_MS,
            "pass_standalone_vmhwm_040gib": (hwm_gib <= G2_RERANK_VMHWM_GIB) if components == ["rerank"] else None,
        }

    report = {
        "generated_at": dt.datetime.now(dt.timezone.utc).astimezone().isoformat(),
        "cost_usd": 0.0,
        "components": components,
        "components_skipped": [c for c in VALID_COMPONENTS if c not in components],
        "threads": args.threads,
        "concurrency": args.concurrency,
        "warmup": args.warmup,
        "iters_per_thread": args.iters,
        "disable_arena": args.disable_arena,
        "lock_sessions": args.lock_sessions,
        "query_input_source": query_source,
        "torch_loaded": "torch" in sys.modules,
        "transformers_loaded": "transformers" in sys.modules,
        "component_info": comp_info,
        "load_steps": load_steps,
        "start_rss_mib": round(m_start["VmRSS"], 2),
        "loaded_rss_mib": round(m_loaded["VmRSS"], 2),
        "warmup_rss_mib": round(m_warmup["VmRSS"], 2),
        "after_rss_mib": round(m_after["VmRSS"], 2),
        "vmhwm_mib": round(m_after["VmHWM"], 2),
        "vmhwm_gib": round(hwm_gib, 4),
        "max_app_gib": args.max_app_gib,
        "pass_max_app_gib": pass_app,
        "wall_s": round(wall_s, 3),
        "latency_ms": total_summary,
        "per_component_latency_ms": per_comp_summary,
        "rerank_gates": rerank_gates,
    }
    _write_out(args.out, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if pass_app else 2


if __name__ == "__main__":
    raise SystemExit(main())
