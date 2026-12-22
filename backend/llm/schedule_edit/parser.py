"""Vietnamese text matching, place resolution, and intent guards for schedule editing."""

import collections
import datetime as dt
import re
import unicodedata

from llm import itinerary_v2 as v2
from llm.freeform_planning import co_dia_danh_ngoai_hue
from llm.itinerary_v1 import chuan_ten
from llm.schedule_edit.models import (
    CAU_TU_XEP,
    THU,
    HanhDong,
    HanhDongToiHoiBo,
    ngay_goc_tu_luu,
    nhan_ngay_day_du,
    vi_tri,
)

_TU_XEP = re.compile(
    r"(?<!\w)(?:(?<!mình )(?<!tôi )(?<!tớ )(?<!em )tự\s+(?:sắp\s+xếp|xếp|chọn|quyết)"
    r"|(?:sắp\s+xếp|xếp|chọn|quyết)\s+(?:giúp|hộ|dùm|giùm)"
    r"|(?:bạn|trợ lý)\s+(?:cứ\s+)?(?:sắp\s+xếp|xếp|chọn|quyết)\s+(?:đi|nhé|nha)"
    r"|để\s+(?:bạn|trợ lý)\s+(?:sắp\s+xếp|xếp|chọn|quyết)"
    r"|tu[ỳy]\s+bạn|tùy\s+bạn|(?:ngày|hôm|buổi|chỗ|lúc)\s+nào\s+cũng\s+được|đâu\s+cũng\s+được|sao\s+cũng\s+được"
    r"|sáng\s+hay\s+chiều\s+(?:đều|cũng)\s+được)(?!\w)"
)
_KHONG_TU_XEP = re.compile(
    r"(?<!\w)(?:không|đừng|chớ|khỏi)\s+(?:\w+\s+){0,3}?(?:tự\s+)?(?:sắp\s+xếp|xếp|chọn|quyết)(?!\w)"
)
_DONG_Y_DOI_TOI = re.compile(
    r"(?:(?:ừ+m?|ờ|uh+|ok\w*|được|đồng ý|có|vâng|dạ|ừ thì)"
    r"(?:[\s,]+(?:được|đồng ý|đổi|đổi chỗ|hai tối|bạn|mình|nhé|đi|luôn|ạ|nha|chứ|đấy|đó))*"
    r"|(?:cứ\s+|bạn\s+)?đổi(?:\s+chỗ)?(?:\s+hai\s+tối)?"
    r"(?:\s+(?:đi|nhé|luôn|giúp mình|giúp tôi|nha|ạ|cho mình))*)[\s.!]*",
)
_GUI_DOI_TOI = re.compile(r"đổi chỗ hai tối: (.+) sang tối ngày \d+, (.+) sang tối ngày \d+")
_SO_KHONG_DAU = frozenset("mot hai ba bon tu nam sau bay tam chin muoi".split())

_SO_CHU = {"một": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5, "sáu": 6}
_SO = r"(\d+|một|hai|ba|bốn|tư|năm|sáu)"
_N_NGAY = re.compile(rf"(?<![\w/.-])(?<!thứ\s){_SO}\s*(?:ngày|hôm|n(?=\s*\d+\s*đ))", re.I)
_THEM = re.compile(rf"(thêm|tăng|kéo dài|nối)\s+(?:thêm\s+)?{_SO}\s*ngày", re.I)
_BOT = re.compile(rf"(bớt|giảm|rút|cắt|bỏ)\s+(?:bớt\s+|đi\s+)?{_SO}\s*(?:ngày|hôm)", re.I)
_BO_NGAY = re.compile(r"bỏ\s+(?:bớt\s+|đi\s+)?ngày\s+(cuối|\d+)", re.I)

_VIEC_NGAY = re.compile(
    r"(?<!\w)(?:đổi chỗ|hoán đổi|hoán vị|hoán|tráo|đảo|gộp|tách|sắp xếp lại|xếp lại|sắp lại|đổi thứ tự)\s+"
    r"(?:lại\s+)?(?:thứ tự\s+)?(?:của\s+)?(?:các\s+|hai\s+|2\s+)?(?:ngày|buổi của ngày)"
    r"(?!\s+(?:đi|khởi hành|xuất phát|về))",
    re.I,
)
_MOC_NGAY = re.compile(r"(?<!\w)ngày\s*(?:\d|đầu|cuối)", re.I)
_DONG_TU_DOI_CHO = re.compile(r"(?<!\w)(?:đổi chỗ|hoán đổi|hoán vị|hoán|tráo|đảo)(?!\w)", re.I)
_SO_CHU_MOC = {"một": 1, "nhất": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5}
_MOC_DOI = re.compile(
    r"(?<!\w)ngày\s+(?:thứ\s+)?(\d|một|nhất|hai|ba|bốn|tư|năm|đầu tiên|đầu|cuối cùng|cuối)(?!\w)", re.I
)
_HAI_NGAY = re.compile(r"(?<!\w)(?:hai|2)\s+ngày(?!\w)", re.I)
_DEM_DOI_NGAY = frozenset(
    "với và cho nhau giúp hộ dùm giùm mình tôi em bạn ơi hãy nhé nha đi lại thứ tự của lịch trong ạ thì "
    "luôn nhỉ vị trí sang lên xuống".split()
)
_DUOC_KHONG = re.compile(r"(?<!\w)được\s+(?:không|ko|chứ)(?=[\s?.!ạ]*$|\s+(?:ạ|nhỉ|bạn)\b)")
_TACH_VE = re.compile(
    r"[,;.?!\n]+|(?<!\w)(?:à mà|mà|còn|nhân tiện|tiện thể|với lại|cho (?:mình|em|tôi) hỏi|cho hỏi)(?!\w)", re.I
)
_VE_CON_Y_SUA = re.compile(
    r"(?<!\w)(?:bỏ|thêm|thay|dời|chuyển|giữ|gộp|tách|xoá|xóa|đổi|hoán|tráo|đảo|xếp)(?!\w)", re.I
)
_VE_RUT_LOI = re.compile(
    r"(?<!\w)(?:thôi|khỏi|không cần|ko cần|k cần|đừng|khoan|huỷ|hủy|nhầm|lộn|quên|không phải|ko phải|bỏ qua)(?!\w)",
    re.I,
)
_MOC_HOM = re.compile(r"(?<!\w)hôm\s+(?:thứ\s+)?(?:\d|một|nhất|hai|ba|bốn|tư|năm|đầu|cuối)(?!\w)", re.I)
_VE_HOI = re.compile(
    r"(?<!\w)(?:bao nhiêu|bao lâu|bao xa|bao giờ|mấy|gì|nào|đâu|sao|ai|hỏi|hả|nhỉ"
    r"|gợi ý|tư vấn|giới thiệu|đề xuất|kể|(?:chỉ|tìm|xem)\s+(?:giúp|giùm|dùm|hộ|cho)"
    r"|chỉ\s+(?:mình|em|tớ|đường)|cho\s+(?:mình|em|tôi|anh|chị|tớ)\s+(?:biết|xin)"
    r"|(?:có|đã|được|phải|nên)(?!\w)(?!\s+lẽ).*(?<!\w)(?:không|ko|chưa)(?:\s+(?:ạ|vậy|thế|bạn))*\s*$)(?!\w)",
    re.I,
)
_VE_MO_DAU_PHU_DINH = re.compile(
    r"^\W*(?:(?:à|ờ|ơ|ừ|ừm|ấy|ý|ui|úi|ôi|ủa|hm+)\W+)*(?:không|ko|k|hông|hem|khum|chưa)"
    r"(?!\w)(?!\s+(?:biết|rõ)(?!\w))",
    re.I,
)
_SO_VI_TRI = r"(?:\d|một|nhất|hai|ba|bốn|tư|năm|đầu|cuối)"
_MOC_LICH = re.compile(
    rf"(?<!\w)(?:(?:ngày|hôm)\s*(?:thứ\s+)?{_SO_VI_TRI}(?![/.-]\d)|buổi\s+(?:sáng|trưa|chiều|tối)"
    rf"|(?<!du )(?<!âm )(?<!dương )lịch(?!\s+(?:sử|sự|âm|dương))|kế hoạch|chuyến đi)(?!\w)",
    re.I,
)
_CHU_TRO = frozenset(
    "quán món cái chỗ điểm nơi câu mục dòng ý đầu tiên cuối cùng thứ số đó này kia ấy nãy vừa rồi "
    "trên dưới nhất một hai ba bốn tư năm".split()
)
_VE = re.compile(r"[,;]|\b(?:còn|và)\b")
_TU_DOI = {"lên", "sang", "để", "về", "xuống", "qua", "vào"}
_BUOI_DOI = {"sáng": "sang", "chiều": "chieu"}
_TU_DEM = {"cho", "vậy", "thì", "nhé", "nha", "giúp", "mình", "hãy", "bạn", "ơi", "dời", "chuyển", "đưa", "xếp", "ạ"}
_DIEM = re.compile(r"\x00(\d+)\x00")
_DOI_CHO_MO = (("đổi", "chỗ"), ("hoán", "đổi"), ("tráo",), ("đảo",))
_DOI_CHO_NOI = {"với", "và", "cho"}
_DOI_CHO_DEM = _TU_DEM | {"chỗ", "nhau", "hai", "điểm", "vị", "trí", "của", "đi", "luôn"}
_DAT_TRUOC = re.compile(r"(?<!\w)(?:đặt|chèn|xếp)\s+trước(?!\w)")
_KHONG_DAT_TRUOC = re.compile(r"(?<!\w)(?:không|đừng|chớ|khỏi)\s+(?:\w+\s+){0,3}?(?:đặt|chèn|xếp)\s+trước(?!\w)")
_GOI_Y_THEM_CHO = re.compile(r"thêm (.+?) vào buổi (sáng|chiều) ngày (\d+)")
_GOI_Y_THEM_TU_XEP = re.compile(rf"thêm (.+?), {re.escape(CAU_TU_XEP)}")
_BUOI_NHAN_VE = {"sáng": "sang", "chiều": "chieu"}
_DONG_Y_THEM = re.compile(
    r"(?:(?:ừ+m?|ờ|uh+|ok\w*|được|đồng ý|có|vâng|dạ|ừ thì)"
    r"(?:[\s,]+(?:được|đồng ý|thêm|đặt|vào|chỗ đó|chỗ đấy|chỗ ấy|gợi ý|bạn|mình|nhé|đi|luôn|ạ|nha"
    r"|giúp mình|giúp tôi|cho mình))*"
    r"|(?:cứ\s+|bạn\s+)?(?:thêm|đặt)(?:\s+(?:vào|chỗ đó|chỗ đấy|gợi ý))?"
    r"(?:\s+(?:đi|nhé|luôn|giúp mình|giúp tôi|nha|ạ|cho mình))+)[\s.!]*",
)
_TU_XEP_DEM = frozenset(
    "bạn mình tôi em anh chị ơi hãy nhé nha đi luôn ạ với cứ để thêm giúp hộ dùm giùm "
    "ừ ừm ờ ok được vâng dạ có".split()
)


