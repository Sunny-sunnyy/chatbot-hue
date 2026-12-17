"""In-memory cross-conversation answer cache (24h TTL, RAM-only, no disk persistence).

Only exact normalized-question matches on first turns with pure corpus answers
(and search-only tools) are cached and replayed.
"""
import hashlib
import time
import unicodedata
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass

from llm import weather_forecast as tt

DEFAULT_TTL_SECONDS = 24 * 60 * 60
MAX_CACHE_ENTRIES = 500


@dataclass(frozen=True)
class CachedAnswer:
    """Cached turn payload: raw model text, cited sources, notice, and route."""

    answer: str
    cited: tuple
    notice: str | None
    route: str


def normalize_query(query: str) -> str:
    """Normalize query for exact cache matching (NFC + collapsed whitespace + casefold)."""
    return " ".join(unicodedata.normalize("NFC", query).split()).casefold()


def version_digest(*parts: str | bytes) -> str:
    """Hash runtime factors (corpus build, instructions, model, flags, git sha) into a version key."""
    digest = hashlib.sha256()
    for part in parts:
        raw = part if isinstance(part, bytes) else part.encode("utf-8")
        digest.update(len(raw).to_bytes(8, "big") + raw)
    return digest.hexdigest()


def is_cacheable_turn(trace, is_refusal: bool) -> bool:
    """Return True if a completed first-turn answer comes purely from corpus search."""
    has_safety_notice = tt.CAU_BAO_LU in (trace.notice or "") or trace.luu_y_nguon is not None
    return (
        not is_refusal
        and trace.fixed_outcome is None
        and trace.citation_error is None
        and bool(trace.cited)
        and trace.kiem_so_go is None
        and trace.emergency_by is None
        and trace.web is None
        and trace.lich is None
        and trace.lich_v2 is None
        and trace.clarify is None
        and trace.lam_thay is None
        and trace.today is None
        and trace.thoi_tiet_noi is None
        and trace.thoi_tiet_dau is None
        and all(tool["name"] == "tim_kho" for tool in trace.tools)
        and not has_safety_notice
    )


class AnswerCache:
    """Bounded LRU + TTL in-memory cache keyed by version digest and normalized query."""

    def __init__(
        self,
        version: str,
        *,
        ttl_seconds: float = DEFAULT_TTL_SECONDS,
        max_entries: int = MAX_CACHE_ENTRIES,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._version = version
        self._ttl_seconds = ttl_seconds
        self._max_entries = max_entries
        self._clock = clock
        self._entries: OrderedDict[str, tuple[float, CachedAnswer]] = OrderedDict()

    def _cache_key(self, query: str) -> str:
        return version_digest(self._version, normalize_query(query))

    def get(self, query: str) -> CachedAnswer | None:
        key = self._cache_key(query)
        entry = self._entries.get(key)
        if entry is None:
            return None
        if entry[0] <= self._clock():
            del self._entries[key]
            return None
        self._entries.move_to_end(key)
        return entry[1]

    def put(self, query: str, entry: CachedAnswer) -> None:
        key = self._cache_key(query)
        self._entries.pop(key, None)
        self._entries[key] = (self._clock() + self._ttl_seconds, entry)
        while len(self._entries) > self._max_entries:
            self._entries.popitem(last=False)

    def __len__(self) -> int:
        return len(self._entries)
