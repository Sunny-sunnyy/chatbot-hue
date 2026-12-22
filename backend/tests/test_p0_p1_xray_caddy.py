"""Regression tests for P0/P1 AWS E2E fixes: Caddy HTTP/2 & defer, hashed IP, tokens, detail cap 300."""
from __future__ import annotations

import ipaddress
import re
from pathlib import Path
from types import SimpleNamespace

from api import live_trace as lt
from api import monitoring as td
from api.app import create_app
from api.routes.chat_metrics import METRIC_FIELDS, copy_trace_metrics, new_metrics_dict
from api.state_sqlite import TRACE_DETAILS_MAX_ROWS, StateSQLite
from fastapi.testclient import TestClient
from llm.assistant import AnswerTrace
from llm.assistant_parts.flags import AssistantFlags

REPO_ROOT = Path(__file__).resolve().parents[2]
CADDYFILE_PATH = REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/Caddyfile"
ADMIN_KEY = "test-admin-key-0123456789abcdef"
ADMIN_HEADERS = {td.MONITORING_KEY_HEADER: ADMIN_KEY}
HASH_IP_RE = re.compile(r"^cli_[0-9a-f]{12}$")


def _contains_raw_ip(text: str, raw_ips: tuple[str, ...]) -> bool:
    for ip in raw_ips:
        if ip in text:
            return True
    return False


def _make_app_client(tmp_path: Path, monkeypatch, *, use_sqlite: bool = True):
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    app = create_app()
    app.state.assistant_flags = AssistantFlags()
    ring = lt.LiveTraceRingBuffer(enabled=True, show_text=True)
    app.state.live_traces = ring
    db = StateSQLite(tmp_path / "state.sqlite3", async_writes=False) if use_sqlite else None
    app.state.state_db = db
    return app, TestClient(app), db


def test_caddyfile_disables_http3_and_defers_headers():
    caddy = CADDYFILE_PATH.read_text(encoding="utf-8")

    # Global options disable HTTP/3 to avoid 425 Too Early & QUIC burst 503
    site_idx = caddy.index("{$HUE_SITE}")
    global_block = caddy[:site_idx]
    assert "servers {" in global_block
    assert "protocols h1 h2" in global_block
    assert "h3" not in global_block

    # Every response-header override block uses `defer` so Caddy replaces FastAPI headers instead of duplicating
    for needle in (
        'X-Content-Type-Options "nosniff"',
        'Permissions-Policy "camera=(), microphone=(), geolocation=()"',
        'Strict-Transport-Security "max-age=31536000; includeSubDomains"',
        'Cache-Control "private, max-age=31536000, immutable"',
        'Cache-Control "private, max-age=86400"',
    ):
        pos = caddy.index(needle)
        block_start = caddy.rfind("header", 0, pos)
        assert block_start != -1, f"Missing header block for {needle}"
        assert "defer" in caddy[block_start:pos], f"Header block for {needle} must use defer"

    # Existing security & streaming invariants remain intact
    assert "handle_errors 401" in caddy
    assert caddy.index("@health path /health") < caddy.index("import /etc/caddy/auth.caddy")
    assert "max_size 12MB" in caddy
    assert "max_size 64KB" in caddy
    assert "flush_interval -1" in caddy
    assert "Content-Security-Policy \"default" not in caddy


def test_trace_entries_hash_client_ip_for_all_inputs():
    ring = lt.LiveTraceRingBuffer(enabled=True, show_text=True)
    raw_cases = ("203.0.113.42", "2001:db8::1", None, "", "   ", "unknown")

    for idx, raw_ip in enumerate(raw_cases):
        metrics = new_metrics_dict(METRIC_FIELDS)
        metrics.update(turn_id=f"c_{idx}", route="tro_ly_hue", outcome="success", status_code=200)
        chat_entry = lt.build_chat_trace_entry(metrics, ring=ring, client_ip=raw_ip)
        img_entry = lt.build_image_trace_entry(
            {"outcome": "ok", "status_code": 200, "ms_tong": 120.0},
            ring=ring,
            client_ip=raw_ip,
        )
        assert HASH_IP_RE.match(chat_entry["client_ip"]), chat_entry["client_ip"]
        assert HASH_IP_RE.match(img_entry["client_ip"]), img_entry["client_ip"]
        assert chat_entry["client_ip"] == ring.hash_ip(raw_ip)
        assert img_entry["client_ip"] == ring.hash_ip(raw_ip)

        if raw_ip and raw_ip.strip() and raw_ip != "unknown":
            assert raw_ip not in chat_entry["client_ip"]
            assert raw_ip not in img_entry["client_ip"]
            # Sanity-check parsed IP literal never appears as a valid IP
            parsed = str(ipaddress.ip_address(raw_ip))
            assert parsed not in chat_entry["client_ip"]

    # Empty/None/"unknown" all map stably to the same hashed "unknown" bucket
    assert ring.hash_ip(None) == ring.hash_ip("") == ring.hash_ip("   ") == ring.hash_ip("unknown")


