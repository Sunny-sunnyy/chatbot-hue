"""Content-bearing debug trace — local machine only (`assistant.so_vet` / `HUE_SO_VET=true`).

Writes one JSONL line per turn to `data/debug_trace/<YYYY-MM-DD>.jsonl` (`data/` is outside git)
and formats a Vietnamese pipeline summary to terminal or `HUE_SO_VET_LOG`.
Never logs cookies, IPs, or API keys; failures only emit a warning and never break a turn.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

logger = logging.getLogger("chat")
TRACE_DIR = Path(__file__).resolve().parents[2] / "data" / "debug_trace"
TOP_SEARCH_RESULTS = 10  # max search hits recorded per retrieval call (= max chunks packed into context)


def _extract_stage_scores(retrieval_trace: Any) -> dict[str, dict[str, float]]:
    """Read dense / bm25 / sparse / rrf scores from `RetrievalTrace.stages` keyed by `chunk_id`."""
    stages = getattr(retrieval_trace, "stages", None)
    if not isinstance(stages, dict):
        return {}
    by_chunk: dict[str, dict[str, float]] = {}
    for stage_name in ("dense", "bm25", "sparse", "rrf", "rerank"):
        entries = stages.get(stage_name)
        if not isinstance(entries, list):
            continue
        for item in entries:
            if isinstance(item, dict) and item.get("chunk_id") and item.get("score") is not None:
                by_chunk.setdefault(item["chunk_id"], {})[stage_name] = round(float(item["score"]), 4)
    return by_chunk


def record_search_trace(
    queries: list[str],
    by: str,
    documents: Any,
    packed: Any,
    *,
    retrieval_trace: Any = None,
    search_ms: float | None = None,
    dense_ms: float | None = None,
) -> dict[str, Any]:
    """Capture one corpus search call (called inside `finally` of `search_into_trace`, must never raise)."""
    try:
        stage_scores = _extract_stage_scores(retrieval_trace)
        results = []
        for doc in (documents or [])[:TOP_SEARCH_RESULTS]:
            item: dict[str, Any] = {
                "chunk_id": doc.id,
                "source": doc.metadata.get("source"),
                "title": doc.metadata.get("title"),
                "diem": round(float(doc.score), 4),
            }
            if doc.id in stage_scores:
                item.update(stage_scores[doc.id])
            results.append(item)
        out: dict[str, Any] = {
            "cau": list(queries),
            "by": by,
            "ket_qua": results,
            "vao_ngu_canh": None if packed is None else list(packed.document_ids),
        }
        if search_ms is not None:
            out["search_ms"] = search_ms
        if dense_ms is not None:
            out["dense_ms"] = dense_ms
        timings = getattr(retrieval_trace, "timings_ms", None)
        if isinstance(timings, dict):
            for key in ("treatment_ms", "rrf_ms"):
                if timings.get(key) is not None:
                    out[key] = round(float(timings[key]), 1)
        return out
    except Exception as exc:
        return {"cau": list(queries), "by": by, "loi": type(exc).__name__}


def _build_schedule_payload(trace: Any) -> dict[str, Any] | None:
    lich = getattr(trace, "lich", None)
    lich_v2 = getattr(trace, "lich_v2", None)
    bieu_mau = getattr(trace, "bieu_mau", None)
    if not (lich or lich_v2 or bieu_mau):
        return None
    v2 = lich_v2 or {}
    return {
        "bieu_mau": bieu_mau,
        "truong": getattr(trace, "truong", None),
        "buoc": getattr(trace, "buoc_lich", None),
        "kiem": getattr(trace, "lich_kiem", None),
        "khung": (lich or {}).get("khung"),
        "v2_loi_khung": v2.get("loi_khung"),
        "v2_so_cau_du_phong": v2.get("so_cau_du_phong"),
        "v2_cau_bi_loai": v2.get("cau_bi_loai"),
        "v2_khung": v2.get("khung"),
        "v2_ngay_di": v2.get("ngay_di"),
        "v2_mua": {str(k): v for k, v in (v2.get("mua") or {}).items()} or None,
    }


def build_trace_record(
    route_kind: str,
    metrics: dict[str, Any],
    trace: Any = None,
    raw_query: str | None = None,
    model_query: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a full JSONL trace dictionary for one turn (`trace` is read via `getattr` to keep core decoupled)."""
    record: dict[str, Any] = {
        "gio": dt.datetime.now().isoformat(timespec="seconds"),
        "duong": route_kind,
        "cau_go": raw_query,
        "cau_gui_model": model_query,
        "so_do": dict(metrics),
    }
    if trace is not None:
        vet = getattr(trace, "vet", None) or {}
        cited = getattr(trace, "cited", None)
        cit_err = getattr(trace, "citation_error", None)
        web = getattr(trace, "web", None)
        sua = getattr(trace, "sua", None)
        tool_err = getattr(trace, "tool_error", None)
        record.update(
            lich_su=[list(pair) for pair in getattr(trace, "history", ())],
            tuyen={
                "route": getattr(trace, "route", None),
                "loi": getattr(trace, "route_error", None),
                "khan_cap_boi": getattr(trace, "emergency_by", None),
                "cau_tim_dinh_tuyen": getattr(trace, "cau_tim", None),
                "routing_ms": getattr(trace, "routing_ms", None),
            },
            tim_kho=vet.get("tim", []),
            cau_tim_model=list(getattr(trace, "model_queries", [])),
            ngu_canh=list(getattr(trace, "context_parts", [])),
            the_noi=list(getattr(trace, "the_noi", [])),
            cong_cu=list(getattr(trace, "tools", [])),
            cong_cu_chi_tiet=list(vet.get("tools", [])),
            goi_model=list(getattr(trace, "llm_calls", [])),
            goi_model_chi_tiet=list(vet.get("llm_calls", [])),
            tra_loi={
                "chu": getattr(trace, "answer", None),
                "ket_qua_co_dinh": getattr(trace, "fixed_outcome", None),
                "ghi_chu": getattr(trace, "notice", None),
                "nguon_trich": (
                    None
                    if cited is None
                    else [
                        {"id": s.id, "title": s.title, "source": s.source, "heading_path": list(s.heading_path)}
                        for s in cited
                    ]
                ),
                "loi_trich_dan": None if cit_err is None else str(cit_err)[:500],
                "nhieu_y": getattr(trace, "nhieu_y", None),
                "chi_y_thieu": getattr(trace, "chi_y_thieu", None),
                "hoi_lai": getattr(trace, "clarify", None),
            },
            web=None if web is None else {**web, **(vet.get("web") or {})},
            sua_lich=None if sua is None and "sua" not in vet else {"so_dem": sua, **(vet.get("sua") or {})},
            lich=_build_schedule_payload(trace),
            thoi_tiet=getattr(trace, "thoi_tiet", None),
            loi=vet.get("loi") or (None if tool_err is None else repr(tool_err)[:500]),
        )
    if extra:
        record.update(extra)
    return record


