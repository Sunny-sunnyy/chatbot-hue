"""Chat API routes (`POST /api/conversation/new`, `POST /api/chat`) and stream router."""
import logging
import time

from core.schema import GenerationError, GeneratorNotReadyError, RetrievalDependencyError
from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from llm.assistant import (
    AnswerTrace,
    answer_turn,
    chu_cua_model,
    elapsed_ms,
    loi_bao_luoi_cuoi,
    luoi_cuoi_bao,
    luu_tru_cho_giao_dien,
)
from llm.citations import normalize_citations
from llm.evidence_recorder import get_current_recorder
from llm.full_corpus_prompt import REFUSAL_ANSWERS

from api.live_trace import extract_client_ip, record_chat_live_trace
from api.route_deps import (
    CONVERSATION_COOKIE,
    GENERATION_FAILURE_MESSAGE,
    INTERNAL_ERROR_MESSAGE,
    PLANNING_FORM_QUERY,
    REMEMBERED_OUTCOMES,
    RETRIEVAL_UNAVAILABLE_MESSAGE,
    ChatRequest,
    ChatResponse,
    EditChoiceInput,
    SourceResponse,
    apply_safety_to_notice,
    build_model_query,
    citation_error_message,
    error_response,
    error_response_for,
    explore_article_ids,
    form_disabled_response,
    get_flags,
    get_ready_generator,
    load_conversation_state,
    lock_context_for,
    lookup_answer_cache,
    needs_conversation_lock,
    new_turn_id,
    remember_turn,
    retrieval_not_ready_response,
    save_answer_cache,
    save_freeform_draft_if_needed,
    save_turn_itinerary,
    set_conversation_cookie,
    source_responses,
    sse_event,
    start_conversation,
    turn_safety_notice,
    ui_itinerary_with_rev,
    validate_v2_form_fields,
    web_payload,
    web_search_fn,
)
from api.routes.chat_metrics import (
    GIT_SHA,
    METRIC_FIELDS,
    STREAM_METRIC_FIELDS,
    classify_citation_error,
    copy_trace_metrics,
    log_chat_metrics,
    new_metrics_dict,
    read_git_sha,
    set_outcome_metrics,
    weather_metrics_payload,
    write_chat_debug_trace,
)
from api.routes.chat_stream import (
    StreamEvents,
    cached_turn_stream,
    notice_event,
    refresh_turn_history,
    stream_answer_events,
    stream_chat_turn,
)
from api.routes.chat_stream import (
    router as stream_router,
)

logger = logging.getLogger("chat")
router = APIRouter()
router.include_router(stream_router)

__all__ = [
    "CONVERSATION_COOKIE",
    "ChatRequest",
    "ChatResponse",
    "EditChoiceInput",
    "GENERATION_FAILURE_MESSAGE",
    "GIT_SHA",
    "GenerationError",
    "GeneratorNotReadyError",
    "INTERNAL_ERROR_MESSAGE",
    "METRIC_FIELDS",
    "PLANNING_FORM_QUERY",
    "REMEMBERED_OUTCOMES",
    "RETRIEVAL_UNAVAILABLE_MESSAGE",
    "RetrievalDependencyError",
    "STREAM_METRIC_FIELDS",
    "SourceResponse",
    "StreamEvents",
    "apply_safety_to_notice",
    "build_model_query",
    "cached_turn_stream",
    "chat_turn",
    "classify_citation_error",
    "copy_trace_metrics",
    "error_response_for",
    "load_conversation_state",
    "lookup_answer_cache",
    "needs_conversation_lock",
    "new_conversation",
    "notice_event",
    "read_git_sha",
    "remember_turn",
    "router",
    "save_answer_cache",
    "save_turn_itinerary",
    "set_conversation_cookie",
    "source_responses",
    "sse_event",
    "start_conversation",
    "stream_answer_events",
    "stream_chat_turn",
    "turn_safety_notice",
    "ui_itinerary_with_rev",
    "weather_metrics_payload",
    "web_payload",
]


