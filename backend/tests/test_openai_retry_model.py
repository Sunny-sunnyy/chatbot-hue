"""Lớp mỏng `llm.openai_retry_model.OpenAIGoiLaiModel` (23/11/2026) — 0 USD: lỗi do test dựng, KHÔNG gọi OpenAI (client trỏ một cổng đóng trên chính máy;
lớp cha của SDK được thay bằng kịch bản). Vì sao có lớp này: bản deploy chạy đường OpenAI; lỗi gọi model trước đây chỉ để lại tên lớp `GenerationError`
trong log (không đếm được 500 / 429 / rớt mạng), và một lỗi 5xx/429 thoáng qua làm hỏng cả lượt. Đề: 5xx / 429 / lỗi kết nối TRƯỚC sự kiện đầu ⇒ gọi lại một
lần (kèm backoff ngắn có jitter); hai lần liền ⇒ lỗi như cũ; hết giờ, 4xx khác ⇒ không gọi lại; lỗi SAU khi đã có sự kiện đi ra ⇒ không gọi lại."""
import asyncio
import logging
import threading

from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import httpx
import openai
import pytest
from agents import OpenAIChatCompletionsModel, OpenAIResponsesModel
from core.schema import GenerationError
from openai import AsyncOpenAI

from llm.generator_openai_full_corpus import OPENROUTER_BASE_URL, OpenAIFullCorpusGenerator
from llm.openai_retry_model import (
    DEFAULT_CJK_MIN_COUNT,
    DEFAULT_FAILURE_THRESHOLD,
    DEFAULT_RECOVERY_TIMEOUT_S,
    RETRY_BACKOFF_MAX_S,
    RETRY_BACKOFF_MIN_S,
    CircuitBreakerOpenError,
    CJKGuardError,
    OpenAIGoiLaiModel,
    dem_cjk,
    goi_lai_duoc,
    la_loi_ha_tang,
    vi_pham_cjk,
)
from test_openai_full_corpus_generator import openai_settings

YEU_CAU = httpx.Request("POST", "http://127.0.0.1:9/v1/responses")


def _ma(status: int) -> openai.APIStatusError:
    lop = openai.InternalServerError if status >= 500 else openai.RateLimitError if status == 429 else openai.AuthenticationError
    return lop("lỗi dựng sẵn", response=httpx.Response(status, request=YEU_CAU), body=None)


KET_NOI, HET_GIO = openai.APIConnectionError(request=YEU_CAU), openai.APITimeoutError(request=YEU_CAU)


@pytest.fixture
def kich_ban(monkeypatch):
    """Thay hai hàm của LỚP CHA bằng kịch bản: mỗi lần gọi lấy một mục — lỗi thì ném; lời gọi thường trả mục đó; stream phát từng phần tử, gặp lỗi thì ném."""
    ghi = {"thuong": [], "stream": [], "so_lan": 0, "delays": []}

    async def fake_sleep(seconds: float):
        ghi["delays"].append(seconds)

    async def get_response(self, *a, **k):
        ghi["so_lan"] += 1
        muc = ghi["thuong"].pop(0)
        if isinstance(muc, BaseException):
            raise muc
        return muc

    async def stream_response(self, *a, **k):
        ghi["so_lan"] += 1
        for x in ghi["stream"].pop(0):
            if isinstance(x, BaseException):
                raise x
            yield x

    monkeypatch.setattr(OpenAIResponsesModel, "get_response", get_response)
    monkeypatch.setattr(OpenAIResponsesModel, "stream_response", stream_response)
    monkeypatch.setattr("llm.openai_retry_model.asyncio.sleep", fake_sleep)
    return ghi


def _model(**kwargs) -> OpenAIGoiLaiModel:
    return OpenAIGoiLaiModel(
        model="gpt-thu",
        openai_client=AsyncOpenAI(api_key="khong-dung-key-that", base_url="http://127.0.0.1:9/v1", max_retries=0),
        **kwargs,
    )


def _doc(model):
    async def chay():
        return [x async for x in model.stream_response()]
    return asyncio.run(chay())


def test_which_errors_are_retried():
    assert goi_lai_duoc(_ma(500)) and goi_lai_duoc(_ma(503)) and goi_lai_duoc(_ma(429)) and goi_lai_duoc(KET_NOI)
    assert not goi_lai_duoc(HET_GIO) and not goi_lai_duoc(_ma(401)) and not goi_lai_duoc(ValueError("x"))


@pytest.mark.parametrize("loi", [_ma(503), _ma(429), KET_NOI])
def test_a_transient_error_is_retried_once_and_logged(kich_ban, caplog, loi):
    kich_ban["thuong"] = [loi, "phản hồi"]
    with caplog.at_level(logging.WARNING, logger="llm.full_corpus"):
        assert asyncio.run(_model().get_response()) == "phản hồi"
    assert kich_ban["so_lan"] == 2
    assert len(kich_ban["delays"]) == 1 and RETRY_BACKOFF_MIN_S <= kich_ban["delays"][0] <= RETRY_BACKOFF_MAX_S
    dong = [r.getMessage() for r in caplog.records]
    assert dong == [f"openai_goi_lai loai={type(loi).__name__} status={getattr(loi, 'status_code', None)}"]


def test_two_failures_in_a_row_surface_the_error_with_its_status_in_the_log(kich_ban, caplog):
    kich_ban["thuong"] = [_ma(500), _ma(502)]
    with caplog.at_level(logging.WARNING, logger="llm.full_corpus"), pytest.raises(openai.InternalServerError):
        asyncio.run(_model().get_response())
    assert kich_ban["so_lan"] == 2
    assert [r.getMessage() for r in caplog.records] == ["openai_goi_lai loai=InternalServerError status=500", "openai_loi loai=InternalServerError status=502"]


@pytest.mark.parametrize("loi,lop", [(HET_GIO, openai.APITimeoutError), (_ma(401), openai.AuthenticationError)])
def test_timeouts_and_4xx_are_not_retried_but_are_logged(kich_ban, caplog, loi, lop):
    kich_ban["thuong"] = [loi, "không được tới đây"]
    with caplog.at_level(logging.WARNING, logger="llm.full_corpus"), pytest.raises(lop):
        asyncio.run(_model().get_response())
    assert kich_ban["so_lan"] == 1
    assert [r.getMessage() for r in caplog.records] == [f"openai_loi loai={lop.__name__} status={getattr(loi, 'status_code', None)}"]


