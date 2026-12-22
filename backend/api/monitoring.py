"""Owner-only monitoring & read-only Studio routes (`/api/theo_doi*`).

Requires `HUE_KHOA_THEO_DOI` (>= 16 chars) and matching `X-Khoa-Theo-Doi` header; `GET /api/theo_doi`
returns 404 when disabled (legacy contract), while `/api/theo_doi/*` fails closed with 503 when
unconfigured. All routes return 403 on wrong key and 429 for 15 minutes after 5 consecutive failures.
Never writes to `knowledge-base-hue/` on disk; exports `DE_XUAT.md` purely in memory.
"""
import asyncio
import hmac
import json
import logging
import os
import re
import sqlite3
import time
import unicodedata
from collections import Counter, OrderedDict
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from core.logging_setup import LOG_FILE_NAME, LOGS_DIR
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response
from llm.web_fallback import SERPER_CACHE_MAX_ENTRIES

from api.feedback import feedback_log_path
from api.live_trace import (
    LIVE_TRACE_CAPACITY,
    LIVE_TRACE_TTL_MINUTES,
    LiveTraceRingBuffer,
    estimate_prompt_cache_saved_usd,
    live_trace_ring_enabled,
    live_trace_show_text_enabled,
)
from api.partner_store import (
    issue_partner_token,
    list_partner_statuses,
    lodging_directory_map,
    resolve_partner_db_path,
    revoke_partner_token,
)
from api.route_deps import get_flags
from api.routes.chat_metrics import GIT_SHA

logger = logging.getLogger("api")
router = APIRouter()

MONITORING_KEY_ENV = "HUE_KHOA_THEO_DOI"
MONITORING_LOCAL_BYPASS_ENV = "HUE_THEO_DOI_KHONG_KHOA_LOCAL"
MONITORING_KEY_HEADER = "X-Khoa-Theo-Doi"
_LOCAL_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})
_TRUTHY_ENV_VALUES = frozenset({"1", "true"})
_PROXY_HEADERS = ("x-forwarded-for", "forwarded", "x-real-ip")
MIN_KEY_LENGTH = 16
SUMMARY_DAYS = 14
ROTATED_BACKUP_COUNT = 3
PROBE_MODEL = "probe"
NON_ERROR_OUTCOMES = frozenset({
    "success", "out_of_scope", "emergency", "hoi_lai", "clarify_ambiguous", "sua_the", "lam_thay", "lap_lich_nhap",
})
FIXED_REFUSAL_OUTCOMES = frozenset({"max_turns", "refusal_no_sources"})
CLIENT_DISCONNECT_OUTCOME = "client_disconnected"
SUMMARY_COLUMNS = ("tra_loi", "tu_choi", "ngoai_pham_vi", "web", "lich", "cache", "ngat", "loi")
NO_LATENCY_COLUMNS = ("loi", "ngat")

MAX_WRONG_KEY_ATTEMPTS = 5
LOCKOUT_SECONDS = 15 * 60
MAX_TRACKED_FAILED_IPS = 10_000
VIETNAM_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
_failed_attempts: OrderedDict[str, tuple[int, float]] = OrderedDict()
_NO_STORE_HEADERS = {"Cache-Control": "no-store"}
MIN_STUDIO_DAYS = 1
MAX_STUDIO_DAYS = 90
DEFAULT_LLM_DAYS = 7
DEFAULT_QR_DAYS = 30
MAX_FEEDBACK_LINE_CHARS = 16_384
MAX_GAP_ROWS = 50
_DAY_PREFIX_RE = re.compile(r"\A(\d{4}-\d{2}-\d{2})")
_MD_ESCAPE_RE = re.compile(r"([\\`*_}{\[\]()#!|~])")
_DANGEROUS_SCHEME_RE = re.compile(r"(?:java\s*script|vb\s*script|data)\s*:", re.IGNORECASE)


def _classify_turn(metric: dict) -> str:
    """Assign each `chat_metrics` entry to exactly one summary column."""
    outcome = metric.get("outcome")
    if outcome == CLIENT_DISCONNECT_OUTCOME:
        return "ngat"
    if outcome in FIXED_REFUSAL_OUTCOMES:
        return "tu_choi"
    if outcome not in NON_ERROR_OUTCOMES:
        return "loi"
    if metric.get("cache") == "trung":
        return "cache"
    sua_lich = metric.get("sua_lich")
    has_itinerary_edit = False
    if isinstance(sua_lich, Mapping):
        n_hd = sua_lich.get("n_hanh_dong")
        n_ap = sua_lich.get("n_ap")
        if isinstance(n_hd, int) and not isinstance(n_hd, bool):
            has_itinerary_edit = n_hd > 0 or (isinstance(n_ap, int) and not isinstance(n_ap, bool) and n_ap > 0)
        else:
            has_itinerary_edit = True
    elif sua_lich is not None:
        has_itinerary_edit = True
    if outcome == "lap_lich_nhap" or metric.get("lich_trinh_ok") is not None or has_itinerary_edit:
        return "lich"
    if outcome in ("out_of_scope", "emergency"):
        return "ngoai_pham_vi"
    if metric.get("has_web_section"):
        return "web"
    return "tu_choi" if metric.get("refusal") else "tra_loi"


def _numeric_or_none(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _percentile(values: list, quantile: float):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(quantile * (len(ordered) - 1)))] if ordered else None


