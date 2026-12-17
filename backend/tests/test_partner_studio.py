"""Offline tests (0 USD) for F-01 Lite Partner Studio, Knowledge-Gap Radar, and G2-16 A5 print fix."""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import re
import sqlite3
from collections import OrderedDict
from pathlib import Path
from types import SimpleNamespace

import pytest
from api import monitoring as td
from api import partner_store as ps
from api.app import create_app
from api.conversations import ConversationStore
from api.feedback import FEEDBACK_LOG_PATH_ENV
from api.state_sqlite import STATE_DB_PATH_ENV, StateSQLite
from core.settings_loader import load_settings
from fastapi.testclient import TestClient
from llm.assistant import AssistantFlags

REPO_ROOT = Path(__file__).resolve().parents[2]
ADMIN_KEY = "khoa-quan-tri-test-f01-studio-0123"
ADMIN_HEADERS = {td.MONITORING_KEY_HEADER: ADMIN_KEY}
SAMPLE_HOMESTAY_MA = "d058ba95-3ef4-436b-b099-36bbf3f4cde7"
SAMPLE_HOTEL_MA = "116"


@pytest.fixture(scope="module")
def full_flags() -> AssistantFlags:
    return AssistantFlags.from_settings(load_settings(validate_private_paths=False))


@pytest.fixture(autouse=True)
def _reset_lockouts_and_env(monkeypatch):
    monkeypatch.setattr(td, "_failed_attempts", OrderedDict())
    ps.partner_token_attempts.clear()
    monkeypatch.delenv(STATE_DB_PATH_ENV, raising=False)
    monkeypatch.delenv(FEEDBACK_LOG_PATH_ENV, raising=False)
    yield
    ps.partner_token_attempts.clear()


def _make_client(flags, *, state_db=None, kham_pha=None, conversations=None):
    app = create_app()
    app.state.assistant_flags = flags
    app.state.state_db = state_db
    app.state.kham_pha = kham_pha
    app.state.conversations = conversations
    return app, TestClient(app)


def test_admin_studio_routes_fail_closed_and_reject_wrong_or_query_key(full_flags, monkeypatch, caplog):
    _, client = _make_client(full_flags)
    routes = (
        ("GET", "/api/theo_doi/llm_turns"),
        ("GET", "/api/theo_doi/knowledge_gaps"),
        ("GET", "/api/theo_doi/knowledge_gaps/de_xuat.md"),
        ("GET", "/api/theo_doi/qr_scans"),
        ("POST", f"/api/theo_doi/partners/{SAMPLE_HOMESTAY_MA}/token"),
        ("POST", f"/api/theo_doi/partners/{SAMPLE_HOMESTAY_MA}/revoke"),
    )
    for bad_env in (None, "", "ngan-15-ky-tu!!"):
        if bad_env is None:
            monkeypatch.delenv(td.MONITORING_KEY_ENV, raising=False)
        else:
            monkeypatch.setenv(td.MONITORING_KEY_ENV, bad_env)
        for method, path in routes:
            resp = client.request(method, path, headers=ADMIN_HEADERS)
            assert resp.status_code in (403, 503), (bad_env, method, path, resp.status_code)
            assert resp.headers.get("cache-control") == "no-store"

    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    for method, path in routes:
        td._failed_attempts.clear()
        assert client.request(method, f"{path}?khoa={ADMIN_KEY}").status_code == 403
    caplog.clear()
    with caplog.at_level(logging.DEBUG):
        for method, path in routes:
            td._failed_attempts.clear()
            assert client.request(method, path).status_code == 403
            assert client.request(method, path, headers={td.MONITORING_KEY_HEADER: ADMIN_KEY + "z"}).status_code == 403
            assert client.request(method, path, headers=ADMIN_HEADERS).status_code != 403
    assert ADMIN_KEY not in caplog.text


