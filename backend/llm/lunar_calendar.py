"""Ngày + âm lịch Việt Nam cho trợ lý (Phase 9 T1, plan `docs/superpowers/plans/2026-11-08-phase-9-t1-ngay-plan.md`).

**Code** tính ngày và đổi dương ↔ âm; model chỉ gửi số + loại lịch, không tự đổi. Lịch âm Việt Nam (UTC+7) bằng
`lunar-vn` 1.4.0 (bản Python của thuật toán Hồ Ngọc Đức, MIT, 0 phụ thuộc). Không dùng thư viện lịch Trung Quốc
(UTC+8 lệch Tết 1985, 2007).

Chỉ nhận năm **1976–2100** (khớp mọi năm từ 1966; trước 1976 hai miền dùng lịch khác nhau) ⇒ câu cố định, không đoán.
"""
import datetime as dt
import re
import unicodedata
from typing import Literal

from core.prompt_messages import VIETNAM_TZ
from core.prompt_messages import WEEKDAYS as THU  # dùng lại bảng tên thứ của `today_line`
from lunar_vn import LunarDate, can_chi, lunar_to_solar, solar_to_lunar

NAM_MIN, NAM_MAX = 1976, 2100
TEN_THANG_AM = {1: "Giêng", 12: "Chạp"}
CAU_NGOAI_KHOANG = (
    f"Mình chỉ đổi được ngày từ năm {NAM_MIN} đến {NAM_MAX} (trước {NAM_MIN} lịch âm hai miền khác nhau)."
)
CAU_NGAY_SAI = "Ngày này không có trong lịch."


def hom_nay(now: dt.datetime | None = None) -> dt.date:
    """Ngày hôm nay theo giờ Việt Nam (nhận `now` để test được ca qua nửa đêm)."""
    return (now or dt.datetime.now(VIETNAM_TZ)).astimezone(VIETNAM_TZ).date()


def _thang_am(am: LunarDate) -> str:
    ten = TEN_THANG_AM.get(am.month, str(am.month))
    return f"tháng {ten}" + (" (nhuận)" if am.leap else "")


def mo_ta(ngay: dt.date) -> str:
    """Một ngày dương ⇒ một dòng chữ do code dựng: thứ, ngày dương, ngày âm, năm can chi (theo năm âm)."""
    am = solar_to_lunar(ngay)
    return (
        f"{THU[ngay.weekday()]}, {ngay:%d/%m/%Y} dương lịch — ngày {am.day} {_thang_am(am)} âm lịch, "
        f"năm {can_chi.get_year_can_chi(am.year)}"
    )


def ngay_duong(ngay: int, thang: int, nam: int, loai: Literal["duong", "am"], nhuan: bool = False) -> dt.date | str:
    """Ngày người dùng nêu (dương hoặc âm) ⇒ ngày dương, hoặc câu cố định khi ngoài khoảng / không có ngày đó."""
    if not NAM_MIN <= nam <= NAM_MAX:
        return CAU_NGOAI_KHOANG
    if not (1 <= ngay <= 31 and 1 <= thang <= 12):
        return CAU_NGAY_SAI
    try:
        if loai == "duong":
            return CAU_NGAY_SAI if nhuan else dt.date(nam, thang, ngay)
        am = LunarDate(ngay, thang, nam, nhuan)
        duong = lunar_to_solar(am)
    except ValueError:
        return CAU_NGAY_SAI
    # `lunar_to_solar` không kiểm số ngày của tháng âm (30 ở tháng 29 ngày ⇒ sang tháng sau) ⇒ đổi ngược để kiểm
    if solar_to_lunar(duong) != am:
        return CAU_NGAY_SAI
    return duong if NAM_MIN <= duong.year <= NAM_MAX else CAU_NGOAI_KHOANG


def doi(ngay: int, thang: int, nam: int, loai: Literal["duong", "am"], nhuan: bool = False) -> str:
    """Đổi một ngày người dùng nêu ⇒ dòng chữ của `mo_ta`, hoặc câu cố định."""
    d = ngay_duong(ngay, thang, nam, loai, nhuan)
    return d if isinstance(d, str) else mo_ta(d)