def summarize_metrics_logs(log_lines, max_days: int = SUMMARY_DAYS) -> dict:
    """Aggregate `chat_metrics` log lines by server date, newest date first."""
    by_day: dict[str, dict] = {}
    skipped_probe = skipped_malformed = 0
    for line in log_lines:
        if "chat_metrics " not in line:
            continue
        try:
            metric = json.loads(line.split("chat_metrics ", 1)[1])
            day_iso = datetime.strptime(line[1:11], "%Y-%m-%d").date().isoformat()
            if not isinstance(metric, dict):
                raise ValueError("metric payload is not an object")
        except ValueError:
            skipped_malformed += 1
            continue
        if metric.get("model") == PROBE_MODEL:
            skipped_probe += 1
            continue
        bucket = by_day.setdefault(day_iso, {"counts": Counter(), "usd": 0.0, "ms": [], "git_sha": None})
        category = _classify_turn(metric)
        bucket["counts"][category] += 1
        bucket["usd"] += _numeric_or_none(metric.get("usd")) or 0
        if category not in NO_LATENCY_COLUMNS and _numeric_or_none(metric.get("total_ms")) is not None:
            bucket["ms"].append(metric["total_ms"])
        bucket["git_sha"] = metric.get("git_sha") or bucket["git_sha"]
    rows = [
        {
            "ngay": day_iso,
            "luot": sum(bucket["counts"].values()),
            **{col: bucket["counts"][col] for col in SUMMARY_COLUMNS},
            "usd": round(bucket["usd"], 4),
            "p50_ms": _percentile(bucket["ms"], 0.5),
            "p95_ms": _percentile(bucket["ms"], 0.95),
            "git_sha": bucket["git_sha"],
        }
        for day_iso, bucket in sorted(by_day.items(), reverse=True)[:max_days]
    ]
    return {"ngay": rows, "bo_model_gia": skipped_probe, "bo_dong_hong": skipped_malformed}


def read_rotated_logs(logs_dir: Path = LOGS_DIR):
    """Yield lines from rotated application logs oldest-first, ending with active log."""
    filenames = [f"{LOG_FILE_NAME}.{i}" for i in range(ROTATED_BACKUP_COUNT, 0, -1)] + [LOG_FILE_NAME]
    for filename in filenames:
        path = logs_dir / filename
        if path.is_file():
            with path.open(encoding="utf-8", errors="replace") as handle:
                yield from handle


def is_valid_monitoring_key(submitted: str | None) -> bool | None:
    """Return None when monitoring is disabled, True on key match, False otherwise."""
    configured = os.getenv(MONITORING_KEY_ENV, "").strip()
    if len(configured) < MIN_KEY_LENGTH:
        return None
    return hmac.compare_digest((submitted or "").encode(), configured.encode())


def _now_vn_label() -> str:
    return datetime.now(VIETNAM_TZ).strftime("%H:%M %d/%m/%Y")


def _clamp_days(days: int) -> int:
    return max(MIN_STUDIO_DAYS, min(MAX_STUDIO_DAYS, int(days)))


def _parse_days_param(request: Request, *, default: int) -> int | JSONResponse:
    """Parse optional integer `days` query param after auth, clamping to `1..90` or returning `422`."""
    raw = request.query_params.get("days")
    if raw is None:
        return _clamp_days(default)
    try:
        if not raw or len(raw) > 64:
            raise ValueError("invalid days length")
        return _clamp_days(int(raw))
    except ValueError:
        return JSONResponse(
            {"error": {"code": "invalid_request", "message": "Tham số days phải là số nguyên."}},
            status_code=422,
            headers=_NO_STORE_HEADERS,
        )


def _is_local_bypass_allowed(request: Request) -> bool:
    """Allow passwordless `#/theo-doi` ONLY on explicit direct loopback with env flag enabled."""
    flag = os.getenv(MONITORING_LOCAL_BYPASS_ENV, "").strip().lower()
    if flag not in _TRUTHY_ENV_VALUES:
        return False
    if request.client is None or request.client.host not in _LOCAL_HOSTS:
        return False
    if any(h in request.headers for h in _PROXY_HEADERS):
        return False
    return True


def _check_monitoring_auth(request: Request, *, disabled_status: int = 404) -> JSONResponse | None:
    """Validate `X-Khoa-Theo-Doi` with shared LRU brute-force lockout; allow direct loopback only when opted in."""
    if _is_local_bypass_allowed(request):
        return None
    raw_key = request.headers.get(MONITORING_KEY_HEADER)
    valid = is_valid_monitoring_key(raw_key)
    if valid is None:
        detail = "Not Found" if disabled_status == 404 else "Trang theo dõi chưa cấu hình khoá quản trị."
        return JSONResponse({"detail": detail}, status_code=disabled_status, headers=_NO_STORE_HEADERS)
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    wrong_count, unlock_at = _failed_attempts.get(ip, (0, 0.0))
    if wrong_count >= MAX_WRONG_KEY_ATTEMPTS:
        if now < unlock_at:
            _failed_attempts.move_to_end(ip)
            return JSONResponse(
                {"detail": "Nhập sai khoá quá nhiều lần. Chờ 15 phút rồi thử lại."},
                status_code=429,
                headers={**_NO_STORE_HEADERS, "Retry-After": str(max(1, int(unlock_at - now)))},
            )
        wrong_count = 0
    if not valid:
        if not raw_key:
            # Trình duyệt dò chế độ khi mở/F5 `#/theo-doi` không kèm header khoá;
            # header rỗng không thể đoán khoá >= 16 ký tự nên không cộng vào sổ khoá IP.
            return JSONResponse({"detail": "Yêu cầu khoá quản trị."}, status_code=403, headers=_NO_STORE_HEADERS)
        if ip not in _failed_attempts and len(_failed_attempts) >= MAX_TRACKED_FAILED_IPS:
            for expired_ip in [k for k, (_, until) in _failed_attempts.items() if until <= now]:
                _failed_attempts.pop(expired_ip, None)
            while len(_failed_attempts) >= MAX_TRACKED_FAILED_IPS:
                # Ưu tiên đẩy IP chưa bị khóa (cũ nhất) để spray 1 lần sai không xóa khóa brute-force đang hiệu lực.
                victim = next(
                    (k for k, (cnt, _) in _failed_attempts.items() if cnt < MAX_WRONG_KEY_ATTEMPTS),
                    None,
                )
                if victim is not None:
                    _failed_attempts.pop(victim, None)
                else:
                    _failed_attempts.popitem(last=False)
        _failed_attempts[ip] = (wrong_count + 1, now + LOCKOUT_SECONDS)
        _failed_attempts.move_to_end(ip)
        return JSONResponse({"detail": "Sai khoá."}, status_code=403, headers=_NO_STORE_HEADERS)
    _failed_attempts.pop(ip, None)
    return None


def _empty_llm_turns_summary() -> dict:
    return {
        "ngay": [],
        "theo_route": [],
        "theo_git_sha": [],
        "tong": {
            "luot": 0,
            "loi": 0,
            "web": 0,
            "usd": 0.0,
            "input_tokens": 0,
            "output_tokens": 0,
            "cached_tokens": 0,
            "reasoning_tokens": 0,
            "n_llm_calls": 0,
            "p50_ms": None,
            "p95_ms": None,
            "p50_first_text_ms": None,
            "p95_first_text_ms": None,
        },
    }


