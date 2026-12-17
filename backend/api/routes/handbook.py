"""Trip handbook SSE generation (`POST /api/so_tay`) and Word export (`GET /api/so_tay/docx`)."""
import asyncio
import json
import logging
import time

import anyio
from core.schema import GenerationError, RetrievalDependencyError
from fastapi import APIRouter, Query, Request
from fastapi.responses import Response
from llm import trip_handbook as st
from llm.generator_openai_full_corpus import CallLog
from retrieval.full_corpus_context import FullCorpusContextBuilder

from api.concurrency import EXPORT_SEMAPHORE, EXPORT_SEMAPHORE_TIMEOUT_S, run_bounded_task
from api.docx_export import DEFAULT_ASSETS_DIR, DOCX_MEDIA_TYPE, build_handbook_docx
from api.route_deps import (
    CONVERSATION_COOKIE,
    SECTION_CONCURRENCY,
    ClosingStreamingResponse,
    accumulate_usage,
    build_evidence_context,
    build_saved_itinerary,
    error_response,
    get_flags,
    get_ready_generator,
    retrieval_not_ready_response,
    sse_event,
    verify_itinerary_rev,
)
from api.routes.chat_metrics import GIT_SHA
from api.share_link import public_base_url, share_url_for_itinerary

router = APIRouter()
logger = logging.getLogger("so_tay")
NO_ITINERARY_MESSAGE = "Bạn cần một lịch để tạo sổ tay."
MISSING_HANDBOOK_CACHE_MESSAGE = "Chưa có sổ tay cho lịch này — hãy mở Sổ tay để tạo trước khi tải file Word."
DOCX_SEMAPHORE = EXPORT_SEMAPHORE


async def _build_model_section(
    kind: str,
    block_keys: tuple[str, ...],
    search_query: str,
    heading: str,
    article_id: str | None,
    blocks: list[dict],
    sources: list[dict],
    state,
    generator,
    counters: dict,
    place_name: str | None = None,
) -> str:
    """Retrieve evidence and run LLM extraction for one handbook section."""
    safety_pointer, status = None, "xong"
    try:
        search_res = await asyncio.to_thread(state.retrieval_service.search, search_query)
        article_docs = await asyncio.to_thread(state.retrieval_service.doan_cua_bai, article_id) if article_id else []
        docs = [
            doc
            for doc in st.chon_bang_chung(search_res.documents, article_docs, article_id, ten_rieng=place_name)
            if FullCorpusContextBuilder.format_source(doc, 0) is not None
        ]
        context_text, corpus_sources = build_evidence_context(docs, len(sources) + 1)
        safety_doc = st.doan_canh_bao(article_docs) if kind == "diem" and not place_name else None
        safety_num = next(
            (src["id"] for src, doc in zip(corpus_sources, docs) if safety_doc is not None and doc.id == safety_doc.id),
            None,
        )
        if safety_num is not None:
            sources.append(next(src for src in corpus_sources if src["id"] == safety_num))
            pointer_text = st.cau_tro_an_toan(safety_doc)
            safety_pointer = (safety_num, pointer_text) if pointer_text else None
        if not corpus_sources:
            blocks.extend({"nhan": st.NHAN[k], "kieu": "thieu", "chu": None, "gach": None} for k in block_keys)
            return "xong"
        log = CallLog()
        try:
            raw = await generator.viet_so_tay(kind, f"{heading}\n\nBằng chứng:\n{context_text}", log)
        finally:
            accumulate_usage(counters, log.calls, getattr(generator, "provider", "openai"))
        valid_ids = {src["id"] for src in corpus_sources}
        priority_ids = frozenset() if safety_num is None else frozenset({safety_num})
        built = [
            st.khoi_model(
                key,
                raw.get(key) or [],
                valid_ids,
                cam_gio_gia=kind == "diem",
                nguon_uu_tien=priority_ids if key == "luu_y" else frozenset(),
            )
            for key in block_keys
        ]
        sources.extend(src for src in corpus_sources if src["id"] != safety_num)
        if any(st.la_y_canh_bao(line, None) for blk, _ in built for line in blk.get("gach") or ()):
            safety_pointer = None
        for blk, dropped in built:
            blocks.append(blk)
            for reason, value in dropped.items():
                if reason == "chu":
                    for drop_reason, line in value:
                        logger.info("so_tay dropped item (%s): %s", drop_reason, line)
                else:
                    counters["bo_" + reason] += value
    except Exception as exc:
        if isinstance(exc, (GenerationError, RetrievalDependencyError)):
            logger.warning("so_tay section failed: %s", type(exc).__name__)
        else:
            logger.exception("so_tay section failed unexpectedly")
        status = "loi"
    if safety_pointer is not None:
        safety_text = f"{safety_pointer[1]} [{safety_pointer[0]}]"
        blocks.append({"nhan": None, "kieu": "an_toan", "chu": safety_text, "gach": None})
        counters["tro_an_toan"] = counters.get("tro_an_toan", 0) + 1
    return status