def test_llm_turns_endpoint_reads_sqlite_clamps_days_and_fails_open(full_flags, tmp_path, monkeypatch):
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    _, no_db_client = _make_client(full_flags, state_db=None)
    off = no_db_client.get("/api/theo_doi/llm_turns?days=999", headers=ADMIN_HEADERS)
    assert off.status_code == 200
    assert off.headers.get("cache-control") == "no-store"
    off_body = off.json()
    assert off_body["state_db_bat"] is False
    assert off_body["so_ngay"] == 90
    assert off_body["ngay"] == [] and off_body["tong"]["luot"] == 0

    assert no_db_client.get("/api/theo_doi/llm_turns?days=0", headers=ADMIN_HEADERS).json()["so_ngay"] == 1
    assert no_db_client.get("/api/theo_doi/llm_turns?days=-12", headers=ADMIN_HEADERS).json()["so_ngay"] == 1

    db = StateSQLite(tmp_path / "state.sqlite3", async_writes=True)
    try:
        db.record_llm_turn({
            "turn_id": "secret-turn-id-1234",
            "ts_utc": "2026-12-16T08:00:00.000Z",
            "route": "tro_ly_hue",
            "outcome": "success",
            "status_code": 200,
            "total_ms": 1200.0,
            "first_text_ms": 300.0,
            "usd": 0.0015,
            "gen_ai_usage_input_tokens": 1000,
            "gen_ai_usage_output_tokens": 200,
            "gen_ai_usage_cached_tokens": 800,
            "n_llm_calls": 2,
            "has_web_section": False,
            "git_sha": "abc12345",
        })
        db.record_llm_turn({
            "turn_id": "secret-turn-id-5678",
            "ts_utc": "2026-12-17T09:00:00.000Z",
            "route": "tra_web",
            "outcome": "generation_failed",
            "status_code": 502,
            "total_ms": 500.0,
            "usd": 0.0005,
            "gen_ai_usage_input_tokens": 500,
            "gen_ai_usage_output_tokens": 0,
            "gen_ai_usage_cached_tokens": 0,
            "n_llm_calls": 1,
            "has_web_section": True,
            "git_sha": "def67890",
        })
        assert db.flush(timeout=2.0) is True
        _, client = _make_client(full_flags, state_db=db)
        resp = client.get("/api/theo_doi/llm_turns?days=1", headers=ADMIN_HEADERS)
        assert resp.status_code == 200
        body = resp.json()
        assert body["state_db_bat"] is True
        assert body["so_ngay"] == 1
        assert [row["ngay"] for row in body["ngay"]] == ["2026-12-17"]
        assert body["tong"]["loi"] == 1 and body["tong"]["web"] == 1

        week = client.get("/api/theo_doi/llm_turns?days=7", headers=ADMIN_HEADERS)
        assert week.status_code == 200
        assert "secret-turn-id" not in week.text
        w_body = week.json()
        assert w_body["tong"]["luot"] == 2 and w_body["tong"]["cached_tokens"] == 800
    finally:
        db.close()

    class BrokenTurnsDB:
        def summarize_llm_turns(self, limit_days: int = 7):
            raise RuntimeError("boom")

    _, broken = _make_client(full_flags, state_db=BrokenTurnsDB())
    err_body = broken.get("/api/theo_doi/llm_turns", headers=ADMIN_HEADERS).json()
    assert err_body["loi_doc"] is True and err_body["ngay"] == []