def so_voi_hom_nay(ngay: dt.date, hom: dt.date) -> str:
    """Phép so trước / sau do **code** làm."""
    n = (ngay - hom).days
    return "là hôm nay" if n == 0 else (f"còn {n} ngày nữa" if n > 0 else f"đã qua {-n} ngày")


# Dò từ chỉ ngày (code — chỉ khi có mới đưa công cụ cho model).
_TU_NGAY = re.compile(
    r"(?<!\w)(?:hôm nay|bữa nay|hôm qua|(?:sáng|trưa|chiều|tối|đêm) nay|bây giờ|lúc này|hiện giờ|sắp tới|"
    r"ngày mai|sáng mai|trưa mai|chiều mai|tối mai|ngày kia|tuần (?:này|sau|tới|trước)|cuối tuần|"
    r"tháng (?:này|sau|tới|trước)|năm (?:nay|sau|tới|ngoái)|sang năm(?!\s*\d)|chủ nhật|rằm|mùng|mồng|"
    r"âm lịch|dương lịch|lịch âm|lịch dương|tết)(?!\w)"
    r"|(?<!\w)(?:ngày|hôm|sáng|trưa|chiều|tối|đêm|từ|đến|tới|vào|dịp|qua)\s+\d{1,2}/\d{1,2}\b"
    r"|\b\d{1,2}/\d{1,2}/\d{2,4}\b",
    re.IGNORECASE,
)
# "thứ hai / thứ 3…" là ngày trong tuần TRỪ KHI đứng sau danh từ chỉ thứ tự
_THU = re.compile(r"thứ\s+(?:hai|ba|tư|năm|sáu|bảy|[2-7])(?!\w)", re.IGNORECASE)
_THU_TU = {
    "vua", "đời", "lần", "mùa", "người", "con", "bậc", "tầng", "hạng", "giải", "lớp", "phần", "chương",
    "tập", "vị", "đợt", "kỳ", "khóa", "khoá", "cấp", "hàng", "số", "ngôi", "đứng", "xếp", "thế", "hệ",
    "chúa", "hoàng", "chiếc", "cái", "điều", "bước", "vòng", "trận",
    "quán", "điểm", "món", "bánh", "cơ sở", "buổi", "nơi", "chỗ", "lăng", "chùa", "đền", "tiệm", "sạn",
    "tàng", "homestay", "câu", "mục", "ý", "dòng", "bài", "chặng", "lượt", "chọn", "án",
}
_THU_TU_TRUOC = re.compile(
    r"(?<!\w)(?:"
    + "|".join(re.escape(x).replace(r"\ ", r"\s+") for x in sorted(_THU_TU, key=len, reverse=True))
    + r")$",
    re.IGNORECASE,
)


def co_tu_ngay(text: str) -> bool:
    text = unicodedata.normalize("NFC", text)
    if _TU_NGAY.search(text):
        return True
    return any(not _THU_TU_TRUOC.search(text[: m.start()].rstrip()) for m in _THU.finditer(text))


def co_tu_ngay_luot(query: str, history) -> bool:
    """Câu cuối **hoặc câu hỏi liền trước** có từ chỉ ngày ("còn tuần sau thì sao?")."""
    return co_tu_ngay(query) or bool(history and co_tu_ngay(history[-1][0]))


def _ngan(d: dt.date) -> str:
    am = solar_to_lunar(d)
    return f"{THU[d.weekday()]}, {d:%d/%m/%Y} (ngày {am.day} {_thang_am(am)} âm)"


_KHOANG = re.compile(r"(?<!\w)(tuần này|tuần sau|tuần tới|tháng này)(?!\w)", re.IGNORECASE)


