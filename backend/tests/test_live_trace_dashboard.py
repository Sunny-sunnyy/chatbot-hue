"""Offline ($0) tests for Observability Dashboard `#/theo-doi` v2 (Live Trace, Sessions, Runtime, Rate Limit, BE-01)."""
from __future__ import annotations

import concurrent.futures
import datetime as dt
import io
from collections import OrderedDict
from types import SimpleNamespace

import pytest
from api import live_trace as lt
from api import monitoring as td
from api import state_sqlite as ss
from api.app import create_app
from api.conversations import ConversationStore
from api.rate_limit import (
    DEFAULT_MINUTE_LIMIT_PER_IP,
    MINUTE_LIMIT_PER_IP_ENV,
    MINUTE_RATE_LIMIT_MESSAGE,
    DailyRateLimiter,
    minute_limit_from_env,
)
from api.routes.chat_metrics import METRIC_FIELDS, copy_trace_metrics, new_metrics_dict
from api.state_sqlite import StateSQLite
from core import debug_trace
from core.schema import RetrievedDocument
from core.settings_loader import load_settings
from fastapi.testclient import TestClient
from llm.assistant import AnswerTrace, AssistantFlags
from llm.vision_cascade import VisionCascadeResult
from llm.web_fallback import KetQuaWeb, SerperCache
from PIL import Image

ADMIN_KEY = "khoa-theo-doi-dashboard-v2-test-0123"
ADMIN_HEADERS = {td.MONITORING_KEY_HEADER: ADMIN_KEY}


@pytest.fixture(scope="module")
def full_flags() -> AssistantFlags:
    return AssistantFlags.from_settings(load_settings(validate_private_paths=False))


@pytest.fixture(autouse=True)
def _clean_auth_and_env(monkeypatch):
    monkeypatch.setattr(td, "_failed_attempts", OrderedDict())
    monkeypatch.delenv(td.MONITORING_KEY_ENV, raising=False)
    monkeypatch.delenv(lt.LIVE_TRACE_RING_ENV, raising=False)
    monkeypatch.delenv(lt.LIVE_TRACE_SHOW_TEXT_ENV, raising=False)
    monkeypatch.delenv(MINUTE_LIMIT_PER_IP_ENV, raising=False)
    yield


def _make_app_client(flags, *, state_db=None, serper_cache=None):
    app = create_app()
    app.state.assistant_flags = flags
    app.state.state_db = state_db
    app.state.serper_cache = serper_cache
    return app, TestClient(app)


def test_new_monitoring_endpoints_enforce_503_403_and_no_store(full_flags, monkeypatch):
    _, client = _make_app_client(full_flags)
    routes = (
        ("GET", "/api/theo_doi/runtime"),
        ("GET", "/api/theo_doi/traces"),
        ("DELETE", "/api/theo_doi/traces"),
        ("GET", "/api/theo_doi/sessions"),
    )
    for bad_key in (None, "", "ngan-15-ky-tu!!"):
        if bad_key is None:
            monkeypatch.delenv(td.MONITORING_KEY_ENV, raising=False)
        else:
            monkeypatch.setenv(td.MONITORING_KEY_ENV, bad_key)
        for method, path in routes:
            resp = client.request(method, path, headers=ADMIN_HEADERS)
            assert resp.status_code == 503
            assert resp.headers.get("cache-control") == "no-store"

    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    for method, path in routes:
        td._failed_attempts.clear()
        r_no = client.request(method, path)
        r_bad = client.request(method, path, headers={td.MONITORING_KEY_HEADER: ADMIN_KEY + "x"})
        r_ok = client.request(method, path, headers=ADMIN_HEADERS)
        assert r_no.status_code == 403 and r_bad.status_code == 403
        assert r_ok.status_code == 200
        assert r_ok.headers.get("cache-control") == "no-store"


def test_pii_redaction_and_per_boot_hmac_salt():
    sample = (
        "Gọi 0912.345.678 hoặc +84 988 111 222, email hieu.test@vku.udn.vn, "
        "CCCD 046098001234, CMND 191234567, thẻ 4111-1111-1111-1111."
    )
    redacted = lt.redact_pii(sample)
    assert redacted is not None
    assert "0912" not in redacted and "988" not in redacted
    assert "vku.udn.vn" not in redacted
    assert "046098001234" not in redacted and "191234567" not in redacted
    assert "4111" not in redacted
    assert "[SDT]" in redacted and "[EMAIL]" in redacted and "[ID]" in redacted and "[THE]" in redacted

    r1 = lt.LiveTraceRingBuffer()
    r2 = lt.LiveTraceRingBuffer()
    h1 = r1.hash_ip("203.0.113.42")
    h2 = r2.hash_ip("203.0.113.42")
    assert h1.startswith("cli_") and len(h1) == 16
    assert h1 == r1.hash_ip("203.0.113.42")
    assert h1 != h2


