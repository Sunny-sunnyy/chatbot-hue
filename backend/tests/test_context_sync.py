"""Kiểm đồng bộ Context Manifest ↔ 9 bảng JSON ↔ 269 bài Markdown (< 1s, 0 USD — Nhịp 2 Hạng #8)."""
import json
from pathlib import Path

import yaml
from core.settings_loader import load_settings
from llm import distances as kc

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
MANIFEST_PATH = BACKEND_DIR / "config" / "context_manifest.yaml"
KB_ROOT = REPO_ROOT / "knowledge-base-hue"


def _nested_get(data: dict, dotted_key: str):
    cur = data
    for part in dotted_key.split("."):
        cur = cur[part]
    return cur


def test_context_manifest_covers_all_9_tables_and_matches_settings():
    manifest = yaml.safe_load(MANIFEST_PATH.read_text(encoding="utf-8"))
    settings = load_settings(validate_private_paths=False)
    tables = manifest["tables"]
    assert len(tables) == 9
    for name, entry in tables.items():
        assert entry.get("nguon_goc"), f"{name} thiếu nguon_goc"
        assert entry.get("pham_vi_do_phu"), f"{name} thiếu pham_vi_do_phu"
        assert entry.get("ngay_ra_soat"), f"{name} thiếu ngay_ra_soat"
        cfg_val = _nested_get(settings, entry["settings_key"])
        assert cfg_val == entry["path"], f"{name} lệch path giữa manifest ({entry['path']}) và settings ({cfg_val})"
        abs_path = (BACKEND_DIR / entry["path"]).resolve()
        assert abs_path.exists(), f"{name} không tồn tại trên đĩa: {abs_path}"
        parsed = json.loads(abs_path.read_text(encoding="utf-8"))
        assert parsed, f"{name} JSON rỗng"


def test_diem_v17_sources_exist_in_kb_and_distance_covers_100_percent_sightseeing_points():
    settings = load_settings(validate_private_paths=False)
    a = settings["assistant"]
    d17 = json.loads((BACKEND_DIR / a["lich_trinh_bang_v2"]).read_text(encoding="utf-8"))["diem"]
    assert len(d17) == 65
    missing_md = [d["nguon"] for d in d17 if not (KB_ROOT / d["nguon"]).exists()]
    assert missing_md == [], f"Bài Markdown không tồn tại: {missing_md}"

    for d in d17:
        mo_ta = d.get("doan_mo_ta")
        if mo_ta is not None:
            assert mo_ta.startswith(d["nguon"] + "#"), f"doan_mo_ta lệch nguồn ở {d['id']}"

    bang_kc = kc.nap_bang(
        BACKEND_DIR / a["khoang_cach_bang"],
        BACKEND_DIR / a["lich_trinh_bang_v2"],
        path_toa_do=BACKEND_DIR / a["lich_trinh_toa_do"],
    )
    # 40 điểm OSRM + 23 điểm có tọa độ ở diem_toa_do_v12 (gồm cả điểm tối/quán) tra được qua Haversine
    assert len(bang_kc.ids) >= 41
    assert len(bang_kc.toa_do) >= 63
    # Chọn 1 điểm có tọa độ nhưng chưa nằm trong khoang_cach_v1.json (vd pho_tay / ca_hue)
    osrm_ids = {i for k in bang_kc.cap for i in k.split("|")}
    haversine_only = sorted(set(bang_kc.toa_do) - osrm_ids)
    assert len(haversine_only) >= 20
    res = kc.ket_qua(bang_kc, "dai_noi", haversine_only[0])
    assert "ước tính theo tọa độ" in res[0]
    assert "km" in res[0] and "phút" in res[0]
