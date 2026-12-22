"""Itinerary tool assembly, planning form execution, free-text planning gate, and parallel merge."""

import inspect
import re
import time
import unicodedata

from core.schema import GenerationError, GeneratorNotReadyError

from llm import distances as kc
from llm import lunar_calendar as nl
from llm import nearby_places as gd
from llm import place_comparison as ss
from llm import weather_alternatives as mn
from llm import weather_forecast as tt
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.postprocess import dat_ket_thuc_lam_thay, finish_generated, set_notice
from llm.assistant_parts.tools_place import (
    gan_diem_for_turn,
    khoang_cach_for_turn,
    liet_ke_for_turn,
    mua_nang_for_turn,
    so_sanh_for_turn,
)
from llm.assistant_parts.tools_trip import (
    goi_y_luu_tru_for_turn,
    lich_trinh_for_turn,
    ngay_lich_for_turn,
    thoi_tiet_for_turn,
    tinh_ve_for_turn,
)
from llm.assistant_parts.trace import (
    ROUTE_INPUTS,
    ROUTE_TRO_LY_HUE,
    AnswerTrace,
    elapsed_ms,
    history_kwargs,
    la_luot_nguy_hiem_bao_lu,
    luot_bao_lu,
    record_llm_calls,
    resolve_today,
    set_fixed,
    today_vn,
)
from llm.delegated_action_guard import DAT_CHO, la_dat_luu_tru, nho_lam_thay
from llm.freeform_planning import (
    HOI_DU_KIEN_CHUNG,
    KHAN_CAP_TU_DO,
    chuan_hoa_nhap,
    co_dau_hieu_chan_tu_do,
    co_the_lap_lich,
    doc_so_ngay_tiep,
    gan_so_ngay_nhap,
    la_bo_sung_nhap_lap_lich,
    so_y_gpt6,
)
from llm.full_corpus_prompt import today_line
from llm.generator_openai_full_corpus import CallLog


def _weather_extra(
    query: str, trace: AnswerTrace, flags: AssistantFlags, luon: bool, lap_kw: dict, extra: dict
) -> None:
    if not flags.thoi_tiet:
        return
    tu_khoa = tt.co_tu_khoa_luot(query, trace.history)
    ngoai_7 = tt.ngoai_7_ngay(query, today_vn())
    trace.thoi_tiet_ctx = {
        "bao_lu": tt.la_cau_bao_lu(query),
        "ngoai_7": ngoai_7,
        "buoi": tt.co_buoi(query),
        "tu_khoa": tu_khoa,
        "co_cong_cu": (tu_khoa or luon) and not ngoai_7,
    }
    if flags.bao_lu_cong_cu:
        tu_khoa = tt.co_tu_khoa_luot_rong(query, trace.history)
        trace.thoi_tiet_ctx.update(
            bao_lu=tt.la_luot_bao_lu(query, trace.history),
            bao_lu_cau=tt.la_cau_bao_lu_rong(query),
            bao_lu_cong_cu=True,
            bao_lu_model=trace.bao_lu_lan_dau,
            luoi_cuoi=luot_bao_lu(query, trace.history),
            tu_khoa=tu_khoa,
            co_cong_cu=(tu_khoa or luon) and not ngoai_7,
        )
    tuan_sau = tt.ngay_tuan_sau(query, today_vn())
    if tuan_sau and not ngoai_7:
        trace.thoi_tiet_ctx["tuan_sau"] = tuan_sau
    if trace.thoi_tiet_ctx["co_cong_cu"]:
        trace.thoi_tiet_ctx["dau_hieu_thoi_tiet"] = tt.co_dau_hieu_thoi_tiet_hoac_nguy_hiem(query, trace.history)
    if trace.thoi_tiet_ctx["co_cong_cu"] or luon:
        extra["thoi_tiet_fn"] = thoi_tiet_for_turn(trace, flags.du_bao, **lap_kw)