def _fmt_ms(val: Any) -> str:
    return "-" if val is None else f"{float(val):.1f} ms"


def _fmt_usd(val: Any) -> str:
    return "-" if val is None else f"${float(val):.6f}"


def _fmt_tok(call: dict[str, Any]) -> str:
    in_t = call.get("input_tokens")
    cached = call.get("cached_tokens")
    out_t = call.get("output_tokens")
    reas = call.get("reasoning_tokens")
    in_s = f"{in_t}" if cached in (None, 0) else f"{in_t} (cached={cached})"
    out_s = f"{out_t}" if reas in (None, 0) else f"{out_t} (reas={reas})"
    return f"in={in_s} | out={out_s} | usd={_fmt_usd(call.get('usd'))}"


def _truncate_display(text: object, max_len: int = 500) -> str:
    s = " ".join(str(text or "").split())
    return s if len(s) <= max_len else s[: max_len - 1] + "…"


def _format_image_lines(rec: dict[str, Any], metrics: dict[str, Any]) -> list[str]:
    anh = rec.get("anh") or {}
    lines = [f"  Ảnh gợi ý: {anh.get('ten_goi_y') or []}"]
    for idx, call in enumerate(anh.get("goi_model") or (), start=1):
        lines.append(f"  LLM #{idx}: {_fmt_ms(call.get('ms'))} | {_fmt_tok(call)}")
    lines.append(
        f"  Tổng kết: {_fmt_ms(metrics.get('ms_tong'))} | in={metrics.get('input_tokens')} "
        f"(cached={metrics.get('cached_tokens')}) | out={metrics.get('output_tokens')} "
        f"(reas={metrics.get('reasoning_tokens')}) | usd={_fmt_usd(metrics.get('usd'))}"
    )
    lines.append("=" * 84)
    return lines


