"""Bản thử công tắc `sua_lich_hoan_tac` — nút "Hoàn tác lần sửa lịch vừa rồi": cuộc giữ MỘT bản lịch trước lần sửa cuối (RAM), bấm ⇒ lịch về đúng bản đó;
chỉ một bước, chỉ khi lịch chưa đổi thêm. Không gọi model."""
import copy
import dataclasses
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.conversations import ConversationStore, itinerary_signature
from api.routes import chat as r
from api.routes.portal import router as cong_router
from api.routes.undo import UNDO_FAILED_MESSAGE as CAU_KHONG_DUOC, router
from api.routes.export import build_saved_itinerary as lich_tu_luu
from core.settings_loader import load_settings
from llm import itinerary_v2 as lt2
from llm import schedule_edit as s
from llm.assistant import AssistantFlags
from test_schedule_edit import B, V2, _lich

MO = dataclasses.replace(V2, sua_lich_v2=True, sua_lich_hoan_tac=True)
TAT = dataclasses.replace(V2, sua_lich_v2=True)


def _bo(luu, thu=0):
    """Lệnh "bỏ <điểm thứ `thu` của lịch>" áp bằng code ⇒ (bản lưu mới, dòng "đã làm" do code viết)."""
    ten = B.theo_id[lt2.diem_v2(luu["khung"])[thu]]["ten"]
    kq = s.ap(B, luu, [s.HanhDong(loai="bo_diem", ten=ten)])
    assert kq["da_ap"], ten
    return kq["luu"], tuple(d["cau"] for d in s.thay_doi(B, kq) if d["duoc"])


def _kho():
    kho = ConversationStore(len)
    return kho, kho.ensure(None)


def test_kho_giu_mot_ban_truoc_va_chi_hoan_tac_khi_lich_chua_doi_them():
    _, a = _lich()
    b, dong_b = _bo(a)
    c, dong_c = _bo(b)
    kho, cid = _kho()
    kho.save_itinerary(cid, a)
    assert kho.undo(cid, itinerary_signature(a)) is None                      # lịch do biểu mẫu xếp: không có gì để hoàn tác
    kho.save_itinerary(cid, b, truoc=a, dong=dong_b)
    assert kho.undo(cid, "sai-ma") is None and kho.get_itinerary(cid) == b
    kho.save_itinerary(cid, b)                                               # ghi lại CÙNG khung (lượt chỉ thêm câu an toàn) ⇒ vẫn hoàn tác được
    assert kho.undo(cid, itinerary_signature(b)) == (a, dong_b) and kho.get_itinerary(cid) == a
    assert kho.undo(cid, itinerary_signature(b)) is None and kho.undo(cid, itinerary_signature(a)) is None   # chỉ MỘT bước
    # hai lần sửa nối nhau: nút của lần sửa cũ không còn dùng được; nút của lần mới trả về bản ngay trước nó
    kho.save_itinerary(cid, b, truoc=a, dong=dong_b)
    kho.save_itinerary(cid, c, truoc=b, dong=dong_c)
    assert kho.undo(cid, itinerary_signature(b)) is None and kho.get_itinerary(cid) == c
    assert kho.undo(cid, itinerary_signature(c)) == (b, dong_c) and kho.get_itinerary(cid) == b
    # sửa rồi XẾP LỊCH MỚI bằng biểu mẫu (khung khác, không có bản trước) ⇒ hết hoàn tác
    kho.save_itinerary(cid, c, truoc=b, dong=dong_c)
    _, moi = _lich(n=2)
    kho.save_itinerary(cid, moi)
    assert kho.undo(cid, itinerary_signature(c)) is None and kho.undo(cid, itinerary_signature(moi)) is None and kho.get_itinerary(cid) == moi


def test_cuoc_het_han_thi_khong_hoan_tac():
    gio = [0.0]
    kho = ConversationStore(len, ttl=10, clock=lambda: gio[0])
    cid = kho.ensure(None)
    _, a = _lich()
    b, dong = _bo(a)
    kho.save_itinerary(cid, b, truoc=a, dong=dong)
    gio[0] = 11
    assert kho.undo(cid, itinerary_signature(b)) is None


