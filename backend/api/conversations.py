"""Per-conversation history and saved itinerary store (30-min TTL; RAM-only by default, optional SQLite WAL).

Stores up to `MAX_CONVERSATIONS` conversations in RAM keyed by random `conversation_id`
from HttpOnly cookie, retaining up to `MAX_TURNS` recent turns. Only persists locally to
SQLite WAL when an explicit `state_db` is attached (`HUE_STATE_DB_PATH`). Never logs
conversation content or IDs.
"""
import asyncio
import copy
import re
import secrets
import threading
import time
import weakref
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass, field

from llm.citations import CITATION_PATTERN
from llm.schedule_edit import dau_khung

TTL_SECONDS = 30 * 60
MAX_CONVERSATIONS = 500
MAX_TURNS = 5
_SPACE_BEFORE_PUNCT = re.compile(r"\s+([.,;:!?])")
# Marker prepended to previous turn's answer in history so LLM treats it as context, not evidence.
NHAN_LOI_TRUOC = (
    "[Lời trợ lý ở lượt trước — chỉ để hiểu câu hỏi tiếp; "
    "KHÔNG phải nguồn, không được trích hay coi là bằng chứng]"
)
CAT_LOI_TRUOC = 4000


def format_previous_answer(answer: str, max_chars: int = CAT_LOI_TRUOC) -> str:
    """Format immediately preceding assistant answer for history with citation tags stripped."""
    text = stored_answer(answer or "")
    if not text:
        return ""
    if len(text) > max_chars:
        text = text[:max_chars].rstrip() + " …"
    return f"{NHAN_LOI_TRUOC}\n{text}"


def stored_answer(answer: str) -> str:
    """Strip `[n]` / `[Nguồn n]` tags from an answer before storing in history."""
    text = CITATION_PATTERN.sub("", answer)
    return _SPACE_BEFORE_PUNCT.sub(r"\1", re.sub(r"[ \t]{2,}", " ", text)).strip()


# Tools whose output is time/user-dependent; turns using them do not retain previous answers.
# `tra_web` is defense-in-depth (G1-V2/G3): `trace.web["text"]` is not stored in `ConversationStore`
# (`route_deps.py` only persists `trace.answer`); listing it avoids retaining the refusal/fallback
# reply and guards against future code merging web text into `trace.answer`.
CONG_CU_KHONG_NHO_DAP = frozenset({
    "thoi_tiet",
    "ngay_lich",
    "lich_san",
    "su_kien_san",
    "lich_dang_co",
    "goi_y_luu_tru",
    "tra_web",
})

GHI_CHU_SUA_DAU = (
    "[Ghi chú hệ thống — lệnh sửa lịch ở lượt này đã được xử lý xong, "
    "lịch hiện có là lịch SAU lệnh này; không áp lại lệnh. "
    "Kết quả đã báo cho người dùng: "
)


def format_schedule_edit_note(trace) -> str:
    """Return system history note summarizing applied schedule edit lines, or empty string."""
    dong = getattr(trace, "sua_dong", ())
    return f"{GHI_CHU_SUA_DAU}{' '.join(dong)}]" if dong else ""


def should_retain_answer(trace, outcome: str | None, *, mo_cho_cuoc_co_lich: bool = False) -> bool:
    """Return True if this turn's answer may be retained for the immediately following turn."""
    thuong = (
        outcome == "success"
        and not trace.bieu_mau
        and trace.lich is None
        and trace.lich_v2 is None
        and not getattr(trace, "goi_y_luu_tru", None)
    )
    from llm import lunar_calendar as nl

    cited_sources = {getattr(nguon, "source", None) for nguon in (trace.cited or ())}
    trich_ngay_lich = nl.NGUON_SOURCE in cited_sources
    if not mo_cho_cuoc_co_lich:
        return (
            thuong
            and trace.sua is None
            and not trich_ngay_lich
            and not any(t["name"] in CONG_CU_KHONG_NHO_DAP - {"lich_san"} for t in trace.tools)
        )
    from llm.itinerary_v2 import NGUON_LICH_SOURCE

    sua = trace.sua or {}
    la_luot_sua = bool(sua.get("n_hanh_dong") or sua.get("khan_cap"))
    trich_lich = NGUON_LICH_SOURCE in cited_sources
    return (
        thuong
        and not la_luot_sua
        and not trich_lich
        and not trich_ngay_lich
        and not any(t["name"] in CONG_CU_KHONG_NHO_DAP - {"lich_dang_co", "lich_san"} for t in trace.tools)
    )