def _place_and_booking_extra(
    query: str,
    trace: AnswerTrace,
    flags: AssistantFlags,
    luon: bool,
    lap_kw: dict,
    extra: dict,
) -> None:
    bai_theo_rel = {bai.rel: bai for bai in flags.muc_luc or ()}
    if flags.gan_diem and (luon or gd.co_tu_khoa_luot(query, trace.history)):
        nguon_map = {i: d["nguon"] for i, d in flags.bang_lich_v2.theo_id.items()} if flags.bang_lich_v2 else {}
        extra["gan_diem_fn"] = gan_diem_for_turn(
            trace, flags.khoang_cach_bang, flags.quan_bang, flags.quan_toa_do or {},
            bai_theo_rel, nguon_map, in_gio=flags.gan_diem_gio, **lap_kw,
        )
    if flags.liet_ke_bai and flags.muc_luc is not None:
        extra["liet_ke_fn"] = liet_ke_for_turn(trace, flags.muc_luc, **lap_kw)
    opt_kw = {**lap_kw, **({"toi_uu": True} if flags.toi_uu_dot2_va_viet_lai else {})}
    if (
        flags.goi_y_mua_nang and flags.bang_lich_v2 is not None
        and (luon or (not la_luot_nguy_hiem_bao_lu(query, trace) and mn.co_tu_khoa_luot(query, trace.history)))
    ):
        extra["mua_nang_fn"] = mua_nang_for_turn(
            trace, query, flags.bang_lich_v2, flags.khoang_cach_bang, flags.du_bao, bai_theo_rel, **opt_kw
        )
    if flags.so_sanh_diem_den and flags.bang_lich_v2 is not None and (luon or ss.co_tu_khoa_luot(query, trace.history)):
        extra["so_sanh_fn"] = so_sanh_for_turn(
            trace, flags.bang_lich_v2, flags.khoang_cach_bang, flags.the_noi_bang, bai_theo_rel, **opt_kw
        )
    if flags.tinh_ve_tham_quan:
        extra["tinh_ve_fn"] = tinh_ve_for_turn(trace, flags.bang_lich_v2, flags.the_noi_bang, bai_theo_rel, **opt_kw)
    if flags.goi_y_luu_tru and flags.luu_tru_bang is not None:
        extra["goi_y_luu_tru_fn"] = goi_y_luu_tru_for_turn(
            trace, flags.luu_tru_bang, flags.bang_lich_v2, query=query, **opt_kw
        )


def lich_extra(query, retrieval_service, context_builder, trace, today, instructions, flags) -> dict:
    """Assemble optional extra tool callables and flags for a tool-loop turn."""
    extra: dict = {}
    luon = flags.cong_cong_cu in ("luon", "linh_hoat")
    if flags.cong_cong_cu == "linh_hoat":
        extra["linh_hoat"] = True
    lap_kw = {"chong_lap": True} if flags.chong_lap_cong_cu else {}
    if flags.lich_trinh:
        extra["lich_trinh_fn"] = lich_trinh_for_turn(
            query, retrieval_service, context_builder, trace, today, instructions,
            flags.bang_lich, flags.du_bao if flags.thoi_tiet else None,
        )
    _weather_extra(query, trace, flags, luon, lap_kw, extra)
    if flags.khoang_cach and (luon or (trace.khoang_cach is None and kc.co_tu_khoa_luot(query, trace.history))):
        extra["khoang_cach_fn"] = khoang_cach_for_turn(
            trace, flags.khoang_cach_bang, flags.khoang_cach_trang_thai, **lap_kw
        )
    if flags.ngay_lich and (luon or nl.co_tu_ngay_luot(query, trace.history)):
        extra["ngay_lich_fn"] = ngay_lich_for_turn(trace, query, **lap_kw)
    _place_and_booking_extra(query, trace, flags, luon, lap_kw, extra)
    if flags.het_luot_bo_cong_cu:
        def _con_luot() -> bool:
            return trace.model_searches < flags.so_lan_tim_kho

        extra["con_luot_fn"] = _con_luot
    for flag_name in ("vong_cuoi_chi_viet", "kiem_du_bang_chung", "canh_bao_vong_con_lai", "toi_uu_dot2_va_viet_lai"):
        if getattr(flags, flag_name):
            extra[flag_name] = True
    if trace.nhieu_y:
        extra["nhieu_y"] = True
    return extra


