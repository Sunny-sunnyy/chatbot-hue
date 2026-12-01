"""Công tắc `the_noi` — thẻ địa chỉ / giờ mở cửa / giá vé lẻ của một nơi chép từ bài riêng."""
import re
import unicodedata
from dataclasses import dataclass

from llm import corpus_catalog as lk

NHOM_NOI = ("heritages/heritage/", "travel/places/", "foods/restaurants/", "foods/cafes/")
BAI_VE_LE = "travel/tickets/Vé tham quan Quần thể Di tích Cố đô Huế.md"
TRAN_THE = 25
MUC_THE = "Địa chỉ và giờ mở cửa (dòng chép nguyên từ bài)"
MUC_VE = "Bảng giá vé lẻ từng điểm (hàng chép nguyên từ bài)"
HOI_HEP = re.compile(r"giờ|mở cửa|địa chỉ|ở đâu|đường nào|chỗ nào", re.I)

_NHAN = (
    re.compile(r"^(địa chỉ[^:]{0,25}|khu vực)\s*:", re.I),
    re.compile(r"^giờ (mở cửa|hoạt động)[^:]{0,25}:", re.I),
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
        dong = tuple(d for d in (next((d for d in bai.dong if nhan.match(d)), None) for nhan in _NHAN) if d)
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
