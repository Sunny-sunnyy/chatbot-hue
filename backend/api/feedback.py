"""Turn feedback (`POST /api/feedback`) and wrong-article reporting (`POST /api/bao_sai`)."""
import json
import logging
import os
import secrets
import threading
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from core.settings_loader import BACKEND_DIR
from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field

from api.route_deps import error_response
from api.routes.chat_metrics import GIT_SHA

logger = logging.getLogger("chat")
router = APIRouter()

MAX_TURNS = 2000
FEEDBACK_FIELDS = ("turn_id", "route", "outcome", "n_cited_sources", "rating")
FEEDBACK_LOG_PATH_ENV = "HUE_FEEDBACK_LOG_PATH"
DEFAULT_FEEDBACK_LOG_PATH = BACKEND_DIR / "logs" / "feedback_events.jsonl"
_FEEDBACK_FILE_LOCK = threading.Lock()


def feedback_log_path() -> Path | None:
    """Return destination JSONL file for durable 0-PII feedback backup, or None if disabled."""
    raw = os.getenv(FEEDBACK_LOG_PATH_ENV, "").strip()
    if raw:
        if raw.lower() in {"0", "off", "false", "none"}:
            return None
        return Path(raw)
    return DEFAULT_FEEDBACK_LOG_PATH


def _append_feedback_event(event_type: str, payload: dict) -> None:
    """Append a single 0-PII feedback/report event line to `feedback_events.jsonl` (fail-open)."""
    target = feedback_log_path()
    if target is None:
        return
    record = {
        "event": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        **payload,
        "git_sha": GIT_SHA,
    }
    line = json.dumps(record, ensure_ascii=False) + "\n"
    try:
        with _FEEDBACK_FILE_LOCK:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("a", encoding="utf-8") as handle:
                handle.write(line)
                handle.flush()
    except OSError:
        logger.warning("Failed to append %s to %s", event_type, target)


class FeedbackTurns:
    """Bounded in-memory map of turn_id -> metadata for thumbs-up/down logging."""

    def __init__(self, max_turns: int = MAX_TURNS) -> None:
        self._items: OrderedDict[str, dict] = OrderedDict()
        self._max = max_turns

    def add(self, route: str | None, outcome: str | None, n_cited_sources: int) -> str:
        turn_id = secrets.token_urlsafe(12)
        self._items[turn_id] = {"route": route, "outcome": outcome, "n_cited_sources": n_cited_sources}
        while len(self._items) > self._max:
            self._items.popitem(last=False)
        return turn_id

    def get(self, turn_id: str) -> dict | None:
        return self._items.get(turn_id)


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    turn_id: str = Field(pattern=r"^[A-Za-z0-9_-]{16}$")
    rating: Literal["up", "down"]


@router.post("/api/feedback")
async def submit_feedback(body: FeedbackRequest, request: Request):
    """Log thumb feedback for a valid recent `turn_id` without logging user text."""
    turn = request.app.state.feedback_turns.get(body.turn_id)
    if turn is None:
        return error_response(404, "unknown_turn", "Không tìm thấy lượt trả lời này.")
    payload = {"turn_id": body.turn_id, **turn, "rating": body.rating}
    logger.info("chat_feedback %s", json.dumps(payload))
    _append_feedback_event("chat_feedback", payload)
    live_traces = getattr(request.app.state, "live_traces", None)
    attach_fn = getattr(live_traces, "attach_feedback", None)
    if callable(attach_fn):
        try:
            attach_fn(body.turn_id, body.rating)
        except Exception:
            logger.warning("Failed to attach feedback to live trace ring")
    state_db = getattr(request.app.state, "state_db", None)
    attach_db_fn = getattr(state_db, "attach_trace_feedback", None)
    if callable(attach_db_fn):
        try:
            attach_db_fn(body.turn_id, body.rating)
        except Exception:
            logger.warning("Failed to attach feedback to SQLite trace_logs")
    return {"ok": True}


class ReportWrongArticleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    article_id: str = Field(alias="bai_id", min_length=1, max_length=300)


@router.post("/api/bao_sai")
async def report_wrong_article(body: ReportWrongArticleRequest, request: Request):
    """Log a user report for an exact known explore article ID."""
    articles = getattr(request.app.state, "kham_pha", None)
    if articles is None or body.article_id not in articles:
        return error_response(404, "not_found", "Không tìm thấy bài này.")
    logger.info("chat_bao_sai %s", json.dumps({"bai_id": body.article_id}, ensure_ascii=False))
    _append_feedback_event("chat_bao_sai", {"bai_id": body.article_id})
    return {"ok": True}
