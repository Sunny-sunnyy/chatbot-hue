"""Gói B.1 & B.2 (Nhịp 4A): kiểm thử lưu bền SQLite WAL + feedback_events.jsonl (0 USD, offline)."""
import asyncio
import json
import os
import sqlite3
import stat
from types import SimpleNamespace

from api.app import create_app
from api.conversations import ConversationStore, itinerary_signature
from api.feedback import FEEDBACK_LOG_PATH_ENV
from api.rate_limit import DailyRateLimiter
from api.routes import profiles as profiles_route
from api.routes.chat_metrics import GIT_SHA
from api.state_sqlite import STATE_DB_PATH_ENV, StateSQLite, open_state_db, state_db_path_from_env
from fastapi.testclient import TestClient
from llm import topic_profiles as hs


def _sample_itinerary(name: str, rev: str = "rev001") -> dict:
    return {
        "khung": [{"ngay": 1, "buoi": [{"ten": "Sáng", "diem": [name]}]}],
        "ngay_di": "2026-12-20",
        "lich_rev": rev,
    }


def test_disabled_by_default_stays_ram_only(monkeypatch):
    monkeypatch.delenv(STATE_DB_PATH_ENV, raising=False)
    assert state_db_path_from_env() is None
    assert open_state_db() is None
    store = ConversationStore(len)
    cid = store.ensure(None)
    store.append(cid, "Huế có gì?", "Có Đại Nội.")
    assert store.history(cid) == (("Huế có gì?", "Có Đại Nội."),)


def test_conversation_store_persists_across_restart_and_monotonic_reset(tmp_path):
    db_file = tmp_path / "secure_state" / "hue_state.sqlite3"
    wall_t = 1_765_000_000.0
    mono_t = 50_000.0

    db1 = StateSQLite(db_file)
    # Kiểm WAL mode và quyền tệp/thư mục
    mode = db1._conn.execute("PRAGMA journal_mode;").fetchone()[0]
    assert str(mode).lower() == "wal"
    assert stat.S_IMODE(os.stat(db_file.parent).st_mode) == 0o700
    assert stat.S_IMODE(os.stat(db_file).st_mode) == 0o600

    store1 = ConversationStore(
        len,
        ttl=1800,
        chi_dap_lien_truoc=True,
        clock=lambda: mono_t,
        wall_clock=lambda: wall_t,
        state_db=db1,
    )
    cid = store1.ensure(None)
    store1.append(cid, "Câu 1", "Đáp 1", ghi_chu="Ghi chú 1")
    store1.append(cid, "Câu 2", "Đáp 2", ghi_chu="Ghi chú 2")
    store1.append(cid, "Câu 3", "Đáp 3", ghi_chu="Ghi chú 3")
    lich1 = _sample_itinerary("Đại Nội", rev="aaa111")
    lich2 = _sample_itinerary("Chùa Thiên Mụ", rev="bbb222")
    store1.save_itinerary(cid, lich1)
    rev2 = store1.save_itinerary(cid, lich2, truoc=lich1, dong=("Đổi sáng ngày 1 sang Chùa Thiên Mụ",))
    assert rev2 == "bbb222"
    store1.save_slide_cache(cid, "hash123", "mac_dinh", {"slides": [{"title": "Huế"}]})
    store1.save_handbook_cache(cid, rev2, {"muc": [{"id": "m1", "trang_thai": "xong"}]})
    store1.save_suggested_edits(cid, ("Thêm quán bún bò", "Đổi buổi chiều"))

    cid2 = store1.ensure(None)
    store1.save_planning_draft(cid2, {"so_ngay": 2, "nhom": "cap_doi"})
    db1.close()

    # Giả lập khởi động lại máy chủ: đồng hồ monotonic nhảy ngược về 12.0, wall clock chỉ trôi 60 giây
    wall_t += 60.0
    mono_t = 12.0
    db2 = StateSQLite(db_file)
    store2 = ConversationStore(
        len,
        ttl=1800,
        chi_dap_lien_truoc=True,
        clock=lambda: mono_t,
        wall_clock=lambda: wall_t,
        state_db=db2,
    )

    hist = store2.history(cid)
    assert len(hist) == 3 and all(isinstance(pair, tuple) and len(pair) == 2 for pair in hist)
    assert hist[0] == ("Câu 1", "Ghi chú 1")
    assert hist[2][0] == "Câu 3" and "Đáp 3" in hist[2][1]
    assert store2.get_itinerary(cid) == lich2
    assert store2.get_itinerary_rev(cid) == rev2
    assert store2.get_slide_cache(cid, "hash123", "mac_dinh") == {"slides": [{"title": "Huế"}]}
    assert store2.get_handbook_cache(cid, rev2) == {"muc": [{"id": "m1", "trang_thai": "xong"}]}

    # Đọc 1 lần suggested_edits và planning_draft phải đồng bộ xóa xuống SQLite
    assert store2.get_suggested_edits(cid) == ("Thêm quán bún bò", "Đổi buổi chiều")
    assert store2.get_planning_draft(cid2, consume=True) == {"so_ngay": 2, "nhom": "cap_doi"}

    # Hoàn tác 1 bước sau restart vẫn hoạt động đúng
    undone = store2.undo_with_rev(cid, itinerary_signature(lich2))
    assert undone is not None
    restored_lich, edit_lines, new_rev = undone
    assert restored_lich == lich1
    assert edit_lines == ("Đổi sáng ngày 1 sang Chùa Thiên Mụ",)
    assert isinstance(new_rev, str) and new_rev != rev2
    db2.close()

    # Mở lại lần 3: xác nhận trạng thái sau undo & consume đã lưu bền
    wall_t += 10.0
    mono_t = 1.0
    db3 = StateSQLite(db_file)
    store3 = ConversationStore(
        len,
        ttl=1800,
        chi_dap_lien_truoc=True,
        clock=lambda: mono_t,
        wall_clock=lambda: wall_t,
        state_db=db3,
    )
    assert store3.get_itinerary(cid) == lich1
    assert store3.get_itinerary_rev(cid) == new_rev
    assert store3.get_suggested_edits(cid) == ()
    assert store3.peek_planning_draft(cid2) is None
    db3.close()


