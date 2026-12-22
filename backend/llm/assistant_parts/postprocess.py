"""Post-generation checks, weather/safety notices, number verification, lodging guard, and UI payloads."""

import re
import unicodedata

from core.schema import CitationIntegrityError

from llm import corpus_catalog as lk
from llm import distances as kc
from llm import itinerary_v1 as lt
from llm import itinerary_v2 as lt2
from llm import lodging_recommendations as gylt
from llm import nearby_places as gd
from llm import place_cards as thn
from llm import place_comparison as ss
from llm import weather_alternatives as mn
from llm import weather_forecast as tt
from llm import web_fallback as tw
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.trace import (
    NOTICE_SOURCE_PREFIXES,
    AnswerTrace,
    check_citations,
    la_luot_nguy_hiem_bao_lu,
    luot_bao_lu,
    set_fixed,
)
from llm.citations import CITATION_PATTERN
from llm.clarify_form import TRUONG_THEO_LOAI, the_hoi_lai
from llm.delegated_action_guard import DAT_CHO, goi_y_dat_cho, la_dat_luu_tru
from llm.full_corpus_prompt import (
    CAU_LAM_THAY,
    CAU_Y_THIEU,
    INSUFFICIENT_ANSWER,
    MAY_HAVE_CHANGED_NOTICE,
)
from llm.listing_intents import CAU_DANH_SACH, hoi_ve_mot_noi
from llm.planning_redirect import CAU_DAN_TRANG
from llm.source_warnings import dong_tam_ngung, nhan_nguon

CO_TRICH = re.compile(r"\[(?:Nguồn\s*)?\d+\]")
_DONG_DANH_SACH = re.compile(r"^\s*(?:[-*•–]|\d+[.)]|#{1,6})\s")
_RANH_CAU = re.compile(r"(?<=[.!?…])\s+(?!\[)")
_VIET_TAT_CUOI = re.compile(r"(?:^|[\s(])(?:[A-ZĐ]{1,3}|Tp|Th)\.$")
_DONG_DAN = re.compile(r":\s*(?:\[(?:Nguồn\s*)?\d+\]\s*)*$")
_CO_PHONG_LUU_TRU = re.compile(
    r"\b(?:còn\s+(?:\d+\s+)?phòng(?:\s+trống)?|hết\s+phòng|đã\s+hết\s+phòng|"
    r"phòng\s+còn\s+trống|còn\s+chỗ\s+trống|đảm\s+bảo\s+còn\s+phòng)\b",
    re.IGNORECASE,
)
_PHU_DINH_PHONG = re.compile(
    r"(?:chưa\s+(?:thể\s+(?:kiểm\s+tra|xác\s+(?:nhận|minh)|biết)|kiểm(?:\s+tra)?|xác\s+(?:nhận|minh)|biết|cập\s+nhật|có\s+(?:thông\s+tin|dữ\s+liệu))|"
    r"không\s+(?:thể\s+(?:kiểm\s+tra|xác\s+(?:nhận|minh)|đảm\s+bảo|biết)|có\s+(?:thông\s+tin|dữ\s+liệu)|kiểm\s+tra(?:\s+được)?|rõ|"
    r"(?:xác\s+nhận|xác\s+minh|biết|đảm\s+bảo|cập\s+nhật|nêu|hiển\s+thị)(?:\s+được)?)|"
    r"chưa\s+rõ|tự\s+kiểm\s+tra|"
    r"(?:xem|tra|hỏi)\s+(?:giá\s+(?:phòng\s+)?và\s+|tình\s+trạng\s+|trực\s+tiếp\s+)|"
    r"(?:cần\s+kiểm\s+tra|kiểm\s+tra\s+tình\s+trạng)\s+(?:giá\s+(?:phòng\s+)?và\s+|trực\s+tiếp\s+)?|"
    r"kiểm\s+tra\s+(?:trực\s+tiếp|lại|trên))[^.!?\n]{0,70}$",
    re.IGNORECASE,
)
_GIA_TIEN_LUU_TRU = re.compile(r"(\d[\d.,]*)\s*(?:đồng|vnd|vnđ|k\b|triệu|tr\b|usd|\$|đ(?:/|\b))", re.IGNORECASE)