def test_ring_buffer_capacity_ttl_filters_and_delete(full_flags, tmp_path, monkeypatch):
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    now = [1000.0]
    ring = lt.LiveTraceRingBuffer(capacity=3, ttl_minutes=1, clock=lambda: now[0])
    for i in range(5):
        ring.record({
            "turn_id": f"t_{i}",
            "session_id": f"s_{i % 2}",
            "client_ip": "10.0.0.1" if i % 2 == 0 else "10.0.0.2",
            "ts_utc": f"2026-12-20T04:00:0{i}.000Z",
            "kind": "chat",
            "route": "tro_ly_hue",
            "outcome": "success",
        })
    items = ring.list_traces(limit=10)
    assert [x["turn_id"] for x in items] == ["t_4", "t_3", "t_2"]
    assert [x["turn_id"] for x in ring.list_traces(session_id="s_0")] == ["t_4", "t_2"]
    assert [x["turn_id"] for x in ring.list_traces(client_ip="10.0.0.2")] == ["t_3"]

    now[0] += 61.0
    assert ring.list_traces() == []

    # Test DELETE clears both RAM and SQLite trace_logs
    db = StateSQLite(tmp_path / "state.sqlite3", async_writes=False)
    try:
        app, client = _make_app_client(full_flags, state_db=db)
        for i in range(3):
            entry = {
                "turn_id": f"del_{i}",
                "session_id": "sess_del",
                "client_ip": "198.51.100.7",
                "ts_utc": f"2026-12-20T04:10:0{i}.000Z",
                "kind": "chat",
                "route": "tro_ly_hue",
                "outcome": "success",
                "status_code": 200,
                "tokens": {"input": 100, "output": 20},
                "usd": 0.0001,
            }
            app.state.live_traces.record(entry)
            db.record_trace_log(entry)
        assert client.get("/api/theo_doi/traces", headers=ADMIN_HEADERS).json()["count"] == 3
        del_resp = client.delete("/api/theo_doi/traces", headers=ADMIN_HEADERS)
        assert del_resp.status_code == 200 and del_resp.json()["cleared"] == 3
        assert client.get("/api/theo_doi/traces", headers=ADMIN_HEADERS).json()["traces"] == []
        assert app.state.live_traces.status()["count"] == 0
    finally:
        db.close()


