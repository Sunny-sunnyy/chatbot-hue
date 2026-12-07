"""Topic profile routes (`GET /api/ho_so/chu_de`, `POST /api/ho_so`, `GET /api/ho_so/docx`)."""
import asyncio
import json
import logging
import re
import threading
import time

import anyio
from fastapi import APIRouter, Query, Request
from fastapi.responses import Response
from llm import topic_profiles as hs
from llm import trip_handbook as st
from llm.generator_openai_full_corpus import CallLog
from pydantic import BaseModel, ConfigDict, Field
from retrieval.full_corpus_context import FullCorpusContextBuilder

from api.concurrency import EXPORT_SEMAPHORE, EXPORT_SEMAPHORE_TIMEOUT_S, PerLoopSemaphore, run_bounded_task
from api.docx_export import DEFAULT_ASSETS_DIR, DOCX_MEDIA_TYPE, build_profile_docx
from api.route_deps import (
    SECTION_CONCURRENCY,
    ClosingStreamingResponse,
    accumulate_usage,
    build_evidence_context,
    error_response,
    get_flags,
    get_ready_generator,
    retrieval_not_ready_response,
    sse_event,
)
from api.routes.chat_metrics import GIT_SHA

router = APIRouter()
logger = logging.getLogger("ho_so")
DOCX_SEMAPHORE = EXPORT_SEMAPHORE
MISSING_PROFILE_CACHE_MESSAGE = "Chưa có dữ liệu hồ sơ cho chủ đề này — hãy tạo hồ sơ trước khi tải file Word."
_TOPIC_LOCKS_GUARD = threading.Lock()


def _get_topic_lock(state, topic_code: str) -> PerLoopSemaphore:
    with _TOPIC_LOCKS_GUARD:
        locks = getattr(state, "ho_so_locks", None)
        if locks is None:
            locks = state.ho_so_locks = {}
        lock = locks.get(topic_code)
        if lock is None:
            lock = PerLoopSemaphore(1)
            locks[topic_code] = lock
        return lock


class TopicProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True, str_strip_whitespace=True)
    topic_code: str = Field(alias="ma", min_length=1, max_length=40)


def _format_article_item(article) -> dict:
    return {"ten": article.tieu_de, "bai_id": article.rel}


@router.get("/api/ho_so/chu_de")
async def get_topic_profiles(request: Request):
    """Return available curated topic profiles with their corpus articles."""
    flags = get_flags(request.app.state)
    if not getattr(flags, "ho_so_chu_de", False) or flags.muc_luc is None:
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    by_code = {topic.ma: topic for topic in hs.CHU_DE}
    return {
        "chu_de": [
            {
                **entry,
                "bai": [
                    _format_article_item(art)
                    for art in hs.bai_cua(by_code[entry["ma"]], flags.muc_luc)[:hs.TRAN_BAI]
                ],
            }
            for entry in hs.danh_sach(flags.muc_luc)
        ]
    }


async def _collect_section_evidence(section: dict, topic_name: str, state) -> tuple[str, list[dict], dict[int, tuple]]:
    articles = section["bai_goc"]
    per_article = hs.so_doan_moi_bai(len(articles))
    docs, safety_docs = [], {}
    for article in articles:
        article_docs = await asyncio.to_thread(state.retrieval_service.doan_cua_bai, article.rel)
        chosen = st.xep_trong_bai(article_docs, f"{topic_name} {section['ten']} {hs.CUM_XEP}")[:per_article]
        safety_doc = hs.doan_canh_bao(article_docs)
        if safety_doc is not None:
            safety_docs[safety_doc.id] = (article, safety_doc)
            if safety_doc.id not in {doc.id for doc in chosen}:
                chosen.append(safety_doc)
        docs += chosen
    context_text, corpus_sources = build_evidence_context(docs, 1)
    id_by_num = dict(
        zip(
            (src["id"] for src in corpus_sources),
            (doc.id for doc in docs if FullCorpusContextBuilder.format_source(doc, 0) is not None),
        )
    )
    safety_by_num = {num: safety_docs[doc_id] for num, doc_id in id_by_num.items() if doc_id in safety_docs}
    return context_text, corpus_sources, safety_by_num


