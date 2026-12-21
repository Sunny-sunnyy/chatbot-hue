"""Pre-model preparation, routing, rewrite recovery loops, and citation repair."""

import re
import sys
import time
import unicodedata
from collections.abc import Sequence

from core.schema import CitationIntegrityError, GenerationError, GeneratorNotReadyError
from retrieval.full_corpus_context import FullCorpusContextBuilder, PackedSource

from llm import distances as kc
from llm import events_by_date as sk
from llm import itinerary_v2 as lt2
from llm import lodging_recommendations as gylt
from llm import lunar_calendar as nl
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.postprocess import (
    dat_tu_choi_max_turns,
    finish_generated,
    khop_luoi_cuoi,
    kiem_tra_luu_tru,
    noi_that_lam_thay,
    thoi_tiet_cuoi,
)
from llm.assistant_parts.retrieval_tools import (
    assistant_instructions,
    search_into_trace,
    the_noi_sau_tim,
)
from llm.assistant_parts.tools_place import (
    nguon_khoang_cach_san,
    nguon_lich_san,
    nguon_su_kien,
)
from llm.assistant_parts.trace import (
    ROUTE_KHAN_CAP,
    ROUTE_NGOAI_PHAM_VI,
    ROUTE_TRO_LY_HUE,
    TEN_CUU_MAX_TURNS,
    TEN_VIET_LAI,
    TEN_VIET_LAI_CAU,
    AnswerTrace,
    check_citations,
    elapsed_ms,
    history_kwargs,
    la_luot_nguy_hiem_bao_lu,
    record_llm_calls,
    set_fixed,
)
from llm.assistant_parts.web_gate import _NGAN_SACH_LUU_TRU, cac_ve_tim
from llm.citations import check_sentence_citations, citefix_answer, select_cited_sources
from llm.delegated_action_guard import nho_lam_thay
from llm.freeform_planning import so_y, so_y_gpt6
from llm.full_corpus_prompt import (
    EMERGENCY_ANSWER,
    INSUFFICIENT_ANSWER,
    OUT_OF_SCOPE_ANSWER,
    REFUSAL_ANSWERS,
    VIET_LAI_NHIEU_Y_TEXT,
    build_assistant_input,
)
from llm.generator_openai_full_corpus import CallLog
from llm.listing_intents import xin_danh_sach
from llm.planning_redirect import nho_len_lich

LOI_KHONG_MA_NGUON = "Grounded answer has no citation"
LOI_KHONG_VIET_LAI = (
    "itinerary check failed",
    "weather numbers without source",
    "distance numbers without source",
)


async def prepare_answer(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    recorder=None,
    today: str | None = None,
    instructions: str | None = None,
    ve_them: Sequence[str] = (),
) -> None:
    """Phần trước model của tuyến `tro_ly_hue`: lần tìm đầu của code → ngữ cảnh."""
    await search_into_trace(
        trace.cau_tim or [trace.search_query or query],
        cau_hoi=query,
        retrieval_service=retrieval_service,
        context_builder=context_builder,
        trace=trace,
        today=today,
        instructions=instructions,
        ve_them=ve_them,
    )
    if recorder:
        recorder.record_packed_context(trace.packed)

    if not trace.packed.sources:
        if recorder:
            recorder.record_fallback()
        trace.answer = INSUFFICIENT_ANSWER
        trace.fixed_outcome = "refusal_no_sources"
        return

    if generator is None:
        raise GeneratorNotReadyError("generator is not ready")