def chu_cua_model(trace: AnswerTrace) -> str:
    """Câu trả lời bỏ phần code nối sau chữ model (khối / câu thời tiết B5b)."""
    answer, noi, dau = trace.answer or "", trace.thoi_tiet_noi, trace.thoi_tiet_dau
    answer = answer[: -len(noi) - 2] if noi and answer.endswith(f"\n\n{noi}") else answer
    return answer[len(dau) + 2:] if dau and answer.startswith(f"{dau}\n\n") else answer


def khop_luoi_cuoi(query: str, flags: AssistantFlags | None, history=()) -> bool:
    """Chính câu người dùng HOẶC câu hỏi liền trước khớp lưới bão / lũ."""
    if flags is None or not (flags.thoi_tiet and flags.bao_lu_cong_cu):
        return False
    return luot_bao_lu(query, history)


def luoi_cuoi_bao(query: str, trace: AnswerTrace, flags: AssistantFlags | None) -> bool:
    """Lưới cuối ở route: lượt bão/lũ chưa có câu bản tin chính thức + 112 ⇒ đặt vào `notice`."""
    is_storm = khop_luoi_cuoi(query, flags, trace.history) or (trace.thoi_tiet_ctx or {}).get("bao_lu_model")
    if not is_storm or trace.clarify is not None:
        return False
    da_co = (trace.answer or "") + ((trace.web or {}).get("text") or "") + (trace.notice or "")
    if tt.CAU_BAO_LU in da_co or tw.THIEN_TAI_TEXT in da_co:
        return False
    trace.notice = f"{tt.CAU_BAO_LU} {trace.notice}" if trace.notice else tt.CAU_BAO_LU
    return True


def loi_bao_luoi_cuoi(
    query: str,
    message: str,
    flags: AssistantFlags | None,
    history=(),
    thoi_tiet_ctx: dict | None = None,
) -> str:
    """Cùng lưới cho lời báo lỗi: lượt bão / lũ lỗi vẫn phải chỉ bản tin chính thức + 112."""
    is_storm = khop_luoi_cuoi(query, flags, history) or bool((thoi_tiet_ctx or {}).get("bao_lu_model"))
    if not is_storm or tt.CAU_BAO_LU in message:
        return message
    return f"{message}\n\n{tt.CAU_BAO_LU}"


def giu_dau_bao_lu(trace: AnswerTrace, bo: AnswerTrace) -> None:
    """Giữ dấu `bao_lu_model` từ đường trả lời thường vừa bị huỷ sang trace của lượt sửa lịch."""
    if (bo.thoi_tiet_ctx or {}).get("bao_lu_model"):
        trace.thoi_tiet_ctx = {**(trace.thoi_tiet_ctx or {}), "bao_lu_model": True}


def can_dau_bao_lu(trace: AnswerTrace) -> bool:
    """Cờ `bao_lu_cong_cu`: chính câu đang hỏi khớp lưới bão/lũ nhưng model không gọi `thoi_tiet`."""
    ctx = trace.thoi_tiet_ctx or {}
    return bool(ctx.get("bao_lu_cong_cu") and ctx.get("bao_lu_cau")) and trace.thoi_tiet is None and trace.lich is None