async def _build_section(
    section: dict,
    itinerary: dict,
    safety_notice: str | None,
    state,
    flags,
    generator,
    counters: dict,
) -> dict:
    started = time.perf_counter()
    status, blocks, sources = "xong", [], []
    try:
        if section["loai"] == "diem":
            card_table = flags.the_noi_bang
            if section["bai_id"]:
                card = next((n for n in (card_table.noi if card_table else ()) if n.rel == section["bai_id"]), None)
            else:
                card = None
            place = flags.bang_lich_v2.theo_id.get(section["id_diem"], {}) if flags.bang_lich_v2 else {}
            blocks, sources = st.du_kien(card, card_table, section["bai_id"])
            status = await _build_model_section(
                "diem",
                ("nen_xem", "luu_y"),
                st.CAU_TIM_DIEM.format(ten=section["ten"]),
                f"Điểm: {section['ten']}",
                section["bai_id"] or place.get("nguon"),
                blocks,
                sources,
                state,
                generator,
                counters,
                place_name=None if section["bai_id"] else section["ten"],
            )
        elif section["loai"] == "an_uong":
            blocks, sources = st.muc_an_uong(section["an"], flags.the_noi_bang)
        elif section["loai"] == "luu_tru":
            blocks, sources = st.muc_luu_tru(section["o_dau"])
        else:
            status = await _build_model_section(
                "di_lai",
                ("di_lai",),
                st.CAU_TIM_DI_LAI,
                "Phần cần viết: Đi lại giữa các điểm tham quan ở Huế",
                None,
                blocks,
                sources,
                state,
                generator,
                counters,
            )
    except Exception:
        logger.exception("so_tay section build failed")
        status = "loi"
    if section["loai"] == "truoc_khi_di":
        try:
            blocks = [*blocks, *st.doan_chung(itinerary, safety_notice)]
        except Exception:
            logger.exception("so_tay closing lines failed")
            if safety_notice:
                blocks = [*blocks, {"nhan": None, "kieu": "an_toan", "chu": safety_notice, "gach": None}]
            status = "loi"
    return {
        "id": section["id"],
        "trang_thai": status,
        "doan": st.tach_ma(blocks),
        "nguon": st.nguon_da_dung(blocks, sources),
        "giay": round(time.perf_counter() - started, 1),
    }


