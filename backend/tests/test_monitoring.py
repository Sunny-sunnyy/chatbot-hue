"""Trang theo dõi (plan `report_agent/2026-11-20/e_trang_theo_doi_plan.md`) — hàm gom theo ngày + rào khoá của `GET /api/theo_doi`. 0 USD, không model,
không Qdrant. Dòng log trong test tự dựng (đúng dạng dòng `chat_metrics` thật); khoá trong test là khoá giả."""
import asyncio
import json
from collections import OrderedDict

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from api import monitoring as td

KHOA_GIA = "khoa-gia-chi-dung-trong-test-0123"


def _dong(ngay: str, **m) -> str:
    goc = {"outcome": "success", "model": "gpt-x", "refusal": False, "usd": 0.001, "total_ms": 4000, "git_sha": "aaaa1111"}
    return f"[{ngay} 10:00:00] INFO - chat - chat_metrics {json.dumps({**goc, **m})}\n"


LOG = [
    "[2026-11-19 09:00:00] INFO - api - Full-corpus retrieval service started successfully\n",       # không phải dòng số đo
    _dong("2026-11-19"),                                                                                # trả lời từ kho
    _dong("2026-11-19", refusal=True, usd=0.0005, total_ms=2000),                                       # từ chối
    _dong("2026-11-19", refusal=True, has_web_section=True, usd=0.002, total_ms=9000),                  # có mục web
    _dong("2026-11-19", outcome="out_of_scope", model=None, usd=0.0001, total_ms=1000),                 # ngoài phạm vi
    _dong("2026-11-19", model="probe", usd=0),                                                          # model giả của test ⇒ bỏ
    _dong("2026-11-20", lich_trinh_ok=True, usd=0.003, total_ms=20000, git_sha="bbbb2222"),             # lượt lịch
    _dong("2026-11-20", sua_lich={"n_ap": 1}, usd=0.0002, total_ms=3000, git_sha="bbbb2222"),           # lượt sửa lịch
    _dong("2026-11-20", cache="trung", model=None, usd=0, total_ms=1, git_sha="cccc3333"),              # trúng bản lưu
    _dong("2026-11-20", cache="truot", git_sha="cccc3333"),                                             # tra bản lưu trượt ⇒ lượt thường
    _dong("2026-11-20", outcome="generation_failed", model=None, usd=0, total_ms=50, git_sha="cccc3333"),  # lỗi
    # review B 21/11 — M1: mã không phải lỗi hệ thống; m1: dòng lạ không được làm hỏng trang
    _dong("2026-11-21", outcome="max_turns", refusal=True, usd=0.01, total_ms=30000),                   # hết lượt tìm ⇒ câu từ chối cố định ⇒ "từ chối"
    _dong("2026-11-21", outcome="refusal_no_sources", refusal=True, usd=0.0001, total_ms=1500),         # kho không có nguồn ⇒ "từ chối"
    _dong("2026-11-21", outcome="client_disconnected", usd=0, total_ms=700),                            # người dùng tự ngắt ⇒ cột riêng, không tính độ trễ
    _dong("2026-11-21", outcome="retracted", usd=0.002, total_ms=8000),                                 # câu trả lời bị rút (trích dẫn hỏng) ⇒ vẫn là lỗi
    _dong("2026-11-21", usd="nhiều", total_ms="lâu"),                                                   # tiền / độ trễ là chữ ⇒ lượt vẫn đếm, số bỏ qua
    "[2026-11-21 12:00:00] INFO - chat - chat_metrics [1, 2]\n",                                        # JSON không phải object ⇒ dòng hỏng
    "[2026-11-21 12:00:01] INFO - chat - chat_metrics null\n",
    '[2026-11-21 13:00:00] INFO - chat - chat_metrics {"outcome": "success", "mod',                    # dòng cắt dở khi log xoay vòng — không có xuống dòng nên phải đứng CUỐI
]