def chon_doi_toi(bang: v2.BangV2, cau: str, goi_y) -> dict | None:
    """Resolve short confirmation right after a two-evening swap prompt."""
    m = next((x for g in goi_y or () if (x := _GUI_DOI_TOI.fullmatch(g))), None)
    if any("sang hoạt động tối khác" in g for g in goi_y or ()):
        return None
    if m is None or not _DONG_Y_DOI_TOI.fullmatch(unicodedata.normalize("NFC", cau or "").casefold().strip()):
        return None
    moi, cu = khop_ten(bang, m.group(1)), khop_ten(bang, m.group(2))
    return {"cu": cu, "moi": moi} if cu and moi else None


def chon_goi_y_them(bang: v2.BangV2, cau: str, goi_y) -> tuple[list[HanhDong], bool] | None:
    """Resolve short confirmation or auto-arrange reply right after a `them_hoi` prompt."""
    items = list(goi_y or ())
    if not items:
        return None
    slots: list[tuple[int, str]] = []
    tu_xep_ten: str | None = None
    names: set[str] = set()
    for g in items:
        if m_cho := _GOI_Y_THEM_CHO.fullmatch(g):
            names.add(m_cho.group(1))
            slots.append((int(m_cho.group(3)), _BUOI_NHAN_VE[m_cho.group(2)]))
        elif m_tx := _GOI_Y_THEM_TU_XEP.fullmatch(g):
            names.add(m_tx.group(1))
            tu_xep_ten = m_tx.group(1)
        else:
            return None
    if len(names) != 1:
        return None
    ten = next(iter(names))
    if not khop_ten(bang, ten):
        return None
    norm = unicodedata.normalize("NFC", cau or "").casefold().strip()
    if not norm:
        return None
    if tu_xep_ten is not None and cho_tu_xep(cau):
        ten_cf = unicodedata.normalize("NFC", ten).casefold()
        con = _TU_XEP.sub(" ", norm.replace(ten_cf, " ", 1) if ten_cf in norm else norm)
        if not re.search(r"(?<!\w)ngày\s+\d", con) and all(t in _TU_XEP_DEM for t in re.findall(r"\w+", con)):
            return [HanhDong(loai="them_diem", ten=ten)], True
        return None
    if _DONG_Y_THEM.fullmatch(norm):
        if slots:
            ngay, buoi = slots[0]
            return [HanhDong(loai="them_diem", ten=ten, ngay=ngay, buoi=buoi)], False
        if tu_xep_ten is not None:
            return [HanhDong(loai="them_diem", ten=ten)], True
    return None


def cho_tu_xep(cau: str) -> bool:
    """Return True if the user explicitly asks the assistant to pick a slot."""
    c = unicodedata.normalize("NFC", cau or "").casefold()
    return bool(_TU_XEP.search(c)) and not _KHONG_TU_XEP.search(c)


def tu_trong_cau(chu: str) -> list[str]:
    """Tokenize NFC-normalized text into word tokens."""
    return re.findall(r"\w+", unicodedata.normalize("NFC", chu))


def bo_dau(chu: str) -> str:
    """Strip Vietnamese diacritics for secondary accentless matching."""
    nfd = unicodedata.normalize("NFD", chu.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in nfd if unicodedata.category(c) != "Mn")


def _kieu_goi(khuc: list[str], dau_ten: bool, loai_dau: bool) -> str | None:
    if len(khuc) >= 2 and any(g[:1].isupper() for g in khuc[1 if dau_ten else 0 :]):
        return "rieng"
    if len(khuc) == 1 and sum(c.isupper() for c in khuc[0]) >= 2:
        return "rieng"
    return "loai" if dau_ten and loai_dau else None


def _match_short_names(
    bang: v2.BangV2, cc: list[str], trong, kd: bool, dau: collections.Counter
) -> tuple[list[str], bool] | None:
    ra: dict[str, str] = {}
    for d in bang.diem:
        if trong is not None and d["id"] not in trong:
            continue
        for x in v2.ten_cua(d):
            goc = tu_trong_cau(x)
            w = [(bo_dau(y) if kd else y).casefold() for y in goc]
            for k in range(len(w) - len(cc) + 1):
                if w[k : k + len(cc)] != cc:
                    continue
                if kd:
                    proper = len(cc) == len(w) or (
                        k > 0 and all(g[:1].isupper() for g in goc[k : k + len(cc)]) and not set(cc) <= _SO_KHONG_DAU
                    )
                    kieu = "rieng" if proper else None
                else:
                    kieu = _kieu_goi(goc[k : k + len(cc)], k == 0, dau[goc[0].casefold()] >= 2)
                if kieu:
                    ra[d["id"]] = "rieng" if "rieng" in (kieu, ra.get(d["id"])) else "loai"
    if not ra:
        return None
    rieng = [i for i, kieu in ra.items() if kieu == "rieng"]
    return (rieng, False) if rieng else (list(ra), True)


def ung_vien(bang: v2.BangV2, ten: str | None, trong=None, khong_dau: bool | None = None) -> tuple[list[str], bool]:
    """Return `(matching_place_ids, is_generic_category_only)` for `ten`."""
    if not ten:
        return [], False
    if ten in bang.theo_id:
        return [ten], False
    t = chuan_ten(ten)
    dung = next((d["id"] for d in bang.diem if t in (chuan_ten(x) for x in v2.ten_cua(d))), None)
    if dung is not None:
        return [dung], False
    c = tu_trong_cau(t)
    if not c:
        return [], False
    dau = collections.Counter(tu_trong_cau(d["ten"])[0].casefold() for d in bang.diem)
    thu_khong_dau = len(c) >= 2 and (all(w == bo_dau(w) for w in c) if khong_dau is None else khong_dau)
    for kd in (False, True)[: 2 if thu_khong_dau else 1]:
        cc = [bo_dau(w) for w in c] if kd else c
        hit = _match_short_names(bang, cc, trong, kd, dau)
        if hit is not None:
            return hit
    return [], False


def ung_vien_ten(bang: v2.BangV2, ten: str | None, trong=None) -> list[str]:
    """Return candidate place IDs matching `ten`."""
    return ung_vien(bang, ten, trong)[0]


def tim_diem(bang: v2.BangV2, loai: str, ten: str | None, trong_lich) -> tuple[str | None, list[str]]:
    """Resolve place ID for an edit action, returning `(place_id, ambiguous_candidates)`."""
    trong_lich = set(trong_lich)
    if loai in ("bo_diem", "thay_diem", "doi_buoi"):
        uv, chi_loai = ung_vien(bang, ten, trong_lich)
        if not uv:
            uv, chi_loai = ung_vien(bang, ten)
            return (uv[0], []) if len(uv) == 1 and not chi_loai else (None, [])
    else:
        uv, chi_loai = ung_vien(bang, ten)
    return (uv[0], []) if len(uv) == 1 and not chi_loai else (None, uv)


def khop_ten(bang: v2.BangV2, ten: str | None, trong=None) -> str | None:
    """Resolve `ten` to a unique non-generic place ID, or None."""
    uv, chi_loai = ung_vien(bang, ten, trong)
    return uv[0] if len(uv) == 1 and not chi_loai else None


def _so(x: str) -> int:
    return int(x) if x.isdigit() else _SO_CHU[x.lower()]


def so_ngay_co_trong_cau(cau: str, so_ngay: int | None, hien_tai: int) -> bool:
    """Check whether `so_ngay` has explicit numeric/relative evidence in user text."""
    if so_ngay is None:
        return False
    t = unicodedata.normalize("NFC", cau)
    if any(_so(m.group(2)) + hien_tai == so_ngay for m in _THEM.finditer(t)) or any(
        hien_tai - _so(m.group(2)) == so_ngay for m in _BOT.finditer(t)
    ):
        return True
    if so_ngay == hien_tai - 1 and any(
        m.group(1).lower() == "cuối" or int(m.group(1)) == hien_tai for m in _BO_NGAY.finditer(t)
    ):
        return True
    tuong_doi = {m.start(2) for r in (_THEM, _BOT) for m in r.finditer(t)}
    return any(_so(m.group(1)) == so_ngay for m in _N_NGAY.finditer(t) if m.start(1) not in tuong_doi)


def la_viec_ngay_chua_lam(cau: str) -> bool:
    """Detect unsupported whole-day swap/merge/split phrasing."""
    t = unicodedata.normalize("NFC", cau)
    hai_ngay = len(_MOC_NGAY.findall(t)) >= 2 and not re.search(r"đổi chỗ\s+ở", t, re.I)
    return bool(_VIEC_NGAY.search(t) or (hai_ngay and _DONG_TU_DOI_CHO.search(t)))


