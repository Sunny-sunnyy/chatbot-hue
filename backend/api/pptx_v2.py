"""PowerPoint (.pptx) v2 slide layout renderers (3 themes, 9 layouts)."""
from pathlib import Path

from pptx.util import Inches

from api.pptx_canvas import EDITABLE_FOOTER_LINE, MAP_FOOTER_LINE, SLIDE_HEIGHT_IN, SLIDE_WIDTH_IN, SlideCanvas
from api.share_link import make_qr_png


def _render_v2_cover(c: SlideCanvas, slide, item: dict) -> None:
    layout = item.get("layout_id") or "cover_hero"
    c.box(slide, 0, 0, 5.2, SLIDE_HEIGHT_IN, "chinh")
    c.box(slide, 0.6, 0.85, 0.9, 0.07, "nhan")
    c.text(
        slide, 0.6, 1.05, 4.2, 2.0, item["tieu_de"],
        size=36.0, min_size=22.0, color_key="nen", bold=True, font=c.font_title,
    )
    c.text(slide, 0.6, 3.15, 4.2, 0.95, item["tom_tat"], size=15.5, min_size=11.0, color_key="nhat")
    if item.get("diem_chinh"):
        highlights = [(name, 13.0, "nen", False) for name in item["diem_chinh"][:4]]
        c.text(slide, 0.6, 4.25, 4.2, 1.6, highlights, space_after=3, auto_fit=False)
    has_qr = bool(item.get("qr_url"))
    footer = [(f"{item['so_diem']} điểm tham quan", 14.5, "nhan", True)]
    if item.get("ngay_tao"):
        footer.append((f"Tạo ngày {item['ngay_tao']}", 10.5, "nhat", False))
    c.text(slide, 0.6, 6.15, 3.05 if has_qr else 4.2, 0.85, footer, auto_fit=False)
    if has_qr:
        qr_buf = make_qr_png(item["qr_url"], scale=4, border=2)
        slide.shapes.add_picture(qr_buf, Inches(3.85), Inches(5.78), width=Inches(1.05), height=Inches(1.05))
        c.text(slide, 3.72, 6.86, 1.3, 0.3, "Quét xem lịch", size=8.5, min_size=7.5, color_key="nhat", auto_fit=False)
    imgs = list(item.get("anh_srcs") or []) + [None] * 3
    shrink = 0.95 if item.get("an_toan") else 0.0
    if layout == "cover_hero":
        c.image_v2(slide, imgs[0], 5.55, 0.55, 7.2, 4.35 - shrink * 0.55)
        c.image_v2(slide, imgs[1], 5.55, 5.05 - shrink * 0.55, 3.5, 1.9 - shrink * 0.45)
        c.image_v2(slide, imgs[2], 9.25, 5.05 - shrink * 0.55, 3.5, 1.9 - shrink * 0.45)
    else:
        c.image_v2(slide, imgs[0], 5.6, 0.6, 7.15, 4.05 - shrink * 0.5)
        c.image_v2(slide, imgs[1], 5.6, 4.8 - shrink * 0.5, 3.5, 2.1 - shrink * 0.5)
        c.image_v2(slide, imgs[2], 9.25, 4.8 - shrink * 0.5, 3.5, 2.1 - shrink * 0.5)
    if item.get("an_toan"):
        c.box(slide, 5.55, 6.02, 7.2, 0.9, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.1)
        c.box(slide, 5.55, 6.02, 0.1, 0.9, "phu")
        c.text(slide, 5.75, 6.04, 6.9, 0.86, item["an_toan"], size=10.5, min_size=8.0, bold=True, middle=True)


