"""Bóc chữ trả lời từ luồng JSON `{"answer": "…"}` đang stream (spec streaming §4.3 bước 2–3)."""
import json
import re

from llm.citations import normalize_citations

ANSWER_PREFIX = re.compile(r'^\s*\{\s*"answer"\s*:\s*"')
PARTIAL_ESCAPE = re.compile(r"(\\+)(u[0-9a-fA-F]{0,3})?$")
OPEN_CITATION_TAIL = re.compile(r"\[\s*(?:n|ng|ngu|nguồ|(?:nguồn\s*)?(?:\d+\s*)?)", re.IGNORECASE)


def decode_partial_string(raw: str) -> tuple[str, bool]:
    """Phần thân chuỗi JSON đang stream ⇒ (chữ đã giải mã, chuỗi đã đóng chưa)."""
    escaped, end = False, None
    for index, char in enumerate(raw):
        if escaped:
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == '"':
            end = index
            break
    body = raw if end is None else raw[:end]
    partial = PARTIAL_ESCAPE.search(body)
    if end is None and partial and len(partial.group(1)) % 2 == 1:
        body = body[: partial.start(1) + len(partial.group(1)) - 1]
    text = json.loads(f'"{body}"')
    if end is None and text and "\ud800" <= text[-1] <= "\udbff":
        # Ký tự ngoài BMP tách giữa cặp surrogate ⇒ chờ nửa sau để UTF-8 hợp lệ.
        text = text[:-1]
    return text, end is not None


def displayable_prefix(answer: str, closed: bool) -> str:
    """Phần chữ hiện được ngay: giữ lại đuôi `[…` có thể còn thành citation."""
    if closed:
        return answer
    start = answer.rfind("[")
    if start != -1 and "]" not in answer[start:] and OPEN_CITATION_TAIL.fullmatch(answer[start:]):
        return answer[:start]
    return answer


class AnswerTextStream:
    """Nhận lần lượt mảnh `response.output_text.delta`, trả phần chữ mới hiện được (đã chuẩn hóa citation)."""

    def __init__(self) -> None:
        self.raw = ""
        self.shown = ""

    def feed(self, delta: str) -> str:
        self.raw += delta
        prefix = ANSWER_PREFIX.match(self.raw)
        if prefix is None:
            return ""
        answer, closed = decode_partial_string(self.raw[prefix.end() :])
        visible = normalize_citations(displayable_prefix(answer, closed))
        new_text = visible[len(self.shown) :]
        self.shown = visible
        return new_text