async def _generate_section_items(
    section: dict,
    topic_name: str,
    context_text: str,
    corpus_sources: list[dict],
    safety_by_num: dict[int, tuple],
    generator,
    counters: dict,
) -> tuple[list[str], list[str], str]:
    articles = section["bai_goc"]
    missing = [art.tieu_de for art in articles]
    if not corpus_sources:
        return [], missing, "xong"
    try:
        log = CallLog()
        try:
            prompt = (
                f"Chủ đề hồ sơ: {topic_name}\nMục cần viết: {section['ten']}\n"
                f"Các bài của mục: {'; '.join(art.tieu_de for art in articles)}\n\nBằng chứng:\n{context_text}"
            )
            raw = await generator.viet_so_tay("ho_so_muc", prompt, log)
        finally:
            accumulate_usage(counters, log.calls, getattr(generator, "provider", "openai"))
        valid_ids = {src["id"] for src in corpus_sources}
        kept, dropped = st.loc_y(raw.get("y") or [], valid_ids, 50, tran_ky_tu=hs.TRAN_KY_TU_Y)
        for reason, value in dropped.items():
            if reason == "chu":
                for drop_reason, sentence in value:
                    logger.info("ho_so dropped item (%s): %s", drop_reason, sentence)
            else:
                counters["bo_" + reason] += value
        title_by_rel = {art.rel: art.tieu_de for art in articles}
        items, missing = hs.chon_y_phu_bai(
            kept,
            {src["id"]: title_by_rel.get(src["bai_id"], "") for src in corpus_sources},
            [art.tieu_de for art in articles],
            frozenset(safety_by_num),
        )
        return items, missing, "xong"
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("ho_so section model call failed")
        return [], missing, "loi"


def _append_safety_entries(
    blocks: list[dict],
    items: list[str],
    corpus_sources: list[dict],
    safety_by_num: dict[int, tuple],
    counters: dict,
) -> None:
    article_by_num = {src["id"]: src["bai_id"] for src in corpus_sources}
    covered = hs.bai_canh_bao_da_co(items, safety_by_num, article_by_num)
    for num, (article, safety_doc) in safety_by_num.items():
        section_name = st.muc_tro_an_toan(safety_doc)
        if section_name is not None and article.rel not in covered:
            text = (
                hs.CAU_TRO_AN_TOAN.format(ten=article.tieu_de, muc=section_name)
                if section_name
                else hs.CAU_TRO_AN_TOAN_CHUNG.format(ten=article.tieu_de)
            )
            blocks.append({"nhan": None, "kieu": "an_toan", "chu": f"{text} [{num}]", "gach": None})
            counters["tro_an_toan"] += 1


async def build_profile_section(section: dict, topic_name: str, state, flags, generator, counters: dict) -> dict:
    """Build a single topic-profile section; never raise except on cancellation."""
    started = time.perf_counter()
    articles, blocks, sources, status, items = section["bai_goc"], [], [], "xong", []
    try:
        context_text, corpus_sources, safety_by_num = await _collect_section_evidence(section, topic_name, state)
        items, missing, status = await _generate_section_items(
            section, topic_name, context_text, corpus_sources, safety_by_num, generator, counters,
        )
        sources = list(corpus_sources)
        safety_items = [line for line in items if hs.la_y_canh_bao(line, safety_by_num)]
        regular_items = [line for line in items if line not in safety_items]
        if regular_items:
            blocks.append({"nhan": None, "kieu": "gach", "chu": None, "gach": regular_items})
        blocks += [{"nhan": hs.NHAN_AN_TOAN, "kieu": "an_toan", "chu": line, "gach": None} for line in safety_items]
        _append_safety_entries(blocks, items, corpus_sources, safety_by_num, counters)
        expected_block, expected_sources = hs.dong_du_kien(articles, flags.the_noi_bang, len(sources) + 1)
        if expected_block:
            blocks.append(expected_block)
            sources += expected_sources
        if status == "xong":
            rel_by_title = {art.tieu_de: art.rel for art in articles}
            blocks += [
                {"nhan": title, "kieu": "thieu", "chu": None, "gach": None, "bai_id": rel_by_title.get(title)}
                for title in missing
            ]
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("ho_so section failed")
        status = "loi"
    cleaned = st.tach_ma(blocks)
    for out_block, raw_block in zip(cleaned, blocks):
        if raw_block.get("bai_id"):
            out_block["bai_id"] = raw_block["bai_id"]
    return {
        "id": section["id"],
        "trang_thai": status,
        "muc_do": hs.muc_do(len(items)),
        "doan": cleaned,
        "nguon": st.nguon_da_dung(blocks, sources),
        "giay": round(time.perf_counter() - started, 1),
    }