def _render_v2_overview(c: SlideCanvas, slide, item: dict) -> None:
    c.box(slide, 0, 0, SLIDE_WIDTH_IN, 1.05, "chinh")
    c.box(slide, 0.6, 1.05, 1.2, 0.06, "nhan")
    c.text(
        slide, 0.6, 0.16, 11.8, 0.72, item["header"],
        size=26.0, min_size=18.0, color_key="nen", bold=True, font=c.font_title, middle=True,
    )
    days = item.get("ngay_tom_tat") or []
    row_h = min(1.06, 5.5 / max(1, len(days)))
    for idx, day in enumerate(days):
        y = 1.32 + idx * (row_h + 0.08)
        c.box(slide, 0.6, y, 12.1, row_h, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.08)
        c.box(slide, 0.6, y, 2.55, row_h, "chinh")
        c.text(
            slide, 0.75, y + 0.06, 2.25, row_h - 0.12, day["ngay_tieu_de"],
            size=13.5, min_size=10.0, color_key="nen", bold=True, font=c.font_title, middle=True,
        )
        route_txt = f"{day['chang']} · " + " → ".join(day["diem"])
        c.text(slide, 3.3, y + 0.06, 9.25, row_h - 0.12, route_txt, size=12.5, min_size=9.5, middle=True)


def _render_v2_day_timeline(c: SlideCanvas, slide, item: dict) -> None:
    c.box(slide, 0, 0, 2.5, SLIDE_HEIGHT_IN, "chinh")
    c.box(slide, 0.3, 0.55, 0.7, 0.06, "nhan")
    day_title = f"Ngày {item['so']}" + (" (tiếp)" if item.get("tiep") else "")
    c.text(
        slide, 0.3, 0.7, 1.9, 0.95, day_title,
        size=28.0, min_size=20.0, color_key="nen", bold=True, font=c.font_title,
    )
    c.text(
        slide, 0.3, 1.72, 1.9, 0.7, item.get("ngay_chu") or "",
        size=13.0, min_size=10.0, color_key="nhat", bold=True,
    )
    c.text(slide, 0.3, 2.48, 1.9, 2.1, item["chang"], size=12.5, min_size=9.5, color_key="nhat")
    entries = item.get("muc") or []
    count = max(len(entries), 1)
    row_h = min(1.85, (5.15 if item.get("dining_note") else 6.15) / count)
    large = row_h >= 1.45
    img_w = 2.45 if large else 1.75
    if count > 1:
        c.box(slide, 3.27, 0.75, 0.04, row_h * (count - 1) + 0.2, "nhat")
    for idx, entry in enumerate(entries):
        y = 0.55 + idx * row_h
        slot_color = entry["ma_buoi"] if entry["ma_buoi"] in c.pal else "sang"
        c.box(slide, 3.12, y + 0.1, 0.34, 0.34, slot_color, c.MSO_SHAPE.OVAL)
        c.box(slide, 3.7, y + 0.06, 0.95, 0.34, slot_color, c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.5)
        c.text(
            slide, 3.7, y + 0.06, 0.95, 0.34, entry["buoi"],
            size=11.5, min_size=9.5, color_key="trang", bold=True, align=c.PP_ALIGN.CENTER, middle=True,
        )
        c.text(
            slide, 3.66, y + 0.44, 1.75, 0.46, entry["gio"] or "Trong ngày",
            size=12.5 if large else 11.5, min_size=9.5, bold=True,
        )
        c.image_v2(slide, entry.get("anh_src"), 5.5, y, img_w, row_h - 0.18, entry["ten"])
        tx = 5.68 + img_w
        tw = SLIDE_WIDTH_IN - tx - 0.5
        c.text(
            slide, tx, y, tw, 0.4, entry["ten"],
            size=16.5 if large else 14.5, min_size=11.5, color_key="chinh", bold=True, font=c.font_title,
        )
        body = " · ".join(x for x in (entry.get("cau"), entry.get("ghi_chu")) if x)
        if body:
            c.text(slide, tx, y + 0.4, tw, max(0.45, row_h - 0.5), body, size=12.0 if large else 10.5, min_size=8.8)
    if item.get("dining_note"):
        c.box(slide, 3.1, 5.85, SLIDE_WIDTH_IN - 3.6, 1.0, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.12)
        c.box(slide, 3.1, 5.85, 0.1, 1.0, "phu")
        c.text(
            slide, 3.35, 5.9, 1.55, 0.9, "Ăn gần đó",
            size=13.5, min_size=10.5, color_key="phu", bold=True, font=c.font_title, middle=True,
        )
        c.text(slide, 4.95, 5.9, SLIDE_WIDTH_IN - 5.6, 0.9, item["dining_note"], size=11.5, min_size=9.0, middle=True)


