"""In-memory daily rate limiting per client IP and total server budget.

Enabled by env vars `HUE_LUOT_MOI_NGAY` and/or `HUE_LUOT_TONG_MOI_NGAY`.
When enabled, GET `/api/lich/pptx`, `/api/so_tay/docx`, `/api/ho_so/docx` downloads are also capped per IP/day.
POST `/api/bao_sai` and `/api/feedback` always carry a per-IP daily anti-spam cap.
Client IP is taken from `scope["client"]` (behind proxy, run uvicorn with `--proxy-headers`).
"""
import json
import logging
import math
import os
import threading
import time
from collections import OrderedDict, deque
from datetime import datetime, timedelta
from urllib.parse import parse_qs
from zoneinfo import ZoneInfo

from core.prompt_messages import sanitize_user_query
from fastapi.responses import JSONResponse

from api.routes.profiles import is_complete_profile_json

logger = logging.getLogger("api")

DAILY_LIMIT_PER_IP_ENV = "HUE_LUOT_MOI_NGAY"
TOTAL_DAILY_LIMIT_ENV = "HUE_LUOT_TONG_MOI_NGAY"
MINUTE_LIMIT_PER_IP_ENV = "HUE_LUOT_MOI_PHUT"
DEFAULT_MINUTE_LIMIT_PER_IP = 15
MINUTE_WINDOW_SECONDS = 60.0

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
FEEDBACK_PATHS = frozenset({"/api/bao_sai", "/api/feedback"})
MAX_FILE_DOWNLOADS_PER_DAY = 30
MAX_FEEDBACK_PER_DAY = 10
MAX_TRACKED_IPS = 20_000
_MAX_INSPECT_BODY_BYTES = 4096
_CONVERSATION_COOKIE_NAME = "conversation_id"
RATE_LIMIT_MESSAGE = "Bạn đã dùng hết số lượt hỏi hôm nay. Vui lòng quay lại vào ngày mai."
MINUTE_RATE_LIMIT_MESSAGE = "Bạn đang gửi quá nhiều câu hỏi trong 1 phút. Vui lòng chờ một lát rồi thử lại."
TOTAL_RATE_LIMIT_MESSAGE = "Hôm nay trợ lý đã nhận đủ số lượt hỏi cho phép. Vui lòng quay lại vào ngày mai."
FILE_DOWNLOAD_LIMIT_MESSAGE = "Bạn đã tải file quá số lần cho phép hôm nay. Vui lòng quay lại vào ngày mai."
FEEDBACK_LIMIT_MESSAGE = "Bạn đã gửi quá nhiều phản hồi hôm nay. Vui lòng thử lại vào ngày mai."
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


def minute_limit_from_env(
    env_name: str = MINUTE_LIMIT_PER_IP_ENV,
    *,
    default: int = DEFAULT_MINUTE_LIMIT_PER_IP,
) -> int:
    """Read per-IP per-minute sliding-window cap (defaults to 15; set `0` to disable)."""
    raw = os.getenv(env_name)
    if raw is None or not raw.strip():
        return max(0, int(default))
    try:
        return max(int(raw.strip()), 0)
    except ValueError:
        return max(0, int(default))


def _is_slide_cache_hit(state, scope: dict, payload: object) -> bool:
    store = getattr(state, "conversations", None)
    if store is None or not hasattr(store, "get_slide_cache"):
        return False
    cid = _cookie_value(scope.get("headers") or [], _CONVERSATION_COOKIE_NAME)
    if not cid:
        return False
    if hasattr(store, "has_any_slide_cache") and not store.has_any_slide_cache(cid):
        return False
    if hasattr(store, "get_itinerary_and_rev"):
        saved, current_rev = store.get_itinerary_and_rev(cid)
    else:
        saved = store.get_itinerary(cid)
        current_rev = store.get_itinerary_rev(cid) if hasattr(store, "get_itinerary_rev") else None
    if saved is None:
        return False
    qs = parse_qs((scope.get("query_string") or b"").decode("latin-1"))
    qs_rev = (qs.get("rev") or [None])[0]
    raw_theme = payload.get("theme_id") if isinstance(payload, dict) else None
    theme_id = raw_theme if isinstance(raw_theme, str) else None
    body_rev = str(payload["rev"]) if isinstance(payload, dict) and payload.get("rev") is not None else None
    effective_rev = body_rev if body_rev is not None else qs_rev
    if effective_rev and current_rev and effective_rev != current_rev:
        return False
    from api.canonical_itinerary import normalize_itinerary
    from api.docx_export import DEFAULT_ASSETS_DIR
    from api.pptx_catalog import ALLOWED_THEMES, chon_theme_mac_dinh
    from api.route_deps import build_saved_itinerary, get_flags

    flags = get_flags(state)
    if getattr(flags, "bang_lich_v2", None) is None:
        return False
    itinerary, descriptions = build_saved_itinerary(saved, flags)
    canonical = normalize_itinerary(
        itinerary,
        descriptions,
        safety_notice=saved.get("an_toan"),
        assets_dir=DEFAULT_ASSETS_DIR,
    )
    theme = theme_id if theme_id in ALLOWED_THEMES else chon_theme_mac_dinh(canonical.get("tham_so"))
    return store.get_slide_cache(cid, canonical["itinerary_hash"], theme) is not None


