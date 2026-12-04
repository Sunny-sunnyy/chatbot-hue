"""In-memory daily rate limiting per client IP and total server budget.

Enabled by env vars `HUE_LUOT_MOI_NGAY` and/or `HUE_LUOT_TONG_MOI_NGAY`.
When enabled, GET `/api/lich/pptx`, `/api/so_tay/docx`, `/api/ho_so/docx` downloads are also capped per IP/day.
Client IP is taken from `scope["client"]` (behind proxy, run uvicorn with `--proxy-headers`).
"""
import json
import logging
import os
from datetime import datetime, timedelta
from urllib.parse import parse_qs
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
FILE_DOWNLOAD_PATHS = frozenset({"/api/lich/pptx", "/api/so_tay/docx", "/api/ho_so/docx"})
MAX_FILE_DOWNLOADS_PER_DAY = 30
MAX_TRACKED_IPS = 20_000
_MAX_INSPECT_BODY_BYTES = 4096
_CONVERSATION_COOKIE_NAME = "conversation_id"
RATE_LIMIT_MESSAGE = "Bạn đã dùng hết số lượt hỏi hôm nay. Vui lòng quay lại vào ngày mai."
TOTAL_RATE_LIMIT_MESSAGE = "Hôm nay trợ lý đã nhận đủ số lượt hỏi cho phép. Vui lòng quay lại vào ngày mai."
FILE_DOWNLOAD_LIMIT_MESSAGE = "Bạn đã tải file quá số lần cho phép hôm nay. Vui lòng quay lại vào ngày mai."
_VIETNAM_TZ = ZoneInfo("Asia/Ho_Chi_Minh")


def _seconds_until_vn_midnight(now: datetime | None = None) -> int:
    now = now or datetime.now(_VIETNAM_TZ)
    tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(1, int((tomorrow - now).total_seconds()))


def _cookie_value(headers: list[tuple[bytes, bytes]], name: str) -> str | None:
    prefix = f"{name}="
    for raw_key, raw_val in headers:
        if raw_key.lower() == b"cookie":
            for part in raw_val.decode("latin-1").split(";"):
                chunk = part.strip()
                if chunk.startswith(prefix):
                    return chunk[len(prefix) :]
    return None


async def _read_body_prefix(receive, limit: int = _MAX_INSPECT_BODY_BYTES):
    messages: list[dict] = []
    chunks: list[bytes] = []
    total = 0
    truncated = False
    while True:
        msg = await receive()
        messages.append(msg)
        if msg.get("type") != "http.request":
            break
        body = msg.get("body", b"")
        chunks.append(body)
        total += len(body)
        if total > limit:
            truncated = True
            break
        if not msg.get("more_body", False):
            break
    idx = 0

    async def replay_receive():
        nonlocal idx
        if idx < len(messages):
            m = messages[idx]
            idx += 1
            return m
        return await receive()

    return (None if truncated else b"".join(chunks)), replay_receive


def limit_from_env(env_name: str = DAILY_LIMIT_PER_IP_ENV) -> int:
    """Read a non-negative integer daily cap from an environment variable (0 = disabled)."""
    try:
        return max(int(os.getenv(env_name, "0").strip() or 0), 0)
    except ValueError:
        return 0


class DailyRateLimiter:
    """In-memory per-IP and total daily quota tracker resetting at Vietnam midnight."""

    def __init__(self, per_ip_limit: int, total_limit: int = 0, *, max_tracked_ips: int = MAX_TRACKED_IPS):
        self.per_ip_limit = per_ip_limit
        self.total_limit = total_limit
        self.max_tracked_ips = max_tracked_ips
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
        if key not in self._counts and len(self._counts) >= self.max_tracked_ips:
            return FILE_DOWNLOAD_LIMIT_MESSAGE if file_download else TOTAL_RATE_LIMIT_MESSAGE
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
        file_download = method == "GET" and path in FILE_DOWNLOAD_PATHS
        weight = ROUTE_WEIGHTS.get(path) if method == "POST" else None
        if method == "POST" and path == FILE_DOWNLOAD_PATH:
            flags = getattr(getattr(scope.get("app"), "state", None), "assistant_flags", None)
            if flags is not None and (
                not getattr(flags, "slide_designer", False)
                or not bool((getattr(flags, "slide_designer_cfg", None) or {}).get("use_llm", False))
            ):
                weight = None
        return file_download, weight

    async def _is_zero_cost_cache_hit(self, scope: dict, receive) -> tuple[bool, object]:
        method, path = scope["method"], scope["path"]
        state = getattr(scope.get("app"), "state", None)
        if method != "POST" or state is None:
            return False, receive
        if path == "/api/ho_so":
            profile_cache = getattr(state, "ho_so_dem", None)
            if not profile_cache:
                return False, receive
            body_bytes, replay_receive = await _read_body_prefix(receive)
            if body_bytes:
                try:
                    payload = json.loads(body_bytes)
                    code = payload.get("ma") if isinstance(payload, dict) else None
                    if isinstance(code, str) and code.strip() in profile_cache:
                        return True, replay_receive
                except (ValueError, UnicodeDecodeError):
                    pass
            return False, replay_receive
        if path == "/api/so_tay":
            store = getattr(state, "conversations", None)
            if store is None or not hasattr(store, "get_handbook_cache"):
                return False, receive
            cid = _cookie_value(scope.get("headers") or [], _CONVERSATION_COOKIE_NAME)
            if not cid:
                return False, receive
            current_rev = store.get_itinerary_rev(cid) if hasattr(store, "get_itinerary_rev") else None
            if not current_rev:
                return False, receive
            qs = parse_qs((scope.get("query_string") or b"").decode("latin-1"))
            req_rev = (qs.get("rev") or [None])[0]
            if req_rev and req_rev != current_rev:
                return False, receive
            cached = store.get_handbook_cache(cid, current_rev)
            if cached is not None and all(sec.get("trang_thai") != "loi" for sec in (cached.get("muc") or ())):
                return True, receive
        return False, receive

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            file_download, weight = self._request_weight(scope)
            if weight is not None:
                cache_hit, receive = await self._is_zero_cost_cache_hit(scope, receive)
                if cache_hit:
                    weight = None
            if file_download or weight is not None:
                client_ip = (scope.get("client") or ("unknown", 0))[0]
                message = self.limiter.check(client_ip, file_download=file_download, weight=weight or 1)
                if message:
                    logger.warning("Rate limited: %s", scope["path"])
                    resp = JSONResponse(
                        status_code=429,
                        content={"error": {"code": "rate_limited", "message": message}},
                        headers={"Retry-After": str(_seconds_until_vn_midnight())},
                    )
                    await resp(scope, receive, send)
                    return
        await self.app(scope, receive, send)