def thoi_tiet_cuoi(trace: AnswerTrace) -> None:
    """B5b sau lần sinh và kiểm số: nối khối số liệu dự báo / câu bão lũ / câu ngoài 7 ngày."""
    ctx = trace.thoi_tiet_ctx or {}
    tool = trace.thoi_tiet
    if tool is not None and tool["khoi"] and (trace.answer or "").strip() == INSUFFICIENT_ANSWER:
        trace.answer = tt.CAU_DAN_BAO_LU if tool.get("bao_lu") else tt.CAU_DAN_DU_BAO
        tool["thay_tu_choi"] = True
    if can_dau_bao_lu(trace) and (trace.answer or "").strip() != INSUFFICIENT_ANSWER:
        trace.thoi_tiet_dau = tt.CAU_DAU_BAO_LU
        trace.answer = f"{tt.CAU_DAU_BAO_LU}\n\n{trace.answer}"
    noi = []
    if tool is not None:
        if not tool["khoi"]:
            noi.append(tt.CAU_LOI)
        elif (
            tool.get("bao_lu")
            or tool.get("thay_tu_choi")
            or not tt.so_thoi_tiet(trace.answer or "")
        ):
            noi.append(tool["khoi"])
    if ctx.get("bao_lu") or ctx.get("bao_lu_model") or trace.bao_lu_lan_dau:
        noi.append(tt.CAU_BAO_LU)
    if ctx.get("ngoai_7") and ctx.get("tu_khoa"):
        noi.append(tt.CAU_NGOAI_7_NGAY)
    trace.thoi_tiet_noi = "\n\n".join(noi) or None
    if trace.thoi_tiet_noi:
        trace.answer = f"{trace.answer}\n\n{trace.thoi_tiet_noi}"


def dong_y_thieu(d: str) -> str:
    """Strip leading bullet markers and whitespace from a response line."""
    return d.strip().lstrip("-*•").strip()


def co_y_thieu(answer: str) -> bool:
    """Câu trả lời có ít nhất một dòng mở đầu bằng `CAU_Y_THIEU` và không có trích dẫn."""
    for dong in answer.splitlines():
        d = dong_y_thieu(dong)
        if d.startswith(CAU_Y_THIEU) and not CO_TRICH.search(d):
            return True
    return False


def so_y_thieu(answer: str) -> int:
    """Số dòng "Tư liệu chưa có thông tin về: …" không kèm trích dẫn."""
    return sum(
        1 for dong in answer.splitlines()
        if (d := dong_y_thieu(dong)).startswith(CAU_Y_THIEU) and not CO_TRICH.search(d)
    )


def bo_cau_tu_choi_cuoi(text: str) -> str:
    """Gỡ câu từ chối khuôn bị model nối ở cuối sau phần đã có [n]."""
    goc = text.rstrip()
    if goc == INSUFFICIENT_ANSWER or not goc.endswith(INSUFFICIENT_ANSWER):
        return text
    truoc = goc[: -len(INSUFFICIENT_ANSWER)].rstrip()
    return truoc if CITATION_PATTERN.search(truoc) and INSUFFICIENT_ANSWER not in truoc else text


def chi_y_thieu(answer: str) -> bool:
    """Mọi dòng có chữ đều mở đầu bằng `CAU_Y_THIEU` (không ý nào có Bằng chứng)."""
    dong = [dong_y_thieu(d) for d in answer.splitlines() if d.strip()]
    return bool(dong) and all(d.startswith(CAU_Y_THIEU) for d in dong)


def doan_bai(bai) -> tuple[str, ...]:
    """Các đoạn chữ của một bài mục lục đưa cho `dong_tam_ngung` (từng dòng rời trước, nối dòng sau)."""
    return tuple(bai.dong) + ("\n".join(bai.dong),)


def _cited_directory_articles(trace: AnswerTrace) -> list:
    tra_loi = (trace.answer or "").casefold()
    catalog_sources = (lk.NGUON_SOURCE, gd.NGUON_SOURCE, mn.NGUON_SOURCE, ss.NGUON_SOURCE)
    return [
        bai
        for src in (trace.cited or ())
        if src.source in catalog_sources or src.heading_path == (thn.MUC_THE,)
        for bai in trace.muc_luc_bai.get(src.id, ())
        if bai.tieu_de.casefold() in tra_loi
    ]