def test_daily_summary_puts_every_turn_in_exactly_one_column():
    kq = td.summarize_metrics_logs(LOG)
    assert kq["bo_model_gia"] == 1 and kq["bo_dong_hong"] == 3
    ngay_ma_la, hom_nay, hom_qua = kq["ngay"]  # ngày mới nhất trước
    assert ngay_ma_la == {"ngay": "2026-11-21", "luot": 5, "tra_loi": 1, "tu_choi": 2, "ngoai_pham_vi": 0, "web": 0, "lich": 0, "cache": 0, "ngat": 1, "loi": 1,
                          "usd": 0.0121, "p50_ms": 1500, "p95_ms": 30000, "git_sha": "aaaa1111"}  # độ trễ chỉ của hai lượt từ chối [1500, 30000] ms
    assert hom_nay == {"ngay": "2026-11-20", "luot": 5, "tra_loi": 1, "tu_choi": 0, "ngoai_pham_vi": 0, "web": 0, "lich": 2, "cache": 1, "ngat": 0, "loi": 1,
                       "usd": 0.0042, "p50_ms": 4000, "p95_ms": 20000, "git_sha": "cccc3333"}  # độ trễ của 4 lượt không lỗi [1, 3000, 4000, 20000] ms, cùng phép chọn như `scripts/dem_chat_metrics.py`; mã bản = lượt gần nhất
    assert hom_qua == {"ngay": "2026-11-19", "luot": 4, "tra_loi": 1, "tu_choi": 1, "ngoai_pham_vi": 1, "web": 1, "lich": 0, "cache": 0, "ngat": 0, "loi": 0,
                       "usd": 0.0036, "p50_ms": 4000, "p95_ms": 9000, "git_sha": "aaaa1111"}
    for hang in kq["ngay"]:
        assert hang["luot"] == sum(hang[c] for c in td.SUMMARY_COLUMNS)
    assert [h["ngay"] for h in td.summarize_metrics_logs(LOG, max_days=1)["ngay"]] == ["2026-11-21"]  # chỉ giữ N ngày gần nhất


def test_response_carries_only_daily_numbers_never_a_single_turn():
    # dòng log thật có `turn_id` (mã lượt ngẫu nhiên) ⇒ không được đi ra trang; phản hồi chỉ gồm các khoá đã liệt kê
    kq = td.summarize_metrics_logs([_dong("2026-11-20", turn_id="ma-luot-bi-mat", today="2026-11-20")])
    assert set(kq) == {"ngay", "bo_model_gia", "bo_dong_hong"}
    assert set(kq["ngay"][0]) == {"ngay", "luot", *td.SUMMARY_COLUMNS, "usd", "p50_ms", "p95_ms", "git_sha"}
    assert "ma-luot-bi-mat" not in json.dumps(kq)


def test_rotated_files_are_read_oldest_first_and_missing_ones_skipped(tmp_path):
    (tmp_path / "application.log.2").write_text(_dong("2026-11-18", git_sha="cu"), encoding="utf-8")
    (tmp_path / "application.log").write_text(_dong("2026-11-18", git_sha="moi"), encoding="utf-8")
    kq = td.summarize_metrics_logs(td.read_rotated_logs(tmp_path))
    assert kq["ngay"][0]["luot"] == 2 and kq["ngay"][0]["git_sha"] == "moi"


def test_route_is_off_without_a_key_and_refuses_a_wrong_one(tmp_path, monkeypatch, caplog):
    (tmp_path / "application.log").write_text("".join(LOG), encoding="utf-8")
    monkeypatch.setattr(td, "LOGS_DIR", tmp_path)
    monkeypatch.setattr(td, "read_rotated_logs", lambda logs_dir=tmp_path, _goc=td.read_rotated_logs: _goc(logs_dir))
    app = FastAPI()
    app.include_router(td.router)
    client = TestClient(app)
    monkeypatch.setattr(td, "_failed_attempts", OrderedDict())  # sổ đếm lần sai là của cả tiến trình ⇒ mỗi ca test một sổ riêng
    monkeypatch.delenv(td.MONITORING_KEY_ENV, raising=False)
    assert client.get("/api/theo_doi", headers={td.MONITORING_KEY_HEADER: KHOA_GIA}).status_code == 404   # chưa đặt khoá ⇒ như đường không tồn tại
    monkeypatch.setenv(td.MONITORING_KEY_ENV, "ngan")
    assert client.get("/api/theo_doi", headers={td.MONITORING_KEY_HEADER: "ngan"}).status_code == 404     # khoá quá ngắn ⇒ vẫn tắt
    monkeypatch.setenv(td.MONITORING_KEY_ENV, KHOA_GIA)
    for sai in ({}, {td.MONITORING_KEY_HEADER: ""}, {td.MONITORING_KEY_HEADER: KHOA_GIA[:-1]}, {td.MONITORING_KEY_HEADER: KHOA_GIA + "x"}):
        r = client.get("/api/theo_doi", headers=sai)
        assert r.status_code == 403 and "ngay" not in r.json() and "luot" not in r.text
    td._failed_attempts.clear()                                                                              # bốn lần sai ở trên: chưa tới ngưỡng khoá tạm, xoá để ca dưới đủ chỗ
    assert client.get(f"/api/theo_doi?khoa={KHOA_GIA}").status_code == 403                       # khoá trong URL không được nhận
    with caplog.at_level("DEBUG"):
        dung = client.get("/api/theo_doi", headers={td.MONITORING_KEY_HEADER: KHOA_GIA})
    assert dung.status_code == 200 and [h["luot"] for h in dung.json()["ngay"]] == [5, 5, 4] and dung.json()["so_ngay"] == td.SUMMARY_DAYS
    assert KHOA_GIA not in caplog.text and KHOA_GIA not in dung.text                              # khoá không vào log, không vọng lại trong phản hồi


