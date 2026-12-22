"""Parallel routing, parallel schedule edit cancellation, and answer-memory stream retry."""

import asyncio
import contextlib
import dataclasses
import os
import sys

import anyio

from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.planning_flow import (
    co_the_thu_lap_lich,
    merge_spec,
    thu_lap_lich_tu_do,
    thu_thoat_som_dat_cho,
    thu_thoat_som_thao_tac_lich,
    thu_thoat_som_xuat_lich,
)
from llm.assistant_parts.postprocess import giu_dau_bao_lu, set_notice
from llm.assistant_parts.rewrite import pick_route
from llm.assistant_parts.streaming import answer_turn_stream
from llm.assistant_parts.trace import (
    ROUTE_INPUTS,
    ROUTE_TRO_LY_HUE,
    TEN_CHAY_LAI,
    AnswerTrace,
)
from llm.assistant_parts.web_gate import WebPrefetch, nen_early_exit_luu_tru, nen_prefetch_web, web_stream
from llm.freeform_planning import doc_so_ngay_tiep
from llm.pricing import cost_usd

_SPEC_END = object()
WEB_SPECULATIVE_ENV = "HUE_WEB_SPECULATIVE"
WEB_EARLY_EXIT_LUU_TRU_ENV = "HUE_WEB_EARLY_EXIT_LUU_TRU"


def _env_flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes")


def _prepare_web_opt(
    query: str,
    trace: AnswerTrace,
    flags: AssistantFlags,
    tim_web,
    speculative_web: bool | None,
    early_exit_luu_tru: bool | None,
) -> tuple[AssistantFlags, WebPrefetch | None]:
    use_spec = _env_flag(WEB_SPECULATIVE_ENV) if speculative_web is None else bool(speculative_web)
    use_early = _env_flag(WEB_EARLY_EXIT_LUU_TRU_ENV) if early_exit_luu_tru is None else bool(early_exit_luu_tru)
    prefetch = (
        WebPrefetch.bat_dau(query, tim_web)
        if use_spec and tim_web is not None and nen_prefetch_web(query, trace, flags)
        else None
    )
    run_flags = flags
    if use_early and tim_web is not None and flags.so_lan_tim_kho > 0 and nen_early_exit_luu_tru(query, trace, flags):
        run_flags = dataclasses.replace(flags, so_lan_tim_kho=0)
        trace.vet["web_early_exit_luu_tru"] = True
    return run_flags, prefetch


async def _cleanup_prefetch(prefetch: WebPrefetch | None, trace: AnswerTrace) -> None:
    if prefetch is None:
        return
    if prefetch.da_dung:
        trace.vet["web_prefetch_hit"] = prefetch.da_dung
    with anyio.CancelScope(shield=True):
        await prefetch.huy()


def _merge_retry_trace(
    trace: AnswerTrace,
    lai: AnswerTrace,
    giu_cua_luot: tuple[str, ...],
    khan_cap_lan_dau: str | None,
    vet_sua,
    vet_lists: dict[str, list],
    ctx_lan_dau: dict | None,
    goi_lan_dau: list,
    loi_lan_dau: str,
    flags: AssistantFlags,
) -> None:
    for item in dataclasses.fields(AnswerTrace):
        if item.name not in (*ROUTE_INPUTS, "lich_su_khong_dap", *giu_cua_luot):
            setattr(trace, item.name, getattr(lai, item.name))
    if khan_cap_lan_dau is not None:
        trace.emergency_by = trace.emergency_by or khan_cap_lan_dau
        if trace.nho_len_lich:
            trace.nho_len_lich = False
            set_notice(trace, flags)
    if vet_sua is not None:
        trace.vet = {**trace.vet, "sua": vet_sua}
    for k, prev in vet_lists.items():
        if prev or trace.vet.get(k):
            trace.vet[k] = prev + list(trace.vet.get(k) or ())
    if ctx_lan_dau is not None:
        trace.thoi_tiet_ctx = {**ctx_lan_dau, **(trace.thoi_tiet_ctx or {}), "bao_lu_model": True}
    trace.llm_calls = goi_lan_dau + list(lai.llm_calls)
    trace.tools = [*trace.tools, {"name": TEN_CHAY_LAI, "ms": 0.0, "loi_lan_dau": loi_lan_dau}]