def chan_doan_viet_lai(citation_error: CitationIntegrityError | None, n_nguon: int) -> str | None:
    """Actionable feedback 1 dòng khi bản nháp trước trượt kiểm citation."""
    if citation_error is None:
        return None
    msg = str(citation_error)
    if msg.startswith(LOI_KHONG_MA_NGUON):
        return (
            "Lưu ý sửa lỗi (bản nháp trước trượt kiểm: chưa gắn mã nguồn [n]): mọi nhận định lấy từ Bằng chứng "
            f"trên PHẢI gắn đúng mã [1]..[{n_nguon}] ngay sau câu; nếu Bằng chứng không đủ thì trả đúng câu "
            "không đủ thông tin (không viết thêm câu giải thích không nguồn)."
        )
    if msg == "lodging availability without source":
        return (
            "Lưu ý sửa lỗi (bản nháp trước trượt kiểm tình trạng phòng): không khẳng định tình trạng còn/hết phòng, "
            "chỉ nêu gợi ý theo vị trí và hạng sao, kết thúc bằng nguyên câu 'Hãy xem giá và phòng còn trống trên "
            "trang đặt phòng.' và không nêu mức giá phòng."
        )
    if msg == "lodging price without source":
        return (
            "Lưu ý sửa lỗi (bản nháp trước trượt kiểm giá phòng): không nêu mức giá phòng không có trong Bằng chứng."
        )
    if msg == "Fallback answer must not contain citations":
        return (
            "Lưu ý sửa lỗi (bản nháp trước trộn lẫn câu từ chối khuôn với phần đã có mã nguồn [n]): "
            "NẾU đã có thông tin trả lời được từ Bằng chứng thì BỎ HẲN câu 'Tôi không tìm thấy đủ thông tin trong "
            "nguồn dữ liệu để trả lời câu hỏi này.', chỉ giữ phần đã có kèm [n] và dùng 'Tư liệu chưa có thông tin "
            "về: ...' (hoặc nói thẳng năng lực trợ lý) cho ý thiếu; NGƯỢC LẠI nếu không ý nào trả lời được thì chỉ "
            "xuất duy nhất câu từ chối khuôn, không kèm bất kỳ chữ hay [n] nào khác."
        )
    return (
        f"Lưu ý sửa lỗi (bản nháp trước trượt kiểm: {citation_error}): chỉ dùng mã [1]..[{n_nguon}] có trong "
        "Bằng chứng trên; nếu trả câu không đủ thông tin thì không gắn mã nguồn nào."
    )


async def goi_viet_lai(
    query: str,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    today: str | None,
    call_log: CallLog | None,
    *,
    chan_doan: str | None = None,
) -> None:
    """Chạy một lần viết lại không công cụ trên mọi Bằng chứng đã gom của lượt, rồi qua `finish_generated`."""
    rieng = CallLog() if call_log is None else None
    dung_nhieu_y = trace.nhieu_y or (flags.dinh_tuyen_gpt6 and len(trace.context_parts) >= 2)
    context = "\n\n".join(trace.context_parts) + (f"\n\n{VIET_LAI_NHIEU_Y_TEXT}" if dung_nhieu_y else "")
    if chan_doan:
        context = f"{context}\n\n{chan_doan}"
    kwargs = {"call_log": rieng or call_log} if today is None else {"call_log": rieng or call_log, "today": today}
    if flags.kiem_du_bang_chung:
        kwargs["kiem_du_bang_chung"] = True
    trace.fixed_outcome = None
    trace.answer = None
    trace.thoi_tiet_noi = None
    trace.thoi_tiet_dau = None
    trace.citation_error, trace.cited = None, ()
    try:
        if (
            flags.cong_cong_cu == "linh_hoat"
            and trace.turn_agent is not None
            and hasattr(generator, "generate_rewrite_with_agent")
        ):
            trace.generated = await generator.generate_rewrite_with_agent(
                trace.turn_agent, query, context, today=today, call_log=rieng or call_log, **history_kwargs(trace)
            )
        else:
            trace.generated = await generator.generate_answer(query, context, **kwargs, **history_kwargs(trace))
    finally:
        if rieng is not None:
            record_llm_calls(trace, rieng.calls, ROUTE_TRO_LY_HUE, chi_tiet=getattr(rieng, "chi_tiet", None))
    finish_generated(trace, flags, query)