def test_stream_retries_only_before_the_first_event(kich_ban):
    kich_ban["stream"] = [[_ma(503)], ["a", "b"]]  # lỗi lúc mở yêu cầu, chưa sự kiện nào ⇒ gọi lại, người đọc thấy đúng một dãy
    assert _doc(_model()) == ["a", "b"] and kich_ban["so_lan"] == 2
    kich_ban["so_lan"] = 0
    kich_ban["stream"] = [["a", _ma(503)], ["không được tới đây"]]  # đã phát "a" ⇒ không gọi lại (không phát trùng chữ)
    da_nhan = []

    async def chay():
        async for x in _model().stream_response():
            da_nhan.append(x)
    with pytest.raises(openai.InternalServerError):
        asyncio.run(chay())
    assert da_nhan == ["a"] and kich_ban["so_lan"] == 1
    kich_ban["so_lan"] = 0
    kich_ban["stream"] = [[_ma(500)], [_ma(500)]]  # hai lần liền ⇒ lỗi như cũ
    with pytest.raises(openai.InternalServerError):
        _doc(_model())
    assert kich_ban["so_lan"] == 2
    kich_ban["so_lan"] = 0
    kich_ban["stream"] = [[HET_GIO], ["không được tới đây"]]
    with pytest.raises(openai.APITimeoutError):
        _doc(_model())
    assert kich_ban["so_lan"] == 1


def test_the_openai_path_of_the_generator_uses_this_model(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "khong-dung-key-that")
    generator = OpenAIFullCorpusGenerator.from_environment(openai_settings())
    assert type(generator.responses_model) is OpenAIGoiLaiModel and generator.client.max_retries == 0


def test_stream_aclose_closes_underlying_parent_stream_on_first_and_retry_attempts(monkeypatch):
    """Carbon 1 #9: đóng sớm stream ngoài qua `aclose()` phải đóng sạch stream cha bên dưới ở cả lần đầu lẫn lần gọi lại."""
    closed = []
    attempts = []
    scenarios = []

    async def stream_response(self, *a, **k):
        idx = len(attempts)
        attempts.append(idx)
        try:
            if idx == 0 and scenarios[0] == "fail_first":
                raise _ma(503)
            yield "first"
            yield "second"
        finally:
            closed.append(idx)

    monkeypatch.setattr(OpenAIResponsesModel, "stream_response", stream_response)

    async def _no_sleep(_seconds: float):
        pass

    monkeypatch.setattr("llm.openai_retry_model.asyncio.sleep", _no_sleep)

    async def run_first_attempt():
        scenarios[:] = ["ok"]
        attempts.clear()
        closed.clear()
        gen = _model().stream_response()
        assert await anext(gen) == "first"
        await gen.aclose()
        assert closed == [0]

    async def run_retry_attempt():
        scenarios[:] = ["fail_first"]
        attempts.clear()
        closed.clear()
        gen = _model().stream_response()
        assert await anext(gen) == "first"
        await gen.aclose()
        assert closed == [0, 1]

    asyncio.run(run_first_attempt())
    asyncio.run(run_retry_attempt())


def _status_err(status: int, *, code: str | None = None) -> openai.APIStatusError:
    body = {"code": code} if code is not None else None
    cls_map = {
        400: openai.BadRequestError,
        401: openai.AuthenticationError,
        403: openai.PermissionDeniedError,
        404: openai.NotFoundError,
        429: openai.RateLimitError,
    }
    lop = openai.InternalServerError if status >= 500 else cls_map[status]
    return lop("lỗi dựng sẵn", response=httpx.Response(status, request=YEU_CAU), body=body)


class _FakeFallback:
    """Model fallback dựng sẵn để kiểm failover và CJK Guard ở $0."""

    def __init__(self, *, responses=None, streams=None, on_call=None):
        self.responses = list(responses or [])
        self.streams = list(streams or [])
        self.on_call = on_call
        self.calls = 0
        self.pulled = 0
        self.closed = 0

    async def get_response(self, *args, **kwargs):
        self.calls += 1
        if self.on_call is not None:
            self.on_call()
        item = self.responses.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item

    async def stream_response(self, *args, **kwargs):
        self.calls += 1
        if self.on_call is not None:
            self.on_call()
        seq = self.streams.pop(0)
        try:
            for ev in seq:
                self.pulled += 1
                if isinstance(ev, BaseException):
                    raise ev
                yield ev
        finally:
            self.closed += 1


def _msg_response(text: str) -> SimpleNamespace:
    return SimpleNamespace(
        output=[SimpleNamespace(type="message", content=[SimpleNamespace(type="output_text", text=text)])]
    )


def _delta_ev(text: str) -> SimpleNamespace:
    return SimpleNamespace(type="response.output_text.delta", delta=text)


def _completed_ev(text: str) -> SimpleNamespace:
    return SimpleNamespace(type="response.completed", response=_msg_response(text))


def test_b12_non_retryable_429_and_4xx_are_neither_retried_nor_counted(kich_ban):
    quota_err = _status_err(429, code="insufficient_quota")
    billing_err = _status_err(429, code="billing_hard_limit_reached")
    transient_429 = _status_err(429, code="rate_limit_exceeded")

    for err in (_ma(500), _ma(502), _ma(503), _ma(429), transient_429, KET_NOI):
        assert goi_lai_duoc(err) and la_loi_ha_tang(err)

    for err in (HET_GIO, TimeoutError("t")):
        assert not goi_lai_duoc(err) and la_loi_ha_tang(err)

    for err in (_status_err(400), _status_err(401), _status_err(403), _status_err(404), quota_err, billing_err, ValueError("x")):
        assert not goi_lai_duoc(err) and not la_loi_ha_tang(err)

    model = _model(cb_enabled=True, failure_threshold=2)
    kich_ban["thuong"] = [quota_err, billing_err, _status_err(400), _status_err(401), _status_err(403), _status_err(404)]
    for expected in (openai.RateLimitError, openai.RateLimitError, openai.BadRequestError, openai.AuthenticationError, openai.PermissionDeniedError, openai.NotFoundError):
        with pytest.raises(expected):
            asyncio.run(model.get_response())
    assert kich_ban["so_lan"] == 6
    assert model.circuit_state()["state"] == "CLOSED"
    assert model.circuit_state()["failures"] == 0
    assert model.circuit_state()["opened_at"] is None