def test_wrong_key_five_times_in_a_row_locks_the_address_for_a_while(tmp_path, monkeypatch):
    """Rà bảo mật 22/11 (R5): thử khoá không giới hạn ⇒ dò được. Năm lần sai liền nhau ⇒ 429 cả khi lần sau gửi ĐÚNG, tới khi hết thời gian khoá."""
    monkeypatch.setattr(td, "LOGS_DIR", tmp_path)
    monkeypatch.setattr(td, "read_rotated_logs", lambda logs_dir=tmp_path, _goc=td.read_rotated_logs: _goc(logs_dir))
    monkeypatch.setattr(td, "_failed_attempts", OrderedDict())
    gio = [1000.0]
    monkeypatch.setattr(td.time, "monotonic", lambda: gio[0])
    monkeypatch.setenv(td.MONITORING_KEY_ENV, KHOA_GIA)
    app = FastAPI()
    app.include_router(td.router)
    client = TestClient(app)
    dung, sai = {td.MONITORING_KEY_HEADER: KHOA_GIA}, {td.MONITORING_KEY_HEADER: KHOA_GIA + "x"}
    assert [client.get("/api/theo_doi", headers=sai).status_code for _ in range(4)] == [403] * 4
    assert client.get("/api/theo_doi", headers=dung).status_code == 200                # gõ nhầm bốn lần rồi đúng ⇒ vào được, sổ đếm xoá
    assert [client.get("/api/theo_doi", headers=sai).status_code for _ in range(td.MAX_WRONG_KEY_ATTEMPTS)] == [403] * td.MAX_WRONG_KEY_ATTEMPTS
    r = client.get("/api/theo_doi", headers=dung)
    assert r.status_code == 429 and "ngay" not in r.json()                             # đang khoá: khoá đúng cũng không vào, không kèm số nào
    gio[0] += td.LOCKOUT_SECONDS + 1
    assert client.get("/api/theo_doi", headers=dung).status_code == 200                # hết thời gian khoá ⇒ vào lại được


def test_setup_logging_keeps_existing_loggers_enabled_and_writes_to_file(tmp_path, monkeypatch):
    import logging
    import api.app  # noqa: F401
    from core import logging_setup

    logging.getLogger("ops.live_smoke")
    monkeypatch.setattr(logging_setup, "LOGS_DIR", tmp_path)
    logging_setup.setup_logging()

    names = ("api", "chat", "so_tay", "ho_so", "slide_designer", "ops.live_smoke")
    try:
        for name in names:
            log = logging.getLogger(name)
            assert log.disabled is False
            log.info("probe-msg-%s", name)
        for h in list(logging.getLogger().handlers) + [h for n in names for h in logging.getLogger(n).handlers]:
            h.flush()
        log_text = (tmp_path / logging_setup.LOG_FILE_NAME).read_text(encoding="utf-8")
        for name in names:
            assert f"probe-msg-{name}" in log_text
        assert logging.getLogger("httpx").getEffectiveLevel() >= logging.WARNING
        assert logging.getLogger("httpcore").getEffectiveLevel() >= logging.WARNING
    finally:
        for h in list(logging.getLogger().handlers) + [h for n in names for h in logging.getLogger(n).handlers]:
            if isinstance(h, logging.FileHandler):
                h.close()