def du_dieu_kien_viet_lai_loi_kiem(trace: AnswerTrace, flags: AssistantFlags) -> bool:
    """Kiểm điều kiện chạy lượt viết lại khi lỗi kiểm trích dẫn ở lượt có công cụ."""
    if not (
        flags.het_luot_viet_lai and trace.citation_error is not None
        and trace.fixed_outcome is None and trace.lich is None
    ):
        return False
    msg = str(trace.citation_error)
    if not flags.dinh_tuyen_gpt6:
        return msg.startswith(LOI_KHONG_MA_NGUON) and trace.model_searches >= 1
    if not trace.so_nguon or not any(p.strip() for p in trace.context_parts):
        return False
    if trace.model_searches == 0 and trace.goi_y_luu_tru is None and bool(trace.history):
        return False
    return not msg.startswith(LOI_KHONG_VIET_LAI)


_LOI_LUU_TRU_DU_PHONG = (
    "lodging availability without source",
    "lodging price without source",
)


def _cuu_luu_tru_du_phong(trace: AnswerTrace, query: str = "") -> bool:
    """Dựng câu trả lời gợi ý lưu trú an toàn từ `du_lieu['co_so']` khi viết lại vẫn dính lỗi giá/phòng trống."""
    if trace.citation_error is None or str(trace.citation_error) not in _LOI_LUU_TRU_DU_PHONG:
        return False
    du_lieu = next(
        (
            item["du_lieu"]
            for item in reversed(trace.goi_y_luu_tru or ())
            if isinstance(item, dict) and isinstance(item.get("du_lieu"), dict) and item["du_lieu"].get("co_so")
        ),
        None,
    )
    if du_lieu is None:
        return False
    src = next((s for s in reversed(trace.so_nguon) if s.source == gylt.NGUON_SOURCE), None)
    if src is None:
        return False
    sid = src.id
    if _NGAN_SACH_LUU_TRU.search(query or "") or "giá" in (query or "").casefold():
        mo_dau = (
            "Giá phòng theo ngày chưa được xác minh; dưới đây là các gợi ý lưu trú "
            f"theo vị trí và hạng sao [{sid}]:"
        )
    else:
        mo_dau = f"Dưới đây là một số gợi ý lưu trú phù hợp [{sid}]:"
    lines = [mo_dau]
    for c in du_lieu["co_so"]:
        ten = (c.get("ten") or "").strip()
        if not ten:
            continue
        xep_hang = (c.get("xep_hang") or "").strip()
        dia_chi = (c.get("dia_chi") or "").strip()
        vi_tri = (c.get("vi_tri") or "").strip()
        dong = f"- **{ten}**"
        if xep_hang:
            dong += f" ({xep_hang})"
        if dia_chi:
            dong += f" — {dia_chi}"
        if vi_tri:
            dong += f" ({vi_tri})"
        lines.append(f"{dong} [{sid}]")
    if len(lines) == 1:
        return False
    ghi_chu = (du_lieu.get("ghi_chu_noi_hang") or "").strip()
    if ghi_chu:
        lines.append(f"{ghi_chu} [{sid}]")
    lines.append(gylt.NHAN)
    text = "\n".join(lines)
    snap = (trace.answer, trace.cited, trace.citation_error, trace.thoi_tiet_noi, trace.thoi_tiet_dau)
    trace.answer = text
    trace.cited = (src,)
    trace.citation_error = None
    trace.thoi_tiet_noi = None
    trace.thoi_tiet_dau = None
    check_citations(trace)
    kiem_tra_luu_tru(trace, trace.answer, query=query)
    if trace.citation_error is not None:
        trace.answer, trace.cited, trace.citation_error, trace.thoi_tiet_noi, trace.thoi_tiet_dau = snap
        return False
    trace.vet["luu_tru_du_phong"] = True
    return True


