"""Evidence-only token packing for Phase 6 full-corpus generation."""
from dataclasses import dataclass
from typing import Any, Sequence

from core.prompt_messages import build_answer_messages
from core.schema import RetrievedDocument


# B3 D5 (plan B3 bản 2, review C142 m-1): phần đệm API của đường trợ lý có công cụ mà phép đếm tin nhắn không thấy (schema công cụ +
# schema đầu ra + khuôn mục). Ước từ pilot B2b (`data/phase_9/b2_chay/pilot/b2b10.jsonl`, 10 câu): token thật − số đếm cũ = 194 ở 1 mục,
# ~268 ở 3 mục, ~338 ở 5 mục ⇒ ≈ 158 cố định + 36 / mục. Pilot B3 (có lịch sử) ước lại — giá trị và nguồn ghi ở report B136.
# Số đo thực tế 9 công cụ hiện hành trước khi nén `$defs/$ref` ở Nhịp 2 (`2A`): ~8.325 tokens.
TOOL_PATH_OVERHEAD = 8325
ITEM_OVERHEAD = 36
# B5 (plan B5 bản 7 D16): lược đồ + mô tả công cụ thứ hai `lich_trinh` gửi kèm **mọi** lượt trợ lý khi cờ `lich_trinh` bật — phép đếm không
# thấy. Đo ở pilot B160 (`data/phase_9/b5/pilot/thuong2.jsonl`, cờ bật): lượt **không gọi công cụ nào** ⇒ token thật − số đếm = 359 (như B4 B153
# đo 185 cho `hoi_lai`); lượt có một `tim_kho` 345. (B4 `HOI_LAI_TOOL_OVERHEAD` đã gỡ cùng công cụ `hoi_lai` — review C183 m-2.)
LICH_TRINH_TOOL_OVERHEAD = 359


@dataclass(frozen=True)
class PackedSource:
    id: int
    title: str
    heading_path: tuple[str, ...]
    excerpts: tuple[str, ...]
    source: str = ""  # đường dẫn file của đoạn (payload `source`) — chỉ code dùng (H4c, Phase 9 B1 D8); không vào chữ ngữ cảnh


@dataclass(frozen=True)
class PackedContext:
    text: str
    sources: tuple[PackedSource, ...]
    input_tokens: int
    document_ids: tuple[str, ...] = ()  # chunk_id của các đoạn đã vào ngữ cảnh — để lần tìm sau bỏ trùng (Phase 9 B2 D5)


class FullCorpusContextBuilder:
    def __init__(
        self,
        tokenizer: Any,
        *,
        max_documents: int = 5,
        default_instructions: str = "",
    ) -> None:
        self._tokenizer = tokenizer
        self._max_documents = max_documents
        self._default_instructions = default_instructions

    def _token_count(self, query: str, context: str, today: str | None = None, instructions: str | None = None,
                     history=(), n_tool_items: int = 0, extra_tool_tokens: int = 0) -> int:
        """Token phần vào của lần gọi trả lời. Khi `instructions` là None, dùng `self._default_instructions` (mặc định `""`;
        nơi gọi đường sinh một lần truyền `ANSWER_SYSTEM_INSTRUCTIONS` qua `default_instructions` để khớp phép đếm B1).
        Đường trợ lý có công cụ (B2 / B3 D5): đếm bằng `instructions`, cộng lịch sử và phần đệm API theo số mục gửi đi."""
        system_prompt = instructions if instructions is not None else self._default_instructions
        messages = build_answer_messages(query, context, today, system_instructions=system_prompt)
        history_messages = [{"role": "user", "content": q} for q, _ in history] + [{"role": "assistant", "content": a} for _, a in history if a]
        messages = [messages[0], *history_messages, *messages[1:]]
        num_tokens = 3
        for message in messages:
            num_tokens += 3
            for key, value in message.items():
                num_tokens += len(self._tokenizer.encode(value))
        if instructions is not None:
            num_tokens += TOOL_PATH_OVERHEAD + ITEM_OVERHEAD * (len(messages) - 1 + n_tool_items) + extra_tool_tokens
        return num_tokens

    @staticmethod
    def format_source(document: RetrievedDocument, number: int) -> PackedSource | None:
        metadata = document.metadata
        raw_parts = metadata.get("evidence_parts") or []
        excerpts = tuple(
            part["text"].strip()
            for part in raw_parts
            if isinstance(part, dict)
            and isinstance(part.get("text"), str)
            and part["text"].strip()
        )
        if not excerpts:
            return None
        heading = metadata.get("heading_path") or []
        return PackedSource(
            id=number,
            title=str(metadata.get("title") or ""),
            heading_path=tuple(str(item) for item in heading),
            excerpts=excerpts,
            source=str(metadata.get("source") or ""),
        )

    @staticmethod
    def format_block(source: PackedSource) -> str:
        section = " > ".join(source.heading_path)
        evidence = "\n".join(f"- {text}" for text in source.excerpts)
        return (
            f"[Nguồn {source.id}]\n"
            f"Tiêu đề: {source.title}\n"
            f"Mục: {section}\n"
            f"Bằng chứng:\n{evidence}"
        )

    _source = format_source
    _block = format_block

    def build(
        self, query: str, documents: Sequence[RetrievedDocument], today: str | None = None, *,
        first_id: int = 1, prior_context: str = "", skip_ids: frozenset[str] = frozenset(), instructions: str | None = None,
        history=(), n_tool_items: int = 0, extra_tool_tokens: int = 0, max_documents: int | None = None,
    ) -> PackedContext:
        """`today`: dòng ngày sẽ đứng đầu tin nhắn gửi model (B1 D7) — đếm cùng một chuỗi với chuỗi gửi đi.
        Lần tìm thêm trong một lượt (Phase 9 B2 D5): đánh số từ `first_id`, bỏ đoạn `skip_ids` đã có; `prior_context` (ngữ cảnh các lần trước),
        `instructions`, `history`… chỉ để ĐẾM `input_tokens` (số báo trong log). KHÔNG còn ngân sách token (User 19/11/2026: bỏ rào 16.384 —
        chưa lần nào chạm, đầu vào lớn nhất từng ghi 6.233 token): mọi đoạn tìm được, tới trần SỐ ĐOẠN, đều vào ngữ cảnh nguyên vẹn; vượt cửa sổ
        thật của model thì lời gọi model lỗi như mọi lỗi sinh. `max_documents`: trần số đoạn của RIÊNG lần
        dựng này (lịch "Lên kế hoạch" bản 2: một đoạn mỗi điểm); None ⇒ trần của settings."""
        blocks: list[str] = []
        sources: list[PackedSource] = []
        ids: list[str] = []

        def counted(new_text: str) -> int:
            context = "\n\n".join(part for part in (prior_context, new_text) if part)
            return self._token_count(query, context, today, instructions, history, n_tool_items, extra_tool_tokens)

        input_tokens = counted("")
        for document in documents:
            if len(sources) >= (self._max_documents if max_documents is None else max_documents):
                break
            if document.id in skip_ids:
                continue
            source = self.format_source(document, first_id + len(sources))
            if source is None:
                continue
            block = self.format_block(source)
            candidate_text = "\n\n".join([*blocks, block])
            candidate_tokens = counted(candidate_text)
            blocks.append(block)
            sources.append(source)
            ids.append(document.id)
            input_tokens = candidate_tokens
        return PackedContext("\n\n".join(blocks), tuple(sources), input_tokens, tuple(ids))