def test_freeform_planning_draft_outcome_counts_as_lich_with_latency():
    kq = td.summarize_metrics_logs([
        _dong("2026-11-22", outcome="lap_lich_nhap", total_ms=1234, usd=0.002),
    ])
    assert kq["ngay"] == [{
        "ngay": "2026-11-22",
        "luot": 1,
        "tra_loi": 0,
        "tu_choi": 0,
        "ngoai_pham_vi": 0,
        "web": 0,
        "lich": 1,
        "cache": 0,
        "ngat": 0,
        "loi": 0,
        "usd": 0.002,
        "p50_ms": 1234,
        "p95_ms": 1234,
        "git_sha": "aaaa1111",
    }]


def test_g1_03_failed_attempts_lru_preserves_locked_ip_and_bounds_size(monkeypatch):
    """Bơm 10.005 IP lạ không được xóa khóa đang hiệu lực của IP bị khóa và không vượt trần bộ nhớ."""
    monkeypatch.setenv(td.MONITORING_KEY_ENV, KHOA_GIA)
    now = [2000.0]
    monkeypatch.setattr(td.time, "monotonic", lambda: now[0])
    book: OrderedDict[str, tuple[int, float]] = OrderedDict()
    book["198.51.100.1"] = (1, now[0] - 10.0)  # mục hết hạn phải bị dọn trước
    monkeypatch.setattr(td, "_failed_attempts", book)

    def _req(ip: str, key: str) -> Request:
        return Request({
            "type": "http",
            "method": "GET",
            "path": "/api/theo_doi",
            "client": (ip, 1234),
            "headers": [(td.MONITORING_KEY_HEADER.lower().encode(), key.encode())],
        })

    async def _run():
        target = "203.0.113.9"
        for _ in range(td.MAX_WRONG_KEY_ATTEMPTS):
            r = await td.get_monitoring_summary(_req(target, KHOA_GIA + "x"))
            assert r.status_code == 403
        for i in range(10_005):
            ip = f"10.{i // 65536}.{(i // 256) % 256}.{i % 256}"
            r = await td.get_monitoring_summary(_req(ip, KHOA_GIA + "x"))
            assert r.status_code == 403
        assert "198.51.100.1" not in book
        assert len(book) == td.MAX_TRACKED_FAILED_IPS
        blocked = await td.get_monitoring_summary(_req(target, KHOA_GIA))
        assert blocked.status_code == 429

    asyncio.run(_run())


def test_health_times_out_when_qdrant_probe_hangs(monkeypatch):
    """`/health` phải trả 503 nhanh khi probe Qdrant treo vượt timeout (mặc định 2.0s) và cache kết quả `not_ready`."""
    import threading
    import time
    from types import SimpleNamespace

    from api import health as health_mod

    assert health_mod.QDRANT_PROBE_TIMEOUT_S == 2.0
    monkeypatch.setattr(health_mod, "QDRANT_PROBE_TIMEOUT_S", 0.05)

    release = threading.Event()
    calls = {"n": 0}

    class HangingQdrantClient:
        def collection_exists(self, _name):
            calls["n"] += 1
            release.wait()
            return True

    app = FastAPI()
    app.include_router(health_mod.router)
    app.state.retrieval_ready = True
    app.state.tokenizer_ready = True
    app.state.generator_ready = True
    app.state.retrieval_service = SimpleNamespace(
        client=HangingQdrantClient(),
        candidate=SimpleNamespace(collection_name="col"),
    )

    with TestClient(app) as client:
        try:
            started = time.perf_counter()
            resp = client.get("/health")
            elapsed = time.perf_counter() - started
            assert resp.status_code == 503
            assert elapsed < 1.0
            body = resp.json()
            assert body["status"] == "degraded"
            assert body["components"]["qdrant"] == "not_ready"
            assert calls["n"] == 1
            # Lượt gọi kế tiếp trong TTL 10s dùng lại cache `not_ready`, không tạo thêm thread treo.
            assert client.get("/health").status_code == 503
            assert calls["n"] == 1
        finally:
            release.set()