async def viet_lai_het_luot(
    query: str,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    today: str | None,
    call_log: CallLog | None,
) -> bool:
    """Công tắc `het_luot_viet_lai`: viết lại tối đa 1 lần khi trượt kiểm trích dẫn."""
    if not du_dieu_kien_viet_lai_loi_kiem(trace, flags):
        return False
    started = time.perf_counter()
    use_diag = flags.toi_uu_dot2_va_viet_lai or flags.dinh_tuyen_gpt6
    chan_doan = chan_doan_viet_lai(trace.citation_error, len(trace.so_nguon)) if use_diag else None
    await goi_viet_lai(
        query, generator, trace, flags, today, call_log, **({"chan_doan": chan_doan} if chan_doan else {})
    )
    du_phong = _cuu_luu_tru_du_phong(trace, query=query) if trace.citation_error is not None else False
    if du_phong and flags.thoi_tiet:
        thoi_tiet_cuoi(trace)
    con_loi = trace.citation_error is not None and str(trace.citation_error).startswith(LOI_KHONG_MA_NGUON)
    if con_loi:
        from llm.delegated_action_guard import DAT_CHO, nho_lam_thay
        if flags.noi_that_lam_thay and nho_lam_thay(query) == DAT_CHO:
            trace.citation_error, trace.cited = None, ()
            trace.answer = (
                "Mình không thể đặt phòng thay bạn. Hiện mình chưa có đủ thông tin về tình trạng phòng trống "
                "hay yêu cầu cụ thể này — bạn có thể kiểm tra trực tiếp qua nút Tìm giá nhé."
            )
        else:
            trace.citation_error, trace.answer, trace.cited = None, INSUFFICIENT_ANSWER, ()
        if flags.thoi_tiet:
            thoi_tiet_cuoi(trace)
    entry = {"name": TEN_VIET_LAI, "ms": elapsed_ms(started), "tu_choi": con_loi}
    if du_phong:
        entry["luu_tru_du_phong"] = True
    trace.tools.append(entry)
    return True


async def cuu_max_turns(
    query: str,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    today: str | None,
    call_log: CallLog | None,
) -> bool:
    """Đợt 1A (`cuu_max_turns`): chạm `max_turns` nhưng đã có nguồn ⇒ viết lại 1 lần không công cụ."""
    if not (
        flags.cuu_max_turns and trace.fixed_outcome == "max_turns" and trace.lich is None
        and trace.documents and trace.so_nguon and any(p.strip() for p in trace.context_parts)
    ):
        return False
    started = time.perf_counter()
    thanh_cong = False
    try:
        await goi_viet_lai(query, generator, trace, flags, today, call_log)
        if trace.citation_error is None and (trace.answer or "").strip():
            thanh_cong = True
        else:
            trace.citation_error = None
            dat_tu_choi_max_turns(trace, flags)
    except GenerationError:
        trace.citation_error = None
        dat_tu_choi_max_turns(trace, flags)
    trace.cuu_max_turns = {"thanh_cong": thanh_cong}
    trace.tools.append({"name": TEN_CUU_MAX_TURNS, "ms": elapsed_ms(started), "thanh_cong": thanh_cong})
    return thanh_cong


_SENTENCE_SNAP_FIELDS = (
    "answer", "cited", "citation_error", "generated", "fixed_outcome",
    "thoi_tiet_noi", "thoi_tiet_dau", "chi_y_thieu", "thoi_tiet_kiem",
    "khoang_cach_kiem", "kiem_so_go", "lich_kiem", "clarify", "notice",
)


def _eligible_sentence_rewrite(query: str, trace: AnswerTrace, flags: AssistantFlags) -> bool:
    ans = (trace.answer or "").strip()
    return not (
        not (flags.kiem_trich_dan_cau and flags.uses_tools)
        or trace.fixed_outcome is not None or trace.citation_error is not None
        or trace.lich is not None or trace.lich_v2 is not None
        or not ans or ans in REFUSAL_ANSWERS or not trace.cited
        or not trace.so_nguon or not any(p.strip() for p in trace.context_parts)
        or la_luot_nguy_hiem_bao_lu(query, trace)
        or bool(trace.vet.get("p1_xoa_luu_tru"))
        or bool(trace.vet.get("luu_tru_du_phong"))
    )


