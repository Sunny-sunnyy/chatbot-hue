"""Kiểm thử Nhịp 3 Bước 3B (`F5` chip 1-chạm đổi buổi mưa có mái che trên `LichV2.jsx` kèm Hoàn tác — 0 USD)."""
from pathlib import Path
from types import SimpleNamespace

from api.conversations import ConversationStore
from api.route_deps import CONVERSATION_COOKIE
from api.routes.undo import doi_buoi_mua_khung
from api.routes.undo import router as undo_router
from core.settings_loader import load_settings
from fastapi import FastAPI
from fastapi.testclient import TestClient
from llm import itinerary_v2 as lt2

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent


def _load_bang():
    settings = load_settings(validate_private_paths=False)
    return lt2.nap_bang_v2(BACKEND_DIR / settings["assistant"]["lich_trinh_bang_v2"])


def test_doi_buoi_mua_khung_swaps_outdoor_stops_to_covered_places_and_respects_mobility():
    bang = _load_bang()
    outdoor_id = next(
        d["id"]
        for d in bang.diem
        if d.get("trong_nha") == "ngoai_troi" and "sang" in d.get("buoi", ()) and not d.get("la_quan")
    )
    khung = {
        "tham_so": {"so_ngay": 1, "nguoi_lon": 2, "tre_em": 0, "lon_tuoi": True, "kieu_di": "nhe_nhang"},
        "ngay": [{"ngay": 1, "buoi": {"sang": [outdoor_id], "chieu": ["dai_noi"], "toi": []}}],
    }
    new_khung, thay_doi = doi_buoi_mua_khung(bang, khung, ngay=1)
    assert len(thay_doi) >= 1
    assert thay_doi[0]["duoc"] is True
    assert "có mái che" in thay_doi[0]["cau"]
    new_sang_id = new_khung["ngay"][0]["buoi"]["sang"][0]
    assert new_sang_id != outdoor_id
    new_place = bang.theo_id[new_sang_id]
    assert new_place["trong_nha"] in ("trong_nha", "ca_hai")
    assert new_place.get("bac_thang") != "nhieu"


def test_rain_swap_route_and_one_step_undo_work_end_to_end_zero_usd():
    bang = _load_bang()
    outdoor_id = next(
        d["id"]
        for d in bang.diem
        if d.get("trong_nha") == "ngoai_troi" and "sang" in d.get("buoi", ()) and not d.get("la_quan")
    )
    khung = lt2.xep_v2(bang, lt2.ThamSoV2(so_ngay=2, nguoi_lon=2, kieu_di="can_bang"))
    khung["ngay"][0]["buoi"]["sang"] = [outdoor_id]
    app = FastAPI()
    app.include_router(undo_router)
    app.state.assistant_flags = SimpleNamespace(
        len_ke_hoach_v2=True,
        sua_lich_v2=True,
        sua_lich_hoan_tac=True,
        bang_lich_v2=bang,
        ban_do_lich=False,
        toa_do_lich=None,
        anh_lich=False,
        anh_lich_bang=None,
        luu_tru_lich=False,
        luu_tru_bang=None,
        quan_lich=False,
        quan_bang=None,
        quan_toa_do=None,
        quan_trua_kho_truoc=False,
        muc_luc=None,
    )
    store = ConversationStore(len)
    cid = store.ensure(None)
    store.save_itinerary(cid, {"khung": khung, "ngay_di": "2026-12-20", "cau": {}, "loai": "moi"})
    app.state.conversations = store

    client = TestClient(app)
    client.cookies.set(CONVERSATION_COOKIE, cid)
    r = client.post("/api/lich/doi_mua", json={"ngay": 1})
    assert r.status_code == 200
    data = r.json()
    assert data["trang_thai"] == "da_doi"
    assert data["hoan_tac"] and data["hoan_tac"]["ma"]
    assert data["lich"]["ngay"][0]["muc"][0]["id_diem"] != outdoor_id

    # Bấm Hoàn tác phải khôi phục đúng điểm ngoài trời ban đầu
    r_undo = client.post("/api/lich/hoan_tac", json={"ma": data["hoan_tac"]["ma"]})
    assert r_undo.status_code == 200
    undo_data = r_undo.json()
    assert undo_data["trang_thai"] == "da_hoan_tac"
    assert undo_data["lich"]["ngay"][0]["muc"][0]["id_diem"] == outdoor_id


