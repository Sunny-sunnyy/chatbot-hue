"""Schedule edit one-step undo route (`POST /api/lich/hoan_tac`)."""
import contextlib

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field

from api.conversations import GHI_CHU_SUA_DAU
from api.route_deps import CONVERSATION_COOKIE, build_saved_itinerary, error_response, get_flags

router = APIRouter()

UNDO_HISTORY_QUESTION = "Hoàn tác lần sửa lịch vừa rồi"
UNDO_SUCCESS_TEMPLATE = "Đã hoàn tác lần sửa «{dong}» — lịch trở lại như trước lần sửa đó."
UNDO_FAILED_MESSAGE = (
    "Lần sửa này không còn hoàn tác được. Bạn có thể sửa tiếp từ lịch hiện tại hoặc mở Lên kế hoạch để xem lịch."
)


class UndoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    token: str = Field(alias="ma", min_length=1, max_length=64)


@router.post("/api/lich/hoan_tac")
async def undo_schedule_edit(body: UndoRequest, request: Request):
    """Revert the saved itinerary by one step when the undo token matches."""
    state = request.app.state
    flags = get_flags(state)
    if not getattr(flags, "sua_lich_hoan_tac", False):
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    store = getattr(state, "conversations", None)
    cid = request.cookies.get(CONVERSATION_COOKIE)
    if store is None:
        return error_response(409, "khong_hoan_tac_duoc", UNDO_FAILED_MESSAGE)
    lock_cm = store.get_lock(cid) if (cid and hasattr(store, "get_lock")) else contextlib.nullcontext()
    async with lock_cm:
        if hasattr(store, "undo_with_rev"):
            result = store.undo_with_rev(cid, body.token)
            if result is None:
                return error_response(409, "khong_hoan_tac_duoc", UNDO_FAILED_MESSAGE)
            saved, lines, rev = result
        else:
            old_result = store.undo(cid, body.token)
            if old_result is None:
                return error_response(409, "khong_hoan_tac_duoc", UNDO_FAILED_MESSAGE)
            saved, lines = old_result
            rev = store.get_itinerary_rev(cid) if hasattr(store, "get_itinerary_rev") else None
        message = UNDO_SUCCESS_TEMPLATE.format(dong=" ".join(lines))
        store.append(cid, UNDO_HISTORY_QUESTION, "", f"{GHI_CHU_SUA_DAU}{message}]")
    itinerary, item_descriptions = build_saved_itinerary(saved, flags)
    if rev:
        itinerary["lich_rev"] = rev
    return {
        "trang_thai": "da_hoan_tac",
        "cau": message,
        "lich": itinerary,
        "cau_muc": item_descriptions,
        "an_toan": saved.get("an_toan"),
        **({"lich_rev": rev} if rev else {}),
    }
