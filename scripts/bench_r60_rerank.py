#!/usr/bin/env python3
"""Đo $0 USD `HueRerank-Mini` (`reranker_fp32.onnx` / `reranker_int8.onnx`) trên tập `R60`.

- Tải ứng viên từ Qdrant `:6335` (qua `FullCorpusRetrievalService`) hoặc từ file cache JSON/JSONL.
- Dùng `sentencepiece` thuần từ `sentencepiece.bpe.model` (khớp `OnnxE5Embedder`, 0 `torch`/`transformers`);
  `--tokenizer-mode hf` và `--check-tokenizer-parity` chỉ để đối chứng `max_diff` token ID.
- Xuất song song `qrels_R60.json` gốc vs `r60_16_llm_labels.json` (`llm_judged_ext`, IDCG tính lại & cố định):
  `nDCG@10`, `condensed nDCG'@10`, `unjudged_of_600`, biên độ nhạy `[all=0, all=2]`, `MRR@10`, `Recall@10`,
  tách lát `comparative`/`non_comparative` và độ trễ `p50/p95/max ms`.
- Hỗ trợ `--dry-run` (không cần Qdrant/ONNX) và `--only-dump-candidates`. Cấm mở mọi đường dẫn `*sealed*`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import gc
import json
import math
import os
import re
import statistics
import subprocess
import sys
import time
from collections.abc import Mapping, Sequence
from itertools import zip_longest
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

DEFAULT_QRELS_REL = Path("thuc_nghiem_chuong4_2026-12-09/truc1_retrieval/qrels_R60.json")
DEFAULT_EXT_LABELS_REL = Path("phan_tich_goi2_2026-12-17/r60_16_llm_labels.json")
DEFAULT_OUT_DIR_REL = Path("phan_tich_goi2_2026-12-17")
PROTECTED_FILENAMES = frozenset({"qrels_R60.json", "bench_r60_a3.json", "r60_16_llm_labels.json"})
DEFAULT_SP_FILENAME = "sentencepiece.bpe.model"
G2_DELTA_NDCG = 0.025
G2_ABS_NDCG = 0.795
G2_P95_2VCPU_MS = 260.0
G2_P95_4VCPU_MS = 140.0


def find_main_repo() -> Path:
    """Trả về gốc cây chính chứa `data/` (kể cả khi chạy trong git worktree)."""
    if (REPO_ROOT / "data").is_dir():
        return REPO_ROOT
    try:
        out = subprocess.check_output(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "--git-common-dir"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        common = Path(out)
        if not common.is_absolute():
            common = (REPO_ROOT / common).resolve()
        candidate = common.parent
        if (candidate / "data").is_dir():
            return candidate
    except (OSError, subprocess.SubprocessError):
        pass
    return REPO_ROOT


def reject_sealed_path(raw: str | Path, label: str = "path") -> Path:
    """Chặn mọi đường dẫn (gồm cả đích symlink) có thành phần chứa `sealed`."""
    path = Path(raw).expanduser()
    resolved = path.resolve(strict=False)
    for check in (path, resolved):
        if any("sealed" in part.lower() for part in check.parts):
            raise ValueError(f"Refusing to access sealed path for {label}: {path}")
    return path


def guard_output_path(out_path: Path, protected: Sequence[Path | None], label: str) -> Path:
    checked = reject_sealed_path(out_path, label)
    resolved = checked.resolve(strict=False)
    if resolved.name in PROTECTED_FILENAMES:
        raise ValueError(f"Refusing to overwrite protected benchmark file via {label}: {checked}")
    for ref in protected:
        if ref is not None and resolved == ref.expanduser().resolve(strict=False):
            raise ValueError(f"Refusing to overwrite input file via {label}: {checked}")
    return checked


def assert_clean_runtime(*, allow_transformers: bool = False) -> None:
    """Xác nhận `torch` (và `transformers` ở chế độ `sp` thuần) không được nạp."""
    if "torch" in sys.modules:
        raise RuntimeError("torch was unexpectedly imported during ONNX evaluation")
    if not allow_transformers and "transformers" in sys.modules:
        raise RuntimeError("transformers was unexpectedly imported in pure sentencepiece mode")


def dcg_at_k(rels: Sequence[int], k: int = 10) -> float:
    """Tính `DCG@k = sum((2**r - 1) / log2(i + 2))` với `k >= 1`."""
    if k <= 0:
        raise ValueError(f"k must be positive, got {k}")
    return sum((2**int(r) - 1) / math.log2(idx + 2) for idx, r in enumerate(rels[:k]))


def idcg_at_k(qrel: Mapping[str, int], k: int = 10) -> float:
    """Tính `IDCG@k` từ toàn bộ nhãn đã chấm của một truy vấn."""
    if k <= 0:
        raise ValueError(f"k must be positive, got {k}")
    ideal = sorted((int(r) for r in qrel.values()), reverse=True)
    return dcg_at_k(ideal, k)


def ndcg_at_k(
    ranked_ids: Sequence[str],
    qrel: Mapping[str, int],
    *,
    k: int = 10,
    fixed_idcg: float | None = None,
    clamp_fixed: bool = False,
) -> float:
    """Tính `nDCG@k` với `IDCG` tính lại hoặc cố định."""
    denom = float(fixed_idcg) if fixed_idcg is not None else idcg_at_k(qrel, k)
    if denom <= 0.0:
        return 0.0
    score = dcg_at_k([qrel.get(cid, 0) for cid in ranked_ids[:k]], k) / denom
    if fixed_idcg is not None and clamp_fixed:
        return min(1.0, score)
    return score


def condensed_ndcg_at_k(
    ranked_ids: Sequence[str],
    qrel: Mapping[str, int],
    *,
    k: int = 10,
    fixed_idcg: float | None = None,
    clamp_fixed: bool = False,
) -> float:
    """Tính `nDCG'@k` thu gọn (Sakai): lọc bỏ đoạn chưa chấm TRƯỚC khi cắt `[:k]`."""
    judged = [cid for cid in ranked_ids if cid in qrel][:k]
    return ndcg_at_k(judged, qrel, k=k, fixed_idcg=fixed_idcg, clamp_fixed=clamp_fixed)


def mrr_at_k(ranked_ids: Sequence[str], qrel: Mapping[str, int], *, k: int = 10, min_rel: int = 1) -> float:
    """Tính `MRR@k` cho đoạn đầu tiên có `rel >= min_rel`."""
    if k <= 0:
        raise ValueError(f"k must be positive, got {k}")
    for rank, cid in enumerate(ranked_ids[:k], start=1):
        if qrel.get(cid, 0) >= min_rel:
            return 1.0 / rank
    return 0.0


def recall_at_k(ranked_ids: Sequence[str], qrel: Mapping[str, int], *, k: int = 10, min_rel: int = 1) -> float:
    """Tính `Recall@k` cho `rel >= min_rel` (trả `0.0` nếu không có đoạn dương)."""
    if k <= 0:
        raise ValueError(f"k must be positive, got {k}")
    positives = {cid for cid, rel in qrel.items() if rel >= min_rel}
    if not positives:
        return 0.0
    hits = len({cid for cid in ranked_ids[:k] if cid in positives})
    return hits / len(positives)


def sensitivity_bounds(
    ranked_ids: Sequence[str],
    qrel: Mapping[str, int],
    *,
    k: int = 10,
    fixed_idcg: float | None = None,
) -> dict[str, dict[str, float]]:
    """Tính biên độ nhạy `all_0 / all_1 / all_2` cho các cặp chưa chấm trong top-`k`.

    Trả cả hai cách tính:
    - `recomputed_idcg`: đưa nhãn giả định vào mẫu `IDCG` (có thể giảm nhẹ khi `nDCG` đã sát `1.0`).
    - `fixed_idcg`: giữ nguyên `IDCG` nền (đơn điệu `all_0 <= all_1 <= all_2`, kèm bản kẹp `<= 1.0`).
    """
    base_idcg = float(fixed_idcg) if fixed_idcg is not None else idcg_at_k(qrel, k)
    top_k = list(ranked_ids[:k])
    recomp: dict[str, float] = {}
    fixed: dict[str, float] = {}
    fixed_clamped: dict[str, float] = {}
    for fill in (0, 1, 2):
        filled = dict(qrel)
        for cid in top_k:
            if cid not in filled:
                filled[cid] = fill
        key = f"all_{fill}"
        recomp[key] = ndcg_at_k(top_k, filled, k=k)
        raw_fixed = (dcg_at_k([filled[cid] for cid in top_k], k) / base_idcg) if base_idcg > 0.0 else 0.0
        fixed[key] = raw_fixed
        fixed_clamped[key] = min(1.0, raw_fixed)
    return {"recomputed_idcg": recomp, "fixed_idcg": fixed, "fixed_idcg_clamped": fixed_clamped}


def _aggregate_rows(rows: Sequence[dict[str, Any]], *, full: bool = False) -> dict[str, Any]:
    n = len(rows)
    if n == 0:
        return {"n": 0, "ndcg10": 0.0, "condensed_ndcg10": 0.0, "unjudged": 0, "mrr10": 0.0, "recall10": 0.0}
    out: dict[str, Any] = {
        "n": n,
        "ndcg10": round(statistics.mean(r["ndcg"] for r in rows), 6),
        "condensed_ndcg10": round(statistics.mean(r["condensed"] for r in rows), 6),
        "unjudged": sum(r["unjudged"] for r in rows),
        "mrr10": round(statistics.mean(r["mrr"] for r in rows), 6),
        "recall10": round(statistics.mean(r["recall1"] for r in rows), 6),
    }
    if full:
        out["recall10_rel2"] = round(statistics.mean(r["recall2"] for r in rows), 6)
        out["ndcg10_clamped"] = round(statistics.mean(min(1.0, r["ndcg"]) for r in rows), 6)
        out["n_queries_above_1"] = sum(1 for r in rows if r["ndcg"] > 1.0 + 1e-12)
        out["n_queries_pool_under_k_judged"] = sum(1 for r in rows if r["pool_judged"] < r["k"])
        for kind in ("recomputed_idcg", "fixed_idcg", "fixed_idcg_clamped"):
            out[f"sensitivity_{kind}"] = {
                f"all_{fill}": round(statistics.mean(r["bounds"][kind][f"all_{fill}"] for r in rows), 6)
                for fill in (0, 1, 2)
            }
    return out


def evaluate_single_qrel(
    queries: Sequence[Mapping[str, Any]],
    rankings_by_qid: Mapping[str, Sequence[str]],
    qrel_map: Mapping[str, Mapping[str, int]],
    *,
    k: int = 10,
    fixed_idcg_map: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Đánh giá một bộ xếp hạng trên một bản `qrels` (đầy đủ tổng thể + lát danh mục)."""
    rows: list[dict[str, Any]] = []
    by_cat: dict[str, list[dict[str, Any]]] = {}
    for q in queries:
        qid = str(q["id"])
        cat = str(q.get("category", "unknown"))
        if qid not in rankings_by_qid:
            raise KeyError(f"Missing ranking for query_id={qid!r}")
        ranked = list(rankings_by_qid[qid])
        if len(set(ranked)) != len(ranked):
            raise ValueError(f"Duplicate chunk_id in ranking for query_id={qid!r}")
        qrel = qrel_map[qid]
        fixed_val = fixed_idcg_map[qid] if fixed_idcg_map is not None else None
        row = {
            "qid": qid,
            "category": cat,
            "k": k,
            "ndcg": ndcg_at_k(ranked, qrel, k=k, fixed_idcg=fixed_val),
            "condensed": condensed_ndcg_at_k(ranked, qrel, k=k, fixed_idcg=fixed_val),
            "unjudged": sum(1 for cid in ranked[:k] if cid not in qrel),
            "pool_judged": sum(1 for cid in ranked if cid in qrel),
            "mrr": mrr_at_k(ranked, qrel, k=k, min_rel=1),
            "recall1": recall_at_k(ranked, qrel, k=k, min_rel=1),
            "recall2": recall_at_k(ranked, qrel, k=k, min_rel=2),
            "bounds": sensitivity_bounds(ranked, qrel, k=k, fixed_idcg=fixed_val),
        }
        rows.append(row)
        by_cat.setdefault(cat, []).append(row)

    summary = _aggregate_rows(rows, full=True)
    summary["k"] = k
    summary["total_slots"] = len(rows) * k
    summary["unjudged_of_600"] = summary["unjudged"]
    summary["by_category"] = {cat: _aggregate_rows(items) for cat, items in sorted(by_cat.items())}
    comp_rows = [r for r in rows if r["category"] == "comparative"]
    non_comp_rows = [r for r in rows if r["category"] != "comparative"]
    summary["by_slice"] = {
        "comparative": _aggregate_rows(comp_rows),
        "non_comparative": _aggregate_rows(non_comp_rows),
    }
    return summary


