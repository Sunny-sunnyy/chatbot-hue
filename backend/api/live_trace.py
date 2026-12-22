"""Langfuse-style Live Trace capture, RAM fallback ring-buffer (maxlen=500), and runtime telemetry.

Captures complete per-turn observability (query, answer <= 4000 chars, session_id, client_ip,
embedding metadata, retrieved/reranked docs with scores & snippets <= 280 chars, planner/web/vision,
llm_calls, tools_used, and 8 OpenInference span kinds). Persists up to 500 recent traces into
SQLite WAL (`trace_logs`) when enabled, and always keeps a bounded RAM ring-buffer fallback.
Never logs sensitive fields to application log files; fails open so chat/image routes never break.
"""
from __future__ import annotations

import copy
import hashlib
import hmac
import ipaddress
import json
import logging
import os
import re
import secrets
import threading
import time
import unicodedata
from collections import Counter, OrderedDict, defaultdict, deque
from collections.abc import Callable, Mapping
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlparse

from llm import lunar_calendar as _nl
from llm.pricing import PRICES_PER_M

logger = logging.getLogger("api")

LIVE_TRACE_RING_ENV = "HUE_LIVE_TRACE_RING"
LIVE_TRACE_SHOW_TEXT_ENV = "HUE_LIVE_TRACE_SHOW_TEXT"
LIVE_TRACE_CAPACITY = 500
LIVE_TRACE_DETAIL_CAPACITY = 300
LIVE_TRACE_TTL_MINUTES = 60
MAX_PREVIEW_CHARS = 240
MAX_ANSWER_CHARS = 4000
MAX_SNIPPET_CHARS = 280
MAX_CITED_SNIPPET_CHARS = 320
MAX_TOOL_ARGS_CHARS = 400
MAX_TOOL_OUTPUT_CHARS = 600
MAX_TOOL_OUTPUT_FULL_CHARS = 6000
MAX_RETRIEVAL_DOCS = 20

TOOL_DESCRIPTIONS: dict[str, str] = {
    "lich_san": "Tính sẵn ngày hôm nay, ngày mai và đổi ngày âm – dương lịch Việt Nam (chạy bằng code).",
    "ngay_lich": "Đổi ngày dương lịch ↔ âm lịch Việt Nam hoặc xem hôm nay theo giờ Việt Nam.",
    "tim_kho": "Tìm kiếm ngữ nghĩa và từ khóa (hybrid) trong kho 269 bài du lịch – văn hóa Huế.",
    "thoi_tiet": "Tra dự báo thời tiết Huế theo ngày (Open-Meteo, tối đa 7 ngày tới) và cảnh báo bão/lũ.",
    "khoang_cach": "Tra khoảng cách và thời gian di chuyển ước tính giữa hai địa điểm tại Huế.",
    "khoang_cach_san": "Tính sẵn khoảng cách giữa hai địa điểm được nhắc trực tiếp trong câu hỏi.",
    "gan_diem": "Tìm các quán ăn, quán cà phê hoặc điểm tham quan gần một điểm chuẩn.",
    "liet_ke_bai": "Liệt kê và lọc danh mục bài viết trong kho theo nhóm chủ đề và từ khóa.",
    "goi_y_phuong_an_mua_nang": "Gợi ý điểm tham quan trong nhà/ngoài trời thay thế khi mưa hoặc nắng gắt.",
    "so_sanh_diem_den": "So sánh 2–3 điểm tham quan về khu vực, thời lượng, không gian, bậc thang, giờ/vé.",
    "su_kien_san": "Tra sẵn các lễ hội và sự kiện ở Huế theo ngày được hỏi trong bảng dữ liệu.",
    "tra_web": "Tìm kiếm thông tin bổ sung trên web qua Serper khi kho chưa đủ dữ liệu.",
    "lich_trinh": "Xếp lịch trình tham quan Huế theo số ngày, đối tượng đi cùng và sở thích.",
    "sua_lich": "Chỉnh sửa lịch trình hiện tại theo yêu cầu đổi, thêm hoặc bớt điểm.",
    "xep_lich": "Chạy bộ giải tối ưu hóa lịch trình tham quan Huế theo ngày và cụm địa lý.",
    "tinh_ve_va_gio_tham_quan": "Tính tổng tiền vé tham quan (vé lẻ vs vé gộp) và kiểm tra giờ mở cửa/ngày nghỉ.",
    "goi_y_luu_tru": "Gợi ý khách sạn, homestay tại Huế theo khu vực, hạng sao và khoảng cách.",
    "vision_ood_onnx": "Phân loại ảnh cục bộ bằng mô hình ONNX trước khi gọi mô hình thị giác đám mây.",
    "vision_cascade": "Nhận diện ảnh địa danh/món ăn Huế qua tầng lọc cục bộ ONNX kết hợp VLM dự phòng.",
    "lam_thay": "Chặn yêu cầu đặt phòng/đặt vé hộ và hướng dẫn người dùng tự thao tác.",
    "viet_lai_het_luot": "Viết lại câu trả lời từ bằng chứng đã thu thập khi chạm trần số vòng gọi công cụ.",
    "cuu_max_turns": "Khôi phục câu trả lời ngắn gọn từ bằng chứng đã có khi hết lượt xử lý.",
    "cit_cau_viet_lai": "Viết lại câu bị lỗi trích dẫn để bảo đảm khớp nguồn tham khảo.",
    "chay_lai_khong_dap": "Chạy lại lượt khi lần đầu không tạo được câu trả lời hợp lệ.",
}

_DEFAULT_CODE_TOOLS = frozenset({
    "lich_san",
    "su_kien_san",
    "khoang_cach_san",
    "tra_web",
    "vision_ood_onnx",
    "vision_cascade",
    "lam_thay",
    "viet_lai_het_luot",
    "cuu_max_turns",
    "cit_cau_viet_lai",
    "chay_lai_khong_dap",
})

_SECRET_ARG_KEYS = frozenset({
    "api_key",
    "apikey",
    "token",
    "access_token",
    "refresh_token",
    "secret",
    "password",
    "authorization",
    "auth",
    "cookie",
    "key",
    "khoa",
})
_SECRET_VALUE_RE = re.compile(r"(?i)(?:bearer\s+[A-Za-z0-9._\-+/=]+|sk-[A-Za-z0-9_\-]{8,})")
_FALLBACK_ARG_KEYS = (
    "diem_a",
    "diem_b",
    "diem",
    "loai",
    "nhom",
    "n_cum_tu",
    "tinh_huong",
    "diem_goc",
    "buoi",
    "ngay",
    "diem_1",
    "diem_2",
    "diem_3",
    "tu_ngay",
    "den_ngay",
    "khu",
    "gan_diem",
    "hang_sao",
    "nam",
    "n_queries",
    "n_dong",
    "n_am",
    "n_diem",
)

_TRUTHY = frozenset({"1", "true", "yes", "on"})
_FALSY = frozenset({"0", "false", "no", "off"})

SPAN_KINDS = frozenset({
    "VISION_OOD",
    "ROUTER",
    "RETRIEVER",
    "RERANKER",
    "PLANNER",
    "WEB_SEARCH",
    "LLM",
    "GUARDRAIL",
})

_STAGE_KIND_TO_KEY = {
    "ROUTER": "router_ms",
    "RETRIEVER": "retriever_ms",
    "RERANKER": "reranker_ms",
    "PLANNER": "planner_ms",
    "WEB_SEARCH": "web_search_ms",
    "LLM": "llm_ms",
    "GUARDRAIL": "guardrail_ms",
}

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_CARD_RE = re.compile(r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)")
_CCCD_12_RE = re.compile(r"(?<!\d)\d{12}(?!\d)")
_VN_PHONE_RE = re.compile(r"(?<!\d)(?:\+?84[.\-\s]?|0)(?:\d[.\-\s]?){8,9}\d(?!\d)")
_CMND_9_RE = re.compile(r"(?<!\d)\d{9}(?!\d)")


def live_trace_ring_enabled() -> bool:
    """Return whether Live Trace capture is enabled (default True; opt-out via `0`/`false`)."""
    raw = os.getenv(LIVE_TRACE_RING_ENV, "").strip().lower()
    if not raw:
        return True
    if raw in _FALSY:
        return False
    return raw in _TRUTHY


def live_trace_show_text_enabled() -> bool:
    """Return whether full query/answer capture is enabled (default True per thesis demo contract)."""
    raw = os.getenv(LIVE_TRACE_SHOW_TEXT_ENV, "").strip().lower()
    if not raw:
        return True
    if raw in _FALSY:
        return False
    return raw in _TRUTHY


def extract_client_ip(request: Any) -> str:
    """Extract real client IP from `request.client.host` (plus valid `X-Forwarded-For` behind loopback proxy)."""
    host = ""
    client = getattr(request, "client", None)
    if client is not None:
        host = str(getattr(client, "host", "") or "").strip()
    headers = getattr(request, "headers", None)
    xff = headers.get("x-forwarded-for") if headers is not None else None
    if isinstance(xff, str) and xff.strip() and host in ("", "127.0.0.1", "::1", "localhost", "testclient"):
        # Lấy địa chỉ ngoài cùng bên phải do proxy tin cậy gắn gần nhất để tránh spoof từ client.
        candidate = xff.rsplit(",", 1)[-1].strip()
        try:
            ipaddress.ip_address(candidate)
            return candidate
        except ValueError:
            pass
    return host or "unknown"


def redact_pii(text: str | None, *, max_len: int = MAX_PREVIEW_CHARS) -> str | None:
    """Redact emails, bank cards, Vietnam phone numbers, and CCCD/CMND IDs."""
    if not isinstance(text, str):
        return None
    cleaned = unicodedata.normalize("NFC", text).replace("\r", " ").replace("\n", " ").replace("\t", " ")
    cleaned = "".join(ch for ch in cleaned if not unicodedata.category(ch).startswith("C"))
    cleaned = " ".join(cleaned.split())
    if not cleaned:
        return None
    cleaned = _EMAIL_RE.sub("[EMAIL]", cleaned)
    cleaned = _CARD_RE.sub("[THE]", cleaned)
    cleaned = _CCCD_12_RE.sub("[ID]", cleaned)
    cleaned = _VN_PHONE_RE.sub("[SDT]", cleaned)
    cleaned = _CMND_9_RE.sub("[ID]", cleaned)
    if len(cleaned) > max_len:
        return cleaned[: max_len - 1].rstrip() + "…"
    return cleaned


def hash_client_ip(ip: str | None, *, salt: bytes) -> str:
    """Return per-boot salted HMAC-SHA256 client hash (`cli_<12 hex>`)."""
    raw = (ip or "unknown").strip() or "unknown"
    digest = hmac.new(salt, raw.encode("utf-8"), hashlib.sha256).hexdigest()[:12]
    return f"cli_{digest}"


def estimate_prompt_cache_saved_usd(
    cached_tokens: int | None,
    cache_write_tokens: int | None = 0,
    *,
    provider: str = "openai",
) -> float:
    """Estimate USD saved by prompt caching using `llm.pricing.PRICES_PER_M` (clamped >= 0)."""
    cached = max(0, int(cached_tokens or 0))
    write = max(0, int(cache_write_tokens or 0))
    if cached == 0 and write == 0:
        return 0.0
    price_in, price_cached, price_write, _ = PRICES_PER_M.get(provider, PRICES_PER_M["openai"])
    saved = (cached * (price_in - price_cached) - write * (price_write - price_in)) / 1_000_000
    return round(max(0.0, saved), 8)


