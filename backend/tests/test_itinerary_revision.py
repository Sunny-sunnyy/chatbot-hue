"""Đợt 9 P0: kiểm soát phiên bản lịch (`lich_rev`) khi xuất `.ics`, `.pptx`, tạo Sổ tay và sau sửa / hoàn tác (0 USD)."""
import copy
import dataclasses
import datetime as dt
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.conversations import ConversationStore, itinerary_signature
from api.routes import chat as r_chat
from api.routes.export import STALE_ITINERARY_MESSAGE as CAU_LICH_DA_CU, router as xuat_router
from api.routes.handbook import router as so_tay_router
from api.routes.undo import router as hoan_tac_router
from llm import itinerary_v2 as lt2
from llm import schedule_edit as sl
from llm.assistant import AnswerTrace
from llm.planning_service import luu_sau_luot
from test_schedule_edit import B, V2, _lich

FLAGS = dataclasses.replace(
    V2,
    sua_lich_v2=True,
    sua_lich_hoan_tac=True,
    xuat_pptx=True,
    xuat_nang_cao=True,
    slide_designer=True,
    so_tay=True,
    slide_designer_cfg={"use_llm": True, "timeout_seconds": 30, "max_retries": 0, "fallback_code_only": True},
)


def _bo_mot(luu):
    ten = B.theo_id[lt2.diem_v2(luu["khung"])[0]]["ten"]
    kq = sl.ap(B, luu, [sl.HanhDong(loai="bo_diem", ten=ten)])
    assert kq["da_ap"]
    return kq["luu"], tuple(d["cau"] for d in sl.thay_doi(B, kq) if d["duoc"])


def _app_test():
    app = FastAPI()
    app.include_router(xuat_router)
    app.include_router(hoan_tac_router)
    app.include_router(so_tay_router)
    app.state.assistant_flags = FLAGS
    app.state.conversations = ConversationStore(len, keep_answers=False, chi_dap_lien_truoc=True)
    app.state.retrieval_ready = True
    app.state.generator_ready = True
    app.state.retrieval_service = SimpleNamespace(search=lambda *a, **kw: SimpleNamespace(documents=[]), doan_cua_bai=lambda *a, **kw: [])

    async def _viet_so_tay(*a, **kw):
        return {"nen_xem": [], "luu_y": [], "di_lai": []}

    app.state.generator = SimpleNamespace(provider="openai", client=None, viet_so_tay=_viet_so_tay)
    return app


def test_conversation_store_rotates_lich_rev_on_save_edit_and_undo():
    _, a = _lich(ngay=dt.date(2026, 12, 10))
    b, dong_b = _bo_mot(a)
    store = ConversationStore(len)
    cid = store.ensure(None)
    assert store.get_itinerary_rev(cid) is None

    rev1 = store.save_itinerary(cid, copy.deepcopy(a))
    assert isinstance(rev1, str) and len(rev1) >= 8 and store.get_itinerary_rev(cid) == rev1

    rev2 = store.save_itinerary(cid, copy.deepcopy(b), truoc=copy.deepcopy(a), dong=dong_b)
    assert isinstance(rev2, str) and rev2 != rev1 and store.get_itinerary_rev(cid) == rev2

    # Lưu lại khung mới (dù trùng tham số) vẫn đổi revision
    rev3 = store.save_itinerary(cid, copy.deepcopy(b))
    assert isinstance(rev3, str) and rev3 != rev2 and store.get_itinerary_rev(cid) == rev3

    # Hoàn tác đổi sang revision mới, khác rev trước đó
    store.save_itinerary(cid, copy.deepcopy(b), truoc=copy.deepcopy(a), dong=dong_b)
    rev_before_undo = store.get_itinerary_rev(cid)
    assert store.undo(cid, itinerary_signature(b)) is not None
    rev_after_undo = store.get_itinerary_rev(cid)
    assert isinstance(rev_after_undo, str) and rev_after_undo != rev_before_undo