def _format_routing_section(
    rec: dict[str, Any], metrics: dict[str, Any], model_calls: list[dict[str, Any]]
) -> list[str]:
    tuyen = rec.get("tuyen") or {}
    lines = ["1. CÂU HỎI & ĐỊNH TUYẾN", f"   Câu hỏi        : {rec.get('cau_go') or '-'}"]
    if rec.get("cau_gui_model") and rec.get("cau_gui_model") != rec.get("cau_go"):
        lines.append(f"   Câu gửi model  : {rec.get('cau_gui_model')}")
    history = rec.get("lich_su") or []
    if history:
        lines.append(f"   Lịch sử        : {len(history)} lượt trước")
    routing_ms = tuyen.get("routing_ms") if tuyen.get("routing_ms") is not None else metrics.get("routing_ms")
    route_parts = [
        f"route={tuyen.get('route') or metrics.get('route') or '-'}",
        f"routing_ms={_fmt_ms(routing_ms)}",
    ]
    for key in ("cau_tim_dinh_tuyen", "khan_cap_boi", "loi"):
        val = tuyen.get(key)
        if (key == "cau_tim_dinh_tuyen" and val is not None) or (key != "cau_tim_dinh_tuyen" and val):
            label = "cau_tim" if key == "cau_tim_dinh_tuyen" else key
            route_parts.append(f"{label}={val}")
    lines.append(f"   Định tuyến     : {' | '.join(route_parts)}")
    for idx, rc in enumerate((c for c in model_calls if c.get("route") == "router"), start=1):
        lines.append(f"   Token định tuyến #{idx}: {_fmt_tok(rc)}")
    return lines


def _format_retrieval_section(rec: dict[str, Any]) -> list[str]:
    tim_list = rec.get("tim_kho") or []
    lines = [f"2. TRUY XUẤT ({len(tim_list)} lần tìm)"]
    if not tim_list:
        lines.append("   (không chạy truy xuất kho)")
        return lines
    for idx, tim in enumerate(tim_list, start=1):
        t_parts = [f"by={tim.get('by') or '-'}"]
        for key, lbl in (
            ("search_ms", "search_ms"),
            ("dense_ms", "dense_ms"),
            ("treatment_ms", "bm25_ms"),
            ("rrf_ms", "rrf_ms"),
        ):
            if tim.get(key) is not None:
                t_parts.append(f"{lbl}={_fmt_ms(tim.get(key))}")
        lines.append(f"   Lần #{idx} [{' | '.join(t_parts)}]")
        lines.append(f"     Câu tìm: {tim.get('cau') or []}")
        if tim.get("loi"):
            lines.append(f"     Lỗi tìm: {tim.get('loi')}")
            continue
        vao_ctx = list(tim.get("vao_ngu_canh") or ())
        vao_set = set(vao_ctx)
        hits = tim.get("ket_qua") or []
        lines.append(f"     Top đoạn trả về ({len(hits)} đoạn):")
        for rank, ch in enumerate(hits, start=1):
            cid = ch.get("chunk_id") or "-"
            mark = "✓ context" if cid in vao_set else "  lọc bỏ "
            title = ch.get("title") or ch.get("source") or "-"
            sc_parts = [f"diem={ch.get('diem')}"]
            for k in ("dense", "bm25", "sparse", "rrf"):
                if ch.get(k) is not None:
                    sc_parts.append(f"{k}={ch.get(k)}")
            lines.append(f"       #{rank} [{mark}] {cid} | {title} | {', '.join(sc_parts)}")
        joined_ctx = ", ".join(vao_ctx) if vao_ctx else "(không có)"
        lines.append(f"     Đã chọn vào context LLM ({len(vao_ctx)} đoạn): {joined_ctx}")
    return lines