def _trace_sua(a, b, dong, flags):
    """Lượt sửa đã xong như `len_ke_hoach.chuan_bi` để lại: thẻ mang `thay_doi` và (công tắc bật) nút hoàn tác."""
    thay_doi = [{"cau": c, "duoc": True} for c in dong]
    nut = s.nut_hoan_tac(b["khung"], b["ngay_di"], thay_doi) if flags.sua_lich_hoan_tac else None
    lich = {**lt2.dung_lich(B, b["khung"], {}), "thay_doi": thay_doi, **({"hoan_tac": nut} if nut else {})}
    return SimpleNamespace(lich_luu=a, lich=None, notice=None, weather_note=None,
                           lich_v2={"lich": lich, "cau": {}, "loi_khung": [], "khung": b["khung"], "ngay_di": b["ngay_di"], "mua": None, "loai": []})


def test_luot_sua_doi_duoc_lich_thi_the_co_nut_va_kho_giu_ban_truoc():
    _, a = _lich()
    b, dong = _bo(a)
    nut = s.nut_hoan_tac(b["khung"], b["ngay_di"], [{"cau": c, "duoc": True} for c in dong])
    assert nut == {"nhan": s.NHAN_HOAN_TAC, "ma": itinerary_signature(b)} and len(nut["ma"]) == 12
    assert s.nut_hoan_tac(b["khung"], b["ngay_di"], [{"cau": "Không đổi được: X không có trong lịch.", "duoc": False}]) is None   # lượt không đổi được gì
    kho, cid = _kho()
    kho.save_itinerary(cid, a)
    r.save_turn_itinerary(kho, cid, _trace_sua(a, b, dong, MO), MO)
    assert kho.get_itinerary(cid)["khung"] == b["khung"] and kho.undo(cid, nut["ma"]) == (a, dong)   # mã của nút khớp đúng bản lưu route vừa ghi
    kho.save_itinerary(cid, a)
    r.save_turn_itinerary(kho, cid, _trace_sua(a, b, dong, TAT), TAT)                                  # công tắc tắt ⇒ không giữ bản trước
    assert kho.undo(cid, nut["ma"]) is None


def _app(flags):
    app = FastAPI()
    app.include_router(router)
    app.include_router(cong_router)
    app.state.assistant_flags = flags
    app.state.conversations = ConversationStore(len, keep_answers=False, chi_dap_lien_truoc=True)  # như `api/app.py` dựng
    return app


def test_cong_tac_mo_o_settings_va_tinh_nang():
    assert AssistantFlags().sua_lich_hoan_tac is False
    assert load_settings(validate_private_paths=False)["assistant"]["sua_lich_hoan_tac"] is True
    with TestClient(_app(MO)) as c_mo, TestClient(_app(TAT)) as c_tat:
        assert c_mo.get("/api/tinh_nang").json().get("sua_lich_hoan_tac") is True
        assert "sua_lich_hoan_tac" not in c_tat.get("/api/tinh_nang").json()


