"""Citation validation, sentence-level citation check (`CIT_CAU`), and cited-source mapping."""
import re
import unicodedata
from collections.abc import Sequence

from core.schema import CitationIntegrityError
from retrieval.full_corpus_context import PackedSource

from llm.full_corpus_prompt import CAU_Y_THIEU, INSUFFICIENT_ANSWER, OUT_OF_SCOPE_ANSWER

# Context gắn nhãn mỗi nguồn là "[Nguồn n]" nên model đôi khi trích đúng dạng đó thay vì "[n]";
# hai dạng cùng nghĩa (C-09, rà code 25/10).
CITATION_PATTERN = re.compile(r"\[\s*(?:nguồn\s*)?(\d+)\s*\]", re.IGNORECASE)
_GROUPED_CITATION_RE = re.compile(
    r"\[\s*(?:nguồn\s*)?(\d+(?:\s*(?:,|[-–])\s*(?:nguồn\s*)?\d+)+)\s*\]",
    re.IGNORECASE,
)
_LEADING_CITS_RE = re.compile(r"^((?:\[\s*(?:nguồn\s*)?\d+\s*\]\s*)+)", re.IGNORECASE)
_WEATHER_BLOCK_RE = re.compile(
    r"\n*\*\*Dự báo thời tiết Huế\*\*.*?(?=\n\n(?:Với bão, lũ, ngập:|Mình chỉ có dự báo 7 ngày tới)|$)",
    re.DOTALL,
)
_SYSTEM_LINE_PREFIXES = (
    "Với bão, lũ, ngập:",
    "Mình chỉ có dự báo 7 ngày tới",
    "Mình không theo dõi được tin bão / lũ hiện tại — dưới đây là thông tin chung từ tài liệu.",
    "Dưới đây là dự báo thời tiết Huế cho thời gian bạn hỏi",
    "Dưới đây là dự báo thời tiết Huế",
)
# Khớp `itinerary_lodging.NHAN` (không import `itinerary_lodging` để giữ sạch biên `test_boundaries.py`).
_LODGING_LABEL_SENTENCE = (
    r"(?:"
    r"Gợi ý theo vị trí và hạng sao\.\s*Hãy xem giá và phòng còn trống trên trang đặt phòng\."
    r"|Gợi ý theo vị trí và hạng sao\."
    r"|Hãy xem giá và phòng còn trống trên trang đặt phòng\."
    r")"
)
_LODGING_LABEL_HEAD_RE = re.compile(
    rf"^\s*[-*•_]*\s*[*_]*{_LODGING_LABEL_SENTENCE}[*_]*(?=\s|$)\s*"
)
_LODGING_LABEL_TAIL_RE = re.compile(
    rf"(?:^|\s+)[*_]*{_LODGING_LABEL_SENTENCE}[*_]*\s*$"
)
_ABBREV_PATTERNS = (
    r"\bvd\.", r"\bv\.v\.", r"\bTP\.", r"\bT\.P\.", r"\bTX\.", r"\bTT\.",
    r"\bQ\.", r"\bP\.", r"\bĐ\.", r"\bTh\.S\.", r"\bTS\.", r"\bGS\.",
    r"\bPGS\.", r"\bBS\.", r"\bKTS\.", r"\bStt\.", r"\bSTT\.", r"\btr\.",
    r"\bMr\.", r"\bMrs\.", r"\bMs\.", r"\bDr\.", r"\betc\.", r"\be\.g\.",
    r"\bi\.e\.", r"\bkm\.", r"\btr\.đ", r"\bTAN\.",
)
_ABBREV_RE = re.compile(r"(" + "|".join(_ABBREV_PATTERNS) + r")(?=\s|$)", re.IGNORECASE)
_LIST_NUM_RE = re.compile(r"^(\s*\d+)\.\s+")
_DOT_TOKEN = "\uE000"
_SHORT_VERDICTS = {
    "có.", "không.", "chưa.", "được.", "không được.", "có thể.",
    "không hẳn.", "không hoàn toàn.", "không phải suốt cả triều nguyễn.",
    "không phải tuyệt đối.", "không thể nói là chắc chắn mỗi tối.",
}


