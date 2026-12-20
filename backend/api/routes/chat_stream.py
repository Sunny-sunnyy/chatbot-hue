"""SSE streaming route (`POST /api/chat/stream`) and event serialization helpers."""
import asyncio
import contextlib
import logging

import anyio
from agents.exceptions import AgentsException
from core.schema import GenerationError, GeneratorNotReadyError, RetrievalDependencyError
from fastapi import APIRouter, Request
from llm import weather_forecast as tt
from llm.assistant import (
    AnswerTrace,
    answer_turn_stream_parallel,
    chu_cua_model,
    elapsed_ms,
    loi_bao_luoi_cuoi,
    luoi_cuoi_bao,
    luu_tru_cho_giao_dien,
)
from llm.citations import normalize_citations
from llm.evidence_recorder import get_current_recorder
from llm.full_corpus_prompt import REFUSAL_ANSWERS
from llm.suggested_places_memory import lich_su_cho_luot
from openai import OpenAIError

from api.live_trace import extract_client_ip, record_chat_live_trace
from api.route_deps import (
    CONVERSATION_COOKIE,
    GENERATION_FAILURE_MESSAGE,
    INTERNAL_ERROR_MESSAGE,
    RETRIEVAL_UNAVAILABLE_MESSAGE,
    ChatRequest,
    ClosingStreamingResponse,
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
    ui_itinerary_with_rev,
    validate_v2_form_fields,
    web_payload,
    web_search_fn,
)
from api.routes.chat_metrics import (
    STREAM_METRIC_FIELDS,
    copy_trace_metrics,
    log_chat_metrics,
    new_metrics_dict,
    set_outcome_metrics,
    write_chat_debug_trace,
)
from api.ui_cards import build_ui_cards, is_ui_cards_enabled

logger = logging.getLogger("chat")
router = APIRouter()


def refresh_turn_history(
    store,
    conversation_id: str | None,
    trace: AnswerTrace,
    metrics: dict,
    raw_query: str,
) -> None:
    """Refresh history, retracted-retry history, and history metrics after acquiring `conv_lock`."""
    trace.history = lich_su_cho_luot(store.history(conversation_id), raw_query)
    no_ans_history = (
        store.history_without_last_answer(conversation_id)
        if getattr(store, "chi_dap_lien_truoc", False)
        else None
    )
    trace.lich_su_khong_dap = None if no_ans_history is None else lich_su_cho_luot(no_ans_history, raw_query)
    metrics["n_history_turns"], metrics["history_tokens"] = len(trace.history), store.tokens_of(trace.history)


async def cached_turn_stream():
    """Empty async generator for answer-cache hits (StreamEvents.finish emits full text)."""
    if False:
        yield None


def notice_event(trace: AnswerTrace) -> bytes:
    """Serialize `notice` SSE event, separating storm/flood/source safety text into `an_toan`."""
    if trace.luu_y_nguon and trace.luu_y_nguon in trace.notice:
        safety_parts = [part for part in (tt.CAU_BAO_LU, trace.luu_y_nguon) if part in trace.notice]
        remaining = trace.notice
        for part in safety_parts:
            remaining = remaining.replace(part, "", 1)
        return sse_event("notice", {"text": " ".join(remaining.split()), "an_toan": " ".join(safety_parts)})
    if tt.CAU_BAO_LU not in trace.notice:
        return sse_event("notice", {"text": trace.notice})
    remaining = trace.notice.replace(tt.CAU_BAO_LU, "", 1).strip()
    return sse_event("notice", {"text": remaining, "an_toan": tt.CAU_BAO_LU})