async def xep_bieu_mau(
    query: str,
    retrieval_service,
    context_builder,
    trace: AnswerTrace,
    flags: AssistantFlags,
    today: str | None,
) -> str:
    """Code gọi `lich_trinh` với giá trị nút ở cả 4 trường cho lượt biểu mẫu."""
    t = trace.truong
    lich_trinh = lich_trinh_for_turn(
        query, retrieval_service, context_builder, trace, today, None,
        flags.bang_lich, flags.du_bao if flags.thoi_tiet else None,
    )
    return await lich_trinh(t["so_ngay"], t.get("di_cung"), t.get("kieu_di"), t.get("so_thich"), None)


async def answer_bieu_mau(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
) -> None:
    """Lượt biểu mẫu không stream (`POST /api/chat`)."""
    if generator is None:
        raise GeneratorNotReadyError("generator is not ready")
    today = resolve_today(flags, trace)
    if flags.len_ke_hoach_v2:
        from llm import planning_service

        await planning_service.answer_v2(query, retrieval_service, context_builder, generator, trace, flags, today)
        set_notice(trace, flags)
        return
    context = await xep_bieu_mau(query, retrieval_service, context_builder, trace, flags, today)
    started = time.perf_counter()
    call_log = CallLog()
    try:
        trace.generated = await generator.generate_answer(
            query, context, today=today, call_log=call_log, bieu_mau=True, **history_kwargs(trace)
        )
    finally:
        trace.generation_ms = elapsed_ms(started)
        record_llm_calls(trace, call_log.calls, ROUTE_TRO_LY_HUE, chi_tiet=getattr(call_log, "chi_tiet", None))
    finish_generated(trace, flags, query)
    set_notice(trace, flags)