def test_knowledge_gaps_zero_pii_and_markdown_injection_guard(full_flags, tmp_path, monkeypatch):
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    log_file = tmp_path / "feedback_events.jsonl"
    events = [
        json.dumps({
            "event": "chat_feedback",
            "timestamp": "2026-12-16T10:00:00Z",
            "turn_id": "SENSITIVE_TURN_1",
            "route": "tro_ly_hue",
            "outcome": "success",
            "rating": "up",
            "ip": "203.0.113.77",
            "cookie": "secret-cookie-val",
            "query": "câu hỏi riêng tư của du khách",
        }, ensure_ascii=False),
        json.dumps({
            "event": "chat_feedback",
            "timestamp": "2026-12-17T08:00:00Z",
            "turn_id": "SENSITIVE_TURN_2",
            "route": "=HYPERLINK(\"http://evil\")",
            "outcome": "refusal_no_sources",
            "ly_do": "+cmd|' /C calc'!A0",
            "rating": "down",
            "question": "không được lộ",
        }, ensure_ascii=False),
        json.dumps({
            "event": "chat_bao_sai",
            "timestamp": "2026-12-17T09:00:00Z",
            "bai_id": "heritages/dai_noi.md",
            "user_agent": "SecretAgent/1.0",
        }, ensure_ascii=False),
        json.dumps({
            "event": "chat_bao_sai",
            "timestamp": "2026-12-17T10:00:00Z",
            "bai_id": "heritages/dai_noi.md",
        }, ensure_ascii=False),
        json.dumps({
            "event": "chat_bao_sai",
            "timestamp": "2026-12-17T11:00:00Z",
            "bai_id": "@SUM(1,2) | [click](javascript:alert(1)) <script>alert(1)</script>",
            "ly_do": "-2+3",
        }, ensure_ascii=False),
        json.dumps({"event": "chat_bao_sai", "bai_id": "evaluation/sealed_test.md"}),
        json.dumps({"event": "chat_bao_sai", "bai_id": "../etc/passwd"}),
        json.dumps({"event": "chat_feedback", "rating": "maybe"}),
        json.dumps({"event": "unknown_event"}),
        "{not-json",
        '{"event":"chat_bao_sai","bai_id":"' + ("x" * (td.MAX_FEEDBACK_LINE_CHARS + 10)) + '"}',
    ]
    log_file.write_text("\n".join(events) + "\n", encoding="utf-8")
    monkeypatch.setenv(FEEDBACK_LOG_PATH_ENV, str(log_file))

    kham_pha = {"heritages/dai_noi.md": {"tieu_de": "Đại Nội Huế"}}
    _, client = _make_client(full_flags, kham_pha=kham_pha)

    resp = client.get("/api/theo_doi/knowledge_gaps", headers=ADMIN_HEADERS)
    assert resp.status_code == 200
    assert resp.headers.get("cache-control") == "no-store"
    body = resp.json()
    assert body["chi_doc"] is True and body["nguon_bat"] is True
    assert body["tong_su_kien"] == 5
    assert body["phan_hoi_tot"] == 1 and body["phan_hoi_xau"] == 1 and body["tong_bao_sai"] == 3
    assert body["bo_dong_hong"] == 6
    assert body["bai_bao_sai"][0]["bai_id"] == "heritages/dai_noi.md"
    assert body["bai_bao_sai"][0]["tieu_de"] == "Đại Nội Huế"
    assert body["bai_bao_sai"][0]["so_lan"] == 2

    for forbidden in (
        "SENSITIVE_TURN",
        "203.0.113.77",
        "secret-cookie-val",
        "câu hỏi riêng tư",
        "không được lộ",
        "SecretAgent",
        "sealed_test",
        "etc/passwd",
        str(tmp_path),
    ):
        assert forbidden not in resp.text

    md_resp = client.get("/api/theo_doi/knowledge_gaps/de_xuat.md", headers=ADMIN_HEADERS)
    assert md_resp.status_code == 200
    assert md_resp.headers["content-disposition"] == 'attachment; filename="DE_XUAT.md"'
    assert md_resp.headers["content-type"].startswith("text/markdown")
    assert md_resp.headers["cache-control"] == "no-store"
    assert md_resp.headers["x-content-type-options"] == "nosniff"
    md = md_resp.text
    for forbidden in ("SENSITIVE_TURN", "203.0.113.77", "sealed_test", str(tmp_path), "<script>", "javascript:"):
        assert forbidden.lower() not in md.lower()
    assert "[click](" not in md
    assert "&#" not in md and "&lt;script&gt;" in md

    # Every Markdown data table cell must start safely (no leading formula trigger =, +, -, @).
    for line in md.splitlines():
        if line.startswith("| ") and not line.startswith("| ---"):
            cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line)[1:-1]]
            for cell in cells:
                assert not cell.startswith(("=", "+", "-", "@")), f"Unsafe formula cell: {cell!r}"

    # Purely read-only: no DE_XUAT.md written to disk.
    assert not (tmp_path / "DE_XUAT.md").exists()
    assert not (REPO_ROOT / "DE_XUAT.md").exists()

    monkeypatch.setenv(FEEDBACK_LOG_PATH_ENV, "off")
    off = client.get("/api/theo_doi/knowledge_gaps", headers=ADMIN_HEADERS).json()
    assert off["nguon_bat"] is False and off["tong_su_kien"] == 0