def test_full_trace_capture_sqlite_pruning_feedback_and_zero_pii_in_llm_turns(full_flags, tmp_path, monkeypatch):
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    monkeypatch.setattr(ss, "TRACE_LOGS_MAX_ROWS", 4)
    db = StateSQLite(tmp_path / "state.sqlite3", async_writes=False)
    try:
        app, client = _make_app_client(full_flags, state_db=db)
        dense_spec = SimpleNamespace(model_id="intfloat/multilingual-e5-small", dimension=384)
        app.state.retrieval_service = SimpleNamespace(
            candidate=SimpleNamespace(dense_spec=dense_spec),
            dense_runner=SimpleNamespace(),
            retrieval_treatment="native_hybrid_rrf",
            server_side_rrf=True,
            comparative_split=True,
            reranker_runner=SimpleNamespace(model_path="reranker_int8_all_pc.onnx"),
            _rerank_active=True,
            rerank_mode="all",
            rerank_pool=12,
        )
        doc1 = RetrievedDocument(
            id="heritages/heritage/Đại Nội Huế.md#1",
            text="Đại Nội Huế mở cửa từ 7h00 đến 17h30 hàng ngày, giá vé người lớn 200.000 VNĐ.",
            score=0.9123,
            metadata={"source": "heritages/heritage/Đại Nội Huế.md", "title": "Đại Nội Huế"},
        )
        doc2 = RetrievedDocument(
            id="travel/places/Sông Hương.md#2",
            text="Sông Hương chảy qua trung tâm thành phố Huế.",
            score=0.4512,
            metadata={"source": "travel/places/Sông Hương.md", "title": "Sông Hương"},
        )
        ret_trace = SimpleNamespace(
            stages={
                "dense": [{"chunk_id": doc1.id, "score": 0.87}, {"chunk_id": doc2.id, "score": 0.61}],
                "bm25": [{"chunk_id": doc1.id, "score": 12.5}],
                "rrf": [{"chunk_id": doc1.id, "score": 0.032}, {"chunk_id": doc2.id, "score": 0.015}],
                "rerank": [{"chunk_id": doc1.id, "score": 0.9123}, {"chunk_id": doc2.id, "score": 0.4512}],
            },
            timings_ms={"treatment_ms": 11.2, "rrf_ms": 2.4},
        )
        trace = AnswerTrace(
            documents=[doc1, doc2],
            n_docs_in=2,
            search_ms=240.0,
            dense_ms=22.5,
            rerank_ms=175.0,
            rerank_applied=True,
            context_ms=5.1,
            generation_ms=1200.0,
            citation_ms=4.2,
            routing_ms=90.0,
            route="tro_ly_hue",
            seen_ids=[doc1.id],
            answer="Đại Nội Huế mở cửa từ 7h00 đến 17h30.",
            llm_calls=[{
                "route": "tro_ly_hue",
                "model": "gpt-6-luna",
                "ms": 1200.0,
                "input_tokens": 2000,
                "cached_tokens": 1500,
                "output_tokens": 120,
                "reasoning_tokens": 40,
                "usd": 0.000125,
            }],
            tools=[
                {"name": "tim_kho", "ms": 240.0, "n_new": 1},
                {"name": "tra_web", "ms": 310.0, "trang_thai": "ok", "n_ket_qua": 4, "tu_cache": True, "usd": 0.0},
            ],
            web={"outcome": "co_muc", "n_ket_qua": 4, "n_ma": 2, "kiem": None},
            lich={
                "nguon": {"dai_noi": 1},
                "planner_meta": {"engine_used": "cpsat", "solver_status": "OPTIMAL", "solve_ms": 42.5},
            },
        )
        trace.vet["tim"] = [
            debug_trace.record_search_trace(
                ["Đại Nội Huế mở cửa mấy giờ?"],
                "code",
                [doc1, doc2],
                SimpleNamespace(document_ids=[doc1.id]),
                retrieval_trace=ret_trace,
                search_ms=240.0,
                dense_ms=22.5,
            )
        ]
        metrics = new_metrics_dict(METRIC_FIELDS)
        copy_trace_metrics(trace, metrics)
        turn_id = app.state.feedback_turns.add("tro_ly_hue", "success", 1)
        metrics.update(
            turn_id=turn_id,
            outcome="success",
            status_code=200,
            total_ms=1800.0,
            first_text_ms=520.0,
            model="gpt-6-luna",
            input_tokens=2000,
            cached_tokens=1500,
            output_tokens=120,
            reasoning_tokens=40,
            usd=0.000125,
        )
        assert "n_docs_in" not in metrics
        assert metrics["planner_meta"]["engine_used"] == "cpsat"
        assert metrics["planner_meta"]["solve_ms"] == 42.5

        lt.record_chat_live_trace(
            app.state,
            metrics,
            trace=trace,
            session_id="sess_demo_1",
            client_ip="203.0.113.88",
            raw_query="Đại Nội Huế mở cửa mấy giờ?",
            assistant_answer=trace.answer,
            provider="openai",
            request_model="gpt-6-luna",
        )
        # Attach thumbs-up via real POST /api/feedback
        fb = client.post("/api/feedback", json={"turn_id": turn_id, "rating": "up"})
        assert fb.status_code == 200

        res = client.get("/api/theo_doi/traces?session_id=sess_demo_1", headers=ADMIN_HEADERS)
        assert res.status_code == 200
        body = res.json()
        assert body["storage"] == "sqlite" and body["count"] == 1
        item = body["traces"][0]
        assert item["turn_id"] == turn_id
        assert item["session_id"] == "sess_demo_1"
        assert item["client_ip"] == app.state.live_traces.hash_ip("203.0.113.88")
        assert item["client_ip"].startswith("cli_") and "203.0.113.88" not in item["client_ip"]
        assert item["user_query"] == "Đại Nội Huế mở cửa mấy giờ?"
        assert item["assistant_answer"] == "Đại Nội Huế mở cửa từ 7h00 đến 17h30."
        assert item["feedback"] == "up"
        assert item["embedding"]["model"] == "intfloat/multilingual-e5-small"
        assert item["embedding"]["dim"] == 384
        assert item["retrieval"]["treatment"] == "native_hybrid_rrf"
        assert item["retrieval"]["n_docs_in"] == 2
        assert len(item["retrieval"]["docs"]) == 2
        assert item["retrieval"]["docs"][0]["dense_score"] == 0.87
        assert item["retrieval"]["docs"][0]["rerank_score"] == 0.9123
        assert item["retrieval"]["docs"][0]["selected"] is True
        assert item["retrieval"]["docs"][1]["selected"] is False
        assert "7h00" in item["retrieval"]["docs"][0]["snippet"]
        assert item["reranker"]["applied"] is True and item["reranker"]["pool"] == 12
        assert item["planner"]["engine_used"] == "cpsat" and item["planner"]["solve_ms"] == 42.5
        assert item["web"]["tu_cache"] is True and item["web"]["n_results"] == 4
        span_kinds = {s["kind"] for s in item["spans"]}
        assert {"ROUTER", "RETRIEVER", "RERANKER", "PLANNER", "WEB_SEARCH", "LLM", "GUARDRAIL"} <= span_kinds
        ret_span = next(s for s in item["spans"] if s["kind"] == "RETRIEVER")
        assert ret_span["attrs"]["n_docs_in"] == 2

        # Verify llm_turns remains 0-PII (no query/answer/IP columns)
        cols = [r[1] for r in db._conn.execute("PRAGMA table_info(llm_turns)").fetchall()]
        assert "user_query" not in cols and "client_ip" not in cols

        # Pruning to TRACE_LOGS_MAX_ROWS = 4
        for idx in range(6):
            db.record_trace_log({
                "turn_id": f"prune_{idx}",
                "ts_utc": f"2026-12-20T05:00:0{idx}.000Z",
                "kind": "chat",
                "route": "tro_ly_hue",
                "outcome": "success",
            })
        assert db.count_trace_logs() == 4
    finally:
        db.close()


