"""Tool-less OpenAI Agents SDK full-corpus answer generator facade and runner."""

import asyncio
import dataclasses
import logging
import os
import time
from collections.abc import Sequence
from typing import Any

from agents import Agent, OpenAIChatCompletionsModel, Runner, RunResultStreaming
from agents.exceptions import AgentsException, ModelBehaviorError
from core.schema import GenerationError
from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel

from llm import generation as _gen
from llm.bedrock_model import BedrockClaudeModel, BedrockError
from llm.freeform_planning import LapLichTuDoOutput, build_lap_lich_input
from llm.full_corpus_prompt import (
    ANSWER_SYSTEM_INSTRUCTIONS,
    KIEM_DU_BANG_CHUNG_NOTE,
    LUAT_TU_CHOI,
    NHIEU_Y_USER_HINT,
    build_answer_input,
    them_kiem_du_bang_chung,
)
from llm.generation import (
    ASSISTANT_MAX_TURNS,
    BIEU_MAU_REASONING,
    MAX_VONG_CONG_CU_TOI_DA,
    ROUTER_OUTPUTS,
    SO_TAY_OUTPUTS,
    AnswerOutput,
    CallLog,
    CauLichOutput,
    CauMuc,
    DanYHoSoOutput,
    DiLaiSoTayOutput,
    GeneratedText,
    MucDanYHoSo,
    MucDiemSoTayOutput,
    MucHoSoOutput,
    RouteOutput,
    RouteSearchOutput,
    RouteSplitOutput,
    StrictOutput,
    SuaLichOutput,
    SuaLichOutputCHT,
    SuaLichOutputHoi,
    SuaLichOutputToi,
    SuaLichOutputToiHoi,
    SuaLichOutputToiHoiBo,
    WebSectionOutput,
    YSoTay,
    call_entry,
    input_cache_tokens,
    max_turns_for,
    parse_cau_lich,
    parse_structured_output,
    with_history,
)
from llm.openai_retry_model import OpenAIGoiLaiModel, await_with_timeout_tracking
from llm.schedule_edit import HOI_THEM, MAX_HANH_DONG

logger = logging.getLogger("llm.full_corpus")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
_TRUTHY_ENV = frozenset({"1", "true", "yes"})

__all__ = [
    "ASSISTANT_MAX_TURNS", "AnswerOutput", "BIEU_MAU_REASONING", "CallLog", "CauLichOutput", "CauMuc",
    "DanYHoSoOutput", "DiLaiSoTayOutput", "GeneratedText", "GenerationError", "MAX_HANH_DONG",
    "MAX_VONG_CONG_CU_TOI_DA", "MucDanYHoSo", "MucDiemSoTayOutput", "MucHoSoOutput", "OpenAIFullCorpusGenerator",
    "ROUTER_OUTPUTS", "RouteOutput", "RouteSearchOutput", "RouteSplitOutput", "SO_TAY_OUTPUTS", "StrictOutput",
    "SuaLichOutput", "SuaLichOutputCHT", "SuaLichOutputHoi", "SuaLichOutputToi", "SuaLichOutputToiHoi",
    "SuaLichOutputToiHoiBo", "WebSectionOutput", "YSoTay", "call_entry", "input_cache_tokens", "max_turns_for",
    "parse_cau_lich", "parse_structured_output", "with_history",
]


