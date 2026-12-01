"""Tool-less OpenAI Agents SDK full-corpus answer generator for Phase 6."""
import asyncio
import dataclasses
import functools
import inspect
from dataclasses import dataclass
import logging
import os
import time
from typing import Any, Literal

from agents import (
    Agent,
    ModelSettings,
    RunConfig,
    RunHooks,
    RunResultStreaming,
    Runner,
    function_tool,
)
from agents.agent import ToolsToFinalOutputResult
from agents.exceptions import AgentsException, ModelBehaviorError
from openai import AsyncOpenAI, OpenAIError
from openai.types.shared import Reasoning
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from core.schema import GenerationError
from llm.bedrock_model import BedrockClaudeModel, BedrockError
from llm.lap_lich_tu_do import LAP_LICH_TU_DO_INSTRUCTIONS, LapLichTuDoOutput, build_lap_lich_input
from llm.pricing import cost_usd
from llm.openai_goi_lai import OpenAIGoiLaiModel
from llm.sua_lich_v2 import HOI_THEM, MAX_HANH_DONG, HanhDong, HanhDongCHT, HanhDongHoi, HanhDongToi, HanhDongToiHoi, HanhDongToiHoiBo
from llm.full_corpus_prompt import (
    ANSWER_SYSTEM_INSTRUCTIONS,
    ANSWER_SYSTEM_INSTRUCTIONS_NHIEU_Y,
    ASSISTANT_TOOL_NOTE,
    ASSISTANT_TOOL_NOTE_GPT6,
    LICH_TRINH_MO_TA,
    LIET_KE_MO_TA,
    HO_SO_DAN_Y_LOI_DAN,
    HO_SO_DAN_Y_LOI_DAN_GPT6,
    HO_SO_MUC_LOI_DAN,
    HO_SO_MUC_LOI_DAN_GPT6,
    NGAY_LICH_MO_TA,
    NOI_KHAC_GPT6,
    SO_TAY_DI_LAI_LOI_DAN,
    SO_TAY_DI_LAI_LOI_DAN_GPT6,
    SO_TAY_DIEM_LOI_DAN,
    SO_TAY_DIEM_LOI_DAN_GPT6,
    THOI_TIET_MO_TA,
    TOOL_VONG_CUOI_TEXT,
    CHAT_INSTRUCTIONS,
    CHAT_SIET_TRO_CHUYEN,
    INSUFFICIENT_ANSWER,
    LICH_TRINH_LUAT,
    LICH_V2_LOI_DAN,
    LICH_V2_LOI_DAN_GPT6,
    LICH_V2_LOI_DAN_SONNET,
    SONNET_DINH_TUYEN,
    SONNET_GIU_DUNG_VAT,
    SONNET_NOI_KHAC,
    SONNET_SUA_LICH,
    SONNET_SUA_LICH_KHONG_RO,
    ROUTER_INSTRUCTIONS,
    ROUTER_INSTRUCTIONS_GPT6,
    ROUTER_SIET_TRO_CHUYEN,
    ROUTER_SEARCH_V1,
    ROUTER_SEARCH_V3,
    SUA_LICH_LOI_DAN,
    SUA_LICH_LOI_DAN_CHT,
    SUA_LICH_LOI_DAN_CHT_HOI,
    SUA_LICH_LOI_DAN_TOI,
    SUA_LICH_LOI_DAN_TOI_HOI,
    SUA_LICH_LOI_DAN_TOI_HOI_BO,
    ROUTER_HISTORY_NOTE,
    ASSISTANT_HISTORY_NOTE,
    KIEM_DU_BANG_CHUNG_NOTE,
    TU_WEB_LUAT,
    TU_WEB_LUAT_GPT6,
    _LUAT_TU_CHOI,
    answer_instructions_dot8,
    build_answer_input,
    nhac_vong_con_lai,
    them_kiem_du_bang_chung,
)

logger = logging.getLogger("llm.full_corpus")
# Cổng đợt 1 D3 — X1c của C (V5, bộ phát triển: 0 / 16 từ chối, chữ đầu p95 4,75 s): mức suy luận của RIÊNG lần gọi lượt biểu mẫu
BIEU_MAU_REASONING = "low"


class AnswerOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str


class WebSectionOutput(BaseModel):
    """Đợt 8 Mũi 8.2: thay magic token `SUC_KHOE` bằng boolean có cấu trúc."""
    model_config = ConfigDict(extra="forbid")
    answer: str
    suc_khoe: bool