def test_be01_clarify_ambiguous_not_counted_as_error_and_git_sha_groupby(full_flags, tmp_path, monkeypatch):
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    # 1. Log summarizer (monitoring.py)
    line = (
        '[2026-12-20 10:00:00] INFO - chat - chat_metrics '
        '{"outcome": "clarify_ambiguous", "model": "gpt-6-luna", "refusal": false, "usd": 0.0002, "total_ms": 900}\n'
    )
    log_summary = td.summarize_metrics_logs([line])
    assert log_summary["ngay"][0]["loi"] == 0
    assert log_summary["ngay"][0]["luot"] == 1

    # 2. SQLite llm_turns + error_budget_24h + theo_git_sha (top 5)
    db = StateSQLite(tmp_path / "state.sqlite3", async_writes=False)
    try:
        now_iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        db.record_llm_turn({
            "turn_id": "t_clarify",
            "ts_utc": now_iso,
            "route": "lap_lich",
            "outcome": "clarify_ambiguous",
            "status_code": 200,
            "total_ms": 800.0,
            "first_text_ms": 300.0,
            "usd": 0.0002,
            "gen_ai_usage_input_tokens": 1000,
            "gen_ai_usage_output_tokens": 50,
            "gen_ai_usage_cached_tokens": 800,
            "n_llm_calls": 1,
            "git_sha": "sha_new",
        })
        for idx in range(6):
            db.record_llm_turn({
                "turn_id": f"t_sha_{idx}",
                "ts_utc": f"2026-12-1{idx + 1}T08:00:00.000Z",
                "route": "tro_ly_hue",
                "outcome": "success",
                "status_code": 200,
                "total_ms": 1000.0 + idx * 100,
                "first_text_ms": 400.0,
                "usd": 0.001,
                "gen_ai_usage_input_tokens": 10_000,
                "gen_ai_usage_output_tokens": 200,
                "gen_ai_usage_cached_tokens": 5_000,
                "n_llm_calls": 1,
                "git_sha": f"sha_{idx}",
            })
        budget = db.summarize_error_budget_24h()
        assert budget["total_turns"] == 1
        assert budget["error_turns"] == 0
        assert budget["within_budget"] is True

        serper_cache = SerperCache()
        serper_cache.put("quán bún bò ngon ở Huế", KetQuaWeb(trang_thai="ok", so_web=[{"title": "A"}]))
        assert serper_cache.get("quán chưa có") is None
        assert serper_cache.get("quán bún bò ngon ở Huế") is not None
        assert serper_cache.hits == 1 and serper_cache.misses == 1

        app, client = _make_app_client(full_flags, state_db=db, serper_cache=serper_cache)
        app.state.vision_stats.record("direct_accept")
        app.state.vision_stats.record("direct_reject")
        app.state.vision_stats.record("escalate_vlm")

        resp = client.get("/api/theo_doi/llm_turns?days=30", headers=ADMIN_HEADERS)
        assert resp.status_code == 200
        body = resp.json()
        assert body["tong"]["loi"] == 0
        assert len(body["theo_git_sha"]) == 5
        assert body["theo_git_sha"][0]["git_sha"] == "sha_new"
        assert body["theo_git_sha"][0]["usd_per_100_turns"] == pytest.approx(0.02, rel=1e-4)
        assert body["savings"]["serper_cache_hits"] == 1
        assert body["savings"]["serper_cache_usd"] == pytest.approx(0.001, rel=1e-6)
        assert body["savings"]["vision_local_count"] == 2
        assert body["savings"]["vision_total_count"] == 3
        assert body["savings"]["vision_local_rate"] == pytest.approx(2 / 3, abs=1e-3)
        assert body["savings"]["prompt_cache_usd"] > 0.0
    finally:
        db.close()