def test_duong_hoan_tac_tra_lich_ve_dung_ban_truoc_roi_tu_choi_lan_bam_lai():
    _, a = _lich()
    b, dong = _bo(a)
    app = _app(MO)
    kho = app.state.conversations
    cid = kho.ensure(None)
    kho.save_itinerary(cid, copy.deepcopy(a))
    kho.save_itinerary(cid, b, truoc=copy.deepcopy(a), dong=dong)
    with TestClient(app) as client:
        client.cookies.set(r.CONVERSATION_COOKIE, cid)
        sai = client.post("/api/lich/hoan_tac", json={"ma": "0" * 12})
        assert sai.status_code == 409 and sai.json()["error"] == {"code": "khong_hoan_tac_duoc", "message": CAU_KHONG_DUOC} and kho.get_itinerary(cid) == b
        ra = client.post("/api/lich/hoan_tac", json={"ma": itinerary_signature(b)})
        assert ra.status_code == 200
        du = ra.json()
        lich_truoc, cau_truoc = lich_tu_luu(a, MO)
        # thẻ trả về là đúng thẻ của lịch trước lần sửa — cả quán ăn, ghi chú, giờ (cùng hàm dựng với sổ tay / file tải), kèm `lich_rev` mới
        assert du["trang_thai"] == "da_hoan_tac" and du["cau_muc"] == cau_truoc
        assert du.get("lich_rev") and du["lich"].get("lich_rev") == kho.get_itinerary_rev(cid) == du["lich_rev"]
        # Route hoàn tác khôi phục thêm chỉ số `nguon` khớp `du["nguon"]` (khác `lich_tu_luu` gốc để `None`).
        def _bo_nguon(lich):
            ban = copy.deepcopy({k: v for k, v in lich.items() if k != "lich_rev"})
            for ng in ban["ngay"]:
                for muc in ng["muc"]:
                    muc.pop("nguon", None)
            return ban

        assert _bo_nguon(du["lich"]) == _bo_nguon(lich_truoc)
        source_ids = {s["id"] for s in du["nguon"]}
        item_nguons = [m["nguon"] for ng in du["lich"]["ngay"] for m in ng["muc"]]
        assert item_nguons and all(gid in source_ids for gid in item_nguons)
        assert "hoan_tac" not in du["lich"] and "thay_doi" not in du["lich"]                # lịch trở lại không mang nút nào ⇒ chỉ một bước
        assert du["cau"].startswith("Đã hoàn tác") and all(c in du["cau"] for c in dong)    # nói rõ đã trả lại gì, bằng dòng do code viết
        assert kho.get_itinerary(cid) == a
        assert kho.history(cid)[-1][0] == "Hoàn tác lần sửa lịch vừa rồi" and "hoàn tác" in kho.history(cid)[-1][1]   # lượt kế biết lịch đã trở lại
        assert client.post("/api/lich/hoan_tac", json={"ma": itinerary_signature(b)}).status_code == 409                     # bấm lại nút cũ
    with TestClient(_app(TAT)) as client:
        assert client.post("/api/lich/hoan_tac", json={"ma": itinerary_signature(b)}).status_code == 404                     # công tắc tắt


def test_new_itinerary_with_same_signature_clears_undo_and_hints_while_safety_keeps_undo():
    from llm import weather_forecast as tt

    _, a = _lich()
    b, dong_b = _bo(a)
    app = _app(MO)
    kho = app.state.conversations
    cid = kho.ensure(None)

    kho.save_itinerary(cid, copy.deepcopy(a))
    kho.save_itinerary(cid, copy.deepcopy(b), truoc=copy.deepcopy(a), dong=dong_b)
    kho.save_suggested_edits(cid, ("Gợi ý cũ",))

    # Gắn cảnh báo bão không đổi khung ⇒ vẫn giữ snapshot undo
    trace_bao = _trace_sua(b, b, (), MO)
    trace_bao.lich_v2["lich"]["thay_doi"] = [{"cau": "Không đổi được.", "duoc": False}]
    trace_bao.notice = tt.CAU_BAO_LU
    r.save_turn_itinerary(kho, cid, trace_bao, MO)
    assert kho.get_itinerary(cid)["an_toan"] == tt.CAU_BAO_LU
    assert kho.undo_with_rev(cid, itinerary_signature(b)) is not None

    # Xếp lịch mới trùng khung + ngày ⇒ phải xoá sạch snapshot undo và gợi ý sửa cũ
    kho.save_itinerary(cid, copy.deepcopy(a))
    kho.save_itinerary(cid, copy.deepcopy(b), truoc=copy.deepcopy(a), dong=dong_b)
    kho.save_suggested_edits(cid, ("Gợi ý cũ",))
    trace_moi = SimpleNamespace(
        bieu_mau=True,
        sua=None,
        lich_luu=copy.deepcopy(b),
        lich=None,
        notice=None,
        weather_note=None,
        lich_v2={
            "lich": lt2.dung_lich(B, b["khung"], {}),
            "cau": {},
            "loi_khung": [],
            "khung": b["khung"],
            "ngay_di": b["ngay_di"],
            "mua": None,
            "loai": [],
        },
    )
    r.save_turn_itinerary(kho, cid, trace_moi, MO)
    assert kho.undo_with_rev(cid, itinerary_signature(b)) is None
    assert kho.get_suggested_edits(cid) == ()
    with TestClient(app) as client:
        client.cookies.set(r.CONVERSATION_COOKIE, cid)
        resp = client.post("/api/lich/hoan_tac", json={"ma": itinerary_signature(b)})
        assert resp.status_code == 409 and resp.json()["error"]["code"] == "khong_hoan_tac_duoc"


