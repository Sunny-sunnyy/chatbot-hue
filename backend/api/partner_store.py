"""Optional SQLite WAL store for 0-PII partner welcome configs (`partner_configs`).

Reuses the existing SQLite database path configured for `StateSQLite` (`HUE_STATE_DB_PATH`)
without modifying `state_sqlite.py` or holding a long-lived connection open across shutdown.
Never stores plaintext partner tokens (SHA-256 hex digest only) and never touches RAG prompts.
"""
from __future__ import annotations

import contextlib
import hashlib
import hmac
import logging
import os
import re
import secrets
import sqlite3
import threading
import time
import unicodedata
from collections import OrderedDict
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path

from llm import itinerary_lodging as ltl

from api.state_sqlite import state_db_path_from_env

logger = logging.getLogger("api")

PARTNER_TOKEN_HEADER = "X-Partner-Token"
MAX_GREETING_LENGTH = 240
MAX_RAW_GREETING_LENGTH = 1000
MAX_TOKEN_LENGTH = 256
TOKEN_BYTES = 24
SQLITE_TIMEOUT_S = 5.0
MAX_WRONG_PARTNER_ATTEMPTS = 20
PARTNER_LOCKOUT_SECONDS = 15 * 60
MAX_TRACKED_PARTNER_IPS = 10_000

_DUMMY_TOKEN_HASH = "0" * 64
_SCRIPT_OR_STYLE_RE = re.compile(r"<\s*(script|style)\b[^>]*>.*?<\s*/\s*\1\s*>", re.IGNORECASE | re.DOTALL)
_HTML_TAG_RE = re.compile(r"<[^>]*>")
_DANGEROUS_SCHEME_RE = re.compile(r"(?:java\s*script|vb\s*script|data)\s*:", re.IGNORECASE)
_SCHEMA_SQL = (
    "CREATE TABLE IF NOT EXISTS partner_configs ("
    "ma TEXT PRIMARY KEY, "
    "token_hash TEXT NOT NULL, "
    "loi_chao TEXT NOT NULL DEFAULT '', "
    "updated_at TEXT NOT NULL, "
    "revoked INTEGER NOT NULL DEFAULT 0"
    ")"
)
_UPSERT_TOKEN_SQL = (
    "INSERT INTO partner_configs (ma, token_hash, loi_chao, updated_at, revoked) "
    "VALUES (?, ?, '', ?, 0) "
    "ON CONFLICT(ma) DO UPDATE SET "
    "token_hash = excluded.token_hash, "
    "loi_chao = CASE WHEN partner_configs.revoked = 1 THEN '' ELSE partner_configs.loi_chao END, "
    "updated_at = excluded.updated_at, "
    "revoked = 0"
)
_WRITE_LOCK = threading.Lock()


class AttemptTracker:
    """Bounded per-IP failed-attempt tracker preserving active lockouts during LRU eviction."""

    def __init__(self, *, max_attempts: int, lockout_seconds: int, max_tracked: int) -> None:
        self.max_attempts = max_attempts
        self.lockout_seconds = lockout_seconds
        self.max_tracked = max_tracked
        self._entries: OrderedDict[str, tuple[int, float]] = OrderedDict()

    def clear(self) -> None:
        self._entries.clear()

    def reset(self, ip: str) -> None:
        self._entries.pop(ip, None)

    def retry_after(self, ip: str, now: float | None = None) -> int | None:
        current = time.monotonic() if now is None else now
        count, unlock_at = self._entries.get(ip, (0, 0.0))
        if count >= self.max_attempts and current < unlock_at:
            self._entries.move_to_end(ip)
            return max(1, int(unlock_at - current))
        return None

    def record_failure(self, ip: str, now: float | None = None) -> None:
        current = time.monotonic() if now is None else now
        count, unlock_at = self._entries.get(ip, (0, 0.0))
        if count >= self.max_attempts and current >= unlock_at:
            count = 0
        if ip not in self._entries and len(self._entries) >= self.max_tracked:
            for expired_ip in [k for k, (_, until) in self._entries.items() if until <= current]:
                self._entries.pop(expired_ip, None)
            while len(self._entries) >= self.max_tracked:
                victim = next((k for k, (cnt, _) in self._entries.items() if cnt < self.max_attempts), None)
                if victim is not None:
                    self._entries.pop(victim, None)
                else:
                    self._entries.popitem(last=False)
        self._entries[ip] = (count + 1, current + self.lockout_seconds)
        self._entries.move_to_end(ip)