@dataclass
class Conversation:
    turns: list[tuple[str, str]] = field(default_factory=list)
    expires_at: float = 0.0
    lich: dict | None = None
    ghi_chu_cuoi: str | None = None
    # One-step undo snapshot (`sua_lich_hoan_tac`): saved itinerary before last edit + applied lines.
    lich_truoc: dict | None = None
    sua_truoc: tuple = ()
    goi_y_sua: tuple = ()
    slide_cache: dict[tuple[str, str], dict] = field(default_factory=dict)
    handbook_cache: dict[str, dict] = field(default_factory=dict)
    lich_rev: str | None = None
    nhap_lap_lich: dict | None = None


def itinerary_signature(luu: dict) -> str:
    """Return frame+departure-date hash used as undo token for a saved itinerary."""
    return dau_khung(luu["khung"], luu.get("ngay_di"))


class ConversationStore:
    def __init__(
        self,
        count_tokens: Callable[[str], int],
        *,
        ttl: float = TTL_SECONDS,
        max_conversations: int = MAX_CONVERSATIONS,
        max_turns: int = MAX_TURNS,
        keep_answers: bool = True,
        chi_dap_lien_truoc: bool = False,
        giu_dap_rut_gon: int | None = None,
        clock: Callable[[], float] = time.monotonic,
        wall_clock: Callable[[], float] = time.time,
        state_db=None,
    ) -> None:
        self._count = count_tokens
        self._ttl, self._max_conversations = ttl, max_conversations
        self._max_turns = max_turns
        self._keep_answers = keep_answers
        self.chi_dap_lien_truoc = chi_dap_lien_truoc
        self._giu_dap_rut_gon = giu_dap_rut_gon
        self._clock = clock
        self._wall_clock = wall_clock
        self._state_db = state_db
        self._items: OrderedDict[str, Conversation] = OrderedDict()
        self._locks: dict[str, weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock]] = {}
        self._state_lock = threading.Lock()
        if self._state_db is not None:
            for cid, conv in self._state_db.load_conversations(
                mono_now=self._clock(),
                wall_now=self._wall_clock(),
                max_conversations=self._max_conversations,
            ):
                self._items[cid] = conv

    def _persist_locked(self, conversation_id: str | None, conversation: Conversation | None) -> None:
        if self._state_db is not None and conversation_id and conversation is not None:
            self._state_db.upsert_conversation(
                conversation_id,
                conversation,
                mono_now=self._clock(),
                wall_now=self._wall_clock(),
            )

    def _delete_locked(self, conversation_id: str | None) -> None:
        if self._state_db is not None and conversation_id:
            self._state_db.delete_conversation(conversation_id)

    def _drop_expired(self) -> None:
        now = self._clock()
        with self._state_lock:
            expired = [cid for cid, c in self._items.items() if c.expires_at <= now]
            for cid in expired:
                del self._items[cid]
                self._locks.pop(cid, None)
            if expired and self._state_db is not None:
                self._state_db.delete_conversations(expired)

    def get_lock(self, conversation_id: str | None) -> asyncio.Lock:
        """Return per-conversation, per-event-loop `asyncio.Lock`."""
        if not conversation_id:
            return asyncio.Lock()
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.Lock()
        with self._state_lock:
            if conversation_id not in self._items:
                return asyncio.Lock()
            by_loop = self._locks.setdefault(conversation_id, weakref.WeakKeyDictionary())
            lock = by_loop.get(loop)
            if lock is None:
                lock = asyncio.Lock()
                by_loop[loop] = lock
            return lock

    def is_locked(self, conversation_id: str | None) -> bool:
        """Return True if any per-loop lock for `conversation_id` is currently held."""
        if not conversation_id:
            return False
        with self._state_lock:
            if conversation_id not in self._items:
                return False
            by_loop = self._locks.get(conversation_id)
            if not by_loop:
                return False
            return any(lock.locked() for lock in list(by_loop.values()))

    def _evict_one_locked(self, *, protect_cid: str | None = None) -> None:
        """Ưu tiên đuổi phiên rỗng rồi phiên không có lịch trước khi đuổi phiên có lịch (SEC-03)."""
        victim = next(
            (
                cid
                for cid, conv in self._items.items()
                if cid != protect_cid and conv.lich is None and not conv.turns and conv.nhap_lap_lich is None
            ),
            None,
        )
        if victim is None:
            victim = next(
                (cid for cid, conv in self._items.items() if cid != protect_cid and conv.lich is None),
                None,
            )
        if victim is None:
            victim = next((cid for cid in self._items if cid != protect_cid), None)
        if victim is None and self._items:
            victim = next(iter(self._items))
        if victim is not None:
            self._items.pop(victim, None)
            self._locks.pop(victim, None)
            self._delete_locked(victim)

    def ensure(self, conversation_id: str | None) -> str:
        """Return existing valid conversation ID or allocate a new one."""
        self._drop_expired()
        with self._state_lock:
            if conversation_id in self._items:
                return conversation_id
            new_id = secrets.token_urlsafe(16)
            conv = Conversation(expires_at=self._clock() + self._ttl)
            self._items[new_id] = conv
            while len(self._items) > self._max_conversations:
                self._evict_one_locked(protect_cid=new_id)
            self._persist_locked(new_id, conv)
            return new_id

    def history(self, conversation_id: str) -> tuple[tuple[str, str], ...]:
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            return () if conversation is None else tuple(conversation.turns)

    def history_without_last_answer(self, conversation_id: str) -> tuple[tuple[str, str], ...] | None:
        """Return history with last turn downgraded to note/empty for citation-retract retry."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is None or not conversation.turns or conversation.ghi_chu_cuoi is None:
                return None
            return (*conversation.turns[:-1], (conversation.turns[-1][0], conversation.ghi_chu_cuoi))

    def history_tokens(self, conversation_id: str) -> int:
        """Return token count of stored conversation history."""
        return self.tokens_of(self.history(conversation_id))

    def tokens_of(self, turns) -> int:
        """Return token count for an arbitrary sequence of `(question, answer)` turns."""
        return sum(self._count(q) + self._count(a) for q, a in turns)

    def append(self, conversation_id: str, question: str, answer: str, ghi_chu: str = "") -> None:
        """Append completed turn and trim history to `MAX_TURNS`."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is None:
                return
            if self.chi_dap_lien_truoc:
                if conversation.turns and conversation.ghi_chu_cuoi is not None:
                    if self._giu_dap_rut_gon is not None:
                        cu_q, cu_a = conversation.turns[-1]
                        if cu_a.startswith(NHAN_LOI_TRUOC + "\n"):
                            noi_dung_cu = cu_a[len(NHAN_LOI_TRUOC) + 1:]
                            if len(noi_dung_cu) > self._giu_dap_rut_gon:
                                rut_gon = format_previous_answer(noi_dung_cu, max_chars=self._giu_dap_rut_gon)
                                conversation.turns[-1] = (cu_q, rut_gon)
                    else:
                        conversation.turns[-1] = (conversation.turns[-1][0], conversation.ghi_chu_cuoi)
                dap = format_previous_answer(answer)
                conversation.turns.append((question, dap or ghi_chu))
                conversation.ghi_chu_cuoi = ghi_chu if dap else None
            else:
                conversation.turns.append((question, stored_answer(answer) if self._keep_answers else ghi_chu))
            del conversation.turns[:-self._max_turns]
            conversation.expires_at = self._clock() + self._ttl
            self._items.move_to_end(conversation_id)
            self._persist_locked(conversation_id, conversation)

    def get_itinerary(self, conversation_id: str | None) -> dict | None:
        """Return saved itinerary if conversation exists and has not expired."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            return None if conversation is None or conversation.expires_at <= self._clock() else conversation.lich

    def get_itinerary_rev(self, conversation_id: str | None) -> str | None:
        """Return current itinerary revision token if conversation is active and has itinerary."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is None or conversation.expires_at <= self._clock() or conversation.lich is None:
                return None
            return conversation.lich_rev

    def get_itinerary_and_rev(self, conversation_id: str | None) -> tuple[dict | None, str | None]:
        """Atomically return `(lich, lich_rev)` under store lock."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is None or conversation.expires_at <= self._clock() or conversation.lich is None:
                return None, None
            return conversation.lich, conversation.lich_rev

    def get_last_edit_lines(self, conversation_id: str | None) -> tuple[str, ...]:
        """Return last applied schedule edit lines when conversation is active and has itinerary."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is None or conversation.expires_at <= self._clock() or conversation.lich is None:
                return ()
            return tuple(conversation.sua_truoc)

    def has_any_slide_cache(self, conversation_id: str | None) -> bool:
        """Return True if an active conversation has at least one cached AI slide deck."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            return (
                conversation is not None
                and conversation.expires_at > self._clock()
                and bool(conversation.slide_cache)
            )

    def get_slide_cache(self, conversation_id: str | None, itinerary_hash: str, theme_id: str) -> dict | None:
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is None or conversation.expires_at <= self._clock():
                return None
            return conversation.slide_cache.get((itinerary_hash, theme_id))

    def save_slide_cache(self, conversation_id: str | None, itinerary_hash: str, theme_id: str, deck: dict) -> None:
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is not None and conversation.expires_at > self._clock():
                conversation.slide_cache[(itinerary_hash, theme_id)] = deck
                self._persist_locked(conversation_id, conversation)

    def get_handbook_cache(self, conversation_id: str | None, itinerary_rev: str | None) -> dict | None:
        """Return cached structured handbook JSON for `(conversation_id, itinerary_rev)`."""
        if not itinerary_rev:
            return None
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if (
                conversation is None
                or conversation.expires_at <= self._clock()
                or conversation.lich is None
                or conversation.lich_rev != itinerary_rev
            ):
                return None
            return conversation.handbook_cache.get(itinerary_rev)

    def save_handbook_cache(self, conversation_id: str | None, itinerary_rev: str | None, payload: dict) -> None:
        """Persist structured handbook JSON keyed by `(conversation_id, itinerary_rev)`."""
        if not itinerary_rev:
            return
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if (
                conversation is not None
                and conversation.expires_at > self._clock()
                and conversation.lich is not None
                and conversation.lich_rev == itinerary_rev
            ):
                conversation.handbook_cache = {itinerary_rev: copy.deepcopy(payload)}
                self._persist_locked(conversation_id, conversation)

    def get_suggested_edits(self, conversation_id: str | None) -> tuple:
        """Read-once retrieval of suggested edit lines from the previous turn."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is None or conversation.expires_at <= self._clock():
                return ()
            goi_y, conversation.goi_y_sua = conversation.goi_y_sua, ()
            if goi_y:
                self._persist_locked(conversation_id, conversation)
            return goi_y

    def save_suggested_edits(self, conversation_id: str | None, goi_y: tuple) -> None:
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is not None:
                conversation.goi_y_sua = tuple(goi_y)
                self._persist_locked(conversation_id, conversation)

    def has_planning_draft(self, conversation_id: str | None) -> bool:
        """Check non-destructively whether an active conversation holds a freeform plan draft."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            return (
                conversation is not None
                and conversation.expires_at > self._clock()
                and conversation.nhap_lap_lich is not None
            )

    def peek_planning_draft(self, conversation_id: str | None) -> dict | None:
        """Non-destructive retrieval of active freeform planning draft."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is None or conversation.expires_at <= self._clock() or conversation.nhap_lap_lich is None:
                return None
            return copy.deepcopy(conversation.nhap_lap_lich)

    def get_planning_draft(self, conversation_id: str | None, *, consume: bool = True) -> dict | None:
        """Retrieve active freeform planning draft (consumes by default unless `consume=False`)."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is None or conversation.expires_at <= self._clock():
                return None
            nhap = conversation.nhap_lap_lich
            if consume:
                conversation.nhap_lap_lich = None
                if nhap is not None:
                    self._persist_locked(conversation_id, conversation)
                return nhap
            return copy.deepcopy(nhap) if isinstance(nhap, dict) else nhap

    def save_planning_draft(self, conversation_id: str | None, nhap: dict | None) -> None:
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is not None and conversation.expires_at > self._clock():
                conversation.nhap_lap_lich = copy.deepcopy(nhap) if isinstance(nhap, dict) else None
                self._persist_locked(conversation_id, conversation)

    def attach_safety_notice(self, conversation_id: str | None, safety: str) -> None:
        """Attach storm/flood safety notice to active itinerary without rotating `lich_rev`."""
        if not conversation_id or not safety:
            return
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is None or conversation.expires_at <= self._clock() or conversation.lich is None:
                return
            conversation.lich = {**conversation.lich, "an_toan": safety}
            conversation.slide_cache.clear()
            conversation.handbook_cache.clear()
            self._persist_locked(conversation_id, conversation)

    def save_itinerary(
        self,
        conversation_id: str | None,
        lich: dict,
        truoc: dict | None = None,
        dong: tuple = (),
        reset_undo: bool = False,
    ) -> str | None:
        """Persist latest itinerary for conversation and update undo snapshot + `lich_rev`."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            if conversation is None:
                return None
            if truoc is not None:
                conversation.lich_truoc, conversation.sua_truoc = truoc, tuple(dong)
            elif (
                reset_undo
                or conversation.lich is None
                or itinerary_signature(conversation.lich) != itinerary_signature(lich)
            ):
                conversation.lich_truoc, conversation.sua_truoc = None, ()
                if reset_undo:
                    conversation.goi_y_sua = ()
            rev = lich.get("lich_rev") if isinstance(lich, dict) else None
            if not isinstance(rev, str) or not rev or rev == conversation.lich_rev:
                rev = secrets.token_hex(6)
            conversation.lich = lich
            conversation.lich_rev = rev
            conversation.nhap_lap_lich = None
            conversation.slide_cache.clear()
            conversation.handbook_cache.clear()
            conversation.expires_at = self._clock() + self._ttl
            self._items.move_to_end(conversation_id)
            self._persist_locked(conversation_id, conversation)
            return rev

    def undo_with_rev(self, conversation_id: str | None, ma: str) -> tuple[dict, tuple, str] | None:
        """Undo last edit atomically and return `(restored_itinerary, edit_lines, new_rev)`."""
        with self._state_lock:
            conversation = self._items.get(conversation_id)
            expired = conversation is None or conversation.expires_at <= self._clock()
            if (
                expired
                or conversation.lich is None
                or conversation.lich_truoc is None
                or ma != itinerary_signature(conversation.lich)
            ):
                return None
            hien_tai = conversation.lich
            lich, dong = conversation.lich_truoc, conversation.sua_truoc
            if hien_tai.get("an_toan") and not lich.get("an_toan"):
                lich = {**lich, "an_toan": hien_tai["an_toan"]}
            conversation.lich = lich
            conversation.lich_truoc = None
            conversation.sua_truoc = ()
            conversation.goi_y_sua = ()
            rev = secrets.token_hex(6)
            conversation.lich_rev = rev
            conversation.nhap_lap_lich = None
            conversation.slide_cache.clear()
            conversation.handbook_cache.clear()
            self._persist_locked(conversation_id, conversation)
            return lich, dong, rev

    def undo(self, conversation_id: str | None, ma: str) -> tuple[dict, tuple] | None:
        """Undo last edit and return `(restored_itinerary, edit_lines)` or None."""
        ra = self.undo_with_rev(conversation_id, ma)
        return None if ra is None else (ra[0], ra[1])

    def reset(self, conversation_id: str | None) -> str:
        """Drop current conversation from RAM (and SQLite if attached) and issue a new uncommitted token."""
        with self._state_lock:
            self._items.pop(conversation_id, None)
            if conversation_id:
                self._locks.pop(conversation_id, None)
            self._delete_locked(conversation_id)
        return secrets.token_urlsafe(16)