def khoang_ngay(cau: str, hom: dt.date) -> list[str]:
    """Câu có "tuần này / tuần sau / tuần tới / tháng này" ⇒ code ghi ngày đầu / cuối (dương + âm)."""
    cum = {m.lower() for m in _KHOANG.findall(unicodedata.normalize("NFC", cau))}
    dong = []
    dau_tuan = hom - dt.timedelta(days=hom.weekday())
    if "tuần này" in cum:
        dong.append(f"Tuần này: từ {_ngan(dau_tuan)} đến {_ngan(dau_tuan + dt.timedelta(days=6))}.")
    if cum & {"tuần sau", "tuần tới"}:
        cuoi_sau = dau_tuan + dt.timedelta(days=13)
        dong.append(f"Tuần sau: từ {_ngan(dau_tuan + dt.timedelta(days=7))} đến {_ngan(cuoi_sau)}.")
    if "tháng này" in cum:
        dau = hom.replace(day=1)
        cuoi = (dau + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)
        dong.append(f"Tháng này (dương lịch): từ {_ngan(dau)} đến {_ngan(cuoi)}.")
        am = solar_to_lunar(hom)
        dau_am = lunar_to_solar(LunarDate(1, am.month, am.year, am.leap))
        cuoi_am = dau_am + dt.timedelta(days=28)
        while solar_to_lunar(cuoi_am + dt.timedelta(days=1)).day != 1:
            cuoi_am += dt.timedelta(days=1)
        dong.append(f"Tháng âm hiện tại ({_thang_am(am)}): từ {_ngan(dau_am)} đến {_ngan(cuoi_am)}.")
    return dong


_NAM_NAY = re.compile(r"(?<!\w)năm nay(?!\w)", re.IGNORECASE)
GHI_CHU_NAM = (
    'Ghi chú: người dùng không nêu năm cụ thể (hoặc nói "năm nay" với ngày âm) ⇒ trả lời ghi rõ năm của từng ngày; '
    "lần gần nhất đã qua thì nói là đã qua, rồi nêu lần sắp tới."
)


def _hai_lan(
    ngay: int,
    thang: int,
    loai: str,
    thang_nhuan: bool,
    hom: dt.date,
    lich: str,
    nhuan: str,
    nhan: str = "Ngày được hỏi",
    ghi_chu: bool = True,
) -> list[str]:
    """Không nêu năm ⇒ lần gần nhất đã qua (hoặc hôm nay) và lần sắp tới."""
    goc = solar_to_lunar(hom).year if loai == "am" else hom.year
    ngays = sorted({
        d
        for y in (goc - 1, goc, goc + 1)
        if isinstance(d := ngay_duong(ngay, thang, y, loai, thang_nhuan), dt.date)
    })
    qua = [d for d in ngays if d <= hom]
    toi = [d for d in ngays if d > hom]
    if not qua and not toi:
        return [f"{nhan} ({lich} lịch {ngay}/{thang}{nhuan}): {ngay_duong(ngay, thang, goc, loai, thang_nhuan)}"]
    dong = []
    if qua:
        dong.append(
            f"{nhan} ({lich} lịch {ngay}/{thang}{nhuan}) — lần gần nhất: "
            f"{mo_ta(qua[-1])} — {so_voi_hom_nay(qua[-1], hom)} (so với hôm nay)"
        )
    if toi:
        dong.append(
            f"{nhan} ({lich} lịch {ngay}/{thang}{nhuan}) — lần sắp tới: "
            f"{mo_ta(toi[0])} — {so_voi_hom_nay(toi[0], hom)} (so với hôm nay)"
        )
    if qua and toi and ghi_chu:
        dong.append(GHI_CHU_NAM)
    return dong


def ket_qua(
    loai: Literal["hom_nay", "duong", "am"],
    ngay: int,
    thang: int,
    nam: int,
    thang_nhuan: bool,
    now: dt.datetime | None = None,
    cau: str = "",
) -> str:
    """Chữ trả cho model (do code dựng): luôn có dòng hôm nay; `loai` khác `hom_nay` ⇒ thêm dòng ngày được đổi."""
    hom = hom_nay(now)
    dong = [f"Hôm nay (giờ Việt Nam): {mo_ta(hom)}.", *khoang_ngay(cau, hom)]
    lich = "âm" if loai == "am" else "dương"
    nhuan = ", tháng nhuận" if thang_nhuan else ""
    if loai != "hom_nay" and nam:
        d = ngay_duong(ngay, thang, nam, loai, thang_nhuan)
        chu = d if isinstance(d, str) else f"{mo_ta(d)} — {so_voi_hom_nay(d, hom)} (so với hôm nay)"
        dong.append(f"Ngày được hỏi ({lich} lịch {ngay}/{thang}/{nam}{nhuan}): {chu}")
    if loai != "hom_nay" and (not nam or (loai == "am" and _NAM_NAY.search(unicodedata.normalize("NFC", cau)))):
        dong += _hai_lan(ngay, thang, loai, thang_nhuan, hom, lich, nhuan)
    return "\n".join(dong)


