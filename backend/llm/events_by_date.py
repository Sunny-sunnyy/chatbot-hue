"""Cờ `su_kien_theo_ngay` — tra bảng lễ hội / hoạt động theo tuần khi hỏi khoảng ngày cụ thể.

Đổi ngày âm ⇒ dương bằng `llm/lunar_calendar.py`, đăng thành một nguồn trong ngữ cảnh trước lần gọi model đầu.
Hàm thuần: bảng + câu gõ + ngày hôm nay ⇒ các dòng nguồn.
"""
import datetime as dt
import json
import re
import unicodedata
from pathlib import Path

from llm import lunar_calendar as nl

TIEU_DE_NGUON = "Lịch lễ hội & hoạt động theo ngày"
MUC_NGUON = "Lễ hội có ngày hằng năm và hoạt động lặp theo tuần"
NGUON_SOURCE = "he-thong-su-kien"  # `source` của nguồn — không phải bài kho (không `bai_id`)
KHOANG_TOI_DA = 62  # ngày; khoảng hỏi dài hơn ⇒ không tra
CAU_CUOI = (
    "Ngày trên do hệ thống đổi từ ngày ghi trong bài của kho; ban tổ chức có thể đổi ngày từng năm. "
    "Lễ hội tổ chức theo kế hoạch từng năm và sự kiện chỉ có một lần không nằm trong danh sách này."
)

_THANG_CHU = {
    "giêng": 1, "hai": 2, "ba": 3, "tư": 4, "năm": 5, "sáu": 6,
    "bảy": 7, "tám": 8, "chín": 9, "mười": 10, "mười một": 11, "chạp": 12, "mười hai": 12,
}
# Từ hỏi LỄ HỘI / SỰ KIỆN — "có gì không" chỉ tính khi đứng CUỐI câu.
_HOI = re.compile(
    r"(?<!\w)(?:lễ hội|sự kiện|festival|hội hè|"
    r"hoạt động (?:gì|nào|văn hoá|văn hóa|vui chơi|giải trí)|"
    r"chương trình (?:gì|nào|biểu diễn|nghệ thuật)|"
    r"biểu diễn (?:gì|nào)|có gì (?:vui|chơi|hay|đặc biệt|đáng xem|diễn ra)|"
    r"có gì (?:không|ko|k)\s*[?.!]*$|(?:ở|tại) huế có gì\s*\??$)",
    re.I,
)
_KHONG_HOI = re.compile(
    r"(?<!\w)(?:thời tiết|mưa|nắng|bão|lũ|lụt|giông|dông|nhiệt độ|giá vé|bao nhiêu tiền|mở cửa|đóng cửa)(?!\w)",
    re.I,
)
_QUA_KHU = re.compile(
    r"(?<!\w)(?:năm ngoái|năm trước|năm rồi|hôm qua|hôm kia|tuần trước|tuần rồi|"
    r"tháng trước|tháng rồi|vừa rồi|vừa qua|đã qua|trước đây|hồi (?:đó|trước|xưa))(?!\w)",
    re.I,
)
_NGAY_SO = re.compile(r"(?<![\d/])(\d{1,2})/(\d{1,2})(?:/(\d{4}))?(?![\d/])")
_NGAY_CHU = re.compile(r"(?<!\w)ngày\s+(\d{1,2})\s+tháng\s+(\d{1,2})(?:\s+năm\s+(\d{4}))?(?!\s*âm)(?!\w)", re.I)
_THANG_AM = re.compile(r"(?<!\w)tháng\s+(giêng|chạp|\d{1,2})\s+âm(?:\s+lịch)?(?!\w)", re.I)
_THANG_DUONG = re.compile(r"(?<!\w)tháng\s+(\d{1,2})(?:\s+năm\s+(\d{4}))?(?!\s*âm)(?!\w)", re.I)


def nap_bang(path: Path) -> tuple[dict, ...]:
    """Đọc bảng; sai khuôn ⇒ ném ngay lúc khởi động."""
    dong = json.loads(Path(path).read_text(encoding="utf-8"))["dong"]
    for d in dong:
        if d["lich"] == "tuan":
            assert d["thu"] and all(0 <= t <= 6 for t in d["thu"]), d["ten"]
        else:
            assert d["lich"] in ("am", "duong") and len(d["tu"]) == 2 and len(d["den"]) == 2, d["ten"]
        assert d["ten"] and d["bai"] and d["chu"], d
    return tuple(dong)


