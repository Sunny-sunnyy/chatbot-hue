"""Cờ `noi_that_lam_thay` — phát hiện yêu cầu đặt chỗ/gửi tin/xem tình trạng, trả câu thật kèm gợi ý 0 USD."""
import re

DAT_CHO, GUI, TINH_TRANG = "dat_cho", "gui", "tinh_trang"

_TOI = r"(?:mình|tôi|tui|tớ|em|anh|chị|bọn mình|tụi mình|chúng tôi|nhà mình|gia đình mình)"
_GIUP = r"(?:giúp|hộ|dùm|giùm)"
_THU_DAT = r"(?:phòng|bàn|vé|xe|tour|chỗ|khách sạn|homestay|resort|villa)"
_KENH = r"(?:mail|email|e-mail|gmail|thư|zalo|tin nhắn|sms|messenger|số điện thoại|số đt|số máy)"
_HOI_THONG_TIN = re.compile(
    r"ở đâu|chỗ nào|nơi nào|cách nào|bằng cách|\bcách\b|như thế nào|thế nào|làm sao|ra sao|hướng dẫn|"
    r"(?:xin|cho|biết|có)\b[^,;.?!]*số điện thoại|số điện thoại (?:để|nào)|sđt|hotline|"
    r"website|trang nào|trang web|app nào|ứng dụng nào|kênh nào|qua đâu|"
    r"trước bao lâu|bao lâu|khi nào|có cần|có nên|nên đặt|phải đặt|cần đặt"
)
_VIEC_BANG_CHU = re.compile(r"\b(?:soạn|viết|tóm|tóm tắt|tóm gọn|copy|chép|dịch|mẫu)\b")

_GAN = r"(?:[^\s,;:.?!]+\s+){0,3}"
_CUOI = rf"(?:\s+{_TOI})?(?:\s+(?:với|nhé|nha|nhen|đi|luôn|được không|được ko|được k|nha bạn|nhé bạn))*\s*[.!?]*$"
_DA_DAT = re.compile(
    r"\b(?:đã|vừa|mới|lỡ|từng)\s+(?:đặt|book)\b|bao giờ chưa|đặt cọc|tiền cọc"
    r"|\b(?:đặt|book)\s+(?:giúp\s+\S+\s+)?(?:một\s+|1\s+)?(?:câu hỏi|tên|lịch)\b"
)
_DAT_NHO = re.compile(
    rf"\b(?:đặt|book)\s+{_GIUP}\s+{_TOI}\s+{_GAN}{_THU_DAT}\b"
    rf"|\b(?:đặt|book)\s+cho\s+{_TOI}\s+{_GAN}{_THU_DAT}\b"
    rf"|\b(?:{_GIUP}|nhờ)\s+(?:{_TOI}|bạn)\s+(?:đặt|book)\s+{_GAN}{_THU_DAT}\b"
    rf"|\b(?:đặt|book)\s+{_GAN}{_THU_DAT}\b[^,;:.?!]*?\s{_GIUP}{_CUOI}"
    rf"|\b(?:bạn|bot|trợ lý|ad)\s+(?:có thể\s+)?(?:đặt|book)\s+{_GAN}{_THU_DAT}\b"
)
_LINK_DAT = re.compile(r"\blink\s+(?:để\s+)?(?:đặt|book)")
_GUI_KENH = re.compile(rf"\bgửi\b.*\b(?:qua|vào|tới|đến|sang|lên)\s+{_KENH}|^(?:email|mail)\s+cho\s+{_TOI}\b")
_GUI_NHO = re.compile(
    rf"^\s*gửi\b|\bgửi\s+{_GIUP}\s+{_TOI}\b|\bgửi\b[^,;:.?!]*\s{_GIUP}{_CUOI}|\b{_GIUP}\s+{_TOI}\s+gửi\b"
    rf"|\bgửi\b.*\bcho\s+{_TOI}\b|^(?:email|mail)\s+cho\b"
)
_GUI_DO = re.compile(
    r"bưu thiếp|bưu điện|bưu phẩm|bưu kiện|hành lý|vali|\bquà\b|\bđồ\b|gửi hàng|hàng hoá|gửi xe|gửi tiền"
)
_CON_PHONG = re.compile(r"\b(?:có|còn)\s+phòng\s+(?:trống\s+)?(?:chưa|không|ko|k|hông|hem)\b")
_YEU_CAU = re.compile(
    r"\b(?:yêu cầu|đơn|booking|đơn đặt)\b.*\b(?:được chưa|tới đâu|đến đâu|xác nhận chưa|xong chưa|được duyệt chưa)"
)


