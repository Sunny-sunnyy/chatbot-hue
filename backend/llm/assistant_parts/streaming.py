"""Single-turn SSE streaming execution, tool status emission, and post-stream rewrite flushing."""

import asyncio
import contextlib
import dataclasses
import json
import logging
import sys
import time

import anyio
from core.schema import GeneratorNotReadyError

from llm import itinerary_v1 as lt
from llm import weather_forecast as tt
from llm.answer_stream import AnswerTextStream
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.planning_flow import lich_extra, xep_bieu_mau
from llm.assistant_parts.postprocess import (
    can_dau_bao_lu,
    chu_cua_model,
    finish_generated,
    set_notice,
)
from llm.assistant_parts.retrieval_tools import (
    assistant_instructions,
    bai_da_tim,
    the_noi_kwargs,
    tool_for_turn,
)
from llm.assistant_parts.rewrite import (
    before_model,
    cuu_max_turns,
    pick_route,
    viet_lai_het_luot,
    viet_lai_trich_dan_cau,
)
from llm.assistant_parts.trace import (
    ROUTE_TOM_TAT,
    ROUTE_TRO_CHUYEN,
    ROUTE_TRO_LY_HUE,
    STREAM_DRAIN_SECONDS,
    AnswerTrace,
    elapsed_ms,
    history_kwargs,
    record_llm_calls,
    resolve_today,
)
from llm.assistant_parts.web_gate import con_la_y_thieu, web_gate_open, web_stream
from llm.citations import SentenceStreamBuffer
from llm.full_corpus_prompt import INSUFFICIENT_ANSWER, la_cau_tom_tat_hoi_thoai

logger = logging.getLogger("chat")

_TOOL_CALLED_STAGES = {
    "thoi_tiet": "thoi_tiet",
    "khoang_cach": "khoang_cach",
    "gan_diem": "gan_diem",
    "so_sanh_diem_den": "so_sanh_diem_den",
    "ngay_lich": "ngay_lich",
    "liet_ke_bai": "liet_ke_bai",
    "goi_y_phuong_an_mua_nang": "goi_y_mua_nang",
    "tinh_ve_va_gio_tham_quan": "tinh_ve",
    "goi_y_luu_tru": "goi_y_luu_tru",
}
_NON_SEARCH_TOOLS = frozenset(_TOOL_CALLED_STAGES)


@dataclasses.dataclass
class _StreamState:
    result: object = None
    call_log: object = None
    tool_state: object = None
    call_route: str | None = None
    pending_generating: bool = False
    cong_cu: str | None = None
    da_phat_buoc: int = 0
    da_noi_dau: bool = False
    dau_bao_lu: bool = False
    giu_chu: str | bool | None = None
    cho_kiem: str | None = None
    stream_live: bool = False
    today: str | None = None
    early_return: bool = False
    sent_buf: SentenceStreamBuffer | None = None
    emitted_parts: list[str] = dataclasses.field(default_factory=list)


def chu_giu_lai(trace: AnswerTrace, giu: str, da_noi_dau: bool) -> str:
    """Stream: chữ model giữ lại tới hết ⇒ chữ phát ra kèm dòng 'Mình hiểu' nếu cần."""
    if trace.lich is not None and trace.lich.get("chu_thay"):
        chu = trace.lich["chu_thay"]
    elif trace.thoi_tiet and trace.thoi_tiet.get("thay_tu_choi"):
        chu = tt.CAU_DAN_BAO_LU if trace.thoi_tiet.get("bao_lu") else tt.CAU_DAN_DU_BAO
    elif trace.chi_y_thieu:
        chu = INSUFFICIENT_ANSWER
    else:
        chu = giu
    return f"{lt.dong_minh_hieu(trace.lich['khung'])}\n\n{chu}" if trace.lich is not None and not da_noi_dau else chu


def _chu_phat(st: _StreamState, trace: AnswerTrace, flags: AssistantFlags, text: str) -> str | None:
    if st.giu_chu is None:
        should_hold = (
            (flags.thoi_tiet and trace.thoi_tiet and trace.thoi_tiet["khoi"])
            or trace.lich is not None or trace.nhieu_y
            or can_dau_bao_lu(trace) or trace.lam_thay is not None
            or not trace.bieu_mau
        )
        st.giu_chu = "" if should_hold else False
        st.dau_bao_lu = can_dau_bao_lu(trace)
    if st.giu_chu is not False:
        st.giu_chu += text
        holding = (
            INSUFFICIENT_ANSWER.startswith(st.giu_chu.lstrip())
            or con_la_y_thieu(st.giu_chu)
            or (trace.lam_thay is not None and INSUFFICIENT_ANSWER.startswith(st.giu_chu.strip()))
        )
        if holding:
            return None
        text, st.giu_chu = st.giu_chu, False
        if st.dau_bao_lu:
            text, st.dau_bao_lu = f"{tt.CAU_DAU_BAO_LU}\n\n{text}", False
    if trace.lich is not None and not st.da_noi_dau:
        st.da_noi_dau = True
        text = f"{lt.dong_minh_hieu(trace.lich['khung'])}\n\n{text}"
    return text


