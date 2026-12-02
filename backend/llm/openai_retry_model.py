"""Lớp mỏng quanh model OpenAI của SDK cho `provider: openai`: log mã lỗi & retry 1 lần khi 5xx/lỗi kết nối."""
import contextlib
import logging

from agents import OpenAIResponsesModel
from openai import APIConnectionError, APIStatusError, APITimeoutError

logger = logging.getLogger("llm.full_corpus")


def goi_lai_duoc(exc: BaseException) -> bool:
    """5xx hoặc lỗi kết nối. `APITimeoutError` là lớp con của `APIConnectionError` nên loại trước."""
    if isinstance(exc, APITimeoutError):
        return False
    return isinstance(exc, APIConnectionError) or (isinstance(exc, APIStatusError) and exc.status_code >= 500)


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
        try:
            async with contextlib.aclosing(super().stream_response(*args, **kwargs)) as inner:
                async for su_kien in inner:
                    yield su_kien
        except Exception as exc:
            _ghi("openai_loi", exc)
            raise
