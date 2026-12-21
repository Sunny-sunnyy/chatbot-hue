"""Web search fallback gate, clause decomposition for multi-part queries, and Serper/web section handling."""

import asyncio
import itertools
import re
import unicodedata

from core.schema import GenerationError

from llm import weather_forecast as tt
from llm import web_fallback as tw
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.postprocess import CO_TRICH, co_y_thieu, dong_y_thieu
from llm.assistant_parts.trace import (
    ROUTE_TRO_LY_HUE,
    AnswerTrace,
    luot_bao_lu,
    record_llm_calls,
    vet_tool,
)
from llm.delegated_action_guard import nho_lam_thay
from llm.freeform_planning import (
    HOI_DU_KIEN_CHUNG,
    KHAN_CAP_TU_DO,
    LIEN_TU,
    co_dia_danh_ngoai_hue,
    co_nhac_hue,
    la_ve_hoi,
    so_y,
    so_y_gpt6,
)
from llm.full_corpus_prompt import CAU_Y_THIEU, INSUFFICIENT_ANSWER
from llm.generator_openai_full_corpus import CallLog

TRAN_SO_VE_TIM = 6

_TU_HOI_TIM = re.compile(
    r"(?<!\w)(không|ko|k|hok|bao nhiêu|bn|mấy|nào|gì|j|đâu|sao|ai|khi nào|"
    r"bao lâu|bao xa|bao giờ|chưa|hả|nhỉ|à|vậy)(?!\w)|\?",
    re.IGNORECASE,
)

_TU_DEM_VE = frozenset(
    """không ko k hok kh khong bao nhiêu bn mấy nào gì j đâu sao ai khi chưa hả nhỉ à vậy ạ
    nha nhé nhe á ơi ok oke okie thì là mà có được đc dc phải của cho với và còn hay hoặc ở
    tại trong ngoài trên dưới ra vào về đi đến tới từ qua lại nữa thôi luôn rồi đã đang sẽ
    cũng chỉ vẫn rất lắm quá hơn nhất mình tôi em anh chị bạn tớ nhà ta họ nó này đó kia đấy
    ấy thế nên cần muốn thấy biết xem giúp hộ dùm giùm một hai ba bốn các những vài cái lúc
    nếu như để vs ủa ừ ờ hỏi nốt tiện""".split()
)

_TU_CHUNG_VE = frozenset(
    """giờ mở cửa đóng giá vé tiền phí địa đường xa gần lâu mất xe km phút tiếng ngày hôm nay
    mai sáng trưa chiều tối đêm tuần tháng năm điểm nơi chỗ tên số thông tin chi tiết cụ thể
    khác thêm""".split()
)

_CHU_DE_VE = re.compile(
    r"(?<!\w)(?:xe buýt|xe bus|xe ôm|xe máy|xe đạp|xe điện|xe khách|xích lô|thuê xe|gửi xe|đỗ xe|đậu xe|"
    r"vé tàu|tàu hỏa|tàu hoả|máy bay|sân bay|bến xe|nhà ga|taxi|grab|thuyền|chợ đêm|đổi tiền|atm|wifi|"
    r"homestay|khách sạn|nhà nghỉ|trong nhà|ngoài trời|ăn chay|ăn khuya|ăn sáng|ăn trưa|ăn tối)(?!\w)",
    re.IGNORECASE,
)

NGUON_CHINH_THUC = [
    {
        "id": "nchmf",
        "title": "Trung tâm Dự báo khí tượng thủy văn quốc gia — bản tin chính thức",
        "link": tt.NCHMF_URL,
        "domain": "nchmf.gov.vn",
        "ngay": None,
    },
    {
        "id": "lu_quet",
        "title": "Cổng cảnh báo lũ quét, sạt lở",
        "link": tt.LU_QUET_URL,
        "domain": "luquetsatlo.nchmf.gov.vn",
        "ngay": None,
    },
]


_NGAN_SACH_LUU_TRU = re.compile(
    r"(?<!\w)(?:\d+(?:[.,]\d+)?\s*(?:k|nghìn|ngàn|triệu|tr|đ|đồng|vnđ|vnd)|giá\s+(?:phòng|bao\s+nhiêu)|tầm\s+giá|ngân\s+sách)(?!\w)",
    re.IGNORECASE,
)