# ---------- Lịch tính sẵn trước lần gọi model đầu (T1 nhanh) ----------
_SO_THANG = {
    "giêng": 1, "hai": 2, "ba": 3, "tư": 4, "năm": 5, "sáu": 6,
    "bảy": 7, "tám": 8, "chín": 9, "mười": 10, "mười một": 11, "mười hai": 12, "chạp": 12,
}
_THANG = r"(mười một|mười hai|mười|giêng|chạp|hai|ba|tư|năm(?!\s+(?:nay|sau|tới|ngoái))|sáu|bảy|tám|chín|\d{1,2})(?!\w)"
_NHUAN = r"(\s*\(?\s*nhuận\s*\)?)?"
_AM_TIEN_TO = re.compile(
    rf"(?<!\w)(?:(rằm)|(?:mùng|mồng)\s+(\d{{1,2}}))\s+tháng\s+{_THANG}{_NHUAN}(\s+âm(?!\w))?",
    re.IGNORECASE,
)
_AM_HAU_TO = re.compile(
    rf"(?<!\w)ngày\s+(\d{{1,2}})(?:\s*(?:[-–]|đến|hoặc)\s*\d{{1,2}})?\s+tháng\s+{_THANG}{_NHUAN}\s+âm(?!\w)",
    re.IGNORECASE,
)
_AM_SO = re.compile(r"(?<![\d/])(\d{1,2})/(\d{1,2})\s*âm(?!\w)", re.IGNORECASE)
_TET = re.compile(
    r"(?<!\w)(?:(?:mùng|mồng)\s+([1-9])\s+)?tết"
    r"(?!\s+(?:trung thu|đoan ngọ|hàn thực|thanh minh|ông công|táo|dương|tây|độc lập))(?!\w)",
    re.IGNORECASE,
)
_RAM_TUONG_DOI = re.compile(r"(?<!\w)rằm tháng (này|tới|sau)(?!\w)", re.IGNORECASE)
_NAM_SO = re.compile(r"(?<!\d)(\d{4})(?!\d)")
_TUAN_NAY = re.compile(
    r"(?<!\w)(?:tuần này|cuối tuần|chủ nhật này|thứ (?:hai|ba|tư|năm|sáu|bảy|[2-7]) này)(?!\w)",
    re.IGNORECASE,
)
_TUAN_SAU = re.compile(r"(?<!\w)tuần (?:sau|tới)(?!\w)", re.IGNORECASE)
_NAM_SAU = re.compile(r"(?<!\w)(?:năm (?:sau|tới)|sang năm(?!\s*\d))(?!\w)", re.IGNORECASE)
SO_NGAY_AM_TOI_DA = 6


def _thang_so(chu: str) -> int:
    return _SO_THANG.get(chu.lower()) or int(chu)


def _ngay_am(text: str, cau_hoi: bool) -> list[tuple[int, int, bool]]:
    """(ngày, tháng, nhuận) âm lịch theo thứ tự xuất hiện. Câu hỏi thêm dạng Tết."""
    gap = []
    for m in _AM_TIEN_TO.finditer(text):
        if not m.group(1) and m.group(3).isdigit() and not m.group(5):
            continue
        gap.append((m.start(), 15 if m.group(1) else int(m.group(2)), _thang_so(m.group(3)), bool(m.group(4))))
    for m in _AM_HAU_TO.finditer(text):
        gap.append((m.start(), int(m.group(1)), _thang_so(m.group(2)), bool(m.group(3))))
    for m in _AM_SO.finditer(text):
        gap.append((m.start(), int(m.group(1)), int(m.group(2)), False))
    if cau_hoi:
        for m in _TET.finditer(text):
            gap.append((m.start(), int(m.group(1) or 1), 1, False))
    return [(d, t, n) for _, d, t, n in sorted(gap)]


def _thang_am_sau(hom: dt.date) -> LunarDate:
    """Ngày 1 của tháng âm sau tháng âm hiện tại (tháng âm 29 hoặc 30 ngày ⇒ dò bằng code)."""
    am = solar_to_lunar(hom)
    d = lunar_to_solar(LunarDate(1, am.month, am.year, am.leap)) + dt.timedelta(days=29)
    while solar_to_lunar(d).day != 1:
        d += dt.timedelta(days=1)
    return solar_to_lunar(d)


