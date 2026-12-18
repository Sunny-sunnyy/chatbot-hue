"""Thí nghiệm tốc độ #6 (plan `docs/superpowers/plans/2026-11-04-phase-9-toc-do-song-song-plan.md`, tiêu chí T + Q1 mức đơn vị):
phần `tro_ly_hue` chạy cùng lúc định tuyến, sự kiện giữ tới khi có tuyến. Đường tìm thật (Qdrant chỉ đọc, e5 local); model thay bằng client
trả lời theo kịch bản có độ trễ cho trước — **không** phải bằng chứng hành vi model, chỉ kiểm thứ tự / giữ / bỏ / gộp của code."""
import asyncio
import dataclasses
import itertools
import json

import pytest
from openai.types.responses import Response, ResponseCompletedEvent, ResponseCreatedEvent, ResponseTextDeltaEvent

from core.settings_loader import load_settings
from evaluation.full_corpus_eval import build_context_builder, build_retrieval
from llm.assistant import AnswerTrace, AssistantFlags, answer_turn_stream, answer_turn_stream_parallel
from llm.full_corpus_prompt import EMERGENCY_ANSWER, OUT_OF_SCOPE_ANSWER, ROUTER_INSTRUCTIONS
from llm.generator_openai_full_corpus import OpenAIFullCorpusGenerator

