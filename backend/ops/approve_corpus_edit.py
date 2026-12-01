"""Step 2 / 2 — APPROVE a proposed corpus price patch: apply patch, git commit, and sync index.

CLI (run from `backend/`):
    uv run python -m ops.approve_corpus_edit data/de_xuat_kho/<timestamp>
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from core.settings_loader import BACKEND_DIR

from ops import corpus_price_patch as patch_lib

REPO_ROOT = BACKEND_DIR.parent


def _run_git(repo_dir: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-c", "core.quotepath=false", "-C", str(repo_dir), *args],
        capture_output=True,
        text=True,
    )


def _run_pre_apply_guards(
    repo_dir: Path,
    vet: dict[str, Any],
    patch_file: Path,
    article_rel_paths: list[str],
    trial_mode: bool,
) -> int | None:
    """Validate hashes, clean git state, chunker conditions, and patch boundaries before writing."""
    changed = [
        art
        for art, expected_hash in vet["bam_bai"].items()
        if hashlib.sha256((repo_dir / vet["ten_kho"] / art).read_bytes()).hexdigest() != expected_hash
    ]
    if changed:
        print(
            "DỪNG: các bài sau đã đổi từ lúc lập đề xuất — chạy lại lệnh đề xuất rồi đọc bản mới:\n  "
            + "\n  ".join(changed),
            file=sys.stderr,
        )
        return 2

    dirty = (
        []
        if trial_mode
        else [
            entry[3:]
            for entry in _run_git(repo_dir, "status", "--porcelain", "-z", "--", *article_rel_paths).stdout.split("\0")
            if entry
        ]
    )
    if dirty:
        print(
            "DỪNG, chưa áp gì: các bài sau đang có thay đổi chưa lưu bản ghi git "
            "— duyệt lúc này sẽ lưu luôn cả thay đổi đó.\n  "
            + "\n  ".join(dirty)
            + "\nLưu (git commit) hoặc bỏ thay đổi đó, chạy lại lệnh đề xuất, rồi duyệt.",
            file=sys.stderr,
        )
        return 2

    occurrences = [patch_lib.PriceOccurrence.from_dict(x) for x in vet["cac_lan"]]
    touched = patch_lib.find_touched_conditions(
        repo_dir / vet["ten_kho"] / "meta" / "full_corpus_conditions.json", occurrences
    )
    if touched:
        old_s = f"{vet['gia_cu']:,}".replace(",", ".")
        new_s = f"{vet['gia_moi']:,}".replace(",", ".")
        print(
            f"DỪNG, chưa áp gì: dòng sẽ sửa nằm trong khối mà file điều kiện của bộ chia đoạn "
            f"(`{vet['ten_kho']}/meta/full_corpus_conditions.json`) chép nguyên văn:\n  "
            + "\n  ".join(touched)
            + f"\nSửa tay {old_s} ⇒ {new_s} ở CẢ bài lẫn file điều kiện (cùng một lần), lưu bản ghi git, "
            "TẮT server, rồi từ `backend/` chạy `uv run python -m ingestion.cap_nhat_rieng`.",
            file=sys.stderr,
        )
        return 2

    check = _run_git(repo_dir, "apply", "--check", str(patch_file))
    if check.returncode != 0:
        print(f"DỪNG: file vá không áp được.\n{check.stderr.strip()}", file=sys.stderr)
        return 2

    patched_files = sorted(
        line.split("\t")[2]
        for line in _run_git(repo_dir, "apply", "--numstat", "-z", str(patch_file)).stdout.split("\0")
        if line.count("\t") == 2
    )
    if patched_files != sorted(article_rel_paths):
        extra = sorted(set(patched_files) ^ set(article_rel_paths))
        print(
            "DỪNG: file vá chạm file ngoài danh sách bài của đề xuất — không áp gì:\n  " + "\n  ".join(extra),
            file=sys.stderr,
        )
        return 2
    return None


def _check_index_before_apply(trial_sync_kwargs: dict[str, Any]) -> int | None:
    from ingestion import incremental_update

    if not trial_sync_kwargs and incremental_update.is_server_running():
        print(
            f"DỪNG, kho chưa đổi gì: server đang chạy (cổng {incremental_update.SERVER_PORT} đang mở). "
            "Tắt server rồi duyệt lại; bật lại sau khi lệnh xong.",
            file=sys.stderr,
        )
        return 3
    before = incremental_update.sync_incremental_index(dry_run=True, **trial_sync_kwargs)
    if not before["da_khop"]:
        print(
            "DỪNG, kho chưa đổi gì: chỉ mục đang lệch kho từ TRƯỚC lần sửa này ở các bài:\n  "
            + "\n  ".join(before["bai_doi"])
            + "\nCập nhật chỉ mục trước (`uv run python -m ingestion.cap_nhat_rieng`) rồi duyệt lại.",
            file=sys.stderr,
        )
        return 3
    return None


def _commit_approved_patch(repo_dir: Path, vet: dict[str, Any], article_rel_paths: list[str]) -> int | None:
    def fmt(val: int) -> str:
        return f"{val:,}".replace(",", ".")

    approved_count = sum(
        1 for x in vet["cac_lan"] if (x.get("judgment") or x.get("phan_doan")) == "dung"
    )
    commit_msg = (
        f"kb: price update — {vet['mo_ta']}: {fmt(vet['gia_cu'])} -> {fmt(vet['gia_moi'])} "
        f"({approved_count} places in {len(article_rel_paths)} articles; source: {vet['nguon']})"
    )
    for git_cmd in (("add", "--", *article_rel_paths), ("commit", "-m", commit_msg, "--", *article_rel_paths)):
        step = _run_git(repo_dir, *git_cmd)
        if step.returncode != 0:
            print(
                f"LỖI ở `git {git_cmd[0]}` — kho đã đổi trên đĩa nhưng CHƯA có bản ghi git; xem `git status`.\n"
                f"{step.stdout}{step.stderr}",
                file=sys.stderr,
            )
            return 2
    commit_sha = _run_git(repo_dir, "rev-parse", "--short", "HEAD").stdout.strip()
    print(f"Đã lưu bản ghi git {commit_sha} (chưa đẩy lên GitHub).")
    print(
        "Kiểm các bảng chép từ kho (từ backend/, không nạp env):\n"
        "  uv run pytest tests/test_events_by_date.py -q -k quotes_its_source\n"
        "  uv run pytest tests/test_itinerary_dining.py -q -k marked_closed"
    )
    return None


def _sync_index_after_apply(can_update: list[str], should_sync: bool, trial_sync_kwargs: dict[str, Any]) -> int:
    if not can_update:
        print("Các bài vừa sửa không nằm trong chỉ mục (file kiểm kê) — không cần cập nhật chỉ mục.")
        return 0
    if not should_sync:
        print(
            "CHƯA cập nhật chỉ mục (lệnh cập nhật riêng bài chưa có ở bản code này, "
            "hoặc kho vừa sửa không phải kho của server này).\n"
            "Tới khi cập nhật, server đang chạy vẫn trả lời theo giá cũ; "
            "server khởi động lại sẽ trả 409 cho mọi câu hỏi. Các bài cần cập nhật:\n  "
            + "\n  ".join(can_update)
        )
        return 3
    from ingestion import incremental_update

    try:
        res = incremental_update.sync_incremental_index(**trial_sync_kwargs)
    except incremental_update.ServerRunningError:
        print(
            "CHƯA cập nhật chỉ mục: server vừa được bật trong lúc duyệt. Kho ĐÃ sửa và đã có bản ghi git. "
            "Tắt server rồi chạy `uv run python -m ingestion.cap_nhat_rieng`.",
            file=sys.stderr,
        )
        return 3
    if sorted(res["bai_doi"]) != can_update:
        print(
            "CẦN XEM: chỉ mục đã được cập nhật, nhưng danh sách bài nó xử lý KHÁC các bài vừa sửa.\n"
            "  vừa sửa: " + ", ".join(can_update)
            + "\n  đã xử lý: " + ", ".join(sorted(res["bai_doi"]))
            + "\nLùi: `git revert` bản ghi vừa lưu rồi chạy `uv run python -m ingestion.cap_nhat_rieng`.",
            file=sys.stderr,
        )
        return 3
    print(
        f"Đã cập nhật chỉ mục cho {len(res['bai_doi'])} bài: tính lại {res['so_doan_tinh_lai']} đoạn, "
        f"{res['giay']} giây. Khởi động lại server để trợ lý trả lời theo giá mới."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Duyệt một đề xuất sửa kho (áp file vá, lưu bản ghi git, cập nhật chỉ mục)."
    )
    parser.add_argument("thu_muc", help="thư mục đề xuất do ops.de_xuat_sua_kho tạo")
    parser.add_argument("--goc", default=str(REPO_ROOT), help="gốc repo có kho cần sửa (mặc định: repo này)")
    parser.add_argument(
        "--thu",
        action="store_true",
        help="chỉ áp vào kho của --goc; không commit, không cập nhật chỉ mục (để thử trên bản chép)",
    )
    parser.add_argument(
        "--collection-thu",
        help="[thử đầu–cuối trên bản chép] tên collection thử để cập nhật thay cho collection đang chạy",
    )
    parser.add_argument(
        "--ban-ghi-thu",
        help="[thử đầu–cuối trên bản chép] thư mục bản ghi dựng + thống kê từ khoá của collection thử",
    )
    args = parser.parse_args(argv)
    if bool(args.collection_thu) != bool(args.ban_ghi_thu):
        parser.error("--collection-thu và --ban-ghi-thu đi cùng nhau")

    proposal_dir, repo_dir = Path(args.thu_muc).resolve(), Path(args.goc).resolve()
    if (args.thu or args.collection_thu) and repo_dir == REPO_ROOT:
        print(
            "DỪNG: --thu / --collection-thu chỉ dùng trên một bản chép — thêm --goc <gốc bản chép>. "
            "Chưa có gì được áp.",
            file=sys.stderr,
        )
        return 2

    vet = json.loads((proposal_dir / "vet.json").read_text(encoding="utf-8"))
    patch_file = proposal_dir / "de_xuat.patch"
    article_rel_paths = [f"{vet['ten_kho']}/{art}" for art in vet["bam_bai"]]
    if not article_rel_paths:
        print("Đề xuất này không có chỗ nào để sửa.")
        return 1

    can_update = sorted(
        art for art in vet["bam_bai"] if art not in set(vet.get("bai_ngoai_chi_muc", []))
    )
    trial_sync_kwargs = (
        {
            "corpus_dir": repo_dir / vet["ten_kho"],
            "collection": args.collection_thu,
            "build_record_dir": Path(args.ban_ghi_thu).resolve(),
        }
        if args.collection_thu
        else {}
    )
    should_sync = (
        not args.thu
        and bool(can_update)
        and importlib.util.find_spec("ingestion.incremental_update") is not None
        and (repo_dir == REPO_ROOT or bool(trial_sync_kwargs))
    )

    guard_err = _run_pre_apply_guards(repo_dir, vet, patch_file, article_rel_paths, args.thu)
    if guard_err is not None:
        return guard_err
    if should_sync:
        sync_err = _check_index_before_apply(trial_sync_kwargs)
        if sync_err is not None:
            return sync_err

    applied = _run_git(repo_dir, "apply", str(patch_file))
    if applied.returncode != 0:
        print(f"LỖI khi áp file vá.\n{applied.stderr.strip()}", file=sys.stderr)
        return 2
    diff_stat = _run_git(repo_dir, "diff", "--stat", "--", *article_rel_paths).stdout.rstrip()
    print(f"Đã áp vào {len(article_rel_paths)} bài:\n{diff_stat}")
    if args.thu:
        print("Chế độ thử: không commit, không cập nhật chỉ mục.")
        return 0

    commit_err = _commit_approved_patch(repo_dir, vet, article_rel_paths)
    if commit_err is not None:
        return commit_err
    return _sync_index_after_apply(can_update, should_sync, trial_sync_kwargs)


if __name__ == "__main__":
    sys.exit(main())
