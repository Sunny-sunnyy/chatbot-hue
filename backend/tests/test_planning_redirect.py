"""Cờ `len_lich_dan_trang` (20/11) — câu nhờ lập lịch nhiều ngày gõ trong ô chat ⇒ code nối một dòng trỏ sang trang Lên kế hoạch.
Hàm thuần + chỗ gắn ở `set_notice`, `_before_model`, `_merge_spec`; không model, không mạng, không Qdrant. Câu trong test tự đặt (không phải câu bộ đo).
Đây KHÔNG phải bằng chứng trên câu trả lời thật — phần đó là bộ dò độc lập + một lượt thật qua giao diện."""
import asyncio
import dataclasses
import itertools
import json
from types import SimpleNamespace

import httpx
import pytest
from openai.types.responses import Response, ResponseCompletedEvent, ResponseCreatedEvent, ResponseTextDeltaEvent

from core.schema import RetrievedDocument
from llm import web_fallback as tw
from llm.assistant import (AnswerTrace, AssistantFlags, answer_turn, answer_turn_stream, answer_turn_stream_parallel,
                           set_notice)
from llm.full_corpus_prompt import EMERGENCY_ANSWER, INSUFFICIENT_ANSWER, ROUTER_INSTRUCTIONS
from llm.generator_openai_full_corpus import OpenAIFullCorpusGenerator
from llm.planning_redirect import CAU_DAN_TRANG, TEN_TRANG, nho_len_lich
from retrieval.full_corpus_context import PackedContext, PackedSource

PHAI_NHAN = [
    "lên lịch giúp mình 2 ngày ở Huế",
    "mình đi Huế 3 ngày với gia đình, xếp lịch trình giúp mình với",
    "Lập giúp tôi kế hoạch đi Huế 4 ngày",
    "gợi ý lịch trình Huế 2 ngày 1 đêm",
    "Xếp cho mình lịch đi Huế ba ngày nhé",
    "tư vấn lịch trình 3 ngày 2 đêm ở Huế cho cặp đôi",
    "bạn lên giúp mình một lịch trình tham quan Huế trong 2 ngày được không?",
    "Sắp xếp lịch trình 5 ngày ở Huế cho nhà có trẻ nhỏ",
    "soạn kế hoạch du lịch Huế 1 ngày",
    "làm cho mình lịch trình đi Huế hai ngày, thích di tích",
    "tạo lịch trình 3 ngày khám phá Huế",
    "thiết kế giúp em lịch trình Huế 4 ngày 3 đêm",
    "cho mình xin lịch trình Huế 3 ngày 2 đêm",   # ba câu bộ dò mù của phiên C trượt ở bản đầu
    "Lên lịch 2N1Đ ở Huế giúp mình",
    "mình cần một lịch trình 2 ngày đi các lăng và Đại Nội",
]
KHONG_NHAN = [
    "dời Đại Nội trong lịch này sang ngày 2",                      # sửa lịch đã lập
    "tóm gọn lịch đó để mình chép, đi 2 ngày thôi",                 # hỏi về lịch đã có
    "lịch trình Huế 3 ngày 2 đêm tốn bao nhiêu tiền",               # hỏi giá
    "Lễ hội Cầu ngư tổ chức mấy ngày",                               # không nhờ lập lịch
    "gợi ý lịch diễn ca Huế trong 2 ngày tới",                       # lịch diễn
    "xếp lịch mở cửa các lăng trong 3 ngày Tết giúp mình",           # lịch mở cửa
    "ở Huế 2 ngày thì nên ăn gì",                                    # có số ngày, không nhờ lập lịch
    "Huế có gì chơi trong 3 ngày",                                   # hỏi gợi ý chung, không có động từ nhờ + lịch
    "bài Lịch trình du lịch Huế ngắn ngày viết gì",                  # hỏi về một bài
    "lên lịch giúp mình đi ăn tối nay",                              # không có số ngày
    "tạo lịch tàu từ Huế đi Đà Nẵng 2 ngày tới",                     # lịch tàu
    "mình cần lịch mở cửa Đại Nội 2 ngày Tết",                       # "cần" + lịch mở cửa
    "xin lịch diễn Nhã nhạc 3 ngày tới",                             # "xin" + lịch diễn
    "cần mấy ngày để đi hết các lăng",                               # "cần" + số ngày, không có lịch
    # review của phiên C: động từ nhờ và chữ "lịch" không thuộc về nhau / người dùng đã tự có lịch / không phải lịch đi chơi
    "gợi ý quán ăn theo lịch trình 2 ngày của mình",
    "lên Đại Nội theo lịch trình 2 ngày thì nên đi buổi nào",
    "mình tự lập lịch 3 ngày rồi, bạn xem giúp có hợp lý không",
    "làm thế nào để đổi lịch 2 ngày thành 3 ngày",
    "xếp hàng mua vé theo lịch 3 ngày Festival có lâu không",
    "soạn lịch trình 3 ngày: ngày 1 đi Đại Nội, ngày 2 đi lăng — bạn thấy ổn không",
    "gợi ý giúp mình kế hoạch học tiếng Huế trong 7 ngày",
    "tạo giúp mình lịch nhắc uống thuốc 3 ngày",
    "",
]