def cap_ngay_doi_cho(cau: str, so_ngay: int) -> tuple[int, int] | None:
    """Parse an allowlisted two-day swap command `(day_a, day_b)` or return None."""
    t = " ".join(unicodedata.normalize("NFC", cau).casefold().split())
    if len(_DONG_TU_DOI_CHO.findall(t)) != 1:
        return None
    moc = [
        1 if (c := m.group(1)).startswith("đầu") else so_ngay if c.startswith("cuối") else _SO_CHU_MOC.get(c) or int(c)
        for m in _MOC_DOI.finditer(t)
    ]
    con = _DUOC_KHONG.sub(" ", _MOC_DOI.sub(" ", _DONG_TU_DOI_CHO.sub(" ", t)))
    if not moc and so_ngay == 2 and len(_HAI_NGAY.findall(con)) == 1:
        moc, con = [1, 2], _HAI_NGAY.sub(" ", con)
    if len(moc) != 2 or moc[0] == moc[1] or not all(1 <= n <= so_ngay for n in moc):
        return None
    return (min(moc), max(moc)) if not any(tu not in _DEM_DOI_NGAY for tu in re.findall(r"\w+", con)) else None


def _la_ve_hoi(ve: str, ket_bang_dau_hoi: bool) -> bool:
    return not _VE_MO_DAU_PHU_DINH.search(ve) and bool(ket_bang_dau_hoi or _VE_HOI.search(ve))


def cap_ngay_doi_cho_kem_hoi(cau: str, so_ngay: int) -> tuple[int, int] | None:
    """Parse a two-day swap clause paired with a non-edit question clause."""
    cau = unicodedata.normalize("NFC", cau)
    ve, dau = [], 0
    for m in _TACH_VE.finditer(cau):
        ve.append((cau[dau : m.start()], "?" in m.group()))
        dau = m.end()
    ve = [(v, hoi) for v, hoi in ve + [(cau[dau:], False)] if v.strip()]
    doc = [(v, hoi, cap_ngay_doi_cho(v, so_ngay)) for v, hoi in ve]
    cap = [c for _, _, c in doc if c]
    bad = any(
        c is None
        and (
            _MOC_NGAY.search(v) or _MOC_HOM.search(v) or _VE_CON_Y_SUA.search(v)
            or _VE_RUT_LOI.search(v) or not _la_ve_hoi(v, hoi)
        )
        for v, hoi, c in doc
    )
    return cap[0] if len(ve) >= 2 and len(cap) == 1 and not bad else None


def loc_hanh_dong(hanh_dong: list, cau: str, luu: dict, bang: v2.BangV2 | None = None) -> tuple[list, int]:
    """Filter out `doi_so_ngay` actions lacking explicit evidence or tied to outside-Hue day additions."""
    hien_tai = luu["khung"]["tham_so"]["so_ngay"]
    ngoai_hue = co_dia_danh_ngoai_hue(cau)
    co_them_la = bang is not None and any(
        h.loai == "them_diem" and not ung_vien(bang, h.ten)[0]
        for h in hanh_dong
    )

    def _giu(h) -> bool:
        if h.loai != "doi_so_ngay":
            return True
        if not so_ngay_co_trong_cau(cau, h.so_ngay, hien_tai):
            return False
        if h.so_ngay is not None and h.so_ngay > hien_tai and (ngoai_hue or co_them_la):
            return False
        return True

    giu = [h for h in hanh_dong if _giu(h)]
    return giu, len(hanh_dong) - len(giu)


def neo_trong_cau(
    bang: v2.BangV2, id_: str | None, ten_model: str | None, cau: str, trong=None
) -> tuple[bool, str | None]:
    """Check whether `cau` explicitly names `id_` or contains an ambiguous category mention for it."""
    tu_cau = tu_trong_cau(chuan_ten(cau))
    if id_ is None:
        tu = tu_trong_cau(chuan_ten(ten_model or ""))
        ok = bool(tu) and f" {' '.join(tu)} " in f" {' '.join(tu_cau)} " and not all(
            w in _CHU_TRO or w.isdigit() for w in tu
        )
        return ok, None
    cau_khong_dau = all(w == bo_dau(w) for w in tu_cau)
    mo_ho, p = None, 0
    while p < len(tu_cau):
        for n in range(min(len(tu_cau) - p, 12), 0, -1):
            khuc = " ".join(tu_cau[p : p + n])
            uv, chi_loai = ung_vien(bang, khuc, khong_dau=cau_khong_dau)
            if not uv:
                continue
            if id_ in uv:
                pham_vi = [j for j in uv if trong is None or id_ not in trong or j in trong]
                if pham_vi == [id_] and not chi_loai:
                    return True, None
                mo_ho = mo_ho or khuc
            p += n
            break
        else:
            p += 1
    return False, mo_ho


def loc_bo_thay(bang: v2.BangV2, hanh_dong: list, cau: str, trong=None) -> tuple[list, list]:
    """Guard drop/replace actions so ungrounded list-position references are rejected."""
    if _MOC_LICH.search(unicodedata.normalize("NFC", cau)):
        return list(hanh_dong), []
    giu, bo = [], []
    for h in hanh_dong:
        if h.loai not in ("bo_diem", "thay_diem"):
            giu.append(h)
            continue
        co_neo, mo_ho = neo_trong_cau(bang, khop_ten(bang, h.ten, trong) or khop_ten(bang, h.ten), h.ten, cau, trong)
        if co_neo:
            giu.append(h)
        elif mo_ho:
            giu.append(h.model_copy(update={"ten": mo_ho}))
        else:
            bo.append(h)
    return giu, bo


def _doc_ve(ve: str) -> tuple[int, str, int | None] | None:
    tu = ve.split()
    diem = [k for k, t in enumerate(tu) if _DIEM.fullmatch(t)]
    buoi = [k for k, t in enumerate(tu) if t in _BUOI_DOI]
    doi = [k for k, t in enumerate(tu) if t in _TU_DOI]
    ngay = [k for k, t in enumerate(tu) if t == "ngày"]
    if len(diem) != 1 or len(buoi) != 1 or not doi or len(ngay) > 1 or not all(diem[0] < k < buoi[0] for k in doi):
        return None
    so = None
    if ngay:
        if ngay[0] + 1 >= len(tu) or not tu[ngay[0] + 1].isdecimal():
            return None
        so = int(tu[ngay[0] + 1])
    da_dung = {diem[0], buoi[0], *doi, *(ngay and (ngay[0], ngay[0] + 1))}
    if any(k not in da_dung and t not in _TU_DEM and not (t == "buổi" and k + 1 == buoi[0]) for k, t in enumerate(tu)):
        return None
    return int(_DIEM.fullmatch(tu[diem[0]]).group(1)), _BUOI_DOI[tu[buoi[0]]], so


def _doc_doi_cho(chu: str) -> tuple[int, int] | None:
    tu = [t for t in re.split(r"[\s,;]+", chu) if t]
    diem = [k for k, t in enumerate(tu) if _DIEM.fullmatch(t)]
    if len(diem) != 2 or diem[1] != diem[0] + 2 or tu[diem[0] + 1] not in _DOI_CHO_NOI:
        return None
    mo = next((m for m in _DOI_CHO_MO for k in range(diem[0] - len(m) + 1) if tuple(tu[k : k + len(m)]) == m), None)
    if mo is None:
        return None
    bad = any(
        t not in _DOI_CHO_DEM and t not in mo
        for k, t in enumerate(tu)
        if k not in (diem[0], diem[0] + 1, diem[1])
    )
    return None if bad else (int(_DIEM.fullmatch(tu[diem[0]])[1]), int(_DIEM.fullmatch(tu[diem[1]])[1]))


def doi_buoi_tu_cau(bang: v2.BangV2, luu: dict, cau: str) -> list[HanhDong]:
    """Fallback allowlist parser for two-place swap or two-clause move commands."""
    if "?" in cau or "？" in cau:
        return []
    trong_lich, so_ngay = vi_tri(luu["khung"]), luu["khung"]["tham_so"]["so_ngay"]
    chu = f" {chuan_ten(re.sub(r'[^\w\s,;]', ' ', unicodedata.normalize('NFC', cau)))} "
    thu_tu = [d["id"] for d in bang.diem]
    ten = {
        (dang, d["id"])
        for d in bang.diem
        for x in v2.ten_cua(d)
        for dang in (chuan_ten(x), " ".join(unicodedata.normalize("NFC", x).casefold().split()))
    }
    for t, i in sorted(ten, key=lambda item: (-len(item[0]), item)):
        chu = re.sub(rf"(?<!\w){re.escape(t)}(?!\w)", f" \x00{thu_tu.index(i)}\x00 ", chu)
    if (doi := _doc_doi_cho(chu)) is not None:
        a, b = thu_tu[doi[0]], thu_tu[doi[1]]
        if a in trong_lich and b in trong_lich and trong_lich[a] != trong_lich[b]:
            return [HanhDong(loai="doi_buoi", ten=a, ngay=trong_lich[b][0], buoi=trong_lich[b][1])]
        return []
    ve = [v for v in (x.strip() for x in _VE.split(chu)) if v]
    doc = [_doc_ve(v) for v in ve]
    if len(ve) != 2 or None in doc or doc[0][0] == doc[1][0] or any(thu_tu[d] not in trong_lich for d, _, _ in doc):
        return []
    ra, ngay_truoc = [], None
    for d, buoi, ngay in doc:
        ngay_truoc = ngay if ngay is not None else ngay_truoc
        if ngay_truoc is not None and not 1 <= ngay_truoc <= so_ngay:
            return []
        ra.append(HanhDong(loai="doi_buoi", ten=thu_tu[d], ngay=ngay_truoc, buoi=buoi))
    if len({(h.ngay if h.ngay is not None else trong_lich[h.ten][0], h.buoi) for h in ra}) == 1:
        return []
    return ra


def diem_dong_y_doi_cho(bang: v2.BangV2, cau: str, trong) -> frozenset:
    """Return IDs of in-schedule places the user explicitly consented to swap."""
    trong = set(trong)
    if "?" in cau or "？" in cau:
        return frozenset()

    def nhac(tu: list[str], q: int) -> tuple[int, list[str], bool]:
        for n in range(min(len(tu) - q, 12), 0, -1):
            uv, chi_loai = ung_vien(bang, " ".join(tu[q : q + n]))
            if uv:
                return n, uv, chi_loai
        return 0, [], False

    ra = set()
    for ve in re.split(r"[,;]", unicodedata.normalize("NFC", cau)):
        tu = tu_trong_cau(chuan_ten(ve))
        p, mo = next(
            ((k, m) for k in range(len(tu)) for m in _DOI_CHO_MO if tuple(tu[k : k + len(m)]) == m),
            (None, None),
        )
        if mo is None or any(t not in _DOI_CHO_DEM for t in tu[:p]):
            continue
        q = p + len(mo)
        if q < len(tu) and tu[q] not in _DOI_CHO_NOI:
            n, _, _ = nhac(tu, q)
            if n == 0:
                continue
            q += n
        if q >= len(tu) or tu[q] not in _DOI_CHO_NOI:
            continue
        n, uv, chi_loai = nhac(tu, q + 1)
        uv = [x for x in uv if x in trong]
        if n and len(uv) == 1 and not chi_loai and all(t in _DOI_CHO_DEM for t in tu[q + 1 + n :]):
            ra.add(uv[0])
    return frozenset(ra)


