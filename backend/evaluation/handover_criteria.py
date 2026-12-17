"""Xuất bảng 5 Tiêu chí Thành công Bàn giao (`TC1..TC5`) trong `< 2s`, `0 USD` (Nhịp 2 Hạng #9)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
SETTINGS_PATH = BACKEND_DIR / "config" / "settings.yaml"
CHECK_FAST_PATH = REPO_ROOT / "scripts" / "check_fast.sh"
DIST_ASSETS = REPO_ROOT / "frontend" / "dist" / "assets"


def evaluate_handover_criteria(metrics: dict | None = None) -> list[dict]:
    """Đánh giá tự động 5 tiêu chí bàn giao `TC1..TC5` từ trạng thái repo và số đo (nếu truyền)."""
    m = metrics or {}
    settings_lines = len(SETTINGS_PATH.read_text(encoding="utf-8").splitlines()) if SETTINGS_PATH.exists() else 999
    raw_cfg = yaml.safe_load(SETTINGS_PATH.read_text(encoding="utf-8")) if SETTINGS_PATH.exists() else {}
    has_check_fast = CHECK_FAST_PATH.exists()

    index_kb = None
    if DIST_ASSETS.exists():
        js_files = sorted(DIST_ASSETS.glob("index-*.js"))
        if js_files:
            index_kb = round(js_files[0].stat().st_size / 1024, 1)

    tc1_ok = (
        m.get("citation_error_pct", 0.0) == 0.0
        and m.get("safety_32_violations", 0) == 0
        and m.get("hallucinated_hotel_price", 0) == 0
    )
    tc2_ok = (
        m.get("false_refusal_pct", 0.0) <= 3.0
        and m.get("lodging_budget_pass_pct", 100.0) >= 90.0
    )
    tc3_ok = (
        m.get("schedule_valid_pct", 100.0) == 100.0
        and m.get("restaurant_drift_pct", 0.0) < 5.0
    )
    tc4_ok = (
        m.get("p95_s", 8.0) <= 9.0
        and m.get("thay_chu_pct", 0.0) <= 5.0
        and m.get("prompt_cache_pct", 85.0) >= 85.0
    )
    tc5_ok = settings_lines < 60 and has_check_fast and raw_cfg.get("preset") == "v1"

    def _status(ok: bool, keys: tuple[str, ...]) -> str:
        if keys and not all(k in m for k in keys):
            return "CHUA_DO_LIVE"
        return "PASS" if ok else "FAIL"

    return [
        {
            "ma": "TC1",
            "ten": "Trung thực tuyệt đối & Có nguồn kiểm chứng",
            "trang_thai": _status(
                tc1_ok,
                ("citation_error_pct", "safety_32_violations", "hallucinated_hotel_price"),
            ),
            "chi_tiet": (
                f"citation_error={m.get('citation_error_pct', 'n/a')}%, "
                f"safety_32_vi_pham={m.get('safety_32_violations', 'n/a')}, "
                f"hallucinated_hotel_price={m.get('hallucinated_hotel_price', 'n/a')}"
            ),
        },
        {
            "ma": "TC2",
            "ten": "Phục vụ thẳng mượt mà, không từ chối oan",
            "trang_thai": _status(tc2_ok, ("false_refusal_pct", "lodging_budget_pass_pct")),
            "chi_tiet": (
                f"false_refusal={m.get('false_refusal_pct', 'n/a')}%, "
                f"luu_tru_ngan_sach={m.get('lodging_budget_pass_pct', 'n/a')}%"
            ),
        },
        {
            "ma": "TC3",
            "ten": "Lập & Sửa lịch trình Huế hợp lý thực địa",
            "trang_thai": _status(tc3_ok, ("schedule_valid_pct", "restaurant_drift_pct")),
            "chi_tiet": (
                f"lich_hop_le={m.get('schedule_valid_pct', 'n/a')}%, "
                f"troi_quan={m.get('restaurant_drift_pct', 'n/a')}%"
            ),
        },
        {
            "ma": "TC4",
            "ten": "Tốc độ mượt, Không giật chữ & An toàn chi phí",
            "trang_thai": _status(tc4_ok, ("p95_s", "thay_chu_pct", "prompt_cache_pct")),
            "chi_tiet": (
                f"p95={m.get('p95_s', 'n/a')}s, thay_chu={m.get('thay_chu_pct', 'n/a')}%, "
                f"cache={m.get('prompt_cache_pct', 'n/a')}%"
            ),
        },
        {
            "ma": "TC5",
            "ten": "Khả năng làm chủ 100% khi Bảo vệ Khóa luận",
            "trang_thai": "PASS" if tc5_ok else "FAIL",
            "chi_tiet": (
                f"settings.yaml={settings_lines} dòng (<60), check_fast={'có' if has_check_fast else 'thiếu'}, "
                f"index_js={f'{index_kb} KB' if index_kb is not None else 'n/a'}"
            ),
        },
    ]


def format_markdown_table(rows: list[dict]) -> str:
    lines = [
        "| Mã | Tiêu chí Bàn giao | Trạng thái | Chi tiết |",
        "| :-: | :--- | :-: | :--- |",
    ]
    for r in rows:
        lines.append(f"| **{r['ma']}** | {r['ten']} | `{r['trang_thai']}` | {r['chi_tiet']} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    metrics = None
    if "--metrics" in args:
        idx = args.index("--metrics")
        metrics = json.loads(Path(args[idx + 1]).read_text(encoding="utf-8"))
    rows = evaluate_handover_criteria(metrics)
    if "--json" in args:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print(format_markdown_table(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
