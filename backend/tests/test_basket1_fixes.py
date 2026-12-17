"""Kiểm chứng 5 mục sửa Giỏ 1 + luồng Hỏi bằng ảnh đi thẳng kiểu ChatGPT/Gemini web (0 USD)."""
from concurrent.futures import ThreadPoolExecutor
import copy
import dataclasses
import inspect
from pathlib import Path
import re

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from api.conversations import ConversationStore, itinerary_signature
from api.pptx_export import DONG_NGUON
from api.routes.chat import CONVERSATION_COOKIE, ChatRequest, needs_conversation_lock as _can_khoa_cuoc
from api.routes.undo import router as hoan_tac_router, undo_schedule_edit as hoan_tac
from llm.generator_openai_full_corpus import (
    SuaLichOutput,
    SuaLichOutputCHT,
    SuaLichOutputHoi,
    SuaLichOutputToi,
    SuaLichOutputToiHoi,
    SuaLichOutputToiHoiBo,
)
from test_freeform_planning import _flags
from test_schedule_edit import B, V2, _lich
from llm import itinerary_v2 as lt2
from llm import schedule_edit as s

REPO_ROOT = Path(__file__).resolve().parents[2]


def _bo_nhanh(luu):
    ten = B.theo_id[lt2.diem_v2(luu["khung"])[0]]["ten"]
    kq = s.ap(B, luu, [s.HanhDong(loai="bo_diem", ten=ten)])
    assert kq["da_ap"]
    return kq["luu"], tuple(d["cau"] for d in s.thay_doi(B, kq) if d["duoc"])


def test_conversation_store_concurrent_9_methods_no_race():
    store = ConversationStore(len, keep_answers=False, chi_dap_lien_truoc=True, max_conversations=64)
    cids = [store.ensure(None) for _ in range(8)]
    _, lich_a = _lich()
    lich_b, dong = _bo_nhanh(lich_a)
    for cid in cids:
        store.save_itinerary(cid, copy.deepcopy(lich_a))
        store.save_itinerary(cid, copy.deepcopy(lich_b), truoc=copy.deepcopy(lich_a), dong=dong)

    def worker(idx: int) -> None:
        cid = cids[idx % len(cids)]
        for j in range(25):
            store.ensure(cid)
            store.append(cid, f"Câu {idx}-{j}", f"Đáp {idx}-{j}", ghi_chu=f"Ghi chú {idx}")
            _ = store.history(cid)
            _ = store.history_without_last_answer(cid)
            store.save_slide_cache(cid, f"h{j % 3}", "di_san", {"slides": [j]})
            _ = store.get_slide_cache(cid, f"h{j % 3}", "di_san")
            store.save_suggested_edits(cid, ("gợi ý",))
            _ = store.get_suggested_edits(cid)
            store.save_planning_draft(cid, {"trang_thai": "thieu_ngay", "ngay": idx})
            _ = store.has_planning_draft(cid)
            _ = store.get_planning_draft(cid)

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(worker, range(16)))

    for cid in cids:
        assert len(store.history(cid)) > 0
        assert store.undo_with_rev(cid, itinerary_signature(lich_b)) is not None
        assert store.get_itinerary(cid) == lich_a


def test_hoan_tac_is_async_and_acquires_conv_lock():
    assert inspect.iscoroutinefunction(hoan_tac)

    class _TrackingLock:
        def __init__(self, inner):
            self._inner = inner
            self.entered = 0

        async def __aenter__(self):
            self.entered += 1
            return await self._inner.__aenter__()

        async def __aexit__(self, exc_type, exc, tb):
            return await self._inner.__aexit__(exc_type, exc, tb)

    class _TrackingStore(ConversationStore):
        def __init__(self):
            super().__init__(len, keep_answers=False, chi_dap_lien_truoc=True)
            self.tracked_locks = []

        def get_lock(self, conversation_id):
            wrapped = _TrackingLock(super().get_lock(conversation_id))
            self.tracked_locks.append(wrapped)
            return wrapped

    _, lich_a = _lich()
    lich_b, dong = _bo_nhanh(lich_a)
    store = _TrackingStore()
    cid = store.ensure(None)
    store.save_itinerary(cid, copy.deepcopy(lich_a))
    store.save_itinerary(cid, copy.deepcopy(lich_b), truoc=copy.deepcopy(lich_a), dong=dong)

    app = FastAPI()
    app.include_router(hoan_tac_router)
    app.state.assistant_flags = dataclasses.replace(V2, sua_lich_v2=True, sua_lich_hoan_tac=True)
    app.state.conversations = store

    with TestClient(app) as client:
        client.cookies.set(CONVERSATION_COOKIE, "la-123")
        resp_la = client.post("/api/lich/hoan_tac", json={"ma": itinerary_signature(lich_b)})
        assert resp_la.status_code == 409
        assert "la-123" not in store._locks

    with TestClient(app) as client:
        client.cookies.set(CONVERSATION_COOKIE, cid)
        resp = client.post("/api/lich/hoan_tac", json={"ma": itinerary_signature(lich_b)})

    assert resp.status_code == 200
    data = resp.json()
    assert data["trang_thai"] == "da_hoan_tac" and data["lich_rev"] == store.get_itinerary_rev(cid)
    assert len(store.tracked_locks) == 2 and all(lk.entered == 1 for lk in store.tracked_locks)


