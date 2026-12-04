"""Pure message formatting and Vietnam timezone helpers without prompt text."""
import re
from datetime import datetime
from zoneinfo import ZoneInfo

VIETNAM_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
WEEKDAYS = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật")
_INVISIBLE_UNICODE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff\U000e0000-\U000e007f]")


def today_line(now: datetime | None = None) -> str:
    """Dòng ngày hôm nay theo giờ Việt Nam, lấy từ đồng hồ server (D7) — model không phải đoán ngày."""
    now = now or datetime.now(VIETNAM_TZ)
    return f"Hôm nay: {WEEKDAYS[now.weekday()]}, {now:%d/%m/%Y} (giờ Việt Nam)."


def build_answer_input(query: str, context: str, today: str | None = None) -> str:
    """Nội dung tin nhắn user gửi model trả lời — một nơi dựng duy nhất, để chuỗi đếm token khớp chuỗi gửi đi."""
    clean_query = _INVISIBLE_UNICODE.sub("", query or "").strip()
    body = f"Câu hỏi:\n{clean_query}\n\nNgữ cảnh truy xuất:\n{context.strip()}"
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