def _needs_traffic_note(trace: AnswerTrace) -> bool:
    if not trace.cited or "kẹt xe" in (trace.answer or "").casefold():
        return False
    near_sources = (gd.NGUON_SOURCE, mn.NGUON_SOURCE, ss.NGUON_SOURCE)
    return any(
        src.source == kc.NGUON_SOURCE or (src.source in near_sources and kc.CAU_GHI_CHU in src.excerpts)
        for src in trace.cited
    )


def set_notice(trace: AnswerTrace, flags: AssistantFlags) -> None:
    """Dựng dòng ghi chú (`trace.notice`) từ nguồn đã trích và các cờ an toàn / dẫn hướng."""
    dong = []
    trace.luu_y_nguon = None
    bai_neu = _cited_directory_articles(trace)
    if flags.noi_dong_tam_ngung and trace.cited and la_luot_thuong(trace):
        items = [(nhan_nguon(src.title, src.heading_path), src.excerpts) for src in trace.cited]
        items += [(bai.tieu_de, doan_bai(bai)) for bai in bai_neu]
        trace.luu_y_nguon = dong_tam_ngung(trace.answer or "", items)
        if trace.luu_y_nguon:
            dong.append(trace.luu_y_nguon)
    if _needs_traffic_note(trace):
        dong.append(kc.CAU_GHI_CHU)
    if (
        trace.xin_danh_sach and trace.cited and la_luot_thuong(trace)
        and not co_y_thieu(trace.answer or "")
        and not hoi_ve_mot_noi(trace.xin_danh_sach, [src.title for src in trace.cited])
    ):
        dong.append(CAU_DANH_SACH)
    if flags.may_have_changed_notice and trace.emergency_by is None and trace.cited and (
        any(src.source.startswith(NOTICE_SOURCE_PREFIXES) for src in trace.cited)
        or any(bai.rel.startswith(NOTICE_SOURCE_PREFIXES) for bai in bai_neu)
    ):
        dong.append(MAY_HAVE_CHANGED_NOTICE)
    if trace.nho_len_lich and trace.emergency_by is None and la_luot_thuong(trace):
        dong.append(CAU_DAN_TRANG)
    if trace.goi_y_luu_tru and gylt.NHAN not in (trace.answer or "") and gylt.NHAN not in " ".join(dong):
        dong.append(gylt.NHAN)
    trace.notice = " ".join(dong) if dong else None


def lam_thay_hop_le(trace: AnswerTrace) -> bool:
    """Lượt nhờ làm thay hợp lệ để thay bằng `CAU_LAM_THAY`: chưa dính lịch, dự báo hay lưới bão/lũ."""
    ctx = trace.thoi_tiet_ctx or {}
    return not (
        trace.lam_thay is None or trace.lich is not None or trace.thoi_tiet is not None
        or ctx.get("bao_lu") or ctx.get("bao_lu_cau") or ctx.get("luoi_cuoi")
    )


def dat_ket_thuc_lam_thay(
    trace: AnswerTrace, flags: AssistantFlags | None = None, query: str = "",
) -> None:
    """Đặt kết thúc cố định `lam_thay`; với `dat_cho` gắn kèm 3–5 gợi ý lưu trú 0 USD từ bảng thật."""
    set_fixed(trace, CAU_LAM_THAY[trace.lam_thay], "lam_thay")
    trace.citation_error = None
    if (
        trace.lam_thay == DAT_CHO
        and la_dat_luu_tru(query)
        and flags is not None
        and flags.luu_tru_bang is not None
    ):
        du_lieu = goi_y_dat_cho(query, flags.luu_tru_bang, flags.bang_lich_v2)
        trace.goi_y_luu_tru = [{"du_lieu": du_lieu}] if du_lieu is not None else None
    else:
        trace.goi_y_luu_tru = None
    trace.tools.append({"name": "lam_thay", "ms": 0.0, "loai": trace.lam_thay})