class OpenAIFullCorpusGenerator:
    """Tool-less full-corpus generator using OpenAI Agents SDK."""

    def __init__(
        self, *, client: AsyncOpenAI | None, model: str, timeout: int = 45,
        answer_instructions: str = ANSWER_SYSTEM_INSTRUCTIONS, reasoning_effort: str | None = None,
        router_timeout: float = 10, bedrock_model: BedrockClaudeModel | None = None,
        sua_lich_reasoning: str = BIEU_MAU_REASONING, max_turns: int = ASSISTANT_MAX_TURNS,
        sua_lich_timeout: float | None = None, noi_khac: bool = False, siet_tro_chuyen: bool = False,
        kiem_du_bang_chung: bool = False, dinh_tuyen_gpt6: bool = False, tro_ly_cau_noi_gpt6: bool = False,
        noi_dung_dai_gpt6: bool = False, ho_so_muc_reasoning: str = BIEU_MAU_REASONING,
        cb_enabled: bool = False, fallback_model: Any = None, fallback_client: AsyncOpenAI | None = None,
    ) -> None:
        if ho_so_muc_reasoning not in ("low", "medium"):
            raise ValueError(f"ho_so_muc_reasoning must be 'low' or 'medium', got {ho_so_muc_reasoning!r}")
        self.client, self.model, self.fallback_client = client, model, fallback_client
        self.provider = "openai" if bedrock_model is None else bedrock_model.provider
        self.reasoning_effort = reasoning_effort
        self.chu_ve_mot_lan = bedrock_model is not None
        self.timeout, self.router_timeout, self.max_turns = timeout, router_timeout, max_turns
        self.sua_lich_timeout = router_timeout if sua_lich_timeout is None else sua_lich_timeout
        self.kiem_du_bang_chung = kiem_du_bang_chung
        self.dinh_tuyen_gpt6, self.tro_ly_cau_noi_gpt6 = dinh_tuyen_gpt6, tro_ly_cau_noi_gpt6
        self.noi_dung_dai_gpt6, self.ho_so_muc_reasoning = noi_dung_dai_gpt6, ho_so_muc_reasoning
        self.responses_model = (
            bedrock_model if bedrock_model is not None
            else OpenAIGoiLaiModel(
                model=self.model, openai_client=self.client, cb_enabled=cb_enabled, fallback_model=fallback_model
            )
        )
        cfg = _gen.AgentBuildConfig(
            answer_instructions=answer_instructions, reasoning_effort=reasoning_effort,
            use_bedrock=bedrock_model is not None, sua_lich_reasoning=sua_lich_reasoning,
            noi_khac=noi_khac, siet_tro_chuyen=siet_tro_chuyen, kiem_du_bang_chung=kiem_du_bang_chung,
            dinh_tuyen_gpt6=dinh_tuyen_gpt6, tro_ly_cau_noi_gpt6=tro_ly_cau_noi_gpt6,
            noi_dung_dai_gpt6=noi_dung_dai_gpt6, ho_so_muc_reasoning=ho_so_muc_reasoning, luat_tu_choi=LUAT_TU_CHOI,
        )
        for attr, val in _gen.build_agent_bundle(self.responses_model, cfg).items():
            setattr(self, attr, val)

    @classmethod
    def from_environment(
        cls, settings: dict[str, Any], *, answer_instructions: str = ANSWER_SYSTEM_INSTRUCTIONS,
        reasoning_effort: str | None = None,
    ) -> "OpenAIFullCorpusGenerator":
        """Instantiate generator from settings and process environment fail-closed."""
        config = settings.get("full_corpus_generation", {})
        timeout = config.get("timeout_seconds", 45)
        asst = settings.get("assistant") or {}
        common = {
            "timeout": timeout, "answer_instructions": answer_instructions, "reasoning_effort": reasoning_effort,
            "router_timeout": asst.get("router_timeout_seconds", 10),
            "max_turns": asst.get("so_vong_cong_cu", ASSISTANT_MAX_TURNS),
            "noi_khac": bool(asst.get("noi_khac_tu_choi", False)),
            "siet_tro_chuyen": bool(asst.get("siet_tro_chuyen", False)),
            "kiem_du_bang_chung": bool(asst.get("kiem_du_bang_chung", False)),
            "dinh_tuyen_gpt6": bool(asst.get("dinh_tuyen_gpt6", False)),
            "tro_ly_cau_noi_gpt6": bool(asst.get("tro_ly_cau_noi_gpt6", False)),
            "noi_dung_dai_gpt6": bool(asst.get("noi_dung_dai_gpt6", False)),
            "ho_so_muc_reasoning": str(asst.get("ho_so_muc_reasoning", BIEU_MAU_REASONING)),
        }
        if config.get("provider") == "bedrock":
            bdr = config["bedrock"]
            creds_file = os.getenv(bdr["creds_file_env"], "").strip()
            if not creds_file:
                raise GenerationError(f"{bdr['creds_file_env']} is missing from environment")
            bdr_model = BedrockClaudeModel(
                model=bdr["model"], region=bdr["region"], creds_file=creds_file, timeout=timeout,
                max_tokens=bdr["max_tokens"], reasoning_default=bdr["reasoning_default"],
            )
            return cls(
                client=None, model=bdr["model"], sua_lich_timeout=bdr["sua_lich_timeout_seconds"],
                bedrock_model=bdr_model, sua_lich_reasoning=bdr["reasoning_sua_lich"], **common,
            )

        api_key_env = config.get("api_key_env", "OPENAI_API_KEY")
        api_key = os.getenv(api_key_env, "").strip()
        if not api_key:
            raise GenerationError(f"{api_key_env} is missing from environment")
        client = AsyncOpenAI(api_key=api_key, timeout=timeout, max_retries=0)
        cb_enabled = os.getenv("HUE_CB_ENABLED", "").strip().lower() in _TRUTHY_ENV
        openrouter_key = os.getenv("OPENROUTER_API_KEY", "").strip()
        # Chỉ bật adapter OpenRouter khi đặt rõ cả OPENROUTER_API_KEY lẫn HUE_FALLBACK_MODEL (vd. qwen/qwen4-35b-a3b).
        fallback_model_name = os.getenv("HUE_FALLBACK_MODEL", "").strip()
        fallback_client = fallback_model = None
        if openrouter_key and fallback_model_name:
            fallback_client = AsyncOpenAI(
                base_url=OPENROUTER_BASE_URL, api_key=openrouter_key, timeout=timeout, max_retries=0
            )
            fallback_model = OpenAIChatCompletionsModel(model=fallback_model_name, openai_client=fallback_client)
        return cls(
            client=client, model=config.get("model", "gpt-6-luna"),
            cb_enabled=cb_enabled, fallback_model=fallback_model, fallback_client=fallback_client, **common,
        )

    async def _run(
        self, agent: Agent, user_prompt: str | list[dict], call_log: CallLog, timeout: float, *,
        max_turns: int = 1, error_handlers: dict | None = None,
    ):
        extra = {} if error_handlers is None else {"error_handlers": error_handlers}
        try:
            coro = Runner.run(
                agent, input=user_prompt, max_turns=max_turns, run_config=_gen.run_config(), hooks=call_log, **extra
            )
            return await await_with_timeout_tracking(coro, timeout)
        except asyncio.TimeoutError as exc:
            raise GenerationError(f"OpenAI generation timed out after {timeout}s") from exc
        except (AgentsException, OpenAIError) as exc:
            raise GenerationError("OpenAI generation failed") from exc
        except BedrockError:
            raise
        except Exception as exc:
            raise GenerationError("OpenAI generation encountered unexpected failure") from exc

    def assistant_instructions_for(self, history, *, nhieu_y: bool = False) -> str:
        """Lời dặn trợ lý thật sự gửi đi ở lượt này (B3 D5)."""
        if nhieu_y and hasattr(self, "assistant_instructions_nhieu_y"):
            return self.assistant_history_instructions_nhieu_y if history else self.assistant_instructions_nhieu_y
        return self.assistant_history_instructions if history else self.assistant_instructions

    async def viet_so_tay(self, loai: str, prompt: str, call_log: CallLog) -> dict:
        result = await self._run(self.so_tay_agents[loai], prompt, call_log, self.timeout)
        parsed = _gen.validate_model_output(
            getattr(result, "final_output", None), SO_TAY_OUTPUTS[loai], "Invalid handbook section output"
        )
        return parsed.model_dump()

    async def route(self, query: str, call_log: CallLog, history=()) -> str:
        agent = self.router_history_agent if history else self.router_agent
        result = await self._run(agent, with_history(query.strip(), history), call_log, self.router_timeout)
        return _gen.validate_model_output(
            getattr(result, "final_output", None), RouteOutput, "Invalid router output"
        ).route

    async def route_search(self, query: str, call_log: CallLog, variant: str) -> tuple[str, list[str]]:
        output_type = ROUTER_OUTPUTS[variant][0]
        result = await self._run(self.router_search_agents[variant], query.strip(), call_log, self.router_timeout)
        parsed = _gen.validate_model_output(getattr(result, "final_output", None), output_type, "Invalid router output")
        queries = [parsed.cau_tim] if isinstance(parsed.cau_tim, str) else list(parsed.cau_tim)
        return parsed.route, queries

    def _assistant_for(
        self, tool_fn, *, stop_on_first_tool: bool = False, history=(), lich_trinh_fn=None,
        thoi_tiet_fn=None, ngay_lich_fn=None, con_luot_fn=None, nhieu_y: bool = False,
        khoang_cach_fn=None, liet_ke_fn=None, gan_diem_fn=None, mua_nang_fn=None,
        so_sanh_fn=None, tinh_ve_fn=None, goi_y_luu_tru_fn=None, linh_hoat: bool = False,
        vong_cuoi: tuple[CallLog, int] | None = None, kiem_du_bang_chung: bool = False,
        canh_bao_vong: tuple[CallLog, int] | None = None, canh_bao_vong_con_lai: bool = False,
        toi_uu_dot2_va_viet_lai: bool = False,
    ) -> tuple[Agent, dict, dict]:
        return _gen.build_turn_assistant(
            self, tool_fn, stop_on_first_tool=stop_on_first_tool, history=history,
            lich_trinh_fn=lich_trinh_fn, thoi_tiet_fn=thoi_tiet_fn, ngay_lich_fn=ngay_lich_fn,
            con_luot_fn=con_luot_fn, nhieu_y=nhieu_y, khoang_cach_fn=khoang_cach_fn,
            liet_ke_fn=liet_ke_fn, gan_diem_fn=gan_diem_fn, mua_nang_fn=mua_nang_fn,
            so_sanh_fn=so_sanh_fn, tinh_ve_fn=tinh_ve_fn, goi_y_luu_tru_fn=goi_y_luu_tru_fn,
            linh_hoat=linh_hoat, vong_cuoi=vong_cuoi, kiem_du_bang_chung=kiem_du_bang_chung,
            canh_bao_vong=canh_bao_vong, canh_bao_vong_con_lai=canh_bao_vong_con_lai,
            toi_uu_dot2_va_viet_lai=toi_uu_dot2_va_viet_lai,
        )

    def _prepare_tools_turn(
        self, tool_fn, call_log: CallLog, history, kwargs: dict[str, Any]
    ) -> tuple[Agent, dict, dict, int]:
        so_vong = max_turns_for(
            kwargs["ngay_lich_fn"], kwargs["khoang_cach_fn"], self.max_turns, kwargs["liet_ke_fn"],
            kwargs["gan_diem_fn"], kwargs["mua_nang_fn"], kwargs["so_sanh_fn"],
            tinh_ve_fn=kwargs["tinh_ve_fn"], goi_y_luu_tru_fn=kwargs["goi_y_luu_tru_fn"],
        )
        vong_cuoi_chi_viet = kwargs.pop("vong_cuoi_chi_viet")
        canh_bao_vong_con_lai = kwargs["canh_bao_vong_con_lai"]
        agent, handlers, state = self._assistant_for(
            tool_fn, history=history,
            vong_cuoi=(call_log, so_vong) if vong_cuoi_chi_viet else None,
            canh_bao_vong=(call_log, so_vong) if canh_bao_vong_con_lai else None,
            **kwargs,
        )
        call_log.turn_agent = agent
        return agent, handlers, state, so_vong

    async def generate_with_tools(
        self, user_prompt: str, tool_fn, call_log: CallLog | None = None, history=(),
        lich_trinh_fn=None, thoi_tiet_fn=None, ngay_lich_fn=None, con_luot_fn=None,
        nhieu_y: bool = False, khoang_cach_fn=None, liet_ke_fn=None, gan_diem_fn=None,
        mua_nang_fn=None, so_sanh_fn=None, tinh_ve_fn=None, goi_y_luu_tru_fn=None,
        linh_hoat: bool = False, vong_cuoi_chi_viet: bool = False, kiem_du_bang_chung: bool = False,
        canh_bao_vong_con_lai: bool = False, toi_uu_dot2_va_viet_lai: bool = False,
    ) -> GeneratedText:
        started = time.monotonic()
        call_log = call_log if call_log is not None else CallLog()
        turn_kw = dict(
            lich_trinh_fn=lich_trinh_fn, thoi_tiet_fn=thoi_tiet_fn, ngay_lich_fn=ngay_lich_fn,
            con_luot_fn=con_luot_fn, nhieu_y=nhieu_y, khoang_cach_fn=khoang_cach_fn,
            liet_ke_fn=liet_ke_fn, gan_diem_fn=gan_diem_fn, mua_nang_fn=mua_nang_fn,
            so_sanh_fn=so_sanh_fn, tinh_ve_fn=tinh_ve_fn, goi_y_luu_tru_fn=goi_y_luu_tru_fn,
            linh_hoat=linh_hoat, vong_cuoi_chi_viet=vong_cuoi_chi_viet,
            kiem_du_bang_chung=kiem_du_bang_chung, canh_bao_vong_con_lai=canh_bao_vong_con_lai,
            toi_uu_dot2_va_viet_lai=toi_uu_dot2_va_viet_lai,
        )
        agent, handlers, state, so_vong = self._prepare_tools_turn(tool_fn, call_log, history, turn_kw)
        prompt_in = f"{user_prompt}{NHIEU_Y_USER_HINT}" if (linh_hoat and nhieu_y) else user_prompt
        try:
            result = await self._run(
                agent, with_history(prompt_in, history), call_log, self.timeout,
                max_turns=so_vong, error_handlers=handlers,
            )
        except GenerationError as exc:
            if not self.xin_cong_cu_da_an(exc.__cause__, state):
                raise
            result = None
        return self._tools_result(result, started, call_log, state)

    @staticmethod
    def xin_cong_cu_da_an(exc: BaseException | None, state: dict) -> bool:
        """Return True if model requested a tool already hidden by turn/quota limits."""
        if not isinstance(exc, ModelBehaviorError):
            return False
        msg = str(exc)
        if not (msg.startswith("Tool ") and ("not found" in msg or "disabled" in msg)):
            return False
        da_an = state.get("an_cong_cu", True) and any(
            fn is not None and not fn() and ten in msg
            for fn, ten in ((state.get("con_luot_fn"), "tim_kho"), (state.get("liet_ke_con_luot"), "liet_ke_bai"))
        )
        con_vong_fn = state.get("con_vong_fn")
        if da_an or (con_vong_fn is not None and not con_vong_fn()):
            state["xin_cong_cu_da_an"] = True
            return True
        return False

    def _tools_result(self, result, started: float, call_log: CallLog, state: dict) -> GeneratedText:
        return _gen.build_tools_result(result, started, call_log, state, self.model)

    def start_tools_stream(
        self, user_prompt: str, tool_fn, history=(), lich_trinh_fn=None, thoi_tiet_fn=None,
        ngay_lich_fn=None, con_luot_fn=None, nhieu_y: bool = False, khoang_cach_fn=None,
        liet_ke_fn=None, gan_diem_fn=None, mua_nang_fn=None, so_sanh_fn=None, tinh_ve_fn=None,
        goi_y_luu_tru_fn=None, linh_hoat: bool = False, vong_cuoi_chi_viet: bool = False,
        kiem_du_bang_chung: bool = False, canh_bao_vong_con_lai: bool = False,
        toi_uu_dot2_va_viet_lai: bool = False,
    ) -> tuple[RunResultStreaming, CallLog, dict]:
        call_log = CallLog()
        turn_kw = dict(
            lich_trinh_fn=lich_trinh_fn, thoi_tiet_fn=thoi_tiet_fn, ngay_lich_fn=ngay_lich_fn,
            con_luot_fn=con_luot_fn, nhieu_y=nhieu_y, khoang_cach_fn=khoang_cach_fn,
            liet_ke_fn=liet_ke_fn, gan_diem_fn=gan_diem_fn, mua_nang_fn=mua_nang_fn,
            so_sanh_fn=so_sanh_fn, tinh_ve_fn=tinh_ve_fn, goi_y_luu_tru_fn=goi_y_luu_tru_fn,
            linh_hoat=linh_hoat, vong_cuoi_chi_viet=vong_cuoi_chi_viet,
            kiem_du_bang_chung=kiem_du_bang_chung, canh_bao_vong_con_lai=canh_bao_vong_con_lai,
            toi_uu_dot2_va_viet_lai=toi_uu_dot2_va_viet_lai,
        )
        agent, handlers, state, so_vong = self._prepare_tools_turn(tool_fn, call_log, history, turn_kw)
        prompt_in = f"{user_prompt}{NHIEU_Y_USER_HINT}" if (linh_hoat and nhieu_y) else user_prompt
        result = Runner.run_streamed(
            agent, input=with_history(prompt_in, history), max_turns=so_vong,
            run_config=_gen.run_config(), hooks=call_log, error_handlers=handlers,
        )
        return result, call_log, state

    async def first_tool_search(self, user_prompt: str, tool_fn, call_log: CallLog) -> None:
        agent, handlers, _ = self._assistant_for(tool_fn, stop_on_first_tool=True)
        await self._run(agent, user_prompt, call_log, self.timeout, max_turns=self.max_turns, error_handlers=handlers)

    async def generate_chat(self, query: str, call_log: CallLog | None = None, history=()) -> GeneratedText:
        return await self._execute_agent(self.chat_agent, with_history(query.strip(), history), AnswerOutput, call_log)

    async def generate_history_recap(self, query: str, call_log: CallLog | None = None, history=()) -> GeneratedText:
        return await self._execute_agent(
            self.tom_tat_hoi_thoai_agent, with_history(query.strip(), history), AnswerOutput, call_log
        )

    async def generate_web_section(self, user_prompt: str, call_log: CallLog | None = None) -> GeneratedText:
        if not self.noi_dung_dai_gpt6:
            return await self._execute_agent(self.web_agent, user_prompt, AnswerOutput, call_log)
        started = time.monotonic()
        call_log = call_log if call_log is not None else CallLog()
        result = await self._run(self.web_agent, user_prompt, call_log, self.timeout)
        parsed = _gen.validate_structured_model(getattr(result, "final_output", None), WebSectionOutput)
        text = (parsed.answer or "").strip()
        if not text:
            raise GenerationError("OpenAI generation returned empty structured content")
        return dataclasses.replace(
            self._generated_text(result, text, started, call_log),
            suc_khoe=bool(parsed.suc_khoe),
            du_thong_tin=bool(parsed.du_thong_tin),
        )

    def start_chat_stream(self, query: str, history=()) -> tuple[RunResultStreaming, CallLog]:
        return self._start_stream(self.chat_agent, with_history(query.strip(), history))

    def start_history_recap_stream(self, query: str, history=()) -> tuple[RunResultStreaming, CallLog]:
        return self._start_stream(self.tom_tat_hoi_thoai_agent, with_history(query.strip(), history))

    async def _execute_agent(
        self, agent: Agent, user_prompt: str | list[dict], expected_type: type[BaseModel],
        call_log: CallLog | None = None,
    ) -> GeneratedText:
        started = time.monotonic()
        call_log = call_log if call_log is not None else CallLog()
        result = await self._run(agent, user_prompt, call_log, self.timeout)
        text = parse_structured_output(getattr(result, "final_output", None), expected_type)
        return self._generated_text(result, text, started, call_log)

    def _generated_text(self, result: Any, text: str, started: float, call_log: CallLog) -> GeneratedText:
        return _gen.build_generated_text(result, text, started, call_log, self.model)

    def _answer_agent_for(self, bieu_mau: bool, kiem_du_bang_chung: bool) -> Agent:
        if bieu_mau:
            return self.bieu_mau_agent
        need_note = (kiem_du_bang_chung or self.kiem_du_bang_chung) and (
            KIEM_DU_BANG_CHUNG_NOTE not in self.answer_agent.instructions
        )
        if need_note:
            return self.answer_agent.clone(instructions=them_kiem_du_bang_chung(self.answer_agent.instructions))
        return self.answer_agent

    async def generate_answer(
        self, query: str, context: str, today: str | None = None, call_log: CallLog | None = None,
        history=(), bieu_mau: bool = False, kiem_du_bang_chung: bool = False,
    ) -> GeneratedText:
        if not query or not query.strip():
            raise ValueError("Query must not be empty or blank")
        return await self._execute_agent(
            self._answer_agent_for(bieu_mau, kiem_du_bang_chung),
            with_history(build_answer_input(query, context, today), history), AnswerOutput, call_log,
        )

    async def generate_rewrite_with_agent(
        self, turn_agent: Agent, query: str, context: str, today: str | None = None,
        call_log: CallLog | None = None, history=(),
    ) -> GeneratedText:
        """Viết lại trên chính prefix `turn_agent` với `tool_choice="none"` để giữ KV-cache."""
        if not query or not query.strip():
            raise ValueError("Query must not be empty or blank")
        if getattr(self.responses_model, "provider", "openai") == "bedrock":
            return await self.generate_answer(query, context, today=today, call_log=call_log, history=history)
        no_tools_agent = turn_agent.clone(
            model_settings=dataclasses.replace(turn_agent.model_settings, tool_choice="none")
        )
        return await self._execute_agent(
            no_tools_agent,
            with_history(build_answer_input(query, context, today), history),
            AnswerOutput,
            call_log,
        )

    def _start_stream(self, agent: Agent, user_prompt: str | list[dict]) -> tuple[RunResultStreaming, CallLog]:
        call_log = CallLog()
        result = Runner.run_streamed(
            agent, input=user_prompt, max_turns=1, run_config=_gen.run_config(), hooks=call_log
        )
        return result, call_log

    def start_answer_stream(
        self, query: str, context: str, today: str | None = None, history=(),
        bieu_mau: bool = False, kiem_du_bang_chung: bool = False,
    ) -> tuple[RunResultStreaming, CallLog]:
        if not query or not query.strip():
            raise ValueError("Query must not be empty or blank")
        return self._start_stream(
            self._answer_agent_for(bieu_mau, kiem_du_bang_chung),
            with_history(build_answer_input(query, context, today), history),
        )

    def finish_answer_stream(
        self, result: RunResultStreaming, call_log: CallLog, started: float, state: dict | None = None
    ) -> GeneratedText:
        if state is not None:
            return self._tools_result(result, started, call_log, state)
        text = parse_structured_output(getattr(result, "final_output", None), AnswerOutput)
        return self._generated_text(result, text, started, call_log)

    async def generate_lich_v2(self, prompt: str, call_log: CallLog | None = None) -> tuple[GeneratedText, list[dict]]:
        started = time.monotonic()
        call_log = call_log if call_log is not None else CallLog()
        result = await self._run(self.lich_v2_agent, prompt, call_log, self.timeout)
        parsed = parse_cau_lich(getattr(result, "final_output", None))
        return self._generated_text(result, "", started, call_log), parsed

    async def hieu_sua(
        self, prompt: str, call_log: CallLog, chua_ho_tro: bool = False,
        buoi_toi: bool = False, kem_hoi: bool = False, bo_toi_hoi: bool = False,
    ) -> list:
        agent, khuon = _gen.select_sua_lich_target(
            self, chua_ho_tro=chua_ho_tro, buoi_toi=buoi_toi, kem_hoi=kem_hoi, bo_toi_hoi=bo_toi_hoi
        )
        result = await self._run(agent, prompt, call_log, self.sua_lich_timeout)
        parsed = _gen.validate_model_output(
            getattr(result, "final_output", None), khuon, "Invalid edit-itinerary output"
        )
        if sum(h.loai != HOI_THEM for h in parsed.hanh_dong) > MAX_HANH_DONG:
            raise GenerationError("Invalid edit-itinerary output")
        return list(parsed.hanh_dong)

    def start_lich_v2_stream(self, prompt: str) -> tuple[RunResultStreaming, CallLog]:
        return self._start_stream(self.lich_v2_agent, prompt)

    def finish_lich_v2_stream(
        self, result: RunResultStreaming, call_log: CallLog, started: float
    ) -> tuple[GeneratedText, list[dict]]:
        parsed = parse_cau_lich(getattr(result, "final_output", None))
        return self._generated_text(result, "", started, call_log), parsed

    async def trich_lap_lich_tu_do(
        self,
        query: str,
        today: str | None = None,
        call_log: CallLog | None = None,
        history: Sequence[tuple[str, str]] = (),
    ) -> LapLichTuDoOutput:
        log = call_log if call_log is not None else CallLog()
        result = await self._run(
            self.lap_lich_tu_do_agent,
            build_lap_lich_input(query, today, history=history),
            log,
            self.sua_lich_timeout,
        )
        return _gen.validate_model_output(
            getattr(result, "final_output", None), LapLichTuDoOutput, "Invalid free-text schedule extraction output"
        )

    async def aclose(self) -> None:
        """Close AsyncOpenAI client connection (or Bedrock translation client)."""
        try:
            if self.client is None:
                await self.responses_model.close()
            else:
                await self.client.close()
        finally:
            if self.fallback_client is not None:
                await self.fallback_client.close()