def test_health_single_flight_concurrent_cancel_stale_and_multi_loop(monkeypatch):
    """F-01: 5 lượt `/health` đồng thời chỉ sinh 1 probe, hủy caller không đẻ probe mới, lượt cũ không đè cache mới."""
    import threading
    import time
    from types import SimpleNamespace

    from api import health as health_mod

    monkeypatch.setattr(health_mod, "QDRANT_PROBE_TIMEOUT_S", 0.08)
    calls = {"n": 0}
    gate = {"event": threading.Event()}

    class HangingClient:
        def collection_exists(self, _name):
            ev = gate["event"]
            calls["n"] += 1
            ev.wait()
            return True

    state = SimpleNamespace(
        retrieval_service=SimpleNamespace(
            client=HangingClient(),
            candidate=SimpleNamespace(collection_name="col"),
        )
    )

    try:
        # 1. 5 lượt song song chỉ gọi `collection_exists` đúng 1 lần và đều trả False nhanh.
        #    Giải phóng `gate["event"]` TRONG `asyncio.run` để `shutdown_default_executor` không chờ thread treo.
        async def _burst():
            ev = threading.Event()
            gate["event"] = ev
            try:
                t0 = time.perf_counter()
                results = await asyncio.gather(*(health_mod._check_qdrant_live(state, True) for _ in range(5)))
                return results, time.perf_counter() - t0
            finally:
                ev.set()

        results, elapsed = asyncio.run(_burst())
        assert results == [False] * 5
        assert calls["n"] == 1
        assert elapsed < 1.0

        # 2. Lượt 1 bị cancel giữa chừng không khóa chết và không sinh thêm probe cho lượt 2.
        state._health_qdrant_cache = (time.monotonic() - 1.0, False)

        async def _cancel_then_join():
            ev = threading.Event()
            gate["event"] = ev
            cancelled = False
            try:
                t1 = asyncio.create_task(health_mod._check_qdrant_live(state, True))
                await asyncio.sleep(0)
                await asyncio.sleep(0)
                t1.cancel()
                try:
                    await t1
                except asyncio.CancelledError:
                    cancelled = True
                return cancelled, await health_mod._check_qdrant_live(state, True)
            finally:
                ev.set()

        assert asyncio.run(_cancel_then_join()) == (True, False)
        assert calls["n"] == 2

        # 3. Probe thế hệ cũ timeout sau không được ghi đè `False` lên `True` của probe thế hệ mới.
        async def _stale_gen():
            ev = threading.Event()
            gate["event"] = ev

            class OkClient:
                def collection_exists(self, _name):
                    return True

            ok_service = SimpleNamespace(client=OkClient(), candidate=SimpleNamespace(collection_name="col"))
            try:
                state._health_qdrant_gen = 10
                old_task = asyncio.create_task(health_mod._run_qdrant_probe(state, state.retrieval_service, 10))
                await asyncio.sleep(0)
                state._health_qdrant_gen = 11
                new_ok = await health_mod._run_qdrant_probe(state, ok_service, 11)
                assert new_ok is True
                assert state._health_qdrant_cache[1] is True
                old_ok = await old_task
                assert old_ok is False
                assert state._health_qdrant_cache[1] is True
            finally:
                ev.set()

        asyncio.run(_stale_gen())
        assert calls["n"] == 3

        # 4. Chạy lại trên event loop mới hoàn toàn với client khỏe mạnh sau khi hết hạn cache.
        class HealthyClient:
            def collection_exists(self, _name):
                calls["n"] += 1
                return True

        state.retrieval_service = SimpleNamespace(
            client=HealthyClient(),
            candidate=SimpleNamespace(collection_name="col"),
        )
        state._health_qdrant_cache = (time.monotonic() - 1.0, False)
        assert asyncio.run(health_mod._check_qdrant_live(state, True)) is True
        assert calls["n"] == 4
    finally:
        gate["event"].set()