def test_vision_cascade_records_vision_ms_stats_and_live_trace(full_flags, monkeypatch):
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    app, client = _make_app_client(full_flags)

    class _FakeCascade:
        timeout_s = 2.0
        alpha_key = "alpha_0.05"

        def predict(self, jpeg_bytes, *, name_by_id=None):
            return VisionCascadeResult(
                decision="direct_accept",
                top_id="dai_noi",
                top_name="Đại Nội Huế",
                trong_55=True,
                set_size=1,
                score_name="knn",
                ood_score=0.95,
                latency_ms=68.4,
            )

    app.state.generator = SimpleNamespace(model="gpt-6-luna")
    app.state.anh = {
        "danh_sach": [{"id": "dai_noi", "ten": "Đại Nội Huế"}],
        "theo_id_ten": {"dai_noi": "Đại Nội Huế"},
        "theo_id_xac_nhan": {},
        "agent": SimpleNamespace(),
        "doi_chieu_agent": None,
        "cascade": _FakeCascade(),
        "che_do_tu_choi": "mac_dinh",
        "max_bytes": 500_000,
        "max_pixels": 1_000_000,
        "canh_dai": 512,
        "timeout": 5,
    }
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(180, 120, 60)).save(buf, format="JPEG")
    resp = client.post(
        "/api/anh/ung_vien",
        content=buf.getvalue(),
        headers={"content-type": "image/jpeg", "x-forwarded-for": "198.51.100.55"},
    )
    assert resp.status_code == 200
    assert resp.json()["ung_vien"][0]["id"] == "dai_noi"

    rt = client.get("/api/theo_doi/runtime", headers=ADMIN_HEADERS).json()
    assert rt["vision_stats"]["total"] == 1
    assert rt["vision_stats"]["direct_accept"] == 1
    assert rt["vision_stats"]["local_zero_usd_rate"] == 1.0
    assert rt["onnx"]["vision_ood"]["ready"] is True

    traces = client.get("/api/theo_doi/traces?kind=anh", headers=ADMIN_HEADERS).json()["traces"]
    assert len(traces) == 1
    assert traces[0]["kind"] == "anh"
    assert traces[0]["client_ip"] == app.state.live_traces.hash_ip("198.51.100.55")
    assert traces[0]["client_ip"].startswith("cli_") and "198.51.100.55" not in traces[0]["client_ip"]
    assert traces[0]["vision"]["vision_ms"] == 68.4
    assert traces[0]["vision"]["candidates"] == ["Đại Nội Huế"]
    assert traces[0]["usd"] == 0.0
    assert any(s["kind"] == "VISION_OOD" and s["duration_ms"] == 68.4 for s in traces[0]["spans"])


def test_per_minute_sliding_window_rate_limit_and_runtime_counters(full_flags, monkeypatch):
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    assert minute_limit_from_env() == DEFAULT_MINUTE_LIMIT_PER_IP == 15

    # Unit sliding-window test with fake monotonic clock
    clock_now = [500.0]
    limiter = DailyRateLimiter(0, 0, per_minute_limit=3, clock=lambda: clock_now[0])
    day = dt.date(2026, 12, 20)
    assert limiter.check_with_retry("1.2.3.4", day) == (None, None)
    clock_now[0] += 10.0
    assert limiter.check_with_retry("1.2.3.4", day) == (None, None)
    clock_now[0] += 10.0
    assert limiter.check_with_retry("1.2.3.4", day) == (None, None)
    msg, retry_s = limiter.check_with_retry("1.2.3.4", day)
    assert msg == MINUTE_RATE_LIMIT_MESSAGE
    assert retry_s is not None and 39 <= retry_s <= 41
    assert limiter.blocked_429_minute_today(day) == 1
    assert limiter.blocked_429_today(day) == 1
    # Different IP is unaffected
    assert limiter.check_with_retry("5.6.7.8", day) == (None, None)
    # After window slides past first hit (500 + 60 = 560)
    clock_now[0] = 561.0
    assert limiter.check_with_retry("1.2.3.4", day) == (None, None)

    # HTTP integration via HUE_LUOT_MOI_PHUT=2
    monkeypatch.setenv(MINUTE_LIMIT_PER_IP_ENV, "2")
    app = create_app()
    app.state.assistant_flags = full_flags
    client = TestClient(app)
    assert client.post("/api/chat", json={"query": "Huế có gì đẹp?"}).status_code != 429
    assert client.post("/api/chat", json={"query": "Ăn bún bò ở đâu?"}).status_code != 429
    blocked = client.post("/api/chat", json={"query": "Lăng Tự Đức?"})
    assert blocked.status_code == 429
    assert blocked.json()["error"]["message"] == MINUTE_RATE_LIMIT_MESSAGE
    assert 1 <= int(blocked.headers["retry-after"]) <= 60

    rt = client.get("/api/theo_doi/runtime", headers=ADMIN_HEADERS).json()
    assert rt["limit_per_minute"] == 2
    assert rt["rate_limit_429_minute"] == 1
    assert rt["rate_limit_429_today"] == 1
    assert rt["rate_limit"]["limit_per_minute"] == 2
    assert rt["rate_limit"]["blocked_429_minute"] == 1


