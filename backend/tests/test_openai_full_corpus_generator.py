import asyncio
import pytest

from core.settings_loader import load_settings
from core.schema import GenerationError
from llm.generator_openai_full_corpus import (
    AnswerOutput,
    GeneratedText,
    OpenAIFullCorpusGenerator,
)
from llm.full_corpus_prompt import build_answer_messages


def openai_settings() -> dict:
    """Cấu hình thật với `provider` ép về `openai`: file này kiểm ĐƯỜNG OpenAI, không phụ thuộc dòng công tắc đổi model viết đang để gì
    (21/11/2026: lật `provider: bedrock` làm ba ca dưới đỏ dù đường OpenAI không đổi)."""
    settings = load_settings()
    settings["full_corpus_generation"]["provider"] = "openai"
    return settings


def test_structured_outputs_have_one_field():
    assert AnswerOutput(answer="Câu trả lời [1].").model_dump() == {
        "answer": "Câu trả lời [1]."
    }


def test_real_environment_builds_openai_generator(require_openai_key):
    generator = OpenAIFullCorpusGenerator.from_environment(openai_settings())
    assert generator.model == "gpt-6-luna"
    assert generator.timeout == 45
    assert generator.client.max_retries == 0

    # Verify absence of reasoning/temperature/sampling knobs
    model_settings = generator.answer_agent.model_settings
    assert model_settings.max_tokens is None  # User 19/11/2026: không đặt trần token đầu ra (trần gồm cả token suy luận)
    assert model_settings.include_usage is True
    assert model_settings.store is False
    assert model_settings.temperature is None
    assert model_settings.top_p is None
    assert model_settings.reasoning is None
    assert model_settings.verbosity is None

    asyncio.run(generator.aclose())


def test_empty_or_blank_input_rejected_before_network(require_openai_key):
    generator = OpenAIFullCorpusGenerator.from_environment(openai_settings())
    with pytest.raises((ValueError, GenerationError)):
        asyncio.run(generator.generate_answer("", "Ngữ cảnh"))
    with pytest.raises((ValueError, GenerationError)):
        asyncio.run(generator.generate_answer("   ", "Ngữ cảnh"))
    asyncio.run(generator.aclose())


def test_answer_call_sends_exactly_the_messages_counted_for_context(monkeypatch):
    """Chuỗi gửi model (instructions + input) phải đúng là chuỗi FullCorpusContextBuilder đếm token (C-03).
    Không gọi mạng: key giả chỉ để dựng client, bước gọi agent được thay bằng hàm ghi lại."""
    monkeypatch.setenv("OPENAI_API_KEY", "khong-dung-key-that")
    settings = openai_settings()
    # Đoạn dặn "câu về tỉnh khác" (từ tối 23/11/2026 gắn cả đường OpenAI) nối SAU lời dặn trả lời; phép đếm của đường viết không công cụ vẫn đếm
    # lời dặn gốc (như đường Bedrock từ trưa 23/11 — con số ước, không phải trần) ⇒ ca này so chuỗi gốc với công tắc tắt.
    settings["assistant"].update(noi_khac_tu_choi=False, dinh_tuyen_gpt6=False, tro_ly_cau_noi_gpt6=False, noi_dung_dai_gpt6=False)
    generator = OpenAIFullCorpusGenerator.from_environment(settings)
    sent = {}

    async def record(agent, user_prompt, expected_type, call_log=None):
        sent.update(instructions=agent.instructions, input=user_prompt)

    generator._execute_agent = record
    asyncio.run(generator.generate_answer("  Giá vé Đại Nội?  ", "[Nguồn 1]\nTiêu đề: Đại Nội\n"))
    asyncio.run(generator.aclose())
    system, user = build_answer_messages("  Giá vé Đại Nội?  ", "[Nguồn 1]\nTiêu đề: Đại Nội\n")
    assert sent == {"instructions": system["content"], "input": user["content"]}
    assert user["content"] == (
        "Câu hỏi:\n<cau_hoi_nguoi_dung>\nGiá vé Đại Nội?\n</cau_hoi_nguoi_dung>\n\nNgữ cảnh truy xuất:\n[Nguồn 1]\nTiêu đề: Đại Nội"
    )


def test_structured_output_rejects_extra_fields():
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        AnswerOutput.model_validate({"answer": "OK", "extra_field": "disallowed"})


def test_parse_structured_output_accepts_valid():
    from llm.generator_openai_full_corpus import parse_structured_output

    # 1. Pydantic model instance
    assert parse_structured_output(AnswerOutput(answer="Câu trả lời."), AnswerOutput) == "Câu trả lời."

    # 2. Dictionary
    assert parse_structured_output({"answer": "Câu trả lời."}, AnswerOutput) == "Câu trả lời."

    # 3. JSON string
    assert parse_structured_output('{"answer": "Câu trả lời."}', AnswerOutput) == "Câu trả lời."


