"""Agent variant construction and per-turn assistant assembly for generation."""

import dataclasses
import functools
import inspect
from dataclasses import dataclass
from typing import Any

from agents import Agent, ModelSettings, ToolsToFinalOutputResult, function_tool
from openai.types.shared import Reasoning

import llm.generation.schemas as schemas
from llm import full_corpus_prompt as fcp
from llm.freeform_planning import LAP_LICH_TU_DO_INSTRUCTIONS, LapLichTuDoOutput
from llm.generation.telemetry import CallLog

SUA_LICH_VARIANT_SPECS = (
    ("sua_lich_cht_agent", "hue_sua_lich_cht", schemas.SuaLichOutputCHT,
     fcp.SUA_LICH_LOI_DAN_CHT, "hue_sua_lich_cht_v1"),
    ("sua_lich_toi_agent", "hue_sua_lich_toi", schemas.SuaLichOutputToi,
     fcp.SUA_LICH_LOI_DAN_TOI, "hue_sua_lich_toi_v1"),
    ("sua_lich_hoi_agent", "hue_sua_lich_cht_hoi", schemas.SuaLichOutputHoi,
     fcp.SUA_LICH_LOI_DAN_CHT_HOI, "hue_sua_lich_cht_hoi_v1"),
    ("sua_lich_toi_hoi_agent", "hue_sua_lich_toi_hoi", schemas.SuaLichOutputToiHoi,
     fcp.SUA_LICH_LOI_DAN_TOI_HOI, "hue_sua_lich_toi_hoi_v1"),
    ("sua_lich_toi_hoi_bo_agent", "hue_sua_lich_toi_hoi_bo", schemas.SuaLichOutputToiHoiBo,
     fcp.SUA_LICH_LOI_DAN_TOI_HOI_BO, "hue_sua_lich_toi_hoi_bo_v1"),
)


@dataclass(frozen=True)
class AgentBuildConfig:
    """Normalized flags controlling prompt variants, reasoning effort, and cache keys."""

    answer_instructions: str = fcp.ANSWER_SYSTEM_INSTRUCTIONS
    reasoning_effort: str | None = None
    use_bedrock: bool = False
    sua_lich_reasoning: str = schemas.BIEU_MAU_REASONING
    noi_khac: bool = False
    siet_tro_chuyen: bool = False
    kiem_du_bang_chung: bool = False
    dinh_tuyen_gpt6: bool = False
    tro_ly_cau_noi_gpt6: bool = False
    noi_dung_dai_gpt6: bool = False
    ho_so_muc_reasoning: str = schemas.BIEU_MAU_REASONING
    luat_tu_choi: str = ""


def append_sonnet_note(loi_dan: str, ghi_chu: str, *, use_bedrock: bool) -> str:
    return f"{loi_dan}\n\n{ghi_chu}" if use_bedrock else loi_dan


def build_answer_instructions(base_instr: str, cfg: AgentBuildConfig, *, nhieu_y: bool = False) -> str:
    """Compose answer instructions with Wave 8 additions, out-of-province note, and evidence guard."""
    if not (cfg.dinh_tuyen_gpt6 or cfg.tro_ly_cau_noi_gpt6 or nhieu_y):
        core = base_instr
    else:
        core = fcp.answer_instructions_dot8(
            base_instr,
            dinh_tuyen_gpt6=cfg.dinh_tuyen_gpt6,
            tro_ly_cau_noi_gpt6=cfg.tro_ly_cau_noi_gpt6,
            nhieu_y=nhieu_y,
        )
    if cfg.noi_khac:
        noi_khac_text = fcp.NOI_KHAC_GPT6 if cfg.dinh_tuyen_gpt6 else fcp.SONNET_NOI_KHAC
        core = f"{core}\n\n{noi_khac_text}"
    return fcp.them_kiem_du_bang_chung(core) if cfg.kiem_du_bang_chung else core


