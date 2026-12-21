"""Shared public helpers, Pydantic models, and turn utilities for API route handlers."""
import contextlib
import json
import logging
import os

import anyio
from core.prompt_messages import sanitize_user_query
from core.schema import GeneratorNotReadyError, RetrievalDependencyError
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.sse import format_sse_event
from llm import itinerary_v2 as lt2
from llm import lunar_calendar as nl
from llm import weather_forecast as tt
from llm.assistant import (
    AnswerTrace,
    AssistantFlags,
    co_y_thieu,
    lich_cho_giao_dien,
)
from llm.clarify_form import TruongInput, co_gia_tri_moi, doi_sang_moi, ghep_cau, ghep_cau_v2, loi_v2
from llm.freeform_planning import co_the_lap_lich, goi_y_tinh_chinh
from llm.openai_retry_model import CircuitBreakerOpenError
from llm.planning_service import dong_du_bao, gan_o_an, luu_sau_luot
from llm.pricing import cost_usd
from llm.suggested_places_memory import ghi_chu_goi_y, lich_su_cho_luot
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from retrieval.full_corpus_context import FullCorpusContextBuilder

from api.answer_cache import CachedAnswer, is_cacheable_turn
from api.conversations import TTL_SECONDS, format_schedule_edit_note, should_retain_answer

CONVERSATION_COOKIE = "conversation_id"
COOKIE_SECURE_ENV = "HUE_COOKIE_SECURE"
SECTION_CONCURRENCY = 4
STALE_ITINERARY_MESSAGE = (
    "Lịch này đã cũ do bạn vừa tạo hoặc sửa lịch mới. Hãy dùng nút xuất ở lịch đang hiện ở cuối."
)
CAU_LICH_DA_CU = STALE_ITINERARY_MESSAGE
GENERATION_FAILURE_MESSAGE = "Không thể tạo câu trả lời vào lúc này."
INTERNAL_ERROR_MESSAGE = "Đã xảy ra lỗi trong hệ thống. Vui lòng thử lại sau."
RETRIEVAL_UNAVAILABLE_MESSAGE = "Hệ thống tra cứu tạm thời không khả dụng."
PLANNING_FORM_QUERY = "Lên kế hoạch tham quan Huế"
REMEMBERED_OUTCOMES = {
    "success", "out_of_scope", "refusal_no_sources", "max_turns", "hoi_lai", "sua_the", "lam_thay", "lap_lich_nhap",
}


class EditChoiceInput(BaseModel):
    """V2 schedule-edit choice button payload: old/new place IDs (validated server-side)."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True, str_strip_whitespace=True)
    old_id: str = Field(alias="cu", min_length=1, max_length=80)
    new_id: str = Field(alias="moi", min_length=1, max_length=80)
    van_thay: bool = False


class ChatRequest(BaseModel):
    """Request body for `/api/chat` and `/api/chat/stream` preserving FE wire aliases."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True, str_strip_whitespace=True)
    query: str = Field(min_length=1, max_length=500)
    form_fields: TruongInput | None = Field(default=None, alias="truong")
    from_form: bool = Field(default=False, alias="bieu_mau")
    edit_choice: EditChoiceInput | None = Field(default=None, alias="sua_chon")

    @field_validator("query", mode="before")
    @classmethod
    def _clean_query_unicode(cls, value: object) -> object:
        return sanitize_user_query(value) if isinstance(value, str) else value

    @model_validator(mode="after")
    def _validate_form_requires_days(self):
        if self.from_form and (self.form_fields is None or self.form_fields.so_ngay is None):
            raise ValueError("bieu_mau needs truong.so_ngay")
        return self


class SourceResponse(BaseModel):
    """Serialized corpus source item sent in `/api/chat` and SSE `sources`."""

    model_config = ConfigDict(populate_by_name=True)
    id: int
    title: str
    heading_path: list[str]
    excerpts: list[str]
    article_id: str | None = Field(default=None, alias="bai_id")


class ChatResponse(BaseModel):
    """Response body for `POST /api/chat` preserving FE wire aliases."""

    model_config = ConfigDict(populate_by_name=True)
    answer: str
    sources: list[SourceResponse]
    notice: str | None = None
    turn_id: str | None = None
    clarify: dict | None = None
    itinerary: dict | None = Field(default=None, alias="lich_trinh")
    lodging: dict | None = Field(default=None, alias="luu_tru")
    web: dict | None = None
    freeform_draft: dict | None = Field(default=None, alias="lap_lich_nhap")
    sua_the: dict | None = None