def test_studio_routes_share_monitoring_lockout_and_fail_closed_503(monkeypatch):
    """Các route `/api/theo_doi/*` mới fail-closed 503 khi thiếu khoá và dùng chung sổ khoá brute-force với `/api/theo_doi`."""
    monkeypatch.setattr(td, "_failed_attempts", OrderedDict())
    app = FastAPI()
    app.include_router(td.router)
    client = TestClient(app)

    monkeypatch.delenv(td.MONITORING_KEY_ENV, raising=False)
    assert client.get("/api/theo_doi", headers={td.MONITORING_KEY_HEADER: KHOA_GIA}).status_code == 404
    for method, path in (
        ("GET", "/api/theo_doi/llm_turns"),
        ("GET", "/api/theo_doi/traces/tr_abc/detail"),
        ("GET", "/api/theo_doi/knowledge_gaps"),
        ("GET", "/api/theo_doi/knowledge_gaps/de_xuat.md"),
        ("GET", "/api/theo_doi/qr_scans"),
        ("POST", "/api/theo_doi/partners/116/token"),
        ("POST", "/api/theo_doi/partners/116/revoke"),
    ):
        resp = client.request(method, path, headers={td.MONITORING_KEY_HEADER: KHOA_GIA})
        assert resp.status_code == 503, (method, path, resp.status_code)
        assert resp.headers.get("cache-control") == "no-store"

    monkeypatch.setenv(td.MONITORING_KEY_ENV, KHOA_GIA)
    sai = {td.MONITORING_KEY_HEADER: KHOA_GIA + "x"}
    dung = {td.MONITORING_KEY_HEADER: KHOA_GIA}
    for path in (
        "/api/theo_doi/llm_turns",
        "/api/theo_doi/knowledge_gaps",
        "/api/theo_doi/qr_scans",
        "/api/theo_doi/knowledge_gaps/de_xuat.md",
        "/api/theo_doi/llm_turns",
    ):
        assert client.get(path, headers=sai).status_code == 403
    blocked = client.get("/api/theo_doi", headers=dung)
    assert blocked.status_code == 429 and int(blocked.headers["retry-after"]) >= 1


def test_pa1_local_bypass_strict_loopback_only_and_blocks_proxy_spoof(monkeypatch):
    """PA1: `HUE_THEO_DOI_KHONG_KHOA_LOCAL` chỉ cho qua trực tiếp loopback không có header proxy; mọi trường hợp khác fail-closed."""
    monkeypatch.setattr(td, "_failed_attempts", OrderedDict())

    def _req(host: str | None, headers: dict[str, str] | None = None) -> Request:
        raw_headers = [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in (headers or {}).items()]
        scope = {
            "type": "http",
            "method": "GET",
            "path": "/api/theo_doi/traces",
            "headers": raw_headers,
            "client": (host, 54321) if host is not None else None,
        }
        return Request(scope)

    # 1) Mặc định TẮT -> kể cả 127.0.0.1 vẫn bị chặn 503 (chưa đặt khóa) / 403 (đã đặt khóa)
    monkeypatch.delenv(td.MONITORING_LOCAL_BYPASS_ENV, raising=False)
    monkeypatch.delenv(td.MONITORING_KEY_ENV, raising=False)
    assert td._check_monitoring_auth(_req("127.0.0.1"), disabled_status=503).status_code == 503
    monkeypatch.setenv(td.MONITORING_LOCAL_BYPASS_ENV, "0")
    assert td._check_monitoring_auth(_req("127.0.0.1"), disabled_status=503).status_code == 503
    monkeypatch.setenv(td.MONITORING_KEY_ENV, KHOA_GIA)
    assert td._check_monitoring_auth(_req("127.0.0.1"), disabled_status=503).status_code == 403

    # 2) Bật cờ ("1" / "true"): loopback trực tiếp đi qua cả khi HUE_KHOA_THEO_DOI chưa đặt hoặc đã đặt
    for flag_val in ("1", "true", "TRUE"):
        monkeypatch.setenv(td.MONITORING_LOCAL_BYPASS_ENV, flag_val)
        for key_val in (None, KHOA_GIA):
            if key_val is None:
                monkeypatch.delenv(td.MONITORING_KEY_ENV, raising=False)
            else:
                monkeypatch.setenv(td.MONITORING_KEY_ENV, key_val)
            for host in ("127.0.0.1", "::1", "localhost"):
                assert td._check_monitoring_auth(_req(host), disabled_status=503) is None, (flag_val, key_val, host)

    # 3) Proxy spoof trên loopback -> PHẢI chặn!
    monkeypatch.setenv(td.MONITORING_LOCAL_BYPASS_ENV, "1")
    monkeypatch.setenv(td.MONITORING_KEY_ENV, KHOA_GIA)
    for spoof_headers in (
        {"X-Forwarded-For": "203.0.113.9"},
        {"X-Forwarded-For": "127.0.0.1"},
        {"Forwarded": "for=203.0.113.9"},
        {"X-Real-IP": "203.0.113.9"},
        {"X-Forwarded-For": ""},
    ):
        td._failed_attempts.clear()
        denied = td._check_monitoring_auth(_req("127.0.0.1", spoof_headers), disabled_status=503)
        assert denied is not None and denied.status_code == 403, spoof_headers

    # 4) IP ngoài / client=None -> PHẢI chặn dù cờ đang bật!
    for bad_host in ("203.0.113.10", "10.0.0.5", "testclient", None):
        td._failed_attempts.clear()
        denied = td._check_monitoring_auth(_req(bad_host), disabled_status=503)
        assert denied is not None and denied.status_code == 403, bad_host

    # 5) Khi chưa đặt khóa trên non-local dù cờ bật -> vẫn fail-closed 404/503
    monkeypatch.delenv(td.MONITORING_KEY_ENV, raising=False)
    assert td._check_monitoring_auth(_req("203.0.113.10"), disabled_status=503).status_code == 503
    assert td._check_monitoring_auth(_req("203.0.113.10"), disabled_status=404).status_code == 404
    assert td._check_monitoring_auth(_req("127.0.0.1", {"X-Forwarded-For": "1.2.3.4"}), disabled_status=503).status_code == 503


