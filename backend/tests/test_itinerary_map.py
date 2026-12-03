"""Bản đồ lịch trình (plan `docs/superpowers/plans/2026-11-08-ban-do-lich-trinh-plan.md` bản 1 `e738f6f9f3ae`) — 0 USD.

Bảng điểm + bảng toạ độ thật (`data/phase_9/lich_trinh/`, private). T1 dữ liệu giao diện; T2 kiểm toạ độ lúc nạp; T3 CSP theo cờ.
T4 (chuỗi gửi model giống byte) chạy bằng `capture_all.py`, không ở đây.
"""
import json
import re
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from api.app import FRONTEND_CSP, FRONTEND_CSP_BAN_DO, FRONTEND_DIR, TILE_HOST, create_app, frontend_csp
from core.settings_loader import load_settings
from llm import itinerary_v1 as lt
from llm import itinerary_v2 as lt2
from llm.assistant import BACKEND_DIR, AnswerTrace, AssistantFlags, lich_cho_giao_dien, nap_bang_lich

SETTINGS = load_settings(validate_private_paths=False)
BANG = nap_bang_lich(SETTINGS)
TOA_DO_PATH = BACKEND_DIR / SETTINGS["assistant"]["lich_trinh_toa_do"]
TOA_DO = lt.nap_toa_do(TOA_DO_PATH, BANG)
KHUNG = lt.xep(BANG, lt.ThamSo(so_ngay="3", so_thich="di_tich"))


def test_coordinates_loaded_only_for_itinerary_points_that_have_them():
    raw = json.loads(TOA_DO_PATH.read_text(encoding="utf-8"))["diem"]
    expected = {d["id"]: (d["vi_do"], d["kinh_do"]) for d in raw if d["id"] in BANG.theo_id and d["vi_do"] is not None}
    assert TOA_DO == expected
    assert 0 < len(TOA_DO) <= len(BANG.diem)  # bảng v7 (13/11) phủ đủ 28 điểm v3; ca "thiếu toạ độ" giữ ở test bản 2 (bảng v8 có điểm null)


def test_map_items_follow_the_plan_order_with_per_day_numbers():
    items = lt.ban_do(BANG, KHUNG, TOA_DO)
    assert [i["ten"] for i in items] == [BANG.theo_id[i]["ten"] for i in lt.diem_trong_khung(KHUNG)]
    for ng in KHUNG["ngay"]:
        ids = [id_ for b in lt.BUOI for id_ in ng["buoi"][b]]
        cua_ngay = [i for i in items if i["ngay"] == ng["ngay"]]
        assert [i["thu_tu"] for i in cua_ngay] == list(range(1, len(ids) + 1))
        for item, id_ in zip(cua_ngay, ids):
            assert item["buoi"] in ng["buoi"] and id_ in ng["buoi"][item["buoi"]]
            assert item["toa_do"] == (list(TOA_DO[id_]) if id_ in TOA_DO else None)
            assert item["map_url"] == lt.map_url(BANG.theo_id[id_]["ten"])


def test_flag_off_keeps_the_old_payload_shape():
    def trace():
        t = AnswerTrace()
        t.lich = {"khung": KHUNG}
        return t

    off = AssistantFlags(lich_trinh_bieu_mau=True, bang_lich=BANG)
    on = AssistantFlags(lich_trinh_bieu_mau=True, bang_lich=BANG, ban_do_lich=True, toa_do_lich=TOA_DO)
    old = lich_cho_giao_dien(trace(), off, "câu")["ban_do"]
    assert all(set(i) == {"ten", "map_url"} for i in old) and old == lt.ban_do(BANG, KHUNG)
    new = lich_cho_giao_dien(trace(), on, "câu")["ban_do"]
    assert all(set(i) == {"ten", "map_url", "ngay", "buoi", "thu_tu", "toa_do"} for i in new)
    assert [{"ten": i["ten"], "map_url": i["map_url"]} for i in new] == old


def test_maps_link_by_name_and_coordinates_only_loaded_for_map_flag():
    # A 08/11 (review E p11-lich-nho): link Google Maps theo TÊN (bỏ link theo toạ độ); toạ độ chỉ nạp khi cờ `ban_do_lich` bật ⇒ bật biểu mẫu
    # không cần file toạ độ
    for i in lt.ban_do(BANG, KHUNG, TOA_DO):
        assert i["map_url"] == lt.MAP_BASE + lt.quote(f"{i['ten']}, Huế")
    tat = {**SETTINGS, "assistant": {**SETTINGS["assistant"], "ban_do_lich": False}}  # test tự đặt cờ, không dựa cờ thật trong settings.yaml
    assert AssistantFlags.from_settings(tat).toa_do_lich is None