def test_circuit_breaker_default_off_keeps_existing_behavior_even_with_fallback(kich_ban):
    fb = _FakeFallback(responses=["không được gọi"])
    model = _model(fallback_model=fb)
    assert model.circuit_state() == {
        "state": "CLOSED",
        "failures": 0,
        "opened_at": None,
        "fallback_configured": True,
        "fallback_calls": 0,
    }
    kich_ban["thuong"] = [HET_GIO, HET_GIO, HET_GIO, HET_GIO]
    for _ in range(4):
        with pytest.raises(openai.APITimeoutError):
            asyncio.run(model.get_response())
    assert fb.calls == 0
    assert kich_ban["so_lan"] == 4
    assert model.circuit_state()["state"] == "CLOSED"
    assert model.circuit_state()["failures"] == 0
    assert model.circuit_state()["fallback_calls"] == 0


def test_circuit_breaker_transitions_fail_fast_and_recovery(kich_ban):
    now = [100.0]
    model = _model(cb_enabled=True, clock=lambda: now[0])
    assert DEFAULT_FAILURE_THRESHOLD == 3 and DEFAULT_RECOVERY_TIMEOUT_S == 60.0 and DEFAULT_CJK_MIN_COUNT == 3
    assert issubclass(CircuitBreakerOpenError, GenerationError)
    assert issubclass(CJKGuardError, GenerationError)

    # 1: 503 + retry 503 -> failures=1 (CLOSED)
    kich_ban["thuong"] = [_ma(503), _ma(503)]
    with pytest.raises(openai.InternalServerError):
        asyncio.run(model.get_response())
    assert model.circuit_state()["failures"] == 1 and model.circuit_state()["state"] == "CLOSED"

    # Retry thành công reset failures -> 0
    kich_ban["thuong"] = [_ma(503), "ok"]
    assert asyncio.run(model.get_response()) == "ok"
    assert model.circuit_state()["failures"] == 0

    # 2 lỗi + 400 (không tăng/không reset) + lỗi 3 -> OPEN
    kich_ban["thuong"] = [HET_GIO, _ma(429), _ma(429), _status_err(400), KET_NOI, KET_NOI]
    with pytest.raises(openai.APITimeoutError):
        asyncio.run(model.get_response())
    with pytest.raises(openai.RateLimitError):
        asyncio.run(model.get_response())
    with pytest.raises(openai.BadRequestError):
        asyncio.run(model.get_response())
    assert model.circuit_state()["failures"] == 2 and model.circuit_state()["state"] == "CLOSED"

    with pytest.raises(openai.APIConnectionError):
        asyncio.run(model.get_response())
    assert model.circuit_state() == {
        "state": "OPEN",
        "failures": 3,
        "opened_at": 100.0,
        "fallback_configured": False,
        "fallback_calls": 0,
    }

    # OPEN trước 60s -> fail-fast CircuitBreakerOpenError, không gọi primary hay sleep
    calls_before = kich_ban["so_lan"]
    delays_before = len(kich_ban["delays"])
    now[0] = 159.9
    with pytest.raises(CircuitBreakerOpenError):
        asyncio.run(model.get_response())
    with pytest.raises(CircuitBreakerOpenError):
        _doc(model)
    assert kich_ban["so_lan"] == calls_before and len(kich_ban["delays"]) == delays_before

    # Đủ 60s -> HALF-OPEN; probe lỗi KHÔNG retry, mở lại OPEN với opened_at mới
    now[0] = 160.0
    assert model.circuit_state()["state"] == "HALF-OPEN"
    kich_ban["thuong"] = [_ma(503), "không được retry probe"]
    with pytest.raises(openai.InternalServerError):
        asyncio.run(model.get_response())
    assert kich_ban["so_lan"] == calls_before + 1 and len(kich_ban["delays"]) == delays_before
    assert model.circuit_state()["state"] == "OPEN" and model.circuit_state()["opened_at"] == 160.0

    # Đủ 60s lần 2 -> HALF-OPEN; probe thành công -> CLOSED
    now[0] = 220.0
    kich_ban["thuong"] = ["đã hồi phục"]
    assert asyncio.run(model.get_response()) == "đã hồi phục"
    assert model.circuit_state() == {
        "state": "CLOSED",
        "failures": 0,
        "opened_at": None,
        "fallback_configured": False,
        "fallback_calls": 0,
    }