async def stream_profile_events(
    topic: "hs.ChuDe",
    articles: list,
    state,
    flags,
    generator,
    profile_cache: dict,
    profile_json_cache: dict | None = None,
):
    """Stream SSE events (`chu_de`, `dan_y`, `muc`*, `xong`) for a topic profile."""
    started = time.perf_counter()
    counters = {
        "goi_model": 0,
        "bo_khong_nguon": 0,
        "bo_qua_dai": 0,
        "bo_gio_gia": 0,
        "bo_qua_tran": 0,
        "tro_an_toan": 0,
    }
    sections: list[dict] = []
    muc_by_id: dict[str, dict] = {}
    tasks: list[asyncio.Task] = []
    failed = full_count = 0
    outline_fallback = False
    stream_status = "loi"
    try:
        topic_payload = {
            "ma": topic.ma,
            "ten": topic.ten,
            "so_bai": len(articles),
            "bai": [_format_article_item(a) for a in articles],
        }
        emitted = [sse_event("chu_de", topic_payload)]
        yield emitted[-1]
        try:
            log = CallLog()
            try:
                prompt = (
                    f"Chủ đề: {topic.ten}\n\nDanh sách bài đã chọn:\n"
                    + "\n".join(
                        f"{i} | {art.tieu_de} | {(art.tom_tat or '')[:110]}"
                        for i, art in enumerate(articles, 1)
                    )
                )
                raw = await generator.viet_so_tay("ho_so_dan_y", prompt, log)
            finally:
                accumulate_usage(counters, log.calls, getattr(generator, "provider", "openai"))
            groups, outline_fallback = hs.kiem_dan_y_co_co(raw.get("muc") or [], len(articles))
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("ho_so outline failed")
            groups, outline_fallback = hs.chia_muc_du_phong(len(articles)), True
        sections = [
            {
                "id": f"m{k}",
                "ten": (
                    grp["tieu_de"]
                    or ", ".join(articles[n - 1].tieu_de for n in grp["bai"][:3])
                    + ("…" if len(grp["bai"]) > 3 else "")
                ),
                "bai_goc": [articles[n - 1] for n in grp["bai"]],
            }
            for k, grp in enumerate(groups, 1)
        ]
        outline_payload = {
            "tieu_de": topic.ten,
            "muc": [
                {"id": s["id"], "ten": s["ten"], "bai": [_format_article_item(a) for a in s["bai_goc"]]}
                for s in sections
            ],
        }
        emitted.append(sse_event("dan_y", outline_payload))
        yield emitted[-1]
        sem = asyncio.Semaphore(SECTION_CONCURRENCY)

        async def run_one(sec: dict) -> dict:
            async with sem:
                return await build_profile_section(sec, topic.ten, state, flags, generator, counters)

        tasks = [asyncio.create_task(run_one(sec)) for sec in sections]
        for fut in asyncio.as_completed(tasks):
            result = await fut
            muc_by_id[result["id"]] = result
            failed += result["trang_thai"] == "loi"
            full_count += result["trang_thai"] == "xong" and result["muc_do"] == "du"
            emitted.append(sse_event("muc", result))
            yield emitted[-1]
        seconds = round(time.perf_counter() - started, 1)
        summary = {
            "giay": seconds,
            "so_muc": len(sections),
            "so_muc_loi": failed,
            "so_muc_du": full_count,
            "ban_ngan": full_count * 2 < len(sections),
            "dan_y_do_code": outline_fallback,
            "so_loi_goi_model": counters["goi_model"],
            "y_bi_bo": {k[3:]: v for k, v in counters.items() if k.startswith("bo_")},
            "so_dong_tro_an_toan": counters["tro_an_toan"],
        }
        if profile_json_cache is not None and sections:
            profile_json_cache[topic.ma] = {
                "chu_de": topic_payload,
                "dan_y": outline_payload,
                "muc_by_id": muc_by_id,
                "dan_y_do_code": outline_fallback,
                "nguon": [
                    src
                    for sec in sections
                    for src in (muc_by_id.get(sec["id"]) or {}).get("nguon", ())
                ],
            }
        if not failed and not outline_fallback:
            profile_cache[topic.ma] = [*emitted, sse_event("xong", {**summary, "tu_dem": True})]
        state_db = getattr(state, "state_db", None)
        has_json_entry = profile_json_cache is not None and topic.ma in profile_json_cache
        if state_db is not None and (topic.ma in profile_cache or has_json_entry):
            state_db.save_topic_profile(
                topic.ma,
                GIT_SHA,
                profile_cache.get(topic.ma),
                profile_json_cache.get(topic.ma) if profile_json_cache is not None else None,
            )
        stream_status = "hoan_tat"
        yield sse_event("xong", {**summary, "tu_dem": False})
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
            "ho_so done %s",
            json.dumps(
                {
                    "status": stream_status,
                    "topic": topic.ma,
                    "sections": len(sections),
                    "failed": failed,
                    "outline_fallback": outline_fallback,
                    "seconds": seconds,
                    "llm_calls": counters["goi_model"],
                    "input_tokens": counters.get("input_tokens", 0),
                    "output_tokens": counters.get("output_tokens", 0),
                    "cached_tokens": counters.get("cached_tokens", 0),
                    "usd": round(counters.get("usd", 0.0), 6),
                    "model": getattr(generator, "model", None),
                    "git_sha": GIT_SHA,
                },
                ensure_ascii=False,
            ),
        )