def _co_ngan_sach_luu_tru(query: str) -> bool:
    """True khi câu hỏi lưu trú có hỏi mức giá / ngân sách (để tra giá tham khảo qua Serper)."""
    q = unicodedata.normalize("NFC", query or "")
    return tw.la_cau_luu_tru(q) and bool(_NGAN_SACH_LUU_TRU.search(q))


_CAP_LUU_TRU_SEP = r"(?:\s*[,/&]\s*(?:(?:hoặc|hay|và)(?!\w)\s*)?|\s+(?:hoặc|hay|và)\s+)"
_CAP_LUU_TRU = re.compile(
    rf"(?<!\w)(?:khách\s+sạn{_CAP_LUU_TRU_SEP}homestay|homestay{_CAP_LUU_TRU_SEP}khách\s+sạn)(?!\w)",
    re.IGNORECASE,
)


def _bo_tu_luu_tru(text: str, term_pat: str) -> str:
    """Bỏ một loại lưu trú (`homestay` hoặc `khách sạn`) kèm liên từ/dấu ngăn khi 2 cụm đứng tách nhau."""
    out = re.sub(rf"\s+(?:hoặc|hay|và)\s+(?<!\w){term_pat}(?!\w)", "", text, flags=re.IGNORECASE)
    out = re.sub(rf"(?<!\w){term_pat}(?!\w)\s+(?:hoặc|hay|và)(?!\w)\s+", "", out, flags=re.IGNORECASE)
    out = re.sub(rf"\s*[,/&]\s*(?<!\w){term_pat}(?!\w)", "", out, flags=re.IGNORECASE)
    out = re.sub(rf"(?<!\w){term_pat}(?!\w)\s*[,/&]\s*", "", out, flags=re.IGNORECASE)
    out = re.sub(rf"(?<!\w){term_pat}(?!\w)", "", out, flags=re.IGNORECASE)
    out = re.sub(r"\s+([,/?!.;:])", r"\1", out)
    out = re.sub(r"^\s*[,/&]\s*|\s*[,/&]\s*$", "", out)
    return " ".join(out.split())


def _cac_cau_tim_web(cau_web: str) -> list[str]:
    """Tối đa 2 query song song khi câu hỏi lưu trú nhắc cả khách sạn và homestay; ngược lại 1 query."""
    norm = unicodedata.normalize("NFC", cau_web or "")
    chuan = tw.cau_tim_web(norm)
    low = norm.casefold()
    if re.search(r"(?<!\w)khách\s+sạn(?!\w)", low) and re.search(r"(?<!\w)homestay(?!\w)", low):
        if _CAP_LUU_TRU.search(norm):
            q_ks = tw.cau_tim_web(_CAP_LUU_TRU.sub("khách sạn", norm))
            q_hs = tw.cau_tim_web(_CAP_LUU_TRU.sub("homestay", norm))
        else:
            q_ks = tw.cau_tim_web(_bo_tu_luu_tru(norm, "homestay"))
            q_hs = tw.cau_tim_web(_bo_tu_luu_tru(norm, r"khách\s+sạn"))
        ds = [q for q in dict.fromkeys((q_ks, q_hs)) if q.strip()]
        if len(ds) >= 2:
            return ds[:2]
    return [chuan]


def _la_luot_luu_tru_co_gia_hop_le(query: str, trace: AnswerTrace, flags: AssistantFlags) -> bool:
    if not query:
        return False
    norm = unicodedata.normalize("NFC", query)
    return (
        flags.tra_web
        and flags.goi_y_luu_tru
        and not trace.bieu_mau
        and trace.truong is None
        and trace.emergency_by is None
        and not trace.bao_lu_lan_dau
        and trace.clarify is None
        and trace.lich is None
        and _co_ngan_sach_luu_tru(norm)
        and not tw.la_cau_cam_tra_web(norm)
        and not tw.la_cau_thien_tai(norm)
        and not luot_bao_lu(norm, trace.history)
        and not KHAN_CAP_TU_DO.search(norm)
        and not (co_dia_danh_ngoai_hue(norm) and not co_nhac_hue(norm))
        and not (flags.noi_that_lam_thay and nho_lam_thay(norm) is not None)
    )