def _make_settings(*, reasoning: str | None = None, cache_key: str | None = None) -> ModelSettings:
    kwargs: dict[str, Any] = {"include_usage": True, "store": False}
    if reasoning:
        kwargs["reasoning"] = Reasoning(effort=reasoning)
    if cache_key:
        kwargs["extra_args"] = {"prompt_cache_key": cache_key}
    return ModelSettings(**kwargs)


def _build_sua_lich_agents(responses_model: Any, cfg: AgentBuildConfig) -> dict[str, Agent]:
    base_instr = append_sonnet_note(
        fcp.SUA_LICH_LOI_DAN,
        fcp.SONNET_SUA_LICH.format(khong_ro=fcp.SONNET_SUA_LICH_KHONG_RO[False]),
        use_bedrock=cfg.use_bedrock,
    )
    base_agent = Agent(
        name="hue_sua_lich", instructions=base_instr, model=responses_model,
        model_settings=_make_settings(reasoning=cfg.sua_lich_reasoning, cache_key="hue_sua_lich_v1"),
        output_type=schemas.SuaLichOutput,
    )
    result: dict[str, Agent] = {"sua_lich_agent": base_agent}
    sonnet_ext = fcp.SONNET_SUA_LICH.format(khong_ro=fcp.SONNET_SUA_LICH_KHONG_RO[True])
    for attr, name, output_type, prompt_text, cache_key in SUA_LICH_VARIANT_SPECS:
        result[attr] = base_agent.clone(
            name=name, output_type=output_type,
            instructions=append_sonnet_note(prompt_text, sonnet_ext, use_bedrock=cfg.use_bedrock),
            model_settings=base_agent.model_settings.resolve(ModelSettings(extra_args={"prompt_cache_key": cache_key})),
        )
    return result


def _build_so_tay_agents(responses_model: Any, cfg: AgentBuildConfig) -> dict[str, Agent]:
    prompts = (
        ("diem", fcp.SO_TAY_DIEM_LOI_DAN_GPT6 if cfg.noi_dung_dai_gpt6 else fcp.SO_TAY_DIEM_LOI_DAN),
        ("di_lai", fcp.SO_TAY_DI_LAI_LOI_DAN_GPT6 if cfg.noi_dung_dai_gpt6 else fcp.SO_TAY_DI_LAI_LOI_DAN),
        ("ho_so_dan_y", fcp.HO_SO_DAN_Y_LOI_DAN_GPT6 if cfg.noi_dung_dai_gpt6 else fcp.HO_SO_DAN_Y_LOI_DAN),
        ("ho_so_muc", fcp.HO_SO_MUC_LOI_DAN_GPT6 if cfg.noi_dung_dai_gpt6 else fcp.HO_SO_MUC_LOI_DAN),
    )
    agents: dict[str, Agent] = {}
    for loai, loi_dan in prompts:
        effort = (
            cfg.ho_so_muc_reasoning if (cfg.noi_dung_dai_gpt6 and loai == "ho_so_muc") else schemas.BIEU_MAU_REASONING
        )
        cache_key = f"hue_{loai}_gpt6_v1" if cfg.noi_dung_dai_gpt6 else None
        agents[loai] = Agent(
            name=f"hue_so_tay_{loai}", instructions=loi_dan, model=responses_model,
            model_settings=_make_settings(reasoning=effort, cache_key=cache_key),
            output_type=schemas.SO_TAY_OUTPUTS[loai],
        )
    return agents