def _resolve_answer_core():
    mod = sys.modules.get("llm.assistant")
    return getattr(mod, "_answer_core", answer_core) if mod is not None else answer_core


async def answer_turn_stream_parallel(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    recorder=None,
    tim_web=None,
):
    """Đường stream + một lần chạy lại hẹp khi trượt kiểm do `nho_cau_tra_loi`."""
    khong_dap = trace.lich_su_khong_dap
    async with contextlib.aclosing(
        luot_stream(
            query, retrieval_service, context_builder, generator, trace, flags, recorder, tim_web
        )
    ) as events:
        async for event in events:
            yield event
    if khong_dap is None or trace.citation_error is None or trace.fixed_outcome is not None:
        return
    co_lich = trace.lich_luu is not None
    can_retry_with_plan = (
        flags.nho_dap_cuoc_co_lich and trace.sua_chon is None and not (trace.sua or {}).get("n_hanh_dong")
    )
    if co_lich and not can_retry_with_plan:
        return
    khan_cap_lan_dau = trace.emergency_by
    lai = AnswerTrace(**{name: getattr(trace, name) for name in ROUTE_INPUTS})
    lai.history = khong_dap
    lai.emergency_by = khan_cap_lan_dau
    if co_lich and flags.lich_vao_hoi_thuong:
        lai.lich_luu = trace.lich_luu
        lai.lich_sua_gan_nhat = trace.lich_sua_gan_nhat
    chay_lai = _resolve_answer_core() if co_lich else luot_stream
    giu_cua_luot = ("sua", "lich_luu", "lich_sua_gan_nhat", "sua_chon") if co_lich else ()
    vet_sua = trace.vet.get("sua") if co_lich else None
    ctx_lan_dau = trace.thoi_tiet_ctx if (trace.thoi_tiet_ctx or {}).get("bao_lu_model") else None
    lai.bao_lu_lan_dau = ctx_lan_dau is not None
    goi_lan_dau = list(trace.llm_calls)
    loi_lan_dau = str(trace.citation_error).split(":", 1)[0]
    vet_lists = {k: list(trace.vet.get(k) or ()) for k in ("llm_calls", "tim", "tools")}
    yield "thay_chu", ""
    try:
        async with contextlib.aclosing(
            chay_lai(
                query, retrieval_service, context_builder, generator, lai, flags, recorder, tim_web
            )
        ) as events:
            async for event in events:
                yield event
    finally:
        _merge_retry_trace(
            trace, lai, giu_cua_luot, khan_cap_lan_dau, vet_sua, vet_lists,
            ctx_lan_dau, goi_lan_dau, loi_lan_dau, flags,
        )


async def luot_stream(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    recorder=None,
    tim_web=None,
):
    """Nhánh lập lịch tự do / sửa lịch song song / `answer_core`."""
    if co_the_thu_lap_lich(query, trace, flags):
        need_routing = not (trace.nhap_lap_lich_truoc is not None and doc_so_ngay_tiep(query) is not None)
        if need_routing and generator is not None:
            yield "status", {"stage": "routing"}
        if await thu_lap_lich_tu_do(query, generator, trace, flags):
            return
    if thu_thoat_som_xuat_lich(query, trace) or thu_thoat_som_thao_tac_lich(query, trace):
        yield "delta", trace.answer
        return
    if flags.sua_lich_v2 and trace.lich_luu is not None and not trace.bieu_mau and generator is not None:
        async with contextlib.aclosing(
            sua_song_song(
                query, retrieval_service, context_builder, generator, trace, flags, recorder, tim_web
            )
        ) as events:
            async for event in events:
                yield event
        return
    async with contextlib.aclosing(
        _resolve_answer_core()(
            query, retrieval_service, context_builder, generator, trace, flags, recorder, tim_web
        )
    ) as events:
        async for event in events:
            yield event


