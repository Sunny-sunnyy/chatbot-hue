"""Bounded exactly-four-call live runner (four answer cases through the HTTP route) for Full-corpus Phase 6."""
import argparse
import asyncio
import json
import logging
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from api.app import create_app
from core.settings_loader import load_settings
from httpx import ASGITransport, AsyncClient
from llm.evidence_recorder import record_evidence
from llm.full_corpus_prompt import INSUFFICIENT_ANSWER
from vectorstore.qdrant import client_from_settings

logger = logging.getLogger("ops.live_smoke")
CITATION_RE = re.compile(r"\[(\d+)\]")

EXPECTED_CASES_SCHEMA_VERSION = "phase_6_full_corpus_live_cases:v1"
EXPECTED_CASE_IDS = [
    "direct_fact",
    "multi_source_synthesis",
    "conditional_evidence",
    "out_of_scope",
]
_DEFAULT_UNVERIFIED = [
    "cost_accounting_not_provided_by_direct_openai_sdk",
    "custom_reasoning_effort_untested_because_forbidden_by_contract",
    "openrouter_qwen_deferred_to_phase_8",
]


def validate_cases_data(cases_data: dict) -> list[dict]:
    """Validate cases schema version, length, exact case IDs and order.

    Fails closed on extra top-level keys or extra/missing case keys.
    """
    if not isinstance(cases_data, dict):
        raise ValueError("Cases file must contain a JSON object.")

    allowed_top_keys = {"schema_version", "cases"}
    extra_top_keys = set(cases_data.keys()) - allowed_top_keys
    if extra_top_keys:
        raise ValueError(
            f"Cases file contains unexpected top-level keys: {sorted(extra_top_keys)}"
        )

    schema_ver = cases_data.get("schema_version")
    if schema_ver != EXPECTED_CASES_SCHEMA_VERSION:
        raise ValueError(
            f"Invalid cases schema_version: expected '{EXPECTED_CASES_SCHEMA_VERSION}', got '{schema_ver}'"
        )

    cases = cases_data.get("cases")
    if not isinstance(cases, list) or len(cases) != len(EXPECTED_CASE_IDS):
        found = len(cases) if isinstance(cases, list) else "invalid"
        raise ValueError(f"Expected exactly {len(EXPECTED_CASE_IDS)} cases, found {found}")

    allowed_case_keys = {"case_id", "question"}
    for idx, (expected_id, item) in enumerate(zip(EXPECTED_CASE_IDS, cases)):
        if not isinstance(item, dict):
            raise ValueError(f"Case {idx} must be a dictionary.")

        extra_item_keys = set(item.keys()) - allowed_case_keys
        if extra_item_keys:
            raise ValueError(
                f"Case {idx} contains unexpected keys: {sorted(extra_item_keys)}"
            )

        case_id = item.get("case_id")
        if case_id != expected_id:
            raise ValueError(
                f"Case {idx} ID mismatch: expected '{expected_id}', got '{case_id}'"
            )

        question = item.get("question")
        if not isinstance(question, str) or not question.strip():
            raise ValueError(f"Case '{case_id}' question must be a non-empty string.")

    return cases


def check_point_immutability(before: int, after: int) -> bool:
    """Compare observed before and after point counts for exact match."""
    return before == after


def get_git_info() -> dict:
    try:
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip()
        status_out = subprocess.check_output(
            ["git", "status", "--porcelain"], text=True
        ).strip()
        return {"commit": commit, "dirty": bool(status_out)}
    except Exception:
        return {"commit": "unknown", "dirty": True}


def get_metadata_v2_point_count(settings: dict) -> int:
    from ingestion.full_corpus_pipeline import candidate_by_id

    client = client_from_settings(settings)
    collection_name = candidate_by_id(settings["full_corpus_runtime"]["candidate_id"]).collection_name
    info = client.get_collection(collection_name)
    return info.points_count