def test_flag_needs_coordinates():
    with pytest.raises(ValueError, match="ban_do_lich"):
        AssistantFlags(lich_trinh_bieu_mau=True, bang_lich=BANG, ban_do_lich=True)


@pytest.mark.parametrize("vi_do, kinh_do", [(10.77, 106.70), (16.46, 0), ("16.46", 107.59), (True, 107.59), (16.46, None)])
def test_bad_coordinates_stop_startup(tmp_path, vi_do, kinh_do):
    id_ = BANG.diem[0]["id"]
    path = tmp_path / "toa_do.json"
    path.write_text(json.dumps({"diem": [{"id": id_, "vi_do": vi_do, "kinh_do": kinh_do}]}), encoding="utf-8")
    with pytest.raises((ValueError, TypeError)):
        lt.nap_toa_do(path, BANG)


@pytest.mark.parametrize("vi_do, kinh_do", [(16.187738, 108.131294), (16.221422, 108.06156)])  # Hải Vân Quan, đầm Lập An: phía đông kinh tuyến 108
def test_far_south_east_points_of_hue_load(tmp_path, vi_do, kinh_do):
    id_ = BANG.diem[0]["id"]
    path = tmp_path / "toa_do.json"
    path.write_text(json.dumps({"diem": [{"id": id_, "vi_do": vi_do, "kinh_do": kinh_do}]}), encoding="utf-8")
    assert lt.nap_toa_do(path, BANG) == {id_: (vi_do, kinh_do)}


def test_csp_adds_tile_host_and_data_images_only_when_flag_on():
    assert frontend_csp(SimpleNamespace()) == FRONTEND_CSP  # trước lifespan
    assert frontend_csp(SimpleNamespace(assistant_flags=AssistantFlags())) == FRONTEND_CSP
    on = AssistantFlags(lich_trinh_bieu_mau=True, bang_lich=BANG, ban_do_lich=True, toa_do_lich=TOA_DO)
    assert frontend_csp(SimpleNamespace(assistant_flags=on)) == FRONTEND_CSP_BAN_DO
    # chỉ `img-src` đổi: thêm `data:` (GIF rỗng Leaflet dùng để huỷ tile) + đúng một host ngoài; phần còn lại giống byte
    assert FRONTEND_CSP_BAN_DO.replace(f" data: {TILE_HOST}", "", 1) == FRONTEND_CSP
    assert FRONTEND_CSP_BAN_DO.count("https://") == 1 and f"img-src 'self' blob: data: {TILE_HOST};" in FRONTEND_CSP_BAN_DO
    # host lấy từ `cong.BAN_DO` ⇒ phải là đúng một tên máy https, không đường dẫn / ký tự đại diện (đổi host sai không được nới CSP)
    assert re.fullmatch(r"https://[a-z0-9.-]+", TILE_HOST) and "*" not in FRONTEND_CSP_BAN_DO

    assert (FRONTEND_DIR / "index.html").is_file(), "chưa có bản build giao diện — chạy `cd frontend && npm ci && npm run build`"
    app = create_app(SETTINGS)  # không chạy lifespan ⇒ gắn cờ tay
    app.state.assistant_flags = on
    client = TestClient(app)
    for path in ("/", "/static/index.html"):
        assert client.get(path).headers["content-security-policy"] == FRONTEND_CSP_BAN_DO
    # host ghi MỘT chỗ (`cong.BAN_DO`): URL ô gửi xuống giao diện cùng host với CSP; cờ tắt ⇒ không có khoá `ban_do` (test_portal_routes khoá phản hồi)
    ban_do = client.get("/api/tinh_nang").json()["ban_do"]
    assert ban_do["tile"].startswith(TILE_HOST + "/") and ban_do["nha_cung_cap"]