def _compare_to_baseline(cur: Mapping[str, Any], base: Mapping[str, Any]) -> dict[str, Any]:
    delta_ndcg = round(float(cur["ndcg10"]) - float(base["ndcg10"]), 6)
    delta_comp = round(
        float(cur["by_slice"]["comparative"]["ndcg10"]) - float(base["by_slice"]["comparative"]["ndcg10"]), 6
    )
    delta_non_comp = round(
        float(cur["by_slice"]["non_comparative"]["ndcg10"]) - float(base["by_slice"]["non_comparative"]["ndcg10"]), 6
    )
    df_cur = cur["by_category"].get("direct_fact")
    df_base = base["by_category"].get("direct_fact")
    delta_df = round(float(df_cur["ndcg10"]) - float(df_base["ndcg10"]), 6) if (df_cur and df_base) else None
    pass_delta = delta_ndcg >= G2_DELTA_NDCG
    pass_abs = float(cur["ndcg10"]) >= G2_ABS_NDCG
    pass_df = (delta_df >= -1e-9) if delta_df is not None else None
    return {
        "delta_ndcg10": delta_ndcg,
        "delta_comparative_ndcg10": delta_comp,
        "delta_non_comparative_ndcg10": delta_non_comp,
        "delta_direct_fact_ndcg10": delta_df,
        "gate_g2_quality": {
            "pass_delta_ge_0_025": pass_delta,
            "pass_abs_ge_0_795": pass_abs,
            "pass_direct_fact_no_drop": pass_df,
            "pass": bool((pass_delta or pass_abs) and (pass_df is not False)),
        },
    }