def test_partner_token_lifecycle_sanitization_and_wal_coexistence(full_flags, tmp_path, monkeypatch, caplog):
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    db_file = tmp_path / "hue_state.sqlite3"
    conv_store = ConversationStore(len)
    cid = conv_store.ensure(None)
    db = StateSQLite(db_file, async_writes=True)
    try:
        db.increment_qr_scan(SAMPLE_HOMESTAY_MA, "2026-12-17")
        db.increment_qr_scan("ma-cu-ngoai-danh-muc", "2026-12-16")
        assert db.flush(timeout=2.0) is True
        _, client = _make_client(full_flags, state_db=db, conversations=conv_store)

        # Reject unknown / traversal / uppercase ma without reflection.
        for bad_ma in ("khong-co", "../etc", "116-x", "CHO-O-135"):
            r_tok = client.post(f"/api/theo_doi/partners/{bad_ma}/token", headers=ADMIN_HEADERS)
            r_rev = client.post(f"/api/theo_doi/partners/{bad_ma}/revoke", headers=ADMIN_HEADERS)
            r_upd = client.post(f"/api/cam_nang/{bad_ma}/loi_chao", json={"loi_chao": "Hi"})
            assert r_tok.status_code == 404 and "khong-co" not in r_tok.text
            assert r_rev.status_code == 404
            assert r_upd.status_code == 404

        # Revoking before issuance -> 404; unauthenticated update must NOT create partner_configs table.
        unauth = client.post(
            f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao",
            headers={ps.PARTNER_TOKEN_HEADER: "fake-token"},
            json={"loi_chao": "Hello"},
        )
        assert unauth.status_code == 401
        tbl_check = sqlite3.connect(str(db_file))
        try:
            exists = tbl_check.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='partner_configs'"
            ).fetchone()
            assert exists is None
        finally:
            tbl_check.close()

        rev_early = client.post(f"/api/theo_doi/partners/{SAMPLE_HOMESTAY_MA}/revoke", headers=ADMIN_HEADERS)
        assert rev_early.status_code == 404

        # Issue one-time token and verify only SHA-256 hash is stored (never plaintext in DB or logs).
        with caplog.at_level(logging.DEBUG):
            issued_resp = client.post(f"/api/theo_doi/partners/{SAMPLE_HOMESTAY_MA}/token", headers=ADMIN_HEADERS)
        assert issued_resp.status_code == 200
        assert issued_resp.headers.get("cache-control") == "no-store"
        issued = issued_resp.json()
        token1 = issued["token"]
        assert len(token1) >= 24 and "token_hash" not in issued and issued["revoked"] is False
        assert token1 not in caplog.text

        raw_db = db_file.read_bytes()
        assert token1.encode("utf-8") not in raw_db
        inspect = sqlite3.connect(str(db_file))
        try:
            cols = [row[1] for row in inspect.execute("PRAGMA table_info(partner_configs)").fetchall()]
            assert cols == ["ma", "token_hash", "loi_chao", "updated_at", "revoked"]
            mode = inspect.execute("PRAGMA journal_mode;").fetchone()[0].lower()
            assert mode == "wal"
            stored_hash = inspect.execute(
                "SELECT token_hash FROM partner_configs WHERE ma = ?", (SAMPLE_HOMESTAY_MA,)
            ).fetchone()[0]
            assert stored_hash == hashlib.sha256(token1.encode("utf-8")).hexdigest()
        finally:
            inspect.close()

        # Token scoped strictly to its own `ma`.
        cross = client.post(
            f"/api/cam_nang/{SAMPLE_HOTEL_MA}/loi_chao",
            headers={ps.PARTNER_TOKEN_HEADER: token1},
            json={"loi_chao": "Trái phép"},
        )
        assert cross.status_code == 401

        # Auth-first: wrong token + oversized greeting still returns 401 (not 422).
        wrong_long = client.post(
            f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao",
            headers={ps.PARTNER_TOKEN_HEADER: "wrong"},
            json={"loi_chao": "a" * 241},
        )
        assert wrong_long.status_code == 401

        # Update using X-Partner-Token alongside Basic auth header (Caddy compatibility), with XSS payload.
        basic = base64.b64encode(b"user:pass").decode("ascii")
        dirty = (
            "<script>alert(1)</script><style>body{}</style>  "
            "Chào\u200b\u202e\x00 <b>mừng</b> <img src=x "
            "jjavascript:avascript:alert(1) java\tscript:ok đến Huế!  "
        )
        caplog.clear()
        with caplog.at_level(logging.DEBUG):
            upd = client.post(
                f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao",
                headers={"Authorization": f"Basic {basic}", ps.PARTNER_TOKEN_HEADER: token1},
                json={"loi_chao": dirty},
            )
        assert upd.status_code == 200
        cleaned = upd.json()["loi_chao"]
        for bad in ("<", ">", "script", "javascript:", "\u200b", "\u202e", "\x00"):
            assert bad not in cleaned.lower()
        assert "Chào mừng" in cleaned and "đến Huế!" in cleaned
        assert token1 not in caplog.text and "đến Huế!" not in caplog.text

        # GET /api/cam_nang/{ma} returns greeting and never touches ConversationStore.
        guide = client.get(f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}").json()
        assert guide["loi_chao_doi_tac"] == cleaned
        assert tuple(conv_store.history(cid)) == ()

        # Length boundary: 240 ok, 241 -> 422.
        assert client.post(
            f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao",
            headers={"Authorization": f"Bearer {token1}"},
            json={"loi_chao": "a" * 241},
        ).status_code == 422
        assert client.post(
            f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao",
            headers={"Authorization": f"Bearer {token1}"},
            json={"loi_chao": "a" * 240},
        ).status_code == 200

        # QR scans endpoint joins names and never exposes token_hash or greeting plaintext.
        qr = client.get("/api/theo_doi/qr_scans?days=30", headers=ADMIN_HEADERS)
        assert qr.status_code == 200
        qr_body = qr.json()
        assert qr_body["state_db_bat"] is True
        assert qr_body["tong_luot"] == 2 and qr_body["so_co_so_co_token"] == 1
        assert len(qr_body["doi_tac"]) == 176
        assert stored_hash not in qr.text and token1 not in qr.text and ("a" * 240) not in qr.text
        unknown_row = next(r for r in qr_body["chi_tiet"] if r["ma"] == "ma-cu-ngoai-danh-muc")
        assert unknown_row["ten"] is None
        partner_row = next(p for p in qr_body["doi_tac"] if p["ma"] == SAMPLE_HOMESTAY_MA)
        assert partner_row["co_token"] is True
        assert partner_row["revoked"] is False and partner_row["co_loi_chao"] is True

        # Rotate token while active: preserves greeting, invalidates old token.
        rot_resp = client.post(f"/api/theo_doi/partners/{SAMPLE_HOMESTAY_MA}/token", headers=ADMIN_HEADERS)
        token2 = rot_resp.json()["token"]
        assert token2 != token1
        assert client.post(
            f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao",
            headers={ps.PARTNER_TOKEN_HEADER: token1},
            json={"loi_chao": "old"},
        ).status_code == 401
        assert client.get(f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}").json()["loi_chao_doi_tac"] == "a" * 240

        # Empty greeting clears it cleanly.
        assert client.post(
            f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao",
            headers={ps.PARTNER_TOKEN_HEADER: token2},
            json={"loi_chao": "   "},
        ).status_code == 200
        assert client.get(f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}").json()["loi_chao_doi_tac"] is None

        # Set greeting again then revoke: hides greeting, rejects token2, re-issue resets greeting.
        assert client.post(
            f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao",
            headers={ps.PARTNER_TOKEN_HEADER: token2},
            json={"loi_chao": "Xin chào"},
        ).status_code == 200
        rev = client.post(f"/api/theo_doi/partners/{SAMPLE_HOMESTAY_MA}/revoke", headers=ADMIN_HEADERS)
        assert rev.status_code == 200 and rev.json()["revoked"] is True
        assert client.get(f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}").json()["loi_chao_doi_tac"] is None
        assert client.post(
            f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao",
            headers={ps.PARTNER_TOKEN_HEADER: token2},
            json={"loi_chao": "sau thu hồi"},
        ).status_code == 401
        _ = client.post(f"/api/theo_doi/partners/{SAMPLE_HOMESTAY_MA}/token", headers=ADMIN_HEADERS).json()["token"]
        assert client.get(f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}").json()["loi_chao_doi_tac"] is None
    finally:
        db.close()
    assert db.flush(timeout=1.0) is True