def _build_schedule_and_web_agents(responses_model: Any, answer_agent: Agent, cfg: AgentBuildConfig) -> dict[str, Any]:
    bm_base = f"{cfg.answer_instructions}\n\n{fcp.LICH_TRINH_LUAT}"
    bm_instr = f"{bm_base}\n\n{fcp.SONNET_GIU_DUNG_VAT}" if (cfg.use_bedrock or cfg.noi_dung_dai_gpt6) else bm_base
    bm_extra = {"extra_args": {"prompt_cache_key": "hue_bieu_mau_gpt6_v1"}} if cfg.noi_dung_dai_gpt6 else {}
    bieu_mau_agent = answer_agent.clone(
        instructions=bm_instr,
        model_settings=dataclasses.replace(
            answer_agent.model_settings, reasoning=Reasoning(effort=schemas.BIEU_MAU_REASONING), **bm_extra
        ),
    )
    lich_v2_instr = (
        fcp.LICH_V2_LOI_DAN_SONNET if cfg.use_bedrock
        else (fcp.LICH_V2_LOI_DAN_GPT6 if cfg.noi_dung_dai_gpt6 else fcp.LICH_V2_LOI_DAN)
    )
    lich_v2_agent = Agent(
        name="hue_lich_v2", instructions=lich_v2_instr, model=responses_model,
        model_settings=_make_settings(
            reasoning=schemas.BIEU_MAU_REASONING, cache_key="hue_lich_v2_gpt6_v1" if cfg.noi_dung_dai_gpt6 else None
        ),
        output_type=schemas.CauLichOutput,
    )
    web_settings = (
        _make_settings(reasoning="low", cache_key="hue_web_gpt6_v1") if cfg.noi_dung_dai_gpt6 else _make_settings()
    )
    web_agent = Agent(
        name="hue_web_section", instructions=fcp.TU_WEB_LUAT_GPT6 if cfg.noi_dung_dai_gpt6 else fcp.TU_WEB_LUAT,
        model=responses_model, model_settings=web_settings,
        output_type=schemas.WebSectionOutput if cfg.noi_dung_dai_gpt6 else schemas.AnswerOutput,
    )
    lap_lich_tu_do_agent = Agent(
        name="hue_lap_lich_tu_do", instructions=LAP_LICH_TU_DO_INSTRUCTIONS, model=responses_model,
        model_settings=_make_settings(reasoning=schemas.BIEU_MAU_REASONING, cache_key="hue_lap_lich_tu_do_v1"),
        output_type=LapLichTuDoOutput,
    )
    return {
        "bieu_mau_agent": bieu_mau_agent, "lich_v2_agent": lich_v2_agent,
        "web_agent": web_agent, "lap_lich_tu_do_agent": lap_lich_tu_do_agent,
    }


