"""PowerPoint (.pptx) v1 & v2 export facade and v1 renderer (no LLM calls)."""
from pathlib import Path

from core.constants import MAP_PREFIX as MAP_PREFIX
from core.pptx_deck import (
    DIEM_CHINH_TREN_BIA,
    DONG_DU_BAO,
    DONG_LUU_Y_MOI_TRANG,
    DONG_NGUON,
    DONG_THAY_DOI,
    TEN_BUOI,
    TIEU_DE,
)
from core.pptx_deck import (
    MA_NGUON_PATTERN as _CITATION_RE,
)
from core.pptx_deck import (
    format_date_vn as _format_date_vn,
)
from core.pptx_deck import (
    plan_sang_cac_trang as plan_to_slides,
)
from core.pptx_deck import (
    trang_lich_v2 as build_v2_fallback_deck,
)
from core.pptx_deck import (
    valid_itinerary_image as _valid_v1_image,
)

from api.pptx_canvas import (
    EDITABLE_FOOTER_LINE,
    FONT_BODY,
    FONT_TITLE,
    ITEMS_PER_PAGE,
    MAP_FOOTER_LINE,
    MAX_ITEM_DESC_CHARS,
    SLIDE_HEIGHT_IN,
    SLIDE_WIDTH_IN,
    V1_COLORS,
    SlideCanvas,
)
from api.pptx_v2 import build_pptx_v2

__all__ = [
    "DONG_DU_BAO",
    "DONG_NGUON",
    "DONG_THAY_DOI",
    "EDITABLE_FOOTER_LINE",
    "FONT_BODY",
    "FONT_TITLE",
    "ITEMS_PER_PAGE",
    "MAP_FOOTER_LINE",
    "MAP_PREFIX",
    "MAX_ITEM_DESC_CHARS",
    "SLIDE_HEIGHT_IN",
    "SLIDE_WIDTH_IN",
    "V1_COLORS",
    "build_pptx",
    "build_pptx_v2",
    "build_v1_slides",
    "build_v2_fallback_deck",
    "plan_to_slides",
]


def _truncate_description(text: str | None) -> str | None:
    cleaned = _CITATION_RE.sub("", text or "").strip()
    if len(cleaned) <= MAX_ITEM_DESC_CHARS:
        return cleaned or None
    return cleaned[:MAX_ITEM_DESC_CHARS].rsplit(" ", 1)[0].rstrip(",;:—-") + "…"