def _expand_grouped_match(match: re.Match[str]) -> str:
    body = re.sub(r"nguồn\s*", "", match.group(1), flags=re.IGNORECASE)
    ids: list[int] = []
    for part in body.split(","):
        part = part.strip()
        range_m = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", part)
        if range_m:
            start, end = int(range_m.group(1)), int(range_m.group(2))
            if 1 <= start <= end <= 200 and end - start <= 20:
                ids.extend(range(start, end + 1))
            else:
                return match.group(0)
        elif part.isdigit():
            ids.append(int(part))
        else:
            return match.group(0)
    return "".join(f"[{idx}]" for idx in ids) if ids else match.group(0)


def expand_grouped_citations(answer: str) -> str:
    """Tách mã trích dẫn gộp kiểu `[1, 2]` hoặc `[1-3]` thành `[1][2]`, `[1][2][3]`."""
    return _GROUPED_CITATION_RE.sub(_expand_grouped_match, answer or "")


def normalize_citations(answer: str) -> str:
    """Đưa mọi citation về dạng "[n]" — dạng UI tách thành link."""
    return CITATION_PATTERN.sub(r"[\1]", expand_grouped_citations(answer))


def select_cited_sources(
    answer: str, sources: Sequence[PackedSource]
) -> tuple[PackedSource, ...]:
    normalized = expand_grouped_citations(answer)
    markers = [int(value) for value in CITATION_PATTERN.findall(normalized)]
    if INSUFFICIENT_ANSWER in normalized:
        if markers:
            raise CitationIntegrityError("Fallback answer must not contain citations")
        if normalized.strip() == INSUFFICIENT_ANSWER:
            return ()
    if not markers:
        raise CitationIntegrityError("Grounded answer has no citation")
    by_id = {source.id: source for source in sources}
    unknown = sorted(set(markers) - set(by_id))
    if unknown:
        raise CitationIntegrityError(f"Unknown citation IDs: {unknown}")
    return tuple(by_id[source_id] for source_id in sorted(set(markers)))


def _strip_lodging_labels(line: str) -> str:
    s = line
    while True:
        trimmed = _LODGING_LABEL_TAIL_RE.sub("", _LODGING_LABEL_HEAD_RE.sub("", s))
        if trimmed == s:
            return s
        s = trimmed


def _strip_system_blocks(text: str) -> str:
    t = unicodedata.normalize("NFC", text or "").strip()
    t = _WEATHER_BLOCK_RE.sub("", t)
    lines: list[str] = []
    for line in t.splitlines():
        if any(line.strip().startswith(prefix) for prefix in _SYSTEM_LINE_PREFIXES):
            continue
        stripped = _strip_lodging_labels(line)
        if stripped.strip():
            lines.append(stripped)
    return "\n".join(lines).strip()


def _is_skip_line(line: str) -> tuple[bool, str | None]:
    s = line.strip()
    if not s:
        return True, "blank"
    if s.startswith(CAU_Y_THIEU):
        return True, "cau_y_thieu"
    if s == INSUFFICIENT_ANSWER or s == OUT_OF_SCOPE_ANSWER:
        return True, "fixed_refusal"
    if re.match(r"^#{1,6}\s+", s):
        return True, "markdown_heading"
    if re.match(r"^[-*_]{3,}$", s):
        return True, "hr"
    if s.startswith("|") and s.endswith("|") and re.match(r"^\|[\s:\-\|]+\|$", s):
        return True, "md_table_sep"
    s_no_bold = re.sub(r"^\s*[-*•]\s*", "", s).replace("**", "").strip()
    if s_no_bold.endswith(":") and len(s_no_bold) <= 90 and not CITATION_PATTERN.search(s_no_bold):
        return True, "heading_colon"
    if s.startswith("**") and s.endswith("**") and len(s) <= 85 and "." not in s and not re.search(r"\d", s):
        return True, "bold_heading"
    return False, None


def _protect_dots(line: str) -> str:
    s = re.sub(r"(?<=\d)\.(?=\d)", _DOT_TOKEN, line)
    s = s.replace("...", _DOT_TOKEN * 3)
    s = _LIST_NUM_RE.sub(lambda m: m.group(1) + _DOT_TOKEN + " ", s)
    s = _ABBREV_RE.sub(lambda m: m.group(1).replace(".", _DOT_TOKEN), s)
    s = re.sub(
        r"(\b[a-z0-9-]+)\.(vn|com|net|org|gov|edu|io)\b",
        lambda m: f"{m.group(1)}{_DOT_TOKEN}{m.group(2)}",
        s,
        flags=re.IGNORECASE,
    )
    return s