def build_agent_bundle(responses_model: Any, cfg: AgentBuildConfig) -> dict[str, Any]:
    """Build every Agent variant and cached prompt string with byte-identical instructions."""
    tra_loi = build_answer_instructions(cfg.answer_instructions, cfg, nhieu_y=False)
    answer_agent = Agent(
        name="hue_full_corpus_answer_generator", instructions=tra_loi, model=responses_model,
        model_settings=_make_settings(reasoning=cfg.reasoning_effort), output_type=schemas.AnswerOutput,
    )
    router_core = fcp.ROUTER_INSTRUCTIONS_GPT6 if cfg.dinh_tuyen_gpt6 else fcp.ROUTER_INSTRUCTIONS
    router_base = f"{router_core}\n\n{fcp.ROUTER_SIET_TRO_CHUYEN}" if cfg.siet_tro_chuyen else router_core
    router_instructions = append_sonnet_note(router_base, fcp.SONNET_DINH_TUYEN, use_bedrock=cfg.use_bedrock)
    router_settings = _make_settings(cache_key="hue_router_gpt6_v1" if cfg.dinh_tuyen_gpt6 else None)
    router_agent = Agent(
        name="hue_router", instructions=router_instructions, model=responses_model,
        model_settings=router_settings, output_type=schemas.RouteOutput,
    )
    chat_instructions = (
        f"{fcp.CHAT_INSTRUCTIONS}\n\n{fcp.CHAT_SIET_TRO_CHUYEN}" if cfg.siet_tro_chuyen else fcp.CHAT_INSTRUCTIONS
    )
    chat_agent = Agent(
        name="hue_chat", instructions=chat_instructions, model=responses_model,
        model_settings=_make_settings(), output_type=schemas.AnswerOutput,
    )
    tom_tat_hoi_thoai_agent = Agent(
        name="hue_tom_tat_hoi_thoai", instructions=fcp.TOM_TAT_HOI_THOAI_INSTRUCTIONS, model=responses_model,
        model_settings=_make_settings(reasoning="low", cache_key="hue_tom_tat_hoi_thoai_v1"),
        output_type=schemas.AnswerOutput,
    )
    router_search_agents = {
        variant: router_agent.clone(instructions=f"{router_instructions}\n\n{note}", output_type=output_type)
        for variant, (output_type, note) in schemas.ROUTER_OUTPUTS.items()
    }
    tool_note = fcp.ASSISTANT_TOOL_NOTE_GPT6 if cfg.tro_ly_cau_noi_gpt6 else fcp.ASSISTANT_TOOL_NOTE
    assistant_instructions = f"{tra_loi}\n\n{tool_note}"
    assistant_agent = answer_agent.clone(
        name="hue_assistant", instructions=assistant_instructions,
        model_settings=dataclasses.replace(answer_agent.model_settings, parallel_tool_calls=True),
    )
    router_history_agent = router_agent.clone(instructions=f"{router_instructions}\n\n{fcp.ROUTER_HISTORY_NOTE}")
    assistant_history_instructions = f"{assistant_instructions}\n\n{fcp.ASSISTANT_HISTORY_NOTE}"
    assistant_history_agent = assistant_agent.clone(instructions=assistant_history_instructions)

    bundle: dict[str, Any] = {
        "answer_agent": answer_agent, "router_agent": router_agent, "chat_agent": chat_agent,
        "tom_tat_hoi_thoai_agent": tom_tat_hoi_thoai_agent,
        "router_search_agents": router_search_agents, "assistant_instructions": assistant_instructions,
        "assistant_agent": assistant_agent, "router_history_agent": router_history_agent,
        "assistant_history_instructions": assistant_history_instructions,
        "assistant_history_agent": assistant_history_agent,
        "so_tay_agents": _build_so_tay_agents(responses_model, cfg),
        **_build_schedule_and_web_agents(responses_model, answer_agent, cfg),
        **_build_sua_lich_agents(responses_model, cfg),
    }
    if cfg.answer_instructions == fcp.ANSWER_SYSTEM_INSTRUCTIONS or (
        cfg.luat_tu_choi and cfg.luat_tu_choi in cfg.answer_instructions
    ):
        ny = f"{build_answer_instructions(cfg.answer_instructions, cfg, nhieu_y=True)}\n\n{tool_note}"
        ny_hist = f"{ny}\n\n{fcp.ASSISTANT_HISTORY_NOTE}"
        bundle.update({
            "assistant_instructions_nhieu_y": ny, "assistant_history_instructions_nhieu_y": ny_hist,
            "assistant_agent_nhieu_y": assistant_agent.clone(instructions=ny),
            "assistant_history_agent_nhieu_y": assistant_agent.clone(instructions=ny_hist),
        })
    return bundle


def dung_khi_hoi_lai(_context, results) -> ToolsToFinalOutputResult:
    """Stop turn immediately when `lich_trinh` returns a clarify card dict (key `loai`)."""
    for result in results:
        if result.tool.name == "lich_trinh" and isinstance(result.output, dict) and "loai" in result.output:
            return ToolsToFinalOutputResult(is_final_output=True, final_output=result.output)
    return ToolsToFinalOutputResult(is_final_output=False)


def _tool_enable_kwargs(
    canh_bao_vong: tuple[CallLog, int] | None, canh_bao_vong_con_lai: bool, con_vong_fn: Any, *dieu_kien: Any
) -> dict:
    if canh_bao_vong is not None or canh_bao_vong_con_lai:
        return {}
    dk = [f for f in (*dieu_kien, con_vong_fn) if f is not None]
    return {"is_enabled": lambda _context, _agent: all(f() for f in dk)} if dk else {}


