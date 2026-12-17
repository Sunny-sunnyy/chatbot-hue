"""Owner-only monitoring summary route (`GET /api/theo_doi`) aggregated from `chat_metrics` logs.

Requires `HUE_KHOA_THEO_DOI` (>= 16 chars) and matching `X-Khoa-Theo-Doi` header; returns 404 when
disabled, 403 on wrong key, and 429 for 15 minutes after 5 consecutive failed attempts.
"""
import asyncio
import hmac
import json
import os
import time
from collections import Counter, OrderedDict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from core.logging_setup import LOG_FILE_NAME, LOGS_DIR
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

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


@router.get("/api/theo_doi")
async def get_monitoring_summary(request: Request):
    """Return daily aggregated metrics when the monitoring key header matches."""
    valid = is_valid_monitoring_key(request.headers.get(MONITORING_KEY_HEADER))
    if valid is None:
        return JSONResponse({"detail": "Not Found"}, status_code=404)
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    wrong_count, unlock_at = _failed_attempts.get(ip, (0, 0.0))
    if wrong_count >= MAX_WRONG_KEY_ATTEMPTS:
        if now < unlock_at:
            _failed_attempts.move_to_end(ip)
            return JSONResponse(
                {"detail": "Nhập sai khoá quá nhiều lần. Chờ 15 phút rồi thử lại."},
                status_code=429,
                headers={"Retry-After": str(max(1, int(unlock_at - now)))},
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
        return JSONResponse({"detail": "Sai khoá."}, status_code=403)
    _failed_attempts.pop(ip, None)
    summary = await asyncio.to_thread(lambda: summarize_metrics_logs(read_rotated_logs()))
    return JSONResponse(
        content={
            **summary,
            "doc_luc": datetime.now(VIETNAM_TZ).strftime("%H:%M %d/%m/%Y"),
            "so_ngay": SUMMARY_DAYS,
        },
        headers={"Cache-Control": "no-store"},
    )