@router.post("/api/conversation/new")
async def new_conversation(request: Request):
    """Reset the active in-memory conversation and issue a fresh conversation cookie."""
    store = getattr(request.app.state, "conversations", None)
    response = JSONResponse({"nho_hoi_thoai": store is not None})
    if store is not None:
        set_conversation_cookie(response, store.reset(request.cookies.get(CONVERSATION_COOKIE)))
    return response


@router.post("/api/chat", response_model=ChatResponse)
async def chat_turn(body: ChatRequest, request: Request, response: Response):
    """Run a single synchronous chat turn and emit one `chat_metrics` log entry."""
    validate_v2_form_fields(body, request.app.state)
    started = time.perf_counter()
    metrics = new_metrics_dict(METRIC_FIELDS)
    trace_box: dict = {}
    conv_id: str | None = request.cookies.get(CONVERSATION_COOKIE)
    answer_text: str | None = None
    try:
        result, conversation_id = await _execute_chat_turn(body, request, metrics, trace_box)
        if conversation_id is not None:
            conv_id = conversation_id
        if hasattr(result, "answer") and isinstance(result.answer, str):
            answer_text = result.answer
        set_outcome_metrics(result, metrics)
        set_conversation_cookie(result if isinstance(result, JSONResponse) else response, conversation_id)
        return result
    except Exception:
        metrics["outcome"], metrics["status_code"] = "internal_error", 500
        raise
    finally:
        metrics["total_ms"] = elapsed_ms(started)
        generator = getattr(request.app.state, "generator", None)
        log_chat_metrics(
            metrics,
            state_db=getattr(request.app.state, "state_db", None),
            gen_ai_system=getattr(generator, "provider", None),
            request_model=getattr(generator, "model", None),
        )
        fallback_model = getattr(
            getattr(getattr(generator, "responses_model", None), "_fallback_model", None),
            "model",
            None,
        )
        record_chat_live_trace(
            request.app.state,
            metrics,
            trace=trace_box.get("trace"),
            session_id=conv_id,
            client_ip=extract_client_ip(request),
            raw_query=body.query,
            assistant_answer=answer_text,
            provider=getattr(generator, "provider", None),
            request_model=getattr(generator, "model", None),
            fallback_model=fallback_model,
        )
        write_chat_debug_trace(
            request.app.state,
            "chat",
            metrics,
            trace_box.get("trace"),
            body.query,
            trace_box.get("query"),
        )


def _fixed_outcome_response(
    request: Request,
    conversation_id: str | None,
    query: str,
    trace: AnswerTrace,
    metrics: dict,
    flags,
):
    metrics["outcome"] = trace.fixed_outcome
    metrics["refusal"] = chu_cua_model(trace).strip() in REFUSAL_ANSWERS
    remember_turn(request, conversation_id, query, trace, trace.fixed_outcome)
    save_freeform_draft_if_needed(request, conversation_id, trace, trace.fixed_outcome, flags)
    store = getattr(request.app.state, "conversations", None)
    if (
        flags.sua_lich_v2
        and conversation_id is not None
        and flags.sua_lich_them_khong_the
        and trace.goi_y_moi
        and store is not None
    ):
        store.save_suggested_edits(conversation_id, trace.goi_y_moi)
    if trace.lap_lich_nhap is not None:
        return ChatResponse(answer="", sources=[], freeform_draft=trace.lap_lich_nhap)
    if trace.clarify is not None:
        return ChatResponse(answer="", sources=[], clarify=trace.clarify)
    return ChatResponse(
        answer=trace.answer,
        sources=[],
        turn_id=new_turn_id(request, trace, trace.fixed_outcome),
        web=web_payload(trace),
        notice=trace.notice,
        lodging=luu_tru_cho_giao_dien(trace),
        sua_the=getattr(trace, "sua_the", None),
    )


