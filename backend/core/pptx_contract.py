"""Pure PPTX v2 catalog and geometric text-overflow checks (no python-pptx or FastAPI)."""
from dataclasses import dataclass

RONG = 13.333  # inch (16:9)
CAO = 7.5      # inch (16:9)
PHONG_TD = "Georgia"
PHONG = "Arial"

# 3 bảng màu chuẩn hoá
THEMES: dict[str, dict[str, str]] = {
    "di_san_tram": {
        "ten": "Di sản trầm",
        "nen": "FAF6EE",
        "chinh": "5B2333",
        "phu": "8C4A32",
        "nhan": "B8860B",
        "nhat": "EFE8D8",
        "hoa_tiet": "D8CEBC",
        "chu": "231F20",
        "chu_phu": "5C5346",
        "sang": "B8860B",
        "chieu": "A75B43",
        "toi": "34495E",
        "trang": "FFFFFF",
    },
    "song_huong_xanh": {
        "ten": "Sông Hương xanh",
        "nen": "F7F9F8",
        "chinh": "1E4D4B",
        "phu": "2B7A78",
        "nhan": "D4A359",
        "nhat": "E4EFEA",
        "hoa_tiet": "CBE0DA",
        "chu": "1D2A29",
        "chu_phu": "4A6360",
        "sang": "C88A2E",
        "chieu": "2B7A78",
        "toi": "243B53",
        "trang": "FFFFFF",
    },
    "co_do_hien_dai": {
        "ten": "Cố đô hiện đại",
        "nen": "FCFBF9",
        "chinh": "2B2D42",
        "phu": "C85A32",
        "nhan": "E09F3E",
        "nhat": "F2ECE4",
        "hoa_tiet": "E2D7CA",
        "chu": "222228",
        "chu_phu": "5E5C64",
        "sang": "C85A32",
        "chieu": "8D5B4C",
        "toi": "3D405B",
        "trang": "FFFFFF",
    },
}

ALLOWED_THEMES = frozenset(THEMES)

ALLOWED_LAYOUTS_BY_KIND: dict[str, tuple[str, ...]] = {
    "cover": ("cover_hero", "cover_split"),
    "overview": ("overview_route",),
    "day": ("day_timeline", "day_cards_2col", "day_photo_feature", "day_compact_grid"),
    "lodging": ("lodging_dining",),
    "notes": ("notes_map",),
}

ALL_LAYOUTS = frozenset(lay for lays in ALLOWED_LAYOUTS_BY_KIND.values() for lay in lays)

# Đặc tả hình học (width_in, height_in, base_pt, min_pt, max_chars_hint) cho từng slot của 9 layout.
LAYOUT_SPECS: dict[str, dict[str, tuple[float, float, float, float, int]]] = {
    "cover_hero": {
        "title": (4.3, 1.9, 36.0, 24.0, 56),
        "subtitle": (4.3, 0.9, 15.0, 11.5, 95),
        "highlights": (4.3, 1.4, 13.0, 10.5, 110),
        "an_toan": (7.3, 0.78, 10.5, 8.5, 220),
    },
    "cover_split": {
        "title": (4.2, 2.0, 38.0, 24.0, 52),
        "subtitle": (4.2, 0.9, 16.0, 11.5, 90),
        "highlights": (4.2, 1.4, 13.5, 10.5, 110),
        "an_toan": (6.85, 0.84, 10.5, 8.5, 220),
    },
    "overview_route": {
        "header": (11.8, 0.7, 26.0, 18.0, 60),
        "day_title": (2.2, 0.48, 14.0, 11.0, 32),
        "day_route": (9.2, 0.52, 13.0, 10.0, 130),
    },
    "day_timeline": {
        "day_header": (2.0, 1.2, 28.0, 20.0, 28),
        "route_summary": (2.0, 2.2, 12.5, 10.0, 90),
        "item_title": (4.7, 0.38, 15.5, 12.0, 52),
        "item_copy": (4.7, 0.75, 11.5, 9.5, 135),
        "dining_note": (7.4, 0.85, 11.5, 9.5, 160),
    },
    "day_cards_2col": {
        "day_header": (12.0, 0.55, 24.0, 18.0, 55),
        "route_summary": (12.0, 0.35, 12.5, 10.0, 95),
        "item_title": (3.7, 0.42, 14.5, 11.5, 48),
        "item_copy": (3.7, 1.15, 11.5, 9.5, 140),
        "dining_note": (11.8, 0.55, 11.5, 9.5, 180),
    },
    "day_photo_feature": {
        "day_header": (6.2, 0.65, 26.0, 19.0, 48),
        "route_summary": (6.2, 0.42, 13.0, 10.5, 80),
        "item_title": (6.0, 0.45, 17.0, 13.0, 52),
        "item_copy": (6.0, 1.35, 13.0, 10.0, 175),
        "dining_note": (6.0, 0.85, 12.0, 9.5, 160),
    },
    "day_compact_grid": {
        "day_header": (12.0, 0.5, 23.0, 17.0, 55),
        "route_summary": (12.0, 0.32, 12.0, 10.0, 95),
        "item_title": (4.1, 0.34, 13.0, 10.5, 46),
        "item_copy": (4.1, 0.72, 10.5, 8.8, 115),
        "dining_note": (11.8, 0.52, 11.0, 9.0, 180),
    },
    "lodging_dining": {
        "header": (12.0, 0.65, 26.0, 18.0, 60),
        "lodging_meta": (3.55, 1.1, 11.5, 9.5, 110),
        "dining_summary": (11.8, 1.25, 11.5, 9.5, 220),
        "disclaimer": (11.8, 0.42, 11.0, 9.0, 140),
    },
    "notes_map": {
        "header": (10.5, 0.7, 26.0, 18.0, 50),
        "an_toan": (11.6, 0.72, 11.5, 9.5, 240),
        "notes_body": (7.2, 3.85, 12.5, 9.5, 520),
    },
}


