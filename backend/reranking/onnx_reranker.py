"""Reranker ONNX thuần (`HueRerank-Mini`) dùng `onnxruntime` + `sentencepiece` (0 phụ thuộc `torch`/`transformers`).

Tái dùng ánh xạ fairseq XLM-RoBERTa và helper kiểm tệp ONNX từ `embedding.full_corpus` (cùng tầng rank 1).
Mặc định nạp `reranker_int8_all_pc.onnx` (`batch_size=8`, `max_length=256`, `sort_by_length=True`,
`enable_cpu_mem_arena=True` — tắt arena trên INT8 làm tăng VmHWM và chậm hơn trong benchmark G2).
"""

from __future__ import annotations

import gc
import math
import os
import re
import threading
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
from core.schema import ComponentNotReadyError, RetrievalDependencyError
from core.settings_loader import RERANK_ONNX_DIR_ENV, VALID_RERANK_MODES
from embedding.full_corpus import (
    DEFAULT_SENTENCEPIECE_FILE,
    encode_xlmr_pair_sentencepiece,
    locate_onnx_pair,
    read_omp_threads,
    validate_onnx_filename,
)

from reranking.cross_encoder import WARMUP_DOCUMENT, WARMUP_QUERY

DEFAULT_RERANK_ONNX_DIR = Path("/app/models/reranker")
DEFAULT_RERANK_ONNX_FILE = "reranker_int8_all_pc.onnx"
FALLBACK_RERANK_ONNX_FILES: tuple[str, ...] = (
    "reranker_int8_all_pc.onnx",
    "reranker_int8_gather_only.onnx",
    "reranker_fp32.onnx",
)
DEFAULT_RERANK_BATCH_SIZE = 8
DEFAULT_RERANK_MAX_LENGTH = 256
DEFAULT_RERANK_POOL = 12
DEFAULT_RERANK_TIMEOUT_S = 1.5

RERANK_ONNX_FILE_ENV = "HUE_RERANK_ONNX_FILE"

_COMPLEX_QUERY_RE = re.compile(
    r"(?:\bso sánh\b|\bkhác nhau\b|\bcó gì khác\b|\bnên chọn\b|\bhay là\b"
    r"|\btrong khi\b|\bkết hợp\b|\bnào\b[^?]{0,40}\bhơn\b"
    r"|\bnếu\b[^?]{0,60}\bthì\b|\bvừa\b[^?]{0,40}\bvừa\b)",
    re.IGNORECASE,
)


def should_rerank_query(query: str, mode: str, *, is_comparative: bool = False) -> bool:
    """Quyết định có chạy reranker cho `query` theo `rerank_mode` (`off` | `all` | `complex_only`)."""
    if mode == "off":
        return False
    if mode == "all":
        return True
    if mode != "complex_only":
        raise ValueError(f"Invalid rerank_mode: {mode!r} (expected one of {VALID_RERANK_MODES})")
    return bool(is_comparative or len(query.split()) >= 10 or _COMPLEX_QUERY_RE.search(query))


def find_onnx_rerank_paths(
    *,
    onnx_dir: str | Path | None = None,
    model_file: str | None = None,
) -> tuple[Path, Path]:
    """Tìm cặp `(model.onnx, sentencepiece.bpe.model)` cho reranker; thiếu ⇒ fail-closed `FileNotFoundError`."""
    raw_dir = str(onnx_dir).strip() if onnx_dir is not None else os.getenv(RERANK_ONNX_DIR_ENV, "").strip()
    base_dir = Path(raw_dir) if raw_dir else DEFAULT_RERANK_ONNX_DIR
    raw_file = (model_file if model_file is not None else os.getenv(RERANK_ONNX_FILE_ENV, "")).strip()
    if raw_file:
        candidates = (
            validate_onnx_filename(raw_file, env_var=RERANK_ONNX_FILE_ENV, default=DEFAULT_RERANK_ONNX_FILE),
        )
    else:
        candidates = FALLBACK_RERANK_ONNX_FILES

    for name in candidates:
        pair = locate_onnx_pair(base_dir, name)
        if pair is not None:
            return pair
    raise FileNotFoundError(
        f"ONNX reranker artifacts not found under {base_dir} "
        f"(checked {', '.join(candidates)} and {DEFAULT_SENTENCEPIECE_FILE})"
    )


def _extract_batch_logits(raw_output: Any, expected: int) -> list[float]:
    arr = np.asarray(raw_output, dtype=np.float32)
    if arr.ndim == 2 and arr.shape[1] == 1:
        arr = arr[:, 0]
    if arr.ndim != 1 or arr.shape[0] != expected:
        raise RetrievalDependencyError(
            f"ONNX reranker returned shape {tuple(arr.shape)}, expected ({expected},) or ({expected}, 1)"
        )
    values = [float(v) for v in arr.tolist()]
    if any(not math.isfinite(v) for v in values):
        raise RetrievalDependencyError("ONNX reranker returned a non-finite logit")
    return values