def dong_y_chen_cau(cau: str) -> bool:
    """Return True if the user consented to insert-before placement."""
    c = unicodedata.normalize("NFC", cau or "").casefold()
    return bool(_DAT_TRUOC.search(c)) and not _KHONG_DAT_TRUOC.search(c)


_SO_NGAY_NGHI = {"một": 1, "nhất": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5, "sáu": 6, "bảy": 7}
_BUOI_NGHI_MAP = {"sáng": "sang", "chiều": "chieu", "tối": "toi"}
_NGHI_PHU_DINH = re.compile(
    r"(?<!\w)(?:không\s+(?:muốn\s+|cần\s+)?nghỉ|đừng\s+nghỉ|nghỉ\s+trưa|được\s+(?:không|ko|k)|có\s+nên)(?!\w)",
    re.I,
)
_NGHI_Y_DINH = re.compile(
    r"(?<!\w)(?:(?:(?<!khu )(?<!nhà )nghỉ(?!\s+dưỡng(?!\w))|nghỉ\s+ngơi"
    r"|nghỉ\s+(?:ở|tại|về)\s+(?:khách\s*sạn|homestay|phòng))"
    r"(?:\s+(?:ở|tại|về)\s+(?:khách\s*sạn|homestay|phòng|nhà))?"
    r"|(?:ở|về)\s+(?:khách\s*sạn|homestay|phòng)\s+nghỉ(?:\s+ngơi)?"
    r"|không\s+đi\s+(?:đâu|tham\s+quan)"
    r"|để\s+trống(?:\s+để\s+nghỉ)?)(?!\w)",
    re.I,
)
_BUOI_NGAY_RE = re.compile(
    r"(?<!\w)(?:buổi\s+)?(sáng|chiều|tối)\s+ngày\s+(?:thứ\s+)?(\d|một|nhất|hai|ba|bốn|tư|năm|sáu|bảy)(?!\w)"
    r"|(?<!\w)ngày\s+(?:thứ\s+)?(\d|một|nhất|hai|ba|bốn|tư|năm|sáu|bảy)\s+(?:buổi\s+)?(sáng|chiều|tối)(?!\w)",
    re.I,
)


def nghi_buoi_tu_cau(luu: dict, cau: str) -> tuple[int, str] | None:
    """Nhận diện lệnh xin nghỉ / ở khách sạn một `(ngay, buoi)` cụ thể (vd 'chiều ngày 2 cho bà nghỉ ở khách sạn')."""
    if not cau or "?" in cau or "？" in cau:
        return None
    t = " ".join(unicodedata.normalize("NFC", cau).casefold().split())
    if _NGHI_PHU_DINH.search(t) or not _NGHI_Y_DINH.search(t):
        return None
    m_bn = _BUOI_NGAY_RE.search(t)
    if m_bn is None:
        return None
    buoi_txt = m_bn.group(1) or m_bn.group(4)
    ngay_txt = m_bn.group(2) or m_bn.group(3)
    ngay = int(ngay_txt) if ngay_txt.isdigit() else _SO_NGAY_NGHI.get(ngay_txt)
    so_ngay = luu["khung"]["tham_so"]["so_ngay"]
    if ngay is None or not (1 <= ngay <= so_ngay):
        return None
    return ngay, _BUOI_NGHI_MAP[buoi_txt]


_MOC_NGAY_KHOA = r"\d+|đầu\s+tiên|đầu|cuối\s+cùng|cuối|một|nhất|hai|ba|bốn|tư|năm|sáu|bảy"
_GIU_PHU_DINH = re.compile(
    r"(?:^|[\s,;.?!])(?:(?:không|ko|k|chưa|chẳng|đừng|khỏi|chớ|bỏ|mở|gỡ|hủy|huỷ)"
    r"(?:\s+(?:nhất\s+thiết|cần|phải|nên|muốn|cố|để)){0,2}"
    r"|có\s+(?:nên|cần|phải|thể)(?:\s+phải)?"
    r"|liệu(?:\s+(?:có\s+)?(?:nên|cần|phải))?"
    r"|(?:tại\s+|vì\s+)?sao(?:\s+(?:lại|vẫn|cứ))?)\s*$"
)
_GIU_HOI_SAU = re.compile(
    r"(?:(?<!\w)được\s+(?:à|hả|chăng|sao)(?!\w))"
    r"|(?:(?<!\w)(?:được\s+)?(?:không|ko|k|chưa|chăng|à|hả|ư|sao|vậy|thế|nhỉ)\s*[?？]+)"
)
_GIU_MO = re.compile(
    r"(?<!\w)(?:giữ(?:\s+(?:nguyên|lại))?|khóa|khoá|cố\s+định"
    r"|(?:đừng|không|chớ|khỏi)\s+(?:(?:có|được)\s+)?"
    r"(?:đổi|thay\s+đổi|sửa|chỉnh(?:\s+sửa)?|đụng(?:\s+(?:vào|tới|đến))?|chạm(?:\s+(?:vào|tới|đến))?|xáo\s+trộn)"
    r"(?!\s+(?:được|nổi)(?!\w)))(?!\w)"
)
_GIU_DEM = re.compile(
    r"\s*(?:(?:cho|giúp|hộ|dùm|giùm)\s+(?:mình|em|tôi|nhà\s+mình|bọn\s+mình)\s+)?"
    r"(?:(?:cả|toàn\s+bộ|phần|lịch(?:\s+trình)?|kế\s+hoạch)\s+){0,2}"
)
_GIU_N_DAU_CUOI = re.compile(
    r"(\d+|một|hai|ba|bốn|tư|năm|sáu|bảy)\s+(?:ngày|hôm)\s+(đầu\s+tiên|đầu|cuối\s+cùng|cuối)(?!\w)"
)
_GIU_DAU_ITEM = re.compile(
    rf"(?:từ\s+|(?:các|những|2|3|4|hai|ba|bốn)\s+)?(?:ngày|hôm)\s+(?:thứ\s+)?({_MOC_NGAY_KHOA})(?![\w/])(?!\.\d)"
)
_GIU_KHOANG = re.compile(
    rf"\s*(?:–|—|-|đến|tới)\s*((?:ngày|hôm)\s+(?:thứ\s+)?)?({_MOC_NGAY_KHOA})(?!\w)"
)
_GIU_LIET_KE_SEP = re.compile(r"\s*(?:,(?:\s*(?:và|với))?|và|với|&)\s*")
_GIU_LIET_KE_ITEM = re.compile(rf"((?:ngày|hôm)\s+(?:thứ\s+)?)?({_MOC_NGAY_KHOA})(?![\w/])(?!\.\d)")
_DON_VI_KHAC = re.compile(
    r"\s*(?:ngày|hôm|người|bé|em\s+bé|trẻ|điểm|giờ|tiếng|phút|tháng|năm|buổi|sao|đêm|quán|lượt|lần|khu|phòng|vé|đồng)"
    r"(?!\w)"
)
_BUOI_SAU = re.compile(r"\s*(?:buổi\s+)?(?:sáng|chiều|tối|trưa)(?!\w)")
_NGAY_LICH_SAU = re.compile(r"(?:/|\.\d|\s*[-–—]\s*\d|\s*(?:tháng|năm)(?!\w))")
_DONG_TU_SUA_SAU = re.compile(
    r"\s*(?:(?:sẽ|muốn|cần|cứ|hãy|cho|giúp|nên)\s+)?"
    r"(?:đổi|thay|sửa|chỉnh|bỏ|xóa|xoá|thêm|dời|chuyển|xếp|rút|tăng|giảm|đặt|ghim)(?!\w)"
)
_THI_SAU = re.compile(r"\s*thì(?!\w)")
_DAO_BAT_DAU = re.compile(
    r"(?<!\w)(?:(?:từ|các|những)\s+|(?:\d+|một|hai|ba|bốn|tư|năm|sáu|bảy)\s+)?(?:ngày|hôm)(?!\w)"
)
_DAO_DEM_SAU = re.compile(r"^(?:\s+(?:thì|cứ|vẫn))*\s*$")
_DAO_TRUOC_XUNG_DOT = re.compile(
    r"(?:^|[\s,;.?!])(?:đổi|thay(?:\s+đổi)?|sửa|chỉnh(?:\s+sửa)?|bỏ|xóa|xoá|thêm|dời|chuyển|sang|thành"
    r"|giữ(?:\s+(?:nguyên|lại))?|khóa|khoá|cố\s+định)\s*$"
)
_HET_VE_RE = re.compile(r"[,;.!\n]")


def _giai_moc_ngay(tok: str, so_ngay: int) -> int | None:
    if tok.startswith("đầu"):
        return 1
    if tok.startswith("cuối"):
        return so_ngay
    if tok.isdigit():
        return int(tok)
    return _SO_NGAY_NGHI.get(tok)


def _la_ve_nghi_van(t: str, pos: int) -> bool:
    m_end = _HET_VE_RE.search(t, pos)
    tail = t[pos : m_end.start() if m_end else len(t)]
    return bool(_GIU_HOI_SAU.search(tail))


def _giai_n_dau_cuoi(m_nc: re.Match[str], so_ngay: int) -> list[int]:
    dem = _giai_moc_ngay(m_nc.group(1), so_ngay)
    if dem is None or m_nc.group(1).startswith(("đầu", "cuối")) or not (1 <= dem <= so_ngay):
        return []
    if m_nc.group(2).startswith("đầu"):
        return list(range(1, dem + 1))
    return list(range(so_ngay - dem + 1, so_ngay + 1))