def serialize_call_evidence(evidence: Any) -> dict[str, Any]:
    """Pure production helper to serialize recorded evidence into call record dictionary."""
    if evidence is None:
        return {}
    return {
        "packed_sources_count": getattr(evidence, "packed_sources_count", 0),
        "packed_token_count": getattr(evidence, "packed_token_count", 0),
        "source_ids": [s["id"] for s in getattr(evidence, "sources", [])],
        "sources": getattr(evidence, "sources", []),
        "response_id": getattr(evidence, "response_id", None),
        "finish_reason": getattr(evidence, "finish_reason", None),
        "input_tokens": getattr(evidence, "input_tokens", None),
        "output_tokens": getattr(evidence, "output_tokens", None),
        "total_tokens": getattr(evidence, "total_tokens", None),
        "status": getattr(evidence, "status", None),
        "error": getattr(evidence, "error", None),
    }


def build_live_smoke_artifact(
    git_info: dict[str, Any],
    settings: dict[str, Any] | None,
    before_count: int | None,
    after_count: int | None,
    calls_record: list[dict[str, Any]],
    status: str,
    early_exit_reason: str | None = None,
    checks: dict[str, Any] | None = None,
    unverified: list[str] | None = None,
) -> dict[str, Any]:
    """Pure production helper constructing the complete live smoke artifact dictionary."""
    unverified_list = list(_DEFAULT_UNVERIFIED if unverified is None else unverified)
    checks_dict = dict(checks) if checks is not None else {}

    if before_count is not None and after_count is not None:
        point_count_intact = check_point_immutability(before_count, after_count)
    else:
        point_count_intact = False
        if "point_count_unverified" not in unverified_list:
            unverified_list.append("point_count_unverified")

    all_calls_pass = len(calls_record) > 0 and all(c.get("status") == "PASS" for c in calls_record)
    exact_four_attempts = len(calls_record) == len(EXPECTED_CASE_IDS)

    checks_dict.setdefault("exact_four_attempts", exact_four_attempts)
    checks_dict.setdefault("point_count_intact", point_count_intact)
    checks_dict.setdefault("all_calls_pass", all_calls_pass)

    config_dict: dict[str, Any] = {"collection_contract": "metadata_v2"}
    if settings:
        gen_cfg = settings.get("full_corpus_generation", {})
        rt_cfg = settings.get("full_corpus_runtime", {})
        config_dict.update({
            "candidate_id": rt_cfg.get("candidate_id"),
            "retrieval_treatment": rt_cfg.get("retrieval_treatment"),
            "reranker": rt_cfg.get("reranker"),
            "provider": gen_cfg.get("provider"),
            "model": gen_cfg.get("model"),
            "token_encoding": gen_cfg.get("token_encoding"),
            "timeout_seconds": gen_cfg.get("timeout_seconds"),
            "max_context_documents": gen_cfg.get("max_context_documents"),
            "max_retries": 0,
            "max_turns": 1,
            "temperature_override": None,
            "reasoning_effort_override": None,
            "top_p_override": None,
        })

    artifact = {
        "schema_version": "phase_6_full_corpus_live_smoke:v3",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "git": git_info,
        "configuration": config_dict,
        "qdrant": {"before": before_count, "after": after_count},
        "call_attempt_count": len(calls_record),
        "calls": calls_record,
        "checks": checks_dict,
        "unverified": unverified_list,
        "status": status,
    }
    if early_exit_reason:
        artifact["early_exit_reason"] = early_exit_reason
    return artifact


def _attach_evidence(ans_call: dict[str, Any], evidence: Any) -> None:
    ev_dict = serialize_call_evidence(evidence)
    if not ev_dict:
        return
    ans_call["response_id"] = ev_dict.get("response_id")
    ans_call["finish_reason"] = ev_dict.get("finish_reason")
    ans_call["input_tokens"] = ev_dict.get("input_tokens")
    ans_call["output_tokens"] = ev_dict.get("output_tokens")
    ans_call["total_tokens"] = ev_dict.get("total_tokens")
    ans_call["packed_evidence"] = {
        "packed_sources_count": ev_dict.get("packed_sources_count", 0),
        "packed_token_count": ev_dict.get("packed_token_count", 0),
        "source_ids": ev_dict.get("source_ids", []),
        "sources": ev_dict.get("sources", []),
    }
    if ev_dict.get("error"):
        ans_call["evidence_error"] = ev_dict["error"]


