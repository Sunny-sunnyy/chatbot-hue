"""Corpus retrieval tools, context packing, place cards, and itinerary source selection."""

import asyncio
import inspect
import os
import re
import time
from collections.abc import Sequence
from itertools import zip_longest

from core import debug_trace
from core.schema import RetrievalDependencyError, RetrievedDocument
from retrieval.full_corpus_context import (
    LICH_TRINH_TOOL_OVERHEAD,
    FullCorpusContextBuilder,
    PackedContext,
    PackedSource,
)

from llm import itinerary_v1 as lt
from llm import place_cards as thn
from llm.assistant_parts.flags import MODEL_SEARCH_LIMIT, AssistantFlags
from llm.assistant_parts.trace import AnswerTrace, elapsed_ms, vet_tool
from llm.full_corpus_prompt import (
    LICH_TRINH_LUAT,
    TIM_KHO_MO_TA,
    TOOL_DA_DU_LICH,
    TOOL_LIMIT_TEXT,
    TOOL_NO_NEW_TEXT,
    them_kiem_du_bang_chung,
)

SO_DOAN_MOI_VE = 2  # cờ `tim_theo_ve`: số đoạn đầu lấy từ lần tìm riêng của mỗi vế hỏi
TRAN_PHAN_CAU_TIM = 3  # nhiều nhất bấy nhiêu phần được tìm riêng cho một câu tìm của model
_NOI_CAU_TIM = re.compile(r"\s*;\s*|\s+và\s+|\s*\+\s*")
RETRIEVAL_BATCH_EMBED_ENV = "HUE_RETRIEVAL_BATCH_EMBED"


def _should_batch_embed(retrieval_service, batch_embed: bool | None) -> bool:
    if batch_embed is not None:
        return bool(batch_embed)
    if getattr(retrieval_service, "batch_embed", False) is True:
        return True
    return os.getenv(RETRIEVAL_BATCH_EMBED_ENV, "").strip().lower() in ("1", "true", "yes")


def _search_many_queries(retrieval_service, queries: list[str], use_batch: bool):
    search_many = retrieval_service.search_many
    if use_batch and "batch_embed" in inspect.signature(search_many).parameters:
        return search_many(queries, batch_embed=True)
    return search_many(queries)


async def _append_clause_sources(
    packed: PackedContext,
    *,
    cau_hoi: str,
    retrieval_service,
    context_builder,
    trace: AnswerTrace,
    today: str | None,
    instructions: str | None,
    by: str,
    ve_them: Sequence[str],
    first: bool,
    search_ms: float,
    context_ms: float,
    batch_embed: bool | None = None,
) -> tuple[PackedContext, int, float]:
    started = time.perf_counter()
    use_batch = _should_batch_embed(retrieval_service, batch_embed)
    search_batch = getattr(retrieval_service, "search_batch", None) if use_batch else None
    if len(ve_them) > 1 and callable(search_batch):
        theo_ve = await asyncio.to_thread(
            lambda: [r.documents[:SO_DOAN_MOI_VE] for r in search_batch(ve_them, batch_embed=True)]
        )
    else:
        theo_ve = await asyncio.to_thread(
            lambda: [retrieval_service.search(ve).documents[:SO_DOAN_MOI_VE] for ve in ve_them]
        )
    delta_search = elapsed_ms(started)
    if first:
        trace.search_ms = round(search_ms + delta_search, 1)
    else:
        trace.search_ms = round((trace.search_ms or 0) + delta_search, 1)
    # xoay vòng theo hạng: đoạn đầu của mọi vế trước rồi tới đoạn thứ hai
    ung_vien = list({doan.id: doan for hang in zip_longest(*theo_ve) for doan in hang if doan is not None}.values())
    started = time.perf_counter()
    phu = await asyncio.to_thread(
        context_builder.build,
        cau_hoi,
        ung_vien,
        today=today,
        first_id=len(trace.so_nguon) + len(packed.sources) + 1,
        prior_context="\n\n".join([*trace.context_parts, packed.text]),
        skip_ids=frozenset([*trace.seen_ids, *packed.document_ids]),
        instructions=instructions,
        history=trace.history,
        n_tool_items=2 * trace.model_searches if by == "model" else 0,
        extra_tool_tokens=LICH_TRINH_TOOL_OVERHEAD if trace.lich_offered else 0,
        max_documents=len(ung_vien),
    )
    context_ms = round(context_ms + elapsed_ms(started), 1)
    if phu.sources:
        joined = f"{packed.text}\n\n{phu.text}" if packed.text else phu.text
        packed = PackedContext(
            joined,
            packed.sources + phu.sources,
            phu.input_tokens,
            packed.document_ids + phu.document_ids,
        )
    return packed, len(phu.sources), context_ms