def _is_answer_cache_hit(state, scope: dict, payload: object) -> bool:
    cache_store = getattr(state, "cache_tra_loi", None)
    if cache_store is None or not isinstance(payload, dict):
        return False
    if (
        payload.get("truong") is not None
        or payload.get("form_fields") is not None
        or payload.get("bieu_mau")
        or payload.get("from_form")
        or payload.get("sua_chon") is not None
        or payload.get("edit_choice") is not None
    ):
        return False
    raw_query = payload.get("query")
    if not isinstance(raw_query, str):
        return False
    clean_query = sanitize_user_query(raw_query)
    if not clean_query:
        return False
    store = getattr(state, "conversations", None)
    if store is not None:
        cid = _cookie_value(scope.get("headers") or [], _CONVERSATION_COOKIE_NAME)
        if cid:
            if store.history(cid) or store.get_itinerary(cid) is not None:
                return False
            has_draft = getattr(store, "has_planning_draft", None)
            if callable(has_draft) and has_draft(cid):
                return False
    flags = getattr(state, "assistant_flags", None)
    if flags is not None and getattr(flags, "lap_lich_tu_do", False):
        from llm.freeform_planning import co_the_lap_lich

        if co_the_lap_lich(clean_query, co_lich_cu=False):
            return False
    return cache_store.get(clean_query) is not None


