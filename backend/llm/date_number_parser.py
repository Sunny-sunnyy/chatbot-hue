"""Dò số ngày / ngày khởi hành trong câu người dùng bằng luật code (không gọi model)."""
import datetime as dt
import re
import unicodedata

CHU_SO = {
    "một": 1,
    "hai": 2,
    "ba": 3,
    "bốn": 4,
    "năm": 5,
    "sáu": 6,
    "bảy": 7,
    "tám": 8,
    "chín": 9,
    "mười": 10,
}
_SO = r"(\d+|" + "|".join(CHU_SO) + r")"
# "3 ngày", "ba ngày", "3 ngày 2 đêm" (lấy số ngày) · "3N2Đ" / "3n2đ" (sau khi hạ chữ thường)
_NGAY = re.compile(r"(?<![\w])" + _SO + r"\s+ngày(?![\w])")
_NGAY_DEM_TAT = re.compile(r"(?<![\w])(\d+)\s*n\s*(\d+)\s*đ(?![\w])")


def _so(text: str) -> int:
    return int(text) if text.isdigit() else CHU_SO[text]


def gia_tri_so_ngay(n: int) -> str:
    """Số ngày ⇒ giá trị trường `so_ngay` của B4 ({1, 2, 3, 4+})."""
    return "4+" if n >= 4 else str(n)


def do_so_ngay(text: str) -> str | None:
    """Số ngày người dùng nêu trong `text` ⇒ '1' / '2' / '3' / '4+'; nhiều giá trị khác nhau ⇒ None."""
    t = unicodedata.normalize("NFC", text).casefold()
    so = {_so(m.group(1)) for m in _NGAY.finditer(t)} | {int(m.group(1)) for m in _NGAY_DEM_TAT.finditer(t)}
    so.discard(0)
    gia_tri = {gia_tri_so_ngay(n) for n in so}
    return gia_tri.pop() if len(gia_tri) == 1 else None


# Ngày đi của lịch ⇒ số ngày tính từ hôm nay (0–6), cho dòng dự báo trong ghi chú.
_THU_SO = {"hai": 0, "ba": 1, "tư": 2, "năm": 3, "sáu": 4, "bảy": 5}
_MAI = re.compile(r"(?<![\w])(?:ngày\s+)?mai(?![\w])")
_NGAY_KIA = re.compile(r"(?<![\w])ngày\s+(?:kia|mốt)(?![\w])")
# "ngày thứ ba" = ngày 3 của chuyến, không phải thứ Ba
_THU = re.compile(r"(?<![\w])(?<!ngày )(?:thứ\s+(hai|ba|tư|năm|sáu|bảy)|(chủ\s+nhật))(?![\w])")
_CUOI_TUAN = re.compile(r"(?<![\w])cuối\s+tuần(?:\s+này)?(?![\w])")
_DD_MM = re.compile(r"(?<![\d/])(\d{1,2})/(\d{1,2})(?![\d/])")


def do_ngay_di(text: str, hom_nay) -> int | None:
    """Số ngày từ `hom_nay` (date, giờ VN) tới ngày đi (0–6); nhiều giá trị khác nhau / ngoài 0–6 ⇒ None."""
    t = unicodedata.normalize("NFC", text).casefold()
    found = set()
    if _MAI.search(t):
        found.add(1)
    if _NGAY_KIA.search(t):
        found.add(2)
    for m in _THU.finditer(t):
        thu = 6 if m.group(2) else _THU_SO[m.group(1)]
        found.add((thu - hom_nay.weekday()) % 7)
    if _CUOI_TUAN.search(t):
        found.add((5 - hom_nay.weekday()) % 7)
    for d, mo in _DD_MM.findall(t):
        try:
            ngay = dt.date(hom_nay.year, int(mo), int(d))
        except ValueError:
            continue
        found.add((ngay - hom_nay).days)
    if len(found) != 1:
        return None
    n = found.pop()
    return n if 0 <= n <= 6 else None