def hoi_su_kien(cau: str) -> bool:
    return bool(_HOI.search(cau)) and not _KHONG_HOI.search(cau) and not _QUA_KHU.search(cau)


def _cuoi_thang_am(dau: dt.date) -> dt.date:
    am = nl.solar_to_lunar(dau)
    d = dau + dt.timedelta(days=28)
    while (nxt := nl.solar_to_lunar(d + dt.timedelta(days=1))).month == am.month and nxt.leap == am.leap:
        d += dt.timedelta(days=1)
    return d


def _span_overlaps(m: re.Match, da_nhan: list[tuple[int, int]]) -> bool:
    return any(m.start() < b and a < m.end() for a, b in da_nhan)


def _add_explicit_date_ranges(c: str, hom: dt.date, ra: list, da_nhan: list) -> None:
    for mau in (_NGAY_SO, _NGAY_CHU):
        for m in mau.finditer(c):
            if _span_overlaps(m, da_nhan):
                continue
            nam = int(m.group(3)) if m.group(3) else hom.year
            try:
                d = dt.date(nam, int(m.group(2)), int(m.group(1)))
            except ValueError:
                da_nhan.append((m.start(), m.end()))
                continue
            if not m.group(3) and d < hom:
                d = dt.date(nam + 1, d.month, d.day)
            da_nhan.append((m.start(), m.end()))
            ra.append((m.start(), d, d, f"ngày {d:%d/%m/%Y}", True))


def _add_lunar_month_ranges(c: str, hom: dt.date, ra: list, da_nhan: list) -> None:
    for m in _THANG_AM.finditer(c):
        if _span_overlaps(m, da_nhan):
            continue
        thang = _THANG_CHU.get(m.group(1)) or int(m.group(1))
        da_nhan.append((m.start(), m.end()))
        if not 1 <= thang <= 12:
            continue
        nam_am = nl.solar_to_lunar(hom).year
        for nam in (nam_am, nam_am + 1):
            dau = nl.ngay_duong(1, thang, nam, "am")
            if isinstance(dau, dt.date) and (cuoi := _cuoi_thang_am(dau)) >= hom:
                ra.append((m.start(), dau, cuoi, f"tháng {m.group(1)} âm lịch", False))
                break


def _add_solar_month_ranges(c: str, hom: dt.date, ra: list, da_nhan: list) -> None:
    mot = dt.timedelta(days=1)
    cuoi_thang = (hom.replace(day=1) + dt.timedelta(days=32)).replace(day=1) - mot
    dau_thang_sau = (hom.replace(day=1) + dt.timedelta(days=32)).replace(day=1)
    cuoi_thang_sau = (dau_thang_sau + dt.timedelta(days=32)).replace(day=1) - mot
    for mau, tu, den, nhan in (
        (r"(?<!\w)tháng này(?!\w)", hom, cuoi_thang, "tháng này (từ hôm nay)"),
        (r"(?<!\w)tháng (?:sau|tới)(?!\w)", dau_thang_sau, cuoi_thang_sau, "tháng sau"),
    ):
        for m in re.finditer(mau, c):
            if not _span_overlaps(m, da_nhan):
                da_nhan.append((m.start(), m.end()))
                ra.append((m.start(), tu, den, nhan, False))
    for m in _THANG_DUONG.finditer(c):
        if _span_overlaps(m, da_nhan):
            continue
        thang = int(m.group(1))
        if not 1 <= thang <= 12:
            continue
        nam = int(m.group(2)) if m.group(2) else (hom.year if thang >= hom.month else hom.year + 1)
        dau = dt.date(nam, thang, 1)
        da_nhan.append((m.start(), m.end()))
        ra.append((m.start(), dau, (dau + dt.timedelta(days=32)).replace(day=1) - mot, f"tháng {thang}/{nam}", False))


