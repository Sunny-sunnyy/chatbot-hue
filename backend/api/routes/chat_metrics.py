"""Structured `chat_metrics` schema, git SHA lookup, and logging helpers.

Every `/api/chat` and `/api/chat/stream` request emits exactly one
`chat_metrics <JSON>` line containing counts, fixed codes, and timings
without any user query, answer text, source content, or error messages.
"""
import json
import logging
import os
import subprocess
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path

from core import debug_trace
from fastapi.responses import JSONResponse
from llm import itinerary_v2 as lt2
from llm.assistant import AnswerTrace, so_y_thieu, turn_usd
from llm.full_corpus_prompt import REFUSAL_ANSWERS

from api.route_deps import get_flags

logger = logging.getLogger("chat")

METRIC_FIELDS = (
    "outcome",
    "status_code",
    "refusal",
    "model",
    "input_tokens",
    "output_tokens",
    "reasoning_tokens",
    "cache_write_tokens",
    "cached_tokens",
    "n_context_sources",
    "n_cited_sources",
    "search_ms",
    "dense_ms",
    "rerank_ms",
    "rerank_applied",
    "context_ms",
    "generation_ms",
    "citation_ms",
    "total_ms",
    "route",
    "usd",
    "n_llm_calls",
    "llm_calls",
    "tools",
    "route_error",
    "emergency_by",
    "today",
    "kiem_so_go",
    "loi_kiem",
    "routing_ms",
    "n_history_turns",
    "history_tokens",
    "hoi_lai",
    "co_truong",
    "lich_trinh_ok",
    "lich_trinh_so_diem",
    "lich_trinh_kiem",
    "lich_trinh_buoc",
    "has_web_section",
    "web_outcome",
    "web_n_ket_qua",
    "web_n_ma",
    "web_kiem",
    "thoi_tiet",
    "turn_id",
    "git_sha",
)

STREAM_METRIC_FIELDS = METRIC_FIELDS + (
    "first_event_ms",
    "first_text_ms",
    "delta_matches_final",
    "thay_chu",
    "n_tra_loi_bo",
    "usd_bo",
    "bo_huy_giua",
)

CITATION_ERROR_KINDS = (
    ("Grounded answer has no citation", "khong_trich_dan"),
    ("Fallback answer must not contain citations", "tu_choi_kem_trich_dan"),
    ("Unknown citation IDs", "ma_nguon_la"),
    ("itinerary check failed", "kiem_lich"),
    ("weather numbers without source", "so_thoi_tiet"),
    ("distance numbers without source", "so_khoang_cach"),
    ("lodging ", "gia_phong_luu_tru"),
)


def read_git_sha() -> str:
    """Return short git commit SHA or `HUE_GIT_SHA` env value (fallback `'khong_ro'`)."""
    from_env = os.environ.get("HUE_GIT_SHA", "").strip()
    if from_env:
        return from_env
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return "khong_ro"
    return res.stdout.strip() if res.returncode == 0 and res.stdout.strip() else "khong_ro"


GIT_SHA = read_git_sha()


def new_metrics_dict(fields: tuple[str, ...]) -> dict:
    """Create a fresh metrics dict initialized with `None` and `git_sha`."""
    return dict.fromkeys(fields) | {"git_sha": GIT_SHA}


def classify_citation_error(exc: Exception | None) -> str | None:
    """Map `trace.citation_error` to a fixed metric error code."""
    if exc is None:
        return None
    msg = str(exc)
    return next((code for prefix, code in CITATION_ERROR_KINDS if msg.startswith(prefix)), "khac")


def weather_metrics_payload(trace: AnswerTrace) -> dict | None:
    """Build compact weather telemetry dict without free-text fields."""
    if trace.thoi_tiet_ctx is None:
        return None
    call_info = trace.thoi_tiet or (trace.lich or {}).get("thoi_tiet")
    ctx = trace.thoi_tiet_ctx
    return {
        "cong_cu": ctx.get("co_cong_cu", False),
        "bao_lu": ctx.get("bao_lu", bool(ctx.get("bao_lu_model"))),
        "goi": call_info is not None,
        "trang_thai": None if call_info is None else call_info["trang_thai"],
        "loi": None if call_info is None else call_info["loi"],
        "ms": None if call_info is None else call_info["ms"],
        "tu_cache": None if call_info is None else call_info["tu_cache"],
        "n_ngay": (trace.thoi_tiet or {}).get("n_ngay"),
        "so_ngoai_tap": None if trace.thoi_tiet_kiem is None else len(trace.thoi_tiet_kiem),
    }