class StreamEvents:
    """Build SSE event frames for a streamed turn while updating `metrics` timestamps."""

    def __init__(
        self,
        metrics: dict,
        started: float,
        new_turn_id=None,
        lich=None,
        bai_ids=(),
        sua_loi=None,
        flags=None,
        query: str = "",
    ) -> None:
        self.metrics = metrics
        self.fix_error = sua_loi or (lambda message: message)
        self.article_ids = bai_ids
        self.started = started
        self.new_turn_id = new_turn_id
        self.itinerary_fn = lich
        self.flags = flags
        self.query = query
        self.seq = 0
        self.shown: list[str] = []

    def status(self, data: dict) -> bytes:
        if self.metrics["first_event_ms"] is None:
            self.metrics["first_event_ms"] = elapsed_ms(self.started)
        if "bai" in data:
            articles = [
                {"title": art["title"], "bai_id": art["source"] if art["source"] in self.article_ids else None}
                for art in data["bai"]
            ]
            data = {**data, "bai": articles}
        return sse_event("status", data)

    def delta(self, text: str) -> bytes:
        if self.metrics["first_text_ms"] is None:
            self.metrics["first_text_ms"] = elapsed_ms(self.started)
        self.shown.append(text)
        self.seq += 1
        return sse_event("delta", {"seq": self.seq, "text": text})

    def replace_text(self, text: str) -> bytes:
        """Replace already-streamed text when post-checks modify the final answer."""
        self.shown = [text]
        self.metrics["thay_chu"] = True
        return sse_event("thay_chu", {"text": text})

    def itinerary_v2(self, kind: str, data: dict) -> bytes:
        if kind in ("lich_khung", "lich_xong"):
            self.metrics[f"{kind}_ms"] = elapsed_ms(self.started)
        return sse_event(kind, data)

    def done(self, answered: bool = False) -> bytes:
        data: dict = {"outcome": self.metrics["outcome"]}
        if self.metrics.get("refusal") and self.metrics["outcome"] not in ("out_of_scope", "lam_thay", "emergency"):
            data["tu_choi_kho"] = True
        if answered and self.new_turn_id is not None:
            data["turn_id"] = self.metrics["turn_id"] = self.new_turn_id()
        return sse_event("done", data)

    def fixed(self, trace: AnswerTrace, before_emit=None) -> list[bytes]:
        self.metrics["outcome"] = trace.fixed_outcome
        self.metrics["refusal"] = chu_cua_model(trace).strip() in REFUSAL_ANSWERS
        self.metrics["delta_matches_final"] = "".join(self.shown).strip() == trace.answer.strip()
        if before_emit is not None:
            before_emit()
        if trace.lap_lich_nhap is not None:
            return [sse_event("lap_lich_nhap", trace.lap_lich_nhap), self.done()]
        if trace.clarify is not None:
            return [sse_event("clarify", trace.clarify), self.done()]
        notice = [] if trace.notice is None else [notice_event(trace)]
        lodging = luu_tru_cho_giao_dien(trace)
        lt_ev = [] if lodging is None else [sse_event("luu_tru", lodging)]
        return [sse_event("sources", []), *self._web(trace), *lt_ev, *notice, self.done(answered=True)]

    @staticmethod
    def _web(trace: AnswerTrace) -> list[bytes]:
        payload = web_payload(trace)
        return [] if payload is None else [sse_event("web", payload)]

    def _ui_cards(self, trace: AnswerTrace, sources: list[dict] | None = None) -> list[bytes]:
        if not is_ui_cards_enabled() or self.metrics.get("refusal"):
            return []
        try:
            cards = build_ui_cards(
                trace,
                flags=self.flags,
                enabled=True,
                sources=sources,
                article_ids=self.article_ids,
                query=self.query,
            )
            return [sse_event("ui_card", card) for card in cards]
        except Exception as exc:
            logger.warning("ui_card build skipped: %s", type(exc).__name__)
            return []

    def _catchup_events(self, final: str, has_citation_error: bool) -> list[bytes]:
        shown_raw = "".join(self.shown)
        if has_citation_error or not final.strip():
            return []
        if not shown_raw.strip():
            return [self.delta(final)]
        if final.startswith(shown_raw):
            return [self.delta(final[len(shown_raw):])] if len(final) > len(shown_raw) else []
        return [self.replace_text(final)]

    def finish(self, trace: AnswerTrace, before_emit=None) -> list[bytes]:
        final = normalize_citations(trace.answer)
        self.metrics["refusal"] = normalize_citations(chu_cua_model(trace)).strip() in REFUSAL_ANSWERS
        catchup = self._catchup_events(final, trace.citation_error is not None)
        self.metrics["delta_matches_final"] = "".join(self.shown).strip() == final.strip()
        self.metrics["outcome"] = "retracted" if trace.citation_error is not None else "success"
        if before_emit is not None:
            before_emit()
        if trace.citation_error is not None:
            logger.error("Citation integrity failed")
            err = {
                "code": "citation_integrity_error",
                "message": self.fix_error(citation_error_message(trace)),
                "after_text": bool(self.shown),
            }
            events = [sse_event("error", err)]
        else:
            sources = [src.model_dump(by_alias=True) for src in source_responses(trace.cited, self.article_ids)]
            events = catchup + [sse_event("sources", sources)]
            if trace.notice is not None:
                events.append(notice_event(trace))
            itinerary = None if self.itinerary_fn is None else self.itinerary_fn()
            if itinerary is not None:
                events.append(sse_event("lich_trinh", itinerary))
            lodging = luu_tru_cho_giao_dien(trace)
            if lodging is not None:
                events.append(sse_event("luu_tru", lodging))
            events += self._web(trace)
            events += self._ui_cards(trace, sources=sources)
        return events + [self.done(answered=trace.citation_error is None)]

    def failure(self, exc: Exception) -> list[bytes]:
        logger.error("Answer stream failed: %s", type(exc).__name__)
        if isinstance(exc, RetrievalDependencyError):
            code, message = "retrieval_unavailable", RETRIEVAL_UNAVAILABLE_MESSAGE
        elif isinstance(exc, (TimeoutError, AgentsException, OpenAIError, GenerationError, GeneratorNotReadyError)):
            code, message = "generation_unavailable", GENERATION_FAILURE_MESSAGE
        else:
            code, message = "internal_error", INTERNAL_ERROR_MESSAGE
        if self.shown:
            self.metrics["outcome"] = "stream_error_after_text"
        else:
            self.metrics["outcome"] = {"generation_unavailable": "generation_failed"}.get(code, code)
        err = {"code": code, "message": self.fix_error(message), "after_text": bool(self.shown)}
        return [sse_event("error", err), self.done()]


