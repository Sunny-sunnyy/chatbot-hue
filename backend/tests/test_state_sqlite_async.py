"""Offline tests ($0 USD) for B-02 async SQLite WAL single-writer and A4b `llm_turns` OTel schema."""
from __future__ import annotations

import asyncio
import json
import logging
import sqlite3
import threading
import time
from pathlib import Path

import pytest
from api.conversations import Conversation
from api.routes.chat_metrics import (
    GIT_SHA,
    STREAM_METRIC_FIELDS,
    llm_turn_payload_from_metrics,
    log_chat_metrics,
    new_metrics_dict,
)
from api.state_sqlite import (
    LLM_TURN_COLUMNS,
    STATE_DB_ASYNC_WRITES_ENV,
    StateSQLite,
    open_state_db,
)


def _conv(label: str, *, expires_at: float = 1000.0) -> Conversation:
    return Conversation(turns=[(f"Q-{label}", f"A-{label}")], expires_at=expires_at)


def test_async_flag_defaults_off_and_respects_env_and_override(tmp_path, monkeypatch):
    db_file = tmp_path / "state.sqlite3"
    monkeypatch.delenv(STATE_DB_ASYNC_WRITES_ENV, raising=False)

    db_default = StateSQLite(db_file)
    try:
        assert db_default.async_writes is False
        assert db_default.flush(timeout=1.0) is True
    finally:
        db_default.close()

    for truthy in ("1", "true", "YES", " True "):
        monkeypatch.setenv(STATE_DB_ASYNC_WRITES_ENV, truthy)
        db = open_state_db(db_file)
        assert db is not None and db.async_writes is True
        db.close()

    for falsy in ("", "0", "false", "no"):
        monkeypatch.setenv(STATE_DB_ASYNC_WRITES_ENV, falsy)
        db = open_state_db(db_file)
        assert db is not None and db.async_writes is False
        db.close()

    monkeypatch.setenv(STATE_DB_ASYNC_WRITES_ENV, "0")
    db_override = open_state_db(db_file, async_writes=True)
    assert db_override is not None and db_override.async_writes is True
    db_override.close()


def test_async_coalesces_conversations_and_sums_qr_while_preserving_order(tmp_path, monkeypatch):
    db_file = tmp_path / "coalesce.sqlite3"
    db = StateSQLite(db_file, async_writes=True, batch_window_s=0.05)
    applied_conv_counts: list[int] = []
    orig_apply = db._apply_batch_locked

    def _spy_apply(conv_ops, topic_ops, qr_deltas, llm_turns):
        if "c_hot" in conv_ops:
            applied_conv_counts.append(len(conv_ops))
        return orig_apply(conv_ops, topic_ops, qr_deltas, llm_turns)

    monkeypatch.setattr(db, "_apply_batch_locked", _spy_apply)
    try:
        # Seed `c_revive` so we verify delete -> upsert within one batch restores it cleanly.
        db.upsert_conversation("c_revive", _conv("old"), mono_now=0.0, wall_now=100.0)
        assert db.flush(timeout=2.0) is True

        # Snapshot isolation: mutate `c_snap` immediately after enqueueing.
        c_snap = _conv("before")
        db.upsert_conversation("c_snap", c_snap, mono_now=0.0, wall_now=200.0)
        c_snap.turns.append(("Q-mutated", "A-mutated"))

        # 10 rapid upserts for `c_hot` must coalesce to the latest version in the batch.
        for i in range(10):
            db.upsert_conversation("c_hot", _conv(f"v{i}"), mono_now=0.0, wall_now=200.0 + i)

        # Interleaved upsert -> delete and delete -> upsert in the same batch.
        db.upsert_conversation("c_drop", _conv("v1"), mono_now=0.0, wall_now=210.0)
        db.delete_conversations(["c_drop"])
        db.delete_conversation("c_revive")
        db.upsert_conversation("c_revive", _conv("new"), mono_now=0.0, wall_now=211.0)

        # QR scans must sum per (ma, ngay) inside the batch and across batches.
        for _ in range(7):
            db.increment_qr_scan("116", "2026-12-17")
        for _ in range(3):
            db.increment_qr_scan("cho-o-135", "2026-12-17")

        # Partial topic_profile updates must stay ordered for COALESCE merge.
        db.save_topic_profile("lang_tam", "sha1", [b"event: x\n\n"], None, wall_now=220.0)
        db.save_topic_profile("lang_tam", "sha1", None, {"ok": True}, wall_now=221.0)

        # All llm_turns rows are preserved (never coalesced even with identical route and null turn_id).
        for i in range(4):
            db.record_llm_turn({"route": "tro_ly_hue", "outcome": "success", "total_ms": 100 + i})

        assert db.flush(timeout=2.0) is True
        assert db.dropped_writes == 0
        # `c_hot` appeared in at most 1 batch; 10 upserts coalesced into 1 entry in `conv_ops`.
        assert len(applied_conv_counts) == 1

        # Second batch increments existing QR row without losing prior count.
        db.increment_qr_scan("116", "2026-12-17")
        db.increment_qr_scan("116", "2026-12-17")
        assert db.flush(timeout=2.0) is True

        restored = dict(db.load_conversations(mono_now=0.0, wall_now=200.0))
        assert restored["c_snap"].turns == [("Q-before", "A-before")]
        assert restored["c_hot"].turns == [("Q-v9", "A-v9")]
        assert "c_drop" not in restored
        assert restored["c_revive"].turns == [("Q-new", "A-new")]

        assert db.list_qr_scans(ma="116") == [{"ma": "116", "ngay": "2026-12-17", "luot": 9}]
        assert db.list_qr_scans(ma="cho-o-135") == [{"ma": "cho-o-135", "ngay": "2026-12-17", "luot": 3}]

        events, docs = db.load_topic_profiles("sha1")
        assert events == {"lang_tam": [b"event: x\n\n"]}
        assert docs == {"lang_tam": {"ok": True}}

        summary = db.summarize_llm_turns(limit_days=7)
        assert summary["tong"]["luot"] == 4
    finally:
        db.close()