def _fill_token_metrics_from_llm_calls(trace: AnswerTrace, metrics: dict) -> None:
    """Fill missing or under-counted token/model metrics from completed `trace.llm_calls`."""
    if not trace.llm_calls:
        return
    tok_fields = (
        "input_tokens",
        "output_tokens",
        "reasoning_tokens",
        "cache_write_tokens",
        "cached_tokens",
    )
    for field in tok_fields:
        present = [
            call[field]
            for call in trace.llm_calls
            if isinstance(call, Mapping)
            and not isinstance(call.get(field), bool)
            and isinstance(call.get(field), (int, float))
        ]
        if not present:
            continue
        call_sum = int(sum(present))
        cur = metrics.get(field)
        cur_int = 0 if isinstance(cur, bool) or not isinstance(cur, (int, float)) else int(cur)
        if cur is None or call_sum > cur_int:
            metrics[field] = call_sum
    if not metrics.get("model"):
        vet_calls = trace.vet.get("llm_calls") if isinstance(trace.vet, Mapping) else None
        for src in (trace.llm_calls, vet_calls or ()):
            found = next(
                (
                    str(c["model"]).strip()
                    for c in src
                    if isinstance(c, Mapping) and isinstance(c.get("model"), str) and c["model"].strip()
                ),
                None,
            )
            if found:
                metrics["model"] = found
                break


def copy_trace_metrics(trace: AnswerTrace, metrics: dict) -> None:
    """Copy completed-stage telemetry from `AnswerTrace` into `metrics`."""
    if trace.sua is not None:
        metrics["sua_lich"] = trace.sua
    metrics.update(
        search_ms=trace.search_ms,
        dense_ms=trace.dense_ms,
        rerank_ms=trace.rerank_ms,
        rerank_applied=trace.rerank_applied,
        context_ms=trace.context_ms,
        n_context_sources=None if trace.packed is None else len(trace.packed.sources),
        generation_ms=trace.generation_ms,
        citation_ms=trace.citation_ms,
        n_cited_sources=None if trace.cited is None else len(trace.cited),
        route=trace.route,
        usd=turn_usd(trace),
        n_llm_calls=len(trace.llm_calls),
        llm_calls=trace.llm_calls,
        tools=trace.tools,
        route_error=trace.route_error,
        emergency_by=trace.emergency_by,
        routing_ms=trace.routing_ms,
        n_history_turns=len(trace.history),
        hoi_lai=None if trace.clarify is None else {"loai": trace.clarify["loai"], "n": len(trace.clarify["truong"])},
        lich_trinh_ok=None if trace.lich is None else not trace.lich_kiem and trace.citation_error is None,
        lich_trinh_so_diem=None if trace.lich is None else len(trace.lich["nguon"]),
        lich_trinh_kiem=trace.lich_kiem,
        lich_trinh_buoc=[step["buoc"] for step in trace.buoc_lich] or None,
        today=None if trace.today is None else trace.today.split(", ")[-1].split(" ")[0],
        has_web_section=trace.web is not None and trace.web["outcome"] == "co_muc",
        web_outcome=None if trace.web is None else trace.web["outcome"],
        web_n_ket_qua=None if trace.web is None else trace.web["n_ket_qua"],
        web_n_ma=None if trace.web is None else trace.web["n_ma"],
        web_kiem=None if trace.web is None else trace.web["kiem"],
        thoi_tiet=weather_metrics_payload(trace),
        loi_kiem=classify_citation_error(trace.citation_error),
        kiem_so_go=(
            None
            if trace.kiem_so_go is None
            else {
                "nac": trace.kiem_so_go["nac"],
                "n_thoi_tiet": len(trace.kiem_so_go["thoi_tiet"]),
                "n_khoang_cach": len(trace.kiem_so_go["khoang_cach"]),
                "so_ky_tu_go": trace.kiem_so_go["so_ky_tu_go"],
            }
        ),
    )
    if trace.cuu_max_turns is not None:
        metrics["cuu_max_turns"] = trace.cuu_max_turns
    if trace.nhieu_y:
        metrics.update(nhieu_y=True, chi_y_thieu=trace.chi_y_thieu, n_y_thieu=so_y_thieu(trace.answer or ""))
    if trace.lich_v2 is not None:
        v2_data = trace.lich_v2
        metrics.update(
            lich_trinh_ok=not v2_data["loi_khung"] and trace.citation_error is None,
            lich_trinh_so_diem=len(lt2.moi_muc(v2_data["lich"])),
            lich_trinh_kiem=v2_data["loi_khung"],
            lich_v2={
                "so_cau_du_phong": v2_data.get("so_cau_du_phong"),
                "loi_cau": v2_data.get("loi_cau"),
                "loi_model": v2_data.get("loi_model"),
                "co_ngay_di": bool(v2_data["lich"]["tham_so"]["ngay_di"]),
            },
        )
    raw_pmeta = None
    if isinstance(trace.lich_v2, Mapping):
        khung = trace.lich_v2.get("khung")
        if isinstance(khung, Mapping) and isinstance(khung.get("planner_meta"), Mapping):
            raw_pmeta = khung["planner_meta"]
    if raw_pmeta is None and isinstance(trace.lich, Mapping) and isinstance(trace.lich.get("planner_meta"), Mapping):
        raw_pmeta = trace.lich["planner_meta"]
    if raw_pmeta is not None:
        metrics["planner_meta"] = {
            "engine_used": raw_pmeta.get("engine_used"),
            "solver_status": raw_pmeta.get("solver_status"),
            "solve_ms": raw_pmeta.get("solve_ms"),
            **(
                {"fallback_reason": raw_pmeta.get("fallback_reason")}
                if raw_pmeta.get("fallback_reason") is not None
                else {}
            ),
        }
    if trace.generated is not None:
        usage_fields = (
            "model",
            "input_tokens",
            "output_tokens",
            "reasoning_tokens",
            "cache_write_tokens",
            "cached_tokens",
        )
        metrics.update({field: getattr(trace.generated, field, None) for field in usage_fields})
    _fill_token_metrics_from_llm_calls(trace, metrics)