def nen_prefetch_web(query: str, trace: AnswerTrace, flags: AssistantFlags) -> bool:
    """True khi câu lưu trú có ngân sách đủ điều kiện bắn trước Serper song song từ đầu lượt."""
    if not _la_luot_luu_tru_co_gia_hop_le(query, trace, flags):
        return False
    return not (flags.web_cau_noi_tiep and trace.history and not trace.nhieu_y)


def nen_early_exit_luu_tru(query: str, trace: AnswerTrace, flags: AssistantFlags) -> bool:
    """True khi câu lưu trú có ngân sách đơn ý (không nối tiếp) nên bỏ vòng `tim_kho` phụ để chuyển web sớm."""
    if not _la_luot_luu_tru_co_gia_hop_le(query, trace, flags):
        return False
    if trace.nhieu_y or (flags.web_cau_noi_tiep and trace.history):
        return False
    if (so_y_gpt6(query) if flags.dinh_tuyen_gpt6 else so_y(query)) >= 2:
        return False
    khong_ngan_sach = _NGAN_SACH_LUU_TRU.sub(" ", unicodedata.normalize("NFC", query))
    return not HOI_DU_KIEN_CHUNG.search(khong_ngan_sach)


class WebPrefetch:
    """Chạy trước Serper song song (tối đa 2 query khách sạn + homestay); dùng 1 lần và hủy nếu không mở web."""

    def __init__(self, tim_web, queries: tuple[str, ...]) -> None:
        self._base_tim_web = tim_web
        self.queries = queries
        self.da_dung = 0
        self._tasks: dict[str, asyncio.Task] = {cau: asyncio.create_task(tim_web(cau)) for cau in queries}

    @classmethod
    def bat_dau(cls, query: str, tim_web) -> "WebPrefetch":
        return cls(tim_web, tuple(dict.fromkeys(_cac_cau_tim_web(query))))

    async def tim_web(self, cau: str):
        task = self._tasks.pop(cau, None)
        if task is None or task.cancelled():
            return await self._base_tim_web(cau)
        self.da_dung += 1
        return await task

    async def huy(self) -> None:
        pending = list(self._tasks.values())
        self._tasks.clear()
        for task in pending:
            if not task.done():
                task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)


_LICH_CA_NHAN_NGOAI = re.compile(
    r"(?<!\w)(?:giá\s+vé|giá\s+phòng|giá\s+ăn|chi\s+phí|bao\s+nhiêu\s+tiền|"
    r"thời\s+tiết|mưa|bão|mở\s+cửa|đóng\s+cửa|giờ\s+mở|"
    r"khách\s+sạn|homestay|quán\s+ăn|quán\s+cà\s+phê|khai\s+trương|mới\s+mở|"
    r"đặt\s+vé|số\s+điện\s+thoại|sđt|sân\s+bay|"
    r"khoảng\s+cách|bao\s+xa|taxi|xe\s+buýt)(?!\w)",
    re.IGNORECASE,
)
_LICH_CA_NHAN_HOI = re.compile(
    r"(?<!\w)(?:lịch\s+(?:hiện\s+tại|đang\s+có|vừa\s+(?:sửa|đổi)|của\s+(?:tôi|mình|em|anh|chị|nhóm|đoàn))|"
    r"tóm\s+tắt\s+lịch|"
    r"ngày\s+(?:thứ\s+)?(?:\d+|một|hai|ba|bốn|năm|sáu|bảy|đầu|cuối)[^?.!]{0,40}"
    r"(?:vừa\s+(?:sửa|đổi|thay|bỏ|thêm)|(?:đã|bị)\s+(?:được\s+)?(?:thay|sửa|đổi|bỏ|thêm)|đi\s+đâu|đi\s+những\s+đâu)|"
    r"điểm\s+nào\s+(?:đã\s+)?(?:(?:được|bị)\s+)?(?:thay|sửa|đổi|bỏ|thêm)|"
    r"vừa\s+(?:thay|sửa|đổi|bỏ|thêm)\s+(?:điểm|gì|lịch)|"
    r"bị\s+bỏ\s+khỏi\s+lịch)(?!\w)",
    re.IGNORECASE,
)


