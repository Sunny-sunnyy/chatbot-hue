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