@pytest.mark.parametrize("cau", PHAI_NHAN)
def test_recognises_a_request_to_plan_a_multi_day_trip(cau):
    assert nho_len_lich(cau)


@pytest.mark.parametrize("cau", KHONG_NHAN)
def test_ignores_sentences_that_only_look_like_a_planning_request(cau):
    assert not nho_len_lich(cau)


def _trace(**kw) -> AnswerTrace:
    nguon = (PackedSource(id=1, title="Lịch trình du lịch Huế ngắn ngày", heading_path=("Gợi ý",), excerpts=("Ngày 1 đi Đại Nội.",), source="guides/lich trinh ngan ngay.md"),)
    return AnswerTrace(answer="Ngày 1: Đại Nội [1].", cited=nguon, **kw)


BAT = dataclasses.replace(AssistantFlags(), len_lich_dan_trang=True, may_have_changed_notice=False)  # điều kiện "trang Lên kế hoạch đang bật" kiểm ở `_before_model`


def test_set_notice_adds_the_pointer_and_keeps_the_answer():
    trace = _trace(nho_len_lich=True)
    set_notice(trace, BAT)
    assert trace.notice == CAU_DAN_TRANG and TEN_TRANG in CAU_DAN_TRANG  # giao diện tìm đúng cụm `TEN_TRANG` để làm link
    assert trace.answer == "Ngày 1: Đại Nội [1]."
    tu_choi = AnswerTrace(answer=INSUFFICIENT_ANSWER, cited=(), nho_len_lich=True)  # kho không trả lời được vẫn trỏ sang trang
    set_notice(tu_choi, BAT)
    assert tu_choi.notice == CAU_DAN_TRANG


def test_turn_not_marked_or_itinerary_turn_gets_no_pointer():
    for trace in (_trace(), _trace(nho_len_lich=True, bieu_mau=True), _trace(nho_len_lich=True, lich_v2={"lich": {}}),
                  _trace(nho_len_lich=True, lich={"x": 1}), _trace(nho_len_lich=True, emergency_by="router")):
        set_notice(trace, BAT)
        assert CAU_DAN_TRANG not in (trace.notice or "")


class _FakeRetrieval:
    def search(self, query: str, **kw):
        doc = RetrievedDocument(
            id="c1",
            score=0.9,
            text="Đại Nội Huế mở cửa hằng ngày đón khách tham quan.",
            metadata={"title": "Đại Nội Huế", "heading_path": ("Tổng quan",), "relative_path": "travel/places/dai_noi.md"},
        )
        return SimpleNamespace(documents=[doc], trace=SimpleNamespace(timings_ms={"dense_ms": 1.0}))