def split_sentences_vi(text: str) -> list[dict]:
    """Tách văn bản tiếng Việt thành các đơn vị câu cần kiểm citation (bỏ qua tiêu đề, dòng thiếu, khối hệ thống)."""
    cleaned = _strip_system_blocks(expand_grouped_citations(text))
    if not cleaned:
        return []
    units: list[dict] = []
    for li, raw_line in enumerate(cleaned.splitlines()):
        skip, _ = _is_skip_line(raw_line)
        if skip:
            continue
        protected = _protect_dots(raw_line.strip())
        parts = re.split(r"(?<=[.!?…])\s+(?=(?:[\"\'\(\[\-\*•\d]|[^\W\d_]))", protected)
        merged: list[str] = []
        for p in parts:
            p_restored = p.replace(_DOT_TOKEN, ".").strip()
            if not p_restored:
                continue
            m_lead = _LEADING_CITS_RE.match(p_restored)
            if merged and m_lead:
                lead_cits = m_lead.group(1).strip()
                rest = p_restored[m_lead.end():].strip()
                merged[-1] = f"{merged[-1]} {lead_cits}".strip()
                if rest and not re.fullmatch(r"[.!?]+", rest):
                    merged.append(rest)
                elif rest and re.fullmatch(r"[.!?]+", rest):
                    merged[-1] = f"{merged[-1]}{rest}"
            else:
                merged.append(p_restored)
        for idx_in_line, sent in enumerate(merged):
            cits = [int(m.group(1)) for m in CITATION_PATTERN.finditer(sent)]
            units.append({
                "line_idx": li,
                "sent_idx": idx_in_line,
                "line_total": len(merged),
                "text": sent,
                "citations": cits,
            })
    return units


def _is_short_verdict_before_cited(u: dict, all_units: list[dict], pos: int) -> bool:
    """Câu chốt ngắn mở đầu ('Có.', 'Không.', 'Chưa.', 'Không hẳn.') ngay trước câu có [n] cùng dòng."""
    t_norm = unicodedata.normalize("NFC", u["text"]).strip().casefold()
    words = re.findall(r"\w+", t_norm)
    is_verdict = (t_norm in _SHORT_VERDICTS) or (len(words) <= 3 and not re.search(r"\d", t_norm))
    if not is_verdict or pos + 1 >= len(all_units):
        return False
    nxt = all_units[pos + 1]
    return nxt["line_idx"] == u["line_idx"] and bool(nxt["citations"])


def _is_non_factual_meta(sent: str) -> bool:
    s = sent.strip()
    if s.endswith("?") and not re.search(r"\d", s) and len(s) <= 100:
        return True
    lower = s.casefold()
    meta_prefixes = (
        "nếu bạn muốn", "bạn có thể hỏi thêm", "bạn muốn biết thêm",
        "tư liệu chưa có", "hiện tư liệu chưa", "nguồn tư liệu chưa",
        "trong tư liệu hiện có không nêu",
        "mình không thể đặt", "mình không đặt", "mình chưa đặt",
        "mình không thể gọi", "mình không gọi", "mình chưa gọi",
        "mình không làm thay", "tôi không thể đặt", "tôi không thể gọi",
        "trợ lý không thể",
    )
    return any(lower.startswith(p) for p in meta_prefixes) and not re.search(r"\d", s)


_PERSONAL_ACK_RE = re.compile(
    r"^(?:(?:vâng|dạ|ok|được(?:\s+ạ|\s+rồi)?)[,!\s]+)?"
    r"(?:mình\s+(?:đã\s+)?(?:ghi\s+nhận|lưu\s+ý|cập\s+nhật)|"
    r"đã\s+(?:ghi\s+nhận|lưu\s+ý|cập\s+nhật))\b",
    re.I,
)
_PERSONAL_ACK_FACTUAL_RE = re.compile(
    r"(?<!\w)(?:giá\s+vé|mở\s+cửa|đóng\s+cửa|địa\s+chỉ|đồng\b|vnđ\b|vnd\b)"
    r"|\d+(?:[.,]\d+)?\s*(?:đ\b|₫|vnđ\b|vnd\b|km\b|h\d{2}\b)"
    r"|\b\d{1,2}h\b|\b\d{1,2}:\d{2}\b",
    re.I,
)