def test_multi_session_concurrency_isolation_and_sessions_endpoint(full_flags, tmp_path, monkeypatch):
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    db = StateSQLite(tmp_path / "concurrent.sqlite3", async_writes=True)
    try:
        app, client = _make_app_client(full_flags, state_db=db)
        conv_store = ConversationStore(lambda s: len(s.split()), state_db=db)
        n_sessions = 6
        turns_per_session = 5
        session_ids = [conv_store.ensure(None) for _ in range(n_sessions)]

        def _worker(sess_idx: int) -> None:
            sid = session_ids[sess_idx]
            ip = f"10.20.0.{sess_idx + 1}"
            for t in range(turns_per_session):
                q = f"Câu hỏi riêng phiên {sess_idx} lượt {t}"
                a = f"Trả lời riêng phiên {sess_idx} lượt {t}"
                conv_store.append(sid, q, a)
                metrics = new_metrics_dict(METRIC_FIELDS)
                metrics.update(
                    turn_id=f"turn_{sess_idx}_{t}",
                    ts_utc=f"2026-12-20T04:2{sess_idx}:0{t}.000Z",
                    route="tro_ly_hue" if t % 2 == 0 else "lap_lich",
                    outcome="success",
                    status_code=200,
                    total_ms=1000.0 + t * 10,
                    input_tokens=500,
                    output_tokens=100,
                    usd=0.0001,
                )
                lt.record_chat_live_trace(
                    app.state,
                    metrics,
                    session_id=sid,
                    client_ip=ip,
                    raw_query=q,
                    assistant_answer=a,
                )

        with concurrent.futures.ThreadPoolExecutor(max_workers=n_sessions) as pool:
            futs = [pool.submit(_worker, i) for i in range(n_sessions)]
            for f in futs:
                f.result()

        assert db.flush(timeout=3.0) is True
        assert db.dropped_writes == 0

        # Confirm zero cross-session context bleed in ConversationStore
        for sess_idx in range(n_sessions):
            sid = session_ids[sess_idx]
            hist = conv_store.history(sid)
            assert len(hist) == turns_per_session
            for q_text, _ in hist:
                assert f"phiên {sess_idx} " in q_text

        # Confirm /api/theo_doi/sessions aggregates all 6 sessions accurately
        sess_resp = client.get("/api/theo_doi/sessions", headers=ADMIN_HEADERS)
        assert sess_resp.status_code == 200
        sess_body = sess_resp.json()
        assert sess_body["storage"] == "sqlite"
        assert sess_body["count"] == n_sessions
        by_sid = {s["session_id"]: s for s in sess_body["sessions"]}
        for sess_idx in range(n_sessions):
            sid = session_ids[sess_idx]
            assert by_sid[sid]["turns"] == turns_per_session
            expected_ip = app.state.live_traces.hash_ip(f"10.20.0.{sess_idx + 1}")
            assert by_sid[sid]["client_ip"] == expected_ip
            assert by_sid[sid]["total_tokens"] == turns_per_session * 600
            assert by_sid[sid]["outcomes"] == {"success": turns_per_session}

            # Confirm per-session trace filtering isolates cleanly
            tr_resp = client.get(f"/api/theo_doi/traces?session_id={sid}", headers=ADMIN_HEADERS).json()
            assert tr_resp["count"] == turns_per_session
            assert all(t["session_id"] == sid and f"phiên {sess_idx} " in t["user_query"] for t in tr_resp["traces"])
    finally:
        db.close()


