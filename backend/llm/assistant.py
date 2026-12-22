"""Lõi chung của trợ lý (facade mỏng): điều phối `assistant_parts/` và giữ nguyên hợp đồng symbol."""

import asyncio
import logging
import time

from core.schema import (
    CitationIntegrityError,
    GenerationError,
    GeneratorNotReadyError,
    RetrievalDependencyError,
    RetrievedDocument,
)
from retrieval.full_corpus_context import PackedContext, PackedSource

from llm import weather_forecast as tt
from llm.assistant_parts.flags import (
    BACKEND_DIR,
    BOOL_FIELDS,
    MODEL_SEARCH_LIMIT,
    O_BIEU_MAU_V2,
    SEARCH_VARIANTS,
    AssistantFlags,
    nap_bang_lich,
)
from llm.assistant_parts.planning_flow import (
    answer_bieu_mau,
    lich_extra,
    merge_spec,
    thu_lap_lich_tu_do,
    thu_thoat_som_dat_cho,
    thu_thoat_som_thao_tac_lich,
    thu_thoat_som_xuat_lich,
)
from llm.assistant_parts.postprocess import (
    bo_cau_tu_choi_cuoi,
    chi_y_thieu,
    chu_cua_model,
    co_y_thieu,
    doan_bai,
    finish_generated,
    giu_dau_bao_lu,
    go_cau_chua,
    kiem_so_sau_khi_viet,
    lam_thay_hop_le,
    lich_cho_giao_dien,
    loi_bao_luoi_cuoi,
    luoi_cuoi_bao,
    luu_tru_cho_giao_dien,
    noi_that_lam_thay,
    set_notice,
    so_y_thieu,
    thoi_tiet_cuoi,
)
from llm.assistant_parts.retrieval_tools import (
    SO_DOAN_MOI_VE,
    TOOLS,
    TRAN_PHAN_CAU_TIM,
    assistant_instructions,
    bai_da_tim,
    cac_phan_cau_tim,
    search_into_trace,
    the_noi_kwargs,
    the_noi_sau_tim,
    tim_kho,
    tool_for_turn,
)
from llm.assistant_parts.rewrite import (
    before_model,
    chan_doan_viet_lai,
    cuu_max_turns,
    du_dieu_kien_viet_lai_loi_kiem,
    pick_route,
    prepare_answer,
    viet_lai_het_luot,
    viet_lai_trich_dan_cau,
)
from llm.assistant_parts.streaming import answer_turn_stream
from llm.assistant_parts.streaming_parallel import (
    answer_core,
    answer_turn_stream_parallel,
    luot_stream,
    sua_song_song,
)
from llm.assistant_parts.tools_place import (
    gan_diem_for_turn,
    khoang_cach_for_turn,
    liet_ke_for_turn,
    mua_nang_for_turn,
    so_sanh_for_turn,
)
from llm.assistant_parts.tools_trip import (
    dong_thoi_tiet_lich,
    goi_y_luu_tru_for_turn,
    lich_trinh_for_turn,
    ngay_lich_for_turn,
    thoi_tiet_for_turn,
    tinh_ve_for_turn,
)
from llm.assistant_parts.trace import (
    NOTICE_SOURCE_PREFIXES,
    ROUTE_INPUTS,
    ROUTE_KHAN_CAP,
    ROUTE_NGOAI_PHAM_VI,
    ROUTE_TOM_TAT,
    ROUTE_TRO_CHUYEN,
    ROUTE_TRO_LY_HUE,
    STREAM_DRAIN_SECONDS,
    TEN_CHAY_LAI,
    TEN_CUU_MAX_TURNS,
    TEN_VIET_LAI,
    TEN_VIET_LAI_CAU,
    AnswerTrace,
    check_citations,
    elapsed_ms,
    history_kwargs,
    luot_bao_lu,
    record_llm_calls,
    resolve_today,
    turn_usd,
)
from llm.assistant_parts.web_gate import (
    NGUON_CHINH_THUC,
    TRAN_SO_VE_TIM,
    cac_ve_tim,
    cau_cho_web,
    con_la_y_thieu,
    cong_web,
    ve_cut,
    ve_y_thieu,
    web_gate_open,
)
from llm.citations import CITATION_PATTERN
from llm.freeform_planning import so_y, so_y_gpt6
from llm.full_corpus_prompt import (
    CAU_LAM_THAY,
    INSUFFICIENT_ANSWER,
    MAY_HAVE_CHANGED_NOTICE,
    la_cau_tom_tat_hoi_thoai,
)
from llm.generator_openai_full_corpus import CallLog, GeneratedText

logger = logging.getLogger("chat")
hom_nay_vn = tt.hom_nay_vn

