"""Đo tràn chữ hình học (re-export từ `core.pptx_contract`) & cắt ảnh trung tâm không méo cho `.pptx` v2."""
import io
from pathlib import Path

from core.pptx_contract import (
    LINE_SPACING,
    MARGIN_H_IN,
    MARGIN_V_IN,
    VI_SAFETY,
    OverflowErrorItem,
    cat_sach_ranh_gioi,
    co_chu_vua_khung,
    kiem_tra_slot,
    kiem_tra_tran_chu,
    tinh_so_dong,
    wrap_lines,
)
from core.pptx_contract import (
    chars_per_line as _chars_per_line,
)
from core.pptx_contract import (
    max_lines as _max_lines,
)
from PIL import Image, ImageOps

__all__ = [
    "LINE_SPACING",
    "MARGIN_H_IN",
    "MARGIN_V_IN",
    "VI_SAFETY",
    "OverflowErrorItem",
    "_chars_per_line",
    "_max_lines",
    "cat_sach_ranh_gioi",
    "co_chu_vua_khung",
    "crop_anh_giua",
    "kiem_tra_slot",
    "kiem_tra_tran_chu",
    "tinh_so_dong",
    "wrap_lines",
]


def crop_anh_giua(image_path: Path, target_w_in: float, target_h_in: float) -> io.BytesIO | None:
    """Mở ảnh bằng Pillow, cắt chính giữa đúng tỷ lệ `(target_w_in / target_h_in)` để tránh méo > 5%."""
    if not image_path or not image_path.is_file() or target_w_in <= 0 or target_h_in <= 0:
        return None
    with Image.open(image_path) as raw:
        img = ImageOps.exif_transpose(raw)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")
        w, h = img.size
        if w <= 0 or h <= 0:
            return None
        target_ratio = target_w_in / target_h_in
        cur_ratio = w / h
        if cur_ratio > target_ratio:
            new_w = max(1, int(round(h * target_ratio)))
            left = max(0, (w - new_w) // 2)
            box = (left, 0, min(w, left + new_w), h)
        elif cur_ratio < target_ratio:
            new_h = max(1, int(round(w / target_ratio)))
            top = max(0, (h - new_h) // 2)
            box = (0, top, w, min(h, top + new_h))
        else:
            box = (0, 0, w, h)
        cropped = img.crop(box)
        buf = io.BytesIO()
        fmt = "PNG" if cropped.mode == "RGBA" else "JPEG"
        if fmt == "JPEG":
            cropped.save(buf, format="JPEG", quality=90)
        else:
            cropped.save(buf, format="PNG")
        buf.seek(0)
        return buf