async def _replay_events(events: list[bytes]):
    for event in events:
        yield event


def is_complete_profile_json(entry: object) -> bool:
    if not isinstance(entry, dict) or entry.get("dan_y_do_code"):
        return False
    muc_by_id = entry.get("muc_by_id")
    if not isinstance(muc_by_id, dict):
        return False
    outline_sections = (entry.get("dan_y") or {}).get("muc") or ()
    return bool(outline_sections) and all(
        isinstance(muc_by_id.get(sec.get("id")), dict)
        and muc_by_id[sec["id"]].get("trang_thai") != "loi"
        for sec in outline_sections
    )


_is_complete_profile_json = is_complete_profile_json


async def _replay_profile_json(cached: dict):
    yield sse_event("chu_de", cached["chu_de"])
    outline = cached["dan_y"]
    yield sse_event("dan_y", outline)
    muc_by_id = cached.get("muc_by_id") or {}
    outline_sections = list(outline.get("muc") or ())
    full_count = 0
    for sec in outline_sections:
        sec_data = muc_by_id.get(sec["id"]) or {}
        if sec_data.get("trang_thai", "xong") == "xong" and sec_data.get("muc_do") == "du":
            full_count += 1
        yield sse_event("muc", {**sec_data, "giay": 0.0})
    yield sse_event(
        "xong",
        {
            "giay": 0.0,
            "so_muc": len(outline_sections),
            "so_muc_loi": 0,
            "so_muc_du": full_count,
            "ban_ngan": full_count * 2 < len(outline_sections),
            "dan_y_do_code": False,
            "so_loi_goi_model": 0,
            "y_bi_bo": {},
            "so_dong_tro_an_toan": 0,
            "tu_dem": True,
        },
    )


