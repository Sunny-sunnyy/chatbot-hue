"""Phase 9 B3 (plan `docs/superpowers/plans/2026-11-03-phase-9-b3-plan.md` D1–D5, D9 (b)) — logic nhớ hội thoại, 0 USD.

Kho cuộc trò chuyện + cookie + lịch sử đi vào model + đếm token. Model là `OpenAIResponsesModel` thật của SDK với client trả phản hồi dựng sẵn
(như `test_b2_tool_loop.py`); tìm kho là Qdrant thật (chỉ đọc). Không phải bằng chứng model thật nhớ đúng — phần đó ở lượt đo có phí.
"""
import asyncio
import copy
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.conversations import ConversationStore, stored_answer
from api.routes.chat import METRIC_FIELDS
from core.settings_loader import load_settings
from core.schema import GenerationError
from llm.assistant import AnswerTrace, AssistantFlags, answer_turn, answer_turn_stream
from llm.full_corpus_prompt import ASSISTANT_HISTORY_NOTE, INSUFFICIENT_ANSWER, ROUTER_HISTORY_NOTE
from llm.generator_openai_full_corpus import with_history
from retrieval.full_corpus_context import ITEM_OVERHEAD, TOOL_PATH_OVERHEAD
from test_api_chat import chat_log_records, metric_lines
from test_b2_tool_loop import answer, deps, generator, tool_call  # noqa: F401  (fixture `deps` dùng chung)

B2B = AssistantFlags(tim_them=True)


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def store(**kw) -> ConversationStore:
    return ConversationStore(lambda text: len(text.split()), **kw)


def test_store_keeps_last_three_turns_and_has_no_token_cap():
    s = store()
    cid = s.ensure(None)
    for i in range(7):
        s.append(cid, f"câu {i}", f"đáp {i}")
    assert s.history(cid) == (
        ("câu 2", "đáp 2"),
        ("câu 3", "đáp 3"),
        ("câu 4", "đáp 4"),
        ("câu 5", "đáp 5"),
        ("câu 6", "đáp 6"),
    )  # 5 lượt gần nhất (nâng từ 3 lượt sau thí nghiệm P2QA-01)
    dai = "chữ " * 5000  # User 19/11/2026: bỏ trần 1.500 token của lịch sử ⇒ lượt dài bao nhiêu cũng giữ, chỉ còn trần SỐ lượt
    s.append(cid, dai, "đáp")
    assert s.history(cid) == (
        ("câu 3", "đáp 3"),
        ("câu 4", "đáp 4"),
        ("câu 5", "đáp 5"),
        ("câu 6", "đáp 6"),
        (dai, "đáp"),
    ) and s.history_tokens(cid) > 1500


def test_store_ttl_new_conversation_and_reset():
    clock = Clock()
    s = store(ttl=10, clock=clock)
    cid = s.ensure(None)
    s.append(cid, "Tên tôi là Lan", "Chào Lan")
    assert s.ensure(cid) == cid and s.history(cid)
    clock.now = 11  # hết hạn ⇒ mã cũ không còn, cuộc mới rỗng
    new = s.ensure(cid)
    assert new != cid and s.history(new) == () and s.history(cid) == ()
    s.append(new, "a", "b")
    fresh = s.reset(new)  # "Cuộc trò chuyện mới"
    assert fresh != new and s.history(new) == () and s.history(fresh) == ()


def test_store_caps_number_of_conversations_and_question_only_mode():
    s = store(max_conversations=2, keep_answers=False)
    ids = [s.ensure(None) for _ in range(3)]
    assert s.history(ids[0]) == () and s.ensure(ids[0]) != ids[0]  # cuộc cũ nhất bị bỏ khi vượt trần
    s.append(ids[2], "câu", "đáp")
    assert s.history(ids[2]) == (("câu", ""),)  # chỉ nhớ câu hỏi (đường dự phòng)