def _doc_khoang_ngay(
    t: str, m_k: re.Match[str], so_ngay: int, pending: list[int], prev: int | None
) -> tuple[bool, int | None, int]:
    if _NGAY_LICH_SAU.match(t, m_k.end()) or _BUOI_SAU.match(t, m_k.end()):
        if pending and prev is not None and pending[-1] == prev:
            pending.pop()
        return False, None, m_k.start()
    if not m_k.group(1) and _DON_VI_KHAC.match(t, m_k.end()):
        return False, prev, m_k.start()
    end_v = _giai_moc_ngay(m_k.group(2), so_ngay)
    if pending and prev is not None and pending[-1] == prev:
        pending.pop()
    if prev is not None and end_v is not None and 1 <= prev <= end_v <= so_ngay:
        pending.extend(range(prev, end_v + 1))
    return True, None, m_k.end()


def _bi_chan_sau_muc(t: str, pos: int, allow_thi_giu: bool) -> bool:
    return bool(
        _BUOI_SAU.match(t, pos)
        or _DON_VI_KHAC.match(t, pos)
        or _DONG_TU_SUA_SAU.match(t, pos)
        or (_THI_SAU.match(t, pos) and not allow_thi_giu)
    )


def _doc_muc_liet_ke(
    t: str, nxt: int, so_ngay: int, pending: list[int], prev: int | None, allow_thi_giu: bool
) -> tuple[bool, int | None, int]:
    if m_nc := _GIU_N_DAU_CUOI.match(t, nxt):
        if _bi_chan_sau_muc(t, m_nc.end(), allow_thi_giu):
            return False, prev, nxt
        pending.extend(_giai_n_dau_cuoi(m_nc, so_ngay))
        return True, None, m_nc.end()
    m_l = _GIU_LIET_KE_ITEM.match(t, nxt)
    if m_l is None:
        return False, prev, nxt
    if not m_l.group(1) and re.match(r"\s*(?:tháng|năm)(?!\w)", t[m_l.end() :]):
        if pending and prev is not None and pending[-1] == prev:
            pending.pop()
        return False, None, nxt
    if _bi_chan_sau_muc(t, m_l.end(), allow_thi_giu):
        return False, prev, nxt
    val = _giai_moc_ngay(m_l.group(2), so_ngay)
    if val is not None and 1 <= val <= so_ngay:
        pending.append(val)
    return True, val, m_l.end()


def _doc_danh_sach_ngay(
    t: str, pos: int, so_ngay: int, *, allow_thi_giu: bool = False
) -> tuple[list[int], int] | None:
    if m_nc := _GIU_N_DAU_CUOI.match(t, pos):
        if _BUOI_SAU.match(t, m_nc.end()):
            return None
        pending, prev, pos = _giai_n_dau_cuoi(m_nc, so_ngay), None, m_nc.end()
    elif m_dau := _GIU_DAU_ITEM.match(t, pos):
        if _BUOI_SAU.match(t, m_dau.end()) or _DON_VI_KHAC.match(t, m_dau.end()):
            return None
        prev = _giai_moc_ngay(m_dau.group(1), so_ngay)
        pending = [prev] if prev is not None and 1 <= prev <= so_ngay else []
        pos = m_dau.end()
    else:
        return None
    while True:
        if m_k := _GIU_KHOANG.match(t, pos):
            ok, prev, pos = _doc_khoang_ngay(t, m_k, so_ngay, pending, prev)
            if ok:
                continue
            break
        if m_sep := _GIU_LIET_KE_SEP.match(t, pos):
            ok, prev, new_pos = _doc_muc_liet_ke(t, m_sep.end(), so_ngay, pending, prev, allow_thi_giu)
            if ok:
                pos = new_pos
                continue
        break
    return pending, pos


def ngay_giu_nguyen(cau: str | None, so_ngay: int) -> frozenset[int]:
    """Đọc các số ngày (1..`so_ngay`) người dùng yêu cầu giữ nguyên / không đổi để tránh gợi ý chạm vào."""
    if not cau or so_ngay < 1:
        return frozenset()
    t = unicodedata.normalize("NFC", cau).casefold()
    ra: set[int] = set()
    blocked_spans: list[tuple[int, int]] = []
    for mo in _GIU_MO.finditer(t):
        pos = _GIU_DEM.match(t, mo.end()).end()
        if _GIU_PHU_DINH.search(t[: mo.start()]):
            if parsed := _doc_danh_sach_ngay(t, pos, so_ngay):
                blocked_spans.append((mo.start(), parsed[1]))
            continue
        if parsed := _doc_danh_sach_ngay(t, pos, so_ngay):
            vals, end_pos = parsed
            blocked_spans.append((mo.start(), end_pos))
            if not _la_ve_nghi_van(t, end_pos):
                ra.update(vals)
            continue
        if _la_ve_nghi_van(t, mo.end()):
            continue
        sent_start = max((t.rfind(ch, 0, mo.start()) + 1 for ch in ";.!?\n"), default=0)
        for m_st in _DAO_BAT_DAU.finditer(t, sent_start, mo.start()):
            st = m_st.start()
            if any(a <= st < b for a, b in blocked_spans):
                continue
            if _DAO_TRUOC_XUNG_DOT.search(t[sent_start:st]):
                continue
            inv = _doc_danh_sach_ngay(t, st, so_ngay, allow_thi_giu=True)
            if inv is None or inv[1] > mo.start():
                continue
            if _DAO_DEM_SAU.match(t[inv[1] : mo.start()]):
                ra.update(inv[0])
                blocked_spans.append((st, mo.end()))
                break
    return frozenset(ra)


_THU_MAP = {"hai": 0, "ba": 1, "tư": 2, "năm": 3, "sáu": 4, "bảy": 5, "2": 0, "3": 1, "4": 2, "5": 3, "6": 4, "7": 5}
_TRUOC_THU_TU_SUA = frozenset({
    "ngày", "hôm", "tuần", "tháng", "điểm", "nơi", "chỗ", "lần", "mục", "người", "cái",
    "món", "quán", "bước", "ý", "phần", "chặng", "hạng", "câu", "lượt", "bữa", "buổi",
})
_CUM_TRUOC_THU_TU_RE = re.compile(
    r"(?<!\w)(?:"
    r"quán\s+(?:cà\s+phê|cafe|kafe|coffee|ăn|nước|uống|trà|chè|cơm|phở|bún)"
    r"|nhà\s+hàng|cửa\s+hàng|khách\s+sạn"
    r"|điểm\s+(?:dừng|tham\s+quan|đến|ăn|check[\s-]?in|du\s+lịch)"
    r"|địa\s+điểm|hoạt\s+động|chỗ\s+(?:ở|ăn|chơi|ngủ|nghỉ)|nơi\s+(?:ở|ăn|chơi|tham\s+quan)"
    r"|bữa\s+(?:ăn|sáng|trưa|chiều|tối)|lượt\s+(?:ghé|đi|tham\s+quan)|buổi\s+(?:đi|tham\s+quan)"
    r"|lần\s+(?:đi|ghé|quay\s+lại|thăm)"
    r")\s+$",
    re.I,
)
_TRUOC_T_MA = frozenset({"tầng", "phòng", "quận", "số", "khu", "tháng", "ngày", "nhà"})
_THU_RE = re.compile(
    r"(?<![\w/])(?:(?P<truoc>\w+)\s+)?(?P<thu>thứ\s+(?P<tso>hai|ba|tư|năm|sáu|bảy|[2-7])|(?P<cn>chủ\s+nhật|cn)|t(?P<tma>[2-7]))(?![\w/])",
    re.I,
)
_NGAY_SO_RE = re.compile(
    r"(?<![\w/])(?:ngày|hôm)\s+(?:thứ\s+)?(đầu\s+tiên|đầu|cuối\s+cùng|cuối|một|nhất|hai|ba|bốn|tư|năm|sáu|bảy|\d+)"
    r"(?!\s*/\s*\d)(?!\s*-\s*\d)(?!\s+tháng\b)(?![\w/])",
    re.I,
)
_NGAY_DUONG_CHU_RE = re.compile(
    r"(?<![\w/])(?:ngày|hôm|mùng)\s+(\d{1,2})\s+tháng\s+(\d{1,2})(?:\s+năm\s+(\d{4}))?(?![\w/])",
    re.I,
)
_NGAY_DUONG_FULL_RE = re.compile(
    r"(?<![\w/:.-])(?:(?:ngày|hôm|mùng)\s+)?(\d{1,2})\s*([/-])\s*(\d{1,2})\s*\2\s*(\d{4})(?![\w/:.-])",
    re.I,
)
_NGAY_DUONG_PREFIX_RE = re.compile(
    r"(?<![\w/:.-])(?:ngày|hôm|mùng)\s+(\d{1,2})\s*/\s*(\d{1,2})(?!\s*/\s*\d)(?![\w/])",
    re.I,
)
_NGAY_DUONG_BARE_RE = re.compile(
    r"(?<![\w/:.-])(?<!\d-)(\d{1,2})\s*/\s*(\d{1,2})(?!\s*/\s*\d)(?![\w/:])"
    r"(?!\s*(?:điểm|lượt|yêu\s+cầu|câu|người|ngày|hôm|buổi|sáng|chiều|tối|đêm|giờ|phút|%|trăm|sao|bài|tầng|lần)\b)",
    re.I,
)
_TRUOC_TY_LE = frozenset({"tỷ", "tỉ", "mức", "bài", "câu", "lượt", "điểm", "bước", "phần", "giờ", "số", "hạng"})
_TACH_VE_HANH_DONG = re.compile(r"[,;\n]+|(?<!\w)(?:rồi|sau\s+đó|đồng\s+thời|và)(?!\w)", re.I)
_TU_SANG_RE = re.compile(
    r"(?<!\w)(?:từ\s+)?(.+?)\s+(?:sang|qua|về|đến|tới|lên|xuống)\s+(.+)$",
    re.I,
)
_DAU_HIEU_MOC = re.compile(
    r"(?<!\w)(?:sáng|chiều|tối|ngày|hôm|mùng|thứ|chủ\s+nhật|cn|t[2-7]|\d{1,2}[/-]\d{1,2})(?!\w)",
    re.I,
)