_YEU_CAU_XUAT_LICH = re.compile(
    r"(?<!\w)(?:"
    r"(?:xuất|tải(?:\s+(?:về|xuống))?|export|download)\s+"
    r"(?:(?:file|tệp|bản)\s+|(?:lịch(?:\s+trình)?\s+)?(?:ra|sang|thành)\s+(?:file\s+|tệp\s+)?)?"
    r"(?:powerpoint|pptx|word|docx|pdf|slide)"
    r"|(?:xuất|tải(?:\s+(?:về|xuống))?)\s+(?:file|tệp)\s+(?:lịch(?:\s+trình)?|powerpoint|pptx|word|docx|pdf)"
    r")(?!\w)",
    re.I,
)
_GOI_Y_LICH_CHU_RE = re.compile(
    r"(?<!\w)ngày\s+1\b.*(?<!\w)ngày\s+2\b|(?<!\w)lịch\s+trình\b.*(?<!\w)(?:buổi\s+sáng|buổi\s+chiều|ngày\s+1)\b",
    re.I | re.S,
)
_SUA_NHAP_CHUA_XEP = re.compile(
    r"(?<!\w)(?:"
    r"ngày\s+[1-7](?!\s*tháng\b)"
    r"|giữ\s+nguyên\s+(?:ngày|các\s+quán|lịch)"
    r"|đổi\s+(?:lịch|ngày(?!\s*tháng\b)|buổi)"
    r"|đổi\s+sang\s+(?:toàn\s+)?(?:điểm|lịch|ngày(?!\s*tháng\b)|buổi|lăng|chùa|đại\s+nội|đồi|biển|bãi|"
    r"bảo\s+tàng|nhà\s+thờ|trong\s+nhà|nhẹ\s+nhàng|cân\s+bằng|khám\s+phá|homestay|khách\s+sạn)\b"
    r"|bỏ\s+(?:tất\s+cả\s+)?(?:lăng|chùa|đại\s+nội|đồi|biển|bãi|cầu|chợ|bảo\s+tàng|nhà\s+thờ|vườn|làng|suối|đèo|hồ|phá|đầm|công\s+viên|cung|điện|phố)\b"
    r"|bỏ\s+(?:tất\s+cả\s+)?[^\n,.]{1,30}\s+khỏi\s+lịch"
    r"|(?:rút(?:\s+xuống)?|giảm(?:\s+xuống)?|tăng(?:\s+lên)?)\s+(?:còn|thành|lên)?\s*(?:[1-7]|một|hai|ba|bốn|năm|sáu|bảy)\s+ngày"
    r"|quay\s+lại\s+lịch(?:\s+trình)?\s+(?:ban\s+đầu|cũ)"
    r"|hoàn\s+tác\s+(?:lần\s+sửa|lịch)"
    r")(?!\w)",
    re.I,
)
_CAU_HOI_THONG_TIN_NGOAI_SUA = re.compile(
    r"(?<!\w)(?:có\s+(?:tiện|nên|ổn|xa|lâu|mở)\s+không|mất\s+bao\s+lâu|giá\s+bao\s+nhiêu|ở\s+đâu|"
    r"có\s+gì(?:\s+(?:chơi|ăn|vui|không))?|mở\s+cửa\s+(?:mấy\s+giờ|khi\s+nào)|"
    r"thông\s+tin\s+về|chỗ\s+nào|lễ\s+hội\s+gì|nên\s+(?:đi|mặc|ăn)\s+gì)(?!\w)",
    re.I,
)
_LENH_HOAN_TAC_RE = re.compile(
    r"(?<!\w)(?:"
    r"hoàn\s+tác(?:\s+(?:lần\s+sửa|thay\s+đổi|lịch))?"
    r"|undo"
    r"|h[uủỷy]{1,2}\s+(?:thay\s+đổi|lần\s+sửa)(?:\s+(?:vừa\s+rồi|mới\s+rồi|này|cuối|gần\s+nhất))?"
    r"|quay\s+lại\s+lịch(?:\s+trình)?\s+(?:cũ|trước|ban\s+đầu|trước\s+đó|lúc\s+nãy)"
    r"|khôi\s+phục\s+lịch(?:\s+trình)?\s+(?:cũ|trước|ban\s+đầu)"
    r")(?!\w)",
    re.I,
)
_LENH_DOI_MUA_RE = re.compile(
    r"(?<!\w)(?:"
    r"(?:đổi|chuyển)\s+(?:buổi|lịch)\s+mưa(?:\s+ngày\s+[1-7])?"
    r"|(?:đổi|chuyển)(?:\s+lịch|\s+ngày\s+[1-7])?\s+sang\s+(?:phương\s+án|lịch)\s+mưa"
    r"|(?:bật|dùng|áp\s+dụng)\s+phương\s+án\s+mưa(?:\s+(?:cho\s+)?ngày\s+[1-7])?"
    r")(?!\w)",
    re.I,
)
_LENH_GHEP_SUA_DIEM_RE = re.compile(
    r"(?<!\w)(?:và|rồi|sau\s+đó)\s+(?:bỏ|xóa|xoá|thêm|thay|dời|đổi)\s+(?!buổi\s+mưa|phương\s+án\s+mưa)",
    re.I,
)
_DONG_TU_SUA_LICH_RE = re.compile(
    r"(?<!\w)(?:bỏ|xóa|xoá|thêm|thay(?:\s+đổi)?|dời|đổi|chuyển|rút\s+xuống|giảm\s+xuống|tăng\s+lên)(?!\w)",
    re.I,
)
_MOC_SUA_LICH_RO_RE = re.compile(
    r"(?<!\w)(?:"
    r"(?:ngày|hôm)\s+(?:thứ\s+)?(?:[1-7]|đầu\s+tiên|đầu|cuối\s+cùng|cuối)(?!\s*/\s*\d)(?!\s+tháng\b)"
    r"|(?:buổi\s+)?(?:sáng|chiều|tối)\s+(?:ngày\s+(?:[1-7]|\d{1,2}[/-]\d{1,2})|"
    r"thứ\s+(?:hai|ba|tư|năm|sáu|bảy|[2-7])|chủ\s+nhật|cn|t[2-7])"
    r"|(?:vào|sang|qua|khỏi)\s+(?:buổi\s+)?(?:sáng|chiều|tối|lịch(?:\s+trình)?)"
    r"|quán\s+(?:cà\s+phê|cafe|kafe|coffee)\s+(?:thứ\s+\d+|đầu\s+tiên|cuối\s+cùng)"
    r"|(?:bỏ|xóa|xoá|thêm|thay|dời)\s+[^?]{1,50}\s+(?:thứ\s+(?:hai|ba|tư|năm|sáu|bảy|[2-7])|chủ\s+nhật|cn)"
    r")(?!\w)",
    re.I,
)
_SUA_LICH_KHONG_DAU_RE = re.compile(
    r"(?<!\w)(?:them|bo|xoa|thay|doi|chuyen)\b.{1,60}\b"
    r"(?:sang|chieu|toi|buoi\s+sang|buoi\s+chieu|buoi\s+toi)\s+"
    r"(?:ngay\s+[1-7]|thu\s+(?:hai|ba|tu|nam|sau|bay|[2-7])|chu\s+nhat|cn)(?!\w)",
    re.I,
)
_LOAI_TRU_CAU_HOI_LICH_RE = re.compile(
    r"(?<!\w)(?:"
    r"đổi\s+tiền|chuyển\s+tiền|gửi\s+tiền|rút\s+tiền"
    r"|đổi\s+[^,.?]{0,25}?(?:usd|vnd|eur|jpy|krw|ngoại\s+tệ|tiền\s+tệ|tiền\s+lẻ)"
    r"|bỏ\s+túi|thêm\s+thông\s+tin|hủy\s+(?:vé|tour|phòng)|huỷ\s+(?:vé|tour|phòng)"
    r")(?!\w)",
    re.I,
)
_HOI_GIAI_NGHIA_NUT_RE = re.compile(
    r"(?<!\w)(?:"
    r"là\s+gì|dùng\s+(?:để\s+)?làm\s+gì|để\s+làm\s+gì|(?:có\s+)?tác\s+dụng\s+gì|"
    r"hoạt\s+động\s+(?:thế|như)\s+nào|cách\s+dùng|ở\s+đâu|ý\s+nghĩa"
    r")(?!\w)",
    re.I,
)
_CA_NHAP_HOI_CUOI_RE = re.compile(r"(?<!\w)(?:không|ko|chưa)\s*\?*\s*$", re.I)