ON = AssistantFlags(router=True, tim_them=True, song_song_tra_loi=True)
OFF = dataclasses.replace(ON, song_song_tra_loi=False)
QUERY = "Giá vé tham quan Đại Nội Huế là bao nhiêu?"
USAGE = {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120,
         "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0}, "output_tokens_details": {"reasoning_tokens": 0}}
_ids = itertools.count(1)


def message(payload: dict) -> dict:
    return {"type": "message", "id": f"msg_{next(_ids)}", "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "text": json.dumps(payload, ensure_ascii=False), "annotations": []}]}


class TimedResponses:
    """Định tuyến (nhận ra bằng lời dặn) trả `route` sau `router_delay`; lần gọi khác (trợ lý / trò chuyện) trả câu có `[1]` sau `answer_delay`.
    Ghi kwargs mọi lần gọi + thời điểm định tuyến xong."""

    def __init__(self, route, router_delay, answer_delay, answer_fails=False):
        self.route, self.router_delay, self.answer_delay, self.answer_fails = route, router_delay, answer_delay, answer_fails
        self.calls, self.router_done = [], False

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        is_router = str(kwargs.get("instructions", "")).startswith(ROUTER_INSTRUCTIONS[:80])
        await asyncio.sleep(self.router_delay if is_router else self.answer_delay)
        if is_router:
            self.router_done = True
            output = [message({"route": self.route})]
        else:
            if self.answer_fails:
                raise RuntimeError("lần trả lời lỗi")
            output = [message({"answer": "Vé Đại Nội có trong bảng giá [1]."})]
        response = Response.model_validate({"id": f"resp_{next(_ids)}", "created_at": 0, "model": "probe", "object": "response",
                                            "output": output, "parallel_tool_calls": False, "tool_choice": "auto", "tools": [],
                                            "usage": USAGE, "status": "completed"})
        if not kwargs.get("stream"):
            return response

        async def events():
            yield ResponseCreatedEvent.model_validate({"type": "response.created", "response": response.model_dump(), "sequence_number": 0})
            yield ResponseTextDeltaEvent.model_validate({"type": "response.output_text.delta", "item_id": output[0]["id"], "output_index": 0,
                                                         "content_index": 0, "delta": output[0]["content"][0]["text"],
                                                         "sequence_number": 1, "logprobs": []})
            yield ResponseCompletedEvent.model_validate({"type": "response.completed", "response": response.model_dump(), "sequence_number": 2})
        return events()


class Client:
    def __init__(self, responses):
        self.responses = responses

    async def close(self):
        return None


@pytest.fixture(scope="module")
def deps():
    settings = load_settings(validate_private_paths=False)
    service = build_retrieval(settings, settings["full_corpus_runtime"]["retrieval_treatment"])
    yield service, build_context_builder(settings)
    service.close()


def collect(deps, fn, flags, **script):
    """Chạy một lượt stream; ghi mỗi sự kiện kèm "định tuyến đã xong chưa" lúc sự kiện ra."""
    responses = TimedResponses(**script)
    gen = OpenAIFullCorpusGenerator(client=Client(responses), model="probe")

    async def go():
        trace, seen = AnswerTrace(), []
        async for kind, data in fn(QUERY, *deps, gen, trace, flags):
            seen.append((kind, data, responses.router_done))
        return trace, seen

    trace, seen = asyncio.run(go())
    return trace, seen, responses.calls


def _request_bytes(calls):
    return sorted(json.dumps(c, ensure_ascii=False, sort_keys=True, default=str) for c in calls)


def test_flag_off_is_exactly_the_old_stream(deps):
    old = collect(deps, answer_turn_stream, OFF, route="tro_ly_hue", router_delay=0, answer_delay=0)
    new = collect(deps, answer_turn_stream_parallel, OFF, route="tro_ly_hue", router_delay=0, answer_delay=0)
    assert [(k, d) for k, d, _ in new[1]] == [(k, d) for k, d, _ in old[1]]
    assert _request_bytes(new[2]) == _request_bytes(old[2])  # Q1 mức đơn vị: cùng yêu cầu gửi model


def test_kept_route_holds_events_until_routed_and_sends_same_requests(deps):
    """Trợ lý xong trước định tuyến ⇒ không sự kiện nào ngoài `routing` ra trước khi có tuyến; chuỗi sự kiện + yêu cầu như đường cũ."""
    old_trace, old_events, old_calls = collect(deps, answer_turn_stream, OFF, route="tro_ly_hue", router_delay=0, answer_delay=0)
    trace, events, calls = collect(deps, answer_turn_stream_parallel, ON, route="tro_ly_hue", router_delay=0.4, answer_delay=0)
    assert events[0][:2] == ("status", {"stage": "routing"})
    assert all(done for _, _, done in events[1:])  # mọi sự kiện sau `routing` ra khi định tuyến đã xong
    assert [(k, d) for k, d, _ in events] == [(k, d) for k, d, _ in old_events]
    assert _request_bytes(calls) == _request_bytes(old_calls)
    assert trace.answer == old_trace.answer and [s.id for s in trace.so_nguon] == [s.id for s in old_trace.so_nguon]
    assert [c["route"] for c in trace.llm_calls] == [c["route"] for c in old_trace.llm_calls]  # định tuyến rồi trả lời
    assert trace.n_tra_loi_bo == 0 and trace.usd_bo is None


def test_other_route_discards_everything_of_the_early_answer(deps):
    trace, events, _ = collect(deps, answer_turn_stream_parallel, ON, route="ngoai_pham_vi", router_delay=0.3, answer_delay=0)
    assert [(k, d) for k, d, _ in events] == [("status", {"stage": "routing"}), ("delta", OUT_OF_SCOPE_ANSWER)]
    assert trace.so_nguon == [] and trace.tools == [] and trace.packed is None and trace.cited == ()  # như câu cố định đường cũ
    assert [c["route"] for c in trace.llm_calls] == ["router"]
    assert trace.n_tra_loi_bo == 1 and trace.bo_huy_giua is False and trace.usd_bo > 0  # xong trước tuyến ⇒ usage thật


def test_cancelled_mid_answer_counts_lower_bound_and_does_not_delay_fixed_answer(deps):
    trace, events, _ = collect(deps, answer_turn_stream_parallel, ON, route="ngoai_pham_vi", router_delay=0, answer_delay=2)
    assert [d for k, d, _ in events if k == "delta"] == [OUT_OF_SCOPE_ANSWER]
    assert trace.n_tra_loi_bo == 1 and trace.bo_huy_giua is True
    assert trace.usd_bo is not None and trace.usd_bo >= 0  # lần gọi bị huỷ: không usage ⇒ chỉ cận dưới (có thể 0 khi huỷ trước model)


def test_chat_route_uses_old_chat_path(deps):
    trace, events, calls = collect(deps, answer_turn_stream_parallel, ON, route="tro_chuyen", router_delay=0.2, answer_delay=0)
    assert trace.route == "tro_chuyen" and trace.so_nguon == [] and trace.cited == ()
    assert [c["route"] for c in trace.llm_calls] == ["router", "tro_chuyen"] and trace.n_tra_loi_bo == 1
    assert "searched" not in [d.get("stage") for k, d, _ in events if k == "status"]


def test_router_error_keeps_early_answer(deps):
    class FailingRouter(TimedResponses):
        async def create(self, **kwargs):
            if str(kwargs.get("instructions", "")).startswith(ROUTER_INSTRUCTIONS[:80]):
                self.calls.append(kwargs)
                await asyncio.sleep(0.2)
                self.router_done = True
                raise RuntimeError("định tuyến lỗi")
            return await super().create(**kwargs)

    responses = FailingRouter(route="tro_ly_hue", router_delay=0, answer_delay=0)
    gen = OpenAIFullCorpusGenerator(client=Client(responses), model="probe")

    async def go():
        trace = AnswerTrace()
        events = [e async for e in answer_turn_stream_parallel(QUERY, *deps, gen, trace, ON)]
        return trace, events

    trace, events = asyncio.run(go())
    assert trace.route_error == "router_failed" and trace.route == "tro_ly_hue"
    assert any(k == "delta" for k, _ in events) and trace.n_tra_loi_bo == 0


def test_early_answer_error_is_dropped_when_route_is_other(deps):
    trace, events, _ = collect(deps, answer_turn_stream_parallel, ON, route="ngoai_pham_vi", router_delay=0.3, answer_delay=0, answer_fails=True)
    assert [d for k, d, _ in events if k == "delta"] == [OUT_OF_SCOPE_ANSWER] and trace.n_tra_loi_bo == 1


def test_emergency_route_drops_early_answer_and_returns_fixed(deps):
    """Phương án A (Gói Vá B): khan_cap trả ngay EMERGENCY_ANSWER, huỷ nhánh chạy song song tro_ly_hue."""
    trace, events, _ = collect(deps, answer_turn_stream_parallel, ON, route="khan_cap", router_delay=0.2, answer_delay=0)
    assert trace.route == "khan_cap" and trace.emergency_by == "router"
    assert trace.fixed_outcome == "emergency" and trace.answer == EMERGENCY_ANSWER
    assert trace.documents is None and trace.cited == ()
    assert trace.n_tra_loi_bo == 1
    assert [d for k, d, _ in events if k == "delta"] == [EMERGENCY_ANSWER]


# ---------- B161 M-1: lượt mang giá trị nút (B4b / B5) — phần chạy trước nhận đủ đầu vào route đặt ----------

def _run(deps, fn, flags, trace, query, gen):
    async def go():
        return [e async for e in fn(query, *deps, gen, trace, flags)]
    return asyncio.run(go())


def test_button_turn_sends_same_requests_and_keeps_route_inputs(deps):
    from llm.clarify_form import TruongInput, ghep_cau
    query = ghep_cau(QUERY, TruongInput(so_ngay="2"))  # câu ghép tới model; lần tìm đầu bằng câu gốc (B4 m-3)
    sent = {}
    for name, fn, flags, delay in (("old", answer_turn_stream, OFF, 0), ("new", answer_turn_stream_parallel, ON, 0.3)):
        responses = TimedResponses(route="tro_ly_hue", router_delay=delay, answer_delay=0)
        trace = AnswerTrace(truong={"so_ngay": "2"}, search_query=QUERY)
        events = _run(deps, fn, flags, trace, query, OpenAIFullCorpusGenerator(client=Client(responses), model="probe"))
        sent[name] = (trace, events, responses.calls)
    (t_old, e_old, c_old), (t_new, e_new, c_new) = sent["old"], sent["new"]
    assert _request_bytes(c_new) == _request_bytes(c_old) and e_new == e_old
    assert (t_new.truong, t_new.search_query) == ({"so_ngay": "2"}, QUERY) and [s.id for s in t_new.so_nguon] == [s.id for s in t_old.so_nguon]


def test_b5_answer_now_on_parallel_path_does_not_ask_twice(deps):
    from test_b2_tool_loop import answer, generator as scripted
    from test_itinerary_v1 import BANG, CAU, lich_call, tool_names, viet_theo_khung

    def script(_n, kw):  # theo nội dung lần gọi (định tuyến và trợ lý chạy cùng lúc ⇒ thứ tự không cố định)
        if str(kw.get("instructions", "")).startswith(ROUTER_INSTRUCTIONS[:80]):
            return [message({"route": "tro_ly_hue"})]
        has_output = any(isinstance(i, dict) and i.get("type") == "function_call_output" for i in kw["input"])
        return [answer(viet_theo_khung(kw))] if has_output else [lich_call()] if "lich_trinh" in tool_names(kw) else [answer("x [1].")]

    flags = dataclasses.replace(ON, lich_trinh=True, bang_lich=BANG)
    now = AnswerTrace(truong={}, search_query=CAU)  # "Trả lời luôn": `truong` rỗng ⇒ code đặt tạm 1 ngày, không thẻ lần hai (B5 D15)
    _run(deps, answer_turn_stream_parallel, flags, now, CAU, scripted(script))
    assert now.clarify is None and now.lich["khung"]["tham_so"]["so_ngay_tam"] and now.answer.startswith("Mình hiểu: 1 ngày (tạm)")
    ask = AnswerTrace()  # cùng câu, không bấm nút ⇒ code hỏi số ngày (đối chứng: trường quyết định kết quả)
    _run(deps, answer_turn_stream_parallel, flags, ask, CAU, scripted(script))
    assert ask.fixed_outcome == "hoi_lai" and [t["ten"] for t in ask.clarify["truong"]] == ["so_ngay"]


def _offline_lodging_flags():
    return AssistantFlags(
        router=True,
        tim_them=True,
        tra_web=True,
        song_song_tra_loi=True,
        goi_y_luu_tru=True,
        luu_tru_bang={"co_so": [], "cum_ve_khu": {}},
        noi_that_lam_thay=True,
        so_lan_tim_kho=2,
        canh_bao_vong_con_lai=True,
    )


def _offline_stub_deps():
    from types import SimpleNamespace
    from core.schema import RetrievedDocument
    from retrieval.full_corpus_context import PackedContext, PackedSource

    doc = RetrievedDocument(
        id="travel/services/luu-tru.md#0", score=0.9, text="Lưu trú Huế gần Đại Nội.",
        metadata={"source": "travel/services/luu-tru.md", "title": "Lưu trú Huế", "heading_path": [], "evidence_parts": [], "domain": "travel"},
    )
    src = PackedSource(id=1, title="Lưu trú Huế", heading_path=(), excerpts=("Lưu trú Huế gần Đại Nội.",), source="travel/services/luu-tru.md")

    class _Ret:
        def __init__(self):
            self.queries: list[str] = []

        def search(self, query: str):
            self.queries.append(query)
            return SimpleNamespace(documents=[doc], trace=SimpleNamespace(timings_ms={"dense_ms": 1.0}))

    class _Builder:
        def build(self, *_a, **_kw):
            return PackedContext("[Nguồn 1]\nLưu trú Huế gần Đại Nội.", (src,), 20, (doc.id,))

    return _Ret(), _Builder()


def test_a2a_speculative_prefetch_overlaps_and_cancels_on_discard(monkeypatch):
    from llm import web_fallback as tw
    from llm.assistant_parts.streaming_parallel import WEB_EARLY_EXIT_LUU_TRU_ENV, WEB_SPECULATIVE_ENV, answer_core
    from llm.assistant_parts.web_gate import nen_early_exit_luu_tru, nen_prefetch_web
    from llm.full_corpus_prompt import INSUFFICIENT_ANSWER, TU_WEB_LUAT
    from test_b2_tool_loop import answer, generator as scripted, tool_call

    monkeypatch.delenv(WEB_SPECULATIVE_ENV, raising=False)
    monkeypatch.delenv(WEB_EARLY_EXIT_LUU_TRU_ENV, raising=False)
    flags = _offline_lodging_flags()
    cau = "Gợi ý khách sạn hoặc homestay ở Huế tầm 500k đến 1 triệu gần Đại Nội"

    # Kiểm predicate prefetch & early-exit
    assert nen_prefetch_web(cau, AnswerTrace(), flags) is True
    assert nen_early_exit_luu_tru(cau, AnswerTrace(), flags) is True
    assert nen_early_exit_luu_tru("Gợi ý khách sạn tầm 500k ở Huế", AnswerTrace(), flags) is True
    assert nen_early_exit_luu_tru("Gợi ý khách sạn 500k và cho biết Đại Nội mở mấy giờ?", AnswerTrace(), flags) is False
    assert nen_early_exit_luu_tru("Khách sạn ở Huế có hồ bơi không?", AnswerTrace(), flags) is False
    assert nen_early_exit_luu_tru("Gợi ý khách sạn 500k, đừng tra web", AnswerTrace(), flags) is False
    assert nen_early_exit_luu_tru("Đặt giúp mình phòng khách sạn 500k", AnswerTrace(), flags) is False
    assert nen_early_exit_luu_tru("Huế đang bão, khách sạn 500k nào an toàn?", AnswerTrace(), flags) is False
    flags_nt = dataclasses.replace(flags, web_cau_noi_tiep=True)
    assert nen_prefetch_web(cau, AnswerTrace(history=(("Huế", "ok"),)), flags_nt) is False

    # Case 1: bật speculative_web -> 2 query khách sạn + homestay chạy TRƯỚC khi router xong, không gọi trùng, xen kẽ zip_longest
    async def _run_case(*, route: str, spec_on: bool, delay: float = 0.01):
        router_done = False
        serper_events: list[tuple[str, bool]] = []
        cancelled = []

        async def _fake_tim_web(q: str):
            serper_events.append((q, router_done))
            try:
                await asyncio.sleep(delay)
            except asyncio.CancelledError:
                cancelled.append(q)
                raise
            tag = "ks" if "khách sạn" in q.lower() else "hs"
            return tw.KetQuaWeb(
                trang_thai="ok",
                so_web=[
                    {"id": i + 1, "title": f"{tag}-{i}", "snippet": f"Giá 600.000đ {tag}", "link": f"https://{tag}.example.vn/{i}", "domain": f"{tag}.example.vn", "ngay": None}
                    for i in range(6)
                ],
                ms=5.0,
                usd=0.001,
            )

        class _SlowRouteResponses:
            async def create(self, **kwargs):
                nonlocal router_done
                ins = str(kwargs.get("instructions") or "")
                if ins.startswith(ROUTER_INSTRUCTIONS[:80]):
                    await asyncio.sleep(0.08)
                    router_done = True
                    out = [message({"route": route})]
                elif ins == TU_WEB_LUAT:
                    out = [message({"answer": "Giá tham khảo khoảng 600.000đ [w1][w2]."})]
                else:
                    out = [message({"answer": INSUFFICIENT_ANSWER})]
                resp = Response.model_validate({
                    "id": f"resp_{next(_ids)}", "created_at": 0, "model": "probe", "object": "response",
                    "output": out, "parallel_tool_calls": False, "tool_choice": "auto", "tools": [],
                    "usage": USAGE, "status": "completed",
                })
                if not kwargs.get("stream"):
                    return resp

                async def _evs():
                    yield ResponseCreatedEvent.model_validate({"type": "response.created", "response": resp.model_dump(), "sequence_number": 0})
                    yield ResponseTextDeltaEvent.model_validate({"type": "response.output_text.delta", "item_id": out[0]["id"], "output_index": 0, "content_index": 0, "delta": out[0]["content"][0]["text"], "sequence_number": 1, "logprobs": []})
                    yield ResponseCompletedEvent.model_validate({"type": "response.completed", "response": resp.model_dump(), "sequence_number": 2})

                return _evs()

        ret, bld = _offline_stub_deps()
        trace = AnswerTrace()
        gen = OpenAIFullCorpusGenerator(client=Client(_SlowRouteResponses()), model="probe")
        events = [e async for e in answer_core(cau, ret, bld, gen, trace, flags, None, _fake_tim_web, speculative_web=spec_on)]
        return trace, events, serper_events, cancelled

    # Mặc định TẮT: chỉ gọi Serper sau khi router xong
    tr_off, _, ev_off, _ = asyncio.run(_run_case(route="tro_ly_hue", spec_on=False))
    assert len(ev_off) == 2 and all(done for _, done in ev_off)
    assert "web_prefetch_hit" not in tr_off.vet

    # Bật speculative_web: gọi trước khi router xong, tổng đúng 2 lần (không trùng), xen kẽ ks/hs
    tr_on, _, ev_on, _ = asyncio.run(_run_case(route="tro_ly_hue", spec_on=True))
    assert len(ev_on) == 2 and all(not done for _, done in ev_on)
    assert tr_on.vet.get("web_prefetch_hit") == 2 and tr_on.web["outcome"] == "co_muc"
    titles = [s["title"] for s in tr_on.vet["web"]["so_web"]]
    assert len(titles) == 8 and titles[:4] == ["ks-0", "hs-0", "ks-1", "hs-1"]

    # Route ngoai_pham_vi: hủy task prefetch đang chạy, không gán trace.web
    tr_disc, _, ev_disc, cancelled = asyncio.run(_run_case(route="ngoai_pham_vi", spec_on=True, delay=2.0))
    assert tr_disc.web is None and tr_disc.answer == OUT_OF_SCOPE_ANSWER
    assert len(ev_disc) == 2 and len(cancelled) == 2

    # Case 2: early_exit_luu_tru chặn tim_kho phụ (model gọi tim_kho -> trả TOOL_LIMIT_TEXT, không gọi retrieval_service lần 2)
    ret, bld = _offline_stub_deps()
    trace_ee = AnswerTrace()
    seen_tool_out = []

    def _ee_script(_n, kw):
        ins = kw.get("instructions") or ""
        if ins.startswith(ROUTER_INSTRUCTIONS[:80]):
            return [message({"route": "tro_ly_hue"})]
        outs = [item["output"] for item in kw["input"] if isinstance(item, dict) and item.get("type") == "function_call_output"]
        if outs:
            seen_tool_out.extend(outs)
            return [answer("Bạn có thể tham khảo lưu trú gần Đại Nội [1].")]
        return [tool_call("giá phòng khách sạn 500k Huế")]

    async def _noop_web(_q):
        return tw.KetQuaWeb(trang_thai="rong")

    async def _run_ee():
        return [
            e async for e in answer_core(
                "Gợi ý khách sạn tầm 500k ở Huế", ret, bld, scripted(_ee_script),
                trace_ee, dataclasses.replace(flags, song_song_tra_loi=False), None, _noop_web,
                early_exit_luu_tru=True,
            )
        ]

    asyncio.run(_run_ee())
    assert len(ret.queries) == 1  # chỉ lần tìm đầu của before_model; vòng tim_kho phụ bị chặn
    assert trace_ee.vet.get("web_early_exit_luu_tru") is True
    assert any(t.get("name") == "tim_kho" and t.get("het_luot") is True for t in trace_ee.tools)
    assert seen_tool_out and "Đã hết lượt tìm kho" in seen_tool_out[0]


def test_a2a_rw1_rw2_followup_emergency_and_discard_route_flags(monkeypatch):
    from llm import web_fallback as tw
    from llm.assistant_parts import streaming_parallel as sp
    from llm.assistant_parts.web_gate import nen_early_exit_luu_tru, nen_prefetch_web
    from test_b2_tool_loop import generator as scripted

    monkeypatch.delenv(sp.WEB_SPECULATIVE_ENV, raising=False)
    monkeypatch.delenv(sp.WEB_EARLY_EXIT_LUU_TRU_ENV, raising=False)
    flags = _offline_lodging_flags()
    flags_nt = dataclasses.replace(flags, web_cau_noi_tiep=True)
    hist = (("Gợi ý vài quán cà phê gần Đại Nội", "Có quán A."),)

    # RW-1: chặn câu nối tiếp (kể cả khi nhieu_y=False/True), chặn khẩn cấp tự do & bao_lu_lan_dau
    for q in ("còn khách sạn 500k gần đó thì sao?", "Tóm tắt lại gợi ý khách sạn 500k nãy giờ"):
        assert nen_early_exit_luu_tru(q, AnswerTrace(history=hist), flags_nt) is False, q
        assert nen_prefetch_web(q, AnswerTrace(history=hist), flags_nt) is False, q
    assert nen_early_exit_luu_tru("Gợi ý khách sạn 500k ở Huế", AnswerTrace(nhieu_y=True), flags) is False
    assert nen_early_exit_luu_tru("Gợi ý khách sạn 500k ở Huế", AnswerTrace(bao_lu_lan_dau=True), flags) is False
    assert nen_prefetch_web("Gợi ý khách sạn 500k ở Huế", AnswerTrace(bao_lu_lan_dau=True), flags) is False
    cau_kc = "Cấp cứu 115! Cháy khách sạn 500k Huế"
    assert nen_prefetch_web(cau_kc, AnswerTrace(), flags) is False
    assert nen_early_exit_luu_tru(cau_kc, AnswerTrace(), flags) is False
    # G-A3: chặn prefetch ngoài Huế (giữ nguyên câu Huế, câu so sánh có nhắc Huế và di tích Bác tại Huế).
    from llm.freeform_planning import co_nhac_hue

    assert nen_prefetch_web("Khách sạn 500k ở Đà Nẵng", AnswerTrace(), flags) is False
    assert nen_prefetch_web("Homestay Hội An dưới 1 triệu", AnswerTrace(), flags) is False
    assert nen_early_exit_luu_tru("Khách sạn 500k ở Đà Nẵng", AnswerTrace(), flags) is False
    assert nen_prefetch_web("Khách sạn 500k ở Đà Nẵng - thuế VAT", AnswerTrace(), flags) is False
    assert nen_prefetch_web("Homestay Đà Nẵng 500k đã gồm thuế chưa", AnswerTrace(), flags) is False
    assert nen_prefetch_web("Khách sạn 500k ở Huế", AnswerTrace(), flags) is True
    assert nen_prefetch_web("So sánh khách sạn 500k ở Đà Nẵng và Huế", AnswerTrace(), flags) is True
    assert nen_prefetch_web("homestay 500k da nang va hue", AnswerTrace(), flags) is True
    assert nen_prefetch_web("Khách sạn 500k ở Đà Nẵng và Hue", AnswerTrace(), flags) is True
    assert nen_prefetch_web("Khách sạn 500k ở Đà Nẵng và Hu\u200bế", AnswerTrace(), flags) is True
    assert nen_prefetch_web("Khách sạn 500k gần Bảo tàng Hồ Chí Minh", AnswerTrace(), flags) is True
    # LUU_TRU_TU không chứa "khach san" không dấu; kiểm riêng co_nhac_hue nhận đúng "hue" và loại "thuế".
    assert co_nhac_hue("khach san 500k da nang va hue") is True
    assert co_nhac_hue("Khách sạn 500k ở Đà Nẵng - thuế VAT") is False

    async def _noop_web(_q):
        return tw.KetQuaWeb(trang_thai="rong")

    # RW-2a: parallel nhánh `not keep` (route="tro_chuyen") phải trả lại flags.so_lan_tim_kho gốc và gỡ dấu vet
    real_stream = sp.answer_turn_stream
    captured_fallback_flags: list[AssistantFlags] = []

    async def _spy_stream(query, retrieval_service, context_builder, generator, trace, f, recorder=None, tim_web=None):
        if trace.route == "tro_chuyen":
            captured_fallback_flags.append(f)
            trace.answer = "Chào bạn."
            yield "delta", trace.answer
            return
        async for ev in real_stream(query, retrieval_service, context_builder, generator, trace, f, recorder, tim_web):
            yield ev

    monkeypatch.setattr(sp, "answer_turn_stream", _spy_stream)
    ret_p, bld_p = _offline_stub_deps()
    tr_p = AnswerTrace()
    gen_chat = scripted(lambda _n, kw: [message({"route": "tro_chuyen"})] if str(kw.get("instructions") or "").startswith(ROUTER_INSTRUCTIONS[:80]) else [message({"answer": "Chào bạn."})])
    asyncio.run(
        asyncio.wait_for(
            _collect_async(sp.answer_core("Gợi ý khách sạn tầm 500k ở Huế", ret_p, bld_p, gen_chat, tr_p, flags, None, _noop_web, early_exit_luu_tru=True)),
            timeout=10,
        )
    )
    assert tr_p.route == "tro_chuyen"
    assert len(captured_fallback_flags) == 1 and captured_fallback_flags[0].so_lan_tim_kho == flags.so_lan_tim_kho
    assert captured_fallback_flags[0].router is False and captured_fallback_flags[0].tra_web is False
    assert "web_early_exit_luu_tru" not in tr_p.vet

    # RW-2b: no_parallel rẽ sang ngoai_pham_vi hoặc tro_chuyen phải gỡ web_early_exit_luu_tru khỏi trace.vet
    monkeypatch.setattr(sp, "answer_turn_stream", real_stream)
    flags_np = dataclasses.replace(flags, song_song_tra_loi=False)
    for route in ("ngoai_pham_vi", "tro_chuyen"):
        ret_np, bld_np = _offline_stub_deps()
        tr_np = AnswerTrace()
        gen_r = scripted(
            lambda _n, kw, _r=route: [message({"route": _r})]
            if str(kw.get("instructions") or "").startswith(ROUTER_INSTRUCTIONS[:80])
            else [message({"answer": "Chào bạn."})]
        )
        asyncio.run(
            _collect_async(
                sp.answer_core("Gợi ý khách sạn tầm 500k ở Huế", ret_np, bld_np, gen_r, tr_np, flags_np, None, _noop_web, early_exit_luu_tru=True)
            )
        )
        assert tr_np.route == route
        assert "web_early_exit_luu_tru" not in tr_np.vet


async def _collect_async(aiter):
    return [item async for item in aiter]
