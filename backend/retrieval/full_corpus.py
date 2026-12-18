"""Canonical Full-corpus retrieval module for Phase 5.

Implements typed result models, private technical trace, exact Python RRF,
strict readiness, dense/sparse retrieval treatments, and service composition.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
import hashlib
from itertools import zip_longest
import json
import logging
import math
import os
from pathlib import Path
import re
import time
import unicodedata
from typing import Any, Literal

from qdrant_client import QdrantClient, models

from core.schema import (
    ComponentNotReadyError,
    InvalidQueryError,
    RetrievalConfigurationError,
    RetrievalDependencyError,
    RetrievedDocument,
    domain_for_source,
    point_id_for_chunk_id,
    validate_chunk_id,
)
from core.settings_loader import load_settings
from embedding.full_corpus import (
    FullCorpusDenseRunner,
    OpenRouterDenseRunner,
    create_dense_runner,
)
from embedding.sparse import (
    SparseState,
    SparseVector,
    build_vocabulary_index,
    encode_sparse_document,
    encode_sparse_query,
    load_sparse_state,
)
from ingestion.full_corpus_pipeline import (
    SPARSE_STATE_PATH,
    FullCorpusCandidate,
    build_record_path,
    candidate_by_id,
)
from ingestion.source_state import (
    FULL_CORPUS_BUILD_SCHEMA,
    FULL_CORPUS_PAYLOAD_SCHEMA_V2,
    compute_corpus_state,
    discover_full_corpus_files,
    verify_full_corpus_record_freshness,
)
from reranking.onnx_reranker import (
    DEFAULT_RERANK_POOL,
    DEFAULT_RERANK_TIMEOUT_S,
    VALID_RERANK_MODES,
    OnnxCrossEncoderReranker,
    find_onnx_rerank_paths,
    should_rerank_query,
)
from vectorstore.qdrant import (
    client_from_settings,
    validate_full_corpus_collection_info,
)

logger = logging.getLogger(__name__)

RetrievalTreatment = Literal["dense_bm25_rrf", "native_hybrid_rrf"]
RerankerMode = Literal["none", "onnx_minilm"]
Classification = Literal["PASS", "REVIEW_REQUIRED", "FAIL"]

BACKEND_DIR = Path(__file__).resolve().parents[1]
MAX_COMPARATIVE_ENTITIES = 3
_PAYLOAD_FIELDS = (
    "search_text",
    "source",
    "title",
    "heading_path",
    "evidence_parts",
    "chunk_id",
    "domain",
)

_COMP_LEAD_SO_SANH = re.compile(
    r"^(?:hãy\s+)?so sánh\s+(?:giữa\s+)?(?P<body>.+?)(?:\s+về\s+(?P<aspect>.+?))?[\s\?\.!]*$",
    re.IGNORECASE,
)
_COMP_GIUA = re.compile(r"^giữa\s+(?P<ents>.+?)\s*,\s*(?P<tail>.+?)[\s\?\.!]*$", re.IGNORECASE)
_COMP_GIUA_CUE = re.compile(r"(?:khác|phân biệt|nào|so với|hơn)", re.IGNORECASE)
_COMP_GIUA_VE = re.compile(r"\bvề\s+(.+)$", re.IGNORECASE)
_COMP_GIUA_DEM = re.compile(r"^(?:hai|ba|các)\s+\S+\s+(?:này\s+)?", re.IGNORECASE)
_COMP_DIFF_CO = re.compile(
    r"^(?P<pre>[^,]{4,60}?,\s+)?(?P<e1>.+?)\s+có gì khác(?:\s+với)?\s+(?P<e2>.+?)(?:\s+về\s+(?P<aspect>.+?))?[\s\?\.!]*$",
    re.IGNORECASE,
)
_COMP_DIFF_NHU = re.compile(
    r"^(?P<pre>[^,]{4,60}?,\s+)?(?P<e1>.+?)\s+khác\s+(?P<e2>.+?)\s+"
    r"(?:như thế nào|thế nào|ra sao|ở điểm nào|ở những điểm nào)(?:\s+về\s+(?P<aspect>.+?))?[\s\?\.!]*$",
    re.IGNORECASE,
)
_COMP_KHAC_NHAU = re.compile(
    r"^(?P<body>.+?)\s+khác nhau(?:\s+(?:như thế nào|thế nào|ra sao|ở những điểm nào|ở điểm nào|gì))?"
    r"(?:\s+về\s+(?P<aspect>.+?))?[\s\?\.!]*$",
    re.IGNORECASE,
)
_COMP_NAO_HON = re.compile(
    r"^(?P<ents>.+?)\s*,\s*(?P<tail>[^,]*(?:nào|cái nào|lăng nào|quán nào|chùa nào|cầu nào|điểm nào)"
    r"[^,]*(?:hơn|nhanh hơn|lâu đời hơn|rẻ hơn|đắt hơn|gần hơn|dễ đi hơn)[^,]*)[\s\?\.!]*$",
    re.IGNORECASE,
)
_COMP_ENTITY_SEP = re.compile(r"\s+(?:và|với|vs\.?)\s+", re.IGNORECASE)
_COMP_PREFIX_LEAD = re.compile(r"^(?:Trước|Khi|Nếu|Đối với|Trong|Ở|Tại)\b", re.IGNORECASE)
_COMP_VIEC_LEAD = re.compile(r"^việc\s+(?:đi\s+tham quan\s+)?", re.IGNORECASE)
_COMP_KHAC_NHAU_WORD = re.compile(r"\bkhác nhau\b", re.IGNORECASE)


def _env_flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes")


@dataclass(frozen=True)
class RetrievalTrace:
    """Private technical trace explaining the execution of a retrieval request.

    Guaranteed not to contain query text, corpus excerpts, payload text,
    absolute filesystem paths, or sensitive credentials.
    """

    candidate_id: str
    collection_name: str
    retrieval_treatment: RetrievalTreatment
    reranker: RerankerMode
    counts: dict[str, int]
    timings_ms: dict[str, float]
    stages: dict[str, list[dict[str, Any]]]
    rerank_status: str
    anomalies: tuple[str, ...]
    classification: Classification


@dataclass(frozen=True)
class RetrievalResult:
    """Typed result of a full-corpus retrieval request."""

    documents: list[RetrievedDocument]
    trace: RetrievalTrace


def normalize_query(query: str) -> str:
    """Kiểm câu hỏi rỗng rồi chuẩn hóa NFC: kho và chỉ mục ở dạng NFC, câu NFD (tổ hợp dấu tách rời) làm hỏng cả dense
    lẫn BM25 (8.1 G1.4: MRR −0,204). Câu đã NFC giữ nguyên từng byte."""
    if not isinstance(query, str) or not query.strip():
        raise InvalidQueryError("Query must be non-empty and non-whitespace string")
    return unicodedata.normalize("NFC", query)


def _split_entity_list(raw: str) -> list[str]:
    """Tách danh sách thực thể mà không làm gãy dấu phẩy trong tên thương hiệu có ` - ` (vd `RÚ - COFFEE, BBQ, ...`)."""
    cleaned = raw.strip(" ,;")
    top_parts = [p.strip(" ,;") for p in _COMP_ENTITY_SEP.split(cleaned) if p.strip(" ,;")]
    out: list[str] = []
    for part in top_parts:
        if ", " in part and " - " not in part:
            sub = [s.strip() for s in part.split(", ") if s.strip()]
            if len(sub) >= 2 and all(len(s.split()) >= 2 and any(ch.islower() for ch in s) for s in sub):
                out.extend(sub)
                continue
        out.append(part)
    return list(dict.fromkeys(p for p in out if len(p) >= 2))


def _format_comparative_subs(entities: Sequence[str], cue: str, max_entities: int) -> tuple[str, ...]:
    if not (2 <= len(entities) <= max_entities):
        return ()
    tail = cue.strip()
    return tuple(f"{ent} {tail}".strip() for ent in entities)


def split_comparative_query(query: str, *, max_entities: int = MAX_COMPARATIVE_ENTITIES) -> tuple[str, ...]:
    """Bộ tách câu so sánh H3 (từ thực nghiệm R60): trả 2..`max_entities` truy vấn con giữ ngữ cảnh thuộc tính, ngược lại `()`."""
    q = unicodedata.normalize("NFC", query or "").strip()
    if not q or max_entities < 2:
        return ()

    m = _COMP_LEAD_SO_SANH.match(q)
    if m:
        return _format_comparative_subs(_split_entity_list(m.group("body")), m.group("aspect") or "", max_entities)

    m = _COMP_GIUA.match(q)
    if m:
        tail = m.group("tail").strip()
        if _COMP_GIUA_CUE.search(tail):
            m_ve = _COMP_GIUA_VE.search(tail)
            cue = m_ve.group(1) if m_ve else _COMP_GIUA_DEM.sub("", tail)
            return _format_comparative_subs(_split_entity_list(m.group("ents")), cue, max_entities)

    m_diff = (_COMP_DIFF_CO.match(q) or _COMP_DIFF_NHU.match(q)) if not _COMP_KHAC_NHAU_WORD.search(q) else None
    if m_diff:
        e1 = _COMP_VIEC_LEAD.sub("", m_diff.group("e1").strip(" ,"))
        e2 = m_diff.group("e2").strip(" ,")
        ents = list(dict.fromkeys(_split_entity_list(e1) + _split_entity_list(e2)))
        return _format_comparative_subs(ents, m_diff.group("aspect") or "", max_entities)

    m_kn = _COMP_KHAC_NHAU.match(q)
    if m_kn:
        body = m_kn.group("body").strip()
        if ", " in body:
            head, tail = body.split(", ", 1)
            if _COMP_ENTITY_SEP.search(tail) and _COMP_PREFIX_LEAD.match(head):
                body = tail.strip()
        return _format_comparative_subs(_split_entity_list(body), m_kn.group("aspect") or "", max_entities)

    m_nh = _COMP_NAO_HON.match(q)
    if m_nh:
        return _format_comparative_subs(_split_entity_list(m_nh.group("ents")), m_nh.group("tail"), max_entities)

    return ()


def round_robin_merge(
    doc_lists: Sequence[Sequence[RetrievedDocument]],
    *,
    limit: int = 10,
) -> list[RetrievedDocument]:
    """Gộp xen kẽ vòng tròn nhiều danh sách đoạn và khử trùng theo `chunk_id` (`doc.id`)."""
    if limit <= 0:
        raise ValueError("limit must be positive")
    seen: set[str] = set()
    merged: list[RetrievedDocument] = []
    for row in zip_longest(*doc_lists):
        for doc in row:
            if doc is None or doc.id in seen:
                continue
            seen.add(doc.id)
            merged.append(doc)
            if len(merged) >= limit:
                return merged
    return merged


def _server_rrf_query(rrf_k: int) -> models.FusionQuery | models.RrfQuery:
    """Qdrant `Fusion.RRF` cố định `k=2` (0-based = `k=1` 1-based); dùng `RrfQuery(k=rrf_k+1)` để khớp `1/(rrf_k+rank)`."""
    if rrf_k <= 0:
        raise ValueError("rrf_k must be positive")
    if rrf_k == 1:
        return models.FusionQuery(fusion=models.Fusion.RRF)
    return models.RrfQuery(rrf=models.Rrf(k=rrf_k + 1))


def reciprocal_rank_fusion(
    ranked_ids: Sequence[Sequence[str]],
    *,
    k: int = 60,
    limit: int = 30,
) -> list[tuple[str, float]]:
    """Deterministic Reciprocal Rank Fusion across ranked candidate branches.

    Formula: score(point_id) = sum(1.0 / (k + rank))
    - rank starts from 1 for each branch.
    - duplicates within a single branch are rejected.
    - tied scores break by ascending point ID string.
    - returns ordered list of (point_id, rrf_score) pairs up to `limit`.
    """
    if k <= 0:
        raise ValueError("k must be positive")
    if limit <= 0:
        raise ValueError("limit must be positive")

    scores: dict[str, float] = {}
    for branch in ranked_ids:
        seen: set[str] = set()
        for rank, point_id in enumerate(branch, start=1):
            if not isinstance(point_id, str) or not point_id.strip():
                raise ValueError(f"invalid point ID: {point_id!r}")
            if point_id in seen:
                raise ValueError(f"duplicate point ID within one branch: {point_id}")
            seen.add(point_id)
            scores[point_id] = scores.get(point_id, 0.0) + 1.0 / (k + rank)

    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:limit]


def rank_positive_bm25(scored_items: Sequence[tuple[str, float]]) -> list[str]:
    """Filter items with score > 0.0, sort descending by score, tie-break ascending by point_id."""
    positive = [(pid, float(score)) for pid, score in scored_items if score > 0.0]
    sorted_items = sorted(positive, key=lambda item: (-item[1], item[0]))
    return [pid for pid, _ in sorted_items]


def order_by_score_then_point_id(points: Sequence[Any]) -> list[Any]:
    """Sort Qdrant scored points descending by score, tie-break ascending by point_id.

    Qdrant không cam kết thứ tự giữa các điểm bằng điểm (đổi theo `limit` và trạng thái nội bộ, B12);
    phá hòa như `rank_positive_bm25` để nhánh sparse của `native_hybrid_rrf` tất định.
    """
    return sorted(points, key=lambda point: (-float(point.score), str(point.id)))


def compute_sparse_dot_product(query_vec: SparseVector, doc_vec: SparseVector) -> float:
    """Compute dot product between a query sparse vector and document sparse vector."""
    if not query_vec.indices or not doc_vec.indices:
        return 0.0
    q_indices = set(query_vec.indices)
    score = 0.0
    for idx, val in zip(doc_vec.indices, doc_vec.values):
        if idx in q_indices:
            score += val
    return float(score)


REQUIRED_PAYLOAD_FIELDS = frozenset(
    {
        "search_text",
        "source",
        "title",
        "heading_path",
        "evidence_parts",
        "chunk_id",
        "domain",
    }
)
REQUIRED_EVIDENCE_PART_FIELDS = frozenset({"role", "start", "end", "text"})
ALLOWED_EVIDENCE_ROLES = frozenset({"body", "header", "condition"})


def validate_point_payload(point_id: str, payload: Any) -> dict[str, Any]:
    """Validate that point payload is a dict with exact 7 expected fields and valid types.

    Fails closed with RetrievalDependencyError if malformed.
    """
    if not isinstance(payload, dict):
        raise RetrievalDependencyError(f"Point {point_id} payload must be a dict, got {type(payload).__name__}")

    keys = set(payload.keys())
    if keys != REQUIRED_PAYLOAD_FIELDS:
        missing = sorted(REQUIRED_PAYLOAD_FIELDS - keys)
        extra = sorted(keys - REQUIRED_PAYLOAD_FIELDS)
        msg_parts = []
        if missing:
            msg_parts.append(f"missing: {', '.join(missing)}")
        if extra:
            msg_parts.append(f"extra: {', '.join(extra)}")
        raise RetrievalDependencyError(f"Point {point_id} payload fields mismatch: {'; '.join(msg_parts)}")

    if not isinstance(payload["search_text"], str) or not payload["search_text"].strip():
        raise RetrievalDependencyError(f"Point {point_id} search_text must be non-empty string")
    if not isinstance(payload["source"], str) or not payload["source"].strip():
        raise RetrievalDependencyError(f"Point {point_id} source must be non-empty string")
    if not isinstance(payload["title"], str):
        raise RetrievalDependencyError(f"Point {point_id} title must be string")
    if not isinstance(payload["heading_path"], list) or not all(isinstance(x, str) for x in payload["heading_path"]):
        raise RetrievalDependencyError(f"Point {point_id} heading_path must be list of strings")
    if not isinstance(payload["evidence_parts"], list):
        raise RetrievalDependencyError(f"Point {point_id} evidence_parts must be list")

    source = payload["source"]
    chunk_id = payload["chunk_id"]
    domain = payload["domain"]

    try:
        validate_chunk_id(source, chunk_id)
    except Exception:
        raise RetrievalDependencyError(f"Point {point_id} has invalid chunk identity relation") from None

    try:
        expected_point_id = point_id_for_chunk_id(chunk_id)
    except Exception:
        raise RetrievalDependencyError(f"Point {point_id} cannot compute point ID from chunk identity") from None

    if str(expected_point_id) != str(point_id):
        raise RetrievalDependencyError(f"Point {point_id} chunk identity does not match point ID")

    try:
        expected_domain = domain_for_source(source)
    except Exception:
        raise RetrievalDependencyError(f"Point {point_id} has invalid source for domain derivation") from None

    if domain != expected_domain:
        raise RetrievalDependencyError(f"Point {point_id} has domain mismatch")

    for idx, part in enumerate(payload["evidence_parts"]):
        if not isinstance(part, dict):
            raise RetrievalDependencyError(f"Point {point_id} evidence_parts[{idx}] must be dict")
        part_keys = set(part.keys())
        if part_keys != REQUIRED_EVIDENCE_PART_FIELDS:
            missing_parts = sorted(REQUIRED_EVIDENCE_PART_FIELDS - part_keys)
            extra_parts = sorted(part_keys - REQUIRED_EVIDENCE_PART_FIELDS)
            msg_parts = []
            if missing_parts:
                msg_parts.append(f"missing: {', '.join(missing_parts)}")
            if extra_parts:
                msg_parts.append(f"extra: {', '.join(extra_parts)}")
            raise RetrievalDependencyError(f"Point {point_id} evidence_parts[{idx}] fields mismatch: {'; '.join(msg_parts)}")

        role = part["role"]
        if not isinstance(role, str) or role not in ALLOWED_EVIDENCE_ROLES:
            raise RetrievalDependencyError(f"Point {point_id} evidence_parts[{idx}] invalid role")

        text = part["text"]
        if not isinstance(text, str):
            raise RetrievalDependencyError(f"Point {point_id} evidence_parts[{idx}] text must be string")

        start = part["start"]
        end = part["end"]
        if (
            type(start) is not int
            or type(end) is not int
            or start < 0
            or end < start
        ):
            raise RetrievalDependencyError(f"Point {point_id} evidence_parts[{idx}] invalid start/end offsets")

    return payload


def format_stage_entry(
    point_id: str,
    payload: Mapping[str, Any],
    rank: int,
    score: float,
) -> dict[str, Any]:
    """Format an allowlisted stage row for technical trace.

    Contains only point_id, chunk_id, domain, rank, score.
    """
    return {
        "point_id": str(point_id),
        "chunk_id": payload["chunk_id"],
        "domain": payload["domain"],
        "rank": rank,
        "score": float(score),
    }


def build_retrieved_document(
    payload: Mapping[str, Any],
    final_score: float,
) -> RetrievedDocument:
    """Build canonical RetrievedDocument with logical chunk_id and 5 metadata fields."""
    return RetrievedDocument(
        id=payload["chunk_id"],
        score=float(final_score),
        text=payload["search_text"],
        metadata={
            "source": payload["source"],
            "title": payload["title"],
            "heading_path": list(payload.get("heading_path", [])),
            "evidence_parts": list(payload.get("evidence_parts", [])),
            "domain": payload["domain"],
        },
    )


def assemble_final_documents(
    candidate_docs: Mapping[str, Any],
    ranked_point_ids_and_scores: Sequence[tuple[str, float]],
) -> list[RetrievedDocument]:
    """Assemble final RetrievedDocument list up to limit using validated candidate doc payloads."""
    documents: list[RetrievedDocument] = []
    for pid, score in ranked_point_ids_and_scores:
        pt = candidate_docs[pid]
        documents.append(build_retrieved_document(pt.payload, score))
    return documents


def validate_full_corpus_build_record(
    record_data: Mapping[str, Any],
    candidate: FullCorpusCandidate,
    current_sources: Mapping[str, str],
) -> None:
    """Kiểm build record khớp candidate, schema Qdrant và corpus hiện tại (freshness).

    Fails closed with ComponentNotReadyError.
    """
    if record_data.get("status") != "complete":
        raise ComponentNotReadyError(f"Build record status is not complete: {record_data.get('status')}")
    if record_data.get("representation") != "A":
        raise ComponentNotReadyError(f"Build record representation is not A: {record_data.get('representation')}")
    if record_data.get("schema_version") != FULL_CORPUS_BUILD_SCHEMA:
        raise ComponentNotReadyError(
            f"Build record schema_version invalid: {record_data.get('schema_version')}, expected {FULL_CORPUS_BUILD_SCHEMA}"
        )
    if record_data.get("collection_name") != candidate.collection_name:
        raise ComponentNotReadyError(
            f"Build record collection_name mismatch: {record_data.get('collection_name')}, expected {candidate.collection_name}"
        )

    qdrant_info = record_data.get("qdrant", {})
    if not isinstance(qdrant_info, dict):
        raise ComponentNotReadyError("Build record missing qdrant info dictionary")
    if qdrant_info.get("payload_schema_version") != FULL_CORPUS_PAYLOAD_SCHEMA_V2:
        raise ComponentNotReadyError(
            f"Build record payload_schema_version invalid: {qdrant_info.get('payload_schema_version')}, expected {FULL_CORPUS_PAYLOAD_SCHEMA_V2}"
        )
    if qdrant_info.get("dense_vector_name") != "dense":
        raise ComponentNotReadyError(
            f"Build record qdrant dense_vector_name invalid: {qdrant_info.get('dense_vector_name')}, expected 'dense'"
        )
    if qdrant_info.get("sparse_vector_name") != "sparse":
        raise ComponentNotReadyError(
            f"Build record qdrant sparse_vector_name invalid: {qdrant_info.get('sparse_vector_name')}, expected 'sparse'"
        )
    if qdrant_info.get("distance") != "cosine":
        raise ComponentNotReadyError(
            f"Build record qdrant distance invalid: {qdrant_info.get('distance')}, expected 'cosine'"
        )

    corpus_info = record_data.get("corpus", {})
    if qdrant_info.get("point_count") != corpus_info.get("chunk_count"):
        raise ComponentNotReadyError(
            f"Build record qdrant point_count invalid: {qdrant_info.get('point_count')}, expected corpus chunk_count {corpus_info.get('chunk_count')}"
        )

    dense_info = record_data.get("dense", {})
    if dense_info.get("candidate_id") != candidate.candidate_id:
        raise ComponentNotReadyError(f"Dense candidate_id mismatch: {dense_info.get('candidate_id')}")
    if dense_info.get("dimension") != candidate.dense_spec.dimension:
        raise ComponentNotReadyError(f"Dense dimension mismatch: {dense_info.get('dimension')}")
    if dense_info.get("model_id") != candidate.dense_spec.model_id:
        raise ComponentNotReadyError(f"Dense model_id mismatch: {dense_info.get('model_id')}")
    if dense_info.get("revision") != candidate.dense_spec.revision:
        raise ComponentNotReadyError(f"Dense revision mismatch: {dense_info.get('revision')}")

    sparse_info = record_data.get("sparse", {})
    if sparse_info.get("schema_version") != "phase_3_sparse_state:v1":
        raise ComponentNotReadyError(f"Sparse schema_version mismatch: {sparse_info.get('schema_version')}")

    fresh, _ = verify_full_corpus_record_freshness(current_sources, record_data)
    if not fresh:
        raise ComponentNotReadyError("Full-corpus source state is stale")


class FullCorpusRetrievalService:
    """Canonical Full-corpus retrieval service: dense + BM25 -> RRF -> top 10, no reranking."""

    def __init__(
        self,
        candidate: FullCorpusCandidate,
        retrieval_treatment: RetrievalTreatment,
        reranker: RerankerMode,
        dense_runner: FullCorpusDenseRunner | OpenRouterDenseRunner,
        sparse_state: SparseState,
        vocabulary_index: dict[str, int],
        client: QdrantClient,
        *,
        candidate_pool: int = 30,
        rrf_k: int = 60,
        search_params: models.SearchParams | None = None,
        server_side_rrf: bool = False,
        comparative_split: bool = False,
        batch_embed: bool = False,
        reranker_runner: Any | None = None,
        rerank_pool: int = DEFAULT_RERANK_POOL,
        rerank_mode: str = "off",
        rerank_timeout_s: float = DEFAULT_RERANK_TIMEOUT_S,
    ) -> None:
        # candidate_pool / rrf_k / search_params: chỉ để harness Phase 8.1 thử; mặc định = runtime.
        # server_side_rrf / comparative_split / batch_embed (A3): mặc định TẮT để giữ hành vi cũ giống byte.
        # candidate_pool là số ứng viên mỗi nhánh Qdrant và số giữ lại sau RRF (runtime: 30 và 30).
        # search_params=None giữ HNSW mặc định; models.SearchParams(exact=True) để so với tìm chính xác.
        if rerank_mode not in VALID_RERANK_MODES:
            raise RetrievalConfigurationError(f"Unsupported rerank_mode: {rerank_mode!r}")
        if isinstance(rerank_pool, bool) or not isinstance(rerank_pool, int) or rerank_pool < 1:
            raise RetrievalConfigurationError(f"rerank_pool must be a positive integer, got {rerank_pool!r}")
        if (
            isinstance(rerank_timeout_s, bool)
            or not isinstance(rerank_timeout_s, (int, float))
            or not math.isfinite(float(rerank_timeout_s))
            or rerank_timeout_s <= 0
        ):
            raise RetrievalConfigurationError(f"rerank_timeout_s must be finite positive, got {rerank_timeout_s!r}")
        self.candidate = candidate
        self.retrieval_treatment = retrieval_treatment
        self.reranker = reranker
        self.dense_runner = dense_runner
        self.sparse_state = sparse_state
        self.vocabulary_index = vocabulary_index
        self.client = client
        self.candidate_pool = candidate_pool
        self.rrf_k = rrf_k
        self.search_params = search_params
        self.server_side_rrf = bool(server_side_rrf)
        self.comparative_split = bool(comparative_split)
        self.batch_embed = bool(batch_embed)
        self.reranker_runner = reranker_runner
        self.rerank_pool = rerank_pool
        self.rerank_mode = rerank_mode
        self.rerank_timeout_s = float(rerank_timeout_s)

    @property
    def _rerank_active(self) -> bool:
        return self.reranker_runner is not None and self.rerank_mode != "off"

    def _rerank_documents(
        self,
        query: str,
        documents: list[RetrievedDocument],
        *,
        limit: int = 10,
        is_comparative: bool = False,
    ) -> tuple[list[RetrievedDocument], float, str, bool]:
        """Rerank tối đa `rerank_pool` đoạn đầu bằng runner ONNX; lỗi/timeout runtime ⇒ fail-open giữ thứ tự RRF."""
        if not self._rerank_active:
            return documents[:limit], 0.0, "not_applicable", False
        if not should_rerank_query(query, self.rerank_mode, is_comparative=is_comparative):
            return documents[:limit], 0.0, "skipped_mode", False
        if len(documents) <= 1:
            return documents[:limit], 0.0, "skipped_too_few", False
        pool = min(self.rerank_pool, len(documents))
        head, tail = documents[:pool], documents[pool:]
        t_rr = time.perf_counter()
        try:
            assert self.reranker_runner is not None
            scores = self.reranker_runner.score_documents(query, head, timeout_s=self.rerank_timeout_s)
            if len(scores) != len(head) or any(not math.isfinite(float(s)) for s in scores):
                raise RetrievalDependencyError("Reranker returned invalid score list")
        except TimeoutError:
            rr_ms = round((time.perf_counter() - t_rr) * 1000.0, 3)
            logger.warning("rerank_fallback_rrf reason=timeout n_docs=%d ms=%.1f", len(head), rr_ms)
            return documents[:limit], rr_ms, "timeout_fallback_rrf", False
        except Exception as exc:
            rr_ms = round((time.perf_counter() - t_rr) * 1000.0, 3)
            logger.warning("rerank_fallback_rrf reason=%s n_docs=%d ms=%.1f", type(exc).__name__, len(head), rr_ms)
            return documents[:limit], rr_ms, "fallback_rrf", False
        rr_ms = round((time.perf_counter() - t_rr) * 1000.0, 3)
        ranked = sorted(enumerate(zip(head, scores)), key=lambda item: (-float(item[1][1]), item[0], item[1][0].id))
        reranked_head = [replace(doc, score=float(score)) for _, (doc, score) in ranked]
        return (reranked_head + tail)[:limit], rr_ms, "ok", True

    def _finalize_ranked_documents(
        self,
        query: str,
        candidate_docs: Mapping[str, Any],
        fused_pairs: Sequence[tuple[str, float]],
        *,
        apply_rerank: bool = True,
        doc_limit: int = 10,
    ) -> tuple[list[RetrievedDocument], float, str, bool]:
        """Helper duy nhất cho cả 2 nhánh 1-RPC và 2-RPC: ghép đoạn, rerank (nếu bật) và cắt `doc_limit`."""
        if apply_rerank and self._rerank_active:
            pool_limit = max(doc_limit, self.rerank_pool)
            assembled = assemble_final_documents(candidate_docs, fused_pairs[:pool_limit])
            return self._rerank_documents(query, assembled, limit=doc_limit)
        return assemble_final_documents(candidate_docs, fused_pairs[:doc_limit]), 0.0, "not_applicable", False

    def _search_native_prefetch_rrf(
        self,
        query: str,
        *,
        dense_vec: list[float] | None,
        embed_ms: float | None,
        t0: float,
        apply_rerank: bool = True,
        doc_limit: int = 10,
    ) -> RetrievalResult:
        """Gộp dense + sparse bằng 1 RPC `query_points(prefetch=..., query=RrfQuery|FusionQuery)` phía Qdrant."""
        anomalies: list[str] = []
        if dense_vec is None:
            t_emb = time.perf_counter()
            try:
                dense_vec = self.dense_runner.embed_queries([query])[0]
            except Exception as exc:
                raise RetrievalDependencyError("Dense query embedding failed") from exc
            dense_embed_ms = (time.perf_counter() - t_emb) * 1000.0
            pre_embed_ms = 0.0
        else:
            dense_embed_ms = 0.0 if embed_ms is None else float(embed_ms)
            pre_embed_ms = dense_embed_ms

        sparse_q = encode_sparse_query(query, self.sparse_state)
        prefetches = [
            models.Prefetch(
                query=dense_vec,
                using="dense",
                limit=self.candidate_pool,
                params=self.search_params,
            )
        ]
        if sparse_q.indices:
            prefetches.append(
                models.Prefetch(
                    query=models.SparseVector(indices=list(sparse_q.indices), values=list(sparse_q.values)),
                    using="sparse",
                    limit=self.candidate_pool,
                    params=self.search_params,
                )
            )
        else:
            anomalies.append("sparse_query_no_vocabulary_tokens")

        t_rpc = time.perf_counter()
        try:
            response = self.client.query_points(
                collection_name=self.candidate.collection_name,
                prefetch=prefetches,
                query=_server_rrf_query(self.rrf_k),
                limit=self.candidate_pool,
                with_payload=list(_PAYLOAD_FIELDS),
                with_vectors=False,
            )
        except Exception as exc:
            raise RetrievalDependencyError("Qdrant native hybrid query failed") from exc
        rpc_ms = round((time.perf_counter() - t_rpc) * 1000.0, 3)

        fused_points = order_by_score_then_point_id(response.points)
        candidate_docs: dict[str, Any] = {}
        fused_pairs: list[tuple[str, float]] = []
        rrf_stage: list[dict[str, Any]] = []
        for rank, point in enumerate(fused_points, start=1):
            pid = str(point.id)
            score = float(point.score)
            if not math.isfinite(score):
                raise RetrievalDependencyError(f"Non-finite RRF score: {score}")
            if pid in candidate_docs:
                raise RetrievalDependencyError(f"Duplicate point ID in hybrid results: {pid}")
            validate_point_payload(pid, point.payload)
            candidate_docs[pid] = point
            fused_pairs.append((pid, score))
            rrf_stage.append(format_stage_entry(point_id=pid, payload=point.payload, rank=rank, score=round(score, 6)))

        if not fused_pairs:
            anomalies.append("dense_zero_hits" if not sparse_q.indices else "hybrid_zero_hits")

        documents, rerank_ms, rerank_status, rerank_applied = self._finalize_ranked_documents(
            query, candidate_docs, fused_pairs, apply_rerank=apply_rerank, doc_limit=doc_limit
        )
        counts = {
            "sparse_in_vocab": len(sparse_q.indices),
            "rrf_pre_rerank": len(fused_pairs),
            "final": len(documents),
            "rerank_applied": int(rerank_applied),
        }
        timings = {
            "dense_ms": round(dense_embed_ms, 3),
            "treatment_ms": 0.0,
            "rrf_ms": rpc_ms,
            "rerank_ms": rerank_ms,
            "total_ms": round((time.perf_counter() - t0) * 1000.0 + pre_embed_ms, 3),
        }
        stages: dict[str, list[dict[str, Any]]] = {"dense": [], "sparse": [], "rrf": rrf_stage}
        if rerank_applied:
            stages["rerank"] = _format_rerank_stage(documents)
        sorted_anomalies = tuple(sorted(set(anomalies)))
        trace = RetrievalTrace(
            candidate_id=self.candidate.candidate_id,
            collection_name=self.candidate.collection_name,
            retrieval_treatment=self.retrieval_treatment,
            reranker=self.reranker,
            counts=counts,
            timings_ms=timings,
            stages=stages,
            rerank_status=rerank_status,
            anomalies=sorted_anomalies,
            classification="REVIEW_REQUIRED" if sorted_anomalies else "PASS",
        )
        return RetrievalResult(documents=documents, trace=trace)

    def _combine_comparative_results(
        self, results: Sequence[RetrievalResult], *, query: str | None = None
    ) -> RetrievalResult:
        final_limit = min(10, self.candidate_pool)
        run_rerank = self._rerank_active and query is not None
        merge_limit = max(final_limit, min(self.rerank_pool, self.candidate_pool)) if run_rerank else final_limit
        docs = round_robin_merge([r.documents for r in results], limit=merge_limit)
        if run_rerank and query is not None:
            docs, rerank_ms, rerank_status, rerank_applied = self._rerank_documents(
                query, docs, limit=final_limit, is_comparative=True
            )
        else:
            rerank_ms, rerank_status, rerank_applied = 0.0, "not_applicable", False
        timings = {
            key: round(sum(r.trace.timings_ms.get(key, 0.0) for r in results), 3)
            for key in results[0].trace.timings_ms
        }
        timings["rerank_ms"] = rerank_ms
        if rerank_ms:
            timings["total_ms"] = round(timings.get("total_ms", 0.0) + rerank_ms, 3)
        counts = {
            **results[0].trace.counts,
            "n_queries": len(results),
            "final": len(docs),
            "comparative_split": 1,
            "rerank_applied": int(rerank_applied),
        }
        stages = dict(results[0].trace.stages)
        if rerank_applied:
            stages["rerank"] = _format_rerank_stage(docs)
        anomalies = tuple(sorted({a for r in results for a in r.trace.anomalies}))
        trace = replace(
            results[0].trace,
            timings_ms=timings,
            counts=counts,
            stages=stages,
            rerank_status=rerank_status,
            anomalies=anomalies,
            classification="REVIEW_REQUIRED" if anomalies else "PASS",
        )
        return RetrievalResult(documents=docs, trace=trace)

    def _run_flat_queries(
        self,
        normalized: Sequence[str],
        *,
        use_batch: bool,
        rerank_flags: Sequence[bool] | None = None,
        doc_limits: Sequence[int] | None = None,
    ) -> list[RetrievalResult]:
        flags = rerank_flags if rerank_flags is not None else (True,) * len(normalized)
        limits = doc_limits if doc_limits is not None else (10,) * len(normalized)
        if use_batch and len(normalized) > 1:
            t_emb = time.perf_counter()
            try:
                vectors = self.dense_runner.embed_queries(list(normalized))
            except Exception as exc:
                raise RetrievalDependencyError("Dense query embedding failed") from exc
            if len(vectors) != len(normalized):
                raise RetrievalDependencyError("Dense query embedding count mismatch")
            per_query_ms = (time.perf_counter() - t_emb) * 1000.0 / len(normalized)
            return [
                self._search_single(query, dense_vec=vec, embed_ms=per_query_ms, apply_rerank=flag, doc_limit=lim)
                for query, vec, flag, lim in zip(normalized, vectors, flags, limits)
            ]
        return [
            self._search_single(query, apply_rerank=flag, doc_limit=lim)
            for query, flag, lim in zip(normalized, flags, limits)
        ]

    def search(self, query: str) -> RetrievalResult:
        normalized = normalize_query(query)
        if self.comparative_split:
            subqueries = split_comparative_query(normalized)
            if len(subqueries) >= 2:
                sub_limit = self.candidate_pool if self._rerank_active else 10
                return self._combine_comparative_results(
                    self._run_flat_queries(
                        subqueries,
                        use_batch=self.batch_embed,
                        rerank_flags=(False,) * len(subqueries),
                        doc_limits=(sub_limit,) * len(subqueries),
                    ),
                    query=normalized,
                )
        return self._search_single(normalized)

    def _search_single(
        self,
        query: str,
        *,
        dense_vec: list[float] | None = None,
        embed_ms: float | None = None,
        apply_rerank: bool = True,
        doc_limit: int = 10,
    ) -> RetrievalResult:
        query = normalize_query(query)
        t0 = time.perf_counter()
        if self.retrieval_treatment == "native_hybrid_rrf" and self.server_side_rrf:
            return self._search_native_prefetch_rrf(
                query, dense_vec=dense_vec, embed_ms=embed_ms, t0=t0, apply_rerank=apply_rerank, doc_limit=doc_limit
            )

        timings: dict[str, float] = {}
        counts: dict[str, int] = {}
        stages: dict[str, list[dict[str, Any]]] = {}
        anomalies: list[str] = []

        # 1. Dense query
        t_dense_start = time.perf_counter()
        extra_embed_ms = 0.0
        if dense_vec is None:
            try:
                dense_vec = self.dense_runner.embed_queries([query])[0]
            except Exception as exc:
                raise RetrievalDependencyError("Dense query embedding failed") from exc
        elif embed_ms is not None:
            extra_embed_ms = float(embed_ms)

        try:
            dense_response = self.client.query_points(
                collection_name=self.candidate.collection_name,
                query=dense_vec,
                using="dense",
                limit=self.candidate_pool,
                search_params=self.search_params,
                with_payload=[
                    "search_text",
                    "source",
                    "title",
                    "heading_path",
                    "evidence_parts",
                    "chunk_id",
                    "domain",
                ],
                with_vectors=False,
            )
        except Exception as exc:
            raise RetrievalDependencyError("Qdrant dense query failed") from exc

        t_dense_end = time.perf_counter()
        timings["dense_ms"] = round((t_dense_end - t_dense_start) * 1000.0 + extra_embed_ms, 3)
        dense_points = dense_response.points
        counts["dense"] = len(dense_points)

        dense_stage: list[dict[str, Any]] = []
        dense_ranked_ids: list[str] = []
        candidate_docs: dict[str, Any] = {}

        for rank, p in enumerate(dense_points, start=1):
            pid = str(p.id)
            score = float(p.score)
            if not math.isfinite(score):
                raise RetrievalDependencyError(f"Non-finite dense score: {score}")
            if pid in candidate_docs:
                raise RetrievalDependencyError(f"Duplicate point ID in dense results: {pid}")
            validate_point_payload(pid, p.payload)
            candidate_docs[pid] = p
            dense_ranked_ids.append(pid)
            dense_stage.append(format_stage_entry(point_id=pid, payload=p.payload, rank=rank, score=score))

        stages["dense"] = dense_stage
        if len(dense_ranked_ids) == 0:
            anomalies.append("dense_zero_hits")

        # 2. Retrieval treatment
        if self.retrieval_treatment == "dense_bm25_rrf":
            t_bm25_start = time.perf_counter()
            sparse_q = encode_sparse_query(query, self.sparse_state)
            counts["sparse_in_vocab"] = len(sparse_q.indices)
            if len(sparse_q.indices) == 0:
                anomalies.append("sparse_query_no_vocabulary_tokens")

            bm25_scores: list[tuple[str, float]] = []
            for pid in dense_ranked_ids:
                text = candidate_docs[pid].payload["search_text"]
                doc_sparse = encode_sparse_document(text, self.sparse_state, self.vocabulary_index)
                score = compute_sparse_dot_product(sparse_q, doc_sparse)
                if not math.isfinite(score):
                    raise RetrievalDependencyError(f"Non-finite BM25 score: {score}")
                bm25_scores.append((pid, score))

            bm25_ranked_ids = rank_positive_bm25(bm25_scores)
            counts["bm25"] = len(bm25_ranked_ids)
            if len(dense_ranked_ids) > 0 and len(bm25_ranked_ids) == 0:
                anomalies.append("bm25_zero_matches")

            bm25_scores_map = dict(bm25_scores)
            bm25_stage = [
                format_stage_entry(
                    point_id=pid,
                    payload=candidate_docs[pid].payload,
                    rank=rank,
                    score=bm25_scores_map[pid],
                )
                for rank, pid in enumerate(bm25_ranked_ids, start=1)
            ]
            stages["bm25"] = bm25_stage
            t_bm25_end = time.perf_counter()
            timings["treatment_ms"] = round((t_bm25_end - t_bm25_start) * 1000.0, 3)

            branches = [dense_ranked_ids]
            if bm25_ranked_ids:
                branches.append(bm25_ranked_ids)

        elif self.retrieval_treatment == "native_hybrid_rrf":
            t_sparse_start = time.perf_counter()
            sparse_q = encode_sparse_query(query, self.sparse_state)
            counts["sparse_in_vocab"] = len(sparse_q.indices)
            sparse_points = []
            if len(sparse_q.indices) == 0:
                anomalies.append("sparse_query_no_vocabulary_tokens")
            else:
                try:
                    sparse_response = self.client.query_points(
                        collection_name=self.candidate.collection_name,
                        query=models.SparseVector(
                            indices=list(sparse_q.indices),
                            values=list(sparse_q.values),
                        ),
                        using="sparse",
                        limit=self.candidate_pool,
                        search_params=self.search_params,
                        with_payload=[
                            "search_text",
                            "source",
                            "title",
                            "heading_path",
                            "evidence_parts",
                            "chunk_id",
                            "domain",
                        ],
                        with_vectors=False,
                    )
                    sparse_points = order_by_score_then_point_id(sparse_response.points)
                except Exception as exc:
                    raise RetrievalDependencyError("Qdrant sparse query failed") from exc

            counts["sparse"] = len(sparse_points)
            if len(sparse_q.indices) > 0 and len(sparse_points) == 0:
                anomalies.append("sparse_zero_hits")

            sparse_stage: list[dict[str, Any]] = []
            sparse_ranked_ids: list[str] = []
            for rank, p in enumerate(sparse_points, start=1):
                pid = str(p.id)
                score = float(p.score)
                if not math.isfinite(score):
                    raise RetrievalDependencyError(f"Non-finite sparse score: {score}")
                if pid in sparse_ranked_ids:
                    raise RetrievalDependencyError(f"Duplicate point ID in sparse results: {pid}")
                validate_point_payload(pid, p.payload)
                if pid not in candidate_docs:
                    candidate_docs[pid] = p
                sparse_ranked_ids.append(pid)
                sparse_stage.append(format_stage_entry(point_id=pid, payload=p.payload, rank=rank, score=score))

            stages["sparse"] = sparse_stage
            t_sparse_end = time.perf_counter()
            timings["treatment_ms"] = round((t_sparse_end - t_sparse_start) * 1000.0, 3)

            branches = [dense_ranked_ids]
            if sparse_ranked_ids:
                branches.append(sparse_ranked_ids)
        else:
            raise RetrievalConfigurationError(f"Unknown retrieval treatment: {self.retrieval_treatment}")

        # 3. RRF fusion
        t_rrf_start = time.perf_counter()
        fused = reciprocal_rank_fusion(branches, k=self.rrf_k, limit=self.candidate_pool)
        counts["rrf_pre_rerank"] = len(fused)
        stages["rrf"] = [
            format_stage_entry(
                point_id=pid,
                payload=candidate_docs[pid].payload,
                rank=rank,
                score=round(score, 6),
            )
            for rank, (pid, score) in enumerate(fused, start=1)
        ]
        t_rrf_end = time.perf_counter()
        timings["rrf_ms"] = round((t_rrf_end - t_rrf_start) * 1000.0, 3)

        # 4. Rerank (nếu bật) và cắt `doc_limit` qua helper dùng chung với nhánh 1-RPC.
        documents, rerank_ms, rerank_status, rerank_applied = self._finalize_ranked_documents(
            query, candidate_docs, fused, apply_rerank=apply_rerank, doc_limit=doc_limit
        )
        timings["rerank_ms"] = rerank_ms
        counts["rerank_applied"] = int(rerank_applied)
        if rerank_applied:
            stages["rerank"] = _format_rerank_stage(documents)

        counts["final"] = len(documents)
        t_total_end = time.perf_counter()
        timings["total_ms"] = round((t_total_end - t0) * 1000.0 + extra_embed_ms, 3)

        classification: Classification = "REVIEW_REQUIRED" if anomalies else "PASS"

        trace = RetrievalTrace(
            candidate_id=self.candidate.candidate_id,
            collection_name=self.candidate.collection_name,
            retrieval_treatment=self.retrieval_treatment,
            reranker=self.reranker,
            counts=counts,
            timings_ms=timings,
            stages=stages,
            rerank_status=rerank_status,
            anomalies=tuple(sorted(set(anomalies))),
            classification=classification,
        )
        return RetrievalResult(documents=documents, trace=trace)

    def lay_doan(self, chunk_ids: Sequence[str]) -> dict[str, RetrievedDocument]:
        """Lấy đoạn theo mã `chunk_id` bằng `client.retrieve` qua UUID5 O(1) — mã không có trong chỉ mục ⇒ vắng trong kết quả.
        Dùng cho cột "đoạn mô tả" chọn sẵn của bảng điểm lịch ("Lên kế hoạch" bản 2)."""
        ids = sorted(set(chunk_ids))
        if not ids:
            return {}
        point_ids = [point_id_for_chunk_id(cid) for cid in ids]
        try:
            points = self.client.retrieve(
                collection_name=self.candidate.collection_name,
                ids=point_ids,
                with_payload=True,
                with_vectors=False,
            )
        except Exception as exc:
            raise RetrievalDependencyError(f"Qdrant lookup by chunk_id failed: {type(exc).__name__}") from exc
        out = {}
        for p in points:
            payload = validate_point_payload(str(p.id), p.payload)
            out[payload["chunk_id"]] = build_retrieved_document(payload, 0.0)
        return out

    def doan_cua_bai(self, source: str) -> list[RetrievedDocument]:
        """Mọi đoạn của MỘT bài, theo thứ tự trong bài (số sau dấu # của `chunk_id`) — đọc Qdrant, lọc payload `source`; không tìm, không điểm số. Bài không có
        trong chỉ mục ⇒ danh sách rỗng. Dùng cho sổ tay chuyến đi (công tắc `so_tay`): bằng chứng của một điểm lấy từ chính bài của điểm đó."""
        points, vi_tri = [], None
        try:
            while True:
                lo, vi_tri = self.client.scroll(
                    collection_name=self.candidate.collection_name,
                    scroll_filter=models.Filter(must=[models.FieldCondition(key="source", match=models.MatchValue(value=source))]),
                    limit=256, offset=vi_tri, with_payload=True, with_vectors=False,
                )
                points.extend(lo)
                if vi_tri is None:
                    break
        except Exception as exc:
            raise RetrievalDependencyError(f"Qdrant lookup by source failed: {type(exc).__name__}") from exc
        doan = []
        for p in points:
            payload = validate_point_payload(str(p.id), p.payload)
            doan.append((validate_chunk_id(payload["source"], payload["chunk_id"]), build_retrieved_document(payload, 0.0)))
        return [d for _, d in sorted(doan, key=lambda cap: cap[0])]

    def search_batch(
        self,
        queries: Sequence[str],
        *,
        batch_embed: bool | None = None,
        apply_comparative_split: bool = True,
    ) -> list[RetrievalResult]:
        """Tìm danh sách câu hỏi riêng lẻ; gom 1 lần `embed_queries` khi `batch_embed=True` và giữ nguyên tách so sánh `H3`."""
        normalized = [normalize_query(query) for query in queries]
        if not normalized:
            return []
        use_batch = self.batch_embed if batch_embed is None else bool(batch_embed)
        groups: list[tuple[str, tuple[str, ...]]] = []
        for query in normalized:
            subs = split_comparative_query(query) if (apply_comparative_split and self.comparative_split) else ()
            groups.append((query, subs if len(subs) >= 2 else (query,)))
        flat: list[str] = []
        flags: list[bool] = []
        limits: list[int] = []
        sub_limit = self.candidate_pool if self._rerank_active else 10
        for _, group in groups:
            is_comp = len(group) >= 2
            for sub in group:
                flat.append(sub)
                flags.append(not is_comp)
                limits.append(sub_limit if is_comp else 10)
        flat_results = self._run_flat_queries(flat, use_batch=use_batch, rerank_flags=flags, doc_limits=limits)
        out: list[RetrievalResult] = []
        cursor = 0
        for orig_query, group in groups:
            part = flat_results[cursor : cursor + len(group)]
            cursor += len(group)
            out.append(part[0] if len(part) == 1 else self._combine_comparative_results(part, query=orig_query))
        return out

    def search_many(
        self,
        queries: Sequence[str],
        *,
        merge: Literal["rrf", "round_robin"] = "rrf",
        limit: int | None = None,
        batch_embed: bool | None = None,
    ) -> RetrievalResult:
        """Phase 9 B2 V3 (plan D4): tìm từng câu nhỏ rồi trộn RRF lần hai (hoặc `round_robin` khi yêu cầu).
        Một câu ⇒ đúng `search` (giống byte). Trace = trace câu đầu, thời gian cộng của mọi câu."""
        if not queries:
            raise InvalidQueryError("Queries must be non-empty")
        if len(queries) == 1:
            return self.search(queries[0])
        use_batch = self.batch_embed if batch_embed is None else bool(batch_embed)
        results = self.search_batch(queries, batch_embed=True) if use_batch else [self.search(query) for query in queries]
        out_limit = self.candidate_pool if limit is None else limit
        if merge == "round_robin":
            documents = round_robin_merge([r.documents for r in results], limit=out_limit)
        elif merge == "rrf":
            by_id: dict[str, RetrievedDocument] = {}
            for result in results:
                for document in result.documents:
                    by_id.setdefault(document.id, document)
            fused = reciprocal_rank_fusion([[d.id for d in r.documents] for r in results], k=self.rrf_k, limit=out_limit)
            documents = [by_id[pid] for pid, _ in fused]
        else:
            raise RetrievalConfigurationError(f"Unknown merge mode: {merge}")
        timings = {key: sum(r.trace.timings_ms.get(key, 0.0) for r in results) for key in results[0].trace.timings_ms}
        counts = {**results[0].trace.counts, "n_queries": len(queries)}
        if merge == "round_robin":
            counts["final"] = len(documents)
        applied_any = any((r.trace.counts or {}).get("rerank_applied") for r in results)
        counts["rerank_applied"] = int(applied_any)
        statuses = {r.trace.rerank_status for r in results}
        if applied_any:
            rerank_status = "ok"
        elif "timeout_fallback_rrf" in statuses:
            rerank_status = "timeout_fallback_rrf"
        elif "fallback_rrf" in statuses:
            rerank_status = "fallback_rrf"
        else:
            rerank_status = results[0].trace.rerank_status
        trace = replace(results[0].trace, timings_ms=timings, counts=counts, rerank_status=rerank_status)
        return RetrievalResult(documents=documents, trace=trace)

    def close(self) -> None:
        try:
            if self.reranker_runner is not None:
                self.reranker_runner.close()
        finally:
            try:
                if self.dense_runner is not None:
                    self.dense_runner.close()
            finally:
                if self.client is not None:
                    self.client.close()


def _format_rerank_stage(documents: Sequence[RetrievedDocument]) -> list[dict[str, Any]]:
    return [
        {
            "point_id": str(point_id_for_chunk_id(doc.id)),
            "chunk_id": doc.id,
            "domain": doc.metadata.get("domain", ""),
            "rank": rank,
            "score": round(float(doc.score), 6),
        }
        for rank, doc in enumerate(documents, start=1)
    ]


def _repo_relative(path: Path) -> str:
    """Đường dẫn tương đối gốc repo cho thông báo lỗi (không lộ đường tuyệt đối)."""
    root = BACKEND_DIR.parent
    return str(path.relative_to(root)) if path.is_relative_to(root) else path.name


def _resolve_rerank_options(
    reranker: RerankerMode,
    runtime_cfg: Mapping[str, Any],
    *,
    rerank_enabled: bool | None,
    rerank_mode: str | None,
    rerank_pool: int | None,
    rerank_timeout_s: float | None,
) -> tuple[bool, RerankerMode, str, int, float]:
    enabled = bool(runtime_cfg.get("rerank_enabled", False)) if rerank_enabled is None else bool(rerank_enabled)
    # Fail-closed thay vì hạ cấp im lặng về "none" khi caller/cấu hình đặt reranker="onnx_minilm" mà rerank_enabled=False.
    if reranker == "onnx_minilm" and not enabled:
        raise RetrievalConfigurationError(
            "Conflicting reranker='onnx_minilm' with rerank_enabled=False; "
            "set rerank_enabled=True (or HUE_RERANK_ENABLED=true) or reranker='none'"
        )
    mode = str(runtime_cfg.get("rerank_mode", "off")) if rerank_mode is None else str(rerank_mode)
    raw_pool = runtime_cfg.get("rerank_pool", DEFAULT_RERANK_POOL) if rerank_pool is None else rerank_pool
    raw_timeout = (
        runtime_cfg.get("rerank_timeout_seconds", DEFAULT_RERANK_TIMEOUT_S)
        if rerank_timeout_s is None
        else rerank_timeout_s
    )
    if mode not in VALID_RERANK_MODES:
        raise RetrievalConfigurationError(f"Unsupported rerank_mode: {mode!r}")
    if isinstance(raw_pool, bool) or not isinstance(raw_pool, int) or raw_pool < 1:
        raise RetrievalConfigurationError(f"rerank_pool must be a positive integer, got {raw_pool!r}")
    if (
        isinstance(raw_timeout, bool)
        or not isinstance(raw_timeout, (int, float))
        or not math.isfinite(float(raw_timeout))
        or raw_timeout <= 0
    ):
        raise RetrievalConfigurationError(f"rerank_timeout_s must be positive, got {raw_timeout!r}")
    pool, timeout = raw_pool, float(raw_timeout)
    if enabled:
        return True, "onnx_minilm", ("all" if mode == "off" else mode), pool, timeout
    return False, "none", "off", pool, timeout


def _init_reranker_runner(
    runtime_cfg: Mapping[str, Any],
    reranker_runner: Any | None,
    dense_runner: Any,
    owned_client: Any | None = None,
) -> Any:
    runner = reranker_runner
    created_runner = runner is None
    try:
        if runner is None:
            model_path, tok_path = find_onnx_rerank_paths(onnx_dir=runtime_cfg.get("rerank_onnx_dir"))
            runner = OnnxCrossEncoderReranker(model_path, tok_path)
        runner.load()
        runner.warm_up()
        return runner
    except Exception as exc:
        for res in (runner if created_runner else None, dense_runner, owned_client):
            if res is not None:
                try:
                    res.close()
                except Exception:
                    pass
        raise RetrievalDependencyError("ONNX reranker readiness failed") from exc


def build_full_corpus_retrieval_service(
    candidate_id: str,
    retrieval_treatment: RetrievalTreatment,
    reranker: RerankerMode = "none",
    *,
    settings: dict[str, Any] | None = None,
    client: QdrantClient | None = None,
    collection_name: str | None = None,
    record_path: Path | None = None,
    sparse_state_path: Path = SPARSE_STATE_PATH,
    candidate_pool: int = 30,
    rrf_k: int = 60,
    search_params: models.SearchParams | None = None,
    server_side_rrf: bool | None = None,
    comparative_split: bool | None = None,
    batch_embed: bool | None = None,
    rerank_enabled: bool | None = None,
    rerank_mode: str | None = None,
    rerank_pool: int | None = None,
    rerank_timeout_s: float | None = None,
    reranker_runner: Any | None = None,
) -> FullCorpusRetrievalService:
    """Build and strictly validate a canonical Full-corpus retrieval service.

    collection_name / record_path / sparse_state_path: chỉ để harness Phase 8.1 đọc biến thể index riêng;
    mặc định = collection runtime của candidate, build record cạnh nó, sparse state chung.
    """
    try:
        candidate = candidate_by_id(candidate_id)
    except ValueError as exc:
        raise RetrievalConfigurationError(f"Unknown candidate ID: {candidate_id}") from exc
    if collection_name is not None:
        candidate = replace(candidate, collection_name=collection_name)

    if retrieval_treatment not in ("dense_bm25_rrf", "native_hybrid_rrf"):
        raise RetrievalConfigurationError(f"Unsupported retrieval treatment: {retrieval_treatment}")
    if reranker not in ("none", "onnx_minilm"):
        raise RetrievalConfigurationError(f"Unsupported reranker mode: {reranker}")

    # 1. Validate matching build record and source freshness
    collection_name = candidate.collection_name
    if record_path is None:
        record_path = build_record_path(candidate)
    rel_build_record = _repo_relative(record_path)
    if not record_path.is_file():
        raise ComponentNotReadyError(f"Build record does not exist: {rel_build_record}")

    try:
        record_data = json.loads(record_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ComponentNotReadyError(f"Failed to read build record: {rel_build_record}") from exc

    if settings is None:
        settings = load_settings()
    runtime_cfg = settings.get("full_corpus_runtime") or {}
    eff_rerank_enabled, effective_reranker, eff_rerank_mode, eff_rerank_pool, eff_rerank_timeout = (
        _resolve_rerank_options(
            reranker,
            runtime_cfg,
            rerank_enabled=rerank_enabled,
            rerank_mode=rerank_mode,
            rerank_pool=rerank_pool,
            rerank_timeout_s=rerank_timeout_s,
        )
    )
    root, rel_paths = discover_full_corpus_files(settings)
    current_sources = compute_corpus_state(root, rel_paths)
    validate_full_corpus_build_record(record_data, candidate, current_sources)

    # 2. Validate shared sparse state against the build record
    rel_sparse_state = _repo_relative(sparse_state_path)
    if not sparse_state_path.is_file():
        raise ComponentNotReadyError(f"Sparse state file not found: {rel_sparse_state}")

    state_sha = hashlib.sha256(sparse_state_path.read_bytes()).hexdigest()
    expected_state_sha = record_data["sparse"].get("state_sha256")
    if state_sha != expected_state_sha:
        raise ComponentNotReadyError(f"Sparse state SHA-256 mismatch: {state_sha} != {expected_state_sha}")

    sparse_state = load_sparse_state(sparse_state_path)
    if sparse_state.corpus_identity != record_data["corpus"].get("identity"):
        raise ComponentNotReadyError(f"Sparse state corpus identity mismatch: {sparse_state.corpus_identity}")

    vocab_index = build_vocabulary_index(sparse_state)

    # 3. Validate live Qdrant collection
    created_client = client is None
    if client is None:
        client = client_from_settings(settings)

    if not client.collection_exists(collection_name):
        raise ComponentNotReadyError(f"Qdrant collection {collection_name} does not exist")

    info = client.get_collection(collection_name)
    try:
        validate_full_corpus_collection_info(info, candidate.dense_spec.dimension)
    except Exception as exc:
        raise ComponentNotReadyError(f"Collection {collection_name} schema invalid") from exc

    expected_points = record_data["corpus"].get("chunk_count")
    if info.points_count != expected_points:
        raise ComponentNotReadyError(
            f"Collection {collection_name} point count mismatch: {info.points_count} != {expected_points}"
        )

    # 4. Load dense runner (local model or OpenRouter) and warm up with one query
    try:
        dense_runner = create_dense_runner(candidate.dense_spec)
        dense_runner.load()
        warm_vec = dense_runner.embed_queries(["ấm trà cung đình Huế"])
        if len(warm_vec) != 1 or len(warm_vec[0]) != candidate.dense_spec.dimension:
            raise ComponentNotReadyError(f"Warm-up embedding output invalid for {candidate.candidate_id}")
    except Exception as exc:
        # Model không nạp được (thiếu HF cache, lỗi tải) là phụ thuộc chưa sẵn sàng (503), không phải index cũ (409) — C-01.
        raise RetrievalDependencyError(f"Dense model readiness failed for {candidate.candidate_id}") from exc

    # 5. Load & warm up ONNX reranker (fail-closed khi công tắc bật; giống C-01 trả 503 RetrievalDependencyError).
    active_reranker_runner = (
        _init_reranker_runner(runtime_cfg, reranker_runner, dense_runner, client if created_client else None)
        if eff_rerank_enabled
        else None
    )

    return FullCorpusRetrievalService(
        candidate=candidate,
        retrieval_treatment=retrieval_treatment,
        reranker=effective_reranker,
        dense_runner=dense_runner,
        sparse_state=sparse_state,
        vocabulary_index=vocab_index,
        client=client,
        candidate_pool=candidate_pool,
        rrf_k=rrf_k,
        search_params=search_params,
        server_side_rrf=_env_flag("HUE_RETRIEVAL_SERVER_RRF") if server_side_rrf is None else bool(server_side_rrf),
        comparative_split=(
            _env_flag("HUE_RETRIEVAL_COMPARATIVE_SPLIT") if comparative_split is None else bool(comparative_split)
        ),
        batch_embed=_env_flag("HUE_RETRIEVAL_BATCH_EMBED") if batch_embed is None else bool(batch_embed),
        reranker_runner=active_reranker_runner,
        rerank_pool=eff_rerank_pool,
        rerank_mode=eff_rerank_mode,
        rerank_timeout_s=eff_rerank_timeout,
    )