async def viet_lai_trich_dan_cau(
    query: str,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    today: str | None,
    call_log: CallLog | None,
) -> bool:
    """Cờ `kiem_trich_dan_cau`: câu hợp lệ còn câu nhận định thiếu `[n]` ⇒ viết lại tối đa 1 lần."""
    if not _eligible_sentence_rewrite(query, trace, flags):
        return False
    ans = (trace.answer or "").strip()
    cc = check_sentence_citations(ans)
    if cc["passed"]:
        return False
    # Hạng #5 (Nhịp 2): thử CiteFix tất định (< 5ms, 0 USD) trước khi gọi LLM viết lại
    cf_started = time.perf_counter()
    cf = citefix_answer(ans, trace.so_nguon)
    if cf["changed"]:
        cc_cf = check_sentence_citations(cf["text"])
        if cc_cf["passed"]:
            try:
                new_cited = select_cited_sources(cf["text"], trace.so_nguon)
            except CitationIntegrityError:
                new_cited = ()
            if new_cited:
                trace.answer = cf["text"]
                trace.cited = new_cited
                trace.vet["citefix"] = {
                    "fixed": cf["fixed_count"],
                    "dropped": cf["dropped_count"],
                    "ms": elapsed_ms(cf_started),
                }
                trace.tools.append({
                    "name": TEN_VIET_LAI_CAU,
                    "mode": "citefix",
                    "ms": elapsed_ms(cf_started),
                    "restored": False,
                    "tu_choi": False,
                    "before_missing": cc["missing_count"],
                    "after_missing": 0,
                    "after_passed": True,
                })
                return True
    snap = tuple(getattr(trace, f) for f in _SENTENCE_SNAP_FIELDS)
    goi_y_luu_tru_snap = list(trace.goi_y_luu_tru) if trace.goi_y_luu_tru is not None else None
    thoi_tiet_snap = dict(trace.thoi_tiet) if isinstance(trace.thoi_tiet, dict) else trace.thoi_tiet
    tools_len = len(trace.tools)
    started = time.perf_counter()
    n_src = len(trace.so_nguon)
    chan_doan = (
        f"Lưu ý sửa lỗi (bản nháp trước còn {cc['missing_count']} câu nhận định chưa gắn mã nguồn [n]): "
        f"mọi câu nêu nhận định lấy từ Bằng chứng trên PHẢI kết bằng đúng mã [1]..[{n_src}] ngay cuối câu đó "
        "(không gom mã ở cuối đoạn); không thêm giải thích hay lời khuyên ngoài Bằng chứng; "
        "ý nào Bằng chứng không nêu thì bỏ hoặc xuất đúng câu từ chối."
    )
    restored = False
    try:
        await goi_viet_lai(query, generator, trace, flags, today, call_log, chan_doan=chan_doan)
    except GenerationError:
        restored = True
    new_ans = (trace.answer or "").strip()
    tu_choi = new_ans in REFUSAL_ANSWERS
    cc2 = check_sentence_citations(new_ans) if (not restored and new_ans) else cc
    bad_rewrite = (
        restored or trace.citation_error is not None or trace.fixed_outcome is not None
        or not new_ans or tu_choi or not trace.cited or cc2["missing_count"] > cc["missing_count"]
    )
    if bad_rewrite:
        for f, val in zip(_SENTENCE_SNAP_FIELDS, snap):
            setattr(trace, f, val)
        trace.goi_y_luu_tru = goi_y_luu_tru_snap
        trace.thoi_tiet = thoi_tiet_snap
        del trace.tools[tools_len:]
        restored = True
        cc2 = cc
    else:
        trace.vet["cit_cau_viet_lai"] = True
    trace.tools.append({
        "name": TEN_VIET_LAI_CAU,
        "ms": elapsed_ms(started),
        "restored": restored,
        "tu_choi": tu_choi,
        "before_missing": cc["missing_count"],
        "after_missing": cc2["missing_count"],
        "after_passed": cc2["passed"],
    })
    return not restored