def evaluate_rankings(
    queries: Sequence[Mapping[str, Any]],
    rankings_by_qid: Mapping[str, Sequence[str]],
    qrels_orig: Mapping[str, Mapping[str, int]],
    *,
    qrels_ext: Mapping[str, Mapping[str, int]] | None = None,
    k: int = 10,
    baseline_result: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Đánh giá song song `qrels_orig` và (nếu có) `llm_judged_ext` (IDCG tính lại & cố định)."""
    result: dict[str, Any] = {
        "qrels_orig": evaluate_single_qrel(queries, rankings_by_qid, qrels_orig, k=k),
    }
    if qrels_ext is not None:
        orig_idcg = {str(q["id"]): idcg_at_k(qrels_orig[str(q["id"])], k) for q in queries}
        result["llm_judged_ext_recomputed_idcg"] = evaluate_single_qrel(queries, rankings_by_qid, qrels_ext, k=k)
        result["llm_judged_ext_fixed_idcg"] = evaluate_single_qrel(
            queries, rankings_by_qid, qrels_ext, k=k, fixed_idcg_map=orig_idcg
        )
    if baseline_result is not None:
        deltas: dict[str, Any] = {}
        for key in ("qrels_orig", "llm_judged_ext_recomputed_idcg", "llm_judged_ext_fixed_idcg"):
            if key in result and key in baseline_result:
                deltas[key] = _compare_to_baseline(result[key], baseline_result[key])
        result["vs_baseline"] = deltas
    return result


def load_qrels(path: Path) -> tuple[list[dict[str, str]], dict[str, dict[str, int]]]:
    """Đọc `qrels_R60.json` và kiểm tra tính nhất quán cơ bản."""
    checked = reject_sealed_path(path, "qrels")
    payload = json.loads(checked.read_text(encoding="utf-8"))
    queries: list[dict[str, str]] = []
    qrels: dict[str, dict[str, int]] = {}
    for entry in payload["queries"]:
        qid = str(entry["id"])
        if qid in qrels:
            raise ValueError(f"Duplicate query_id in qrels: {qid!r}")
        qmap: dict[str, int] = {}
        for item in entry["judgments"]:
            cid = str(item["chunk_id"])
            rel = int(item["rel"])
            if rel not in (0, 1, 2):
                raise ValueError(f"Invalid relevance {rel!r} for ({qid}, {cid})")
            if cid in qmap and qmap[cid] != rel:
                raise ValueError(f"Conflicting relevance for ({qid}, {cid}): {qmap[cid]} vs {rel}")
            qmap[cid] = rel
        queries.append({
            "id": qid,
            "category": str(entry.get("category", "unknown")),
            "question": str(entry["question"]),
        })
        qrels[qid] = qmap
    return queries, qrels


def merge_ext_qrels(
    qrels_orig: Mapping[str, Mapping[str, int]],
    ext_payload: Mapping[str, Any],
    *,
    include_r52_candidate: bool = False,
) -> tuple[dict[str, dict[str, int]], int]:
    """Trộn nhãn mở rộng từ `r60_16_llm_labels.json` vào bản sao của `qrels_orig` (không sửa bản gốc)."""
    merged = {qid: dict(items) for qid, items in qrels_orig.items()}
    rows = list(ext_payload.get("judgments_h3_15") or [])
    if include_r52_candidate and ext_payload.get("judgment_candidate_16th_R52"):
        rows.append(ext_payload["judgment_candidate_16th_R52"])
    added = 0
    for row in rows:
        qid = str(row["query_id"])
        cid = str(row["chunk_id"])
        rel = int(row["llm_rel"])
        if rel not in (0, 1, 2):
            raise ValueError(f"Invalid ext llm_rel {rel!r} for ({qid}, {cid})")
        if qid not in merged:
            raise KeyError(f"Unknown query_id in ext labels: {qid!r}")
        if cid in merged[qid]:
            if merged[qid][cid] != rel:
                raise ValueError(f"Ext label conflicts with qrels_orig for ({qid}, {cid}): {merged[qid][cid]} vs {rel}")
            continue
        merged[qid][cid] = rel
        added += 1
    return merged, added


def load_candidates(
    path: Path,
    expected_qids: Sequence[str],
    *,
    require_text: bool = False,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    """Đọc cache ứng viên định dạng JSONL (mỗi dòng 1 truy vấn) hoặc JSON (`list` hoặc `{"queries": ...}`)."""
    checked = reject_sealed_path(path, "candidates")
    text = checked.read_text(encoding="utf-8")
    meta: dict[str, Any] = {}
    if checked.suffix.lower() == ".jsonl":
        records = [json.loads(line) for line in text.splitlines() if line.strip()]
    else:
        raw = json.loads(text)
        if isinstance(raw, dict):
            meta = dict(raw.get("meta") or {})
            records = list(raw["queries"])
        elif isinstance(raw, list):
            records = raw
        else:
            raise ValueError(f"Unsupported candidates JSON root type: {type(raw).__name__}")

    by_qid: dict[str, list[dict[str, Any]]] = {}
    for rec in records:
        qid = str(rec.get("query_id") or rec["id"])
        if qid in by_qid:
            raise ValueError(f"Duplicate query_id in candidates cache: {qid!r}")
        cands: list[dict[str, Any]] = []
        seen: set[str] = set()
        for pos, item in enumerate(rec["candidates"], start=1):
            cid = str(item["chunk_id"])
            if cid in seen:
                raise ValueError(f"Duplicate candidate chunk_id {cid!r} in query {qid!r}")
            seen.add(cid)
            body = item.get("text") if "text" in item else item.get("search_text")
            if require_text and body is None:
                raise ValueError(f"Missing candidate text for ({qid}, {cid})")
            cands.append({
                "chunk_id": cid,
                "rank": int(item.get("rank", pos)),
                "score": float(item.get("score", 0.0)),
                "text": "" if body is None else str(body),
                "source": str(item.get("source", "")),
                "title": str(item.get("title", "")),
                "heading_path": list(item.get("heading_path") or []),
            })
        by_qid[qid] = cands

    missing = [qid for qid in expected_qids if qid not in by_qid]
    if missing:
        raise ValueError(f"Candidates cache missing {len(missing)} queries: {missing[:5]}")
    return by_qid, meta


def save_candidates(
    out_path: Path,
    queries: Sequence[Mapping[str, Any]],
    cands_by_qid: Mapping[str, Sequence[Mapping[str, Any]]],
    meta: Mapping[str, Any],
) -> None:
    """Lưu cache ứng viên sang JSONL hoặc JSON."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    records = [
        {
            "query_id": q["id"],
            "category": q.get("category", "unknown"),
            "question": q["question"],
            "candidates": list(cands_by_qid[q["id"]]),
        }
        for q in queries
    ]
    if out_path.suffix.lower() == ".jsonl":
        lines = [json.dumps(rec, ensure_ascii=False) for rec in records]
        out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        payload = {"meta": dict(meta), "queries": records}
        out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def round_robin_merge_entries(
    stage_lists: Sequence[Sequence[Mapping[str, Any]]],
    *,
    limit: int,
) -> list[dict[str, Any]]:
    """Gộp xen kẽ vòng tròn các danh sách `stages['rrf']`, khử trùng theo `chunk_id` tới `limit`."""
    if limit <= 0:
        raise ValueError("limit must be positive")
    seen: set[str] = set()
    merged: list[dict[str, Any]] = []
    for row in zip_longest(*stage_lists):
        for entry in row:
            if entry is None:
                continue
            cid = str(entry["chunk_id"])
            if cid in seen:
                continue
            seen.add(cid)
            merged.append(dict(entry))
            if len(merged) >= limit:
                return merged
    return merged


