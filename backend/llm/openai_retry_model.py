"""Lớp mỏng quanh model OpenAI của SDK cho `provider: openai`: log mã lỗi & retry 1 lần khi 5xx/429/lỗi kết nối."""
import asyncio
import contextlib
import logging
import random

from agents import OpenAIResponsesModel
from openai import APIConnectionError, APIStatusError, APITimeoutError, RateLimitError

logger = logging.getLogger("llm.full_corpus")
RETRY_BACKOFF_MIN_S = 0.5
RETRY_BACKOFF_MAX_S = 1.2


_NON_RETRYABLE_429_CODES = frozenset({"insufficient_quota", "billing_hard_limit_reached"})


def goi_lai_duoc(exc: BaseException) -> bool:
    """5xx, 429 tạm thời hoặc lỗi kết nối. `APITimeoutError` là lớp con của `APIConnectionError` nên loại trước."""
    if isinstance(exc, APITimeoutError):
        return False
    if isinstance(exc, RateLimitError):
        return getattr(exc, "code", None) not in _NON_RETRYABLE_429_CODES
    return isinstance(exc, APIConnectionError) or (isinstance(exc, APIStatusError) and exc.status_code >= 500)


async def _cho_goi_lai() -> None:
    await asyncio.sleep(random.uniform(RETRY_BACKOFF_MIN_S, RETRY_BACKOFF_MAX_S))


def _ghi(nhan: str, exc: BaseException) -> None:
    logger.warning("%s loai=%s status=%s", nhan, type(exc).__name__, getattr(exc, "status_code", None))


class OpenAIGoiLaiModel(OpenAIResponsesModel):
    async def get_response(self, *args, **kwargs):
        try:
            return await super().get_response(*args, **kwargs)
        except Exception as exc:
            if not goi_lai_duoc(exc):
                _ghi("openai_loi", exc)
                raise
            _ghi("openai_goi_lai", exc)
            await _cho_goi_lai()
        try:
            return await super().get_response(*args, **kwargs)
        except Exception as exc:
            _ghi("openai_loi", exc)
            raise

    async def stream_response(self, *args, **kwargs):
        da_phat = False
        try:
            async with contextlib.aclosing(super().stream_response(*args, **kwargs)) as inner:
                async for su_kien in inner:
                    da_phat = True
                    yield su_kien
            return
        except Exception as exc:
            if da_phat or not goi_lai_duoc(exc):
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