def test_half_open_allows_only_one_probe_async_and_threads(monkeypatch):
    async def _no_sleep(_s: float):
        pass

    monkeypatch.setattr("llm.openai_retry_model.asyncio.sleep", _no_sleep)
    now = [10.0]
    probe_entered = asyncio.Event()
    release_probe = asyncio.Event()
    primary_calls = []

    async def get_response(self, *a, **k):
        idx = len(primary_calls)
        primary_calls.append(idx)
        if idx == 0:
            raise HET_GIO
        probe_entered.set()
        await release_probe.wait()
        return "probe-ok"

    monkeypatch.setattr(OpenAIResponsesModel, "get_response", get_response)
    model_no_fb = _model(cb_enabled=True, failure_threshold=1, recovery_timeout=60.0, clock=lambda: now[0])

    async def run_async_race():
        with pytest.raises(openai.APITimeoutError):
            await model_no_fb.get_response()
        now[0] = 70.0
        t_probe = asyncio.create_task(model_no_fb.get_response())
        await probe_entered.wait()
        with pytest.raises(CircuitBreakerOpenError):
            await model_no_fb.get_response()
        assert len(primary_calls) == 2
        release_probe.set()
        assert await t_probe == "probe-ok"

    asyncio.run(run_async_race())

    # Với fallback: request thứ 2 lúc probe đang chạy chuyển sang fallback ngay
    primary_calls.clear()
    probe_entered = asyncio.Event()
    release_probe = asyncio.Event()
    fb = _FakeFallback(responses=["fb-trip", "fb-concurrent"])
    model_fb = _model(cb_enabled=True, failure_threshold=1, recovery_timeout=60.0, fallback_model=fb, clock=lambda: now[0])
    now[0] = 10.0

    async def run_async_race_fb():
        assert await model_fb.get_response() == "fb-trip"
        now[0] = 70.0
        t_probe = asyncio.create_task(model_fb.get_response())
        await probe_entered.wait()
        assert await model_fb.get_response() == "fb-concurrent"
        assert len(primary_calls) == 2 and fb.calls == 2
        release_probe.set()
        assert await t_probe == "probe-ok"

    asyncio.run(run_async_race_fb())

    # Đa luồng: đúng 1 luồng giành được quyền probe trong HALF-OPEN (3 luồng còn lại bị từ chối trước khi thả probe)
    barrier = threading.Barrier(4)
    all_rejected = threading.Event()
    hold = threading.Event()
    state_lock = threading.Lock()
    in_flight = 0
    max_in_flight = 0
    thread_probes = 0
    rejected_count = 0

    async def threaded_get(self, *a, **k):
        nonlocal in_flight, max_in_flight, thread_probes
        with state_lock:
            thread_probes += 1
            in_flight += 1
            max_in_flight = max(max_in_flight, in_flight)
        try:
            assert hold.wait(timeout=2.0)
            return "ok"
        finally:
            with state_lock:
                in_flight -= 1

    monkeypatch.setattr(OpenAIResponsesModel, "get_response", threaded_get)
    now[0] = 10.0
    m_thr = _model(cb_enabled=True, failure_threshold=1, recovery_timeout=60.0, clock=lambda: now[0])
    assert m_thr._breaker.record_failure(False) is True
    now[0] = 70.0

    def worker():
        nonlocal rejected_count

        async def run():
            nonlocal rejected_count
            barrier.wait(timeout=2.0)
            try:
                return await m_thr.get_response()
            except CircuitBreakerOpenError:
                with state_lock:
                    rejected_count += 1
                    if rejected_count == 3:
                        all_rejected.set()
                return "rejected"

        return asyncio.run(run())

    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(worker) for _ in range(4)]
        try:
            got_three_rejects = all_rejected.wait(timeout=2.0)
        finally:
            hold.set()
        results = [f.result(timeout=2.0) for f in futs]
    assert got_three_rejects and max_in_flight == 1 and thread_probes == 1
    assert results.count("ok") == 1 and results.count("rejected") == 3


def test_half_open_probe_released_on_cancel_aclose_and_4xx(monkeypatch):
    now = [0.0]

    # 1. CancelledError trên get_response
    async def hang_get(self, *a, **k):
        await asyncio.sleep(10)

    monkeypatch.setattr(OpenAIResponsesModel, "get_response", hang_get)
    m = _model(cb_enabled=True, failure_threshold=1, recovery_timeout=60.0, clock=lambda: now[0])
    m._breaker.record_failure(False)
    now[0] = 60.0

    async def cancel_probe():
        task = asyncio.create_task(m.get_response())
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(cancel_probe())
    assert m.circuit_state()["state"] == "HALF-OPEN"

    # 2. Lỗi 401 (không phải hạ tầng) -> trả slot probe, vẫn HALF-OPEN
    async def err_401(self, *a, **k):
        raise _status_err(401)

    monkeypatch.setattr(OpenAIResponsesModel, "get_response", err_401)
    with pytest.raises(openai.AuthenticationError):
        asyncio.run(m.get_response())
    assert m.circuit_state()["state"] == "HALF-OPEN"

    # 3. aclose() giữa chừng trên stream_response -> trả slot probe
    async def slow_stream(self, *a, **k):
        yield "first"
        await asyncio.sleep(10)

    monkeypatch.setattr(OpenAIResponsesModel, "stream_response", slow_stream)

    async def close_probe_stream():
        gen = m.stream_response()
        assert await anext(gen) == "first"
        await gen.aclose()

    asyncio.run(close_probe_stream())
    assert m.circuit_state()["state"] == "HALF-OPEN"

    # 4. Probe kế tiếp chạy qua và đóng mạch
    async def ok_get(self, *a, **k):
        return "recovered"

    monkeypatch.setattr(OpenAIResponsesModel, "get_response", ok_get)
    assert asyncio.run(m.get_response()) == "recovered"
    assert m.circuit_state()["state"] == "CLOSED"


def test_cjk_guard_threshold_and_primary_exemption(kich_ban):
    # Trích dẫn ngắn 1–2 chữ Hán (kể cả > 2% tổng ký tự) KHÔNG bị chặn
    short_han = "Đại Nội (大內) là di sản văn hoá thế giới."
    c, t = dem_cjk(short_han)
    assert c == 2 and c / t > 0.02
    assert not vi_pham_cjk(short_han)
    assert not vi_pham_cjk("Ngọ Môn (午門)")
    assert not vi_pham_cjk("")

    # Chuỗi drift thật 3+ ký tự bị chặn kể cả trong câu dài, gồm cả Extension A
    assert vi_pham_cjk("Hôm nay thời tiết Huế hơi lạnh, tin不太好 cho chuyến đi.")
    assert vi_pham_cjk("Huế " * 100 + "tin不太好")
    assert vi_pham_cjk("\u3400\u3401\u3402")

    # Model chính KHÔNG bị CJK Guard chặn
    model = _model(cb_enabled=True, failure_threshold=1)
    kich_ban["thuong"] = [_msg_response("太和殿, 大內 và 午門 đều nằm trong Hoàng thành Huế.")]
    resp = asyncio.run(model.get_response())
    assert "太和殿" in resp.output[0].content[0].text

    # Fallback: bỏ qua reasoning & function_call, chỉ kiểm message
    now = [0.0]
    reasoning_and_tool = SimpleNamespace(
        output=[
            SimpleNamespace(type="reasoning", content=[SimpleNamespace(type="reasoning_text", text="思考不太好太多字")]),
            SimpleNamespace(type="function_call", name="tim_kho", arguments='{"cau_tim": "太和殿"}'),
        ]
    )
    fb = _FakeFallback(
        responses=[
            _msg_response(short_han),
            reasoning_and_tool,
            _msg_response("Hôm nay thời tiết Huế, tin不太好."),
        ]
    )
    m_fb = _model(cb_enabled=True, failure_threshold=1, fallback_model=fb, clock=lambda: now[0])
    m_fb._breaker.record_failure(False)
    assert asyncio.run(m_fb.get_response()).output[0].content[0].text == short_han
    assert asyncio.run(m_fb.get_response()) is reasoning_and_tool
    with pytest.raises(CJKGuardError):
        asyncio.run(m_fb.get_response())
    assert kich_ban["so_lan"] == 1  # không gọi primary khi OPEN chưa hết timeout
    assert m_fb.circuit_state()["fallback_calls"] == 3


