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


def test_doi_mua_multi_stop_day_keeps_valid_frame_and_enables_van_thay_later():
    """Hồi quy M_11 t2→t3: đổi mưa ngày có 2 điểm sáng không được gây `gio_chong`/`vuot_quy`/`lap_khong_nhan`
    và không được làm tắc nút `van_thay` của lượt sửa lịch kế tiếp ở ngày khác."""
    from llm import distances as kc
    from llm import schedule_edit as sl
    from test_portal_routes import flags_from

    fl = flags_from(lich_trinh_bieu_mau=True, len_ke_hoach_v2=True, khoang_cach=True, toi_nhe=True)
    bang = fl.bang_lich_v2
    lt2.dat_phut_khu(lt2.bu_phut_khu(bang, kc.bang_phut(fl.khoang_cach_bang)))
    try:
        from datetime import date

        ts = lt2.ThamSoV2(
            so_ngay=6, nguoi_lon=2, kieu_di="can_bang", so_thich=("di_tich", "am_thuc", "thien_nhien")
        )
        khung = lt2.xep_v2(bang, ts, ngay_bat_dau=date(2026, 12, 18))
        assert lt2.kiem_khung_v2(bang, khung) == []
        # Tìm ngày có ít nhất 2 điểm trong cùng 1 buổi và ít nhất 2 điểm ngoài trời
        multi_day = next(
            ng["ngay"]
            for ng in khung["ngay"]
            if any(len(ng["buoi"][b]) >= 2 for b in lt2.BUOI_NGAY)
            and sum(bang.theo_id[j]["trong_nha"] == "ngoai_troi" for b in lt2.BUOI_NGAY for j in ng["buoi"][b]) >= 2
        )
        new_khung, thay_doi = doi_buoi_mua_khung(bang, khung, ngay=multi_day)
        assert thay_doi
        assert lt2.kiem_khung_v2(bang, new_khung) == []
        # Mọi cặp liền nhau trong cùng buổi không chồng giờ
        ng_moi = next(ng for ng in new_khung["ngay"] if ng["ngay"] == multi_day)
        for b in lt2.BUOI_NGAY:
            ds = ng_moi["buoi"][b]
            for a, c in zip(ds, ds[1:]):
                _, end_a = lt2.doc_gio(new_khung["gio"][a])
                start_c, _ = lt2.doc_gio(new_khung["gio"][c])
                assert start_c >= end_a, (b, a, c, new_khung["gio"][a], new_khung["gio"][c])
        # Lượt sửa kế tiếp kiểu M_11 t3 (bao_vinh -> kg_le_ba_dang) bị chặn nhưng phải giữ nút van_thay
        luu = sl.luu_tu_lich(new_khung, "2026-12-18", None)
        vt = sl.models.vi_tri(new_khung)
        assert "bao_vinh" in vt and "kg_le_ba_dang" not in vt
        kq = sl.ap(
            bang, luu, [sl.HanhDong(loai="thay_diem", ten="bao_vinh", ten_moi="kg_le_ba_dang")],
            them_khong_the=True, them_day=True, them_khu=True, them_hoi_truoc=True,
        )
        assert kq["khong_doi"] and kq["khong_doi"][0]["ma_luat"] == "thay_bi_chan"
        assert kq["khong_doi"][0]["van_thay"] is True
        kq_force = sl.ap(
            bang, luu, [], sua_chon={"cu": "bao_vinh", "moi": "kg_le_ba_dang", "van_thay": True},
            them_khong_the=True, them_day=True, them_khu=True, them_hoi_truoc=True,
        )
        assert kq_force["da_ap"] and lt2.kiem_khung_v2(bang, kq_force["khung"]) == []
    finally:
        lt2.dat_phut_khu(None)