def test_parse_structured_output_rejects_malformed_and_extra_fields():
    from llm.generator_openai_full_corpus import parse_structured_output

    # 1. Extra fields in dict
    with pytest.raises(GenerationError, match="Invalid structured output dictionary"):
        parse_structured_output({"answer": "OK", "extra": 123}, AnswerOutput)

    # 2. Extra fields in JSON string
    with pytest.raises(GenerationError, match="Invalid structured output JSON string"):
        parse_structured_output('{"answer": "OK", "extra": 123}', AnswerOutput)

    # 3. Missing expected key in dict
    with pytest.raises(GenerationError, match="Invalid structured output dictionary"):
        parse_structured_output({"wrong_key": "OK"}, AnswerOutput)

    # 4. Invalid JSON syntax
    with pytest.raises(GenerationError, match="Invalid structured output JSON string"):
        parse_structured_output("{not valid json}", AnswerOutput)

    # 5. Empty or whitespace content
    with pytest.raises(GenerationError, match="empty structured content"):
        parse_structured_output(AnswerOutput(answer="   "), AnswerOutput)
    with pytest.raises(GenerationError, match="empty structured content"):
        parse_structured_output({"answer": ""}, AnswerOutput)
    with pytest.raises(GenerationError, match="empty structured content"):
        parse_structured_output('{"answer": "   "}', AnswerOutput)

    # 6. Non-dict, non-string, non-model types
    for invalid_val in (None, 123, [1, 2, 3], True):
        with pytest.raises(GenerationError, match="Invalid or missing structured final_output"):
            parse_structured_output(invalid_val, AnswerOutput)


def test_call_log_records_each_llm_call_with_full_price():
    """`CallLog` (plan Phase 9 B0 D5): một mục mỗi lần SDK gọi `on_llm_end`, USD theo giá đủ (`llm.pricing`). Logic thuần — `response`
    dựng tay đúng các thuộc tính hook đọc (`output[].type`, `usage`); đường SDK thật kiểm ở lượt chạy B0 (T-5 b), không phải ở đây."""
    from types import SimpleNamespace

    from llm.generator_openai_full_corpus import CallLog

    usage = SimpleNamespace(
        input_tokens=1000, output_tokens=100,
        input_tokens_details=SimpleNamespace(cached_tokens=200, cache_write_tokens=700),
        output_tokens_details=SimpleNamespace(reasoning_tokens=0),
    )
    log = CallLog()

    async def one_call():
        await log.on_llm_start(None, None, None, [])
        await log.on_llm_end(None, None, SimpleNamespace(output=[SimpleNamespace(type="message")], usage=usage))

    asyncio.run(one_call())
    asyncio.run(one_call())
    assert len(log.calls) == 2
    call = log.calls[0]
    assert set(call) == {"kind", "ms", "usd", "input_tokens", "output_tokens", "reasoning_tokens", "cached_tokens", "cache_write_tokens"}
    assert call["kind"] == ["message"] and call["ms"] >= 0
    # 100 thường × 0,10 + 700 ghi đệm × 0,125 + 200 đọc đệm × 0,01 + 100 ra × 0,50 (USD / 1M)
    assert call["usd"] == pytest.approx(149.5e-6, abs=1e-12)
    assert (call["cached_tokens"], call["cache_write_tokens"], call["reasoning_tokens"]) == (200, 700, 0)


def test_khong_loi_goi_model_nao_dat_tran_token_dau_ra():
    """User 19/11/2026: bỏ trần token đầu ra ở MỌI lời gọi model của trợ lý (trả lời, định tuyến, lịch, hiểu ý sửa, mục web, nhận ảnh). Trần gồm cả
    token suy luận — log tới 19/11 có lời gọi định tuyến 512 / 512 token suy luận, không còn chữ đầu ra. Rào còn lại: hạn giờ + trần số vòng công cụ."""
    from agents import Agent
    from openai import AsyncOpenAI

    from llm import image_recognition

    g = OpenAIFullCorpusGenerator(client=AsyncOpenAI(api_key="x", base_url="http://127.0.0.1:9"), model="gpt-6-luna")
    agents = [a for a in vars(g).values() if isinstance(a, Agent)]
    agents += [a for d in vars(g).values() if isinstance(d, dict) for a in d.values() if isinstance(a, Agent)]
    agents.append(image_recognition.tao_agent(g, [{"id": "a", "ten": "A"}]))
    assert len(agents) >= 7, [a.name for a in agents]
    assert [a.name for a in agents if a.model_settings.max_tokens is not None] == []