async def _prepare_stream_call(
    st: _StreamState,
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    recorder,
    tim_web,
):
    if not trace.bieu_mau:
        if flags.router and generator is not None:
            yield "status", {"stage": "routing"}
        await pick_route(query, generator, trace, flags)
        if trace.fixed_outcome is not None:
            yield "delta", trace.answer
            st.early_return = True
            return
    if trace.bieu_mau:
        if generator is None:
            raise GeneratorNotReadyError("generator is not ready")
        if flags.len_ke_hoach_v2:
            from llm import planning_service

            async with contextlib.aclosing(
                planning_service.stream_v2(
                    query, retrieval_service, context_builder, generator, trace, flags, resolve_today(flags, trace)
                )
            ) as events:
                async for event in events:
                    yield event
            set_notice(trace, flags)
            st.early_return = True
            return
        yield "status", {"stage": "lich_trinh", "buoc": "dang_xep"}
        st.today = resolve_today(flags, trace)
        context = await xep_bieu_mau(query, retrieval_service, context_builder, trace, flags, st.today)
        for buoc in trace.buoc_lich:
            yield "status", {"stage": "lich_trinh", **buoc}
        yield "status", {"stage": "generating"}
        st.call_route = ROUTE_TRO_LY_HUE
        st.result, st.call_log = generator.start_answer_stream(
            query, context, st.today, bieu_mau=True, **history_kwargs(trace)
        )
        return
    if (
        trace.route in (None, ROUTE_TRO_LY_HUE)
        and trace.lich_luu is None
        and la_cau_tom_tat_hoi_thoai(query, trace.history)
        and hasattr(generator, "start_history_recap_stream")
    ):
        yield "status", {"stage": "generating"}
        st.call_route = ROUTE_TOM_TAT
        st.result, st.call_log = generator.start_history_recap_stream(query, **history_kwargs(trace))
        return
    if trace.route == ROUTE_TRO_CHUYEN:
        yield "status", {"stage": "generating"}
        st.call_route = ROUTE_TRO_CHUYEN
        st.result, st.call_log = generator.start_chat_stream(query, **history_kwargs(trace))
        return
    st.today = resolve_today(flags, trace)
    mod = sys.modules.get("llm.assistant")
    prep = getattr(mod, "prepare_answer", None) if mod is not None else None
    tool_prompt = await before_model(
        query, retrieval_service, context_builder, generator, trace, recorder, st.today, flags,
        prepare_answer_fn=prep,
    )
    if trace.packed is not None:
        yield "status", {"stage": "searched", "n_sources": len(trace.packed.sources), "bai": bai_da_tim(trace)}
    if trace.fixed_outcome is not None:
        yield "delta", trace.answer
        async with contextlib.aclosing(web_stream(query, generator, trace, flags, tim_web)) as events:
            async for event in events:
                yield event
        st.early_return = True
        return
    st.call_route = ROUTE_TRO_LY_HUE
    if flags.uses_tools:
        st.pending_generating = True
        instructions = assistant_instructions(generator, trace, trace.nhieu_y, flags.kiem_du_bang_chung)
        tool_fn = tool_for_turn(
            query, retrieval_service, context_builder, trace, st.today, instructions,
            flags.so_lan_tim_kho, tach_cau_tim=flags.tach_cau_tim_model, **the_noi_kwargs(trace, flags, query),
        )
        extra = lich_extra(query, retrieval_service, context_builder, trace, st.today, instructions, flags)
        st.result, st.call_log, st.tool_state = generator.start_tools_stream(
            tool_prompt, tool_fn, **history_kwargs(trace), **extra
        )
        trace.turn_agent = getattr(st.call_log, "turn_agent", None)
        st.cho_kiem = "" if (flags.giu_chu_toi_kiem and getattr(generator, "chu_ve_mot_lan", False)) else None
        st.sent_buf = SentenceStreamBuffer() if (st.cho_kiem is None and flags.kiem_trich_dan_cau) else None
    else:
        yield "status", {"stage": "generating"}
        stream_kwargs = {"kiem_du_bang_chung": True} if flags.kiem_du_bang_chung else {}
        st.result, st.call_log = generator.start_answer_stream(
            query, trace.packed.text, trace.today, **history_kwargs(trace), **stream_kwargs
        )