def test_expired_and_reset_conversations_are_purged_from_sqlite(tmp_path):
    db_file = tmp_path / "hue_state.sqlite3"
    wall_t = 1_765_000_000.0
    mono_t = 100.0

    db1 = StateSQLite(db_file)
    store1 = ConversationStore(len, ttl=60, clock=lambda: mono_t, wall_clock=lambda: wall_t, state_db=db1)
    cid_keep = store1.ensure(None)
    cid_reset = store1.ensure(None)
    store1.append(cid_keep, "Q1", "A1")
    store1.append(cid_reset, "Q2", "A2")
    store1.reset(cid_reset)
    db1.close()

    # Trước hết hạn: cid_keep còn, cid_reset đã biến mất
    wall_t += 30.0
    db2 = StateSQLite(db_file)
    store2 = ConversationStore(len, ttl=60, clock=lambda: 5.0, wall_clock=lambda: wall_t, state_db=db2)
    assert store2.history(cid_keep) == (("Q1", "A1"),)
    assert store2.history(cid_reset) == ()
    db2.close()

    # Vượt TTL (+61s kể từ lúc tạo): mở lại tự động dọn sạch trong SQLite
    wall_t += 35.0
    db3 = StateSQLite(db_file)
    store3 = ConversationStore(len, ttl=60, clock=lambda: 5.0, wall_clock=lambda: wall_t, state_db=db3)
    assert store3.history(cid_keep) == ()
    row_count = db3._conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
    assert row_count == 0
    db3.close()