CAU_HUONG_DAN_HOAN_TAC = (
    "Mình chưa tự hoàn tác qua tin nhắn được. Bạn bấm nút **Hoàn tác** ngay cạnh khung lịch "
    "(hoặc dưới bản tóm tắt lần sửa gần nhất) để quay lại lịch trước nhé."
)
CAU_HUONG_DAN_DOI_MUA = (
    "Mình chưa tự đổi phương án mưa qua tin nhắn được. Bạn bấm nút **Đổi buổi mưa** ngay trên khung lịch "
    "của ngày có dự báo mưa để chuyển sang điểm có mái che nhé."
)
CAU_CHUA_CO_LICH_SUA = (
    "Hiện chưa có lịch trình chính thức nào được lưu trong phiên này nên mình chưa chỉnh sửa, "
    "hoàn tác hay đổi buổi mưa trực tiếp được. Bạn hãy tạo lịch chính thức trước "
    '(nhắn "Lập lịch đi Huế ..." hoặc mở mục Lên kế hoạch), rồi chỉnh từng điểm nhé.'
)


def loai_thao_tac_nut_lich(query: str) -> str | None:
    """Trả `'hoan_tac' | 'doi_mua' | None` nếu câu là yêu cầu điều khiển nút trên khung lịch."""
    q_norm = unicodedata.normalize("NFC", query or "").strip()
    if not q_norm or _LENH_GHEP_SUA_DIEM_RE.search(q_norm) or _HOI_GIAI_NGHIA_NUT_RE.search(q_norm):
        return None
    if re.search(r"(?<!\w)nút\s+", q_norm, re.I) and ("?" in q_norm or "？" in q_norm):
        return None
    if _LENH_HOAN_TAC_RE.search(q_norm):
        return "hoan_tac"
    if _LENH_DOI_MUA_RE.search(q_norm):
        return "doi_mua"
    return None


def _la_cau_sua_lich_ro_khong_lich(q_norm: str) -> bool:
    if not q_norm or _LOAI_TRU_CAU_HOI_LICH_RE.search(q_norm):
        return False
    if _CAU_HOI_THONG_TIN_NGOAI_SUA.search(q_norm) or _CA_NHAP_HOI_CUOI_RE.search(q_norm):
        return False
    if "?" in q_norm or "？" in q_norm:
        return False
    if _DONG_TU_SUA_LICH_RE.search(q_norm) and _MOC_SUA_LICH_RO_RE.search(q_norm):
        return True
    ascii_norm = unicodedata.normalize("NFD", q_norm.replace("đ", "d").replace("Đ", "D"))
    ascii_only = "".join(c for c in ascii_norm if unicodedata.category(c) != "Mn")
    return q_norm == ascii_only and bool(_SUA_LICH_KHONG_DAU_RE.search(q_norm))


