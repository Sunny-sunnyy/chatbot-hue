"""Cờ `noi_that_lam_thay` — phát hiện yêu cầu đặt chỗ/gửi tin/xem tình trạng để trả câu giới hạn thật."""
import re

DAT_CHO, GUI, TINH_TRANG = "dat_cho", "gui", "tinh_trang"

_TOI = r"(?:mình|tôi|tui|tớ|em|anh|chị|bọn mình|tụi mình|chúng tôi|nhà mình|gia đình mình)"
_GIUP = r"(?:giúp|hộ|dùm|giùm)"
_THU_DAT = r"(?:phòng|bàn|vé|xe|tour|chỗ|khách sạn|homestay|resort|villa)"
_KENH = r"(?:mail|email|e-mail|gmail|thư|zalo|tin nhắn|sms|messenger|số điện thoại|số đt|số máy)"
_HOI_THONG_TIN = re.compile(
    r"ở đâu|chỗ nào|nơi nào|cách nào|bằng cách|\bcách\b|như thế nào|thế nào|làm sao|ra sao|hướng dẫn|"
    r"(?:xin|cho|biết|có)\b[^,;.?!]*số điện thoại|số điện thoại (?:để|nào)|sđt|hotline|"
    r"website|trang nào|trang web|app nào|ứng dụng nào|kênh nào|qua đâu|"
    r"trước bao lâu|bao lâu|khi nào|có cần|có nên|nên đặt|phải đặt|cần đặt"
)
_VIEC_BANG_CHU = re.compile(r"\b(?:soạn|viết|tóm|tóm tắt|tóm gọn|copy|chép|dịch|mẫu)\b")

_GAN = r"(?:[^\s,;:.?!]+\s+){0,3}"
_CUOI = rf"(?:\s+{_TOI})?(?:\s+(?:với|nhé|nha|nhen|đi|luôn|được không|được ko|được k|nha bạn|nhé bạn))*\s*[.!?]*$"
_DA_DAT = re.compile(
    r"\b(?:đã|vừa|mới|lỡ|từng)\s+(?:đặt|book)\b|bao giờ chưa|đặt cọc|tiền cọc"
    r"|\b(?:đặt|book)\s+(?:giúp\s+\S+\s+)?(?:một\s+|1\s+)?(?:câu hỏi|tên|lịch)\b"
)
_DAT_NHO = re.compile(
    rf"\b(?:đặt|book)\s+{_GIUP}\s+{_TOI}\s+{_GAN}{_THU_DAT}\b"
    rf"|\b(?:đặt|book)\s+cho\s+{_TOI}\s+{_GAN}{_THU_DAT}\b"
    rf"|\b(?:{_GIUP}|nhờ)\s+(?:{_TOI}|bạn)\s+(?:đặt|book)\s+{_GAN}{_THU_DAT}\b"
    rf"|\b(?:đặt|book)\s+{_GAN}{_THU_DAT}\b[^,;:.?!]*?\s{_GIUP}{_CUOI}"
    rf"|\b(?:bạn|bot|trợ lý|ad)\s+(?:có thể\s+)?(?:đặt|book)\s+{_GAN}{_THU_DAT}\b"
)
_LINK_DAT = re.compile(r"\blink\s+(?:để\s+)?(?:đặt|book)")
_GUI_KENH = re.compile(rf"\bgửi\b.*\b(?:qua|vào|tới|đến|sang|lên)\s+{_KENH}|^(?:email|mail)\s+cho\s+{_TOI}\b")
_GUI_NHO = re.compile(
    rf"^\s*gửi\b|\bgửi\s+{_GIUP}\s+{_TOI}\b|\bgửi\b[^,;:.?!]*\s{_GIUP}{_CUOI}|\b{_GIUP}\s+{_TOI}\s+gửi\b"
    rf"|\bgửi\b.*\bcho\s+{_TOI}\b|^(?:email|mail)\s+cho\b"
)
_GUI_DO = re.compile(
    r"bưu thiếp|bưu điện|bưu phẩm|bưu kiện|hành lý|vali|\bquà\b|\bđồ\b|gửi hàng|hàng hoá|gửi xe|gửi tiền"
)
_CON_PHONG = re.compile(r"\b(?:có|còn)\s+phòng\s+(?:trống\s+)?(?:chưa|không|ko|k|hông|hem)\b")
_YEU_CAU = re.compile(
    r"\b(?:yêu cầu|đơn|booking|đơn đặt)\b.*\b(?:được chưa|tới đâu|đến đâu|xác nhận chưa|xong chưa|được duyệt chưa)"
)


def nho_lam_thay(cau: str) -> str | None:
    """Loại việc 'làm thay' của câu người dùng, hoặc None. Thứ tự: tình trạng ⇒ gửi ⇒ đặt chỗ."""
    chu = " ".join((cau or "").casefold().split())
    if not chu or _VIEC_BANG_CHU.search(chu):
        return None
    if _CON_PHONG.search(chu) or _YEU_CAU.search(chu):
        return TINH_TRANG
    if _HOI_THONG_TIN.search(chu):
        return None
    if _GUI_KENH.search(chu) and _GUI_NHO.search(chu) and not _GUI_DO.search(chu):
        return GUI
    if _LINK_DAT.search(chu) or (_DAT_NHO.search(chu) and not _DA_DAT.search(chu)):
        return DAT_CHO
    return None