def _is_opening_personal_ack(u: dict, all_units: list[dict], pos: int) -> bool:
    """Miễn trừ hẹp câu mở đầu xác nhận lời dặn cá nhân khi còn >= 1 câu khác có `[n]` và không nêu dữ kiện."""
    if pos != 0:
        return False
    s = unicodedata.normalize("NFC", u["text"]).strip()
    if not s or len(s) > 220 or not _PERSONAL_ACK_RE.match(s) or _PERSONAL_ACK_FACTUAL_RE.search(s):
        return False
    return any(other["citations"] for idx, other in enumerate(all_units) if idx != pos)


def check_sentence_citations(answer: str, *, exempt_short_verdict: bool = True, exempt_meta: bool = True) -> dict:
    """Kiểm từng câu trong `answer` xem có ít nhất 1 mã `[n]` không (`verdict_meta_exempt`)."""
    units = split_sentences_vi(answer)
    missing = []
    exempted = []
    for i, u in enumerate(units):
        if u["citations"]:
            continue
        if exempt_short_verdict and _is_short_verdict_before_cited(u, units, i):
            exempted.append({"reason": "short_verdict", **u})
            continue
        if exempt_meta and _is_non_factual_meta(u["text"]):
            exempted.append({"reason": "meta", **u})
            continue
        if exempt_meta and _is_opening_personal_ack(u, units, i):
            exempted.append({"reason": "personal_ack", **u})
            continue
        missing.append(u)
    return {
        "passed": len(missing) == 0,
        "total_sentences": len(units),
        "missing_count": len(missing),
        "missing_sentences": missing,
        "exempted": exempted,
    }


# ---------- CiteFix tất định (< 5ms, 0 USD) & SentenceStreamBuffer (Nhịp 2 — Hạng #5) ----------

_CITEFIX_STOPWORDS = frozenset({
    "là", "của", "và", "ở", "tại", "có", "được", "cho", "từ", "với", "các",
    "một", "những", "này", "đó", "khi", "thì", "để", "đến", "tới", "đi", "ra",
    "vào", "sẽ", "đã", "đang", "không", "hoặc", "hay", "nhưng", "vì", "nên",
    "theo", "về", "như", "rất", "hơn", "nhất", "bạn", "mình", "huế", "tỉnh",
    "thành", "phố", "nơi", "cũng", "còn", "nếu", "mà", "đều", "lại", "nhiều",
    "khoảng", "gồm", "gọi", "thường", "trên", "dưới", "trong", "ngoài", "sau",
    "trước", "giữa", "bên", "qua", "lên", "xuống", "rồi", "vẫn", "chỉ", "hầu",
})
_CITEFIX_WORD_RE = re.compile(r"\w+", re.UNICODE)
_CITEFIX_NUM_RE = re.compile(r"\d+(?:[.,:/]\d+)*")
_CITEFIX_TRAIL_PUNCT_RE = re.compile(r"([.!?…]+)(\s*)$")
_SENT_BOUNDARY_RE = re.compile(r"(?<=[.!?…])\s+(?=(?:[\"\'\(\[\-\*•\d]|[^\W\d_]))")


def _citefix_tokens(text: str) -> tuple[frozenset[str], frozenset[str]]:
    """Tách tập từ nội dung (bỏ stopword) và tập số để so khớp nhanh nguồn `[n]`."""
    norm = unicodedata.normalize("NFC", text or "").casefold()
    words = {w for w in _CITEFIX_WORD_RE.findall(norm) if len(w) >= 2 and w not in _CITEFIX_STOPWORDS}
    nums = frozenset(_CITEFIX_NUM_RE.findall(norm))
    return frozenset(words), nums


def _source_text_blob(src) -> tuple[str, str]:
    """Trả `(title_text, body_text)` của một `PackedSource` (hoặc dict/object tương đương)."""
    title = getattr(src, "title", "") or ""
    headings = " ".join(getattr(src, "heading_path", ()) or ())
    excerpts = " ".join(getattr(src, "excerpts", ()) or ())
    return f"{title} {headings}", f"{title} {headings} {excerpts}"