def thu_thoat_som_thao_tac_lich(query: str, trace: AnswerTrace) -> bool:
    """Thoát sớm 0 USD khi đã có lịch lưu và khách nhắn lệnh Hoàn tác / Đổi buổi mưa thuần."""
    q_norm = unicodedata.normalize("NFC", query or "").strip()
    if (
        trace.bieu_mau
        or trace.truong is not None
        or trace.sua_chon is not None
        or trace.emergency_by is not None
        or trace.lich_luu is None
        or luot_bao_lu(q_norm, trace.history)
        or KHAN_CAP_TU_DO.search(q_norm)
    ):
        return False
    loai = loai_thao_tac_nut_lich(q_norm)
    if loai is None:
        return False
    set_fixed(
        trace,
        CAU_HUONG_DAN_HOAN_TAC if loai == "hoan_tac" else CAU_HUONG_DAN_DOI_MUA,
        "clarify_ambiguous",
    )
    return True


def _co_goi_y_lich_chu(history) -> bool:
    return any(_GOI_Y_LICH_CHU_RE.search(ans or "") for _, ans in list(history or ())[-5:])


def thu_thoat_som_xuat_lich(query: str, trace: AnswerTrace) -> bool:
    """Thoát sớm 0 USD khi người dùng xin xuất PowerPoint/Word/PDF (cả khi chưa có lịch và đã có lịch)."""
    q_norm = unicodedata.normalize("NFC", query or "").strip()
    if (
        trace.bieu_mau
        or trace.truong is not None
        or trace.sua_chon is not None
        or trace.emergency_by is not None
        or luot_bao_lu(q_norm, trace.history)
        or KHAN_CAP_TU_DO.search(q_norm)
        or not _YEU_CAU_XUAT_LICH.search(q_norm)
    ):
        return False
    if trace.lich_luu is None:
        set_fixed(
            trace,
            "Hiện chưa có lịch trình chính thức nào được lưu trong phiên này nên mình chưa xuất tệp được. "
            "Bạn hãy xác nhận tạo lịch (qua thẻ Lập lịch hoặc mục Lên kế hoạch) rồi dùng nút tải "
            "PowerPoint / Word ngay trên khung lịch nhé.",
            "clarify_ambiguous",
        )
    else:
        set_fixed(
            trace,
            "Lịch trình của bạn đã được lưu sẵn ngay trên khung lịch. Bạn bấm nút "
            "**Tải PowerPoint (.pptx)** để tải bản trình chiếu, hoặc bấm **Mở Sổ tay (.docx)** "
            "để mở và tải bản Word ngay trong phiên này nhé.",
            "clarify_ambiguous",
        )
    return True