def test_cjk_guard_stream_buffers_aborts_early_and_checks_completed(kich_ban):
    now = [0.0]
    fb = _FakeFallback(
        streams=[
            [_delta_ev("Đại Nội ("), _delta_ev("大內"), _delta_ev(") đẹp."), _completed_ev("Đại Nội (大內) đẹp.")],
            [_delta_ev("tin不"), _delta_ev("太"), _delta_ev("好"), _delta_ev("không-kéo-tới")],
            [SimpleNamespace(type="response.created"), _delta_ev(""), _completed_ev("Nội dung 太和殿 Huế")],
        ]
    )
    model = _model(cb_enabled=True, failure_threshold=1, fallback_model=fb, clock=lambda: now[0])
    model._breaker.record_failure(False)

    # 1. Stream sạch (2 chữ Hán, kèm response.completed) KHÔNG bị đếm đúp thành 4 và phát đủ
    ok_events = _doc(model)
    assert [e.delta for e in ok_events if e.type == "response.output_text.delta"] == ["Đại Nội (", "大內", ") đẹp."]
    assert ok_events[-1].type == "response.completed"
    assert fb.closed == 1

    # 2. CJK tách 3 chunk: 0 sự kiện lọt ra ngoài và dừng kéo ngay chunk thứ 3
    emitted = []
    fb.pulled = 0

    async def collect():
        async for ev in model.stream_response():
            emitted.append(ev)

    with pytest.raises(CJKGuardError):
        asyncio.run(collect())
    assert emitted == [] and fb.pulled == 3 and fb.closed == 2

    # 3. Không có delta nhưng response.completed có 3 chữ Hán -> vẫn chặn, 0 sự kiện phát ra
    emitted.clear()
    with pytest.raises(CJKGuardError):
        asyncio.run(collect())
    assert emitted == [] and fb.closed == 3


def test_cjk_guard_retries_primary_once_when_half_open_free_and_not_after_probe_fail(kich_ban):
    now = [0.0]

    # Khi recovery_timeout trôi qua ngay lúc fallback đang chạy -> HALF-OPEN rảnh -> thử lại primary 1 lần
    fb = _FakeFallback(
        responses=[_msg_response("tin不太好")],
        streams=[[_delta_ev("tin"), _delta_ev("不太好")]],
        on_call=lambda: now.__setitem__(0, now[0] + 60.0),
    )
    model = _model(cb_enabled=True, failure_threshold=1, recovery_timeout=60.0, fallback_model=fb, clock=lambda: now[0])
    model._breaker.record_failure(False)
    kich_ban["thuong"] = ["primary-cuu-get"]
    assert asyncio.run(model.get_response()) == "primary-cuu-get"
    assert model.circuit_state()["state"] == "CLOSED" and kich_ban["so_lan"] == 1

    # Tương tự cho stream_response
    model._breaker.record_failure(False)
    kich_ban["stream"] = [["p1", "p2"]]
    assert _doc(model) == ["p1", "p2"]
    assert model.circuit_state()["state"] == "CLOSED" and kich_ban["so_lan"] == 2

    # Nếu chính lượt này vừa probe primary và primary lỗi 503 (mạch vừa mở lại OPEN) -> fallback dính CJK KHÔNG gọi primary lần 2
    fb2 = _FakeFallback(responses=[_msg_response("tin不太好")])
    m2 = _model(cb_enabled=True, failure_threshold=1, recovery_timeout=60.0, fallback_model=fb2, clock=lambda: now[0])
    m2._breaker.record_failure(False)
    now[0] += 60.0
    kich_ban["so_lan"] = 0
    kich_ban["thuong"] = [_ma(503), "không được gọi lần 2"]
    with pytest.raises(CJKGuardError):
        asyncio.run(m2.get_response())
    assert kich_ban["so_lan"] == 1 and fb2.calls == 1 and m2.circuit_state()["state"] == "OPEN"

    # Nếu retry primary sau CJK cũng lỗi -> không vòng ngược sang fallback
    fb3 = _FakeFallback(responses=[_msg_response("tin不太好"), "không được lặp"], on_call=lambda: now.__setitem__(0, now[0] + 60.0))
    m3 = _model(cb_enabled=True, failure_threshold=1, recovery_timeout=60.0, fallback_model=fb3, clock=lambda: now[0])
    m3._breaker.record_failure(False)
    kich_ban["thuong"] = [_ma(502)]
    with pytest.raises(openai.InternalServerError):
        asyncio.run(m3.get_response())
    assert fb3.calls == 1 and m3.circuit_state()["state"] == "OPEN"


def test_stream_failover_on_trip_and_while_open(kich_ban):
    fb = _FakeFallback(streams=[[_delta_ev("fb-trip")], [_delta_ev("fb-open")]])
    model = _model(cb_enabled=True, failure_threshold=2, fallback_model=fb)
    kich_ban["stream"] = [[_ma(503)], [_ma(503)], [_ma(503)], [_ma(503)]]

    with pytest.raises(openai.InternalServerError):
        _doc(model)
    assert fb.calls == 0 and model.circuit_state()["state"] == "CLOSED"

    assert [e.delta for e in _doc(model)] == ["fb-trip"]
    assert fb.calls == 1 and model.circuit_state()["state"] == "OPEN"

    assert [e.delta for e in _doc(model)] == ["fb-open"]
    assert fb.calls == 2 and kich_ban["so_lan"] == 4


def test_stream_midflight_error_counts_failure_without_fallback(kich_ban):
    fb = _FakeFallback(streams=[["không được gọi"]])
    model = _model(cb_enabled=True, failure_threshold=1, fallback_model=fb)
    kich_ban["stream"] = [["a", _ma(503)]]
    seen = []

    async def collect():
        async for ev in model.stream_response():
            seen.append(ev)

    with pytest.raises(openai.InternalServerError):
        asyncio.run(collect())
    assert seen == ["a"] and fb.calls == 0
    assert model.circuit_state()["state"] == "OPEN" and model.circuit_state()["failures"] == 1