def test_monitoring_filters_accept_raw_and_hashed_client_ip(tmp_path, monkeypatch):
    ip_a = "198.51.100.10"
    ip_b = "2001:db8:abcd::7"
    for use_sqlite in (True, False):
        sub = tmp_path / ("sql" if use_sqlite else "ram")
        sub.mkdir()
        app, client, db = _make_app_client(sub, monkeypatch, use_sqlite=use_sqlite)
        try:
            for tid, sid, ip in (("t_a1", "s_a", ip_a), ("t_b1", "s_b", ip_b)):
                m = new_metrics_dict(METRIC_FIELDS)
                m.update(turn_id=tid, route="tro_ly_hue", outcome="success", status_code=200, total_ms=250.0)
                lt.record_chat_live_trace(app.state, m, session_id=sid, client_ip=ip, raw_query="Huế")

            hash_a = app.state.live_traces.hash_ip(ip_a)
            hash_b = app.state.live_traces.hash_ip(ip_b)

            # Unfiltered /traces & /sessions never expose raw IPv4/IPv6
            all_traces = client.get("/api/theo_doi/traces", headers=ADMIN_HEADERS)
            all_sessions = client.get("/api/theo_doi/sessions", headers=ADMIN_HEADERS)
            assert all_traces.status_code == 200 and all_sessions.status_code == 200
            assert not _contains_raw_ip(all_traces.text, (ip_a, ip_b))
            assert not _contains_raw_ip(all_sessions.text, (ip_a, ip_b))

            # Filtering /traces by raw IP or cli_... hash returns the same single hashed entry
            for q_val in (ip_a, hash_a):
                r = client.get("/api/theo_doi/traces", params={"client_ip": q_val}, headers=ADMIN_HEADERS)
                assert r.status_code == 200
                items = r.json()["traces"]
                assert [it["turn_id"] for it in items] == ["t_a1"]
                assert items[0]["client_ip"] == hash_a

            # Filtering /sessions by raw IPv6 or cli_... hash returns the same single hashed session
            for q_val in (ip_b, hash_b):
                r = client.get("/api/theo_doi/sessions", params={"client_ip": q_val}, headers=ADMIN_HEADERS)
                assert r.status_code == 200
                items = r.json()["sessions"]
                assert [it["session_id"] for it in items] == ["s_b"]
                assert items[0]["client_ip"] == hash_b
        finally:
            if db is not None:
                db.close()


