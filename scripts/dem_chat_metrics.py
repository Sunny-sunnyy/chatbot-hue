#!/usr/bin/env python3
"""Đếm đủ 5 nguồn chi phí OpenAI của ĐÚNG một bản code trong log (0 USD, chỉ đọc).

(Gồm `chat_metrics`, `anh_metrics`, `so_tay done`, `ho_so done`, `slide_designer`.)

Log `backend/logs/application.log` dùng chung cho mọi bản đã chạy + pytest ⇒ đếm không lọc sẽ trộn lượt của bản cũ.
    python3 -I scripts/dem_chat_metrics.py                 # liệt kê các git_sha có trong log + số dòng + USD
    python3 -I scripts/dem_chat_metrics.py --sha <sha>     # chỉ bản đó: tổng hợp 5 nguồn, số lượt, tốc độ, tiền
    python3 -I scripts/dem_chat_metrics.py --sha HEAD      # bản của thư mục chứa script này
    … --jsonl  ⇒ in các dòng đã lọc (JSON) để script khác đọc tiếp
Mặc định bỏ lượt không tốn tiền (pytest dùng model giả); `--ca-luot-0-dong` để giữ.
"""
import argparse
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
METRIC_PREFIXES = (
    ("chat", "chat_metrics "),
    ("anh", "anh_metrics "),
    ("so_tay", "so_tay done "),
    ("ho_so", "ho_so done "),
    ("slide_designer", "slide_designer "),
)


def doc_tat_ca(log: Path):
    """Yield `(source_name, payload_dict)` across all 5 structured OpenAI metric log sources."""
    for line in log.open(encoding="utf-8", errors="replace"):
        for source_name, prefix in METRIC_PREFIXES:
            marker = f"{prefix}{{"
            idx = line.find(marker)
            if idx != -1:
                try:
                    obj = json.loads(line[idx + len(prefix) :])
                except json.JSONDecodeError:
                    break
                if isinstance(obj, dict):
                    yield source_name, obj
                break


def doc(log: Path):
    """Yield `chat_metrics` dicts (kept for backward compatibility)."""
    for source_name, obj in doc_tat_ca(log):
        if source_name == "chat":
            yield obj


def _usd_of(m: dict) -> float:
    base = 0.0
    val = m.get("usd")
    if isinstance(val, (int, float)) and not isinstance(val, bool) and val > 0:
        base = float(val)
    else:
        calls = m.get("llm_calls")
        if isinstance(calls, list):
            base = float(sum((c.get("usd") or 0) for c in calls if isinstance(c, dict)))
    usd_bo = m.get("usd_bo")
    if (
        m.get("sua_lich") is None
        and isinstance(usd_bo, (int, float))
        and not isinstance(usd_bo, bool)
        and usd_bo > 0
    ):
        base += float(usd_bo)
    return base


def _total_ms_of(source_name: str, m: dict):
    if source_name == "chat":
        return m.get("total_ms")
    if source_name == "anh":
        return m.get("ms_tong")
    if source_name in ("so_tay", "ho_so"):
        sec = m.get("seconds")
        return sec * 1000 if isinstance(sec, (int, float)) and not isinstance(sec, bool) else None
    return None


def co_tien(m: dict) -> bool:
    return m.get("model") != "probe" and _usd_of(m) > 0


def phan_vi(xs, p):
    xs = sorted(x for x in xs if x is not None)
    return "-" if not xs else f"{xs[min(len(xs) - 1, round(p * (len(xs) - 1)))] / 1000:.2f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--log", type=Path, default=GOC / "backend/logs/application.log")
    ap.add_argument("--sha", help="git_sha cần lọc; HEAD = bản của thư mục chứa script này")
    ap.add_argument(
        "--ca-luot-0-dong",
        action="store_true",
        help="giữ cả lượt không tốn tiền (pytest, lỗi trước model)",
    )
    ap.add_argument("--jsonl", action="store_true")
    a = ap.parse_args()
    entries = list(doc_tat_ca(a.log))
    if not a.sha:
        dem = Counter((m.get("git_sha") or "(dòng cũ, chưa có git_sha)") for _, m in entries)
        for sha, n in dem.most_common():
            paid = [m for _, m in entries if (m.get("git_sha") or "(dòng cũ, chưa có git_sha)") == sha and co_tien(m)]
            print(f"{sha:30s} {n:6d} dòng · có tiền {len(paid):5d} · {sum(_usd_of(m) for m in paid):.4f} USD")
        return
    sha = a.sha
    if sha == "HEAD":
        sha = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=GOC,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    cung_sha = [(src, m) for src, m in entries if m.get("git_sha") == sha]
    filtered = [(src, m) for src, m in cung_sha if a.ca_luot_0_dong or co_tien(m)]
    if a.jsonl:
        for src, m in filtered:
            print(json.dumps({"_nguon": src, **m}, ensure_ascii=False))
        return
    tong_usd = sum(_usd_of(m) for _, m in filtered)
    print(f"git_sha {sha}: {len(filtered)} lượt · {tong_usd:.4f} USD (bỏ {len(cung_sha) - len(filtered)} lượt 0 đồng)")
    chat_rows = [m for src, m in filtered if src == "chat"]
    nhom = defaultdict(list)
    for m in chat_rows:
        nhom[m.get("route")].append(m)
    for route, ms in sorted(nhom.items(), key=lambda kv: -len(kv[1])):
        ft, tt = [m.get("first_text_ms") for m in ms], [m.get("total_ms") for m in ms]
        print(
            f"  {str(route):16s} n={len(ms):4d} · {sum(_usd_of(m) for m in ms):.4f} USD"
            f" · chữ đầu p50 {phan_vi(ft, .5)} p95 {phan_vi(ft, .95)} s"
            f" · cả câu p50 {phan_vi(tt, .5)} p95 {phan_vi(tt, .95)} s"
            f" · từ chối {sum(bool(m.get('refusal')) for m in ms)}"
        )
    for src in ("anh", "so_tay", "ho_so", "slide_designer"):
        ms = [m for s, m in filtered if s == src]
        if not ms:
            continue
        tt = [_total_ms_of(src, m) for m in ms]
        lat = f" · thời gian p50 {phan_vi(tt, .5)} p95 {phan_vi(tt, .95)} s" if any(x is not None for x in tt) else ""
        print(f"  {src:16s} n={len(ms):4d} · {sum(_usd_of(m) for m in ms):.4f} USD{lat}")


if __name__ == "__main__":
    main()
