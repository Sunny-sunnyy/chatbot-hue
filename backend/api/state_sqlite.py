"""Optional local SQLite WAL persistence for conversation state, topic profiles, QR scans, and LLM turns.

Activated ONLY when env var `HUE_STATE_DB_PATH` is set (e.g. `/app/state/hue_state.sqlite3`
on EC2 EBS). When unset, the app stays 100% in-memory with zero disk writes.
Optional single-writer async batching (`async_writes=True` or `HUE_SQLITE_ASYNC_WRITES=1`)
moves `commit()` off the caller thread; callers needing immediate read-after-write visibility
call `flush()` (and `close()` always drains before `PRAGMA wal_checkpoint(TRUNCATE)`).
Never uses `pickle`; never uploads or logs user conversation content.
"""
from __future__ import annotations

import json
import logging
import math
import os
import queue
import sqlite3
import threading
import time
import zlib
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from api.live_trace import (
    estimate_prompt_cache_saved_usd,
    summarize_sessions_from_entries,
)

if TYPE_CHECKING:
    from api.conversations import Conversation

logger = logging.getLogger("api")

STATE_DB_PATH_ENV = "HUE_STATE_DB_PATH"
STATE_DB_ASYNC_WRITES_ENV = "HUE_SQLITE_ASYNC_WRITES"
DEFAULT_WRITE_QUEUE_SIZE = 1024
DEFAULT_BATCH_WINDOW_S = 0.05
DEFAULT_FLUSH_TIMEOUT_S = 5.0
_TRUTHY = frozenset({"1", "true", "yes"})

_OP_UPSERT_CONV = "upsert_conv"
_OP_DELETE_CONVS = "delete_convs"
_OP_SAVE_TOPIC = "save_topic"
_OP_INC_QR = "inc_qr"
_OP_RECORD_LLM_TURN = "record_llm_turn"
_OP_RECORD_TRACE_LOG = "record_trace_log"
_OP_RECORD_TRACE_DETAIL = "record_trace_detail"
_OP_ATTACH_TRACE_FEEDBACK = "attach_trace_feedback"
_OP_FLUSH = "flush"
_OP_STOP = "stop"
TRACE_LOGS_MAX_ROWS = 500
TRACE_DETAILS_MAX_ROWS = 300

LLM_TURN_COLUMNS = (
    "turn_id",
    "ts_utc",
    "gen_ai_system",
    "gen_ai_request_model",
    "gen_ai_response_model",
    "gen_ai_usage_input_tokens",
    "gen_ai_usage_output_tokens",
    "gen_ai_usage_cached_tokens",
    "gen_ai_usage_reasoning_tokens",
    "route",
    "outcome",
    "status_code",
    "total_ms",
    "first_text_ms",
    "usd",
    "n_llm_calls",
    "has_web_section",
    "git_sha",
)
_NON_ERROR_OUTCOMES = frozenset({
    "success",
    "out_of_scope",
    "emergency",
    "hoi_lai",
    "clarify_ambiguous",
    "sua_the",
    "lam_thay",
    "lap_lich_nhap",
    "max_turns",
    "refusal_no_sources",
    "client_disconnected",
})
_NO_LATENCY_OUTCOMES = frozenset({"client_disconnected"})

