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
import logging
import os
import re
import secrets
import threading
import time
import unicodedata
from collections import Counter, deque
from collections.abc import Callable, Mapping
from datetime import datetime, timezone
from typing import Any

from llm.pricing import PRICES_PER_M

logger = logging.getLogger("api")

LIVE_TRACE_RING_ENV = "HUE_LIVE_TRACE_RING"
LIVE_TRACE_SHOW_TEXT_ENV = "HUE_LIVE_TRACE_SHOW_TEXT"
LIVE_TRACE_CAPACITY = 500
LIVE_TRACE_TTL_MINUTES = 60
MAX_PREVIEW_CHARS = 240
MAX_ANSWER_CHARS = 4000
MAX_SNIPPET_CHARS = 280
MAX_RETRIEVAL_DOCS = 20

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
        self._items: deque[tuple[float, dict[str, Any]]] = deque(maxlen=self.capacity)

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

    def record(self, entry: Mapping[str, Any]) -> None:
        if not self.enabled:
            return
        now = self._clock()
        stored = copy.deepcopy(dict(entry))
        with self._lock:
            self._prune_locked(now)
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


def _extract_tools_used(metrics: Mapping[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for tool in metrics.get("tools") or ():
        if not isinstance(tool, Mapping):
            continue
        name = str(tool.get("name") or "").strip()
        if not name:
            continue
        out.append({
            "name": name,
            "ms": _num_or_none(tool.get("ms")),
            "trang_thai": tool.get("trang_thai") or ("loi" if tool.get("loi") else "ok"),
            "tu_cache": bool(tool.get("tu_cache", False)),
            "n_ket_qua": tool.get("n_ket_qua") if tool.get("n_ket_qua") is not None else tool.get("n_new"),
            "usd": _num_or_none(tool.get("usd")),
        })
    return out


def _extract_llm_calls(
    metrics: Mapping[str, Any],
    *,
    default_model: str | None,
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for call in metrics.get("llm_calls") or ():
        if not isinstance(call, Mapping):
            continue
        out.append({
            "route": call.get("route") or metrics.get("route"),
            "model": call.get("model") or default_model,
            "ms": _num_or_none(call.get("ms")),
            "input_tokens": _int_or_zero(call.get("input_tokens")),
            "cached_tokens": _int_or_zero(call.get("cached_tokens")),
            "output_tokens": _int_or_zero(call.get("output_tokens")),
            "reasoning_tokens": _int_or_zero(call.get("reasoning_tokens")),
            "usd": round(_num_or_none(call.get("usd")) or 0.0, 8),
        })
    return out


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

    inp = _int_or_zero(metrics.get("input_tokens"))
    cached = _int_or_zero(metrics.get("cached_tokens"))
    cache_write = _int_or_zero(metrics.get("cache_write_tokens"))
    out = _int_or_zero(metrics.get("output_tokens"))
    reasoning = _int_or_zero(metrics.get("reasoning_tokens"))
    turn_id = str(metrics.get("turn_id") or f"tr_{secrets.token_urlsafe(9)}")

    answer_text = assistant_answer
    if answer_text is None and trace is not None:
        answer_text = getattr(trace, "answer", None)

    show_text = ring.show_text
    user_query = _truncate_text(raw_query, MAX_ANSWER_CHARS) if show_text else None
    answer_val = _truncate_text(answer_text, MAX_ANSWER_CHARS) if show_text else None

    embedding, retrieval, reranker = _extract_embedding_retrieval_reranker(state, metrics, trace)
    planner, web = _extract_planner_web(metrics)
    refusal = bool(metrics.get("refusal"))
    web_outcome_raw = metrics.get("web_outcome")
    if web_outcome_raw is None and isinstance(web, Mapping):
        web_outcome_raw = web.get("outcome")
    web_outcome = str(web_outcome_raw) if web_outcome_raw is not None else None
    sua_lich_raw = metrics.get("sua_lich")
    if sua_lich_raw is None and trace is not None:
        sua_lich_raw = getattr(trace, "sua", None)
    sua_lich_n_hanh_dong: int | None = None
    if isinstance(sua_lich_raw, Mapping):
        n_hd = sua_lich_raw.get("n_hanh_dong")
        if isinstance(n_hd, int) and not isinstance(n_hd, bool):
            sua_lich_n_hanh_dong = n_hd

    return {
        "turn_id": turn_id,
        "session_id": str(session_id) if session_id else None,
        "client_ip": (client_ip or "unknown").strip() or "unknown",
        "ts_utc": str(metrics.get("ts_utc") or _iso_utc_now()),
        "kind": "chat",
        "git_sha": str(metrics.get("git_sha") or "khong_ro"),
        "route": str(metrics.get("route") or "khong_ro"),
        "outcome": str(metrics.get("outcome") or "unknown"),
        "refusal": refusal,
        "web_outcome": web_outcome,
        "sua_lich_n_hanh_dong": sua_lich_n_hanh_dong,
        "status_code": int(metrics.get("status_code") or 0),
        "provider": "openrouter" if failover_used else eff_provider,
        "model": str(resp_model) if resp_model else None,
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
        "tools_used": _extract_tools_used(metrics),
        "llm_calls": _extract_llm_calls(metrics, default_model=str(resp_model) if resp_model else None),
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

    inp = _int_or_zero(metrics.get("input_tokens"))
    cached = _int_or_zero(metrics.get("cached_tokens"))
    out = _int_or_zero(metrics.get("output_tokens"))
    reasoning = _int_or_zero(metrics.get("reasoning_tokens"))
    is_local = decision in ("direct_accept", "direct_reject") and n_llm_calls == 0
    cand_names = [
        str(c.get("ten") or c.get("id") or "")
        for c in (candidates or ())
        if isinstance(c, Mapping) and (c.get("ten") or c.get("id"))
    ]
    llm_calls_norm = [
        {
            "route": "anh",
            "model": c.get("model") or model,
            "ms": _num_or_none(c.get("ms")),
            "input_tokens": _int_or_zero(c.get("input_tokens")),
            "cached_tokens": _int_or_zero(c.get("cached_tokens")),
            "output_tokens": _int_or_zero(c.get("output_tokens")),
            "reasoning_tokens": _int_or_zero(c.get("reasoning_tokens")),
            "usd": round(_num_or_none(c.get("usd")) or 0.0, 8),
        }
        for c in (calls or ())
        if isinstance(c, Mapping)
    ]

    return {
        "turn_id": f"img_{secrets.token_urlsafe(9)}",
        "session_id": str(session_id) if session_id else None,
        "client_ip": (client_ip or "unknown").strip() or "unknown",
        "ts_utc": _iso_utc_now(),
        "kind": "anh",
        "git_sha": str(metrics.get("git_sha") or "khong_ro"),
        "route": "anh",
        "outcome": str(metrics.get("outcome") or "unknown"),
        "status_code": int(metrics.get("status_code") or 0),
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
            "cache_write": 0,
            "output": out,
            "reasoning": reasoning,
        },
        "usd": round(_num_or_none(metrics.get("usd")) or 0.0, 8),
        "saved_usd": estimate_prompt_cache_saved_usd(cached, 0, provider="openai"),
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
    """Fail-open helper to push a completed chat turn into RAM ring-buffer & SQLite `trace_logs`."""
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