def _encode_stream_chunk(stream: StreamEvents, kind: str, data) -> bytes:
    if kind == "status":
        return stream.status(data)
    if kind == "delta":
        return stream.delta(data)
    if kind == "thay_chu":
        return stream.replace_text(data)
    return stream.itinerary_v2(kind, data)


def _run_optional_callback(callback, label: str) -> None:
    if callback is None:
        return
    try:
        callback()
    except Exception:
        logger.warning("%s callback failed in stream", label)


async def stream_answer_events(
    turn,
    trace: AnswerTrace,
    metrics: dict,
    started: float,
    remember=None,
    new_turn_id=None,
    lich=None,
    bai_ids=(),
    ghi_vet=None,
    luoi_cuoi=None,
    sua_loi=None,
    commit_truoc_done=None,
    conv_lock=None,
    prep_turn=None,
    state_db=None,
    gen_ai_system: str | None = None,
    request_model: str | None = None,
    flags=None,
    query: str = "",
    ghi_live_trace=None,
):
    """Yield SSE bytes from core stream while shielding cleanup and logging `chat_metrics`."""
    metrics["status_code"] = 200
    stream = StreamEvents(metrics, started, new_turn_id, lich, bai_ids, sua_loi, flags=flags, query=query)
    committed = False

    def _commit_once() -> None:
        nonlocal committed
        if committed:
            return
        fn = commit_truoc_done if commit_truoc_done is not None else remember
        if fn is not None:
            committed = True
            fn()

    lock_cm = conv_lock if conv_lock is not None else contextlib.nullcontext()
    failed = False
    try:
        async with lock_cm:
            if prep_turn is not None:
                turn = prep_turn()
            async for kind, data in turn:
                yield _encode_stream_chunk(stream, kind, data)
            if luoi_cuoi is not None:
                luoi_cuoi()
            apply_safety_to_notice(trace)
            tail = (
                stream.fixed(trace, before_emit=_commit_once)
                if trace.fixed_outcome is not None
                else stream.finish(trace, before_emit=_commit_once)
            )
            _commit_once()
            for event in tail:
                yield event
    except (asyncio.CancelledError, GeneratorExit):
        metrics["outcome"] = "client_disconnected"
        raise
    except Exception as exc:
        failed = True
        trace.vet["loi"] = repr(exc)[:500]
        for event in stream.failure(exc):
            yield event
    finally:
        metrics["total_ms"] = elapsed_ms(started)
        try:
            if turn is not None:
                with anyio.CancelScope(shield=True):
                    await turn.aclose()
        finally:
            copy_trace_metrics(trace, metrics)
            metrics.update(
                n_tra_loi_bo=trace.n_tra_loi_bo,
                usd_bo=trace.usd_bo,
                bo_huy_giua=trace.bo_huy_giua,
            )
            log_chat_metrics(metrics, state_db=state_db, gen_ai_system=gen_ai_system, request_model=request_model)
            _run_optional_callback(ghi_live_trace, "live_trace")
            try:
                if not failed and metrics.get("outcome") != "client_disconnected":
                    _commit_once()
            finally:
                if ghi_vet is not None:
                    ghi_vet()


def _prestream_error_response(body: ChatRequest, request: Request, metrics: dict):
    query = body.query.strip()
    if not query:
        return error_response(422, "invalid_request", "Yêu cầu không hợp lệ."), None, None
    state = request.app.state
    if body.from_form and not get_flags(state).lich_trinh_bieu_mau:
        return form_disabled_response(), None, None
    recorder = get_current_recorder()
    not_ready = retrieval_not_ready_response(state, recorder)
    if not_ready is not None:
        return not_ready, None, None
    generator = get_ready_generator(state)
    if generator is None:
        return error_response_for(GeneratorNotReadyError("generator is not ready"), recorder, metrics), None, None
    return None, generator, recorder