def _merge_sua_phu(trace: AnswerTrace, phu: AnswerTrace, sua, goi_truoc: list, khan_cap: bool) -> None:
    for item in dataclasses.fields(AnswerTrace):
        if item.name not in ("llm_calls", "sua", "lich_luu", "lich_sua_gan_nhat", "sua_chon", "vet"):
            setattr(trace, item.name, getattr(phu, item.name))
    vet_truoc = dict(trace.vet)
    trace.vet = {**phu.vet, **trace.vet}
    for k in ("llm_calls", "tools"):
        if k in vet_truoc and k in phu.vet:
            trace.vet[k] = vet_truoc[k] + phu.vet[k]
    trace.llm_calls = goi_truoc + phu.llm_calls
    trace.sua = {**(sua or {}), "khan_cap": khan_cap} if sua is not None or khan_cap else None


async def _huy_task(viec: asyncio.Task) -> None:
    if not viec.done():
        viec.cancel()
    with anyio.CancelScope(shield=True):
        await asyncio.gather(viec, return_exceptions=True)


async def _cho_dinh_tuyen(flags: AssistantFlags, phu: AnswerTrace, viec: asyncio.Task) -> None:
    while flags.router and phu.routing_ms is None and not viec.done():
        await asyncio.sleep(0.03)


def _spawn_normal_branch(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    phu: AnswerTrace,
    flags: AssistantFlags,
    recorder,
    tim_web,
    da_quyet: asyncio.Event,
    hang: asyncio.Queue,
) -> asyncio.Task:
    async def tim_web_cho(cau: str):
        await da_quyet.wait()
        return await tim_web(cau)

    async def chay_thuong() -> None:
        try:
            async with contextlib.aclosing(
                _resolve_answer_core()(
                    query, retrieval_service, context_builder, generator, phu, flags, recorder,
                    tim_web_cho if tim_web is not None else None,
                )
            ) as events:
                async for event in events:
                    hang.put_nowait(("su_kien", event))
            hang.put_nowait(("xong", None))
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            hang.put_nowait(("loi", exc))

    return asyncio.create_task(chay_thuong())


async def sua_song_song(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    recorder=None,
    tim_web=None,
):
    """Sửa lịch bản 2: chạy hiểu ý sửa lịch song song với đường trả lời thường."""
    from llm import planning_service

    if trace.sua_chon is not None:
        kq = await planning_service.hieu_va_ap(query, generator, trace, flags)
        yield "status", {"stage": "sua_lich"}
        async with contextlib.aclosing(
            planning_service.stream_sua(
                query, retrieval_service, context_builder, generator, trace, flags, kq
            )
        ) as events:
            async for event in events:
                yield event
        set_notice(trace, flags)
        return
    phu = AnswerTrace(**{k: getattr(trace, k) for k in ROUTE_INPUTS})
    if flags.lich_vao_hoi_thuong:
        phu.lich_luu = trace.lich_luu
        phu.lich_sua_gan_nhat = trace.lich_sua_gan_nhat
    hang: asyncio.Queue = asyncio.Queue()
    da_quyet = asyncio.Event()
    viec = _spawn_normal_branch(
        query, retrieval_service, context_builder, generator, phu, flags, recorder, tim_web, da_quyet, hang
    )
    try:
        kq, _ = await asyncio.gather(
            planning_service.hieu_va_ap(query, generator, trace, flags),
            _cho_dinh_tuyen(flags, phu, viec),
        )
    except BaseException:
        await _huy_task(viec)
        raise
    khan_cap = phu.emergency_by == "router"
    if kq is not None and not khan_cap:
        await _huy_task(viec)
        trace.llm_calls += phu.llm_calls
        yield "status", {"stage": "sua_lich"}
        async with contextlib.aclosing(
            planning_service.stream_sua(
                query, retrieval_service, context_builder, generator, trace, flags, kq
            )
        ) as events:
            async for event in events:
                yield event
        giu_dau_bao_lu(trace, phu)
        set_notice(trace, flags)
        return
    da_quyet.set()
    sua, goi_truoc = trace.sua, list(trace.llm_calls)
    try:
        while True:
            loai, x = await hang.get()
            if loai == "xong":
                break
            if loai == "loi":
                raise x
            yield x
    finally:
        await _huy_task(viec)
        _merge_sua_phu(trace, phu, sua, goi_truoc, khan_cap)