def _la_cau_hoi_lich_ca_nhan(query: str) -> bool:
    """True khi câu hỏi chỉ hỏi về lịch cá nhân hiện tại / phần vừa sửa (không hỏi dữ kiện bên ngoài)."""
    q = unicodedata.normalize("NFC", query or "")
    if not q or _LICH_CA_NHAN_NGOAI.search(q):
        return False
    return bool(_LICH_CA_NHAN_HOI.search(q))


def web_gate_open(trace: AnswerTrace, flags: AssistantFlags, tim_web, query: str = "") -> bool:
    """Luật mở cổng web dùng chung cho cả non-stream, stream và parallel."""
    if query and tw.la_cau_cam_tra_web(query):
        return False
    if trace.lich_luu is not None and query and _la_cau_hoi_lich_ca_nhan(query):
        return False
    ans = (trace.answer or "").strip()
    luu_tru_co_gia = bool(trace.goi_y_luu_tru and query and _co_ngan_sach_luu_tru(query))
    return (
        flags.tra_web and tim_web is not None and trace.web is None
        and trace.route == ROUTE_TRO_LY_HUE and trace.emergency_by is None
        and trace.fixed_outcome in (None, "refusal_no_sources")
        and trace.citation_error is None and trace.tool_error is None
        and trace.clarify is None and trace.lich is None and trace.truong is None
        and (not trace.goi_y_luu_tru or luu_tru_co_gia)
        and (
            luu_tru_co_gia
            or ans == INSUFFICIENT_ANSWER
            or (CAU_Y_THIEU in ans and not CO_TRICH.search(ans) and con_la_y_thieu(ans))
            or (trace.nhieu_y and not flags.web_chi_khi_tu_choi and co_y_thieu(trace.answer or ""))
        )
    )


def _tach_tu(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.casefold()))


def ve_y_thieu(query: str, answer: str) -> str:
    """Vế của câu người dùng ứng với các dòng `CAU_Y_THIEU` để model viết mục web cho phần thiếu."""
    thieu = [
        d[len(CAU_Y_THIEU):]
        for d in map(dong_y_thieu, answer.splitlines())
        if d.startswith(CAU_Y_THIEU) and not CO_TRICH.search(d)
    ]
    ve = [
        p.strip()
        for v in re.split(r"[,;?]", query)
        if v.strip()
        for p in LIEN_TU.split(v)
        if la_ve_hoi(p)
    ]
    da_tra_loi = _tach_tu(
        " ".join(d for d in answer.splitlines() if not dong_y_thieu(d).startswith(CAU_Y_THIEU))
    )
    chon: set[int] = set()
    for t in thieu:
        tu_thieu = (_tach_tu(t) - da_tra_loi) or _tach_tu(t)
        diem = [len(_tach_tu(v) & tu_thieu) for v in ve]
        if diem and max(diem) > 0 and diem.count(max(diem)) == 1:
            chon.add(diem.index(max(diem)))
    if len(ve) < 2 or not chon or len(chon) == len(ve):
        return ""
    return "; ".join(ve[i].rstrip("?").strip() for i in sorted(chon))


def con_la_y_thieu(giu: str) -> bool:
    """Stream: chữ giữ lại vẫn có thể thành câu chỉ gồm dòng ý thiếu."""
    *du, do = [dong_y_thieu(d) for d in giu.splitlines()] or [""]
    return all(not d or d.startswith(CAU_Y_THIEU) for d in du) and (
        do.startswith(CAU_Y_THIEU) or CAU_Y_THIEU.startswith(do)
    )


def _khong_noi_dung(w: str) -> bool:
    return w in _TU_DEM_VE or w in _TU_CHUNG_VE or w.isdigit()