COFFEE_KW = ("ca phe", "cafe", "kafe", "coffee")
_THAY_A_BANG_B_RE = re.compile(
    r"(?<!\w)(?:thay\s+thế|thay\s+đổi|thay|đổi)\s+"
    r"(.+?)\s+(?:bằng|thành|sang(?:\s+đi)?)\s+"
    r"(.+?)(?=(?:[,;\n]|(?<!\w)(?:và|rồi|sau\s+đó|đồng\s+thời|vẫn|giữ|không\s+thay|"
    r"nhé|nha|ạ|giúp|cho\s+(?:mình|tôi|em)|được\s+(?:không|ko))(?:\b|$)|$))",
    re.I,
)
_QUAN_CA_PHE_THU_TU_RE = re.compile(
    r"(?<!\w)(?P<verb>bỏ|xóa|xoá|thay\s+đổi|thay|đổi)\s+"
    r"(?:(?:cái|điểm)\s+)?quán\s+(?:cà\s+phê|cafe|kafe|coffee)\s+"
    r"(?:thứ\s+(?P<num>\d+|một|nhất|hai|ba|bốn|tư|năm|sáu|bảy)|(?P<rel>đầu\s+tiên|đầu|cuối\s+cùng|cuối))"
    r"(?:\s+(?:trong|của)\s+lịch(?:\s+trình)?)?"
    r"(?:\s+(?:bằng|thành|sang(?:\s+đi)?)\s+(?P<moi>[^,;\n!?]+?))?"
    r"(?:\s*(?:[,;.!?\n]|$|\s+(?:và|rồi|để\s+trống|đi(?:\s+nhé|\s+nha|\s+luôn)?|luôn|"
    r"nhé|nha|ạ|giúp(?:\s+(?:mình|tôi|em))?|cho\s+(?:mình|tôi|em))))",
    re.I,
)
_QUAN_CA_PHE_TEN_RE = re.compile(
    r"quán\s+(?:cà\s+phê|cafe|kafe|coffee)\s+"
    r"(?:thứ\s+(?:\d+|một|nhất|hai|ba|bốn|tư|năm|sáu|bảy)|đầu\s+tiên|đầu|cuối\s+cùng|cuối)",
    re.I,
)
_DUOI_DIEM_RE = re.compile(
    r"(?:\s+(?:nhé|nha|ạ|đi|luôn|giúp(?:\s+(?:mình|tôi|em))?|cho\s+(?:mình|tôi|em)))+[\s.!]*$",
    re.I,
)
_DE_TRONG_RE = re.compile(r"(?<!\w)để\s+trống(?!\w)", re.I)
_QUAN_KHAC_RE = re.compile(
    r"^(?:(?:đi|một)\s+)?(?:quán(?:\s+(?:cà\s+phê|cafe|kafe|coffee))?|chỗ|điểm|nơi)\s+khác$",
    re.I,
)


def la_quan_ca_phe(d: dict) -> bool:
    """Return True if a place entry is a coffee/drink venue (shared with apply.py)."""
    return bool(d.get("la_quan") or any(kw in bo_dau(d["ten"]).casefold() for kw in COFFEE_KW))


def ds_quan_ca_phe_trong_lich(bang: v2.BangV2, khung: dict) -> list[tuple[int, str, str]]:
    """List `(ngay, buoi, place_id)` for coffee venues in `khung` in chronological order."""
    out: list[tuple[int, str, str]] = []
    for ng in khung["ngay"]:
        for b in v2.BUOI:
            for j in ng["buoi"][b]:
                d = bang.theo_id.get(j)
                if d is not None and la_quan_ca_phe(d):
                    out.append((ng["ngay"], b, j))
    return out


def _giai_ngay_duong_date(dd: int, mm: int, yyyy: int | None, goc: dt.date | None) -> dt.date | None:
    if not (1 <= mm <= 12 and 1 <= dd <= 31):
        return None
    if yyyy is not None:
        try:
            return dt.date(yyyy, mm, dd)
        except ValueError:
            return None
    if goc is None:
        # Không có ngày khởi hành: vẫn xác thực dd/mm hợp lệ (dùng năm nhuận mẫu để cho phép 29/02).
        try:
            return dt.date(2028, mm, dd)
        except ValueError:
            return None
    best: dt.date | None = None
    best_dist: int | None = None
    for y in (goc.year - 1, goc.year, goc.year + 1):
        try:
            cand = dt.date(y, mm, dd)
        except ValueError:
            continue
        dist = abs((cand - goc).days)
        if best_dist is None or dist < best_dist:
            best = cand
            best_dist = dist
    return best


def _trich_ngay_duong(
    doan: str, ngay_di: str | None
) -> tuple[list[tuple[dt.date, str]], list[tuple[int, int]]]:
    """Trích các ngày dương lịch hợp lệ `(date, raw_text)` và span đã khớp để loại khỏi `_NGAY_SO_RE`."""
    t = unicodedata.normalize("NFC", doan).casefold()
    goc = ngay_goc_tu_luu(ngay_di)
    out: list[tuple[dt.date, str]] = []
    spans: list[tuple[int, int]] = []

    def _overlaps(a: int, b: int) -> bool:
        return any(not (b <= s or a >= e) for s, e in spans)

    for mo in _NGAY_DUONG_FULL_RE.finditer(t):
        dd, mm, yyyy = int(mo.group(1)), int(mo.group(3)), int(mo.group(4))
        d_val = _giai_ngay_duong_date(dd, mm, yyyy, goc)
        if d_val is not None:
            spans.append((mo.start(), mo.end()))
            out.append((d_val, f"{dd:02d}/{mm:02d}/{yyyy}"))
    for mo in _NGAY_DUONG_CHU_RE.finditer(t):
        if _overlaps(mo.start(), mo.end()):
            continue
        dd, mm = int(mo.group(1)), int(mo.group(2))
        yyyy = int(mo.group(3)) if mo.group(3) else None
        d_val = _giai_ngay_duong_date(dd, mm, yyyy, goc)
        if d_val is not None:
            spans.append((mo.start(), mo.end()))
            raw = f"{dd:02d}/{mm:02d}/{yyyy}" if yyyy is not None else f"{dd:02d}/{mm:02d}"
            out.append((d_val, raw))
    for mo in _NGAY_DUONG_PREFIX_RE.finditer(t):
        if _overlaps(mo.start(), mo.end()):
            continue
        dd, mm = int(mo.group(1)), int(mo.group(2))
        d_val = _giai_ngay_duong_date(dd, mm, None, goc)
        if d_val is not None:
            spans.append((mo.start(), mo.end()))
            out.append((d_val, f"{dd:02d}/{mm:02d}"))
    for mo in _NGAY_DUONG_BARE_RE.finditer(t):
        if _overlaps(mo.start(), mo.end()):
            continue
        prev_words = re.findall(r"\w+", t[: mo.start()])
        if prev_words and prev_words[-1] in _TRUOC_TY_LE:
            continue
        dd, mm = int(mo.group(1)), int(mo.group(2))
        d_val = _giai_ngay_duong_date(dd, mm, None, goc)
        if d_val is not None:
            spans.append((mo.start(), mo.end()))
            out.append((d_val, f"{dd:02d}/{mm:02d}"))
    return out, spans


def _trich_thu_va_ngay_so(
    doan: str, so_ngay: int, ngay_di: str | None = None
) -> tuple[list[tuple[int, str]], list[int], list[tuple[dt.date, str]]]:
    """Trích `(weekday 0..6, nhãn)`, danh sách ngày số `1..so_ngay`, và danh sách ngày dương lịch."""
    t = unicodedata.normalize("NFC", doan).casefold()
    thu_ds: list[tuple[int, str]] = []
    for mo in _THU_RE.finditer(t):
        truoc = (mo.group("truoc") or "").casefold()
        tso = mo.group("tso")
        cn = mo.group("cn")
        if tso is not None:
            if truoc in _TRUOC_THU_TU_SUA or _CUM_TRUOC_THU_TU_RE.search(t[: mo.start("thu")]):
                continue
            wd = _THU_MAP[tso.casefold()]
            label = THU[wd]
        elif cn is not None:
            tok = " ".join(cn.casefold().split())
            if tok == "cn" and truoc in {"khu", "số", "ngành", "mã"}:
                continue
            wd = 6
            label = "Chủ nhật"
        else:
            if truoc in _TRUOC_T_MA:
                continue
            wd = _THU_MAP[mo.group("tma")]
            label = THU[wd]
        thu_ds.append((wd, label))
    ngay_duong_ds, cal_spans = _trich_ngay_duong(doan, ngay_di)
    ngay_ds: list[int] = []
    for mo in _NGAY_SO_RE.finditer(t):
        if any(not (mo.end() <= s or mo.start() >= e) for s, e in cal_spans):
            continue
        val = _giai_moc_ngay(" ".join(mo.group(1).casefold().split()), so_ngay)
        if val is not None:
            ngay_ds.append(val)
    return thu_ds, ngay_ds, ngay_duong_ds


def _ds_ngay_chuyen(ngay_di: str | None, so_ngay: int) -> str:
    return ", ".join(nhan_ngay_day_du(ngay_di, d, hoa=True) for d in range(1, so_ngay + 1))


def _format_cal_date(d: dt.date, goc: dt.date | None) -> str:
    thu_raw = THU[d.weekday()]
    thu = thu_raw[0].upper() + thu_raw[1:]
    yr = f"/{d.year}" if (goc is None or d.year != goc.year) else ""
    return f"{thu} {d.day:02d}/{d.month:02d}{yr}"