def test_fail_open_on_corrupt_row_and_unwritable_path(tmp_path):
    db_file = tmp_path / "hue_state.sqlite3"
    wall_t = 1_765_000_000.0
    db1 = StateSQLite(db_file)
    store1 = ConversationStore(len, ttl=600, clock=lambda: 10.0, wall_clock=lambda: wall_t, state_db=db1)
    cid_good = store1.ensure(None)
    store1.append(cid_good, "Câu hợp lệ", "Đáp hợp lệ")
    db1.close()

    # Chèn 1 dòng JSON hỏng trực tiếp vào SQLite
    conn = sqlite3.connect(str(db_file))
    conn.execute(
        "INSERT INTO conversations (conversation_id, expires_at_unix, updated_at_unix, payload_json) "
        "VALUES (?, ?, ?, ?)",
        ("corrupt_cid", wall_t + 500.0, wall_t, "{not-valid-json"),
    )
    conn.commit()
    conn.close()

    db2 = StateSQLite(db_file)
    store2 = ConversationStore(len, ttl=600, clock=lambda: 1.0, wall_clock=lambda: wall_t, state_db=db2)
    assert store2.history(cid_good) == (("Câu hợp lệ", "Đáp hợp lệ"),)
    assert store2.history("corrupt_cid") == ()
    db2.close()

    # Đường dẫn không thể tạo được: fail-open trả None, không ném ngoại lệ
    blocked_parent = tmp_path / "not_a_dir"
    blocked_parent.write_text("file", encoding="utf-8")
    assert open_state_db(blocked_parent / "hue_state.sqlite3") is None


def test_topic_profile_cache_persists_and_invalidates_on_git_sha_change(tmp_path):
    db_file = tmp_path / "hue_state.sqlite3"
    db1 = StateSQLite(db_file)
    events = [b'event: chu_de\ndata: {"ma":"lang_tam"}\n\n', b'event: xong\ndata: {"tu_dem":true}\n\n']
    doc = {"chu_de": {"ma": "lang_tam", "ten": "Lăng tẩm"}, "dan_y": {"muc": []}, "muc_by_id": {}}
    db1.save_topic_profile("lang_tam", "sha_v1", events, doc)
    db1.close()

    # Cùng SHA: khôi phục nguyên vẹn
    db2 = StateSQLite(db_file)
    loaded_events, loaded_docs = db2.load_topic_profiles("sha_v1")
    assert loaded_events == {"lang_tam": events}
    assert loaded_docs == {"lang_tam": doc}
    db2.close()

    # Khác SHA (deploy bản mới): tự động làm mới, xóa dòng cũ
    db3 = StateSQLite(db_file)
    loaded_events_v2, loaded_docs_v2 = db3.load_topic_profiles("sha_v2")
    assert loaded_events_v2 == {} and loaded_docs_v2 == {}
    assert db3._conn.execute("SELECT COUNT(*) FROM topic_profile_cache").fetchone()[0] == 0
    db3.close()


def test_stream_profile_events_writes_through_to_state_db(tmp_path):
    db_file = tmp_path / "hue_state.sqlite3"
    db = StateSQLite(db_file)

    articles = [
        SimpleNamespace(rel=f"heritages/heritage/Lăng {t}.md", tieu_de=f"Lăng {t}", tom_tat="")
        for t in ("Gia Long", "Minh Mạng", "Thiệu Trị", "Tự Đức", "Khải Định")
    ]

    class _Kho:
        def doan_cua_bai(self, rel):
            return [
                SimpleNamespace(
                    id=f"{rel}#0",
                    text=f"Nội dung {rel}",
                    metadata={
                        "source": rel,
                        "title": rel.rsplit("/", 1)[-1][:-3],
                        "heading_path": ["Tổng quan"],
                        "domain": "x",
                        "evidence_parts": [{"role": "body", "text": f"Nội dung {rel}", "start": 0, "end": 1}],
                    },
                )
            ]

    class _May:
        async def viet_so_tay(self, loai, prompt, log):
            if loai == "ho_so_dan_y":
                return {"muc": [{"tieu_de": "Lăng tẩm", "bai": [1, 2, 3, 4, 5]}]}
            return {"y": [{"chu": "Lăng Gia Long nằm giữa núi [1]", "nguon": [1]}]}

    state = SimpleNamespace(retrieval_service=_Kho(), state_db=db)
    flags = SimpleNamespace(the_noi_bang=None, muc_luc=articles)
    dem, dem_json = {}, {}

    async def _run():
        return [
            ev
            async for ev in profiles_route.stream_profile_events(
                hs.CHU_DE[0], articles, state, flags, _May(), dem, profile_json_cache=dem_json
            )
        ]

    asyncio.run(_run())
    db.close()

    db_reopened = StateSQLite(db_file)
    restored_events, restored_docs = db_reopened.load_topic_profiles(GIT_SHA)
    assert "lang_tam" in restored_events and "lang_tam" in restored_docs
    assert restored_docs["lang_tam"]["chu_de"]["ma"] == "lang_tam"
    db_reopened.close()