def test_partner_endpoints_when_db_disabled_or_corrupt_and_lockout_isolated(full_flags, tmp_path, monkeypatch):
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    _, no_db = _make_client(full_flags, state_db=None)
    assert no_db.post(f"/api/theo_doi/partners/{SAMPLE_HOTEL_MA}/token", headers=ADMIN_HEADERS).status_code == 503
    assert no_db.post(f"/api/theo_doi/partners/{SAMPLE_HOTEL_MA}/revoke", headers=ADMIN_HEADERS).status_code == 503
    assert no_db.get(f"/api/cam_nang/{SAMPLE_HOTEL_MA}").json()["loi_chao_doi_tac"] is None

    for _ in range(ps.MAX_WRONG_PARTNER_ATTEMPTS):
        r = no_db.post(
            f"/api/cam_nang/{SAMPLE_HOTEL_MA}/loi_chao",
            headers={ps.PARTNER_TOKEN_HEADER: "bad"},
            json={"loi_chao": "x"},
        )
        assert r.status_code == 401
    locked = no_db.post(
        f"/api/cam_nang/{SAMPLE_HOTEL_MA}/loi_chao",
        headers={ps.PARTNER_TOKEN_HEADER: "bad"},
        json={"loi_chao": "x"},
    )
    assert locked.status_code == 429 and int(locked.headers["retry-after"]) >= 1
    # Admin monitoring lockout remains unaffected by partner token failures.
    assert no_db.get("/api/theo_doi/llm_turns", headers=ADMIN_HEADERS).status_code == 200

    # Env-var fallback when app.state.state_db is None and HUE_STATE_DB_PATH is set.
    ps.partner_token_attempts.clear()
    env_db = tmp_path / "env_state.sqlite3"
    monkeypatch.setenv(STATE_DB_PATH_ENV, str(env_db))
    _, env_client = _make_client(full_flags, state_db=None)
    env_tok = env_client.post(f"/api/theo_doi/partners/{SAMPLE_HOTEL_MA}/token", headers=ADMIN_HEADERS)
    assert env_tok.status_code == 200 and env_db.is_file()
    tok = env_tok.json()["token"]
    assert env_client.post(
        f"/api/cam_nang/{SAMPLE_HOTEL_MA}/loi_chao",
        headers={"Authorization": f"Bearer {tok}"},
        json={"loi_chao": "Xin chào từ env DB"},
    ).status_code == 200
    assert env_client.get(f"/api/cam_nang/{SAMPLE_HOTEL_MA}").json()["loi_chao_doi_tac"] == "Xin chào từ env DB"
    monkeypatch.delenv(STATE_DB_PATH_ENV, raising=False)

    # Corrupt SQLite file fails open on GET /api/cam_nang/{ma} and fails closed on POST /loi_chao.
    corrupt = tmp_path / "corrupt.sqlite3"
    corrupt.write_bytes(b"not-a-sqlite-database")
    _, corrupt_client = _make_client(full_flags, state_db=SimpleNamespace(path=corrupt))
    assert corrupt_client.get(f"/api/cam_nang/{SAMPLE_HOTEL_MA}").json()["loi_chao_doi_tac"] is None
    assert corrupt_client.post(
        f"/api/cam_nang/{SAMPLE_HOTEL_MA}/loi_chao",
        headers={ps.PARTNER_TOKEN_HEADER: "any"},
        json={"loi_chao": "x"},
    ).status_code in (401, 503)