def test_review_fixes_ip_session_filter_xff_rightmost_and_prestream_trace(full_flags, tmp_path, monkeypatch):
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    # G2-01: X-Forwarded-For on loopback picks rightmost valid hop (ignores client-spoofed leftmost IP)
    fake_req = SimpleNamespace(
        client=SimpleNamespace(host="127.0.0.1"),
        headers={"x-forwarded-for": "8.8.8.8, 198.51.100.77"},
    )
    assert lt.extract_client_ip(fake_req) == "198.51.100.77"

    # G1-02: cookie-less trace (session_id=None) grouped as "ip:<client_ip>" filters cleanly in both SQLite & RAM
    db = StateSQLite(tmp_path / "ip_sess.sqlite3", async_writes=True)
    try:
        app, client = _make_app_client(full_flags, state_db=db)
        # G2-05b: pre-stream 503 error on /api/chat/stream records a live trace (session_id=None)
        r_pre = client.post(
            "/api/chat/stream",
            json={"query": "Huế có gì hay?"},
            headers={"x-forwarded-for": "1.1.1.1, 198.51.100.99"},
        )
        assert r_pre.status_code == 503
        # Also record a cookie-backed trace from the same IP to ensure ip:<ip> only matches session_id=None
        metrics_with_sid = new_metrics_dict(METRIC_FIELDS)
        metrics_with_sid.update(
            turn_id="turn_with_sid",
            route="tro_ly_hue",
            outcome="success",
            status_code=200,
            total_ms=500.0,
        )
        lt.record_chat_live_trace(
            app.state,
            metrics_with_sid,
            session_id="real_sid_1",
            client_ip="198.51.100.99",
            raw_query="Có cookie",
        )

        # G2-03: error_budget_24h flushes async writes automatically before SELECT
        now_iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        db.record_llm_turn({
            "turn_id": "err_async_1",
            "ts_utc": now_iso,
            "route": "tro_ly_hue",
            "outcome": "generation_failed",
            "status_code": 502,
        })
        budget = db.summarize_error_budget_24h()
        assert budget["error_turns"] >= 1

        # Verify SQLite session -> trace round-trip for synthetic hashed "ip:<cli_...>"
        expected_ip = app.state.live_traces.hash_ip("198.51.100.99")
        ip_sid = f"ip:{expected_ip}"
        sess_list = client.get("/api/theo_doi/sessions", headers=ADMIN_HEADERS).json()["sessions"]
        ip_sess = next(s for s in sess_list if s["session_id"] == ip_sid)
        assert ip_sess["turns"] == 1
        sql_traces = client.get(
            f"/api/theo_doi/traces?session_id={ip_sid}",
            headers=ADMIN_HEADERS,
        ).json()["traces"]
        assert len(sql_traces) == 1
        assert sql_traces[0]["session_id"] is None
        assert sql_traces[0]["client_ip"] == expected_ip
        assert sql_traces[0]["status_code"] == 503

        # Verify RAM fallback filter behaves identically
        ram_traces = app.state.live_traces.list_traces(session_id=ip_sid)
        assert len(ram_traces) == 1
        assert ram_traces[0]["session_id"] is None and ram_traces[0]["client_ip"] == expected_ip
    finally:
        db.close()


def test_waterfall_parallel_router_no_double_count_and_bounded():
    """Tái hiện lượt thật 'đại nội huế' (`total_ms=3872.3`) chạy song song: không đếm lặp router và không tràn 100%."""
    ring = lt.LiveTraceRingBuffer(capacity=10, show_text=True)
    metrics = new_metrics_dict(METRIC_FIELDS)
    metrics.update(
        turn_id="tr_dai_noi_parallel",
        route="tro_ly_hue",
        outcome="success",
        status_code=200,
        total_ms=3872.3,
        first_text_ms=1120.0,
        routing_ms=3398.0,
        search_ms=753.0,
        dense_ms=110.0,
        rerank_ms=583.0,
        rerank_applied=True,
        n_context_sources=10,
        citation_ms=4.2,
        model="gpt-6-luna",
        llm_calls=[
            {"route": "router", "model": "gpt-6-luna", "ms": 3390.0, "input_tokens": 300, "output_tokens": 12},
            {"route": "tro_ly_hue", "model": "gpt-6-luna", "ms": 3080.0, "input_tokens": 2200, "output_tokens": 180},
        ],
    )
    entry = lt.build_chat_trace_entry(
        metrics,
        ring=ring,
        raw_query="đại nội huế",
        provider="openai",
        request_model="gpt-6-luna",
    )
    spans = entry["spans"]
    router_span = next(s for s in spans if s["kind"] == "ROUTER")
    router_llm = next(s for s in spans if s["kind"] == "LLM" and s["attrs"].get("route") == "router")
    main_llm = next(s for s in spans if s["kind"] == "LLM" and s["attrs"].get("route") == "tro_ly_hue")
    ret_span = next(s for s in spans if s["kind"] == "RETRIEVER")
    rerank_span = next(s for s in spans if s["kind"] == "RERANKER")

    assert router_llm["parent_id"] == router_span["id"]
    assert router_llm["start_ms"] == 0.0
    assert ret_span["start_ms"] == 0.0
    assert rerank_span["parent_id"] == ret_span["id"]
    assert rerank_span["start_ms"] == ret_span["end_ms"]
    assert main_llm["start_ms"] == rerank_span["end_ms"]
    assert max(s["end_ms"] for s in spans) <= 3872.3
    for sp in spans:
        assert 0.0 <= sp["start_ms"] <= sp["end_ms"] <= 3872.3
        assert sp["pct_left"] >= 0.0 and sp["pct_width"] >= 0.0
        assert sp["pct_left"] + sp["pct_width"] <= 100.1