def set_outcome_metrics(response, metrics: dict) -> None:
    """Populate `status_code`, `outcome`, `turn_id`, and `refusal` from the HTTP response."""
    if isinstance(response, JSONResponse):
        metrics["status_code"] = response.status_code
        if metrics["outcome"] is None:
            metrics["outcome"] = json.loads(response.body)["error"]["code"]
        return
    metrics["status_code"] = 200
    metrics["turn_id"] = response.turn_id
    if metrics["refusal"] is None:
        metrics["refusal"] = response.answer.strip() in REFUSAL_ANSWERS
    if metrics["outcome"] is None:
        metrics["outcome"] = "success"


def write_chat_debug_trace(state, route_name: str, metrics: dict, trace, raw_query: str, model_query) -> None:
    """Write debug trace JSONL entry when `so_vet` is enabled; never raise to caller."""
    try:
        debug_trace.write_debug_trace(get_flags(state).so_vet, route_name, metrics, trace, raw_query, model_query)
    except Exception as exc:
        logger.warning("debug_trace failed: %s", type(exc).__name__)


def llm_turn_payload_from_metrics(
    metrics: Mapping[str, object],
    *,
    gen_ai_system: str | None = None,
    request_model: str | None = None,
) -> dict[str, object]:
    """Extract the 0-PII OTel GenAI `llm_turns` row payload from a `chat_metrics` dict."""
    ts_utc = metrics.get("ts_utc")
    if not isinstance(ts_utc, str) or not ts_utc.strip():
        ts_utc = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    model = metrics.get("model")
    return {
        "turn_id": metrics.get("turn_id"),
        "ts_utc": ts_utc,
        "gen_ai_system": gen_ai_system if gen_ai_system is not None else metrics.get("gen_ai_system"),
        "gen_ai_request_model": (
            request_model if request_model is not None else (metrics.get("request_model") or model)
        ),
        "gen_ai_response_model": model,
        "gen_ai_usage_input_tokens": metrics.get("input_tokens"),
        "gen_ai_usage_output_tokens": metrics.get("output_tokens"),
        "gen_ai_usage_cached_tokens": metrics.get("cached_tokens"),
        "gen_ai_usage_reasoning_tokens": metrics.get("reasoning_tokens"),
        "route": metrics.get("route"),
        "outcome": metrics.get("outcome"),
        "status_code": metrics.get("status_code"),
        "total_ms": metrics.get("total_ms"),
        "first_text_ms": metrics.get("first_text_ms"),
        "usd": metrics.get("usd"),
        "n_llm_calls": metrics.get("n_llm_calls"),
        "has_web_section": bool(metrics.get("has_web_section")),
        "git_sha": metrics.get("git_sha") or GIT_SHA,
    }


def log_chat_metrics(
    metrics: dict,
    *,
    state_db=None,
    gen_ai_system: str | None = None,
    request_model: str | None = None,
) -> None:
    """Emit the single invariant `chat_metrics <JSON>` log line and optionally record into `llm_turns`."""
    logger.info("chat_metrics %s", json.dumps(metrics))
    if state_db is not None:
        try:
            state_db.record_llm_turn(
                llm_turn_payload_from_metrics(
                    metrics,
                    gen_ai_system=gen_ai_system,
                    request_model=request_model,
                )
            )
        except Exception as exc:
            logger.warning("llm_turns record failed: %s", type(exc).__name__)