async def stream_handbook_events(
    outline: list[dict],
    itinerary: dict,
    safety_notice: str | None,
    state,
    flags,
    generator,
    *,
    store=None,
    conversation_id: str | None = None,
    itinerary_rev: str | None = None,
):
    """Stream SSE events (`dan_y`, `muc`*, `xong`) for the trip handbook."""
    started = time.perf_counter()
    counters = {"goi_model": 0, "bo_khong_nguon": 0, "bo_qua_dai": 0, "bo_gio_gia": 0, "bo_qua_tran": 0}
    tasks: list[asyncio.Task] = []
    muc_by_id: dict[str, dict] = {}
    failed = 0
    stream_status = "loi"
    tieu_de = f"Sổ tay cho chuyến đi Huế {len(itinerary['ngay'])} ngày"
    try:
        yield sse_event(
            "dan_y",
            {
                "tieu_de": tieu_de,
                "so_ngay": len(itinerary["ngay"]),
                **({"lich_rev": itinerary_rev} if itinerary_rev else {}),
                "muc": [st.ra_giao_dien(sec) for sec in outline],
            },
        )
        sem = asyncio.Semaphore(SECTION_CONCURRENCY)

        async def run_one(sec: dict) -> dict:
            async with sem:
                try:
                    return await _build_section(sec, itinerary, safety_notice, state, flags, generator, counters)
                except Exception:
                    logger.exception("so_tay section crashed")
                    return {"id": sec["id"], "trang_thai": "loi", "doan": [], "nguon": [], "giay": 0.0}

        tasks = [asyncio.create_task(run_one(sec)) for sec in outline]
        for fut in asyncio.as_completed(tasks):
            result = await fut
            muc_by_id[result["id"]] = result
            failed += result["trang_thai"] == "loi"
            yield sse_event("muc", result)
        if store is not None and conversation_id and itinerary_rev and hasattr(store, "save_handbook_cache"):
            cached_sections = [
                {
                    **st.ra_giao_dien(sec),
                    **(muc_by_id.get(sec["id"]) or {"trang_thai": "loi", "doan": [], "nguon": []}),
                }
                for sec in outline
            ]
            cached_sources = [
                src
                for sec in cached_sections
                for src in (sec.get("nguon") or ())
            ]
            store.save_handbook_cache(
                conversation_id,
                itinerary_rev,
                {
                    "tieu_de": tieu_de,
                    "so_ngay": len(itinerary["ngay"]),
                    "itinerary_rev": itinerary_rev,
                    "muc": cached_sections,
                    "nguon": cached_sources,
                },
            )
        seconds = round(time.perf_counter() - started, 1)
        stream_status = "hoan_tat"
        yield sse_event(
            "xong",
            {
                "giay": seconds,
                "so_muc": len(outline),
                "so_muc_loi": failed,
                "so_loi_goi_model": counters["goi_model"],
                "y_bi_bo": {k[3:]: v for k, v in counters.items() if k.startswith("bo_")},
                "so_dong_tro_an_toan": counters.get("tro_an_toan", 0),
            },
        )
    except (asyncio.CancelledError, GeneratorExit):
        stream_status = "bi_ngat"
        raise
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        if tasks:
            with anyio.CancelScope(shield=True):
                await asyncio.gather(*tasks, return_exceptions=True)
        seconds = round(time.perf_counter() - started, 1)
        logger.info(
            "so_tay done %s",
            json.dumps(
                {
                    "status": stream_status,
                    "sections": len(outline),
                    "failed": failed,
                    "seconds": seconds,
                    "llm_calls": counters["goi_model"],
                    "input_tokens": counters.get("input_tokens", 0),
                    "output_tokens": counters.get("output_tokens", 0),
                    "cached_tokens": counters.get("cached_tokens", 0),
                    "usd": round(counters.get("usd", 0.0), 6),
                    "model": getattr(generator, "model", None),
                    "git_sha": GIT_SHA,
                    "dropped": {k: v for k, v in counters.items() if k.startswith("bo_") and v},
                },
                ensure_ascii=False,
            ),
        )


def _is_complete_handbook_cache(cached: dict | None) -> bool:
    return bool(cached) and all(sec.get("trang_thai") != "loi" for sec in (cached.get("muc") or ()))


async def _replay_handbook_events(cached: dict):
    sections = list(cached.get("muc") or ())
    outline_items = [
        {k: v for k, v in sec.items() if k not in {"trang_thai", "doan", "nguon", "giay"}}
        for sec in sections
    ]
    itinerary_rev = cached.get("itinerary_rev")
    yield sse_event(
        "dan_y",
        {
            "tieu_de": cached.get("tieu_de"),
            "so_ngay": cached.get("so_ngay"),
            **({"lich_rev": itinerary_rev} if itinerary_rev else {}),
            "muc": outline_items,
        },
    )
    safety_lines = 0
    for sec in sections:
        blocks = sec.get("doan") or ()
        if sec.get("loai") != "truoc_khi_di":
            safety_lines += sum(1 for blk in blocks if blk.get("kieu") == "an_toan")
        yield sse_event(
            "muc",
            {
                "id": sec["id"],
                "trang_thai": sec.get("trang_thai", "xong"),
                "doan": blocks,
                "nguon": sec.get("nguon") or (),
                "giay": 0.0,
            },
        )
    yield sse_event(
        "xong",
        {
            "giay": 0.0,
            "so_muc": len(sections),
            "so_muc_loi": 0,
            "so_loi_goi_model": 0,
            "y_bi_bo": {},
            "so_dong_tro_an_toan": safety_lines,
            "tu_dem": True,
        },
    )