class CauMuc(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id_muc: str  # không ràng buộc giá trị ở khuôn — code kiểm (plan đợt 1 ý 4)
    cau: str


class CauLichOutput(BaseModel):
    """"Lên kế hoạch" bản 2 (5c.6): mảng câu theo mục của khung code đã xếp."""
    model_config = ConfigDict(extra="forbid")
    cau: list[CauMuc]


def parse_cau_lich(final_output: Any) -> list[dict]:
    """Đầu ra của lần gọi viết câu ⇒ danh sách `{id_muc, cau}`; sai khuôn ⇒ `GenerationError` (lịch vẫn hiện đủ khung bằng câu dự phòng)."""
    try:
        parsed = final_output if isinstance(final_output, CauLichOutput) else (
            CauLichOutput.model_validate_json(final_output) if isinstance(final_output, str) else CauLichOutput.model_validate(final_output))
    except Exception as exc:
        raise GenerationError("Invalid itinerary sentences from OpenAI agent") from exc
    return [x.model_dump() for x in parsed.cau]


class RouteOutput(BaseModel):
    """Đầu ra định tuyến (Phase 9 B1 D3): đúng một trong 4 tuyến, strict."""
    model_config = ConfigDict(extra="forbid")
    route: Literal["tro_chuyen", "tro_ly_hue", "ngoai_pham_vi", "khan_cap"]


class RouteSearchOutput(BaseModel):
    """B2 V1 (plan D2): tuyến + một câu tìm kho đứng một mình."""
    model_config = ConfigDict(extra="forbid")
    route: Literal["tro_chuyen", "tro_ly_hue", "ngoai_pham_vi", "khan_cap"]
    cau_tim: str


class RouteSplitOutput(BaseModel):
    """B2 V3 (plan D2): tuyến + 1–3 câu tìm (schema gửi `maxItems` 3; API thật có nhận không kiểm ở pilot)."""
    model_config = ConfigDict(extra="forbid")
    route: Literal["tro_chuyen", "tro_ly_hue", "ngoai_pham_vi", "khan_cap"]
    cau_tim: list[str] = Field(max_length=3)


ROUTER_OUTPUTS = {"v1": (RouteSearchOutput, ROUTER_SEARCH_V1), "v3": (RouteSplitOutput, ROUTER_SEARCH_V3)}


class YSoTay(BaseModel):
    """Công tắc `so_tay` (bản thử): một ý của sổ tay + số các nguồn đỡ nó — code kiểm số nguồn, độ dài, giờ / giá (`llm/so_tay.loc_y`)."""
    model_config = ConfigDict(extra="forbid")
    chu: str
    nguon: list[int]


class MucDiemSoTayOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nen_xem: list[YSoTay]
    luu_y: list[YSoTay]


class DiLaiSoTayOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    di_lai: list[YSoTay]


class MucDanYHoSo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tieu_de: str
    bai: list[int]


class DanYHoSoOutput(BaseModel):
    """Công tắc `ho_so_chu_de` (bản thử): dàn ý — model gom các bài đã chọn thành mục; code kiểm lại (`llm/ho_so_chu_de.kiem_dan_y`)."""
    model_config = ConfigDict(extra="forbid")
    muc: list[MucDanYHoSo]


class MucHoSoOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    y: list[YSoTay]


SO_TAY_OUTPUTS = {"diem": MucDiemSoTayOutput, "di_lai": DiLaiSoTayOutput, "ho_so_dan_y": DanYHoSoOutput, "ho_so_muc": MucHoSoOutput}
ASSISTANT_MAX_TURNS = 4  # B2 D5 (A quyết (b)): ≤ 2 lần tìm thật + lần 3 "đã hết lượt" + 1 lượt viết
MAX_VONG_CONG_CU_TOI_DA = 6  # Đợt 2: ghim trần vòng tối đa thay vì cộng +1 tuyến tính lên 8–11 khi bật nhiều công cụ


def max_turns_for(ngay_lich_fn, khoang_cach_fn=None, base: int = ASSISTANT_MAX_TURNS, liet_ke_fn=None, gan_diem_fn=None,
                  mua_nang_fn=None, so_sanh_fn=None, tinh_ve_fn=None, goi_y_luu_tru_fn=None) -> int:
    """T1 (A chọn 08/11) + các công cụ tra cứu thêm 1 vòng mỗi công cụ có mặt, nhưng ghim trần tối đa `MAX_VONG_CONG_CU_TOI_DA` (6)
    để tránh vòng lặp kéo dài lên 8–11 lượt khi nhiều công cụ cùng mở."""
    so_phu = sum(
        fn is not None
        for fn in (ngay_lich_fn, khoang_cach_fn, liet_ke_fn, gan_diem_fn, mua_nang_fn, so_sanh_fn, tinh_ve_fn, goi_y_luu_tru_fn)
    )
    if so_phu == 0:
        return base
    return min(base + so_phu, max(MAX_VONG_CONG_CU_TOI_DA, base + 1))


class SuaLichOutput(BaseModel):
    """Sửa lịch bản 2: tối đa `MAX_HANH_DONG` hành động có tên; rỗng = câu không phải sửa lịch."""
    model_config = ConfigDict(extra="forbid")
    hanh_dong: list[HanhDong] = Field(default_factory=list, max_length=MAX_HANH_DONG)


class SuaLichOutputCHT(BaseModel):
    """Cờ `sua_lich_chua_ho_tro`: như `SuaLichOutput`, hành động có thêm `chua_ho_tro`."""
    model_config = ConfigDict(extra="forbid")
    hanh_dong: list[HanhDongCHT] = Field(default_factory=list, max_length=MAX_HANH_DONG)


class SuaLichOutputToi(BaseModel):
    """Cờ `sua_lich_buoi_toi`: như `SuaLichOutputCHT`, `buoi` nhận thêm "toi"."""
    model_config = ConfigDict(extra="forbid")
    hanh_dong: list[HanhDongToi] = Field(default_factory=list, max_length=MAX_HANH_DONG)


class SuaLichOutputHoi(BaseModel):
    """Cờ `sua_lich_kem_hoi`: như `SuaLichOutputCHT`, thêm hành động `hoi_them` (không tính vào `MAX_HANH_DONG` ⇒ danh sách dài hơn một phần tử;
    số hành động SỬA vẫn bị chặn ở `hieu_sua`)."""
    model_config = ConfigDict(extra="forbid")
    hanh_dong: list[HanhDongHoi] = Field(default_factory=list, max_length=MAX_HANH_DONG + 1)


class SuaLichOutputToiHoi(BaseModel):
    """Hai cờ `sua_lich_buoi_toi` + `sua_lich_kem_hoi`."""
    model_config = ConfigDict(extra="forbid")
    hanh_dong: list[HanhDongToiHoi] = Field(default_factory=list, max_length=MAX_HANH_DONG + 1)


class SuaLichOutputToiHoiBo(BaseModel):
    """Công tắc `bo_toi_hoi_lai` (cần cả hai cờ trên): hành động có thêm trường `cach_toi`."""
    model_config = ConfigDict(extra="forbid")
    hanh_dong: list[HanhDongToiHoiBo] = Field(default_factory=list, max_length=MAX_HANH_DONG + 1)




def _dung_khi_hoi_lai(_context, results) -> ToolsToFinalOutputResult:
    """B5 D12 (b) / D15 — `tool_use_behavior` dạng hàm (probe 0 USD `data/phase_9/b5/probe_tool_use_behavior.py`): `lich_trinh` trả dữ liệu thẻ
    hỏi lại (dict có `loai`) ⇒ dừng lượt, thẻ thành `final_output`; mọi kết quả khác (`tim_kho`, khung lịch) ⇒ model chạy tiếp."""
    for result in results:
        if result.tool.name == "lich_trinh" and isinstance(result.output, dict) and "loai" in result.output:
            return ToolsToFinalOutputResult(is_final_output=True, final_output=result.output)
    return ToolsToFinalOutputResult(is_final_output=False)


@dataclass(frozen=True)
class GeneratedText:
    text: str
    response_id: str | None
    model: str
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    latency_ms: int
    finish_reason: str | None = None
    # phần token suy luận nằm trong output_tokens (usage.output_tokens_details); để log số đo /api/chat
    reasoning_tokens: int | None = None
    # phần của input_tokens đọc lại từ đệm / ghi vào đệm (usage.input_tokens_details) — giá khác nhau (User 30/10, B95)
    cached_tokens: int | None = None
    cache_write_tokens: int | None = None
    # mỗi lần gọi model trong lượt (`CallLog.calls`): token, ms, USD — log Phase 9 (plan B0 D5)
    llm_calls: tuple[dict, ...] = ()
    # B2 D5: lượt trợ lý chạm `max_turns` ⇒ handler trả câu từ chối; lõi đọc cờ này để đặt `outcome="max_turns"`
    hit_max_turns: bool = False
    # cờ `vong_cuoi_chi_viet`: dòng báo "bước kế không còn công cụ" ĐÃ được nối vào một kết quả công cụ của lượt (dấu đếm cho bộ đo; lõi chép vào sổ công cụ)
    bao_vong_cuoi: bool = False
    # B5 D15 (đường B4 D8): công cụ `lich_trinh` thiếu số ngày ⇒ lượt dừng, giá trị công cụ trả (dữ liệu thẻ hỏi lại), không có chữ trả lời
    clarify: dict | None = None
    # Đợt 8 Mũi 8.2 (`WebSectionOutput`): cờ sức khoẻ có cấu trúc từ `web_agent`
    suc_khoe: bool = False


def input_cache_tokens(usage: Any) -> tuple[int | None, int | None]:
    """(cached_tokens, cache_write_tokens) của một usage OpenAI / Agents SDK; không có `input_tokens_details` ⇒ (None, None).
    Lưu ý: Agents SDK điền 0 khi provider không gửi trường (`agents/usage.py`), nên 0 ở đây có thể là "không gửi"."""
    details = getattr(usage, "input_tokens_details", None)
    if details is None:
        return None, None
    return getattr(details, "cached_tokens", None), getattr(details, "cache_write_tokens", None)


def _validate_structured_model(
    final_output: Any, expected_type: type[BaseModel]
) -> BaseModel:
    if isinstance(final_output, expected_type):
        return final_output
    if isinstance(final_output, dict):
        try:
            return expected_type.model_validate(final_output)
        except Exception as exc:
            raise GenerationError(
                "Invalid structured output dictionary from OpenAI agent"
            ) from exc
    if isinstance(final_output, str):
        try:
            return expected_type.model_validate_json(final_output)
        except Exception as exc:
            raise GenerationError(
                "Invalid structured output JSON string from OpenAI agent"
            ) from exc
    raise GenerationError(
        "Invalid or missing structured final_output from OpenAI agent"
    )


def parse_structured_output(
    final_output: Any, expected_type: type[BaseModel]
) -> str:
    """Strictly validate and extract text from structured agent output.

    Fails closed on missing fields, extra fields, invalid JSON, or non-conforming types.
    """
    parsed = _validate_structured_model(final_output, expected_type)
    val = getattr(parsed, "answer", None)
    if not val or not str(val).strip():
        raise GenerationError("OpenAI generation returned empty structured content")

    return str(val).strip()


def _cat_gon(text: Any, max_len: int = 240) -> str:
    s = " ".join(str(text or "").split())
    return s if len(s) <= max_len else s[: max_len - 1] + "…"


def _tom_tat_dau_vao(system_prompt: Any, input_items: Any) -> dict:
    try:
        items = list(input_items or ())
        tom_tat = []
        for item in items[-3:]:
            d = (
                item
                if isinstance(item, dict)
                else (item.model_dump() if hasattr(item, "model_dump") else (vars(item) if hasattr(item, "__dict__") else {"text": str(item)}))
            )
            loai = d.get("type") or d.get("role") or "item"
            if loai == "function_call_output":
                tom_tat.append(f"[tool_out] {_cat_gon(d.get('output'), 180)}")
            elif loai == "function_call":
                tom_tat.append(f"[tool_call] {d.get('name', '?')}({_cat_gon(d.get('arguments'), 120)})")
            else:
                content = d.get("content")
                if isinstance(content, list):
                    content = " ".join(str(p.get("text") if isinstance(p, dict) else getattr(p, "text", p)) for p in content)
                tom_tat.append(f"[{loai}] {_cat_gon(content if content is not None else d.get('text'), 220)}")
        return {"system_chars": len(system_prompt or ""), "n_items": len(items), "tom_tat": tom_tat}
    except Exception:
        return {}


def _tom_tat_dau_ra(response: Any) -> list[dict]:
    try:
        ra = []
        for item in getattr(response, "output", None) or ():
            loai = getattr(item, "type", None) or (item.get("type") if isinstance(item, dict) else None)
            if loai == "function_call":
                name = item.get("name") if isinstance(item, dict) else getattr(item, "name", None)
                args = item.get("arguments") if isinstance(item, dict) else getattr(item, "arguments", None)
                ra.append({"type": "function_call", "name": name, "arguments": _cat_gon(args, 240)})
            elif loai == "message":
                content = item.get("content") if isinstance(item, dict) else getattr(item, "content", None)
                parts = []
                for p in content or ():
                    txt = p.get("text") if isinstance(p, dict) else getattr(p, "text", None)
                    if txt:
                        parts.append(str(txt))
                ra.append({"type": "message", "text": _cat_gon(" ".join(parts), 360)})
            elif loai:
                ra.append({"type": loai})
        return ra
    except Exception:
        return []


class CallLog(RunHooks):
    """Ghi một mục cho **mỗi** lần gọi model của một lượt `Runner.run` / `Runner.run_streamed` (B123 §1: SDK gọi `on_llm_end` sau mỗi lần
    gọi, kể cả khi stream; `response.usage` là của riêng lần đó). Mỗi lượt một đối tượng mới — bộ đánh giá chạy song song.
    Một `_started` đủ vì một agent gọi model tuần tự. Hook không đổi thân yêu cầu gửi model (plan B0 T-2 kiểm bằng máy)."""

    def __init__(self) -> None:
        self.calls: list[dict] = []
        self.chi_tiet: list[dict] = []
        self._started: float | None = None
        self._last_input: dict | None = None

    async def on_llm_start(self, context, agent, system_prompt, input_items) -> None:
        self._started = time.monotonic()
        self._last_input = _tom_tat_dau_vao(system_prompt, input_items)

    async def on_llm_end(self, context, agent, response) -> None:
        ms = None if self._started is None else round((time.monotonic() - self._started) * 1000, 1)
        # bảng giá theo model THẬT của lần gọi: lớp dịch Bedrock có thuộc tính `provider`; `OpenAIResponsesModel` không có ⇒ giá luna như trước
        entry = call_entry(response, ms, provider=getattr(getattr(agent, "model", None), "provider", "openai"))
        self.calls.append(entry)
        try:
            self.chi_tiet.append({
                **entry,
                "agent": getattr(agent, "name", None),
                "model": getattr(getattr(agent, "model", None), "model", None),
                "dau_vao": self._last_input,
                "dau_ra": _tom_tat_dau_ra(response),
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


def with_history(user_prompt: str, history) -> "str | list[dict]":
    """Đầu vào một lần chạy (B3 D3): lịch sử rỗng ⇒ đúng chuỗi như B2 (chuỗi gửi model không đổi — Q1); có lịch sử ⇒ danh sách tin
    user / assistant theo thứ tự rồi tin user lượt này. Câu trả lời rỗng (chỉ nhớ câu hỏi) ⇒ bỏ tin assistant đó."""
    if not history:
        return user_prompt
    items: list[dict] = []
    for question, answer in history:
        items.append({"role": "user", "content": question})
        if answer:
            items.append({"role": "assistant", "content": answer})
    return items + [{"role": "user", "content": user_prompt}]


def _sum_or_none(values) -> int | None:
    """Cộng các số có mặt; không có số nào ⇒ None (giữ nghĩa "không có usage" như khi chỉ đọc một lần gọi)."""
    present = [v for v in values if v is not None]
    return sum(present) if present else None


def _run_config() -> RunConfig:
    # Cùng một cấu hình cho lần gọi thường và lần gọi stream: hai đường gọi model phải giống nhau (spec streaming §4.3 bước 1).
    return RunConfig(
        tracing_disabled=True,
        trace_include_sensitive_data=False,
    )


class OpenAIFullCorpusGenerator:
    """Tool-less full-corpus generator using OpenAI Agents SDK."""

    def __init__(
        self,
        *,
        client: AsyncOpenAI | None,
        model: str,
        timeout: int = 45,
        answer_instructions: str = ANSWER_SYSTEM_INSTRUCTIONS,
        reasoning_effort: str | None = None,
        router_timeout: float = 10,
        bedrock_model: BedrockClaudeModel | None = None,
        sua_lich_reasoning: str = BIEU_MAU_REASONING,
        max_turns: int = ASSISTANT_MAX_TURNS,
        sua_lich_timeout: float | None = None,
        noi_khac: bool = False,
        siet_tro_chuyen: bool = False,
        kiem_du_bang_chung: bool = False,
        dinh_tuyen_gpt6: bool = False,
        tro_ly_cau_noi_gpt6: bool = False,
        noi_dung_dai_gpt6: bool = False,
        ho_so_muc_reasoning: str = BIEU_MAU_REASONING,
    ) -> None:
        # answer_instructions / reasoning_effort: chỉ để harness Phase 8.1 thử prompt và mức suy luận;
        # mặc định giữ đúng hành vi runtime (prompt hiện hành, không gửi reasoning; None hoặc "" = không gửi).
        # `bedrock_model` (đổi tạm 21/11/2026, `provider: bedrock`): mọi agent dưới đây gọi Claude qua lớp dịch thay cho OpenAI; không truyền ⇒
        # đúng đường OpenAI như trước. `model` vẫn là tên ghi log / dấu phiên bản cache.
        # `sua_lich_reasoning`: mức suy luận của RIÊNG hai agent hiểu ý sửa lịch. Mặc định = mức nhóm lịch như trước (đường OpenAI không đổi);
        # đường Bedrock truyền `bedrock.reasoning_sua_lich` (đo 21/11/2026, 9 lệnh × 3 lượt: lệnh khó đúng 5 / 6 ở high, 2 / 6 ở low, 0 / 6 ở medium).
        if ho_so_muc_reasoning not in ("low", "medium"):
            raise ValueError(f"ho_so_muc_reasoning must be 'low' or 'medium', got {ho_so_muc_reasoning!r}")
        self.client = client
        self.model = model
        self.provider = "openai" if bedrock_model is None else bedrock_model.provider
        # Lớp dịch Bedrock gọi TRỌN rồi phát chữ một lần ở cuối (`bedrock_model.stream_response`); đường OpenAI chữ chạy dần thật. Nơi đọc
        # (`assistant.py`, công tắc `giu_chu_toi_kiem`) chỉ giữ chữ tới sau phép kiểm nguồn khi chữ về một lần — giữ ở đường kia là mất chữ chạy.
        self.chu_ve_mot_lan = bedrock_model is not None
        self.timeout = timeout
        self.router_timeout = router_timeout
        # Bậc 1b (21/11/2026): hai con số mở thành cấu hình để bộ đo thử nới; mặc định = giá trị cũ. `max_turns` = trần vòng gốc của lượt có công cụ
        # (`assistant.so_vong_cong_cu`); `sua_lich_timeout` = hạn giờ lời gọi hiểu ý sửa lịch, None ⇒ dùng chung hạn định tuyến như trước.
        self.max_turns = max_turns
        self.sua_lich_timeout = router_timeout if sua_lich_timeout is None else sua_lich_timeout
        self.kiem_du_bang_chung = kiem_du_bang_chung
        self.dinh_tuyen_gpt6 = dinh_tuyen_gpt6
        self.tro_ly_cau_noi_gpt6 = tro_ly_cau_noi_gpt6
        self.noi_dung_dai_gpt6 = noi_dung_dai_gpt6
        self.ho_so_muc_reasoning = ho_so_muc_reasoning

        # Đoạn dặn chỉ dành cho Sonnet (`full_corpus_prompt.SONNET_*`, 21/11/2026): NỐI vào cuối lời dặn khi đang chạy lớp dịch Bedrock; đường
        # OpenAI ⇒ trả nguyên chuỗi (lời dặn gửi luna giống byte như trước).
        def kem(loi_dan: str, ghi_chu: str) -> str:
            return f"{loi_dan}\n\n{ghi_chu}" if bedrock_model is not None else loi_dan

        noi_khac_text = NOI_KHAC_GPT6 if dinh_tuyen_gpt6 else SONNET_NOI_KHAC
        tool_note = ASSISTANT_TOOL_NOTE_GPT6 if tro_ly_cau_noi_gpt6 else ASSISTANT_TOOL_NOTE

        # Công tắc `assistant.noi_khac_tu_choi` (23/11/2026): đoạn dặn `SONNET_NOI_KHAC` nối ngay sau lời dặn TRẢ LỜI — agent trả lời không công cụ,
        # trợ lý có công cụ (kể cả bản lịch sử) và bản nhiều ý. Lượt biểu mẫu / viết lịch không nhận (không phải hỏi đáp). Tắt ⇒ `tra_loi` chính là
        # `answer_instructions`, mọi chuỗi gửi model giống byte như trước. Khác các đoạn `SONNET_*` còn lại, đoạn này gắn cho CẢ HAI đường model
        # (tối 23/11/2026): lượt đo bù thấy đường OpenAI — model của bản deploy — trả lời câu về tỉnh khác bằng kho 6 / 20 lần khi chưa có nó.
        def them_noi_khac(loi_dan: str) -> str:
            return f"{loi_dan}\n\n{noi_khac_text}" if noi_khac else loi_dan

        def them_kdbc(loi_dan: str) -> str:
            return them_kiem_du_bang_chung(loi_dan) if kiem_du_bang_chung else loi_dan

        def _build_tra_loi(base_instr: str, *, nhieu_y: bool = False) -> str:
            if not (dinh_tuyen_gpt6 or tro_ly_cau_noi_gpt6 or nhieu_y):
                return them_kdbc(them_noi_khac(base_instr))
            core = answer_instructions_dot8(
                base_instr,
                dinh_tuyen_gpt6=dinh_tuyen_gpt6,
                tro_ly_cau_noi_gpt6=tro_ly_cau_noi_gpt6,
                nhieu_y=nhieu_y,
            )
            return them_kdbc(them_noi_khac(core))

        tra_loi = _build_tra_loi(answer_instructions, nhieu_y=False)

        # Create one shared OpenAIResponsesModel with gpt-6-luna alias
        # đường OpenAI: lớp mỏng ghi loại lỗi + mã HTTP và gọi lại MỘT lần khi 5xx / lỗi kết nối (`openai_goi_lai.py`); chuỗi gửi đi không đổi
        self.responses_model = bedrock_model if bedrock_model is not None else OpenAIGoiLaiModel(
            model=self.model, openai_client=self.client
        )

        # Answer agent: include_usage=True, store=False. KHÔNG đặt trần token đầu ra ở bất kỳ lời gọi nào (User 19/11/2026: trần gồm cả token suy luận,
        # từng cắt lời gọi định tuyến 512 / 512 token suy luận); rào còn lại là hạn giờ mỗi lượt + trần số vòng công cụ.
        # No temperature, verbosity, top_p or sampling knobs; reasoning only when reasoning_effort is set
        self.answer_agent = Agent(
            name="hue_full_corpus_answer_generator",
            instructions=tra_loi,
            model=self.responses_model,
            model_settings=ModelSettings(
                include_usage=True,
                store=False,
                reasoning=Reasoning(effort=reasoning_effort) if reasoning_effort else None,
            ),
            output_type=AnswerOutput,
        )
        # Phase 9 B1: định tuyến (D3) — không công cụ, không stream, không lịch sử; trò chuyện (D4) — không ngữ cảnh kho, đầu ra {answer}.
        router_core = ROUTER_INSTRUCTIONS_GPT6 if dinh_tuyen_gpt6 else ROUTER_INSTRUCTIONS
        router_base = f"{router_core}\n\n{ROUTER_SIET_TRO_CHUYEN}" if siet_tro_chuyen else router_core
        router_instructions = kem(router_base, SONNET_DINH_TUYEN)  # đường OpenAI: đúng `ROUTER_INSTRUCTIONS` khi tắt cờ
        self.router_agent = Agent(
            name="hue_router",
            instructions=router_instructions,
            model=self.responses_model,
            model_settings=ModelSettings(include_usage=True, store=False),
            output_type=RouteOutput,
        )
        chat_instructions = f"{CHAT_INSTRUCTIONS}\n\n{CHAT_SIET_TRO_CHUYEN}" if siet_tro_chuyen else CHAT_INSTRUCTIONS
        self.chat_agent = Agent(
            name="hue_chat",
            instructions=chat_instructions,
            model=self.responses_model,
            model_settings=ModelSettings(include_usage=True, store=False),
            output_type=AnswerOutput,
        )
        # Phase 9 B2 (plan D2): định tuyến viết câu tìm — cùng agent định tuyến B1, lời dặn thêm một đoạn, kiểu đầu ra theo biến.
        self.router_search_agents = {
            variant: self.router_agent.clone(instructions=f"{router_instructions}\n\n{note}", output_type=output_type)
            for variant, (output_type, note) in ROUTER_OUTPUTS.items()
        }
        # B2 D5: trợ lý có công cụ — lời dặn trả lời + đoạn công cụ, cùng model setting, một công cụ mỗi lượt gọi.
        # Công cụ gắn mỗi lượt (`_assistant_for`): lõi đưa hàm của lượt đó (giữ trace / sổ nguồn riêng).
        self.assistant_instructions = f"{tra_loi}\n\n{tool_note}"
        self.assistant_agent = self.answer_agent.clone(
            name="hue_assistant",
            instructions=self.assistant_instructions,
            model_settings=dataclasses.replace(self.answer_agent.model_settings, parallel_tool_calls=False),
        )
        # B3 D3: bản agent cho lượt có lịch sử — thêm đúng một câu dặn; lượt không lịch sử dùng bản trên (chuỗi gửi model như B2).
        self.router_history_agent = self.router_agent.clone(instructions=f"{router_instructions}\n\n{ROUTER_HISTORY_NOTE}")
        self.assistant_history_instructions = f"{self.assistant_instructions}\n\n{ASSISTANT_HISTORY_NOTE}"
        self.assistant_history_agent = self.assistant_agent.clone(instructions=self.assistant_history_instructions)
        # Việc agent (3) 14/11 (cờ `cau_nhieu_y`): cùng hai bản trợ lý, chỉ thay đoạn luật từ chối của lời dặn trả lời bằng luật theo ý.
        # Chỉ dựng khi lời dặn gốc giữ khung `_LUAT_TU_CHOI` (không bị gãy khi bật `dinh_tuyen_gpt6` / `tro_ly_cau_noi_gpt6`).
        if answer_instructions == ANSWER_SYSTEM_INSTRUCTIONS or _LUAT_TU_CHOI in answer_instructions:
            ny = f"{_build_tra_loi(answer_instructions, nhieu_y=True)}\n\n{tool_note}"
            self.assistant_instructions_nhieu_y = ny
            self.assistant_history_instructions_nhieu_y = f"{ny}\n\n{ASSISTANT_HISTORY_NOTE}"
            self.assistant_agent_nhieu_y = self.assistant_agent.clone(instructions=ny)
            self.assistant_history_agent_nhieu_y = self.assistant_agent.clone(instructions=self.assistant_history_instructions_nhieu_y)
        # Cổng đợt 1 D3 (V5 — X1c): lượt biểu mẫu = agent trả lời + luật viết lịch trong lời dặn hệ thống + mức suy luận "low". Chỉ lượt biểu
        # mẫu dùng; mọi lượt khác gọi `answer_agent` như cũ (Q1). Luật vẫn nằm cả trong khung ngữ cảnh — giữ đúng cấu hình C đã đo.
        bm_base = f"{answer_instructions}\n\n{LICH_TRINH_LUAT}"
        bm_instr = f"{bm_base}\n\n{SONNET_GIU_DUNG_VAT}" if (bedrock_model is not None or noi_dung_dai_gpt6) else bm_base
        bm_settings = dataclasses.replace(
            self.answer_agent.model_settings,
            reasoning=Reasoning(effort=BIEU_MAU_REASONING),
            **({"extra_args": {"prompt_cache_key": "hue_bieu_mau_gpt6_v1"}} if noi_dung_dai_gpt6 else {}),
        )
        self.bieu_mau_agent = self.answer_agent.clone(
            instructions=bm_instr,
            model_settings=bm_settings,
        )
        # "Lên kế hoạch" bản 2 (c): vai riêng viết câu cho từng mục của khung — không công cụ, không lịch sử, suy luận như lượt biểu mẫu
        lich_v2_instr = (
            LICH_V2_LOI_DAN_SONNET
            if bedrock_model is not None
            else (LICH_V2_LOI_DAN_GPT6 if noi_dung_dai_gpt6 else LICH_V2_LOI_DAN)
        )
        self.lich_v2_agent = Agent(
            name="hue_lich_v2",
            instructions=lich_v2_instr,  # bản Sonnet: một đến hai câu + giữ đúng vật
            model=self.responses_model,
            model_settings=ModelSettings(
                include_usage=True,
                store=False,
                reasoning=Reasoning(effort=BIEU_MAU_REASONING),
                **({"extra_args": {"prompt_cache_key": "hue_lich_v2_gpt6_v1"}} if noi_dung_dai_gpt6 else {}),
            ),
            output_type=CauLichOutput,
        )
        # Công tắc `so_tay` (bản thử): mỗi mục của sổ tay một lời gọi riêng, đầu ra có khuôn; không công cụ, không lịch sử, suy luận như lượt biểu mẫu
        so_tay_prompts = (
            ("diem", SO_TAY_DIEM_LOI_DAN_GPT6 if noi_dung_dai_gpt6 else SO_TAY_DIEM_LOI_DAN),
            ("di_lai", SO_TAY_DI_LAI_LOI_DAN_GPT6 if noi_dung_dai_gpt6 else SO_TAY_DI_LAI_LOI_DAN),
            ("ho_so_dan_y", HO_SO_DAN_Y_LOI_DAN_GPT6 if noi_dung_dai_gpt6 else HO_SO_DAN_Y_LOI_DAN),
            ("ho_so_muc", HO_SO_MUC_LOI_DAN_GPT6 if noi_dung_dai_gpt6 else HO_SO_MUC_LOI_DAN),
        )
        self.so_tay_agents = {
            loai: Agent(
                name=f"hue_so_tay_{loai}",
                instructions=loi_dan,
                model=self.responses_model,
                model_settings=ModelSettings(
                    include_usage=True,
                    store=False,
                    reasoning=Reasoning(effort=ho_so_muc_reasoning if (noi_dung_dai_gpt6 and loai == "ho_so_muc") else BIEU_MAU_REASONING),
                    **({"extra_args": {"prompt_cache_key": f"hue_{loai}_gpt6_v1"}} if noi_dung_dai_gpt6 else {}),
                ),
                output_type=SO_TAY_OUTPUTS[loai],
            )
            for loai, loi_dan in so_tay_prompts  # hai vai sau: công tắc `ho_so_chu_de`
        }
        # Sửa lịch bản 2: lần gọi riêng chỉ hiểu ý ⇒ hành động có tên (code áp); không công cụ, không lịch sử, suy luận thấp
        self.sua_lich_agent = Agent(
            name="hue_sua_lich",
            instructions=kem(SUA_LICH_LOI_DAN, SONNET_SUA_LICH.format(khong_ro=SONNET_SUA_LICH_KHONG_RO[False])),
            model=self.responses_model,
            # khoá đệm CỐ ĐỊNH (đo 14/11): SDK tự sinh khoá riêng mỗi lần chạy ⇒ 0 token trúng đệm; khoá cố định ⇒ ~1.244 token đầu (lời dặn +
            # khuôn đầu ra, giống nhau mọi lượt) trúng đệm, lần hiểu ý 0,00024 ⇒ ~0,0001 USD. Đệm chỉ là phần cố định; chữ người dùng ở cuối tin nhắn
            model_settings=ModelSettings(include_usage=True, store=False,
                                         reasoning=Reasoning(effort=sua_lich_reasoning), extra_args={"prompt_cache_key": "hue_sua_lich_v1"}),
            output_type=SuaLichOutput,
        )
        # cờ `sua_lich_chua_ho_tro`: cùng cấu hình, lời dặn + khuôn có `chua_ho_tro`; khoá đệm riêng (phần cố định khác bản trên)
        self.sua_lich_cht_agent = self.sua_lich_agent.clone(name="hue_sua_lich_cht", output_type=SuaLichOutputCHT,
                                                            instructions=kem(SUA_LICH_LOI_DAN_CHT, SONNET_SUA_LICH.format(khong_ro=SONNET_SUA_LICH_KHONG_RO[True])),
                                                            model_settings=self.sua_lich_agent.model_settings.resolve(
                                                                ModelSettings(extra_args={"prompt_cache_key": "hue_sua_lich_cht_v1"})))
        # cờ `sua_lich_buoi_toi`: như bản `chua_ho_tro`, lời dặn + khuôn cho `buoi` nhận "toi"; khoá đệm riêng
        self.sua_lich_toi_agent = self.sua_lich_agent.clone(name="hue_sua_lich_toi", output_type=SuaLichOutputToi,
                                                            instructions=kem(SUA_LICH_LOI_DAN_TOI, SONNET_SUA_LICH.format(khong_ro=SONNET_SUA_LICH_KHONG_RO[True])),
                                                            model_settings=self.sua_lich_agent.model_settings.resolve(
                                                                ModelSettings(extra_args={"prompt_cache_key": "hue_sua_lich_toi_v1"})))
        # cờ `sua_lich_kem_hoi`: hai bản trên + hành động `hoi_them` (lời dặn thêm một gạch, khuôn thêm một loại); khoá đệm riêng
        self.sua_lich_hoi_agent = self.sua_lich_agent.clone(name="hue_sua_lich_cht_hoi", output_type=SuaLichOutputHoi,
                                                            instructions=kem(SUA_LICH_LOI_DAN_CHT_HOI, SONNET_SUA_LICH.format(khong_ro=SONNET_SUA_LICH_KHONG_RO[True])),
                                                            model_settings=self.sua_lich_agent.model_settings.resolve(
                                                                ModelSettings(extra_args={"prompt_cache_key": "hue_sua_lich_cht_hoi_v1"})))
        self.sua_lich_toi_hoi_agent = self.sua_lich_agent.clone(name="hue_sua_lich_toi_hoi", output_type=SuaLichOutputToiHoi,
                                                                instructions=kem(SUA_LICH_LOI_DAN_TOI_HOI, SONNET_SUA_LICH.format(khong_ro=SONNET_SUA_LICH_KHONG_RO[True])),
                                                                model_settings=self.sua_lich_agent.model_settings.resolve(
                                                                    ModelSettings(extra_args={"prompt_cache_key": "hue_sua_lich_toi_hoi_v1"})))
        # công tắc `bo_toi_hoi_lai`: bản trên + trường `cach_toi` (lời dặn thêm một gạch); khoá đệm riêng
        self.sua_lich_toi_hoi_bo_agent = self.sua_lich_agent.clone(name="hue_sua_lich_toi_hoi_bo", output_type=SuaLichOutputToiHoiBo,
                                                                   instructions=kem(SUA_LICH_LOI_DAN_TOI_HOI_BO, SONNET_SUA_LICH.format(khong_ro=SONNET_SUA_LICH_KHONG_RO[True])),
                                                                   model_settings=self.sua_lich_agent.model_settings.resolve(
                                                                       ModelSettings(extra_args={"prompt_cache_key": "hue_sua_lich_toi_hoi_bo_v1"})))
        # B6 D4: lần gọi riêng viết mục "Từ web" — không công cụ, không lịch sử, không kho; đầu ra {answer} như trả lời kho.
        self.web_agent = Agent(
            name="hue_web_section",
            instructions=TU_WEB_LUAT_GPT6 if noi_dung_dai_gpt6 else TU_WEB_LUAT,
            model=self.responses_model,
            model_settings=(
                ModelSettings(
                    include_usage=True,
                    store=False,
                    reasoning=Reasoning(effort="low"),
                    extra_args={"prompt_cache_key": "hue_web_gpt6_v1"},
                )
                if noi_dung_dai_gpt6
                else ModelSettings(include_usage=True, store=False)
            ),
            output_type=WebSectionOutput if noi_dung_dai_gpt6 else AnswerOutput,
        )
        # Đợt 9 Nhịp 2b (cờ `lap_lich_tu_do`): 1 lần gọi Structured Output (reasoning="low", prompt_cache_key cố định) trích tham số lập lịch
        self.lap_lich_tu_do_agent = Agent(
            name="hue_lap_lich_tu_do",
            instructions=LAP_LICH_TU_DO_INSTRUCTIONS,
            model=self.responses_model,
            model_settings=ModelSettings(
                include_usage=True,
                store=False,
                reasoning=Reasoning(effort=BIEU_MAU_REASONING),
                extra_args={"prompt_cache_key": "hue_lap_lich_tu_do_v1"},
            ),
            output_type=LapLichTuDoOutput,
        )

    @classmethod
    def from_environment(
        cls,
        settings: dict[str, Any],
        *,
        answer_instructions: str = ANSWER_SYSTEM_INSTRUCTIONS,
        reasoning_effort: str | None = None,
    ) -> "OpenAIFullCorpusGenerator":
        """Instantiate generator from settings and process environment fail-closed."""
        config = settings.get("full_corpus_generation", {})
        timeout = config.get("timeout_seconds", 45)
        assistant_cfg = settings.get("assistant") or {}
        dot8_kwargs = {
            "dinh_tuyen_gpt6": bool(assistant_cfg.get("dinh_tuyen_gpt6", False)),
            "tro_ly_cau_noi_gpt6": bool(assistant_cfg.get("tro_ly_cau_noi_gpt6", False)),
            "noi_dung_dai_gpt6": bool(assistant_cfg.get("noi_dung_dai_gpt6", False)),
            "ho_so_muc_reasoning": str(assistant_cfg.get("ho_so_muc_reasoning", BIEU_MAU_REASONING)),
        }
        if config.get("provider") == "bedrock":
            # Khối `bedrock` của settings.yaml: mã model, vùng, `max_tokens` (trường bắt buộc — để mức tối đa), mức suy luận mặc định, tên biến môi
            # trường trỏ tới file khoá tạm. Đọc từ dict truyền vào ⇒ bộ đo dựng nhiều generator khác cấu hình trong một tiến trình.
            # Đường dẫn file khoá chỉ nằm ở môi trường — không ghi vào repo.
            bedrock = config["bedrock"]
            creds_file = os.getenv(bedrock["creds_file_env"], "").strip()
            if not creds_file:
                raise GenerationError(f"{bedrock['creds_file_env']} is missing from environment")
            return cls(
                client=None,
                model=bedrock["model"],
                timeout=timeout,
                answer_instructions=answer_instructions,
                reasoning_effort=reasoning_effort,
                router_timeout=assistant_cfg.get("router_timeout_seconds", 10),
                max_turns=assistant_cfg.get("so_vong_cong_cu", ASSISTANT_MAX_TURNS),
                sua_lich_timeout=bedrock["sua_lich_timeout_seconds"],
                bedrock_model=BedrockClaudeModel(model=bedrock["model"], region=bedrock["region"], creds_file=creds_file, timeout=timeout,
                                                 max_tokens=bedrock["max_tokens"], reasoning_default=bedrock["reasoning_default"]),
                sua_lich_reasoning=bedrock["reasoning_sua_lich"],
                noi_khac=bool(assistant_cfg.get("noi_khac_tu_choi", False)),
                siet_tro_chuyen=bool(assistant_cfg.get("siet_tro_chuyen", False)),
                kiem_du_bang_chung=bool(assistant_cfg.get("kiem_du_bang_chung", False)),
                **dot8_kwargs,
            )
        api_key_env = config.get("api_key_env", "OPENAI_API_KEY")
        api_key = os.getenv(api_key_env, "").strip()
        if not api_key:
            raise GenerationError(f"{api_key_env} is missing from environment")

        model = config.get("model", "gpt-6-luna")

        client = AsyncOpenAI(
            api_key=api_key,
            timeout=timeout,
            max_retries=0,
        )
        return cls(
            client=client,
            model=model,
            timeout=timeout,
            answer_instructions=answer_instructions,
            reasoning_effort=reasoning_effort,
            router_timeout=assistant_cfg.get("router_timeout_seconds", 10),
            max_turns=assistant_cfg.get("so_vong_cong_cu", ASSISTANT_MAX_TURNS),
            noi_khac=bool(assistant_cfg.get("noi_khac_tu_choi", False)),
            siet_tro_chuyen=bool(assistant_cfg.get("siet_tro_chuyen", False)),
            kiem_du_bang_chung=bool(assistant_cfg.get("kiem_du_bang_chung", False)),
            **dot8_kwargs,
        )

    async def _run(self, agent: Agent, user_prompt: "str | list[dict]", call_log: "CallLog", timeout: float, *, max_turns: int = 1,
                   error_handlers: dict | None = None):
        """Một `Runner.run` không stream; lỗi ⇒ `GenerationError`. `call_log` do nơi gọi tạo ⇒ lần gọi đã xong vẫn còn mục khi lượt lỗi sau phản hồi
        (review C128 m-1). `max_turns` / `error_handlers` chỉ đường trợ lý có công cụ đổi (B2 D5); mặc định = một lần gọi như B1."""
        extra = {} if error_handlers is None else {"error_handlers": error_handlers}
        try:
            return await asyncio.wait_for(
                Runner.run(
                    agent,
                    input=user_prompt,
                    max_turns=max_turns,
                    run_config=_run_config(),
                    hooks=call_log,
                    **extra,
                ),
                timeout=timeout,
            )
        except asyncio.TimeoutError as exc:
            raise GenerationError(f"OpenAI generation timed out after {timeout}s") from exc
        except (AgentsException, OpenAIError) as exc:
            raise GenerationError("OpenAI generation failed") from exc
        except BedrockError:  # đã là `GenerationError`, lời lỗi đã che thân 403 / ARN ⇒ đưa thẳng ra (403: có chữ "khoá Bedrock")
            raise
        except Exception as exc:
            raise GenerationError("OpenAI generation encountered unexpected failure") from exc

    def assistant_instructions_for(self, history, *, nhieu_y: bool = False) -> str:
        """Lời dặn trợ lý thật sự gửi đi ở lượt này — bộ dựng ngữ cảnh đếm ngân sách bằng chính chuỗi này (B3 D5). B5: công cụ `lich_trinh`
        **không** thêm lời dặn (plan B5 bản 7 D7)."""
        if nhieu_y and hasattr(self, "assistant_instructions_nhieu_y"):
            return self.assistant_history_instructions_nhieu_y if history else self.assistant_instructions_nhieu_y
        return self.assistant_history_instructions if history else self.assistant_instructions

    async def viet_so_tay(self, loai: str, prompt: str, call_log: "CallLog") -> dict:
        """Công tắc `so_tay`: MỘT lời gọi viết một mục (`loai` = "diem" | "di_lai") ⇒ dict các danh sách `[{chu, nguon}]`. Lỗi / hết giờ / sai khuôn ⇒
        `GenerationError` (route in mục đó chỉ với các dòng do code chép)."""
        result = await self._run(self.so_tay_agents[loai], prompt, call_log, self.timeout)
        output = getattr(result, "final_output", None)
        kieu = SO_TAY_OUTPUTS[loai]
        try:
            parsed = output if isinstance(output, kieu) else (kieu.model_validate_json(output) if isinstance(output, str) else kieu.model_validate(output))
        except Exception as exc:
            raise GenerationError("Invalid handbook section output") from exc
        return parsed.model_dump()

    async def route(self, query: str, call_log: "CallLog", history=()) -> str:
        """Định tuyến (B1 D3): tuyến model chọn. Lỗi / hết giờ (`router_timeout`) / đầu ra hỏng ⇒ `GenerationError` (lõi đổi thành `tro_ly_hue`)."""
        agent = self.router_history_agent if history else self.router_agent
        result = await self._run(agent, with_history(query.strip(), history), call_log, self.router_timeout)
        output = getattr(result, "final_output", None)
        try:
            return (output if isinstance(output, RouteOutput) else RouteOutput.model_validate(output)).route
        except Exception as exc:
            raise GenerationError("Invalid router output") from exc

    async def route_search(self, query: str, call_log: "CallLog", variant: str) -> tuple[str, list[str]]:
        """B2 V1 / V3 (plan D2): một lần gọi định tuyến trả tuyến + câu tìm (V1 một câu, V3 1–3 câu). Lỗi như `route` — kể cả V3 trả > 3 câu:
        SDK kiểm đầu ra theo schema (`maxItems` 3) và báo lỗi trước khi tới đây ⇒ lõi đi `tro_ly_hue` bằng câu gốc."""
        output_type = ROUTER_OUTPUTS[variant][0]
        result = await self._run(self.router_search_agents[variant], query.strip(), call_log, self.router_timeout)
        output = getattr(result, "final_output", None)
        try:
            parsed = output if isinstance(output, output_type) else output_type.model_validate(output)
        except Exception as exc:
            raise GenerationError("Invalid router output") from exc
        queries = [parsed.cau_tim] if isinstance(parsed.cau_tim, str) else list(parsed.cau_tim)
        return parsed.route, queries

    def _assistant_for(self, tool_fn, *, stop_on_first_tool: bool = False, history=(), lich_trinh_fn=None, thoi_tiet_fn=None, ngay_lich_fn=None,
                       con_luot_fn=None, nhieu_y: bool = False, khoang_cach_fn=None, liet_ke_fn=None, gan_diem_fn=None,
                       mua_nang_fn=None, so_sanh_fn=None, tinh_ve_fn=None, goi_y_luu_tru_fn=None, linh_hoat: bool = False,
                       vong_cuoi: "tuple[CallLog, int] | None" = None,
                       kiem_du_bang_chung: bool = False,
                       canh_bao_vong: "tuple[CallLog, int] | None" = None,
                       canh_bao_vong_con_lai: bool = False,
                       toi_uu_dot2_va_viet_lai: bool = False) -> tuple[Agent, dict, dict]:
        """Agent trợ lý của **một lượt**: công cụ `tim_kho` bọc từ hàm của lõi (closure giữ trace / sổ nguồn của lượt — T-3: lõi không import SDK),
        handler `max_turns` + cờ dựng mới mỗi lượt (review C135 m-6: nhiều câu chạy cùng lúc không lẫn cờ). Lỗi trong công cụ đi thẳng ra
        (`failure_error_function=None`), không thành chữ cho model."""
        # `vong_cuoi` = (sổ lời gọi của lượt, trần vòng) khi cờ `vong_cuoi_chi_viet` bật. SDK hỏi `is_enabled` HAI lúc: khi gom công cụ cho lần gọi kế VÀ khi xử lý
        # lời xin công cụ của lần gọi vừa xong — hai lúc đó có cùng số lần gọi đã xong, nên không phân biệt được bằng bộ đếm (bản đầu: công cụ của lượt sát cuối
        # bị coi là "đã tắt" ngay khi model xin ⇒ lỗi). Mốc đúng là: công cụ của lượt sát cuối ĐÃ CHẠY XONG ⇒ `state["het_cong_cu"]` (đặt trong `bao`).
        state = {"hit_max_turns": False, "con_luot_fn": con_luot_fn, "het_cong_cu": False, "liet_ke_con_luot": getattr(liet_ke_fn, "con_luot", None),
                 "an_cong_cu": not (canh_bao_vong is not None or canh_bao_vong_con_lai)}
        # Đợt 4A (`canh_bao_vong_con_lai`): giữ nguyên danh sách `tools` cố định mọi vòng (không rút tool qua `is_enabled`) để bảo toàn KV-cache prefix.
        con_vong_fn = None if (vong_cuoi is None or canh_bao_vong is not None or canh_bao_vong_con_lai) else (lambda: not state["het_cong_cu"])
        state["con_vong_fn"] = con_vong_fn

        def on_max_turns(_input) -> AnswerOutput:
            state["hit_max_turns"] = True
            return AnswerOutput(answer=INSUFFICIENT_ANSWER)

        # Hết lượt tìm (plan 12/11): `con_luot_fn` có ⇒ SDK hỏi lại hàm này trước MỖI lượt gọi model; trả False ⇒ lượt đó không gửi `tim_kho`
        # (model phải viết ngay). Không truyền ⇒ dựng công cụ y như trước (chuỗi gửi model giống byte).
        # Vòng cuối chỉ viết (cờ `vong_cuoi_chi_viet`, 21/11): `con_vong_fn` có ⇒ MỌI công cụ thêm điều kiện đó; nó trả False ở vòng cuối cùng của lượt ⇒
        # vòng đó không gửi công cụ nào, model viết từ bằng chứng đã có thay vì hết vòng. Không truyền cả hai ⇒ không có `is_enabled` (giống byte).
        def mo(*dieu_kien) -> dict:
            if canh_bao_vong is not None or canh_bao_vong_con_lai:
                return {}
            dk = [f for f in (*dieu_kien, con_vong_fn) if f is not None]
            return {"is_enabled": lambda _context, _agent: all(f() for f in dk)} if dk else {}

        def bao(fn):
            """Bọc kết quả tool để chèn thông báo cuối output khi sắp chạm giới hạn vòng (`vong_cuoi` hoặc `canh_bao_vong`)."""
            if con_vong_fn is None and canh_bao_vong is None:
                return fn

            @functools.wraps(fn)
            async def chay(*args, **kwargs):
                ket_qua = fn(*args, **kwargs)
                if inspect.isawaitable(ket_qua):
                    ket_qua = await ket_qua
                if con_vong_fn is not None:
                    call_log, so_vong = vong_cuoi
                    if len(call_log.calls) < so_vong - 1:  # chưa phải lượt công cụ sát cuối: lần gọi model kế vẫn còn công cụ
                        return ket_qua
                    state["het_cong_cu"] = True  # lần gọi model kế là lần cuối của lượt ⇒ không còn công cụ, và model được báo ngay trong kết quả này
                    if not isinstance(ket_qua, str):  # chỉ thẻ hỏi lại của công cụ lịch (dict) — nó dừng lượt ngay, không còn lần gọi model nào để báo
                        return ket_qua
                    state["bao_vong_cuoi"] = True
                    return f"{ket_qua}\n\n{TOOL_VONG_CUOI_TEXT}"
                call_log, so_vong = canh_bao_vong
                con_lai = so_vong - len(call_log.calls)
                if isinstance(ket_qua, str) and con_lai <= 2:
                    state["bao_nhac_vong"] = con_lai
                    return f"{ket_qua}\n\n{nhac_vong_con_lai(con_lai)}"
                return ket_qua
            return chay

        tools = [function_tool(bao(tool_fn), name_override="tim_kho", failure_error_function=None, **mo(con_luot_fn))]
        extra = {"tool_use_behavior": "stop_on_first_tool"} if stop_on_first_tool else {}
        if nhieu_y:  # cờ `cau_nhieu_y`: lời dặn theo ý; không truyền ⇒ hai bản cũ (chuỗi gửi model giống byte)
            base = self.assistant_history_agent_nhieu_y if history else self.assistant_agent_nhieu_y
        else:
            base = self.assistant_history_agent if history else self.assistant_agent
        static_instr = self.assistant_instructions_for(history, nhieu_y=nhieu_y)
        kdbc = kiem_du_bang_chung or self.kiem_du_bang_chung
        if kdbc and KIEM_DU_BANG_CHUNG_NOTE not in static_instr:
            extra["instructions"] = them_kiem_du_bang_chung(static_instr)
        if lich_trinh_fn is not None:  # B5 D1: công cụ thứ hai; mô tả ngắn, không đổi lời dặn (D7); dừng lượt chỉ khi code trả thẻ hỏi lại (D15)
            tools.append(function_tool(bao(lich_trinh_fn), name_override="lich_trinh", description_override=LICH_TRINH_MO_TA, failure_error_function=None, **mo()))
            extra = {**extra, "tool_use_behavior": _dung_khi_hoi_lai}
        if thoi_tiet_fn is not None:  # B5b D4: chỉ khi code thấy từ khoá thời tiết (lượt khác ⇒ danh sách công cụ như trước)
            tools.append(function_tool(bao(thoi_tiet_fn), name_override="thoi_tiet", description_override=getattr(thoi_tiet_fn, "mo_ta", THOI_TIET_MO_TA),
                                       failure_error_function=None, **mo()))  # bản cờ `bao_lu_cong_cu` gắn `mo_ta` riêng
        if ngay_lich_fn is not None:  # Phase 9 T1: chỉ khi code thấy từ chỉ ngày (lượt khác ⇒ danh sách công cụ như trước)
            tools.append(function_tool(bao(ngay_lich_fn), name_override="ngay_lich", description_override=NGAY_LICH_MO_TA, failure_error_function=None, **mo()))
        if khoang_cach_fn is not None:  # 16/11: chỉ khi code thấy từ khoá khoảng cách; mô tả (luật + danh sách mã) nằm ở docstring của hàm
            tools.append(function_tool(bao(khoang_cach_fn), name_override="khoang_cach", failure_error_function=None, **mo()))
        # Nấc 2B (`cong_cong_cu == "linh_hoat"`): khử lặp bảng 40 địa điểm (giữ ở `khoang_cach`, fallback `gan_diem` rồi `so_sanh_diem_den`)
        # và gắn `prompt_cache_key` cố định theo biến thể để tối đa prompt caching.
        nguon_bang = "khoang_cach" if khoang_cach_fn is not None else ("gan_diem" if gan_diem_fn is not None else None)
        if gan_diem_fn is not None:  # cờ `gan_diem` (21/11): những gì ở gần một điểm, code tính; mô tả nằm ở docstring của hàm; cờ tắt ⇒ danh sách như cũ
            gd_mo_ta = gan_diem_fn.mo_ta_ngan("khoang_cach") if (linh_hoat and khoang_cach_fn is not None and hasattr(gan_diem_fn, "mo_ta_ngan")) else None
            tools.append(function_tool(bao(gan_diem_fn), name_override="gan_diem",
                                       **({"description_override": gd_mo_ta} if gd_mo_ta else {}),
                                       failure_error_function=None, **mo()))
        if liet_ke_fn is not None:  # cờ `liet_ke_bai` (21/11): liệt kê bài theo nhóm / cụm từ, code trả lời; cờ tắt ⇒ danh sách công cụ như cũ. Ẩn khi đã dùng đủ số
            # lần (`con_luot` của chính công cụ) HOẶC ở vòng cuối chỉ viết — cùng hàm gom điều kiện `mo` với mọi công cụ khác
            tools.append(function_tool(bao(liet_ke_fn), name_override="liet_ke_bai", description_override=LIET_KE_MO_TA, failure_error_function=None,
                                       **mo(state["liet_ke_con_luot"])))
        if mua_nang_fn is not None:  # Đợt 2 (cờ `goi_y_mua_nang`): gợi ý điểm trong nhà / có mái che theo buổi & cụm khi mưa hoặc nắng nóng
            if toi_uu_dot2_va_viet_lai:
                mn_mo_ta = (
                    mua_nang_fn.mo_ta_ngan(nguon_bang, toi_uu=True)
                    if (linh_hoat and nguon_bang is not None and hasattr(mua_nang_fn, "mo_ta_ngan"))
                    else getattr(mua_nang_fn, "mo_ta_toi_uu", None)
                )
            else:
                mn_mo_ta = None
            tools.append(function_tool(bao(mua_nang_fn), name_override="goi_y_phuong_an_mua_nang",
                                       **({"description_override": mn_mo_ta} if mn_mo_ta else {}),
                                       failure_error_function=None, **mo()))
        if so_sanh_fn is not None:  # Đợt 2 (cờ `so_sanh_diem_den`): so sánh thực dụng 2–3 điểm từ dữ liệu cấu trúc
            if toi_uu_dot2_va_viet_lai:
                ss_mo_ta = (
                    so_sanh_fn.mo_ta_ngan(nguon_bang, toi_uu=True)
                    if (linh_hoat and nguon_bang is not None and hasattr(so_sanh_fn, "mo_ta_ngan"))
                    else getattr(so_sanh_fn, "mo_ta_toi_uu", None)
                )
            else:
                ss_mo_ta = so_sanh_fn.mo_ta_ngan(nguon_bang) if (linh_hoat and nguon_bang is not None and hasattr(so_sanh_fn, "mo_ta_ngan")) else None
            tools.append(function_tool(bao(so_sanh_fn), name_override="so_sanh_diem_den",
                                       **({"description_override": ss_mo_ta} if ss_mo_ta else {}),
                                       failure_error_function=None, **mo()))
        if tinh_ve_fn is not None:  # Đợt 6 (cờ `tinh_ve_tham_quan`): tính vé lẻ/combo + ngày lễ + kịp giờ đóng cửa
            tv_mo_ta = getattr(tinh_ve_fn, "mo_ta_toi_uu", None) if toi_uu_dot2_va_viet_lai else None
            tools.append(function_tool(bao(tinh_ve_fn), name_override="tinh_ve_va_gio_tham_quan",
                                       **({"description_override": tv_mo_ta} if tv_mo_ta else {}),
                                       failure_error_function=None, **mo()))
        if goi_y_luu_tru_fn is not None:  # Đợt 6 (cờ `goi_y_luu_tru`): gợi ý lưu trú theo khu/hạng/điểm + OTA deep link
            lt_mo_ta = (
                goi_y_luu_tru_fn.mo_ta_ngan(nguon_bang, toi_uu=toi_uu_dot2_va_viet_lai)
                if (linh_hoat and nguon_bang is not None and hasattr(goi_y_luu_tru_fn, "mo_ta_ngan"))
                else None
            )
            tools.append(function_tool(bao(goi_y_luu_tru_fn), name_override="goi_y_luu_tru",
                                       **({"description_override": lt_mo_ta} if lt_mo_ta else {}),
                                       failure_error_function=None, **mo()))
        if linh_hoat:
            ver = "lh_v1"
            cache_key = {
                (False, False): f"hue_assistant_{ver}",
                (False, True): f"hue_assistant_hist_{ver}",
                (True, False): f"hue_assistant_ny_{ver}",
                (True, True): f"hue_assistant_hist_ny_{ver}",
            }[(bool(nhieu_y), bool(history))]
            suffix = (
                ("_kdbc" if kdbc else "")
                + ("_d2" if toi_uu_dot2_va_viet_lai else "")
                + ("_tv" if tinh_ve_fn is not None else "")
                + ("_lt" if goi_y_luu_tru_fn is not None else "")
                + ("_81a" if self.dinh_tuyen_gpt6 else "")
                + ("_81b" if self.tro_ly_cau_noi_gpt6 else "")
            )
            extra["model_settings"] = dataclasses.replace(
                base.model_settings,
                extra_args={**(base.model_settings.extra_args or {}), "prompt_cache_key": f"{cache_key}{suffix}"},
            )
        return base.clone(tools=tools, **extra), {"max_turns": on_max_turns}, state

    async def generate_with_tools(self, user_prompt: str, tool_fn, call_log: "CallLog | None" = None, history=(), lich_trinh_fn=None,
                                  thoi_tiet_fn=None, ngay_lich_fn=None, con_luot_fn=None, nhieu_y: bool = False, khoang_cach_fn=None, liet_ke_fn=None, gan_diem_fn=None,
                                  mua_nang_fn=None, so_sanh_fn=None, tinh_ve_fn=None, goi_y_luu_tru_fn=None, linh_hoat: bool = False, vong_cuoi_chi_viet: bool = False,
                                  kiem_du_bang_chung: bool = False, canh_bao_vong_con_lai: bool = False,
                                  toi_uu_dot2_va_viet_lai: bool = False) -> GeneratedText:
        """B2 D5 không stream: trợ lý tự gọi `tim_kho` (≤ `ASSISTANT_MAX_TURNS` lượt). Chạm trần ⇒ câu từ chối + `hit_max_turns`."""
        started = time.monotonic()
        call_log = call_log if call_log is not None else CallLog()
        so_vong = max_turns_for(ngay_lich_fn, khoang_cach_fn, self.max_turns, liet_ke_fn, gan_diem_fn, mua_nang_fn, so_sanh_fn,
                                tinh_ve_fn=tinh_ve_fn, goi_y_luu_tru_fn=goi_y_luu_tru_fn)  # cùng con số với `max_turns` của lần chạy — lệch một vòng là nhận nhầm vòng cuối
        agent, handlers, state = self._assistant_for(tool_fn, history=history, lich_trinh_fn=lich_trinh_fn, thoi_tiet_fn=thoi_tiet_fn, ngay_lich_fn=ngay_lich_fn,
                                                     con_luot_fn=con_luot_fn, nhieu_y=nhieu_y, khoang_cach_fn=khoang_cach_fn, liet_ke_fn=liet_ke_fn,
                                                     gan_diem_fn=gan_diem_fn, mua_nang_fn=mua_nang_fn, so_sanh_fn=so_sanh_fn,
                                                     tinh_ve_fn=tinh_ve_fn, goi_y_luu_tru_fn=goi_y_luu_tru_fn, linh_hoat=linh_hoat,
                                                     vong_cuoi=(call_log, so_vong) if vong_cuoi_chi_viet else None,
                                                     kiem_du_bang_chung=kiem_du_bang_chung,
                                                     canh_bao_vong=(call_log, so_vong) if canh_bao_vong_con_lai else None,
                                                     toi_uu_dot2_va_viet_lai=toi_uu_dot2_va_viet_lai)
        try:
            result = await self._run(agent, with_history(user_prompt, history), call_log, self.timeout, max_turns=so_vong,
                                     error_handlers=handlers)
        except GenerationError as exc:
            if not self.xin_cong_cu_da_an(exc.__cause__, state):
                raise
            result = None
        return self._tools_result(result, started, call_log, state)

    @staticmethod
    def xin_cong_cu_da_an(exc: BaseException | None, state: dict) -> bool:
        """Model xin `tim_kho` ở lượt công cụ đã ẩn vì hết lượt tìm ⇒ SDK ném `ModelBehaviorError` ("Tool tim_kho not found"; probe 12/11, cả đường
        thường lẫn stream). Đúng ca đó ⇒ đánh dấu lượt và trả True: nơi gọi không coi là lỗi, `_tools_result` trả câu từ chối cố định như nhánh chạm
        `max_turns`. Lỗi hành vi model khác (vd Invalid JSON khi tool đang bật), hoặc công cụ chưa bị ẩn ⇒ False (vẫn là lỗi)."""
        if not isinstance(exc, ModelBehaviorError):
            return False
        msg = str(exc)
        la_loi_an = msg.startswith("Tool ") and ("not found" in msg or "disabled" in msg)
        if not la_loi_an:
            return False
        con_vong_fn = state.get("con_vong_fn")
        da_an = state.get("an_cong_cu", True) and any(
            fn is not None and not fn() and ten in msg  # `liet_ke_bai` cũng bị ẩn khi dùng đủ số lần (cờ `liet_ke_bai`)
            for fn, ten in ((state.get("con_luot_fn"), "tim_kho"), (state.get("liet_ke_con_luot"), "liet_ke_bai"))
        )
        if da_an:
            state["xin_cong_cu_da_an"] = True
            return True
        # vòng cuối chỉ viết: model vẫn xin một công cụ (bất kỳ) đã ẩn ở vòng cuối ⇒ như chạm trần vòng hôm nay (câu từ chối cố định), không thành lỗi
        if con_vong_fn is not None and not con_vong_fn():
            state["xin_cong_cu_da_an"] = True
            return True
        return False

    def _tools_result(self, result, started: float, call_log: "CallLog", state: dict) -> GeneratedText:
        """Kết quả lượt trợ lý có công cụ. Dừng ở thẻ hỏi lại (B5 D15, đường B4 D8) ⇒ `final_output` là dict công cụ trả ⇒ đọc **trước** khi ép
        `AnswerOutput`."""
        da_bao = bool(state.get("bao_vong_cuoi"))  # cờ `vong_cuoi_chi_viet` tắt ⇒ luôn False (giá trị mặc định của trường)
        if state.get("xin_cong_cu_da_an"):  # hết lượt tìm mà model vẫn xin `tim_kho`: không có chữ model ⇒ câu từ chối cố định (như `max_turns`)
            return dataclasses.replace(self._generated_text(result, INSUFFICIENT_ANSWER, started, call_log), hit_max_turns=True, bao_vong_cuoi=da_bao)
        output = getattr(result, "final_output", None)
        if isinstance(output, dict) and "loai" in output:
            return dataclasses.replace(self._generated_text(result, "", started, call_log), clarify=output)
        text = parse_structured_output(output, AnswerOutput)
        return dataclasses.replace(self._generated_text(result, text, started, call_log), hit_max_turns=state["hit_max_turns"], bao_vong_cuoi=da_bao)

    def start_tools_stream(self, user_prompt: str, tool_fn, history=(), lich_trinh_fn=None, thoi_tiet_fn=None, ngay_lich_fn=None,
                           con_luot_fn=None, nhieu_y: bool = False, khoang_cach_fn=None, liet_ke_fn=None, gan_diem_fn=None,
                           mua_nang_fn=None, so_sanh_fn=None, tinh_ve_fn=None, goi_y_luu_tru_fn=None, linh_hoat: bool = False, vong_cuoi_chi_viet: bool = False,
                           kiem_du_bang_chung: bool = False, canh_bao_vong_con_lai: bool = False,
                           toi_uu_dot2_va_viet_lai: bool = False) -> tuple[RunResultStreaming, "CallLog", dict]:
        """Như `generate_with_tools` nhưng stream; trả kèm `state` của lượt (cờ `hit_max_turns`) cho `finish_answer_stream`."""
        call_log = CallLog()
        so_vong = max_turns_for(ngay_lich_fn, khoang_cach_fn, self.max_turns, liet_ke_fn, gan_diem_fn, mua_nang_fn, so_sanh_fn,
                                tinh_ve_fn=tinh_ve_fn, goi_y_luu_tru_fn=goi_y_luu_tru_fn)  # cùng con số với `max_turns` của lần chạy — lệch một vòng là nhận nhầm vòng cuối
        agent, handlers, state = self._assistant_for(tool_fn, history=history, lich_trinh_fn=lich_trinh_fn, thoi_tiet_fn=thoi_tiet_fn, ngay_lich_fn=ngay_lich_fn,
                                                     con_luot_fn=con_luot_fn, nhieu_y=nhieu_y, khoang_cach_fn=khoang_cach_fn, liet_ke_fn=liet_ke_fn,
                                                     gan_diem_fn=gan_diem_fn, mua_nang_fn=mua_nang_fn, so_sanh_fn=so_sanh_fn,
                                                     tinh_ve_fn=tinh_ve_fn, goi_y_luu_tru_fn=goi_y_luu_tru_fn, linh_hoat=linh_hoat,
                                                     vong_cuoi=(call_log, so_vong) if vong_cuoi_chi_viet else None,
                                                     kiem_du_bang_chung=kiem_du_bang_chung,
                                                     canh_bao_vong=(call_log, so_vong) if canh_bao_vong_con_lai else None,
                                                     toi_uu_dot2_va_viet_lai=toi_uu_dot2_va_viet_lai)
        result = Runner.run_streamed(agent, input=with_history(user_prompt, history), max_turns=so_vong, run_config=_run_config(), hooks=call_log,
                                     error_handlers=handlers)
        return result, call_log, state

    async def first_tool_search(self, user_prompt: str, tool_fn, call_log: "CallLog") -> None:
        """Harness tầng tìm V2 (plan D6): trợ lý chạy tới lần gọi `tim_kho` đầu rồi dừng (`stop_on_first_tool`), không viết câu trả lời.
        Kết quả tìm nằm ở trace mà công cụ ghi; model không gọi ⇒ trace không có lần tìm nào."""
        agent, handlers, _ = self._assistant_for(tool_fn, stop_on_first_tool=True)
        await self._run(agent, user_prompt, call_log, self.timeout, max_turns=self.max_turns, error_handlers=handlers)

    async def generate_chat(self, query: str, call_log: "CallLog | None" = None, history=()) -> GeneratedText:
        """Trò chuyện (B1 D4): lời dặn riêng, không ngữ cảnh kho."""
        return await self._execute_agent(self.chat_agent, with_history(query.strip(), history), AnswerOutput, call_log)

    async def generate_web_section(self, user_prompt: str, call_log: "CallLog | None" = None) -> GeneratedText:
        """B6 D4: mục "Từ web" từ câu hỏi + đoạn trích (`tra_web.dau_vao_model`). Một lần gọi, không lịch sử; lỗi ⇒ `GenerationError`."""
        if not self.noi_dung_dai_gpt6:
            return await self._execute_agent(self.web_agent, user_prompt, AnswerOutput, call_log)
        started = time.monotonic()
        call_log = call_log if call_log is not None else CallLog()
        result = await self._run(self.web_agent, user_prompt, call_log, self.timeout)
        parsed = _validate_structured_model(getattr(result, "final_output", None), WebSectionOutput)
        text = (parsed.answer or "").strip()
        if not text:
            raise GenerationError("OpenAI generation returned empty structured content")
        return dataclasses.replace(self._generated_text(result, text, started, call_log), suc_khoe=bool(parsed.suc_khoe))

    def start_chat_stream(self, query: str, history=()) -> tuple[RunResultStreaming, "CallLog"]:
        return self._start_stream(self.chat_agent, with_history(query.strip(), history))

    async def _execute_agent(
        self, agent: Agent, user_prompt: "str | list[dict]", expected_type: type[BaseModel], call_log: "CallLog | None" = None
    ) -> GeneratedText:
        started = time.monotonic()
        call_log = call_log if call_log is not None else CallLog()
        result = await self._run(agent, user_prompt, call_log, self.timeout)

        # Extract structured output strictly - fail closed
        final_output = getattr(result, "final_output", None)
        text = parse_structured_output(final_output, expected_type)
        return self._generated_text(result, text, started, call_log)

    def _generated_text(self, result: Any, text: str, started: float, call_log: CallLog) -> GeneratedText:
        """Usage + metadata của một lượt đã xong (`Runner.run` hoặc `Runner.run_streamed` đọc hết) ⇒ `GeneratedText`."""
        # Extract usage and response metadata
        response_id = None
        input_tokens = None
        output_tokens = None
        total_tokens = None
        reasoning_tokens = None
        cached_tokens = cache_write_tokens = None
        finish_reason = None
        if hasattr(result, "raw_responses") and result.raw_responses:
            last_resp = result.raw_responses[-1]
            response_id = getattr(last_resp, "response_id", None)
            # B2 D10: token = tổng mọi lần gọi của lượt (vòng công cụ nhiều lần gọi); một lần gọi ⇒ đúng số như trước. Từng lần: `llm_calls`.
            usages = [u for u in (getattr(r, "usage", None) for r in result.raw_responses) if u]
            if usages:
                input_tokens = _sum_or_none(getattr(u, "input_tokens", None) for u in usages)
                output_tokens = _sum_or_none(getattr(u, "output_tokens", None) for u in usages)
                total_tokens = _sum_or_none(getattr(u, "total_tokens", None) for u in usages)
                reasoning_tokens = _sum_or_none(getattr(getattr(u, "output_tokens_details", None), "reasoning_tokens", None) for u in usages)
                caches = [input_cache_tokens(u) for u in usages]
                cached_tokens = _sum_or_none(c[0] for c in caches)
                cache_write_tokens = _sum_or_none(c[1] for c in caches)
            choices = getattr(last_resp, "choices", None)
            if choices and len(choices) > 0:
                finish_reason = getattr(choices[0], "finish_reason", None)
        if not response_id:
            response_id = getattr(result, "last_response_id", None)

        latency_ms = round((time.monotonic() - started) * 1000)

        return GeneratedText(
            text=text,
            response_id=response_id,
            model=self.model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            latency_ms=latency_ms,
            finish_reason=finish_reason,
            reasoning_tokens=reasoning_tokens,
            cached_tokens=cached_tokens,
            cache_write_tokens=cache_write_tokens,
            llm_calls=tuple(call_log.calls),
        )

    def _answer_agent_for(self, bieu_mau: bool, kiem_du_bang_chung: bool) -> Agent:
        if bieu_mau:
            return self.bieu_mau_agent
        if (kiem_du_bang_chung or self.kiem_du_bang_chung) and KIEM_DU_BANG_CHUNG_NOTE not in self.answer_agent.instructions:
            return self.answer_agent.clone(instructions=them_kiem_du_bang_chung(self.answer_agent.instructions))
        return self.answer_agent

    async def generate_answer(self, query: str, context: str, today: str | None = None, call_log: "CallLog | None" = None,
                              history=(), bieu_mau: bool = False, kiem_du_bang_chung: bool = False) -> GeneratedText:
        """`bieu_mau`: lượt biểu mẫu (cổng D3) ⇒ `bieu_mau_agent`; mặc định = `answer_agent` như cũ."""
        if not query or not query.strip():
            raise ValueError("Query must not be empty or blank")
        return await self._execute_agent(
            self._answer_agent_for(bieu_mau, kiem_du_bang_chung),
            with_history(build_answer_input(query, context, today), history),
            AnswerOutput,
            call_log,
        )

    def _start_stream(self, agent: Agent, user_prompt: "str | list[dict]") -> tuple[RunResultStreaming, "CallLog"]:
        call_log = CallLog()
        result = Runner.run_streamed(agent, input=user_prompt, max_turns=1, run_config=_run_config(), hooks=call_log)
        return result, call_log

    def start_answer_stream(self, query: str, context: str, today: str | None = None, history=(),
                            bieu_mau: bool = False, kiem_du_bang_chung: bool = False) -> tuple[RunResultStreaming, CallLog]:
        """Cùng agent + cùng tham số lần gọi như `generate_answer`, nhưng stream (spec streaming §4.3 bước 1). Trả ngay; model chạy
        trong lúc nơi gọi đọc `result.stream_events()` — nơi gọi tự đặt hạn giờ `self.timeout` cho cả vòng đọc và tự `cancel()`.
        `CallLog` của lượt trả kèm: nơi gọi đọc `calls` cả khi lượt bị ngắt / lỗi (chỉ có mục của lần gọi đã xong)."""
        if not query or not query.strip():
            raise ValueError("Query must not be empty or blank")
        return self._start_stream(self._answer_agent_for(bieu_mau, kiem_du_bang_chung), with_history(build_answer_input(query, context, today), history))

    def finish_answer_stream(self, result: RunResultStreaming, call_log: CallLog, started: float, state: dict | None = None) -> GeneratedText:
        """Sau khi `stream_events()` đã đọc hết: chữ cuối kiểm chặt như `generate_answer` (`parse_structured_output`) + usage.
        `started` lấy bằng `time.monotonic()` trước `start_answer_stream`. `state`: của `start_tools_stream` (cờ `hit_max_turns`)."""
        if state is not None:  # lượt có công cụ (có thể dừng ở thẻ hỏi lại — B5 D15)
            return self._tools_result(result, started, call_log, state)
        text = parse_structured_output(getattr(result, "final_output", None), AnswerOutput)
        return self._generated_text(result, text, started, call_log)

    async def generate_lich_v2(self, prompt: str, call_log: "CallLog | None" = None) -> tuple[GeneratedText, list[dict]]:
        """Lần gọi viết câu của lịch bản 2, không stream ⇒ (usage, mảng `{id_muc, cau}`)."""
        started = time.monotonic()
        call_log = call_log if call_log is not None else CallLog()
        result = await self._run(self.lich_v2_agent, prompt, call_log, self.timeout)
        return self._generated_text(result, "", started, call_log), parse_cau_lich(getattr(result, "final_output", None))

    async def hieu_sua(self, prompt: str, call_log: "CallLog", chua_ho_tro: bool = False, buoi_toi: bool = False, kem_hoi: bool = False,
                       bo_toi_hoi: bool = False) -> list:
        """Sửa lịch bản 2: câu người dùng + lịch hiện tại ⇒ danh sách `HanhDong` (rỗng = không phải câu sửa lịch). Lỗi ⇒ `GenerationError`.
        `chua_ho_tro` (cờ cùng tên) ⇒ agent có thêm hành động `chua_ho_tro`; `buoi_toi` (cờ `sua_lich_buoi_toi`, cần `chua_ho_tro`) ⇒ thêm buổi "toi";
        `kem_hoi` (cờ `sua_lich_kem_hoi`, cần `chua_ho_tro`) ⇒ thêm hành động `hoi_them` (nơi gọi tách nó ra khỏi các hành động sửa)."""
        # `bo_toi_hoi` (công tắc `bo_toi_hoi_lai`, cần đủ ba cờ kia): khuôn có thêm trường `cach_toi` cho lệnh bỏ một hoạt động buổi tối
        agent, khuon = ((self.sua_lich_toi_hoi_bo_agent, SuaLichOutputToiHoiBo) if chua_ho_tro and buoi_toi and kem_hoi and bo_toi_hoi else
                        (self.sua_lich_toi_hoi_agent, SuaLichOutputToiHoi) if chua_ho_tro and buoi_toi and kem_hoi else
                        (self.sua_lich_hoi_agent, SuaLichOutputHoi) if chua_ho_tro and kem_hoi else
                        (self.sua_lich_toi_agent, SuaLichOutputToi) if chua_ho_tro and buoi_toi else
                        (self.sua_lich_cht_agent, SuaLichOutputCHT) if chua_ho_tro else (self.sua_lich_agent, SuaLichOutput))
        result = await self._run(agent, prompt, call_log, self.sua_lich_timeout)
        output = getattr(result, "final_output", None)
        try:
            parsed = output if isinstance(output, khuon) else khuon.model_validate(output)
        except Exception as exc:
            raise GenerationError("Invalid edit-itinerary output") from exc
        if sum(h.loai != HOI_THEM for h in parsed.hanh_dong) > MAX_HANH_DONG:  # khuôn có `hoi_them` dài hơn một phần tử ⇒ giữ nguyên trần hành động SỬA
            raise GenerationError("Invalid edit-itinerary output")
        return list(parsed.hanh_dong)

    def start_lich_v2_stream(self, prompt: str) -> tuple[RunResultStreaming, CallLog]:
        return self._start_stream(self.lich_v2_agent, prompt)

    def finish_lich_v2_stream(self, result: RunResultStreaming, call_log: CallLog, started: float) -> tuple[GeneratedText, list[dict]]:
        return self._generated_text(result, "", started, call_log), parse_cau_lich(getattr(result, "final_output", None))

    async def trich_lap_lich_tu_do(self, query: str, today: str | None = None, call_log: "CallLog | None" = None) -> LapLichTuDoOutput:
        """Đợt 9 Nhịp 2b (`lap_lich_tu_do`): 1 lần gọi Structured Output (reasoning="low") trích ý định + tham số lập lịch Huế."""
        log = call_log if call_log is not None else CallLog()
        result = await self._run(self.lap_lich_tu_do_agent, build_lap_lich_input(query, today), log, self.sua_lich_timeout)
        output = getattr(result, "final_output", None)
        try:
            return output if isinstance(output, LapLichTuDoOutput) else (
                LapLichTuDoOutput.model_validate_json(output) if isinstance(output, str) else LapLichTuDoOutput.model_validate(output)
            )
        except Exception as exc:
            raise GenerationError("Invalid free-text schedule extraction output") from exc

    async def aclose(self) -> None:
        """Close AsyncOpenAI client connection (đường Bedrock: đóng kết nối của lớp dịch)."""
        if self.client is None:
            await self.responses_model.close()
            return
        await self.client.close()
