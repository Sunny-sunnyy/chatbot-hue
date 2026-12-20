"""Telemetry hooks, token/cache aggregation, history formatting, and RunConfig."""

import dataclasses
import time
from typing import Any

from agents import RunConfig, RunHooks

from llm.full_corpus_prompt import INSUFFICIENT_ANSWER
from llm.generation.schemas import AnswerOutput, GeneratedText, parse_structured_output
from llm.pricing import cost_usd


def input_cache_tokens(usage: Any) -> tuple[int | None, int | None]:
    """Return `(cached_tokens, cache_write_tokens)` from SDK usage, or `(None, None)` if absent."""
    details = getattr(usage, "input_tokens_details", None)
    if details is None:
        return None, None
    return getattr(details, "cached_tokens", None), getattr(details, "cache_write_tokens", None)


def cat_gon(text: Any, max_len: int = 240) -> str:
    """Collapse whitespace and truncate long debug strings."""
    s = " ".join(str(text or "").split())
    return s if len(s) <= max_len else s[: max_len - 1] + "…"


def _item_to_dict(item: Any) -> dict:
    if isinstance(item, dict):
        return item
    if hasattr(item, "model_dump"):
        return item.model_dump()
    if hasattr(item, "__dict__"):
        return vars(item)
    return {"text": str(item)}


def _extract_content_text(content: Any) -> Any:
    if isinstance(content, list):
        return " ".join(str(p.get("text") if isinstance(p, dict) else getattr(p, "text", p)) for p in content)
    return content


def _summarize_input_item(item: Any) -> str:
    d = _item_to_dict(item)
    loai = d.get("type") or d.get("role") or "item"
    if loai == "function_call_output":
        return f"[tool_out] {cat_gon(d.get('output'), 180)}"
    if loai == "function_call":
        return f"[tool_call] {d.get('name', '?')}({cat_gon(d.get('arguments'), 120)})"
    content = _extract_content_text(d.get("content"))
    return f"[{loai}] {cat_gon(content if content is not None else d.get('text'), 220)}"


def tom_tat_dau_vao(system_prompt: Any, input_items: Any) -> dict:
    """Summarize system prompt length and trailing input items for turn trace logging."""
    try:
        items = list(input_items or ())
        return {
            "system_chars": len(system_prompt or ""),
            "n_items": len(items),
            "tom_tat": [_summarize_input_item(item) for item in items[-3:]],
        }
    except Exception:
        return {}


def _field(item: Any, key: str) -> Any:
    return item.get(key) if isinstance(item, dict) else getattr(item, key, None)


def _summarize_output_item(item: Any) -> dict | None:
    loai = _field(item, "type")
    if loai == "function_call":
        return {
            "type": "function_call",
            "name": _field(item, "name"),
            "arguments": cat_gon(_field(item, "arguments"), 240),
        }
    if loai == "message":
        parts = [str(txt) for p in (_field(item, "content") or ()) if (txt := _field(p, "text"))]
        return {"type": "message", "text": cat_gon(" ".join(parts), 360)}
    return {"type": loai} if loai else None


def tom_tat_dau_ra(response: Any) -> list[dict]:
    """Summarize response output items for turn trace logging."""
    try:
        ra = []
        for item in getattr(response, "output", None) or ():
            summary = _summarize_output_item(item)
            if summary is not None:
                ra.append(summary)
        return ra
    except Exception:
        return []


def _agent_reasoning_effort(agent: Any) -> str | None:
    settings = getattr(agent, "model_settings", None)
    reasoning = getattr(settings, "reasoning", None)
    if isinstance(reasoning, dict):
        effort = reasoning.get("effort")
    else:
        effort = getattr(reasoning, "effort", None)
    return str(effort) if effort else None


class CallLog(RunHooks):
    """Ghi một mục cho mỗi lần gọi model của một lượt `Runner.run` / `Runner.run_streamed`."""

    def __init__(self) -> None:
        self.calls: list[dict] = []
        self.chi_tiet: list[dict] = []
        self.turn_agent: Any = None
        self._started: float | None = None
        self._last_input: dict | None = None

    async def on_llm_start(self, context, agent, system_prompt, input_items) -> None:
        self._started = time.monotonic()
        self._last_input = tom_tat_dau_vao(system_prompt, input_items)

    async def on_llm_end(self, context, agent, response) -> None:
        ms = None if self._started is None else round((time.monotonic() - self._started) * 1000, 1)
        model_obj = getattr(agent, "model", None)
        # bảng giá theo model THẬT của lần gọi: lớp dịch Bedrock có thuộc tính `provider`
        provider = getattr(model_obj, "provider", "openai")
        entry = call_entry(response, ms, provider=provider)
        self.calls.append(entry)
        try:
            self.chi_tiet.append({
                **entry,
                "provider": provider,
                "reasoning_effort": _agent_reasoning_effort(agent),
                "agent": getattr(agent, "name", None),
                "model": getattr(model_obj, "model", None),
                "dau_vao": self._last_input,
                "dau_ra": tom_tat_dau_ra(response),
            })
        except Exception:
            pass