def _search_entries_for_query(svc: Any, question: str, *, pool: int, normalize_fn: Any, split_fn: Any) -> list[dict]:
    normalized = normalize_fn(question)
    if svc.comparative_split:
        subqueries = split_fn(normalized)
        if len(subqueries) >= 2:
            # Dùng `_run_flat_queries` để không sửa `backend/` (`_combine_comparative_results` chỉ giữ trace đầu).
            results = svc._run_flat_queries(subqueries, use_batch=svc.batch_embed)
            return round_robin_merge_entries([r.trace.stages["rrf"] for r in results], limit=pool)
    res = svc.search(normalized)
    return [dict(e) for e in res.trace.stages["rrf"][:pool]]


def dump_candidates_from_qdrant(
    queries: Sequence[Mapping[str, Any]],
    *,
    data_dir: Path,
    treatment: str,
    server_rrf: bool,
    comparative_split: bool,
    batch_embed: bool,
    pool: int,
    rrf_k: int,
    qdrant_url: str | None,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    """Trích ứng viên top-`pool` từ Qdrant `:6335` qua `FullCorpusRetrievalService`."""
    os.environ.setdefault("HUE_EMBED_BACKEND", "onnx")
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    from core.settings_loader import load_settings
    from ingestion.full_corpus_pipeline import candidate_by_id
    from retrieval.full_corpus import (
        build_full_corpus_retrieval_service,
        normalize_query,
        split_comparative_query,
    )

    settings = load_settings(validate_private_paths=False)
    if qdrant_url and qdrant_url.strip():
        settings.setdefault("vector_database", {})["url"] = qdrant_url.strip()
    cand_id = settings["full_corpus_runtime"]["candidate_id"]
    cand_spec = candidate_by_id(cand_id)
    builds_dir = data_dir / "full_corpus_builds"
    record_path = builds_dir / f"{cand_spec.collection_name}.json"
    sparse_state_path = builds_dir / "full_corpus_sparse_state.json"

    svc = build_full_corpus_retrieval_service(
        cand_id,
        treatment,  # type: ignore[arg-type]
        "none",
        settings=settings,
        record_path=record_path,
        sparse_state_path=sparse_state_path,
        candidate_pool=pool,
        rrf_k=rrf_k,
        server_side_rrf=server_rrf,
        comparative_split=comparative_split,
        batch_embed=batch_embed,
    )
    try:
        svc.search("Đại Nội Huế")
        raw_by_qid: dict[str, list[dict[str, Any]]] = {}
        ms_list: list[float] = []
        all_cids: set[str] = set()
        for q in queries:
            t0 = time.perf_counter()
            entries = _search_entries_for_query(
                svc, str(q["question"]), pool=pool, normalize_fn=normalize_query, split_fn=split_comparative_query
            )
            ms_list.append((time.perf_counter() - t0) * 1000.0)
            raw_by_qid[str(q["id"])] = entries
            all_cids.update(str(e["chunk_id"]) for e in entries)

        sorted_cids = sorted(all_cids)
        docs_by_cid: dict[str, Any] = {}
        for start in range(0, len(sorted_cids), 500):
            docs_by_cid.update(svc.lay_doan(sorted_cids[start : start + 500]))
        missing_cids = [cid for cid in sorted_cids if cid not in docs_by_cid]
        if missing_cids:
            raise RuntimeError(f"lay_doan missing {len(missing_cids)} chunk_ids: {missing_cids[:5]}")

        cands_by_qid: dict[str, list[dict[str, Any]]] = {}
        for qid, entries in raw_by_qid.items():
            cands_by_qid[qid] = [
                {
                    "chunk_id": str(e["chunk_id"]),
                    "rank": rank,
                    "score": float(e["score"]),
                    "text": docs_by_cid[str(e["chunk_id"])].text,
                    "source": str(docs_by_cid[str(e["chunk_id"])].metadata.get("source", "")),
                    "title": str(docs_by_cid[str(e["chunk_id"])].metadata.get("title", "")),
                    "heading_path": list(docs_by_cid[str(e["chunk_id"])].metadata.get("heading_path") or []),
                }
                for rank, e in enumerate(entries, start=1)
            ]
        meta = {
            "generated_at": dt.datetime.now(dt.timezone.utc).astimezone().isoformat(),
            "dense_runner": type(svc.dense_runner).__name__,
            "candidate_id": cand_id,
            "treatment": treatment,
            "server_side_rrf": server_rrf,
            "comparative_split": comparative_split,
            "batch_embed": batch_embed,
            "pool": pool,
            "rrf_k": rrf_k,
            "n_queries": len(queries),
            "unique_chunks": len(sorted_cids),
            "retrieval_latency_ms": summarize_latency(ms_list),
        }
        return cands_by_qid, meta
    finally:
        try:
            if hasattr(svc.dense_runner, "close"):
                svc.dense_runner.close()
        finally:
            svc.client.close()


@functools.lru_cache(maxsize=1)
def _xlmr_spec() -> tuple[int, int, int, int, dict[str, int], re.Pattern[str]]:
    from embedding.full_corpus import (
        XLMR_BOS_ID,
        XLMR_EOS_ID,
        XLMR_PAD_ID,
        XLMR_SPECIAL_TOKENS,
        XLMR_UNK_ID,
    )

    pattern = re.compile("(" + "|".join(re.escape(tok) for tok in XLMR_SPECIAL_TOKENS) + ")")
    return XLMR_BOS_ID, XLMR_PAD_ID, XLMR_EOS_ID, XLMR_UNK_ID, dict(XLMR_SPECIAL_TOKENS), pattern


def encode_xlmr_text_ids(sp: Any, text: str) -> list[int]:
    """Chuyển một chuỗi thành danh sách token ID XLM-R từ `sentencepiece` (chưa gắn `<s>`/`</s>`)."""
    bos_id, _, eos_id, unk_id, specials, pattern = _xlmr_spec()
    ids: list[int] = []
    for part in pattern.split(text):
        if not part:
            continue
        special_id = specials.get(part)
        if special_id is not None:
            ids.append(special_id)
            continue
        for sp_id in sp.encode(part, out_type=int):
            if sp_id == 0:
                ids.append(unk_id)
            elif sp_id == 1:
                ids.append(bos_id)
            elif sp_id == 2:
                ids.append(eos_id)
            else:
                ids.append(sp_id + 1)
    return ids


def _truncate_longest_first(q_ids: list[int], d_ids: list[int], budget: int) -> tuple[list[int], list[int]]:
    """Cắt `longest_first` (hòa cắt `q_ids` trước) khớp `XLMRobertaTokenizerFast` `truncation=True`."""
    excess = len(q_ids) + len(d_ids) - budget
    if excess <= 0:
        return q_ids, d_ids
    diff = len(q_ids) - len(d_ids)
    if diff >= excess:
        return q_ids[: len(q_ids) - excess], d_ids
    if -diff >= excess:
        return q_ids, d_ids[: len(d_ids) - excess]
    rem = excess - abs(diff)
    cut_q = max(diff, 0) + (rem + 1) // 2
    cut_d = max(-diff, 0) + rem // 2
    return q_ids[: len(q_ids) - cut_q], d_ids[: len(d_ids) - cut_d]


def encode_xlmr_pair_sentencepiece(
    sp: Any,
    pairs: Sequence[tuple[str, str]],
    max_length: int = 512,
) -> tuple[np.ndarray, np.ndarray]:
    """Tokenize batch cặp `(query, doc)` theo XLM-R (`<s> q </s></s> d </s>`) bằng `sentencepiece` thuần."""
    if max_length < 4:
        raise ValueError(f"max_length must be >= 4 for XLM-R pair tokens, got {max_length}")
    if not pairs:
        return np.empty((0, 0), dtype=np.int64), np.empty((0, 0), dtype=np.int64)
    bos_id, pad_id, eos_id, _, _, _ = _xlmr_spec()
    budget = max_length - 4
    sequences: list[list[int]] = []
    for query, doc in pairs:
        q_ids = encode_xlmr_text_ids(sp, query)
        d_ids = encode_xlmr_text_ids(sp, doc)
        q_ids, d_ids = _truncate_longest_first(q_ids, d_ids, budget)
        sequences.append([bos_id, *q_ids, eos_id, eos_id, *d_ids, eos_id])
    width = max(len(seq) for seq in sequences)
    input_ids = np.full((len(sequences), width), pad_id, dtype=np.int64)
    attention_mask = np.zeros((len(sequences), width), dtype=np.int64)
    for row, seq in enumerate(sequences):
        length = len(seq)
        input_ids[row, :length] = seq
        attention_mask[row, :length] = 1
    return input_ids, attention_mask


def encode_xlmr_pair_hf(
    hf_tok: Any,
    pairs: Sequence[tuple[str, str]],
    max_length: int = 512,
) -> tuple[np.ndarray, np.ndarray, np.ndarray | None]:
    """Tokenize batch cặp `(query, doc)` bằng HuggingFace `AutoTokenizer` (chỉ dùng đối chứng)."""
    if not pairs:
        empty = np.empty((0, 0), dtype=np.int64)
        return empty, empty.copy(), None
    qs = [q for q, _ in pairs]
    ds = [d for _, d in pairs]
    enc = hf_tok(qs, ds, padding=True, truncation=True, max_length=max_length, return_tensors="np")
    type_ids = np.asarray(enc["token_type_ids"], dtype=np.int64) if "token_type_ids" in enc else None
    return np.asarray(enc["input_ids"], dtype=np.int64), np.asarray(enc["attention_mask"], dtype=np.int64), type_ids


def check_tokenizer_parity(
    sp: Any,
    hf_tok: Any,
    pairs: Sequence[tuple[str, str]],
    *,
    max_length: int = 512,
) -> dict[str, Any]:
    """Đối chứng `sentencepiece` thuần vs `AutoTokenizer` từng cặp để phát hiện lệch token ID."""
    exact = 0
    mismatches = 0
    max_id_diff = 0
    max_len_diff = 0
    first_mismatch: dict[str, Any] | None = None
    for idx, pair in enumerate(pairs):
        sp_ids, sp_mask = encode_xlmr_pair_sentencepiece(sp, [pair], max_length=max_length)
        hf_ids, hf_mask, _ = encode_xlmr_pair_hf(hf_tok, [pair], max_length=max_length)
        s_row, h_row = sp_ids[0], hf_ids[0]
        if s_row.shape == h_row.shape and np.array_equal(s_row, h_row) and np.array_equal(sp_mask[0], hf_mask[0]):
            exact += 1
            continue
        mismatches += 1
        len_diff = abs(int(s_row.size) - int(h_row.size))
        max_len_diff = max(max_len_diff, len_diff)
        common = min(int(s_row.size), int(h_row.size))
        diff_val = int(np.max(np.abs(s_row[:common] - h_row[:common]))) if common > 0 else 0
        max_id_diff = max(max_id_diff, diff_val)
        if first_mismatch is None:
            pos = next((i for i in range(common) if int(s_row[i]) != int(h_row[i])), common)
            first_mismatch = {
                "pair_index": idx,
                "sp_len": int(s_row.size),
                "hf_len": int(h_row.size),
                "first_diff_pos": pos,
                "sp_id_at_pos": int(s_row[pos]) if pos < s_row.size else None,
                "hf_id_at_pos": int(h_row[pos]) if pos < h_row.size else None,
            }
    return {
        "checked_pairs": len(pairs),
        "exact_match_pairs": exact,
        "token_id_mismatches": mismatches,
        "max_token_id_diff": max_id_diff,
        "max_len_diff": max_len_diff,
        "first_mismatch": first_mismatch,
    }


def resolve_sp_model_path(model_path: Path, explicit_sp: Path | None) -> Path:
    """Tìm `sentencepiece.bpe.model` cạnh tệp ONNX (hoặc fail-closed nếu thiếu)."""
    if explicit_sp is not None:
        checked = reject_sealed_path(explicit_sp, "sp_model")
        if not checked.is_file():
            raise FileNotFoundError(f"SentencePiece model not found: {checked}")
        return checked
    candidates = [model_path.parent / DEFAULT_SP_FILENAME]
    if model_path.parent.name == "onnx":
        candidates.append(model_path.parent.parent / DEFAULT_SP_FILENAME)
    for cand in candidates:
        checked = reject_sealed_path(cand, "sp_model")
        if checked.is_file():
            return checked
    raise FileNotFoundError(
        f"Could not find {DEFAULT_SP_FILENAME} next to {model_path}; pass --sp-model explicitly."
    )


def summarize_latency(values_ms: Sequence[float]) -> dict[str, float]:
    """Tóm tắt độ trễ `p50/p95/max/mean` bằng `numpy.percentile`."""
    if not values_ms:
        return {"n": 0, "p50_ms": 0.0, "p95_ms": 0.0, "max_ms": 0.0, "mean_ms": 0.0}
    arr = np.asarray(values_ms, dtype=np.float64)
    return {
        "n": int(arr.size),
        "p50_ms": round(float(np.percentile(arr, 50)), 2),
        "p95_ms": round(float(np.percentile(arr, 95)), 2),
        "max_ms": round(float(np.max(arr)), 2),
        "mean_ms": round(float(np.mean(arr)), 2),
    }


def configure_thread_env(threads: int) -> None:
    """Đặt số luồng OMP/MKL/OPENBLAS/HUE_OMP và chế độ offline cho ORT."""
    for var in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "HUE_OMP_THREADS"):
        os.environ[var] = str(threads)
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"