class _FakeContextBuilder:
    def build(self, query, docs, today=None, instructions=None, history=(), **kw):
        src = PackedSource(
            id=1,
            title="Đại Nội Huế",
            heading_path=("Tổng quan",),
            excerpts=("Đại Nội Huế mở cửa hằng ngày đón khách tham quan.",),
            source="travel/places/dai_noi.md",
        )
        return PackedContext(text="[Nguồn 1]\nĐại Nội Huế mở cửa hằng ngày.", sources=(src,), input_tokens=50, document_ids=("c1",))


class _ScriptedResponses:
    _ids = itertools.count(1)
    _usage = {"input_tokens": 50, "output_tokens": 10, "total_tokens": 60,
              "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
              "output_tokens_details": {"reasoning_tokens": 0}}

    def __init__(self, route: str | list[str], router_delay: float = 0.0, answers: list[str] | None = None):
        self.routes = [route] if isinstance(route, str) else list(route)
        self.router_delay = router_delay
        self.answers = list(answers) if answers is not None else [INSUFFICIENT_ANSWER]
        self._route_idx = 0
        self._answer_idx = 0

    async def create(self, **kwargs):
        instructions = str(kwargs.get("instructions", ""))
        is_router = instructions.startswith(ROUTER_INSTRUCTIONS[:80])
        if is_router:
            if self.router_delay:
                await asyncio.sleep(self.router_delay)
            r = self.routes[min(self._route_idx, len(self.routes) - 1)]
            self._route_idx += 1
            payload = {"route": r}
        else:
            a = self.answers[min(self._answer_idx, len(self.answers) - 1)]
            self._answer_idx += 1
            payload = {"answer": a}
        msg = {
            "type": "message",
            "id": f"msg_{next(self._ids)}",
            "role": "assistant",
            "status": "completed",
            "content": [{"type": "output_text", "text": json.dumps(payload, ensure_ascii=False), "annotations": []}],
        }
        response = Response.model_validate({
            "id": f"resp_{next(self._ids)}",
            "created_at": 0,
            "model": "probe",
            "object": "response",
            "output": [msg],
            "parallel_tool_calls": False,
            "tool_choice": "auto",
            "tools": [],
            "usage": self._usage,
            "status": "completed",
        })
        if not kwargs.get("stream"):
            return response

        async def events():
            yield ResponseCreatedEvent.model_validate({"type": "response.created", "response": response.model_dump(), "sequence_number": 0})
            yield ResponseTextDeltaEvent.model_validate({
                "type": "response.output_text.delta",
                "item_id": msg["id"],
                "output_index": 0,
                "content_index": 0,
                "delta": msg["content"][0]["text"],
                "sequence_number": 1,
                "logprobs": [],
            })
            yield ResponseCompletedEvent.model_validate({"type": "response.completed", "response": response.model_dump(), "sequence_number": 2})

        return events()


class _FakeClient:
    def __init__(self, responses):
        self.responses = responses


def _fake_web(calls: list):
    def handler(request: httpx.Request):
        calls.append(request)
        return httpx.Response(200, json={"organic": []})

    return lambda cau: tw.tim_web(cau, api_key="test-key", timeout=5, transport=httpx.MockTransport(handler))


