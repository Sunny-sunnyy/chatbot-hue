"""Bộ nhận số tiền trong chữ (Phase 9 B5) — dùng chung cho kiểm cuối và mục web."""
import re
import unicodedata

# Số: 50.000 · 1,5 · 200; đơn vị: đồng / VNĐ / triệu / nghìn / ngàn / đ / k / K (>= 2 chữ số) / ₫ trước hoặc sau.
_SO_TIEN = re.compile(
    r"(?:₫|(?<![\w])(?i:vnđ|vnd))\s?\d{1,3}(?:[.,]\d{3})+(?![\d.,]*\d)|"
    r"(?<![\w.,])\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?\s*"
    r"(?:(?i:đồng|vnđ|vnd)(?![\w])|₫|(?i:triệu)(?:\s+(?i:rưỡi))?(?![\w])"
    r"|(?i:nghìn|ngàn)(?:\s+(?i:rưỡi))?(?!\s+(?:năm|người|lượt|bậc))(?![\w])|(?:đ|k|(?<=\d\d)K)(?![\w]))"
)


def tim_so_tien(text: str) -> list[str]:
    """Mọi chuỗi số tiền trong `text`, theo thứ tự xuất hiện (rỗng = không có)."""
    return [m.group(0) for m in _SO_TIEN.finditer(unicodedata.normalize("NFC", text))]