def _render_v2_day_cards_2col(c: SlideCanvas, slide, item: dict) -> None:
    c.box(slide, 0, 0, SLIDE_WIDTH_IN, 1.02, "chinh")
    c.box(slide, 0.6, 1.02, 1.1, 0.06, "nhan")
    c.text(
        slide, 0.6, 0.12, 12.1, 0.52, item["ngay_tieu_de"],
        size=24.0, min_size=17.0, color_key="nen", bold=True, font=c.font_title,
    )
    c.text(slide, 0.6, 0.64, 12.1, 0.34, item["chang"], size=12.0, min_size=9.5, color_key="nhat")
    entries = (item.get("muc") or [])[:4]
    has_dining = bool(item.get("dining_note"))
    rows = 2 if len(entries) > 2 else 1
    card_h = ((5.0 if has_dining else 5.85) - 0.2 * (rows - 1)) / rows
    card_w, img_w = 5.9, 2.05
    for idx, entry in enumerate(entries):
        col, row = idx % 2, idx // 2
        x, y = 0.6 + col * (card_w + 0.33), 1.22 + row * (card_h + 0.2)
        c.box(slide, x, y, card_w, card_h, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.06)
        c.image_v2(slide, entry.get("anh_src"), x + 0.12, y + 0.12, img_w, card_h - 0.24, entry["ten"])
        slot_color = entry["ma_buoi"] if entry["ma_buoi"] in c.pal else "sang"
        c.box(slide, x + img_w + 0.26, y + 0.14, 0.85, 0.28, slot_color, c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.45)
        c.text(
            slide, x + img_w + 0.26, y + 0.14, 0.85, 0.28, entry["buoi"],
            size=10.5, min_size=8.5, color_key="trang", bold=True, align=c.PP_ALIGN.CENTER, middle=True,
        )
        c.text(
            slide, x + img_w + 1.2, y + 0.14, card_w - img_w - 1.34, 0.28, entry["gio"] or "Trong ngày",
            size=10.5, min_size=8.5, color_key="chu_phu", bold=True, middle=True,
        )
        c.text(
            slide, x + img_w + 0.26, y + 0.46, card_w - img_w - 0.4, 0.42, entry["ten"],
            size=14.5, min_size=11.0, color_key="chinh", bold=True, font=c.font_title,
        )
        body = " · ".join(x for x in (entry.get("cau"), entry.get("ghi_chu")) if x)
        if body:
            c.text(
                slide, x + img_w + 0.26, y + 0.9, card_w - img_w - 0.4, max(0.45, card_h - 1.02),
                body, size=11.5, min_size=8.8,
            )
    if has_dining:
        c.box(slide, 0.6, 6.32, 12.13, 0.65, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.1)
        c.box(slide, 0.6, 6.32, 0.1, 0.65, "phu")
        c.text(
            slide, 0.82, 6.35, 11.75, 0.58, f"Ăn gần đó: {item['dining_note']}",
            size=11.5, min_size=9.0, middle=True,
        )