def _load_onnx_reranker(
    model_path: Path,
    *,
    tokenizer_mode: str,
    sp_path: Path | None,
    hf_dir: Path | None,
    threads: int,
) -> tuple[Any, frozenset[str], str, Any, Any]:
    import onnxruntime as ort

    opts = ort.SessionOptions()
    opts.intra_op_num_threads = threads
    opts.inter_op_num_threads = 1
    opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    # Nạp InferenceSession TRƯỚC SentencePieceProcessor để không chồng đỉnh RAM protobuf tạm.
    session = ort.InferenceSession(str(model_path), sess_options=opts, providers=["CPUExecutionProvider"])
    input_names = frozenset(inp.name for inp in session.get_inputs())
    if not {"input_ids", "attention_mask"} <= input_names:
        raise ValueError(f"ONNX reranker {model_path} missing required inputs; got {sorted(input_names)}")
    outputs = session.get_outputs()
    if not outputs:
        raise ValueError(f"ONNX reranker {model_path} defines no outputs")
    out_name = next((o.name for o in outputs if o.name == "logits"), outputs[0].name)

    sp = None
    hf_tok = None
    if sp_path is not None:
        import sentencepiece as spm

        sp = spm.SentencePieceProcessor(model_file=str(sp_path))
    if tokenizer_mode == "hf" or hf_dir is not None:
        from transformers import AutoTokenizer

        tok_dir = reject_sealed_path(hf_dir or model_path.parent, "hf_tokenizer_dir")
        hf_tok = AutoTokenizer.from_pretrained(str(tok_dir), local_files_only=True)
    return session, input_names, out_name, sp, hf_tok