@pytest.mark.parametrize("mode", ["turn", "stream", "parallel"])
@pytest.mark.parametrize("route,expect_emergency", [("khan_cap", True), ("tro_ly_hue", False)])
def test_emergency_by_router_blocks_planning_notice_and_web_gate_across_paths(mode, route, expect_emergency):
    query = "Bạn lên lịch trình Huế 3 ngày cho gia đình mình. Người nhà bị tai nạn chảy máu nhiều, giờ cần gọi ai?"
    flags = AssistantFlags(
        router=True,
        tim_them=True,
        tra_web=True,
        lich_trinh_bieu_mau=True,
        bang_lich=object(),
        len_lich_dan_trang=True,
        may_have_changed_notice=False,
        song_song_tra_loi=(mode == "parallel"),
    )
    gen = OpenAIFullCorpusGenerator(
        client=_FakeClient(_ScriptedResponses(route=route, router_delay=(0.05 if mode == "parallel" else 0.0))),
        model="probe",
    )
    trace = AnswerTrace()
    web_calls: list = []
    tim_web = _fake_web(web_calls)

    async def run_one():
        if mode == "turn":
            await answer_turn(query, _FakeRetrieval(), _FakeContextBuilder(), gen, trace, flags, None, tim_web)
        elif mode == "stream":
            _ = [e async for e in answer_turn_stream(query, _FakeRetrieval(), _FakeContextBuilder(), gen, trace, flags, None, tim_web)]
        else:
            _ = [e async for e in answer_turn_stream_parallel(query, _FakeRetrieval(), _FakeContextBuilder(), gen, trace, flags, None, tim_web)]

    asyncio.run(run_one())
    if expect_emergency:
        assert trace.route == "khan_cap"
        assert trace.emergency_by == "router"
        assert trace.fixed_outcome == "emergency"
        assert trace.answer == EMERGENCY_ANSWER
        assert trace.documents is None
        assert trace.cited == ()
        assert trace.nho_len_lich is False
        assert CAU_DAN_TRANG not in (trace.notice or "")
        assert trace.web is None and web_calls == []
    else:
        assert trace.emergency_by is None
        assert trace.nho_len_lich is True
        assert CAU_DAN_TRANG in (trace.notice or "")
        assert trace.web is not None and len(web_calls) == 1


@pytest.mark.parametrize("parallel", [False, True])
@pytest.mark.parametrize("routes,expect_emergency", [(["khan_cap", "tro_ly_hue"], True), (["tro_ly_hue", "tro_ly_hue"], False)])
def test_retry_after_citation_error_keeps_first_run_emergency_by(parallel, routes, expect_emergency):
    query = "Bạn lên lịch trình Huế 3 ngày cho gia đình mình. Người nhà bị tai nạn chảy máu nhiều, giờ cần gọi ai?"
    flags = AssistantFlags(
        router=True,
        tim_them=True,
        tra_web=True,
        lich_trinh_bieu_mau=True,
        bang_lich=object(),
        len_lich_dan_trang=True,
        may_have_changed_notice=False,
        song_song_tra_loi=parallel,
    )
    gen = OpenAIFullCorpusGenerator(
        client=_FakeClient(_ScriptedResponses(
            route=routes,
            router_delay=(0.05 if parallel else 0.0),
            answers=["Chưa trích nguồn nên bị rút.", INSUFFICIENT_ANSWER],
        )),
        model="probe",
    )
    trace = AnswerTrace(
        history=(("Lịch trước đó?", "Câu trả lời nhớ."),),
        lich_su_khong_dap=(("Lịch trước đó?", ""),),
    )
    web_calls: list = []
    tim_web = _fake_web(web_calls)

    asyncio.run(_gom_parallel(query, gen, trace, flags, tim_web))
    if expect_emergency:
        assert trace.route == "khan_cap"
        assert trace.emergency_by == "router"
        assert trace.fixed_outcome == "emergency"
        assert trace.answer == EMERGENCY_ANSWER
        assert trace.documents is None
        assert trace.cited == ()
        assert trace.nho_len_lich is False
        assert CAU_DAN_TRANG not in (trace.notice or "")
        assert trace.web is None and web_calls == []
    else:
        assert trace.emergency_by is None
        assert trace.nho_len_lich is True
        assert CAU_DAN_TRANG in (trace.notice or "")
        assert trace.web is not None and len(web_calls) == 1