def chon_theme_mac_dinh(tham_so: dict | None) -> str:
    """Chọn theme mặc định theo sở thích / kiểu đi trong `tham_so`."""
    ts = tham_so or {}
    so_thich = set(ts.get("so_thich") or [])
    kieu = ts.get("kieu_di")
    if so_thich & {"am_thuc", "chup_anh"} or kieu == "kham_pha":
        return "co_do_hien_dai"
    if "thien_nhien" in so_thich or kieu == "nhe_nhang" or ts.get("tre_em") or ts.get("lon_tuoi"):
        return "song_huong_xanh"
    return "di_san_tram"


def chon_layout_ngay(ngay_dict: dict, *, co_anh: bool) -> str:
    """Bộ chọn layout theo đặc trưng ngày (dùng cho chế độ thuần code và fallback)."""
    muc = [m for m in (ngay_dict.get("muc") or []) if m.get("loai") != "nghi"]
    n = len(muc)
    if n <= 2 and co_anh:
        return "day_photo_feature"
    if n in (2, 4) and co_anh:
        return "day_cards_2col"
    if n >= 5:
        return "day_compact_grid"
    return "day_timeline"


MARGIN_H_IN = 0.08
MARGIN_V_IN = 0.08
LINE_SPACING = 1.22
VI_SAFETY = 1.08  # hệ số dự phòng cho chữ hoa + dấu tiếng Việt


@dataclass(frozen=True)
class OverflowErrorItem:
    slide_index: int
    slot_id: str
    excess_chars: int
    max_chars_approx: int
    estimated_lines: int
    max_lines: int

    def to_dict(self) -> dict:
        return {
            "slide_index": self.slide_index,
            "slot_id": self.slot_id,
            "excess_chars": self.excess_chars,
            "max_chars_approx": self.max_chars_approx,
            "estimated_lines": self.estimated_lines,
            "max_lines": self.max_lines,
        }