def _wrap_tool_fn(
    fn: Any, state: dict, con_vong_fn: Any,
    vong_cuoi: tuple[CallLog, int] | None, canh_bao_vong: tuple[CallLog, int] | None,
) -> Any:
    if con_vong_fn is None and canh_bao_vong is None:
        return fn

    @functools.wraps(fn)
    async def chay(*args, **kwargs):
        ket_qua = fn(*args, **kwargs)
        if inspect.isawaitable(ket_qua):
            ket_qua = await ket_qua
        if con_vong_fn is not None:
            call_log, so_vong = vong_cuoi
            if len(call_log.calls) < so_vong - 1:
                return ket_qua
            state["het_cong_cu"] = True
            if not isinstance(ket_qua, str):
                return ket_qua
            state["bao_vong_cuoi"] = True
            return f"{ket_qua}\n\n{fcp.TOOL_VONG_CUOI_TEXT}"
        call_log, so_vong = canh_bao_vong
        con_lai = so_vong - len(call_log.calls)
        if isinstance(ket_qua, str) and con_lai <= 2:
            state["bao_nhac_vong"] = con_lai
            return f"{ket_qua}\n\n{fcp.nhac_vong_con_lai(con_lai)}"
        return ket_qua

    return chay


def _short_desc(fn: Any, nguon_bang: str | None, *, linh_hoat: bool, **kwargs: Any) -> str | None:
    if linh_hoat and nguon_bang is not None and hasattr(fn, "mo_ta_ngan"):
        return fn.mo_ta_ngan(nguon_bang, **kwargs)
    return None


def _resolve_place_tool_descriptions(
    fns: dict[str, Any], *, linh_hoat: bool, toi_uu_dot2_va_viet_lai: bool
) -> dict[str, str | None]:
    kc_fn, gd_fn = fns.get("khoang_cach_fn"), fns.get("gan_diem_fn")
    mn_fn, ss_fn = fns.get("mua_nang_fn"), fns.get("so_sanh_fn")
    tv_fn, lt_fn = fns.get("tinh_ve_fn"), fns.get("goi_y_luu_tru_fn")
    nguon_bang = "khoang_cach" if kc_fn is not None else ("gan_diem" if gd_fn is not None else None)
    mn_mo_ta = (
        _short_desc(mn_fn, nguon_bang, linh_hoat=linh_hoat, toi_uu=True) or getattr(mn_fn, "mo_ta_toi_uu", None)
        if toi_uu_dot2_va_viet_lai and mn_fn is not None
        else None
    )
    ss_mo_ta = (
        _short_desc(ss_fn, nguon_bang, linh_hoat=linh_hoat, toi_uu=True) or getattr(ss_fn, "mo_ta_toi_uu", None)
        if toi_uu_dot2_va_viet_lai
        else _short_desc(ss_fn, nguon_bang, linh_hoat=linh_hoat)
    )
    return {
        "gan_diem_fn": _short_desc(gd_fn, "khoang_cach", linh_hoat=linh_hoat and kc_fn is not None),
        "mua_nang_fn": mn_mo_ta,
        "so_sanh_fn": ss_mo_ta,
        "tinh_ve_fn": getattr(tv_fn, "mo_ta_toi_uu", None) if toi_uu_dot2_va_viet_lai else None,
        "goi_y_luu_tru_fn": _short_desc(lt_fn, nguon_bang, linh_hoat=linh_hoat, toi_uu=toi_uu_dot2_va_viet_lai),
    }


def _flexible_cache_key(
    *, kdbc: bool, toi_uu_dot2_va_viet_lai: bool,
    tinh_ve_fn: Any, goi_y_luu_tru_fn: Any, dinh_tuyen_gpt6: bool, tro_ly_cau_noi_gpt6: bool,
    **_unused: Any,
) -> str:
    ver = "lh_v2"
    suffix = (
        ("_kdbc" if kdbc else "") + ("_d2" if toi_uu_dot2_va_viet_lai else "")
        + ("_tv" if tinh_ve_fn is not None else "") + ("_lt" if goi_y_luu_tru_fn is not None else "")
        + ("_81a" if dinh_tuyen_gpt6 else "") + ("_81b" if tro_ly_cau_noi_gpt6 else "")
    )
    return f"hue_assistant_{ver}{suffix}"