def error_response(status_code: int, code: str, message: str) -> JSONResponse:
    """Build standard API error response `{"error": {"code", "message"}}`."""
    return JSONResponse(status_code=status_code, content={"error": {"code": code, "message": message}})


def sse_event(event: str, data: dict | list) -> bytes:
    """Serialize one UTF-8 JSON SSE event frame."""
    return format_sse_event(event=event, data_str=json.dumps(data, ensure_ascii=False))


class ClosingStreamingResponse(StreamingResponse):
    """Ensure `body_iterator.aclose()` runs in a shielded cancel scope when ASGI streaming ends."""

    _body_closed = False

    async def _close_body_iterator(self) -> None:
        if self._body_closed:
            return
        self._body_closed = True
        aclose = getattr(self.body_iterator, "aclose", None)
        if aclose is not None:
            with anyio.CancelScope(shield=True):
                await aclose()

    async def stream_response(self, send) -> None:
        try:
            await super().stream_response(send)
        finally:
            await self._close_body_iterator()

    async def __call__(self, scope, receive, send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            await self._close_body_iterator()


def get_flags(state) -> AssistantFlags:
    """Read `AssistantFlags` from `app.state`, falling back to defaults if uninitialized."""
    return getattr(state, "assistant_flags", None) or AssistantFlags()


def get_ready_generator(state):
    """Return `state.generator` only when `generator_ready=True`, otherwise `None`."""
    return state.generator if getattr(state, "generator_ready", False) else None


def retrieval_not_ready_response(state, recorder) -> JSONResponse | None:
    """Return 503/409 JSONResponse when retrieval is not ready, otherwise `None`."""
    if getattr(state, "retrieval_ready", False):
        return None
    if recorder:
        recorder.record_error("retrieval_unavailable")
    return error_response(
        getattr(state, "retrieval_error_status", 503),
        getattr(state, "retrieval_error_code", "retrieval_unavailable"),
        getattr(state, "retrieval_error_message", RETRIEVAL_UNAVAILABLE_MESSAGE),
    )


def build_evidence_context(docs: list, start_index: int) -> tuple[str, list[dict]]:
    """Format corpus documents into `[Nguồn n] ...` context blocks and source dicts."""
    blocks, sources = [], []
    for doc in docs:
        src = FullCorpusContextBuilder.format_source(doc, start_index + len(sources))
        if src is None:
            continue
        blocks.append(FullCorpusContextBuilder.format_block(src))
        sources.append({
            "id": src.id,
            "title": src.title,
            "bai_id": src.source if src.source.endswith(".md") else None,
            "heading_path": list(src.heading_path),
            "excerpts": list(src.excerpts),
        })
    return "\n\n".join(blocks), sources


def accumulate_usage(counters: dict, calls: list[dict], provider: str = "openai") -> None:
    """Accumulate LLM call count, token totals, and USD cost from `CallLog.calls`."""
    counters["goi_model"] += len(calls)
    for call in calls:
        inp = int(call.get("input_tokens") or 0)
        out = int(call.get("output_tokens") or 0)
        cached = int(call.get("cached_tokens") or 0)
        cache_write = int(call.get("cache_write_tokens") or 0)
        counters["input_tokens"] = counters.get("input_tokens", 0) + inp
        counters["output_tokens"] = counters.get("output_tokens", 0) + out
        counters["cached_tokens"] = counters.get("cached_tokens", 0) + cached
        usd = call.get("usd")
        if usd is None and (inp or out):
            usd = cost_usd(inp, out, cache_write, cached, provider=provider)
        counters["usd"] = counters.get("usd", 0.0) + float(usd or 0.0)


def verify_itinerary_rev(
    store,
    cid: str | None,
    rev: str | None,
    *,
    current_rev: str | None = None,
) -> JSONResponse | None:
    """Return 409 `lich_da_cu` if caller `rev` differs from active stored revision."""
    if rev is None:
        return None
    if current_rev is None:
        if store is None or not hasattr(store, "get_itinerary_rev"):
            return None
        current_rev = store.get_itinerary_rev(cid)
    if current_rev is not None and rev != current_rev:
        return error_response(409, "lich_da_cu", STALE_ITINERARY_MESSAGE)
    return None


def build_saved_itinerary(saved: dict, flags) -> tuple[dict, dict]:
    """Rebuild UI itinerary object and item descriptions from saved conversation state."""
    table, frame = flags.bang_lich_v2, saved["khung"]
    forecast_lines: list[dict] | tuple = ()
    if saved.get("ngay_di") and getattr(flags, "thoi_tiet", False):
        cached_weather = tt.tu_cache()
        if cached_weather is not None and cached_weather.trang_thai == "ok":
            db = {"ngay": {d["ngay"]: d for d in cached_weather.ngay}, "nguon": tt.dong_nguon(cached_weather)}
            forecast_lines = dong_du_bao(table, frame, db)
    itinerary = lt2.dung_lich(
        table,
        frame,
        {},
        saved["ngay_di"],
        forecast_lines,
        flags.toa_do_lich if flags.ban_do_lich else None,
        flags.anh_lich_bang if flags.anh_lich else None,
    )
    if saved.get("lich_id"):
        itinerary["lich_id"] = saved["lich_id"]
    itinerary["tinh_chinh"] = goi_y_tinh_chinh(frame["tham_so"])
    gan_o_an(
        itinerary,
        table,
        frame,
        flags,
        khung_cu=frame if isinstance(saved.get("an"), list) else None,
        an_cu=saved.get("an") if isinstance(saved.get("an"), list) else None,
    )
    verified = saved.get("cau") or {}
    item_desc = {
        item["id_muc"]: verified[item["id_diem"]]
        for item in lt2.moi_muc(itinerary)
        if item.get("id_diem") in verified
    }
    return itinerary, item_desc


def turn_safety_notice(trace: AnswerTrace) -> str | None:
    """Return turn storm/flood safety sentence from current notice or inherited edit."""
    if tt.CAU_BAO_LU in (trace.notice or ""):
        return tt.CAU_BAO_LU
    changes = ((trace.lich_v2 or {}).get("lich") or {}).get("thay_doi") or ()
    return (trace.lich_luu or {}).get("an_toan") if any(entry["duoc"] for entry in changes) else None


def apply_safety_to_notice(trace: AnswerTrace) -> None:
    """Prepend inherited safety notice onto `trace.notice` before emitting SSE notice."""
    safety = turn_safety_notice(trace)
    if safety and safety not in (trace.notice or ""):
        trace.notice = f"{safety} {trace.notice}" if trace.notice else safety


def _edited_lines_for_undo(trace: AnswerTrace, flags: AssistantFlags) -> tuple:
    if not getattr(flags, "sua_lich_hoan_tac", False) or trace.lich_luu is None or trace.lich_v2 is None:
        return ()
    return tuple(entry["cau"] for entry in trace.lich_v2["lich"].get("thay_doi") or () if entry["duoc"])


def save_turn_itinerary(store, conversation_id: str, trace: AnswerTrace, flags: AssistantFlags) -> None:
    """Persist v2 itinerary + undo snapshot + safety notice in `ConversationStore`."""
    saved, safety = luu_sau_luot(trace, flags), turn_safety_notice(trace)
    lines = _edited_lines_for_undo(trace, flags) if saved is not None else ()
    if (
        saved is None
        and safety
        and trace.lich_luu is not None
        and trace.lich_v2 is not None
        and "thay_doi" in trace.lich_v2["lich"]
    ):
        store.attach_safety_notice(conversation_id, safety)
        rev = store.get_itinerary_rev(conversation_id) if hasattr(store, "get_itinerary_rev") else None
        if rev and isinstance(trace.lich_v2.get("lich"), dict):
            trace.lich_v2["lich_rev"] = rev
            trace.lich_v2["lich"]["lich_rev"] = rev
        return
    if saved is None:
        return
    if safety:
        saved["an_toan"] = safety
    if lines:
        rev = store.save_itinerary(conversation_id, saved, truoc=trace.lich_luu, dong=lines)
    else:
        lich_ui = trace.lich_v2.get("lich") if isinstance(trace.lich_v2, dict) else None
        is_edit_turn = getattr(trace, "sua", None) is not None or (
            isinstance(lich_ui, dict) and "thay_doi" in lich_ui
        )
        reset_undo = bool(
            getattr(trace, "bieu_mau", False)
            or (trace.lich_v2 is not None and not is_edit_turn)
        )
        rev = store.save_itinerary(conversation_id, saved, reset_undo=reset_undo)
    if rev and trace.lich_v2 and isinstance(trace.lich_v2.get("lich"), dict):
        trace.lich_v2["lich_rev"] = rev
        trace.lich_v2["lich"]["lich_rev"] = rev


def ui_itinerary_with_rev(trace: AnswerTrace, flags: AssistantFlags, raw_query: str) -> dict | None:
    """Build UI itinerary payload ensuring `lich_rev` is present at both top and inner levels."""
    payload = lich_cho_giao_dien(trace, flags, raw_query)
    if payload is not None and payload.get("phien_ban") == 2 and isinstance(payload.get("lich"), dict):
        v2_data = trace.lich_v2 or {}
        rev = payload["lich"].get("lich_rev") or v2_data.get("lich_rev")
        if rev:
            payload["lich"]["lich_rev"] = rev
            payload["lich_rev"] = rev
    return payload


def start_conversation(request: Request, trace: AnswerTrace, metrics: dict, query_text: str) -> str | None:
    """Ensure conversation ID from cookie and populate `trace.history` + metric counters."""
    store = getattr(request.app.state, "conversations", None)
    if store is None:
        return None
    conversation_id = store.ensure(request.cookies.get(CONVERSATION_COOKIE))
    trace.history = lich_su_cho_luot(store.history(conversation_id), query_text)
    no_ans_history = (
        store.history_without_last_answer(conversation_id)
        if getattr(store, "chi_dap_lien_truoc", False)
        else None
    )
    if no_ans_history is not None:
        trace.lich_su_khong_dap = lich_su_cho_luot(no_ans_history, query_text)
    metrics["n_history_turns"], metrics["history_tokens"] = len(trace.history), store.tokens_of(trace.history)
    return conversation_id


def remember_turn(
    request: Request,
    conversation_id: str | None,
    query: str,
    trace: AnswerTrace,
    outcome: str | None,
) -> None:
    """Store completed turn into `ConversationStore` when outcome is eligible."""
    if (
        conversation_id is not None
        and outcome in REMEMBERED_OUTCOMES
        and (trace.answer or outcome in {"hoi_lai", "lap_lich_nhap"})
    ):
        note = ghi_chu_goi_y(trace) if get_flags(request.app.state).nho_ten_goi_y and outcome == "success" else ""
        note = note or format_schedule_edit_note(trace)
        store = request.app.state.conversations
        keep = (
            not getattr(store, "chi_dap_lien_truoc", False)
            or should_retain_answer(
                trace,
                outcome,
                mo_cho_cuoc_co_lich=get_flags(request.app.state).nho_dap_cuoc_co_lich,
            )
        )
        store.append(conversation_id, query, trace.answer if keep else "", note)


def validate_v2_form_fields(body: ChatRequest, state) -> None:
    """Reject v2 form fields when sent outside a v2-enabled form turn (422)."""
    if body.form_fields is None or not co_gia_tri_moi(body.form_fields):
        return
    flags = get_flags(state)
    if (
        not (body.from_form and flags.len_ke_hoach_v2)
        or loi_v2(body.form_fields, nl.hom_nay(), flags.so_thich_hien) is not None
    ):
        raise RequestValidationError([
            {"type": "value_error", "loc": ("body", "truong"), "msg": "truong value not accepted", "input": None},
        ])


def build_model_query(body: ChatRequest, query: str, trace: AnswerTrace, metrics: dict, state) -> str:
    """Compose deterministic model query for form/clarify turns and record `co_truong`."""
    if body.form_fields is None:
        return query
    if body.from_form:
        trace.bieu_mau, query = True, PLANNING_FORM_QUERY
    metrics["co_truong"] = len(body.form_fields.model_dump(exclude_none=True))
    if body.from_form and get_flags(state).len_ke_hoach_v2:
        trace.truong = doi_sang_moi(body.form_fields.model_dump(exclude_none=True, mode="json"))
        trace.truong.setdefault("nguoi_lon", 2)
        trace.truong.setdefault("kieu_di", "can_bang")
        trace.truong.setdefault("phuong_tien", "tu_tuc")
        trace.search_query = query
        return ghep_cau_v2(query, trace.truong)
    trace.truong, trace.search_query = body.form_fields.model_dump(exclude_none=True), query
    return ghep_cau(query, body.form_fields)


def web_payload(trace: AnswerTrace) -> dict | None:
    """Serialize `trace.web` into the frontend `web` object format."""
    if trace.web is None:
        return None
    return {
        "outcome": trace.web["outcome"],
        "text": trace.web["text"],
        "sources": [
            {
                "id": src["id"],
                "title": src["title"] + (f" ({src['ngay']})" if src.get("ngay") else ""),
                "domain": src["domain"],
                "link": src["link"],
            }
            for src in trace.web["nguon"]
        ],
    }


def web_search_fn(state):
    return getattr(state, "tim_web", None)


def needs_conversation_lock(
    store,
    conversation_id: str | None,
    body: ChatRequest,
    flags: AssistantFlags,
    query: str,
) -> bool:
    """Return True when the turn may read or mutate saved itinerary/freeform state."""
    if store is None or conversation_id is None:
        return False
    if body.from_form or (flags.sua_lich_v2 and store.get_itinerary(conversation_id) is not None):
        return True
    if flags.lap_lich_tu_do:
        has_draft = getattr(store, "has_planning_draft", None)
        if callable(has_draft) and has_draft(conversation_id):
            return True
        if co_the_lap_lich(query, co_lich_cu=False):
            return True
    is_locked = getattr(store, "is_locked", None)
    return bool(callable(is_locked) and is_locked(conversation_id))


def load_conversation_state(
    request: Request,
    conversation_id: str | None,
    body: ChatRequest,
    trace: AnswerTrace,
    flags: AssistantFlags,
    *,
    load_edit: bool = True,
) -> None:
    """Load saved itinerary, edit choice/hints, and one-turn freeform draft into `trace`."""
    if conversation_id is None:
        return
    store = request.app.state.conversations
    if (load_edit and flags.sua_lich_v2) or flags.lap_lich_tu_do:
        trace.lich_luu, trace.rev_lich_cu = store.get_itinerary_and_rev(conversation_id)
        trace.lich_sua_gan_nhat = (
            store.get_last_edit_lines(conversation_id)
            if (trace.lich_luu is not None and hasattr(store, "get_last_edit_lines"))
            else ()
        )
    if load_edit and flags.sua_lich_v2:
        if body.edit_choice is None or trace.lich_luu is None:
            trace.sua_chon = None
        else:
            trace.sua_chon = body.edit_choice.model_dump(by_alias=True)
        if flags.sua_lich_them_khong_the:
            trace.goi_y_sua = store.get_suggested_edits(conversation_id)
    if body.from_form:
        if hasattr(store, "get_planning_draft"):
            store.get_planning_draft(conversation_id)
        trace.nhap_lap_lich_truoc = None
    elif flags.lap_lich_tu_do:
        if hasattr(store, "peek_planning_draft"):
            trace.nhap_lap_lich_truoc = store.peek_planning_draft(conversation_id)
        else:
            trace.nhap_lap_lich_truoc = store.get_planning_draft(conversation_id)


def save_freeform_draft_if_needed(
    request: Request,
    conversation_id: str | None,
    trace: AnswerTrace,
    outcome: str | None,
    flags: AssistantFlags,
) -> None:
    """Persist freeform draft (`thieu_ngay`/`can_bo_sung`/`san_sang`) and clear stale draft after turn completion."""
    if not flags.lap_lich_tu_do or conversation_id is None:
        return
    store = getattr(request.app.state, "conversations", None)
    if store is None or not hasattr(store, "save_planning_draft"):
        return
    if (
        outcome == "lap_lich_nhap"
        and trace.lap_lich_nhap
        and trace.lap_lich_nhap.get("trang_thai") in ("thieu_ngay", "can_bo_sung", "san_sang")
    ):
        store.save_planning_draft(conversation_id, trace.lap_lich_nhap)
    elif trace.nhap_lap_lich_truoc is not None:
        store.save_planning_draft(conversation_id, None)


def lookup_answer_cache(state, body: ChatRequest, query: str, trace: AnswerTrace, metrics: dict):
    """Look up an exact cached answer for eligible first-turn queries."""
    cache_store = getattr(state, "cache_tra_loi", None)
    flags = get_flags(state)
    ineligible = (
        cache_store is None
        or trace.history
        or trace.lich_luu is not None
        or body.form_fields is not None
        or body.from_form
        or body.edit_choice is not None
        or (
            flags.lap_lich_tu_do
            and (
                trace.nhap_lap_lich_truoc is not None
                or co_the_lap_lich(query, co_lich_cu=trace.lich_luu is not None)
            )
        )
    )
    if ineligible:
        return None, None
    hit = cache_store.get(query)
    metrics["cache"] = "truot" if hit is None else "trung"
    if hit is not None:
        trace.answer, trace.cited, trace.notice, trace.route = hit.answer, hit.cited, hit.notice, hit.route
    return cache_store, hit


def save_answer_cache(
    cache_store,
    query: str,
    trace: AnswerTrace,
    metrics: dict,
    skip_missing_parts: bool = False,
) -> None:
    """Save a cache-eligible corpus answer after a cache miss."""
    if skip_missing_parts and co_y_thieu(trace.answer or ""):
        return
    if cache_store is not None and is_cacheable_turn(trace, bool(metrics["refusal"])):
        cache_store.put(
            query,
            CachedAnswer(answer=trace.answer, cited=tuple(trace.cited), notice=trace.notice, route=trace.route),
        )


def new_turn_id(request: Request, trace: AnswerTrace, outcome: str | None) -> str | None:
    """Allocate a random turn_id for feedback logging (independent of conversation_id)."""
    turns = getattr(request.app.state, "feedback_turns", None)
    return None if turns is None else turns.add(trace.route, outcome, 0 if trace.cited is None else len(trace.cited))


def set_conversation_cookie(response, conversation_id: str | None) -> None:
    if conversation_id is not None:
        response.set_cookie(
            CONVERSATION_COOKIE,
            conversation_id,
            max_age=TTL_SECONDS,
            path="/api",
            httponly=True,
            samesite="strict",
            secure=os.getenv(COOKIE_SECURE_ENV, "").strip().lower() in {"1", "true", "yes"},
        )


def form_disabled_response() -> JSONResponse:
    return error_response(404, "not_found", "Tính năng này chưa bật.")


logger = logging.getLogger("chat")


def error_response_for(exc: Exception, recorder, metrics: dict, fix_error=None) -> JSONResponse:
    """Map core exceptions to standard JSON errors, applying storm/flood guard if needed."""
    fix_error = fix_error or (lambda msg: msg)
    if isinstance(exc, RetrievalDependencyError):
        logger.error("Retrieval dependency error")
        if recorder:
            recorder.record_error("retrieval_unavailable")
        return error_response(503, "retrieval_unavailable", fix_error(RETRIEVAL_UNAVAILABLE_MESSAGE))
    if isinstance(exc, GeneratorNotReadyError):
        if recorder:
            recorder.record_error("generation_unavailable")
        return error_response(502, "generation_unavailable", fix_error(GENERATION_FAILURE_MESSAGE))
    metrics["outcome"] = "generation_failed"
    logger.error("Answer generation failed")
    if recorder:
        recorder.record_error("generation_failed")
    # OpenAIFullCorpusGenerator._run bọc Exception thành GenerationError(..., from exc) nên kiểm cả __cause__.
    cb_open = isinstance(exc, CircuitBreakerOpenError) or isinstance(exc.__cause__, CircuitBreakerOpenError)
    return error_response(503 if cb_open else 502, "generation_unavailable", fix_error(GENERATION_FAILURE_MESSAGE))


def explore_article_ids(state):
    return getattr(state, "kham_pha", None) or {}


def source_responses(cited, article_ids=()) -> list[SourceResponse]:
    """Convert cited `PackedSource` items into `SourceResponse` models for UI."""
    return [
        SourceResponse(
            id=source.id,
            title=source.title,
            heading_path=list(source.heading_path),
            excerpts=(
                [tt.CAU_BAO_LU]
                if source.title == tt.TIEU_DE_NGUON_BAO_LU and source.source == tt.NGUON_SOURCE
                else [excerpt for excerpt in source.excerpts if excerpt != nl.GHI_CHU_NAM]
            ),
            article_id=source.source if source.source in article_ids else None,
        )
        for source in cited
    ]


def citation_error_message(trace: AnswerTrace) -> str:
    msg = "Câu trả lời không đáp ứng yêu cầu trích dẫn."
    return f"{msg}\n\n{tt.CAU_BAO_LU}" if tt.CAU_BAO_LU in (trace.thoi_tiet_noi or "") else msg


def lock_context_for(store, conversation_id: str | None, need_lock: bool):
    return store.get_lock(conversation_id) if need_lock else contextlib.nullcontext()