def _best_source_for_sentence(sent: str, sources: Sequence, *, min_score: float = 0.28) -> tuple[int | None, float]:
    """Tìm nguồn `[id]` khớp cao nhất với `sent` dựa trên tỷ lệ trùng từ nội dung + tiêu đề + số."""
    s_words, s_nums = _citefix_tokens(sent)
    if not s_words and not s_nums:
        return None, 0.0
    best_id: int | None = None
    best_score = 0.0
    for idx, src in enumerate(sources, start=1):
        src_id = int(getattr(src, "id", idx))
        title_txt, body_txt = _source_text_blob(src)
        b_words, b_nums = _citefix_tokens(body_txt)
        if not b_words and not b_nums:
            continue
        t_words, _ = _citefix_tokens(title_txt)
        word_hits = len(s_words & b_words)
        title_hits = len(s_words & t_words)
        num_hits = len(s_nums & b_nums)
        # Yêu cầu tối thiểu 2 từ nội dung trùng, hoặc 1 số/từ tiêu đề + 1 từ nội dung
        if word_hits < 2 and not (word_hits >= 1 and (num_hits >= 1 or title_hits >= 1)):
            continue
        base = word_hits / max(1, len(s_words))
        title_bonus = 0.12 * min(title_hits, 2)
        num_bonus = 0.20 * (num_hits / max(1, len(s_nums))) if s_nums else 0.0
        # Phạt nhẹ nếu câu có con số cụ thể nhưng nguồn hoàn toàn không có số nào trùng
        num_penalty = 0.18 if (s_nums and num_hits == 0) else 0.0
        score = base + title_bonus + num_bonus - num_penalty
        if score > best_score:
            best_score = score
            best_id = src_id
    if best_id is None or best_score < min_score:
        return None, best_score
    return best_id, best_score


def _attach_citation(sent: str, src_id: int) -> str:
    """Chèn `[src_id]` ngay trước dấu chấm câu cuối (giữ nguyên khoảng trắng cuối nếu có)."""
    m = _CITEFIX_TRAIL_PUNCT_RE.search(sent)
    if m:
        head = sent[:m.start()].rstrip()
        return f"{head} [{src_id}]{m.group(1)}{m.group(2)}"
    stripped = sent.rstrip()
    trail_ws = sent[len(stripped):]
    return f"{stripped} [{src_id}]{trail_ws}"


def citefix_sentence(sent: str, sources: Sequence, *, min_score: float = 0.28) -> tuple[str, int | None]:
    """Vá tất định một câu thiếu `[n]` trong `< 1ms` (dùng trong `SentenceStreamBuffer`).

    Trả `(cau_da_xu_ly, src_id_da_gan_hoac_None)`. Không đụng câu từ chối, tiêu đề, câu đã có `[n]`, hoặc câu meta.
    """
    if not sent or not sources:
        return sent, None
    stripped = sent.strip()
    if not stripped or stripped in (INSUFFICIENT_ANSWER, OUT_OF_SCOPE_ANSWER):
        return sent, None
    if CITATION_PATTERN.search(stripped):
        return sent, None
    skip, _ = _is_skip_line(stripped)
    if skip or _is_non_factual_meta(stripped):
        return sent, None
    if stripped.casefold() in _SHORT_VERDICTS:
        return sent, None
    src_id, _ = _best_source_for_sentence(stripped, sources, min_score=min_score)
    if src_id is None:
        return sent, None
    return _attach_citation(sent, src_id), src_id


