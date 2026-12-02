"""Incremental Qdrant index update for modified corpus articles without re-embedding untouched chunks.

CLI (run from `backend/`, stop server first when writing):
    uv run python -m ingestion.incremental_update --chi-xem
    uv run python -m ingestion.incremental_update
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import socket
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from core.schema import FullCorpusChunk, domain_for_source
from embedding.full_corpus import OpenRouterDenseRunner, create_dense_runner
from embedding.sparse import (
    SparseState,
    build_vocabulary_index,
    compute_corpus_identity,
    encode_sparse_document,
    fit_sparse_state,
    write_sparse_state,
)
from qdrant_client import QdrantClient, models
from vectorstore.points import FULL_CORPUS_BATCH_SIZE, build_full_corpus_point_batch, validate_full_corpus_point_inputs
from vectorstore.qdrant import SPARSE_VECTOR_NAME, client_from_settings, validate_full_corpus_collection_info
from vectorstore.upsert import FULL_CORPUS_SCROLL_LIMIT, upsert_full_corpus_batch, verify_full_corpus_collection

from ingestion.chunking.full_corpus_chunker import chunk_full_corpus
from ingestion.full_corpus_pipeline import (
    BUILD_RECORD_ROOT,
    QDRANT_TIMEOUT,
    SPARSE_STATE_PATH,
    candidate_by_id,
    phase4_settings,
)
from ingestion.source_state import (
    compute_corpus_state,
    discover_full_corpus_files,
    make_full_corpus_build_record,
    write_final_full_corpus_build_record,
)

UPDATING_SUFFIX = ".dang_cap_nhat"
SERVER_PORT = 8010


class ServerRunningError(RuntimeError):
    """Server port is open when a real index write is about to start."""


def is_server_running(port: int | None = None) -> bool:
    target_port = SERVER_PORT if port is None else port
    try:
        with socket.create_connection(("127.0.0.1", target_port), timeout=0.3):
            return True
    except OSError:
        return False


def settings_with_corpus(settings: dict[str, Any], corpus_dir: Path) -> dict[str, Any]:
    """Return settings copy pointing to a trial corpus directory and its conditions file."""
    root = Path(corpus_dir).resolve()
    fc = settings["full_corpus"]
    return {
        **settings,
        "full_corpus": {
            **fc,
            "knowledge_base": {**fc["knowledge_base"], "root_dir": str(root)},
            "conditions_file": str(root / "meta/full_corpus_conditions.json"),
        },
    }


def _fetch_existing_payloads(client: QdrantClient, collection: str) -> dict[str, dict[str, Any]]:
    payloads: dict[str, dict[str, Any]] = {}
    offset = None
    while True:
        records, offset = client.scroll(
            collection,
            limit=FULL_CORPUS_SCROLL_LIMIT,
            offset=offset,
            with_payload=True,
            with_vectors=False,
            timeout=QDRANT_TIMEOUT,
        )
        payloads.update({str(r.id): r.payload for r in records})
        if offset is None:
            return payloads


def _create_collection_snapshot(client: QdrantClient, collection: str) -> str:
    return client.create_snapshot(collection, wait=True).name


def _articles_with_hash_changes(old_record: dict[str, Any] | None, sources: dict[str, str]) -> list[str]:
    old_sources = ((old_record or {}).get("corpus") or {}).get("sources")
    if not isinstance(old_sources, dict):
        return []
    return sorted(art for art in set(old_sources) | set(sources) if old_sources.get(art) != sources.get(art))


def _rewrite_sparse_vectors(
    client: QdrantClient,
    collection: str,
    chunks: list[FullCorpusChunk],
    sparse_state: SparseState,
    vocab: dict[str, int],
) -> None:
    """Rewrite sparse vectors for untouched points because sparse weights depend on whole-corpus stats."""
    for start in range(0, len(chunks), FULL_CORPUS_BATCH_SIZE):
        points = []
        for chunk in chunks[start : start + FULL_CORPUS_BATCH_SIZE]:
            sparse_vec = encode_sparse_document(chunk.search_text, sparse_state, vocab)
            points.append(
                models.PointVectors(
                    id=chunk.point_id,
                    vector={
                        SPARSE_VECTOR_NAME: models.SparseVector(
                            indices=list(sparse_vec.indices),
                            values=list(sparse_vec.values),
                        )
                    },
                )
            )
        client.update_vectors(collection, points=points, wait=True, timeout=QDRANT_TIMEOUT)


def _resolve_sync_target(
    settings: dict[str, Any],
    candidate: Any,
    dry_run: bool,
    corpus_dir: Path | None,
    collection: str | None,
    build_record_dir: Path | None,
) -> tuple[dict[str, Any], str, Path]:
    trial_args = (corpus_dir, collection, build_record_dir)
    if any(x is not None for x in trial_args):
        if any(x is None for x in trial_args):
            raise ValueError("Chạy thử cần ĐỦ ba tham số: kho, collection, thu_muc_ban_ghi")
        if collection == candidate.collection_name:
            raise ValueError("Collection thử không được trùng tên collection đang chạy")
        if Path(build_record_dir).resolve() == BUILD_RECORD_ROOT.resolve():
            raise ValueError("Thư mục bản ghi thử không được trùng thư mục bản ghi dựng thật")
        return settings_with_corpus(settings, corpus_dir), collection, Path(build_record_dir)
    if not dry_run and is_server_running():
        raise ServerRunningError(
            f"cổng {SERVER_PORT} đang mở — server đang chạy sẽ trả lời trên chỉ mục đang ghi dở. "
            "Tắt server rồi chạy lại; chưa ghi gì."
        )
    return settings, candidate.collection_name, BUILD_RECORD_ROOT


def _backup_build_files(
    record_root: Path, current_record_path: Path | None, sparse_path: Path
) -> str:
    backup_dir = record_root / "sao_luu" / datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir.mkdir(parents=True, exist_ok=True)
    for file_path in (current_record_path, sparse_path):
        if file_path is not None and file_path.is_file():
            shutil.copy2(file_path, backup_dir / file_path.name)
    return str(backup_dir)


def _upsert_changed_chunks(
    client: QdrantClient,
    collection: str,
    changed_chunks: list[FullCorpusChunk],
    candidate: Any,
    sparse_state: SparseState,
    vocab: dict[str, int],
    providers: set[str],
) -> Any:
    if not changed_chunks:
        return None
    runner = create_dense_runner(candidate.dense_spec)
    try:
        runner.load()
        dense_matrix = runner.embed_documents_matrix([chunk.search_text for chunk in changed_chunks])
        validate_full_corpus_point_inputs(
            changed_chunks, dense_matrix, candidate.dense_spec.dimension, sparse_state, vocab
        )
        for start in range(0, len(changed_chunks), FULL_CORPUS_BATCH_SIZE):
            end = start + FULL_CORPUS_BATCH_SIZE
            batch = build_full_corpus_point_batch(
                changed_chunks[start:end], dense_matrix[start:end], sparse_state, vocab
            )
            upsert_full_corpus_batch(client, collection, batch, QDRANT_TIMEOUT)
        if isinstance(runner, OpenRouterDenseRunner):
            providers |= set(runner.providers_seen)
    except BaseException:
        runner.close()
        raise
    return runner


def _is_index_in_sync(
    extra_ids: list[str],
    changed_chunks: list[FullCorpusChunk],
    record_path: Path,
    old_record: dict[str, Any] | None,
    sources: dict[str, str],
    corpus_identity: str,
    sparse_path: Path,
) -> bool:
    if extra_ids or changed_chunks or not record_path.is_file() or old_record is None:
        return False
    corpus_meta = old_record.get("corpus") or {}
    sparse_meta = old_record.get("sparse") or {}
    if corpus_meta.get("sources") != sources or corpus_meta.get("identity") != corpus_identity:
        return False
    if not sparse_path.is_file():
        return False
    return hashlib.sha256(sparse_path.read_bytes()).hexdigest() == sparse_meta.get("state_sha256")


def sync_incremental_index(
    *,
    dry_run: bool = False,
    corpus_dir: Path | None = None,
    collection: str | None = None,
    build_record_dir: Path | None = None,
    client: QdrantClient | None = None,
) -> dict[str, Any]:
    """Synchronize Qdrant collection with the current markdown corpus on disk."""
    started = time.perf_counter()
    settings = phase4_settings()
    candidate = candidate_by_id(settings["full_corpus_runtime"]["candidate_id"])
    settings, target_collection, record_root = _resolve_sync_target(
        settings, candidate, dry_run, corpus_dir, collection, build_record_dir
    )
    record_path = record_root / f"{target_collection}.json"
    updating_path = record_path.with_name(record_path.name + UPDATING_SUFFIX)
    sparse_path = record_root / SPARSE_STATE_PATH.name
    dim = candidate.dense_spec.dimension

    root, article_paths = discover_full_corpus_files(settings)
    sources = compute_corpus_state(root, article_paths)
    chunks, chunk_err = chunk_full_corpus(settings)
    if chunk_err:
        raise ValueError(f"Chia đoạn kho lỗi, chưa ghi gì: {chunk_err}")
    corpus_identity = compute_corpus_identity(chunks)
    sparse_state = fit_sparse_state(chunks)
    vocab = build_vocabulary_index(sparse_state)
    expected_by_id = {chunk.point_id: chunk for chunk in chunks}

    owns_client = client is None
    client = client or client_from_settings(settings)
    runner = None
    try:
        validate_full_corpus_collection_info(client.get_collection(target_collection), dim)
        existing = _fetch_existing_payloads(client, target_collection)
        extra_ids = sorted(set(existing) - set(expected_by_id))
        changed_chunks = [c for c in chunks if existing.get(c.point_id) != c.to_qdrant_payload()]
        if record_path.is_file():
            current_record_path = record_path
        elif updating_path.is_file():
            current_record_path = updating_path
        else:
            current_record_path = None
        old_record = json.loads(current_record_path.read_text(encoding="utf-8")) if current_record_path else None
        changed_by_chunk = sorted({existing[i]["source"] for i in extra_ids} | {c.source for c in changed_chunks})
        changed_by_hash = _articles_with_hash_changes(old_record, sources)
        in_sync = _is_index_in_sync(
            extra_ids, changed_chunks, record_path, old_record, sources, corpus_identity, sparse_path
        )
        summary: dict[str, Any] = {
            "collection": target_collection,
            "chi_xem": dry_run,
            "da_khop": in_sync,
            "bai_doi": sorted(set(changed_by_chunk) | set(changed_by_hash)),
            "bai_doi_theo_doan": changed_by_chunk,
            "bai_doi_theo_bam": changed_by_hash,
            "so_doan_tinh_lai": len(changed_chunks),
            "so_diem_xoa": len(extra_ids),
            "so_diem": len(chunks),
            "so_bai": len(sources),
        }
        if dry_run or in_sync:
            return {**summary, "giay": round(time.perf_counter() - started, 1)}

        summary["ban_chup"] = _create_collection_snapshot(client, target_collection)
        summary["sao_luu"] = _backup_build_files(record_root, current_record_path, sparse_path)
        if record_path.is_file():
            record_path.replace(updating_path)

        if extra_ids:
            client.delete(
                target_collection,
                points_selector=models.PointIdsList(points=extra_ids),
                wait=True,
                timeout=QDRANT_TIMEOUT,
            )
        providers = set(((old_record or {}).get("dense") or {}).get("providers") or [])
        runner = _upsert_changed_chunks(
            client, target_collection, changed_chunks, candidate, sparse_state, vocab, providers
        )
        changed_ids = {chunk.point_id for chunk in changed_chunks}
        untouched = [chunk for chunk in chunks if chunk.point_id not in changed_ids]
        _rewrite_sparse_vectors(client, target_collection, untouched, sparse_state, vocab)

        samples: dict[str, str] = {}
        for chunk in chunks:
            samples.setdefault(domain_for_source(chunk.source), chunk.chunk_id)
        summary["kiem"] = verify_full_corpus_collection(
            client, target_collection, dim, chunks, tuple(samples.values()), QDRANT_TIMEOUT
        )
        if compute_corpus_state(*discover_full_corpus_files(settings)) != sources:
            raise ValueError("Kho đổi trong lúc lệnh đang chạy — chạy lại lệnh")

        sparse_sha256 = write_sparse_state(sparse_state, sparse_path)
        spec = candidate.dense_spec
        build_record = make_full_corpus_build_record(
            collection_name=target_collection,
            candidate_id=candidate.candidate_id,
            dense={"model_id": spec.model_id, "revision": spec.revision, "dimension": spec.dimension},
            sources=sources,
            chunk_count=len(chunks),
            corpus_identity=corpus_identity,
            sparse_state=sparse_state,
            sparse_state_sha256=sparse_sha256,
            providers=sorted(providers),
        )
        summary["bam_ban_ghi_dung"] = write_final_full_corpus_build_record(build_record, record_path)
        updating_path.unlink(missing_ok=True)
        return {**summary, "bam_thong_ke": sparse_sha256, "giay": round(time.perf_counter() - started, 1)}
    finally:
        if runner is not None:
            runner.close()
        if owns_client:
            client.close()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Cập nhật riêng phần chỉ mục của bài đã sửa (kéo collection về khớp kho)"
    )
    parser.add_argument("--chi-xem", action="store_true", help="chỉ in bài nào khác chỉ mục, không ghi gì")
    parser.add_argument("--kho", type=Path, help="[chạy thử] thư mục kho chép")
    parser.add_argument("--collection", help="[chạy thử] tên collection thử")
    parser.add_argument("--thu-muc-ban-ghi", type=Path, help="[chạy thử] nơi để file thống kê + bản ghi dựng thử")
    parser.add_argument("--ghi-ket-qua", type=Path, help="ghi kết quả (JSON) ra file này")
    args = parser.parse_args(argv)
    try:
        result = sync_incremental_index(
            dry_run=args.chi_xem,
            corpus_dir=args.kho,
            collection=args.collection,
            build_record_dir=args.thu_muc_ban_ghi,
        )
    except ServerRunningError as err:
        raise SystemExit(f"DỪNG: {err}")
    if args.ghi_ket_qua:
        args.ghi_ket_qua.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))
    if result["da_khop"]:
        print(
            "Chỉ mục ĐÃ KHỚP kho theo những thứ lệnh so (mã điểm + chữ của mọi điểm, "
            "bản ghi dựng, file thống kê từ khoá; vector không được đọc lại) — không ghi gì."
        )
    elif args.chi_xem:
        print(
            f"CHƯA khớp: {len(result['bai_doi'])} bài đổi, {result['so_doan_tinh_lai']} đoạn phải tính lại, "
            f"{result['so_diem_xoa']} điểm thừa. Chưa ghi gì."
        )
    else:
        print(
            f"XONG trong {result['giay']} giây: {len(result['bai_doi'])} bài đổi, "
            f"tính lại {result['so_doan_tinh_lai']} đoạn, xoá {result['so_diem_xoa']} điểm; "
            f"collection có {result['so_diem']} điểm. Bản chụp trước khi ghi: {result['ban_chup']}. "
            "Bật lại server để dùng chỉ mục mới."
        )


if __name__ == "__main__":
    main()
