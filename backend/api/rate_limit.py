"""In-memory daily rate limiting per client IP and total server budget.

Enabled by env vars `HUE_LUOT_MOI_NGAY` and/or `HUE_LUOT_TONG_MOI_NGAY`.
When enabled, GET `/api/lich/pptx` downloads are also capped per IP/day.
Client IP is taken from `scope["client"]` (behind proxy, run uvicorn with `--proxy-headers`).
"""
import logging
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi.responses import JSONResponse

logger = logging.getLogger("api")

DAILY_LIMIT_PER_IP_ENV = "HUE_LUOT_MOI_NGAY"
TOTAL_DAILY_LIMIT_ENV = "HUE_LUOT_TONG_MOI_NGAY"

# Weighted model-call units per route path (prevents cost amplification on multi-call endpoints).
ROUTE_WEIGHTS: dict[str, int] = {
    "/api/chat": 1,
    "/api/chat/stream": 1,
    "/api/anh/ung_vien": 1,
    "/api/so_tay": 10,
    "/api/ho_so": 8,
    "/api/lich/pptx": 3,
}
RATE_LIMITED_PATHS = frozenset(ROUTE_WEIGHTS)
FILE_DOWNLOAD_PATH = "/api/lich/pptx"
MAX_FILE_DOWNLOADS_PER_DAY = 30
RATE_LIMIT_MESSAGE = "Bạn đã dùng hết số lượt hỏi hôm nay. Vui lòng quay lại vào ngày mai."
TOTAL_RATE_LIMIT_MESSAGE = "Hôm nay trợ lý đã nhận đủ số lượt hỏi cho phép. Vui lòng quay lại vào ngày mai."
FILE_DOWNLOAD_LIMIT_MESSAGE = "Bạn đã tải file quá số lần cho phép hôm nay. Vui lòng quay lại vào ngày mai."
_VIETNAM_TZ = ZoneInfo("Asia/Ho_Chi_Minh")


def limit_from_env(env_name: str = DAILY_LIMIT_PER_IP_ENV) -> int:
    """Read a non-negative integer daily cap from an environment variable (0 = disabled)."""
    try:
        return max(int(os.getenv(env_name, "0").strip() or 0), 0)
    except ValueError:
        return 0


class DailyRateLimiter:
    """In-memory per-IP and total daily quota tracker resetting at Vietnam midnight."""

    def __init__(self, per_ip_limit: int, total_limit: int = 0):
        self.per_ip_limit = per_ip_limit
        self.total_limit = total_limit
        self._current_day = None
        self._counts: dict[str, int] = {}
        self._total_count = 0

    def check(self, ip: str, today=None, file_download: bool = False, weight: int = 1) -> str | None:
        """Consume `weight` units for `ip`; return Vietnamese error message if capped, else None."""
        if not file_download and weight < 1:
            raise ValueError("weight must be >= 1")
        today = today or datetime.now(_VIETNAM_TZ).date()
        if today != self._current_day:
            self._current_day, self._counts, self._total_count = today, {}, 0
        step = 1 if file_download else weight
        key = f"file|{ip}" if file_download else ip
        cap = MAX_FILE_DOWNLOADS_PER_DAY if file_download else self.per_ip_limit
        if cap and self._counts.get(key, 0) + step > cap:
            return FILE_DOWNLOAD_LIMIT_MESSAGE if file_download else RATE_LIMIT_MESSAGE
        if not file_download and self.total_limit and self._total_count + step > self.total_limit:
            return TOTAL_RATE_LIMIT_MESSAGE
        self._counts[key] = self._counts.get(key, 0) + step
        if not file_download:
            self._total_count += step
        return None

    def allow(self, ip: str, today=None, weight: int = 1) -> bool:
        """Return True if `ip` has enough remaining quota for `weight` units."""
        return self.check(ip, today, weight=weight) is None


class RateLimitMiddleware:
    """Pure ASGI middleware (avoids BaseHTTPMiddleware buffering SSE streams)."""

    def __init__(self, app, limiter: DailyRateLimiter):
        self.app = app
        self.limiter = limiter

    def _request_weight(self, scope: dict) -> tuple[bool, int | None]:
        method, path = scope["method"], scope["path"]
        file_download = method == "GET" and path == FILE_DOWNLOAD_PATH
        weight = ROUTE_WEIGHTS.get(path) if method == "POST" else None
        if method == "POST" and path == FILE_DOWNLOAD_PATH:
            flags = getattr(getattr(scope.get("app"), "state", None), "assistant_flags", None)
            if flags is not None and (
                not getattr(flags, "slide_designer", False)
                or not bool((getattr(flags, "slide_designer_cfg", None) or {}).get("use_llm", False))
            ):
                weight = None
        return file_download, weight

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            file_download, weight = self._request_weight(scope)
            if file_download or weight is not None:
                client_ip = (scope.get("client") or ("unknown", 0))[0]
                message = self.limiter.check(client_ip, file_download=file_download, weight=weight or 1)
                if message:
                    logger.warning("Rate limited: %s", scope["path"])
                    resp = JSONResponse(
                        status_code=429,
                        content={"error": {"code": "rate_limited", "message": message}},
                    )
                    await resp(scope, receive, send)
                    return
        await self.app(scope, receive, send)
