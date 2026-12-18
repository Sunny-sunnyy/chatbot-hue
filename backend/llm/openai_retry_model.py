"""Lớp mỏng quanh model OpenAI của SDK cho `provider: openai`.

Nhiệm vụ:
- Log mã lỗi và retry 1 lần (backoff ngắn có jitter) khi 5xx, 429 tạm thời hoặc lỗi kết nối.
- Giữ nguyên B-12: không retry `APITimeoutError`, 4xx khác,
  hoặc 429 `insufficient_quota` / `billing_hard_limit_reached`.
- Circuit breaker 3 trạng thái (`CLOSED` → `OPEN` → `HALF-OPEN`, mặc định **tắt** `cb_enabled=False`) bảo vệ
  khỏi lỗi hạ tầng liên tiếp, tùy chọn failover sang `fallback_model` (ví dụ OpenRouter `OpenAIChatCompletionsModel`).
- `CJK Guard` chỉ áp cho phản hồi từ `fallback_model` (không cản trích dẫn Hán-Nôm từ model chính `gpt-6-luna`);
  riêng nhánh gọi `fallback_model` lọc bỏ `store`, `prompt_cache_key`, `parallel_tool_calls` và gắn
  `extra_body.provider = {"require_parameters": True, "data_collection": "deny"}` (không mutate tham số gốc).

Lý do chọn ngưỡng `CJK_MIN_COUNT = 3` (trên dải `[\\u3400-\\u4dbf\\u4e00-\\u9fff]`):
- Không dùng `cjk >= 3 or (total >= 20 and ratio >= 0.02)` vì câu trích dẫn lịch sử Huế 1–2 chữ Hán như
  `"Đại Nội (大內) là di sản văn hoá thế giới."` có 2/33 ≈ 6,1% ≥ 2% → dễ báo nhầm.
- Không dùng `cjk >= 3 and ratio >= 0.02` vì ca lọt chữ Hán thật của `Qwen 4 35B-A3B` ở Benchmark v2
  (`"tin不太好"`, 3 ký tự) nằm trong đoạn tiếng Việt ~300 ký tự chỉ chiếm 1,0% < 2% → dễ bỏ sót.
- Ngưỡng cứng `cjk_count >= 3` tránh báo nhầm mọi trích dẫn ngắn 1–2 chữ (`大內`, `午門`, `順化`) ở mọi độ dài câu,
  đồng thời bắt ngay chuỗi drift 3+ ký tự như `"tin不太好"` kể cả trong câu trả lời dài.
"""

import asyncio
import contextlib
import contextvars
import dataclasses
import logging
import math
import random
import re
import threading
import time
from collections.abc import Callable, Mapping
from typing import Any

from agents import ModelSettings, OpenAIResponsesModel
from core.schema import GenerationError
from openai import APIConnectionError, APIStatusError, APITimeoutError, RateLimitError

logger = logging.getLogger("llm.full_corpus")
RETRY_BACKOFF_MIN_S = 0.5
RETRY_BACKOFF_MAX_S = 1.2

DEFAULT_FAILURE_THRESHOLD = 3
DEFAULT_RECOVERY_TIMEOUT_S = 60.0
DEFAULT_CJK_MIN_COUNT = 3

STATE_CLOSED = "CLOSED"
STATE_OPEN = "OPEN"
STATE_HALF_OPEN = "HALF-OPEN"

_MODE_CLOSED = "closed"
_MODE_PROBE = "probe"
_MODE_FALLBACK = "fallback"

_NON_RETRYABLE_429_CODES = frozenset({"insufficient_quota", "billing_hard_limit_reached"})
_MODEL_SETTINGS_ARG_INDEX = 2
_FALLBACK_STRIP_EXTRA_ARGS = frozenset({"store", "prompt_cache_key", "parallel_tool_calls"})
_OPENROUTER_PROVIDER_DEFAULTS: dict[str, Any] = {"require_parameters": True, "data_collection": "deny"}
_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
_TIMEOUT_FLAG: contextvars.ContextVar[list[bool] | None] = contextvars.ContextVar(
    "openai_cb_timeout_flag", default=None
)