def _build_turn_tools(
    *, tool_fn: Any, state: dict, con_luot_fn: Any, con_vong_fn: Any,
    vong_cuoi: tuple[CallLog, int] | None, canh_bao_vong: tuple[CallLog, int] | None,
    canh_bao_vong_con_lai: bool, linh_hoat: bool, toi_uu_dot2_va_viet_lai: bool,
    optional_fns: dict[str, Any],
) -> tuple[list[Any], bool]:
    def wrap(fn: Any) -> Any:
        return _wrap_tool_fn(fn, state, con_vong_fn, vong_cuoi, canh_bao_vong)

    def mo(*dieu_kien: Any) -> dict:
        return _tool_enable_kwargs(canh_bao_vong, canh_bao_vong_con_lai, con_vong_fn, *dieu_kien)

    descs = _resolve_place_tool_descriptions(
        optional_fns, linh_hoat=linh_hoat, toi_uu_dot2_va_viet_lai=toi_uu_dot2_va_viet_lai
    )
    tools = [function_tool(wrap(tool_fn), name_override="tim_kho", failure_error_function=None, **mo(con_luot_fn))]
    tt_fn = optional_fns.get("thoi_tiet_fn")
    tt_desc = getattr(tt_fn, "mo_ta", fcp.THOI_TIET_MO_TA) if tt_fn is not None else None
    specs: tuple[tuple[str, str, str | None, tuple[Any, ...]], ...] = (
        ("lich_trinh_fn", "lich_trinh", fcp.LICH_TRINH_MO_TA, ()),
        ("thoi_tiet_fn", "thoi_tiet", tt_desc, ()),
        ("ngay_lich_fn", "ngay_lich", fcp.NGAY_LICH_MO_TA, ()),
        ("khoang_cach_fn", "khoang_cach", None, ()),
        ("gan_diem_fn", "gan_diem", descs["gan_diem_fn"], ()),
        ("liet_ke_fn", "liet_ke_bai", fcp.LIET_KE_MO_TA, (state["liet_ke_con_luot"],)),
        ("mua_nang_fn", "goi_y_phuong_an_mua_nang", descs["mua_nang_fn"], ()),
        ("so_sanh_fn", "so_sanh_diem_den", descs["so_sanh_fn"], ()),
        ("tinh_ve_fn", "tinh_ve_va_gio_tham_quan", descs["tinh_ve_fn"], ()),
        ("goi_y_luu_tru_fn", "goi_y_luu_tru", descs["goi_y_luu_tru_fn"], ()),
    )
    for key, tool_name, desc, extra_conds in specs:
        fn = optional_fns.get(key)
        if fn is None:
            continue
        desc_kw = {"description_override": desc} if desc else {}
        tools.append(
            function_tool(wrap(fn), name_override=tool_name, **desc_kw, failure_error_function=None, **mo(*extra_conds))
        )
    return tools, optional_fns.get("lich_trinh_fn") is not None