def _score_pairs_onnx(
    session: Any,
    input_names: frozenset[str],
    out_name: str,
    pairs: Sequence[tuple[str, str]],
    *,
    encode_fn: Any,
    batch_size: int,
    max_length: int,
) -> list[float]:
    scores: list[float] = []
    for start in range(0, len(pairs), batch_size):
        chunk = pairs[start : start + batch_size]
        enc = encode_fn(chunk, max_length=max_length)
        input_ids, attention_mask = enc[0], enc[1]
        type_ids = enc[2] if len(enc) > 2 else None
        feed: dict[str, np.ndarray] = {"input_ids": input_ids, "attention_mask": attention_mask}
        if "token_type_ids" in input_names:
            feed["token_type_ids"] = type_ids if type_ids is not None else np.zeros_like(input_ids, dtype=np.int64)
        raw = np.asarray(session.run([out_name], feed)[0], dtype=np.float32)
        if raw.ndim == 2 and raw.shape[1] == 1:
            raw = raw[:, 0]
        elif raw.ndim != 1:
            raise ValueError(f"Unexpected reranker output shape: {raw.shape}")
        if raw.shape[0] != len(chunk):
            raise ValueError(f"Reranker output batch mismatch: {raw.shape[0]} != {len(chunk)}")
        for val in raw.tolist():
            fval = float(val)
            if not math.isfinite(fval):
                raise ValueError(f"Non-finite reranker logit: {val!r}")
            scores.append(fval)
    return scores


def parse_model_spec(raw: str) -> tuple[str, Path]:
    """Tách đối số `--model label=path` (hoặc `path` lấy tên file làm nhãn)."""
    if "=" in raw:
        label, path_str = raw.split("=", 1)
        label = label.strip()
        if not label:
            raise ValueError(f"Empty model label in --model {raw!r}")
    else:
        path_str = raw
        label = Path(raw).stem
    if label == "baseline_rrf":
        raise ValueError("Model label 'baseline_rrf' is reserved for the un-reranked baseline")
    path = reject_sealed_path(path_str.strip(), f"model:{label}")
    if not path.is_file():
        raise FileNotFoundError(f"ONNX reranker model not found for {label!r}: {path}")
    return label, path


def _run_dry_run(qrels_path: Path, ext_path: Path | None, include_r52: bool, top_k: int) -> dict[str, Any]:
    if qrels_path.is_file():
        queries, qrels_orig = load_qrels(qrels_path)
        source = "real_qrels_synthetic_ranking"
    else:
        queries = [
            {"id": "S1", "category": "direct_fact", "question": "Đại Nội Huế xây năm nào?"},
            {"id": "S2", "category": "comparative", "question": "So sánh lăng Tự Đức và lăng Khải Định"},
            {"id": "S3", "category": "multi_source", "question": "Ẩm thực cung đình và ca Huế"},
            {"id": "S4", "category": "conditional", "question": "Trời mưa ở Huế nên đi đâu?"},
        ]
        qrels_orig = {
            "S1": {"c1": 2, "c2": 1, "c3": 0},
            "S2": {"c4": 2, "c5": 0},
            "S3": {"c6": 1, "c7": 2},
            "S4": {"c8": 2, "c9": 1},
        }
        source = "synthetic_qrels_and_ranking"

    qrels_ext = None
    ext_added = 0
    if qrels_path.is_file() and ext_path is not None and ext_path.is_file():
        ext_payload = json.loads(reject_sealed_path(ext_path, "ext_labels").read_text(encoding="utf-8"))
        qrels_ext, ext_added = merge_ext_qrels(qrels_orig, ext_payload, include_r52_candidate=include_r52)

    # Xếp hạng giả lập tất định theo chunk_id (chỉ kiểm pipeline công thức, KHÔNG phải điểm mô hình thật).
    rankings = {qid: sorted(qmap.keys()) for qid, qmap in qrels_orig.items()}
    metrics = evaluate_rankings(queries, rankings, qrels_orig, qrels_ext=qrels_ext, k=top_k)
    assert_clean_runtime(allow_transformers=False)
    return {
        "dry_run": True,
        "cost_usd": 0.0,
        "source": source,
        "n_queries": len(queries),
        "ext_labels_added": ext_added,
        "torch_loaded": "torch" in sys.modules,
        "transformers_loaded": "transformers" in sys.modules,
        "synthetic_metrics": metrics,
    }