def noi_that_lam_thay(
    trace: AnswerTrace, text: str, flags: AssistantFlags | None = None, query: str = "",
) -> bool:
    """Nếu câu trả lời đúng bằng câu từ chối khuôn ở lượt nhờ làm thay hợp lệ ⇒ thay bằng `CAU_LAM_THAY`."""
    if not lam_thay_hop_le(trace) or (text or "").strip() != INSUFFICIENT_ANSWER:
        return False
    dat_ket_thuc_lam_thay(trace, flags=flags, query=query)
    return True


def _dong_ke(dongs: list[str]) -> str:
    return next((d for d in dongs if d.strip()), "")


def go_cau_chua(text: str, vi_tri: list[tuple[int, int]]) -> str:
    """Gỡ khỏi `text` câu chứa mỗi khoảng ký tự trong `vi_tri`, giữ nguyên phần còn lại."""
    if not vi_tri:
        return text
    cac_dong = text.split("\n")
    out: list[tuple[int, str]] = []
    pos = 0
    for i, dong in enumerate(cac_dong):
        dau = pos
        pos += len(dong) + 1
        if not any(a < dau + len(dong) and b > dau for a, b in vi_tri):
            out.append((i, dong))
            continue
        dau_dong = _DONG_DANH_SACH.match(dong)
        than = dau_dong.end() if dau_dong else 0
        moc = [than] + [
            m.end() for m in _RANH_CAU.finditer(dong, than) if not _VIET_TAT_CUOI.search(dong[:m.start()])
        ] + [len(dong)]
        con = "".join(
            dong[x:y] for x, y in zip(moc, moc[1:]) if not any(a < dau + y and b > dau + x for a, b in vi_tri)
        ).strip()
        if con:
            out.append((i, dong[:than] + con))
    giu = [
        dong for k, (i, dong) in enumerate(out)
        if not (
            _DONG_DAN.search(dong)
            and _DONG_DANH_SACH.match(_dong_ke(cac_dong[i + 1:]))
            and not _DONG_DANH_SACH.match(_dong_ke([d for _, d in out[k + 1:]]))
        )
    ]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(giu)).strip()


def so_la(trace: AnswerTrace, text: str, flags: AssistantFlags | None, query: str) -> list[tuple[str, str, int, int]]:
    """Phép kiểm số (D8): các số thời tiết / khoảng cách ngoài tập cho phép."""
    cau_hoi = [query] + [cau for cau, _ in trace.history[-1:]]
    out: list[tuple[str, str, int, int]] = []
    if flags is not None and flags.thoi_tiet:
        tool = trace.thoi_tiet
        cho_phep = tt.tap_so(tool["khoi"]) if tool and tool["khoi"] else set()
        cho_phep |= tt.tap_so(
            " ".join(e for src in (trace.cited or ()) if src.source != lt2.NGUON_LICH_SOURCE for e in src.excerpts)
        )
        cho_phep |= {s for cau in cau_hoi for s in tt.so_kem_don_vi(cau)}
        out += [("thoi_tiet", s, a, b) for s, a, b in tt.vi_tri_so_thoi_tiet(text) if s not in cho_phep]
    so_code = [d for k in (trace.khoang_cach or []) + (trace.gan_diem or []) for d in k["dong"]]
    if so_code:
        theo_loai = kc.tap_so_theo_loai(" ".join(so_code))
        non_tool = (kc.NGUON_SOURCE, gd.NGUON_SOURCE, lt2.NGUON_LICH_SOURCE)
        chung = kc.tap_so(
            " ".join(e for src in (trace.cited or ()) if src.source not in non_tool for e in src.excerpts)
        )
        hoi = [kc.tap_so_theo_loai(cau) for cau in cau_hoi]
        lich_tg = kc.tap_so_theo_loai(
            " ".join(e for src in (trace.cited or ()) if src.source == lt2.NGUON_LICH_SOURCE for e in src.excerpts)
        )["tg"]
        cho_phep_kc = {
            loai: tap | chung | (lich_tg if loai == "tg" else set()) | {s for h in hoi for s in h[loai]}
            for loai, tap in theo_loai.items()
        }
        out += [
            ("khoang_cach", s, a, b)
            for loai, s, a, b in kc.vi_tri_so_khoang_cach(text)
            if s not in cho_phep_kc[loai]
        ]
    return out


