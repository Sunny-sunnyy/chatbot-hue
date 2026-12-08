"""Schedule edit one-step undo route (`POST /api/lich/hoan_tac`)."""
import contextlib
import copy
from datetime import date

from fastapi import APIRouter, Request
from llm import itinerary_v2 as lt2
from llm import schedule_edit as sl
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


class RainSwapRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ngay: int = Field(ge=1, le=lt2.SO_NGAY_TOI_DA)


def doi_buoi_mua_khung(bang: lt2.BangV2, khung: dict, ngay: int) -> tuple[dict, list[dict]]:
    """Đổi tất định (`0 USD`) các điểm ngoài trời trong ngày `ngay` sang điểm trong nhà / có mái che."""
    new_khung = copy.deepcopy(khung)
    target_day = next((d for d in new_khung.get("ngay") or () if d.get("ngay") == ngay), None)
    if target_day is None:
        return new_khung, []
    da_dung = set(lt2.diem_v2(new_khung))
    ts = new_khung.get("tham_so") or {}
    han_che = bool((ts.get("tre_em") or 0) >= 1 or ts.get("lon_tuoi"))
    ngay_thuc: date | None = None
    ngay_thang = new_khung.get("ngay_thang") or ()
    if 1 <= ngay <= len(ngay_thang) and isinstance(ngay_thang[ngay - 1], str):
        with contextlib.suppress(ValueError):
            ngay_thuc = date.fromisoformat(ngay_thang[ngay - 1])
    thay_doi: list[dict] = []
    for buoi in ("sang", "chieu"):
        ds = list(target_day["buoi"].get(buoi) or ())
        for idx, pid in enumerate(ds):
            old = bang.theo_id.get(pid)
            if not old or old.get("trong_nha") != "ngoai_troi":
                continue
            ung_vien = [
                d
                for d in bang.diem
                if d["id"] not in da_dung
                and not d.get("la_quan")
                and not d.get("chi_muc_toi")
                and d.get("trong_nha") in ("trong_nha", "ca_hai")
                and buoi in (d.get("buoi") or ())
                and not (han_che and d.get("bac_thang") == "nhieu")
                and (ngay_thuc is None or (lt2.dung_thu(d, ngay_thuc) and not lt2.tam_dung(d, ngay_thuc)))
            ]
            if not ung_vien:
                continue
            def _prio(d: dict) -> int:
                v = d.get("uu_tien")
                if isinstance(v, int):
                    return v
                if isinstance(v, dict) and v:
                    nums = [x for x in v.values() if isinstance(x, int)]
                    return min(nums) if nums else 99
                return 99

            ung_vien.sort(
                key=lambda d: (
                    d.get("trong_nha") != "trong_nha",
                    d.get("cum") != old.get("cum"),
                    _prio(d),
                    d["id"],
                )
            )
            cand = ung_vien[0]
            ds[idx] = cand["id"]
            da_dung.add(cand["id"])
            thay_doi.append({
                "cau": f"Đã đổi {old['ten']} sang {cand['ten']} (có mái che) ở ngày {ngay}.",
                "duoc": True,
            })
        target_day["buoi"][buoi] = ds
    return new_khung, thay_doi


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


def _sync_item_source_ids(itinerary: dict, flags, rel_to_id: dict[str, int]) -> None:
    """Restore per-item `nguon` index after rebuilding itinerary in undo or rain-swap."""
    bang = getattr(flags, "bang_lich_v2", None)
    if bang is None or not rel_to_id:
        return
    for item in lt2.moi_muc(itinerary):
        id_diem = item.get("id_diem")
        if not id_diem or id_diem not in bang.theo_id:
            continue
        rel = bang.theo_id[id_diem].get("nguon")
        if rel in rel_to_id:
            item["nguon"] = rel_to_id[rel]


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
    _sync_item_source_ids(itinerary, flags, rel_to_id)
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


@router.post("/api/lich/doi_mua")
async def rain_swap_schedule(body: RainSwapRequest, request: Request):
    """F5 (0 USD): đổi 1 chạm các điểm ngoài trời của ngày dự báo mưa sang điểm có mái che, kèm Hoàn tác."""
    state = request.app.state
    flags = get_flags(state)
    bang = getattr(flags, "bang_lich_v2", None)
    if not getattr(flags, "sua_lich_v2", False) or bang is None:
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    store = getattr(state, "conversations", None)
    cid = request.cookies.get(CONVERSATION_COOKIE)
    saved = store.get_itinerary(cid) if (store is not None and cid) else None
    if saved is None or not isinstance(saved.get("khung"), dict):
        return error_response(409, "khong_co_lich", "Hiện chưa có lịch trình đang lưu để đổi buổi mưa.")
    lock_cm = store.get_lock(cid) if hasattr(store, "get_lock") else contextlib.nullcontext()
    async with lock_cm:
        saved = store.get_itinerary(cid)
        if saved is None or not isinstance(saved.get("khung"), dict):
            return error_response(409, "khong_co_lich", "Hiện chưa có lịch trình đang lưu để đổi buổi mưa.")
        new_khung, thay_doi = doi_buoi_mua_khung(bang, saved["khung"], body.ngay)
        if not thay_doi:
            return {
                "trang_thai": "khong_doi",
                "cau": f"Ngày {body.ngay} đã toàn điểm trong nhà / có mái che hoặc chưa còn điểm thay phù hợp.",
            }
        saved_new = {**saved, "khung": new_khung}
        if getattr(flags, "quan_lich", False):
            from llm import itinerary_dining as ql
            saved_new["an"] = ql.an_uong(
                flags.quan_bang,
                bang,
                new_khung,
                flags.quan_toa_do,
                flags.quan_trua_kho_truoc,
                khung_cu=saved["khung"],
                an_cu=saved.get("an") if isinstance(saved.get("an"), list) else None,
            )
        else:
            saved_new.pop("an", None)
        lines = tuple(d["cau"] for d in thay_doi)
        rev = store.save_itinerary(cid, saved_new, truoc=saved, dong=lines)
        store.append(
            cid,
            f"Đổi buổi mưa ngày {body.ngay} sang điểm có mái che",
            "",
            f"{GHI_CHU_SUA_DAU}{' '.join(lines)}]",
        )
    itinerary, item_descriptions = build_saved_itinerary(saved_new, flags)
    if rev:
        itinerary["lich_rev"] = rev
    hoan_tac = sl.nut_hoan_tac(new_khung, saved_new.get("ngay_di"), thay_doi) if flags.sua_lich_hoan_tac else None
    if hoan_tac:
        itinerary["hoan_tac"] = hoan_tac
    sources, rel_to_id = _undo_sources_with_map(itinerary, flags, state)
    _sync_item_source_ids(itinerary, flags, rel_to_id)
    item_descriptions = _sync_item_citations(item_descriptions, itinerary, flags, rel_to_id)
    summary = " ".join(lines)
    van_ban = f"{summary}\n\n{lt2.ghep_chu(itinerary, _undo_item_descriptions(itinerary, item_descriptions, flags))}"
    return {
        "trang_thai": "da_doi",
        "cau": summary,
        "van_ban": van_ban,
        "notice": MAY_HAVE_CHANGED_NOTICE,
        "nguon": sources,
        "lich": itinerary,
        "thay_doi": thay_doi,
        "hoan_tac": hoan_tac,
        "cau_muc": item_descriptions,
        "an_toan": saved_new.get("an_toan"),
        **({"lich_rev": rev} if rev else {}),
    }