def ve_cut(ve: str) -> bool:
    """Vế cụt: không tên riêng viết hoa và còn dưới 2 từ mang nội dung sau khi bỏ từ đệm/chung."""
    norm = unicodedata.normalize("NFC", ve)
    tu = re.findall(r"\w+", norm)
    thuong = [w.casefold() for w in tu]
    if _CHU_DE_VE.search(norm):
        return False
    ten_dau = (
        tu and tu[0][0].isupper() and len(tu[0]) >= 3
        and not _khong_noi_dung(thuong[0])
        and not (len(tu) > 1 and thuong[1] in ("đó", "này", "ấy", "kia", "nào"))
    )
    if any(w[0].isupper() for w in tu[1:]) or ten_dau:
        return False
    return sum(not _khong_noi_dung(w) for w in thuong) < 2


def cac_ve_tim(cau: str, bo_cut: bool = False) -> list[str]:
    """Các vế hỏi của một tin nhiều ý dùng làm câu tìm riêng (tối đa `TRAN_SO_VE_TIM` vế)."""
    ve = [
        p.strip(" ,;.!\n")
        for v in re.split(r"(?<=[;?!\n])|(?<=[,.])(?!\d)", cau)
        if v.strip()
        for p in LIEN_TU.split(v)
        if len(p.strip(" ,;?.!\n")) >= 8
    ]
    return list(dict.fromkeys(
        v for v in ve if _TU_HOI_TIM.search(v) and not (bo_cut and ve_cut(v))
    ))[:TRAN_SO_VE_TIM]


def cau_cho_web(query: str, trace: AnswerTrace, flags: AssistantFlags | None) -> str:
    """Câu dùng để tra web: mặc định câu gõ, hoặc câu tìm kho cuối ở lượt nối tiếp một ý."""
    if flags is not None and flags.web_cau_noi_tiep and trace.history and not trace.nhieu_y and trace.model_queries:
        cau = trace.model_queries[-1]
        if tw.cau_tim_web(cau).strip().casefold() != "huế":
            return cau
    return query


async def cong_web(
    query: str,
    generator,
    trace: AnswerTrace,
    tim_web,
    flags: AssistantFlags | None = None,
    *,
    spotlighting: bool | None = None,
) -> None:
    """Tra web 1 lần, gọi model viết mục web và kiểm cuối khi cổng web mở."""
    cau_web = cau_cho_web(query, trace, flags)
    tu_model = cau_web != query
    xet = f"{cau_web} {query}" if tu_model else query
    cac_cau = _cac_cau_tim_web(cau_web)
    cau_serper = cac_cau[0]
    if len(cac_cau) == 1:
        kq = await tim_web(cac_cau[0])
    else:
        ds_kq = await asyncio.gather(*(tim_web(c) for c in cac_cau))
        gop: list[dict] = []
        seen_links: set[str] = set()
        for row in itertools.zip_longest(*(item.so_web for item in ds_kq)):
            for s in row:
                if s is None:
                    continue
                lk = s.get("link") or ""
                if lk and lk in seen_links:
                    continue
                seen_links.add(lk)
                gop.append({**s, "id": len(gop) + 1})
                if len(gop) >= tw.MAX_RESULTS:
                    break
            if len(gop) >= tw.MAX_RESULTS:
                break
        trang_thai = "ok" if gop else ("rong" if any(x.trang_thai == "rong" for x in ds_kq) else "loi")
        kq = tw.KetQuaWeb(
            trang_thai=trang_thai,
            so_web=gop,
            ms=round(max(x.ms for x in ds_kq), 1),
            loi=None if gop else next((x.loi for x in ds_kq if x.loi), None),
            usd=round(sum(x.usd for x in ds_kq), 6),
            tu_cache=all(getattr(x, "tu_cache", False) for x in ds_kq),
        )
    trace.vet["web"] = {"cau_gui_tra_web": cau_serper, "so_web": list(kq.so_web)}
    trace.tools.append({
        "name": "tra_web",
        "ms": kq.ms,
        "trang_thai": kq.trang_thai,
        "loi": kq.loi,
        "n_ket_qua": len(kq.so_web),
        "usd": kq.usd,
        **({"cau_tu_model": True} if tu_model else {}),
        **({"tu_cache": True} if getattr(kq, "tu_cache", False) else {}),
    })
    top_web = " | ".join(
        f"{s.get('title') or ''} ({s.get('link') or ''})".strip()
        for s in kq.so_web[:5]
        if isinstance(s, dict)
    )
    vet_tool(
        trace,
        "tra_web",
        by="code",
        tham_so={"cau": cau_serper} if len(cac_cau) == 1 else {"cac_cau": list(cac_cau)},
        ket_qua=(
            f"{kq.trang_thai} ({len(kq.so_web)} kết quả): {top_web}"
            if top_web
            else f"{kq.trang_thai} ({len(kq.so_web)} kết quả)"
        ),
        ms=kq.ms,
    )
    web = {
        "outcome": "web_loi",
        "text": tw.WEB_LOI_TEXT,
        "nguon": [],
        "n_ket_qua": len(kq.so_web),
        "n_ma": 0,
        "kiem": None,
        "usd_serper": kq.usd,
    }
    trace.web = web
    if kq.trang_thai == "rong":
        web.update(outcome="web_rong", text=tw.WEB_RONG_TEXT)
    if kq.trang_thai != "ok":
        return
    if tw.la_cau_thien_tai(xet) or luot_bao_lu(xet, trace.history) or (trace.thoi_tiet_ctx or {}).get("bao_lu_model"):
        web.update(outcome="thien_tai", text=tw.THIEN_TAI_TEXT, nguon=NGUON_CHINH_THUC + list(kq.so_web))
        return
    await _generate_web_section(query, cau_web, xet, kq, generator, trace, web, spotlighting=spotlighting)