class DailyRateLimiter:
    """In-memory per-IP daily, total daily, and per-minute sliding-window quota tracker."""

    def __init__(
        self,
        per_ip_limit: int,
        total_limit: int = 0,
        *,
        per_minute_limit: int = 0,
        max_tracked_ips: int = MAX_TRACKED_IPS,
        clock=time.monotonic,
    ):
        self.per_ip_limit = per_ip_limit
        self.total_limit = total_limit
        self.per_minute_limit = max(0, int(per_minute_limit))
        self.max_tracked_ips = max_tracked_ips
        self._clock = clock
        self._lock = threading.Lock()
        self._current_day = None
        self._counts: OrderedDict[str, int] = OrderedDict()
        self._file_counts: OrderedDict[str, int] = OrderedDict()
        self._feedback_counts: OrderedDict[str, int] = OrderedDict()
        self._minute_hits: OrderedDict[str, deque[float]] = OrderedDict()
        self._total_count = 0
        self._blocked_429_today = 0
        self._blocked_429_minute_today = 0

    def blocked_429_today(self, today=None) -> int:
        """Return total HTTP 429 blocks recorded on the current Vietnam date."""
        day = today or datetime.now(_VIETNAM_TZ).date()
        with self._lock:
            return self._blocked_429_today if day == self._current_day else 0

    def blocked_429_minute_today(self, today=None) -> int:
        """Return HTTP 429 blocks caused by the per-minute sliding window today."""
        day = today or datetime.now(_VIETNAM_TZ).date()
        with self._lock:
            return self._blocked_429_minute_today if day == self._current_day else 0

    def snapshot(self, today=None) -> dict[str, int]:
        day = today or datetime.now(_VIETNAM_TZ).date()
        with self._lock:
            same_day = day == self._current_day
            return {
                "limit_per_minute": self.per_minute_limit,
                "limit_per_day": self.per_ip_limit,
                "total_limit_per_day": self.total_limit,
                "blocked_429_minute": self._blocked_429_minute_today if same_day else 0,
                "blocked_429_today": self._blocked_429_today if same_day else 0,
            }

    def check_with_retry(
        self,
        ip: str,
        today=None,
        file_download: bool = False,
        weight: int = 1,
        *,
        feedback: bool = False,
    ) -> tuple[str | None, int | None]:
        """Consume quota for `ip`; return `(message, retry_after_s)` if capped, else `(None, None)`."""
        if not file_download and not feedback and weight < 1:
            raise ValueError("weight must be >= 1")
        today = today or datetime.now(_VIETNAM_TZ).date()
        with self._lock:
            if today != self._current_day:
                self._current_day = today
                self._counts = OrderedDict()
                self._file_counts = OrderedDict()
                self._feedback_counts = OrderedDict()
                self._total_count = 0
                self._blocked_429_today = 0
                self._blocked_429_minute_today = 0

            if feedback:
                bucket, cap, step, limit_msg = (
                    self._feedback_counts,
                    MAX_FEEDBACK_PER_DAY,
                    1,
                    FEEDBACK_LIMIT_MESSAGE,
                )
            elif file_download:
                bucket, cap, step, limit_msg = (
                    self._file_counts,
                    MAX_FILE_DOWNLOADS_PER_DAY,
                    1,
                    FILE_DOWNLOAD_LIMIT_MESSAGE,
                )
            else:
                bucket, cap, step, limit_msg = self._counts, self.per_ip_limit, weight, RATE_LIMIT_MESSAGE

            current = bucket.get(ip, 0)
            if cap and current + step > cap:
                if ip in bucket:
                    bucket.move_to_end(ip)
                self._blocked_429_today += 1
                return limit_msg, _seconds_until_vn_midnight()
            if not file_download and not feedback and self.total_limit and self._total_count + step > self.total_limit:
                self._blocked_429_today += 1
                return TOTAL_RATE_LIMIT_MESSAGE, _seconds_until_vn_midnight()

            # Sliding-window per-minute cap for model routes (`not file_download and not feedback`).
            if not file_download and not feedback and self.per_minute_limit > 0:
                now_mono = self._clock()
                cutoff = now_mono - MINUTE_WINDOW_SECONDS
                hits = self._minute_hits.get(ip)
                if hits is None:
                    hits = deque()
                    self._minute_hits[ip] = hits
                else:
                    while hits and hits[0] <= cutoff:
                        hits.popleft()
                self._minute_hits.move_to_end(ip)
                if len(hits) >= self.per_minute_limit:
                    retry_s = max(1, min(60, int(math.ceil(MINUTE_WINDOW_SECONDS - (now_mono - hits[0])))))
                    self._blocked_429_minute_today += 1
                    self._blocked_429_today += 1
                    return MINUTE_RATE_LIMIT_MESSAGE, retry_s
                hits.append(now_mono)
                while len(self._minute_hits) > self.max_tracked_ips:
                    self._minute_hits.popitem(last=False)

            bucket[ip] = current + step
            bucket.move_to_end(ip)
            while len(bucket) > self.max_tracked_ips:
                bucket.popitem(last=False)
            if not file_download and not feedback:
                self._total_count += step
            return None, None

    def check(
        self,
        ip: str,
        today=None,
        file_download: bool = False,
        weight: int = 1,
        *,
        feedback: bool = False,
    ) -> str | None:
        """Consume `weight` units for `ip`; return Vietnamese error message if capped, else None."""
        message, _ = self.check_with_retry(ip, today, file_download=file_download, weight=weight, feedback=feedback)
        return message

    def allow(self, ip: str, today=None, weight: int = 1) -> bool:
        """Return True if `ip` has enough remaining quota for `weight` units."""
        return self.check(ip, today, weight=weight) is None


