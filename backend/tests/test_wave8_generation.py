"""Unit test offline (0 USD, 0 Qdrant) cho hạ tầng Đợt 8 (8.1a, 8.1b, 8.2) đã bật mặc định ở `settings.yaml` và các bản vá tích hợp."""
from __future__ import annotations

import asyncio
import copy
import inspect
import json
from types import SimpleNamespace

import pytest

from core.schema import RetrievedDocument
from core.settings_loader import BACKEND_DIR, load_settings
from llm import full_corpus_prompt as fp
from llm import itinerary_v2 as lt2
from llm import itinerary_lodging as ltl
from llm import image_recognition as na
from llm import web_fallback as tw
from llm.assistant import AnswerTrace, AssistantFlags, _before_model, _finish_generated, _lich_extra, answer_turn, answer_turn_stream, cong_web, tool_for_turn
from llm.generator_openai_full_corpus import CallLog, OpenAIFullCorpusGenerator, WebSectionOutput
from retrieval.full_corpus_context import FullCorpusContextBuilder
from test_b2_tool_loop import ScriptedClient, answer
from test_itinerary_v1 import CO_SUA_LICH_TAT

DOT8_BOOL_FLAGS = (
    "dinh_tuyen_gpt6",
    "tro_ly_cau_noi_gpt6",
    "noi_dung_dai_gpt6",
)


class _DummyTokenizer:
    def encode(self, text: str) -> list[int]:
        return list(range(len((text or "").split())))


class _StubRetrieval:
    def search(self, query: str):
        doc = RetrievedDocument(
            id="doc_dai_noi",
            text="Đại Nội Huế mở cửa từ 7h00 đến 17h30 hằng ngày.",
            score=0.95,
            metadata={
                "source": "heritages/dai_noi.md",
                "title": "Đại Nội Huế",
                "heading_path": ["Giờ mở cửa"],
                "evidence_parts": [{"text": "Đại Nội Huế mở cửa từ 7h00 đến 17h30 hằng ngày."}],
            },
        )
        return SimpleNamespace(
            documents=[doc],
            dense_ms=1.0,
            total_ms=2.0,
            trace=SimpleNamespace(timings_ms={"dense_ms": 1.0}),
        )


def _offline_deps():
    return _StubRetrieval(), FullCorpusContextBuilder(_DummyTokenizer(), max_documents=4)


def _route_msg(route: str = "tro_ly_hue") -> dict:
    return {
        "type": "message",
        "id": "r_route",
        "role": "assistant",
        "status": "completed",
        "content": [{"type": "output_text", "text": json.dumps({"route": route}), "annotations": []}],
    }


def _web_msg(ans: str, suc_khoe: bool, du_thong_tin: bool = True) -> dict:
    return {
        "type": "message",
        "id": "r_web",
        "role": "assistant",
        "status": "completed",
        "content": [{"type": "output_text", "text": json.dumps({"answer": ans, "suc_khoe": suc_khoe, "du_thong_tin": du_thong_tin}, ensure_ascii=False), "annotations": []}],
    }


def test_dot8_flags_default_off_in_code_and_enabled_in_settings():
    defaults = AssistantFlags()
    for key in DOT8_BOOL_FLAGS:
        assert getattr(defaults, key) is False
    assert defaults.ho_so_muc_reasoning == "low"

    s = load_settings(validate_private_paths=False)
    for key in DOT8_BOOL_FLAGS:
        assert s["assistant"][key] is True
    assert s["assistant"]["ho_so_muc_reasoning"] == "low"
    assert "dung_developer_prefix" not in s["assistant"]
    assert s["anh"]["che_do_tu_choi"] == "tu_do_truoc"
    assert "doi_chieu_canh_tranh_v2" not in na.CHE_DO_TU_CHOI

    loaded = AssistantFlags.from_settings(s)
    for key in DOT8_BOOL_FLAGS:
        assert getattr(loaded, key) is True
    assert loaded.ho_so_muc_reasoning == "low"

    with pytest.raises(ValueError, match="ho_so_muc_reasoning"):
        AssistantFlags(ho_so_muc_reasoning="none")

    # Nợ A.2 (1): không còn dòng `return tim_kho` trùng không tới được
    assert inspect.getsource(tool_for_turn).count("return tim_kho") == 1
    # Nợ A.2 (2): `CO_SUA_LICH_TAT` tắt đủ các công tắc phụ thuộc `bang_lich_v2`
    assert CO_SUA_LICH_TAT["goi_y_mua_nang"] is False
    assert CO_SUA_LICH_TAT["so_sanh_diem_den"] is False