def _format_llm_calls_section(model_calls: list[dict[str, Any]]) -> list[str]:
    lines = [f"3. CÁC VÒNG GỌI LLM ({len(model_calls)} vòng)"]
    if not model_calls:
        lines.append("   (không gọi LLM)")
        return lines
    for idx, call in enumerate(model_calls, start=1):
        head = [call.get("route") or "-"]
        if call.get("agent"):
            head.append(call["agent"])
        if call.get("model"):
            head.append(call["model"])
        lines.append(f"   Vòng #{idx} [{' | '.join(head)}] {_fmt_ms(call.get('ms'))} | {_fmt_tok(call)}")
        dv = call.get("dau_vao")
        if isinstance(dv, dict) and dv:
            tt_str = " ; ".join(dv.get("tom_tat") or ())
            lines.append(
                f"     Đầu vào : sys={dv.get('system_chars', 0)} chars, "
                f"{dv.get('n_items', 0)} items | {_truncate_display(tt_str, 260)}"
            )
        dr = call.get("dau_ra")
        if isinstance(dr, list) and dr:
            out_parts = []
            for item in dr:
                if item.get("type") == "function_call":
                    out_parts.append(f"[tool_call] {item.get('name')}({item.get('arguments', '')})")
                elif item.get("type") == "message":
                    out_parts.append(f"[message] {item.get('text', '')}")
                else:
                    out_parts.append(f"[{item.get('type')}]")
            lines.append(f"     Đầu ra  : {_truncate_display(' ; '.join(out_parts), 360)}")
        elif call.get("kind") is not None:
            lines.append(f"     Đầu ra  : kind={call.get('kind')}")
    return lines


def _format_tools_section(rec: dict[str, Any]) -> list[str]:
    tool_calls = rec.get("cong_cu_chi_tiet") or rec.get("cong_cu") or []
    lines = [f"4. CÔNG CỤ ĐÃ CHẠY ({len(tool_calls)} lần)"]
    if not tool_calls:
        lines.append("   (không chạy công cụ)")
    for idx, tool in enumerate(tool_calls, start=1):
        name = tool.get("name") or "-"
        ms_s = _fmt_ms(tool.get("ms"))
        if "tham_so" in tool or "ket_qua" in tool:
            ts_s = json.dumps(tool.get("tham_so"), ensure_ascii=False, default=str) if tool.get("tham_so") else "{}"
            kq_s = tool.get("ket_qua") or "-"
            lines.append(
                f"   #{idx} {name} | {ms_s} | tham_so={_truncate_display(ts_s, 180)} | "
                f"ket_qua={_truncate_display(kq_s, 180)}"
            )
        else:
            extra = {k: v for k, v in tool.items() if k not in ("name", "ms")}
            lines.append(f"   #{idx} {name} | {ms_s} | {json.dumps(extra, ensure_ascii=False, default=str)}")
    if rec.get("the_noi"):
        lines.append(f"   Thẻ nơi gắn thêm: {rec.get('the_noi')}")
    if rec.get("web"):
        w = rec["web"]
        lines.append(
            f"   Tra web: cau={w.get('cau_gui_tra_web')!r} | outcome={w.get('outcome')} | "
            f"n_ket_qua={w.get('n_ket_qua')} | n_ma={w.get('n_ma')} | kiem={w.get('kiem')}"
        )
    return lines


def _sum_call_field(metrics: dict[str, Any], model_calls: list[dict[str, Any]], key: str) -> Any:
    val = metrics.get(key)
    if val is None and model_calls:
        vals = [c.get(key) for c in model_calls if c.get(key) is not None]
        val = sum(vals) if vals else None
    return val