class RateLimitMiddleware:
    """Pure ASGI middleware (avoids BaseHTTPMiddleware buffering SSE streams)."""

    def __init__(self, app, limiter: DailyRateLimiter):
        self.app = app
        self.limiter = limiter

    def _request_weight(self, scope: dict) -> tuple[bool, bool, int | None]:
        method, path = scope["method"], scope["path"]
        is_feedback = method == "POST" and path in FEEDBACK_PATHS
        has_daily_caps = bool(self.limiter.per_ip_limit or self.limiter.total_limit)
        has_model_caps = has_daily_caps or bool(self.limiter.per_minute_limit)
        file_download = has_daily_caps and method == "GET" and path in FILE_DOWNLOAD_PATHS
        weight = ROUTE_WEIGHTS.get(path) if (has_model_caps and method == "POST") else None
        if method == "POST" and path == FILE_DOWNLOAD_PATH:
            flags = getattr(getattr(scope.get("app"), "state", None), "assistant_flags", None)
            if flags is not None and (
                not getattr(flags, "slide_designer", False)
                or not bool((getattr(flags, "slide_designer_cfg", None) or {}).get("use_llm", False))
            ):
                weight = None
        return file_download, is_feedback, weight

    @staticmethod
    async def _parse_json_body(receive) -> tuple[object, object]:
        body_bytes, replay_receive = await _read_body_prefix(receive)
        if not body_bytes:
            return None, replay_receive
        try:
            return json.loads(body_bytes), replay_receive
        except (ValueError, UnicodeDecodeError):
            return None, replay_receive

    @staticmethod
    def _is_handbook_zero_cost(state, scope: dict) -> bool:
        store = getattr(state, "conversations", None)
        if store is None:
            return False
        cid = _cookie_value(scope.get("headers") or [], _CONVERSATION_COOKIE_NAME)
        if not cid:
            return True
        if hasattr(store, "get_itinerary_and_rev"):
            saved, current_rev = store.get_itinerary_and_rev(cid)
        else:
            saved = store.get_itinerary(cid)
            current_rev = store.get_itinerary_rev(cid) if hasattr(store, "get_itinerary_rev") else None
        if saved is None or not current_rev:
            return True
        qs = parse_qs((scope.get("query_string") or b"").decode("latin-1"))
        req_rev = (qs.get("rev") or [None])[0]
        if req_rev and req_rev != current_rev:
            return True
        cached = store.get_handbook_cache(cid, current_rev) if hasattr(store, "get_handbook_cache") else None
        return cached is not None and all(sec.get("trang_thai") != "loi" for sec in (cached.get("muc") or ()))

    async def _is_profile_cache_hit(self, state, receive) -> tuple[bool, object]:
        profile_cache = getattr(state, "ho_so_dem", None) or {}
        profile_json_cache = getattr(state, "ho_so_dem_json", None) or {}
        if not profile_cache and not profile_json_cache:
            return False, receive
        payload, replay_receive = await self._parse_json_body(receive)
        if isinstance(payload, dict):
            code = payload.get("ma")
            if code is None:
                code = payload.get("topic_code")
            if isinstance(code, str):
                clean_code = code.strip()
                if clean_code in profile_cache or is_complete_profile_json(profile_json_cache.get(clean_code)):
                    return True, replay_receive
        return False, replay_receive

    async def _is_zero_cost_cache_hit(self, scope: dict, receive) -> tuple[bool, object]:
        method, path = scope["method"], scope["path"]
        state = getattr(scope.get("app"), "state", None)
        if method != "POST" or state is None:
            return False, receive
        if path == "/api/ho_so":
            return await self._is_profile_cache_hit(state, receive)
        if path == "/api/so_tay":
            return self._is_handbook_zero_cost(state, scope), receive
        if path == FILE_DOWNLOAD_PATH:
            store = getattr(state, "conversations", None)
            if store is None:
                return False, receive
            cid = _cookie_value(scope.get("headers") or [], _CONVERSATION_COOKIE_NAME)
            if not cid or (hasattr(store, "has_any_slide_cache") and not store.has_any_slide_cache(cid)):
                return False, receive
            payload, replay_receive = await self._parse_json_body(receive)
            return _is_slide_cache_hit(state, scope, payload), replay_receive
        if path in ("/api/chat", "/api/chat/stream"):
            if getattr(state, "cache_tra_loi", None) is None:
                return False, receive
            payload, replay_receive = await self._parse_json_body(receive)
            return _is_answer_cache_hit(state, scope, payload), replay_receive
        return False, receive

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            file_download, is_feedback, weight = self._request_weight(scope)
            if weight is not None:
                cache_hit, receive = await self._is_zero_cost_cache_hit(scope, receive)
                if cache_hit:
                    weight = None
            if file_download or is_feedback or weight is not None:
                client_ip = (scope.get("client") or ("unknown", 0))[0]
                message, retry_after = self.limiter.check_with_retry(
                    client_ip,
                    file_download=file_download,
                    weight=weight or 1,
                    feedback=is_feedback,
                )
                if message:
                    logger.warning("Rate limited: %s", scope["path"])
                    resp = JSONResponse(
                        status_code=429,
                        content={"error": {"code": "rate_limited", "message": message}},
                        headers={"Retry-After": str(retry_after or _seconds_until_vn_midnight())},
                    )
                    await resp(scope, receive, send)
                    return
        await self.app(scope, receive, send)