def build_v1_slides(
    itinerary: dict,
    descriptions: dict[str, str],
    items_per_page: int = ITEMS_PER_PAGE,
    created_date: str | None = None,
    safety_notice: str | None = None,
) -> list[dict]:
    """Convert raw v2 itinerary dict into v1 slide dictionaries (pure function)."""
    params = itinerary["tham_so"]
    summary = itinerary["minh_hieu"].removeprefix("Mình hiểu: ").split(" — sai thì bấm")[0]
    all_items = [item for day in itinerary["ngay"] for item in day["muc"]]
    places = [item for item in all_items if item["loai"] != "nghi"]
    images = list({img["src"]: img for img in (_valid_v1_image(m.get("anh")) for m in all_items) if img}.values())
    slides = [{
        "kieu": "bia",
        "tieu_de": TIEU_DE.format(n=len(itinerary["ngay"])),
        "tom_tat": summary,
        "anh": images[:3],
        "so_diem": len(places),
        "diem_chinh": [item["ten"] for item in places if item["buoi"] != "toi"][:DIEM_CHINH_TREN_BIA],
        "ngay_tao": created_date,
        "ngay_di": params.get("ngay_di"),
        "an_toan": safety_notice,
    }]
    for day in itinerary["ngay"]:
        dining = [
            {"bua": "Trưa" if a["bua"] == "trua" else "Tối", "gan": a["gan"], "quan": [q["ten"] for q in a["quan"]]}
            for a in (itinerary.get("an") or [])
            if a["ngay"] == day["ngay"] and a.get("quan")
        ]
        day_items = [
            {
                "buoi": TEN_BUOI[item["buoi"]],
                "ma_buoi": item["buoi"],
                "gio": item.get("gio"),
                "ten": item["ten"],
                "nghi": item["loai"] == "nghi",
                "cau": _truncate_description(descriptions.get(item["id_muc"])),
                "ghi_chu": item.get("ghi_chu"),
                "anh": _valid_v1_image(item.get("anh")),
            }
            for item in day["muc"]
        ]
        page_count = max(1, -(-len(day_items) // items_per_page))
        per_page = -(-len(day_items) // page_count) if day_items else 1
        chunks = [day_items[i:i + per_page] for i in range(0, len(day_items), per_page)] or [[]]
        for idx, chunk in enumerate(chunks):
            slides.append({
                "kieu": "ngay",
                "so": day["ngay"],
                "tiep": idx > 0,
                "ngay_chu": _format_date_vn(day),
                "chang": " · ".join(day.get("chang") or []),
                "muc": chunk,
                "an": dining if idx == len(chunks) - 1 else [],
            })
    notes = (
        ([safety_notice] if safety_notice else [])
        + [g["cau"] for g in itinerary.get("ghi_chu") or [] if g.get("ma") != "du_bao"]
        + [DONG_DU_BAO, DONG_THAY_DOI, DONG_NGUON]
    )
    map_links = [
        {"ten": item["ten"], "url": item["map_url"]}
        for item in places
        if str(item.get("map_url") or "").startswith(MAP_PREFIX)
    ]
    for i in range(0, len(notes), DONG_LUU_Y_MOI_TRANG):
        is_last = i + DONG_LUU_Y_MOI_TRANG >= len(notes)
        slides.append({
            "kieu": "luu_y",
            "tiep": i > 0,
            "dong": notes[i:i + DONG_LUU_Y_MOI_TRANG],
            "ban_do": map_links if is_last else [],
            "an_toan": bool(safety_notice) and i == 0,
        })
    return slides


def _render_v1_cover(c: SlideCanvas, slide, item: dict) -> None:
    c.box(slide, 0, 0, 5.2, SLIDE_HEIGHT_IN, "chinh")
    c.box(slide, 0.6, 1.0, 0.9, 0.07, "nhan")
    c.text(slide, 0.6, 1.2, 4.2, 2.2, item["tieu_de"], size=42, color_key="nen", bold=True, font=FONT_TITLE)
    c.text(slide, 0.6, 3.45, 4.2, 0.9, item["tom_tat"], size=17, color_key="nhat")
    if item["diem_chinh"]:
        c.text(slide, 0.6, 4.4, 4.2, 1.5, [(name, 14, "nen", False) for name in item["diem_chinh"]], space_after=3)
    meta = [(f"{item['so_diem']} điểm tham quan", 15, "nhan", True)]
    if item["ngay_tao"]:
        meta.append((f"Tạo ngày {item['ngay_tao']}", 11, "nhat", False))
    c.text(slide, 0.6, 6.2, 4.2, 0.8, meta)
    imgs = item["anh"] + [None] * (3 - len(item["anh"]))
    shrink = 0.95 if item["an_toan"] else 0
    c.image_v1(slide, imgs[0], 5.6, 0.6, 7.15, 4.05 - shrink * 0.5)
    c.image_v1(slide, imgs[1], 5.6, 4.8 - shrink * 0.5, 3.5, 2.1 - shrink * 0.5)
    c.image_v1(slide, imgs[2], 9.25, 4.8 - shrink * 0.5, 3.5, 2.1 - shrink * 0.5)
    if item["an_toan"]:
        c.box(slide, 5.6, 6.02, 7.15, 0.9, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.1)
        c.box(slide, 5.6, 6.02, 0.1, 0.9, "phu")
        c.text(slide, 5.8, 6.04, 6.85, 0.86, item["an_toan"], size=10.5, color_key="chu", bold=True, middle=True)


def _render_v1_day(c: SlideCanvas, slide, item: dict) -> None:
    c.box(slide, 0, 0, 2.5, SLIDE_HEIGHT_IN, "chinh")
    c.box(slide, 0.3, 0.55, 0.7, 0.06, "nhan")
    day_title = f"Ngày {item['so']}" + (" (tiếp)" if item["tiep"] else "")
    c.text(slide, 0.3, 0.7, 1.9, 1.3, day_title, size=32, color_key="nen", bold=True, font=FONT_TITLE)
    sub = " — ".join(x for x in (item["ngay_chu"], item["chang"]) if x)
    c.text(slide, 0.3, 2.1, 1.9, 2.4, sub, size=13, color_key="nhat")
    count = max(len(item["muc"]), 1)
    avail_h = 5.15 if item["an"] else 6.15
    row_h = min(1.95, avail_h / count)
    large = row_h >= 1.5
    img_w = 2.6 if large else 1.85
    c.box(slide, 3.27, 0.75, 0.04, row_h * (count - 1) + 0.2, "nhat")
    for idx, entry in enumerate(item["muc"]):
        y = 0.55 + idx * row_h
        c.box(slide, 3.12, y + 0.1, 0.34, 0.34, entry["ma_buoi"], c.MSO_SHAPE.OVAL)
        c.box(slide, 3.7, y + 0.06, 0.95, 0.34, entry["ma_buoi"], c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.5)
        c.text(
            slide, 3.7, y + 0.06, 0.95, 0.34, entry["buoi"],
            size=12, color_key="trang", bold=True, align=c.PP_ALIGN.CENTER, middle=True,
        )
        c.text(slide, 3.66, y + 0.45, 1.75, 0.5, entry["gio"] or "", size=14 if large else 13, bold=True)
        if entry["nghi"]:
            c.text(slide, 5.5, y + 0.02, SLIDE_WIDTH_IN - 6.0, row_h - 0.1, entry["ten"], size=14 if large else 13)
            continue
        c.image_v1(slide, entry["anh"], 5.5, y, img_w, row_h - 0.2, entry["ten"])
        lines = [(entry["ten"], 21 if large else 17, "chinh", True)]
        if entry["cau"]:
            lines.append((entry["cau"], 14 if large else 12, "chu", False))
        if entry["ghi_chu"]:
            lines.append((entry["ghi_chu"], 12 if large else 11, "phu", False))
        c.text(slide, 5.7 + img_w, y - 0.04, SLIDE_WIDTH_IN - 6.2 - img_w, row_h - 0.1, lines, space_after=2)
    if item["an"]:
        c.box(slide, 3.1, 5.85, SLIDE_WIDTH_IN - 3.6, 1.05, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.12)
        c.box(slide, 3.1, 5.85, 0.1, 1.05, "phu")
        c.text(
            slide, 3.35, 5.9, 1.6, 0.95, "Ăn gần đó",
            size=14, color_key="phu", bold=True, font=FONT_TITLE, middle=True,
        )
        dining_runs = [(f"{a['bua']} gần {a['gan']}: " + ", ".join(a["quan"]), 12, "chu", False) for a in item["an"]]
        c.text(slide, 4.95, 5.9, SLIDE_WIDTH_IN - 5.6, 0.95, dining_runs, middle=True, space_after=2)


def _render_v1_notes(c: SlideCanvas, slide, item: dict) -> None:
    c.box(slide, 0, 0, SLIDE_WIDTH_IN, 1.15, "chinh")
    c.box(slide, 0.6, 1.15, 1.2, 0.07, "nhan")
    header = "Lưu ý trước khi đi" + (" (tiếp)" if item.get("tiep") else "")
    c.text(slide, 0.6, 0.18, 10, 0.8, header, size=30, color_key="nen", bold=True, font=FONT_TITLE, middle=True)
    map_links = item.get("ban_do") or []
    left_w = 7.4 if map_links else SLIDE_WIDTH_IN - 1.6
    font_size = 15 if len(item["dong"]) <= 6 else 13
    note_runs = [
        (
            "•  " + line,
            font_size,
            "phu" if item.get("an_toan") and idx == 0 else "chu",
            bool(item.get("an_toan")) and idx == 0,
        )
        for idx, line in enumerate(item["dong"])
    ]
    c.text(slide, 0.8, 1.55, left_w, 5.2, note_runs, space_after=9 if len(item["dong"]) <= 6 else 6)
    if map_links:
        c.box(slide, 8.6, 1.55, 4.15, 5.2, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.05)
        c.text(slide, 8.8, 1.65, 3.8, 0.5, "Mở bản đồ từng điểm", size=16, color_key="phu", bold=True, font=FONT_TITLE)
        line_h = min(0.42, 3.55 / len(map_links))
        for idx, entry in enumerate(map_links):
            box = c.text(
                slide, 8.8, 2.2 + idx * line_h, 3.8, line_h, entry["ten"],
                size=14 if line_h >= 0.36 else 11, color_key="phu", middle=True,
            )
            box.text_frame.paragraphs[0].runs[0].font.underline = True
            box.click_action.hyperlink.address = entry["url"]
        c.text(
            slide, 8.8, 5.85, 3.8, 0.85,
            [(MAP_FOOTER_LINE, 11, "chu", False), (EDITABLE_FOOTER_LINE, 11, "chu", False)],
            space_after=2,
        )


def build_pptx(slides: list[dict], assets_dir: Path) -> bytes:
    """Render v1 slide list into `.pptx` bytes."""
    canvas = SlideCanvas(V1_COLORS, assets_dir, FONT_TITLE, FONT_BODY, auto_fit=False)
    for page_num, item in enumerate(slides, start=1):
        slide = canvas.prs.slides.add_slide(canvas.prs.slide_layouts[6])
        canvas.box(slide, 0, 0, SLIDE_WIDTH_IN, SLIDE_HEIGHT_IN, "nen")
        if item["kieu"] == "bia":
            _render_v1_cover(canvas, slide, item)
        elif item["kieu"] == "ngay":
            _render_v1_day(canvas, slide, item)
        else:
            _render_v1_notes(canvas, slide, item)
        canvas.text(
            slide, 0.6, SLIDE_HEIGHT_IN - 0.42, SLIDE_WIDTH_IN - 1.2, 0.3,
            f"Lịch trình Huế · trang {page_num}", size=10, color_key="phu", align=canvas.PP_ALIGN.RIGHT,
        )
    return canvas.to_bytes()
