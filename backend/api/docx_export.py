"""Deterministic Word (`.docx`) renderer for Trip Handbook and Topic Profile (0 USD)."""
from __future__ import annotations

import io
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from llm import trip_handbook as st
from PIL import Image, ImageOps

from api.share_link import make_qr_png

DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
DEFAULT_ASSETS_DIR = Path(__file__).resolve().parents[2] / "frontend" / "public"
ANH_BAI_MAP = Path(__file__).resolve().with_name("anh_bai_map.json")

_CITATION_RE = re.compile(r"\s*\[\s*(?:nguồn\s*)?\d+\s*\]", re.IGNORECASE)
_XML_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_BOLD_MD_RE = re.compile(r"\*\*(.+?)\*\*")
_INLINE_CODE_MD_RE = re.compile(r"`([^`]+)`")
_SPACE_PUNCT_RE = re.compile(r"\s+([.,;:!?])")
_SLOT_LABELS = {"sang": "Buổi sáng", "chieu": "Buổi chiều", "toi": "Buổi tối"}

_INK = RGBColor(0x18, 0x18, 0x1B)
_MUTED = RGBColor(0x52, 0x52, 0x5B)
_ACCENT = RGBColor(0x8A, 0x5A, 0x0B)
_JADE = RGBColor(0x0D, 0x6E, 0x68)
_WARN_INK = RGBColor(0x92, 0x40, 0x0E)

CLOSING_NOTE = "Giờ mở cửa, giá vé có thể thay đổi theo thời điểm — hãy kiểm tra lại trước khi đi."