def _evaluate_case_response(idx: int, case_id: str, resp: Any, ans_call: dict[str, Any]) -> None:
    if resp.status_code != 200:
        ans_call["error_status"] = resp.status_code
        print(f"Attempt {idx} FAIL: HTTP {resp.status_code}")
        return
    payload = resp.json()
    ans_text = payload.get("answer", "")
    sources = payload.get("sources", [])
    ans_call["answer"] = ans_text
    ans_call["sources"] = sources

    if case_id == "out_of_scope":
        if ans_text == INSUFFICIENT_ANSWER and len(sources) == 0:
            ans_call["status"] = "PASS"
            print(f"Attempt {idx} PASS (Exact out-of-scope fallback, zero sources)")
        else:
            ans_call["status"] = "FAIL"
            print(f"Attempt {idx} FAIL: answer={ans_text!r}, sources_count={len(sources)}")
        return

    citations = [int(m) for m in CITATION_RE.findall(ans_text)]
    source_ids = [s["id"] for s in sources]
    all_cited_exist = bool(citations) and all(cid in source_ids for cid in citations)
    all_excerpts_non_empty = bool(sources) and all(
        all(bool(exc.strip()) for exc in s.get("excerpts", []))
        for s in sources
    )
    if ans_text and ans_text != INSUFFICIENT_ANSWER and all_cited_exist and all_excerpts_non_empty:
        ans_call["status"] = "PASS"
        print(f"Attempt {idx} PASS: citations={citations}, sources={source_ids}")
    else:
        ans_call["status"] = "FAIL"
        print(f"Attempt {idx} FAIL: citations={citations}, sources={source_ids}")


async def _execute_single_case(
    client: AsyncClient,
    idx: int,
    case_item: dict[str, Any],
    model_name: str,
) -> dict[str, Any]:
    case_id = case_item["case_id"]
    question = case_item["question"]
    print(f"\n--- Executing Attempt {idx}: {case_id} ---")
    ans_call: dict[str, Any] = {
        "call_number": idx,
        "call_type": "answer",
        "case_id": case_id,
        "question": question,
        "model": model_name,
        "status": "FAIL",
    }
    try:
        t0 = time.monotonic()
        with record_evidence(request_id=case_id) as recorder:
            resp = await client.post("/api/chat", json={"query": question})
            evidence = recorder.get_evidence()
        ans_call["status_code"] = resp.status_code
        ans_call["latency_ms"] = round((time.monotonic() - t0) * 1000)
        _attach_evidence(ans_call, evidence)
        _evaluate_case_response(idx, case_id, resp, ans_call)
    except Exception as exc:
        logger.error("Attempt %d failed: %s", idx, type(exc).__name__)
        ans_call["error_type"] = type(exc).__name__
        print(f"Attempt {idx} FAIL: {type(exc).__name__}")
    return ans_call


def _write_atomic_artifact(output_path: Path, artifact: dict[str, Any]) -> None:
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        temp_output = output_path.with_suffix(".tmp")
        with temp_output.open("w", encoding="utf-8") as f:
            json.dump(artifact, f, ensure_ascii=False, indent=2)
        temp_output.replace(output_path)
        print(f"Atomic evidence written to {output_path}")
    except Exception as write_err:
        logger.error("Failed to write atomic artifact: %s", type(write_err).__name__)


def _load_cases_and_settings(
    cases_path: Path,
) -> tuple[list[dict] | None, dict[str, Any] | None, str | None]:
    if not cases_path.is_file():
        print(f"ERROR: Cases file does not exist: {cases_path}", file=sys.stderr)
        return None, None, "cases_file_missing"
    try:
        with cases_path.open(encoding="utf-8") as f:
            cases_data = json.load(f)
    except Exception as json_err:
        print(f"ERROR: Failed to parse cases JSON: {type(json_err).__name__}", file=sys.stderr)
        return None, None, "cases_json_invalid"
    try:
        cases = validate_cases_data(cases_data)
    except Exception as val_err:
        print(f"ERROR: Cases validation failed: {type(val_err).__name__}", file=sys.stderr)
        return None, None, "cases_schema_invalid"
    try:
        settings = load_settings(validate_private_paths=False)
    except Exception as set_err:
        print(f"ERROR: Failed to load settings: {type(set_err).__name__}", file=sys.stderr)
        return None, None, "settings_load_failed"
    return cases, settings, None


