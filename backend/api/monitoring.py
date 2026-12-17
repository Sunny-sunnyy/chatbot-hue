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

from api.feedback import feedback_log_path
from api.partner_store import (
    issue_partner_token,
    list_partner_statuses,
    lodging_directory_map,
    resolve_partner_db_path,
    revoke_partner_token,
)
from api.route_deps import get_flags

logger = logging.getLogger("api")
router = APIRouter()

MONITORING_KEY_ENV = "HUE_KHOA_THEO_DOI"
MONITORING_KEY_HEADER = "X-Khoa-Theo-Doi"
MIN_KEY_LENGTH = 16
SUMMARY_DAYS = 14
ROTATED_BACKUP_COUNT = 3
PROBE_MODEL = "probe"
NON_ERROR_OUTCOMES = frozenset({
    "success", "out_of_scope", "emergency", "hoi_lai", "sua_the", "lam_thay", "lap_lich_nhap",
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
    if outcome == "lap_lich_nhap" or metric.get("lich_trinh_ok") is not None or metric.get("sua_lich") is not None:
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


def _check_monitoring_auth(request: Request, *, disabled_status: int = 404) -> JSONResponse | None:
    """Validate `X-Khoa-Theo-Doi` with shared LRU brute-force lockout; return error response or None."""
    valid = is_valid_monitoring_key(request.headers.get(MONITORING_KEY_HEADER))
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
    if state_db is None or not callable(summarize_fn):
        return JSONResponse(
            content={
                **_empty_llm_turns_summary(),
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
        return JSONResponse(
            content={
                **_empty_llm_turns_summary(),
                "state_db_bat": True,
                "loi_doc": True,
                "so_ngay": clamped,
                "doc_luc": _now_vn_label(),
            },
            headers=_NO_STORE_HEADERS,
        )
    return JSONResponse(
        content={
            **summary,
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