partner_token_attempts = AttemptTracker(
    max_attempts=MAX_WRONG_PARTNER_ATTEMPTS,
    lockout_seconds=PARTNER_LOCKOUT_SECONDS,
    max_tracked=MAX_TRACKED_PARTNER_IPS,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def hash_partner_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _strip_repeated(pattern: re.Pattern[str], text: str) -> str:
    while True:
        updated = pattern.sub("", text)
        if updated == text:
            return updated
        text = updated


def sanitize_partner_greeting(raw: str, *, truncate: bool = False) -> str:
    """Normalize NFC and strip HTML tags, control/invisible chars, and dangerous URI schemes."""
    if not isinstance(raw, str):
        raise ValueError("loi_chao must be a string")
    text = unicodedata.normalize("NFC", raw)
    text = _strip_repeated(_SCRIPT_OR_STYLE_RE, text)
    text = _strip_repeated(_HTML_TAG_RE, text)
    text = text.replace("<", "").replace(">", "")
    text = text.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    text = "".join(ch for ch in text if not unicodedata.category(ch).startswith("C"))
    text = _strip_repeated(_DANGEROUS_SCHEME_RE, text)
    text = " ".join(text.split())
    if truncate:
        return text[:MAX_GREETING_LENGTH].rstrip()
    return text


def extract_partner_token(headers: Mapping[str, str]) -> str | None:
    """Read partner token from `X-Partner-Token` first, else `Authorization: Bearer <token>`."""
    direct = (headers.get(PARTNER_TOKEN_HEADER) or headers.get(PARTNER_TOKEN_HEADER.lower()) or "").strip()
    if direct:
        return direct if len(direct) <= MAX_TOKEN_LENGTH else None
    auth = (headers.get("Authorization") or headers.get("authorization") or "").strip()
    if auth.lower().startswith("bearer "):
        token = auth[7:].strip()
        if token and len(token) <= MAX_TOKEN_LENGTH:
            return token
    return None


def resolve_partner_db_path(state) -> Path | None:
    """Return shared SQLite WAL file path from `app.state.state_db` or `HUE_STATE_DB_PATH`."""
    state_db = getattr(state, "state_db", None)
    if state_db is not None:
        raw_path = getattr(state_db, "path", None)
        if isinstance(raw_path, (str, Path)):
            cleaned = str(raw_path).strip()
            if cleaned and cleaned != ":memory:":
                return Path(cleaned)
        return None
    env_path = state_db_path_from_env()
    if env_path is not None and str(env_path).strip() == ":memory:":
        return None
    return env_path


def lodging_directory_map(flags) -> dict[str, dict]:
    """Return public 0-PII lodging catalog keyed by canonical `ma_co_so` (empty when disabled)."""
    if not getattr(flags, "luu_tru_lich", False):
        return {}
    luu_tru_bang = getattr(flags, "luu_tru_bang", None)
    if not isinstance(luu_tru_bang, dict):
        return {}
    directory: dict[str, dict] = {}
    for idx, facility in enumerate(luu_tru_bang.get("co_so") or ()):
        ma = ltl.ma_co_so(idx, facility)
        ten = str(facility.get("ten") or "").strip()
        if not ten:
            continue
        khu = facility.get("khu")
        xep_hang = facility.get("xep_hang")
        loai_hinh = facility.get("loai_hinh")
        la_homestay = "homestay" in f"{ten} {xep_hang or ''} {loai_hinh or ''}".lower()
        directory[ma] = {
            "ma": ma,
            "ten": ten,
            "xep_hang": xep_hang,
            "loai_hinh": loai_hinh,
            "la_homestay": la_homestay,
            "khu": khu,
            "ten_khu": ltl.TEN_KHU.get(khu),
        }
    return directory


def _open_readonly_conn(db_path: Path) -> sqlite3.Connection | None:
    if not db_path.is_file():
        return None
    conn = sqlite3.connect(str(db_path), timeout=SQLITE_TIMEOUT_S, isolation_level=None)
    try:
        conn.execute("PRAGMA busy_timeout=5000;")
        conn.execute("PRAGMA query_only=ON;")
    except Exception:
        conn.close()
        raise
    return conn


def _open_write_conn(db_path: Path) -> sqlite3.Connection:
    parent_existed = db_path.parent.exists()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if not parent_existed:
        try:
            os.chmod(db_path.parent, 0o700)
        except OSError:
            logger.warning("Could not chmod 0700 on partner state directory")
    conn = sqlite3.connect(str(db_path), timeout=SQLITE_TIMEOUT_S, isolation_level=None)
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        conn.execute(_SCHEMA_SQL)
    except Exception:
        conn.close()
        raise
    try:
        os.chmod(db_path, 0o600)
    except OSError:
        logger.warning("Could not chmod 0600 on partner state database")
    return conn


def _is_missing_table(exc: sqlite3.Error) -> bool:
    return isinstance(exc, sqlite3.OperationalError) and "no such table" in str(exc).lower()


def _verify_token_row(row: tuple | None, submitted_hash: str) -> bool:
    stored_hash = str(row[0]) if row and isinstance(row[0], str) else _DUMMY_TOKEN_HASH
    is_revoked = bool(row[1]) if row else True
    matched = hmac.compare_digest(submitted_hash, stored_hash)
    return bool(row) and matched and not is_revoked


def _precheck_partner_token(db_path: Path, ma: str, submitted_hash: str) -> bool:
    """Verify token read-only first so unauthenticated calls never create tables or lock writers."""
    try:
        conn = _open_readonly_conn(db_path)
        if conn is None:
            hmac.compare_digest(_DUMMY_TOKEN_HASH, _DUMMY_TOKEN_HASH)
            return False
        with contextlib.closing(conn):
            row = conn.execute(
                "SELECT token_hash, revoked FROM partner_configs WHERE ma = ?",
                (ma,),
            ).fetchone()
        return _verify_token_row(row, submitted_hash)
    except sqlite3.Error as exc:
        if _is_missing_table(exc):
            hmac.compare_digest(_DUMMY_TOKEN_HASH, _DUMMY_TOKEN_HASH)
            return False
        raise


def verify_partner_token(db_path: Path | None, ma: str, token: str) -> bool:
    """Check token read-only in constant time before reading request body (raises on SQLite/OS error)."""
    if db_path is None or not token or len(token) > MAX_TOKEN_LENGTH:
        hmac.compare_digest(_DUMMY_TOKEN_HASH, _DUMMY_TOKEN_HASH)
        return False
    return _precheck_partner_token(db_path, ma, hash_partner_token(token))


def issue_partner_token(db_path: Path, ma: str) -> dict:
    """Generate a one-time partner token and store only its SHA-256 hex digest."""
    token = secrets.token_urlsafe(TOKEN_BYTES)
    token_hash = hash_partner_token(token)
    now_iso = utc_now_iso()
    with _WRITE_LOCK, contextlib.closing(_open_write_conn(db_path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute(_UPSERT_TOKEN_SQL, (ma, token_hash, now_iso))
            conn.execute("COMMIT")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
    return {"token": token, "updated_at": now_iso, "revoked": False}


def revoke_partner_token(db_path: Path, ma: str) -> str | None:
    """Revoke an issued partner token in place; return `updated_at` or None if never issued."""
    if not db_path.is_file():
        return None
    now_iso = utc_now_iso()
    with _WRITE_LOCK, contextlib.closing(_open_write_conn(db_path)) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            cur = conn.execute(
                "UPDATE partner_configs SET revoked = 1, updated_at = ? WHERE ma = ?",
                (now_iso, ma),
            )
            updated = cur.rowcount
            conn.execute("COMMIT")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
    return now_iso if updated else None


def update_partner_greeting(
    db_path: Path,
    ma: str,
    token: str,
    raw_greeting: str,
) -> tuple[str, str | None, str | None]:
    """Atomically verify partner token (constant-time, not revoked) and save sanitized `loi_chao`."""
    if not token or len(token) > MAX_TOKEN_LENGTH:
        hmac.compare_digest(_DUMMY_TOKEN_HASH, _DUMMY_TOKEN_HASH)
        return "unauthorized", None, None
    submitted_hash = hash_partner_token(token)
    try:
        if not _precheck_partner_token(db_path, ma, submitted_hash):
            return "unauthorized", None, None
        now_iso = utc_now_iso()
        with _WRITE_LOCK, contextlib.closing(_open_write_conn(db_path)) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute(
                    "SELECT token_hash, revoked FROM partner_configs WHERE ma = ?",
                    (ma,),
                ).fetchone()
                if not _verify_token_row(row, submitted_hash):
                    conn.execute("ROLLBACK")
                    return "unauthorized", None, None
                cleaned = sanitize_partner_greeting(raw_greeting)
                if len(cleaned) > MAX_GREETING_LENGTH:
                    conn.execute("ROLLBACK")
                    return "too_long", None, None
                conn.execute(
                    "UPDATE partner_configs SET loi_chao = ?, updated_at = ? WHERE ma = ? AND revoked = 0",
                    (cleaned, now_iso, ma),
                )
                conn.execute("COMMIT")
                return "ok", cleaned, now_iso
            except Exception:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise
    except (sqlite3.Error, OSError) as exc:
        logger.warning("Failed to update partner greeting: %s", type(exc).__name__)
        return "unavailable", None, None


def get_partner_greeting(db_path: Path | None, ma: str) -> str | None:
    """Return active non-empty partner greeting (`revoked == 0`), failing open to None."""
    if db_path is None:
        return None
    try:
        conn = _open_readonly_conn(db_path)
        if conn is None:
            return None
        with contextlib.closing(conn):
            row = conn.execute(
                "SELECT loi_chao FROM partner_configs WHERE ma = ? AND revoked = 0",
                (ma,),
            ).fetchone()
    except (sqlite3.Error, OSError) as exc:
        if not (isinstance(exc, sqlite3.Error) and _is_missing_table(exc)):
            logger.warning("Failed to read partner greeting: %s", type(exc).__name__)
        return None
    if not row or not isinstance(row[0], str):
        return None
    return sanitize_partner_greeting(row[0], truncate=True) or None


def list_partner_statuses(db_path: Path | None) -> dict[str, dict]:
    """Return read-only admin status flags per partner (never exposes `token_hash` or greeting text)."""
    if db_path is None:
        return {}
    try:
        conn = _open_readonly_conn(db_path)
        if conn is None:
            return {}
        with contextlib.closing(conn):
            rows = conn.execute(
                "SELECT ma, revoked, length(trim(loi_chao)) > 0, updated_at FROM partner_configs"
            ).fetchall()
    except (sqlite3.Error, OSError) as exc:
        if not (isinstance(exc, sqlite3.Error) and _is_missing_table(exc)):
            logger.warning("Failed to list partner statuses: %s", type(exc).__name__)
        return {}
    return {
        str(ma): {
            "co_token": True,
            "revoked": bool(revoked),
            "co_loi_chao": bool(has_greeting),
            "updated_at": str(updated_at) if updated_at is not None else None,
        }
        for ma, revoked, has_greeting, updated_at in rows
    }
