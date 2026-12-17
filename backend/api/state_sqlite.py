"""Optional local SQLite WAL persistence for conversation state and topic profile cache.

Activated ONLY when env var `HUE_STATE_DB_PATH` is set (e.g. `/app/state/hue_state.sqlite3`
on EC2 EBS). When unset, the app stays 100% in-memory with zero disk writes.
Never uses `pickle`; never uploads or logs user conversation content.
"""
from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
import time
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from api.conversations import Conversation

logger = logging.getLogger("api")

STATE_DB_PATH_ENV = "HUE_STATE_DB_PATH"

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
"""


def state_db_path_from_env(env_name: str = STATE_DB_PATH_ENV) -> Path | None:
    """Return configured SQLite state path from environment, or None when disabled."""
    raw = os.getenv(env_name, "").strip()
    return Path(raw) if raw else None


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
    """Thread-safe SQLite WAL write-through store with fail-open disk error handling."""

    def __init__(self, db_path: str | Path) -> None:
        self.path = Path(db_path)
        self._lock = threading.Lock()
        self._closed = False
        parent_existed = self.path.parent.exists()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not parent_existed:
            try:
                os.chmod(self.path.parent, 0o700)
            except OSError:
                logger.warning("Could not chmod 0700 on state directory %s", self.path.parent)
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False, timeout=5.0)
        try:
            self._conn.execute("PRAGMA journal_mode=WAL;")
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

    def close(self) -> None:
        with self._lock:
            if not self._closed:
                self._closed = True
                try:
                    self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
                except Exception:
                    logger.warning("Error checkpointing SQLite WAL before close")
                try:
                    self._conn.close()
                except Exception:
                    logger.warning("Error closing SQLite state database")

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
        with self._lock:
            if self._closed:
                return
            try:
                self._conn.execute(
                    "INSERT INTO conversations (conversation_id, expires_at_unix, updated_at_unix, payload_json) "
                    "VALUES (?, ?, ?, ?) "
                    "ON CONFLICT(conversation_id) DO UPDATE SET "
                    "expires_at_unix = excluded.expires_at_unix, "
                    "updated_at_unix = excluded.updated_at_unix, "
                    "payload_json = excluded.payload_json",
                    (conversation_id, expires_at_unix, now_wall, payload_json),
                )
                self._conn.commit()
            except Exception:
                logger.warning("Failed to persist conversation to SQLite state")

    def delete_conversations(self, conversation_ids: list[str] | tuple[str, ...]) -> None:
        if not conversation_ids:
            return
        with self._lock:
            if self._closed:
                return
            try:
                self._conn.executemany(
                    "DELETE FROM conversations WHERE conversation_id = ?",
                    [(cid,) for cid in conversation_ids],
                )
                self._conn.commit()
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
        with self._lock:
            if self._closed:
                return
            try:
                self._conn.execute(
                    "INSERT INTO topic_profile_cache (topic_code, git_sha, updated_at_unix, events_json, doc_json) "
                    "VALUES (?, ?, ?, ?, ?) "
                    "ON CONFLICT(topic_code) DO UPDATE SET "
                    "git_sha = excluded.git_sha, "
                    "updated_at_unix = excluded.updated_at_unix, "
                    "events_json = COALESCE(excluded.events_json, topic_profile_cache.events_json), "
                    "doc_json = COALESCE(excluded.doc_json, topic_profile_cache.doc_json)",
                    (topic_code, git_sha, now_wall, events_json, doc_json),
                )
                self._conn.commit()
            except Exception:
                logger.warning("Failed to persist topic profile %s to SQLite state", topic_code)

    def increment_qr_scan(self, ma: str, ngay: str) -> None:
        """Increment anonymous daily QR scan counter (0-PII, keyed strictly by `(ma, ngay)`)."""
        with self._lock:
            if self._closed:
                return
            try:
                self._conn.execute(
                    "INSERT INTO qr_scans (ma, ngay, luot) VALUES (?, ?, 1) "
                    "ON CONFLICT(ma, ngay) DO UPDATE SET luot = luot + 1",
                    (ma, ngay),
                )
                self._conn.commit()
            except Exception:
                logger.warning("Failed to increment QR scan counter for %s", ma)

    def list_qr_scans(self, ma: str | None = None, limit_days: int = 30) -> list[dict]:
        """Return `[{"ma", "ngay", "luot"}]` ordered newest day first (up to `limit_days` distinct days)."""
        try:
            days = int(limit_days)
        except (TypeError, ValueError):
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


def open_state_db(db_path: str | Path | None = None) -> StateSQLite | None:
    """Open `StateSQLite` fail-open: return None on unset path or disk error."""
    target = Path(db_path) if db_path is not None else state_db_path_from_env()
    if target is None:
        return None
    try:
        return StateSQLite(target)
    except Exception:
        logger.warning("Could not open SQLite state at %s; falling back to RAM-only", target)
        return None