def test_map_page_lists_every_itinerary_point_that_has_coordinates():
    # trang "Bản đồ" riêng (20/11): mọi điểm của bảng điểm có toạ độ, đúng một lần, toạ độ trong khung Huế, link theo tên; cờ tắt ⇒ không có dữ liệu
    from api.routes import portal as cong
    on = AssistantFlags(lich_trinh_bieu_mau=True, bang_lich=BANG, ban_do_lich=True, toa_do_lich=TOA_DO)
    diem = cong.build_map_points(on)
    assert sorted(d["ten"] for d in diem) == sorted(BANG.theo_id[i]["ten"] for i in TOA_DO) and len(diem) == len(TOA_DO) > 0
    (vmin, vmax), (kmin, kmax) = lt.KHUNG_HUE
    kho_root = BACKEND_DIR.parent / "knowledge-base-hue"
    for d in diem:
        assert set(d) == {"id", "ten", "loai", "toa_do", "map_url", "bai_id", "anh"} and vmin <= d["toa_do"][0] <= vmax and kmin <= d["toa_do"][1] <= kmax
        assert d["id"] in BANG.theo_id and d["map_url"] == lt.map_url(d["ten"]) and isinstance(d["loai"], list)
        assert d["anh"] is None
        if d["bai_id"] is not None:
            assert d["bai_id"].endswith(".md") and (kho_root / d["bai_id"]).is_file()
    tat = AssistantFlags(lich_trinh_bieu_mau=True, bang_lich=BANG)
    assert cong.build_map_points(tat) is None
    app = create_app(SETTINGS)  # không chạy lifespan ⇒ gắn cờ tay (như test CSP ở trên)
    app.state.assistant_flags = on
    resp_on = TestClient(app).get("/api/ban_do")
    assert resp_on.status_code == 200 and resp_on.json() == {"diem": diem, "quan": [], "cho_o": []}
    assert all(x["anh"] is None for x in resp_on.json()["diem"])
    app.state.assistant_flags = tat
    assert TestClient(app).get("/api/ban_do").status_code == 404


def test_map_page_includes_safe_self_hosted_photos_and_article_ids_without_attribution():
    from api.routes import portal as cong
    bang_v2 = lt2.nap_bang_v2(BACKEND_DIR / SETTINGS["assistant"]["lich_trinh_bang_v2"])
    toa_do_v2 = lt.nap_toa_do(TOA_DO_PATH, bang_v2)
    anh_bang = lt2.nap_bang_anh(BACKEND_DIR / SETTINGS["assistant"]["lich_trinh_bang_anh"], bang_v2)
    flags = AssistantFlags(
        lich_trinh_bieu_mau=True,
        bang_lich=BANG,
        len_ke_hoach_v2=True,
        bang_lich_v2=bang_v2,
        ban_do_lich=True,
        toa_do_lich=toa_do_v2,
        anh_lich=True,
        anh_lich_bang=anh_bang,
    )
    app = create_app(SETTINGS)
    app.state.assistant_flags = flags
    resp = TestClient(app).get("/api/ban_do")
    assert resp.status_code == 200
    diem = resp.json()["diem"]
    expected_ids = {p["id"] for p in bang_v2.diem if not p.get("la_quan") and p["id"] in toa_do_v2}
    assert len(diem) == len(expected_ids) > 0
    co_anh = [d for d in diem if d["anh"] is not None]
    assert len(co_anh) > 0
    kho_root = BACKEND_DIR.parent / "knowledge-base-hue"
    for d in diem:
        assert set(d) == {"id", "ten", "loai", "toa_do", "map_url", "bai_id", "anh"}
        for cam in ("tac_gia", "giay_phep", "trang"):
            assert cam not in d
        if d["anh"] is not None:
            assert d["anh"].startswith("/anh/lich/") and d["anh"].endswith(".jpg") and ".." not in d["anh"]
        if d["bai_id"] is not None:
            assert d["bai_id"].endswith(".md") and (kho_root / d["bai_id"]).is_file()

    # Kiểm biên: dict chỉ lấy src, str nhận thẳng, đường dẫn bẩn / đuôi sai / chứa ".." ⇒ None, nguon rỗng ⇒ None
    id0, id1, id2 = bang_v2.diem[0]["id"], bang_v2.diem[1]["id"], bang_v2.diem[2]["id"]
    mini_bang = SimpleNamespace(diem=[
        {"id": id0, "ten": "Điểm 0", "loai": ["di_tich"], "nguon": "  heritages/a.md  "},
        {"id": id1, "ten": "Điểm 1", "loai": ["di_tich"], "nguon": "   "},
        {"id": id2, "ten": "Điểm 2", "loai": ["di_tich"], "nguon": None},
    ])
    mini_flags = SimpleNamespace(
        ban_do_lich=True,
        bang_lich_v2=mini_bang,
        bang_lich=None,
        toa_do_lich={id0: (16.47, 107.58), id1: (16.47, 107.59), id2: (16.47, 107.60)},
        anh_lich_bang={
            id0: "/anh/lich/hop_le.jpg",
            id1: {"src": "/anh/lich/../bi_mat.jpg", "tac_gia": "X", "giay_phep": "CC", "trang": "https://x"},
            id2: {"src": "/anh/khac/sai.png"},
        },
    )
    mini = cong.build_map_points(mini_flags)
    assert mini[0]["bai_id"] == "heritages/a.md" and mini[0]["anh"] == "/anh/lich/hop_le.jpg"
    assert mini[1]["bai_id"] is None and mini[1]["anh"] is None
    assert mini[2]["bai_id"] is None and mini[2]["anh"] is None