def test_static_guards_g1_v5_g2_16_and_rag_isolation():
    banned = re.compile(r"duckdb|umami|postgres", re.IGNORECASE)
    for rel in ("backend/api/partner_store.py", "backend/api/monitoring.py", "backend/api/routes/portal.py"):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert not banned.search(text), rel
        assert "knowledge-base-hue" not in text or ".open(" not in text.split("knowledge-base-hue")[0][-40:]

    # Strict RAG isolation: backend/llm and conversations never reference partner_store or loi_chao_doi_tac.
    for path in list((REPO_ROOT / "backend/llm").rglob("*.py")) + [REPO_ROOT / "backend/api/conversations.py"]:
        src = path.read_text(encoding="utf-8")
        assert "partner_store" not in src and "loi_chao_doi_tac" not in src and "partner_configs" not in src, path

    # G2-16: A5 standee print background and light color-scheme.
    cam_css = (REPO_ROOT / "frontend/src/cam_nang.css").read_text(encoding="utf-8")
    page_block = cam_css[cam_css.index("@page cn-standee-a5") :]
    page_block = page_block[: page_block.index("}")]
    assert "background: #FAF8F4;" in page_block
    print_block = cam_css[cam_css.index("@media print") :]
    assert "color-scheme: light;" in print_block
    assert "background: #FAF8F4" in print_block
    assert "data:" not in cam_css.lower()

    # Frontend XSS / storage / CSP checks.
    studio_files = [
        REPO_ROOT / "frontend/src/TheoDoi.jsx",
        REPO_ROOT / "frontend/src/CamNangLuuTru.jsx",
        *sorted((REPO_ROOT / "frontend/src/components/studio").rglob("*")),
    ]
    for path in studio_files:
        if not path.is_file():
            continue
        src = path.read_text(encoding="utf-8")
        assert "dangerouslySetInnerHTML" not in src, path
        assert "localStorage" not in src and "sessionStorage" not in src, path
        if path.suffix == ".css":
            assert "data:" not in src.lower(), path