__all__ = [
    "AnswerTrace", "AssistantFlags", "BACKEND_DIR", "BOOL_FIELDS", "CAU_LAM_THAY",
    "CITATION_PATTERN", "CallLog", "CitationIntegrityError", "GeneratedText",
    "GenerationError", "GeneratorNotReadyError", "INSUFFICIENT_ANSWER",
    "MAY_HAVE_CHANGED_NOTICE", "MODEL_SEARCH_LIMIT", "NGUON_CHINH_THUC",
    "NOTICE_SOURCE_PREFIXES", "O_BIEU_MAU_V2", "PackedContext", "PackedSource",
    "ROUTE_INPUTS", "ROUTE_KHAN_CAP", "ROUTE_NGOAI_PHAM_VI", "ROUTE_TRO_CHUYEN",
    "ROUTE_TRO_LY_HUE", "RetrievalDependencyError", "RetrievedDocument",
    "SEARCH_VARIANTS", "SO_DOAN_MOI_VE", "STREAM_DRAIN_SECONDS", "TEN_CHAY_LAI",
    "TEN_CUU_MAX_TURNS", "TEN_VIET_LAI", "TEN_VIET_LAI_CAU", "TOOLS",
    "TRAN_PHAN_CAU_TIM", "TRAN_SO_VE_TIM", "answer_bieu_mau", "answer_query",
    "answer_turn", "answer_turn_stream", "answer_turn_stream_parallel", "bai_da_tim",
    "bo_cau_tu_choi_cuoi", "cac_phan_cau_tim", "cac_ve_tim", "cau_cho_web",
    "check_citations", "chi_y_thieu", "chu_cua_model", "co_y_thieu", "cong_web",
    "elapsed_ms", "gan_diem_for_turn", "go_cau_chua", "goi_y_luu_tru_for_turn",
    "hom_nay_vn", "khoang_cach_for_turn", "kiem_so_sau_khi_viet", "lich_cho_giao_dien",
    "lich_trinh_for_turn", "liet_ke_for_turn", "logger", "loi_bao_luoi_cuoi",
    "luoi_cuoi_bao", "luu_tru_cho_giao_dien", "mua_nang_for_turn", "nap_bang_lich",
    "ngay_lich_for_turn", "prepare_answer", "record_llm_calls", "search_into_trace",
    "set_notice", "so_sanh_for_turn", "so_y", "so_y_gpt6", "so_y_thieu",
    "the_noi_sau_tim", "thoi_tiet_for_turn", "tim_kho", "tinh_ve_for_turn",
    "tool_for_turn", "turn_usd", "ve_y_thieu", "web_gate_open",
]

# Private legacy aliases preserved for evaluation scripts and existing unit tests.
_answer_core = answer_core
_assistant_instructions = assistant_instructions
_chan_doan_viet_lai = chan_doan_viet_lai
_con_la_y_thieu = con_la_y_thieu
_doan_bai = doan_bai
_dong_thoi_tiet_lich = dong_thoi_tiet_lich
_du_dieu_kien_viet_lai_loi_kiem = du_dieu_kien_viet_lai_loi_kiem
_finish_generated = finish_generated
_giu_dau_bao_lu = giu_dau_bao_lu
_lam_thay_hop_le = lam_thay_hop_le
_lich_extra = lich_extra
_luot_bao_lu = luot_bao_lu
_luot_stream = luot_stream
_merge_spec = merge_spec
_noi_that_lam_thay = noi_that_lam_thay
_sua_song_song = sua_song_song
_thoi_tiet_cuoi = thoi_tiet_cuoi
_ve_cut = ve_cut
_viet_lai_het_luot = viet_lai_het_luot


async def _before_model(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    recorder,
    today: str | None,
    flags: AssistantFlags,
) -> str | None:
    """Wrapper giữ tương thích monkeypatch `assistant.prepare_answer` trong test."""
    return await before_model(
        query, retrieval_service, context_builder, generator, trace, recorder, today, flags,
        prepare_answer_fn=prepare_answer, cac_ve_tim_fn=cac_ve_tim,
    )


async def answer_query(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    recorder=None,
    today: str | None = None,
    flags: AssistantFlags | None = None,
) -> None:
    """Tuyến `tro_ly_hue` không stream: chuẩn bị ngữ cảnh, sinh (có/không công cụ), kiểm hậu kỳ."""
    flags = flags or AssistantFlags()
    tool_prompt = await _before_model(
        query, retrieval_service, context_builder, generator, trace, recorder, today, flags
    )
    if trace.fixed_outcome is not None:
        return
    started = time.perf_counter()
    call_log = CallLog()
    try:
        if flags.uses_tools:
            instructions = assistant_instructions(generator, trace, trace.nhieu_y, flags.kiem_du_bang_chung)
            tool_fn = tool_for_turn(
                query, retrieval_service, context_builder, trace, today, instructions,
                flags.so_lan_tim_kho, tach_cau_tim=flags.tach_cau_tim_model, **the_noi_kwargs(trace, flags, query),
            )
            extra = lich_extra(query, retrieval_service, context_builder, trace, today, instructions, flags)
            try:
                trace.generated = await generator.generate_with_tools(
                    tool_prompt, tool_fn, call_log, **history_kwargs(trace), **extra
                )
            except GenerationError:
                if trace.tool_error is not None:
                    raise trace.tool_error from None
                raise
        else:
            kwargs = {"call_log": call_log} if today is None else {"call_log": call_log, "today": today}
            if flags.kiem_du_bang_chung:
                kwargs["kiem_du_bang_chung"] = True
            trace.generated = await generator.generate_answer(
                query, trace.packed.text, **kwargs, **history_kwargs(trace)
            )
    finally:
        trace.generation_ms = elapsed_ms(started)
        trace.turn_agent = getattr(call_log, "turn_agent", None)
        record_llm_calls(trace, call_log.calls, ROUTE_TRO_LY_HUE, chi_tiet=getattr(call_log, "chi_tiet", None))
    if recorder:
        recorder.record_generation_result(trace.generated)
    finish_generated(trace, flags, query)
    if flags.uses_tools:
        await cuu_max_turns(query, generator, trace, flags, today, None)
        await viet_lai_het_luot(query, generator, trace, flags, today, None)
        await viet_lai_trich_dan_cau(query, generator, trace, flags, today, None)