def test_waterfall_sequential_spans_ordered_without_overlap():
    """Lượt tuần tự (`sum <= total_ms`) giữ đúng thứ tự nối tiếp và vẫn gắn `router` LLM làm con của `ROUTER`."""
    ring = lt.LiveTraceRingBuffer(capacity=10, show_text=True)
    metrics = new_metrics_dict(METRIC_FIELDS)
    metrics.update(
        turn_id="tr_seq_1",
        route="tro_ly_hue",
        outcome="success",
        status_code=200,
        total_ms=2000.0,
        routing_ms=120.0,
        search_ms=280.0,
        dense_ms=40.0,
        rerank_ms=180.0,
        rerank_applied=True,
        n_context_sources=8,
        citation_ms=5.0,
        model="gpt-6-luna",
        llm_calls=[
            {"route": "router", "model": "gpt-6-luna", "ms": 115.0},
            {"route": "tro_ly_hue", "model": "gpt-6-luna", "ms": 1100.0},
        ],
    )
    spans = lt.build_chat_trace_entry(metrics, ring=ring, provider="openai", request_model="gpt-6-luna")["spans"]
    by_key = {
        "ROUTER": next(s for s in spans if s["kind"] == "ROUTER"),
        "ROUTER_LLM": next(s for s in spans if s["kind"] == "LLM" and s["attrs"].get("route") == "router"),
        "RETRIEVER": next(s for s in spans if s["kind"] == "RETRIEVER"),
        "RERANKER": next(s for s in spans if s["kind"] == "RERANKER"),
        "MAIN_LLM": next(s for s in spans if s["kind"] == "LLM" and s["attrs"].get("route") == "tro_ly_hue"),
        "GUARDRAIL": next(s for s in spans if s["kind"] == "GUARDRAIL"),
    }
    assert by_key["ROUTER"]["start_ms"] == 0.0 and by_key["ROUTER"]["end_ms"] == 120.0
    assert by_key["ROUTER_LLM"]["parent_id"] == by_key["ROUTER"]["id"] and by_key["ROUTER_LLM"]["start_ms"] == 0.0
    assert by_key["RETRIEVER"]["start_ms"] == 120.0 and by_key["RETRIEVER"]["end_ms"] == 220.0
    assert by_key["RERANKER"]["start_ms"] == 220.0 and by_key["RERANKER"]["end_ms"] == 400.0
    assert by_key["MAIN_LLM"]["start_ms"] == 400.0 and by_key["MAIN_LLM"]["end_ms"] == 1500.0
    assert by_key["GUARDRAIL"]["start_ms"] == 1500.0 and by_key["GUARDRAIL"]["end_ms"] == 1505.0
    assert all(sp["pct_left"] + sp["pct_width"] <= 100.1 for sp in spans)

    # Biên siêu nhỏ (0 < total_ms < 0.05 làm tròn về 0.0): không ném ZeroDivisionError
    tiny_metrics = new_metrics_dict(METRIC_FIELDS)
    tiny_metrics.update(
        turn_id="tr_tiny", route="tro_ly_hue", outcome="success", status_code=200, total_ms=0.04, routing_ms=0.04
    )
    tiny_entry = lt.build_chat_trace_entry(tiny_metrics, ring=ring, provider="openai", request_model="gpt-6-luna")
    tiny_spans = tiny_entry["spans"]
    assert len(tiny_spans) == 1 and tiny_spans[0]["pct_left"] == 0.0 and tiny_spans[0]["pct_width"] == 0.0


def test_live_trace_preserves_refusal_web_outcome_and_sua_lich_n_hanh_dong(tmp_path):
    """Tách `refusal`, `web_outcome`, và `sua_lich_n_hanh_dong` trong trace entry & SQLite (giữ `METRIC_FIELDS`)."""
    assert "sua_lich_n_hanh_dong" not in METRIC_FIELDS
    ring = lt.LiveTraceRingBuffer(capacity=10, show_text=True)

    m_refusal = new_metrics_dict(METRIC_FIELDS)
    m_refusal.update(
        turn_id="tr_t1_20",
        route="tro_ly_hue",
        outcome="success",
        refusal=True,
        web_outcome="khong_tin_cay",
        status_code=200,
        sua_lich={"n_hanh_dong": 0},
    )
    entry_ref = lt.build_chat_trace_entry(m_refusal, ring=ring, provider="openai", request_model="gpt-6-luna")
    assert entry_ref["outcome"] == "success"
    assert entry_ref["refusal"] is True
    assert entry_ref["web_outcome"] == "khong_tin_cay"
    assert entry_ref["sua_lich_n_hanh_dong"] == 0

    m_ok = new_metrics_dict(METRIC_FIELDS)
    m_ok.update(
        turn_id="tr_ok_1",
        route="tro_ly_hue",
        outcome="success",
        refusal=False,
        status_code=200,
    )
    entry_ok = lt.build_chat_trace_entry(m_ok, ring=ring, provider="openai", request_model="gpt-6-luna")
    assert entry_ok["refusal"] is False
    assert entry_ok["web_outcome"] is None
    assert entry_ok["sua_lich_n_hanh_dong"] is None

    db = StateSQLite(tmp_path / "trace_refusal.sqlite3", async_writes=False)
    try:
        db.record_trace_log(entry_ref)
        rows = db.list_trace_logs(limit=5)
        assert len(rows) == 1
        assert rows[0]["refusal"] is True
        assert rows[0]["web_outcome"] == "khong_tin_cay"
        assert rows[0]["sua_lich_n_hanh_dong"] == 0
    finally:
        db.close()