def test_from_environment_wiring_and_no_secret_leak(monkeypatch, caplog):
    monkeypatch.setenv("OPENAI_API_KEY", "khong-dung-key-that")
    for key in ("HUE_CB_ENABLED", "OPENROUTER_API_KEY", "HUE_FALLBACK_MODEL"):
        monkeypatch.delenv(key, raising=False)
    settings = openai_settings()

    # 1. Thiếu cả hai -> tắt CB, không fallback
    g0 = OpenAIFullCorpusGenerator.from_environment(settings)
    assert g0.fallback_client is None
    assert g0.responses_model.circuit_state()["fallback_configured"] is False
    assert g0.responses_model._breaker.enabled is False
    asyncio.run(g0.aclose())

    # 2. Chỉ có OPENROUTER_API_KEY -> không fallback
    monkeypatch.setenv("OPENROUTER_API_KEY", "gia-lap-openrouter-only")
    g1 = OpenAIFullCorpusGenerator.from_environment(settings)
    assert g1.fallback_client is None and g1.responses_model.circuit_state()["fallback_configured"] is False
    asyncio.run(g1.aclose())

    # 3. Chỉ có HUE_FALLBACK_MODEL hoặc chuỗi trắng -> không fallback
    monkeypatch.setenv("OPENROUTER_API_KEY", "   ")
    monkeypatch.setenv("HUE_FALLBACK_MODEL", "qwen/qwen4-35b-a3b")
    g2 = OpenAIFullCorpusGenerator.from_environment(settings)
    assert g2.fallback_client is None and g2.responses_model.circuit_state()["fallback_configured"] is False
    asyncio.run(g2.aclose())

    # 4. Có đủ cả hai + HUE_CB_ENABLED=true -> dựng OpenAIChatCompletionsModel đúng URL, aclose() đóng cả hai client
    secret = "gia-lap-khoa-khong-duoc-lo-987654"
    monkeypatch.setenv("OPENROUTER_API_KEY", secret)
    monkeypatch.setenv("HUE_CB_ENABLED", "true")
    g3 = OpenAIFullCorpusGenerator.from_environment(settings)
    assert g3.responses_model._breaker.enabled is True
    assert g3.responses_model.circuit_state()["fallback_configured"] is True
    assert g3.fallback_client is not None and g3.fallback_client.max_retries == 0
    assert str(g3.fallback_client.base_url).rstrip("/") == OPENROUTER_BASE_URL
    assert isinstance(g3.responses_model._fallback_model, OpenAIChatCompletionsModel)
    assert g3.responses_model._fallback_model.model == "qwen/qwen4-35b-a3b"

    closed_clients = []
    orig_close = g3.client.close
    orig_fb_close = g3.fallback_client.close

    async def track_primary():
        closed_clients.append("primary")
        await orig_close()

    async def track_fb():
        closed_clients.append("fallback")
        await orig_fb_close()

    g3.client.close = track_primary
    g3.fallback_client.close = track_fb

    # Không lộ secret trong circuit_state hay log kể cả khi fallback lỗi
    bad_fb = _FakeFallback(responses=[openai.InternalServerError(f"leaked {secret}", response=httpx.Response(502, request=YEU_CAU), body=None)])
    g3.responses_model._fallback_model = bad_fb
    g3.responses_model._breaker.record_failure(False)
    g3.responses_model._breaker.record_failure(False)
    g3.responses_model._breaker.record_failure(False)
    with caplog.at_level(logging.WARNING, logger="llm.full_corpus"), pytest.raises(openai.InternalServerError):
        asyncio.run(g3.responses_model.get_response())
    assert secret not in repr(g3.responses_model.circuit_state())
    assert all(secret not in rec.getMessage() for rec in caplog.records)

    asyncio.run(g3.aclose())
    assert closed_clients == ["primary", "fallback"]


@pytest.mark.parametrize("raw,expected", [("1", True), ("yes", True), ("TRUE", True), ("false", False), ("0", False)])
def test_hue_cb_enabled_env_parsing(monkeypatch, raw, expected):
    monkeypatch.setenv("OPENAI_API_KEY", "khong-dung-key-that")
    monkeypatch.setenv("HUE_CB_ENABLED", raw)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("HUE_FALLBACK_MODEL", raising=False)
    gen = OpenAIFullCorpusGenerator.from_environment(openai_settings())
    assert gen.responses_model._breaker.enabled is expected
    asyncio.run(gen.aclose())


@pytest.mark.parametrize("bad_kw", [
    {"failure_threshold": 0},
    {"failure_threshold": True},
    {"recovery_timeout": 0},
    {"recovery_timeout": -1.0},
    {"recovery_timeout": False},
    {"recovery_timeout": float("nan")},
    {"recovery_timeout": float("inf")},
    {"recovery_timeout": float("-inf")},
    {"cjk_min_count": 0},
    {"cjk_min_count": True},
])
def test_constructor_rejects_invalid_circuit_breaker_params(bad_kw):
    with pytest.raises(ValueError):
        _model(**bad_kw)


def test_cb2_stream_checks_response_completed_even_after_nonempty_delta(kich_ban):
    """CB-2: delta rỗng/sạch đi kèm `response.completed` chứa `refusal` CJK vẫn phải bị chặn (không đếm đúp)."""
    completed_with_refusal = SimpleNamespace(
        type="response.completed",
        response=SimpleNamespace(
            output=[
                SimpleNamespace(
                    type="message",
                    content=[
                        SimpleNamespace(type="output_text", text="ok "),
                        SimpleNamespace(type="refusal", refusal="太和殿不太好"),
                    ],
                )
            ]
        ),
    )
    fb = _FakeFallback(streams=[[_delta_ev("ok "), completed_with_refusal]])
    model = _model(cb_enabled=True, failure_threshold=1, fallback_model=fb, clock=lambda: 0.0)
    model._breaker.record_failure(False)
    emitted = []

    async def collect():
        async for ev in model.stream_response():
            emitted.append(ev)

    with pytest.raises(CJKGuardError):
        asyncio.run(collect())
    assert emitted == [] and fb.closed == 1


