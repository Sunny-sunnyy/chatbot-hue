"""Step 1 / 2 — PROPOSE a corpus price patch without modifying the knowledge base.

CLI (run from `backend/`):
    uv run python -m ops.propose_corpus_edit --gia "vé vào cổng Đại Nội, người lớn" --cu 200.000 --moi 250.000 --nguon "https://…"
    uv run python -m ops.propose_corpus_edit --noi "Đại Nội"
"""

from __future__ import annotations

import argparse
import asyncio
import copy
import dataclasses
import datetime as dt
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from core.settings_loader import BACKEND_DIR, load_settings
from ingestion.source_state import discover_full_corpus_files

from ops import corpus_price_patch as patch_lib

REPO_ROOT = BACKEND_DIR.parent
MODEL_TIMEOUT_SECONDS = 180


def list_corpus_articles(settings: dict[str, Any], corpus_root: Path) -> tuple[list[str], set[str]]:
    """Return `(all_articles_including_excluded, excluded_from_index)` using indexer discovery."""
    cloned = copy.deepcopy(settings)
    kb = cloned["full_corpus"]["knowledge_base"]
    kb["root_dir"] = str(corpus_root)
    _, indexed = discover_full_corpus_files(cloned)
    kb["exclude_files"] = []
    _, all_articles = discover_full_corpus_files(cloned)
    return all_articles, set(all_articles) - set(indexed)


def print_prices_near_place(corpus_root: Path, articles: list[str], place_name: str) -> None:
    """Print money amounts (>= 1.000 VND) appearing on lines mentioning `place_name`."""
    counts: Counter[int] = Counter()
    examples: dict[int, str] = {}
    for article in articles:
        for line_no, line in enumerate((corpus_root / article).read_text(encoding="utf-8").splitlines(), 1):
            if place_name.casefold() not in line.casefold():
                continue
            for match in patch_lib.PRICE_NUMBER_RE.finditer(line):
                val = patch_lib.parse_number_value(match["so"], match["dv"])
                if val and val >= 1000 and (match["dv"] or not match["so"].isdigit()):
                    counts[val] += 1
                    examples.setdefault(val, f"{Path(article).stem}, dòng {line_no}: {line.strip()[:140]}")
    if not counts:
        print(f"Không dòng nào trong kho vừa nhắc «{place_name}» vừa có số tiền.")
        return
    print(f"Các số tiền đứng cùng dòng với «{place_name}» trong kho (số lần · ví dụ một dòng):")
    for val, freq in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {patch_lib.format_thousands(val):>12} · {freq:>2} lần · {examples[val]}")
    print(
        '\nChọn đúng mức giá đã đổi rồi chạy lại với --gia "<mô tả mức giá>" '
        "--cu <giá cũ> --moi <giá mới> --nguon <link hoặc nơi lấy giá>."
    )