def test_classify_turn_does_not_mask_refusal_when_sua_lich_zero_actions():
    """T1_20: `sua_lich.n_hanh_dong=0` + `refusal=True` không bị xếp nhầm vào cột `lich`."""
    assert td._classify_turn({
        "outcome": "success",
        "refusal": True,
        "has_web_section": False,
        "web_outcome": "khong_tin_cay",
        "sua_lich": {"n_hanh_dong": 0},
    }) == "tu_choi"
    assert td._classify_turn({
        "outcome": "success",
        "refusal": False,
        "sua_lich": {"n_hanh_dong": 1, "n_ap": 1},
    }) == "lich"
    assert td._classify_turn({
        "outcome": "success",
        "refusal": False,
        "sua_lich": {"n_ap": 1},
    }) == "lich"


def test_empty_header_probe_does_not_trigger_lockout_but_respects_existing_lock(monkeypatch):
    """Dò chế độ không header / header rỗng khi F5 `#/theo-doi` trả 403 nhưng không khoá IP; khi IP đã bị khoá vẫn trả 429."""
    monkeypatch.setattr(td, "_failed_attempts", OrderedDict())
    monkeypatch.delenv(td.MONITORING_LOCAL_BYPASS_ENV, raising=False)
    monkeypatch.setenv(td.MONITORING_KEY_ENV, KHOA_GIA)
    app = FastAPI()
    app.include_router(td.router)
    client = TestClient(app)

    for i in range(10):
        headers = {} if i % 2 == 0 else {td.MONITORING_KEY_HEADER: ""}
        resp = client.get("/api/theo_doi/runtime", headers=headers)
        assert resp.status_code == 403
        assert resp.headers.get("cache-control") == "no-store"
    assert not td._failed_attempts
    assert client.get("/api/theo_doi/runtime", headers={td.MONITORING_KEY_HEADER: KHOA_GIA}).status_code == 200

    sai = {td.MONITORING_KEY_HEADER: KHOA_GIA + "x"}
    for _ in range(td.MAX_WRONG_KEY_ATTEMPTS):
        assert client.get("/api/theo_doi/runtime", headers=sai).status_code == 403
    blocked_empty = client.get("/api/theo_doi/runtime")
    blocked_right = client.get("/api/theo_doi/runtime", headers={td.MONITORING_KEY_HEADER: KHOA_GIA})
    assert blocked_empty.status_code == 429 and int(blocked_empty.headers["retry-after"]) >= 1
    assert blocked_right.status_code == 429 and int(blocked_right.headers["retry-after"]) >= 1