async def _cancel_spec_task(
    task: asyncio.Task,
    keep: bool,
    merged: bool,
    trace,
    spec,
    recorder,
    flags,
    generator,
    finished_before_route: bool,
) -> None:
    if not task.done():
        task.cancel()
    with anyio.CancelScope(shield=True):
        await asyncio.gather(task, return_exceptions=True)
    if keep and not merged:
        merge_spec(trace, spec, recorder, flags)
    elif not keep:
        usd = sum(call["usd"] for call in spec.llm_calls)
        trace.n_tra_loi_bo, trace.bo_huy_giua = 1, not finished_before_route
        if trace.bo_huy_giua and spec.generation_ms is not None and spec.packed is not None:
            usd += cost_usd(spec.packed.input_tokens, 0, provider=getattr(generator, "provider", "openai"))
        trace.usd_bo = usd


async def _run_parallel_core(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    run_flags: AssistantFlags,
    recorder,
    tim_web,
    prefetch: WebPrefetch | None,
):
    without_router = dataclasses.replace(run_flags, router=False, tra_web=False)
    spec = AnswerTrace(**{name: getattr(trace, name) for name in ROUTE_INPUTS})
    if flags.lich_vao_hoi_thuong:
        spec.lich_luu = trace.lich_luu
        spec.lich_sua_gan_nhat = trace.lich_sua_gan_nhat
    queue: asyncio.Queue = asyncio.Queue()

    async def run_spec() -> None:
        try:
            async with contextlib.aclosing(
                answer_turn_stream(
                    query, retrieval_service, context_builder, generator, spec, without_router
                )
            ) as events:
                async for event in events:
                    queue.put_nowait(event)
        finally:
            queue.put_nowait(_SPEC_END)

    yield "status", {"stage": "routing"}
    task = asyncio.create_task(run_spec())
    keep = merged = False
    finished_before_route = False
    try:
        await pick_route(query, generator, trace, flags)
        keep = trace.route == ROUTE_TRO_LY_HUE and trace.fixed_outcome is None
        if keep:
            while (event := await queue.get()) is not _SPEC_END:
                yield event
            await task
            merge_spec(trace, spec, recorder, flags)
            merged = True
            web_fn = prefetch.tim_web if prefetch is not None else tim_web
            async with contextlib.aclosing(web_stream(query, generator, trace, flags, web_fn)) as events:
                async for event in events:
                    yield event
            return
        finished_before_route = task.done()
        task.cancel()
        trace.vet.pop("web_early_exit_luu_tru", None)
        await _cleanup_prefetch(prefetch, trace)
        if trace.fixed_outcome is not None:
            yield "delta", trace.answer
            return
        fallback_flags = dataclasses.replace(flags, router=False, tra_web=False)
        async with contextlib.aclosing(
            answer_turn_stream(
                query, retrieval_service, context_builder, generator, trace, fallback_flags, recorder, tim_web
            )
        ) as events:
            async for event in events:
                yield event
    finally:
        await _cancel_spec_task(task, keep, merged, trace, spec, recorder, flags, generator, finished_before_route)


async def answer_core(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    recorder=None,
    tim_web=None,
    *,
    speculative_web: bool | None = None,
    early_exit_luu_tru: bool | None = None,
):
    """Đường trả lời thường (có hoặc không chạy song song định tuyến)."""
    if thu_thoat_som_dat_cho(query, trace, flags):
        yield "delta", trace.answer
        return
    run_flags, prefetch = _prepare_web_opt(query, trace, flags, tim_web, speculative_web, early_exit_luu_tru)
    early_exit_applied = run_flags is not flags
    web_fn = prefetch.tim_web if prefetch is not None else tim_web
    no_parallel = trace.bieu_mau or not (
        flags.song_song_tra_loi and flags.router and generator is not None and flags.lan_tim_dau == "v0"
    )
    try:
        if no_parallel:
            async with contextlib.aclosing(
                answer_turn_stream(
                    query, retrieval_service, context_builder, generator, trace, run_flags, recorder, web_fn
                )
            ) as events:
                async for event in events:
                    yield event
            return
        async with contextlib.aclosing(
            _run_parallel_core(
                query, retrieval_service, context_builder, generator,
                trace, flags, run_flags, recorder, tim_web, prefetch,
            )
        ) as events:
            async for event in events:
                yield event
    finally:
        if early_exit_applied and (trace.route != ROUTE_TRO_LY_HUE or trace.fixed_outcome is not None):
            trace.vet.pop("web_early_exit_luu_tru", None)
        await _cleanup_prefetch(prefetch, trace)