def _handle_tool_called(st: _StreamState, event) -> tuple[str, dict]:
    st.cong_cu = getattr(getattr(event.item, "raw_item", None), "name", None)
    if st.cong_cu == "lich_trinh":
        return "status", {"stage": "lich_trinh", "buoc": "dang_xep"}
    stage = _TOOL_CALLED_STAGES.get(st.cong_cu, "searching")
    return "status", {"stage": stage}


def _handle_tool_output(st: _StreamState, trace: AnswerTrace) -> list[tuple[str, dict]]:
    if st.cong_cu == "lich_trinh":
        events = [("status", {"stage": "lich_trinh", **buoc}) for buoc in trace.buoc_lich[st.da_phat_buoc:]]
        st.da_phat_buoc = len(trace.buoc_lich)
        return events
    if st.cong_cu == "goi_y_luu_tru" and trace.goi_y_luu_tru and st.cho_kiem is None:
        # Giữ chữ tới sau hậu kiểm giá/phòng để tránh phát danh sách tạm rồi thay ngược hạng sao giữa chừng.
        st.cho_kiem = ""
        st.sent_buf = None
    if st.cong_cu not in _NON_SEARCH_TOOLS:
        return [("status", {"stage": "searched", "n_sources": len(trace.so_nguon), "bai": bai_da_tim(trace)})]
    return []


_SENTINEL_EOF = object()


async def _next_stream_event(events, deadline: float, st: _StreamState):
    try:
        async with asyncio.timeout_at(deadline):
            return await anext(events)
    except StopAsyncIteration:
        st.stream_live = False
        return _SENTINEL_EOF
    except TimeoutError:
        raise
    except Exception:
        st.stream_live = False
        raise


def _handle_delta(st: _StreamState, trace: AnswerTrace, flags: AssistantFlags, text: str) -> list[tuple[str, object]]:
    out: list[tuple[str, object]] = []
    if st.pending_generating:
        st.pending_generating = False
        out.append(("status", {"stage": "generating"}))
    if st.cho_kiem is not None:
        st.cho_kiem += text
        return out
    out_text = _chu_phat(st, trace, flags, text)
    if out_text is not None:
        if st.sent_buf is not None:
            for chunk in st.sent_buf.feed(out_text, trace.so_nguon):
                st.emitted_parts.append(chunk)
                out.append(("delta", chunk))
        else:
            out.append(("delta", out_text))
    return out


async def _consume_stream_events(st: _StreamState, generator, trace: AnswerTrace, flags: AssistantFlags):
    started = time.perf_counter()
    extractor = AnswerTextStream()
    events = st.result.stream_events()
    st.stream_live = True
    deadline = asyncio.get_running_loop().time() + generator.timeout
    try:
        while True:
            event = await _next_stream_event(events, deadline, st)
            if event is _SENTINEL_EOF:
                break
            if event.type == "raw_response_event" and event.data.type == "response.output_text.delta":
                text = extractor.feed(event.data.delta)
                if text:
                    for out_ev in _handle_delta(st, trace, flags, text):
                        yield out_ev
            elif event.type == "run_item_stream_event" and event.name == "tool_called":
                yield _handle_tool_called(st, event)
            elif event.type == "run_item_stream_event" and event.name == "tool_output":
                for out_ev in _handle_tool_output(st, trace):
                    yield out_ev
    except Exception as exc:
        if trace.tool_error is not None:
            raise trace.tool_error from None
        if st.tool_state is None or not generator.xin_cong_cu_da_an(exc, st.tool_state):
            raise
    finally:
        trace.generation_ms = elapsed_ms(started)


def _body_without_weather(trace: AnswerTrace) -> str:
    if trace.thoi_tiet_noi:
        return trace.answer.removesuffix(f"\n\n{trace.thoi_tiet_noi}")
    return trace.answer


async def _run_stream_rewrites(
    st: _StreamState,
    query: str,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
):
    da_phat = False
    if st.tool_state is None:
        return
    if await cuu_max_turns(query, generator, trace, flags, st.today, st.call_log):
        st.giu_chu = False
        st.cho_kiem = None
        if st.pending_generating:
            st.pending_generating = False
            yield "status", {"stage": "generating"}
        yield "delta", _body_without_weather(trace)
        da_phat = True
    if await viet_lai_het_luot(query, generator, trace, flags, st.today, st.call_log):
        st.giu_chu = False
        if trace.citation_error is None:
            yield "thay_chu" if st.cho_kiem is None else "delta", _body_without_weather(trace)
            da_phat = True
        st.cho_kiem = None
    if await viet_lai_trich_dan_cau(query, generator, trace, flags, st.today, st.call_log):
        st.giu_chu = False
        if st.cho_kiem is None:
            if st.pending_generating:
                st.pending_generating = False
                yield "status", {"stage": "generating"}
            yield "thay_chu", _body_without_weather(trace)
            da_phat = True
    st.early_return = da_phat