def _strip_controls(value: str) -> str:
    text = unicodedata.normalize("NFC", value).replace("\r", " ").replace("\n", " ").replace("\t", " ")
    text = "".join(ch for ch in text if not unicodedata.category(ch).startswith("C"))
    return " ".join(text.split())


def _safe_day(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    match = _DAY_PREFIX_RE.match(value.strip())
    if not match:
        return None
    day = match.group(1)
    try:
        datetime.strptime(day, "%Y-%m-%d")
    except ValueError:
        return None
    return day


def _safe_label(value: object, *, max_len: int = 64, default: str = "khong_ro") -> str:
    if not isinstance(value, str):
        return default
    cleaned = _strip_controls(value)
    return cleaned[:max_len] if cleaned else default


def _safe_article_id(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    if not cleaned or len(cleaned) > 300:
        return None
    if ".." in cleaned or cleaned.startswith("/") or "sealed" in cleaned.lower():
        return None
    if any(unicodedata.category(ch).startswith("C") for ch in cleaned):
        return None
    return cleaned


def _bump_count_and_last_day(
    counts: Counter,
    last_days: dict[str, str | None],
    key,
    day: str | None,
) -> None:
    counts[key] += 1
    if day and (last_days.get(key) is None or day > str(last_days[key])):
        last_days[key] = day


def _parse_feedback_line(raw_line: str) -> dict | None:
    if len(raw_line) > MAX_FEEDBACK_LINE_CHARS:
        return None
    stripped = raw_line.strip()
    if not stripped:
        return None
    try:
        obj = json.loads(stripped)
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


def summarize_feedback_events(log_lines, *, article_titles: Mapping[str, str] | None = None) -> dict:
    """Aggregate 0-PII feedback/report JSONL lines using a strict field whitelist (never reads raw queries/IPs)."""
    titles = article_titles or {}
    total_valid = up_count = down_count = wrong_count = skipped = 0
    article_counts: Counter[str] = Counter()
    article_last: dict[str, str | None] = {}
    down_counts: Counter[tuple[str, str]] = Counter()
    down_last: dict[tuple[str, str], str | None] = {}
    reason_counts: Counter[str] = Counter()

    for raw_line in log_lines:
        if not raw_line.strip():
            continue
        record = _parse_feedback_line(raw_line)
        if record is None:
            skipped += 1
            continue
        event = record.get("event")
        day = _safe_day(record.get("timestamp"))
        if event == "chat_bao_sai":
            article_id = _safe_article_id(record.get("bai_id"))
            if article_id is None:
                skipped += 1
                continue
            total_valid += 1
            wrong_count += 1
            _bump_count_and_last_day(article_counts, article_last, article_id, day)
            reason = _safe_label(record.get("ly_do"), default="bao_sai_bai")
            reason_counts[reason] += 1
        elif event == "chat_feedback":
            rating = record.get("rating")
            if rating not in ("up", "down"):
                skipped += 1
                continue
            total_valid += 1
            if rating == "up":
                up_count += 1
                continue
            down_count += 1
            route = _safe_label(record.get("route"))
            outcome = _safe_label(record.get("outcome"))
            _bump_count_and_last_day(down_counts, down_last, (route, outcome), day)
            reason = _safe_label(record.get("ly_do"), default=f"down:{outcome}")
            reason_counts[reason] += 1
        else:
            skipped += 1

    articles = [
        {
            "bai_id": bai_id,
            "tieu_de": _strip_controls(str(titles[bai_id]))[:160] if bai_id in titles else None,
            "so_lan": count,
            "lan_cuoi": article_last.get(bai_id),
        }
        for bai_id, count in sorted(article_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:MAX_GAP_ROWS]
    ]
    down_groups = [
        {
            "nhom": f"{route} · {outcome}",
            "route": route,
            "outcome": outcome,
            "so_lan": count,
            "lan_cuoi": down_last.get((route, outcome)),
        }
        for (route, outcome), count in sorted(down_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:MAX_GAP_ROWS]
    ]
    reasons = [
        {"ly_do": reason, "so_lan": count}
        for reason, count in sorted(reason_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:MAX_GAP_ROWS]
    ]
    return {
        "tong_su_kien": total_valid,
        "phan_hoi_tot": up_count,
        "phan_hoi_xau": down_count,
        "tong_bao_sai": wrong_count,
        "bo_dong_hong": skipped,
        "bai_bao_sai": articles,
        "nhom_phan_hoi_xau": down_groups,
        "theo_ly_do": reasons,
        "chi_doc": True,
    }


def _read_feedback_summary(path: Path | None, article_titles: Mapping[str, str] | None = None) -> dict:
    if path is None or not path.is_file():
        return {**summarize_feedback_events((), article_titles=article_titles), "nguon_bat": path is not None}
    try:
        with path.open(encoding="utf-8", errors="replace") as handle:
            return {**summarize_feedback_events(handle, article_titles=article_titles), "nguon_bat": True}
    except OSError:
        logger.warning("Failed to read feedback events file for knowledge gaps")
        return {**summarize_feedback_events((), article_titles=article_titles), "nguon_bat": True, "loi_doc": True}


def escape_markdown_cell(value: object, *, max_len: int = 160) -> str:
    """Neutralize spreadsheet formula triggers, HTML tags, dangerous URI schemes, and Markdown syntax."""
    if value is None:
        return "–"
    text = _strip_controls(str(value))
    while True:
        updated = _DANGEROUS_SCHEME_RE.sub("", text)
        if updated == text:
            break
        text = updated
    text = " ".join(text.split())[:max_len]
    if not text:
        return "–"
    needs_formula_guard = text[0] in ("=", "+", "-", "@")
    escaped = text.replace("<", "&lt;").replace(">", "&gt;")
    escaped = _MD_ESCAPE_RE.sub(r"\\\1", escaped)
    if needs_formula_guard or escaped[0] in ("=", "+", "-", "@"):
        escaped = "'" + escaped
    return escaped


def render_de_xuat_markdown(summary: Mapping[str, object], *, generated_at: str) -> str:
    """Render a read-only 0-PII `DE_XUAT.md` download strictly in memory (no disk write)."""
    lines = [
        "# Đề xuất rà soát lỗ hổng tri thức (chỉ-đọc)",
        "",
        f"- Thời điểm xuất (giờ Việt Nam): {escape_markdown_cell(generated_at, max_len=40)}",
        "- Nguồn: tổng hợp 0-PII từ `feedback_events.jsonl` (không chứa câu hỏi thô, IP hay cookie).",
        "- Nguyên tắc an toàn: máy chủ **không** ghi vào `knowledge-base-hue/`. "
        "Hãy rà soát tệp này ở máy cá nhân và đi qua `ops.propose_corpus_edit` → "
        "`ops.approve_corpus_edit` → `ingestion.cap_nhat_rieng`.",
        "",
        "## Tổng quan",
        "",
        "| Chỉ số | Giá trị |",
        "| --- | ---: |",
        f"| Tổng sự kiện hợp lệ | {int(summary.get('tong_su_kien') or 0)} |",
        f"| Phản hồi tốt | {int(summary.get('phan_hoi_tot') or 0)} |",
        f"| Phản hồi xấu | {int(summary.get('phan_hoi_xau') or 0)} |",
        f"| Lượt báo sai bài | {int(summary.get('tong_bao_sai') or 0)} |",
        f"| Dòng hỏng đã bỏ | {int(summary.get('bo_dong_hong') or 0)} |",
        "",
        "## Bài viết bị báo sai",
        "",
    ]
    articles = summary.get("bai_bao_sai") or ()
    if articles:
        lines.extend(["| Bài | Tiêu đề | Số lần | Lần cuối |", "| --- | --- | ---: | --- |"])
        for row in articles:
            lines.append(
                f"| {escape_markdown_cell(row.get('bai_id'), max_len=160)} "
                f"| {escape_markdown_cell(row.get('tieu_de'), max_len=120)} "
                f"| {int(row.get('so_lan') or 0)} "
                f"| {escape_markdown_cell(row.get('lan_cuoi'), max_len=20)} |"
            )
    else:
        lines.append("Chưa có lượt báo sai bài nào.")

    lines.extend(["", "## Nhóm phản hồi xấu theo route và kết cục", ""])
    down_groups = summary.get("nhom_phan_hoi_xau") or ()
    if down_groups:
        lines.extend(["| Route | Kết cục | Số lần | Lần cuối |", "| --- | --- | ---: | --- |"])
        for row in down_groups:
            lines.append(
                f"| {escape_markdown_cell(row.get('route'), max_len=64)} "
                f"| {escape_markdown_cell(row.get('outcome'), max_len=64)} "
                f"| {int(row.get('so_lan') or 0)} "
                f"| {escape_markdown_cell(row.get('lan_cuoi'), max_len=20)} |"
            )
    else:
        lines.append("Chưa có phản hồi xấu nào.")

    lines.extend(["", "## Gom theo lý do", ""])
    reasons = summary.get("theo_ly_do") or ()
    if reasons:
        lines.extend(["| Lý do | Số lần |", "| --- | ---: |"])
        for row in reasons:
            lines.append(
                f"| {escape_markdown_cell(row.get('ly_do'), max_len=64)} | {int(row.get('so_lan') or 0)} |"
            )
    else:
        lines.append("Chưa có dữ liệu lý do.")
    lines.append("")
    return "\n".join(lines)


def _article_titles_map(state) -> dict[str, str]:
    articles = getattr(state, "kham_pha", None)
    if not isinstance(articles, Mapping):
        return {}
    return {
        str(k): str(v.get("tieu_de") or "")
        for k, v in articles.items()
        if isinstance(v, Mapping) and v.get("tieu_de")
    }


def _read_ram_mb() -> tuple[float | None, float | None]:
    """Read process VmRSS and host/cgroup memory total in MB from `/proc` (fail-open, 0 dependencies)."""
    rss_mb: float | None = None
    total_mb: float | None = None
    try:
        for line in Path("/proc/self/status").read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("VmRSS:"):
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    rss_mb = round(int(parts[1]) / 1024.0, 1)
                break
    except OSError:
        pass
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("MemTotal:"):
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    total_mb = round(int(parts[1]) / 1024.0, 1)
                break
    except OSError:
        pass
    try:
        cg = Path("/sys/fs/cgroup/memory.max").read_text(encoding="utf-8").strip()
        if cg.isdigit():
            cg_mb = round(int(cg) / (1024.0 * 1024.0), 1)
            if total_mb is None or (cg_mb > 0 and cg_mb < total_mb):
                total_mb = cg_mb
    except OSError:
        pass
    return rss_mb, total_mb


def _serper_cache_snapshot(state) -> dict:
    cache = getattr(state, "serper_cache", None)
    snap_fn = getattr(cache, "snapshot", None)
    if callable(snap_fn):
        try:
            return dict(snap_fn())
        except Exception:
            pass
    return {
        "enabled": False,
        "size": 0,
        "max_size": SERPER_CACHE_MAX_ENTRIES,
        "hits": 0,
        "misses": 0,
        "hit_rate": None,
        "saved_usd": 0.0,
    }


def _vision_stats_snapshot(state) -> dict:
    stats = getattr(state, "vision_stats", None)
    snap_fn = getattr(stats, "snapshot", None)
    if callable(snap_fn):
        try:
            return dict(snap_fn())
        except Exception:
            pass
    return {
        "total": 0,
        "direct_accept": 0,
        "direct_reject": 0,
        "escalate_vlm": 0,
        "off": 0,
        "local_zero_usd_rate": None,
    }


def _savings_payload(state, tong: Mapping[str, object]) -> dict:
    cached_tokens = int(tong.get("cached_tokens") or 0)
    input_tokens = int(tong.get("input_tokens") or 0)
    serper = _serper_cache_snapshot(state)
    vision = _vision_stats_snapshot(state)
    vision_local = int(vision.get("direct_accept") or 0) + int(vision.get("direct_reject") or 0)
    vision_total = int(vision.get("total") or 0)
    return {
        "prompt_cache_usd": round(estimate_prompt_cache_saved_usd(cached_tokens, 0), 6),
        "cached_tokens": cached_tokens,
        "input_tokens": input_tokens,
        "serper_cache_hits": int(serper.get("hits") or 0),
        "serper_cache_usd": round(float(serper.get("saved_usd") or 0.0), 6),
        "vision_local_count": vision_local,
        "vision_total_count": vision_total,
        "vision_local_rate": vision.get("local_zero_usd_rate"),
    }


def _stage_avg_ms_from_state(state) -> dict | None:
    ring = getattr(state, "live_traces", None)
    fn = getattr(ring, "stage_avg_ms", None)
    if callable(fn):
        try:
            return fn()
        except Exception:
            return None
    return None


def _circuit_breaker_snapshot(state) -> dict:
    generator = getattr(state, "generator", None)
    responses_model = getattr(generator, "responses_model", None)
    primary_model = getattr(generator, "model", None)
    fallback_obj = getattr(responses_model, "_fallback_model", None)
    fallback_model = getattr(fallback_obj, "model", None) or (os.getenv("HUE_FALLBACK_MODEL", "").strip() or None)
    breaker = getattr(responses_model, "_breaker", None)
    cb_enabled = bool(getattr(breaker, "enabled", False))
    state_fn = getattr(responses_model, "circuit_state", None)
    if callable(state_fn):
        try:
            snap = dict(state_fn())
            return {
                "enabled": cb_enabled,
                "state": snap.get("state", "CLOSED"),
                "failures": int(snap.get("failures") or 0),
                "opened_at": snap.get("opened_at"),
                "fallback_configured": bool(snap.get("fallback_configured", False)),
                "fallback_calls": int(snap.get("fallback_calls") or 0),
                "primary_model": primary_model,
                "fallback_model": fallback_model,
            }
        except Exception:
            pass
    return {
        "enabled": cb_enabled,
        "state": "CLOSED",
        "failures": 0,
        "opened_at": None,
        "fallback_configured": fallback_obj is not None,
        "fallback_calls": 0,
        "primary_model": primary_model,
        "fallback_model": fallback_model,
    }


def _onnx_snapshot(state) -> dict:
    retrieval = getattr(state, "retrieval_service", None)
    settings = getattr(state, "runtime_settings", None)
    runtime_cfg = settings.get("full_corpus_runtime") if isinstance(settings, Mapping) else {}
    runtime_cfg = runtime_cfg if isinstance(runtime_cfg, Mapping) else {}
    image_cfg = settings.get("anh") if isinstance(settings, Mapping) else {}
    image_cfg = image_cfg if isinstance(image_cfg, Mapping) else {}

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
    vision_ready = cascade is not None
    vision_enabled = vision_ready or bool(image_cfg.get("vision_cascade_enabled"))
    vision_alpha = getattr(cascade, "alpha_key", None) or (
        str(image_cfg.get("vision_cascade_alpha")) if image_cfg.get("vision_cascade_alpha") else None
    )

    return {
        "e5": {
            "ready": bool(getattr(state, "retrieval_ready", False)),
            "treatment": str(treatment) if treatment else None,
        },
        "reranker": {
            "enabled": rerank_enabled,
            "ready": rerank_ready,
            "mode": str(rerank_mode),
            "pool": rerank_pool,
        },
        "vision_ood": {
            "enabled": vision_enabled,
            "ready": vision_ready,
            "alpha": vision_alpha,
        },
    }


def _error_budget_24h_snapshot(state) -> dict:
    state_db = getattr(state, "state_db", None)
    budget_fn = getattr(state_db, "summarize_error_budget_24h", None)
    if callable(budget_fn):
        try:
            return dict(budget_fn())
        except Exception:
            pass
    ring = getattr(state, "live_traces", None)
    if isinstance(ring, LiveTraceRingBuffer):
        traces = [t for t in ring.list_traces(limit=ring.capacity) if t.get("kind") == "chat"]
        total = len(traces)
        errors = sum(
            1
            for t in traces
            if (int(t.get("status_code") or 0) >= 500)
            or (
                t.get("outcome") is not None
                and t.get("outcome") not in NON_ERROR_OUTCOMES
                and t.get("outcome") not in FIXED_REFUSAL_OUTCOMES
                and t.get("outcome") != CLIENT_DISCONNECT_OUTCOME
            )
        )
        rate = round(errors / total, 4) if total > 0 else None
        return {
            "total_turns": total,
            "error_turns": errors,
            "error_rate": rate,
            "slo_target": 0.02,
            "within_budget": True if rate is None else (errors / total) <= 0.02,
        }
    return {
        "total_turns": 0,
        "error_turns": 0,
        "error_rate": None,
        "slo_target": 0.02,
        "within_budget": True,
    }


def _runtime_snapshot(state) -> dict:
    rss_mb, total_mb = _read_ram_mb()
    state_db = getattr(state, "state_db", None)
    limiter = getattr(state, "rate_limiter", None)
    snap_rl = getattr(limiter, "snapshot", None)
    if callable(snap_rl):
        rl_info = dict(snap_rl())
    else:
        rl_info = {
            "limit_per_minute": 0,
            "limit_per_day": 0,
            "total_limit_per_day": 0,
            "blocked_429_minute": 0,
            "blocked_429_today": 0,
        }
    ring = getattr(state, "live_traces", None)
    has_sqlite_traces = state_db is not None and callable(getattr(state_db, "list_trace_logs", None))
    storage_mode = "sqlite" if has_sqlite_traces else "ram"
    count_override = None
    if has_sqlite_traces and callable(getattr(state_db, "count_trace_logs", None)):
        try:
            count_override = int(state_db.count_trace_logs())
        except Exception:
            count_override = None
    ring_status = (
        ring.status(storage=storage_mode, count_override=count_override)
        if isinstance(ring, LiveTraceRingBuffer)
        else {
            "enabled": live_trace_ring_enabled(),
            "storage": storage_mode,
            "show_text": live_trace_show_text_enabled(),
            "capacity": LIVE_TRACE_CAPACITY,
            "count": count_override or 0,
            "ttl_minutes": LIVE_TRACE_TTL_MINUTES,
        }
    )
    flags = getattr(state, "assistant_flags", None)
    planner_engine = str(
        getattr(flags, "planner_engine", None) or os.getenv("HUE_PLANNER_ENGINE", "greedy_v2").strip() or "greedy_v2"
    )
    started_at = getattr(state, "started_at_monotonic", None)
    uptime_s = max(0, int(time.monotonic() - started_at)) if isinstance(started_at, (int, float)) else 0
    return {
        "circuit_breaker": _circuit_breaker_snapshot(state),
        "onnx": _onnx_snapshot(state),
        "planner_engine": planner_engine,
        "serper_cache": _serper_cache_snapshot(state),
        "vision_stats": _vision_stats_snapshot(state),
        "ram_rss_mb": rss_mb,
        "ram_total_mb": total_mb,
        "sqlite_wal": {
            "enabled": state_db is not None,
            "journal_mode": getattr(state_db, "journal_mode", None),
            "async_writes": bool(getattr(state_db, "async_writes", False)),
        },
        "rate_limit": rl_info,
        "limit_per_minute": int(rl_info["limit_per_minute"]),
        "rate_limit_429_minute": int(rl_info["blocked_429_minute"]),
        "rate_limit_429_today": int(rl_info["blocked_429_today"]),
        "error_budget_24h": _error_budget_24h_snapshot(state),
        "live_trace_ring": ring_status,
        "git_sha": GIT_SHA,
        "uptime_s": uptime_s,
        "doc_luc": _now_vn_label(),
    }


def _parse_limit_param(request: Request, *, default: int = 50, max_val: int = LIVE_TRACE_CAPACITY):
    raw = request.query_params.get("limit")
    if raw is None:
        return default
    try:
        if not raw or len(raw) > 32:
            raise ValueError("invalid limit")
        return max(1, min(max_val, int(raw)))
    except ValueError:
        return JSONResponse(
            {"error": {"code": "invalid_request", "message": "Tham số limit phải là số nguyên."}},
            status_code=422,
            headers=_NO_STORE_HEADERS,
        )


@router.get("/api/theo_doi/runtime")
async def get_runtime_health(request: Request):
    """Return lightweight live infrastructure & resilience status from RAM/state (no disk scan)."""
    denied = _check_monitoring_auth(request, disabled_status=503)
    if denied is not None:
        return denied
    payload = await asyncio.to_thread(_runtime_snapshot, request.app.state)
    return JSONResponse(content=payload, headers=_NO_STORE_HEADERS)


def _normalize_client_ip_filter(raw_ip: str | None, ring: object) -> str | None:
    """Hash raw `client_ip` filters with the active ring's boot salt while keeping `cli_...` hashes intact."""
    if not raw_ip:
        return None
    cleaned = raw_ip.strip()
    if not cleaned:
        return None
    if cleaned.startswith("cli_"):
        return cleaned
    if isinstance(ring, LiveTraceRingBuffer):
        return ring.hash_ip(cleaned)
    return cleaned


@router.get("/api/theo_doi/traces")
async def get_live_traces(request: Request):
    """Return up to 500 recent Langfuse-style Live Trace entries (SQLite WAL primary, RAM fallback)."""
    denied = _check_monitoring_auth(request, disabled_status=503)
    if denied is not None:
        return denied
    ring = getattr(request.app.state, "live_traces", None)
    max_cap = ring.capacity if isinstance(ring, LiveTraceRingBuffer) else LIVE_TRACE_CAPACITY
    parsed_limit = _parse_limit_param(request, default=min(50, max_cap), max_val=max_cap)
    if isinstance(parsed_limit, JSONResponse):
        return parsed_limit
    kind = request.query_params.get("kind") or None
    route = request.query_params.get("route") or None
    outcome = request.query_params.get("outcome") or None
    session_id = request.query_params.get("session_id") or None
    client_ip = _normalize_client_ip_filter(request.query_params.get("client_ip"), ring)

    state_db = getattr(request.app.state, "state_db", None)
    list_db_fn = getattr(state_db, "list_trace_logs", None)
    enabled = ring.enabled if isinstance(ring, LiveTraceRingBuffer) else live_trace_ring_enabled()
    show_text = ring.show_text if isinstance(ring, LiveTraceRingBuffer) else live_trace_show_text_enabled()

    if state_db is not None and callable(list_db_fn):
        storage = "sqlite"
        traces = await asyncio.to_thread(
            list_db_fn,
            limit=parsed_limit,
            kind=kind,
            route=route,
            outcome=outcome,
            session_id=session_id,
            client_ip=client_ip,
        )
    elif isinstance(ring, LiveTraceRingBuffer):
        storage = "ram"
        traces = ring.list_traces(
            limit=parsed_limit,
            kind=kind,
            route=route,
            outcome=outcome,
            session_id=session_id,
            client_ip=client_ip,
        )
    else:
        storage = "ram"
        traces = []

    return JSONResponse(
        content={
            "enabled": enabled,
            "storage": storage,
            "show_text": show_text,
            "capacity": max_cap,
            "count": len(traces),
            "traces": traces,
            "doc_luc": _now_vn_label(),
        },
        headers=_NO_STORE_HEADERS,
    )


@router.get("/api/theo_doi/traces/{trace_id}/detail")
async def get_live_trace_detail(request: Request, trace_id: str):
    """Return lazy-loaded deep X-Ray detail for a single `trace_id` (SQLite WAL primary, RAM fallback)."""
    denied = _check_monitoring_auth(request, disabled_status=503)
    if denied is not None:
        return denied
    tid = trace_id.strip()
    if not tid or len(tid) > 128:
        return JSONResponse({"detail": "Mã trace không hợp lệ."}, status_code=400, headers=_NO_STORE_HEADERS)
    detail = None
    state_db = getattr(request.app.state, "state_db", None)
    get_db_fn = getattr(state_db, "get_trace_detail", None)
    if state_db is not None and callable(get_db_fn):
        detail = await asyncio.to_thread(get_db_fn, tid)
    if detail is None:
        ring = getattr(request.app.state, "live_traces", None)
        if isinstance(ring, LiveTraceRingBuffer):
            detail = ring.get_detail(tid)
    if detail is None:
        return JSONResponse(
            {"trace_id": tid, "available": False, "detail": "Không tìm thấy chi tiết cho trace này."},
            status_code=404,
            headers=_NO_STORE_HEADERS,
        )
    return JSONResponse(content=detail, headers=_NO_STORE_HEADERS)


@router.get("/api/theo_doi/sessions")
async def get_live_sessions(request: Request):
    """Return session summaries grouped by `session_id` (SQLite WAL primary, RAM fallback)."""
    denied = _check_monitoring_auth(request, disabled_status=503)
    if denied is not None:
        return denied
    parsed_limit = _parse_limit_param(request, default=50, max_val=200)
    if isinstance(parsed_limit, JSONResponse):
        return parsed_limit
    ring = getattr(request.app.state, "live_traces", None)
    client_ip = _normalize_client_ip_filter(request.query_params.get("client_ip"), ring)
    state_db = getattr(request.app.state, "state_db", None)
    sessions_db_fn = getattr(state_db, "summarize_sessions", None)
    if state_db is not None and callable(sessions_db_fn):
        storage = "sqlite"
        sessions = await asyncio.to_thread(sessions_db_fn, limit=parsed_limit, client_ip=client_ip)
    elif isinstance(ring, LiveTraceRingBuffer):
        storage = "ram"
        sessions = ring.summarize_sessions(limit=parsed_limit, client_ip=client_ip)
    else:
        storage = "ram"
        sessions = []
    return JSONResponse(
        content={
            "storage": storage,
            "count": len(sessions),
            "sessions": sessions,
            "doc_luc": _now_vn_label(),
        },
        headers=_NO_STORE_HEADERS,
    )


@router.delete("/api/theo_doi/traces")
async def delete_live_traces(request: Request):
    """Immediately clear all Live Trace entries from both SQLite `trace_logs` and RAM ring-buffer."""
    denied = _check_monitoring_auth(request, disabled_status=503)
    if denied is not None:
        return denied
    ring = getattr(request.app.state, "live_traces", None)
    ram_cleared = ring.clear() if isinstance(ring, LiveTraceRingBuffer) else 0
    state_db = getattr(request.app.state, "state_db", None)
    clear_db_fn = getattr(state_db, "clear_trace_logs", None)
    sql_cleared = await asyncio.to_thread(clear_db_fn) if callable(clear_db_fn) else 0
    return JSONResponse(
        content={"cleared": max(ram_cleared, int(sql_cleared or 0)), "doc_luc": _now_vn_label()},
        headers=_NO_STORE_HEADERS,
    )


@router.get("/api/theo_doi")
async def get_monitoring_summary(request: Request):
    """Return daily aggregated metrics when the monitoring key header matches."""
    denied = _check_monitoring_auth(request, disabled_status=404)
    if denied is not None:
        return denied
    summary = await asyncio.to_thread(lambda: summarize_metrics_logs(read_rotated_logs()))
    return JSONResponse(
        content={
            **summary,
            "doc_luc": _now_vn_label(),
            "so_ngay": SUMMARY_DAYS,
        },
        headers=_NO_STORE_HEADERS,
    )


@router.get("/api/theo_doi/llm_turns")
async def get_llm_turns_summary(request: Request):
    """Return 0-PII aggregated `llm_turns` summary for the clamped `1..90` day window."""
    denied = _check_monitoring_auth(request, disabled_status=503)
    if denied is not None:
        return denied
    parsed = _parse_days_param(request, default=DEFAULT_LLM_DAYS)
    if isinstance(parsed, JSONResponse):
        return parsed
    clamped = parsed
    state_db = getattr(request.app.state, "state_db", None)
    summarize_fn = getattr(state_db, "summarize_llm_turns", None)
    stage_avg_ms = _stage_avg_ms_from_state(request.app.state)
    if state_db is None or not callable(summarize_fn):
        empty = _empty_llm_turns_summary()
        return JSONResponse(
            content={
                **empty,
                "savings": _savings_payload(request.app.state, empty["tong"]),
                "stage_avg_ms": stage_avg_ms,
                "state_db_bat": False,
                "so_ngay": clamped,
                "doc_luc": _now_vn_label(),
            },
            headers=_NO_STORE_HEADERS,
        )
    try:
        summary = await asyncio.to_thread(summarize_fn, limit_days=clamped)
    except Exception:
        logger.warning("Failed to summarize llm_turns in monitoring route")
        empty = _empty_llm_turns_summary()
        return JSONResponse(
            content={
                **empty,
                "savings": _savings_payload(request.app.state, empty["tong"]),
                "stage_avg_ms": stage_avg_ms,
                "state_db_bat": True,
                "loi_doc": True,
                "so_ngay": clamped,
                "doc_luc": _now_vn_label(),
            },
            headers=_NO_STORE_HEADERS,
        )
    if "theo_git_sha" not in summary:
        summary = {**summary, "theo_git_sha": []}
    return JSONResponse(
        content={
            **summary,
            "savings": _savings_payload(request.app.state, summary.get("tong") or {}),
            "stage_avg_ms": stage_avg_ms,
            "state_db_bat": True,
            "so_ngay": clamped,
            "doc_luc": _now_vn_label(),
        },
        headers=_NO_STORE_HEADERS,
    )


@router.get("/api/theo_doi/knowledge_gaps")
async def get_knowledge_gaps(request: Request):
    """Return read-only 0-PII knowledge-gap summary aggregated from `feedback_events.jsonl`."""
    denied = _check_monitoring_auth(request, disabled_status=503)
    if denied is not None:
        return denied
    titles = _article_titles_map(request.app.state)
    summary = await asyncio.to_thread(_read_feedback_summary, feedback_log_path(), titles)
    return JSONResponse(
        content={**summary, "doc_luc": _now_vn_label()},
        headers=_NO_STORE_HEADERS,
    )


@router.get("/api/theo_doi/knowledge_gaps/de_xuat.md")
async def download_knowledge_gaps_markdown(request: Request):
    """Download read-only `DE_XUAT.md` generated in memory with formula/Markdown escaping."""
    denied = _check_monitoring_auth(request, disabled_status=503)
    if denied is not None:
        return denied
    titles = _article_titles_map(request.app.state)
    summary = await asyncio.to_thread(_read_feedback_summary, feedback_log_path(), titles)
    generated_at = _now_vn_label()
    markdown = render_de_xuat_markdown(summary, generated_at=generated_at)
    return Response(
        content=markdown.encode("utf-8"),
        media_type="text/markdown; charset=utf-8",
        headers={
            **_NO_STORE_HEADERS,
            "Content-Disposition": 'attachment; filename="DE_XUAT.md"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/api/theo_doi/qr_scans")
async def get_qr_scans_summary(request: Request):
    """Return 0-PII QR scan counts joined with the 176-facility catalog and partner token statuses."""
    denied = _check_monitoring_auth(request, disabled_status=503)
    if denied is not None:
        return denied
    parsed = _parse_days_param(request, default=DEFAULT_QR_DAYS)
    if isinstance(parsed, JSONResponse):
        return parsed
    clamped = parsed
    directory = lodging_directory_map(get_flags(request.app.state))
    state_db = getattr(request.app.state, "state_db", None)
    list_fn = getattr(state_db, "list_qr_scans", None)
    db_path = resolve_partner_db_path(request.app.state)
    state_db_bat = bool(state_db is not None and callable(list_fn)) or db_path is not None

    raw_rows: list[dict] = []
    if state_db is not None and callable(list_fn):
        try:
            raw_rows = list(await asyncio.to_thread(list_fn, limit_days=clamped))
        except Exception:
            logger.warning("Failed to list qr_scans in monitoring route")
            raw_rows = []
    statuses = await asyncio.to_thread(list_partner_statuses, db_path)

    totals_by_ma: Counter[str] = Counter()
    detail_rows: list[dict] = []
    for row in raw_rows:
        ma = str(row.get("ma") or "")
        ngay = str(row.get("ngay") or "")
        luot = int(row.get("luot") or 0)
        info = directory.get(ma)
        totals_by_ma[ma] += luot
        detail_rows.append({
            "ma": ma,
            "ten": info["ten"] if info else None,
            "la_homestay": bool(info["la_homestay"]) if info else False,
            "ten_khu": info["ten_khu"] if info else None,
            "ngay": ngay,
            "luot": luot,
        })

    partners = [
        {
            "ma": info["ma"],
            "ten": info["ten"],
            "la_homestay": info["la_homestay"],
            "xep_hang": info["xep_hang"],
            "ten_khu": info["ten_khu"],
            "co_token": bool(statuses.get(ma, {}).get("co_token")),
            "revoked": bool(statuses.get(ma, {}).get("revoked")),
            "co_loi_chao": bool(statuses.get(ma, {}).get("co_loi_chao")),
            "updated_at": statuses.get(ma, {}).get("updated_at"),
            "tong_luot": totals_by_ma.get(ma, 0),
        }
        for ma, info in sorted(directory.items(), key=lambda kv: (-totals_by_ma.get(kv[0], 0), kv[1]["ten"], kv[0]))
    ]
    return JSONResponse(
        content={
            "state_db_bat": state_db_bat,
            "so_ngay": clamped,
            "tong_luot": sum(totals_by_ma.values()),
            "so_co_so_co_quet": sum(1 for v in totals_by_ma.values() if v > 0),
            "so_co_so_co_token": sum(1 for s in statuses.values() if s.get("co_token") and not s.get("revoked")),
            "chi_tiet": detail_rows,
            "doi_tac": partners,
            "doc_luc": _now_vn_label(),
        },
        headers=_NO_STORE_HEADERS,
    )


@router.post("/api/theo_doi/partners/{ma}/token")
async def create_partner_token(request: Request, ma: str):
    """Issue a one-time partner token (only SHA-256 stored) for a whitelisted lodging facility."""
    denied = _check_monitoring_auth(request, disabled_status=503)
    if denied is not None:
        return denied
    directory = lodging_directory_map(get_flags(request.app.state))
    info = directory.get(ma)
    if info is None:
        return JSONResponse({"detail": "Không tìm thấy cơ sở lưu trú."}, status_code=404, headers=_NO_STORE_HEADERS)
    db_path = resolve_partner_db_path(request.app.state)
    if db_path is None:
        return JSONResponse(
            {"detail": "Chưa bật cơ sở dữ liệu SQLite (HUE_STATE_DB_PATH)."},
            status_code=503,
            headers=_NO_STORE_HEADERS,
        )
    try:
        issued = await asyncio.to_thread(issue_partner_token, db_path, ma)
    except (sqlite3.Error, OSError) as exc:
        logger.warning("Failed to issue partner token: %s", type(exc).__name__)
        return JSONResponse(
            {"detail": "Không thể lưu token đối tác lúc này."},
            status_code=503,
            headers=_NO_STORE_HEADERS,
        )
    return JSONResponse(
        content={
            "ok": True,
            "ma": ma,
            "ten": info["ten"],
            "token": issued["token"],
            "updated_at": issued["updated_at"],
            "revoked": False,
            "ghi_chu": "Token chỉ hiển thị một lần duy nhất. Hãy sao chép và gửi riêng cho chủ cơ sở.",
        },
        headers=_NO_STORE_HEADERS,
    )


@router.post("/api/theo_doi/partners/{ma}/revoke")
async def revoke_partner_token_route(request: Request, ma: str):
    """Revoke an existing partner token with one click."""
    denied = _check_monitoring_auth(request, disabled_status=503)
    if denied is not None:
        return denied
    directory = lodging_directory_map(get_flags(request.app.state))
    if ma not in directory:
        return JSONResponse({"detail": "Không tìm thấy cơ sở lưu trú."}, status_code=404, headers=_NO_STORE_HEADERS)
    db_path = resolve_partner_db_path(request.app.state)
    if db_path is None:
        return JSONResponse(
            {"detail": "Chưa bật cơ sở dữ liệu SQLite (HUE_STATE_DB_PATH)."},
            status_code=503,
            headers=_NO_STORE_HEADERS,
        )
    try:
        updated_at = await asyncio.to_thread(revoke_partner_token, db_path, ma)
    except (sqlite3.Error, OSError) as exc:
        logger.warning("Failed to revoke partner token: %s", type(exc).__name__)
        return JSONResponse(
            {"detail": "Không thể thu hồi token đối tác lúc này."},
            status_code=503,
            headers=_NO_STORE_HEADERS,
        )
    if updated_at is None:
        return JSONResponse({"detail": "Cơ sở này chưa được cấp token."}, status_code=404, headers=_NO_STORE_HEADERS)
    return JSONResponse(
        content={"ok": True, "ma": ma, "revoked": True, "updated_at": updated_at},
        headers=_NO_STORE_HEADERS,
    )