def test_cb1_run_timeout_counts_failure_and_distinguishes_client_cancel(monkeypatch):
    """CB-1: timeout của `_run()` (`router_timeout < client.timeout`) mở/mở lại mạch; client cancel giữ `HALF-OPEN`."""
    from agents import Runner
    from llm.generator_openai_full_corpus import CallLog

    now = [100.0]
    client = AsyncOpenAI(api_key="khong-dung-key-that", base_url="http://127.0.0.1:9/v1", timeout=45, max_retries=0)
    gen = OpenAIFullCorpusGenerator(client=client, model="gpt-thu", timeout=45, router_timeout=0.03, cb_enabled=True)
    gen.responses_model._breaker._clock = lambda: now[0]
    gen.responses_model._breaker._failure_threshold = 1
    entered: list[asyncio.Event] = []

    async def hang_primary(self, *a, **k):
        if entered:
            entered[0].set()
        await asyncio.sleep(5)

    monkeypatch.setattr(OpenAIResponsesModel, "get_response", hang_primary)

    # 1. CLOSED -> OPEN khi router_timeout=0.03 < client.timeout=45
    with pytest.raises(GenerationError, match="timed out"):
        asyncio.run(gen.route("Huế có gì?", CallLog()))
    assert gen.responses_model.circuit_state()["state"] == "OPEN"
    assert gen.responses_model.circuit_state()["failures"] == 1
    assert gen.responses_model.circuit_state()["opened_at"] == 100.0

    # 2. HALF-OPEN -> OPEN khi probe bị timeout qua _run()
    now[0] = 160.0
    assert gen.responses_model.circuit_state()["state"] == "HALF-OPEN"
    with pytest.raises(GenerationError, match="timed out"):
        asyncio.run(gen.route("Huế có gì?", CallLog()))
    assert gen.responses_model.circuit_state()["state"] == "OPEN"
    assert gen.responses_model.circuit_state()["opened_at"] == 160.0

    # 3. Client cancel thật (chưa chạm timeout) -> trả slot về HALF-OPEN và lượt sau đóng mạch được
    now[0] = 220.0
    gen.router_timeout = 5.0

    async def cancel_route():
        ev = asyncio.Event()
        entered[:] = [ev]
        task = asyncio.create_task(gen.route("Huế có gì?", CallLog()))
        await ev.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(cancel_route())
    assert gen.responses_model.circuit_state()["state"] == "HALF-OPEN"

    async def ok_primary(self, *a, **k):
        return "recovered"

    monkeypatch.setattr(OpenAIResponsesModel, "get_response", ok_primary)
    assert asyncio.run(gen.responses_model.get_response()) == "recovered"
    assert gen.responses_model.circuit_state()["state"] == "CLOSED"

    # 4. Timeout xảy ra ngoài primary LLM (vd. tool treo) KHÔNG bị đổ lỗi sang circuit breaker
    gen.router_timeout = 0.03

    async def hang_outside_primary(*a, **k):
        await asyncio.sleep(5)

    monkeypatch.setattr(Runner, "run", hang_outside_primary)
    with pytest.raises(GenerationError, match="timed out"):
        asyncio.run(gen.route("Huế có gì?", CallLog()))
    assert gen.responses_model.circuit_state()["state"] == "CLOSED"
    assert gen.responses_model.circuit_state()["failures"] == 0
    asyncio.run(gen.aclose())


