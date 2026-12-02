"""Itinerary export routes (`GET/POST /api/lich/pptx`, `GET /api/lich/ics`)."""
import asyncio
import json
import logging
from pathlib import Path

from fastapi import APIRouter, Query, Request
from fastapi.responses import Response
from llm import weather_forecast as tt
from llm.slide_designer import thiet_ke_slide

from api.canonical_itinerary import normalize_itinerary
from api.concurrency import PerLoopSemaphore
from api.ics_export import MissingDepartureDateError, build_ics
from api.pptx_catalog import ALLOWED_THEMES, chon_theme_mac_dinh
from api.pptx_export import build_pptx, build_pptx_v2, build_v1_slides, build_v2_fallback_deck, plan_to_slides
from api.route_deps import (
    CONVERSATION_COOKIE,
    STALE_ITINERARY_MESSAGE,
    build_saved_itinerary,
    error_response,
    get_flags,
    verify_itinerary_rev,
)

logger = logging.getLogger("slide_designer")
router = APIRouter()

IMAGE_ASSETS_DIR = Path(__file__).resolve().parents[3] / "frontend" / "public"
PPTX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
ICS_MEDIA_TYPE = "text/calendar; charset=utf-8"
ITINERARY_EXPIRED_MESSAGE = "Chưa có lịch để tải hoặc lịch đã hết hạn — bấm Lên kế hoạch để tạo lại rồi tải."
MISSING_DEPARTURE_DATE_MESSAGE = (
    "Lịch chưa có ngày đi — hãy chọn ngày đi ở biểu mẫu hoặc nhắn ngày khởi hành để tải file .ics."
)
PPTX_SEMAPHORE = PerLoopSemaphore(2)


async def _render_pptx_async(fn, *args) -> bytes:
    """Render `.pptx` in a bounded thread pool to protect RAM/CPU."""
    async with PPTX_SEMAPHORE.get():
        return await asyncio.to_thread(fn, *args)


def _load_itinerary_and_check_rev(store, cid: str | None, rev: str | None):
    if store is None:
        return None, error_response(404, "khong_co_lich", ITINERARY_EXPIRED_MESSAGE)
    if hasattr(store, "get_itinerary_and_rev"):
        saved, current_rev = store.get_itinerary_and_rev(cid)
    else:
        saved = store.get_itinerary(cid)
        current_rev = store.get_itinerary_rev(cid) if hasattr(store, "get_itinerary_rev") else None
    if saved is None:
        return None, error_response(404, "khong_co_lich", ITINERARY_EXPIRED_MESSAGE)
    rev_err = verify_itinerary_rev(store, cid, rev, current_rev=current_rev)
    if rev_err is not None:
        return None, rev_err
    return saved, None


def _attach_created_date(deck: dict, created_date: str) -> dict:
    slides = list(deck.get("slides") or [])
    if slides and slides[0].get("kieu") == "bia" and not slides[0].get("ngay_tao"):
        slides[0] = {**slides[0], "ngay_tao": created_date}
    return {**deck, "ngay_tao": created_date, "slides": slides}


async def _build_pptx_v2_response(
    request: Request,
    saved: dict,
    flags,
    *,
    theme_id: str | None = None,
    use_llm: bool | None = None,
    expected_rev: str | None = None,
) -> Response:
    state = request.app.state
    store = state.conversations
    cookie = request.cookies.get(CONVERSATION_COOKIE)
    cfg = getattr(flags, "slide_designer_cfg", None)
    effective_use_llm = bool((cfg or {}).get("use_llm", False)) if use_llm is None else bool(use_llm)
    itinerary, descriptions = build_saved_itinerary(saved, flags)
    canonical = normalize_itinerary(
        itinerary,
        descriptions,
        safety_notice=saved.get("an_toan"),
        assets_dir=IMAGE_ASSETS_DIR,
    )
    theme = theme_id if theme_id in ALLOWED_THEMES else chon_theme_mac_dinh(canonical.get("tham_so"))
    deck = (
        store.get_slide_cache(cookie, canonical["itinerary_hash"], theme)
        if (effective_use_llm and hasattr(store, "get_slide_cache"))
        else None
    )
    if deck is None:
        client = getattr(getattr(state, "generator", None), "client", None)
        res = await thiet_ke_slide(
            canonical,
            theme_id=theme,
            cfg=cfg,
            client=client,
            use_llm=effective_use_llm,
            plan_to_slides_fn=plan_to_slides,
            fallback_deck_fn=build_v2_fallback_deck,
        )
        rev_err = verify_itinerary_rev(store, cookie, expected_rev)
        if rev_err is not None:
            return rev_err
        deck = res.deck_plan
        slide_source = "ai" if res.used_llm else "code"
        if res.used_llm and hasattr(store, "save_slide_cache") and deck is not None:
            store.save_slide_cache(cookie, canonical["itinerary_hash"], theme, deck)
    else:
        slide_source = "cache_ai"
        cached_layouts = list(
            dict.fromkeys(s.get("layout_id", "") for s in (deck or {}).get("slides", []) if s.get("layout_id"))
        )
        logger.info(
            "slide_designer %s",
            json.dumps(
                {
                    "slide_designer": True,
                    "used_llm": False,
                    "cache_hit": True,
                    "usd": 0.0,
                    "input_tokens": 0,
                    "cached_tokens": 0,
                    "output_tokens": 0,
                    "retries": 0,
                    "layouts": cached_layouts,
                },
                ensure_ascii=False,
            ),
        )
    today = tt.hom_nay_vn()
    deck = _attach_created_date(deck, f"{today.day}/{today.month}/{today.year}")
    layouts_hdr = ",".join(
        dict.fromkeys(s.get("layout_id", "") for s in (deck or {}).get("slides", []) if s.get("layout_id"))
    )
    pptx_bytes = await _render_pptx_async(build_pptx_v2, deck, IMAGE_ASSETS_DIR)
    return Response(
        pptx_bytes,
        media_type=PPTX_MEDIA_TYPE,
        headers={
            "Content-Disposition": 'attachment; filename="lich-trinh-hue.pptx"',
            "Cache-Control": "no-store",
            "X-Slide-Layouts": layouts_hdr,
            "X-Slide-Source": slide_source,
        },
    )