def test_doi_buoi_mua_khung_respects_closed_weekday_monday():
    bang = _load_bang()
    # 2026-12-21 là Thứ Hai (weekday() == 0); mọi điểm đóng cửa Thứ 2 (vd kg_le_ba_dang) KHÔNG được chọn
    outdoor_id = next(
        d["id"]
        for d in bang.diem
        if d.get("trong_nha") == "ngoai_troi" and "sang" in d.get("buoi", ()) and not d.get("la_quan")
    )
    khung = {
        "tham_so": {"so_ngay": 1, "nguoi_lon": 2, "tre_em": 0, "lon_tuoi": False, "kieu_di": "can_bang"},
        "ngay_thang": ["2026-12-21"],
        "ngay": [{"ngay": 1, "buoi": {"sang": [outdoor_id], "chieu": ["dai_noi"], "toi": []}}],
    }
    new_khung, thay_doi = doi_buoi_mua_khung(bang, khung, ngay=1)
    assert thay_doi
    from datetime import date
    chosen = bang.theo_id[new_khung["ngay"][0]["buoi"]["sang"][0]]
    assert lt2.dung_thu(chosen, date(2026, 12, 21)) is True
    assert lt2.tam_dung(chosen, date(2026, 12, 21)) is False


def test_frontend_lichv2_has_f5_rain_chip_and_keeps_map_invariants():
    lich_jsx = (REPO_ROOT / "frontend" / "src" / "LichV2.jsx").read_text(encoding="utf-8")
    assert "batDoiMua" in lich_jsx
    assert "Đổi buổi này sang điểm có mái che" in lich_jsx
    assert "/^Nếu mưa\\b/i" in lich_jsx
    assert "đều trong nhà" in lich_jsx
    bando_jsx = (REPO_ROOT / "frontend" / "src" / "BanDoLich.jsx").read_text(encoding="utf-8")
    assert "attributionControl: false" in bando_jsx


def test_b05_doi_mua_dai_noi_picks_bao_tang_co_vat_and_updates_gio_and_cau_muc():
    """B05: `doi_buoi_mua_khung` thay `dai_noi` bằng `bao_tang_co_vat`, cập nhật `gio`, trả đủ `cau_muc`."""
    bang = _load_bang()
    khung = {
        "tham_so": {"so_ngay": 1, "nguoi_lon": 2, "tre_em": 0, "lon_tuoi": False, "kieu_di": "can_bang"},
        "ngay_thang": ["2026-12-20"],
        "ngay": [{"ngay": 1, "buoi": {"sang": ["dai_noi"], "chieu": [], "toi": []}}],
        "gio": {"dai_noi": "8:00 – 10:30"},
    }
    new_khung, thay_doi = doi_buoi_mua_khung(bang, khung, ngay=1)
    assert thay_doi
    new_id = new_khung["ngay"][0]["buoi"]["sang"][0]
    assert new_id == "bao_tang_co_vat"
    assert "bao_tang_co_vat" in (new_khung.get("gio") or {})
    assert "dai_noi" not in (new_khung.get("gio") or {})

    app = FastAPI()
    app.include_router(undo_router)
    app.state.assistant_flags = SimpleNamespace(
        len_ke_hoach_v2=True,
        sua_lich_v2=True,
        sua_lich_hoan_tac=True,
        bang_lich_v2=bang,
        ban_do_lich=False,
        toa_do_lich=None,
        anh_lich=False,
        anh_lich_bang=None,
        luu_tru_lich=False,
        luu_tru_bang=None,
        quan_lich=False,
        quan_bang=None,
        quan_toa_do=None,
        quan_trua_kho_truoc=False,
        muc_luc=None,
    )
    khung_full = lt2.xep_v2(bang, lt2.ThamSoV2(so_ngay=1, nguoi_lon=2, kieu_di="can_bang"))
    khung_full["ngay"][0]["buoi"]["sang"] = ["dai_noi"]
    khung_full["gio"]["dai_noi"] = "8:00 – 10:30"
    store = ConversationStore(len)
    cid = store.ensure(None)
    store.save_itinerary(
        cid,
        {"khung": khung_full, "ngay_di": "2026-12-20", "cau": {"dai_noi": "Đại Nội cổ kính."}, "loai": "moi"},
    )
    app.state.conversations = store

    client = TestClient(app)
    client.cookies.set(CONVERSATION_COOKIE, cid)
    r = client.post("/api/lich/doi_mua", json={"ngay": 1})
    assert r.status_code == 200
    data = r.json()
    muc = data["lich"]["ngay"][0]["muc"][0]
    assert muc["id_diem"] == "bao_tang_co_vat"
    assert muc["gio"] is not None
    assert muc["id_muc"] in data["cau_muc"]
    assert "Bảo tàng Cổ vật Cung đình Huế" in data["cau_muc"][muc["id_muc"]]