async def _execute_chat_turn(body: ChatRequest, request: Request, metrics: dict, trace_box: dict):
    query = body.query.strip()
    if not query:
        return error_response(422, "invalid_request", "Yêu cầu không hợp lệ."), None
    state = request.app.state
    if body.from_form and not get_flags(state).lich_trinh_bieu_mau:
        return form_disabled_response(), None
    recorder = get_current_recorder()
    not_ready = retrieval_not_ready_response(state, recorder)
    if not_ready is not None:
        return not_ready, None

    trace = AnswerTrace()
    conversation_id = start_conversation(request, trace, metrics, query)
    raw_query = query
    query = build_model_query(body, query, trace, metrics, state)
    flags = get_flags(state)
    store = getattr(state, "conversations", None)
    need_lock = needs_conversation_lock(store, conversation_id, body, flags, query)

    async with lock_context_for(store, conversation_id, need_lock):
        if need_lock and store is not None:
            refresh_turn_history(store, conversation_id, trace, metrics, raw_query)
        load_conversation_state(request, conversation_id, body, trace, flags, load_edit=True)
        trace_box.update(trace=trace, query=query)

        def fix_error(msg: str) -> str:
            return loi_bao_luoi_cuoi(body.query, msg, flags, trace.history, trace.thoi_tiet_ctx)

        cache_store, cache_hit = lookup_answer_cache(state, body, query, trace, metrics)
        try:
            if cache_hit is None:
                await answer_turn(
                    query,
                    state.retrieval_service,
                    state.context_builder,
                    get_ready_generator(state),
                    trace,
                    flags,
                    recorder,
                    web_search_fn(state),
                )
        except (RetrievalDependencyError, GeneratorNotReadyError, GenerationError) as exc:
            logger.error("Chat turn failed: %s", type(exc).__name__)
            trace.vet["loi"] = repr(exc)[:500]
            return error_response_for(exc, recorder, metrics, fix_error), conversation_id
        finally:
            copy_trace_metrics(trace, metrics)
        luoi_cuoi_bao(body.query, trace, flags)
        apply_safety_to_notice(trace)

        if trace.fixed_outcome is not None:
            return _fixed_outcome_response(request, conversation_id, query, trace, metrics, flags), conversation_id

        if trace.citation_error is not None:
            logger.error("Citation integrity failed")
            if recorder:
                recorder.record_error("citation_integrity_failed")
            err = error_response(500, "citation_integrity_error", fix_error(citation_error_message(trace)))
            return err, conversation_id

        if recorder:
            recorder.mark_success()
        remember_turn(request, conversation_id, query, trace, "success")
        save_freeform_draft_if_needed(request, conversation_id, trace, "success", flags)
        metrics["refusal"] = normalize_citations(chu_cua_model(trace)).strip() in REFUSAL_ANSWERS
        if cache_hit is None:
            save_answer_cache(cache_store, query, trace, metrics, flags.web_chi_khi_tu_choi)
        if flags.sua_lich_v2 and conversation_id is not None and trace.lich_v2 is not None:
            save_turn_itinerary(store, conversation_id, trace, flags)
        if flags.sua_lich_v2 and conversation_id is not None and flags.sua_lich_them_khong_the and trace.goi_y_moi:
            store.save_suggested_edits(conversation_id, trace.goi_y_moi)
        return ChatResponse(
            answer=normalize_citations(trace.answer),
            sources=source_responses(trace.cited, explore_article_ids(state)),
            notice=trace.notice,
            turn_id=new_turn_id(request, trace, "success"),
            itinerary=ui_itinerary_with_rev(trace, flags, trace.search_query or query),
            lodging=luu_tru_cho_giao_dien(trace),
            web=web_payload(trace),
            sua_the=getattr(trace, "sua_the", None),
        ), conversation_id