def _clean_text(value: object) -> str:
    """Strip XML control chars, Markdown links, `[n]` citations, inline emphasis, and normalize NFC."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = _XML_CTRL_RE.sub("", text)
    text = _MD_LINK_RE.sub(r"\1", text)
    text = _CITATION_RE.sub("", text)
    text = _BOLD_MD_RE.sub(r"\1", text)
    text = _INLINE_CODE_MD_RE.sub(r"\1", text)
    text = _SPACE_PUNCT_RE.sub(r"\1", text)
    return " ".join(text.split()).strip()


def _khoa_bai(article_id: str) -> str:
    """Mirror `khoaBai(id)` in `frontend/src/anhBai.js` using 32-bit unsigned arithmetic."""
    h = 0
    for ch in article_id:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    if h == 0:
        return "k0"
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    chars: list[str] = []
    while h:
        h, rem = divmod(h, 36)
        chars.append(digits[rem])
    return "k" + "".join(reversed(chars))


@lru_cache(maxsize=1)
def _article_image_lookup(anh_bai_path: Path = ANH_BAI_MAP) -> dict[str, str]:
    if not anh_bai_path.is_file():
        return {}
    raw = json.loads(anh_bai_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return {}
    return {
        str(k): str(v)
        for k, v in raw.items()
        if isinstance(k, str) and isinstance(v, str) and v.startswith("/anh/") and v.endswith(".jpg") and ".." not in v
    }


def image_src_for_article(article_id: str | None) -> str | None:
    """Resolve self-hosted `/anh/kp/*.jpg` path for a corpus `article_id`, or None."""
    if not isinstance(article_id, str) or not article_id.strip() or "sealed" in article_id:
        return None
    return _article_image_lookup().get(_khoa_bai(article_id.strip()))


_image_src_for_article = image_src_for_article


def _prepare_image_stream(src: str | None, assets_dir: Path, *, max_side_px: int = 960) -> io.BytesIO | None:
    """Validate self-hosted `/anh/...` path and resize/compress image for compact `.docx` embedding."""
    if not isinstance(src, str):
        return None
    clean_src = src.strip()
    if (
        not clean_src.startswith("/anh/")
        or ".." in clean_src
        or not clean_src.lower().endswith((".jpg", ".jpeg", ".png"))
    ):
        return None
    anh_root = (assets_dir / "anh").resolve()
    try:
        file_path = (assets_dir / clean_src.lstrip("/")).resolve()
    except OSError:
        return None
    if not file_path.is_relative_to(anh_root) or not file_path.is_file():
        return None
    try:
        with Image.open(file_path) as raw:
            img = ImageOps.exif_transpose(raw)
            if img.mode != "RGB":
                img = img.convert("RGB")
            w, h = img.size
            if w <= 0 or h <= 0:
                return None
            if max(w, h) > max_side_px:
                scale = max_side_px / max(w, h)
                img = img.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=80, optimize=True)
            buf.seek(0)
            return buf
    except OSError:
        return None


def _new_document() -> Document:
    doc = Document()
    for section in doc.sections:
        section.page_width = Inches(8.27)
        section.page_height = Inches(11.69)
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.85)
    normal = doc.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = _INK
    return doc


def _add_title_block(doc: Document, title: str, subtitle: str) -> None:
    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(4)
    r_title = p_title.add_run(_clean_text(title))
    r_title.bold = True
    r_title.font.name = "Georgia"
    r_title.font.size = Pt(20)
    r_title.font.color.rgb = _ACCENT

    if subtitle:
        p_sub = doc.add_paragraph()
        p_sub.paragraph_format.space_before = Pt(0)
        p_sub.paragraph_format.space_after = Pt(10)
        r_sub = p_sub.add_run(_clean_text(subtitle))
        r_sub.font.size = Pt(10)
        r_sub.font.color.rgb = _MUTED

    p_rule = doc.add_paragraph()
    p_rule.paragraph_format.space_before = Pt(0)
    p_rule.paragraph_format.space_after = Pt(10)
    p_bdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="8" w:space="1" w:color="D6C7AA"/></w:pBdr>'
    )
    p_rule._p.get_or_add_pPr().append(p_bdr)


def _add_section_heading(doc: Document, title: str, kicker: str | None = None) -> None:
    if kicker:
        p_k = doc.add_paragraph()
        p_k.paragraph_format.space_before = Pt(10)
        p_k.paragraph_format.space_after = Pt(1)
        p_k.paragraph_format.keep_with_next = True
        r_k = p_k.add_run(_clean_text(kicker).upper())
        r_k.bold = True
        r_k.font.size = Pt(8.5)
        r_k.font.color.rgb = _JADE

    p_h = doc.add_paragraph()
    p_h.paragraph_format.space_before = Pt(2 if kicker else 10)
    p_h.paragraph_format.space_after = Pt(4)
    p_h.paragraph_format.keep_with_next = True
    r_h = p_h.add_run(_clean_text(title))
    r_h.bold = True
    r_h.font.name = "Georgia"
    r_h.font.size = Pt(14)
    r_h.font.color.rgb = _INK


def _embed_image(doc: Document, src: str | None, assets_dir: Path, width_in: float = 4.6) -> bool:
    buf = _prepare_image_stream(src, assets_dir)
    if buf is None:
        return False
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    p.add_run().add_picture(buf, width=Inches(width_in))
    return True


def _add_safety_box(doc: Document, text: str, label: str | None = None) -> None:
    cleaned = _clean_text(text)
    if not cleaned:
        return
    table = doc.add_table(rows=1, cols=1)
    table.autofit = False
    cell = table.cell(0, 0)
    cell.width = Inches(6.5)
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_pr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="FEF3C7"/>'))
    borders = OxmlElement("w:tcBorders")
    border_specs = (
        ("left", "24", "B45309"),
        ("top", "4", "FDE68A"),
        ("right", "4", "FDE68A"),
        ("bottom", "4", "FDE68A"),
    )
    for side, sz, color in border_specs:
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tc_pr.append(borders)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    lbl = _clean_text(label) or "Lưu ý an toàn"
    r_lbl = p.add_run(f"{lbl}: ")
    r_lbl.bold = True
    r_lbl.font.size = Pt(10)
    r_lbl.font.color.rgb = _WARN_INK
    r_txt = p.add_run(cleaned)
    r_txt.font.size = Pt(10)
    r_txt.font.color.rgb = _INK

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def _render_blocks(doc: Document, raw_blocks: list[dict]) -> None:
    blocks = st.tach_ma(raw_blocks or [])
    for blk in blocks:
        kieu = blk.get("kieu")
        if kieu == "thieu":
            continue
        if kieu == "an_toan":
            _add_safety_box(doc, blk.get("chu"), blk.get("nhan"))
            continue
        nhan = _clean_text(blk.get("nhan"))
        items = [_clean_text(item) for item in (blk.get("gach") or ()) if _clean_text(item)]
        if items:
            if nhan:
                p_lbl = doc.add_paragraph()
                p_lbl.paragraph_format.space_before = Pt(4)
                p_lbl.paragraph_format.space_after = Pt(2)
                p_lbl.paragraph_format.keep_with_next = True
                r_lbl = p_lbl.add_run(f"{nhan}:")
                r_lbl.bold = True
                r_lbl.font.size = Pt(10.5)
                r_lbl.font.color.rgb = _ACCENT
            for item in items:
                p_li = doc.add_paragraph(style="List Bullet")
                p_li.paragraph_format.space_before = Pt(1)
                p_li.paragraph_format.space_after = Pt(2)
                r_li = p_li.add_run(item)
                r_li.font.size = Pt(10)
                r_li.font.color.rgb = _INK
            continue
        chu = _clean_text(blk.get("chu"))
        if chu:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(3)
            if nhan:
                r_n = p.add_run(f"{nhan}: ")
                r_n.bold = True
                r_n.font.size = Pt(10)
                r_n.font.color.rgb = _ACCENT
            r_c = p.add_run(chu)
            r_c.font.size = Pt(10)
            r_c.font.color.rgb = _INK


def _unique_source_titles(sources: list[dict] | None) -> list[str]:
    titles: list[str] = []
    seen: set[str] = set()
    for src in sources or ():
        title = _clean_text(src.get("title"))
        if title and title not in seen:
            seen.add(title)
            titles.append(title)
    return titles


def _add_section_sources(doc: Document, sources: list[dict] | None) -> list[str]:
    titles = _unique_source_titles(sources)
    if not titles:
        return []
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
    r_lbl = p.add_run("Nguồn tham khảo: ")
    r_lbl.bold = True
    r_lbl.font.size = Pt(9.5)
    r_lbl.font.color.rgb = _MUTED
    r_val = p.add_run(" · ".join(titles))
    r_val.italic = True
    r_val.font.size = Pt(9.5)
    r_val.font.color.rgb = _MUTED
    return titles


def _add_footer_sources(doc: Document, all_titles: list[str]) -> None:
    deduped = list(dict.fromkeys(all_titles))
    if deduped:
        _add_section_heading(doc, "Nguồn tham khảo")
        for title in deduped:
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(title)
            r.font.size = Pt(9.5)
            r.font.color.rgb = _MUTED

    p_end = doc.add_paragraph()
    p_end.paragraph_format.space_before = Pt(10)
    r_end = p_end.add_run(CLOSING_NOTE)
    r_end.italic = True
    r_end.font.size = Pt(9.5)
    r_end.font.color.rgb = _MUTED


def _add_qr_cover_block(doc: Document, qr_url: str | None) -> None:
    if not isinstance(qr_url, str) or not qr_url.strip():
        return
    qr_buf = make_qr_png(qr_url.strip(), scale=4, border=2)
    p_img = doc.add_paragraph()
    p_img.paragraph_format.space_before = Pt(2)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.add_run().add_picture(qr_buf, width=Inches(1.05))
    p_cap = doc.add_paragraph()
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(8)
    r_cap = p_cap.add_run("Quét mã QR để mở lại lịch trình chia sẻ trên web")
    r_cap.italic = True
    r_cap.font.size = Pt(8.5)
    r_cap.font.color.rgb = _MUTED


def build_handbook_docx(payload: dict, assets_dir: Path = DEFAULT_ASSETS_DIR) -> bytes:
    """Build `.docx` bytes from cached handbook JSON `(muc, nguon, itinerary_rev, tieu_de)`."""
    doc = _new_document()
    sections = list(payload.get("muc") or ())
    so_ngay = payload.get("so_ngay")
    so_diem = sum(1 for sec in sections if sec.get("loai") == "diem")
    sub_parts = [f"{so_ngay} ngày" if so_ngay else None, f"{so_diem} điểm tham quan" if so_diem else None]
    _add_title_block(doc, payload.get("tieu_de") or "Sổ tay chuyến đi Huế", " · ".join(p for p in sub_parts if p))
    _add_qr_cover_block(doc, payload.get("qr_url"))

    all_titles: list[str] = []
    current_day: int | None = None
    for sec in sections:
        ngay = sec.get("ngay")
        if ngay is not None and ngay != current_day:
            current_day = ngay
            p_day = doc.add_paragraph()
            p_day.paragraph_format.space_before = Pt(10)
            p_day.paragraph_format.space_after = Pt(2)
            p_day.paragraph_format.keep_with_next = True
            r_day = p_day.add_run(f"NGÀY {ngay}")
            r_day.bold = True
            r_day.font.size = Pt(11)
            r_day.font.color.rgb = _ACCENT

        kicker = None
        if sec.get("loai") == "diem":
            slot = _SLOT_LABELS.get(sec.get("buoi"), "")
            kicker = f"{slot} · {sec['gio']}" if slot and sec.get("gio") else (slot or sec.get("gio"))
        elif sec.get("loai") == "an_uong":
            kicker = f"Ngày {ngay}" if ngay is not None else "Ăn uống"

        _add_section_heading(doc, sec.get("ten") or "Mục", kicker=kicker)
        img_src = (sec.get("anh") or {}).get("src") if isinstance(sec.get("anh"), dict) else None
        if not img_src:
            img_src = _image_src_for_article(sec.get("bai_id"))
        _embed_image(doc, img_src, assets_dir)
        _render_blocks(doc, sec.get("doan") or ())
        all_titles.extend(_add_section_sources(doc, sec.get("nguon")))

    all_titles.extend(_unique_source_titles(payload.get("nguon")))
    _add_footer_sources(doc, all_titles)

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def build_profile_docx(payload: dict, assets_dir: Path = DEFAULT_ASSETS_DIR) -> bytes:
    """Build `.docx` bytes from cached topic profile JSON `(chu_de, dan_y, muc_by_id, nguon)`."""
    doc = _new_document()
    chu_de = payload.get("chu_de") or {}
    dan_y = payload.get("dan_y") or {}
    muc_by_id = payload.get("muc_by_id") or {}
    outline_sections = list(dan_y.get("muc") or ())

    title = dan_y.get("tieu_de") or chu_de.get("ten") or "Hồ sơ Huế"
    so_bai = chu_de.get("so_bai")
    sub_parts = [
        f"{so_bai} bài tổng hợp" if so_bai else None,
        f"{len(outline_sections)} mục" if outline_sections else None,
    ]
    _add_title_block(doc, title, " · ".join(p for p in sub_parts if p))

    all_titles: list[str] = []
    for idx, outline_sec in enumerate(outline_sections, 1):
        sec_id = outline_sec.get("id")
        sec_data = muc_by_id.get(sec_id) or {}
        _add_section_heading(doc, outline_sec.get("ten") or f"Mục {idx}", kicker=f"Mục {idx}")

        embedded = 0
        for art in outline_sec.get("bai") or ():
            if embedded >= 2:
                break
            src = _image_src_for_article(art.get("bai_id"))
            if _embed_image(doc, src, assets_dir, width_in=4.3):
                embedded += 1

        _render_blocks(doc, sec_data.get("doan") or ())
        all_titles.extend(_add_section_sources(doc, sec_data.get("nguon")))

    all_titles.extend(_unique_source_titles(payload.get("nguon")))
    _add_footer_sources(doc, all_titles)

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()