def go_so_la(
    trace: AnswerTrace,
    text: str,
    flags: AssistantFlags | None,
    query: str,
    la: list[tuple[str, str, int, int]],
) -> str:
    """Phục hồi lượt thường bị trượt kiểm số: gỡ câu chứa số lạ, không ổn thì về câu từ chối chuẩn."""
    goc = unicodedata.normalize("NFC", text)
    moi = go_cau_chua(goc, [(a, b) for _, _, a, b in la])
    trace.kiem_so_go = {
        "thoi_tiet": [s for loai, s, _, _ in la if loai == "thoi_tiet"],
        "khoang_cach": [s for loai, s, _, _ in la if loai == "khoang_cach"],
        "nac": 1,
        "so_ky_tu_go": len(goc) - len(moi),
    }
    if moi and CITATION_PATTERN.search(moi):
        trace.answer = moi
        check_citations(trace)
        if trace.citation_error is None and not so_la(trace, moi, flags, query):
            return moi
        trace.citation_error = None
    trace.kiem_so_go["nac"] = 2
    trace.answer, trace.cited = INSUFFICIENT_ANSWER, ()
    return INSUFFICIENT_ANSWER


def vet_go_so_la(trace: AnswerTrace, text: str) -> None:
    """Sổ vết debug: giữ chữ model trước khi gỡ câu chứa số lạ."""
    if trace.kiem_so_go is not None:
        trace.vet["kiem_so_go"] = {**trace.kiem_so_go, "chu_model": text}


def la_luot_thuong(trace: AnswerTrace) -> bool:
    """Lượt hỏi đáp thường — không biểu mẫu, không công cụ lịch, không lịch v2."""
    return not trace.bieu_mau and trace.lich is None and trace.lich_v2 is None


def kiem_so_sau_khi_viet(trace: AnswerTrace, text: str, flags: AssistantFlags | None, query: str = "") -> None:
    """Phép kiểm số sau bộ kiểm trích dẫn và trước phần code nối."""
    la = so_la(trace, text, flags, query)
    if flags is not None and flags.thoi_tiet:
        trace.thoi_tiet_kiem = [s for loai, s, _, _ in la if loai == "thoi_tiet"]
    if trace.khoang_cach or trace.gan_diem:
        trace.khoang_cach_kiem = [s for loai, s, _, _ in la if loai == "khoang_cach"]
    if not la or trace.citation_error is not None:
        return
    if not la_luot_thuong(trace):
        loai, kiem = ("weather", trace.thoi_tiet_kiem) if trace.thoi_tiet_kiem else ("distance", trace.khoang_cach_kiem)
        trace.citation_error = CitationIntegrityError(f"{loai} numbers without source: {len(kiem)}")
    else:
        go_so_la(trace, text, flags, query, la)
        vet_go_so_la(trace, text)


_TR_TO_TRIEU = re.compile(r"(?<=\d)\s*tr\b", re.IGNORECASE)


def _khoa_tien_luu_tru(text: str) -> set:
    """Chuẩn hoá các mốc tiền (VND, `tr`, USD) để miễn trừ đúng mức ngân sách khách nêu."""
    norm = _TR_TO_TRIEU.sub(" triệu", unicodedata.normalize("NFC", text or ""))
    keys = set(tw.so_tien_chuan(norm))
    for g in _GIA_TIEN_LUU_TRU.finditer(norm):
        raw_match = g.group(0).casefold()
        if "usd" in raw_match or "$" in raw_match:
            keys.add(("usd", re.sub(r"[.,]", "", g.group(1))))
    return keys


