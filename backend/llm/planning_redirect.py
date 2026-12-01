"""Cờ `len_lich_dan_trang` — câu nhờ lập lịch nhiều ngày trong chat ⇒ nối dòng dẫn sang trang Lên kế hoạch."""
import re

TEN_TRANG = "trang Lên kế hoạch"
CAU_DAN_TRANG = f"Muốn lịch có giờ từng điểm, bản đồ và sửa được bằng lời, bạn mở {TEN_TRANG}."

_NHO = r"(?:lên|xếp|sắp xếp|sắp|lập|soạn|tạo|làm|thiết kế|vạch|gợi ý|tư vấn|xin|cần)"
_LICH = (
    r"(?:lịch trình|kế hoạch|lịch)"
    r"(?!\s+(?:diễn|chiếu|mở|đóng|tàu|xe|bay|chạy|tổ chức|thi đấu|làm việc|sự kiện|lễ|âm|dương|học|nhắc|"
    r"chi tiêu|tài chính))"
)
_DEM = r"(?:giúp|cho|hộ|dùm|giùm|với|mình|tôi|em|anh|chị|tớ|tụi|bọn|nhà|gia đình|một|bản|cái)"
_MAU = re.compile(rf"(?<!\w){_NHO}\s+(?:{_DEM}\s+){{0,4}}{_LICH}(?!\w)", re.I)
_SO_NGAY = re.compile(
    r"(?<!\w)(?:\d{1,2}|một|hai|ba|bốn|năm|sáu|bảy)\s+ngày(?!\w)|(?<!\w)\d\s?n\s?\d\s?đ(?!\w)",
    re.I,
)
_KHONG = re.compile(
    r"(?<!\w)lịch\s+(?:này|đó|trên|vừa|đã|cũ)(?!\w)|"
    r"(?<!\w)(?:tự|đã)\s+(?:lên|xếp|lập|soạn|làm)(?!\w)|"
    r"(?<!\w)(?:ổn|hợp lý)\s+không(?!\w)|"
    r"(?<!\w)(?:bao nhiêu tiền|giá bao nhiêu|hết bao nhiêu|tốn bao nhiêu)(?!\w)",
    re.I,
)


def nho_len_lich(cau: str) -> bool:
    """True khi câu gõ nhờ lập một lịch đi chơi có số ngày. Chỉ đọc chữ của lượt này."""
    chu = " ".join((cau or "").split())
    return bool(_MAU.search(chu)) and bool(_SO_NGAY.search(chu)) and not _KHONG.search(chu)