class OnnxCrossEncoderReranker:
    """Runner CPU `onnxruntime` + `sentencepiece` cho cross-encoder XLM-R (`HueRerank-Mini`)."""

    def __init__(
        self,
        model_path: str | Path,
        tokenizer_path: str | Path,
        *,
        intra_op_num_threads: int | None = None,
        batch_size: int = DEFAULT_RERANK_BATCH_SIZE,
        max_length: int = DEFAULT_RERANK_MAX_LENGTH,
        sort_by_length: bool = True,
    ) -> None:
        if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size < 1:
            raise ValueError(f"batch_size must be a positive integer, got {batch_size!r}")
        if isinstance(max_length, bool) or not isinstance(max_length, int) or max_length < 4:
            raise ValueError(f"max_length must be an integer >= 4, got {max_length!r}")
        self.model_path = Path(model_path)
        self.tokenizer_path = Path(tokenizer_path)
        self.intra_op_num_threads = read_omp_threads(intra_op_num_threads)
        self.batch_size = batch_size
        self.max_length = max_length
        self.sort_by_length = bool(sort_by_length)
        self._session: Any | None = None
        self._input_names: frozenset[str] = frozenset()
        self._output_name: str = "logits"
        self._sp: Any | None = None
        self._lock = threading.RLock()

    def load(self) -> OnnxCrossEncoderReranker:
        """Nạp `InferenceSession` TRƯỚC `SentencePieceProcessor` để không chồng đỉnh RAM protobuf tạm."""
        with self._lock:
            if self._session is not None and self._sp is not None:
                return self
            if not self.model_path.is_file():
                raise FileNotFoundError(f"ONNX reranker model file not found: {self.model_path}")
            if not self.tokenizer_path.is_file():
                raise FileNotFoundError(f"SentencePiece model file not found: {self.tokenizer_path}")

            import onnxruntime as ort
            import sentencepiece as spm

            opts = ort.SessionOptions()
            opts.intra_op_num_threads = self.intra_op_num_threads
            opts.inter_op_num_threads = 1
            opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            # Giữ BẬT: benchmark G2 trên `int8_all_pc` cho thấy tắt arena làm tăng VmHWM và chậm p50.
            opts.enable_cpu_mem_arena = True

            session = ort.InferenceSession(
                str(self.model_path), sess_options=opts, providers=["CPUExecutionProvider"]
            )
            input_names = frozenset(inp.name for inp in session.get_inputs())
            if not {"input_ids", "attention_mask"} <= input_names:
                raise ValueError(
                    f"ONNX reranker {self.model_path} missing required inputs; got {sorted(input_names)}"
                )
            outputs = session.get_outputs()
            out_info = next((o for o in outputs if o.name == "logits"), outputs[0] if outputs else None)
            if out_info is None:
                raise ValueError(f"ONNX reranker {self.model_path} defines no outputs")

            sp = spm.SentencePieceProcessor(model_file=str(self.tokenizer_path))
            self._session = session
            self._input_names = input_names
            self._output_name = out_info.name
            self._sp = sp
            return self

    def warm_up(self) -> float:
        """Nạp và chấm thử 1 cặp; bất kỳ lỗi nào ⇒ fail-closed `ComponentNotReadyError`."""
        try:
            self.load()
            return self.score_documents(WARMUP_QUERY, [WARMUP_DOCUMENT])[0]
        except ComponentNotReadyError:
            raise
        except Exception as exc:
            raise ComponentNotReadyError("ONNX reranker warm-up failed") from exc

    def score_documents(
        self,
        query: str,
        documents: Sequence[Any],
        *,
        timeout_s: float | None = None,
    ) -> list[float]:
        """Chấm danh sách tài liệu/chuỗi và trả điểm theo ĐÚNG thứ tự đầu vào (kể cả khi `sort_by_length=True`)."""
        if not documents:
            return []
        if timeout_s is not None and (
            isinstance(timeout_s, bool)
            or not isinstance(timeout_s, (int, float))
            or not math.isfinite(float(timeout_s))
            or timeout_s <= 0
        ):
            raise ValueError(f"timeout_s must be a finite positive number, got {timeout_s!r}")

        deadline = None if timeout_s is None else (time.perf_counter() + float(timeout_s))
        texts = [doc.text if hasattr(doc, "text") else str(doc) for doc in documents]
        if self.sort_by_length:
            order = sorted(range(len(texts)), key=lambda idx: (len(texts[idx]), idx))
        else:
            order = list(range(len(texts)))

        scores = [0.0] * len(texts)
        # Giữ `RLock` quanh suy luận khớp `OnnxE5Embedder`/`VisionCascade` (tránh oversubscribe 2 vCPU & race `close`).
        with self._lock:
            if self._session is None or self._sp is None:
                self.load()
            assert self._session is not None and self._sp is not None
            for start in range(0, len(order), self.batch_size):
                if deadline is not None and time.perf_counter() >= deadline:
                    raise TimeoutError("ONNX reranker timeout exceeded")
                batch_idx = order[start : start + self.batch_size]
                pairs = [(query, texts[i]) for i in batch_idx]
                input_ids, attention_mask = encode_xlmr_pair_sentencepiece(self._sp, pairs, self.max_length)
                feed: dict[str, np.ndarray] = {"input_ids": input_ids, "attention_mask": attention_mask}
                if "token_type_ids" in self._input_names:
                    feed["token_type_ids"] = np.zeros_like(input_ids, dtype=np.int64)
                batch_scores = _extract_batch_logits(self._session.run([self._output_name], feed)[0], len(batch_idx))
                for orig_i, val in zip(batch_idx, batch_scores):
                    scores[orig_i] = val

        if deadline is not None and time.perf_counter() > deadline:
            raise TimeoutError("ONNX reranker timeout exceeded")
        return scores

    def close(self) -> None:
        """Giải phóng session ONNX và tokenizer khỏi RAM."""
        with self._lock:
            self._session = None
            self._sp = None
            self._input_names = frozenset()
            gc.collect()