def _print_comparison_table(results: Mapping[str, Mapping[str, Any]], has_ext: bool) -> None:
    hdr = (
        f"{'Hệ thống':16s} | {'Bộ nhãn':12s} | {'nDCG@10':>8s} | {'nDCG\'@10':>8s} | "
        f"{'Unj':>4s} | {'[all0,all2]_fix':>15s} | {'MRR@10':>7s} | {'R@10':>7s} | "
        f"{'Comp':>6s} | {'Thường':>6s} | {'DF':>6s} | {'p50/p95/max ms'}"
    )
    print("\n" + hdr)
    print("-" * len(hdr))
    views = [("qrels_orig", "orig")]
    if has_ext:
        views.extend([
            ("llm_judged_ext_recomputed_idcg", "ext_recomp"),
            ("llm_judged_ext_fixed_idcg", "ext_fixed"),
        ])
    for name, block in results.items():
        lat = block.get("latency_ms")
        lat_str = f"{lat['p50_ms']:.1f}/{lat['p95_ms']:.1f}/{lat['max_ms']:.1f}" if lat else "—"
        for key, label in views:
            m = block["metrics"][key]
            b = m["sensitivity_fixed_idcg_clamped"]
            df_val = m["by_category"].get("direct_fact", {}).get("ndcg10", 0.0)
            print(
                f"{name:16s} | {label:12s} | {m['ndcg10']:8.6f} | {m['condensed_ndcg10']:8.6f} | "
                f"{m['unjudged_of_600']:4d} | [{b['all_0']:.3f}, {b['all_2']:.3f}] | "
                f"{m['mrr10']:7.4f} | {m['recall10']:7.4f} | {m['by_slice']['comparative']['ndcg10']:6.4f} | "
                f"{m['by_slice']['non_comparative']['ndcg10']:6.4f} | {df_val:6.4f} | {lat_str}"
            )


def _evaluate_one_model(
    label: str,
    model_path: Path,
    queries: Sequence[Mapping[str, Any]],
    cands_by_qid: Mapping[str, Sequence[Mapping[str, Any]]],
    qrels_orig: Mapping[str, Mapping[str, int]],
    qrels_ext: Mapping[str, Mapping[str, int]] | None,
    baseline_metrics: Mapping[str, Any],
    args: argparse.Namespace,
) -> dict[str, Any]:
    need_sp = args.tokenizer_mode == "sp" or args.check_tokenizer_parity
    sp_path = resolve_sp_model_path(model_path, args.sp_model) if need_sp else None
    hf_dir = args.hf_tokenizer_dir or (model_path.parent if args.check_tokenizer_parity else None)
    session, input_names, out_name, sp, hf_tok = _load_onnx_reranker(
        model_path,
        tokenizer_mode=args.tokenizer_mode,
        sp_path=sp_path,
        hf_dir=hf_dir,
        threads=args.threads,
    )
    if args.tokenizer_mode == "sp":
        encode_fn = functools.partial(encode_xlmr_pair_sentencepiece, sp)
    else:
        encode_fn = functools.partial(encode_xlmr_pair_hf, hf_tok)

    parity = None
    if args.check_tokenizer_parity:
        all_pairs = [(str(q["question"]), str(c["text"])) for q in queries for c in cands_by_qid[str(q["id"])]]
        if args.parity_limit > 0:
            all_pairs = all_pairs[: args.parity_limit]
        parity = check_tokenizer_parity(sp, hf_tok, all_pairs, max_length=args.max_length)

    for q in queries[: max(0, args.warmup)]:
        pairs = [(str(q["question"]), str(c["text"])) for c in cands_by_qid[str(q["id"])]]
        if pairs:
            _score_pairs_onnx(
                session, input_names, out_name, pairs,
                encode_fn=encode_fn, batch_size=args.batch_size, max_length=args.max_length,
            )

    rankings: dict[str, list[str]] = {}
    ms_list: list[float] = []
    for q in queries:
        qid = str(q["id"])
        cands = cands_by_qid[qid]
        if not cands:
            rankings[qid] = []
            ms_list.append(0.0)
            continue
        t0 = time.perf_counter()
        pairs = [(str(q["question"]), str(c["text"])) for c in cands]
        scores = _score_pairs_onnx(
            session, input_names, out_name, pairs,
            encode_fn=encode_fn, batch_size=args.batch_size, max_length=args.max_length,
        )
        score_map = {str(c["chunk_id"]): sc for c, sc in zip(cands, scores)}
        ordered = sorted(cands, key=lambda c: (-score_map[str(c["chunk_id"])], int(c["rank"]), str(c["chunk_id"])))
        ms_list.append((time.perf_counter() - t0) * 1000.0)
        rankings[qid] = [str(c["chunk_id"]) for c in ordered]

    lat = summarize_latency(ms_list)
    metrics = evaluate_rankings(
        queries, rankings, qrels_orig, qrels_ext=qrels_ext, k=args.top_k, baseline_result=baseline_metrics
    )
    return {
        "label": label,
        "model_path": str(model_path),
        "tokenizer_mode": args.tokenizer_mode,
        "sp_model": str(sp_path) if sp_path else None,
        "threads": args.threads,
        "batch_size": args.batch_size,
        "max_length": args.max_length,
        "tokenizer_parity": parity,
        "latency_ms": lat,
        "gate_g2_latency": {
            "pass_p95_2vcpu_260ms": lat["p95_ms"] <= G2_P95_2VCPU_MS,
            "pass_p95_4vcpu_140ms": lat["p95_ms"] <= G2_P95_4VCPU_MS,
        },
        "metrics": metrics,
    }