def kiem_tra_luu_tru(trace: AnswerTrace, text: str, query: str = "") -> None:
    """Hậu kiểm lượt dùng `goi_y_luu_tru`: chặn bịa giá (miễn trừ số tiền trong `query`/`history`) hoặc còn phòng."""
    if not trace.goi_y_luu_tru or trace.citation_error is not None:
        return
    t = unicodedata.normalize("NFC", text or "")
    for m in _CO_PHONG_LUU_TRU.finditer(t):
        if not _PHU_DINH_PHONG.search(t[:m.start()]):
            trace.citation_error = CitationIntegrityError("lodging availability without source")
            return
    nguon_kb = " ".join(e for src in (trace.cited or ()) if src.source != gylt.NGUON_SOURCE for e in src.excerpts)
    lich_su_hoi = " ".join(q for q, _ in (trace.history or ()) if q)
    hop_le = _khoa_tien_luu_tru(f"{nguon_kb}\n{query}\n{lich_su_hoi}")
    so_tien_kb = {re.sub(r"[.,]", "", g.group(1)) for g in _GIA_TIEN_LUU_TRU.finditer(nguon_kb)}
    for g in _GIA_TIEN_LUU_TRU.finditer(t):
        ma_tien = _khoa_tien_luu_tru(g.group(0))
        if ma_tien and ma_tien <= hop_le:
            continue
        if re.sub(r"[.,]", "", g.group(1)) not in so_tien_kb:
            trace.citation_error = CitationIntegrityError("lodging price without source")
            return


def luu_tru_cho_giao_dien(trace: AnswerTrace) -> dict | None:
    """Dữ liệu lưu trú có kiểu (`goi_y_luu_tru`) để UI tự dựng thẻ + link OTA."""
    allow_fixed = trace.fixed_outcome == "lam_thay" and trace.lam_thay == DAT_CHO
    if (
        not trace.goi_y_luu_tru or trace.citation_error is not None
        or (trace.fixed_outcome is not None and not allow_fixed)
        or trace.lich is not None or trace.lich_v2 is not None
    ):
        return None
    for item in reversed(trace.goi_y_luu_tru):
        du_lieu = item.get("du_lieu") if isinstance(item, dict) else None
        if isinstance(du_lieu, dict) and du_lieu.get("co_so"):
            return du_lieu
    return None


def _apply_itinerary_check(trace: AnswerTrace, flags: AssistantFlags | None, text: str) -> str:
    if trace.lich is not None:
        bang, khung, nguon = flags.bang_lich, trace.lich["khung"], trace.lich["nguon"]
        if text.strip() == INSUFFICIENT_ANSWER:
            text = trace.lich["chu_thay"] = lt.loi_lich_toi_thieu(bang, khung, nguon)
        loi = lt.kiem_cuoi(bang, text, khung, nguon)
        trace.lich["minh_hieu"] = lt.dong_minh_hieu(khung)
        trace.lich["ghi_chu"] = lt.khoi_ghi_chu(bang, khung, nguon, trace.lich.get("them_dong", ()))
        trace.lich["nhac_lai"] = lt.dem_nhac_lai(bang, text, khung)
        trace.answer = "\n\n".join(part for part in (trace.lich["minh_hieu"], text, trace.lich["ghi_chu"]) if part)
    else:
        loi = (
            lt.kiem_cuoi(flags.bang_lich, text, None)
            if flags is not None and flags.lich_trinh and lt.co_dang_lich(text)
            else []
        )
        trace.answer = text
    check_citations(trace)
    if trace.lich is not None or loi:
        trace.lich_kiem = loi
    if loi and trace.citation_error is None:
        trace.citation_error = CitationIntegrityError("itinerary check failed: " + ",".join(loi))
    return text