_LUU_TRU_DAT_RE = re.compile(
    r"\b(?:phòng|khách\s*sạn|homestay|resort|villa|nhà\s*nghỉ|chỗ\s*ở|lưu\s*trú)\b",
    re.IGNORECASE,
)


def la_dat_luu_tru(cau: str) -> bool:
    """True khi câu nhờ đặt chỗ thuộc nhóm lưu trú (phòng/khách sạn/homestay/resort)."""
    return bool(_LUU_TRU_DAT_RE.search(" ".join((cau or "").casefold().split())))


def nho_lam_thay(cau: str) -> str | None:
    """Loại việc 'làm thay' của câu người dùng, hoặc None. Thứ tự: tình trạng ⇒ gửi ⇒ đặt chỗ."""
    chu = " ".join((cau or "").casefold().split())
    if not chu or _VIEC_BANG_CHU.search(chu):
        return None
    if _CON_PHONG.search(chu) or _YEU_CAU.search(chu):
        return TINH_TRANG
    if _HOI_THONG_TIN.search(chu):
        return None
    if _GUI_KENH.search(chu) and _GUI_NHO.search(chu) and not _GUI_DO.search(chu):
        return GUI
    if _LINK_DAT.search(chu) or (_DAT_NHO.search(chu) and not _DA_DAT.search(chu)):
        return DAT_CHO
    return None


_KHU_NAM_RE = re.compile(r"\b(?:lăng\s*cô|chân\s*mây|đầm\s*lập\s*an|bạch\s*mã|phú\s*lộc)\b", re.I)
_KHU_BAC_RE = re.compile(r"\b(?:thuận\s*an|tam\s*giang|đầm\s*chuồn)\b", re.I)
_KHU_TAY_RE = re.compile(
    r"\b(?:kim\s*long|thủy\s*xuân|thiên\s*mụ|vọng\s*cảnh|tự\s*đức|khải\s*định|minh\s*mạng)\b", re.I
)
_KHU_TRUNG_TAM_RE = re.compile(
    r"\b(?:đại\s*nội|kinh\s*thành|sông\s*hương|trung\s*tâm|bờ\s*nam|bờ\s*bắc|phố\s*đi\s*bộ|"
    r"lê\s*lợi|nguyễn\s*huệ|hùng\s*vương|tràng\s*tiền|trường\s*tiền|đông\s*ba)\b",
    re.I,
)
_HANG_HOMESTAY_RE = re.compile(r"\bhomestay\b", re.I)
_HANG_CAO_RE = re.compile(r"\b(?:[45]\s*sao|4\s*[-–]\s*5\s*sao|cao\s*cấp|resort|sang\s*trọng)\b", re.I)
_HANG_VUA_RE = re.compile(r"\b(?:[23]\s*sao|2\s*[-–]\s*3\s*sao|tầm\s*trung)\b", re.I)
_HANG_BINH_DAN_RE = re.compile(r"\b(?:1\s*sao|bình\s*dân|giá\s*rẻ|tiết\s*kiệm|nhà\s*nghỉ)\b", re.I)

BO_LOC_NHOM_DAT_CHO = (
    {"gia_tri": "tat_ca", "nhan": "Tất cả"},
    {"gia_tri": "cao", "nhan": "4–5 sao"},
    {"gia_tri": "vua", "nhan": "2–3 sao"},
    {"gia_tri": "homestay", "nhan": "Homestay"},
)


def tao_the_co_so(
    c: dict,
    *,
    ngay_di: str | None = None,
    so_ngay: int = 2,
    nguoi_lon: int | None = None,
    tre_em: int = 0,
    vi_tri: str = "",
) -> dict:
    """Dựng dict cơ sở lưu trú chuẩn 3 nút (`tim_gia`, `booking`, `ban_do`) qua `itinerary_lodging`."""
    from llm import itinerary_lodging as ltl

    links = ltl.tao_deep_links_co_so(
        c["ten"],
        dia_chi=c.get("dia_chi"),
        ngay_di=ngay_di,
        so_ngay=so_ngay,
        nguoi_lon=nguoi_lon,
        tre_em=tre_em,
    )
    out = {
        "ten": c["ten"],
        "xep_hang": c.get("xep_hang", ""),
        "dia_chi": c.get("dia_chi", ""),
        "anh": c.get("anh"),
        "link": links["tim_gia"],
        "map_url": links["ban_do"],
        "deep_links": links,
    }
    if vi_tri:
        out["vi_tri"] = vi_tri
    if c.get("nguon"):
        out["nguon"] = c["nguon"]
    return out