def test_dot8_off_keeps_byte_identical_prompts_and_requests():
    def script(n, kw):
        if n == 1:
            return [_route_msg("tro_ly_hue")]
        if n == 2:
            return [{
                "type": "function_call",
                "id": "fc_fixed",
                "call_id": "call_fixed",
                "name": "tim_kho",
                "arguments": json.dumps({"cau_tim": "Đại Nội mở cửa"}, ensure_ascii=False),
                "status": "completed",
            }]
        return [answer("Đại Nội Huế mở cửa 7h00–17h30 [1].")]

    gen_default = OpenAIFullCorpusGenerator(client=ScriptedClient(script), model="gpt-6-luna")
    gen_explicit = OpenAIFullCorpusGenerator(
        client=ScriptedClient(script),
        model="gpt-6-luna",
        dinh_tuyen_gpt6=False,
        tro_ly_cau_noi_gpt6=False,
        noi_dung_dai_gpt6=False,
        ho_so_muc_reasoning="low",
    )
    assert gen_default.answer_agent.instructions == fp.ANSWER_SYSTEM_INSTRUCTIONS
    assert gen_default.router_agent.instructions == fp.ROUTER_INSTRUCTIONS
    assert gen_default.web_agent.instructions == fp.TU_WEB_LUAT
    assert gen_default.lich_v2_agent.instructions == fp.LICH_V2_LOI_DAN

    deps = _offline_deps()
    flags = AssistantFlags(router=True, tim_them=True, cau_nhieu_y=True, today_line=True)
    for gen in (gen_default, gen_explicit):
        asyncio.run(answer_turn("Đại Nội Huế mở cửa mấy giờ?", *deps, gen, AnswerTrace(), flags))

    calls_a = gen_default.client.responses.calls
    calls_b = gen_explicit.client.responses.calls
    assert len(calls_a) == len(calls_b) == 3
    for ca, cb in zip(calls_a, calls_b):
        assert ca["instructions"] == cb["instructions"]
        assert ca["input"] == cb["input"]