def _num_or_none(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _int_or_zero(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    return max(0, int(value))


def _iso_utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _truncate_text(text: str | None, max_len: int) -> str | None:
    if not isinstance(text, str):
        return None
    stripped = text.strip()
    if not stripped:
        return None
    if len(stripped) > max_len:
        return stripped[: max_len - 1].rstrip() + "…"
    return stripped


def _compact_snippet(text: str | None, max_len: int = MAX_SNIPPET_CHARS) -> str:
    if not isinstance(text, str):
        return ""
    flat = " ".join(text.split())
    if len(flat) > max_len:
        return flat[: max_len - 1].rstrip() + "…"
    return flat


class VisionRuntimeStats:
    """Thread-safe RAM counter for Vision OOD ONNX cascade vs VLM escalation."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counts = {
            "direct_accept": 0,
            "direct_reject": 0,
            "escalate_vlm": 0,
            "off": 0,
        }

    def record(self, decision: str | None) -> None:
        key = decision if decision in self._counts else "off"
        with self._lock:
            self._counts[key] += 1

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            accept = self._counts["direct_accept"]
            reject = self._counts["direct_reject"]
            escalate = self._counts["escalate_vlm"]
            off = self._counts["off"]
        total = accept + reject + escalate + off
        local_count = accept + reject
        return {
            "total": total,
            "direct_accept": accept,
            "direct_reject": reject,
            "escalate_vlm": escalate,
            "off": off,
            "local_zero_usd_rate": round(local_count / total, 4) if total > 0 else None,
        }


def summarize_sessions_from_entries(
    entries: list[Mapping[str, Any]],
    *,
    limit: int = 50,
    client_ip: str | None = None,
) -> list[dict[str, Any]]:
    """Aggregate trace entries into session summaries ordered by `last_ts_utc` descending."""
    clamped = max(1, min(200, int(limit)))
    groups: dict[str, dict[str, Any]] = {}
    for entry in entries:
        entry_ip = str(entry.get("client_ip") or "unknown")
        if client_ip and entry_ip != client_ip:
            continue
        raw_sid = entry.get("session_id")
        sid = str(raw_sid).strip() if isinstance(raw_sid, str) and raw_sid.strip() else f"ip:{entry_ip}"
        ts_utc = str(entry.get("ts_utc") or "")
        tokens = entry.get("tokens") if isinstance(entry.get("tokens"), Mapping) else {}
        tok_sum = _int_or_zero(tokens.get("input")) + _int_or_zero(tokens.get("output"))
        usd = _num_or_none(entry.get("usd")) or 0.0
        route = str(entry.get("route") or "khong_ro")
        outcome = str(entry.get("outcome") or "unknown")

        grp = groups.get(sid)
        if grp is None:
            grp = {
                "session_id": sid,
                "client_ip": entry_ip,
                "turns": 0,
                "first_ts_utc": ts_utc,
                "last_ts_utc": ts_utc,
                "total_tokens": 0,
                "total_usd": 0.0,
                "routes": [],
                "_route_set": set(),
                "outcomes": Counter(),
            }
            groups[sid] = grp
        grp["turns"] += 1
        if ts_utc and (not grp["first_ts_utc"] or ts_utc < grp["first_ts_utc"]):
            grp["first_ts_utc"] = ts_utc
        if ts_utc and ts_utc > grp["last_ts_utc"]:
            grp["last_ts_utc"] = ts_utc
            if entry_ip != "unknown":
                grp["client_ip"] = entry_ip
        grp["total_tokens"] += tok_sum
        grp["total_usd"] += usd
        if route not in grp["_route_set"]:
            grp["_route_set"].add(route)
            grp["routes"].append(route)
        grp["outcomes"][outcome] += 1

    ordered = sorted(groups.values(), key=lambda g: (g["last_ts_utc"], g["turns"]), reverse=True)[:clamped]
    return [
        {
            "session_id": g["session_id"],
            "client_ip": g["client_ip"],
            "turns": g["turns"],
            "first_ts_utc": g["first_ts_utc"],
            "last_ts_utc": g["last_ts_utc"],
            "total_tokens": g["total_tokens"],
            "total_usd": round(g["total_usd"], 6),
            "routes": g["routes"],
            "outcomes": dict(g["outcomes"]),
        }
        for g in ordered
    ]


class LiveTraceRingBuffer:
    """Thread-safe bounded RAM ring-buffer (`deque(maxlen=500)`) with TTL and session grouping."""

    def __init__(
        self,
        *,
        enabled: bool | None = None,
        show_text: bool | None = None,
        capacity: int = LIVE_TRACE_CAPACITY,
        ttl_minutes: int = LIVE_TRACE_TTL_MINUTES,
        boot_salt: bytes | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._enabled_override = enabled
        self._show_text_override = show_text
        self.capacity = max(1, int(capacity))
        self.ttl_minutes = max(1, int(ttl_minutes))
        self._ttl_seconds = float(self.ttl_minutes * 60)
        self._boot_salt = boot_salt if boot_salt is not None else os.urandom(32)
        self._clock = clock
        self._lock = threading.Lock()
        self._seq = 0
        self._items: deque[tuple[float, dict[str, Any]]] = deque(maxlen=self.capacity)
        self._details: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()

    @classmethod
    def from_env(cls) -> "LiveTraceRingBuffer":
        return cls(enabled=None, show_text=None)

    @property
    def enabled(self) -> bool:
        if self._enabled_override is not None:
            return bool(self._enabled_override)
        return live_trace_ring_enabled()

    @property
    def show_text(self) -> bool:
        if self._show_text_override is not None:
            return bool(self._show_text_override)
        return live_trace_show_text_enabled()

    def hash_ip(self, ip: str | None) -> str:
        return hash_client_ip(ip, salt=self._boot_salt)

    def _prune_locked(self, now: float) -> None:
        cutoff = now - self._ttl_seconds
        while self._items and self._items[0][0] < cutoff:
            self._items.popleft()
        stale_details = [tid for tid, (ts, _) in self._details.items() if ts < cutoff]
        for tid in stale_details:
            self._details.pop(tid, None)

    def record_detail(self, trace_id: str | None, detail: Mapping[str, Any]) -> None:
        if not self.enabled or not trace_id:
            return
        tid = str(trace_id).strip()
        if not tid:
            return
        now = self._clock()
        stored = copy.deepcopy(dict(detail))
        with self._lock:
            self._prune_locked(now)
            self._details.pop(tid, None)
            self._details[tid] = (now, stored)
            while len(self._details) > LIVE_TRACE_DETAIL_CAPACITY:
                self._details.popitem(last=False)

    def get_detail(self, trace_id: str | None) -> dict[str, Any] | None:
        if not trace_id:
            return None
        tid = str(trace_id).strip()
        if not tid:
            return None
        now = self._clock()
        with self._lock:
            self._prune_locked(now)
            item = self._details.get(tid)
            if item is None:
                return None
            return copy.deepcopy(item[1])

    def record(self, entry: Mapping[str, Any]) -> None:
        if not self.enabled:
            return
        now = self._clock()
        stored = copy.deepcopy(dict(entry))
        with self._lock:
            self._prune_locked(now)
            self._seq += 1
            stored["seq"] = self._seq
            self._items.append((now, stored))

    def list_traces(
        self,
        *,
        limit: int = 50,
        kind: str | None = None,
        route: str | None = None,
        outcome: str | None = None,
        session_id: str | None = None,
        client_ip: str | None = None,
    ) -> list[dict[str, Any]]:
        clamped = max(1, min(self.capacity, int(limit)))
        now = self._clock()
        with self._lock:
            self._prune_locked(now)
            snapshot = [copy.deepcopy(item) for _, item in reversed(self._items)]
        out: list[dict[str, Any]] = []
        for item in snapshot:
            if kind and item.get("kind") != kind:
                continue
            if route and item.get("route") != route:
                continue
            if outcome and item.get("outcome") != outcome:
                continue
            if session_id:
                if session_id.startswith("ip:"):
                    target_ip = session_id[3:]
                    raw_sid = item.get("session_id")
                    has_sid = isinstance(raw_sid, str) and bool(raw_sid.strip())
                    if has_sid or str(item.get("client_ip") or "unknown") != target_ip:
                        continue
                elif item.get("session_id") != session_id:
                    continue
            if client_ip and item.get("client_ip") != client_ip:
                continue
            out.append(item)
            if len(out) >= clamped:
                break
        return out

    def summarize_sessions(self, *, limit: int = 50, client_ip: str | None = None) -> list[dict[str, Any]]:
        now = self._clock()
        with self._lock:
            self._prune_locked(now)
            entries = [item for _, item in self._items]
        return summarize_sessions_from_entries(entries, limit=limit, client_ip=client_ip)

    def clear(self) -> int:
        with self._lock:
            count = len(self._items)
            self._items.clear()
            self._details.clear()
            return count

    def attach_feedback(self, turn_id: str | None, rating: str) -> bool:
        if not turn_id or rating not in ("up", "down"):
            return False
        now = self._clock()
        with self._lock:
            self._prune_locked(now)
            for _, item in reversed(self._items):
                if item.get("turn_id") == turn_id:
                    item["feedback"] = rating
                    return True
        return False

    def status(self, *, storage: str = "ram", count_override: int | None = None) -> dict[str, Any]:
        now = self._clock()
        with self._lock:
            self._prune_locked(now)
            count = len(self._items)
        return {
            "enabled": self.enabled,
            "storage": storage,
            "show_text": self.show_text,
            "capacity": self.capacity,
            "count": count if count_override is None else int(count_override),
            "ttl_minutes": self.ttl_minutes,
        }

    def stage_avg_ms(self) -> dict[str, Any] | None:
        """Return average duration (ms) per chat stage across live RAM chat traces."""
        now = self._clock()
        with self._lock:
            self._prune_locked(now)
            chat_entries = [item for _, item in self._items if item.get("kind") == "chat"]
        if not chat_entries:
            return None
        totals: dict[str, list[float]] = {key: [] for key in _STAGE_KIND_TO_KEY.values()}
        for entry in chat_entries:
            per_turn: dict[str, float] = {}
            for span in entry.get("spans") or ():
                stage_key = _STAGE_KIND_TO_KEY.get(str(span.get("kind") or ""))
                dur = _num_or_none(span.get("duration_ms"))
                if stage_key is not None and dur is not None and dur >= 0.0:
                    per_turn[stage_key] = per_turn.get(stage_key, 0.0) + dur
            for stage_key, val in per_turn.items():
                totals[stage_key].append(val)
        return {
            "sample_count": len(chat_entries),
            **{
                key: (round(sum(vals) / len(vals), 1) if vals else None)
                for key, vals in totals.items()
            },
        }


def _append_span(
    spans: list[dict[str, Any]],
    *,
    kind: str,
    name: str,
    cursor_ms: float,
    duration_ms: float,
    total_ms: float | None,
    status: str = "ok",
    parent_id: str | None = None,
    attrs: Mapping[str, Any] | None = None,
) -> tuple[str, float]:
    span_id = f"s{len(spans) + 1}"
    dur = max(0.0, round(float(duration_ms), 1))
    start = max(0.0, round(float(cursor_ms), 1))
    cap = round(float(total_ms), 1) if total_ms is not None and total_ms > 0 else 0.0
    if cap > 0:
        if start + dur > cap:
            start = max(0.0, round(cap - dur, 1))
        end = min(round(start + dur, 1), cap)
        pct_left = round((start / cap) * 100.0, 2)
        pct_width = round(((end - start) / cap) * 100.0, 2)
        if pct_left + pct_width > 100.0:
            pct_width = round(max(0.0, 100.0 - pct_left), 2)
    else:
        end = round(start + dur, 1)
        pct_left = 0.0
        pct_width = 0.0
    clean_attrs = {k: v for k, v in (attrs or {}).items() if v is not None}
    spans.append({
        "id": span_id,
        "parent_id": parent_id,
        "kind": kind,
        "name": name,
        "start_ms": start,
        "end_ms": end,
        "duration_ms": dur,
        "pct_left": pct_left,
        "pct_width": pct_width,
        "status": status,
        "attrs": clean_attrs,
    })
    return span_id, end


def _scrub_secret_text(value: str) -> str:
    return _SECRET_VALUE_RE.sub("[REDACTED]", value)


def _scrub_arg_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        cleaned: dict[str, Any] = {}
        for k, v in value.items():
            ks = str(k)
            if ks.strip().lower() in _SECRET_ARG_KEYS:
                cleaned[ks] = "[REDACTED]"
            else:
                cleaned[ks] = _scrub_arg_value(v)
        return cleaned
    if isinstance(value, (list, tuple)):
        return [_scrub_arg_value(item) for item in value]
    if isinstance(value, str):
        return _scrub_secret_text(value)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return _scrub_secret_text(str(value))


def _sanitize_tool_args(raw_args: Any, max_len: int = MAX_TOOL_ARGS_CHARS) -> dict[str, Any] | str | None:
    if raw_args is None:
        return None
    if isinstance(raw_args, Mapping):
        cleaned = _scrub_arg_value(raw_args)
        if not cleaned:
            return None
        encoded = json.dumps(cleaned, ensure_ascii=False)
        if len(encoded) <= max_len:
            return cleaned
        return encoded[: max_len - 1].rstrip() + "…"
    if isinstance(raw_args, str):
        flat = " ".join(_scrub_secret_text(raw_args).split())
        if not flat:
            return None
        return flat if len(flat) <= max_len else flat[: max_len - 1].rstrip() + "…"
    flat = " ".join(_scrub_secret_text(str(raw_args)).split())
    return flat if len(flat) <= max_len else flat[: max_len - 1].rstrip() + "…"


def _sanitize_tool_output(raw_output: Any, max_len: int = MAX_TOOL_OUTPUT_CHARS) -> str | None:
    if raw_output is None:
        return None
    flat = " ".join(_scrub_secret_text(str(raw_output)).split())
    if not flat:
        return None
    return flat if len(flat) <= max_len else flat[: max_len - 1].rstrip() + "…"


def _fallback_tool_args(tool: Mapping[str, Any]) -> dict[str, Any] | None:
    extracted = {k: tool[k] for k in _FALLBACK_ARG_KEYS if k in tool and tool[k] is not None}
    return extracted or None


def _extract_tools_used(metrics: Mapping[str, Any], *, trace: Any = None) -> list[dict[str, Any]]:
    vet = getattr(trace, "vet", None) if trace is not None else None
    vet_by_name: dict[str, deque[Mapping[str, Any]]] = defaultdict(deque)
    if isinstance(vet, Mapping):
        for item in vet.get("tools") or ():
            if isinstance(item, Mapping):
                vname = str(item.get("name") or "").strip()
                if vname:
                    vet_by_name[vname].append(item)

    out: list[dict[str, Any]] = []
    for tool in metrics.get("tools") or ():
        if not isinstance(tool, Mapping):
            continue
        name = str(tool.get("name") or "").strip()
        if not name:
            continue
        detail: Mapping[str, Any] = vet_by_name[name].popleft() if vet_by_name[name] else {}
        by_val = tool.get("by") or detail.get("by") or ("code" if name in _DEFAULT_CODE_TOOLS else "model")
        raw_args = detail.get("tham_so")
        if raw_args is None:
            raw_args = _fallback_tool_args(tool)
        raw_output = detail.get("ket_qua")
        if raw_output is None and tool.get("loi"):
            raw_output = f"Lỗi: {tool.get('loi')}"
        out.append({
            "name": name,
            "mo_ta": TOOL_DESCRIPTIONS.get(name, f"Công cụ hỗ trợ xử lý ({name})."),
            "by": "code" if str(by_val).strip().lower() == "code" else "model",
            "args": _sanitize_tool_args(raw_args),
            "output_preview": _sanitize_tool_output(raw_output),
            "ms": _num_or_none(tool.get("ms")),
            "trang_thai": tool.get("trang_thai") or ("loi" if tool.get("loi") else "ok"),
            "tu_cache": bool(tool.get("tu_cache", False)),
            "n_ket_qua": tool.get("n_ket_qua") if tool.get("n_ket_qua") is not None else tool.get("n_new"),
            "usd": _num_or_none(tool.get("usd")),
        })
    return out


def _pair_llm_call_details(
    raw_calls: list[Mapping[str, Any]],
    trace: Any,
) -> list[Mapping[str, Any]]:
    vet = getattr(trace, "vet", None) if trace is not None else None
    vet_calls = [c for c in (vet.get("llm_calls") or ()) if isinstance(c, Mapping)] if isinstance(vet, Mapping) else []
    if len(vet_calls) == len(raw_calls):
        return vet_calls
    by_route: dict[str, deque[Mapping[str, Any]]] = defaultdict(deque)
    for vc in vet_calls:
        by_route[str(vc.get("route") or "")].append(vc)
    paired: list[Mapping[str, Any]] = []
    for call in raw_calls:
        rkey = str(call.get("route") or "")
        paired.append(by_route[rkey].popleft() if by_route[rkey] else {})
    return paired


def _extract_llm_calls(
    metrics: Mapping[str, Any],
    *,
    trace: Any = None,
    default_provider: str = "openai",
    default_model: str | None = None,
    default_reasoning_effort: str | None = None,
    request_model: str | None = None,
    fallback_model: str | None = None,
    failover_used: bool = False,
) -> list[dict[str, Any]]:
    raw_calls = [c for c in (metrics.get("llm_calls") or ()) if isinstance(c, Mapping)]
    details = _pair_llm_call_details(raw_calls, trace)
    out: list[dict[str, Any]] = []
    for call, detail in zip(raw_calls, details):
        call_model = call.get("model") or detail.get("model") or default_model
        if fallback_model:
            call_failover = bool(call_model and str(call_model) == str(fallback_model))
        else:
            call_failover = bool(
                failover_used and request_model and call_model and str(call_model) != str(request_model)
            )
        call_provider = (
            "openrouter"
            if call_failover
            else str(detail.get("provider") or call.get("provider") or default_provider)
        )
        call_reasoning = detail.get("reasoning_effort") or call.get("reasoning_effort") or default_reasoning_effort
        out.append({
            "route": call.get("route") or metrics.get("route"),
            "model": call_model,
            "provider": call_provider,
            "reasoning_effort": str(call_reasoning) if call_reasoning else None,
            "ms": _num_or_none(call.get("ms")),
            "input_tokens": _int_or_zero(call.get("input_tokens")),
            "cached_tokens": _int_or_zero(call.get("cached_tokens")),
            "output_tokens": _int_or_zero(call.get("output_tokens")),
            "reasoning_tokens": _int_or_zero(call.get("reasoning_tokens")),
            "usd": round(_num_or_none(call.get("usd")) or 0.0, 8),
        })
    return out


def _resolve_reasoning_effort(state: Any) -> str | None:
    generator = getattr(state, "generator", None)
    gen_effort = getattr(generator, "reasoning_effort", None)
    if gen_effort:
        return str(gen_effort)
    agent = getattr(generator, "assistant_agent", None)
    reasoning = getattr(getattr(agent, "model_settings", None), "reasoning", None)
    if isinstance(reasoning, Mapping) and reasoning.get("effort"):
        return str(reasoning["effort"])
    effort_attr = getattr(reasoning, "effort", None)
    if effort_attr:
        return str(effort_attr)
    settings = getattr(state, "runtime_settings", None)
    if isinstance(settings, Mapping):
        fc_cfg = settings.get("full_corpus_generation")
        if isinstance(fc_cfg, Mapping) and fc_cfg.get("reasoning_effort"):
            return str(fc_cfg["reasoning_effort"])
    ho_so_effort = getattr(generator, "ho_so_muc_reasoning", None)
    return str(ho_so_effort) if ho_so_effort else None


def _extract_model_config(
    state: Any,
    *,
    provider: str,
    model: str | None,
    reasoning_effort: str | None,
) -> dict[str, Any]:
    retrieval = getattr(state, "retrieval_service", None)
    settings = getattr(state, "runtime_settings", None)
    runtime_cfg = settings.get("full_corpus_runtime") if isinstance(settings, Mapping) else {}
    runtime_cfg = runtime_cfg if isinstance(runtime_cfg, Mapping) else {}
    image_cfg = settings.get("anh") if isinstance(settings, Mapping) else {}
    image_cfg = image_cfg if isinstance(image_cfg, Mapping) else {}
    flags = getattr(state, "assistant_flags", None)

    treatment = getattr(retrieval, "retrieval_treatment", None) or runtime_cfg.get("retrieval_treatment")
    rerank_ready = bool(getattr(retrieval, "_rerank_active", False))
    rerank_mode = getattr(retrieval, "rerank_mode", None) or str(runtime_cfg.get("rerank_mode") or "off")
    rerank_pool = getattr(retrieval, "rerank_pool", None)
    if rerank_pool is None:
        raw_pool = runtime_cfg.get("rerank_pool")
        rerank_pool = int(raw_pool) if isinstance(raw_pool, int) else None
    rerank_enabled = rerank_ready or bool(runtime_cfg.get("rerank_enabled"))

    anh_state = getattr(state, "anh", None)
    cascade = anh_state.get("cascade") if isinstance(anh_state, Mapping) else None
    vision_enabled = cascade is not None or bool(image_cfg.get("vision_cascade_enabled"))

    planner_engine = str(
        getattr(flags, "planner_engine", None) or os.getenv("HUE_PLANNER_ENGINE", "greedy_v2").strip() or "greedy_v2"
    )
    tra_web_enabled = bool(getattr(flags, "tra_web", False))

    return {
        "provider": provider,
        "model": model,
        "reasoning_effort": reasoning_effort,
        "retrieval_treatment": str(treatment) if treatment else None,
        "rerank_enabled": rerank_enabled,
        "rerank_mode": str(rerank_mode),
        "rerank_pool": rerank_pool,
        "planner_engine": planner_engine,
        "vision_cascade_enabled": vision_enabled,
        "tra_web_enabled": tra_web_enabled,
    }


def _extract_cited_sources(state: Any, trace: Any) -> list[dict[str, Any]]:
    cited = getattr(trace, "cited", None) if trace is not None else None
    if not cited:
        return []
    article_ids = getattr(state, "kham_pha", None) or ()
    out: list[dict[str, Any]] = []
    for idx, src in enumerate(cited, start=1):
        raw_source = str(getattr(src, "source", "") or "")
        is_http = raw_source.startswith(("http://", "https://"))
        heading_path = getattr(src, "heading_path", ()) or ()
        if is_http:
            domain = urlparse(raw_source).netloc or None
        elif heading_path:
            domain = str(heading_path[0])
        elif raw_source:
            domain = raw_source.split("/", 1)[0]
        else:
            domain = None
        excerpts = getattr(src, "excerpts", ()) or ()
        snippet = _compact_snippet(
            " ".join(str(e) for e in excerpts if str(e) != _nl.GHI_CHU_NAM),
            MAX_CITED_SNIPPET_CHARS,
        )
        out.append({
            "index": idx,
            "id": getattr(src, "id", idx),
            "title": str(getattr(src, "title", "") or raw_source),
            "domain": domain,
            "url": raw_source if is_http else None,
            "article_id": raw_source if raw_source and raw_source in article_ids else None,
            "source": raw_source or None,
            "snippet": snippet,
        })
    return out


_RETRACTED_REASON_LABELS: dict[str, str] = {
    "khong_trich_dan": "Câu trả lời không có trích dẫn nguồn",
    "tu_choi_kem_trich_dan": "Câu từ chối nhưng lại kèm trích dẫn",
    "ma_nguon_la": "Chứa mã trích dẫn không tồn tại trong ngữ cảnh",
    "kiem_lich": "Lịch trình không đạt kiểm tra ràng buộc",
    "so_thoi_tiet": "Số liệu thời tiết không khớp nguồn",
    "so_khoang_cach": "Số liệu khoảng cách không khớp nguồn",
    "gia_phong_luu_tru": "Thông tin giá phòng/lưu trú không khớp nguồn",
    "khac": "Không đạt kiểm tra trích dẫn hoặc an toàn",
}

_CLIENT_ERROR_OUTCOMES = frozenset({
    "error",
    "failed",
    "timeout",
    "generation_failed",
    "stream_error_after_text",
    "loi_model",
    "internal_error",
    "generator_unavailable",
    "qua_tai",
})
_CLIENT_CLARIFY_OUTCOMES = frozenset({
    "hoi_lai",
    "clarify_ambiguous",
    "clarify",
    "cho_xac_nhan",
    "pending_confirm",
    "needs_confirm",
    "sua_the",
    "nhap",
})
_CLIENT_REFUSAL_OUTCOMES = frozenset({
    "refusal",
    "refusal_no_sources",
    "max_turns",
    "out_of_scope",
    "insufficient",
    "tu_choi",
    "ngoai_pham_vi",
    "khong_nhan_ra",
    "lam_thay",
})
_LAP_LICH_NHAP_LABELS: dict[str, str] = {
    "san_sang": "sẵn sàng xếp lịch",
    "can_bo_sung": "cần bổ sung thêm thông tin",
    "thieu_ngay": "chờ khách chọn số ngày đi",
}


def _extract_citation_check(
    metrics: Mapping[str, Any],
    trace: Any,
    cited_sources: list[dict[str, Any]],
) -> dict[str, Any]:
    n_cited = metrics.get("n_cited_sources")
    if n_cited is None:
        n_cited = len(cited_sources)

    cited_numeric_ids = [
        src["id"]
        for src in cited_sources
        if isinstance(src.get("id"), int) and not isinstance(src.get("id"), bool)
    ]
    max_cited_id = max(cited_numeric_ids) if cited_numeric_ids else None

    article_keys: set[str] = set()
    for src in cited_sources:
        key = str(src.get("article_id") or src.get("source") or src.get("url") or src.get("title") or "").strip()
        if key:
            article_keys.add(key)
    n_unique_articles = len(article_keys)

    raw_n_context = metrics.get("n_context_sources")
    n_context_initial = _int_or_zero(raw_n_context) if raw_n_context is not None else None
    so_nguon = getattr(trace, "so_nguon", None) if trace is not None else None
    n_so_nguon = len(so_nguon) if so_nguon is not None else 0
    max_so_nguon_id = 0
    if so_nguon:
        for s in so_nguon:
            sid = getattr(s, "id", None)
            if isinstance(sid, int) and not isinstance(sid, bool) and sid > max_so_nguon_id:
                max_so_nguon_id = sid

    context_candidates: list[int] = []
    if n_context_initial is not None:
        context_candidates.append(n_context_initial)
    if so_nguon is not None:
        context_candidates.append(n_so_nguon)
    if max_so_nguon_id > 0:
        context_candidates.append(max_so_nguon_id)
    n_context = max(context_candidates) if context_candidates else None

    return {
        "checked_by_code": True,
        "n_cited": _int_or_zero(n_cited),
        "n_context": n_context,
        "n_context_initial": n_context_initial,
        "n_unique_articles": n_unique_articles,
        "max_cited_id": max_cited_id,
        "citation_ms": _num_or_none(metrics.get("citation_ms")),
        "loi_kiem": metrics.get("loi_kiem"),
        "kiem_so_go": metrics.get("kiem_so_go"),
    }


def _classify_client_outcome(
    *,
    outcome: str,
    status_code: int,
    route: str,
    refusal: bool,
    sua_lich_n_hanh_dong: int | None,
    sua_lich_n_ap: int | None,
    sua_lich_co_the: bool,
    planner_ok: bool | None,
    loi_kiem: object,
    lap_lich_nhap_trang_thai: str | None,
    has_lap_lich_nhap: bool,
) -> tuple[str, str, str | None]:
    norm_outcome = outcome.strip().lower()
    norm_route = route.strip().lower()

    if norm_outcome == "retracted":
        reason_code = str(loi_kiem).strip() if loi_kiem else "khac"
        reason_label = _RETRACTED_REASON_LABELS.get(reason_code, _RETRACTED_REASON_LABELS["khac"])
        return (
            "retracted",
            f"Bản nháp đã bị thu hồi trước khi gửi khách ({reason_label}).",
            reason_code,
        )

    if status_code >= 400 or norm_outcome in _CLIENT_ERROR_OUTCOMES or norm_outcome.startswith("loi_"):
        return ("error", "Khách gặp thông báo lỗi xử lý ở lượt này.", None)

    if norm_outcome == "lap_lich_nhap" or has_lap_lich_nhap:
        sub_label = _LAP_LICH_NHAP_LABELS.get(str(lap_lich_nhap_trang_thai or "").strip())
        if sub_label:
            return ("lap_lich_nhap", f"Hiện thẻ xác nhận lập lịch tự do ({sub_label}).", None)
        return ("lap_lich_nhap", "Hiện thẻ xác nhận lập lịch tự do để khách kiểm tra và bấm Xếp lịch.", None)

    if (
        norm_outcome in _CLIENT_CLARIFY_OUTCOMES
        or "xac_nhan" in norm_outcome
        or "confirm" in norm_outcome
    ):
        return ("clarify", "Hệ thống hỏi làm rõ hoặc chờ khách chọn trước khi thực hiện.", None)

    if refusal or norm_outcome in _CLIENT_REFUSAL_OUTCOMES or norm_outcome.startswith("tu_choi_"):
        if norm_outcome == "out_of_scope" or norm_outcome == "ngoai_pham_vi":
            return ("refusal", "Từ chối vì câu hỏi nằm ngoài phạm vi Huế.", None)
        if norm_outcome == "lam_thay":
            return ("refusal", "Từ chối đặt hộ và hướng dẫn khách tự thao tác.", None)
        return ("refusal", "Báo chưa đủ thông tin xác thực để trả lời chắc chắn.", None)

    if sua_lich_n_ap is not None:
        if sua_lich_n_ap == 0:
            if sua_lich_co_the:
                return (
                    "itinerary_unchanged",
                    "Giữ nguyên lịch hiện tại và hiển thị lựa chọn để khách xác nhận.",
                    None,
                )
            return (
                "itinerary_unchanged",
                "Giữ nguyên lịch hiện tại (không áp dụng thay đổi nào).",
                None,
            )
        if sua_lich_n_hanh_dong is not None and sua_lich_n_hanh_dong > sua_lich_n_ap:
            return (
                "itinerary_updated",
                f"Đã cập nhật lịch ({sua_lich_n_ap}/{sua_lich_n_hanh_dong} yêu cầu được áp dụng).",
                None,
            )
        return (
            "itinerary_updated",
            f"Đã cập nhật lịch ({sua_lich_n_ap} thay đổi được áp dụng).",
            None,
        )

    if ("sua_lich" in norm_route and planner_ok is False) or (
        "sua_lich" in norm_route and sua_lich_n_hanh_dong == 0
    ):
        return ("itinerary_unchanged", "Giữ nguyên lịch hiện tại (không áp dụng thay đổi nào).", None)

    if sua_lich_n_hanh_dong is not None and sua_lich_n_hanh_dong > 0 and planner_ok is not False:
        return (
            "itinerary_updated",
            f"Đã cập nhật lịch ({sua_lich_n_hanh_dong} thao tác sửa lịch).",
            None,
        )

    return ("answered", "Đã gửi câu trả lời trực tiếp cho khách.", None)


def _collect_search_queries(tim_entries: list[Any], trace: Any) -> list[str]:
    queries: list[str] = []
    seen_q: set[str] = set()
    for tim in tim_entries:
        if isinstance(tim, Mapping):
            for q in tim.get("cau") or ():
                qs = str(q).strip()
                if qs and qs not in seen_q:
                    seen_q.add(qs)
                    queries.append(qs)
    if not queries and trace is not None:
        for q in (getattr(trace, "cau_tim", None) or ()):
            qs = str(q).strip()
            if qs and qs not in seen_q:
                seen_q.add(qs)
                queries.append(qs)
    return queries


def _collect_snippets_and_selected(trace: Any) -> tuple[dict[str, str], set[str]]:
    snippet_by_id: dict[str, str] = {}
    selected_ids: set[str] = set()
    if trace is None:
        return snippet_by_id, selected_ids
    for doc in getattr(trace, "documents", None) or ():
        doc_id = getattr(doc, "id", None)
        if doc_id and doc_id not in snippet_by_id:
            snippet_by_id[str(doc_id)] = _compact_snippet(getattr(doc, "text", ""))
    for src in getattr(trace, "so_nguon", None) or ():
        src_excerpts = getattr(src, "excerpts", ()) or ()
        src_key = getattr(src, "source", None)
        if src_key and src_excerpts and str(src_key) not in snippet_by_id:
            snippet_by_id[str(src_key)] = _compact_snippet(" ".join(str(e) for e in src_excerpts))
    selected_ids.update(str(x) for x in (getattr(trace, "seen_ids", None) or ()))
    packed = getattr(trace, "packed", None)
    if packed is not None:
        selected_ids.update(str(x) for x in (getattr(packed, "document_ids", None) or ()))
    return snippet_by_id, selected_ids


def _collect_retrieval_docs(
    tim_entries: list[Any],
    trace: Any,
    *,
    rerank_applied: bool,
) -> list[dict[str, Any]]:
    snippet_by_id, selected_ids = _collect_snippets_and_selected(trace)
    docs: list[dict[str, Any]] = []
    seen_chunks: set[str] = set()
    for tim in tim_entries:
        if not isinstance(tim, Mapping):
            continue
        selected_ids.update(str(x) for x in (tim.get("vao_ngu_canh") or ()))
        for item in tim.get("ket_qua") or ():
            if not isinstance(item, Mapping):
                continue
            chunk_id = str(item.get("chunk_id") or "")
            if not chunk_id or chunk_id in seen_chunks:
                continue
            seen_chunks.add(chunk_id)
            source = item.get("source")
            rerank_score = _num_or_none(item.get("rerank"))
            if rerank_score is None and rerank_applied:
                rerank_score = _num_or_none(item.get("diem"))
            docs.append({
                "rank": len(docs) + 1,
                "title": str(item.get("title") or source or chunk_id),
                "chunk_id": chunk_id,
                "source": str(source) if source else None,
                "dense_score": _num_or_none(item.get("dense")),
                "bm25_score": _num_or_none(item.get("bm25"))
                if item.get("bm25") is not None
                else _num_or_none(item.get("sparse")),
                "rrf_score": _num_or_none(item.get("rrf")),
                "rerank_score": rerank_score,
                "selected": chunk_id in selected_ids,
                "snippet": snippet_by_id.get(chunk_id) or snippet_by_id.get(str(source or ""), ""),
            })
            if len(docs) >= MAX_RETRIEVAL_DOCS:
                return docs

    if not docs and trace is not None and getattr(trace, "documents", None):
        for doc in getattr(trace, "documents", ())[:MAX_RETRIEVAL_DOCS]:
            chunk_id = str(getattr(doc, "id", ""))
            if not chunk_id or chunk_id in seen_chunks:
                continue
            seen_chunks.add(chunk_id)
            meta = getattr(doc, "metadata", None) or {}
            source = meta.get("source")
            docs.append({
                "rank": len(docs) + 1,
                "title": str(meta.get("title") or source or chunk_id),
                "chunk_id": chunk_id,
                "source": str(source) if source else None,
                "dense_score": None,
                "bm25_score": None,
                "rrf_score": _num_or_none(getattr(doc, "score", None)) if not rerank_applied else None,
                "rerank_score": _num_or_none(getattr(doc, "score", None)) if rerank_applied else None,
                "selected": chunk_id in selected_ids,
                "snippet": _compact_snippet(getattr(doc, "text", "")),
            })
    return docs


def _detect_embedding_backend(dense_runner: Any) -> str | None:
    if dense_runner is None:
        return None
    runner_cls = type(dense_runner).__name__.lower()
    if "onnx" in runner_cls:
        return "onnx"
    if "openrouter" in runner_cls:
        return "openrouter"
    return "local"


def _detect_reranker_model_name(reranker_runner: Any) -> str | None:
    if reranker_runner is None:
        return None
    model_path = getattr(reranker_runner, "model_path", None) or getattr(reranker_runner, "onnx_path", None)
    if model_path is not None:
        return getattr(model_path, "stem", None) or str(model_path)
    return type(reranker_runner).__name__


def _extract_embedding_retrieval_reranker(
    state: Any,
    metrics: Mapping[str, Any],
    trace: Any,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, dict[str, Any] | None]:
    retrieval_service = getattr(state, "retrieval_service", None)
    dense_spec = getattr(getattr(retrieval_service, "candidate", None), "dense_spec", None)
    vet = getattr(trace, "vet", None) if trace is not None else None
    tim_entries = vet.get("tim", []) if isinstance(vet, Mapping) else []
    search_ms = _num_or_none(metrics.get("search_ms"))
    dense_ms = _num_or_none(metrics.get("dense_ms"))
    rerank_ms = _num_or_none(metrics.get("rerank_ms"))
    rerank_applied = bool(metrics.get("rerank_applied"))
    n_docs_in = getattr(trace, "n_docs_in", None) if trace is not None else None
    if n_docs_in is None:
        n_docs_in = metrics.get("n_docs_in")

    has_retrieval = bool(
        tim_entries
        or search_ms is not None
        or dense_ms is not None
        or metrics.get("n_context_sources") is not None
        or n_docs_in is not None
    )
    if not has_retrieval:
        return None, None, None

    embedding = {
        "model": getattr(dense_spec, "model_id", None) or "intfloat/multilingual-e5-small",
        "backend": _detect_embedding_backend(getattr(retrieval_service, "dense_runner", None)),
        "dim": getattr(dense_spec, "dimension", None) or 384,
        "dense_ms": dense_ms,
        "queries": _collect_search_queries(tim_entries, trace),
    }
    retrieval = {
        "treatment": getattr(retrieval_service, "retrieval_treatment", None),
        "server_rrf": bool(getattr(retrieval_service, "server_side_rrf", False)),
        "comparative_split": bool(getattr(retrieval_service, "comparative_split", False)),
        "search_ms": search_ms,
        "n_docs_in": n_docs_in,
        "n_docs_out": metrics.get("n_context_sources"),
        "docs": _collect_retrieval_docs(tim_entries, trace, rerank_applied=rerank_applied),
    }
    reranker = {
        "applied": rerank_applied,
        "model": _detect_reranker_model_name(getattr(retrieval_service, "reranker_runner", None)),
        "mode": str(getattr(retrieval_service, "rerank_mode", None) or "off"),
        "pool": getattr(retrieval_service, "rerank_pool", None),
        "rerank_ms": rerank_ms,
    }
    return embedding, retrieval, reranker


def _extract_planner_web(metrics: Mapping[str, Any]) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    planner_meta = metrics.get("planner_meta")
    planner = None
    if isinstance(planner_meta, Mapping) or metrics.get("lich_trinh_ok") is not None:
        pmeta = planner_meta if isinstance(planner_meta, Mapping) else {}
        planner = {
            "engine_used": pmeta.get("engine_used") or "greedy_v2",
            "solver_status": pmeta.get("solver_status"),
            "solve_ms": _num_or_none(pmeta.get("solve_ms")),
            "fallback_reason": pmeta.get("fallback_reason"),
            "n_places": metrics.get("lich_trinh_so_diem"),
            "ok": metrics.get("lich_trinh_ok"),
        }

    web = None
    web_tools = [t for t in (metrics.get("tools") or ()) if isinstance(t, Mapping) and t.get("name") == "tra_web"]
    if web_tools or metrics.get("web_outcome") is not None:
        total_web_ms = sum(_num_or_none(t.get("ms")) or 0.0 for t in web_tools)
        total_web_usd = sum(_num_or_none(t.get("usd")) or 0.0 for t in web_tools)
        web = {
            "outcome": metrics.get("web_outcome") or (web_tools[-1].get("trang_thai") if web_tools else None),
            "n_results": (
                metrics.get("web_n_ket_qua")
                if metrics.get("web_n_ket_qua") is not None
                else (web_tools[-1].get("n_ket_qua") if web_tools else None)
            ),
            "tu_cache": bool(web_tools and all(t.get("tu_cache") for t in web_tools)),
            "ms": round(total_web_ms, 1) if web_tools else None,
            "usd": round(total_web_usd, 6) if web_tools else None,
        }
    return planner, web


def _append_llm_call_span(
    spans: list[dict[str, Any]],
    call: Mapping[str, Any],
    idx: int,
    metrics: Mapping[str, Any],
    *,
    cursor_ms: float,
    total_ms: float | None,
    provider: str,
    request_model: str | None,
    failover_used: bool,
    parent_id: str | None = None,
) -> tuple[str, float]:
    call_model = str(call.get("model") or metrics.get("model") or request_model or "llm")
    call_failover = bool(
        failover_used and request_model and call_model and call_model != request_model
    )
    return _append_span(
        spans,
        kind="LLM",
        name=f"{call.get('route') or 'chat'} {call_model} #{idx}",
        cursor_ms=cursor_ms,
        duration_ms=_num_or_none(call.get("ms")) or 0.0,
        total_ms=total_ms,
        parent_id=parent_id,
        attrs={
            "route": call.get("route"),
            "provider": "openrouter" if call_failover else provider,
            "model": call_model,
            "failover_used": call_failover,
            "input_tokens": call.get("input_tokens"),
            "cached_tokens": call.get("cached_tokens"),
            "output_tokens": call.get("output_tokens"),
            "reasoning_tokens": call.get("reasoning_tokens"),
            "usd": _num_or_none(call.get("usd")),
        },
    )


def _append_web_spans(
    spans: list[dict[str, Any]],
    metrics: Mapping[str, Any],
    *,
    cursor_ms: float,
    total_ms: float | None,
) -> float:
    cursor = cursor_ms
    web_tools = [
        t for t in (metrics.get("tools") or ()) if isinstance(t, Mapping) and t.get("name") == "tra_web"
    ]
    if web_tools:
        for idx, wt in enumerate(web_tools, start=1):
            _, cursor = _append_span(
                spans,
                kind="WEB_SEARCH",
                name="serper_web" if len(web_tools) == 1 else f"serper_web #{idx}",
                cursor_ms=cursor,
                duration_ms=_num_or_none(wt.get("ms")) or 0.0,
                total_ms=total_ms,
                status="error" if wt.get("trang_thai") == "loi" else "ok",
                attrs={
                    "trang_thai": wt.get("trang_thai"),
                    "outcome": metrics.get("web_outcome"),
                    "n_ket_qua": wt.get("n_ket_qua"),
                    "tu_cache": bool(wt.get("tu_cache")),
                    "usd_serper": _num_or_none(wt.get("usd")),
                },
            )
    elif metrics.get("web_outcome") is not None:
        _, cursor = _append_span(
            spans,
            kind="WEB_SEARCH",
            name="serper_web",
            cursor_ms=cursor,
            duration_ms=0.0,
            total_ms=total_ms,
            status="error" if metrics.get("web_outcome") == "web_loi" else "ok",
            attrs={
                "outcome": metrics.get("web_outcome"),
                "n_ket_qua": metrics.get("web_n_ket_qua"),
            },
        )
    return cursor


def _build_chat_spans(
    metrics: Mapping[str, Any],
    *,
    provider: str,
    request_model: str | None,
    failover_used: bool,
    n_docs_in: int | None = None,
) -> list[dict[str, Any]]:
    spans: list[dict[str, Any]] = []
    total_ms = _num_or_none(metrics.get("total_ms"))
    cursor = 0.0

    llm_calls = [c for c in (metrics.get("llm_calls") or ()) if isinstance(c, Mapping)]
    indexed_calls = list(enumerate(llm_calls, start=1))

    routing_ms = _num_or_none(metrics.get("routing_ms"))
    router_span_id: str | None = None
    if routing_ms is not None or metrics.get("emergency_by") or metrics.get("route_error"):
        router_span_id, cursor = _append_span(
            spans,
            kind="ROUTER",
            name="dinh_tuyen",
            cursor_ms=cursor,
            duration_ms=routing_ms or 0.0,
            total_ms=total_ms,
            status="error" if metrics.get("route_error") else "ok",
            attrs={
                "route": metrics.get("route"),
                "emergency_by": metrics.get("emergency_by"),
                "route_error": metrics.get("route_error"),
            },
        )
        # Gắn các lần gọi LLM của chính bộ định tuyến làm span con (từ 0.0ms), KHÔNG cộng dồn cursor lần hai.
        for idx, call in indexed_calls:
            if str(call.get("route") or "").strip().lower() == "router":
                _append_llm_call_span(
                    spans,
                    call,
                    idx,
                    metrics,
                    cursor_ms=0.0,
                    total_ms=total_ms,
                    provider=provider,
                    request_model=request_model,
                    failover_used=failover_used,
                    parent_id=router_span_id,
                )

    main_llm_calls = (
        [(idx, c) for idx, c in indexed_calls if str(c.get("route") or "").strip().lower() != "router"]
        if router_span_id is not None
        else indexed_calls
    )
    gen_ms = _num_or_none(metrics.get("generation_ms"))
    main_llm_ms = (
        sum(_num_or_none(c.get("ms")) or 0.0 for _, c in main_llm_calls)
        if llm_calls
        else (gen_ms or 0.0)
    )

    search_ms = _num_or_none(metrics.get("search_ms"))
    rerank_ms = _num_or_none(metrics.get("rerank_ms"))
    rerank_applied = bool(metrics.get("rerank_applied"))
    # Khi chạy song song (speculative retrieval / routing): neo nhánh tìm kiếm + sinh chính từ 0.0ms.
    if (
        total_ms is not None
        and total_ms > 0
        and router_span_id is not None
        and ((routing_ms or 0.0) + (search_ms or 0.0) + main_llm_ms) > total_ms
    ):
        cursor = 0.0

    retriever_id: str | None = None
    if search_ms is not None or metrics.get("n_context_sources") is not None:
        raw_ret_ms = search_ms or 0.0
        if rerank_ms is not None and raw_ret_ms >= rerank_ms:
            raw_ret_ms = raw_ret_ms - rerank_ms
        eff_n_docs_in = n_docs_in if n_docs_in is not None else metrics.get("n_docs_in")
        retriever_id, cursor = _append_span(
            spans,
            kind="RETRIEVER",
            name="qdrant_hybrid_rrf",
            cursor_ms=cursor,
            duration_ms=raw_ret_ms,
            total_ms=total_ms,
            attrs={
                "dense_ms": _num_or_none(metrics.get("dense_ms")),
                "n_docs_in": eff_n_docs_in,
                "n_context_sources": metrics.get("n_context_sources"),
                "context_ms": _num_or_none(metrics.get("context_ms")),
            },
        )
    if rerank_ms is not None and (rerank_applied or rerank_ms > 0):
        _, cursor = _append_span(
            spans,
            kind="RERANKER",
            name="reranker_int8",
            cursor_ms=cursor,
            duration_ms=rerank_ms,
            total_ms=total_ms,
            parent_id=retriever_id,
            attrs={
                "applied": rerank_applied,
                "n_context_sources": metrics.get("n_context_sources"),
            },
        )

    planner_meta = metrics.get("planner_meta")
    if isinstance(planner_meta, Mapping) or metrics.get("lich_trinh_ok") is not None:
        pmeta = planner_meta if isinstance(planner_meta, Mapping) else {}
        solve_ms = _num_or_none(pmeta.get("solve_ms")) or 0.0
        engine_used = pmeta.get("engine_used") or "greedy_v2"
        _, cursor = _append_span(
            spans,
            kind="PLANNER",
            name=f"lap_lich_{engine_used}",
            cursor_ms=cursor,
            duration_ms=solve_ms,
            total_ms=total_ms,
            status="error" if metrics.get("lich_trinh_ok") is False else "ok",
            attrs={
                "engine_used": engine_used,
                "solver_status": pmeta.get("solver_status"),
                "fallback_reason": pmeta.get("fallback_reason"),
                "n_places": metrics.get("lich_trinh_so_diem"),
                "ok": metrics.get("lich_trinh_ok"),
            },
        )

    cursor = _append_web_spans(spans, metrics, cursor_ms=cursor, total_ms=total_ms)

    if llm_calls:
        for idx, call in main_llm_calls:
            _, cursor = _append_llm_call_span(
                spans,
                call,
                idx,
                metrics,
                cursor_ms=cursor,
                total_ms=total_ms,
                provider=provider,
                request_model=request_model,
                failover_used=failover_used,
            )
    elif gen_ms is not None and gen_ms > 0:
        _, cursor = _append_span(
            spans,
            kind="LLM",
            name=f"chat {metrics.get('model') or request_model or 'llm'}",
            cursor_ms=cursor,
            duration_ms=gen_ms,
            total_ms=total_ms,
            attrs={
                "provider": provider,
                "model": metrics.get("model") or request_model,
                "failover_used": failover_used,
                "input_tokens": metrics.get("input_tokens"),
                "cached_tokens": metrics.get("cached_tokens"),
                "output_tokens": metrics.get("output_tokens"),
                "reasoning_tokens": metrics.get("reasoning_tokens"),
                "usd": _num_or_none(metrics.get("usd")),
            },
        )

    citation_ms = _num_or_none(metrics.get("citation_ms"))
    if citation_ms is not None or metrics.get("loi_kiem") or metrics.get("kiem_so_go"):
        _append_span(
            spans,
            kind="GUARDRAIL",
            name="kiem_trich_dan",
            cursor_ms=cursor,
            duration_ms=citation_ms or 0.0,
            total_ms=total_ms,
            status="error" if metrics.get("loi_kiem") else "ok",
            attrs={
                "n_cited": metrics.get("n_cited_sources"),
                "loi_kiem": metrics.get("loi_kiem"),
                "kiem_so_go": metrics.get("kiem_so_go"),
            },
        )
    return spans


def _reconcile_tokens(
    metrics: Mapping[str, Any],
    llm_calls_norm: list[dict[str, Any]],
    raw_calls: list[Mapping[str, Any]] = (),
) -> tuple[int, int, int, int, int]:
    """Return `(input, cached, cache_write, output, reasoning)` using call sums when larger than top-level metrics."""
    inp = _int_or_zero(metrics.get("input_tokens"))
    cached = _int_or_zero(metrics.get("cached_tokens"))
    cache_write = _int_or_zero(metrics.get("cache_write_tokens"))
    out = _int_or_zero(metrics.get("output_tokens"))
    reasoning = _int_or_zero(metrics.get("reasoning_tokens"))
    if llm_calls_norm:
        c_inp = sum(_int_or_zero(c.get("input_tokens")) for c in llm_calls_norm)
        c_cached = sum(_int_or_zero(c.get("cached_tokens")) for c in llm_calls_norm)
        c_out = sum(_int_or_zero(c.get("output_tokens")) for c in llm_calls_norm)
        c_reasoning = sum(_int_or_zero(c.get("reasoning_tokens")) for c in llm_calls_norm)
        c_write = sum(_int_or_zero(c.get("cache_write_tokens")) for c in raw_calls)
        if c_inp > inp:
            inp = c_inp
        if c_cached > cached:
            cached = c_cached
        if c_write > cache_write:
            cache_write = c_write
        if c_out > out:
            out = c_out
        if c_reasoning > reasoning:
            reasoning = c_reasoning
    return inp, cached, cache_write, out, reasoning


def build_chat_trace_entry(
    metrics: Mapping[str, Any],
    *,
    ring: LiveTraceRingBuffer,
    state: Any = None,
    trace: Any = None,
    session_id: str | None = None,
    client_ip: str | None = None,
    raw_query: str | None = None,
    assistant_answer: str | None = None,
    provider: str | None = None,
    request_model: str | None = None,
    fallback_model: str | None = None,
) -> dict[str, Any]:
    """Build a complete Langfuse-style Live Trace dict for `/api/chat` or `/api/chat/stream`."""
    eff_provider = str(provider or metrics.get("gen_ai_system") or "openai")
    resp_model = metrics.get("model") or request_model
    llm_calls_raw = [c for c in (metrics.get("llm_calls") or ()) if isinstance(c, Mapping)]
    failover_used = False
    if fallback_model:
        if resp_model == fallback_model or any(c.get("model") == fallback_model for c in llm_calls_raw):
            failover_used = True
    elif request_model and resp_model and str(resp_model) != str(request_model):
        failover_used = True

    turn_id = str(metrics.get("turn_id") or f"tr_{secrets.token_urlsafe(9)}")

    answer_text = assistant_answer
    if answer_text is None and trace is not None:
        answer_text = getattr(trace, "answer", None)

    show_text = ring.show_text
    user_query = _truncate_text(raw_query, MAX_ANSWER_CHARS) if show_text else None
    answer_val = _truncate_text(answer_text, MAX_ANSWER_CHARS) if show_text else None

    embedding, retrieval, reranker = _extract_embedding_retrieval_reranker(state, metrics, trace)
    planner, web = _extract_planner_web(metrics)
    final_provider = "openrouter" if failover_used else eff_provider
    final_model = str(resp_model) if resp_model else None
    reasoning_effort = _resolve_reasoning_effort(state)
    model_config = _extract_model_config(
        state,
        provider=final_provider,
        model=final_model,
        reasoning_effort=reasoning_effort,
    )
    cited_sources = _extract_cited_sources(state, trace)
    citation_check = _extract_citation_check(metrics, trace, cited_sources)
    refusal = bool(metrics.get("refusal"))
    web_outcome_raw = metrics.get("web_outcome")
    if web_outcome_raw is None and isinstance(web, Mapping):
        web_outcome_raw = web.get("outcome")
    web_outcome = str(web_outcome_raw) if web_outcome_raw is not None else None
    sua_lich_raw = metrics.get("sua_lich")
    if sua_lich_raw is None and trace is not None:
        sua_lich_raw = getattr(trace, "sua", None)
    sua_lich_n_hanh_dong: int | None = None
    sua_lich_n_ap: int | None = None
    sua_lich_co_the = False
    if isinstance(sua_lich_raw, Mapping):
        n_hd = sua_lich_raw.get("n_hanh_dong")
        if isinstance(n_hd, int) and not isinstance(n_hd, bool):
            sua_lich_n_hanh_dong = n_hd
        n_ap = sua_lich_raw.get("n_ap")
        if isinstance(n_ap, int) and not isinstance(n_ap, bool):
            sua_lich_n_ap = n_ap
        sua_lich_co_the = bool(sua_lich_raw.get("the"))

    raw_lap_lich_nhap = getattr(trace, "lap_lich_nhap", None) if trace is not None else None
    has_lap_lich_nhap = isinstance(raw_lap_lich_nhap, Mapping)
    lap_lich_nhap_trang_thai = (
        str(raw_lap_lich_nhap.get("trang_thai"))
        if has_lap_lich_nhap and raw_lap_lich_nhap.get("trang_thai")
        else None
    )
    route_str = str(metrics.get("route") or "khong_ro")
    outcome_str = str(metrics.get("outcome") or "unknown")
    status_code_int = int(metrics.get("status_code") or 0)
    client_outcome, client_summary, retracted_reason = _classify_client_outcome(
        outcome=outcome_str,
        status_code=status_code_int,
        route=route_str,
        refusal=refusal,
        sua_lich_n_hanh_dong=sua_lich_n_hanh_dong,
        sua_lich_n_ap=sua_lich_n_ap,
        sua_lich_co_the=sua_lich_co_the,
        planner_ok=planner.get("ok") if isinstance(planner, Mapping) else None,
        loi_kiem=citation_check.get("loi_kiem"),
        lap_lich_nhap_trang_thai=lap_lich_nhap_trang_thai,
        has_lap_lich_nhap=has_lap_lich_nhap,
    )

    llm_calls_norm = _extract_llm_calls(
        metrics,
        trace=trace,
        default_provider=eff_provider,
        default_model=final_model,
        default_reasoning_effort=reasoning_effort,
        request_model=request_model,
        fallback_model=fallback_model,
        failover_used=failover_used,
    )
    inp, cached, cache_write, out, reasoning = _reconcile_tokens(metrics, llm_calls_norm, llm_calls_raw)

    return {
        "turn_id": turn_id,
        "session_id": str(session_id) if session_id else None,
        "client_ip": ring.hash_ip(client_ip),
        "ts_utc": str(metrics.get("ts_utc") or _iso_utc_now()),
        "kind": "chat",
        "git_sha": str(metrics.get("git_sha") or "khong_ro"),
        "route": route_str,
        "outcome": outcome_str,
        "client_outcome": client_outcome,
        "client_summary": client_summary,
        "retracted_reason": retracted_reason,
        "refusal": refusal,
        "web_outcome": web_outcome,
        "sua_lich_n_hanh_dong": sua_lich_n_hanh_dong,
        "sua_lich_n_ap": sua_lich_n_ap,
        "status_code": status_code_int,
        "provider": final_provider,
        "model": final_model,
        "failover_used": failover_used,
        "total_ms": _num_or_none(metrics.get("total_ms")),
        "first_text_ms": _num_or_none(metrics.get("first_text_ms")),
        "user_query": user_query,
        "assistant_answer": answer_val,
        "embedding": embedding,
        "retrieval": retrieval,
        "reranker": reranker,
        "vision": None,
        "planner": planner,
        "web": web,
        "model_config": model_config,
        "cited_sources": cited_sources,
        "citation_check": citation_check,
        "tools_used": _extract_tools_used(metrics, trace=trace),
        "llm_calls": llm_calls_norm,
        "tokens": {
            "input": inp,
            "cached": cached,
            "cache_write": cache_write,
            "output": out,
            "reasoning": reasoning,
        },
        "usd": round(_num_or_none(metrics.get("usd")) or 0.0, 8),
        "saved_usd": estimate_prompt_cache_saved_usd(cached, cache_write, provider=eff_provider),
        "spans": _build_chat_spans(
            metrics,
            provider=eff_provider,
            request_model=request_model,
            failover_used=failover_used,
            n_docs_in=getattr(trace, "n_docs_in", None) if trace is not None else None,
        ),
        "feedback": None,
    }


def build_image_trace_entry(
    metrics: Mapping[str, Any],
    *,
    ring: LiveTraceRingBuffer,
    session_id: str | None = None,
    client_ip: str | None = None,
    candidates: list[Mapping[str, Any]] | None = None,
    calls: list[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a complete Live Trace dict for `/api/anh/ung_vien`."""
    total_ms = _num_or_none(metrics.get("ms_tong"))
    vision_ms = _num_or_none(metrics.get("vision_ms"))
    ms_xu_ly = _num_or_none(metrics.get("ms_xu_ly")) or 0.0
    ms_model = _num_or_none(metrics.get("ms_model")) or 0.0
    decision = str(metrics.get("vision_cascade_decision") or "off")
    n_llm_calls = _int_or_zero(metrics.get("n_llm_calls"))
    model = metrics.get("model")

    spans: list[dict[str, Any]] = []
    cursor = round(ms_xu_ly, 1)
    if decision != "off" or vision_ms is not None:
        _, cursor = _append_span(
            spans,
            kind="VISION_OOD",
            name="vision_ood_onnx",
            cursor_ms=cursor,
            duration_ms=vision_ms if vision_ms is not None else ms_model,
            total_ms=total_ms,
            attrs={
                "decision": decision,
                "n_ung_vien": metrics.get("n_ung_vien"),
                "ms_xu_ly": ms_xu_ly,
            },
        )
    if n_llm_calls > 0 or (decision in ("off", "escalate_vlm") and model != "vision_cascade_onnx"):
        vlm_ms = max(0.0, ms_model - (vision_ms or 0.0)) if vision_ms is not None else ms_model
        _append_span(
            spans,
            kind="LLM",
            name=f"vision_vlm {model or 'vlm'}",
            cursor_ms=cursor,
            duration_ms=vlm_ms,
            total_ms=total_ms,
            status="error" if metrics.get("outcome") == "loi_model" else "ok",
            attrs={
                "model": model,
                "n_llm_calls": n_llm_calls,
                "input_tokens": metrics.get("input_tokens"),
                "cached_tokens": metrics.get("cached_tokens"),
                "output_tokens": metrics.get("output_tokens"),
                "usd": _num_or_none(metrics.get("usd")),
            },
        )

    is_local = decision in ("direct_accept", "direct_reject") and n_llm_calls == 0
    cand_names = [
        str(c.get("ten") or c.get("id") or "")
        for c in (candidates or ())
        if isinstance(c, Mapping) and (c.get("ten") or c.get("id"))
    ]
    raw_img_calls = [c for c in (calls or ()) if isinstance(c, Mapping)]
    llm_calls_norm = [
        {
            "route": "anh",
            "model": c.get("model") or model,
            "provider": str(c.get("provider") or "openai"),
            "reasoning_effort": str(c["reasoning_effort"]) if c.get("reasoning_effort") else None,
            "ms": _num_or_none(c.get("ms")),
            "input_tokens": _int_or_zero(c.get("input_tokens")),
            "cached_tokens": _int_or_zero(c.get("cached_tokens")),
            "output_tokens": _int_or_zero(c.get("output_tokens")),
            "reasoning_tokens": _int_or_zero(c.get("reasoning_tokens")),
            "usd": round(_num_or_none(c.get("usd")) or 0.0, 8),
        }
        for c in raw_img_calls
    ]
    inp, cached, cache_write, out, reasoning = _reconcile_tokens(metrics, llm_calls_norm, raw_img_calls)

    img_outcome = str(metrics.get("outcome") or "unknown")
    img_status = int(metrics.get("status_code") or 0)
    if img_status >= 400 or img_outcome in _CLIENT_ERROR_OUTCOMES or img_outcome.startswith("loi_"):
        img_client_outcome = "error"
        img_client_summary = "Khách gặp lỗi khi nhận diện ảnh."
    elif img_outcome == "khong_nhan_ra":
        img_client_outcome = "refusal"
        img_client_summary = "Không nhận diện được địa danh/món ăn Huế trong ảnh."
    else:
        img_client_outcome = "answered"
        img_client_summary = (
            f"Nhận diện ảnh xong ({len(cand_names)} ứng viên)." if cand_names else "Đã xử lý nhận diện ảnh."
        )

    return {
        "turn_id": f"img_{secrets.token_urlsafe(9)}",
        "session_id": str(session_id) if session_id else None,
        "client_ip": ring.hash_ip(client_ip),
        "ts_utc": _iso_utc_now(),
        "kind": "anh",
        "git_sha": str(metrics.get("git_sha") or "khong_ro"),
        "route": "anh",
        "outcome": img_outcome,
        "client_outcome": img_client_outcome,
        "client_summary": img_client_summary,
        "retracted_reason": None,
        "sua_lich_n_hanh_dong": None,
        "sua_lich_n_ap": None,
        "status_code": img_status,
        "provider": "onnx_local" if is_local else "openai",
        "model": str(model) if model else None,
        "failover_used": False,
        "total_ms": total_ms,
        "first_text_ms": None,
        "user_query": None,
        "assistant_answer": None,
        "embedding": None,
        "retrieval": None,
        "reranker": None,
        "vision": {
            "decision": decision,
            "vision_ms": vision_ms,
            "ms_xu_ly": ms_xu_ly,
            "n_ung_vien": metrics.get("n_ung_vien"),
            "candidates": cand_names,
        },
        "planner": None,
        "web": None,
        "tools_used": (
            [
                {
                    "name": "vision_ood_onnx",
                    "mo_ta": TOOL_DESCRIPTIONS["vision_ood_onnx"],
                    "by": "code",
                    "args": {"decision": decision},
                    "output_preview": _sanitize_tool_output(
                        f"{decision} ({len(cand_names)} ứng viên): " + ", ".join(cand_names)
                        if cand_names
                        else f"{decision} ({metrics.get('n_ung_vien') or 0} ứng viên)"
                    ),
                    "ms": vision_ms,
                    "trang_thai": decision,
                    "tu_cache": False,
                    "n_ket_qua": metrics.get("n_ung_vien"),
                    "usd": 0.0,
                }
            ]
            if decision != "off"
            else []
        ),
        "llm_calls": llm_calls_norm,
        "tokens": {
            "input": inp,
            "cached": cached,
            "cache_write": cache_write,
            "output": out,
            "reasoning": reasoning,
        },
        "usd": round(_num_or_none(metrics.get("usd")) or 0.0, 8),
        "saved_usd": estimate_prompt_cache_saved_usd(cached, cache_write, provider="openai"),
        "spans": spans,
        "feedback": None,
    }


def _persist_trace_to_sqlite(state: Any, entry: Mapping[str, Any]) -> None:
    state_db = getattr(state, "state_db", None)
    record_fn = getattr(state_db, "record_trace_log", None)
    if callable(record_fn):
        try:
            record_fn(entry)
        except Exception:
            logger.warning("Failed to persist trace_log row to SQLite")


def _persist_trace_detail_to_sqlite(state: Any, trace_id: str, detail: Mapping[str, Any]) -> None:
    state_db = getattr(state, "state_db", None)
    record_fn = getattr(state_db, "record_trace_detail", None)
    if callable(record_fn):
        try:
            record_fn(trace_id, detail)
        except Exception:
            logger.warning("Failed to persist trace_detail row to SQLite")


def _redact_detail_text(value: Any, max_len: int | None = None) -> str:
    if value is None:
        return ""
    text = str(value)
    if not text:
        return ""
    text = _SECRET_VALUE_RE.sub("[REDACTED]", text)
    text = _EMAIL_RE.sub("[EMAIL]", text)
    text = _CARD_RE.sub("[THE]", text)
    text = _CCCD_12_RE.sub("[ID]", text)
    text = _VN_PHONE_RE.sub("[SDT]", text)
    text = _CMND_9_RE.sub("[ID]", text)
    if max_len is not None and len(text) > max_len:
        return text[: max_len - 1].rstrip() + "…"
    return text


def _scrub_detail_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {
            str(k): ("[REDACTED]" if str(k).strip().lower() in _SECRET_ARG_KEYS else _scrub_detail_value(v))
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_scrub_detail_value(item) for item in value]
    if isinstance(value, str):
        return _redact_detail_text(value)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return _redact_detail_text(value)


def _normalize_detail_input_items(raw_items: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in raw_items or ():
        if not isinstance(item, Mapping):
            continue
        out.append({
            "role": str(item["role"]) if item.get("role") is not None else None,
            "type": str(item["type"]) if item.get("type") is not None else None,
            "name": str(item["name"]) if item.get("name") is not None else None,
            "call_id": str(item["call_id"]) if item.get("call_id") is not None else None,
            "content": _redact_detail_text(item.get("content")),
        })
    return out


def _normalize_detail_tools_schema(raw_schema: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for tool in raw_schema or ():
        if not isinstance(tool, Mapping):
            continue
        name = tool.get("name")
        if not name:
            continue
        params = tool.get("parameters")
        out.append({
            "name": str(name),
            "description": _redact_detail_text(tool.get("description"), 300),
            "parameters": _scrub_detail_value(params) if params is not None else None,
        })
    return out


def _normalize_detail_output_items(raw_items: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in raw_items or ():
        if not isinstance(item, Mapping):
            continue
        out.append({
            "type": str(item["type"]) if item.get("type") is not None else None,
            "call_id": str(item["call_id"]) if item.get("call_id") is not None else None,
            "name": str(item["name"]) if item.get("name") is not None else None,
            "arguments": (
                _redact_detail_text(item.get("arguments"), MAX_TOOL_OUTPUT_FULL_CHARS)
                if item.get("arguments") is not None
                else None
            ),
            "content": (
                _redact_detail_text(item.get("content"), MAX_TOOL_OUTPUT_FULL_CHARS)
                if item.get("content") is not None
                else None
            ),
        })
    return out


def _build_detail_llm_steps(
    entry: Mapping[str, Any],
    metrics: Mapping[str, Any],
    trace: Any,
) -> list[dict[str, Any]]:
    vet = getattr(trace, "vet", None) if trace is not None else None
    vet_calls = [c for c in (vet.get("llm_calls") or ()) if isinstance(c, Mapping)] if isinstance(vet, Mapping) else []
    summary_calls = list(entry.get("llm_calls") or ())
    raw_calls = [c for c in (metrics.get("llm_calls") or ()) if isinstance(c, Mapping)]
    paired = _pair_llm_call_details(raw_calls, trace) if raw_calls else vet_calls

    steps: list[dict[str, Any]] = []
    total_len = max(len(summary_calls), len(paired))
    for idx in range(total_len):
        sc = summary_calls[idx] if idx < len(summary_calls) else {}
        dc = paired[idx] if idx < len(paired) else {}
        sys_prompt = dc.get("system_prompt")
        steps.append({
            "step": idx + 1,
            "route": sc.get("route") or dc.get("route") or entry.get("route"),
            "agent": dc.get("agent"),
            "model": sc.get("model") or dc.get("model") or entry.get("model"),
            "provider": sc.get("provider") or dc.get("provider") or entry.get("provider"),
            "reasoning_effort": sc.get("reasoning_effort") or dc.get("reasoning_effort"),
            "finish_reason": dc.get("finish_reason"),
            "ms": _num_or_none(sc.get("ms") if sc.get("ms") is not None else dc.get("ms")),
            "usd": round(_num_or_none(sc.get("usd") if sc.get("usd") is not None else dc.get("usd")) or 0.0, 8),
            "input_tokens": _int_or_zero(
                sc.get("input_tokens") if sc.get("input_tokens") is not None else dc.get("input_tokens")
            ),
            "cached_tokens": _int_or_zero(
                sc.get("cached_tokens") if sc.get("cached_tokens") is not None else dc.get("cached_tokens")
            ),
            "reasoning_tokens": _int_or_zero(
                sc.get("reasoning_tokens") if sc.get("reasoning_tokens") is not None else dc.get("reasoning_tokens")
            ),
            "output_tokens": _int_or_zero(
                sc.get("output_tokens") if sc.get("output_tokens") is not None else dc.get("output_tokens")
            ),
            "system_prompt": _redact_detail_text(sys_prompt, 16_000) if sys_prompt else None,
            "tools_schema": _normalize_detail_tools_schema(dc.get("tools_schema")),
            "input_items": _normalize_detail_input_items(dc.get("input_items")),
            "output_items": _normalize_detail_output_items(dc.get("output_items")),
        })
    return steps


def _collect_tool_outputs_by_call_id(llm_steps: list[dict[str, Any]]) -> dict[str, str]:
    outputs: dict[str, str] = {}
    for step in llm_steps:
        for item in step.get("input_items") or ():
            if item.get("type") == "function_call_output" and item.get("call_id"):
                cid = str(item["call_id"])
                if cid not in outputs and item.get("content") is not None:
                    outputs[cid] = _redact_detail_text(item["content"], MAX_TOOL_OUTPUT_FULL_CHARS)
    return outputs


def _tool_timeline_item(
    idx: int,
    tool: Mapping[str, Any],
    *,
    call_id: str | None = None,
    raw_args: Any = None,
    full_output: str | None = None,
) -> dict[str, Any]:
    name = str(tool.get("name") or "tool")
    args_val = _scrub_detail_value(raw_args) if raw_args is not None else tool.get("args")
    out_text = full_output if full_output is not None else tool.get("output_preview")
    out_full = _redact_detail_text(out_text, MAX_TOOL_OUTPUT_FULL_CHARS) if out_text else None
    summary = _compact_snippet(out_full, 200) if out_full else (tool.get("mo_ta") or name)
    status_raw = str(tool.get("trang_thai") or "ok")
    return {
        "idx": idx,
        "kind": "tool_call",
        "title": name,
        "by": "code" if tool.get("by") == "code" else "model",
        "ms": _num_or_none(tool.get("ms")),
        "status": "error" if status_raw == "loi" else status_raw,
        "call_id": call_id,
        "name": name,
        "args": args_val,
        "output_full": out_full,
        "summary": summary,
    }


def _is_pre_tool(tool: Mapping[str, Any]) -> bool:
    tname = str(tool.get("name") or "")
    return tname.endswith("_san") or tname in ("lich_san", "su_kien_san", "khoang_cach_san")


def _llm_timeline_item(
    idx: int,
    step: Mapping[str, Any],
    fn_calls: list[dict[str, Any]],
) -> dict[str, Any]:
    out_items = step.get("output_items") or []
    msg_parts = [
        str(oi.get("content") or "")
        for oi in out_items
        if oi.get("type") == "message" and oi.get("content")
    ]
    out_full_parts: list[str] = []
    if msg_parts:
        out_full_parts.append("\n".join(msg_parts))
    for fc in fn_calls:
        out_full_parts.append(f"call {fc.get('name')}({fc.get('arguments') or ''})")
    out_full = (
        _redact_detail_text("\n".join(out_full_parts), MAX_TOOL_OUTPUT_FULL_CHARS)
        if out_full_parts
        else None
    )
    if fn_calls:
        summary = "Gọi công cụ: " + ", ".join(str(fc.get("name") or "?") for fc in fn_calls)
    elif msg_parts:
        summary = _compact_snippet(msg_parts[0], 200)
    else:
        summary = f"{step.get('input_tokens', 0)} in / {step.get('output_tokens', 0)} out tokens"
    return {
        "idx": idx,
        "kind": "llm_call",
        "title": f"{step.get('agent') or step.get('route') or 'llm'} ({step.get('model') or '?'})",
        "by": "model",
        "ms": step.get("ms"),
        "status": "ok",
        "call_id": fn_calls[0].get("call_id") if fn_calls else None,
        "name": step.get("agent") or step.get("route"),
        "args": [fc.get("name") for fc in fn_calls] if fn_calls else None,
        "output_full": out_full,
        "summary": summary,
    }


def _parse_fn_args(raw_args: Any) -> Any:
    if isinstance(raw_args, str):
        try:
            return json.loads(raw_args)
        except ValueError:
            return raw_args
    return raw_args


def _build_agent_timeline(
    llm_steps: list[dict[str, Any]],
    tools_used: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    outputs_by_call_id = _collect_tool_outputs_by_call_id(llm_steps)
    tools_by_name: dict[str, deque[tuple[int, dict[str, Any]]]] = defaultdict(deque)
    used_indices: set[int] = set()
    for pos, tool in enumerate(tools_used):
        tools_by_name[str(tool.get("name") or "")].append((pos, tool))

    def _pop_tool(name: str) -> dict[str, Any] | None:
        bucket = tools_by_name.get(name)
        while bucket:
            pos, tool = bucket.popleft()
            if pos not in used_indices:
                used_indices.add(pos)
                return tool
        return None

    timeline: list[dict[str, Any]] = []
    for pos, tool in enumerate(tools_used):
        if _is_pre_tool(tool) and pos not in used_indices:
            used_indices.add(pos)
            timeline.append(_tool_timeline_item(len(timeline) + 1, tool))

    for step in llm_steps:
        fn_calls = [oi for oi in (step.get("output_items") or []) if oi.get("type") == "function_call"]
        timeline.append(_llm_timeline_item(len(timeline) + 1, step, fn_calls))
        for fc in fn_calls:
            fname = str(fc.get("name") or "")
            cid = fc.get("call_id")
            matched_tool = _pop_tool(fname) or {"name": fname, "by": "model", "trang_thai": "ok"}
            full_out = outputs_by_call_id.get(str(cid)) if cid else None
            timeline.append(
                _tool_timeline_item(
                    len(timeline) + 1,
                    matched_tool,
                    call_id=str(cid) if cid else None,
                    raw_args=_parse_fn_args(fc.get("arguments")),
                    full_output=full_out,
                )
            )

    for pos, tool in enumerate(tools_used):
        if pos not in used_indices:
            used_indices.add(pos)
            timeline.append(_tool_timeline_item(len(timeline) + 1, tool))

    return timeline


def _build_context_budget(
    entry: Mapping[str, Any],
    llm_steps: list[dict[str, Any]],
) -> dict[str, Any]:
    tokens = entry.get("tokens") if isinstance(entry.get("tokens"), Mapping) else {}
    total_input_tokens = (
        sum(_int_or_zero(s.get("input_tokens")) for s in llm_steps) or _int_or_zero(tokens.get("input"))
    )
    cached_tokens = (
        sum(_int_or_zero(s.get("cached_tokens")) for s in llm_steps) or _int_or_zero(tokens.get("cached"))
    )
    cache_hit_pct = round((cached_tokens / total_input_tokens) * 100.0, 1) if total_input_tokens > 0 else 0.0

    main_step: dict[str, Any] = {}
    if llm_steps:
        main_step = max(
            llm_steps,
            key=lambda s: (_int_or_zero(s.get("input_tokens")), 1 if s.get("route") == "tro_ly_hue" else 0),
        )

    sys_chars = len(str(main_step.get("system_prompt") or ""))
    tools_chars = (
        len(json.dumps(main_step.get("tools_schema") or [], ensure_ascii=False))
        if main_step.get("tools_schema")
        else 0
    )
    history_chars = 0
    tool_results_chars = 0
    user_query_chars = 0

    input_items = list(main_step.get("input_items") or ())
    if input_items:
        last_user_idx = -1
        for i, item in enumerate(input_items):
            if item.get("role") == "user":
                last_user_idx = i
        for i, item in enumerate(input_items):
            content_len = len(str(item.get("content") or ""))
            if item.get("type") == "function_call_output":
                tool_results_chars += content_len
            elif i == last_user_idx:
                user_query_chars += content_len
            elif item.get("role") in ("user", "assistant"):
                history_chars += content_len
    else:
        user_query_chars = len(str(entry.get("user_query") or ""))

    raw_segments = [
        ("system_prompt", "System Prompt", sys_chars),
        ("tools_schema", "Tools Schema", tools_chars),
        ("history", "Lịch sử hội thoại", history_chars),
        ("tool_results", "Kết quả công cụ", tool_results_chars),
        ("user_query", "Câu hỏi người dùng", user_query_chars),
    ]
    est_list = [max(0, round(chars / 4)) for _, _, chars in raw_segments]
    est_total = sum(est_list)
    segments = [
        {
            "key": key,
            "label": label,
            "chars": chars,
            "est_tokens": est,
            "pct": round((est / est_total) * 100.0, 1) if est_total > 0 else 0.0,
        }
        for (key, label, chars), est in zip(raw_segments, est_list)
    ]
    return {
        "total_input_tokens": total_input_tokens,
        "cached_tokens": cached_tokens,
        "cache_hit_pct": cache_hit_pct,
        "segments": segments,
    }


def _build_decision_audit(
    entry: Mapping[str, Any],
    metrics: Mapping[str, Any],
    trace: Any,
) -> dict[str, Any]:
    route = str(entry.get("route") or "khong_ro")
    if metrics.get("emergency_by"):
        route_reason = f"emergency_by:{metrics.get('emergency_by')}"
    elif metrics.get("route_error"):
        route_reason = f"route_error:{metrics.get('route_error')}"
    elif trace is not None and getattr(trace, "fixed_outcome", None):
        route_reason = f"fixed_outcome:{getattr(trace, 'fixed_outcome')}"
    else:
        route_reason = f"router:{route}"

    web_info = entry.get("web") if isinstance(entry.get("web"), Mapping) else None
    web_tools = [t for t in (entry.get("tools_used") or ()) if isinstance(t, Mapping) and t.get("name") == "tra_web"]
    web_triggered = bool(web_info is not None or entry.get("web_outcome") is not None or web_tools)
    if web_triggered:
        web_reason = str(entry.get("web_outcome") or (web_info or {}).get("outcome") or "triggered")
    else:
        web_reason = "not_triggered"

    cc = entry.get("citation_check") if isinstance(entry.get("citation_check"), Mapping) else {}
    cc_err = cc.get("loi_kiem")
    cc_status = "error" if cc_err else "ok"
    cc_detail = (
        f"n_cited={cc.get('n_cited', 0)}, n_context={cc.get('n_context')}, loi={cc_err}"
        if cc
        else "Chưa có dữ liệu kiểm trích dẫn."
    )

    tt_kiem = getattr(trace, "thoi_tiet_kiem", None) if trace is not None else None
    ksg = cc.get("kiem_so_go") if isinstance(cc.get("kiem_so_go"), Mapping) else None
    if tt_kiem:
        tt_status = "warn"
        tt_detail = f"Phát hiện {len(tt_kiem)} số thời tiết cần kiểm: " + "; ".join(str(x) for x in tt_kiem[:3])
    elif ksg and ksg.get("n_thoi_tiet"):
        tt_status = "warn"
        tt_detail = f"Đã gỡ/kiểm {ksg.get('n_thoi_tiet')} mục số thời tiết."
    elif trace is not None and getattr(trace, "thoi_tiet", None) is not None:
        tt_status = "ok"
        tt_detail = "Số thời tiết khớp dữ liệu Open-Meteo."
    else:
        tt_status = "skipped"
        tt_detail = "Không áp dụng kiểm số thời tiết ở lượt này."

    tt_noi = getattr(trace, "thoi_tiet_noi", None) if trace is not None else None
    if tt_noi:
        tt_noi_status = "applied"
        tt_noi_detail = _compact_snippet(str(tt_noi), 180)
    else:
        tt_noi_status = "skipped"
        tt_noi_detail = "Không nối khối thời tiết cố định."

    retrieval = entry.get("retrieval") if isinstance(entry.get("retrieval"), Mapping) else {}
    reranker = entry.get("reranker") if isinstance(entry.get("reranker"), Mapping) else {}
    model_cfg = entry.get("model_config") if isinstance(entry.get("model_config"), Mapping) else {}
    n_docs = retrieval.get("n_docs_out")
    if n_docs is None:
        n_docs = len(retrieval.get("docs") or ())

    return {
        "route": route,
        "route_reason": route_reason,
        "web_gate": {"triggered": web_triggered, "reason": web_reason},
        "guardrails": [
            {"name": "citation_check", "status": cc_status, "detail": cc_detail},
            {"name": "so_thoi_tiet", "status": tt_status, "detail": tt_detail},
            {"name": "thoi_tiet_noi", "status": tt_noi_status, "detail": tt_noi_detail},
        ],
        "retrieval": {
            "mode": retrieval.get("treatment") or model_cfg.get("retrieval_treatment"),
            "rerank_applied": bool(reranker.get("applied", False)),
            "n_docs": _int_or_zero(n_docs),
        },
    }


def build_chat_trace_detail(
    entry: Mapping[str, Any],
    metrics: Mapping[str, Any],
    *,
    trace: Any = None,
) -> dict[str, Any]:
    """Build the lazy-loaded deep X-Ray detail payload separate from the lightweight trace list summary."""
    trace_id = str(entry.get("turn_id") or "")
    llm_steps = _build_detail_llm_steps(entry, metrics, trace)
    tools_used = [t for t in (entry.get("tools_used") or ()) if isinstance(t, Mapping)]
    agent_timeline = _build_agent_timeline(llm_steps, tools_used)
    context_budget = _build_context_budget(entry, llm_steps)
    decision_audit = _build_decision_audit(entry, metrics, trace)
    tokens = entry.get("tokens") if isinstance(entry.get("tokens"), Mapping) else {}
    sum_in = sum(_int_or_zero(s.get("input_tokens")) for s in llm_steps) or _int_or_zero(tokens.get("input"))
    sum_cached = sum(_int_or_zero(s.get("cached_tokens")) for s in llm_steps) or _int_or_zero(tokens.get("cached"))
    sum_reasoning = (
        sum(_int_or_zero(s.get("reasoning_tokens")) for s in llm_steps)
        or _int_or_zero(tokens.get("reasoning"))
    )
    sum_out = sum(_int_or_zero(s.get("output_tokens")) for s in llm_steps) or _int_or_zero(tokens.get("output"))
    sum_usd = _num_or_none(entry.get("usd"))
    if not sum_usd and llm_steps:
        sum_usd = sum(_num_or_none(s.get("usd")) or 0.0 for s in llm_steps)
    return {
        "trace_id": trace_id,
        "available": True,
        "summary_totals": {
            "input_tokens": sum_in,
            "cached_tokens": sum_cached,
            "reasoning_tokens": sum_reasoning,
            "output_tokens": sum_out,
            "usd": round(sum_usd or 0.0, 8),
            "total_ms": _num_or_none(entry.get("total_ms")),
        },
        "llm_steps": llm_steps,
        "agent_timeline": agent_timeline,
        "context_budget": context_budget,
        "decision_audit": decision_audit,
    }


def record_chat_live_trace(
    state: Any,
    metrics: Mapping[str, Any],
    *,
    trace: Any = None,
    session_id: str | None = None,
    client_ip: str | None = None,
    raw_query: str | None = None,
    assistant_answer: str | None = None,
    provider: str | None = None,
    request_model: str | None = None,
    fallback_model: str | None = None,
) -> None:
    """Fail-open helper to push a completed chat turn into RAM ring-buffer & SQLite `trace_logs` + `trace_details`."""
    ring = getattr(state, "live_traces", None)
    if not isinstance(ring, LiveTraceRingBuffer) or not ring.enabled:
        return
    try:
        entry = build_chat_trace_entry(
            metrics,
            ring=ring,
            state=state,
            trace=trace,
            session_id=session_id,
            client_ip=client_ip,
            raw_query=raw_query,
            assistant_answer=assistant_answer,
            provider=provider,
            request_model=request_model,
            fallback_model=fallback_model,
        )
        ring.record(entry)
        _persist_trace_to_sqlite(state, entry)
        detail = build_chat_trace_detail(entry, metrics, trace=trace)
        ring.record_detail(entry["turn_id"], detail)
        _persist_trace_detail_to_sqlite(state, entry["turn_id"], detail)
    except Exception:
        logger.warning("Failed to record chat live trace")


def record_image_live_trace(
    state: Any,
    metrics: Mapping[str, Any],
    *,
    session_id: str | None = None,
    client_ip: str | None = None,
    candidates: list[Mapping[str, Any]] | None = None,
    calls: list[Mapping[str, Any]] | None = None,
) -> None:
    """Fail-open helper to push a completed image turn into RAM ring-buffer & SQLite `trace_logs`."""
    ring = getattr(state, "live_traces", None)
    if not isinstance(ring, LiveTraceRingBuffer) or not ring.enabled:
        return
    try:
        entry = build_image_trace_entry(
            metrics,
            ring=ring,
            session_id=session_id,
            client_ip=client_ip,
            candidates=candidates,
            calls=calls,
        )
        ring.record(entry)
        _persist_trace_to_sqlite(state, entry)
    except Exception:
        logger.warning("Failed to record image live trace")