def _kiem_doan_thu(
    doan: str, ngay_di: str | None, so_ngay: int
) -> tuple[int | None, dict | None]:
    """Đối chiếu thứ trong tuần, ngày dương lịch và ngày số trong `doan`; trả `(ngay_chuan | None, loi | None)`."""
    thu_ds, ngay_ds, ngay_duong_ds = _trich_thu_va_ngay_so(doan, so_ngay, ngay_di)
    if not thu_ds and not ngay_duong_ds:
        return None, None
    goc = ngay_goc_tu_luu(ngay_di)
    ten_thu = ", ".join(dict.fromkeys(label for _, label in thu_ds))
    ten_cal = ", ".join(dict.fromkeys(raw for _, raw in ngay_duong_ds))
    if goc is None:
        moc_txt = ten_cal or ten_thu
        return None, {
            "diem": moc_txt,
            "ma_luat": "thu_chua_co_ngay_di",
            "cau": (
                f"Lịch này chưa có ngày khởi hành nên mình chưa xác định được {moc_txt} là ngày thứ mấy "
                f"của chuyến (chuyến có {so_ngay} ngày). Bạn muốn nói ngày nào từ ngày 1 đến ngày {so_ngay}?"
            ),
        }
    end_date = goc + dt.timedelta(days=so_ngay - 1)
    ds_chuyen = _ds_ngay_chuyen(ngay_di, so_ngay)

    # 1) Kiểm ngày dương lịch ngoài khoảng chuyến trước.
    cal_ngoai = [(d_val, raw) for d_val, raw in ngay_duong_ds if not (goc <= d_val <= end_date)]
    if cal_ngoai:
        ten_ngoai = ", ".join(dict.fromkeys(f"{_format_cal_date(d_val, goc)}" for d_val, _ in cal_ngoai))
        return None, {
            "diem": ten_ngoai,
            "ma_luat": "ngay_ngoai_chuyen",
            "cau": (
                f"Ngày {ten_ngoai} nằm ngoài khoảng ngày của chuyến hiện tại ({ds_chuyen}). "
                "Bạn muốn chọn ngày nào trong chuyến?"
            ),
        }
    d_cal: int | None = None
    if ngay_duong_ds:
        cac_ngay_cal = list(dict.fromkeys((d_val - goc).days + 1 for d_val, _ in ngay_duong_ds))
        if len(cac_ngay_cal) > 1:
            mo_ta = ", ".join(nhan_ngay_day_du(ngay_di, d, hoa=True) for d in cac_ngay_cal)
            return None, {
                "diem": ten_cal,
                "ma_luat": "thu_mau_thuan",
                "cau": (
                    f"Câu bạn có nhắc nhiều ngày khác nhau ({mo_ta}) nên mình chưa rõ bạn chọn ngày nào. "
                    "Bạn xác nhận giúp mình một ngày cụ thể nhé?"
                ),
            }
        d_cal = cac_ngay_cal[0]

    # 2) Kiểm thứ trong tuần (nếu có).
    d_thu: int | None = None
    if thu_ds:
        wd_map = {(goc + dt.timedelta(days=d - 1)).weekday(): d for d in range(1, so_ngay + 1)}
        ngoai = [label for wd, label in thu_ds if wd not in wd_map]
        if ngoai:
            ten_ngoai = ", ".join(dict.fromkeys(ngoai))
            return None, {
                "diem": ten_ngoai,
                "ma_luat": "thu_ngoai_chuyen",
                "cau": (
                    f"{ten_ngoai} nằm ngoài khoảng ngày của chuyến hiện tại ({ds_chuyen}). "
                    "Bạn muốn chọn ngày nào trong chuyến?"
                ),
            }
        cac_ngay_thu = list(dict.fromkeys(wd_map[wd] for wd, _ in thu_ds))
        if len(cac_ngay_thu) > 1:
            mo_ta = ", ".join(nhan_ngay_day_du(ngay_di, d, hoa=True) for d in cac_ngay_thu)
            return None, {
                "diem": ten_thu,
                "ma_luat": "thu_mau_thuan",
                "cau": (
                    f"Câu bạn có nhắc nhiều ngày khác nhau ({mo_ta}) nên mình chưa rõ bạn chọn ngày nào. "
                    "Bạn xác nhận giúp mình một ngày cụ thể nhé?"
                ),
            }
        d_thu = cac_ngay_thu[0]

    # 3) Mâu thuẫn ngày dương lịch vs thứ trong tuần.
    if d_cal is not None and d_thu is not None and d_cal != d_thu:
        cal_txt = nhan_ngay_day_du(ngay_di, d_cal, hoa=True)
        thu_txt = nhan_ngay_day_du(ngay_di, d_thu, hoa=True)
        return None, {
            "diem": f"{ten_cal} / {ten_thu}",
            "ma_luat": "thu_mau_thuan",
            "cau": (
                f"Trong câu có sự chưa khớp giữa {cal_txt} và {thu_txt}. "
                f"Bạn muốn áp dụng cho {cal_txt} hay {thu_txt}?"
            ),
        }

    d_target = d_cal if d_cal is not None else d_thu
    khoa_ngay = ngay_giu_nguyen(doan, so_ngay)
    cac_ngay_so = [d for d in dict.fromkeys(ngay_ds) if d not in khoa_ngay]
    if d_target is not None and any(d_so != d_target for d_so in cac_ngay_so):
        d_so = next(x for x in cac_ngay_so if x != d_target)
        so_txt = nhan_ngay_day_du(ngay_di, d_so, hoa=True) if 1 <= d_so <= so_ngay else f"Ngày {d_so}"
        target_txt = nhan_ngay_day_du(ngay_di, d_target, hoa=True)
        return None, {
            "diem": ten_thu or ten_cal,
            "ma_luat": "thu_mau_thuan",
            "cau": (
                f"Trong câu có sự chưa khớp giữa {so_txt} và {target_txt}. "
                f"Bạn muốn áp dụng cho {so_txt} hay {target_txt}?"
            ),
        }
    return d_target, None


def doi_chieu_thu_trong_cau(hanh_dong: list, cau: str, luu: dict) -> tuple[list, list[dict]]:
    """Hậu kiểm tất định đối chiếu thứ trong tuần, ngày dương lịch và ngày số theo `luu['ngay_di']`."""
    if not cau or not hanh_dong:
        return list(hanh_dong), []
    so_ngay = luu["khung"]["tham_so"]["so_ngay"]
    ngay_di = luu.get("ngay_di")
    cac_hd_lich = [idx for idx, h in enumerate(hanh_dong) if h.loai not in (
        "doi_ngay_di", "doi_so_ngay", "doi_tham_so", "doi_hang_o",
    )]
    if not cac_hd_lich:
        return list(hanh_dong), []
    raw_ve = [v.strip() for v in _TACH_VE_HANH_DONG.split(unicodedata.normalize("NFC", cau)) if v.strip()]

    def _co_moc(v: str) -> bool:
        t_ds, _, c_ds = _trich_thu_va_ngay_so(v, so_ngay, ngay_di)
        return bool(t_ds or c_ds)

    ve_co_moc = [v for v in raw_ve if _co_moc(v)]
    giu: list = []
    loi_ds: list[dict] = []
    da_bao: set[tuple[str, str]] = set()
    gan_theo_ve = len(cac_hd_lich) > 1 and len(raw_ve) == len(hanh_dong)
    dung_ve_chung = len(cac_hd_lich) == 1

    for idx, h in enumerate(hanh_dong):
        if idx not in cac_hd_lich:
            giu.append(h)
            continue
        if gan_theo_ve:
            doan = raw_ve[idx]
        elif dung_ve_chung:
            doan = cau
        elif len(ve_co_moc) == 1 and len(cac_hd_lich) > 1:
            doan = ve_co_moc[0]
        else:
            doan = cau
        if (
            h.loai == "doi_buoi"
            and (m_ts := _TU_SANG_RE.search(doan))
            and _DAU_HIEU_MOC.search(m_ts.group(1))
            and _DAU_HIEU_MOC.search(m_ts.group(2))
        ):
            nguon_doan, dich_doan = m_ts.group(1), m_ts.group(2)
            _, loi_nguon = _kiem_doan_thu(nguon_doan, ngay_di, so_ngay)
            if loi_nguon is not None:
                key = (loi_nguon["ma_luat"], loi_nguon["cau"])
                if key not in da_bao:
                    da_bao.add(key)
                    loi_ds.append(loi_nguon)
                continue
            d_thu, loi = _kiem_doan_thu(dich_doan, ngay_di, so_ngay)
        else:
            d_thu, loi = _kiem_doan_thu(doan, ngay_di, so_ngay)
        if loi is not None:
            key = (loi["ma_luat"], loi["cau"])
            if key not in da_bao:
                da_bao.add(key)
                loi_ds.append(loi)
            continue
        if d_thu is not None and h.ngay != d_thu:
            h = h.model_copy(update={"ngay": d_thu})
        giu.append(h)
    return giu, loi_ds


_DONG_TU_SUA_NGAY_RE = re.compile(
    r"(?<!\w)(?:"
    r"bỏ(?!\s+túi\b)|xóa|xoá|thêm|đổi|dời|thay|chuyển"
    r"|(?<!nhà )(?<!chỗ )(?<!khu )nghỉ(?!\s+dưỡng\b)"
    r"|để\s+trống"
    r")(?!\w)",
    re.I,
)
_DOI_NGAY_DI_RE = re.compile(
    r"(?<!\w)(?:"
    r"đổi\s+(?:lại\s+)?ngày\s+(?:đi|khởi\s+hành|xuất\s+phát|bắt\s+đầu|về)"
    r"|dời\s+(?:lại\s+)?(?:ngày\s+(?:đi|khởi\s+hành|xuất\s+phát)|chuyến(?:\s+đi)?)\s+sang"
    r"|khởi\s+hành\s+(?:vào\s+)?(?:ngày|hôm|thứ|chủ\s+nhật|cn|t[2-7]|\d)"
    r"|chuyển\s+(?:lại\s+)?(?:ngày\s+(?:đi|khởi\s+hành|xuất\s+phát)|chuyến(?:\s+đi)?)\s+sang"
    r"|thay\s+(?:đổi\s+)?ngày\s+(?:đi|khởi\s+hành|xuất\s+phát)"
    r")(?!\w)",
    re.I,
)
_CAU_HOI_THONG_TIN_THUAN_RE = re.compile(
    r"(?<!\w)(?:"
    r"mở\s+cửa\s+(?:mấy\s+giờ|lúc\s+nào|khi\s+nào|không|ko)"
    r"|đóng\s+cửa\s+(?:mấy\s+giờ|lúc\s+nào|khi\s+nào)"
    r"|thời\s+tiết|giá\s+vé|bao\s+nhiêu\s+tiền|mấy\s+giờ"
    r"|có\s+mưa\s+(?:không|ko)|mưa\s+(?:không|ko)"
    r"|đổi\s+tiền|chuyển\s+tiền|gửi\s+tiền|rút\s+tiền"
    r"|đổi\s+[^,.?]{0,25}?(?:usd|vnd|eur|jpy|krw|ngoại\s+tệ|tiền\s+tệ|tiền\s+lẻ)"
    r")(?!\w)",
    re.I,
)