def _record_search_trace(
    trace: AnswerTrace,
    queries: list[str],
    by: str,
    first: bool,
    result,
    packed: PackedContext | None,
    ve_them: Sequence[str],
    n_them: int | None,
    tool_started: float,
    search_ms: float | None,
    dense_ms: float | None,
) -> None:
    entry: dict = {"name": "tim_kho", "ms": elapsed_ms(tool_started)}
    if not first or by == "model" or len(queries) > 1:
        entry.update(by=by, n_queries=len(queries), n_new=None if packed is None else len(packed.sources))
    if ve_them:
        entry.update(n_ve=len(ve_them), n_them_ve=n_them)
    trace.tools.append(entry)
    trace.vet.setdefault("tim", []).append(
        debug_trace.record_search_trace(
            queries,
            by,
            None if result is None else result.documents,
            packed,
            retrieval_trace=None if result is None else getattr(result, "trace", None),
            search_ms=search_ms,
            dense_ms=dense_ms,
        )
    )
    if packed is None:
        ket_qua_tk = "lỗi"
    elif packed.sources:
        n_sources = len(packed.sources)
        hien = min(n_sources, 8)
        nhan_hien = f" (hiện {hien}/{n_sources})" if n_sources > hien else ""
        ket_qua_tk = (
            f"{n_sources} đoạn mới{nhan_hien}: "
            + " | ".join(f"[{s.id}] {s.title}" for s in packed.sources[:hien])
        )
    else:
        ket_qua_tk = "0 đoạn mới"
    vet_tool(
        trace,
        "tim_kho",
        by=by,
        tham_so={"by": by, "queries": list(queries), **({"ve_them": list(ve_them)} if ve_them else {})},
        ket_qua=ket_qua_tk,
        ms=entry["ms"],
    )


async def search_into_trace(
    queries: list[str],
    *,
    cau_hoi: str,
    retrieval_service,
    context_builder,
    trace: AnswerTrace,
    today: str | None = None,
    instructions: str | None = None,
    by: str = "code",
    ve_them: Sequence[str] = (),
    batch_embed: bool | None = None,
) -> PackedContext:
    """Một lần tìm của lượt: tìm `queries` → dựng ngữ cảnh → nối sổ nguồn."""
    tool_started = time.perf_counter()
    first = trace.packed is None
    packed = result = None
    n_them = None
    search_ms = dense_ms = None
    use_batch = _should_batch_embed(retrieval_service, batch_embed)
    try:
        started = time.perf_counter()
        if len(queries) == 1:
            result = await asyncio.to_thread(retrieval_service.search, queries[0])
        else:
            result = await asyncio.to_thread(_search_many_queries, retrieval_service, queries, use_batch)
        search_ms = elapsed_ms(started)
        raw_dense = result.trace.timings_ms.get("dense_ms")
        dense_ms = None if raw_dense is None else round(raw_dense, 1)
        raw_rerank = result.trace.timings_ms.get("rerank_ms")
        rerank_ms = None if raw_rerank is None else round(raw_rerank, 1)
        raw_applied = (getattr(result.trace, "counts", None) or {}).get("rerank_applied")
        rerank_applied = (
            bool(raw_applied) if raw_applied is not None else (getattr(result.trace, "rerank_status", None) == "ok")
        )
        n_in = len(result.documents)
        if first:
            trace.documents, trace.search_ms, trace.dense_ms = result.documents, search_ms, dense_ms
            trace.rerank_ms, trace.rerank_applied = rerank_ms, rerank_applied
            trace.n_docs_in = n_in
        else:
            trace.search_ms = round((trace.search_ms or 0) + search_ms, 1)
            trace.dense_ms = None if dense_ms is None else round((trace.dense_ms or 0) + dense_ms, 1)
            if rerank_ms is not None:
                trace.rerank_ms = round((trace.rerank_ms or 0.0) + rerank_ms, 1)
            trace.rerank_applied = bool(trace.rerank_applied) or rerank_applied
            trace.n_docs_in = (trace.n_docs_in or 0) + n_in

        started = time.perf_counter()
        packed = await asyncio.to_thread(
            context_builder.build,
            cau_hoi,
            result.documents,
            today=today,
            first_id=len(trace.so_nguon) + 1,
            prior_context="\n\n".join(trace.context_parts),
            skip_ids=frozenset(trace.seen_ids),
            instructions=instructions,
            history=trace.history,
            n_tool_items=2 * trace.model_searches if by == "model" else 0,
            extra_tool_tokens=LICH_TRINH_TOOL_OVERHEAD if trace.lich_offered else 0,
        )
        context_ms = elapsed_ms(started)
        if ve_them and (packed.sources if first else by == "model"):
            packed, n_them, context_ms = await _append_clause_sources(
                packed,
                cau_hoi=cau_hoi,
                retrieval_service=retrieval_service,
                context_builder=context_builder,
                trace=trace,
                today=today,
                instructions=instructions,
                by=by,
                ve_them=ve_them,
                first=first,
                search_ms=search_ms,
                context_ms=context_ms,
                batch_embed=batch_embed,
            )
        if first:
            trace.packed, trace.context_ms = packed, context_ms
        else:
            trace.context_ms = round((trace.context_ms or 0) + context_ms, 1)
        trace.so_nguon.extend(packed.sources)
        trace.context_parts.append(packed.text)
        trace.seen_ids.extend(packed.document_ids)
        return packed
    finally:
        _record_search_trace(
            trace, queries, by, first, result, packed, ve_them, n_them, tool_started, search_ms, dense_ms
        )