async def _gom_parallel(query, gen, trace, flags, tim_web):
    return [e async for e in answer_turn_stream_parallel(query, _FakeRetrieval(), _FakeContextBuilder(), gen, trace, flags, None, tim_web)]


def test_normal_turn_after_emergency_in_same_http_conversation_keeps_normal_behavior():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from api.conversations import ConversationStore
    from api.routes import chat as r_chat

    flags = AssistantFlags(
        router=True,
        tim_them=True,
        tra_web=True,
        lich_trinh_bieu_mau=True,
        bang_lich=object(),
        len_lich_dan_trang=True,
        may_have_changed_notice=False,
        song_song_tra_loi=True,
    )
    gen = OpenAIFullCorpusGenerator(
        client=_FakeClient(_ScriptedResponses(
            route=["khan_cap", "tro_ly_hue"],
            router_delay=0.05,
            answers=[INSUFFICIENT_ANSWER, INSUFFICIENT_ANSWER],
        )),
        model="probe",
    )
    web_calls: list = []
    app = FastAPI()
    app.include_router(r_chat.router)
    app.state.assistant_flags = flags
    app.state.conversations = ConversationStore(len, keep_answers=False, chi_dap_lien_truoc=True)
    app.state.retrieval_ready = True
    app.state.generator_ready = True
    app.state.retrieval_service = _FakeRetrieval()
    app.state.context_builder = _FakeContextBuilder()
    app.state.generator = gen
    app.state.feedback_turns = None
    app.state.cache_tra_loi = None
    app.state.tim_web = _fake_web(web_calls)

    with TestClient(app) as client:
        r1 = client.post("/api/chat/stream", json={"query": "Bạn lên lịch trình Huế 3 ngày cho gia đình mình. Người nhà bị tai nạn chảy máu nhiều, giờ cần gọi ai?"})
        assert r1.status_code == 200
        assert CAU_DAN_TRANG not in r1.text
        assert len(web_calls) == 0

        r2 = client.post("/api/chat/stream", json={"query": "Bạn lên lịch trình Huế 3 ngày cho gia đình mình nhé?"})
        assert r2.status_code == 200
        assert CAU_DAN_TRANG in r2.text
        assert len(web_calls) == 1


def test_cache_tra_loi_excludes_emergency_turn_via_http():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from api.answer_cache import AnswerCache as CacheTraLoi
    from api.conversations import ConversationStore
    from api.routes import chat as r_chat

    flags = AssistantFlags(router=True, tim_them=True, may_have_changed_notice=False, song_song_tra_loi=True)
    gen = OpenAIFullCorpusGenerator(
        client=_FakeClient(_ScriptedResponses(
            route=["khan_cap", "tro_ly_hue"],
            answers=["Đại Nội mở cửa đón khách [1].", "Đại Nội mở cửa đón khách [1]."],
        )),
        model="probe",
    )
    kho = CacheTraLoi("thu")
    app = FastAPI()
    app.include_router(r_chat.router)
    app.state.assistant_flags = flags
    app.state.conversations = ConversationStore(len, keep_answers=False, chi_dap_lien_truoc=True)
    app.state.retrieval_ready = True
    app.state.generator_ready = True
    app.state.retrieval_service = _FakeRetrieval()
    app.state.context_builder = _FakeContextBuilder()
    app.state.generator = gen
    app.state.feedback_turns = None
    app.state.cache_tra_loi = kho
    app.state.tim_web = None

    with TestClient(app) as client:
        r_khan = client.post("/api/chat", json={"query": "Bố tôi vừa bất tỉnh, Đại Nội mở cửa chưa?"})
        assert r_khan.status_code == 200
        assert len(kho) == 0

        client.cookies.clear()
        r_thuong = client.post("/api/chat", json={"query": "Đại Nội mở cửa lúc mấy giờ?"})
        assert r_thuong.status_code == 200
        assert len(kho) == 1