def test_stored_answer_drops_citation_marks():
    assert stored_answer("Mở cửa 7 giờ [1], giá 200.000 đồng [Nguồn 2].") == "Mở cửa 7 giờ, giá 200.000 đồng."


def test_g1_v2_tra_web_is_excluded_from_retained_answers():
    """Phòng thủ chiều sâu G1-V2/G3: `tra_web` nằm trong `CONG_CU_KHONG_NHO_DAP` ở cả hai chế độ lịch."""
    from api.conversations import CONG_CU_KHONG_NHO_DAP, should_retain_answer

    assert "tra_web" in CONG_CU_KHONG_NHO_DAP
    with_web = AnswerTrace(answer="Đáp [1].", tools=[{"name": "tim_kho"}, {"name": "tra_web"}])
    corpus_only = AnswerTrace(answer="Đáp [1].", tools=[{"name": "tim_kho"}])
    assert should_retain_answer(with_web, "success", mo_cho_cuoc_co_lich=False) is False
    assert should_retain_answer(with_web, "success", mo_cho_cuoc_co_lich=True) is False
    assert should_retain_answer(corpus_only, "success", mo_cho_cuoc_co_lich=False) is True


def test_with_history_empty_is_the_b2_string_and_items_keep_order():
    assert with_history("Câu hỏi:\nx", ()) == "Câu hỏi:\nx"
    items = with_history("lượt này", (("q1", "a1"), ("q2", "")))
    assert items == [{"role": "user", "content": "q1"}, {"role": "assistant", "content": "a1"}, {"role": "user", "content": "q2"},
                     {"role": "user", "content": "lượt này"}]


def test_history_reaches_router_and_assistant_with_history_notes(deps):
    """D3: lượt có lịch sử ⇒ định tuyến + trợ lý nhận lịch sử và bản lời dặn có câu dặn lịch sử; lượt không lịch sử ⇒ bản B2."""
    def script(n, kw):
        if n == 1:  # định tuyến
            return [answer_route("tro_ly_hue")]
        return [answer("Không có [1].") if n == 3 else tool_call("Giá vé lăng Tự Đức")]

    gen = generator(script)
    trace = AnswerTrace(history=(("Lăng Tự Đức mở cửa mấy giờ?", "Mở cửa từ 7 giờ."),))
    asyncio.run(answer_turn("Còn giá vé ở đó?", *deps, gen, trace, AssistantFlags(router=True, tim_them=True)))
    calls = gen.client.responses.calls
    assert ROUTER_HISTORY_NOTE in calls[0]["instructions"] and ASSISTANT_HISTORY_NOTE in calls[1]["instructions"]
    first_user = [i for i in calls[1]["input"] if isinstance(i, dict) and i.get("role") == "user"]
    assert first_user[0]["content"] == "Lăng Tự Đức mở cửa mấy giờ?"
    assert first_user[-1]["content"].startswith("Câu hỏi:\n<cau_hoi_nguoi_dung>\nCòn giá vé ở đó?\n</cau_hoi_nguoi_dung>")

    gen2 = generator(script)
    asyncio.run(answer_turn("Lăng Tự Đức mở cửa mấy giờ?", *deps, gen2, AnswerTrace(), AssistantFlags(router=True, tim_them=True)))
    first = gen2.client.responses.calls
    assert ROUTER_HISTORY_NOTE not in first[0]["instructions"] and ASSISTANT_HISTORY_NOTE not in first[1]["instructions"]
    assert isinstance(first[0]["input"], list) and len(first[0]["input"]) == 1  # SDK gói một chuỗi thành đúng một tin user