@router.get("/api/lich/pptx")
async def export_pptx(
    request: Request,
    theme: str | None = Query(default=None, max_length=40),
    rev: str | None = Query(default=None, max_length=64),
):
    """Export the saved itinerary as a deterministic `.pptx` file."""
    state = request.app.state
    flags = get_flags(state)
    if not flags.xuat_pptx and not getattr(flags, "slide_designer", False):
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    store = getattr(state, "conversations", None)
    cid = request.cookies.get(CONVERSATION_COOKIE)
    saved, rev_err = _load_itinerary_and_check_rev(store, cid, rev)
    if rev_err is not None:
        return rev_err
    if getattr(flags, "slide_designer", False):
        return await _build_pptx_v2_response(
            request, saved, flags, theme_id=theme, use_llm=False, expected_rev=rev
        )
    itinerary, descriptions = build_saved_itinerary(saved, flags)
    today = tt.hom_nay_vn()
    slides = build_v1_slides(
        itinerary,
        descriptions,
        created_date=f"{today.day}/{today.month}/{today.year}",
        safety_notice=saved.get("an_toan"),
    )
    pptx_bytes = await _render_pptx_async(build_pptx, slides, IMAGE_ASSETS_DIR)
    return Response(
        pptx_bytes,
        media_type=PPTX_MEDIA_TYPE,
        headers={
            "Content-Disposition": 'attachment; filename="lich-trinh-hue.pptx"',
            "Cache-Control": "no-store",
            "X-Slide-Source": "code",
        },
    )


@router.post("/api/lich/pptx")
async def export_smart_pptx(request: Request, rev: str | None = Query(default=None, max_length=64)):
    """Export `.pptx` v2 using Slide Designer AI when `slide_designer_cfg.use_llm` is on."""
    state = request.app.state
    flags = get_flags(state)
    if not getattr(flags, "slide_designer", False):
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    if not bool((getattr(flags, "slide_designer_cfg", None) or {}).get("use_llm", False)):
        return error_response(
            409,
            "slide_ai_disabled",
            "Chế độ thiết kế slide AI hiện đang tắt — hãy dùng Tải PowerPoint nhanh.",
        )
    theme_id = None
    body_rev = None
    try:
        body = await request.json()
        if isinstance(body, dict):
            if isinstance(body.get("theme_id"), str):
                theme_id = body["theme_id"]
            if "rev" in body and body.get("rev") is not None:
                body_rev = str(body["rev"])
    except Exception:
        theme_id = None
    store = getattr(state, "conversations", None)
    cid = request.cookies.get(CONVERSATION_COOKIE)
    effective_rev = body_rev if body_rev is not None else rev
    saved, rev_err = _load_itinerary_and_check_rev(store, cid, effective_rev)
    if rev_err is not None:
        return rev_err
    return await _build_pptx_v2_response(
        request, saved, flags, theme_id=theme_id, expected_rev=effective_rev
    )


@router.get("/api/lich/ics")
def export_ics(request: Request, rev: str | None = Query(default=None, max_length=64)):
    """Export the saved itinerary as an RFC 5545 `.ics` calendar file."""
    state = request.app.state
    flags = get_flags(state)
    if not getattr(flags, "xuat_nang_cao", False):
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    store = getattr(state, "conversations", None)
    cid = request.cookies.get(CONVERSATION_COOKIE)
    saved, rev_err = _load_itinerary_and_check_rev(store, cid, rev)
    if rev_err is not None:
        return rev_err
    if not saved.get("ngay_di"):
        return error_response(400, "thieu_ngay_di", MISSING_DEPARTURE_DATE_MESSAGE)
    itinerary, descriptions = build_saved_itinerary(saved, flags)
    canonical = normalize_itinerary(
        itinerary,
        descriptions,
        safety_notice=saved.get("an_toan"),
        assets_dir=IMAGE_ASSETS_DIR,
    )
    try:
        res = build_ics(canonical)
    except MissingDepartureDateError as exc:
        return error_response(400, "thieu_ngay_di", str(exc))
    return Response(
        res["ics"].encode("utf-8"),
        media_type=ICS_MEDIA_TYPE,
        headers={"Content-Disposition": 'attachment; filename="lich-trinh-hue.ics"', "Cache-Control": "no-store"},
    )


__all__ = [
    "IMAGE_ASSETS_DIR",
    "PPTX_SEMAPHORE",
    "STALE_ITINERARY_MESSAGE",
    "build_saved_itinerary",
    "export_ics",
    "export_pptx",
    "export_smart_pptx",
    "router",
    "thiet_ke_slide",
    "verify_itinerary_rev",
]