def build_turn_assistant(
    generator: Any, tool_fn: Any, *, stop_on_first_tool: bool = False, history: Any = (),
    con_luot_fn: Any = None, nhieu_y: bool = False, linh_hoat: bool = False,
    vong_cuoi: tuple[CallLog, int] | None = None, kiem_du_bang_chung: bool = False,
    canh_bao_vong: tuple[CallLog, int] | None = None, canh_bao_vong_con_lai: bool = False,
    toi_uu_dot2_va_viet_lai: bool = False, **tool_fns: Any,
) -> tuple[Agent, dict, dict]:
    """Assemble the per-turn assistant Agent, max_turns error handler, and mutable turn state."""
    liet_ke_fn = tool_fns.get("liet_ke_fn")
    state: dict[str, Any] = {
        "hit_max_turns": False, "con_luot_fn": con_luot_fn, "het_cong_cu": False,
        "liet_ke_con_luot": getattr(liet_ke_fn, "con_luot", None),
        "an_cong_cu": not (canh_bao_vong is not None or canh_bao_vong_con_lai),
    }
    con_vong_fn = (
        None if (vong_cuoi is None or canh_bao_vong is not None or canh_bao_vong_con_lai)
        else (lambda: not state["het_cong_cu"])
    )
    state["con_vong_fn"] = con_vong_fn

    def on_max_turns(_input) -> schemas.AnswerOutput:
        state["hit_max_turns"] = True
        return schemas.AnswerOutput(answer=fcp.INSUFFICIENT_ANSWER)

    tools, has_lich_trinh = _build_turn_tools(
        tool_fn=tool_fn, state=state, con_luot_fn=con_luot_fn, con_vong_fn=con_vong_fn,
        vong_cuoi=vong_cuoi, canh_bao_vong=canh_bao_vong, canh_bao_vong_con_lai=canh_bao_vong_con_lai,
        linh_hoat=linh_hoat, toi_uu_dot2_va_viet_lai=toi_uu_dot2_va_viet_lai, optional_fns=tool_fns,
    )
    extra: dict[str, Any] = {"tool_use_behavior": "stop_on_first_tool"} if stop_on_first_tool else {}
    if has_lich_trinh:
        extra["tool_use_behavior"] = dung_khi_hoi_lai
    if linh_hoat:
        base = generator.assistant_history_agent
        static_instr = generator.assistant_instructions_for(True, nhieu_y=False)
    elif nhieu_y:
        base = generator.assistant_history_agent_nhieu_y if history else generator.assistant_agent_nhieu_y
        static_instr = generator.assistant_instructions_for(history, nhieu_y=nhieu_y)
    else:
        base = generator.assistant_history_agent if history else generator.assistant_agent
        static_instr = generator.assistant_instructions_for(history, nhieu_y=nhieu_y)
    kdbc = kiem_du_bang_chung or generator.kiem_du_bang_chung
    if kdbc and fcp.KIEM_DU_BANG_CHUNG_NOTE not in static_instr:
        extra["instructions"] = fcp.them_kiem_du_bang_chung(static_instr)
    if linh_hoat:
        cache_key = _flexible_cache_key(
            kdbc=kdbc, toi_uu_dot2_va_viet_lai=toi_uu_dot2_va_viet_lai,
            tinh_ve_fn=tool_fns.get("tinh_ve_fn"), goi_y_luu_tru_fn=tool_fns.get("goi_y_luu_tru_fn"),
            dinh_tuyen_gpt6=generator.dinh_tuyen_gpt6, tro_ly_cau_noi_gpt6=generator.tro_ly_cau_noi_gpt6,
        )
        extra["model_settings"] = dataclasses.replace(
            base.model_settings, extra_args={**(base.model_settings.extra_args or {}), "prompt_cache_key": cache_key}
        )
    return base.clone(tools=tools, **extra), {"max_turns": on_max_turns}, state


def select_sua_lich_target(
    generator: Any, *, chua_ho_tro: bool = False, buoi_toi: bool = False,
    kem_hoi: bool = False, bo_toi_hoi: bool = False,
) -> tuple[Agent, type]:
    """Pick the matching schedule-edit Agent and output Pydantic schema."""
    if not chua_ho_tro:
        return generator.sua_lich_agent, schemas.SuaLichOutput
    if buoi_toi and kem_hoi and bo_toi_hoi:
        return generator.sua_lich_toi_hoi_bo_agent, schemas.SuaLichOutputToiHoiBo
    if buoi_toi and kem_hoi:
        return generator.sua_lich_toi_hoi_agent, schemas.SuaLichOutputToiHoi
    if kem_hoi:
        return generator.sua_lich_hoi_agent, schemas.SuaLichOutputHoi
    if buoi_toi:
        return generator.sua_lich_toi_agent, schemas.SuaLichOutputToi
    return generator.sua_lich_cht_agent, schemas.SuaLichOutputCHT