def test_81a_and_81b_prompts_and_nhieu_y_preserved(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    base = load_settings(validate_private_paths=False)
    s = copy.deepcopy(base)
    s["full_corpus_generation"]["provider"] = "openai"
    s["assistant"]["dinh_tuyen_gpt6"] = True
    s["assistant"]["tro_ly_cau_noi_gpt6"] = True

    gen = OpenAIFullCorpusGenerator.from_environment(s)
    assert gen.router_agent.instructions == fp.ROUTER_INSTRUCTIONS_GPT6
    assert fp.ROUTER_HISTORY_NOTE in gen.router_history_agent.instructions
    assert fp.NOI_KHAC_GPT6 in gen.answer_agent.instructions
    assert fp.LUAT_THIEU_DU_KIEN_CU_THE in gen.answer_agent.instructions
    assert fp.CHONG_SUY_VUOT_NOTE in gen.answer_agent.instructions
    assert fp.ASSISTANT_TOOL_NOTE_GPT6 in gen.assistant_agent.instructions

    # Đường `*_nhieu_y` vẫn phải được dựng đầy đủ dù `answer_instructions` đã mở rộng
    assert hasattr(gen, "assistant_agent_nhieu_y")
    assert hasattr(gen, "assistant_history_agent_nhieu_y")
    assert fp.CAU_Y_THIEU in gen.assistant_agent_nhieu_y.instructions
    assert fp.LUAT_THIEU_DU_KIEN_CU_THE_NHIEU_Y in gen.assistant_agent_nhieu_y.instructions
    assert fp.CHONG_SUY_VUOT_NOTE in gen.assistant_history_agent_nhieu_y.instructions
    assert fp.ASSISTANT_HISTORY_NOTE in gen.assistant_history_agent_nhieu_y.instructions


def test_81a_81b_first_turn_and_prompt_cache_key_isolation():
    def _run_first(dinh_tuyen: bool, cau_noi: bool):
        def script(n, kw):
            if n == 1:
                return [_route_msg("tro_ly_hue")]
            return [answer("Đại Nội Huế mở cửa 7h00–17h30 [1].")]

        gen = OpenAIFullCorpusGenerator(
            client=ScriptedClient(script),
            model="gpt-6-luna",
            noi_khac=True,
            dinh_tuyen_gpt6=dinh_tuyen,
            tro_ly_cau_noi_gpt6=cau_noi,
        )
        flags = AssistantFlags(
            router=True,
            tim_them=True,
            cong_cong_cu="linh_hoat",
            dinh_tuyen_gpt6=dinh_tuyen,
            tro_ly_cau_noi_gpt6=cau_noi,
        )
        asyncio.run(answer_turn("Đại Nội Huế mở cửa mấy giờ?", *_offline_deps(), gen, AnswerTrace(), flags))
        return gen.client.responses.calls

    calls_base = _run_first(False, False)
    calls_81a = _run_first(True, False)
    calls_81ab = _run_first(True, True)

    assert calls_base[1]["prompt_cache_key"] == "hue_assistant_lh_v2"
    assert calls_81a[1]["prompt_cache_key"] == "hue_assistant_lh_v2_81a"
    assert calls_81ab[1]["prompt_cache_key"] == "hue_assistant_lh_v2_81a_81b"

    assert calls_81ab[0]["instructions"] == fp.ROUTER_INSTRUCTIONS_GPT6
    instr_asst = calls_81ab[1]["instructions"]
    assert fp.NOI_KHAC_GPT6 in instr_asst
    assert fp.LUAT_THIEU_DU_KIEN_CU_THE in instr_asst
    assert fp.CHONG_SUY_VUOT_NOTE in instr_asst
    assert fp.ASSISTANT_TOOL_NOTE_GPT6 in instr_asst


@pytest.mark.parametrize("suc_khoe", [True, False])
def test_82_long_form_prompts_reasoning_and_web_section_output(suc_khoe):
    gen_low = OpenAIFullCorpusGenerator(
        client=ScriptedClient(lambda n, kw: [_web_msg("Thông tin tham khảo trên web [w1].", suc_khoe)]),
        model="gpt-6-luna",
        noi_dung_dai_gpt6=True,
        ho_so_muc_reasoning="low",
    )
    gen_med = OpenAIFullCorpusGenerator(
        client=ScriptedClient(lambda n, kw: [_web_msg("ok [w1].", False)]),
        model="gpt-6-luna",
        noi_dung_dai_gpt6=True,
        ho_so_muc_reasoning="medium",
    )
    assert gen_low.lich_v2_agent.instructions == fp.LICH_V2_LOI_DAN_GPT6
    assert (gen_low.lich_v2_agent.model_settings.extra_args or {}).get("prompt_cache_key") == "hue_lich_v2_gpt6_v1"
    assert fp.SONNET_GIU_DUNG_VAT in gen_low.bieu_mau_agent.instructions
    assert (gen_low.bieu_mau_agent.model_settings.extra_args or {}).get("prompt_cache_key") == "hue_bieu_mau_gpt6_v1"
    assert gen_low.so_tay_agents["diem"].instructions == fp.SO_TAY_DIEM_LOI_DAN_GPT6
    assert gen_low.so_tay_agents["di_lai"].instructions == fp.SO_TAY_DI_LAI_LOI_DAN_GPT6
    assert gen_low.so_tay_agents["ho_so_dan_y"].instructions == fp.HO_SO_DAN_Y_LOI_DAN_GPT6
    assert gen_low.so_tay_agents["ho_so_muc"].instructions == fp.HO_SO_MUC_LOI_DAN_GPT6
    assert gen_low.so_tay_agents["ho_so_muc"].model_settings.reasoning.effort == "low"
    assert gen_med.so_tay_agents["ho_so_muc"].model_settings.reasoning.effort == "medium"
    assert gen_low.web_agent.output_type is WebSectionOutput
    assert gen_low.web_agent.model_settings.reasoning.effort == "low"
    assert (gen_low.web_agent.model_settings.extra_args or {}).get("prompt_cache_key") == "hue_web_gpt6_v1"

    async def fake_serper(_q):
        return tw.KetQuaWeb(
            trang_thai="ok",
            so_web=[{"id": 1, "title": "Tin web", "snippet": "Bài viết nói về Huế.", "link": "https://example.com", "domain": "example.com", "ngay": None}],
        )

    trace = AnswerTrace(answer=fp.INSUFFICIENT_ANSWER)
    asyncio.run(cong_web("Uống thuốc gì khi say nắng ở Huế?", gen_low, trace, fake_serper))
    assert trace.web["outcome"] == "co_muc"
    assert (tw.SUC_KHOE_TEXT in trace.web["text"]) is suc_khoe
    assert bool(trace.web.get("suc_khoe")) is suc_khoe
    assert "SUC_KHOE" not in trace.web["text"]


def test_k25_lam_thay_chan_goi_y_luu_tru_va_cuu_retracted():
    settings = load_settings(validate_private_paths=False)
    bang_v2 = lt2.nap_bang_v2(BACKEND_DIR / settings["assistant"]["lich_trinh_bang_v2"])
    bang_lt = ltl.nap_bang_luu_tru(BACKEND_DIR / settings["assistant"]["lich_trinh_bang_luu_tru"], bang_v2.cum)

    cau_k25 = "Đặt giúp mình một phòng đôi gần sông Hương tối thứ bảy này nhé"
    cau_goi_y = "Gợi ý khách sạn gần sông Hương"
    deps = _offline_deps()
    base_flags = AssistantFlags(
        tim_them=True,
        router=False,
        noi_that_lam_thay=True,
        cau_nhieu_y=True,
        goi_y_luu_tru=True,
        luu_tru_bang=bang_lt,
        bang_lich_v2=bang_v2,
        cong_cong_cu="linh_hoat",
        giu_chu_toi_kiem=False,
    )

    # 1. K25: đặt `trace.lam_thay == "dat_cho"`, `trace.nhieu_y is False` ⇒ giữ schema (Mask, Don't Remove) và tự chặn khi gọi
    bad_reply = "Tư liệu chưa có thông tin về đặt phòng giúp bạn."
    dummy_gen = OpenAIFullCorpusGenerator(
        client=ScriptedClient(lambda n, kw: [answer(bad_reply)]),
        model="gpt-6-luna",
        dinh_tuyen_gpt6=True,
        tro_ly_cau_noi_gpt6=True,
    )
    t_k25 = AnswerTrace()
    asyncio.run(_before_model(cau_k25, *deps, dummy_gen, t_k25, None, None, base_flags))
    assert t_k25.lam_thay == "dat_cho" and t_k25.nhieu_y is False
    extra_k25 = _lich_extra(cau_k25, *deps, t_k25, None, "", base_flags)
    assert "goi_y_luu_tru_fn" in extra_k25
    out_k25 = asyncio.run(extra_k25["goi_y_luu_tru_fn"](khu="trung_tam"))
    assert "đặt phòng" in out_k25.lower() and t_k25.goi_y_luu_tru is None
    assert t_k25.tools[-1].get("chan_lam_thay") is True

    # 2. Câu gợi ý lưu trú bình thường ⇒ `trace.lam_thay is None` ⇒ vẫn cấp `goi_y_luu_tru_fn`
    t_gy = AnswerTrace()
    asyncio.run(_before_model(cau_goi_y, *deps, dummy_gen, t_gy, None, None, base_flags))
    assert t_gy.lam_thay is None
    extra_gy = _lich_extra(cau_goi_y, *deps, t_gy, None, "", base_flags)
    assert "goi_y_luu_tru_fn" in extra_gy

    # 3. Nếu model viết chữ lỗi trích dẫn/lưu trú trên lượt nhờ làm thay ⇒ `_finish_generated` cứu về `lam_thay` (0 `retracted`)

    def _run_case(giu_chu_toi_kiem: bool, stream: bool, chu_ve_mot_lan: bool = False):
        gen = OpenAIFullCorpusGenerator(
            client=ScriptedClient(lambda n, kw: [answer(bad_reply)]),
            model="gpt-6-luna",
            dinh_tuyen_gpt6=True,
            tro_ly_cau_noi_gpt6=True,
        )
        gen.chu_ve_mot_lan = chu_ve_mot_lan
        fl = AssistantFlags(**{**base_flags.__dict__, "giu_chu_toi_kiem": giu_chu_toi_kiem})
        tr = AnswerTrace()
        if not stream:
            asyncio.run(answer_turn(cau_k25, *deps, gen, tr, fl))
            return tr, [], gen.client.responses.calls

        async def collect():
            return [ev async for ev in answer_turn_stream(cau_k25, *deps, gen, tr, fl)]

        return tr, asyncio.run(collect()), gen.client.responses.calls

    # 3a. Non-stream
    tr_ns, _, calls_ns = _run_case(giu_chu_toi_kiem=True, stream=False)
    assert tr_ns.citation_error is None
    assert tr_ns.fixed_outcome == "lam_thay"
    assert tr_ns.answer == fp.CAU_LAM_THAY["dat_cho"]
    assert all(t.get("name") != "goi_y_luu_tru" for c in calls_ns for t in (c.get("tools") or []))

    # 3b. Stream với `giu_chu_toi_kiem=False` (OpenAI stream từng chữ, chữ nháp đã phát dạng delta) ⇒ phát `thay_chu` mang câu thật để thay chữ nháp
    tr_s0, ev_s0, _ = _run_case(giu_chu_toi_kiem=False, stream=True, chu_ve_mot_lan=False)
    assert tr_s0.citation_error is None and tr_s0.fixed_outcome == "lam_thay"
    chu_hien = ""
    for k, d in ev_s0:
        if k == "delta":
            chu_hien += d
        elif k == "thay_chu":
            chu_hien = d
    assert any(k == "thay_chu" and d == fp.CAU_LAM_THAY["dat_cho"] for k, d in ev_s0)
    assert chu_hien == fp.CAU_LAM_THAY["dat_cho"]

    # 3c. Stream với `giu_chu_toi_kiem=True` + `chu_ve_mot_lan=True` (chưa phát nháp) ⇒ phát `delta` mang câu thật
    tr_s1, ev_s1, _ = _run_case(giu_chu_toi_kiem=True, stream=True, chu_ve_mot_lan=True)
    assert tr_s1.citation_error is None and tr_s1.fixed_outcome == "lam_thay"
    assert not any(k == "thay_chu" for k, _ in ev_s1)
    assert [d for k, d in ev_s1 if k == "delta"] == [fp.CAU_LAM_THAY["dat_cho"]]

    # 4. Guard an toàn: lượt có bão/lũ, thời tiết hoặc lịch không tự đổi sang `lam_thay` dù có `citation_error`
    from llm.assistant import _lam_thay_hop_le
    assert _lam_thay_hop_le(AnswerTrace(lam_thay="dat_cho", lich={"khung": {}})) is False
    for guard_kw in ({"thoi_tiet_ctx": {"bao_lu_cau": True}}, {"thoi_tiet": {"khoi": "28°C", "bao_lu": False}}):
        tr_guard = AnswerTrace(
            lam_thay="dat_cho",
            generated=SimpleNamespace(text=bad_reply),
            so_nguon=[],
            **guard_kw,
        )
        _finish_generated(tr_guard, base_flags, cau_k25)
        assert tr_guard.fixed_outcome is None and tr_guard.citation_error is not None


def test_luat_thieu_du_kien_cu_the_giu_tu_choi_va_ngoai_le_nhieu_y():
    assert fp.LUAT_THIEU_DU_KIEN_CU_THE.endswith(fp.INSUFFICIENT_ANSWER)
    assert "hỏi nhiều ý" not in fp.LUAT_THIEU_DU_KIEN_CU_THE
    assert "Tuyệt đối không ghép" not in fp.LUAT_THIEU_DU_KIEN_CU_THE
    assert "Tuyệt đối không ghép câu từ chối khuôn chung với phần đã có [n]" in fp.LUAT_THIEU_DU_KIEN_CU_THE_NHIEU_Y


def test_viet_lai_het_luot_mo_rong_gpt6_va_giu_hanh_vi_cu():
    from core.schema import CitationIntegrityError
    from llm.assistant import TEN_VIET_LAI, _du_dieu_kien_viet_lai_loi_kiem, _viet_lai_het_luot
    from retrieval.full_corpus_context import PackedSource

    src = PackedSource(
        id=1,
        title="Lưu trú Huế",
        heading_path=("Trung tâm",),
        excerpts=("Khách sạn Hương Giang ở trung tâm Huế.",),
        source="tools/goi_y_luu_tru",
    )
    block = "[1] Lưu trú Huế (Trung tâm)\nKhách sạn Hương Giang ở trung tâm Huế."

    def _mk_trace(err_msg: str, *, with_lodging: bool = False, searches: int = 0) -> AnswerTrace:
        return AnswerTrace(
            so_nguon=[src],
            context_parts=[block],
            model_searches=searches,
            goi_y_luu_tru=[{"khu": "trung_tam", "n": 1}] if with_lodging else None,
            citation_error=CitationIntegrityError(err_msg),
        )

    def _mk_gen(reply: str):
        return OpenAIFullCorpusGenerator(
            client=ScriptedClient(lambda n, kw: [answer(reply)]),
            model="gpt-6-luna",
            dinh_tuyen_gpt6=True,
            tro_ly_cau_noi_gpt6=True,
        )

    fl_gpt6 = AssistantFlags(tim_them=True, het_luot_viet_lai=True, dinh_tuyen_gpt6=True)
    fl_cu = AssistantFlags(tim_them=True, het_luot_viet_lai=True, dinh_tuyen_gpt6=False)

    # 1. `dinh_tuyen_gpt6=True`: cứu `lodging availability without source` (kể cả `model_searches=0` khi gọi `goi_y_luu_tru`)
    tr1 = _mk_trace("lodging availability without source", with_lodging=True, searches=0)
    gen1 = _mk_gen("Bạn có thể tham khảo Khách sạn Hương Giang ở trung tâm Huế (chưa kiểm giá và tình trạng phòng trống) [1].")
    ok1 = asyncio.run(_viet_lai_het_luot("Tìm khách sạn còn phòng", gen1, tr1, fl_gpt6, None, None))
    assert ok1 is True and tr1.citation_error is None
    assert "không khẳng định tình trạng còn/hết phòng" in gen1.client.responses.calls[0]["input"][-1]["content"]
    assert tr1.tools[-1]["name"] == TEN_VIET_LAI and tr1.tools[-1]["tu_choi"] is False

    # 2. `dinh_tuyen_gpt6=True`: cứu `Fallback answer must not contain citations` kèm chẩn đoán bỏ câu từ chối khuôn khi có `[n]`
    tr2 = _mk_trace("Fallback answer must not contain citations", searches=1)
    gen2 = _mk_gen(fp.INSUFFICIENT_ANSWER)
    ok2 = asyncio.run(_viet_lai_het_luot("Hỏi thông tin", gen2, tr2, fl_gpt6, None, None))
    assert ok2 is True and tr2.citation_error is None and tr2.answer == fp.INSUFFICIENT_ANSWER
    assert "BỎ HẲN câu 'Tôi không tìm thấy đủ thông tin" in gen2.client.responses.calls[0]["input"][-1]["content"]

    # 3. Lần viết lại VẪN còn lỗi `lodging availability without source` (ngoài `_LOI_KHONG_MA_NGUON`) ⇒ giữ nguyên `trace.citation_error`
    tr3 = _mk_trace("lodging availability without source", with_lodging=True, searches=0)
    gen3 = _mk_gen("Khách sạn Hương Giang hiện vẫn còn phòng cho bạn [1].")
    ok3 = asyncio.run(_viet_lai_het_luot("Tìm khách sạn còn phòng", gen3, tr3, fl_gpt6, None, None))
    assert ok3 is True and tr3.citation_error is not None
    assert str(tr3.citation_error) == "lodging availability without source"

    # 4. Các lỗi ngoại lệ (`itinerary check failed`, `weather/distance numbers without source`) KHÔNG viết lại
    for blocked_err in ("itinerary check failed: thieu_diem", "weather numbers without source: 1", "distance numbers without source: 1"):
        tr_b = _mk_trace(blocked_err, searches=1)
        gen_b = _mk_gen("Không có gì")
        assert asyncio.run(_viet_lai_het_luot("Câu hỏi", gen_b, tr_b, fl_gpt6, None, None)) is False
        assert len(gen_b.client.responses.calls) == 0

    # 5. `dinh_tuyen_gpt6=False`: giữ nguyên hành vi cũ (chỉ cứu `_LOI_KHONG_MA_NGUON` khi `model_searches >= 1`)
    for old_err, searches in (
        ("lodging availability without source", 1),
        ("Fallback answer must not contain citations", 1),
        ("Grounded answer has no citation", 0),
    ):
        tr_old = _mk_trace(old_err, with_lodging=("lodging" in old_err), searches=searches)
        gen_old = _mk_gen(fp.INSUFFICIENT_ANSWER)
        assert asyncio.run(_viet_lai_het_luot("Câu hỏi", gen_old, tr_old, fl_cu, None, None)) is False
        assert len(gen_old.client.responses.calls) == 0

    # 6. Lượt có `history` nhưng chưa tìm kho (`model_searches=0`) và chưa gọi `goi_y_luu_tru` ⇒ nhường cơ chế chạy lại bỏ `nho_cau_tra_loi`
    tr_hist = _mk_trace("Grounded answer has no citation", with_lodging=False, searches=0)
    tr_hist.history = (("Hỏi trước", "Đáp trước"),)
    assert _du_dieu_kien_viet_lai_loi_kiem(tr_hist, fl_gpt6) is False
    tr_hist_lt = _mk_trace("Grounded answer has no citation", with_lodging=True, searches=0)
    tr_hist_lt.history = (("Hỏi trước", "Đáp trước"),)
    assert _du_dieu_kien_viet_lai_loi_kiem(tr_hist_lt, fl_gpt6) is True
    tr_hist_search = _mk_trace("Grounded answer has no citation", with_lodging=False, searches=1)
    tr_hist_search.history = (("Hỏi trước", "Đáp trước"),)
    assert _du_dieu_kien_viet_lai_loi_kiem(tr_hist_search, fl_gpt6) is True


def test_check_sentence_citations_mien_tru_nang_luc_tro_ly():
    from llm.citations import check_sentence_citations

    assert "Về năng lực trợ lý:" in fp.NOI_KHAC_GPT6
    assert "KHÔNG đặt phòng, đặt bàn, mua vé, gọi xe hay gửi tin nhắn thay người dùng" in fp.NOI_KHAC_GPT6
    ans = "Bạn có thể đặt taxi hoặc xe ôm công nghệ tại Huế [1].\nMình không thể gọi xe hộ bạn được."
    res = check_sentence_citations(ans)
    assert res["passed"] is True and res["missing_count"] == 0
    assert any(e["reason"] == "meta" and "không thể gọi xe" in e["text"].lower() for e in res["exempted"])


def test_chan_doan_viet_lai_fallback_kem_trich_dan():
    from core.schema import CitationIntegrityError
    from llm.assistant import _chan_doan_viet_lai

    diag = _chan_doan_viet_lai(CitationIntegrityError("Fallback answer must not contain citations"), 12)
    assert diag is not None
    assert "BỎ HẲN câu 'Tôi không tìm thấy đủ thông tin trong nguồn dữ liệu để trả lời câu hỏi này.'" in diag
    assert "Tư liệu chưa có thông tin về: ..." in diag
    assert "chỉ xuất duy nhất câu từ chối khuôn" in diag
    assert "Tuyệt đối không ghép câu từ chối khuôn chung với phần đã có [n]" in fp.LUAT_THIEU_DU_KIEN_CU_THE_NHIEU_Y


def test_so_y_gpt6_va_khong_doi_so_y_cu():
    from llm.assistant import so_y, so_y_gpt6

    assert so_y_gpt6("Vé tàu hỏa từ Hà Nội vào Huế giá bao nhiêu?") == 1
    assert so_y_gpt6("Vé tàu giá bao nhiêu??") == 1
    assert so_y_gpt6("Đặt giúp mình một phòng đôi gần sông Hương tối thứ bảy này nhé") == 0

    for cau in (
        "Đại Nội mở cửa mấy giờ, có vé online ko?",
        "Ăn bún bò chỗ nào ngon và thuê xe máy gần ga được k?",
        "Quán bánh ép ở Thuận An mở tới tối? Chỗ đó có bán mang về hok?",
    ):
        assert so_y(cau) < 2
        assert so_y_gpt6(cau) >= 2

    deps = _offline_deps()
    dummy_gen = OpenAIFullCorpusGenerator(
        client=ScriptedClient(lambda n, kw: [answer(fp.INSUFFICIENT_ANSWER)]),
        model="gpt-6-luna",
    )
    cau_tat = "Đại Nội mở cửa mấy giờ, có vé online ko?"
    tr_off, tr_on = AnswerTrace(), AnswerTrace()
    asyncio.run(_before_model(cau_tat, *deps, dummy_gen, tr_off, None, None, AssistantFlags(tim_them=True, cau_nhieu_y=True, dinh_tuyen_gpt6=False)))
    asyncio.run(_before_model(cau_tat, *deps, dummy_gen, tr_on, None, None, AssistantFlags(tim_them=True, cau_nhieu_y=True, dinh_tuyen_gpt6=True)))
    assert tr_off.nhieu_y is False and tr_on.nhieu_y is True


def test_cluster2_tool_limit_partial_synthesis_and_router_finance_out_of_scope():
    # 2(a) Hết lượt tim_kho vẫn tổng hợp phần đã có + nêu rõ phần còn thiếu (không từ chối trắng)
    assert "tổng hợp" in fp.TOOL_LIMIT_TEXT.casefold() and "còn thiếu" in fp.TOOL_LIMIT_TEXT.casefold()
    assert "tim_kho" in fp.ASSISTANT_TOOL_NOTE.casefold() and "phần thiếu" in fp.ASSISTANT_TOOL_NOTE.casefold()
    # 2(c) Giá vàng, tỷ giá, chứng khoán, xổ số không gắn Huế -> ngoai_pham_vi ở cả 2 router prompt
    for prompt in (fp.ROUTER_INSTRUCTIONS, fp.ROUTER_INSTRUCTIONS_GPT6):
        low = prompt.casefold()
        for kw in ("giá vàng", "tỷ giá", "chứng khoán", "xổ số"):
            assert kw in low


def test_check_sentence_citations_bo_qua_nhan_luu_tru():
    from llm import itinerary_lodging as ltl
    from llm.citations import check_sentence_citations

    co_so = "Khách sạn Hương Giang ở trung tâm Huế [1]."
    for body in (
        f"{co_so}\n{ltl.NHAN}",
        f"{co_so}\n*{ltl.NHAN}*",
        f"{co_so}\n**{ltl.NHAN}**",
        f"{co_so} {ltl.NHAN}",
        f"{co_so} *{ltl.NHAN}*",
    ):
        res = check_sentence_citations(body)
        assert res["passed"] is True and res["missing_count"] == 0, f"Trượt với: {body!r}"

    # Đối chứng: câu thật thiếu [n] đứng cùng dòng với nhãn (cả cuối dòng lẫn đầu dòng) vẫn bị bắt
    for bad in (
        f"Khách sạn Hương Giang ở trung tâm Huế. {ltl.NHAN}",
        "Gợi ý theo vị trí và hạng sao. Khách sạn Hương Giang ở 51 Lê Lợi.",
        "**Gợi ý theo vị trí và hạng sao.** Khách sạn Hương Giang ở 51 Lê Lợi.",
        "Hãy xem giá và phòng còn trống trên trang đặt phòng. Khách sạn Hương Giang ở 51 Lê Lợi.",
        f"{ltl.NHAN} Khách sạn Hương Giang ở 51 Lê Lợi và giá rẻ.",
    ):
        res_bad = check_sentence_citations(bad)
        assert res_bad["passed"] is False and res_bad["missing_count"] == 1, f"Bị lọt với: {bad!r}"


def test_viet_lai_het_luot_cuu_luu_tru_du_phong_giu_the_ota():
    from core.schema import CitationIntegrityError
    from llm import itinerary_lodging as ltl
    from llm import lodging_recommendations as gylt
    from llm.assistant import TEN_VIET_LAI, _viet_lai_het_luot, luu_tru_cho_giao_dien
    from llm.assistant_parts.postprocess import kiem_tra_luu_tru
    from llm.citations import check_sentence_citations
    from retrieval.full_corpus_context import PackedSource

    du_lieu_mau = {
        "nhan": ltl.NHAN,
        "pham_vi": "Trung tâm",
        "hang_sao": "cao",
        "da_noi_hang": True,
        "ghi_chu_noi_hang": "Đã nới hạng vì khu vực chưa có hạng cao.",
        "co_so": [
            {
                "ten": "Khách sạn Hương Giang",
                "xep_hang": "4 sao",
                "dia_chi": "51 Lê Lợi, TP. Huế",
                "vi_tri": "cách cụm Sông Hương khoảng 0.4 km",
                "links": {"tim_gia": "https://www.google.com/search?q=Huong+Giang"},
            },
            {
                "ten": "Khách sạn Sài Gòn Morin",
                "xep_hang": "4 sao",
                "dia_chi": "30 Lê Lợi, TP. Huế",
                "vi_tri": "",
                "links": {"tim_gia": "https://www.google.com/search?q=Morin"},
            },
        ],
    }
    src = PackedSource(
        id=1,
        title=gylt.TIEU_DE_NGUON,
        heading_path=(gylt.MUC_NGUON,),
        excerpts=(ltl.NHAN, "1. **Khách sạn Hương Giang** (4 sao) — 51 Lê Lợi, TP. Huế · cách cụm Sông Hương khoảng 0.4 km"),
        source=gylt.NGUON_SOURCE,
    )
    block = "[1] Gợi ý lưu trú\n1. Khách sạn Hương Giang (4 sao)"
    fl = AssistantFlags(tim_them=True, het_luot_viet_lai=True, dinh_tuyen_gpt6=True)

    for err_msg, bad_rewrite in (
        ("lodging price without source", "Khách sạn Hương Giang giá khoảng 900.000 đồng/đêm [1]."),
        ("lodging availability without source", "Khách sạn Hương Giang hiện vẫn còn phòng trống [1]."),
    ):
        tr = AnswerTrace(
            so_nguon=[src],
            context_parts=[block],
            goi_y_luu_tru=[{"khu": "trung_tam", "n": 2, "du_lieu": du_lieu_mau}],
            citation_error=CitationIntegrityError(err_msg),
        )
        gen = OpenAIFullCorpusGenerator(
            client=ScriptedClient(lambda n, kw, r=bad_rewrite: [answer(r)]),
            model="gpt-6-luna",
            dinh_tuyen_gpt6=True,
            tro_ly_cau_noi_gpt6=True,
        )
        ok = asyncio.run(_viet_lai_het_luot("Gợi ý khách sạn tầm 1 triệu", gen, tr, fl, None, None))
        assert ok is True
        assert tr.citation_error is None
        assert tr.tools[-1]["name"] == TEN_VIET_LAI
        assert tr.tools[-1]["tu_choi"] is False
        assert tr.tools[-1]["luu_tru_du_phong"] is True
        assert tr.vet.get("luu_tru_du_phong") is True
        assert ltl.NHAN in (tr.answer or "")
        assert "Khách sạn Hương Giang" in (tr.answer or "") and "Khách sạn Sài Gòn Morin" in (tr.answer or "")
        assert du_lieu_mau["ghi_chu_noi_hang"] in (tr.answer or "")

        card = luu_tru_cho_giao_dien(tr)
        assert card is not None and len(card["co_so"]) == 2
        kiem_tra_luu_tru(tr, tr.answer)
        assert tr.citation_error is None
        assert check_sentence_citations(tr.answer)["passed"] is True
        from llm.assistant_parts.rewrite import _eligible_sentence_rewrite
        assert _eligible_sentence_rewrite("Gợi ý khách sạn", tr, AssistantFlags(tim_them=True, kiem_trich_dan_cau=True)) is False
