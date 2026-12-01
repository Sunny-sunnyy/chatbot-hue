"""Re-export danh mục bảng màu và bố cục `.pptx` v2 từ `core.pptx_contract` để giữ tương thích."""

from core.pptx_contract import (
    ALL_LAYOUTS,
    ALLOWED_LAYOUTS_BY_KIND,
    ALLOWED_THEMES,
    CAO,
    LAYOUT_SPECS,
    PHONG,
    PHONG_TD,
    RONG,
    THEMES,
    chon_layout_ngay,
    chon_theme_mac_dinh,
)

__all__ = [
    "ALL_LAYOUTS",
    "ALLOWED_LAYOUTS_BY_KIND",
    "ALLOWED_THEMES",
    "CAO",
    "LAYOUT_SPECS",
    "PHONG",
    "PHONG_TD",
    "RONG",
    "THEMES",
    "chon_layout_ngay",
    "chon_theme_mac_dinh",
]