async def answer_turn(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    recorder=None,
    tim_web=None,
) -> None:
    """Một lượt không stream: biểu mẫu / lập lịch tự do / định tuyến / trả lời / cổng web."""
    if trace.bieu_mau:
        await answer_bieu_mau(query, retrieval_service, context_builder, generator, trace, flags)
        return
    if await thu_lap_lich_tu_do(query, generator, trace, flags):
        return
    if (
        (trace.lich_luu is None and thu_thoat_som_dat_cho(query, trace, flags))
        or thu_thoat_som_xuat_lich(query, trace)
        or thu_thoat_som_thao_tac_lich(query, trace)
    ):
        return
    if flags.sua_lich_v2 and trace.lich_luu is not None and not trace.bieu_mau and generator is not None:
        from llm import planning_service

        if trace.sua_chon is not None:
            kq = await planning_service.hieu_va_ap(query, generator, trace, flags)
            await planning_service.answer_sua(query, retrieval_service, context_builder, generator, trace, flags, kq)
            set_notice(trace, flags)
            return
        route_trace = AnswerTrace(**{k: getattr(trace, k) for k in ROUTE_INPUTS})
        kq, _ = await asyncio.gather(
            planning_service.hieu_va_ap(query, generator, trace, flags),
            pick_route(query, generator, route_trace, flags),
        )
        if kq is not None and route_trace.emergency_by != "router":
            trace.llm_calls += route_trace.llm_calls
            await planning_service.answer_sua(query, retrieval_service, context_builder, generator, trace, flags, kq)
            set_notice(trace, flags)
            return
        for attr in (
            "route", "route_error", "routing_ms", "emergency_by",
            "cau_tim", "cau_tim_rong", "fixed_outcome", "answer", "cited",
        ):
            setattr(trace, attr, getattr(route_trace, attr))
        trace.llm_calls += route_trace.llm_calls
        if route_trace.fixed_outcome is not None:
            trace.sua_dong = ()
            trace.goi_y_moi = ()
        if trace.sua is not None or route_trace.emergency_by == "router":
            trace.sua = {**(trace.sua or {}), "khan_cap": route_trace.emergency_by == "router"}
    else:
        if thu_thoat_som_dat_cho(query, trace, flags):
            return
        await pick_route(query, generator, trace, flags)
    if trace.fixed_outcome is not None:
        return
    if (
        trace.route in (None, ROUTE_TRO_LY_HUE)
        and trace.lich_luu is None
        and la_cau_tom_tat_hoi_thoai(query, trace.history)
        and hasattr(generator, "generate_history_recap")
    ):
        started = time.perf_counter()
        call_log = CallLog()
        try:
            trace.generated = await generator.generate_history_recap(query, call_log, **history_kwargs(trace))
        finally:
            trace.generation_ms = elapsed_ms(started)
            record_llm_calls(trace, call_log.calls, ROUTE_TOM_TAT, chi_tiet=getattr(call_log, "chi_tiet", None))
        trace.answer, trace.cited = trace.generated.text, ()
        return
    if trace.route == ROUTE_TRO_CHUYEN:
        started = time.perf_counter()
        call_log = CallLog()
        try:
            trace.generated = await generator.generate_chat(query, call_log, **history_kwargs(trace))
        finally:
            trace.generation_ms = elapsed_ms(started)
            record_llm_calls(trace, call_log.calls, ROUTE_TRO_CHUYEN, chi_tiet=getattr(call_log, "chi_tiet", None))
        trace.answer, trace.cited = trace.generated.text, ()
        return
    await answer_query(
        query, retrieval_service, context_builder, generator, trace, recorder, resolve_today(flags, trace), flags
    )
    set_notice(trace, flags)
    if web_gate_open(trace, flags, tim_web, query=query):
        await cong_web(query, generator, trace, tim_web, flags)
