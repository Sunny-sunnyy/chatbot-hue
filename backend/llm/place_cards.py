"""Công tắc `the_noi` — thẻ địa chỉ / giờ mở cửa / giá vé lẻ của một nơi chép từ bài riêng."""
import re
import unicodedata
from dataclasses import dataclass

from llm import corpus_catalog as lk

NHOM_NOI = (
    "heritages/heritage/",
    "travel/places/",
    "foods/restaurants/",
    "foods/cafes/",
    "performing_arts/arts/",
)
BAI_VE_LE = "travel/tickets/Vé tham quan Quần thể Di tích Cố đô Huế.md"
TRAN_THE = 25
MUC_THE = "Địa chỉ và giờ mở cửa (dòng chép nguyên từ bài)"
MUC_VE = "Bảng giá vé lẻ từng điểm (hàng chép nguyên từ bài)"
HOI_HEP = re.compile(r"giờ|mở cửa|địa chỉ|ở đâu|đường nào|chỗ nào", re.I)

_NHAN = (
    re.compile(r"^(địa chỉ[^:]{0,25}|khu vực)\s*:", re.I),
    re.compile(r"^giờ (mở cửa|hoạt động)[^:]{0,25}:", re.I),
)
_NHAN_DC_PHU = re.compile(r"^(?:không gian (?:biểu diễn|tổ chức)|địa điểm[^:]{0,25})\s*:\s*(.+)", re.I)
_NHAN_DC_CHI_NHANH = re.compile(
    r"^(?:chi nhánh|cơ sở)\s+[^:]{1,40}:\s*([^\n]+?)(?:\.\s*giờ\s+(?:mở cửa|hoạt động)\s*:|$)",
    re.I,
)
_NHAN_GIO_DAI = re.compile(r"^giờ (mở cửa|hoạt động)[^:]{0,80}:\s*(.+)", re.I)
_NHAN_GIO_NOI = re.compile(r"(?:\.\s+)(giờ (?:mở cửa|hoạt động)\s*:\s*.+)", re.I)
_NHAN_GIO_PHU = re.compile(
    r"^(?:suất diễn|khung giờ (?:biểu diễn|đi bộ|hoạt động)[^:]{0,30}|"
    r"thời gian hoạt động[^:]{0,25}|thời điểm thưởng thức[^:]{0,25})\s*:\s*(.+)",
    re.I,
)
_HANG_VE = re.compile(
    r"^\|\s*\d+\s*\|\s*([^|(*]+?)\s*(?:\*?\([^|]*\)\*?)?\s*\|[^|]*\|\s*(?:[\d.]+|Miễn phí)\s*\|"
)


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text or "")


@dataclass(frozen=True)
class Noi:
    ten: str
    rel: str
    mau: re.Pattern
    dong: tuple[str, ...]
    ve: str | None
    bai: lk.Bai
    che: tuple[str, ...] = ()


@dataclass(frozen=True)
class Bang:
    noi: tuple[Noi, ...]
    ve_rel: str = ""
    ve_tieu_de: str = ""
    ve_dau: str = ""


def _trich_dia_chi(bai: lk.Bai) -> str | None:
    dc = next((d for d in bai.dong if _NHAN[0].match(d)), None)
    if dc is not None:
        return dc
    for d in bai.dong:
        m = _NHAN_DC_PHU.match(d)
        if m:
            return f"Địa chỉ: {m.group(1).strip()}"
    if bai.rel.startswith(("foods/cafes/", "foods/restaurants/")):
        for d in bai.dong:
            m = _NHAN_DC_CHI_NHANH.match(d)
            if m:
                return f"Địa chỉ: {m.group(1).strip().rstrip('.')}"
    return None


def _trich_gio(bai: lk.Bai) -> str | None:
    gio = next((d for d in bai.dong if _NHAN[1].match(d)), None)
    if gio is not None:
        return gio
    for d in bai.dong:
        m = _NHAN_GIO_DAI.match(d)
        if m:
            return f"Giờ {m.group(1).lower()}: {m.group(2).strip()}"
    for d in bai.dong:
        m = _NHAN_GIO_NOI.search(d)
        if m:
            raw = m.group(1).strip()
            return raw[0].upper() + raw[1:]
    for d in bai.dong:
        m = _NHAN_GIO_PHU.match(d)
        if m:
            return f"Giờ hoạt động: {m.group(1).strip()}"
    return None


def _trich_dong_noi(bai: lk.Bai) -> tuple[str, ...]:
    """Trích 0–2 dòng (Địa chỉ, Giờ mở cửa/hoạt động) giữ nhãn đầu dòng chuẩn cho Sổ tay & Thẻ nơi."""
    return tuple(d for d in (_trich_dia_chi(bai), _trich_gio(bai)) if d)


def dung_bang(muc_luc: tuple[lk.Bai, ...]) -> Bang:
    """Bảng thẻ từ mục lục kho (`lk.nap_muc_luc`) — tính MỘT lần lúc nạp cấu hình."""
    bai_ve = next((b for b in muc_luc if b.rel == BAI_VE_LE), None)
    hang_ve, ve_dau = {}, ""
    for i, dong in enumerate(bai_ve.dong if bai_ve else ()):
        khop = _HANG_VE.match(dong)
        if khop:
            hang_ve[" ".join(_nfc(khop.group(1)).replace("Lăng vua", "Lăng").split())] = dong
        elif (
            not hang_ve
            and dong.startswith("|")
            and bai_ve.dong[i + 1 : i + 2]
            and bai_ve.dong[i + 1].startswith("| :")
        ):
            ve_dau = dong
    noi, moi_ten = [], [_nfc(b.tieu_de) for b in muc_luc]
    for bai in muc_luc:
        if not bai.rel.startswith(NHOM_NOI):
            continue
        ten = _nfc(bai.tieu_de)
        mau = re.compile(rf"(?<!\w){re.escape(ten)}(?!\w)")
        dong = _trich_dong_noi(bai)
        ve = hang_ve.get(ten) or hang_ve.get(ten.removesuffix(" Huế"))
        if dong or ve:
            noi.append(Noi(ten, bai.rel, mau, dong, ve, bai, tuple(t for t in moi_ten if t != ten and mau.search(t))))
    return Bang(tuple(noi), bai_ve.rel if bai_ve else "", bai_ve.tieu_de if bai_ve else "", ve_dau)


def _co_ten(noi: Noi, ngu_canh: str) -> bool:
    for dai in noi.che:
        ngu_canh = ngu_canh.replace(dai, " ")
    return bool(noi.mau.search(ngu_canh))


def the_moi(bang: Bang, ngu_canh: str, rel_da_co: frozenset[str], con: int) -> tuple[tuple[Noi, ...], tuple[str, ...]]:
    """Thẻ mới cho ngữ cảnh hiện có: (các nơi được gắn thẻ, các hàng vé lẻ kèm theo)."""
    ngu_canh = _nfc(ngu_canh)
    noi = tuple(
        n
        for n in bang.noi
        if n.rel not in rel_da_co and (n.dong or n.ve not in ngu_canh) and _co_ten(n, ngu_canh)
    )[: max(con, 0)]
    return noi, tuple(n.ve for n in noi if n.ve and n.ve not in ngu_canh)