def _format_response_and_summary(
    rec: dict[str, Any], metrics: dict[str, Any], model_calls: list[dict[str, Any]]
) -> list[str]:
    tra_loi = rec.get("tra_loi") or {}
    lines = ["5. KIỂM TRÍCH DẪN & PHẢN HỒI CUỐI"]
    loi_td = tra_loi.get("loi_trich_dan") or metrics.get("loi_kiem")
    nguon_trich = tra_loi.get("nguon_trich")
    if loi_td:
        lines.append(f"   Kiểm trích dẫn : LỖI ({loi_td})")
    elif tra_loi.get("ket_qua_co_dinh"):
        lines.append(f"   Kiểm trích dẫn : BỎ QUA (ket_qua_co_dinh={tra_loi.get('ket_qua_co_dinh')})")
    else:
        n_src = len(nguon_trich) if nguon_trich is not None else 0
        lines.append(f"   Kiểm trích dẫn : ĐẠT ({n_src} nguồn trích)")
    if nguon_trich:
        src_s = " | ".join(f"[{s.get('id')}] {s.get('title')} ({s.get('source')})" for s in nguon_trich)
        lines.append(f"   Nguồn trích    : {_truncate_display(src_s, 360)}")
    if tra_loi.get("hoi_lai"):
        lines.append(f"   Hỏi lại        : {tra_loi.get('hoi_lai')}")
    if tra_loi.get("ghi_chu"):
        lines.append(f"   Ghi chú        : {_truncate_display(tra_loi.get('ghi_chu'), 220)}")
    if rec.get("loi"):
        lines.append(f"   Lỗi lượt       : {rec.get('loi')}")
    lines.append(f"   Phản hồi       : {_truncate_display(tra_loi.get('chu') or '', 600)}")

    in_tot = _sum_call_field(metrics, model_calls, "input_tokens")
    cached_tot = _sum_call_field(metrics, model_calls, "cached_tokens")
    out_tot = _sum_call_field(metrics, model_calls, "output_tokens")
    reas_tot = _sum_call_field(metrics, model_calls, "reasoning_tokens")
    usd_tot = _sum_call_field(metrics, model_calls, "usd")
    metric_pairs = (
        ("search", "search_ms"),
        ("ctx", "context_ms"),
        ("gen", "generation_ms"),
        ("cit", "citation_ms"),
    )
    sub_ms = [f"{lbl}={_fmt_ms(metrics.get(key))}" for lbl, key in metric_pairs if metrics.get(key) is not None]
    sub_s = f" ({' | '.join(sub_ms)})" if sub_ms else ""
    lines.append(
        f"   Tổng kết       : total={_fmt_ms(metrics.get('total_ms'))}{sub_s} | "
        f"token: in={in_tot} (cached={cached_tot}), out={out_tot} (reas={reas_tot}) | usd={_fmt_usd(usd_tot)}"
    )
    lines.append("=" * 84)
    return lines


def format_terminal_frame(rec: dict[str, Any]) -> str:
    """Format a trace record into a readable Vietnamese pipeline box for local backend terminal."""
    try:
        metrics = rec.get("so_do") or {}
        duong = rec.get("duong") or "-"
        gio = rec.get("gio") or "-"
        outcome = metrics.get("outcome") or "-"
        turn_id = metrics.get("turn_id") or "-"
        lines = [
            "=" * 84,
            f"[HUE_RAG PIPELINE] {gio} | duong={duong} | turn={turn_id} | outcome={outcome}",
            "-" * 84,
        ]
        if duong == "anh":
            lines.extend(_format_image_lines(rec, metrics))
            return "\n".join(lines)
        model_calls = rec.get("goi_model_chi_tiet") or rec.get("goi_model") or []
        lines.extend(_format_routing_section(rec, metrics, model_calls))
        lines.extend(_format_retrieval_section(rec))
        lines.extend(_format_llm_calls_section(model_calls))
        lines.extend(_format_tools_section(rec))
        lines.extend(_format_response_and_summary(rec, metrics, model_calls))
        return "\n".join(lines)
    except Exception as exc:
        return f"[HUE_RAG PIPELINE] (format failed: {type(exc).__name__})"


def _emit_terminal(rec: dict[str, Any]) -> None:
    """Write pipeline box to `HUE_SO_VET_LOG` (or stdout if interactive/forced); never raises."""
    try:
        frame = format_terminal_frame(rec)
        log_path = os.getenv("HUE_SO_VET_LOG", "").strip()
        if log_path:
            p = Path(log_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "a", encoding="utf-8") as f:
                f.write(frame + "\n")
        elif os.getenv("HUE_SO_VET_TERMINAL", "").strip().lower() in ("1", "true") or sys.stdout.isatty():
            print(frame, flush=True)
    except Exception as exc:
        logger.warning("debug_trace terminal failed: %s", type(exc).__name__)


def write_debug_trace(
    enabled: bool,
    route_kind: str,
    metrics: dict[str, Any],
    trace: Any = None,
    raw_query: str | None = None,
    model_query: str | None = None,
    extra: dict[str, Any] | None = None,
    trace_dir: Path = TRACE_DIR,
) -> None:
    """Persist one turn's debug trace JSONL line and emit terminal summary when `enabled` is True."""
    try:
        if not enabled:
            return
        rec = build_trace_record(route_kind, metrics, trace, raw_query, model_query, extra)
        line = json.dumps(rec, ensure_ascii=False, default=str)
        trace_dir.mkdir(parents=True, exist_ok=True)
        with open(trace_dir / f"{dt.date.today().isoformat()}.jsonl", "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception as exc:  # debug trace must never break an answer turn
        logger.warning("debug_trace failed: %s", type(exc).__name__)
        return
    _emit_terminal(rec)