def thu_thoat_som_dat_cho(query: str, trace: AnswerTrace, flags: AssistantFlags) -> bool:
    """Thoát sớm < 5ms (0 USD) cho câu mơ hồ, xuất/sửa lịch khi chưa có lịch lưu, hoặc `dat_cho` lưu trú đơn ý."""
    if thu_thoat_som_xuat_lich(query, trace):
        return True
    q_norm = unicodedata.normalize("NFC", query or "").strip()
    if (
        not trace.bieu_mau
        and trace.truong is None
        and trace.sua_chon is None
        and trace.emergency_by is None
        and trace.lich_luu is None
        and not luot_bao_lu(q_norm, trace.history)
        and not KHAN_CAP_TU_DO.search(q_norm)
    ):
        if trace.nhap_lap_lich_truoc is None:
            if (
                _co_goi_y_lich_chu(trace.history)
                and _SUA_NHAP_CHUA_XEP.search(q_norm)
                and not _CAU_HOI_THONG_TIN_NGOAI_SUA.search(q_norm)
                and not co_the_lap_lich(q_norm, co_lich_cu=False)
            ):
                set_fixed(
                    trace,
                    "Nội dung trên mới chỉ là gợi ý bằng chữ, chưa có lịch trình chính thức được lưu trong hệ thống "
                    "nên mình chưa chỉnh từng điểm hay hoàn tác trực tiếp được. Bạn hãy tạo lịch chính thức trước "
                    '(nhắn "Lập lịch đi Huế ..." hoặc mở mục Lên kế hoạch), '
                    "sau đó bạn có thể bỏ/đổi điểm trực tiếp nhé.",
                    "clarify_ambiguous",
                )
                return True
            if (
                loai_thao_tac_nut_lich(q_norm) is not None
                or (
                    _la_cau_sua_lich_ro_khong_lich(q_norm)
                    and not co_the_lap_lich(q_norm, co_lich_cu=False)
                )
            ):
                set_fixed(trace, CAU_CHUA_CO_LICH_SUA, "clarify_ambiguous")
                return True
    if (
        not trace.history
        and not trace.bieu_mau
        and trace.truong is None
        and trace.sua_chon is None
        and trace.emergency_by is None
        and trace.lich_luu is None
    ):
        from llm import web_fallback as tw
        if tw.la_cau_mo_ho_khong_tien_de(query):
            set_fixed(
                trace,
                "Bạn đang hỏi về địa điểm nào ở Huế vậy? Nhắn rõ tên nơi đó "
                "(và điểm xuất phát nếu hỏi khoảng cách) để mình kiểm tra giúp bạn nhé.",
                "clarify_ambiguous",
            )
            return True
    if (
        not flags.noi_that_lam_thay
        or trace.bieu_mau
        or trace.truong is not None
        or trace.sua_chon is not None
        or trace.emergency_by is not None
        or flags.luu_tru_bang is None
        or trace.nhieu_y
    ):
        return False
    if nho_lam_thay(query) != DAT_CHO or not la_dat_luu_tru(query):
        return False
    if luot_bao_lu(query, trace.history) or KHAN_CAP_TU_DO.search(query) or so_y_gpt6(query) >= 2:
        return False
    if HOI_DU_KIEN_CHUNG.search(query):
        return False
    trace.lam_thay = DAT_CHO
    dat_ket_thuc_lam_thay(trace, flags=flags, query=query)
    return True


def _la_sua_tren_nhap_chua_xep(query: str, trace: AnswerTrace) -> bool:
    """True khi đang có bản nháp chưa xác nhận (`lich_luu is None`) mà người dùng nhắn lệnh sửa lịch từng ngày."""
    if trace.nhap_lap_lich_truoc is None or trace.lich_luu is not None:
        return False
    q_norm = unicodedata.normalize("NFC", query or "")
    return bool(_SUA_NHAP_CHUA_XEP.search(q_norm) and not _CAU_HOI_THONG_TIN_NGOAI_SUA.search(q_norm))


def _call_trich_lap_lich(generator, cau_trich: str, *, today: str, call_log: CallLog, history):
    fn = generator.trich_lap_lich_tu_do
    kw: dict = {"today": today, "call_log": call_log}
    try:
        params = inspect.signature(fn).parameters
        accepts_history = "history" in params or any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
        )
    except (TypeError, ValueError):
        accepts_history = False
    if accepts_history:
        kw["history"] = history
    return fn(cau_trich, **kw)


def co_the_thu_lap_lich(query: str, trace: AnswerTrace, flags: AssistantFlags) -> bool:
    """Cổng 0 USD trước khi trích tham số lập lịch tự do (`lap_lich_tu_do`)."""
    if (
        not flags.lap_lich_tu_do or trace.bieu_mau
        or trace.truong is not None or trace.sua_chon is not None or trace.emergency_by is not None
    ):
        return False
    if luot_bao_lu(query, trace.history) or co_dau_hieu_chan_tu_do(query):
        return False
    if flags.noi_that_lam_thay and nho_lam_thay(query) is not None:
        return False
    if trace.nhap_lap_lich_truoc is not None and (
        doc_so_ngay_tiep(query) is not None
        or la_bo_sung_nhap_lap_lich(query)
        or _la_sua_tren_nhap_chua_xep(query, trace)
    ):
        return True
    return co_the_lap_lich(query, co_lich_cu=trace.lich_luu is not None)