def chars_per_line(width_in: float, font_pt: float) -> int:
    usable_w = max(0.25, width_in - MARGIN_H_IN)
    avg_char_w_in = (font_pt * 0.54 / 72.0) * VI_SAFETY
    return max(4, int(usable_w // avg_char_w_in))


def max_lines(
    height_in: float,
    font_pt: float,
    line_spacing: float = LINE_SPACING,
    margin_v_in: float = MARGIN_V_IN,
) -> int:
    usable_h = max(0.15, height_in - margin_v_in)
    line_h_in = (font_pt * line_spacing) / 72.0
    return max(1, int(usable_h // line_h_in))


_chars_per_line = chars_per_line
_max_lines = max_lines


def _append_long_word(word: str, cap: int, out_lines: list[str], *, keep_tail: bool) -> str:
    cur = ""
    for i in range(0, len(word), cap):
        part = word[i : i + cap]
        if keep_tail and i + cap >= len(word):
            cur = part
        else:
            out_lines.append(part)
    return cur


def _wrap_paragraph(paragraph: str, cap: int) -> list[str]:
    norm = " ".join(paragraph.split())
    if not norm:
        return [""]
    lines: list[str] = []
    cur = ""
    for word in norm.split(" "):
        if not cur:
            if len(word) <= cap:
                cur = word
            else:
                cur = _append_long_word(word, cap, lines, keep_tail=False)
        elif len(cur) + 1 + len(word) <= cap:
            cur = f"{cur} {word}"
        else:
            lines.append(cur)
            if len(word) <= cap:
                cur = word
            else:
                cur = _append_long_word(word, cap, lines, keep_tail=True)
    if cur:
        lines.append(cur)
    return lines


def wrap_lines(text: str, width_in: float, font_pt: float) -> list[str]:
    """Mô phỏng xuống dòng theo từ trên độ rộng thực của hộp chữ."""
    chu = str(text or "").strip()
    if not chu:
        return []
    cap = chars_per_line(width_in, font_pt)
    dong_ra: list[str] = []
    for doan in chu.splitlines():
        dong_ra.extend(_wrap_paragraph(doan, cap))
    return dong_ra


def tinh_so_dong(text: str, width_in: float, font_pt: float) -> int:
    return len(wrap_lines(text, width_in, font_pt))


def co_chu_vua_khung(
    text: str,
    width_in: float,
    height_in: float,
    base_pt: float,
    min_pt: float,
    *,
    line_spacing: float = LINE_SPACING,
    margin_v_in: float = MARGIN_V_IN,
) -> tuple[float, bool, int, int]:
    """Tầng 1: co cỡ chữ từng bước `0.5pt` từ `base_pt` xuống `min_pt` tới khi vừa hộp."""
    pt = float(base_pt)
    min_p = float(min_pt)
    while pt >= min_p - 1e-6:
        cur_pt = round(max(pt, min_p), 1)
        est = tinh_so_dong(text, width_in, cur_pt)
        cap_lines = max_lines(height_in, cur_pt, line_spacing=line_spacing, margin_v_in=margin_v_in)
        if est <= cap_lines:
            return cur_pt, True, est, cap_lines
        if cur_pt <= min_p:
            return cur_pt, False, est, cap_lines
        pt -= 0.5
    cur_pt = round(min_p, 1)
    est = tinh_so_dong(text, width_in, cur_pt)
    cap_lines = max_lines(height_in, cur_pt, line_spacing=line_spacing, margin_v_in=margin_v_in)
    return cur_pt, est <= cap_lines, est, cap_lines


def cat_sach_ranh_gioi(
    text: str,
    width_in: float,
    height_in: float,
    font_pt: float,
    *,
    line_spacing: float = LINE_SPACING,
    margin_v_in: float = MARGIN_V_IN,
) -> str:
    """Tầng 3: cắt sạch ở ranh giới câu / từ cuối vừa khít hộp và nối `…`."""
    chu = " ".join(str(text or "").split())
    if not chu:
        return ""
    cap_lines = max_lines(height_in, font_pt, line_spacing=line_spacing, margin_v_in=margin_v_in)
    lines = wrap_lines(chu, width_in, font_pt)
    if len(lines) <= cap_lines:
        return chu
    cap_chars = max(12, chars_per_line(width_in, font_pt) * cap_lines - 2)
    cat = chu[:cap_chars].rsplit(" ", 1)[0].rstrip(",;:—- ")
    if not cat:
        cat = chu[:cap_chars].rstrip()
    while cat and tinh_so_dong(cat + "…", width_in, font_pt) > cap_lines:
        if " " not in cat:
            cat = cat[:-1]
        else:
            cat = cat.rsplit(" ", 1)[0].rstrip(",;:—- ")
    return (cat + "…") if cat else chu[: max(4, cap_chars - 1)] + "…"


def kiem_tra_slot(
    slide_index: int,
    layout_id: str,
    slot_id: str,
    text: str | None,
    *,
    width_in: float | None = None,
    height_in: float | None = None,
    base_pt: float | None = None,
    min_pt: float | None = None,
    margin_v_in: float = MARGIN_V_IN,
) -> tuple[float, OverflowErrorItem | None]:
    """Kiểm tra một slot theo `LAYOUT_SPECS` (hoặc kích thước truyền trực tiếp). Trả `(font_pt, error_or_None)`."""
    spec = LAYOUT_SPECS.get(layout_id, {}).get(slot_id)
    if spec is None and (width_in is None or height_in is None or base_pt is None or min_pt is None):
        return 11.0, None
    w = width_in if width_in is not None else spec[0]
    h = height_in if height_in is not None else spec[1]
    b_pt = base_pt if base_pt is not None else spec[2]
    m_pt = min_pt if min_pt is not None else spec[3]
    chu = str(text or "").strip()
    if not chu:
        return b_pt, None
    pt, fits, est, cap = co_chu_vua_khung(chu, w, h, b_pt, m_pt, margin_v_in=margin_v_in)
    if fits:
        return pt, None
    approx = max(10, chars_per_line(w, m_pt) * cap)
    excess = max(1, len(chu) - approx)
    return pt, OverflowErrorItem(
        slide_index=slide_index,
        slot_id=slot_id,
        excess_chars=excess,
        max_chars_approx=approx,
        estimated_lines=est,
        max_lines=cap,
    )


def _check_bia_slide(idx: int, lay: str, sl: dict, errors: list[dict]) -> None:
    for slot, val in (
        ("title", sl.get("tieu_de")),
        ("subtitle", sl.get("tom_tat")),
        ("highlights", "\n".join(sl.get("diem_chinh") or [])),
        ("an_toan", sl.get("an_toan")),
    ):
        _, err = kiem_tra_slot(idx, lay, slot, val)
        if err:
            errors.append(err.to_dict())


def _check_ngay_slide(idx: int, lay: str, sl: dict, errors: list[dict]) -> None:
    for slot, val in (("day_header", sl.get("ngay_tieu_de")), ("route_summary", sl.get("chang"))):
        _, err = kiem_tra_slot(idx, lay, slot, val)
        if err:
            errors.append(err.to_dict())
    for m in sl.get("muc") or []:
        _, err_t = kiem_tra_slot(idx, lay, "item_title", m.get("ten"))
        if err_t:
            errors.append({**err_t.to_dict(), "id_muc": m.get("id_muc")})
        copy_text = "\n".join(x for x in (m.get("cau"), m.get("ghi_chu")) if x)
        _, err_c = kiem_tra_slot(idx, lay, "item_copy", copy_text)
        if err_c:
            errors.append({**err_c.to_dict(), "id_muc": m.get("id_muc")})


def _check_luu_y_slide(idx: int, lay: str, sl: dict, errors: list[dict]) -> None:
    _, err_at = kiem_tra_slot(idx, lay, "an_toan", sl.get("an_toan_cau"))
    if err_at:
        errors.append(err_at.to_dict())
    ban_do = sl.get("ban_do") or []
    body_w = 7.05 if len(ban_do) > 8 else (7.5 if ban_do else 11.9)
    body = "\n".join("•  " + d for d in (sl.get("dong") or []) if d != sl.get("an_toan_cau"))
    _, err_b = kiem_tra_slot(idx, lay, "notes_body", body, width_in=body_w)
    if err_b:
        errors.append(err_b.to_dict())
    if not ban_do:
        return
    y_top = 2.22 if (sl.get("an_toan") and sl.get("an_toan_cau")) else 1.35
    avail = max(1.6, 5.90 - (y_top + 0.56))
    if len(ban_do) > 8:
        rows = (len(ban_do) + 1) // 2
        row_h = min(0.36, avail / rows)
        col_w, base_m, min_m = 2.16, 10.5, 7.5
    else:
        row_h = min(0.4, avail / len(ban_do))
        col_w, base_m, min_m = 3.8, (12.0 if row_h >= 0.34 else 10.0), 8.0
    for d in ban_do:
        _, err_m = kiem_tra_slot(
            idx,
            lay,
            "map_link",
            d.get("ten"),
            width_in=col_w,
            height_in=row_h,
            base_pt=base_m,
            min_pt=min_m,
            margin_v_in=0.02,
        )
        if err_m:
            errors.append(err_m.to_dict())


def kiem_tra_tran_chu(slides: list[dict]) -> list[dict]:
    """Tầng 2: quét toàn bộ chuỗi trang (dạng đã chuẩn hoá hoặc bán chuẩn hoá), trả danh sách `overflow_errors`."""
    errors: list[dict] = []
    for idx, sl in enumerate(slides, start=1):
        lay = sl.get("layout_id") or ""
        kieu = sl.get("kieu")
        if kieu == "bia":
            _check_bia_slide(idx, lay, sl, errors)
        elif kieu == "ngay":
            _check_ngay_slide(idx, lay, sl, errors)
        elif kieu == "luu_y":
            _check_luu_y_slide(idx, lay, sl, errors)
    return errors