async def tim_kho(
    cau_tim: str,
    *,
    retrieval_service,
    context_builder,
    trace: AnswerTrace,
    today: str | None = None,
    cau_hoi: str | None = None,
) -> None:
    """Công cụ tìm kho: tìm `cau_tim` → dựng ngữ cảnh, ghi vào `trace` + sổ nguồn."""
    await search_into_trace(
        [cau_tim],
        cau_hoi=cau_tim if cau_hoi is None else cau_hoi,
        retrieval_service=retrieval_service,
        context_builder=context_builder,
        trace=trace,
        today=today,
    )


def cac_phan_cau_tim(cau_tim: str) -> tuple[str, ...]:
    """Cờ `tach_cau_tim_model`: các phần của một câu tìm GỘP do model viết."""
    phan = list(dict.fromkeys(p.strip() for p in _NOI_CAU_TIM.split(cau_tim) if len(p.strip()) >= 6))
    return tuple(phan[:TRAN_PHAN_CAU_TIM]) if len(phan) >= 2 else ()


def the_noi_sau_tim(trace: AnswerTrace, flags: AssistantFlags, query: str) -> str:
    """Công tắc `the_noi`: đăng thẻ của các nơi vừa có tên trong ngữ cảnh thành nguồn của sổ nguồn."""
    if not (flags.the_noi and flags.the_noi_bang is not None and thn.HOI_HEP.search(query)):
        return ""
    bang = flags.the_noi_bang
    noi, ve = thn.the_moi(
        bang,
        "\n\n".join(trace.context_parts),
        frozenset(src.source for src in trace.so_nguon),
        thn.TRAN_THE - len(trace.the_noi),
    )
    nguon = [(n.ten, (thn.MUC_THE,), n.dong, n.rel) for n in noi if n.dong]
    if ve:
        nguon.append((bang.ve_tieu_de, (thn.MUC_VE,), (bang.ve_dau, *ve), bang.ve_rel))
    if not nguon:
        return ""
    dau = len(trace.so_nguon) + 1
    the = [
        PackedSource(id=dau + i, title=ten, heading_path=muc, excerpts=dong, source=rel)
        for i, (ten, muc, dong, rel) in enumerate(nguon)
    ]
    trace.so_nguon.extend(the)
    trace.the_noi.extend(n.ten for n in noi)
    trace.muc_luc_bai.update({src.id: (n.bai,) for src, n in zip(the, (n for n in noi if n.dong))})
    chu = "\n\n".join(FullCorpusContextBuilder.format_block(src) for src in the)
    trace.context_parts.append(chu)
    return chu