async def _run_cases_against_app(
    settings: dict[str, Any],
    cases: list[dict],
    calls_record: list[dict[str, Any]],
) -> str | None:
    app = create_app(settings)
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            health_resp = await client.get("/health")
            if health_resp.status_code != 200 or health_resp.json().get("status") != "ok":
                print(f"ERROR: API health is not ready: {health_resp.status_code}", file=sys.stderr)
                return "api_health_not_ready"
            model_name = app.state.generator.model
            for idx, case_item in enumerate(cases, start=1):
                calls_record.append(await _execute_single_case(client, idx, case_item, model_name))
    return None


async def run_smoke_async(cases_path: Path, output_path: Path, confirm_paid: bool) -> int:
    if not confirm_paid:
        print("ERROR: --confirm-paid flag is required to run Phase 6 paid calls.", file=sys.stderr)
        return 1

    git_info = get_git_info()
    before_count: int | None = None
    after_count: int | None = None
    calls_record: list[dict[str, Any]] = []
    checks: dict[str, Any] = {}
    unverified = list(_DEFAULT_UNVERIFIED)
    settings: dict[str, Any] | None = None

    def flush(status: str, reason: str | None = None) -> None:
        nonlocal after_count
        if after_count is None and settings is not None:
            try:
                after_count = get_metadata_v2_point_count(settings)
            except Exception:
                after_count = None
        artifact = build_live_smoke_artifact(
            git_info=git_info,
            settings=settings,
            before_count=before_count,
            after_count=after_count,
            calls_record=calls_record,
            status=status,
            early_exit_reason=reason,
            checks=checks,
            unverified=unverified,
        )
        _write_atomic_artifact(output_path, artifact)

    cases, settings, load_err = _load_cases_and_settings(cases_path)
    if load_err or cases is None or settings is None:
        flush("FAIL", load_err)
        return 1

    try:
        before_count = get_metadata_v2_point_count(settings)
        print(f"Qdrant points before: {before_count}")
    except Exception as q_err:
        logger.error("Failed to read before point count: %s", type(q_err).__name__)
        flush("FAIL", "before_count_failed")
        return 1

    try:
        early_reason = await _run_cases_against_app(settings, cases, calls_record)
        if early_reason:
            flush("FAIL", early_reason)
            return 1
    except Exception as exc:
        logger.error("Runner execution aborted due to unexpected error: %s", type(exc).__name__)
        flush("FAIL", f"unexpected_runner_error_{type(exc).__name__}")
        print(f"ERROR: Runner aborted unexpectedly: {type(exc).__name__}", file=sys.stderr)
        return 1

    try:
        after_count = get_metadata_v2_point_count(settings)
        print(f"\nQdrant points after: {after_count}")
    except Exception as q_err:
        logger.error("Failed to read after point count: %s", type(q_err).__name__)
        after_count = None

    all_calls_pass = len(calls_record) > 0 and all(c.get("status") == "PASS" for c in calls_record)
    exact_four_attempts = len(calls_record) == len(EXPECTED_CASE_IDS)
    point_count_intact = (
        check_point_immutability(before_count, after_count)
        if (before_count is not None and after_count is not None)
        else False
    )
    if not point_count_intact and (before_count is None or after_count is None):
        if "point_count_unverified" not in unverified:
            unverified.append("point_count_unverified")

    checks.update({
        "exact_four_attempts": exact_four_attempts,
        "point_count_intact": point_count_intact,
        "all_calls_pass": all_calls_pass,
    })
    overall_status = "PASS" if (all_calls_pass and exact_four_attempts and point_count_intact) else "FAIL"
    print(f"\nFinal Smoke Verification Status: {overall_status}")
    flush(overall_status)
    return 0 if overall_status == "PASS" else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Full-corpus Phase 6 live smoke runner.")
    parser.add_argument("--cases", type=Path, required=True, help="Path to cases JSON")
    parser.add_argument("--output", type=Path, required=True, help="Path to output JSON")
    parser.add_argument("--confirm-paid", action="store_true", help="Explicit confirmation for bounded paid calls")
    args = parser.parse_args()

    exit_code = asyncio.run(run_smoke_async(args.cases, args.output, args.confirm_paid))
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