def citefix_answer(
    answer: str,
    sources: Sequence,
    *,
    min_score: float = 0.28,
    drop_unsupported: bool = False,
) -> dict:
    """Vá tất định toàn bộ câu thiếu `[n]` trong `answer` bằng so khớp `sources` (`< 5ms`, `0 USD`)."""
    if not answer or not sources:
        return {"text": answer, "fixed_count": 0, "dropped_count": 0, "changed": False, "details": []}
    cc = check_sentence_citations(answer)
    if cc["passed"]:
        return {"text": answer, "fixed_count": 0, "dropped_count": 0, "changed": False, "details": []}
    updated = answer
    fixed_count = 0
    dropped_count = 0
    details: list[dict] = []
    has_cited_anchor = cc["total_sentences"] > cc["missing_count"]
    for u in cc["missing_sentences"]:
        sent_text = u["text"]
        if sent_text not in updated:
            continue
        src_id, score = _best_source_for_sentence(sent_text, sources, min_score=min_score)
        if src_id is not None:
            patched = _attach_citation(sent_text, src_id)
            updated = updated.replace(sent_text, patched, 1)
            fixed_count += 1
            details.append({"action": "attach", "source_id": src_id, "score": round(score, 3)})
        elif drop_unsupported and has_cited_anchor:
            # Chỉ cắt câu không có căn cứ khi bài vẫn còn ít nhất 1 câu có trích dẫn
            updated = re.sub(r"[ \t]*" + re.escape(sent_text) + r"[ \t]*", " ", updated, count=1)
            updated = re.sub(r" {2,}", " ", updated).strip()
            dropped_count += 1
            details.append({"action": "drop", "source_id": None, "score": round(score, 3)})
    return {
        "text": updated,
        "fixed_count": fixed_count,
        "dropped_count": dropped_count,
        "changed": (fixed_count > 0 or dropped_count > 0),
        "details": details,
    }


class SentenceStreamBuffer:
    """Bộ đệm cửa sổ 1 câu cho SSE streaming: giữ chữ tới hết câu, chạy `citefix_sentence` rồi mới phát `delta`.

    Giúp xóa sự kiện `thay_chu` giật màn hình khi câu chỉ quên gắn `[n]` mà vẫn giữ `TTFT` tăng tối thiểu (`~1 câu`).
    """

    def __init__(self, *, max_chars: int = 420, min_score: float = 0.28) -> None:
        self._buf = ""
        self._max_chars = max_chars
        self._min_score = min_score
        self.fixed_count = 0
        self.has_citation = False

    def _emit_unit(self, chunk: str, sources: Sequence) -> str:
        if not chunk:
            return chunk
        if CITATION_PATTERN.search(chunk):
            self.has_citation = True
            return chunk
        # An toàn: chỉ vá câu thiếu `[n]` khi lượt này ĐÃ có ít nhất 1 trích dẫn hợp lệ
        # (không bao giờ biến một lượt 0 trích dẫn hoàn toàn thành lượt có trích dẫn).
        if not sources or not self.has_citation:
            return chunk
        patched, src_id = citefix_sentence(chunk, sources, min_score=self._min_score)
        if src_id is not None:
            self.fixed_count += 1
        return patched

    def feed(self, delta: str, sources: Sequence = ()) -> list[str]:
        if not delta:
            return []
        self._buf += delta
        ready: list[str] = []
        # 1) Tách theo dòng mới trước (markdown bullet / heading / paragraph)
        while "\n" in self._buf:
            idx = self._buf.index("\n") + 1
            line = self._buf[:idx]
            self._buf = self._buf[idx:]
            ready.append(self._emit_unit(line, sources))
        # 2) Trong dòng hiện tại, tách khi gặp ranh giới câu tiếng Việt an toàn
        while self._buf:
            protected = _protect_dots(self._buf)
            m = _SENT_BOUNDARY_RE.search(protected)
            if not m:
                break
            cut = m.end()
            # Bảo vệ trường hợp `[1]` nằm ngay sau dấu chấm câu (đợi xem token kế có phải `[n]` không)
            tail = self._buf[cut:]
            if tail.startswith("["):
                break
            sent = self._buf[:cut]
            self._buf = tail
            ready.append(self._emit_unit(sent, sources))
        # 3) Chốt chống treo stream nếu dòng quá dài không dấu chấm
        if len(self._buf) >= self._max_chars:
            sp = self._buf.rfind(" ", 0, self._max_chars)
            cut = sp + 1 if sp > 0 else self._max_chars
            ready.append(self._buf[:cut])
            self._buf = self._buf[cut:]
        return ready

    def flush(self, sources: Sequence = ()) -> str:
        if not self._buf:
            return ""
        tail = self._buf
        self._buf = ""
        return self._emit_unit(tail, sources)