@router.post("/api/chat/stream")
async def stream_chat_turn(body: ChatRequest, request: Request):
    """Stream grounded chat answers and itinerary updates over SSE."""
    import time

    validate_v2_form_fields(body, request.app.state)
    started = time.perf_counter()
    metrics = new_metrics_dict(STREAM_METRIC_FIELDS)
    stream_opened = False
    try:
        err_resp, generator, recorder = _prestream_error_response(body, request, metrics)
        if err_resp is not None:
            set_outcome_metrics(err_resp, metrics)
            return err_resp

        state = request.app.state
        trace = AnswerTrace()
        raw_query = body.query.strip()
        conversation_id = start_conversation(request, trace, metrics, raw_query)
        query = build_model_query(body, raw_query, trace, metrics, state)
        flags = get_flags(state)
        store = getattr(state, "conversations", None)
        need_lock = needs_conversation_lock(store, conversation_id, body, flags, query)
        conv_lock = store.get_lock(conversation_id) if need_lock else None
        cache_store = cache_hit = None

        def prep_turn():
            nonlocal cache_store, cache_hit
            if need_lock and store is not None:
                refresh_turn_history(store, conversation_id, trace, metrics, raw_query)
            load_conversation_state(request, conversation_id, body, trace, flags)
            cache_store, cache_hit = lookup_answer_cache(state, body, query, trace, metrics)
            if cache_hit is not None:
                return cached_turn_stream()
            return answer_turn_stream_parallel(
                query, state.retrieval_service, state.context_builder, generator, trace,
                flags, recorder, web_search_fn(state),
            )

        turn = None if conv_lock is not None else prep_turn()
        search_query = trace.search_query or query

        def remember() -> None:
            remember_turn(request, conversation_id, query, trace, metrics["outcome"])
            if cache_hit is None and metrics["outcome"] == "success":
                save_answer_cache(cache_store, query, trace, metrics, flags.web_chi_khi_tu_choi)
            save_freeform_draft_if_needed(request, conversation_id, trace, metrics["outcome"], flags)
            conv_store = getattr(request.app.state, "conversations", None)
            if flags.sua_lich_v2 and conversation_id is not None and conv_store is not None:
                if metrics["outcome"] == "success":
                    save_turn_itinerary(conv_store, conversation_id, trace, flags)
                if flags.sua_lich_them_khong_the and trace.goi_y_moi and metrics["outcome"] in ("success", "sua_the"):
                    conv_store.save_suggested_edits(conversation_id, trace.goi_y_moi)

        fallback_model = getattr(
            getattr(getattr(generator, "responses_model", None), "_fallback_model", None),
            "model",
            None,
        )
        client_ip = extract_client_ip(request)
        sse_gen = stream_answer_events(
            turn, trace, metrics, started, remember,
            lambda: new_turn_id(request, trace, metrics["outcome"]),
            lambda: ui_itinerary_with_rev(trace, flags, search_query),
            explore_article_ids(state),
            ghi_vet=lambda: write_chat_debug_trace(state, "chat_stream", metrics, trace, body.query, query),
            luoi_cuoi=lambda: luoi_cuoi_bao(body.query, trace, flags),
            sua_loi=lambda message: loi_bao_luoi_cuoi(body.query, message, flags, trace.history, trace.thoi_tiet_ctx),
            commit_truoc_done=remember, conv_lock=conv_lock,
            prep_turn=prep_turn if conv_lock is not None else None,
            state_db=getattr(state, "state_db", None),
            gen_ai_system=getattr(generator, "provider", None),
            request_model=getattr(generator, "model", None),
            flags=flags,
            query=raw_query,
            ghi_live_trace=lambda: record_chat_live_trace(
                state,
                metrics,
                trace=trace,
                session_id=conversation_id,
                client_ip=client_ip,
                raw_query=body.query,
                assistant_answer=getattr(trace, "answer", None),
                provider=getattr(generator, "provider", None),
                request_model=getattr(generator, "model", None),
                fallback_model=fallback_model,
            ),
        )
        response = ClosingStreamingResponse(
            sse_gen,
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
        set_conversation_cookie(response, conversation_id)
        stream_opened = True
        return response
    except Exception:
        metrics["outcome"], metrics["status_code"] = "internal_error", 500
        raise
    finally:
        if not stream_opened:
            metrics["total_ms"] = elapsed_ms(started)
            log_chat_metrics(metrics, state_db=getattr(request.app.state, "state_db", None))
            record_chat_live_trace(
                request.app.state,
                metrics,
                session_id=request.cookies.get(CONVERSATION_COOKIE),
                client_ip=extract_client_ip(request),
                raw_query=body.query,
            )