def call_entry(response: Any, ms: float | None, provider: str = "openai") -> dict:
    """Một mục log từ `ModelResponse` của một lần gọi: loại đầu ra, ms, USD giá đủ (`llm.pricing.cost_usd`), token."""
    usage = response.usage
    cached, cache_write = input_cache_tokens(usage)
    reasoning = getattr(getattr(usage, "output_tokens_details", None), "reasoning_tokens", None)
    return {
        "kind": [getattr(item, "type", None) for item in response.output],
        "ms": ms,
        "usd": cost_usd(usage.input_tokens, usage.output_tokens, cache_write or 0, cached or 0, provider=provider),
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "reasoning_tokens": reasoning,
        "cached_tokens": cached,
        "cache_write_tokens": cache_write,
    }


def with_history(user_prompt: str, history) -> str | list[dict]:
    """Đầu vào một lần chạy: lịch sử rỗng ⇒ chuỗi gốc; có lịch sử ⇒ danh sách tin user/assistant + tin lượt này."""
    if not history:
        return user_prompt
    items: list[dict] = []
    for question, answer in history:
        items.append({"role": "user", "content": question})
        if answer:
            items.append({"role": "assistant", "content": answer})
    return items + [{"role": "user", "content": user_prompt}]


def sum_or_none(values) -> int | None:
    """Cộng các số có mặt; không có số nào ⇒ None (giữ nghĩa \"không có usage\")."""
    present = [v for v in values if v is not None]
    return sum(present) if present else None


def run_config() -> RunConfig:
    """Shared RunConfig for non-streaming and streaming runs (tracing disabled)."""
    return RunConfig(
        tracing_disabled=True,
        trace_include_sensitive_data=False,
    )


def build_generated_text(result: Any, text: str, started: float, call_log: CallLog, model: str) -> GeneratedText:
    """Aggregate usage and response metadata from a completed run into `GeneratedText`."""
    response_id = None
    input_tokens = output_tokens = total_tokens = reasoning_tokens = None
    cached_tokens = cache_write_tokens = None
    finish_reason = None
    if hasattr(result, "raw_responses") and result.raw_responses:
        last_resp = result.raw_responses[-1]
        response_id = getattr(last_resp, "response_id", None)
        usages = [u for u in (getattr(r, "usage", None) for r in result.raw_responses) if u]
        if usages:
            input_tokens = sum_or_none(getattr(u, "input_tokens", None) for u in usages)
            output_tokens = sum_or_none(getattr(u, "output_tokens", None) for u in usages)
            total_tokens = sum_or_none(getattr(u, "total_tokens", None) for u in usages)
            reasoning_tokens = sum_or_none(
                getattr(getattr(u, "output_tokens_details", None), "reasoning_tokens", None) for u in usages
            )
            caches = [input_cache_tokens(u) for u in usages]
            cached_tokens = sum_or_none(c[0] for c in caches)
            cache_write_tokens = sum_or_none(c[1] for c in caches)
        choices = getattr(last_resp, "choices", None)
        if choices and len(choices) > 0:
            finish_reason = getattr(choices[0], "finish_reason", None)
    if not response_id:
        response_id = getattr(result, "last_response_id", None)

    return GeneratedText(
        text=text,
        response_id=response_id,
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        latency_ms=round((time.monotonic() - started) * 1000),
        finish_reason=finish_reason,
        reasoning_tokens=reasoning_tokens,
        cached_tokens=cached_tokens,
        cache_write_tokens=cache_write_tokens,
        llm_calls=tuple(call_log.calls),
    )


def build_tools_result(
    result: Any, started: float, call_log: CallLog, state: dict, model: str
) -> GeneratedText:
    """Convert a tool-loop run result or hidden-tool fallback into `GeneratedText`."""
    da_bao = bool(state.get("bao_vong_cuoi"))
    if state.get("xin_cong_cu_da_an"):
        return dataclasses.replace(
            build_generated_text(result, INSUFFICIENT_ANSWER, started, call_log, model),
            hit_max_turns=True,
            bao_vong_cuoi=da_bao,
        )
    output = getattr(result, "final_output", None)
    if isinstance(output, dict) and "loai" in output:
        return dataclasses.replace(build_generated_text(result, "", started, call_log, model), clarify=output)
    text = parse_structured_output(output, AnswerOutput)
    return dataclasses.replace(
        build_generated_text(result, text, started, call_log, model),
        hit_max_turns=state["hit_max_turns"],
        bao_vong_cuoi=da_bao,
    )