def test_g1_1_auth_and_guards_run_before_body_or_query_validation(full_flags, tmp_path, monkeypatch):
    """G1-1: `404`/`429`/`401`/`403`/`503` must fire before `422`/`413` on malformed body or `?days=abc`."""
    db = StateSQLite(tmp_path / "g1_1.sqlite3")
    try:
        _, client = _make_client(full_flags, state_db=db)
        bad_payloads = (
            {"content": b"{not-json", "headers": {"Content-Type": "application/json"}},
            {"json": {}},
            {"json": {"loi_chao": "ok", "extra": 1}},
            {"json": {"loi_chao": "a" * 1001}},
            {"content": b"x" * 9000, "headers": {"Content-Type": "application/json"}},
        )

        # Monitoring routes: unconfigured -> 503, missing/wrong key -> 403, valid key -> 422 (all with no-store).
        monkeypatch.delenv(td.MONITORING_KEY_ENV, raising=False)
        for path in (
            "/api/theo_doi/llm_turns?days=abc",
            "/api/theo_doi/qr_scans?days=abc",
            "/api/theo_doi/qr_scans?days=",
        ):
            r = client.get(path)
            assert r.status_code == 503 and r.headers.get("cache-control") == "no-store", (path, r.status_code)

        monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
        for path in ("/api/theo_doi/llm_turns?days=abc", "/api/theo_doi/qr_scans?days=abc"):
            td._failed_attempts.clear()
            r_no_key = client.get(path)
            r_bad_key = client.get(path, headers={td.MONITORING_KEY_HEADER: ADMIN_KEY + "x"})
            r_ok_key = client.get(path, headers=ADMIN_HEADERS)
            assert r_no_key.status_code == 403 and r_no_key.headers.get("cache-control") == "no-store"
            assert r_bad_key.status_code == 403 and r_bad_key.headers.get("cache-control") == "no-store"
            assert r_ok_key.status_code == 422 and r_ok_key.headers.get("cache-control") == "no-store"

        # 5 wrong-key `?days=abc` requests trigger 429 before 422 even with valid key.
        td._failed_attempts.clear()
        for _ in range(td.MAX_WRONG_KEY_ATTEMPTS):
            assert client.get("/api/theo_doi/llm_turns?days=abc").status_code == 403
        r_lock = client.get("/api/theo_doi/llm_turns?days=abc", headers=ADMIN_HEADERS)
        assert r_lock.status_code == 429 and r_lock.headers.get("cache-control") == "no-store"

        # Partner route: unknown `ma` -> 404 before 422/413; missing/wrong token -> 401 before 422/413.
        for kwargs in bad_payloads:
            ps.partner_token_attempts.clear()
            r_404 = client.post("/api/cam_nang/khong-ton-tai/loi_chao", **kwargs)
            assert r_404.status_code == 404 and r_404.headers.get("cache-control") == "no-store"
            r_no_tok = client.post(f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao", **kwargs)
            assert r_no_tok.status_code == 401 and r_no_tok.headers.get("cache-control") == "no-store"
            hdrs = {**kwargs.get("headers", {}), ps.PARTNER_TOKEN_HEADER: "wrong-token"}
            r_bad_tok = client.post(
                f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao",
                **{k: v for k, v in kwargs.items() if k != "headers"},
                headers=hdrs,
            )
            assert r_bad_tok.status_code == 401 and r_bad_tok.headers.get("cache-control") == "no-store"

        # Issue valid token: valid auth returns 422 for malformed/extra/>1000 and 413 for >8192 bytes (all no-store).
        td._failed_attempts.clear()
        token = client.post(f"/api/theo_doi/partners/{SAMPLE_HOMESTAY_MA}/token", headers=ADMIN_HEADERS).json()["token"]
        ps.partner_token_attempts.clear()
        for kwargs, expected in zip(bad_payloads, (422, 422, 422, 422, 413), strict=True):
            hdrs = {**kwargs.get("headers", {}), ps.PARTNER_TOKEN_HEADER: token}
            r = client.post(
                f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao",
                **{k: v for k, v in kwargs.items() if k != "headers"},
                headers=hdrs,
            )
            assert r.status_code == expected and r.headers.get("cache-control") == "no-store", (expected, r.status_code)

        # Locked-out IP gets 429 before 422/413 even with malformed body.
        for _ in range(ps.MAX_WRONG_PARTNER_ATTEMPTS):
            client.post(f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao", content=b"{bad")
        r_429 = client.post(f"/api/cam_nang/{SAMPLE_HOMESTAY_MA}/loi_chao", content=b"{bad")
        assert r_429.status_code == 429 and r_429.headers.get("cache-control") == "no-store"
    finally:
        db.close()