def test_tokens_reconciled_from_llm_calls_when_top_level_missing_or_partial():
    ring = lt.LiveTraceRingBuffer(enabled=True, show_text=True)

    # Case 1: copy_trace_metrics when trace.generated is None (e.g. sua_lich / ngoai_pham_vi)
    trace_no_gen = AnswerTrace(route="ngoai_pham_vi")
    trace_no_gen.llm_calls = [
        {
            "route": "router",
            "ms": 120.0,
            "usd": 0.00012,
            "input_tokens": 1200,
            "cached_tokens": 800,
            "cache_write_tokens": 0,
            "output_tokens": 45,
            "reasoning_tokens": 10,
        },
        {
            "route": "sua_lich",
            "model": "gpt-6-luna",
            "ms": 340.0,
            "usd": 0.00041,
            "input_tokens": 2300,
            "cached_tokens": 1500,
            "cache_write_tokens": 200,
            "output_tokens": 155,
            "reasoning_tokens": 30,
        },
    ]
    m_no_gen = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(trace_no_gen, m_no_gen)
    assert m_no_gen["input_tokens"] == 3500
    assert m_no_gen["cached_tokens"] == 2300
    assert m_no_gen["cache_write_tokens"] == 200
    assert m_no_gen["output_tokens"] == 200
    assert m_no_gen["reasoning_tokens"] == 40
    assert m_no_gen["model"] == "gpt-6-luna"

    # Case 2: copy_trace_metrics when trace.generated only covers main call (misses router tokens)
    trace_partial = AnswerTrace(route="tro_ly_hue")
    trace_partial.generated = SimpleNamespace(
        model="gpt-6-luna",
        input_tokens=7626,
        output_tokens=210,
        reasoning_tokens=20,
        cache_write_tokens=0,
        cached_tokens=6000,
    )
    trace_partial.llm_calls = [
        {
            "route": "router",
            "ms": 95.0,
            "usd": 0.00007,
            "input_tokens": 1547,
            "cached_tokens": 1000,
            "cache_write_tokens": 0,
            "output_tokens": 35,
            "reasoning_tokens": 5,
        },
        {
            "route": "tro_ly_hue",
            "ms": 620.0,
            "usd": 0.00028,
            "input_tokens": 7626,
            "cached_tokens": 6000,
            "cache_write_tokens": 0,
            "output_tokens": 210,
            "reasoning_tokens": 20,
        },
    ]
    m_partial = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(trace_partial, m_partial)
    assert m_partial["input_tokens"] == 9173
    assert m_partial["cached_tokens"] == 7000
    assert m_partial["output_tokens"] == 245
    assert m_partial["reasoning_tokens"] == 25

    # Case 3: build_chat_trace_entry reconciles directly even when caller passed 0/None top-level tokens
    m_zero = new_metrics_dict(METRIC_FIELDS)
    m_zero.update(
        turn_id="tok_zero_1",
        route="ngoai_pham_vi",
        outcome="out_of_scope",
        status_code=200,
        input_tokens=0,
        cached_tokens=0,
        cache_write_tokens=0,
        output_tokens=0,
        reasoning_tokens=0,
        usd=0.00053,
        llm_calls=trace_no_gen.llm_calls,
    )
    entry = lt.build_chat_trace_entry(m_zero, ring=ring, trace=trace_no_gen)
    assert entry["tokens"] == {
        "input": 3500,
        "cached": 2300,
        "cache_write": 200,
        "output": 200,
        "reasoning": 40,
    }
    expected_saved = lt.estimate_prompt_cache_saved_usd(2300, 200, provider="openai")
    assert entry["saved_usd"] == expected_saved

    # Case 4: build_image_trace_entry reconciles from `calls` when top-level metrics are 0/None
    img_entry = lt.build_image_trace_entry(
        {"outcome": "ok", "status_code": 200, "ms_tong": 500.0, "n_llm_calls": 1, "usd": 0.0003},
        ring=ring,
        calls=[
            {
                "model": "gpt-6-luna",
                "ms": 480.0,
                "input_tokens": 1100,
                "cached_tokens": 600,
                "cache_write_tokens": 100,
                "output_tokens": 80,
                "reasoning_tokens": 12,
                "usd": 0.0003,
            }
        ],
    )
    assert img_entry["tokens"] == {
        "input": 1100,
        "cached": 600,
        "cache_write": 100,
        "output": 80,
        "reasoning": 12,
    }
    assert img_entry["saved_usd"] == lt.estimate_prompt_cache_saved_usd(600, 100, provider="openai")


def test_trace_detail_capacity_is_300_in_sqlite_and_ram(tmp_path):
    assert TRACE_DETAILS_MAX_ROWS == 300
    assert lt.LIVE_TRACE_DETAIL_CAPACITY == 300

    db = StateSQLite(tmp_path / "cap300.sqlite3", async_writes=False)
    ring = lt.LiveTraceRingBuffer(enabled=True, show_text=True)
    try:
        # Must retain > 100 rows (150 rows all present)
        for i in range(150):
            payload = {"trace_id": f"tr_{i:03d}", "available": True}
            db.record_trace_detail(f"tr_{i:03d}", payload)
            ring.record_detail(f"tr_{i:03d}", payload)
        assert db._conn.execute("SELECT COUNT(*) FROM trace_details").fetchone()[0] == 150
        assert db.get_trace_detail("tr_000")["available"] is True
        assert ring.get_detail("tr_000")["available"] is True

        # At 305 rows total, both SQLite and RAM cap strictly at 300 newest rows
        for i in range(150, 305):
            payload = {"trace_id": f"tr_{i:03d}", "available": True}
            db.record_trace_detail(f"tr_{i:03d}", payload)
            ring.record_detail(f"tr_{i:03d}", payload)
        assert db._conn.execute("SELECT COUNT(*) FROM trace_details").fetchone()[0] == 300
        assert db.get_trace_detail("tr_004") is None
        assert db.get_trace_detail("tr_005")["available"] is True
        assert db.get_trace_detail("tr_304")["available"] is True
        assert ring.get_detail("tr_004") is None
        assert ring.get_detail("tr_005")["available"] is True
        assert ring.get_detail("tr_304")["available"] is True
    finally:
        db.close()