def test_hoan_tac_returns_van_ban_notice_and_nguon_for_copy_and_sources():
    """Carbon 2 #3 nửa backend: `/api/lich/hoan_tac` trả `van_ban` (gồm câu hoàn tác + trọn lịch), `notice`, và `nguon` theo mục lục."""
    from llm.corpus_catalog import Bai
    from llm.full_corpus_prompt import MAY_HAVE_CHANGED_NOTICE

    _, a = _lich()
    a["cau"] = {j: f"{B.theo_id[j]['ten']} là điểm đẹp ở Huế [1]." for j in lt2.diem_v2(a["khung"])}
    b, dong = _bo(a)
    sample_bai = tuple(
        Bai(rel=d["nguon"], tieu_de=d["ten"], dong=(f"Giới thiệu {d['ten']}.",), dong_chuan=(), tom_tat=f"Tóm tắt {d['ten']}.")
        for d in B.diem
    )
    app = _app(dataclasses.replace(MO, muc_luc=sample_bai))
    app.state.kham_pha = {bai.rel: {"id": bai.rel} for bai in sample_bai}
    kho = app.state.conversations
    cid = kho.ensure(None)
    kho.save_itinerary(cid, copy.deepcopy(a))
    kho.save_itinerary(cid, copy.deepcopy(b), truoc=copy.deepcopy(a), dong=dong)

    with TestClient(app) as client:
        client.cookies.set(r.CONVERSATION_COOKIE, cid)
        resp = client.post("/api/lich/hoan_tac", json={"ma": itinerary_signature(b)})
        assert resp.status_code == 200
        du = resp.json()
        assert du["notice"] == MAY_HAVE_CHANGED_NOTICE
        assert du["van_ban"].startswith(du["cau"] + "\n\n")
        assert "**Ngày 1**" in du["van_ban"]
        for j in lt2.diem_v2(a["khung"]):
            assert B.theo_id[j]["ten"] in du["van_ban"]
        expected_rels = list(dict.fromkeys(B.theo_id[j]["nguon"] for j in lt2.diem_v2(a["khung"])))
        assert len(du["nguon"]) == len(expected_rels)
        assert [src["bai_id"] for src in du["nguon"]] == expected_rels
        assert all(src["id"] == idx for idx, src in enumerate(du["nguon"], start=1))

    # Không có `muc_luc` hay `saved["cau"]`: không lỗi, `nguon` rỗng, `van_ban` vẫn đủ ngày + điểm
    _, a_rong = _lich()
    b_rong, dong_rong = _bo(a_rong)
    app_no_idx = _app(dataclasses.replace(MO, muc_luc=None, liet_ke_bai=False, ho_so_chu_de=False))
    kho2 = app_no_idx.state.conversations
    cid2 = kho2.ensure(None)
    kho2.save_itinerary(cid2, copy.deepcopy(a_rong))
    kho2.save_itinerary(cid2, copy.deepcopy(b_rong), truoc=copy.deepcopy(a_rong), dong=dong_rong)
    with TestClient(app_no_idx) as client:
        client.cookies.set(r.CONVERSATION_COOKIE, cid2)
        du2 = client.post("/api/lich/hoan_tac", json={"ma": itinerary_signature(b_rong)}).json()
        assert du2["nguon"] == [] and du2["notice"] == MAY_HAVE_CHANGED_NOTICE and "**Ngày 1**" in du2["van_ban"]