def test_async_queue_full_drops_fail_open_without_blocking(tmp_path, monkeypatch):
    db_file = tmp_path / "full.sqlite3"
    db = StateSQLite(db_file, async_writes=True, queue_maxsize=4, batch_window_s=0.01)
    entered = threading.Event()
    release = threading.Event()
    orig_flush = db._flush_batch

    def _blocked_flush(batch):
        entered.set()
        release.wait()
        return orig_flush(batch)

    monkeypatch.setattr(db, "_flush_batch", _blocked_flush)
    try:
        db.increment_qr_scan("116", "2026-12-17")
        assert entered.wait(timeout=2.0) is True

        # While writer is paused in `_flush_batch`, queue holds 4 items; extras drop immediately.
        started = time.perf_counter()
        for _ in range(10):
            db.increment_qr_scan("116", "2026-12-17")
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        assert elapsed_ms < 50.0
        assert db.dropped_writes == 6
    finally:
        release.set()

    try:
        assert db.flush(timeout=2.0) is True
        assert db.list_qr_scans(ma="116") == [{"ma": "116", "ngay": "2026-12-17", "luot": 5}]
    finally:
        db.close()


def test_async_batch_error_rolls_back_and_recovers(tmp_path, monkeypatch, caplog):
    db_file = tmp_path / "rollback.sqlite3"
    db = StateSQLite(db_file, async_writes=True, batch_window_s=0.01)
    orig_commit = db._commit_locked
    fail_once = {"flag": True}

    def _flaky_commit():
        if fail_once["flag"]:
            fail_once["flag"] = False
            raise sqlite3.OperationalError("simulated disk busy")
        return orig_commit()

    monkeypatch.setattr(db, "_commit_locked", _flaky_commit)
    try:
        with caplog.at_level(logging.WARNING, logger="api"):
            db.increment_qr_scan("116", "2026-12-17")
            assert db.flush(timeout=2.0) is True
        assert db.list_qr_scans() == []
        assert any("Failed to flush async SQLite batch" in r.message for r in caplog.records)

        # Next batch succeeds cleanly without leaving an open failed transaction.
        db.increment_qr_scan("116", "2026-12-17")
        assert db.flush(timeout=2.0) is True
        assert db.list_qr_scans() == [{"ma": "116", "ngay": "2026-12-17", "luot": 1}]
    finally:
        db.close()