class CircuitBreakerOpenError(GenerationError):
    """Mạch đang `OPEN` (hoặc `HALF-OPEN` đã có probe đang chạy) và không cấu hình fallback model."""


class CJKGuardError(GenerationError):
    """Phản hồi từ fallback model chứa số ký tự CJK vượt ngưỡng cho phép."""


def goi_lai_duoc(exc: BaseException) -> bool:
    """5xx, 429 tạm thời hoặc lỗi kết nối. `APITimeoutError` là lớp con của `APIConnectionError` nên loại trước."""
    if isinstance(exc, APITimeoutError):
        return False
    if isinstance(exc, RateLimitError):
        return getattr(exc, "code", None) not in _NON_RETRYABLE_429_CODES
    return isinstance(exc, APIConnectionError) or (isinstance(exc, APIStatusError) and exc.status_code >= 500)


def la_loi_ha_tang(exc: BaseException) -> bool:
    """Lỗi hạ tầng/tạm thời được tính vào circuit breaker (5xx, 429 tạm thời, timeout, lỗi kết nối).

    Loại trừ 4xx và 429 `insufficient_quota` / `billing_hard_limit_reached` để không mở mạch nhầm.
    """
    if isinstance(exc, (APITimeoutError, TimeoutError)):
        return True
    return goi_lai_duoc(exc)


def dem_cjk(text: str) -> tuple[int, int]:
    """Trả về `(so_ky_tu_cjk, so_ky_tu_khong_trang)` trong `text`."""
    if not text:
        return 0, 0
    return len(_CJK_RE.findall(text)), sum(1 for ch in text if not ch.isspace())


def vi_pham_cjk(text: str, min_count: int = DEFAULT_CJK_MIN_COUNT) -> bool:
    """True nếu `text` có ít nhất `min_count` ký tự CJK (dải `\\u3400-\\u4dbf\\u4e00-\\u9fff`)."""
    cjk_count, _ = dem_cjk(text)
    return cjk_count >= min_count


def _field(obj: Any, key: str) -> Any:
    return obj.get(key) if isinstance(obj, dict) else getattr(obj, key, None)


def _trich_chu_phan_hoi(response: Any) -> str:
    """Trích chữ hiển thị cho người dùng từ `ModelResponse` (chỉ mục `message`, bỏ qua `reasoning`/`function_call`)."""
    if isinstance(response, str):
        return response
    parts: list[str] = []
    for item in _field(response, "output") or ():
        if _field(item, "type") != "message":
            continue
        for block in _field(item, "content") or ():
            for attr in ("text", "refusal"):
                val = _field(block, attr)
                if isinstance(val, str) and val:
                    parts.append(val)
    return "".join(parts)


def _trich_chu_su_kien_delta(event: Any) -> str | None:
    """Trích chuỗi delta hiển thị từ sự kiện stream; trả `None` nếu không phải sự kiện chữ/từ chối."""
    if isinstance(event, str):
        return event
    if _field(event, "type") in ("response.output_text.delta", "response.refusal.delta"):
        delta = _field(event, "delta")
        return delta if isinstance(delta, str) else ""
    return None


def _kiem_cjk_hoac_nem(cjk_count: int, total_chars: int, min_count: int) -> None:
    if cjk_count >= min_count:
        logger.warning("openai_cb_cjk_reject cjk_count=%d total_chars=%d", cjk_count, total_chars)
        raise CJKGuardError("Fallback response rejected by CJK guard")