async def _generate_web_section(
    query: str,
    cau_web: str,
    xet: str,
    kq,
    generator,
    trace: AnswerTrace,
    web: dict,
    *,
    spotlighting: bool | None = None,
) -> None:
    call_log = CallLog()
    ve = ve_y_thieu(query, trace.answer or "") if trace.nhieu_y else ""
    hoi_web = f"{cau_web} (chỉ viết cho phần: {ve} — phần còn lại đã có câu trả lời từ kho)" if ve else cau_web
    try:
        generated = await generator.generate_web_section(
            tw.dau_vao_model(hoi_web, kq.so_web, spotlighting=spotlighting), call_log
        )
    except GenerationError:
        web["kiem"] = ["model_loi"]
        return
    finally:
        record_llm_calls(trace, call_log.calls, "tra_web", chi_tiet=getattr(call_log, "chi_tiet", None))
    trace.vet["web"]["chu_model"] = generated.text
    if getattr(generator, "noi_dung_dai_gpt6", False):
        text = generated.text
        suc_khoe = bool(getattr(generated, "suc_khoe", False))
        du_thong_tin = bool(getattr(generated, "du_thong_tin", True))
    else:
        text, suc_khoe = tw.tach_suc_khoe(generated.text)
        du_thong_tin = True
    if not du_thong_tin:
        web["kiem"] = ["khong_du_thong_tin"]
        web.update(outcome="khong_tin_cay", text=tw.WEB_KHONG_TIN_CAY_TEXT)
        return
    loi = tw.kiem_muc_web(text, kq.so_web, tw.la_cau_luu_tru(xet), tw.la_cau_thoi_gian_thuc(xet), cau_hoi=query)
    web["kiem"] = loi
    if loi == ["so_thoi_gian_thuc"]:
        web.update(outcome="chua_xac_minh", text=tw.CHUA_XAC_MINH_TEXT, nguon=list(kq.so_web))
    elif loi:
        web.update(outcome="khong_tin_cay", text=tw.WEB_KHONG_TIN_CAY_TEXT)
    else:
        ma = tw.ma_da_dung(text)
        web.update(outcome="co_muc", text=text.strip(), n_ma=len(ma), nguon=[s for s in kq.so_web if s["id"] in ma])
    if suc_khoe:
        web.update(text=f"{web['text']}\n\n{tw.SUC_KHOE_TEXT}", suc_khoe=True)


async def web_stream(
    query: str,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    tim_web,
    *,
    spotlighting: bool | None = None,
):
    """Đường stream của cổng web: phát `tra_web` status rồi gọi `cong_web`."""
    if web_gate_open(trace, flags, tim_web, query=query):
        yield "status", {"stage": "tra_web"}
        await cong_web(query, generator, trace, tim_web, flags, spotlighting=spotlighting)