def tool_for_turn(
    query: str,
    retrieval_service,
    context_builder,
    trace: AnswerTrace,
    today: str | None,
    instructions: str,
    search_limit: int = MODEL_SEARCH_LIMIT,
    tach_cau_tim: bool = False,
    the_noi_fn=None,
):
    """Hàm `tim_kho` của **một lượt** cho trợ lý có công cụ (B2 D5)."""

    async def tim_kho(cau_tim: str) -> str:
        """Tìm thêm Bằng chứng trong kho tri thức Huế bằng một câu tìm đứng một mình.

        Args:
            cau_tim: câu tìm đứng một mình cho phần thông tin còn thiếu.
        """
        trace.model_searches += 1
        trace.model_queries.append(cau_tim)
        if trace.lich is not None:
            trace.tools.append(
                {"name": "tim_kho", "ms": 0.0, "by": "model", "n_queries": 0, "n_new": 0, "sau_lich": True}
            )
            vet_tool(
                trace,
                "tim_kho",
                by="model",
                tham_so={"by": "model", "cau_tim": cau_tim},
                ket_qua="sau_lich (bỏ qua)",
                ms=0.0,
            )
            return TOOL_DA_DU_LICH
        if trace.model_searches > search_limit:
            trace.tools.append(
                {"name": "tim_kho", "ms": 0.0, "by": "model", "n_queries": 0, "n_new": 0, "het_luot": True}
            )
            vet_tool(
                trace,
                "tim_kho",
                by="model",
                tham_so={"by": "model", "cau_tim": cau_tim},
                ket_qua="het_luot",
                ms=0.0,
            )
            return TOOL_LIMIT_TEXT
        try:
            phan = cac_phan_cau_tim(cau_tim) if tach_cau_tim else ()
            packed = await search_into_trace(
                [cau_tim],
                cau_hoi=query,
                retrieval_service=retrieval_service,
                context_builder=context_builder,
                trace=trace,
                today=today,
                instructions=instructions,
                by="model",
                **({"ve_them": phan} if phan else {}),
            )
        except RetrievalDependencyError as exc:
            trace.tool_error = exc
            raise
        the = the_noi_fn() if the_noi_fn is not None else ""
        if the:
            return f"{packed.text}\n\n{the}" if packed.text else the
        return packed.text or TOOL_NO_NEW_TEXT

    tim_kho.__doc__ = f"{TIM_KHO_MO_TA}\n\nArgs:\n    cau_tim: câu tìm đứng một mình cho phần thông tin còn thiếu.\n"
    return tim_kho


def the_noi_kwargs(trace: AnswerTrace, flags: AssistantFlags, query: str) -> dict:
    """Tham số thêm cho `tool_for_turn` — chỉ truyền khi công tắc `the_noi` mở."""
    return {"the_noi_fn": lambda: the_noi_sau_tim(trace, flags, query)} if flags.the_noi else {}


def bai_da_tim(trace: AnswerTrace) -> list[dict]:
    """Các BÀI kho đã có đoạn thật trong sổ nguồn của lượt (không tính thẻ nơi, mục lục, công cụ code dựng)."""
    bai = {}
    for src in trace.so_nguon:
        if src.source.endswith(".md") and src.heading_path not in ((thn.MUC_THE,), (thn.MUC_VE,)):
            bai.setdefault(src.source, src.title)
    return [{"title": ten, "source": rel} for rel, ten in bai.items()]


TOOLS = {"tim_kho": tim_kho}


def assistant_instructions(
    generator,
    trace: AnswerTrace,
    nhieu_y: bool = False,
    kiem_du_bang_chung: bool = False,
) -> str:
    """Lời dặn trợ lý thật sự gửi ở lượt này (để đếm ngân sách đúng chuỗi gửi)."""
    if nhieu_y:
        ag = generator.assistant_history_agent_nhieu_y if trace.history else generator.assistant_agent_nhieu_y
        if getattr(ag, "instructions", None) is not None:
            loi_dan = ag.instructions
        else:
            loi_dan = generator.assistant_instructions_for(trace.history, nhieu_y=True)
    else:
        loi_dan = (
            generator.assistant_instructions_for(trace.history)
            if trace.history
            else generator.assistant_instructions
        )
    return them_kiem_du_bang_chung(loi_dan) if kiem_du_bang_chung else loi_dan


def do_dai_bang_chung(doc: RetrievedDocument) -> int:
    """Số ký tự bằng chứng của một đoạn (`evidence_parts`)."""
    return sum(
        len(part["text"].strip())
        for part in doc.metadata.get("evidence_parts") or []
        if isinstance(part, dict) and isinstance(part.get("text"), str)
    )


async def _chon_doan_cho_diem(
    retrieval_service,
    cau: str,
    source: str,
    chua: str | None = None,
) -> RetrievedDocument | None:
    result = await asyncio.to_thread(retrieval_service.search, cau)
    cung_file = [
        d for d in result.documents[:10] if d.metadata.get("source") == source and (chua is None or chua in d.text)
    ]
    return max(cung_file, key=do_dai_bang_chung, default=None)


