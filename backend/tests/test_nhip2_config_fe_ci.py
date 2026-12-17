"""Kiểm thử Nhịp 2 Bước 2C (Hạng #9 settings.yaml < 60 dòng, Eval [11+], CI, handover_criteria + Hạng #10 FE 4G)."""
import time
from pathlib import Path

import yaml
from core.settings_loader import load_settings
from evaluation.faithfulness_eval import resolve_row_sources
from evaluation.handover_criteria import evaluate_handover_criteria, format_markdown_table

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent


def test_settings_yaml_under_60_lines_and_preset_v1_preserves_runtime_contract():
    raw_text = (BACKEND_DIR / "config" / "settings.yaml").read_text(encoding="utf-8")
    lines = raw_text.splitlines()
    assert len(lines) < 60, f"settings.yaml còn {len(lines)} dòng (cần < 60)"
    raw_yaml = yaml.safe_load(raw_text)
    assert raw_yaml["preset"] == "v1"
    # Các khóa deploy (`dong_goi.sh` & `dung_ngu_canh.py`) phải hiện tường minh trong YAML
    assert raw_yaml["full_corpus_generation"]["provider"] == "openai"
    assert raw_yaml["slide_designer_cfg"]["use_llm"] is False
    assert raw_yaml["assistant"]["so_tay"] is True
    assert raw_yaml["assistant"]["ho_so_chu_de"] is False

    full = load_settings(validate_private_paths=False)
    assert full["assistant"]["router"] is True
    assert full["assistant"]["kiem_trich_dan_cau"] is True
    assert full["assistant"]["nho_dap_cuoc_co_lich"] is True
    assert full["assistant"]["cong_cong_cu"] == "linh_hoat"
    assert len(full["full_corpus"]["embedding_models"]) == 1
    assert full["full_corpus"]["embedding_models"][0]["id"] == "intfloat/multilingual-e5-small"


def test_eval_resolves_citations_11_plus_from_serialized_sources():
    sources_15 = [
        {
            "id": i,
            "title": f"Nguồn {i}",
            "heading_path": ["Mục"],
            "excerpts": [f"Nội dung bằng chứng số {i}."],
            "source": f"heritages/bai_{i}.md",
        }
        for i in range(1, 16)
    ]
    resolved = resolve_row_sources({"sources": sources_15, "context_sources": 15}, resolver=None)
    assert len(resolved) == 15
    assert [s.id for s in resolved][-1] == 15


def test_handover_criteria_runs_under_2s_and_returns_5_tc():
    t0 = time.perf_counter()
    rows = evaluate_handover_criteria(
        {
            "citation_error_pct": 0.0,
            "safety_32_violations": 0,
            "hallucinated_hotel_price": 0,
            "false_refusal_pct": 0.0,
            "lodging_budget_pass_pct": 100.0,
            "schedule_valid_pct": 100.0,
            "restaurant_drift_pct": 0.0,
            "p95_s": 7.5,
            "thay_chu_pct": 0.0,
            "prompt_cache_pct": 89.0,
        }
    )
    elapsed = time.perf_counter() - t0
    assert elapsed < 2.0
    assert [r["ma"] for r in rows] == ["TC1", "TC2", "TC3", "TC4", "TC5"]
    assert all(r["trang_thai"] == "PASS" for r in rows)
    md = format_markdown_table(rows)
    assert "| **TC5** |" in md


def test_ci_tier1_workflow_is_valid_yaml_and_bans_pytest_n_auto():
    ci_path = REPO_ROOT / ".github" / "workflows" / "ci_tier1.yml"
    raw = ci_path.read_text(encoding="utf-8")
    assert "-n auto" not in raw
    parsed = yaml.safe_load(raw)
    assert "backend-fast" in parsed["jobs"]
    assert "frontend-build" in parsed["jobs"]


def test_frontend_map_mobile_panning_golden_spiral_and_no_attribution():
    tbd = (REPO_ROOT / "frontend" / "src" / "TrangBanDo.jsx").read_text(encoding="utf-8")
    bdl = (REPO_ROOT / "frontend" / "src" / "BanDoLich.jsx").read_text(encoding="utf-8")
    assert "dragging: true" in tbd
    assert "GOC_VANG" in tbd and "GOC_VANG" in bdl
    assert "attributionControl: false" in bdl


def test_g1_09_handover_criteria_requires_all_keys_not_fail_open():
    partial = {
        "citation_error_pct": 0.0,
        "safety_32_violations": 0,  # thiếu `hallucinated_hotel_price`
        "false_refusal_pct": 0.0,   # thiếu `lodging_budget_pass_pct`
        "schedule_valid_pct": 100.0,  # thiếu `restaurant_drift_pct`
        "p95_s": 7.0,               # thiếu `thay_chu_pct`, `prompt_cache_pct`
    }
    by_id = {r["ma"]: r["trang_thai"] for r in evaluate_handover_criteria(partial)}
    for tc in ("TC1", "TC2", "TC3", "TC4"):
        assert by_id[tc] == "CHUA_DO_LIVE", (tc, by_id[tc])
    full_tc1 = {**partial, "hallucinated_hotel_price": 0}
    assert {r["ma"]: r["trang_thai"] for r in evaluate_handover_criteria(full_tc1)}["TC1"] == "PASS"
    bad_tc1 = {**partial, "hallucinated_hotel_price": 1}
    assert {r["ma"]: r["trang_thai"] for r in evaluate_handover_criteria(bad_tc1)}["TC1"] == "FAIL"