def _render_v2_day_photo_feature(c: SlideCanvas, slide, item: dict) -> None:
    entries = item.get("muc") or []
    feature = entries[0] if entries else None
    c.image_v2(
        slide, feature.get("anh_src") if feature else None, 0.55, 0.55, 5.75, 6.4,
        feature["ten"] if feature else item["ngay_tieu_de"],
    )
    c.box(slide, 6.6, 0.55, 6.18, 1.15, "chinh", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.05)
    c.text(
        slide, 6.8, 0.65, 5.8, 0.55, item["ngay_tieu_de"],
        size=24.0, min_size=17.0, color_key="nen", bold=True, font=c.font_title,
    )
    c.text(slide, 6.8, 1.22, 5.8, 0.38, item["chang"], size=12.0, min_size=9.5, color_key="nhat")
    cur_y = 1.88
    has_dining = bool(item.get("dining_note"))
    n_items = max(1, len(entries))
    box_h = (((5.95 if has_dining else 6.95) - cur_y) - 0.14 * (n_items - 1)) / n_items
    for entry in entries:
        c.box(slide, 6.6, cur_y, 6.18, box_h, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.06)
        c.text(
            slide, 6.78, cur_y + 0.1, 5.8, 0.32, f"{entry['buoi']} · {entry['gio'] or 'Trong ngày'}",
            size=11.0, min_size=8.8, color_key="phu", bold=True,
        )
        c.text(
            slide, 6.78, cur_y + 0.4, 5.8, 0.42, entry["ten"],
            size=16.0, min_size=12.0, color_key="chinh", bold=True, font=c.font_title,
        )
        body = " · ".join(x for x in (entry.get("cau"), entry.get("ghi_chu")) if x)
        if body:
            c.text(slide, 6.78, cur_y + 0.84, 5.8, max(0.42, box_h - 0.94), body, size=12.5, min_size=9.2)
        cur_y += box_h + 0.14
    if has_dining:
        c.box(slide, 6.6, 6.1, 6.18, 0.85, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.1)
        c.box(slide, 6.6, 6.1, 0.1, 0.85, "phu")
        c.text(slide, 6.82, 6.14, 5.85, 0.77, f"Ăn gần đó: {item['dining_note']}", size=11.5, min_size=9.0, middle=True)