def test_fallback_sanitizes_openrouter_settings_and_preserves_primary(monkeypatch):
    from agents import ModelSettings
    from openai.types.shared import Reasoning

    primary_seen: list[ModelSettings | None] = []
    primary_stream_seen: list[ModelSettings | None] = []
    fb_seen: list[ModelSettings | None] = []
    fb_outcomes: list[object] = ["fb-kw", "fb-pos", _msg_response("tin不太好")]
    fb_stream_outcomes: list[list[object]] = [["fb-stream"], [_delta_ev("tin"), _delta_ev("不太好")]]

    async def fake_primary_get(self, *args, **kwargs):
        ms = kwargs["model_settings"] if "model_settings" in kwargs else args[2]
        primary_seen.append(ms)
        return "primary-ok"

    async def fake_primary_stream(self, *args, **kwargs):
        ms = kwargs["model_settings"] if "model_settings" in kwargs else args[2]
        primary_stream_seen.append(ms)
        yield "primary-stream-ok"

    advance_clock = [False]

    class _RecordFallback:
        async def get_response(self, *args, **kwargs):
            ms = kwargs["model_settings"] if "model_settings" in kwargs else args[2]
            fb_seen.append(ms)
            if advance_clock[0]:
                now[0] += 60.0
            return fb_outcomes.pop(0)

        async def stream_response(self, *args, **kwargs):
            ms = kwargs["model_settings"] if "model_settings" in kwargs else args[2]
            fb_seen.append(ms)
            if advance_clock[0]:
                now[0] += 60.0
            for ev in fb_stream_outcomes.pop(0):
                yield ev

    monkeypatch.setattr(OpenAIResponsesModel, "get_response", fake_primary_get)
    monkeypatch.setattr(OpenAIResponsesModel, "stream_response", fake_primary_stream)
    now = [10.0]
    model = _model(cb_enabled=True, failure_threshold=1, fallback_model=_RecordFallback(), clock=lambda: now[0])

    orig_extra_args = {"prompt_cache_key": "hue_k", "store": False, "parallel_tool_calls": True, "seed": 7}
    orig_provider = {"order": ["fireworks"], "data_collection": "allow"}
    orig_extra_body = {
        "transforms": ["middle-out"],
        "provider": orig_provider,
        "store": False,
        "prompt_cache_key": "eb_k",
        "parallel_tool_calls": True,
    }
    ms = ModelSettings(
        include_usage=True,
        store=False,
        parallel_tool_calls=True,
        reasoning=Reasoning(effort="low"),
        extra_args=orig_extra_args,
        extra_body=orig_extra_body,
    )

    # 1. Nhánh OpenAI chính giữ nguyên 100%
    assert asyncio.run(model.get_response(model_settings=ms)) == "primary-ok"
    assert primary_seen[-1] is ms

    # 2. Mở mạch -> nhánh fallback (keyword, positional args[2], stream) lọc 3 khoá & merge provider an toàn
    model._breaker.record_failure(False)
    assert asyncio.run(model.get_response(None, "hi", model_settings=ms)) == "fb-kw"
    assert asyncio.run(model.get_response(None, "hi", ms)) == "fb-pos"

    async def collect_stream():
        return [ev async for ev in model.stream_response(None, "hi", model_settings=ms)]

    assert asyncio.run(collect_stream()) == ["fb-stream"]
    assert len(fb_seen) == 3
    for got in fb_seen:
        assert got.store is None and got.parallel_tool_calls is None
        assert got.extra_args == {"seed": 7}
        assert got.reasoning == Reasoning(effort="low")
        assert got.extra_body == {
            "transforms": ["middle-out"],
            "provider": {"order": ["fireworks"], "require_parameters": True, "data_collection": "deny"},
        }

    # Bản gốc caller không bị mutate
    assert ms.store is False and ms.parallel_tool_calls is True
    assert orig_extra_args == {"prompt_cache_key": "hue_k", "store": False, "parallel_tool_calls": True, "seed": 7}
    assert orig_provider == {"order": ["fireworks"], "data_collection": "allow"}
    assert orig_extra_body == {
        "transforms": ["middle-out"],
        "provider": orig_provider,
        "store": False,
        "prompt_cache_key": "eb_k",
        "parallel_tool_calls": True,
    }

    # 3. CJKGuardError (sau khi hết recovery_timeout lúc fallback đang chạy) quay lại primary vẫn giữ nguyên ModelSettings gốc
    advance_clock[0] = True
    assert asyncio.run(model.get_response(model_settings=ms)) == "primary-ok"
    assert len(primary_seen) == 2
    assert primary_seen[-1].store is False
    assert primary_seen[-1].parallel_tool_calls is True
    assert primary_seen[-1].extra_args == orig_extra_args
    assert primary_seen[-1].extra_body == orig_extra_body

    # 3b. stream_response retry sau CJKGuardError cũng giữ nguyên ModelSettings gốc của caller
    model._breaker.record_failure(False)
    assert asyncio.run(collect_stream()) == ["primary-stream-ok"]
    assert len(primary_stream_seen) == 1
    assert primary_stream_seen[-1].store is False
    assert primary_stream_seen[-1].parallel_tool_calls is True
    assert primary_stream_seen[-1].extra_args == orig_extra_args
    assert primary_stream_seen[-1].extra_body == orig_extra_body

    # 4. extra_args chỉ chứa prompt_cache_key -> extra_args=None (không để dict rỗng)
    advance_clock[0] = False
    model._breaker.record_failure(False)
    fb_outcomes.append("fb-only-pck")
    ms_only = ModelSettings(store=False, parallel_tool_calls=False, extra_args={"prompt_cache_key": "only"})
    assert asyncio.run(model.get_response(model_settings=ms_only)) == "fb-only-pck"
    assert fb_seen[-1].extra_args is None and fb_seen[-1].parallel_tool_calls is None
    assert fb_seen[-1].extra_body == {"provider": {"require_parameters": True, "data_collection": "deny"}}

    # 5. model_settings=None không crash trên cả get_response lẫn stream_response
    fb_outcomes.append("fb-none")
    fb_stream_outcomes.append(["fb-stream-none"])
    assert asyncio.run(model.get_response(model_settings=None)) == "fb-none"
    assert fb_seen[-1] is None

    async def collect_stream_none():
        return [ev async for ev in model.stream_response(model_settings=None)]

    assert asyncio.run(collect_stream_none()) == ["fb-stream-none"]
    assert fb_seen[-1] is None


def test_fallback_openrouter_wire_payload_omits_unsupported_keys_and_sets_provider():
    import json

    from agents import ModelSettings, ModelTracing, function_tool
    from openai.types.shared import Reasoning

    captured_bodies: list[dict] = []

    def handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content.decode("utf-8"))
        captured_bodies.append(body)
        if body.get("stream"):
            chunk = {
                "id": "chatcmpl-s",
                "object": "chat.completion.chunk",
                "created": 1,
                "model": "qwen/qwen4-35b-a3b",
                "choices": [{"index": 0, "delta": {"role": "assistant", "content": "Xin chào Huế"}, "finish_reason": None}],
            }
            done_chunk = {
                "id": "chatcmpl-s",
                "object": "chat.completion.chunk",
                "created": 1,
                "model": "qwen/qwen4-35b-a3b",
                "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
            }
            payload = f"data: {json.dumps(chunk)}\n\ndata: {json.dumps(done_chunk)}\n\ndata: [DONE]\n\n"
            return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=payload.encode("utf-8"))
        return httpx.Response(
            200,
            json={
                "id": "chatcmpl-1",
                "object": "chat.completion",
                "created": 1,
                "model": "qwen/qwen4-35b-a3b",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "Xin chào Huế"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 3, "total_tokens": 8},
            },
        )

    @function_tool
    def tim_mau(tu_khoa: str) -> str:
        """Tra cứu mẫu."""
        return tu_khoa

    async def run():
        fb_client = AsyncOpenAI(
            base_url=OPENROUTER_BASE_URL,
            api_key="khong-dung-key-that",
            max_retries=0,
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler)),
        )
        try:
            fb_model = OpenAIChatCompletionsModel(model="qwen/qwen4-35b-a3b", openai_client=fb_client)
            model = _model(cb_enabled=True, failure_threshold=1, fallback_model=fb_model)
            model._breaker.record_failure(False)
            ms = ModelSettings(
                include_usage=True,
                store=False,
                parallel_tool_calls=True,
                reasoning=Reasoning(effort="low"),
                extra_args={"prompt_cache_key": "hue_asst_v1"},
                extra_body={"provider": {"order": ["fireworks"]}},
            )
            await model.get_response("Bạn là trợ lý.", "Chào", ms, [tim_mau], None, [], ModelTracing.DISABLED)
            async for _ in model.stream_response("Bạn là trợ lý.", "Chào", ms, [tim_mau], None, [], ModelTracing.DISABLED):
                pass
        finally:
            await fb_client.close()

    asyncio.run(run())
    assert len(captured_bodies) == 2
    for body in captured_bodies:
        assert "store" not in body
        assert "prompt_cache_key" not in body
        assert "parallel_tool_calls" not in body
        assert body["provider"] == {"order": ["fireworks"], "require_parameters": True, "data_collection": "deny"}
        assert body["reasoning_effort"] == "low"
        assert body["tools"]