@router.post("/api/so_tay")
async def generate_handbook(request: Request, rev: str | None = Query(default=None, max_length=64)):
    """Stream trip handbook sections generated from the saved conversation itinerary."""
    state = request.app.state
    flags = get_flags(state)
    if not getattr(flags, "so_tay", False):
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    store = getattr(state, "conversations", None)
    cid = request.cookies.get(CONVERSATION_COOKIE)
    if store is None:
        saved, current_rev = None, None
    elif hasattr(store, "get_itinerary_and_rev"):
        saved, current_rev = store.get_itinerary_and_rev(cid)
    else:
        saved = store.get_itinerary(cid)
        current_rev = store.get_itinerary_rev(cid) if hasattr(store, "get_itinerary_rev") else None
    if saved is None:
        return error_response(409, "khong_co_lich", NO_ITINERARY_MESSAGE)
    rev_err = verify_itinerary_rev(store, cid, rev, current_rev=current_rev)
    if rev_err is not None:
        return rev_err
    cached = store.get_handbook_cache(cid, current_rev) if hasattr(store, "get_handbook_cache") else None
    if _is_complete_handbook_cache(cached):
        return ClosingStreamingResponse(
            _replay_handbook_events(cached),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
    not_ready = retrieval_not_ready_response(state, None)
    if not_ready is not None:
        return not_ready
    generator = get_ready_generator(state)
    if generator is None:
        return error_response(503, "generator_not_ready", "Không thể tạo sổ tay vào lúc này.")
    itinerary, _ = build_saved_itinerary(saved, flags)
    return ClosingStreamingResponse(
        stream_handbook_events(
            st.dan_y(itinerary),
            itinerary,
            saved.get("an_toan"),
            state,
            flags,
            generator,
            store=store,
            conversation_id=cid,
            itinerary_rev=current_rev,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/api/so_tay/docx")
async def export_handbook_docx(request: Request, rev: str | None = Query(default=None, max_length=64)):
    """Export cached trip handbook as a Word (`.docx`) document (0 USD)."""
    state = request.app.state
    flags = get_flags(state)
    if not getattr(flags, "so_tay", False):
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    store = getattr(state, "conversations", None)
    cid = request.cookies.get(CONVERSATION_COOKIE)
    if store is None:
        saved, current_rev = None, None
    elif hasattr(store, "get_itinerary_and_rev"):
        saved, current_rev = store.get_itinerary_and_rev(cid)
    else:
        saved = store.get_itinerary(cid)
        current_rev = store.get_itinerary_rev(cid) if hasattr(store, "get_itinerary_rev") else None
    if saved is None:
        return error_response(409, "khong_co_lich", NO_ITINERARY_MESSAGE)
    rev_err = verify_itinerary_rev(store, cid, rev, current_rev=current_rev)
    if rev_err is not None:
        return rev_err
    cached = store.get_handbook_cache(cid, current_rev) if hasattr(store, "get_handbook_cache") else None
    if cached is None:
        return error_response(404, "chua_co_so_tay", MISSING_HANDBOOK_CACHE_MESSAGE)
    itinerary_for_qr, _ = build_saved_itinerary(saved, flags)
    payload_docx = {
        **cached,
        "qr_url": share_url_for_itinerary(itinerary_for_qr, public_base_url(str(request.base_url))),
    }
    try:
        docx_bytes = await run_bounded_task(
            DOCX_SEMAPHORE,
            EXPORT_SEMAPHORE_TIMEOUT_S,
            build_handbook_docx,
            payload_docx,
            DEFAULT_ASSETS_DIR,
        )
    except asyncio.TimeoutError:
        return error_response(503, "service_busy", "Hệ thống đang bận xuất tệp. Vui lòng thử lại sau.")
    return Response(
        docx_bytes,
        media_type=DOCX_MEDIA_TYPE,
        headers={
            "Content-Disposition": 'attachment; filename="so-tay-hue.docx"',
            "Cache-Control": "no-store",
        },
    )