_UPSERT_CONV_SQL = (
    "INSERT INTO conversations (conversation_id, expires_at_unix, updated_at_unix, payload_json) "
    "VALUES (?, ?, ?, ?) "
    "ON CONFLICT(conversation_id) DO UPDATE SET "
    "expires_at_unix = excluded.expires_at_unix, "
    "updated_at_unix = excluded.updated_at_unix, "
    "payload_json = excluded.payload_json"
)
_DELETE_CONV_SQL = "DELETE FROM conversations WHERE conversation_id = ?"
_UPSERT_TOPIC_SQL = (
    "INSERT INTO topic_profile_cache (topic_code, git_sha, updated_at_unix, events_json, doc_json) "
    "VALUES (?, ?, ?, ?, ?) "
    "ON CONFLICT(topic_code) DO UPDATE SET "
    "git_sha = excluded.git_sha, "
    "updated_at_unix = excluded.updated_at_unix, "
    "events_json = COALESCE(excluded.events_json, topic_profile_cache.events_json), "
    "doc_json = COALESCE(excluded.doc_json, topic_profile_cache.doc_json)"
)
_INC_QR_SQL = (
    "INSERT INTO qr_scans (ma, ngay, luot) VALUES (?, ?, ?) "
    "ON CONFLICT(ma, ngay) DO UPDATE SET luot = luot + excluded.luot"
)
_INSERT_LLM_TURN_SQL = (
    f"INSERT INTO llm_turns ({', '.join(LLM_TURN_COLUMNS)}) "
    f"VALUES ({', '.join('?' for _ in LLM_TURN_COLUMNS)})"
)
_INSERT_TRACE_LOG_SQL = (
    "INSERT OR REPLACE INTO trace_logs ("
    "turn_id, session_id, client_ip, ts_utc, kind, route, outcome, status_code, "
    "git_sha, total_ms, usd, input_tokens, output_tokens, feedback, payload_json"
    ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
)
_PRUNE_TRACE_LOGS_SQL = (
    "DELETE FROM trace_logs WHERE turn_id NOT IN ("
    "SELECT turn_id FROM trace_logs ORDER BY ts_utc DESC, rowid DESC LIMIT ?"
    ")"
)
_UPSERT_TRACE_DETAIL_SQL = (
    "INSERT OR REPLACE INTO trace_details (trace_id, created_at, detail_gz) VALUES (?, ?, ?)"
)
_PRUNE_TRACE_DETAILS_SQL = (
    "DELETE FROM trace_details WHERE trace_id NOT IN ("
    "SELECT trace_id FROM trace_details ORDER BY created_at DESC, rowid DESC LIMIT ?"
    ")"
)

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS conversations (
    conversation_id TEXT PRIMARY KEY,
    expires_at_unix REAL NOT NULL,
    updated_at_unix REAL NOT NULL,
    payload_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_conversations_expires
    ON conversations (expires_at_unix);
CREATE TABLE IF NOT EXISTS topic_profile_cache (
    topic_code TEXT PRIMARY KEY,
    git_sha TEXT NOT NULL,
    updated_at_unix REAL NOT NULL,
    events_json TEXT,
    doc_json TEXT
);
CREATE TABLE IF NOT EXISTS qr_scans (
    ma TEXT NOT NULL,
    ngay TEXT NOT NULL,
    luot INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (ma, ngay)
);
CREATE TABLE IF NOT EXISTS llm_turns (
    turn_id TEXT,
    ts_utc TEXT NOT NULL,
    gen_ai_system TEXT,
    gen_ai_request_model TEXT,
    gen_ai_response_model TEXT,
    gen_ai_usage_input_tokens INTEGER,
    gen_ai_usage_output_tokens INTEGER,
    gen_ai_usage_cached_tokens INTEGER,
    gen_ai_usage_reasoning_tokens INTEGER,
    route TEXT,
    outcome TEXT,
    status_code INTEGER,
    total_ms REAL,
    first_text_ms REAL,
    usd REAL,
    n_llm_calls INTEGER,
    has_web_section INTEGER NOT NULL DEFAULT 0,
    git_sha TEXT
);
CREATE INDEX IF NOT EXISTS idx_llm_turns_ts_utc
    ON llm_turns (ts_utc);
CREATE INDEX IF NOT EXISTS idx_llm_turns_route
    ON llm_turns (route);
CREATE TABLE IF NOT EXISTS trace_logs (
    turn_id TEXT PRIMARY KEY,
    session_id TEXT,
    client_ip TEXT,
    ts_utc TEXT NOT NULL,
    kind TEXT NOT NULL,
    route TEXT,
    outcome TEXT,
    status_code INTEGER,
    git_sha TEXT,
    total_ms REAL,
    usd REAL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    feedback TEXT,
    payload_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_trace_logs_ts_utc
    ON trace_logs (ts_utc DESC);
CREATE INDEX IF NOT EXISTS idx_trace_logs_session
    ON trace_logs (session_id);
CREATE INDEX IF NOT EXISTS idx_trace_logs_client_ip
    ON trace_logs (client_ip);
CREATE TABLE IF NOT EXISTS trace_details (
    trace_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    detail_gz BLOB NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_trace_details_created_at
    ON trace_details (created_at DESC);
"""


def state_db_path_from_env(env_name: str = STATE_DB_PATH_ENV) -> Path | None:
    """Return configured SQLite state path from environment, or None when disabled."""
    raw = os.getenv(env_name, "").strip()
    return Path(raw) if raw else None


def async_writes_from_env(env_name: str = STATE_DB_ASYNC_WRITES_ENV) -> bool:
    """Return True when async single-writer batching is enabled via environment."""
    return os.getenv(env_name, "").strip().lower() in _TRUTHY


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _opt_str(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped or None


_SQLITE_INT64_MIN = -(1 << 63)
_SQLITE_INT64_MAX = (1 << 63) - 1


def _opt_int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        try:
            int_val = int(value)
        except (ValueError, OverflowError):
            return None
    else:
        int_val = value
    return int_val if _SQLITE_INT64_MIN <= int_val <= _SQLITE_INT64_MAX else None


def _opt_float(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        flt = float(value)
    except OverflowError:
        return None
    return flt if math.isfinite(flt) else None


def _normalize_llm_turn(payload: object) -> tuple | None:
    """Whitelist and coerce the 18 0-PII OTel GenAI `llm_turns` fields into a row tuple."""
    if not isinstance(payload, Mapping):
        return None
    ts_utc = _opt_str(payload.get("ts_utc")) or _utc_now_iso()
    return (
        _opt_str(payload.get("turn_id")),
        ts_utc,
        _opt_str(payload.get("gen_ai_system")),
        _opt_str(payload.get("gen_ai_request_model")),
        _opt_str(payload.get("gen_ai_response_model")),
        _opt_int(payload.get("gen_ai_usage_input_tokens")),
        _opt_int(payload.get("gen_ai_usage_output_tokens")),
        _opt_int(payload.get("gen_ai_usage_cached_tokens")),
        _opt_int(payload.get("gen_ai_usage_reasoning_tokens")),
        _opt_str(payload.get("route")),
        _opt_str(payload.get("outcome")),
        _opt_int(payload.get("status_code")),
        _opt_float(payload.get("total_ms")),
        _opt_float(payload.get("first_text_ms")),
        _opt_float(payload.get("usd")),
        _opt_int(payload.get("n_llm_calls")),
        1 if bool(payload.get("has_web_section")) else 0,
        _opt_str(payload.get("git_sha")),
    )


def _normalize_trace_log(entry: object) -> tuple | None:
    """Normalize a Live Trace dict into a `trace_logs` row tuple."""
    if not isinstance(entry, Mapping):
        return None
    turn_id = _opt_str(entry.get("turn_id"))
    if turn_id is None:
        return None
    ts_utc = _opt_str(entry.get("ts_utc")) or _utc_now_iso()
    kind = _opt_str(entry.get("kind")) or "chat"
    tokens = entry.get("tokens") if isinstance(entry.get("tokens"), Mapping) else {}
    payload_json = json.dumps(dict(entry), ensure_ascii=False)
    return (
        turn_id,
        _opt_str(entry.get("session_id")),
        _opt_str(entry.get("client_ip")),
        ts_utc,
        kind,
        _opt_str(entry.get("route")),
        _opt_str(entry.get("outcome")),
        _opt_int(entry.get("status_code")),
        _opt_str(entry.get("git_sha")),
        _opt_float(entry.get("total_ms")),
        _opt_float(entry.get("usd")),
        _opt_int(tokens.get("input")),
        _opt_int(tokens.get("output")),
        _opt_str(entry.get("feedback")),
        payload_json,
    )


def _coalesce_batch(
    batch: list[tuple],
) -> tuple[
    dict[str, tuple[float, float, str] | None],
    list[tuple[str, str, float, str | None, str | None]],
    dict[tuple[str, str], int],
    list[tuple],
    list[tuple],
    list[tuple[str, str]],
    list[tuple[str, str, bytes]],
]:
    """Coalesce queued batch ops: latest state per `conversation_id`, summed `(ma, ngay)` QR counts."""
    conv_ops: dict[str, tuple[float, float, str] | None] = {}
    topic_ops: list[tuple[str, str, float, str | None, str | None]] = []
    qr_deltas: dict[tuple[str, str], int] = {}
    llm_turns: list[tuple] = []
    trace_logs: list[tuple] = []
    trace_feedbacks: list[tuple[str, str]] = []
    trace_details: list[tuple[str, str, bytes]] = []
    for item in batch:
        op, data = item[0], item[1]
        if op == _OP_UPSERT_CONV:
            cid, expires_at, updated_at, payload_json = data
            conv_ops[cid] = (expires_at, updated_at, payload_json)
        elif op == _OP_DELETE_CONVS:
            for cid in data:
                conv_ops[cid] = None
        elif op == _OP_SAVE_TOPIC:
            topic_ops.append(data)
        elif op == _OP_INC_QR:
            qr_deltas[data] = qr_deltas.get(data, 0) + 1
        elif op == _OP_RECORD_LLM_TURN:
            llm_turns.append(data)
        elif op == _OP_RECORD_TRACE_LOG:
            trace_logs.append(data)
        elif op == _OP_RECORD_TRACE_DETAIL:
            trace_details.append(data)
        elif op == _OP_ATTACH_TRACE_FEEDBACK:
            trace_feedbacks.append(data)
    return conv_ops, topic_ops, qr_deltas, llm_turns, trace_logs, trace_feedbacks, trace_details


def _percentile(values: list[float], quantile: float) -> float | None:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(quantile * (len(ordered) - 1)))] if ordered else None


def _new_llm_bucket() -> dict:
    return {
        "luot": 0,
        "loi": 0,
        "web": 0,
        "usd": 0.0,
        "input_tokens": 0,
        "output_tokens": 0,
        "cached_tokens": 0,
        "reasoning_tokens": 0,
        "n_llm_calls": 0,
        "ms": [],
        "first_text_ms": [],
        "git_sha": None,
    }


def _add_llm_row(bucket: dict, row: tuple, is_error: bool, track_latency: bool) -> None:
    total_ms, first_text_ms, usd, inp, out, cached, reasoning, n_calls, has_web, git_sha = row
    bucket["luot"] += 1
    if is_error:
        bucket["loi"] += 1
    if has_web:
        bucket["web"] += 1
    if usd is not None:
        bucket["usd"] += float(usd)
    if inp is not None:
        bucket["input_tokens"] += int(inp)
    if out is not None:
        bucket["output_tokens"] += int(out)
    if cached is not None:
        bucket["cached_tokens"] += int(cached)
    if reasoning is not None:
        bucket["reasoning_tokens"] += int(reasoning)
    if n_calls is not None:
        bucket["n_llm_calls"] += int(n_calls)
    if track_latency:
        if total_ms is not None:
            bucket["ms"].append(float(total_ms))
        if first_text_ms is not None:
            bucket["first_text_ms"].append(float(first_text_ms))
    if git_sha:
        bucket["git_sha"] = str(git_sha)


def _format_llm_bucket(bucket: dict, *, include_git_sha: bool) -> dict:
    out = {
        "luot": bucket["luot"],
        "loi": bucket["loi"],
        "web": bucket["web"],
        "usd": round(bucket["usd"], 6),
        "input_tokens": bucket["input_tokens"],
        "output_tokens": bucket["output_tokens"],
        "cached_tokens": bucket["cached_tokens"],
        "reasoning_tokens": bucket["reasoning_tokens"],
        "n_llm_calls": bucket["n_llm_calls"],
        "p50_ms": _percentile(bucket["ms"], 0.5),
        "p95_ms": _percentile(bucket["ms"], 0.95),
        "p50_first_text_ms": _percentile(bucket["first_text_ms"], 0.5),
        "p95_first_text_ms": _percentile(bucket["first_text_ms"], 0.95),
    }
    if include_git_sha:
        out["git_sha"] = bucket["git_sha"]
    return out


def _empty_llm_summary() -> dict:
    return {
        "ngay": [],
        "theo_route": [],
        "theo_git_sha": [],
        "tong": _format_llm_bucket(_new_llm_bucket(), include_git_sha=False),
    }


def serialize_conversation(conv: Conversation) -> str:
    """Serialize a `Conversation` dataclass to explicit JSON (no pickle)."""
    slide_entries = [
        {"hash": str(key[0]), "theme": str(key[1]), "deck": deck}
        for key, deck in conv.slide_cache.items()
        if isinstance(key, tuple) and len(key) == 2
    ]
    payload = {
        "turns": [[str(q), str(a)] for q, a in conv.turns],
        "lich": conv.lich,
        "ghi_chu_cuoi": conv.ghi_chu_cuoi,
        "lich_truoc": conv.lich_truoc,
        "sua_truoc": list(conv.sua_truoc),
        "goi_y_sua": list(conv.goi_y_sua),
        "slide_cache": slide_entries,
        "handbook_cache": conv.handbook_cache,
        "lich_rev": conv.lich_rev,
        "nhap_lap_lich": conv.nhap_lap_lich,
    }
    return json.dumps(payload, ensure_ascii=False)


def _parse_list_field(data: dict, key: str) -> list:
    value = data.get(key)
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"{key} must be a list")
    return value


def _parse_optional_dict(data: dict, key: str) -> dict | None:
    value = data.get(key)
    if value is not None and not isinstance(value, dict):
        raise ValueError(f"{key} must be a dict or null")
    return value


def _parse_turns(raw_turns: list) -> list[tuple[str, str]]:
    turns: list[tuple[str, str]] = []
    for pair in raw_turns:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("each turn must be a 2-item list")
        turns.append((str(pair[0]), str(pair[1])))
    return turns


def _parse_slide_cache(raw_slides: list) -> dict[tuple[str, str], dict]:
    slide_cache: dict[tuple[str, str], dict] = {}
    for entry in raw_slides:
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("hash"), str)
            or not isinstance(entry.get("theme"), str)
            or not isinstance(entry.get("deck"), dict)
        ):
            raise ValueError("invalid slide_cache entry")
        slide_cache[(entry["hash"], entry["theme"])] = entry["deck"]
    return slide_cache


def deserialize_conversation(payload_json: str, expires_at_mono: float) -> Conversation:
    """Restore a `Conversation` instance from JSON; raises ValueError on malformed payload."""
    from api.conversations import Conversation

    data = json.loads(payload_json)
    if not isinstance(data, dict):
        raise ValueError("conversation payload must be a JSON object")

    turns = _parse_turns(_parse_list_field(data, "turns"))
    slide_cache = _parse_slide_cache(_parse_list_field(data, "slide_cache"))
    raw_handbook = _parse_optional_dict(data, "handbook_cache") or {}
    sua_truoc = tuple(_parse_list_field(data, "sua_truoc"))
    goi_y_sua = tuple(_parse_list_field(data, "goi_y_sua"))

    return Conversation(
        turns=turns,
        expires_at=expires_at_mono,
        lich=_parse_optional_dict(data, "lich"),
        ghi_chu_cuoi=data.get("ghi_chu_cuoi"),
        lich_truoc=_parse_optional_dict(data, "lich_truoc"),
        sua_truoc=sua_truoc,
        goi_y_sua=goi_y_sua,
        slide_cache=slide_cache,
        handbook_cache=raw_handbook,
        lich_rev=data.get("lich_rev"),
        nhap_lap_lich=_parse_optional_dict(data, "nhap_lap_lich"),
    )


class StateSQLite:
    """Thread-safe SQLite WAL store with fail-open disk handling and optional async single-writer."""

    def __init__(
        self,
        db_path: str | Path,
        *,
        async_writes: bool = False,
        queue_maxsize: int = DEFAULT_WRITE_QUEUE_SIZE,
        batch_window_s: float = DEFAULT_BATCH_WINDOW_S,
    ) -> None:
        self.path = Path(db_path)
        # Lock order when both are acquired: `_lock` (SQLite conn) -> `_lifecycle_lock` (queue/close flags).
        self._lock = threading.Lock()
        self._lifecycle_lock = threading.Lock()
        self._async_writes = bool(async_writes)
        self._queue_maxsize = max(1, int(queue_maxsize))
        self._batch_window_s = max(0.0, float(batch_window_s))
        self._closing = False
        self._closed = False
        self._drain_failed = False
        self._close_done = threading.Event()
        self._stop_event = threading.Event()
        self._writer_exited = threading.Event()
        self._dropped_writes = 0
        self._queue: queue.Queue | None = queue.Queue(maxsize=self._queue_maxsize) if self._async_writes else None
        self._writer: threading.Thread | None = None

        parent_existed = self.path.parent.exists()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not parent_existed:
            try:
                os.chmod(self.path.parent, 0o700)
            except OSError:
                logger.warning("Could not chmod 0700 on state directory %s", self.path.parent)
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False, timeout=5.0)
        self._journal_mode: str | None = None
        try:
            jm_row = self._conn.execute("PRAGMA journal_mode=WAL;").fetchone()
            if jm_row and jm_row[0] is not None:
                self._journal_mode = str(jm_row[0]).strip().lower()
            self._conn.execute("PRAGMA synchronous=NORMAL;")
            self._conn.execute("PRAGMA busy_timeout=5000;")
            self._conn.executescript(_SCHEMA_SQL)
            self._conn.commit()
        except Exception:
            self._conn.close()
            raise
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            logger.warning("Could not chmod 0600 on state database %s", self.path)
        if self._async_writes:
            self._writer = threading.Thread(target=self._writer_loop, name="hue-sqlite-writer", daemon=True)
            self._writer.start()

    @property
    def async_writes(self) -> bool:
        return self._async_writes

    @property
    def journal_mode(self) -> str | None:
        return self._journal_mode

    @property
    def dropped_writes(self) -> int:
        with self._lifecycle_lock:
            return self._dropped_writes

    def _commit_locked(self) -> None:
        self._conn.commit()

    def _enqueue(self, item: tuple) -> None:
        dropped = 0
        with self._lifecycle_lock:
            if self._closed or self._closing or self._queue is None:
                return
            try:
                self._queue.put_nowait(item)
            except queue.Full:
                self._dropped_writes += 1
                dropped = self._dropped_writes
        if dropped == 1 or (dropped > 0 and dropped % 100 == 0):
            logger.warning("Async SQLite write queue full; dropped %d write(s) (fail-open)", dropped)

    def _collect_batch(self, first: tuple) -> tuple[list[tuple], list[threading.Event], bool]:
        assert self._queue is not None
        q = self._queue
        batch = [first]
        flush_events: list[threading.Event] = []
        stop_requested = False
        deadline = time.monotonic() + self._batch_window_s
        while len(batch) < self._queue_maxsize:
            if self._stop_event.is_set():
                stop_requested = True
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0.0:
                break
            try:
                item = q.get(timeout=remaining)
            except queue.Empty:
                break
            op = item[0]
            if op == _OP_STOP:
                stop_requested = True
                break
            if op == _OP_FLUSH:
                flush_events.append(item[1])
                break
            batch.append(item)
        return batch, flush_events, stop_requested

    @staticmethod
    def _discard_queued_locked(q: queue.Queue) -> bool:
        """Drain remaining queue items, waking any `_OP_FLUSH`; return True if a data op was dropped."""
        dropped_data = False
        while True:
            try:
                leftover = q.get_nowait()
            except queue.Empty:
                return dropped_data
            op = leftover[0]
            if op == _OP_FLUSH:
                leftover[1].set()
            elif op != _OP_STOP:
                dropped_data = True

    def _finish_writer_loop(self, q: queue.Queue, in_flight_flushes: list[threading.Event], crashed: bool) -> None:
        with self._lifecycle_lock:
            if crashed:
                self._drain_failed = True
            for ev in in_flight_flushes:
                ev.set()
            if self._discard_queued_locked(q) and (self._stop_event.is_set() or crashed):
                self._drain_failed = True
            self._writer_exited.set()

    def _writer_loop(self) -> None:
        assert self._queue is not None
        q = self._queue
        in_flight_flushes: list[threading.Event] = []
        crashed = False
        try:
            while not self._stop_event.is_set():
                first = q.get()
                if first[0] == _OP_STOP:
                    break
                if first[0] == _OP_FLUSH:
                    first[1].set()
                    continue
                batch, in_flight_flushes, stop_requested = self._collect_batch(first)
                self._flush_batch(batch)
                for ev in in_flight_flushes:
                    ev.set()
                in_flight_flushes = []
                if stop_requested or self._stop_event.is_set():
                    break
        except Exception as exc:
            crashed = True
            logger.warning("Async SQLite writer exited unexpectedly: %s", type(exc).__name__)
        except BaseException:
            crashed = True
            raise
        finally:
            self._finish_writer_loop(q, in_flight_flushes, crashed)

    def _apply_trace_feedback_locked(self, turn_id: str, rating: str) -> bool:
        row = self._conn.execute(
            "SELECT payload_json FROM trace_logs WHERE turn_id = ?",
            (turn_id,),
        ).fetchone()
        if row is None:
            return False
        try:
            payload = json.loads(row[0])
            if isinstance(payload, dict):
                payload["feedback"] = rating
                updated_json = json.dumps(payload, ensure_ascii=False)
            else:
                updated_json = row[0]
        except ValueError:
            updated_json = row[0]
        self._conn.execute(
            "UPDATE trace_logs SET feedback = ?, payload_json = ? WHERE turn_id = ?",
            (rating, updated_json, turn_id),
        )
        return True

    def _apply_batch_locked(
        self,
        conv_ops: dict[str, tuple[float, float, str] | None],
        topic_ops: list[tuple[str, str, float, str | None, str | None]],
        qr_deltas: dict[tuple[str, str], int],
        llm_turns: list[tuple],
    ) -> None:
        deletes = [(cid,) for cid, vals in conv_ops.items() if vals is None]
        upserts = [(cid, *vals) for cid, vals in conv_ops.items() if vals is not None]
        if deletes:
            self._conn.executemany(_DELETE_CONV_SQL, deletes)
        if upserts:
            self._conn.executemany(_UPSERT_CONV_SQL, upserts)
        if topic_ops:
            self._conn.executemany(_UPSERT_TOPIC_SQL, topic_ops)
        if qr_deltas:
            self._conn.executemany(_INC_QR_SQL, [(ma, ngay, delta) for (ma, ngay), delta in qr_deltas.items()])
        if llm_turns:
            self._conn.executemany(_INSERT_LLM_TURN_SQL, llm_turns)

    def _apply_trace_batch_locked(
        self,
        trace_logs: list[tuple],
        trace_feedbacks: list[tuple[str, str]],
        trace_details: list[tuple[str, str, bytes]] | None = None,
    ) -> None:
        if trace_logs:
            self._conn.executemany(_INSERT_TRACE_LOG_SQL, trace_logs)
            self._conn.execute(_PRUNE_TRACE_LOGS_SQL, (TRACE_LOGS_MAX_ROWS,))
        if trace_details:
            self._conn.executemany(_UPSERT_TRACE_DETAIL_SQL, trace_details)
            self._conn.execute(_PRUNE_TRACE_DETAILS_SQL, (TRACE_DETAILS_MAX_ROWS,))
        for turn_id, rating in trace_feedbacks:
            self._apply_trace_feedback_locked(turn_id, rating)

    def _flush_batch(self, batch: list[tuple]) -> None:
        if not batch:
            return
        conv_ops, topic_ops, qr_deltas, llm_turns, trace_logs, trace_feedbacks, trace_details = _coalesce_batch(batch)
        with self._lock:
            if self._closed:
                with self._lifecycle_lock:
                    self._drain_failed = True
                return
            try:
                self._apply_batch_locked(conv_ops, topic_ops, qr_deltas, llm_turns)
                self._apply_trace_batch_locked(trace_logs, trace_feedbacks, trace_details)
                self._commit_locked()
            except Exception as exc:
                try:
                    self._conn.rollback()
                except Exception:
                    pass
                logger.warning("Failed to flush async SQLite batch (%d ops): %s", len(batch), type(exc).__name__)

    def flush(self, timeout: float = DEFAULT_FLUSH_TIMEOUT_S) -> bool:
        """Wait until all queued async writes are committed (no-op returning True in sync mode)."""
        if not self._async_writes:
            return True
        deadline = time.monotonic() + max(0.0, float(timeout))
        done = threading.Event()
        enqueued = False
        writer = self._writer
        while True:
            with self._lifecycle_lock:
                if self._closed:
                    return not self._drain_failed
                if self._closing or self._queue is None:
                    break
                if self._writer_exited.is_set():
                    return False
                try:
                    self._queue.put_nowait((_OP_FLUSH, done))
                    enqueued = True
                    break
                except queue.Full:
                    pass
            remaining = deadline - time.monotonic()
            if remaining <= 0.0:
                return False
            time.sleep(min(0.005, remaining))
        if not enqueued:
            if writer is not None:
                writer.join(timeout=max(0.0, deadline - time.monotonic()))
                if writer.is_alive():
                    return False
            with self._lifecycle_lock:
                return not self._drain_failed
        if not done.wait(timeout=max(0.0, deadline - time.monotonic())):
            return False
        with self._lifecycle_lock:
            return not self._drain_failed

    def _enqueue_stop(self, q: queue.Queue, deadline: float) -> bool:
        while not self._writer_exited.is_set():
            remaining = deadline - time.monotonic()
            if remaining <= 0.0:
                logger.warning("Async SQLite write queue stayed full during close; stop sentinel skipped")
                return False
            try:
                q.put((_OP_STOP,), timeout=min(0.01, remaining))
                return True
            except queue.Full:
                continue
        return True

    def _checkpoint_and_close_conn(self) -> None:
        try:
            self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
        except Exception:
            logger.warning("Error checkpointing SQLite WAL before close")
        try:
            self._conn.close()
        except Exception:
            logger.warning("Error closing SQLite state database")

    def close(self, timeout: float = DEFAULT_FLUSH_TIMEOUT_S) -> None:
        deadline = time.monotonic() + max(0.0, float(timeout))
        with self._lifecycle_lock:
            if self._closed:
                return
            already_closing = self._closing
            self._closing = True
            writer = self._writer
            q = self._queue
        if already_closing:
            self._close_done.wait(timeout=max(0.0, deadline - time.monotonic()))
            return
        try:
            if writer is not None and q is not None:
                stop_enqueued = self._enqueue_stop(q, deadline)
                writer.join(timeout=max(0.0, deadline - time.monotonic()))
                if not stop_enqueued or writer.is_alive():
                    self._stop_event.set()
                    logger.warning("Timed out waiting for async SQLite writer to drain before close")
            with self._lock:
                with self._lifecycle_lock:
                    if self._closed:
                        return
                    self._closed = True
                    if self._stop_event.is_set() and q is not None:
                        writer_still_running = not self._writer_exited.is_set()
                        if self._discard_queued_locked(q) or writer_still_running:
                            self._drain_failed = True
                        if writer_still_running:
                            try:
                                q.put_nowait((_OP_STOP,))
                            except queue.Full:
                                pass
                self._checkpoint_and_close_conn()
            if writer is not None and self._stop_event.is_set() and writer.is_alive():
                writer.join(timeout=0.05)
        finally:
            self._close_done.set()

    def load_conversations(
        self,
        *,
        mono_now: float,
        wall_now: float | None = None,
        max_conversations: int | None = None,
    ) -> list[tuple[str, Conversation]]:
        """Purge expired rows and restore active conversations ordered oldest-to-newest."""
        now_wall = time.time() if wall_now is None else wall_now
        restored: list[tuple[str, Conversation]] = []
        with self._lock:
            if self._closed:
                return restored
            try:
                self._conn.execute("DELETE FROM conversations WHERE expires_at_unix <= ?", (now_wall,))
                rows = self._conn.execute(
                    "SELECT conversation_id, expires_at_unix, payload_json "
                    "FROM conversations ORDER BY updated_at_unix ASC"
                ).fetchall()
                self._conn.commit()
            except Exception:
                logger.warning("Failed to load conversations from SQLite state; starting empty")
                return restored

        for cid, expires_at_unix, payload_json in rows:
            remaining = float(expires_at_unix) - now_wall
            if remaining <= 0.0:
                continue
            try:
                conv = deserialize_conversation(payload_json, mono_now + remaining)
            except Exception:
                logger.warning("Skipping corrupt conversation row in SQLite state")
                continue
            restored.append((str(cid), conv))

        if max_conversations is not None and len(restored) > max_conversations:
            restored = restored[-max_conversations:]
        return restored

    def upsert_conversation(
        self,
        conversation_id: str,
        conv: Conversation,
        *,
        mono_now: float,
        wall_now: float | None = None,
    ) -> None:
        """Persist a single conversation, converting monotonic TTL to Unix epoch."""
        now_wall = time.time() if wall_now is None else wall_now
        expires_at_unix = now_wall + max(0.0, conv.expires_at - mono_now)
        try:
            payload_json = serialize_conversation(conv)
        except Exception:
            logger.warning("Failed to serialize conversation for SQLite state")
            return
        row = (conversation_id, expires_at_unix, now_wall, payload_json)
        if self._async_writes:
            self._enqueue((_OP_UPSERT_CONV, row))
            return
        with self._lock:
            if self._closed:
                return
            try:
                self._conn.execute(_UPSERT_CONV_SQL, row)
                self._commit_locked()
            except Exception:
                logger.warning("Failed to persist conversation to SQLite state")

    def delete_conversations(self, conversation_ids: list[str] | tuple[str, ...]) -> None:
        if not conversation_ids:
            return
        ids = tuple(conversation_ids)
        if self._async_writes:
            self._enqueue((_OP_DELETE_CONVS, ids))
            return
        with self._lock:
            if self._closed:
                return
            try:
                self._conn.executemany(_DELETE_CONV_SQL, [(cid,) for cid in ids])
                self._commit_locked()
            except Exception:
                logger.warning("Failed to delete conversations from SQLite state")

    def delete_conversation(self, conversation_id: str | None) -> None:
        if not conversation_id:
            return
        self.delete_conversations([conversation_id])

    def load_topic_profiles(self, git_sha: str) -> tuple[dict[str, list[bytes]], dict[str, dict]]:
        """Restore cached topic profiles matching `git_sha`; drop stale SHA rows."""
        events_cache: dict[str, list[bytes]] = {}
        json_cache: dict[str, dict] = {}
        with self._lock:
            if self._closed:
                return events_cache, json_cache
            try:
                self._conn.execute("DELETE FROM topic_profile_cache WHERE git_sha != ?", (git_sha,))
                rows = self._conn.execute(
                    "SELECT topic_code, events_json, doc_json FROM topic_profile_cache WHERE git_sha = ?",
                    (git_sha,),
                ).fetchall()
                self._conn.commit()
            except Exception:
                logger.warning("Failed to load topic profiles from SQLite state")
                return events_cache, json_cache

        for topic_code, events_json, doc_json in rows:
            code = str(topic_code)
            if events_json is not None:
                try:
                    raw_events = json.loads(events_json)
                    if isinstance(raw_events, list) and all(isinstance(item, str) for item in raw_events):
                        events_cache[code] = [item.encode("utf-8") for item in raw_events]
                    else:
                        logger.warning("Skipping corrupt topic profile events for %s", code)
                except Exception:
                    logger.warning("Skipping corrupt topic profile events JSON for %s", code)
            if doc_json is not None:
                try:
                    doc = json.loads(doc_json)
                    if isinstance(doc, dict):
                        json_cache[code] = doc
                    else:
                        logger.warning("Skipping corrupt topic profile doc for %s", code)
                except Exception:
                    logger.warning("Skipping corrupt topic profile doc JSON for %s", code)
        return events_cache, json_cache

    def save_topic_profile(
        self,
        topic_code: str,
        git_sha: str,
        events: list[bytes] | None,
        doc: dict | None,
        *,
        wall_now: float | None = None,
    ) -> None:
        """Persist topic profile SSE events and/or structured JSON tagged with `git_sha`."""
        if events is None and doc is None:
            return
        now_wall = time.time() if wall_now is None else wall_now
        try:
            events_json = (
                json.dumps([chunk.decode("utf-8") for chunk in events], ensure_ascii=False)
                if events is not None
                else None
            )
            doc_json = json.dumps(doc, ensure_ascii=False) if doc is not None else None
        except Exception:
            logger.warning("Failed to serialize topic profile %s for SQLite state", topic_code)
            return
        row = (topic_code, git_sha, now_wall, events_json, doc_json)
        if self._async_writes:
            self._enqueue((_OP_SAVE_TOPIC, row))
            return
        with self._lock:
            if self._closed:
                return
            try:
                self._conn.execute(_UPSERT_TOPIC_SQL, row)
                self._commit_locked()
            except Exception:
                logger.warning("Failed to persist topic profile %s to SQLite state", topic_code)

    def increment_qr_scan(self, ma: str, ngay: str) -> None:
        """Increment anonymous daily QR scan counter (0-PII, keyed strictly by `(ma, ngay)`)."""
        if self._async_writes:
            self._enqueue((_OP_INC_QR, (ma, ngay)))
            return
        with self._lock:
            if self._closed:
                return
            try:
                self._conn.execute(_INC_QR_SQL, (ma, ngay, 1))
                self._commit_locked()
            except Exception:
                logger.warning("Failed to increment QR scan counter for %s", ma)

    def list_qr_scans(self, ma: str | None = None, limit_days: int = 30) -> list[dict]:
        """Return `[{"ma", "ngay", "luot"}]` ordered newest day first (up to `limit_days` distinct days)."""
        try:
            days = int(limit_days)
        except (TypeError, ValueError, OverflowError):
            logger.warning("Invalid limit_days for QR scans query; returning empty")
            return []
        if days <= 0:
            return []
        with self._lock:
            if self._closed:
                return []
            try:
                if ma is not None:
                    rows = self._conn.execute(
                        "SELECT ma, ngay, luot FROM qr_scans WHERE ma = ? ORDER BY ngay DESC LIMIT ?",
                        (ma, days),
                    ).fetchall()
                else:
                    rows = self._conn.execute(
                        "SELECT ma, ngay, luot FROM qr_scans "
                        "WHERE ngay IN (SELECT DISTINCT ngay FROM qr_scans ORDER BY ngay DESC LIMIT ?) "
                        "ORDER BY ngay DESC, ma ASC",
                        (days,),
                    ).fetchall()
            except Exception:
                logger.warning("Failed to list QR scans from SQLite state")
                return []
        return [{"ma": str(r[0]), "ngay": str(r[1]), "luot": int(r[2])} for r in rows]

    def record_llm_turn(self, payload: Mapping[str, object]) -> None:
        """Record a single 0-PII OTel GenAI `llm_turns` row (fail-open, async when enabled)."""
        try:
            row = _normalize_llm_turn(payload)
        except Exception:
            logger.warning("Failed to normalize llm_turns payload")
            return
        if row is None:
            logger.warning("Ignoring non-mapping llm_turns payload")
            return
        if self._async_writes:
            self._enqueue((_OP_RECORD_LLM_TURN, row))
            return
        with self._lock:
            if self._closed:
                return
            try:
                self._conn.execute(_INSERT_LLM_TURN_SQL, row)
                self._commit_locked()
            except Exception as exc:
                try:
                    self._conn.rollback()
                except Exception:
                    pass
                logger.warning("Failed to record llm_turns row: %s", type(exc).__name__)

    def summarize_llm_turns(self, limit_days: int = 7) -> dict:
        """Aggregate `llm_turns` across the most recent `limit_days` UTC days (never returns `turn_id`)."""
        if isinstance(limit_days, bool):
            return _empty_llm_summary()
        try:
            days = int(limit_days)
        except (TypeError, ValueError, OverflowError):
            logger.warning("Invalid limit_days for llm_turns summary; returning empty")
            return _empty_llm_summary()
        if days <= 0:
            return _empty_llm_summary()
        with self._lock:
            if self._closed:
                return _empty_llm_summary()
            try:
                rows = self._conn.execute(
                    "SELECT substr(ts_utc, 1, 10), route, outcome, status_code, "
                    "total_ms, first_text_ms, usd, gen_ai_usage_input_tokens, "
                    "gen_ai_usage_output_tokens, gen_ai_usage_cached_tokens, "
                    "gen_ai_usage_reasoning_tokens, n_llm_calls, has_web_section, git_sha, ts_utc "
                    "FROM llm_turns "
                    "WHERE substr(ts_utc, 1, 10) IN ("
                    "SELECT DISTINCT substr(ts_utc, 1, 10) FROM llm_turns ORDER BY 1 DESC LIMIT ?"
                    ") ORDER BY ts_utc ASC, rowid ASC",
                    (days,),
                ).fetchall()
            except Exception:
                logger.warning("Failed to summarize llm_turns from SQLite state")
                return _empty_llm_summary()

        by_day: dict[str, dict] = {}
        by_route: dict[str, dict] = {}
        by_sha: dict[str, dict] = {}
        total = _new_llm_bucket()
        for row in rows:
            day_iso, route, outcome, status_code = str(row[0]), row[1] or "khong_ro", row[2], row[3]
            ts_utc = str(row[14] or "")
            is_error = (status_code is not None and int(status_code) >= 500) or (
                outcome is not None and outcome not in _NON_ERROR_OUTCOMES
            )
            track_latency = not is_error and outcome not in _NO_LATENCY_OUTCOMES
            metrics_slice = row[4:14]
            _add_llm_row(by_day.setdefault(day_iso, _new_llm_bucket()), metrics_slice, is_error, track_latency)
            _add_llm_row(by_route.setdefault(str(route), _new_llm_bucket()), metrics_slice, is_error, track_latency)
            _add_llm_row(total, metrics_slice, is_error, track_latency)
            sha_key = str(row[13]).strip() if row[13] else "khong_ro"
            sha_entry = by_sha.get(sha_key)
            if sha_entry is None:
                sha_entry = {"bucket": _new_llm_bucket(), "tu_ngay": day_iso, "den_ngay": day_iso, "last_ts": ts_utc}
                by_sha[sha_key] = sha_entry
            else:
                if day_iso < sha_entry["tu_ngay"]:
                    sha_entry["tu_ngay"] = day_iso
                if day_iso > sha_entry["den_ngay"]:
                    sha_entry["den_ngay"] = day_iso
                if ts_utc > sha_entry["last_ts"]:
                    sha_entry["last_ts"] = ts_utc
            _add_llm_row(sha_entry["bucket"], metrics_slice, is_error, track_latency)

        day_rows = [
            {"ngay": day_iso, **_format_llm_bucket(bucket, include_git_sha=True)}
            for day_iso, bucket in sorted(by_day.items(), reverse=True)
        ]
        route_rows = [
            {
                "route": route_name,
                "luot": bucket["luot"],
                "loi": bucket["loi"],
                "usd": round(bucket["usd"], 6),
                "p50_ms": _percentile(bucket["ms"], 0.5),
                "p95_ms": _percentile(bucket["ms"], 0.95),
            }
            for route_name, bucket in sorted(by_route.items(), key=lambda kv: (-kv[1]["luot"], kv[0]))
        ]
        sha_rows = []
        for sha_key, entry in sorted(
            by_sha.items(),
            key=lambda kv: (kv[1]["den_ngay"], kv[1]["last_ts"], kv[1]["bucket"]["luot"]),
            reverse=True,
        )[:5]:
            b = entry["bucket"]
            usd_val = round(b["usd"], 6)
            usd_per_100 = round((b["usd"] / b["luot"]) * 100.0, 6) if b["luot"] > 0 else 0.0
            saved_est = round(estimate_prompt_cache_saved_usd(b["cached_tokens"], 0), 6)
            sha_rows.append({
                "git_sha": sha_key,
                "tu_ngay": entry["tu_ngay"],
                "den_ngay": entry["den_ngay"],
                "luot": b["luot"],
                "loi": b["loi"],
                "p50_ms": _percentile(b["ms"], 0.5),
                "p95_ms": _percentile(b["ms"], 0.95),
                "p50_first_text_ms": _percentile(b["first_text_ms"], 0.5),
                "input_tokens": b["input_tokens"],
                "cached_tokens": b["cached_tokens"],
                "output_tokens": b["output_tokens"],
                "usd": usd_val,
                "usd_per_100_turns": usd_per_100,
                "saved_usd_cache_estimate": saved_est,
            })
        return {
            "ngay": day_rows,
            "theo_route": route_rows,
            "theo_git_sha": sha_rows,
            "tong": _format_llm_bucket(total, include_git_sha=False),
        }

    def summarize_error_budget_24h(
        self,
        *,
        slo_target: float = 0.02,
        now_utc: datetime | None = None,
    ) -> dict:
        """Compute rolling 24h error-budget counters from `llm_turns` (fail-open)."""
        self.flush(timeout=1.0)
        ref = now_utc or datetime.now(timezone.utc)
        cutoff = (ref - timedelta(hours=24)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        with self._lock:
            if self._closed:
                return {
                    "total_turns": 0,
                    "error_turns": 0,
                    "error_rate": None,
                    "slo_target": slo_target,
                    "within_budget": True,
                }
            try:
                rows = self._conn.execute(
                    "SELECT outcome, status_code FROM llm_turns WHERE ts_utc >= ?",
                    (cutoff,),
                ).fetchall()
            except Exception:
                logger.warning("Failed to compute 24h error budget from SQLite state")
                return {
                    "total_turns": 0,
                    "error_turns": 0,
                    "error_rate": None,
                    "slo_target": slo_target,
                    "within_budget": True,
                }
        total = len(rows)
        errors = sum(
            1
            for outcome, status_code in rows
            if (status_code is not None and int(status_code) >= 500)
            or (outcome is not None and outcome not in _NON_ERROR_OUTCOMES)
        )
        rate = round(errors / total, 4) if total > 0 else None
        return {
            "total_turns": total,
            "error_turns": errors,
            "error_rate": rate,
            "slo_target": slo_target,
            "within_budget": True if rate is None else (errors / total) <= slo_target,
        }

    def record_trace_log(self, entry: Mapping[str, object]) -> None:
        """Persist a Langfuse-style trace entry into `trace_logs` (pruned to 500 newest rows, fail-open)."""
        try:
            row = _normalize_trace_log(entry)
        except Exception:
            logger.warning("Failed to normalize trace_logs entry")
            return
        if row is None:
            return
        if self._async_writes:
            self._enqueue((_OP_RECORD_TRACE_LOG, row))
            return
        with self._lock:
            if self._closed:
                return
            try:
                self._conn.execute(_INSERT_TRACE_LOG_SQL, row)
                self._conn.execute(_PRUNE_TRACE_LOGS_SQL, (TRACE_LOGS_MAX_ROWS,))
                self._commit_locked()
            except Exception as exc:
                try:
                    self._conn.rollback()
                except Exception:
                    pass
                logger.warning("Failed to record trace_logs row: %s", type(exc).__name__)

    def attach_trace_feedback(self, turn_id: str | None, rating: str) -> bool:
        """Attach thumbs up/down feedback to a stored `trace_logs` entry (fail-open)."""
        if not turn_id or rating not in ("up", "down"):
            return False
        if self._async_writes:
            self._enqueue((_OP_ATTACH_TRACE_FEEDBACK, (str(turn_id), rating)))
            return True
        with self._lock:
            if self._closed:
                return False
            try:
                updated = self._apply_trace_feedback_locked(str(turn_id), rating)
                if updated:
                    self._commit_locked()
                return updated
            except Exception as exc:
                try:
                    self._conn.rollback()
                except Exception:
                    pass
                logger.warning("Failed to attach feedback to trace_logs: %s", type(exc).__name__)
                return False

    def list_trace_logs(
        self,
        *,
        limit: int = 50,
        kind: str | None = None,
        route: str | None = None,
        outcome: str | None = None,
        session_id: str | None = None,
        client_ip: str | None = None,
    ) -> list[dict]:
        """Return newest-first trace entries from `trace_logs` matching optional filters."""
        self.flush(timeout=1.0)
        clamped = max(1, min(TRACE_LOGS_MAX_ROWS, int(limit)))
        clauses: list[str] = []
        params: list[object] = []
        if kind:
            clauses.append("kind = ?")
            params.append(kind)
        if route:
            clauses.append("route = ?")
            params.append(route)
        if outcome:
            clauses.append("outcome = ?")
            params.append(outcome)
        if session_id:
            if session_id.startswith("ip:"):
                clauses.append("(session_id IS NULL OR session_id = '') AND COALESCE(client_ip, 'unknown') = ?")
                params.append(session_id[3:])
            else:
                clauses.append("session_id = ?")
                params.append(session_id)
        if client_ip:
            clauses.append("client_ip = ?")
            params.append(client_ip)
        where_sql = f"WHERE {' AND '.join(clauses)} " if clauses else ""
        sql = (
            f"SELECT rowid, payload_json, feedback FROM trace_logs {where_sql}"
            "ORDER BY ts_utc DESC, rowid DESC LIMIT ?"
        )
        params.append(clamped)
        with self._lock:
            if self._closed:
                return []
            try:
                rows = self._conn.execute(sql, tuple(params)).fetchall()
            except Exception:
                logger.warning("Failed to list trace_logs from SQLite state")
                return []
        out: list[dict] = []
        for seq_id, payload_json, fb in rows:
            try:
                obj = json.loads(payload_json)
            except ValueError:
                continue
            if isinstance(obj, dict):
                if seq_id is not None:
                    obj["seq"] = int(seq_id)
                if fb is not None:
                    obj["feedback"] = fb
                out.append(obj)
        return out

    def count_trace_logs(self) -> int:
        self.flush(timeout=1.0)
        with self._lock:
            if self._closed:
                return 0
            try:
                row = self._conn.execute("SELECT COUNT(*) FROM trace_logs").fetchone()
                return int(row[0]) if row else 0
            except Exception:
                return 0

    def record_trace_detail(self, trace_id: str, detail: Mapping[str, object]) -> None:
        """Persist zlib-compressed deep X-Ray detail into `trace_details` (pruned to 300 newest rows, fail-open)."""
        tid = _opt_str(trace_id)
        if tid is None or not isinstance(detail, Mapping):
            return
        try:
            raw_bytes = json.dumps(dict(detail), ensure_ascii=False).encode("utf-8")
            detail_gz = zlib.compress(raw_bytes, level=6)
        except Exception:
            logger.warning("Failed to compress trace_details entry")
            return
        row = (tid, _utc_now_iso(), detail_gz)
        if self._async_writes:
            self._enqueue((_OP_RECORD_TRACE_DETAIL, row))
            return
        with self._lock:
            if self._closed:
                return
            try:
                self._conn.execute(_UPSERT_TRACE_DETAIL_SQL, row)
                self._conn.execute(_PRUNE_TRACE_DETAILS_SQL, (TRACE_DETAILS_MAX_ROWS,))
                self._commit_locked()
            except Exception as exc:
                try:
                    self._conn.rollback()
                except Exception:
                    pass
                logger.warning("Failed to record trace_details row: %s", type(exc).__name__)

    def get_trace_detail(self, trace_id: str) -> dict | None:
        """Load and decompress deep X-Ray detail for `trace_id`, or None if missing/corrupt."""
        tid = _opt_str(trace_id)
        if tid is None:
            return None
        self.flush(timeout=1.0)
        with self._lock:
            if self._closed:
                return None
            try:
                row = self._conn.execute(
                    "SELECT detail_gz FROM trace_details WHERE trace_id = ?",
                    (tid,),
                ).fetchone()
            except Exception:
                logger.warning("Failed to read trace_details from SQLite state")
                return None
        if row is None or row[0] is None:
            return None
        try:
            obj = json.loads(zlib.decompress(bytes(row[0])).decode("utf-8"))
            return obj if isinstance(obj, dict) else None
        except Exception:
            logger.warning("Failed to decompress trace_details row for %s", tid)
            return None

    def clear_trace_logs(self) -> int:
        """Delete all rows in `trace_logs` and `trace_details`, returning the cleared trace count."""
        self.flush(timeout=1.0)
        with self._lock:
            if self._closed:
                return 0
            try:
                row = self._conn.execute("SELECT COUNT(*) FROM trace_logs").fetchone()
                count = int(row[0]) if row else 0
                self._conn.execute("DELETE FROM trace_logs")
                self._conn.execute("DELETE FROM trace_details")
                self._commit_locked()
                return count
            except Exception as exc:
                try:
                    self._conn.rollback()
                except Exception:
                    pass
                logger.warning("Failed to clear trace_logs: %s", type(exc).__name__)
                return 0

    def summarize_sessions(self, *, limit: int = 50, client_ip: str | None = None) -> list[dict]:
        """Group recent `trace_logs` into session summaries ordered by newest activity."""
        entries = self.list_trace_logs(limit=TRACE_LOGS_MAX_ROWS, client_ip=client_ip)
        return summarize_sessions_from_entries(entries, limit=limit, client_ip=client_ip)


def open_state_db(
    db_path: str | Path | None = None,
    *,
    async_writes: bool | None = None,
) -> StateSQLite | None:
    """Open `StateSQLite` fail-open: return None on unset path or disk error."""
    target = Path(db_path) if db_path is not None else state_db_path_from_env()
    if target is None:
        return None
    use_async = async_writes_from_env() if async_writes is None else bool(async_writes)
    try:
        return StateSQLite(target, async_writes=use_async)
    except Exception:
        logger.warning("Could not open SQLite state at %s; falling back to RAM-only", target)
        return None
