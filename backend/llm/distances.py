"""Khoảng cách + phút đi xe giữa hai điểm của bảng lịch (plan `docs/superpowers/plans/2026-11-16-khoang-cach-plan.md`).

Vì sao là code: số km / phút là phép tra bảng tất định — model chỉ chọn MÃ hai điểm trong danh sách cố định,
code tra bảng dựng sẵn một lần từ OSRM (`khoang_cach_v1.json`; lúc chạy KHÔNG gọi mạng) rồi viết câu có số.
Code không đọc tên nơi từ chữ người dùng; chữ người dùng chỉ dùng để quyết có đưa công cụ hay không (`co_tu_khoa`).
Công cụ này không đổi lịch (lịch dùng phút theo cụm).
"""
import json
import math
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

KHAC = "khac"  # nơi không có trong danh sách ⇒ câu "chưa có số", không ước
TIEU_DE_NGUON = "Khoảng cách ước tính (bản đồ)"
MUC_NGUON = "Ước theo đường ô tô / xe máy"
NGUON_SOURCE = "osrm-khoang-cach"  # `source` của nguồn — không thuộc tiền tố bài kho
CAU_CHUA_CO = "Mình chưa có số khoảng cách cho nơi này."
# Cờ `khoang_cach_trang_thai`: dòng mở đầu kết quả công cụ khi KHÔNG có số cho cặp nơi (đứng ngoài khối nguồn).
TRANG_THAI_KHONG_CO = (
    "Trạng thái: không có số liệu khoảng cách cho cặp nơi này. "
    "Đừng gọi lại công cụ này cho cùng cặp nơi; vẫn trả lời các ý khác của câu hỏi, "
    "và nói rõ là chưa có số khoảng cách cho ý này."
)
CAU_GHI_CHU = "Số ước theo đường đi trên bản đồ, chưa tính kẹt xe hay dừng nghỉ."
# Phút hiện = 1,25 × phút OSRM + 5 (đối chiếu 6 cặp có nguồn công khai: 6 / 6 cặp khớp khoảng nguồn ghi).
HE_SO_OSRM, PHUT_CONG = 1.25, 5
# Dự phòng Haversine khi cặp điểm chưa có trong bảng OSRM (`khoang_cach_v1.json`):
# đường chim bay × 1,32 (hệ số uốn khúc đường bộ Huế), vận tốc trung bình 28 km/h + 5 phút dừng đèn.
HE_SO_DUONG_HUE = 1.32
VAN_TOC_TB_KMH = 28.0
VI_DO_SONG_HUONG = 16.468  # vĩ độ xấp xỉ trục sông Hương khu trung tâm Huế
PHAT_QUA_SONG_KM = 1.0

# Từ khoá khoảng cách (câu cuối hoặc câu hỏi liền trước).
_TU_KM = re.compile(
    r"\bbao\s+xa\b|\bcó\s+xa\b|\bxa\s+(?:không|ko|k|hông|hok|hem)\b|\bxa\s+lắm\s+không\b"
    r"|\b(?:bao\s+nhiêu|mấy)\s+(?:km|ki\s*lô\s*mét|kilomet|kilômét|cây\s+số|cây)\b"
    r"|\bkhoảng\s+cách\b|\bcách\s+nhau\b|\bgần\s+nhau\b|\bcó\s+gần\b|\bgần\s+(?:không|ko|hông)\b"
    r"|\bcách\b(?!\s+(?:làm|nấu|tính|chế\s+biến|đây|pha|ăn|chọn|dùng|bảo\s+quản|thức|nhận|đặt|mua|gọi))"
    r"[^.?!\n]{0,40}\b(?:bao\s+nhiêu|mấy)\b",
    re.IGNORECASE,
)
# Từ chỉ thời gian chỉ tính khi câu có từ chỉ di chuyển ("luộc mấy tiếng" ⇒ không bật)
_TU_THOI_GIAN = re.compile(r"\b(?:bao\s+nhiêu|mấy)\s+(?:phút|tiếng)\b|\bmất\s+bao\s+lâu\b|\bbao\s+lâu\b", re.IGNORECASE)
_DI_CHUYEN = re.compile(r"\b(?:đi|từ|tới|đến|sang|ra|vào|xe|chạy)\b", re.IGNORECASE)
# Số kèm đơn vị trong chữ model: "12–14 km" ⇒ cả hai số; "15p", "1h" cũng xét. km ↔ thời gian tách riêng.
_SO_DON_VI = re.compile(
    r"(\d+(?:[.,]\d+)?)(?:\s*(?:–|-|đến|tới)\s*(\d+(?:[.,]\d+)?))?\s*"
    r"(km|ki\s*lô\s*mét|kilô?mét|kilomet|cây\s+số|cây|phút|p|tiếng|giờ|h)\b",
    re.IGNORECASE,
)
_MOI_SO = re.compile(r"\d+(?:[.,]\d+)?")


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text or "")