_HOI_CHINH_LICH_BO_CUM = re.compile(
    r"(?<!\w)(?:lịch\s+sử|đổi\s+(?:tên|gió)|sửa\s+(?:chữa|lại)|thay\s+đổi|điểm\s+nhấn|có\s+thêm\s+gì)(?!\w)",
    re.IGNORECASE,
)
_HOI_CHINH_LICH_CHUA_AP = re.compile(
    r"(?<!\w)(?:thay|đổi|bỏ|xóa|xoá|thêm|dời|chuyển|chỉnh|sửa)(?!\w)"
    r".{0,50}(?<!\w)(?:lịch(?!\s+sử\b)|ngày\s+\d|buổi|lăng|chùa|điểm|nơi)(?!\w)"
    r"|(?<!\w)(?:lịch(?!\s+sử\b)|ngày\s+\d|buổi|lăng|chùa|điểm|nơi)(?!\w)"
    r".{0,50}(?<!\w)(?:thay|đổi|bỏ|xóa|xoá|thêm|dời|chuyển|chỉnh|sửa)(?!\w)",
    re.IGNORECASE,
)
_LUU_Y_CHINH_LICH_CHUA_AP = (
    "Lưu ý cho lượt này: hệ thống chưa áp dụng thay đổi nào lên lịch (lịch hiện tại chưa thay đổi). "
    "Nếu bạn gợi ý thay/đổi điểm dựa trên Bằng chứng, hãy mở đầu rõ bằng "
    "'Gợi ý tham khảo (lịch hiện tại chưa thay đổi):' và nhắc khách nhắn rõ tên điểm cần đổi "
    "(ví dụ: 'Thay <điểm cũ> bằng <điểm mới>') để áp dụng."
)


def _la_hoi_chinh_lich_chua_ap(query: str) -> bool:
    """True khi câu hỏi nhờ chỉnh lịch/điểm nhưng không phải hỏi lịch sử/đổi tên/sửa chữa."""
    norm = unicodedata.normalize("NFC", query or "")
    if not norm:
        return False
    cleaned = _HOI_CHINH_LICH_BO_CUM.sub(" ", norm)
    return bool(_HOI_CHINH_LICH_CHUA_AP.search(cleaned))


def nguon_lich_dang_co(trace: AnswerTrace, bang: "lt2.BangV2") -> str:
    """Cờ `lich_vao_hoi_thuong`: lịch đã lưu của cuộc + số giờ code tính thành một nguồn."""
    started = time.perf_counter()
    dong = lt2.dong_lich_dang_co(bang, trace.lich_luu, sua_gan_nhat=trace.lich_sua_gan_nhat)
    src = PackedSource(
        id=len(trace.so_nguon) + 1,
        title=lt2.TIEU_DE_NGUON_LICH,
        heading_path=(lt2.MUC_NGUON_LICH,),
        excerpts=tuple(dong),
        source=lt2.NGUON_LICH_SOURCE,
    )
    trace.so_nguon.append(src)
    chu = FullCorpusContextBuilder.format_block(src)
    trace.context_parts.append(chu)
    trace.tools.append({
        "name": "lich_dang_co",
        "ms": elapsed_ms(started),
        "n_ngay": len(trace.lich_luu["khung"]["ngay"]),
        "n_dong": len(dong),
    })
    return chu