def test_len_ke_hoach_and_chat_attach_consistent_lich_rev():
    _, a = _lich(ngay=dt.date(2026, 12, 10))
    lich_v2_card = {**lt2.dung_lich(B, a["khung"], {}), "lich_id": "id_01", "lich_rev": "rev_abc123"}
    trace = AnswerTrace(
        lich_v2={
            "lich": lich_v2_card,
            "cau": {},
            "loi_khung": [],
            "khung": a["khung"],
            "ngay_di": "2026-12-10",
            "mua": {},
            "lich_id": "id_01",
            "lich_rev": "rev_abc123",
        }
    )
    giao_dien = r_chat.ui_itinerary_with_rev(trace, FLAGS, "Lên kế hoạch")
    assert giao_dien["lich"]["lich_rev"] == "rev_abc123" and giao_dien["lich_rev"] == "rev_abc123"

    store = ConversationStore(len)
    cid = store.ensure(None)
    r_chat.save_turn_itinerary(store, cid, trace, FLAGS)
    assert store.get_itinerary_rev(cid) == "rev_abc123"
    luu = luu_sau_luot(trace, FLAGS)
    assert luu["lich_rev"] == "rev_abc123"


def test_export_and_so_tay_enforce_rev_with_409_and_keep_backwards_compat(monkeypatch):
    # Đảm bảo test chạy không gọi LLM thật cho slide_designer
    async def _fake_slide(canonical, **kw):
        from api.pptx_export import build_v2_fallback_deck as trang_lich_v2
        return SimpleNamespace(deck_plan=trang_lich_v2(canonical, theme_id=kw.get("theme_id")), used_llm=False)

    monkeypatch.setattr("api.routes.export.thiet_ke_slide", _fake_slide)

    _, lich1 = _lich(n=2, ngay=dt.date(2026, 12, 10))
    lich2, dong2 = _bo_mot(lich1)

    app = _app_test()
    store = app.state.conversations
    cid = store.ensure(None)
    rev1 = store.save_itinerary(cid, copy.deepcopy(lich1))

    with TestClient(app) as client:
        client.cookies.set(r_chat.CONVERSATION_COOKIE, cid)

        # Với rev1 đúng -> mọi đường xuất & sổ tay (gồm .docx) hoạt động
        assert client.get(f"/api/lich/pptx?theme=di_san_tram&rev={rev1}").status_code == 200
        assert client.post("/api/lich/pptx", json={"theme_id": "di_san_tram", "rev": rev1}).status_code == 200
        assert client.post(f"/api/so_tay?rev={rev1}").status_code == 200
        assert client.get(f"/api/so_tay/docx?rev={rev1}").status_code == 200

        # Sửa lịch -> rev2; rev1 cũ phải trả 409 lich_da_cu trên tất cả endpoint
        rev2 = store.save_itinerary(cid, copy.deepcopy(lich2), truoc=copy.deepcopy(lich1), dong=dong2)
        assert rev2 != rev1

        for resp in (
            client.get(f"/api/lich/pptx?theme=di_san_tram&rev={rev1}"),
            client.post("/api/lich/pptx", json={"theme_id": "di_san_tram", "rev": rev1}),
            client.post(f"/api/so_tay?rev={rev1}"),
            client.get(f"/api/so_tay/docx?rev={rev1}"),
        ):
            assert resp.status_code == 409
            assert resp.json()["error"] == {"code": "lich_da_cu", "message": CAU_LICH_DA_CU}

        # Không truyền rev -> tương thích ngược như cũ
        assert client.get("/api/lich/pptx?theme=di_san_tram").status_code == 200
        assert client.post("/api/lich/pptx", json={"theme_id": "di_san_tram"}).status_code == 200
        assert client.post("/api/so_tay").status_code == 200
        assert client.get("/api/so_tay/docx").status_code == 200

        # Hoàn tác -> tạo rev3 mới, cả rev1 lẫn rev2 đều bị 409, rev3 mới xuất 200
        undo = client.post("/api/lich/hoan_tac", json={"ma": itinerary_signature(lich2)})
        assert undo.status_code == 200
        rev3 = undo.json()["lich"]["lich_rev"]
        assert rev3 not in (rev1, rev2) and undo.json()["lich_rev"] == rev3
        assert client.get(f"/api/lich/pptx?theme=di_san_tram&rev={rev2}").status_code == 409
        assert client.get(f"/api/lich/pptx?theme=di_san_tram&rev={rev3}").status_code == 200
        assert client.get(f"/api/so_tay/docx?rev={rev2}").status_code == 409
        assert client.post(f"/api/so_tay?rev={rev3}").status_code == 200
        assert client.get(f"/api/so_tay/docx?rev={rev3}").status_code == 200
