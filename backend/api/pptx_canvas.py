"""Shared PPTX constants and thin `python-pptx` drawing canvas for v1 & v2 decks."""
import io
from pathlib import Path

ITEMS_PER_PAGE = 5
MAP_FOOTER_LINE = "Bấm tên điểm để mở bản đồ."
EDITABLE_FOOTER_LINE = "File này sửa được: đổi chữ, thêm ảnh của bạn trước khi gửi cho người đi cùng."
MAX_ITEM_DESC_CHARS = 170

V1_COLORS = {
    "nen": "F8F4E9",
    "chu": "282923",
    "chinh": "49634D",
    "phu": "A75B43",
    "nhan": "B28739",
    "nhat": "EBE4D2",
    "hoa_tiet": "DDD3B8",
    "sang": "B28739",
    "chieu": "A75B43",
    "toi": "34495E",
    "trang": "FFFFFF",
}
FONT_TITLE, FONT_BODY = "Georgia", "Arial"
SLIDE_WIDTH_IN, SLIDE_HEIGHT_IN = 13.333, 7.5


class SlideCanvas:
    """Thin `python-pptx` drawing helper shared by v1 and v2 slide renderers."""

    def __init__(
        self,
        palette: dict[str, str],
        assets_dir: Path,
        font_title: str,
        font_body: str,
        auto_fit: bool,
    ) -> None:
        from pptx import Presentation
        from pptx.dml.color import RGBColor
        from pptx.enum.shapes import MSO_SHAPE
        from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
        from pptx.util import Inches, Pt

        self.pal = palette
        self.assets_dir = assets_dir
        self.font_title = font_title
        self.font_body = font_body
        self.auto_fit = auto_fit
        self.RGBColor = RGBColor
        self.MSO_SHAPE = MSO_SHAPE
        self.MSO_ANCHOR = MSO_ANCHOR
        self.PP_ALIGN = PP_ALIGN
        self.Inches = Inches
        self.Pt = Pt
        self.prs = Presentation()
        self.prs.slide_width = Inches(SLIDE_WIDTH_IN)
        self.prs.slide_height = Inches(SLIDE_HEIGHT_IN)

    def box(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        color_key: str,
        shape=None,
        radius: float | None = None,
    ):
        shape = shape or self.MSO_SHAPE.RECTANGLE
        sh = slide.shapes.add_shape(shape, self.Inches(x), self.Inches(y), self.Inches(w), self.Inches(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = self.RGBColor.from_string(self.pal[color_key])
        sh.line.fill.background()
        sh.shadow.inherit = False
        if radius is not None:
            sh.adjustments[0] = radius
        return sh

    def text(
        self,
        slide,
        x: float,
        y: float,
        w: float,
        h: float,
        content,
        size: float = 14.0,
        min_size: float = 9.0,
        color_key: str = "chu",
        bold: bool = False,
        font: str | None = None,
        align=None,
        middle: bool = False,
        space_after: float = 0,
        auto_fit: bool | None = None,
        margin_v: float = 0.04,
    ):
        from api.pptx_fit import cat_sach_ranh_gioi, co_chu_vua_khung

        font = font or self.font_body
        align = align or self.PP_ALIGN.LEFT
        use_fit = self.auto_fit if auto_fit is None else auto_fit
        tb = slide.shapes.add_textbox(self.Inches(x), self.Inches(y), self.Inches(w), self.Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = self.Inches(0.04)
        tf.margin_top = tf.margin_bottom = self.Inches(margin_v)
        tf.vertical_anchor = self.MSO_ANCHOR.MIDDLE if middle else self.MSO_ANCHOR.TOP
        runs = [(content, size, color_key, bold)] if isinstance(content, str) else list(content)
        if use_fit and len(runs) == 1 and isinstance(runs[0][0], str):
            mv = margin_v * 2.0
            pt, fits, _, _ = co_chu_vua_khung(runs[0][0], w, h, float(runs[0][1]), float(min_size), margin_v_in=mv)
            fitted = runs[0][0] if fits else cat_sach_ranh_gioi(runs[0][0], w, h, pt, margin_v_in=mv)
            runs = [(fitted, pt, runs[0][2], runs[0][3], *runs[0][4:])]
        for idx, run in enumerate(runs):
            para = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            para.alignment = align
            if space_after:
                para.space_after = self.Pt(space_after)
            r = para.add_run()
            r.text = str(run[0])
            r.font.size, r.font.bold, r.font.name = self.Pt(run[1]), run[3], font
            r.font.color.rgb = self.RGBColor.from_string(self.pal[run[2]])
            if len(run) > 4 and run[4]:
                r.hyperlink.address = run[4]
        return tb

    def image_placeholder(self, slide, x: float, y: float, w: float, h: float, title: str | None) -> None:
        self.box(slide, x, y, w, h, "nhat")
        diam = min(w, h) * 0.62
        self.box(slide, x + w - diam - 0.06, y + h - diam - 0.06, diam, diam, "hoa_tiet", self.MSO_SHAPE.OVAL)
        self.box(slide, x + 0.06, y + 0.06, diam * 0.5, diam * 0.5, "hoa_tiet", self.MSO_SHAPE.OVAL)
        if title:
            self.text(
                slide,
                x + 0.05,
                y,
                w - 0.1,
                h,
                title,
                size=11.0,
                min_size=8.5,
                color_key="chinh",
                bold=True,
                font=self.font_title,
                align=self.PP_ALIGN.CENTER,
                middle=True,
            )

    def image_v1(
        self,
        slide,
        img: dict | None,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str | None = None,
    ) -> None:
        path = self.assets_dir / img["src"].lstrip("/") if img else None
        if not path or not path.is_file():
            self.image_placeholder(slide, x, y, w, h, title)
            return
        pic = slide.shapes.add_picture(str(path), self.Inches(x), self.Inches(y))
        img_ratio, box_ratio = pic.width / pic.height, w / h
        if img_ratio > box_ratio:
            pic.crop_left = pic.crop_right = (1 - box_ratio / img_ratio) / 2
        else:
            pic.crop_top = pic.crop_bottom = (1 - img_ratio / box_ratio) / 2
        pic.left, pic.top, pic.width, pic.height = self.Inches(x), self.Inches(y), self.Inches(w), self.Inches(h)

    def image_v2(
        self,
        slide,
        src: str | None,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str | None = None,
    ) -> None:
        from api.canonical_itinerary import is_valid_itinerary_image, is_valid_lodging_image
        from api.pptx_fit import crop_anh_giua

        valid = (
            is_valid_itinerary_image(src, assets_dir=self.assets_dir)
            or is_valid_lodging_image(src, assets_dir=self.assets_dir)
        )
        path = (self.assets_dir / valid.lstrip("/")) if valid else None
        buf = crop_anh_giua(path, w, h) if path else None
        if buf is None:
            self.image_placeholder(slide, x, y, w, h, title)
            return
        slide.shapes.add_picture(buf, self.Inches(x), self.Inches(y), width=self.Inches(w), height=self.Inches(h))

    def to_bytes(self) -> bytes:
        out = io.BytesIO()
        self.prs.save(out)
        return out.getvalue()
