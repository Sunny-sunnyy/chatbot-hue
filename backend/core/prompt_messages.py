"""Pure message formatting and Vietnam timezone helpers without prompt text."""
import re
import unicodedata
from datetime import datetime
from zoneinfo import ZoneInfo

VIETNAM_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
WEEKDAYS = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật")
_INVISIBLE_UNICODE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff\U000e0000-\U000e007f]")
_DELIM_USER_QUERY = re.compile(r"cau_hoi_nguoi_dung", re.IGNORECASE)
_SPOOF_CONTEXT_HEADER = re.compile(r"ngữ\s*cảnh\s*truy\s*xuất\s*:", re.IGNORECASE)
_SPOOF_SOURCE_TAG = re.compile(r"\[\s*nguồn\s*\d+\s*\]", re.IGNORECASE)


def sanitize_user_query(query: str) -> str:
    """Chuẩn hóa NFC và loại bỏ ký tự Unicode tàng hình khỏi câu hỏi người dùng."""
    return _INVISIBLE_UNICODE.sub("", unicodedata.normalize("NFC", query or "")).strip()


def _neutralize_prompt_query(query: str) -> str:
    """Trung hòa thẻ đóng giả và bóc nhãn giả mạo ngữ cảnh/nguồn trong câu hỏi người dùng."""
    cleaned = sanitize_user_query(query)
    cleaned = _DELIM_USER_QUERY.sub("cau-hoi-nguoi-dung", cleaned)
    for pattern in (_SPOOF_CONTEXT_HEADER, _SPOOF_SOURCE_TAG):
        while True:
            updated = pattern.sub("", cleaned)
            if updated == cleaned:
                break
            cleaned = updated
    return cleaned.strip()


def today_line(now: datetime | None = None) -> str:
    """Dòng ngày hôm nay theo giờ Việt Nam, lấy từ đồng hồ server (D7) — model không phải đoán ngày."""
    now = now or datetime.now(VIETNAM_TZ)
    return f"Hôm nay: {WEEKDAYS[now.weekday()]}, {now:%d/%m/%Y} (giờ Việt Nam)."


def build_answer_input(query: str, context: str, today: str | None = None) -> str:
    """Nội dung tin nhắn user gửi model trả lời — một nơi dựng duy nhất, để chuỗi đếm token khớp chuỗi gửi đi."""
    clean_query = _neutralize_prompt_query(query)
    body = (
        f"Câu hỏi:\n<cau_hoi_nguoi_dung>\n{clean_query}\n</cau_hoi_nguoi_dung>\n\n"
        f"Ngữ cảnh truy xuất:\n{context.strip()}"
    )
    return body if today is None else f"{today}\n\n{body}"


def build_answer_messages(
    query: str,
    context: str,
    today: str | None = None,
    *,
    system_instructions: str = "",
) -> list[dict[str, str]]:
    """Dựng cặp message system/user thuần; nội dung system instructions do tầng gọi truyền vào."""
    return [
        {"role": "system", "content": system_instructions},
        {"role": "user", "content": build_answer_input(query, context, today)},
    ]