def _validate_positive_int(name: str, value: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer >= 1, got {value!r}")


def _validate_positive_float(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a finite number > 0, got {value!r}")


def _call_timed_out() -> bool:
    flag = _TIMEOUT_FLAG.get()
    return flag is not None and flag[0]


async def await_with_timeout_tracking(coro: Any, timeout: float) -> Any:
    """Chạy `coro` với hạn giờ `timeout`, gắn cờ trước khi hủy để phân biệt timeout với client cancel."""
    flag = [False]
    token = _TIMEOUT_FLAG.set(flag)
    try:
        task = asyncio.ensure_future(coro)
    finally:
        _TIMEOUT_FLAG.reset(token)
    try:
        _, pending = await asyncio.wait({task}, timeout=timeout)
        if pending:
            flag[0] = True
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
            raise asyncio.TimeoutError
        return task.result()
    except BaseException:
        if not task.done():
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
        raise


async def _cho_goi_lai() -> None:
    await asyncio.sleep(random.uniform(RETRY_BACKOFF_MIN_S, RETRY_BACKOFF_MAX_S))


def _ghi(nhan: str, exc: BaseException) -> None:
    logger.warning("%s loai=%s status=%s", nhan, type(exc).__name__, getattr(exc, "status_code", None))


class _CircuitBreaker:
    """Máy trạng thái 3 nấc (`CLOSED` / `OPEN` / `HALF-OPEN`) an toàn luồng, không giữ lock qua `await`/`yield`."""

    def __init__(
        self,
        *,
        enabled: bool,
        failure_threshold: int,
        recovery_timeout: float,
        clock: Callable[[], float] | None,
    ) -> None:
        self.enabled = enabled
        self._failure_threshold = failure_threshold
        self._recovery_timeout = float(recovery_timeout)
        self._clock = clock
        self._lock = threading.Lock()
        self._state = STATE_CLOSED
        self._failures = 0
        self._opened_at: float | None = None
        self._probe_in_flight = False
        self._fallback_calls = 0

    def _now(self) -> float:
        return self._clock() if self._clock is not None else time.monotonic()

    def _refresh_locked(self, now: float) -> None:
        if (
            self._state == STATE_OPEN
            and self._opened_at is not None
            and now - self._opened_at >= self._recovery_timeout
        ):
            self._state = STATE_HALF_OPEN
            self._probe_in_flight = False

    def before_call(self) -> tuple[str, str]:
        if not self.enabled:
            return _MODE_CLOSED, STATE_CLOSED
        with self._lock:
            self._refresh_locked(self._now())
            if self._state == STATE_CLOSED:
                return _MODE_CLOSED, STATE_CLOSED
            if self._state == STATE_HALF_OPEN and not self._probe_in_flight:
                self._probe_in_flight = True
                return _MODE_PROBE, STATE_HALF_OPEN
            return _MODE_FALLBACK, self._state

    def try_acquire_primary_retry(self) -> str | None:
        """Cho phép thử lại `primary` 1 lần sau khi fallback dính CJK nếu `HALF-OPEN` rảnh hoặc đã `CLOSED`."""
        if not self.enabled:
            return None
        with self._lock:
            self._refresh_locked(self._now())
            if self._state == STATE_CLOSED:
                return _MODE_CLOSED
            if self._state == STATE_HALF_OPEN and not self._probe_in_flight:
                self._probe_in_flight = True
                return _MODE_PROBE
            return None

    def record_success(self, is_probe: bool) -> None:
        if not self.enabled:
            return
        closed_from_probe = False
        with self._lock:
            if is_probe:
                closed_from_probe = self._state != STATE_CLOSED
                self._state = STATE_CLOSED
                self._failures = 0
                self._opened_at = None
                self._probe_in_flight = False
            elif self._state == STATE_CLOSED:
                self._failures = 0
        if closed_from_probe:
            logger.warning("openai_cb_closed")

    def record_failure(self, is_probe: bool) -> bool:
        """Ghi nhận 1 lỗi hạ tầng. Trả `True` nếu mạch đang/vừa chuyển sang `OPEN`."""
        if not self.enabled:
            return False
        transitioned = False
        failures_now = 0
        is_open = False
        with self._lock:
            now = self._now()
            if is_probe:
                self._probe_in_flight = False
                if self._state == STATE_HALF_OPEN:
                    self._state = STATE_OPEN
                    self._failures += 1
                    self._opened_at = now
                    transitioned = True
                    failures_now = self._failures
                    is_open = True
                elif self._state == STATE_OPEN:
                    is_open = True
            elif self._state == STATE_CLOSED:
                self._failures += 1
                failures_now = self._failures
                if self._failures >= self._failure_threshold:
                    self._state = STATE_OPEN
                    self._opened_at = now
                    transitioned = True
                    is_open = True
            elif self._state == STATE_OPEN:
                is_open = True
        if transitioned:
            logger.warning("openai_cb_open failures=%d probe=%s", failures_now, is_probe)
        return is_open

    def release_probe(self) -> None:
        """Trả slot probe khi lượt `HALF-OPEN` bị hủy hoặc gặp lỗi không phải hạ tầng (tránh khóa chết)."""
        with self._lock:
            self._probe_in_flight = False

    def record_fallback_call(self) -> int:
        with self._lock:
            self._fallback_calls += 1
            return self._fallback_calls

    def snapshot(self, *, fallback_configured: bool) -> dict[str, Any]:
        with self._lock:
            self._refresh_locked(self._now())
            return {
                "state": self._state,
                "failures": self._failures,
                "opened_at": self._opened_at,
                "fallback_configured": fallback_configured,
                "fallback_calls": self._fallback_calls,
            }


def _chuan_hoa_model_settings_fallback(settings: ModelSettings) -> ModelSettings:
    """Bỏ 3 khoá OpenAI 0/16 endpoint OpenRouter khai báo và ép `provider` routing an toàn (không mutate bản gốc)."""
    extra_args: dict[str, Any] | None = None
    if settings.extra_args:
        cleaned = {k: v for k, v in settings.extra_args.items() if k not in _FALLBACK_STRIP_EXTRA_ARGS}
        extra_args = cleaned or None
    extra_body = (
        {k: v for k, v in settings.extra_body.items() if k not in _FALLBACK_STRIP_EXTRA_ARGS}
        if isinstance(settings.extra_body, Mapping)
        else {}
    )
    raw_provider = extra_body.get("provider")
    provider = dict(raw_provider) if isinstance(raw_provider, Mapping) else {}
    provider.update(_OPENROUTER_PROVIDER_DEFAULTS)
    extra_body["provider"] = provider
    return dataclasses.replace(
        settings, store=None, parallel_tool_calls=None, extra_args=extra_args, extra_body=extra_body
    )


def _chuan_hoa_tham_so_fallback(
    args: tuple[Any, ...], kwargs: dict[str, Any]
) -> tuple[tuple[Any, ...], dict[str, Any]]:
    if "model_settings" in kwargs:
        ms = kwargs["model_settings"]
        if isinstance(ms, ModelSettings):
            return args, {**kwargs, "model_settings": _chuan_hoa_model_settings_fallback(ms)}
        return args, kwargs
    if len(args) > _MODEL_SETTINGS_ARG_INDEX and isinstance(args[_MODEL_SETTINGS_ARG_INDEX], ModelSettings):
        new_args = list(args)
        new_args[_MODEL_SETTINGS_ARG_INDEX] = _chuan_hoa_model_settings_fallback(args[_MODEL_SETTINGS_ARG_INDEX])
        return tuple(new_args), kwargs
    return args, kwargs


class OpenAIGoiLaiModel(OpenAIResponsesModel):
    def __init__(
        self,
        model: Any,
        openai_client: Any,
        *,
        model_is_explicit: bool = True,
        cb_enabled: bool = False,
        failure_threshold: int = DEFAULT_FAILURE_THRESHOLD,
        recovery_timeout: float = DEFAULT_RECOVERY_TIMEOUT_S,
        fallback_model: Any = None,
        cjk_min_count: int = DEFAULT_CJK_MIN_COUNT,
        clock: Callable[[], float] | None = None,
    ) -> None:
        _validate_positive_int("failure_threshold", failure_threshold)
        _validate_positive_float("recovery_timeout", recovery_timeout)
        _validate_positive_int("cjk_min_count", cjk_min_count)
        super().__init__(model=model, openai_client=openai_client, model_is_explicit=model_is_explicit)
        self._fallback_model = fallback_model
        self._cjk_min_count = cjk_min_count
        self._breaker = _CircuitBreaker(
            enabled=bool(cb_enabled),
            failure_threshold=failure_threshold,
            recovery_timeout=recovery_timeout,
            clock=clock,
        )

    def circuit_state(self) -> dict[str, Any]:
        """Snapshot trạng thái circuit breaker (không chứa secret hay PII)."""
        return self._breaker.snapshot(fallback_configured=self._fallback_model is not None)

    def _reject_open(self, state_label: str) -> CircuitBreakerOpenError:
        logger.warning("openai_cb_reject state=%s", state_label)
        return CircuitBreakerOpenError("Circuit breaker is open and no fallback model is configured")

    async def _get_primary_raw(self, args: tuple[Any, ...], kwargs: dict[str, Any], *, allow_retry: bool) -> Any:
        try:
            return await super().get_response(*args, **kwargs)
        except Exception as exc:
            if not allow_retry or not goi_lai_duoc(exc):
                _ghi("openai_loi", exc)
                raise
            _ghi("openai_goi_lai", exc)
            await _cho_goi_lai()
        try:
            return await super().get_response(*args, **kwargs)
        except Exception as exc:
            _ghi("openai_loi", exc)
            raise

    async def _get_primary_checked(
        self,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
        *,
        is_probe: bool,
        allow_retry: bool,
        allow_fallback: bool,
    ) -> Any:
        settled = False
        opened = False
        try:
            resp = await self._get_primary_raw(args, kwargs, allow_retry=allow_retry)
            self._breaker.record_success(is_probe)
            settled = True
            return resp
        except asyncio.CancelledError:
            if self._breaker.enabled and _call_timed_out():
                self._breaker.record_failure(is_probe)
                settled = True
            raise
        except Exception as exc:
            if self._breaker.enabled and la_loi_ha_tang(exc):
                opened = self._breaker.record_failure(is_probe)
                settled = True
            if not (allow_fallback and opened and self._fallback_model is not None):
                raise
        finally:
            if is_probe and not settled:
                self._breaker.release_probe()
        return await self._get_via_fallback(args, kwargs, state_label=STATE_OPEN)

    async def _call_fallback_get(self, args: tuple[Any, ...], kwargs: dict[str, Any], *, state_label: str) -> Any:
        calls = self._breaker.record_fallback_call()
        logger.warning("openai_cb_fallback state=%s fallback_calls=%d", state_label, calls)
        fb_args, fb_kwargs = _chuan_hoa_tham_so_fallback(args, kwargs)
        try:
            resp = await self._fallback_model.get_response(*fb_args, **fb_kwargs)
        except Exception as exc:
            _ghi("openai_cb_fallback_loi", exc)
            raise
        cjk_count, total_chars = dem_cjk(_trich_chu_phan_hoi(resp))
        _kiem_cjk_hoac_nem(cjk_count, total_chars, self._cjk_min_count)
        return resp

    async def _get_via_fallback(self, args: tuple[Any, ...], kwargs: dict[str, Any], *, state_label: str) -> Any:
        try:
            return await self._call_fallback_get(args, kwargs, state_label=state_label)
        except CJKGuardError:
            retry_mode = self._breaker.try_acquire_primary_retry()
            if retry_mode is None:
                raise
            return await self._get_primary_checked(
                args, kwargs, is_probe=retry_mode == _MODE_PROBE, allow_retry=False, allow_fallback=False
            )

    async def get_response(self, *args: Any, **kwargs: Any) -> Any:
        mode, state_label = self._breaker.before_call()
        if mode == _MODE_FALLBACK:
            if self._fallback_model is None:
                raise self._reject_open(state_label)
            return await self._get_via_fallback(args, kwargs, state_label=state_label)
        is_probe = mode == _MODE_PROBE
        return await self._get_primary_checked(
            args, kwargs, is_probe=is_probe, allow_retry=not is_probe, allow_fallback=True
        )

    async def _stream_primary_raw(self, args: tuple[Any, ...], kwargs: dict[str, Any], *, allow_retry: bool):
        da_phat = False
        try:
            async with contextlib.aclosing(super().stream_response(*args, **kwargs)) as inner:
                async for su_kien in inner:
                    da_phat = True
                    yield su_kien
            return
        except Exception as exc:
            if da_phat or not allow_retry or not goi_lai_duoc(exc):
                _ghi("openai_loi", exc)
                raise
            _ghi("openai_goi_lai", exc)
            await _cho_goi_lai()
        try:
            async with contextlib.aclosing(super().stream_response(*args, **kwargs)) as inner:
                async for su_kien in inner:
                    yield su_kien
        except Exception as exc:
            _ghi("openai_loi", exc)
            raise

    async def _doc_fallback_stream(
        self, args: tuple[Any, ...], kwargs: dict[str, Any], *, state_label: str
    ) -> list[Any]:
        """Đệm trọn stream từ fallback trước khi phát để không lọt chữ CJK ra người dùng."""
        calls = self._breaker.record_fallback_call()
        logger.warning("openai_cb_fallback state=%s fallback_calls=%d", state_label, calls)
        buffered: list[Any] = []
        cjk_count = 0
        total_chars = 0
        completed_resp = None
        fb_args, fb_kwargs = _chuan_hoa_tham_so_fallback(args, kwargs)
        try:
            async with contextlib.aclosing(self._fallback_model.stream_response(*fb_args, **fb_kwargs)) as inner:
                async for su_kien in inner:
                    buffered.append(su_kien)
                    delta = _trich_chu_su_kien_delta(su_kien)
                    if delta:
                        c_part, t_part = dem_cjk(delta)
                        cjk_count += c_part
                        total_chars += t_part
                        _kiem_cjk_hoac_nem(cjk_count, total_chars, self._cjk_min_count)
                    elif _field(su_kien, "type") == "response.completed":
                        completed_resp = _field(su_kien, "response")
        except CJKGuardError:
            raise
        except Exception as exc:
            _ghi("openai_cb_fallback_loi", exc)
            raise
        if completed_resp is not None:
            c_all, t_all = dem_cjk(_trich_chu_phan_hoi(completed_resp))
            _kiem_cjk_hoac_nem(max(cjk_count, c_all), max(total_chars, t_all), self._cjk_min_count)
        return buffered

    async def _stream_primary_checked(
        self,
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
        *,
        is_probe: bool,
        allow_retry: bool,
        allow_fallback: bool,
    ):
        da_phat = False
        settled = False
        opened = False
        try:
            async with contextlib.aclosing(self._stream_primary_raw(args, kwargs, allow_retry=allow_retry)) as inner:
                async for su_kien in inner:
                    da_phat = True
                    yield su_kien
            self._breaker.record_success(is_probe)
            settled = True
            return
        except asyncio.CancelledError:
            if self._breaker.enabled and _call_timed_out():
                self._breaker.record_failure(is_probe)
                settled = True
            raise
        except Exception as exc:
            if self._breaker.enabled and la_loi_ha_tang(exc):
                opened = self._breaker.record_failure(is_probe)
                settled = True
            if not (allow_fallback and opened and not da_phat and self._fallback_model is not None):
                raise
        finally:
            if is_probe and not settled:
                self._breaker.release_probe()
        async with contextlib.aclosing(self._stream_via_fallback(args, kwargs, state_label=STATE_OPEN)) as fb_stream:
            async for su_kien in fb_stream:
                yield su_kien

    async def _stream_via_fallback(self, args: tuple[Any, ...], kwargs: dict[str, Any], *, state_label: str):
        try:
            buffered = await self._doc_fallback_stream(args, kwargs, state_label=state_label)
        except CJKGuardError:
            retry_mode = self._breaker.try_acquire_primary_retry()
            if retry_mode is None:
                raise
            retry_stream = self._stream_primary_checked(
                args, kwargs, is_probe=retry_mode == _MODE_PROBE, allow_retry=False, allow_fallback=False
            )
            async with contextlib.aclosing(retry_stream) as inner:
                async for su_kien in inner:
                    yield su_kien
            return
        for su_kien in buffered:
            yield su_kien

    async def stream_response(self, *args: Any, **kwargs: Any):
        mode, state_label = self._breaker.before_call()
        if mode == _MODE_FALLBACK:
            if self._fallback_model is None:
                raise self._reject_open(state_label)
            async with contextlib.aclosing(self._stream_via_fallback(args, kwargs, state_label=state_label)) as inner:
                async for su_kien in inner:
                    yield su_kien
            return
        is_probe = mode == _MODE_PROBE
        primary = self._stream_primary_checked(
            args, kwargs, is_probe=is_probe, allow_retry=not is_probe, allow_fallback=True
        )
        async with contextlib.aclosing(primary) as inner:
            async for su_kien in inner:
                yield su_kien
