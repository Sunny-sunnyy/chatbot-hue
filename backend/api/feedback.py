"""Turn feedback (`POST /api/feedback`) and wrong-article reporting (`POST /api/bao_sai`)."""
import json
import logging
import secrets
from collections import OrderedDict
from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field

from api.route_deps import error_response

logger = logging.getLogger("chat")
router = APIRouter()

MAX_TURNS = 2000
FEEDBACK_FIELDS = ("turn_id", "route", "outcome", "n_cited_sources", "rating")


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
    logger.info("chat_feedback %s", json.dumps({"turn_id": body.turn_id, **turn, "rating": body.rating}))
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
    return {"ok": True}