def _check_external_tables(
    settings: dict[str, Any], corpus_root: Path, proposal: patch_lib.PriceEditProposal, old_price: int
) -> tuple[list[tuple[str, int]], list[tuple[str, str, str]]]:
    external_counts: list[tuple[str, int]] = []
    drifted_tables: list[tuple[str, str, str]] = []
    old_articles = {
        article: (corpus_root / article).read_text(encoding="utf-8")
        for article in proposal.updated_articles
    }
    for cfg_val in settings.get("assistant", {}).values():
        if isinstance(cfg_val, str) and cfg_val.endswith(".json") and (BACKEND_DIR / cfg_val).exists():
            table_path = BACKEND_DIR / cfg_val
            count = patch_lib.count_in_external_file(table_path, old_price)
            if count:
                external_counts.append((table_path.name, count))
            for article, sentence in patch_lib.find_changed_copied_sentences(
                table_path, old_articles, proposal.updated_articles
            ):
                drifted_tables.append((table_path.name, article, sentence))
    return external_counts, drifted_tables


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Đề xuất sửa kho khi một mức giá đổi (không ghi kho).")
    parser.add_argument("--gia", help='mô tả mức giá đã đổi, lời thường — ví dụ "vé vào cổng Đại Nội, người lớn"')
    parser.add_argument("--cu", help="giá cũ kho đang ghi, ví dụ 200.000")
    parser.add_argument("--moi", help="giá mới, ví dụ 250.000")
    parser.add_argument("--nguon", help="link hoặc nơi bạn lấy giá mới (ghi vào mục Nguồn dữ liệu của bài)")
    parser.add_argument(
        "--noi",
        help="chỉ hỏi kho: in các số tiền đang đứng cạnh tên nơi này rồi dừng (không gọi model)",
    )
    parser.add_argument("--goc", default=str(REPO_ROOT), help="gốc repo có kho cần đọc (mặc định: repo này)")
    parser.add_argument("--ra", help="thư mục ghi đề xuất (mặc định: data/de_xuat_kho/<ngày_giờ>/)")
    args = parser.parse_args(argv)

    settings = load_settings(validate_private_paths=False)
    repo_dir = Path(args.goc).resolve()
    kb_dir = (BACKEND_DIR / settings["full_corpus"]["knowledge_base"]["root_dir"]).resolve()
    kb_rel = kb_dir.relative_to(REPO_ROOT).as_posix()
    corpus_root = repo_dir / kb_rel
    articles, non_indexed = list_corpus_articles(settings, corpus_root)

    if not args.cu:
        if not args.noi:
            parser.error('thiếu --cu (giá cũ). Chưa biết kho đang ghi bao nhiêu thì chạy: --noi "<tên nơi>"')
        print_prices_near_place(corpus_root, articles, args.noi)
        return 0
    if not (args.gia and args.moi and args.nguon):
        parser.error("cần đủ --gia (mô tả mức giá), --cu, --moi và --nguon")
    old_price = patch_lib.parse_price_vnd(args.cu)
    new_price = patch_lib.parse_price_vnd(args.moi)
    if old_price == new_price:
        parser.error("giá mới bằng giá cũ — không có gì để sửa")

    occurrences = patch_lib.scan_corpus(corpus_root, articles, non_indexed, old_price)
    if not occurrences:
        print(f"Kho không có chỗ nào ghi con số {patch_lib.format_thousands(old_price)}. Không có gì để đề xuất.")
        return 1
    article_hits = len({occ.article_path for occ in occurrences})
    print(
        f"Con số {patch_lib.format_thousands(old_price)} xuất hiện {len(occurrences)} lần ở {article_hits} bài. "
        f"Đang hỏi model từng chỗ có phải «{args.gia}» không…"
    )

    from llm.generator_openai_full_corpus import CallLog, OpenAIFullCorpusGenerator

    settings["full_corpus_generation"]["timeout_seconds"] = MODEL_TIMEOUT_SECONDS
    generator = OpenAIFullCorpusGenerator.from_environment(settings)
    call_log = CallLog()
    anomalies = asyncio.run(
        patch_lib.judge_occurrences(generator, args.gia, old_price, occurrences, call_log, MODEL_TIMEOUT_SECONDS)
    )
    cost_usd = sum(c.get("usd") or 0 for c in call_log.calls)

    now = dt.datetime.now()
    proposal = patch_lib.build_proposal(
        corpus_root, kb_rel, occurrences, old_price, new_price, args.gia, args.nguon, now.strftime("%d/%m/%Y")
    )
    default_out = REPO_ROOT / "data" / "de_xuat_kho" / now.strftime("%Y-%m-%d_%H%M%S")
    out_dir = Path(args.ra).resolve() if args.ra else default_out
    out_dir.mkdir(parents=True, exist_ok=False)

    def git(*cmd: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-c", "core.quotepath=false", "-C", str(repo_dir), *cmd],
            capture_output=True,
            text=True,
        )

    kb_commit = git("rev-parse", "--short", "HEAD").stdout.strip() or "không rõ"
    approve_cmd = f'uv run python -m ops.duyet_sua_kho "{out_dir}"' + (
        "" if repo_dir == REPO_ROOT else f' --goc "{repo_dir}"'
    )
    external_counts, drifted_tables = _check_external_tables(settings, corpus_root, proposal, old_price)
    touched_conditions = patch_lib.find_touched_conditions(
        corpus_root / "meta" / "full_corpus_conditions.json", proposal.occurrences
    )

    (out_dir / "de_xuat.patch").write_text(proposal.patch_text, encoding="utf-8")
    (out_dir / "DE_XUAT.md").write_text(
        patch_lib.render_proposal_markdown(
            proposal,
            description=args.gia,
            old_price=old_price,
            new_price=new_price,
            source_ref=args.nguon,
            timestamp_str=now.strftime("%H:%M %d/%m/%Y"),
            kb_commit=kb_commit,
            cost_usd=cost_usd,
            model=generator.model,
            approve_cmd=approve_cmd,
            external_counts=external_counts,
            drifted_tables=drifted_tables,
            touched_conditions=touched_conditions,
            anomalies=anomalies,
        ),
        encoding="utf-8",
    )
    (out_dir / "vet.json").write_text(
        json.dumps(
            {
                "luc": now.isoformat(timespec="seconds"),
                "mo_ta": args.gia,
                "gia_cu": old_price,
                "gia_moi": new_price,
                "nguon": args.nguon,
                "ten_kho": kb_rel,
                "ban_kho": kb_commit,
                "model": generator.model,
                "usd": cost_usd,
                "cac_lan_goi_model": call_log.calls,
                "bam_bai": {
                    art: hashlib.sha256((corpus_root / art).read_bytes()).hexdigest()
                    for art in proposal.updated_articles
                },
                "bai_ngoai_chi_muc": sorted(b for b in proposal.updated_articles if b in non_indexed),
                "dieu_la": anomalies,
                "xem_lai": proposal.review_lines,
                "bang_lech": drifted_tables,
                "bang_co_gia_cu": external_counts,
                "cac_lan": [dataclasses.asdict(x) for x in occurrences],
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )

    counts = Counter(x.judgment for x in occurrences)
    print(
        f"Sẽ sửa {counts['dung']} chỗ ở {len(proposal.updated_articles)} bài · "
        f"không rõ {counts['khong_ro']} · không phải giá này {counts['khong']} · model {cost_usd:.4f} USD"
    )
    if proposal.patch_text:
        check = git("apply", "--check", str(out_dir / "de_xuat.patch"))
        if check.returncode != 0:
            print(
                f"LỖI: file vá không áp được vào kho hiện tại — KHÔNG duyệt đề xuất này.\n{check.stderr.strip()}",
                file=sys.stderr,
            )
            return 2
    print(f"Kho CHƯA đổi. Đọc: {out_dir / 'DE_XUAT.md'}")
    if proposal.patch_text:
        print(f"Duyệt (từ backend/): {approve_cmd}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