def co_tu_khoa(text: str) -> bool:
    t = _nfc(text)
    return bool(_TU_KM.search(t) or (_TU_THOI_GIAN.search(t) and _DI_CHUYEN.search(t)))


def co_tu_khoa_luot(query: str, history) -> bool:
    """Câu cuối hoặc câu hỏi liền trước có từ khoá ("còn sang lăng X thì sao?")."""
    return co_tu_khoa(query) or bool(history and co_tu_khoa(history[-1][0]))


@dataclass(frozen=True)
class BangKhoangCach:
    ten: dict[str, str]  # id ⇒ tên hiện cho người dùng (theo thứ tự bảng lịch)
    ten_khac: dict[str, tuple[str, ...]]
    cap: dict[str, dict]  # "a|b" ⇒ {"km", "phut"}
    toa_do: dict[str, tuple[float, float]] = field(default_factory=dict)  # id ⇒ (vi_do, kinh_do) dự phòng Haversine

    @property
    def ids(self) -> tuple[str, ...]:
        return tuple(self.ten)


def uoc_tinh_haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> tuple[float, int]:
    """Ước tính `(km, phut)` theo công thức Haversine × hệ số đường bộ Huế (cộng phạt qua sông Hương nếu khác bờ)."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    chim_bay = 2 * r * math.asin(min(1.0, math.sqrt(a)))
    km = chim_bay * HE_SO_DUONG_HUE
    # Cộng 1 km đi vòng cầu nếu hai điểm ở hai bờ sông Hương trong khu nội đô Huế
    if (
        16.40 <= lat1 <= 16.52 and 16.40 <= lat2 <= 16.52
        and (lat1 - VI_DO_SONG_HUONG) * (lat2 - VI_DO_SONG_HUONG) < 0
    ):
        km += PHAT_QUA_SONG_KM
    phut = max(5, int(km / VAN_TOC_TB_KMH * 60 + 0.5) + PHUT_CONG)
    return round(km, 2), phut


def nap_bang(
    path_khoang_cach: str | Path,
    path_diem: str | Path,
    path_toa_do: str | Path | None = None,
) -> BangKhoangCach:
    """Bảng km / phút (dựng sẵn) + tên điểm (+ tọa độ dự phòng Haversine nếu có). Cặp có mã lạ ⇒ lỗi lúc khởi động."""
    # Bảng điểm: `la_quan` / `chi_muc_toi` là mục chỉ dùng cho buổi tối lịch, không phải điểm đo khoảng cách ⇒ bỏ
    raw_diem = json.loads(Path(path_diem).read_text(encoding="utf-8"))["diem"]
    diem = [d for d in raw_diem if not (d.get("la_quan") or d.get("chi_muc_toi"))]
    ten = {d["id"]: d["ten"] for d in diem}
    ten_khac = {d["id"]: tuple(d.get("ten_khac") or ()) for d in diem}
    cap = json.loads(Path(path_khoang_cach).read_text(encoding="utf-8"))["cap"]
    la = {i for k in cap for i in k.split("|")} - set(ten)
    if la:
        raise ValueError(f"distance table has ids not in the itinerary table: {sorted(la)}")
    toa_do: dict[str, tuple[float, float]] = {}
    if path_toa_do is not None and Path(path_toa_do).exists():
        raw_td = json.loads(Path(path_toa_do).read_text(encoding="utf-8"))
        td_rows = raw_td["diem"] if isinstance(raw_td, dict) and "diem" in raw_td else raw_td
        if isinstance(td_rows, list):
            for row in td_rows:
                rid = row.get("id")
                if rid and row.get("vi_do") is not None and row.get("kinh_do") is not None:
                    toa_do[rid] = (float(row["vi_do"]), float(row["kinh_do"]))
    return BangKhoangCach(ten=ten, ten_khac=ten_khac, cap=cap, toa_do=toa_do)


def bang_phut(bang: BangKhoangCach) -> dict[str, int]:
    """Phút đi giữa hai điểm cho bộ sửa lịch: CÙNG công thức với `ket_qua`, làm tròn LÊN bội 5 (gồm Haversine)."""
    ra: dict[str, int] = {}
    for khoa, v in bang.cap.items():
        a, b = khoa.split("|")
        phut = -(-(int(v["phut"] * HE_SO_OSRM + 0.5) + PHUT_CONG) // 5) * 5
        ra[khoa] = phut
        ra.setdefault(f"{b}|{a}", phut)
    if bang.toa_do:
        ids_co_td = [i for i in bang.ids if i in bang.toa_do]
        for idx, a in enumerate(ids_co_td):
            lat1, lon1 = bang.toa_do[a]
            for b in ids_co_td[idx + 1:]:
                if f"{a}|{b}" in ra:
                    continue
                lat2, lon2 = bang.toa_do[b]
                _, phut_raw = uoc_tinh_haversine(lat1, lon1, lat2, lon2)
                phut = -(-phut_raw // 5) * 5
                ra[f"{a}|{b}"] = phut
                ra[f"{b}|{a}"] = phut
    return ra


# ---------- Khoảng cách tính sẵn (plan `2026-11-17-khoang-cach-tinh-san-plan.md`) ----------
TEN_NGAN = {
    "cho_dong_ba": ("Đông Ba",),
    "chua_thien_mu": ("Thiên Mụ",),
    "cau_truong_tien": ("Cầu Tràng Tiền", "Trường Tiền", "Tràng Tiền"),
}
_SO_SANH = re.compile(r"\b(?:gần|xa)\s+(?:hơn|nhất)\b|\bnào\s+(?:gần|xa)\b|\bhơn\b", re.IGNORECASE)
_TRUOC = {"", "từ", "đi từ"}
_GIUA_HUONG = {
    "đến", "tới", "sang", "ra", "về", "đi", "qua", "vào", "lên", "xuống",
    "đi đến", "đi tới", "đi sang", "đi ra", "đi về", "đi qua", "-", "–", "cách",
}
_GIUA_CAP = {"và", "với"}
_GIUA_HOI = {"có gần", "có xa"}
_SAU_HOI = re.compile(r"(?:lắm\s+)?(?:không|ko|k|hông|hok|hem)?\W*")
_SAU_CAP = re.compile(r"(?:thì\s+|là\s+)?(?:cách\s+nhau|có\s+gần\s+nhau|gần\s+nhau|có\s+xa\s+nhau|xa\s+nhau)\b")
_SAU_DEM = re.compile(
    r"(?:thì\s+|là\s+)?(?:đi\s+bộ\s+|đi\s+xe\s+máy\s+|đi\s+xe\s+|đi\s+ô\s+tô\s+|chạy\s+xe\s+)?"
    r"(?:mất\s+|hết\s+|khoảng\s+|tầm\s+)*"
)


def _chuan_ten(text: str) -> str:
    return " ".join(_nfc(text).casefold().split())


def _bo_dau(text: str) -> str:
    s = unicodedata.normalize("NFD", _nfc(text).replace("đ", "d").replace("Đ", "D"))
    return " ".join("".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower().split())


def _khoa_ten(bang: BangKhoangCach) -> list[tuple[str, str]]:
    """(cụm chữ đã chuẩn hoá, mã) của mọi tên đọc được từ chữ người dùng, cụm dài trước."""
    khoa = {}
    for i in bang.ids:
        for ten in (bang.ten[i], *bang.ten_khac[i], *TEN_NGAN.get(i, ())):
            k = _chuan_ten(ten)
            dang = [k] + ([k[: -len(" huế")]] if k.endswith(" huế") and len(k.split()) >= 3 else [])
            for d in dang:
                khoa[d] = None if khoa.get(d, i) != i else i  # một cụm trỏ hai mã ⇒ mập mờ, bỏ cụm đó
    return sorted(((k, i) for k, i in khoa.items() if i is not None), key=lambda x: -len(x[0]))


def chuan_ma(bang: BangKhoangCach, raw: str | None) -> str:
    """Chuẩn hoá mã điểm hoặc tên tiếng Việt (có/không dấu) về mã trong `bang.ids`, không khớp trả `KHAC`."""
    s = _nfc(raw or "").strip()
    if not s or s.casefold() == KHAC:
        return KHAC
    if s in bang.ten:
        return s
    id_norm = _bo_dau(s).replace(" ", "_")
    if id_norm in bang.ten:
        return id_norm
    chuan = _chuan_ten(s)
    khong_dau = _bo_dau(s)
    for khoa, ma in _khoa_ten(bang):
        if chuan == khoa or khong_dau == _bo_dau(khoa):
            return ma
    return KHAC


def _sau_dat(giua: str, sau: str) -> bool:
    if giua in _GIUA_HOI:
        return bool(_SAU_HOI.fullmatch(sau))
    if giua in _GIUA_CAP:
        return bool(_SAU_CAP.match(sau))
    if giua in _GIUA_HUONG:
        # "Từ A đến B bao xa / mất bao lâu…": ngay sau tên thứ hai là từ hỏi khoảng cách
        con = sau[_SAU_DEM.match(sau).end():]
        return not con.startswith("cách") and bool(_TU_KM.match(con) or _TU_THOI_GIAN.match(con))
    return False


def tim_hai_diem(cau: str, bang: BangKhoangCach) -> tuple[str, str] | None:
    """Câu có ĐÚNG HAI tên điểm của bảng và đúng dạng "[từ] A <từ nối> B <hỏi khoảng cách>" ⇒ (mã A, mã B)."""
    chu = _chuan_ten(cau)
    da_dung = [False] * len(chu)
    thay: list[tuple[int, int, str]] = []
    for khoa, ma in _khoa_ten(bang):
        for m in re.finditer(rf"(?<!\w){re.escape(khoa)}(?!\w)", chu):
            if not any(da_dung[m.start():m.end()]):
                da_dung[m.start():m.end()] = [True] * (m.end() - m.start())
                thay.append((m.start(), m.end(), ma))
    thay.sort()
    if len(thay) != 2 or thay[0][2] == thay[1][2]:
        return None
    (dau_a, cuoi_a, a), (dau_b, cuoi_b, b) = thay
    truoc, giua, sau = chu[:dau_a].strip(" ,"), chu[cuoi_a:dau_b].strip(" ,"), chu[cuoi_b:].strip(" ,")
    return (a, b) if truoc in _TRUOC and _sau_dat(giua, sau) else None


def _co_du_lieu_cap(bang: BangKhoangCach, a: str, b: str) -> bool:
    return f"{a}|{b}" in bang.cap or (a in bang.toa_do and b in bang.toa_do)


def cap_tinh_san(cau: str, bang: BangKhoangCach) -> tuple[str, str] | None:
    """Cặp điểm để code tra bảng TRƯỚC lần gọi model đầu; None ⇒ đi đường cũ (model gọi công cụ)."""
    if not co_tu_khoa(cau) or _SO_SANH.search(_nfc(cau)):
        return None
    cap = tim_hai_diem(cau, bang)
    return cap if cap and _co_du_lieu_cap(bang, cap[0], cap[1]) else None


def mo_ta_cong_cu(bang: BangKhoangCach) -> str:
    """Mô tả công cụ: luật ngắn + danh sách `mã: tên (tên khác)` để model ánh xạ tên người dùng gõ ⇒ mã."""
    dong = [
        f"{i}: {bang.ten[i]}" + (f" ({', '.join(bang.ten_khac[i])})" if bang.ten_khac[i] else "")
        for i in bang.ids
    ]
    return (
        "Khoảng cách và thời gian đi xe ước tính giữa HAI điểm ở Huế trong danh sách dưới. "
        "Chỉ gọi khi người dùng hỏi hai nơi cách nhau bao xa / đi mất bao lâu. "
        f"diem_a, diem_b = mã của hai nơi; nơi không có trong danh sách "
        f'(khách sạn, sân bay, "trung tâm", nơi ngoài Huế…) ⇒ "{KHAC}", không chọn điểm gần giống. '
        "Kết quả là một nguồn có mã [n]: chỉ dùng đúng số trong đó, ghi mã [n]; không tự ước số khác.\n"
        "Danh sách:\n" + "\n".join(dong)
    )


def _km(km: float) -> str:
    if km < 0.5:
        return "dưới 0,5 km"
    return f"khoảng {km:.1f} km".replace(".", ",") if km < 10 else f"khoảng {round(km)} km"


def _phut(phut: int) -> str:
    if phut < 60:
        return f"khoảng {phut} phút đi xe"
    gio, du = divmod(phut, 60)
    return f"khoảng {gio} giờ {du} phút đi xe" if du else f"khoảng {gio} giờ đi xe"


def ket_qua(bang: BangKhoangCach, diem_a: str, diem_b: str) -> tuple[str, ...]:
    """Các dòng của nguồn khoảng cách. Mã `khac` / cặp không có số / hai mã trùng ⇒ câu cố định, không số."""
    if KHAC in (diem_a, diem_b) or diem_a == diem_b:
        return (CAU_CHUA_CO,)
    v = bang.cap.get(f"{diem_a}|{diem_b}")
    if v is None:
        if diem_a in bang.toa_do and diem_b in bang.toa_do:
            lat1, lon1 = bang.toa_do[diem_a]
            lat2, lon2 = bang.toa_do[diem_b]
            km, phut = uoc_tinh_haversine(lat1, lon1, lat2, lon2)
            km_txt, phut_txt = _km(km), _phut(phut)
            ten_a = bang.ten.get(diem_a, diem_a)
            ten_b = bang.ten.get(diem_b, diem_b)
            return (
                f"Từ {ten_a} đến {ten_b}: {km_txt}, {phut_txt} (ước tính theo tọa độ).",
                CAU_GHI_CHU,
            )
        return (f"Mình chưa có số khoảng cách từ {bang.ten[diem_a]} đến {bang.ten[diem_b]}.",)
    phut = int(v["phut"] * HE_SO_OSRM + 0.5) + PHUT_CONG
    km_txt, phut_txt = _km(v["km"]), _phut(phut)
    return (
        f"Từ {bang.ten[diem_a]} đến {bang.ten[diem_b]}: {km_txt} đường đi, {phut_txt} (ước theo đường).",
        CAU_GHI_CHU,
    )


def _chuan(s: str) -> str:
    s = s.replace(".", ",")
    nguyen, _, le = s.partition(",")
    return (nguyen.lstrip("0") or "0") + ("," + le if le else "")  # "07" ⇒ "7"


def _loai(don_vi: str) -> str:
    return "km" if don_vi.lower().startswith(("k", "c")) else "tg"


# GIỜ ĐỒNG HỒ ("lúc / từ / vào / trước / sau / đến / tới N h|giờ", N 5..23) không phải thời lượng.
_TRUOC_GIO_DONG_HO = re.compile(r"\b(?:lúc|từ|vào|trước|sau|(?<!mất )(?<!hết )(?:đến|tới))\s+$", re.IGNORECASE)


def _la_gio_dong_ho(t: str, m: re.Match) -> bool:
    return (
        m.group(2) is None
        and m.group(3).lower() in ("h", "giờ")
        and m.group(1).isdigit()
        and 5 <= int(m.group(1)) <= 23
        and bool(_TRUOC_GIO_DONG_HO.search(t[max(0, m.start() - 8):m.start()]))
    )


def vi_tri_so_khoang_cach(text: str, bo_gio_dong_ho: bool = True) -> list[tuple[str, str, int, int]]:
    """(loại, số, đầu, cuối) của mọi số kèm đơn vị `km` / thời gian trên chữ đã chuẩn NFC."""
    t = _nfc(text)
    out = []
    for m in _SO_DON_VI.finditer(t):
        if not (bo_gio_dong_ho and _la_gio_dong_ho(t, m)):
            out += [(_loai(m.group(3)), _chuan(g), m.start(), m.end()) for g in m.groups()[:2] if g]
    return out


def so_khoang_cach(text: str) -> list[tuple[str, str]]:
    """(loại, số) của MỌI số đi kèm đơn vị khoảng cách / thời gian trong `text`, kể cả giờ đồng hồ."""
    return [(loai, s) for loai, s, _, _ in vi_tri_so_khoang_cach(text, bo_gio_dong_ho=False)]


def tap_so(text: str) -> set[str]:
    """Mọi số trong `text` (chuẩn hoá), kèm số làm tròn tới phần nguyên của số thập phân."""
    out = set()
    for s in _MOI_SO.findall(_nfc(text)):
        s = _chuan(s)
        out.add(s)
        if "," in s:
            x = float(s.replace(",", "."))
            out |= {str(int(x)), str(round(x))}
    return out


def tap_so_theo_loai(text: str) -> dict[str, set[str]]:
    """Số của nguồn khoảng cách do code dựng, tách theo loại (km / thời gian) — kèm số làm tròn như `tap_so`."""
    out = {"km": set(), "tg": set()}
    for loai, s in so_khoang_cach(text):
        out[loai] |= tap_so(s)
    return out


def kiem_so(text: str, cho_phep: dict[str, set[str]]) -> list[str]:
    """Số km / thời gian trong chữ model nằm ngoài tập cho phép CÙNG LOẠI (rỗng = đạt)."""
    return [s for loai, s, _, _ in vi_tri_so_khoang_cach(text) if s not in cho_phep[loai]]