async def thu_lap_lich_tu_do(query: str, generator, trace: AnswerTrace, flags: AssistantFlags) -> bool:
    """Thử nhánh lập lịch tự do (0 USD ghép ngày tiếp hoặc 1 lần gọi Structured Output)."""
    if not co_the_thu_lap_lich(query, trace, flags):
        return False
    co_lich_cu = trace.lich_luu is not None
    so_ngay_tiep = doc_so_ngay_tiep(query) if trace.nhap_lap_lich_truoc is not None else None
    if so_ngay_tiep is not None:
        payload = gan_so_ngay_nhap(
            trace.nhap_lap_lich_truoc,
            so_ngay_tiep,
            so_thich_hien=flags.so_thich_hien,
            co_lich_cu=co_lich_cu,
            rev_lich_cu=trace.rev_lich_cu,
            query=(trace.nhap_lap_lich_truoc.get("cau_goc") or (trace.history[-1][0] if trace.history else "")),
            history=trace.history,
        )
        if payload is not None:
            trace.lap_lich_nhap = payload
            set_fixed(trace, "", "lap_lich_nhap")
            return True
    if _la_sua_tren_nhap_chua_xep(query, trace) and not co_the_lap_lich(query, co_lich_cu=co_lich_cu):
        nhap_cu = dict(trace.nhap_lap_lich_truoc or {})
        nhap_cu["cau_hoi"] = (
            "Lịch chính thức chưa được tạo nên mình chưa sửa từng ngày được — "
            "bạn bấm Xếp lịch trước rồi nhắn yêu cầu chỉnh sửa nhé."
        )
        trace.lap_lich_nhap = nhap_cu
        set_fixed(trace, "", "lap_lich_nhap")
        return True
    if generator is None:
        return False
    cau_trich = query
    if trace.nhap_lap_lich_truoc is not None and not co_the_lap_lich(query, co_lich_cu=co_lich_cu):
        cau_goc = (trace.nhap_lap_lich_truoc.get("cau_goc") or "").strip()
        if cau_goc and cau_goc.lower() not in query.lower():
            cau_trich = f"{cau_goc}. Bổ sung: {query}"
    started = time.perf_counter()
    call_log = CallLog()
    try:
        out = await _call_trich_lap_lich(
            generator, cau_trich, today=today_line(), call_log=call_log, history=trace.history
        )
    except (GenerationError, TimeoutError):
        out = None
    finally:
        trace.routing_ms = elapsed_ms(started)
        record_llm_calls(trace, call_log.calls, "lap_lich_tu_do", chi_tiet=getattr(call_log, "chi_tiet", None))
    payload = chuan_hoa_nhap(
        out,
        so_thich_hien=flags.so_thich_hien,
        co_lich_cu=co_lich_cu,
        rev_lich_cu=trace.rev_lich_cu,
        query=cau_trich,
        history=trace.history,
    )
    if payload is None:
        return False
    trace.lap_lich_nhap = payload
    set_fixed(trace, "", "lap_lich_nhap")
    return True


def merge_spec(trace: AnswerTrace, spec: AnswerTrace, recorder, flags: AssistantFlags | None = None) -> None:
    """Gộp kết quả nhánh chạy song song `spec` vào `trace` chính khi tuyến là `tro_ly_hue`."""
    keep_own = {"route", "route_error", "routing_ms", "emergency_by", "llm_calls", "sua", *ROUTE_INPUTS}
    vet_rieng = trace.vet
    for item in trace.__dataclass_fields__.values():
        if item.name not in keep_own:
            setattr(trace, item.name, getattr(spec, item.name))
    if trace.emergency_by is not None:
        trace.nho_len_lich = False
        if flags is not None:
            set_notice(trace, flags)
    trace.vet = {**spec.vet, **vet_rieng}
    for k in ("tim", "llm_calls", "tools"):
        if k in spec.vet and k in vet_rieng:
            trace.vet[k] = vet_rieng[k] + spec.vet[k]
    trace.llm_calls = trace.llm_calls + spec.llm_calls
    if recorder and trace.packed is not None:
        recorder.record_packed_context(trace.packed)
        if trace.fixed_outcome == "refusal_no_sources" or (
            trace.fixed_outcome == "lam_thay" and not trace.packed.sources
        ):
            recorder.record_fallback()