async def before_model(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    recorder,
    today: str | None,
    flags: AssistantFlags,
    *,
    prepare_answer_fn=None,
    cac_ve_tim_fn=None,
) -> str | None:
    """Phần trước lần gọi model của tuyến `tro_ly_hue`."""
    trace.nhieu_y = flags.cau_nhieu_y and (so_y_gpt6(query) if flags.dinh_tuyen_gpt6 else so_y(query)) >= 2
    trace.lam_thay = nho_lam_thay(query) if flags.noi_that_lam_thay else None
    trace.xin_danh_sach = query if flags.danh_sach_noi_that and xin_danh_sach(query) else None
    trace.nho_len_lich = (
        flags.len_lich_dan_trang and flags.lich_trinh_bieu_mau
        and nho_len_lich(query) and trace.emergency_by is None
    )
    if flags.lan_tim_dau == "v2":
        if generator is None:
            raise GeneratorNotReadyError("generator is not ready")
        return build_assistant_input(query, None, today)
    trace.lich_offered = flags.lich_trinh and generator is not None
    instructions = (
        assistant_instructions(generator, trace, trace.nhieu_y, flags.kiem_du_bang_chung)
        if (flags.tim_them and generator is not None) else None
    )
    mod = sys.modules.get("llm.assistant")
    if cac_ve_tim_fn is None:
        cac_ve_tim_fn = getattr(mod, "cac_ve_tim", cac_ve_tim) if mod is not None else cac_ve_tim
    ve_them = (
        cac_ve_tim_fn(query, flags.tim_ve_bo_cut)
        if flags.tim_theo_ve and trace.nhieu_y and not trace.cau_tim
        else ()
    )
    if prepare_answer_fn is None:
        prepare_answer_fn = getattr(mod, "prepare_answer", prepare_answer) if mod is not None else prepare_answer
    await prepare_answer_fn(
        query, retrieval_service, context_builder, generator, trace, recorder, today, instructions,
        **({"ve_them": ve_them} if ve_them else {}),
    )
    if trace.fixed_outcome == "refusal_no_sources" and not khop_luoi_cuoi(query, flags, trace.history):
        noi_that_lam_thay(trace, trace.answer, flags=flags, query=query)
    if not flags.tim_them:
        return None
    context = trace.packed.text
    if flags.ngay_lich and trace.fixed_outcome is None and nl.co_tu_ngay_luot(query, trace.history):
        context = f"{context}\n\n{nguon_lich_san(trace, query)}"
    su_kien = (
        sk.dong_nguon(query, flags.su_kien_bang)
        if flags.su_kien_theo_ngay and flags.su_kien_bang and trace.fixed_outcome is None else None
    )
    if su_kien:
        context = f"{context}\n\n{nguon_su_kien(trace, su_kien)}"
    cap = (
        kc.cap_tinh_san(query, flags.khoang_cach_bang)
        if flags.khoang_cach_tinh_san and trace.fixed_outcome is None else None
    )
    if cap:
        context = f"{context}\n\n{nguon_khoang_cach_san(trace, flags.khoang_cach_bang, cap)}"
    if flags.lich_vao_hoi_thuong and trace.lich_luu is not None and trace.fixed_outcome is None:
        context = f"{context}\n\n{nguon_lich_dang_co(trace, flags.bang_lich_v2)}"
        if _la_hoi_chinh_lich_chua_ap(query):
            context = f"{context}\n\n{_LUU_Y_CHINH_LICH_CHUA_AP}"
    the = the_noi_sau_tim(trace, flags, query) if trace.fixed_outcome is None else ""
    if the:
        context = f"{context}\n\n{the}"
    return build_assistant_input(query, context, today)


async def pick_route(query: str, generator, trace: AnswerTrace, flags: AssistantFlags) -> None:
    """Định tuyến (model) ⇒ câu cố định cho `ngoai_pham_vi` và `khan_cap`."""
    if flags.router and generator is not None:
        started = time.perf_counter()
        call_log = CallLog()
        try:
            if flags.lan_tim_dau in ("v1", "v3"):
                trace.route, queries = await generator.route_search(query, call_log, flags.lan_tim_dau)
                trace.cau_tim = [q.strip() for q in queries if q.strip()] or None
                trace.cau_tim_rong = trace.cau_tim is None
            else:
                trace.route = await generator.route(query, call_log, **history_kwargs(trace))
        except GenerationError:
            trace.route, trace.route_error = ROUTE_TRO_LY_HUE, "router_failed"
        finally:
            trace.routing_ms = elapsed_ms(started)
            record_llm_calls(trace, call_log.calls, "router", chi_tiet=getattr(call_log, "chi_tiet", None))
    if trace.route == ROUTE_KHAN_CAP:
        trace.emergency_by = "router"
        set_fixed(trace, EMERGENCY_ANSWER, "emergency")
    elif trace.route == ROUTE_NGOAI_PHAM_VI:
        set_fixed(trace, OUT_OF_SCOPE_ANSWER, "out_of_scope")