def test_async_close_drains_and_truncates_wal_and_ignores_post_close_writes(tmp_path):
    db_file = tmp_path / "drain.sqlite3"
    wal_file = Path(f"{db_file}-wal")
    db = StateSQLite(db_file, async_writes=True, batch_window_s=0.05)
    for i in range(15):
        db.upsert_conversation(f"c{i}", _conv(f"x{i}" * 20), mono_now=0.0, wall_now=100.0)
        db.increment_qr_scan("116", "2026-12-17")
    db.close()
    db.close()  # idempotent
    # Writes/reads after close must be silent no-ops and never block, raise, or flip `flush()` to False (F-08).
    db.increment_qr_scan("116", "2026-12-17")
    db.record_llm_turn({"route": "after_close"})
    assert db.list_qr_scans() == []
    assert db.summarize_llm_turns()["tong"]["luot"] == 0
    assert db.load_conversations(mono_now=0.0, wall_now=100.0) == []
    assert db.load_topic_profiles("sha1") == ({}, {})
    assert db.flush(timeout=1.0) is True
    assert not wal_file.exists() or wal_file.stat().st_size == 0

    reopened = sqlite3.connect(str(db_file))
    try:
        assert reopened.execute("SELECT COUNT(*) FROM conversations").fetchone()[0] == 15
        assert reopened.execute("SELECT luot FROM qr_scans WHERE ma = '116'").fetchone()[0] == 15
        assert reopened.execute("SELECT COUNT(*) FROM llm_turns").fetchone()[0] == 0
    finally:
        reopened.close()