# Đổi ngày đi: đọc dd/mm[/yyyy], "ngày d tháng m", "tuần sau"; trả ngày thật.
_DON_VI = re.compile(r"\s*(?:ngày|giờ|buổi|tiếng|nhóm|phần|chặng|số|người|quãng|đoạn|tuần|tháng|giá)(?![\w])")
_SAU_THANG = re.compile(r"\s+(?:ngày|tuần)(?![\w])")
_DMY = re.compile(r"(?<![\d/])(\d{1,2})/(\d{1,2})(?:/(\d{4}))?(?![\d/])")
_D_THANG_M = re.compile(r"(?<![\w/])(\d{1,2})\s+tháng\s+(\d{1,2})(?:\s+năm\s+(\d{4}))?(?![\w/])")
_THU_CN = re.compile(r"(?<![\w])(?:(\w+)\s+)?(?:thứ\s+(hai|ba|tư|năm|sáu|bảy|[2-7])|(chủ\s+nhật|cn))(?![\w])")
_TRUOC_THU_TU = {
    "ngày", "tuần", "tháng", "điểm", "nơi", "chỗ", "lần", "mục", "người", "cái",
    "món", "quán", "bước", "ý", "phần", "chặng", "hạng", "câu", "lượt", "bữa",
}
_MAI_CHU = re.compile(r"(?<![\w])(?:(\w+)\s+)?(mai)(?![\w])(?:\s+(\w))?", re.IGNORECASE)
_TRUOC_TEN = {
    "chị", "anh", "cô", "bà", "ông", "em", "bạn", "bé", "chú", "bác",
    "dì", "đường", "phố", "hoa", "chợ", "cây", "cành", "tên",
}
_TUAN_SAU = re.compile(r"(?<![\w])tuần\s+(?:sau|tới)(?![\w])")
_CUOI_TUAN_SAU = re.compile(r"(?<![\w])cuối\s+tuần(?:\s+(này|sau|tới))?(?![\w])")
_HOM_NAY = re.compile(r"(?<![\w])hôm\s+nay(?![\w])")
_AM_LICH = re.compile(r"(?<![\w])(âm(?:\s+lịch)?|tết|rằm|mùng|mồng)(?![\w])")
NGAY_CHUA_RO, NGAY_KHONG_CO = "ngay_chua_ro", "ngay_khong_co"


def _co_mai(goc: str) -> bool:
    """"mai" = ngày mai? Bỏ qua khi là tên riêng ("chị Mai", "Mai Thúc Loan", đường/phố...)."""
    for m in _MAI_CHU.finditer(goc):
        truoc, chu, sau = m.group(1), m.group(2), m.group(3)
        dau_cau = not goc[: m.start(2)].strip() or goc[: m.start(2)].rstrip()[-1] in ".!?…;:"
        if (
            (truoc or "").casefold() in _TRUOC_TEN
            or (chu[0].isupper() and not dau_cau)
            or (sau is not None and sau.isupper())
        ):
            continue
        return True
    return False


def _parse_explicit_dates(t: str, hom_nay) -> tuple[set, bool, bool]:
    """Đọc các mốc `dd/mm[/yyyy]` và `d tháng m [năm yyyy]`; trả `(found, sai, ambiguous)`."""
    found: set[dt.date] = set()
    sai = False
    for m in list(_DMY.finditer(t)) + list(_D_THANG_M.finditer(t)):
        d, mo, y = m.group(1), m.group(2), m.group(3)
        truoc, sau = t[: m.start()].rstrip(), t[m.end() :]
        if "/" in m.group(0):
            if (d, mo, y) == ("24", "7", None):
                continue
            mo_ho = truoc.endswith(("tỉ lệ", "tỷ lệ", "khoảng")) or (
                not y and int(d) <= int(mo) and bool(_DON_VI.match(sau))
            )
        else:
            mo_ho = not y and bool(_SAU_THANG.match(sau))
        if mo_ho:
            return found, sai, True
        try:
            ngay = dt.date(int(y) if y else hom_nay.year, int(mo), int(d))
            if not y and ngay < hom_nay:
                ngay = dt.date(hom_nay.year + 1, int(mo), int(d))
        except ValueError:
            sai = True
            continue
        found.add(ngay)
    return found, sai, False


def ngay_tu_cau(text: str, hom_nay):
    """Ngày đi người dùng nêu trong câu ⇒ `datetime.date` hoặc mã `ngay_chua_ro` / `ngay_khong_co`."""
    goc = unicodedata.normalize("NFC", text)
    if goc == goc.upper():
        goc = goc.lower()
    t = goc.casefold()
    if _AM_LICH.search(t):
        return NGAY_CHUA_RO
    found, sai, ambiguous = _parse_explicit_dates(t, hom_nay)
    if ambiguous:
        return NGAY_CHUA_RO
    if _HOM_NAY.search(t):
        found.add(hom_nay)
    if _co_mai(goc):
        found.add(hom_nay + dt.timedelta(days=1))
    if _NGAY_KIA.search(t):
        found.add(hom_nay + dt.timedelta(days=2))
    tuan_sau = bool(_TUAN_SAU.search(t))
    dau_tuan_sau = hom_nay + dt.timedelta(days=7 - hom_nay.weekday())
    for m in _THU_CN.finditer(t):
        if m.group(2) and m.group(1) in _TRUOC_THU_TU:
            continue
        thu = 6 if m.group(3) else (int(m.group(2)) - 2 if m.group(2).isdigit() else _THU_SO[m.group(2)])
        delta = (thu - hom_nay.weekday()) % 7
        found.add(dau_tuan_sau + dt.timedelta(days=thu) if tuan_sau else hom_nay + dt.timedelta(days=delta))
    for m in _CUOI_TUAN_SAU.finditer(t):
        delta = (5 - hom_nay.weekday()) % 7
        target = (
            dau_tuan_sau + dt.timedelta(days=5)
            if m.group(1) in ("sau", "tới")
            else hom_nay + dt.timedelta(days=delta)
        )
        found.add(target)
    if len(found) == 1:
        return found.pop()
    return NGAY_KHONG_CO if sai and not found else NGAY_CHUA_RO