def build_parser(main_repo: Path) -> argparse.ArgumentParser:
    data_dir = main_repo / "data"
    ap = argparse.ArgumentParser(description="Đo $0 HueRerank-Mini ONNX trên R60 (qrels gốc vs llm_judged_ext).")
    ap.add_argument("--data-dir", type=Path, default=data_dir)
    ap.add_argument("--qrels", type=Path, default=None, help="Đường dẫn qrels_R60.json.")
    ap.add_argument("--ext-labels", type=Path, default=None, help="Đường dẫn r60_16_llm_labels.json.")
    ap.add_argument("--no-ext-labels", action="store_true", help="Bỏ qua tệp nhãn mở rộng LLM.")
    ap.add_argument(
        "--include-r52-candidate",
        action="store_true",
        help="Gộp thêm cặp ứng viên thứ 16 (R52, mặc định tắt để khớp metrics_comparison 15 cặp).",
    )
    ap.add_argument("--candidates", type=Path, default=None, help="File cache JSON/JSONL ứng viên đã trích.")
    ap.add_argument("--only-dump-candidates", action="store_true", help="Chỉ trích ứng viên từ Qdrant rồi lưu.")
    ap.add_argument("--dump-out", type=Path, default=None, help="Nơi lưu cache ứng viên (.jsonl hoặc .json).")
    ap.add_argument("--qdrant-url", default=None, help="Ghi đè URL Qdrant khi tải ứng viên trực tiếp.")
    ap.add_argument("--treatment", choices=["native_hybrid_rrf", "dense_bm25_rrf"], default="native_hybrid_rrf")
    ap.add_argument("--server-rrf", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--comparative-split", action=argparse.BooleanOptionalAction, default=True)
    ap.add_argument("--batch-embed", action="store_true")
    ap.add_argument("--pool", type=int, default=30)
    ap.add_argument("--rrf-k", type=int, default=60)
    ap.add_argument(
        "--model",
        action="append",
        default=[],
        help="Đường dẫn ONNX reranker (`label=path` hoặc `path`). Có thể truyền nhiều lần (fp32, int8).",
    )
    ap.add_argument("--tokenizer-mode", choices=["sp", "hf"], default="sp")
    ap.add_argument("--sp-model", type=Path, default=None, help="Đường dẫn tường minh tới sentencepiece.bpe.model.")
    ap.add_argument("--hf-tokenizer-dir", type=Path, default=None, help="Thư mục tokenizer HF (chỉ để đối chứng).")
    ap.add_argument("--check-tokenizer-parity", action="store_true", help="Đối chứng token ID `sp` vs `hf`.")
    ap.add_argument("--parity-limit", type=int, default=200, help="Số cặp tối đa đối chứng tokenizer (0 = tất cả).")
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--warmup", type=int, default=1)
    ap.add_argument("--top-k", type=int, default=10)
    ap.add_argument("--dry-run", action="store_true", help="Chạy kiểm offline không cần Qdrant/ONNX.")
    ap.add_argument("--out", type=Path, default=None, help="Đường dẫn JSON lưu báo cáo (tạo tệp mới theo giờ nếu bỏ).")
    return ap


def _validate_cli(args: argparse.Namespace) -> None:
    if args.threads < 1 or args.batch_size < 1 or args.pool < 1 or args.top_k < 1:
        raise SystemExit("ERROR: --threads, --batch-size, --pool, --top-k must be >= 1")
    if args.max_length < 4:
        raise SystemExit("ERROR: --max-length must be >= 4")
    if args.only_dump_candidates:
        if args.dump_out is None:
            raise SystemExit("ERROR: --only-dump-candidates requires --dump-out")
        if args.candidates is not None:
            raise SystemExit("ERROR: --only-dump-candidates cannot be combined with --candidates")
    reject_sealed_path(args.data_dir, "data_dir")
    for opt in ("qrels", "ext_labels", "candidates", "dump_out", "out", "sp_model", "hf_tokenizer_dir"):
        val = getattr(args, opt)
        if val is not None:
            reject_sealed_path(val, opt)
    for raw in args.model:
        path_part = raw.split("=", 1)[1] if "=" in raw else raw
        reject_sealed_path(path_part.strip(), "model")


def _load_optional_ext_qrels(
    ext_path: Path | None,
    *,
    explicit: bool,
    qrels_orig: Mapping[str, Mapping[str, int]],
    include_r52: bool,
) -> tuple[dict[str, dict[str, int]] | None, int, str | None]:
    if ext_path is None:
        return None, 0, None
    if not ext_path.is_file():
        if explicit:
            raise FileNotFoundError(f"Explicit --ext-labels file not found: {ext_path}")
        return None, 0, None
    ext_payload = json.loads(ext_path.read_text(encoding="utf-8"))
    merged, added = merge_ext_qrels(qrels_orig, ext_payload, include_r52_candidate=include_r52)
    return merged, added, str(ext_path)


def _resolve_candidates(
    args: argparse.Namespace,
    queries: Sequence[Mapping[str, Any]],
    *,
    require_text: bool,
    dump_path: Path | None,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any], str]:
    qids = [str(q["id"]) for q in queries]
    if args.candidates is not None:
        cands_by_qid, cand_meta = load_candidates(args.candidates, qids, require_text=require_text)
        return cands_by_qid, cand_meta, str(args.candidates)
    cands_by_qid, cand_meta = dump_candidates_from_qdrant(
        queries,
        data_dir=args.data_dir,
        treatment=args.treatment,
        server_rrf=args.server_rrf,
        comparative_split=args.comparative_split,
        batch_embed=args.batch_embed,
        pool=args.pool,
        rrf_k=args.rrf_k,
        qdrant_url=args.qdrant_url,
    )
    if dump_path is not None:
        save_candidates(dump_path, queries, cands_by_qid, cand_meta)
        cand_meta["saved_to"] = str(dump_path)
    return cands_by_qid, cand_meta, "live_qdrant"


def main(argv: Sequence[str] | None = None) -> int:
    main_repo = find_main_repo()
    args = build_parser(main_repo).parse_args(argv)
    _validate_cli(args)
    configure_thread_env(args.threads)

    qrels_path = reject_sealed_path(args.qrels or (args.data_dir / DEFAULT_QRELS_REL), "qrels")
    ext_explicit = args.ext_labels is not None
    ext_path = (
        None
        if args.no_ext_labels
        else reject_sealed_path(args.ext_labels or (args.data_dir / DEFAULT_EXT_LABELS_REL), "ext_labels")
    )
    protected = (qrels_path, ext_path, args.candidates)
    dump_path = guard_output_path(args.dump_out, protected, "dump_out") if args.dump_out is not None else None
    stamp = dt.datetime.now(dt.timezone.utc).astimezone().strftime("%Y%m%d_%H%M%S")
    default_out = args.data_dir / DEFAULT_OUT_DIR_REL / f"bench_r60_rerank_{stamp}.json"

    if args.dry_run:
        out_path = guard_output_path(args.out, protected, "out") if args.out is not None else None
        payload = _run_dry_run(qrels_path, ext_path, args.include_r52_candidate, args.top_k)
        if out_path is not None:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    out_path = guard_output_path(args.out or default_out, (*protected, dump_path), "out")
    queries, qrels_orig = load_qrels(qrels_path)
    qrels_ext, ext_added, ext_used = _load_optional_ext_qrels(
        ext_path, explicit=ext_explicit, qrels_orig=qrels_orig, include_r52=args.include_r52_candidate
    )
    model_specs = [parse_model_spec(raw) for raw in args.model]
    if len({lbl for lbl, _ in model_specs}) != len(model_specs):
        raise SystemExit("ERROR: duplicate model labels in --model")

    cands_by_qid, cand_meta, cand_source = _resolve_candidates(
        args, queries, require_text=bool(model_specs), dump_path=dump_path
    )
    if args.only_dump_candidates:
        assert_clean_runtime(allow_transformers=False)
        print(json.dumps({"status": "dumped", "cost_usd": 0.0, "meta": cand_meta}, ensure_ascii=False, indent=2))
        return 0

    base_rankings = {q["id"]: [str(c["chunk_id"]) for c in cands_by_qid[q["id"]]] for q in queries}
    base_metrics = evaluate_rankings(queries, base_rankings, qrels_orig, qrels_ext=qrels_ext, k=args.top_k)
    results: dict[str, dict[str, Any]] = {
        "baseline_rrf": {"metrics": base_metrics, "latency_ms": cand_meta.get("retrieval_latency_ms")}
    }
    for label, model_path in model_specs:
        results[label] = _evaluate_one_model(
            label, model_path, queries, cands_by_qid, qrels_orig, qrels_ext, base_metrics, args
        )
        gc.collect()

    assert_clean_runtime(allow_transformers=args.tokenizer_mode == "hf" or args.check_tokenizer_parity)
    _print_comparison_table(results, has_ext=qrels_ext is not None)
    report = {
        "generated_at": dt.datetime.now(dt.timezone.utc).astimezone().isoformat(),
        "cost_usd": 0.0,
        "qrels_path": str(qrels_path),
        "ext_labels_path": ext_used,
        "ext_labels_added": ext_added,
        "include_r52_candidate": args.include_r52_candidate,
        "candidates_source": cand_source,
        "candidates_meta": cand_meta,
        "top_k": args.top_k,
        "tokenizer_mode": args.tokenizer_mode,
        "torch_loaded": "torch" in sys.modules,
        "transformers_loaded": "transformers" in sys.modules,
        "results": results,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nĐã lưu: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