def _phan_tich_dat_cho(cau: str, bang_v2) -> tuple[str, str, str]:
    q = " ".join((cau or "").split())
    if _KHU_NAM_RE.search(q):
        khu = "ven_bien_nam"
    elif _KHU_BAC_RE.search(q):
        khu = "ven_bien_bac"
    elif _KHU_TAY_RE.search(q):
        khu = "phia_tay"
    elif _KHU_TRUNG_TAM_RE.search(q):
        khu = "trung_tam"
    else:
        khu = "bat_ky"

    if _HANG_HOMESTAY_RE.search(q):
        hang = "homestay"
    elif _HANG_CAO_RE.search(q):
        hang = "cao"
    elif _HANG_VUA_RE.search(q):
        hang = "vua"
    elif _HANG_BINH_DAN_RE.search(q):
        hang = "binh_dan"
    else:
        hang = "tat_ca"

    gan_diem = ""
    if bang_v2 is not None:
        q_cf = q.casefold()
        for d in bang_v2.diem:
            if d["ten"].casefold() in q_cf:
                gan_diem = d["id"]
                break
    return khu, gan_diem, hang


def goi_y_dat_cho(cau: str, bang_luu_tru: dict | None, bang_v2=None) -> dict | None:
    """Lọc 0 USD 3–5 cơ sở lưu trú thật khớp khu vực/hạng cho lượt từ chối `dat_cho` + pool lọc client-side."""
    if not bang_luu_tru or not bang_luu_tru.get("co_so"):
        return None
    from llm import itinerary_lodging as ltl
    from llm import lodging_recommendations as gylt

    khu, gan_diem, hang = _phan_tich_dat_cho(cau, bang_v2)
    chon, bo_loc, da_noi_hang = gylt.loc_co_so_chi_tiet(
        bang_luu_tru, bang_v2, khu=khu, gan_diem=gan_diem, hang_sao=hang, toi_da=5,
    )
    if not chon:
        return None

    cum_mt = (
        bang_v2.theo_id[gan_diem]["cum"]
        if (gan_diem and bang_v2 is not None and gan_diem in bang_v2.theo_id)
        else None
    )

    def _to_card(c: dict) -> dict:
        cum_ref = cum_mt or c.get("cum_gan")
        km_val = gylt.km_den(c, cum_ref)
        cum_entry = bang_v2.cum.get(cum_ref) if (bang_v2 is not None and cum_ref) else cum_ref
        ten_cum = cum_entry.get("ten") if isinstance(cum_entry, dict) else (cum_entry or cum_ref)
        vi_tri = f"cách cụm {ten_cum} khoảng {km_val:.1f} km" if (ten_cum and km_val < 999.0) else ""
        return tao_the_co_so(c, vi_tri=vi_tri)

    co_so_cards = [_to_card(c) for c in chon]
    seen = {(c["ten"], c.get("dia_chi", "")) for c in chon}
    ung_vien = list(co_so_cards)
    for tier in ("cao", "vua", "homestay", "binh_dan"):
        extra, _, _ = gylt.loc_co_so_chi_tiet(
            bang_luu_tru, bang_v2, khu=khu, gan_diem=gan_diem, hang_sao=tier, toi_da=5,
        )
        for c in extra:
            key = (c["ten"], c.get("dia_chi", ""))
            if key not in seen:
                seen.add(key)
                ung_vien.append(_to_card(c))

    return {
        "khu": khu,
        "bo_loc": bo_loc,
        "da_noi_hang": da_noi_hang,
        "co_so": co_so_cards,
        "ung_vien": ung_vien,
        "bo_loc_nhom": [dict(x) for x in BO_LOC_NHOM_DAT_CHO],
        "nhan": ltl.NHAN,
    }