@router.post("/api/ho_so")
async def generate_topic_profile(body: TopicProfileRequest, request: Request):
    """Stream or replay a generated topic profile dossier over SSE."""
    state = request.app.state
    flags = get_flags(state)
    if not getattr(flags, "ho_so_chu_de", False) or flags.muc_luc is None:
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    topic = next((item for item in hs.CHU_DE if item.ma == body.topic_code), None)
    articles = hs.bai_cua(topic, flags.muc_luc)[:hs.TRAN_BAI] if topic else []
    if len(articles) < hs.NGUONG_BAI:
        return error_response(404, "khong_co_chu_de", "Chủ đề này không có trong danh sách.")
    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    profile_cache = getattr(state, "ho_so_dem", None)
    if profile_cache is None:
        profile_cache = state.ho_so_dem = {}
    profile_json_cache = getattr(state, "ho_so_dem_json", None)
    if profile_json_cache is None:
        profile_json_cache = state.ho_so_dem_json = {}
    if topic.ma in profile_cache:
        return ClosingStreamingResponse(
            _replay_events(profile_cache[topic.ma]),
            media_type="text/event-stream",
            headers=headers,
        )
    if is_complete_profile_json(profile_json_cache.get(topic.ma)):
        return ClosingStreamingResponse(
            _replay_profile_json(profile_json_cache[topic.ma]),
            media_type="text/event-stream",
            headers=headers,
        )
    not_ready = retrieval_not_ready_response(state, None)
    if not_ready is not None:
        return not_ready
    generator = get_ready_generator(state)
    if generator is None:
        return error_response(503, "generator_not_ready", "Không thể tạo hồ sơ vào lúc này.")
    topic_lock = _get_topic_lock(state, topic.ma)

    async def _stream_profile_locked():
        async with topic_lock.get():
            if topic.ma in profile_cache:
                async for event in _replay_events(profile_cache[topic.ma]):
                    yield event
                return
            async for event in stream_profile_events(
                topic,
                articles,
                state,
                flags,
                generator,
                profile_cache,
                profile_json_cache=profile_json_cache,
            ):
                yield event

    return ClosingStreamingResponse(
        _stream_profile_locked(),
        media_type="text/event-stream",
        headers=headers,
    )


@router.get("/api/ho_so/docx")
async def export_profile_docx(request: Request, ma: str = Query(min_length=1, max_length=40)):
    """Export cached topic profile as a Word (`.docx`) document (0 USD)."""
    state = request.app.state
    flags = get_flags(state)
    if not getattr(flags, "ho_so_chu_de", False) or flags.muc_luc is None:
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    if not re.fullmatch(r"[a-z_]+", ma):
        return error_response(404, "khong_co_chu_de", "Chủ đề này không có trong danh sách.")
    topic = next((item for item in hs.CHU_DE if item.ma == ma), None)
    if topic is None:
        return error_response(404, "khong_co_chu_de", "Chủ đề này không có trong danh sách.")
    json_cache = getattr(state, "ho_so_dem_json", None) or {}
    cached = json_cache.get(topic.ma)
    if cached is None:
        return error_response(404, "chua_co_ho_so", MISSING_PROFILE_CACHE_MESSAGE)
    try:
        docx_bytes = await run_bounded_task(
            DOCX_SEMAPHORE,
            EXPORT_SEMAPHORE_TIMEOUT_S,
            build_profile_docx,
            cached,
            DEFAULT_ASSETS_DIR,
        )
    except asyncio.TimeoutError:
        return error_response(503, "service_busy", "Hệ thống đang bận xuất tệp. Vui lòng thử lại sau.")
    return Response(
        docx_bytes,
        media_type=DOCX_MEDIA_TYPE,
        headers={
            "Content-Disposition": f'attachment; filename="ho-so-{topic.ma}.docx"',
            "Cache-Control": "no-store",
        },
    )