def test_doi_mua_minimal_tham_so_and_prunes_orphan_khu_them():
    """F3: dict tối thiểu (`tham_so` thiếu hoặc `tre_em=None`/`kieu_di=None`) không crash;
    khung đầy đủ sau đổi mưa hết vượt khu/nhịp phải gỡ `khu_them`/`day_them` mồ côi."""
    from datetime import date

    from llm import distances as kc
    from test_portal_routes import flags_from

    fl = flags_from(lich_trinh_bieu_mau=True, len_ke_hoach_v2=True, khoang_cach=True, toi_nhe=True)
    bang = fl.bang_lich_v2
    for ts_min in ({}, {"tre_em": None, "kieu_di": None}, {"so_ngay": 1, "tre_em": None, "lon_tuoi": False}):
        k_min = {
            "tham_so": ts_min,
            "ngay": [{"ngay": 1, "buoi": {"sang": ["dai_noi"], "chieu": ["bao_tang_ho_chi_minh"], "toi": []}}],
        }
        nk, td = doi_buoi_mua_khung(bang, k_min, ngay=1)
        assert td and nk["ngay"][0]["buoi"]["sang"] != ["dai_noi"]
        assert nk["ngay"][0]["buoi"]["sang"][0] in nk["gio"]

    lt2.dat_phut_khu(lt2.bu_phut_khu(bang, kc.bang_phut(fl.khoang_cach_bang)))
    try:
        # Tạo khung 1 ngày nhẹ nhàng có sẵn `khu_them=[1]`, `day_them=[1]` do 1 điểm ngoài trời trái khu
        ts = lt2.ThamSoV2(so_ngay=1, nguoi_lon=2, kieu_di="nhe_nhang", so_thich=())
        k = lt2.xep_v2(
            bang, ts, ngay_bat_dau=date(2026, 12, 18),
            giu={"lang_tu_duc": (1, "sang"), "bao_tang_co_vat": (1, "chieu")},
        )
        k["day_them"] = [1]
        k["khu_them"] = [1]
        k["gio"].update({
            p: lt2.in_gio(*sp) for p, sp in lt2.gio_ngay_day(bang, k["tham_so"], k["ngay"][0], khu=True).items()
        })
        assert lt2.ngay_vuot_khu(bang, k["ngay"][0])
        nk, td = doi_buoi_mua_khung(bang, k, ngay=1)
        assert td and lt2.kiem_khung_v2(bang, nk) == []
        assert not lt2.ngay_vuot_khu(bang, nk["ngay"][0])
        assert "khu_them" not in nk and "day_them" not in nk
        assert not any(g["ma"] == "khu_them" for g in lt2.dung_lich(bang, nk, {})["ghi_chu"])
    finally:
        lt2.dat_phut_khu(None)


def test_doi_mua_pruned_dfs_picks_clean_modes_and_preserves_input():
    """F4: tỉa nhánh sớm giúp 3 ca chuẩn chọn đúng chế độ sạch `(False, False)` / `(True, False)`,
    không đổi khung đầu vào, và ca ngày dày 6 điểm vẫn chạy nhanh."""
    import copy
    import time
    from datetime import date

    from llm import distances as kc
    from test_portal_routes import flags_from

    fl = flags_from(lich_trinh_bieu_mau=True, len_ke_hoach_v2=True, khoang_cach=True, toi_nhe=True)
    bang = fl.bang_lich_v2
    lt2.dat_phut_khu(lt2.bu_phut_khu(bang, kc.bang_phut(fl.khoang_cach_bang)))
    try:
        cases = [
            (1, "kham_pha", ("di_tich",), 1, None, None),
            (3, "kham_pha", ("di_tich", "thien_nhien"), 1, None, None),
            (7, "can_bang", (), 2, [2], None),
        ]
        for n, kieu, st, ngay, exp_day, exp_khu in cases:
            k = lt2.xep_v2(
                bang, lt2.ThamSoV2(so_ngay=n, nguoi_lon=2, kieu_di=kieu, so_thich=st),
                ngay_bat_dau=date(2026, 12, 18),
            )
            snap = copy.deepcopy(k)
            nk, td = doi_buoi_mua_khung(bang, k, ngay=ngay)
            assert k == snap
            assert td and lt2.kiem_khung_v2(bang, nk) == []
            assert nk.get("day_them") == exp_day and nk.get("khu_them") == exp_khu

        # Ca ngày dày 6 điểm ngoài trời hợp lệ (0 lỗi trước khi đổi)
        k6 = lt2.xep_v2(
            bang, lt2.ThamSoV2(so_ngay=1, nguoi_lon=2, kieu_di="kham_pha", so_thich=()),
            ngay_bat_dau=date(2026, 12, 18),
        )
        k6["ngay"][0]["buoi"]["sang"] = ["kinh_thanh", "quoc_hoc", "dan_nam_giao"]
        k6["ngay"][0]["buoi"]["chieu"] = ["lang_duc_duc", "nui_ngu_binh", "ho_quyen"]
        k6["day_them"] = [1]
        k6["khu_them"] = [1]
        k6["gio"] = {
            p: lt2.in_gio(*sp) for p, sp in lt2.gio_ngay_day(bang, k6["tham_so"], k6["ngay"][0], khu=True).items()
        }
        assert lt2.kiem_khung_v2(bang, k6) == []
        t0 = time.perf_counter()
        nk6, td6 = doi_buoi_mua_khung(bang, k6, ngay=1)
        assert len(td6) == 6 and lt2.kiem_khung_v2(bang, nk6) == []
        assert (time.perf_counter() - t0) < 0.25
    finally:
        lt2.dat_phut_khu(None)