def _drop_lodging_on_storm(trace: AnswerTrace, query: str, text: str) -> str:
    if trace.goi_y_luu_tru and la_luot_nguy_hiem_bao_lu(query, trace):
        trace.goi_y_luu_tru = None
        trace.so_nguon = [s for s in trace.so_nguon if s.source != gylt.NGUON_SOURCE]
        trace.cited = tuple(s for s in (trace.cited or ()) if s.source != gylt.NGUON_SOURCE)
        text = trace.answer = tt.CAU_DAN_BAO_LU
        trace.citation_error = None
        trace.vet["p1_xoa_luu_tru"] = True
    return text


def finish_generated(
    trace: AnswerTrace,
    flags: AssistantFlags | None = None,
    query: str = "",
    dat_max_turns_fn=None,
) -> None:
    """Sau lần sinh: clarify / max_turns / kiểm cuối lịch + trích dẫn + số + lưu trú + thời tiết cuối."""
    clarify = getattr(trace.generated, "clarify", None)
    if clarify is not None:
        trace.clarify = clarify
        set_fixed(trace, "", "hoi_lai")
        return
    if getattr(trace.generated, "bao_vong_cuoi", False) and trace.tools:
        trace.tools[-1]["bao_vong_cuoi"] = True
    if getattr(trace.generated, "hit_max_turns", False):
        if dat_max_turns_fn is not None:
            dat_max_turns_fn(trace, flags)
        else:
            dat_tu_choi_max_turns(trace, flags)
        return
    text = bo_cau_tu_choi_cuoi(trace.generated.text)
    if chi_y_thieu(text):
        text, trace.chi_y_thieu = INSUFFICIENT_ANSWER, True
    if noi_that_lam_thay(trace, text, flags=flags, query=query):
        return
    text = _apply_itinerary_check(trace, flags, text)
    text = _drop_lodging_on_storm(trace, query, text)
    kiem_so_sau_khi_viet(trace, text, flags, query)
    kiem_tra_luu_tru(trace, trace.answer or "", query=query)
    if trace.citation_error is not None and lam_thay_hop_le(trace):
        dat_ket_thuc_lam_thay(trace, flags=flags, query=query)
        return
    if flags is not None and flags.thoi_tiet:
        thoi_tiet_cuoi(trace)


def dat_tu_choi_max_turns(trace: AnswerTrace, flags: AssistantFlags | None) -> None:
    """Đặt câu từ chối cố định `max_turns` kèm câu bản tin bão/lũ nếu thuộc lượt bão/lũ."""
    set_fixed(trace, INSUFFICIENT_ANSWER, "max_turns")
    trace.thoi_tiet_noi = None
    trace.thoi_tiet_dau = None
    ctx = trace.thoi_tiet_ctx or {}
    if flags is not None and flags.thoi_tiet and (ctx.get("bao_lu") or ctx.get("bao_lu_model") or trace.bao_lu_lan_dau):
        trace.thoi_tiet_noi = tt.CAU_BAO_LU
        trace.answer = f"{trace.answer}\n\n{tt.CAU_BAO_LU}"


def lich_cho_giao_dien(trace: AnswerTrace, flags: AssistantFlags, cau_goc: str) -> dict | None:
    """Dữ liệu có cấu trúc cho giao diện khi lượt có lịch."""
    if trace.lich_v2 is not None:
        v = trace.lich_v2
        return {"phien_ban": 2, "lich": v["lich"], "cau": v["cau"], "so_cau_du_phong": v.get("so_cau_du_phong")}
    if trace.lich is None:
        return None
    khung = trace.lich["khung"]
    ts = khung["tham_so"]
    sua = the_hoi_lai("lich_trinh", list(TRUONG_THEO_LOAI["lich_trinh"]), cau_goc)
    sua["chon"] = {
        k: ts[k]
        for k in TRUONG_THEO_LOAI["lich_trinh"]
        if ts[k] and not (k == "so_ngay" and ts["so_ngay_tam"])
    }
    return {
        "ban_do": lt.ban_do(flags.bang_lich, khung, flags.toa_do_lich if flags.ban_do_lich else None),
        "sua": sua,
    }
