"""Khai báo hợp đồng dense model, tiền xử lý vai trò và runner local/OpenRouter cho full-corpus."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
import gc
from importlib.util import find_spec
import logging
import math
import os
from pathlib import Path
import re
import sys
import threading
from typing import Any, Literal
import httpx
import numpy as np

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DenseModelSpec:
    """Hợp đồng bất biến cho một ứng viên dense embedding full-corpus.

    Model `local` chạy bằng SentenceTransformer từ snapshot HF đúng revision;
    model `openrouter` gọi API nên không có revision/device/dtype local.
    """

    key: str
    model_id: str
    revision: str | None
    dimension: int
    max_tokens: int
    input_contract: Literal["e5", "qwen3"]
    device: Literal["cpu"] | None
    dtype: Literal["float32"] | None
    batch_size: int
    provider: Literal["local", "openrouter"]


# Hai dense model specs full-corpus được User chốt trong Phase 7A2
DENSE_MODEL_SPECS: tuple[DenseModelSpec, ...] = (
    DenseModelSpec(
        key="e5-small-384",
        model_id="intfloat/multilingual-e5-small",
        revision="614241f622f53c4eeff9890bdc4f31cfecc418b3",
        dimension=384,
        max_tokens=512,
        input_contract="e5",
        device="cpu",
        dtype="float32",
        batch_size=8,
        provider="local",
    ),
    DenseModelSpec(
        key="qwen3-embedding-8b-4096",
        model_id="qwen/qwen3-embedding-8b",
        revision=None,
        dimension=4096,
        max_tokens=32768,
        input_contract="qwen3",
        device=None,
        dtype=None,
        batch_size=64,
        provider="openrouter",
    ),
)

# Nhiệm vụ hướng dẫn cố định bằng tiếng Anh dành riêng cho query của Qwen
QWEN_QUERY_TASK: str = (
    "Given a Vietnamese question about Hue culture, heritage, "
    "festivals, performing arts, food, and travel, retrieve relevant "
    "Vietnamese passages that answer the question."
)


def prepare_document(spec: DenseModelSpec, text: str) -> str:
    """Áp dụng tiền xử lý document theo đúng hợp đồng của mô hình."""
    if not text or not text.strip():
        raise ValueError("Input document text must be non-empty and non-whitespace.")

    if spec.input_contract == "e5":
        return f"passage: {text}"
    elif spec.input_contract == "qwen3":
        # Document của Qwen giữ nguyên Representation A, không gắn instruction
        return text
    else:
        raise ValueError(f"Unknown input contract: {spec.input_contract}")


def prepare_query(spec: DenseModelSpec, query: str) -> str:
    """Áp dụng tiền xử lý query theo đúng hợp đồng của mô hình."""
    if not query or not query.strip():
        raise ValueError("Input query text must be non-empty and non-whitespace.")

    if spec.input_contract == "e5":
        return f"query: {query}"
    elif spec.input_contract == "qwen3":
        return f"Instruct: {QWEN_QUERY_TASK}\nQuery: {query}"
    else:
        raise ValueError(f"Unknown input contract: {spec.input_contract}")


def validate_snapshot_path(snapshot_path: Path, expected_revision: str) -> Path:
    """Kiểm tra đường dẫn snapshot tồn tại và có tên thư mục khớp chính xác revision SHA."""
    resolved = snapshot_path.resolve()
    if not resolved.is_dir():
        raise ValueError(f"Snapshot path does not exist or is not a directory: {resolved}")
    if resolved.name != expected_revision:
        raise ValueError(
            f"Snapshot directory name {resolved.name!r} does not match expected revision {expected_revision!r}"
        )
    return resolved


def resolve_snapshot(spec: DenseModelSpec, allow_download: bool) -> Path:
    """Phân giải snapshot từ Hugging Face cache hoặc tải về ở đúng exact revision."""
    if not spec.revision:
        raise ValueError(f"Dense spec {spec.key!r} does not define a pinned revision")
    from huggingface_hub import snapshot_download

    raw_path = snapshot_download(
        repo_id=spec.model_id,
        revision=spec.revision,
        local_files_only=not allow_download,
    )
    return validate_snapshot_path(Path(raw_path), spec.revision)


def validate_vectors(
    vectors: Sequence[Sequence[float]] | np.ndarray,
    expected_count: int,
    expected_dim: int,
) -> list[list[float]]:
    """Kiểm tra tính hợp lệ của danh sách vector embedding: số lượng, chiều, finite và chuẩn L2."""
    if isinstance(vectors, np.ndarray):
        raw_list: list[list[float]] = vectors.tolist()
    elif isinstance(vectors, list):
        raw_list = vectors
    else:
        raw_list = list(vectors)  # type: ignore[arg-type]

    if len(raw_list) != expected_count:
        raise ValueError(f"Vector count {len(raw_list)} != expected {expected_count}")

    validated: list[list[float]] = []
    for vec in raw_list:
        if len(vec) != expected_dim:
            raise ValueError(f"Vector dimension {len(vec)} != expected {expected_dim}")

        norm_sq = 0.0
        for v in vec:
            if not math.isfinite(v):
                raise ValueError(f"Vector contains non-finite value: {v}")
            norm_sq += v * v

        norm = math.sqrt(norm_sq)
        # Kiểm tra chuẩn L2 xấp xỉ 1.0 (cho phép sai số làm tròn trong ngưỡng 1e-3)
        if not math.isclose(norm, 1.0, rel_tol=1e-3, abs_tol=1e-3):
            raise ValueError(f"Vector L2 norm is {norm:.4f}, expected unit vector (~1.0)")
        validated.append(vec)

    return validated


def validate_vector_matrix(
    vectors: np.ndarray,
    expected_count: int,
    expected_dim: int,
) -> np.ndarray:
    """Validate a dense matrix without materializing nested Python lists."""
    if not isinstance(vectors, np.ndarray):
        raise ValueError("Dense vectors must be a NumPy array")
    if vectors.shape != (expected_count, expected_dim):
        raise ValueError(
            f"Dense matrix shape {vectors.shape} != "
            f"({expected_count}, {expected_dim})"
        )
    if not np.issubdtype(vectors.dtype, np.floating):
        raise ValueError(f"Dense matrix must have floating dtype, got {vectors.dtype}")
    if not np.isfinite(vectors).all():
        raise ValueError("Dense matrix contains non-finite values")
    norms = np.linalg.norm(vectors.astype(np.float64, copy=False), axis=1)
    invalid = np.flatnonzero(~np.isclose(norms, 1.0, rtol=1e-3, atol=1e-3))
    if invalid.size:
        index = int(invalid[0])
        raise ValueError(
            f"Dense vector {index} L2 norm is {norms[index]:.6f}, "
            "expected unit vector (~1.0)"
        )
    return vectors


class FullCorpusDenseRunner:
    """Runner local chạy SentenceTransformer (nhóm `ml` tuỳ chọn) cho một dense candidate."""

    def __init__(self, spec: DenseModelSpec, snapshot_path: Path) -> None:
        if not spec.revision:
            raise ValueError(f"Dense spec {spec.key!r} does not define a pinned revision")
        self.spec = spec
        self.snapshot_path = validate_snapshot_path(snapshot_path, spec.revision)
        self._model: Any | None = None
        # SentenceTransformer/PyTorch CPU không cam kết thread-safe và oversubscribe luồng khi nhiều thread encode() cùng lúc ⇒ khoá quanh model.
        self._lock = threading.RLock()

    def load(self) -> None:
        """Tải mô hình trên CPU float32 (spec local duy nhất là CPU); không dùng device_map tự động."""
        with self._lock:
            if self._model is not None:
                return

            try:
                import torch
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise ImportError(
                    "FullCorpusDenseRunner requires optional dependency group 'ml' (torch, sentence-transformers)."
                ) from exc

            # Tải SentenceTransformer trực tiếp từ đường dẫn snapshot đã xác thực revision
            self._model = SentenceTransformer(
                str(self.snapshot_path),
                device="cpu",
                model_kwargs={"torch_dtype": torch.float32},
            )

            # Xác thực kích thước vector output khớp với spec
            dim_getter = getattr(self._model, "get_embedding_dimension", None) or getattr(
                self._model, "get_sentence_embedding_dimension", None
            )
            actual_dim = dim_getter() if dim_getter is not None else None
            if actual_dim != self.spec.dimension:
                raise ValueError(
                    f"Model dimension mismatch for {self.spec.key}: actual {actual_dim} != expected {self.spec.dimension}"
                )

            # Xác thực parameter device và dtype thực tế
            first_param = next(self._model.parameters(), None)
            if first_param is not None:
                param_device_type = first_param.device.type
                if param_device_type != self.spec.device:
                    raise ValueError(
                        f"Parameter device mismatch for {self.spec.key}: actual {param_device_type} != expected {self.spec.device}"
                    )
                if first_param.dtype != torch.float32:
                    raise ValueError(
                        f"Parameter dtype mismatch for {self.spec.key}: actual {first_param.dtype} != expected {torch.float32}"
                    )

    def embed_documents_matrix(self, texts: Sequence[str]) -> np.ndarray:
        """Encode documents into one validated NumPy matrix for Phase 4."""
        if not texts:
            return np.empty((0, self.spec.dimension), dtype=np.float32)
        prepared = [prepare_document(self.spec, text) for text in texts]
        with self._lock:
            if self._model is None:
                self.load()
            assert self._model is not None
            raw_vectors = self._model.encode(
                prepared,
                batch_size=self.spec.batch_size,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
        if not isinstance(raw_vectors, np.ndarray):
            raise ValueError("SentenceTransformer did not return a NumPy array")
        return validate_vector_matrix(raw_vectors, len(texts), self.spec.dimension)

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        """Mã hóa danh sách câu hỏi theo đúng query preprocessing và kiểm tra vector đầu ra."""
        if not queries:
            return []

        prepared = [prepare_query(self.spec, q) for q in queries]
        with self._lock:
            if self._model is None:
                self.load()
            assert self._model is not None
            raw_vectors = self._model.encode(
                prepared,
                batch_size=self.spec.batch_size,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
        return validate_vectors(raw_vectors, expected_count=len(queries), expected_dim=self.spec.dimension)

    def close(self) -> None:
        """Giải phóng mô hình khỏi bộ nhớ RAM/VRAM và dọn dẹp cache CUDA (không import `torch` nếu chưa nạp)."""
        with self._lock:
            had_model = self._model is not None
            self._model = None
            gc.collect()
            if had_model:
                torch_mod = sys.modules.get("torch")
                if torch_mod is not None and torch_mod.cuda.is_available():
                    torch_mod.cuda.empty_cache()


# Ánh xạ fairseq của XLM-RoBERTa / multilingual-e5-small (khớp `AutoTokenizer` + `tokenizer.json` trong Cổng G0).
# Chú ý: `pad_token_id = 1` (`<pad>`), khác `0` trong `config.json`; `sp_id 0 -> 3 (<unk>)`, `1 -> 0`, `2 -> 2`, còn lại `+ 1`.
XLMR_BOS_ID = 0
XLMR_PAD_ID = 1
XLMR_EOS_ID = 2
XLMR_UNK_ID = 3
XLMR_MASK_ID = 250001
XLMR_SPECIAL_TOKENS: dict[str, int] = {
    "<s>": XLMR_BOS_ID,
    "<pad>": XLMR_PAD_ID,
    "</s>": XLMR_EOS_ID,
    "<unk>": XLMR_UNK_ID,
    "<mask>": XLMR_MASK_ID,
}
_XLMR_SPECIAL_RE = re.compile("(" + "|".join(re.escape(tok) for tok in XLMR_SPECIAL_TOKENS) + ")")

DEFAULT_ONNX_MODEL_DIR = Path("/app/models/e5-small")
# Cổng G0: dùng mặc định `upstream_fp32` (`onnx/model.onnx`, ΔR60 = 0.000000) hoặc đổi qua `HUE_EMBED_ONNX_FILE`
# (ví dụ `e5_int8_gather_only.onnx`, ΔR60 = +0.001324). CẤM `quantize_dynamic` INT8 `MatMul` (tụt nDCG@10 -0.011..-0.035).
DEFAULT_ONNX_MODEL_FILE = "model.onnx"
DEFAULT_SENTENCEPIECE_FILE = "sentencepiece.bpe.model"
VALID_EMBED_BACKENDS = ("auto", "onnx", "torch")


def map_sp_id_to_xlmr(sp_id: int) -> int:
    """Ánh xạ token ID SentencePiece sang ID fairseq XLM-RoBERTa."""
    if sp_id == 0:
        return XLMR_UNK_ID
    if sp_id == 1:
        return XLMR_BOS_ID
    if sp_id == 2:
        return XLMR_EOS_ID
    return sp_id + 1


def encode_xlmr_text_ids(sp: Any, text: str, max_tokens: int | None = None) -> list[int]:
    """Mã hoá một đoạn văn thành danh sách ID XLM-R (chưa gồm `<s>`/`</s>`), dừng sớm ở `max_tokens`."""
    if max_tokens is not None and max_tokens <= 0:
        return []
    ids: list[int] = []
    for part in _XLMR_SPECIAL_RE.split(text):
        if not part:
            continue
        special_id = XLMR_SPECIAL_TOKENS.get(part)
        if special_id is not None:
            ids.append(special_id)
        else:
            ids.extend(map_sp_id_to_xlmr(sp_id) for sp_id in sp.encode(part, out_type=int))
        if max_tokens is not None and len(ids) >= max_tokens:
            del ids[max_tokens:]
            break
    return ids


def _pad_xlmr_sequences(sequences: Sequence[Sequence[int]]) -> tuple[np.ndarray, np.ndarray]:
    if not sequences:
        return np.empty((0, 0), dtype=np.int64), np.empty((0, 0), dtype=np.int64)
    width = max(len(seq) for seq in sequences)
    input_ids = np.full((len(sequences), width), XLMR_PAD_ID, dtype=np.int64)
    attention_mask = np.zeros((len(sequences), width), dtype=np.int64)
    for row, seq in enumerate(sequences):
        length = len(seq)
        input_ids[row, :length] = seq
        attention_mask[row, :length] = 1
    return input_ids, attention_mask


def _encode_single_xlmr(sp: Any, text: str, max_length: int) -> list[int]:
    return [XLMR_BOS_ID, *encode_xlmr_text_ids(sp, text, max_length - 2), XLMR_EOS_ID]


def encode_xlmr_sentencepiece(
    sp: Any, texts: Sequence[str], max_length: int = 512
) -> tuple[np.ndarray, np.ndarray]:
    """Tokenize batch theo XLM-R/E5 bằng `sentencepiece`, cắt `<= max_length` (gồm `<s>`/`</s>`) và pad bằng `pad_id=1`."""
    if max_length < 2:
        raise ValueError(f"max_length must be >= 2 for BOS/EOS tokens, got {max_length}")
    return _pad_xlmr_sequences([_encode_single_xlmr(sp, text, max_length) for text in texts])


def encode_xlmr_pair_sentencepiece(
    sp: Any, pairs: Sequence[tuple[str, str]], max_length: int = 256
) -> tuple[np.ndarray, np.ndarray]:
    """Tokenize cặp `(query, document)` dạng `<s> q </s></s> d </s>`, cắt `longest_first` (hoà bớt `query` trước)."""
    if max_length < 4:
        raise ValueError(f"max_length must be >= 4 for pair special tokens, got {max_length}")
    if not pairs:
        return np.empty((0, 0), dtype=np.int64), np.empty((0, 0), dtype=np.int64)
    budget = max_length - 4
    sequences: list[list[int]] = []
    for query, document in pairs:
        q_ids = encode_xlmr_text_ids(sp, query, budget)
        d_ids = encode_xlmr_text_ids(sp, document, budget)
        lq, ld = len(q_ids), len(d_ids)
        excess = lq + ld - budget
        if excess > 0:
            diff = abs(lq - ld)
            if excess <= diff:
                if lq > ld:
                    lq -= excess
                else:
                    ld -= excess
            else:
                # Khớp HF `longest_first`: khi `lq == ld`, bỏ token từ `query` trước.
                lq = budget // 2
                ld = budget - lq
        sequences.append([XLMR_BOS_ID, *q_ids[:lq], XLMR_EOS_ID, XLMR_EOS_ID, *d_ids[:ld], XLMR_EOS_ID])
    return _pad_xlmr_sequences(sequences)


def mean_pool_and_normalize(last_hidden_state: np.ndarray, attention_mask: np.ndarray) -> np.ndarray:
    """Mean-pool theo `attention_mask` ở `float32` và chuẩn hoá L2 từng hàng."""
    lhs = np.asarray(last_hidden_state, dtype=np.float32)
    mask = np.asarray(attention_mask, dtype=np.float32)[..., None]
    pooled = (lhs * mask).sum(axis=1) / np.clip(mask.sum(axis=1), 1e-9, None)
    norms = np.clip(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12, None)
    return (pooled / norms).astype(np.float32, copy=False)


def validate_onnx_filename(raw_name: str | None, *, env_var: str, default: str) -> str:
    """Kiểm tên tệp ONNX là đường dẫn tương đối an toàn (không tuyệt đối, không `\\`, không `..`)."""
    name = (raw_name if raw_name is not None else os.getenv(env_var, "")).strip() or default
    rel = Path(name)
    if rel.is_absolute() or "\\" in name or ".." in rel.parts:
        raise ValueError(f"Invalid {env_var} (must be a safe relative path): {name!r}")
    return name


def locate_onnx_pair(base_dir: Path, model_file: str) -> tuple[Path, Path] | None:
    """Tìm cặp `(model_file, sentencepiece.bpe.model)` trong `base_dir` (hoặc `base_dir/onnx/`)."""
    if not base_dir.is_dir():
        return None
    model_candidates = (base_dir / model_file, base_dir / "onnx" / model_file)
    model_path = next((p for p in model_candidates if p.is_file()), None)
    if model_path is None:
        return None
    tok_candidates = (
        base_dir / DEFAULT_SENTENCEPIECE_FILE,
        base_dir / "onnx" / DEFAULT_SENTENCEPIECE_FILE,
        model_path.parent / DEFAULT_SENTENCEPIECE_FILE,
    )
    tok_path = next((p for p in tok_candidates if p.is_file()), None)
    if tok_path is None:
        return None
    return model_path, tok_path


def find_onnx_e5_paths(
    spec: DenseModelSpec,
    *,
    onnx_dir: str | Path | None = None,
    model_file: str | None = None,
) -> tuple[Path, Path] | None:
    """Tìm cặp `(model.onnx, sentencepiece.bpe.model)` theo thứ tự: `HUE_EMBED_ONNX_DIR` → `/app/models/e5-small` → HF cache exact SHA."""
    rel_file = validate_onnx_filename(model_file, env_var="HUE_EMBED_ONNX_FILE", default=DEFAULT_ONNX_MODEL_FILE)
    explicit_dir = str(onnx_dir).strip() if onnx_dir is not None else os.getenv("HUE_EMBED_ONNX_DIR", "").strip()
    if explicit_dir:
        explicit_path = Path(explicit_dir)
        pair = locate_onnx_pair(explicit_path, rel_file)
        if pair is None:
            raise FileNotFoundError(
                f"ONNX E5 artifacts not found under HUE_EMBED_ONNX_DIR={explicit_path} "
                f"(expected {rel_file} and {DEFAULT_SENTENCEPIECE_FILE})"
            )
        return pair

    if spec.key == "e5-small-384":
        pair = locate_onnx_pair(DEFAULT_ONNX_MODEL_DIR, rel_file)
        if pair is not None:
            return pair

    if spec.revision:
        try:
            snapshot = resolve_snapshot(spec, allow_download=False)
        except (FileNotFoundError, ImportError, OSError, ValueError):
            return None
        return locate_onnx_pair(snapshot, rel_file)
    return None


def read_omp_threads(explicit: int | None) -> int:
    """Đọc số luồng `intra_op_num_threads` từ tham số hoặc `HUE_OMP_THREADS` (mặc định `2`)."""
    if explicit is not None:
        value = explicit
    else:
        raw = os.getenv("HUE_OMP_THREADS", "").strip() or "2"
        try:
            value = int(raw)
        except ValueError as exc:
            raise ValueError(f"Invalid HUE_OMP_THREADS (expected positive integer): {raw!r}") from exc
    if isinstance(value, bool) or value < 1:
        raise ValueError(f"intra_op_num_threads must be a positive integer, got {value!r}")
    return value


class OnnxE5Embedder:
    """Runner local chạy `onnxruntime` thuần + `sentencepiece` cho `e5-small` (0 phụ thuộc `torch`/`transformers`)."""

    def __init__(
        self,
        spec: DenseModelSpec,
        model_path: Path,
        tokenizer_path: Path,
        *,
        intra_op_num_threads: int | None = None,
    ) -> None:
        self.spec = spec
        self.model_path = Path(model_path)
        self.tokenizer_path = Path(tokenizer_path)
        self.intra_op_num_threads = read_omp_threads(intra_op_num_threads)
        self._session: Any | None = None
        self._input_names: frozenset[str] = frozenset()
        self._output_name: str = "last_hidden_state"
        self._sp: Any | None = None
        self._lock = threading.RLock()

    def load(self) -> None:
        """Nạp `InferenceSession` TRƯỚC `SentencePieceProcessor` để không chồng đỉnh RAM protobuf tạm lúc khởi động (Cổng G0)."""
        with self._lock:
            if self._session is not None and self._sp is not None:
                return
            if not self.model_path.is_file():
                raise FileNotFoundError(f"ONNX model file not found: {self.model_path}")
            if not self.tokenizer_path.is_file():
                raise FileNotFoundError(f"SentencePiece model file not found: {self.tokenizer_path}")

            import onnxruntime as ort
            import sentencepiece as spm

            opts = ort.SessionOptions()
            opts.intra_op_num_threads = self.intra_op_num_threads
            opts.inter_op_num_threads = 1
            opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL

            session = ort.InferenceSession(
                str(self.model_path), sess_options=opts, providers=["CPUExecutionProvider"]
            )
            input_names = frozenset(inp.name for inp in session.get_inputs())
            if not {"input_ids", "attention_mask"} <= input_names:
                raise ValueError(f"ONNX model {self.model_path} missing required inputs; got {sorted(input_names)}")
            outputs = session.get_outputs()
            out_info = next((o for o in outputs if o.name == "last_hidden_state"), outputs[0] if outputs else None)
            if out_info is None:
                raise ValueError(f"ONNX model {self.model_path} defines no outputs")
            if out_info.shape and isinstance(out_info.shape[-1], int) and out_info.shape[-1] != self.spec.dimension:
                raise ValueError(
                    f"ONNX model dimension mismatch for {self.spec.key}: "
                    f"actual {out_info.shape[-1]} != expected {self.spec.dimension}"
                )

            sp = spm.SentencePieceProcessor(model_file=str(self.tokenizer_path))
            self._session = session
            self._input_names = input_names
            self._output_name = out_info.name
            self._sp = sp

    def _encode_prepared(self, prepared: Sequence[str]) -> np.ndarray:
        if not prepared:
            return np.empty((0, self.spec.dimension), dtype=np.float32)
        with self._lock:
            if self._session is None or self._sp is None:
                self.load()
            assert self._session is not None and self._sp is not None
            size = self.spec.batch_size
            outs: list[np.ndarray] = []
            for start in range(0, len(prepared), size):
                chunk = prepared[start : start + size]
                input_ids, attention_mask = encode_xlmr_sentencepiece(self._sp, chunk, self.spec.max_tokens)
                feed: dict[str, np.ndarray] = {"input_ids": input_ids, "attention_mask": attention_mask}
                if "token_type_ids" in self._input_names:
                    feed["token_type_ids"] = np.zeros_like(input_ids, dtype=np.int64)
                lhs = self._session.run([self._output_name], feed)[0]
                outs.append(mean_pool_and_normalize(lhs, attention_mask))
        return np.vstack(outs).astype(np.float32, copy=False)

    def embed_documents_matrix(self, texts: Sequence[str]) -> np.ndarray:
        """Encode passages (`"passage: "`) thành ma trận NumPy `float32` đã chuẩn hoá L2."""
        if not texts:
            return np.empty((0, self.spec.dimension), dtype=np.float32)
        prepared = [prepare_document(self.spec, text) for text in texts]
        return validate_vector_matrix(self._encode_prepared(prepared), len(texts), self.spec.dimension)

    def embed_passages(self, passages: Sequence[str]) -> list[list[float]]:
        """Encode danh sách đoạn văn với tiền tố `"passage: "` và kiểm chuẩn L2."""
        if not passages:
            return []
        matrix = self.embed_documents_matrix(passages)
        return validate_vectors(matrix, expected_count=len(passages), expected_dim=self.spec.dimension)

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        """Encode danh sách câu hỏi với tiền tố `"query: "` và kiểm chuẩn L2."""
        if not queries:
            return []
        prepared = [prepare_query(self.spec, q) for q in queries]
        return validate_vectors(self._encode_prepared(prepared), expected_count=len(queries), expected_dim=self.spec.dimension)

    def close(self) -> None:
        """Giải phóng session ONNX và tokenizer khỏi RAM."""
        with self._lock:
            self._session = None
            self._sp = None
            self._input_names = frozenset()
            gc.collect()


OPENROUTER_EMBEDDINGS_URL = "https://openrouter.ai/api/v1/embeddings"
# Pin một provider cho cả build và query: build không pin đầu tiên trộn ba provider
# và cho cos mẫu min 0,99535 (amendment User 2026-10-24, spec §5.2).
OPENROUTER_PROVIDER_ROUTING = {"order": ["nebius"], "allow_fallbacks": False, "data_collection": "deny"}
OPENROUTER_EXPECTED_PROVIDER = "Nebius"


def parse_embeddings_response(
    body: dict[str, Any], expected_count: int, dimension: int
) -> tuple[np.ndarray, str]:
    """Sắp vector theo `index`, kiểm số lượng/số chiều và provider đã pin; sai thì raise.

    Trả về ma trận vector và tên provider đã phục vụ (field `provider` của body).
    """
    if "data" not in body:
        raise ValueError(f"OpenRouter response has no data: {body.get('error')}")
    if body.get("provider") != OPENROUTER_EXPECTED_PROVIDER:
        raise ValueError(
            f"OpenRouter provider {body.get('provider')!r} != {OPENROUTER_EXPECTED_PROVIDER!r}"
        )
    rows = sorted(body["data"], key=lambda item: item["index"])
    if [item["index"] for item in rows] != list(range(expected_count)):
        raise ValueError("OpenRouter response index mismatch")
    matrix = np.asarray([item["embedding"] for item in rows], dtype=np.float32)
    if matrix.shape != (expected_count, dimension):
        raise ValueError(
            f"OpenRouter response shape {matrix.shape} != {(expected_count, dimension)}"
        )
    return matrix, body["provider"]


class OpenRouterDenseRunner:
    """Gọi OpenRouter embeddings theo batch cố định; lỗi thì raise, không retry/fallback.

    Mọi request pin Nebius (`allow_fallbacks: false`) và yêu cầu `data_collection: deny`.
    `providers_seen` ghi các provider đã thực sự phục vụ để đưa vào build record.
    """

    def __init__(self, spec: DenseModelSpec) -> None:
        self.spec = spec
        self.providers_seen: set[str] = set()
        self._client: httpx.Client | None = None
        self._lock = threading.RLock()

    def load(self) -> None:
        with self._lock:
            if self._client is not None:
                return
            self._client = httpx.Client(
                timeout=180,
                headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"},
            )

    def _embed(self, texts: Sequence[str]) -> np.ndarray:
        with self._lock:
            if self._client is None:
                self.load()
            client = self._client
        assert client is not None
        response = client.post(OPENROUTER_EMBEDDINGS_URL, json={
            "model": self.spec.model_id,
            "input": list(texts),
            "encoding_format": "float",
            "provider": OPENROUTER_PROVIDER_ROUTING,
        })
        if response.status_code != 200:
            raise RuntimeError(
                f"OpenRouter HTTP {response.status_code}: {response.text[:500]}"
            )
        matrix, provider = parse_embeddings_response(
            response.json(), len(texts), self.spec.dimension
        )
        with self._lock:
            self.providers_seen.add(provider)
        return matrix

    def embed_documents_matrix(self, texts: Sequence[str]) -> np.ndarray:
        """Embed documents theo batch `spec.batch_size`; một batch lỗi làm cả lần build dừng."""
        if not texts:
            return np.empty((0, self.spec.dimension), dtype=np.float32)
        prepared = [prepare_document(self.spec, text) for text in texts]
        size = self.spec.batch_size
        batches = [prepared[i:i + size] for i in range(0, len(prepared), size)]
        matrices = []
        for number, batch in enumerate(batches, start=1):
            matrices.append(self._embed(batch))
            logger.info("OpenRouter embedding batch %d/%d done", number, len(batches))
        return validate_vector_matrix(np.vstack(matrices), len(texts), self.spec.dimension)

    def embed_queries(self, queries: Sequence[str]) -> list[list[float]]:
        """Một request cho toàn bộ queries truyền vào (runtime gọi với một query)."""
        if not queries:
            return []
        matrix = self._embed([prepare_query(self.spec, q) for q in queries])
        return validate_vectors(matrix, expected_count=len(queries), expected_dim=self.spec.dimension)

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None


def _has_onnx_runtime() -> bool:
    return find_spec("onnxruntime") is not None and find_spec("sentencepiece") is not None


def _has_torch_runtime() -> bool:
    return find_spec("torch") is not None and find_spec("sentence_transformers") is not None


def create_dense_runner(spec: DenseModelSpec) -> FullCorpusDenseRunner | OnnxE5Embedder | OpenRouterDenseRunner:
    """Chọn runner theo provider của spec và biến `HUE_EMBED_BACKEND` (`auto` | `onnx` | `torch`)."""
    if spec.provider == "openrouter":
        return OpenRouterDenseRunner(spec)

    backend = (os.getenv("HUE_EMBED_BACKEND") or "auto").strip().lower()
    if backend not in VALID_EMBED_BACKENDS:
        raise ValueError(f"Invalid HUE_EMBED_BACKEND: {backend!r} (expected one of {VALID_EMBED_BACKENDS})")

    if backend == "onnx":
        if spec.input_contract != "e5":
            raise ValueError(f"HUE_EMBED_BACKEND=onnx only supports 'e5' contract, got {spec.input_contract!r}")
        if not _has_onnx_runtime():
            raise ImportError("HUE_EMBED_BACKEND=onnx requires 'onnxruntime' and 'sentencepiece'.")
        pair = find_onnx_e5_paths(spec)
        if pair is None:
            raise FileNotFoundError(
                f"ONNX E5 artifacts not found for {spec.key} (checked {DEFAULT_ONNX_MODEL_DIR} and HF cache {spec.revision})."
            )
        return OnnxE5Embedder(spec, *pair)

    if backend == "torch":
        if not _has_torch_runtime():
            raise ImportError(
                "HUE_EMBED_BACKEND=torch requires optional dependency group 'ml' (torch, sentence-transformers)."
            )
        return FullCorpusDenseRunner(spec, resolve_snapshot(spec, allow_download=False))

    # `auto`: ưu tiên ONNX thuần + sentencepiece khi có runtime và tệp model; lùi `torch` nếu đã cài nhóm `[ml]`.
    if spec.input_contract == "e5" and _has_onnx_runtime():
        pair = find_onnx_e5_paths(spec)
        if pair is not None:
            return OnnxE5Embedder(spec, *pair)
    if _has_torch_runtime():
        return FullCorpusDenseRunner(spec, resolve_snapshot(spec, allow_download=False))
    if spec.input_contract == "e5" and _has_onnx_runtime():
        raise FileNotFoundError(
            f"ONNX E5 artifacts not found for {spec.key} (checked {DEFAULT_ONNX_MODEL_DIR} and HF cache {spec.revision}), "
            "and optional 'ml' group (torch) is not installed."
        )
    raise ImportError(
        f"No local embedding backend available for {spec.key}: install 'onnxruntime'+'sentencepiece' or optional group 'ml'."
    )
