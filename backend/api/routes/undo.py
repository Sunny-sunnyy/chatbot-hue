"""Schedule edit one-step undo route (`POST /api/lich/hoan_tac`)."""
import contextlib

from fastapi import APIRouter, Request
from llm import itinerary_v2 as lt2
from llm.citations import CITATION_PATTERN
from llm.full_corpus_prompt import MAY_HAVE_CHANGED_NOTICE
from pydantic import BaseModel, ConfigDict, Field
from retrieval.full_corpus_context import PackedSource

from api.conversations import GHI_CHU_SUA_DAU
from api.route_deps import (
    CONVERSATION_COOKIE,
    build_saved_itinerary,
    error_response,
    explore_article_ids,
    get_flags,
    source_responses,
)

router = APIRouter()

UNDO_HISTORY_QUESTION = "Hoàn tác lần sửa lịch vừa rồi"
UNDO_SUCCESS_TEMPLATE = "Đã hoàn tác lần sửa «{dong}» — lịch trở lại như trước lần sửa đó."
UNDO_FAILED_MESSAGE = (
    "Lần sửa này không còn hoàn tác được. Bạn có thể sửa tiếp từ lịch hiện tại hoặc mở Lên kế hoạch để xem lịch."
)


class UndoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    token: str = Field(alias="ma", min_length=1, max_length=64)


def _undo_item_descriptions(itinerary: dict, item_descriptions: dict, flags) -> dict[str, str]:
    bang = getattr(flags, "bang_lich_v2", None)
    full: dict[str, str] = {}
    for item in lt2.moi_muc(itinerary):
        id_muc = item["id_muc"]
        if id_muc in item_descriptions:
            full[id_muc] = item_descriptions[id_muc]
        elif bang is not None and item.get("id_diem") in bang.theo_id:
            loai = ", ".join(lt2.NHAN_LOAI[x] for x in bang.theo_id[item["id_diem"]]["loai"])
            full[id_muc] = f"{item['ten']} — điểm {loai}."
        else:
            full[id_muc] = item["ten"]
    return full


def _undo_sources_with_map(itinerary: dict, flags, state) -> tuple[list[dict], dict[str, int]]:
    bang = getattr(flags, "bang_lich_v2", None)
    muc_luc = getattr(flags, "muc_luc", None)
    if bang is None or muc_luc is None:
        return [], {}
    bai_theo_rel = {bai.rel: bai for bai in muc_luc}
    article_ids = explore_article_ids(state)
    packed: list[PackedSource] = []
    rel_to_id: dict[str, int] = {}
    for item in lt2.moi_muc(itinerary):
        id_diem = item.get("id_diem")
        if not id_diem or id_diem not in bang.theo_id:
            continue
        rel = bang.theo_id[id_diem]["nguon"]
        if rel in rel_to_id:
            continue
        bai = bai_theo_rel.get(rel)
        if bai is None:
            continue
        source_id = len(packed) + 1
        rel_to_id[rel] = source_id
        excerpts = (bai.tom_tat,) if bai.tom_tat else ((bai.dong[0],) if bai.dong else ())
        packed.append(
            PackedSource(
                id=source_id,
                title=bai.tieu_de,
                heading_path=(),
                excerpts=excerpts,
                source=bai.rel,
            )
        )
    return [src.model_dump(by_alias=True) for src in source_responses(packed, article_ids)], rel_to_id


def _undo_sources(itinerary: dict, flags, state) -> list[dict]:
    sources, _ = _undo_sources_with_map(itinerary, flags, state)
    return sources


def _sync_item_citations(
    item_descriptions: dict[str, str],
    itinerary: dict,
    flags,
    rel_to_id: dict[str, int],
) -> dict[str, str]:
    """Realign `[n]` markers in `item_descriptions` so shared-article places never shift subsequent indices."""
    bang = getattr(flags, "bang_lich_v2", None)
    if bang is None or not rel_to_id:
        return item_descriptions
    synced = dict(item_descriptions)
    for item in lt2.moi_muc(itinerary):
        id_muc = item["id_muc"]
        id_diem = item.get("id_diem")
        if id_muc not in synced or not id_diem or id_diem not in bang.theo_id:
            continue
        rel = bang.theo_id[id_diem]["nguon"]
        source_id = rel_to_id.get(rel)
        if source_id is not None and CITATION_PATTERN.search(synced[id_muc]):
            synced[id_muc] = CITATION_PATTERN.sub(f"[{source_id}]", synced[id_muc])
    return synced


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
    sources, rel_to_id = _undo_sources_with_map(itinerary, flags, state)
    item_descriptions = _sync_item_citations(item_descriptions, itinerary, flags, rel_to_id)
    van_ban = f"{message}\n\n{lt2.ghep_chu(itinerary, _undo_item_descriptions(itinerary, item_descriptions, flags))}"
    return {
        "trang_thai": "da_hoan_tac",
        "cau": message,
        "van_ban": van_ban,
        "notice": MAY_HAVE_CHANGED_NOTICE,
        "nguon": sources,
        "lich": itinerary,
        "cau_muc": item_descriptions,
        "an_toan": saved.get("an_toan"),
        **({"lich_rev": rev} if rev else {}),
    }