def _cac_khoang(c: str, hom: dt.date) -> list[tuple[int, dt.date, dt.date, str, bool]]:
    """Mọi khoảng ngày chữ `c` nêu ⇒ [(vị trí, từ, đến, nhãn, là MỘT ngày ghi số)]."""
    mot = dt.timedelta(days=1)
    dau_tuan = hom - dt.timedelta(days=hom.weekday())
    ra: list[tuple[int, dt.date, dt.date, str, bool]] = []
    da_nhan: list[tuple[int, int]] = []
    _add_explicit_date_ranges(c, hom, ra, da_nhan)
    for mau, tu, den, nhan in (
        (r"(?<!\w)(?:hôm nay|bữa nay|(?:sáng|trưa|chiều|tối|đêm) nay)(?!\w)", hom, hom, "hôm nay"),
        (r"(?<!\w)(?:ngày mai|(?:sáng|trưa|chiều|tối|đêm) mai)(?!\w)", hom + mot, hom + mot, "ngày mai"),
        (r"(?<!\w)cuối tuần (?:sau|tới)(?!\w)", dau_tuan + 12 * mot, dau_tuan + 13 * mot, "cuối tuần sau"),
        (r"(?<!\w)cuối tuần(?!\w)", max(hom, dau_tuan + 5 * mot), dau_tuan + 6 * mot, "cuối tuần này"),
        (r"(?<!\w)tuần (?:sau|tới)(?!\w)", dau_tuan + 7 * mot, dau_tuan + 13 * mot, "tuần sau"),
        (r"(?<!\w)tuần này(?!\w)", hom, dau_tuan + 6 * mot, "tuần này (từ hôm nay)"),
    ):
        for m in re.finditer(mau, c):
            if not _span_overlaps(m, da_nhan):
                da_nhan.append((m.start(), m.end()))
                ra.append((m.start(), tu, den, nhan, False))
    _add_lunar_month_ranges(c, hom, ra, da_nhan)
    _add_solar_month_ranges(c, hom, ra, da_nhan)
    return ra


def _mot_khoang(ds: list) -> tuple[dt.date, dt.date, str] | None:
    """Một khoảng từ các khoảng một đoạn chữ nêu."""
    if not ds:
        return None
    if len(ds) >= 2 and all(x[1] == x[2] for x in ds):
        tu, den = min(x[1] for x in ds), max(x[1] for x in ds)
        if tu != den:
            return tu, den, f"từ {tu:%d/%m/%Y} đến {den:%d/%m/%Y}"
    _, tu, den, nhan, _ = max(ds, key=lambda x: ((x[2] - x[1]).days, -x[0]))
    return tu, den, nhan


def khoang_hoi(cau: str, hom: dt.date) -> tuple[dt.date, dt.date, str] | None:
    """Khoảng ngày câu gõ nêu ⇒ (từ, đến, nhãn); ưu tiên khoảng ngay trong câu có từ hỏi sự kiện."""
    chu = unicodedata.normalize("NFC", cau).casefold()
    cau_con = [" ".join(x.split()) for x in re.split(r"(?<=[.?!…])\s+|\n+", chu) if x.strip()]
    for x in cau_con:
        if _HOI.search(x) and (k := _mot_khoang(_cac_khoang(x, hom))) is not None:
            return k
    ca_tin = _cac_khoang(" ".join(chu.split()), hom)
    return ca_tin[0][1:4] if ca_tin else None


def _ngay(lich: str, ngay: int, thang: int, nam: int) -> dt.date | None:
    """Ngày dương của (ngày, tháng) theo lịch của dòng trong năm `nam`."""
    for lui in range(3):
        if lich == "am":
            d = nl.ngay_duong(ngay - lui, thang, nam, "am")
            if isinstance(d, dt.date):
                return d
        else:
            try:
                return dt.date(nam, thang, ngay - lui)
            except ValueError:
                continue
    return None


def cac_lan(dong: dict, quanh: dt.date) -> list[tuple[dt.date, dt.date]]:
    """Các lần diễn ra (dương lịch) của một dòng có ngày hằng năm quanh ngày `quanh`."""
    nam0 = nl.solar_to_lunar(quanh).year if dong["lich"] == "am" else quanh.year
    lan = []
    for nam in (nam0 - 1, nam0, nam0 + 1):
        tu = _ngay(dong["lich"], dong["tu"][0], dong["tu"][1], nam)
        vat_nam = (dong["den"][1], dong["den"][0]) < (dong["tu"][1], dong["tu"][0])
        den = _ngay(dong["lich"], dong["den"][0], dong["den"][1], nam + 1 if vat_nam else nam)
        if tu and den:
            lan.append((tu, den))
    return lan