def _render_v2_day_compact_grid(c: SlideCanvas, slide, item: dict) -> None:
    c.box(slide, 0, 0, SLIDE_WIDTH_IN, 0.95, "chinh")
    c.text(
        slide, 0.6, 0.1, 12.1, 0.48, item["ngay_tieu_de"],
        size=22.5, min_size=16.5, color_key="nen", bold=True, font=c.font_title,
    )
    c.text(slide, 0.6, 0.56, 12.1, 0.32, item["chang"], size=11.5, min_size=9.0, color_key="nhat")
    entries = (item.get("muc") or [])[:6]
    has_dining = bool(item.get("dining_note"))
    rows = max(1, -(-len(entries) // 2))
    cell_h = ((5.15 if has_dining else 5.95) - 0.15 * (rows - 1)) / rows
    cell_w, img_w = 5.95, 1.35
    for idx, entry in enumerate(entries):
        col, row = idx % 2, idx // 2
        x, y = 0.6 + col * (cell_w + 0.23), 1.12 + row * (cell_h + 0.15)
        c.box(slide, x, y, cell_w, cell_h, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.06)
        c.image_v2(slide, entry.get("anh_src"), x + 0.1, y + 0.1, img_w, cell_h - 0.2, entry["ten"])
        c.text(
            slide, x + img_w + 0.22, y + 0.08, cell_w - img_w - 0.32, 0.26,
            f"{entry['buoi']} · {entry['gio'] or 'Trong ngày'}", size=10.0, min_size=8.2, color_key="phu", bold=True,
        )
        c.text(
            slide, x + img_w + 0.22, y + 0.34, cell_w - img_w - 0.32, 0.34, entry["ten"],
            size=13.0, min_size=10.0, color_key="chinh", bold=True, font=c.font_title,
        )
        body = " · ".join(x for x in (entry.get("cau"), entry.get("ghi_chu")) if x)
        if body:
            c.text(
                slide, x + img_w + 0.22, y + 0.68, cell_w - img_w - 0.32, max(0.35, cell_h - 0.76),
                body, size=10.2, min_size=8.2,
            )
    if has_dining:
        c.box(slide, 0.6, 6.38, 12.13, 0.6, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.1)
        c.box(slide, 0.6, 6.38, 0.1, 0.6, "phu")
        c.text(slide, 0.82, 6.4, 11.75, 0.54, f"Ăn gần đó: {item['dining_note']}", size=11.0, min_size=8.8, middle=True)


def _render_v2_lodging(c: SlideCanvas, slide, item: dict) -> None:
    c.box(slide, 0, 0, SLIDE_WIDTH_IN, 1.0, "chinh")
    c.box(slide, 0.6, 1.0, 1.2, 0.06, "nhan")
    c.text(
        slide, 0.6, 0.14, 12.1, 0.72, item["header"],
        size=25.0, min_size=17.5, color_key="nen", bold=True, font=c.font_title, middle=True,
    )
    if item.get("ly_do"):
        c.text(slide, 0.6, 1.15, 12.1, 0.4, item["ly_do"], size=12.0, min_size=9.5, color_key="chu_phu")
    props = (item.get("co_so") or [])[:3]
    count = max(1, len(props))
    col_w = (12.13 - 0.25 * (count - 1)) / count
    for idx, prop in enumerate(props):
        x = 0.6 + idx * (col_w + 0.25)
        c.box(slide, x, 1.62, col_w, 3.15, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.06)
        c.image_v2(slide, prop.get("anh"), x + 0.15, 1.74, col_w - 0.3, 1.65, prop["ten"])
        c.text(
            slide, x + 0.15, 3.48, col_w - 0.3, 0.45, prop["ten"],
            size=14.0, min_size=10.5, color_key="chinh", bold=True, font=c.font_title,
        )
        meta = f"{prop.get('xep_hang') or ''}" + (f" · {prop['dia_chi']}" if prop.get("dia_chi") else "")
        c.text(slide, x + 0.15, 3.96, col_w - 0.3, 0.72, meta, size=11.0, min_size=8.8)
    dining_all = item.get("an_tong") or []
    if dining_all:
        c.box(slide, 0.6, 4.92, 12.13, 1.38, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.08)
        c.text(
            slide, 0.8, 4.98, 11.7, 0.35, "Quán ăn gợi ý theo ngày",
            size=13.5, min_size=10.5, color_key="phu", bold=True, font=c.font_title,
        )
        dining_text = " · ".join(
            f"Ngày {a['ngay']} ({'Trưa' if a['bua'] == 'trua' else 'Tối'}): {', '.join(q['ten'] for q in a['quan'])}"
            for a in dining_all[:6]
            if a.get("quan")
        )
        c.text(slide, 0.8, 5.34, 11.7, 0.88, dining_text, size=11.0, min_size=8.5)
    c.text(slide, 0.6, 6.42, 12.13, 0.42, item["disclaimer"], size=11.0, min_size=9.0, color_key="phu", bold=True)


def _render_v2_notes(c: SlideCanvas, slide, item: dict) -> None:
    c.box(slide, 0, 0, SLIDE_WIDTH_IN, 1.05, "chinh")
    c.box(slide, 0.6, 1.05, 1.2, 0.06, "nhan")
    c.text(
        slide, 0.6, 0.16, 10.5, 0.72, item.get("header") or "Lưu ý trước khi đi",
        size=26.0, min_size=18.0, color_key="nen", bold=True, font=c.font_title, middle=True,
    )
    map_links = item.get("ban_do") or []
    y_top = 1.35
    if item.get("an_toan") and item.get("an_toan_cau"):
        c.box(slide, 0.6, 1.25, 12.13, 0.82, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.08)
        c.box(slide, 0.6, 1.25, 0.12, 0.82, "phu")
        c.text(
            slide, 0.84, 1.28, 11.75, 0.76, item["an_toan_cau"],
            size=11.5, min_size=9.0, color_key="phu", bold=True, middle=True,
        )
        y_top = 2.22
    two_cols = len(map_links) > 8
    left_w = 7.05 if two_cols else (7.5 if map_links else SLIDE_WIDTH_IN - 1.4)
    normal_lines = [line for line in (item.get("dong") or []) if line != item.get("an_toan_cau")]
    body = "\n".join("•  " + line for line in normal_lines)
    if body:
        c.text(slide, 0.7, y_top, left_w, 6.85 - y_top, body, size=13.5, min_size=9.5)
    if map_links:
        px, pw = (8.05, 4.68) if two_cols else (8.55, 4.2)
        c.box(slide, px, y_top, pw, 6.85 - y_top, "nhat", c.MSO_SHAPE.ROUNDED_RECTANGLE, 0.05)
        c.text(
            slide, px + 0.15, y_top + 0.08, pw - 0.3, 0.44, "Mở bản đồ từng điểm",
            size=15.0, min_size=11.5, color_key="phu", bold=True, font=c.font_title,
        )
        y_list = y_top + 0.56
        avail = max(1.6, 5.90 - y_list)
        if two_cols:
            n_rows = (len(map_links) + 1) // 2
            line_h = min(0.36, avail / n_rows)
            x_cols = (8.18, 10.46)
            for idx, entry in enumerate(map_links):
                col, row = idx // n_rows, idx % n_rows
                box = c.text(
                    slide, x_cols[col], y_list + row * line_h, 2.16, line_h, entry["ten"],
                    size=10.5, min_size=7.5, color_key="phu", middle=True, margin_v=0.01,
                )
                box.text_frame.paragraphs[0].runs[0].font.underline = True
                box.click_action.hyperlink.address = entry["url"]
        else:
            line_h = min(0.4, avail / len(map_links))
            for idx, entry in enumerate(map_links):
                box = c.text(
                    slide, 8.75, y_list + idx * line_h, 3.8, line_h, entry["ten"],
                    size=12.0 if line_h >= 0.34 else 10.0, min_size=8.0, color_key="phu", middle=True, margin_v=0.01,
                )
                box.text_frame.paragraphs[0].runs[0].font.underline = True
                box.click_action.hyperlink.address = entry["url"]
        c.text(
            slide, px + 0.15, 5.95, pw - 0.3, 0.8, f"{MAP_FOOTER_LINE}\n{EDITABLE_FOOTER_LINE}",
            size=10.5, min_size=8.5,
        )


_V2_LAYOUT_RENDERERS = {
    "overview_route": _render_v2_overview,
    "day_cards_2col": _render_v2_day_cards_2col,
    "day_photo_feature": _render_v2_day_photo_feature,
    "day_compact_grid": _render_v2_day_compact_grid,
    "day_timeline": _render_v2_day_timeline,
    "lodging_dining": _render_v2_lodging,
    "notes_map": _render_v2_notes,
}
_V2_KIND_RENDERERS = {
    "tong_quan": _render_v2_overview,
    "ngay": _render_v2_day_timeline,
    "o_dau": _render_v2_lodging,
}


def build_pptx_v2(deck: dict, assets_dir: Path) -> bytes:
    """Render `.pptx` v2 deck (`theme_id` + 9 layouts) using `pptx_fit` and Pillow crop."""
    from api.pptx_catalog import PHONG, PHONG_TD, THEMES

    palette = THEMES.get(deck.get("theme_id") or "di_san_tram", THEMES["di_san_tram"])
    canvas = SlideCanvas(palette, assets_dir, PHONG_TD, PHONG, auto_fit=True)
    for page_num, item in enumerate(deck.get("slides") or [], start=1):
        slide = canvas.prs.slides.add_slide(canvas.prs.slide_layouts[6])
        canvas.box(slide, 0, 0, SLIDE_WIDTH_IN, SLIDE_HEIGHT_IN, "nen")
        layout = item.get("layout_id")
        if item.get("kieu") == "bia":
            _render_v2_cover(canvas, slide, item)
        else:
            renderer = _V2_LAYOUT_RENDERERS.get(layout) or _V2_KIND_RENDERERS.get(item.get("kieu")) or _render_v2_notes
            renderer(canvas, slide, item)
        canvas.text(
            slide, 0.6, SLIDE_HEIGHT_IN - 0.42, SLIDE_WIDTH_IN - 1.2, 0.3, f"Lịch trình Huế · trang {page_num}",
            size=9.5, min_size=8.0, color_key="phu", align=canvas.PP_ALIGN.RIGHT,
        )
    return canvas.to_bytes()