async def _doan_mo_ta(retrieval_service, d: dict, tim_mo_ta: str) -> RetrievedDocument | None:
    result = await asyncio.to_thread(retrieval_service.search, f"{d['ten']} {tim_mo_ta}")
    ten = [lt.chuan_ten(t) for t in (d["ten"], *d["ten_khac"])]
    return next(
        (
            x
            for x in result.documents[:10]
            if x.metadata.get("source") == d["nguon"] and any(t in lt.chuan_ten(x.text) for t in ten)
        ),
        None,
    )


async def _thu_thap_doan_lich(
    bang,
    khung: dict,
    retrieval_service,
    da_co: dict[str, int],
    tim_mo_ta: str | None,
    doan_chon: dict | None,
    lay_ve: bool,
) -> tuple[dict[str, int], dict[str, list[str]], list[RetrievedDocument], RetrievedDocument | None]:
    cho: dict[str, list[str]] = {}
    moi: list[RetrievedDocument] = []
    nguon: dict[str, int] = {}
    for id_ in dict.fromkeys(lt.diem_trong_khung(khung)):
        d = bang.theo_id[id_]
        doc = (
            (doan_chon or {}).get(id_)
            or (await _doan_mo_ta(retrieval_service, d, tim_mo_ta) if tim_mo_ta else None)
            or await _chon_doan_cho_diem(retrieval_service, d["ten"], d["nguon"])
        )
        if doc is None:
            lt.bo_diem(khung, id_, d["ten"], "khong_co_doan_nguon")
        elif doc.id in da_co:
            nguon[id_] = da_co[doc.id]
        else:
            if doc.id not in cho:
                moi.append(doc)
            cho.setdefault(doc.id, []).append(id_)
    ve = None
    if lay_ve and any(bang.theo_id[i]["quan_the"] for i in lt.diem_trong_khung(khung)):
        ve = await _chon_doan_cho_diem(retrieval_service, lt.VE_CAU_TIM, lt.VE_NGUON, chua="17h30")
        if ve is not None and ve.id not in da_co and ve.id not in cho:
            moi.append(ve)
    return nguon, cho, moi, ve


async def lay_nguon_lich(
    bang,
    khung: dict,
    query: str,
    retrieval_service,
    context_builder,
    trace: AnswerTrace,
    today: str | None,
    instructions: str | None,
    nhap: str | None = None,
    lay_ve: bool = True,
    max_doan: int | None = None,
    tim_mo_ta: str | None = None,
    doan_chon: dict | None = None,
):
    """D6: mỗi điểm trong khung — chọn 1 đoạn kho đúng file nguồn, dựng ngữ cảnh nối sổ nguồn."""
    da_co = {doc_id: i + 1 for i, doc_id in enumerate(trace.seen_ids)}
    try:
        nguon, cho, moi, ve = await _thu_thap_doan_lich(
            bang, khung, retrieval_service, da_co, tim_mo_ta, doan_chon, lay_ve
        )
        if nhap is None:
            nhap = lt.khung_chu(bang, khung, dict.fromkeys(lt.diem_trong_khung(khung), 0), LICH_TRINH_LUAT, 0)
        packed = await asyncio.to_thread(
            context_builder.build,
            query,
            moi,
            today=today,
            first_id=len(trace.so_nguon) + 1,
            prior_context="\n\n".join([*trace.context_parts, nhap]),
            skip_ids=frozenset(trace.seen_ids),
            instructions=instructions,
            history=trace.history,
            n_tool_items=2 * (trace.model_searches + 1),
            extra_tool_tokens=LICH_TRINH_TOOL_OVERHEAD,
            max_documents=max_doan,
        )
    except RetrievalDependencyError as exc:
        trace.tool_error = exc
        raise
    so = dict(zip(packed.document_ids, (src.id for src in packed.sources)))
    for doc_id, ids in cho.items():
        if doc_id in so:
            for id_ in ids:
                nguon[id_] = so[doc_id]
    while khung["ngay"] and any(i not in nguon for i in lt.diem_trong_khung(khung)):
        lt.cat_ngay_cuoi(khung)
    nguon = {i: nguon[i] for i in lt.diem_trong_khung(khung)}
    nguon_ve = None if ve is None else (da_co.get(ve.id) or so.get(ve.id))
    trace.so_nguon.extend(packed.sources)
    trace.context_parts.append(packed.text)
    trace.seen_ids.extend(packed.document_ids)
    return packed, nguon, nguon_ve