def kiem_mau_thuan_ngay_trong_cau_sua(cau: str, luu: dict) -> list[dict]:
    """Bắt mâu thuẫn thứ ↔ ngày dương lịch / ngoài chuyến trong câu sửa khi `hieu_sua` trả rỗng."""
    if not cau or not luu:
        return []
    norm = unicodedata.normalize("NFC", cau).strip()
    if not norm or not _DONG_TU_SUA_NGAY_RE.search(norm):
        return []
    if _DOI_NGAY_DI_RE.search(norm) or _CAU_HOI_THONG_TIN_THUAN_RE.search(norm):
        return []
    so_ngay = luu["khung"]["tham_so"]["so_ngay"]
    ngay_di = luu.get("ngay_di")
    cac_ve = [v.strip() for v in _TACH_VE_HANH_DONG.split(norm) if v.strip()] or [norm]
    loi_ds: list[dict] = []
    da_bao: set[tuple[str, str]] = set()

    def _them_loi(loi: dict | None) -> None:
        if loi is None:
            return
        key = (loi["ma_luat"], loi["cau"])
        if key not in da_bao:
            da_bao.add(key)
            loi_ds.append(loi)

    for doan in cac_ve:
        if (
            (m_ts := _TU_SANG_RE.search(doan))
            and _DAU_HIEU_MOC.search(m_ts.group(1))
            and _DAU_HIEU_MOC.search(m_ts.group(2))
        ):
            _, loi_nguon = _kiem_doan_thu(m_ts.group(1), ngay_di, so_ngay)
            _, loi_dich = _kiem_doan_thu(m_ts.group(2), ngay_di, so_ngay)
            _them_loi(loi_nguon)
            _them_loi(loi_dich)
        else:
            _, loi = _kiem_doan_thu(doan, ngay_di, so_ngay)
            _them_loi(loi)
    return loi_ds


_CUM_LOAI_CHUNG = frozenset({
    "quán cà phê", "quán cafe", "quán kafe", "quán coffee",
    "quan ca phe", "quan cafe", "quan kafe", "quan coffee",
    "cà phê", "cafe", "kafe", "coffee", "ca phe",
    "quán ăn", "quan an", "nhà hàng", "nha hang",
    "địa điểm", "dia diem", "điểm tham quan", "diem tham quan",
    "điểm dừng", "diem dung", "chỗ ở", "cho o", "khách sạn", "khach san",
})


def _tim_ten_trong_cum(bang: v2.BangV2, cum: str, trong=None) -> list[str]:
    """Quét dài nhất tìm các ID địa điểm rõ tên trong cụm chữ tiếng Việt."""
    tu_cau = tu_trong_cau(chuan_ten(cum or ""))
    if not tu_cau:
        return []
    cau_kd = all(w == bo_dau(w) for w in tu_cau)
    found: list[str] = []
    p = 0
    while p < len(tu_cau):
        matched = False
        for n in range(min(len(tu_cau) - p, 12), 0, -1):
            khuc = " ".join(tu_cau[p : p + n])
            if khuc.casefold() in _CUM_LOAI_CHUNG:
                p += n
                matched = True
                break
            uv, chi_loai = ung_vien(bang, khuc, trong=trong, khong_dau=cau_kd)
            if not uv and not cau_kd and n >= 2:
                uv, chi_loai = ung_vien(bang, khuc, trong=trong, khong_dau=True)
            if len(uv) == 1 and not chi_loai:
                if uv[0] not in found:
                    found.append(uv[0])
                p += n
                matched = True
                break
        if not matched:
            p += 1
    return found


def kiem_chieu_thay_diem(bang: v2.BangV2, hanh_dong: list, cau: str, luu: dict) -> tuple[list, bool]:
    """Hậu kiểm tất định chặn LLM đảo chiều 'thay A bằng B' thành 'thay B bằng A'."""
    if not cau or not hanh_dong:
        return list(hanh_dong), False
    norm = unicodedata.normalize("NFC", cau)
    pairs: set[tuple[str, str]] = set()
    for mo in _THAY_A_BANG_B_RE.finditer(norm):
        ids_a = _tim_ten_trong_cum(bang, mo.group(1))
        ids_b = _tim_ten_trong_cum(bang, mo.group(2))
        if len(ids_a) == 1 and len(ids_b) == 1 and ids_a[0] != ids_b[0]:
            pairs.add((ids_a[0], ids_b[0]))
    if not pairs:
        return list(hanh_dong), False
    trong = {*vi_tri(luu["khung"]), *({j for ng in luu["khung"]["ngay"] for j in ng["buoi"]["toi"]})}
    out: list = []
    swapped = False
    for h in hanh_dong:
        if h.loai != "thay_diem" or not h.ten or not h.ten_moi:
            out.append(h)
            continue
        id_ten = tim_diem(bang, "thay_diem", h.ten, trong)[0] or khop_ten(bang, h.ten)
        id_moi = khop_ten(bang, h.ten_moi) or tim_diem(bang, "them_diem", h.ten_moi, trong)[0]
        if id_ten and id_moi and (id_moi, id_ten) in pairs and (id_ten, id_moi) not in pairs:
            h = h.model_copy(
                update={
                    "ten": bang.theo_id[id_moi]["ten"],
                    "ten_moi": bang.theo_id[id_ten]["ten"],
                }
            )
            swapped = True
        out.append(h)
    return out, swapped


def la_cau_quan_ca_phe_thu_tu(cau: str | None) -> bool:
    """True nếu `cau` nhắc đích danh kiểu 'quán cà phê thứ 2' / 'quán cafe đầu tiên'."""
    if not cau:
        return False
    return bool(_QUAN_CA_PHE_TEN_RE.search(unicodedata.normalize("NFC", cau)))


def giai_quan_ca_phe_thu_tu(bang: v2.BangV2, luu: dict, cau: str) -> tuple[list[HanhDong], dict | None]:
    """Bộ giải tất định cho lệnh 'bỏ/đổi/thay quán cà phê thứ N / đầu tiên / cuối cùng'."""
    if not cau:
        return [], None
    norm = unicodedata.normalize("NFC", cau).strip()
    mo = _QUAN_CA_PHE_THU_TU_RE.search(norm)
    if mo is None:
        return [], None
    verb = " ".join(mo.group("verb").casefold().split())
    num_tok = (mo.group("num") or "").casefold()
    rel_tok = " ".join((mo.group("rel") or "").casefold().split())
    raw_moi = (mo.group("moi") or "").strip()
    if raw_moi:
        raw_moi = _DUOI_DIEM_RE.sub("", raw_moi).strip(" .!?")
    cafes = ds_quan_ca_phe_trong_lich(bang, luu["khung"])
    is_drop = verb in ("bỏ", "xóa", "xoá")
    nhan_v = "bỏ" if is_drop else "đổi"

    if not cafes:
        return [], {
            "diem": "quán cà phê",
            "ma_luat": "khong_du_quan_ca_phe",
            "cau": f"Lịch hiện tại chưa có quán cà phê nào để {nhan_v}.",
        }

    ordinal: int | None = None
    if rel_tok:
        idx = 0 if rel_tok.startswith("đầu") else len(cafes) - 1
    else:
        ordinal = _giai_moc_ngay(num_tok, 99)
        if ordinal is None or ordinal < 1:
            return [], None
        if ordinal > len(cafes):
            ngay_di = luu.get("ngay_di")
            ds_ten = ", ".join(
                f"{bang.theo_id[j]['ten']} ({nhan_ngay_day_du(ngay_di, n)})" for n, _, j in cafes
            )
            goi_y_thu = ""
            goc = ngay_goc_tu_luu(ngay_di)
            if goc is not None and num_tok in _THU_MAP:
                wd = _THU_MAP[num_tok]
                trung = [
                    (n, j) for n, _, j in cafes
                    if (goc + dt.timedelta(days=n - 1)).weekday() == wd
                ]
                if trung:
                    n_tr, j_tr = trung[0]
                    goi_y_thu = (
                        f" Nếu bạn muốn nói quán ở {nhan_ngay_day_du(ngay_di, n_tr)}, "
                        f"hãy nhắn rõ tên {bang.theo_id[j_tr]['ten']} nhé."
                    )
            return [], {
                "diem": f"quán cà phê thứ {ordinal}",
                "ma_luat": "khong_du_quan_ca_phe",
                "cau": (
                    f"Lịch hiện tại chỉ có {len(cafes)} quán cà phê ({ds_ten}), "
                    f"chưa có quán cà phê thứ {ordinal}.{goi_y_thu}"
                ),
            }
        idx = ordinal - 1

    ngay, buoi, place_id = cafes[idx]
    ten_cu = bang.theo_id[place_id]["ten"]
    if is_drop:
        cach_toi = "de_trong" if _DE_TRONG_RE.search(norm) else None
        return [HanhDongToiHoiBo(loai="bo_diem", ten=ten_cu, ngay=ngay, buoi=buoi, cach_toi=cach_toi)], None
    if not raw_moi or _QUAN_KHAC_RE.fullmatch(raw_moi):
        ten_moi = "quán cà phê khác" if (buoi == "toi" and raw_moi) else None
    else:
        ids_moi = _tim_ten_trong_cum(bang, raw_moi)
        ten_moi = bang.theo_id[ids_moi[0]]["ten"] if len(ids_moi) == 1 else raw_moi
    return [HanhDongToiHoiBo(loai="thay_diem", ten=ten_cu, ten_moi=ten_moi, ngay=ngay, buoi=buoi)], None