def _d(d: dt.date) -> str:
    return f"{nl.THU[d.weekday()]} {d:%d/%m/%Y}"


def _khoang(tu: dt.date, den: dt.date) -> str:
    return _d(tu) if tu == den else f"từ {_d(tu)} đến {_d(den)}"


def tra(bang: tuple[dict, ...], tu: dt.date, den: dt.date) -> dict:
    """Bảng + khoảng ⇒ {co_dinh, uoc, tuan, sap_toi}."""
    kq = {"co_dinh": [], "uoc": [], "tuan": [], "sap_toi": None}
    cac_thu = {(tu + dt.timedelta(days=k)).weekday() for k in range(min((den - tu).days + 1, 7))}
    sau = []
    for dong in bang:
        if dong["lich"] == "tuan":
            if cac_thu & set(dong["thu"]):
                kq["tuan"].append(dong)
            continue
        lan = cac_lan(dong, tu)
        trung = [(a, b) for a, b in lan if a <= den and b >= tu]
        if trung:
            kq["uoc" if dong.get("uoc") else "co_dinh"].append((dong, *trung[0]))
        elif not dong.get("uoc"):
            sau += [(a, b, dong) for a, b in lan if a > den]
    kq["co_dinh"].sort(key=lambda x: x[1])
    kq["uoc"].sort(key=lambda x: x[1])
    if not kq["co_dinh"] and sau:
        a, b, dong = min(sau, key=lambda x: x[0])
        kq["sap_toi"] = (dong, a, b)
    return kq


def _dong_le_hoi(dong: dict, a: dt.date, b: dt.date) -> str:
    ghi_chu = f" Bài cũng ghi: “{dong['ghi_chu']}”." if dong.get("ghi_chu") else ""
    return f"- {dong['ten']}: {_khoang(a, b)}. Bài «{dong['ten']}» của kho ghi: “{dong['chu']}”.{ghi_chu}"


def dong_nguon(cau: str, bang: tuple[dict, ...], now: dt.datetime | None = None) -> list[str] | None:
    """Các dòng của nguồn cho câu gõ này, hoặc None khi câu không qua cổng."""
    if not hoi_su_kien(cau):
        return None
    hom = nl.hom_nay(now)
    khoang = khoang_hoi(cau, hom)
    if khoang is None or (khoang[1] - khoang[0]).days + 1 > KHOANG_TOI_DA or khoang[1] < hom:
        return None
    tu, den, nhan = khoang
    kq = tra(bang, tu, den)
    dong = [f"Khoảng được hỏi ({nhan}): {_khoang(tu, den)}."]
    if kq["co_dinh"]:
        dong.append("Lễ hội có ngày cố định hằng năm rơi vào khoảng này:")
        dong += [_dong_le_hoi(d, a, b) for d, a, b in kq["co_dinh"]]
    else:
        dong.append("Trong khoảng này kho KHÔNG ghi lễ hội nào có ngày cố định hằng năm.")
        if kq["sap_toi"]:
            d, a, b = kq["sap_toi"]
            dong.append("Lễ hội có ngày cố định gần nhất sau khoảng này:")
            dong.append(_dong_le_hoi(d, a, b))
    if kq["uoc"]:
        dong.append(
            "Lễ hội mà kho chỉ ghi một KHOẢNG thời gian — lễ chỉ diễn ra một hoặc vài ngày TRONG khoảng đó, "
            "ngày cụ thể do ban tổ chức công bố từng năm — và khoảng đó chạm khoảng được hỏi "
            "(không khẳng định là có diễn ra đúng những ngày được hỏi):"
        )
        dong += [
            f"- {d['ten']}: bài «{d['ten']}» của kho ghi: “{d['chu']}”."
            + (f" Bài cũng ghi: “{d['ghi_chu']}”." if d.get("ghi_chu") else "")
            for d, _, _ in kq["uoc"]
        ]
    if kq["tuan"]:
        dong.append("Hoạt động lặp lại hằng tuần có trong khoảng này:")
        dong += [f"- {d['ten']}: bài «{d['ten']}» của kho ghi: “{d['chu']}”." for d in kq["tuan"]]
    dong.append(CAU_CUOI)
    return dong