def test_async_event_loop_lag_stays_under_50ms_with_50_slow_disk_writes(tmp_path, monkeypatch):
    """B-02 gate: 50 writes with simulated 50 ms disk delay per batch must keep event_loop_lag < 50 ms."""
    db_file = tmp_path / "lag.sqlite3"
    db = StateSQLite(db_file, async_writes=True, batch_window_s=0.02)
    orig_commit = db._commit_locked
    slow_batches = {"n": 0}

    def _slow_commit():
        slow_batches["n"] += 1
        time.sleep(0.05)  # simulated 50 ms EBS fsync while holding `_lock` on writer thread
        return orig_commit()

    monkeypatch.setattr(db, "_commit_locked", _slow_commit)

    async def _measure() -> tuple[float, float, int]:
        lags_ms: list[float] = []
        stop = False

        async def _heartbeat() -> None:
            interval = 0.01
            prev = time.perf_counter()
            while not stop:
                await asyncio.sleep(interval)
                now = time.perf_counter()
                lags_ms.append(max(0.0, (now - prev - interval) * 1000.0))
                prev = now

        hb = asyncio.create_task(_heartbeat())
        try:
            # 25 burst writes + 25 spaced writes so enqueues overlap with in-flight 50 ms disk commits.
            for i in range(25):
                db.upsert_conversation(f"burst-{i}", _conv(f"b{i}"), mono_now=0.0, wall_now=100.0 + i)
                db.increment_qr_scan("116", "2026-12-17")
            for i in range(25):
                db.record_llm_turn({"route": "tro_ly_hue", "outcome": "success", "total_ms": 50 + i})
                await asyncio.sleep(0.005)
            await asyncio.sleep(0.08)
        finally:
            stop = True
            await hb

        flushed = await asyncio.to_thread(db.flush, 5.0)
        assert flushed is True
        return max(lags_ms), sorted(lags_ms)[len(lags_ms) // 2], len(lags_ms)

    try:
        max_lag_ms, p50_lag_ms, n_pings = asyncio.run(_measure())
        print(
            f"[B-02 async lag] max={max_lag_ms:.2f}ms p50={p50_lag_ms:.2f}ms "
            f"pings={n_pings} slow_batches={slow_batches['n']}"
        )
        assert slow_batches["n"] >= 2
        assert max_lag_ms < 50.0, f"event_loop_lag too high: {max_lag_ms:.2f} ms"
        assert db.dropped_writes == 0
        assert len(db.load_conversations(mono_now=0.0, wall_now=100.0)) == 25
        assert db.list_qr_scans(ma="116") == [{"ma": "116", "ngay": "2026-12-17", "luot": 25}]
        assert db.summarize_llm_turns(limit_days=7)["tong"]["luot"] == 25
    finally:
        db.close()


def test_sync_event_loop_lag_probe_detects_blocking_commit(tmp_path, monkeypatch):
    """Sanity check that the exact heartbeat probe flags synchronous slow commits (>= 50 ms lag)."""
    db_file = tmp_path / "lag_sync.sqlite3"
    db = StateSQLite(db_file, async_writes=False)
    orig_commit = db._commit_locked

    def _slow_commit():
        time.sleep(0.07)
        return orig_commit()

    monkeypatch.setattr(db, "_commit_locked", _slow_commit)

    async def _measure_sync() -> float:
        lags_ms: list[float] = []
        stop = False

        async def _heartbeat() -> None:
            interval = 0.01
            prev = time.perf_counter()
            while not stop:
                await asyncio.sleep(interval)
                now = time.perf_counter()
                lags_ms.append(max(0.0, (now - prev - interval) * 1000.0))
                prev = now

        hb = asyncio.create_task(_heartbeat())
        try:
            await asyncio.sleep(0.015)
            db.increment_qr_scan("116", "2026-12-17")
            await asyncio.sleep(0.015)
        finally:
            stop = True
            await hb
        return max(lags_ms)

    try:
        max_lag_ms = asyncio.run(_measure_sync())
        print(f"[B-02 sync control lag] max={max_lag_ms:.2f}ms")
        assert max_lag_ms >= 50.0
    finally:
        db.close()


@pytest.mark.parametrize("use_async", [False, True])
def test_llm_turns_schema_zero_pii_and_summarize(tmp_path, use_async):
    db_file = tmp_path / f"llm_{use_async}.sqlite3"
    db = StateSQLite(db_file, async_writes=use_async, batch_window_s=0.01)
    try:
        cols = [row[1] for row in db._conn.execute("PRAGMA table_info(llm_turns)").fetchall()]
        assert tuple(cols) == LLM_TURN_COLUMNS
        assert len(cols) == 18
        indexes = {row[1] for row in db._conn.execute("PRAGMA index_list(llm_turns)").fetchall()}
        assert {"idx_llm_turns_ts_utc", "idx_llm_turns_route"}.issubset(indexes)

        db.record_llm_turn({
            "turn_id": "secret-turn-001",
            "ts_utc": "2026-12-15T10:00:00.000Z",
            "gen_ai_system": "openai",
            "gen_ai_request_model": "gpt-6-luna",
            "gen_ai_response_model": "gpt-6-luna-2026",
            "gen_ai_usage_input_tokens": 1000,
            "gen_ai_usage_output_tokens": 200,
            "gen_ai_usage_cached_tokens": 800,
            "gen_ai_usage_reasoning_tokens": 50,
            "route": "tro_ly_hue",
            "outcome": "success",
            "status_code": 200,
            "total_ms": 1200.0,
            "first_text_ms": 400.0,
            "usd": 0.0012,
            "n_llm_calls": 2,
            "has_web_section": False,
            "git_sha": "aaa111",
            # Extra PII fields MUST be stripped/ignored.
            "query": "Tôi tên Nguyễn Văn A, SĐT 0901234567",
            "answer": "Chào anh Nguyễn Văn A",
            "ip": "203.0.113.99",
            "user": "nguyenvana@example.com",
        })
        db.record_llm_turn({
            "turn_id": "secret-turn-002",
            "ts_utc": "2026-12-17T08:00:00.000Z",
            "route": "tro_ly_hue",
            "outcome": "success",
            "status_code": 200,
            "total_ms": 2000.0,
            "first_text_ms": 600.0,
            "usd": 0.002,
            "n_llm_calls": 3,
            "has_web_section": True,
            "git_sha": "bbb222",
        })
        db.record_llm_turn({
            "turn_id": None,
            "ts_utc": "2026-12-17T09:00:00.000Z",
            "route": "lap_lich",
            "outcome": "generation_failed",
            "status_code": 502,
            "total_ms": 9999.0,  # excluded from latency percentiles because error
            "usd": float("nan"),  # non-finite ignored
            "gen_ai_usage_input_tokens": True,  # bool rejected as int
            "git_sha": "ccc333",
        })
        db.record_llm_turn({
            "ts_utc": "2026-12-17T09:30:00.000Z",
            "route": "tro_ly_hue",
            "outcome": "client_disconnected",
            "status_code": 200,
            "total_ms": 8888.0,  # excluded from latency percentiles, not counted as error
            "usd": 0.0,
            "git_sha": "ccc333",
        })
        db.record_llm_turn("not-a-dict")  # type: ignore[arg-type]  # fail-open
        db.record_llm_turn({
            "ts_utc": "2026-12-16T12:00:00.000Z",
            "route": "lap_lich",
            "outcome": "success",
            "status_code": 200,
            "total_ms": 3000.0,
            "usd": 0.003,
            "git_sha": "bbb111",
        })
        assert db.flush(timeout=2.0) is True

        summary_all = db.summarize_llm_turns(limit_days=7)
        assert [d["ngay"] for d in summary_all["ngay"]] == ["2026-12-17", "2026-12-16", "2026-12-15"]
        day_17 = summary_all["ngay"][0]
        assert day_17["luot"] == 3 and day_17["loi"] == 1 and day_17["web"] == 1
        assert day_17["usd"] == 0.002 and day_17["p50_ms"] == 2000.0 and day_17["p95_ms"] == 2000.0
        assert day_17["p50_first_text_ms"] == 600.0 and day_17["git_sha"] == "ccc333"
        assert summary_all["tong"]["luot"] == 5 and summary_all["tong"]["loi"] == 1
        assert summary_all["tong"]["input_tokens"] == 1000
        assert summary_all["tong"]["cached_tokens"] == 800
        assert summary_all["tong"]["reasoning_tokens"] == 50
        assert summary_all["tong"]["usd"] == 0.0062
        assert summary_all["theo_route"][0]["route"] == "tro_ly_hue"
        assert summary_all["theo_route"][0]["luot"] == 3
        assert "secret-turn-001" not in json.dumps(summary_all)

        summary_2 = db.summarize_llm_turns(limit_days=2)
        assert [d["ngay"] for d in summary_2["ngay"]] == ["2026-12-17", "2026-12-16"]

        for bad in (0, -3, "abc", None, True, float("inf"), float("-inf"), float("nan")):
            empty = db.summarize_llm_turns(limit_days=bad)  # type: ignore[arg-type]
            assert empty["ngay"] == [] and empty["tong"]["luot"] == 0
        for bad_qr in (float("inf"), float("-inf"), float("nan")):
            assert db.list_qr_scans(limit_days=bad_qr) == []  # type: ignore[arg-type]
    finally:
        db.close()

    raw = db_file.read_bytes()
    for pii in (b"Nguy", b"0901234567", b"203.0.113.99", b"nguyenvana@example.com"):
        assert pii not in raw


def test_log_chat_metrics_optional_state_db_and_fail_open(tmp_path, caplog):
    db_file = tmp_path / "metrics.sqlite3"
    db = StateSQLite(db_file)
    try:
        metrics = new_metrics_dict(STREAM_METRIC_FIELDS)
        metrics.update(
            turn_id="t-abc",
            model="gpt-6-luna",
            input_tokens=120,
            output_tokens=40,
            cached_tokens=80,
            reasoning_tokens=10,
            route="tro_ly_hue",
            outcome="success",
            status_code=200,
            total_ms=950.5,
            first_text_ms=310.2,
            usd=0.0005,
            n_llm_calls=1,
            has_web_section=False,
        )
        before_keys = set(metrics)

        with caplog.at_level(logging.INFO, logger="chat"):
            log_chat_metrics(metrics)  # legacy 1-arg call: still logs, writes nothing
            log_chat_metrics(metrics, state_db=db, gen_ai_system="openai")

            class BrokenDB:
                def record_llm_turn(self, _payload):
                    raise RuntimeError("boom")

            log_chat_metrics(metrics, state_db=BrokenDB())

        assert set(metrics) == before_keys
        metric_logs = [r.getMessage() for r in caplog.records if r.name == "chat" and "chat_metrics " in r.getMessage()]
        assert len(metric_logs) == 3

        summary = db.summarize_llm_turns(limit_days=7)
        assert summary["tong"]["luot"] == 1
        assert summary["tong"]["input_tokens"] == 120
        assert summary["tong"]["output_tokens"] == 40
        assert summary["tong"]["p50_first_text_ms"] == 310.2

        payload = llm_turn_payload_from_metrics({"model": "gpt-6-luna", "query": "secret"})
        assert set(payload) == set(LLM_TURN_COLUMNS)
        assert payload["git_sha"] == GIT_SHA
    finally:
        db.close()


def test_async_close_timeout_with_full_queue_exits_writer_and_unblocks_flush(tmp_path, monkeypatch):
    """F-02: `close(timeout)` hết hạn khi queue đầy phải dừng luồng writer và mở khóa `flush()` song song."""
    db_file = tmp_path / "close_timeout.sqlite3"
    db = StateSQLite(db_file, async_writes=True, queue_maxsize=2, batch_window_s=0.01)
    writer = db._writer
    assert writer is not None
    entered = threading.Event()
    release = threading.Event()
    orig_commit = db._commit_locked

    def _blocked_commit():
        entered.set()
        release.wait()
        return orig_commit()

    monkeypatch.setattr(db, "_commit_locked", _blocked_commit)
    flush_res: dict[str, object] = {}

    def _run_close():
        db.close(timeout=0.05)

    def _run_flush():
        t0 = time.perf_counter()
        flush_res["ok"] = db.flush(timeout=2.0)
        flush_res["ms"] = (time.perf_counter() - t0) * 1000.0

    close_thread = threading.Thread(target=_run_close)
    flush_thread = threading.Thread(target=_run_flush)
    try:
        db.increment_qr_scan("116", "2026-12-17")
        assert entered.wait(timeout=2.0) is True
        # Fill the queue completely (2/2) while writer holds `_lock` in `_commit_locked`.
        db.increment_qr_scan("116", "2026-12-17")
        db.increment_qr_scan("116", "2026-12-17")

        close_thread.start()
        assert db._stop_event.wait(timeout=2.0) is True
        flush_thread.start()
        time.sleep(0.02)
    finally:
        release.set()

    close_thread.join(timeout=2.0)
    flush_thread.join(timeout=2.0)
    writer.join(timeout=1.0)
    assert not close_thread.is_alive()
    assert not flush_thread.is_alive()
    assert not writer.is_alive()
    assert db._closed is True
    assert flush_res["ok"] is False
    assert float(flush_res["ms"]) < 1000.0


def test_async_writer_unexpected_crash_wakes_in_flight_flush(tmp_path, monkeypatch):
    """F-05: lỗi bất ngờ trong `_writer_loop` phải đánh thức `flush()` đang chờ và đặt `_writer_exited`."""
    from api import state_sqlite as mod

    db_file = tmp_path / "crash.sqlite3"
    db = StateSQLite(db_file, async_writes=True, batch_window_s=0.05)
    writer = db._writer
    assert writer is not None

    def _boom(_batch):
        raise RuntimeError("unexpected coalesce failure")

    monkeypatch.setattr(mod, "_coalesce_batch", _boom)
    try:
        db.increment_qr_scan("116", "2026-12-17")
        t0 = time.perf_counter()
        flushed = db.flush(timeout=2.0)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert flushed is False
        assert elapsed_ms < 1000.0
        writer.join(timeout=1.0)
        assert not writer.is_alive()
        assert db._writer_exited.is_set() is True
        assert db.flush(timeout=1.0) is False
    finally:
        db.close(timeout=1.0)


def test_opt_int_and_opt_float_reject_sqlite_int64_overflow_without_batch_rollback(tmp_path):
    """F-04: số nguyên vượt int64 SQLite hoặc `10**400` bị đổi thành NULL, không làm rollback cả batch async."""
    db_file = tmp_path / "overflow.sqlite3"
    db = StateSQLite(db_file, async_writes=True, batch_window_s=0.1)
    int64_min = -(1 << 63)
    int64_max = (1 << 63) - 1
    try:
        db.increment_qr_scan("116", "2026-12-17")
        db.upsert_conversation("c_ok", _conv("ok"), mono_now=0.0, wall_now=100.0)
        db.record_llm_turn({
            "turn_id": "t_bounds",
            "gen_ai_usage_input_tokens": int64_max,
            "gen_ai_usage_output_tokens": int64_min,
            "route": "tro_ly_hue",
        })
        db.record_llm_turn({
            "turn_id": "t_overflow",
            "gen_ai_usage_input_tokens": 10**30,
            "gen_ai_usage_output_tokens": int64_min - 1,
            "gen_ai_usage_cached_tokens": int64_max + 1,
            "gen_ai_usage_reasoning_tokens": 10**400,
            "status_code": float("1e30"),
            "total_ms": 10**400,
            "route": "tro_ly_hue",
        })
        assert db.flush(timeout=2.0) is True
        assert db.list_qr_scans(ma="116") == [{"ma": "116", "ngay": "2026-12-17", "luot": 1}]
        assert "c_ok" in dict(db.load_conversations(mono_now=0.0, wall_now=100.0))

        rows = {
            r[0]: r[1:]
            for r in db._conn.execute(
                "SELECT turn_id, gen_ai_usage_input_tokens, gen_ai_usage_output_tokens, "
                "gen_ai_usage_cached_tokens, gen_ai_usage_reasoning_tokens, status_code, total_ms "
                "FROM llm_turns"
            ).fetchall()
        }
        assert rows["t_bounds"][:2] == (int64_max, int64_min)
        assert rows["t_overflow"] == (None, None, None, None, None, None)
    finally:
        db.close()
