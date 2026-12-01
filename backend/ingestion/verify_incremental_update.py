"""Read-only verification comparing an incremental index update against before-state and full rebuild.

CLI (run from `backend/`):
    uv run python -m ingestion.verify_incremental_update --truoc <col> --sau <col> --dung-lai <col> ...
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np
from core.settings_loader import load_settings
from embedding.full_corpus import create_dense_runner
from embedding.sparse import build_vocabulary_index, load_sparse_state
from qdrant_client import QdrantClient
from retrieval.full_corpus import FullCorpusRetrievalService, candidate_by_id
from vectorstore.qdrant import DENSE_VECTOR_NAME, SPARSE_VECTOR_NAME, client_from_settings
from vectorstore.upsert import FULL_CORPUS_SCROLL_LIMIT

DENSE_DIFF_THRESHOLD = 1e-5
GOLDEN_QUESTIONS_PATH = (
    Path(__file__).resolve().parents[2] / "knowledge-base-hue" / "evaluation" / "golden_full_corpus.jsonl"
)
QDRANT_TIMEOUT = 30


@dataclass(frozen=True)
class QdrantPointRecord:
    """Single point read from Qdrant: payload, dense vector (float32), and sparse vector."""

    payload: dict[str, Any]
    dense: np.ndarray
    sparse: tuple[tuple[int, ...], tuple[float, ...]]


def read_collection_points(client: QdrantClient, collection_name: str) -> dict[str, QdrantPointRecord]:
    """Read every point from a Qdrant collection keyed by point ID."""
    points: dict[str, QdrantPointRecord] = {}
    offset = None
    while True:
        records, offset = client.scroll(
            collection_name,
            limit=FULL_CORPUS_SCROLL_LIMIT,
            offset=offset,
            with_payload=True,
            with_vectors=True,
            timeout=QDRANT_TIMEOUT,
        )
        for rec in records:
            sparse_vec = rec.vector.get(SPARSE_VECTOR_NAME)
            points[str(rec.id)] = QdrantPointRecord(
                payload=rec.payload,
                dense=np.asarray(rec.vector[DENSE_VECTOR_NAME], dtype=np.float32),
                sparse=(tuple(sparse_vec.indices), tuple(sparse_vec.values)) if sparse_vec is not None else ((), ()),
            )
        if offset is None:
            return points


def _sample_ids(ids: set[str] | list[str]) -> str:
    return ", ".join(sorted(ids)[:3])


def compare_with_rebuild(
    after_pts: dict[str, QdrantPointRecord],
    rebuild_pts: dict[str, QdrantPointRecord],
    threshold: float = DENSE_DIFF_THRESHOLD,
) -> tuple[list[str], dict[str, Any]]:
    """Criterion 1: compare incrementally updated collection against full rebuild."""
    errors: list[str] = []
    missing = rebuild_pts.keys() - after_pts.keys()
    extra = after_pts.keys() - rebuild_pts.keys()
    if missing:
        errors.append(
            f"{len(missing)} điểm có ở bản dựng lại mà thiếu ở bản cập nhật riêng (ví dụ {_sample_ids(missing)})"
        )
    if extra:
        errors.append(
            f"{len(extra)} điểm thừa ở bản cập nhật riêng, bản dựng lại không có (ví dụ {_sample_ids(extra)})"
        )
    common = after_pts.keys() & rebuild_pts.keys()
    diff_payload = [i for i in common if after_pts[i].payload != rebuild_pts[i].payload]
    diff_sparse = [i for i in common if after_pts[i].sparse != rebuild_pts[i].sparse]
    dense_diff = {i: float(np.abs(after_pts[i].dense - rebuild_pts[i].dense).max()) for i in common}
    over_threshold = [i for i, d in dense_diff.items() if not d <= threshold]
    if diff_payload:
        errors.append(f"{len(diff_payload)} điểm khác payload với bản dựng lại (ví dụ {_sample_ids(diff_payload)})")
    if diff_sparse:
        errors.append(
            f"{len(diff_sparse)} điểm khác vector từ khoá với bản dựng lại (ví dụ {_sample_ids(diff_sparse)})"
        )
    if over_threshold:
        errors.append(
            f"{len(over_threshold)} điểm có vector nghĩa lệch quá {threshold:g} "
            f"so với bản dựng lại (ví dụ {_sample_ids(over_threshold)})"
        )
    return errors, {
        "so_diem_chung": len(common),
        "lech_vector_nghia_lon_nhat": max(dense_diff.values(), default=0.0),
        "vector_nghia_giong_tung_byte": sum(
            after_pts[i].dense.tobytes() == rebuild_pts[i].dense.tobytes() for i in common
        ),
    }


def compare_with_before(
    before_pts: dict[str, QdrantPointRecord],
    after_pts: dict[str, QdrantPointRecord],
    edited_articles: set[str],
) -> tuple[list[str], dict[str, Any]]:
    """Criterion 2: untouched text keeps byte-identical dense vectors; all edits stay in `edited_articles`."""
    errors: list[str] = []
    common = before_pts.keys() & after_pts.keys()
    unchanged_text = {i for i in common if before_pts[i].payload == after_pts[i].payload}
    reembedded_unchanged = [
        i for i in unchanged_text if before_pts[i].dense.tobytes() != after_pts[i].dense.tobytes()
    ]
    if reembedded_unchanged:
        errors.append(
            f"{len(reembedded_unchanged)} điểm không đổi chữ mà vector nghĩa đã đổi so với trước "
            f"(ví dụ {_sample_ids(reembedded_unchanged)})"
        )
    touched_articles = (
        {after_pts[i].payload["source"] for i in after_pts.keys() - before_pts.keys()}
        | {before_pts[i].payload["source"] for i in before_pts.keys() - after_pts.keys()}
        | {after_pts[i].payload["source"] for i in common - unchanged_text}
    )
    undeclared = touched_articles - edited_articles
    if undeclared:
        errors.append(
            f"{len(undeclared)} bài có điểm thay đổi mà không khai là đã sửa (ví dụ {_sample_ids(undeclared)})"
        )
    untouched = edited_articles - touched_articles
    if untouched:
        errors.append(
            f"{len(untouched)} bài khai là đã sửa nhưng không điểm nào của nó đổi (ví dụ {_sample_ids(untouched)})"
        )
    return errors, {
        "diem_giu_chu": len(unchanged_text),
        "diem_moi": len(after_pts.keys() - before_pts.keys()),
        "diem_bi_xoa": len(before_pts.keys() - after_pts.keys()),
        "diem_doi_chu": len(common - unchanged_text),
        "bai_co_thay_doi": len(touched_articles),
        "diem_giu_chu_ma_vector_tu_khoa_doi": sum(
            before_pts[i].sparse != after_pts[i].sparse for i in unchanged_text
        ),
    }


def compare_state_files(
    after_sparse_path: Path,
    rebuild_sparse_path: Path,
    after_record_path: Path,
    rebuild_record_path: Path,
) -> list[str]:
    """Criterion 3: sparse state bytes and build record metadata match (excluding collection_name)."""
    errors: list[str] = []
    if after_sparse_path.read_bytes() != rebuild_sparse_path.read_bytes():
        errors.append("file thống kê từ khoá của bản cập nhật riêng khác bản dựng lại")
    records = [json.loads(p.read_text(encoding="utf-8")) for p in (after_record_path, rebuild_record_path)]
    for rec in records:
        rec.pop("collection_name", None)
    if records[0] != records[1]:
        diff_keys = sorted(k for k in records[0].keys() | records[1].keys() if records[0].get(k) != records[1].get(k))
        errors.append(f"bản ghi dựng của bản cập nhật riêng khác bản dựng lại ở mục: {', '.join(diff_keys)}")
    return errors


def compare_search_results(
    after_service: FullCorpusRetrievalService,
    rebuild_service: FullCorpusRetrievalService,
    questions: list[str],
) -> tuple[list[str], dict[str, Any]]:
    """Criterion 4: every question produces the exact same ordered document IDs in both collections."""
    mismatches = [
        idx
        for idx, q in enumerate(questions)
        if [d.id for d in after_service.search(q).documents]
        != [d.id for d in rebuild_service.search(q).documents]
    ]
    errors = (
        [
            f"{len(mismatches)} / {len(questions)} câu hỏi ra danh sách đoạn khác nhau giữa "
            f"bản cập nhật riêng và bản dựng lại (số thứ tự câu: {mismatches[:10]})"
        ]
        if mismatches
        else []
    )
    return errors, {"so_cau": len(questions), "so_cau_lech": len(mismatches)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="So bản cập nhật riêng với chỉ mục trước khi sửa và với bản dựng lại toàn bộ (chỉ đọc)"
    )
    parser.add_argument("--truoc", required=True, help="collection trước khi sửa kho")
    parser.add_argument("--sau", required=True, help="collection thử sau khi cập nhật riêng")
    parser.add_argument("--dung-lai", required=True, help="collection thử dựng lại toàn bộ từ kho đã sửa")
    parser.add_argument("--bai", nargs="*", default=[], help="giá trị `source` của các bài đã sửa / thêm / xoá")
    parser.add_argument("--thong-ke-sau", required=True, type=Path)
    parser.add_argument("--thong-ke-dung-lai", required=True, type=Path)
    parser.add_argument("--ban-ghi-sau", required=True, type=Path)
    parser.add_argument("--ban-ghi-dung-lai", required=True, type=Path)
    parser.add_argument("--nguong", type=float, default=DENSE_DIFF_THRESHOLD)
    parser.add_argument(
        "--cau-hoi",
        type=Path,
        default=GOLDEN_QUESTIONS_PATH,
        help="file jsonl, mỗi dòng có khoá `question`",
    )
    args = parser.parse_args(argv)

    settings = load_settings()
    runtime = settings["full_corpus_runtime"]
    client = client_from_settings(settings)
    runner = create_dense_runner(candidate_by_id(runtime["candidate_id"]).dense_spec)
    try:
        before_pts, after_pts, rebuild_pts = (
            read_collection_points(client, name) for name in (args.truoc, args.sau, args.dung_lai)
        )
        checks = [
            (
                "1. bản cập nhật riêng ↔ bản dựng lại toàn bộ",
                *compare_with_rebuild(after_pts, rebuild_pts, args.nguong),
            ),
            (
                "2. bản cập nhật riêng ↔ chỉ mục trước khi sửa",
                *compare_with_before(before_pts, after_pts, set(args.bai)),
            ),
            (
                "3. file thống kê từ khoá + bản ghi dựng",
                compare_state_files(args.thong_ke_sau, args.thong_ke_dung_lai, args.ban_ghi_sau, args.ban_ghi_dung_lai),
                {},
            ),
        ]

        def make_service(col_name: str, sparse_file: Path) -> FullCorpusRetrievalService:
            state = load_sparse_state(sparse_file)
            return FullCorpusRetrievalService(
                replace(candidate_by_id(runtime["candidate_id"]), collection_name=col_name),
                runtime["retrieval_treatment"],
                runtime["reranker"],
                runner,
                state,
                build_vocabulary_index(state),
                client,
            )

        questions = [
            json.loads(line)["question"]
            for line in args.cau_hoi.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        runner.load()
        checks.append(
            (
                "4. kết quả tìm của bộ câu hỏi",
                *compare_search_results(
                    make_service(args.sau, args.thong_ke_sau),
                    make_service(args.dung_lai, args.thong_ke_dung_lai),
                    questions,
                ),
            )
        )
    finally:
        runner.close()
        client.close()

    print(f"số điểm: trước {len(before_pts)} · sau {len(after_pts)} · dựng lại {len(rebuild_pts)}")
    for title, errs, counts in checks:
        label = "ĐẠT      " if not errs else "KHÔNG ĐẠT"
        extra = f" — {json.dumps(counts, ensure_ascii=False)}" if counts else ""
        print(f"{label} {title}{extra}")
        for err in errs:
            print(f"    - {err}")
    return 1 if any(errs for _, errs, _ in checks) else 0


if __name__ == "__main__":
    sys.exit(main())