def test_feedback_and_bao_sai_append_zero_pii_jsonl_and_fail_open(tmp_path, monkeypatch):
    jsonl_file = tmp_path / "feedback_events.jsonl"
    monkeypatch.setenv(FEEDBACK_LOG_PATH_ENV, str(jsonl_file))

    app = create_app()
    client = TestClient(app)
    turn_id = app.state.feedback_turns.add("tro_ly_hue", "success", 2)
    app.state.kham_pha = {"heritages/heritage/Đại Nội Huế.md": object()}

    r1 = client.post("/api/feedback", json={"turn_id": turn_id, "rating": "up"})
    r2 = client.post("/api/bao_sai", json={"bai_id": "heritages/heritage/Đại Nội Huế.md"})
    assert r1.status_code == 200 and r2.status_code == 200

    lines = [json.loads(line) for line in jsonl_file.read_text(encoding="utf-8").splitlines()]
    assert len(lines) == 2
    assert lines[0]["event"] == "chat_feedback"
    assert lines[0]["turn_id"] == turn_id and lines[0]["rating"] == "up"
    assert lines[0]["git_sha"] == GIT_SHA and lines[0]["timestamp"].endswith("Z")
    assert set(lines[0]) == {
        "event",
        "timestamp",
        "turn_id",
        "route",
        "outcome",
        "n_cited_sources",
        "rating",
        "git_sha",
    }

    assert lines[1]["event"] == "chat_bao_sai"
    assert lines[1]["bai_id"] == "heritages/heritage/Đại Nội Huế.md"
    assert lines[1]["git_sha"] == GIT_SHA and lines[1]["timestamp"].endswith("Z")
    assert set(lines[1]) == {"event", "timestamp", "bai_id", "git_sha"}

    # Fail-open khi đường dẫn log không thể ghi
    blocked = tmp_path / "blocked_file"
    blocked.write_text("x", encoding="utf-8")
    monkeypatch.setenv(FEEDBACK_LOG_PATH_ENV, str(blocked / "feedback_events.jsonl"))
    assert client.post("/api/feedback", json={"turn_id": turn_id, "rating": "down"}).status_code == 200


def test_rate_limiter_separates_file_downloads_and_evicts_lru():
    limiter = DailyRateLimiter(per_ip_limit=5, total_limit=100, max_tracked_ips=3)
    for i in range(6):
        assert limiter.check(f"bot-{i}", file_download=True) is None
    assert len(limiter._file_counts) == 3
    assert len(limiter._counts) == 0
    assert limiter.check("real-user", weight=1) is None


def test_f_p2_07_close_truncates_wal_file_even_with_idle_reader(tmp_path):
    import sqlite3
    from pathlib import Path

    db_file = tmp_path / "hue_state.sqlite3"
    wal_file = Path(f"{db_file}-wal")
    db = StateSQLite(db_file)
    idle_reader = sqlite3.connect(db_file)
    try:
        idle_reader.execute("SELECT COUNT(*) FROM conversations").fetchone()
        db.save_topic_profile("lang_tam", "sha1", [b"x" * 1024], {"k": "v"})
        assert wal_file.exists() and wal_file.stat().st_size > 0
        db.close()
        assert not wal_file.exists() or wal_file.stat().st_size == 0
    finally:
        idle_reader.close()