def answer_route(route: str) -> dict:
    return {"type": "message", "id": "m_route", "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "text": json.dumps({"route": route}), "annotations": []}]}


def test_budget_count_with_history_matches_sent_text_and_adds_item_overhead(deps):
    """D5 (a): lịch sử 3 lượt + 2 lần `tim_kho` — số đếm của bộ dựng ngữ cảnh (bỏ phần đệm API) lệch phần chữ của thân yêu cầu < 128;
    phần đệm cộng theo số mục (ITEM_OVERHEAD mỗi mục). Phần đệm thật của API đo ở lượt có phí (review C142 m-1)."""
    history = (("Đại Nội mở cửa mấy giờ?", "Mở cửa từ 6 giờ 30."), ("Giá vé bao nhiêu?", "Giá vé người lớn 200.000 đồng."),
               ("Có giảm cho học sinh không?", "Học sinh được giảm giá vé."))
    gen = generator(lambda n, kw: [tool_call(f"vé lăng {n}")] if n <= 2 else [answer(INSUFFICIENT_ANSWER)])
    trace = AnswerTrace(history=history)
    asyncio.run(answer_turn("Còn lăng Khải Định thì sao?", *deps, gen, trace, B2B))
    builder = deps[1]
    sent = gen.client.responses.calls[2]
    texts = [sent["instructions"]] + [_text(i) for i in sent["input"]]
    sent_tokens = sum(len(builder._tokenizer.encode(t)) for t in texts if t)
    counted = builder._token_count("Còn lăng Khải Định thì sao?", "\n\n".join(trace.context_parts), None, gen.assistant_history_instructions,
                                   history, n_tool_items=4)
    n_items = 2 * len(history) + 1 + 4
    assert abs(counted - TOOL_PATH_OVERHEAD - ITEM_OVERHEAD * n_items - sent_tokens) < 128
    assert counted > builder._token_count("Còn lăng Khải Định thì sao?", "\n\n".join(trace.context_parts), None, gen.assistant_history_instructions)


def _text(item) -> str:
    if isinstance(item, str):
        return item
    if item.get("type") == "function_call":
        return item["arguments"]
    if item.get("type") == "function_call_output":
        return item["output"]
    content = item.get("content")
    return content if isinstance(content, str) else " ".join(c.get("text", "") for c in content or [])


def test_stream_tool_path_sends_generating_right_before_first_text(deps):
    """D9 (b): đường trợ lý có công cụ ⇒ `generating` ngay trước `delta` đầu, sau các lượt `searching` / `searched`."""
    gen = generator(lambda n, kw: [tool_call("Giá vé Đại Nội")] if n == 1 else [answer("Giá vé có trong nguồn [1].")])

    async def collect():
        return [e async for e in answer_turn_stream("Giá vé Đại Nội?", *deps, gen, AnswerTrace(), B2B)]

    names = [data["stage"] if kind == "status" else kind for kind, data in asyncio.run(collect())]
    first_delta = names.index("delta")
    assert names[first_delta - 1] == "generating" and names.count("generating") == 1 and "searching" in names[:first_delta]


class MemoryGenerator:
    """Generator thay thế cho route (không mạng): ghi lịch sử mỗi lượt nhận được."""
    assistant_instructions = ""

    def __init__(self):
        self.seen = []

    def assistant_instructions_for(self, history):
        return ""

    async def route(self, query, call_log, history=()):
        return "tro_ly_hue"

    async def generate_with_tools(self, prompt, tool_fn, call_log, history=(), **_cong_cu):  # nhận mọi công cụ theo cờ (ngay_lich_fn…) — test chỉ kiểm lịch sử
        self.seen.append(history)
        return SimpleNamespace(text="Mở cửa từ 7 giờ [1].")


def test_api_cookie_carries_history_and_new_conversation_clears_it(caplog):
    """D1, D4: cookie HttpOnly / SameSite=Strict / Path=/api; lượt 2 nhận lịch sử lượt 1 (câu trả lời đã bỏ mã trích dẫn); "cuộc mới" xoá;
    log có số đếm lịch sử, không có mã cuộc."""
    app = create_app()
    with TestClient(app) as client:
        app.state.conversations = ConversationStore(lambda t: len(t.split()))
        gen = MemoryGenerator()
        original = app.state.generator, app.state.generator_ready
        app.state.generator, app.state.generator_ready = gen, True
        with chat_log_records(caplog) as records:
            first = client.post("/api/chat", json={"query": "Mình tên là Lan, Đại Nội mở cửa mấy giờ?"})
            cookie = first.headers["set-cookie"]
            second = client.post("/api/chat", json={"query": "Còn hôm thứ Hai thì sao?"})
            client.post("/api/conversation/new")
            third = client.post("/api/chat", json={"query": "Đại Nội mở cửa mấy giờ?"})
            messages = [r.getMessage() for r in records if r.name == "chat"]
            metrics = metric_lines(records)
        app.state.generator, app.state.generator_ready = original
    assert first.status_code == second.status_code == third.status_code == 200
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie and "Path=/api" in cookie and "Secure" not in cookie
    assert gen.seen[0] == () and gen.seen[1] == (("Mình tên là Lan, Đại Nội mở cửa mấy giờ?", "Mở cửa từ 7 giờ."),) and gen.seen[2] == ()
    conversation_id = cookie.split(";")[0].split("=", 1)[1]
    assert [m["n_history_turns"] for m in metrics] == [0, 1, 0] and set(metrics[0]) - {"cache"} == set(METRIC_FIELDS)  # `cache`: khoá tuỳ chọn của lượt đầu khi bộ nhớ đệm câu trả lời bật
    assert metrics[1]["history_tokens"] > 0 and all(conversation_id not in m and "Lan" not in m for m in messages)


class FailingGenerator(MemoryGenerator):
    async def generate_with_tools(self, prompt, tool_fn, call_log, history=(), **_cong_cu):  # nhận công cụ theo cờ (con_luot_fn…) như MemoryGenerator
        raise GenerationError("x")


def test_api_error_turn_still_sets_cookie_and_is_not_remembered():
    """Review C145 m-2: lượt lỗi vẫn gửi cookie (không cuộc mồ côi) và không ghi vào lịch sử."""
    app = create_app()
    with TestClient(app) as client:
        app.state.conversations = ConversationStore(lambda t: len(t.split()))
        original = app.state.generator, app.state.generator_ready
        app.state.generator, app.state.generator_ready = FailingGenerator(), True
        response = client.post("/api/chat", json={"query": "Đại Nội mở cửa mấy giờ?"})
        app.state.generator, app.state.generator_ready = original
        conversation_id = response.headers["set-cookie"].split(";")[0].split("=", 1)[1]
        assert response.status_code == 502 and app.state.conversations.history(conversation_id) == ()


def test_api_without_memory_flag_sets_no_cookie():
    settings = copy.deepcopy(load_settings())  # cờ nhớ TẮT tường minh — `settings.yaml` bật từ B3b (B141)
    settings["assistant"]["nho_hoi_thoai"] = False
    app = create_app(settings)
    with TestClient(app) as client:
        gen = MemoryGenerator()
        original = app.state.generator, app.state.generator_ready
        app.state.generator, app.state.generator_ready = gen, True
        response = client.post("/api/chat", json={"query": "Đại Nội mở cửa mấy giờ?"})
        app.state.generator, app.state.generator_ready = original
    assert response.status_code == 200 and "set-cookie" not in response.headers and app.state.conversations is None


@pytest.mark.parametrize("flag", ["nho_hoi_thoai", "nho_cau_tra_loi"])
def test_memory_flags_read_from_settings(flag):
    assert getattr(AssistantFlags.from_settings({"assistant": {flag: not AssistantFlags.__dataclass_fields__[flag].default}}), flag) \
        is not AssistantFlags.__dataclass_fields__[flag].default


def test_starting_a_new_conversation_does_not_take_a_slot_until_the_first_turn():
    """Rà bảo mật 22/11 (R4): "Cuộc trò chuyện mới" (giao diện gọi ở MỖI lần tải trang) từng chiếm một chỗ trong kho ⇒ gọi đủ số lần là đẩy cuộc — và
    lịch đã lưu — của người khác ra. Nay mã mới chỉ thành cuộc ở lượt hỏi đầu tiên."""
    s = store(max_conversations=3)
    cid = s.ensure(None)
    s.append(cid, "Lịch 2 ngày", "…")
    s.save_itinerary(cid, {"khung": 1})
    ma = [s.reset(None) for _ in range(50)]  # 50 lần tải trang của người khác
    assert s.get_itinerary(cid) == {"khung": 1} and s.history(cid) and len(set(ma)) == 50
    moi = s.ensure(ma[0])  # lượt hỏi đầu của một người vừa tải trang: mã chưa có trong kho ⇒ được cấp cuộc mới
    assert moi != cid and s.history(moi) == () and s.get_itinerary(cid) == {"khung": 1}


def test_qa390_f05_la_cau_tom_tat_hoi_thoai_recap_update_and_negatives():
    """M0–M3 bước 05–06 & T1_21: nhận đúng hỏi lại lời dặn / tóm tắt yêu cầu / cập nhật cá nhân, giữ âm tính chặt."""
    from llm.full_corpus_prompt import la_cau_tom_tat_hoi_thoai

    hist = (
        ("Nhóm mình có 4 người, cả nhóm không ăn hải sản. Đại Nội mở cửa mấy giờ?", "Đại Nội mở cửa hằng ngày."),
        ("Lăng Tự Đức ở đâu?", "Lăng Tự Đức nằm ở Thủy Xuân."),
    )
    for pos in (
        "Tôi đã nói nhóm có bao nhiêu người và kiêng gì?",
        "Nhóm có thêm 1 người lớn đi cùng nhé.",
        "Đoàn mình tăng thêm 2 trẻ em nhé.",
        "Tóm tắt lại các yêu cầu của tôi.",
        "Ghi nhớ giúp tôi là không ăn cay nhé.",
        "Nhà mình ăn chay nhé.",
        "Tôi bị dị ứng hải sản.",
        "Tôi kiêng món hải sản nhé.",
    ):
        assert la_cau_tom_tat_hoi_thoai(pos, hist) is True, pos
        assert la_cau_tom_tat_hoi_thoai(pos, ()) is False, pos

    for neg in (
        "Nhóm có thêm 1 người lớn, vậy giá vé Đại Nội hết bao nhiêu?",
        "Gợi ý ăn sáng cho cả nhóm theo lưu ý ban đầu.",
        "Tôi đã nói kiêng hải sản, có quán nào ở Huế phù hợp không?",
        "Lập lịch đi Huế 3 ngày cho nhóm 4 người không ăn hải sản",
        "Nhóm có thêm 1 người lớn, tư vấn giúp mình quán ăn ngon",
        "Tôi không ăn hải sản. Chùa Thiên Mụ mấy giờ đóng cửa",
        "Nhà mình có 4 người muốn đi thăm Cầu Trường Tiền và ăn bún bò Huế.",
        "Tôi bị dị ứng hải sản, muốn ăn cơm hến và bánh bèo.",
        "Nhóm tôi có 4 người muốn đi biển Thuận An.",
        "Ghi nhớ giúp tôi là không ăn cay, kể cho tôi nghe về Cầu Trường Tiền.",
    ):
        assert la_cau_tom_tat_hoi_thoai(neg, hist) is False, neg


def test_qa390_f05_stream_recap_and_update_use_route_tom_tat_no_retract():
    """M0–M3 bước 05–06: chạy `answer_turn_stream_parallel` qua ROUTE_TOM_TAT, không citation_error, không tim_kho/tra_web."""
    from llm.assistant_parts.streaming_parallel import answer_turn_stream_parallel
    from llm.generation.schemas import GeneratedText

    hist = (
        ("Nhóm mình có 4 người và không ăn hải sản. Đại Nội mở mấy giờ?", "Đại Nội mở cửa từ 7h."),
        ("Chùa Thiên Mụ nằm ở đâu?", "Chùa Thiên Mụ nằm trên đồi Hà Khê."),
        ("Lăng Minh Mạng cách trung tâm bao xa?", "Khoảng 12 km."),
        ("Cầu Trường Tiền dài bao nhiêu?", "Khoảng 402 m."),
    )

    class _FakeStreamResult:
        def __init__(self, text: str) -> None:
            self._text = text
            self.final_output = text

        async def stream_events(self):
            yield SimpleNamespace(
                type="raw_response_event",
                data=SimpleNamespace(type="response.output_text.delta", delta=self._text),
            )

    class _RecapOnlyGen:
        provider = "openai"
        timeout = 30.0

        async def route(self, query, call_log, history=()):
            return "tro_ly_hue"

        def start_history_recap_stream(self, query, history=()):
            reply = (
                "Bạn đã nói nhóm có 4 người và không ăn hải sản."
                if "bao nhiêu" in query.lower()
                else "Đã ghi nhận: nhóm hiện có 5 người lớn và không ăn hải sản."
            )
            return _FakeStreamResult(reply), SimpleNamespace(calls=[], chi_tiet=[])

        def finish_answer_stream(self, result, call_log, started, tool_state=None):
            return GeneratedText(
                text=result.final_output,
                model="gpt-6-luna",
                response_id="r-recap",
                input_tokens=50,
                output_tokens=20,
                total_tokens=70,
                latency_ms=5.0,
            )

        def start_answer_stream(self, *a, **kw):
            raise AssertionError("Không được vào nhánh Q&A đòi [n]")

    class _NeverRetrieval:
        def search(self, *a, **kw):
            raise AssertionError("Không được gọi tim_kho")

    async def _never_web(*a, **kw):
        raise AssertionError("Không được gọi tra_web")

    flags = AssistantFlags(router=True, tim_them=True, tra_web=True, song_song_tra_loi=True, nho_hoi_thoai=True)
    for query, expected_substr in (
        ("Tôi đã nói nhóm có bao nhiêu người và kiêng gì?", "4 người"),
        ("Nhóm có thêm 1 người lớn đi cùng nhé.", "5 người"),
    ):
        trace = AnswerTrace(history=hist)

        async def _collect():
            return [
                ev
                async for ev in answer_turn_stream_parallel(
                    query, _NeverRetrieval(), SimpleNamespace(), _RecapOnlyGen(), trace, flags, None, _never_web
                )
            ]

        events = asyncio.run(_collect())
        assert [d for k, d in events if k == "error"] == []
        assert trace.citation_error is None and trace.web is None and trace.tools == []
        assert expected_substr in (trace.answer or "")


def test_m0_m3_natural_party_questions_24_probes_and_stream_route():
    """M0–M3: ≥ 20 câu dò (trúng + gần giống mà không phải) cho câu hỏi tự nhiên về chính đoàn khách, không tra web / lỗi trích dẫn."""
    from llm.assistant_parts.streaming_parallel import answer_turn_stream_parallel
    from llm.full_corpus_prompt import la_cau_tom_tat_hoi_thoai
    from llm.generation.schemas import GeneratedText

    hist = (
        ("Nhóm tôi có 5 người, cả nhóm không ăn hải sản.", "Mình đã ghi nhận 5 người và kiêng hải sản."),
        ("Đại Nội mở cửa mấy giờ?", "Đại Nội mở cửa từ 7h."),
    )
    positives = (
        "Bây giờ nhóm tôi có mấy người và kiêng gì?",
        "Đoàn mình hiện mấy người, kiêng ăn gì?",
        "Nhóm tôi hiện tại tổng cộng bao nhiêu người?",
        "Gia đình mình gồm những ai, có kiêng gì không?",
        "Nhóm mình bây giờ có mấy người lớn và mấy trẻ em?",
        "Cả nhóm không ăn gì nhỉ?",
        "Đoàn mình có dị ứng gì không?",
        "Nhà mình đi cùng ai và ăn chay không?",
        "Chuyến này ngân sách bao nhiêu nhỉ?",
        "Nhóm tôi có yêu cầu gì và lưu ý gì?",
        "Đoàn mình giờ có mấy người rồi?",
        "Hiện tại có mấy người trong nhóm mình?",
    )
    negatives = (
        "Nhóm mình có 4 người, nên ăn gì ở Huế?",
        "Gia đình mình có 4 người thì hết bao nhiêu tiền vé Đại Nội?",
        "Đoàn mình 5 người ăn chay ở Huế nên chọn quán nào?",
        "Nhóm tôi có 4 người, chùa Thiên Mụ có nhiều bậc thang không?",
        "Kiêng gì khi đi lễ chùa ở Huế?",
        "Đi Huế mấy người thì rẻ hơn?",
        "Bây giờ nhóm tôi có mấy người, gợi ý quán chay giúp tôi.",
        "Nhóm tôi có mấy người để đặt phòng khách sạn?",
        "Tôi ăn chay thì nên ăn quán nào ở Huế?",
        "Nhóm tôi có 3 người, lập lịch 2 ngày nhé.",
        "Cơm hến Huế có cay không, nhóm tôi kiêng cay.",
        "Đoàn mình có mấy người lớn? Vé Đại Nội bao nhiêu?",
    )
    assert len(positives) + len(negatives) >= 20
    for q in positives:
        assert la_cau_tom_tat_hoi_thoai(q, hist) is True, q
        assert la_cau_tom_tat_hoi_thoai(q, ()) is False, q
    for q in negatives:
        assert la_cau_tom_tat_hoi_thoai(q, hist) is False, q

    class _FakeStreamResult:
        def __init__(self, text: str) -> None:
            self._text = text
            self.final_output = text

        async def stream_events(self):
            yield SimpleNamespace(
                type="raw_response_event",
                data=SimpleNamespace(type="response.output_text.delta", delta=self._text),
            )

    class _RecapOnlyGen:
        provider = "openai"
        timeout = 30.0

        async def route(self, query, call_log, history=()):
            return "tro_ly_hue"

        def start_history_recap_stream(self, query, history=()):
            return (
                _FakeStreamResult("Hiện tại nhóm bạn có 5 người và cả nhóm kiêng hải sản."),
                SimpleNamespace(calls=[], chi_tiet=[]),
            )

        def finish_answer_stream(self, result, call_log, started, tool_state=None):
            return GeneratedText(
                text=result.final_output,
                model="gpt-6-luna",
                response_id="r-party",
                input_tokens=40,
                output_tokens=18,
                total_tokens=58,
                latency_ms=4.0,
            )

        def start_answer_stream(self, *a, **kw):
            raise AssertionError("Không được rơi sang Q&A đòi trích dẫn")

    class _NeverRetrieval:
        def search(self, *a, **kw):
            raise AssertionError("Không được gọi tim_kho")

    async def _never_web(*a, **kw):
        raise AssertionError("Không được gọi tra_web")

    flags = AssistantFlags(router=True, tim_them=True, tra_web=True, song_song_tra_loi=True, nho_hoi_thoai=True)
    trace = AnswerTrace(history=hist)

    async def _collect():
        return [
            ev
            async for ev in answer_turn_stream_parallel(
                "Bây giờ nhóm tôi có mấy người và kiêng gì?",
                _NeverRetrieval(),
                SimpleNamespace(),
                _RecapOnlyGen(),
                trace,
                flags,
                None,
                _never_web,
            )
        ]

    events = asyncio.run(_collect())
    assert [d for k, d in events if k == "error"] == []
    assert trace.citation_error is None and trace.web is None and trace.tools == []
    assert "5 người" in (trace.answer or "") and "hải sản" in (trace.answer or "")