def test_can_khoa_cuoc_locks_lap_lich_tu_do_without_consuming_draft():
    store = ConversationStore(len, keep_answers=False, chi_dap_lien_truoc=True)
    cid = store.ensure(None)
    flags = _flags(lap_lich_tu_do=True, sua_lich_v2=True)

    # Câu hỏi thường chưa có lịch và chưa có nháp ⇒ không cần khoá
    assert _can_khoa_cuoc(store, cid, ChatRequest(query="Chùa Thiên Mụ ở đâu?"), flags, "Chùa Thiên Mụ ở đâu?") is False
    # Câu có ý định lập lịch tự do (dù chưa có lịch) ⇒ cần khoá
    assert _can_khoa_cuoc(store, cid, ChatRequest(query="lập lịch đi Huế 2 ngày"), flags, "lập lịch đi Huế 2 ngày") is True

    # Có nháp `thieu_ngay` ⇒ câu trả lời ngắn "3 ngày" phải kích hoạt khoá NHƯNG không được tiêu thụ mất nháp
    store.save_planning_draft(cid, {"trang_thai": "thieu_ngay", "so_thich": ["am_thuc"]})
    assert _can_khoa_cuoc(store, cid, ChatRequest(query="3 ngày"), flags, "3 ngày") is True
    assert store.has_planning_draft(cid) is True
    assert store.get_planning_draft(cid) == {"trang_thai": "thieu_ngay", "so_thich": ["am_thuc"]}
    assert store.has_planning_draft(cid) is False


@pytest.mark.parametrize(
    "model_cls",
    [SuaLichOutput, SuaLichOutputCHT, SuaLichOutputToi, SuaLichOutputHoi, SuaLichOutputToiHoi, SuaLichOutputToiHoiBo],
)
def test_sua_lich_output_models_forbid_extra_fields(model_cls):
    assert model_cls.model_json_schema().get("additionalProperties") is False
    with pytest.raises(ValidationError):
        model_cls.model_validate({"hanh_dong": [], "truong_la": 123})


def _strip_js_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("//"))


def test_p29_copy_clean_direct_image_chat_and_footer_guard():
    assert "kho tư liệu" not in DONG_NGUON.lower()

    ui_files = (
        "frontend/src/GioiThieu.jsx",
        "frontend/src/HoSo.jsx",
        "frontend/src/KhamPha.jsx",
        "frontend/src/LenKeHoach.jsx",
        "frontend/src/LichV2.jsx",
        "frontend/src/SoTay.jsx",
        "frontend/src/chat.jsx",
        "frontend/src/HoiBangAnh.jsx",
    )
    for rel in ui_files:
        cleaned = _strip_js_comments((REPO_ROOT / rel).read_text(encoding="utf-8")).lower()
        for phrase in ("có thể sai", "kho tư liệu", "trong kho", "từ kho", "bài kho"):
            assert not re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", cleaned), f"{rel} still contains {phrase!r}"

    hoi_anh = (REPO_ROOT / "frontend/src/HoiBangAnh.jsx").read_text(encoding="utf-8")
    for old_piece in ("Hỏi lại với:", "chọn đúng tên", 'phase: "doan"', 'phase: "xong"', 'phase === "doan"', 'phase === "xong"'):
        assert old_piece not in hoi_anh, old_piece

    chat_jsx = (REPO_ROOT / "frontend/src/chat.jsx").read_text(encoding="utf-8")
    assert "Mình đoán trong ảnh là" not in chat_jsx
    assert "trợ lý đoán" not in chat_jsx

    app_jsx = (REPO_ROOT / "frontend/src/App.jsx").read_text(encoding="utf-8")
    assert '{tinhNang.ban_do_lich && <a href="#/ban-do">Bản đồ</a>}' in app_jsx