async def _emit_post_stream(
    st: _StreamState,
    query: str,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    tim_web,
):
    if st.sent_buf is not None:
        tail = st.sent_buf.flush(trace.so_nguon)
        if tail:
            st.emitted_parts.append(tail)
            yield "delta", tail
        if st.sent_buf.fixed_count > 0 and st.emitted_parts and not st.da_noi_dau and trace.lich is None:
            if trace.generated is not None:
                trace.generated = dataclasses.replace(trace.generated, text="".join(st.emitted_parts))
            trace.vet["citefix_stream"] = st.sent_buf.fixed_count
    finish_generated(trace, flags, query)
    st.early_return = False
    async with contextlib.aclosing(_run_stream_rewrites(st, query, generator, trace, flags)) as events:
        async for ev in events:
            yield ev
    da_phat_viet_lai = st.early_return
    st.early_return = False
    if trace.fixed_outcome is not None:
        if trace.answer and not da_phat_viet_lai:
            ev_name = "thay_chu" if (st.cho_kiem is None and st.giu_chu is False) else "delta"
            yield ev_name, trace.answer
        return
    held_done = st.cho_kiem or (
        st.cho_kiem is not None and (trace.vet.get("p1_xoa_luu_tru") or trace.vet.get("cit_cau_viet_lai"))
    )
    if held_done and trace.citation_error is None:
        thay = (
            trace.kiem_so_go is not None
            or bool(trace.vet.get("p1_xoa_luu_tru"))
            or bool(trace.vet.get("cit_cau_viet_lai"))
        )
        out_text = _chu_phat(st, trace, flags, chu_cua_model(trace) if thay else st.cho_kiem)
        if out_text is not None:
            yield "delta", out_text
    held_delta = chu_giu_lai(trace, st.giu_chu, st.da_noi_dau) if st.giu_chu else None
    if held_delta is not None and not web_gate_open(trace, flags, tim_web, query=query):
        yield "delta", held_delta
        held_delta = None
    if trace.lich is not None and trace.citation_error is None and trace.lich["ghi_chu"]:
        yield "delta", f"\n\n{trace.lich['ghi_chu']}"
    if trace.thoi_tiet_noi and trace.citation_error is None:
        yield "delta", f"\n\n{trace.thoi_tiet_noi}"
    set_notice(trace, flags)
    async with contextlib.aclosing(web_stream(query, generator, trace, flags, tim_web)) as events:
        async for event in events:
            yield event
    if held_delta is not None:
        yield "delta", held_delta


async def _drain_stream(st: _StreamState) -> None:
    st.result.cancel()
    drain_started = time.perf_counter()
    with anyio.CancelScope(shield=True):
        with anyio.move_on_after(STREAM_DRAIN_SECONDS) as drain_scope:
            async for _ in st.result.stream_events():
                pass
    logger.info(
        "chat_stream_drain %s",
        json.dumps({"finished": not drain_scope.cancelled_caught, "ms": elapsed_ms(drain_started)}),
    )


async def answer_turn_stream(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    recorder=None,
    tim_web=None,
):
    """Stream events (`status` / `delta` / `thay_chu`) cho một lượt và hoàn tất `trace`."""
    st = _StreamState()
    try:
        async with contextlib.aclosing(
            _prepare_stream_call(
                st, query, retrieval_service, context_builder, generator, trace, flags, recorder, tim_web
            )
        ) as events:
            async for event in events:
                yield event
        if st.early_return:
            return
        generator_started = time.monotonic()
        async with contextlib.aclosing(_consume_stream_events(st, generator, trace, flags)) as events:
            async for event in events:
                yield event
        trace.generated = generator.finish_answer_stream(st.result, st.call_log, generator_started, st.tool_state)
        if st.call_route in (ROUTE_TRO_CHUYEN, ROUTE_TOM_TAT):
            trace.answer, trace.cited = trace.generated.text, ()
        else:
            async with contextlib.aclosing(_emit_post_stream(st, query, generator, trace, flags, tim_web)) as events:
                async for event in events:
                    yield event
    finally:
        if st.call_log is not None:
            record_llm_calls(
                trace, st.call_log.calls, st.call_route, chi_tiet=getattr(st.call_log, "chi_tiet", None)
            )
        if st.result is not None and st.stream_live:
            await _drain_stream(st)