def lich_san(cau: str, ngu_canh: str, now: dt.datetime | None = None) -> tuple[list[str], int]:
    """Các dòng lịch do code dựng cho một lượt có từ chỉ ngày ⇒ (dòng, số ngày âm đã đổi)."""
    cau, ngu_canh = unicodedata.normalize("NFC", cau), unicodedata.normalize("NFC", ngu_canh)
    hom = hom_nay(now)
    dong = [f"Hôm nay (giờ Việt Nam): {mo_ta(hom)}.", f"Ngày mai: {mo_ta(hom + dt.timedelta(days=1))}."]
    dau_tuan = hom - dt.timedelta(days=hom.weekday())
    if _TUAN_NAY.search(cau):
        dong += [f"Tuần này — {_ngan(dau_tuan + dt.timedelta(days=k))}." for k in range(7)]
    if _TUAN_SAU.search(cau):
        dong += [f"Tuần sau — {_ngan(dau_tuan + dt.timedelta(days=7 + k))}." for k in range(7)]
    for m in _RAM_TUONG_DOI.finditer(cau):
        am = solar_to_lunar(hom) if m.group(1).lower() == "này" else _thang_am_sau(hom)
        d = lunar_to_solar(LunarDate(15, am.month, am.year, am.leap))
        dong.append(
            f"Rằm tháng {m.group(1).lower()} (ngày 15 {_thang_am(am)} âm lịch): "
            f"{mo_ta(d)} — {so_voi_hom_nay(d, hom)} (so với hôm nay)."
        )

    nam_hoi = sorted({y for y in map(int, _NAM_SO.findall(cau)) if NAM_MIN <= y <= NAM_MAX})
    nam_am = solar_to_lunar(hom).year
    nam_noi = (
        ([("năm âm lịch nay", nam_am)] if _NAM_NAY.search(cau) else [])
        + ([("năm âm lịch sau", nam_am + 1)] if _NAM_SAU.search(cau) else [])
    )
    da_co, n_am = set(), 0
    for nguon, nhan in ((_ngay_am(cau, True), "Ngày được hỏi"), (_ngay_am(ngu_canh, False), "Ngày âm trong tài liệu")):
        for ngay, thang, nhuan in nguon:
            if (ngay, thang, nhuan) in da_co or n_am >= SO_NGAY_AM_TOI_DA:
                continue
            da_co.add((ngay, thang, nhuan))
            n_am += 1
            chu_nhuan = ", tháng nhuận" if nhuan else ""
            for ten, nam in nam_noi:
                d = ngay_duong(ngay, thang, nam, "am", nhuan)
                chu = d if isinstance(d, str) else f"{mo_ta(d)} — {so_voi_hom_nay(d, hom)} (so với hôm nay)"
                can_chi_txt = can_chi.get_year_can_chi(nam)
                dong.append(f"{nhan} — {ten} ({can_chi_txt}, âm lịch {ngay}/{thang}/{nam}{chu_nhuan}): {chu}")
            dong += _hai_lan(ngay, thang, "am", nhuan, hom, "âm", chu_nhuan, nhan=nhan, ghi_chu=False)
            for nam in nam_hoi:
                d = ngay_duong(ngay, thang, nam, "am", nhuan)
                chu = d if isinstance(d, str) else f"{mo_ta(d)} — {so_voi_hom_nay(d, hom)} (so với hôm nay)"
                dong.append(f"{nhan} (âm lịch {ngay}/{thang}/{nam}{chu_nhuan}): {chu}")
    if n_am:
        dong.append(GHI_CHU_NAM)
    return dong, n_am


# Nguồn trong sổ nguồn: câu trả lời chỉ có ngày vẫn phải có [n] để qua bộ kiểm citation
TIEU_DE_NGUON = "Lịch dương – âm (giờ Việt Nam)"
MUC_NGUON = "Ngày và âm lịch Việt Nam"
NGUON_SOURCE = "he-thong-lich"  # `source` của nguồn — không thuộc tiền tố H4c, không phải bài kho (không `bai_id`)
