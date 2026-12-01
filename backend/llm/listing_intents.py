"""Cờ `danh_sach_noi_that` — người dùng xin danh sách ⇒ nối ghi chú có thể chưa đủ."""
import re

CAU_DANH_SACH = "Danh sách trên chỉ gồm những nơi có trong các bài tìm được, nên có thể chưa đủ."

_LOAI = (
    r"(?:quán|nhà hàng|tiệm|hàng|chỗ|nơi|điểm|địa điểm|địa chỉ|lăng|lăng tẩm|chùa|đền|miếu|nhà vườn|"
    r"làng|làng nghề|chợ|bãi biển|bãi tắm|bãi|biển|khách sạn|homestay|resort|món|đặc sản|lễ hội|"
    r"bảo tàng|di tích|cà phê|cafe)"
)
_KHONG_TRUOC_NAO = r"(?!(?:lúc|khi|thế|sao|mùa|buổi|giờ|ngày|tháng|năm|chỗ|nơi|đâu|cách|bằng|kiểu|bao|mấy)\s)"
_GIUA = rf"(?:(?:[^\s,;:.?!]+\s+){{0,5}}?{_KHONG_TRUOC_NAO}[^\s,;:.?!]+\s+)?"
_MAU = re.compile(
    rf"(?<!\w)(?:những|các)\s+{_LOAI}\s+{_GIUA}(?:nào|gì)(?!\w)"
    rf"|(?<!\w)có\s+(?:những|các)\s+{_LOAI}\s+{_GIUA}(?:nào|gì)(?!\w)"
    rf"|(?<!\w)(?:kể hết|kể tên|kể ra|liệt kê|danh sách|tất cả)\s+(?:[^\s,;:.?!]+\s+){{0,3}}?{_LOAI}(?!\w)"
    rf"|(?<!\w)(?:những|các)\s+{_LOAI}\s+{_GIUA}(?:kể hết|kể tên|liệt kê)(?!\w)",
    re.I,
)
_KHONG = re.compile(
    r"(?<!\w)(?:nào|gì)\s+(?:hơn|nhất)(?!\w)"
    r"|(?<!\w)(?:hay|hoặc)\s+(?:là\s+)?\S+\s*\?*$|(?<!\w)trong\s+(?:hai|ba|2|3)\s"
    r"|(?<!\w)trong\s+(?:số\s+)?(?:các|những|mấy)\s",
    re.I,
)


def xin_danh_sach(cau: str) -> bool:
    """True khi câu gõ khớp khuôn xin danh sách. Chỉ đọc chữ của lượt này."""
    chu = " ".join((cau or "").split())
    return bool(_MAU.search(chu)) and not _KHONG.search(chu)


def hoi_ve_mot_noi(cau: str, ten_bai: list[str]) -> bool:
    """Câu gõ có tên bài của một nguồn đã trích ⇒ câu hỏi về một nơi, không phải danh sách nơi."""
    chu = " ".join((cau or "").casefold().split())
    return any(len(t) >= 4 and t in chu for t in (" ".join(x.casefold().split()) for x in ten_bai))
