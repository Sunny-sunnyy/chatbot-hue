"""Offline tests (0 USD) for Chặng 3.2b — `Y26` Cẩm nang QR homestay."""
import dataclasses
import json
import logging
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from api.app import create_app
from api.share_link import PUBLIC_BASE_URL_ENV
from api.state_sqlite import StateSQLite
from core.settings_loader import load_settings
from fastapi.testclient import TestClient
from llm import itinerary_lodging as ltl
from llm.assistant import AssistantFlags

REPO_ROOT = Path(__file__).resolve().parents[2]
PUBLIC_DIR = REPO_ROOT / "frontend" / "public"
MA_RE = re.compile(r"\A[a-z0-9_-]+\Z")
VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
MISSING_COORD_INDICES = (29, 33, 71, 81, 87, 106, 123, 125, 126, 133)


@pytest.fixture(scope="module")
def full_flags() -> AssistantFlags:
    settings = load_settings(validate_private_paths=False)
    return AssistantFlags.from_settings(settings)


def _make_client(flags, *, state_db=None) -> tuple[object, TestClient]:
    app = create_app()
    app.state.assistant_flags = flags
    app.state.state_db = state_db
    return app, TestClient(app)


def test_ma_co_so_covers_all_176_uniquely_and_trang_cho_o_includes_ma(full_flags):
    bang = full_flags.luu_tru_bang
    co_so = bang["co_so"]
    assert len(co_so) == 176

    mas = [ltl.ma_co_so(idx, item) for idx, item in enumerate(co_so)]
    assert len(set(mas)) == 176
    assert all(MA_RE.fullmatch(ma) for ma in mas)
    assert mas[0] == "116"
    assert co_so[135]["ma_nguon"] is None and mas[135] == "cho-o-135"

    homestays = [(idx, item) for idx, item in enumerate(co_so) if item["xep_hang"] == ltl.HANG_HOMESTAY]
    assert len(homestays) == 40
    assert all(ltl.ma_co_so(idx, item) == item["ma_nguon"] for idx, item in homestays)
    assert "d058ba95-3ef4-436b-b099-36bbf3f4cde7" in set(mas)

    for bad in (None, "", "BAD", "a/b", "../x", "abc\n", "a b", 123):
        assert ltl.ma_co_so(7, {"ma_nguon": bad}) == "cho-o-7"

    expected_by_key = {(item["ten"], item.get("dia_chi")): mas[idx] for idx, item in enumerate(co_so)}
    page = ltl.trang_cho_o(bang)
    rendered = [entry for group in page["nhom"] for tier in group["muc"] for entry in tier["co_so"]]
    assert len(rendered) == 176
    for entry in rendered:
        assert entry["ma"] == expected_by_key[(entry["ten"], entry["dia_chi"])]

    _, client = _make_client(full_flags)
    resp = client.get("/api/cho_o")
    assert resp.status_code == 200
    api_items = [entry for group in resp.json()["nhom"] for tier in group["muc"] for entry in tier["co_so"]]
    gloria = next(item for item in api_items if "SBH Gloria" in item["ten"])
    assert gloria["ma"] == "cho-o-135"


@pytest.mark.parametrize(
    ("ma", "expect_homestay"),
    [
        ("d058ba95-3ef4-436b-b099-36bbf3f4cde7", True),
        ("cho-o-135", False),
    ],
)
def test_cam_nang_with_coords_returns_5_quan_4_diem_sorted_and_clean(full_flags, monkeypatch, ma, expect_homestay):
    monkeypatch.delenv(PUBLIC_BASE_URL_ENV, raising=False)
    _, client = _make_client(full_flags)
    map_data = client.get("/api/ban_do").json()
    map_cho_o_ids = {item["id"] for item in map_data["cho_o"]}
    map_quan_ids = {item["id"] for item in map_data["quan"]}
    map_diem_ids = {item["id"] for item in map_data["diem"]}

    resp = client.get(f"/api/cam_nang/{ma}")
    assert resp.status_code == 200
    body = resp.json()
    assert set(body) == {
        "co_so",
        "che_do_goi_y",
        "ghi_chu_vi_tri",
        "loi_chao_doi_tac",
        "quan_gan",
        "diem_gan",
        "url_chia_se",
        "qr_png_url",
    }

    co_so = body["co_so"]
    assert set(co_so) == {
        "ma",
        "ten",
        "xep_hang",
        "loai_hinh",
        "la_homestay",
        "dia_chi",
        "khu",
        "ten_khu",
        "anh",
        "co_toa_do",
        "ban_do_id",
        "map_url",
    }
    assert co_so["ma"] == ma
    assert co_so["la_homestay"] is expect_homestay
    assert co_so["co_toa_do"] is True
    assert co_so["ban_do_id"] in map_cho_o_ids
    assert co_so["map_url"].startswith(ltl.MAP_BASE)
    assert co_so["ten_khu"] == ltl.TEN_KHU[co_so["khu"]]

    assert body["che_do_goi_y"] == "toa_do"
    assert body["ghi_chu_vi_tri"] is None
    assert body["qr_png_url"] == f"/api/cam_nang/{ma}/qr.png"
    assert body["url_chia_se"] == f"http://testserver/?noi_o={ma}&nguon=qr"

    quan_gan = body["quan_gan"]
    diem_gan = body["diem_gan"]
    assert len(quan_gan) == 5
    assert len(diem_gan) == 4

    seen_names: set[str] = set()
    for q in quan_gan:
        assert set(q) == {"id", "ten", "loai", "dia_chi", "km", "bai_id", "anh"}
        assert q["id"] in map_quan_ids
        assert q["loai"] in ("quan_an", "ca_phe")
        assert isinstance(q["km"], (int, float)) and q["km"] == round(q["km"], 1)
        norm = " ".join(q["ten"].split()).casefold()
        assert norm not in seen_names
        seen_names.add(norm)
        if q["anh"] is not None:
            assert q["anh"].startswith("/anh/") and q["anh"].endswith(".jpg") and ".." not in q["anh"]
            assert (PUBLIC_DIR / q["anh"].lstrip("/")).is_file()

    for d in diem_gan:
        assert set(d) == {"id", "ten", "loai", "km", "bai_id", "anh"}
        assert d["id"] in map_diem_ids
        assert isinstance(d["loai"], list)
        assert isinstance(d["km"], (int, float)) and d["km"] == round(d["km"], 1)
        if d["anh"] is not None:
            assert d["anh"].startswith("/anh/") and d["anh"].endswith(".jpg") and ".." not in d["anh"]
            assert (PUBLIC_DIR / d["anh"].lstrip("/")).is_file()

    assert [q["km"] for q in quan_gan] == sorted(q["km"] for q in quan_gan)
    assert [d["km"] for d in diem_gan] == sorted(d["km"] for d in diem_gan)

    dumped = json.dumps(body, ensure_ascii=False).lower()
    for forbidden in ("booking.com", "agoda", "traveloka", "tac_gia", "giay_phep"):
        assert forbidden not in dumped


def test_cam_nang_without_coords_falls_back_to_khu_vuc(full_flags):
    co_so_list = full_flags.luu_tru_bang["co_so"]
    _, client = _make_client(full_flags)
    for idx in MISSING_COORD_INDICES:
        ma = ltl.ma_co_so(idx, co_so_list[idx])
        resp = client.get(f"/api/cam_nang/{ma}")
        assert resp.status_code == 200
        body = resp.json()
        assert body["che_do_goi_y"] == "khu_vuc"
        assert body["ghi_chu_vi_tri"] == "Gợi ý theo khu vực (chưa có tọa độ chính xác)"
        assert body["co_so"]["co_toa_do"] is False
        assert body["co_so"]["ban_do_id"] is None
        assert 1 <= len(body["quan_gan"]) <= 5
        assert 1 <= len(body["diem_gan"]) <= 4
        assert all(q["km"] is None for q in body["quan_gan"])
        assert all(d["km"] is None for d in body["diem_gan"])


def test_cam_nang_khu_vuc_separates_coastal_phia_bien(full_flags):
    co_so_list = full_flags.luu_tru_bang["co_so"]
    cum_by_id = {p["id"]: p.get("cum") for p in full_flags.bang_lich_v2.diem}
    _, client = _make_client(full_flags)

    for idx in (71, 106):
        assert co_so_list[idx]["phia_bien"] == "nam"
        ma = ltl.ma_co_so(idx, co_so_list[idx])
        body = client.get(f"/api/cam_nang/{ma}").json()
        assert body["che_do_goi_y"] == "khu_vuc"
        assert len(body["diem_gan"]) == 4
        assert {cum_by_id[d["id"]] for d in body["diem_gan"]} == {"nam_xa"}
        # `nam_xa` hiện có 0 quán kho ⇒ lùi có kiểm soát sang cùng khu ven biển (`dong_bien`)
        assert len(body["quan_gan"]) == 2 and all(q["km"] is None for q in body["quan_gan"])

    for idx in (81, 126):
        assert co_so_list[idx]["phia_bien"] == "bac"
        ma = ltl.ma_co_so(idx, co_so_list[idx])
        body = client.get(f"/api/cam_nang/{ma}").json()
        assert body["che_do_goi_y"] == "khu_vuc"
        assert len(body["diem_gan"]) == 3
        assert {cum_by_id[d["id"]] for d in body["diem_gan"]} == {"dong_bien"}
        assert len(body["quan_gan"]) == 2 and all(q["km"] is None for q in body["quan_gan"])


def test_cam_nang_dedups_duplicate_quan_names_and_falls_back_to_khu_loi():
    flags = SimpleNamespace(
        luu_tru_lich=True,
        ban_do_lich=True,
        luu_tru_bang={
            "cum_ve_khu": {"bo_nam": ltl.KHU_LOI, "dong_bien": ltl.KHU_BIEN},
            "co_so": [
                {
                    "ten": "Nhà gần",
                    "xep_hang": "Homestay",
                    "loai_hinh": "Homestay",
                    "khu": ltl.KHU_LOI,
                    "ma_nguon": "nha-gan",
                    "toa_do": [16.465, 107.590],
                },
                {
                    "ten": "Nhà biển không tọa độ",
                    "xep_hang": "2 sao",
                    "loai_hinh": "Khách sạn",
                    "khu": ltl.KHU_BIEN,
                    "ma_nguon": "nha-bien",
                },
            ],
        },
        quan_bang={
            "bo_nam": [
                {
                    "ten": "Quán Trùng",
                    "loai": "quan_an",
                    "cum": "bo_nam",
                    "nguon": "kho",
                    "toa": [16.490, 107.610],
                    "bai_id": "foods/a.md",
                },
                {
                    "ten": "quán   trùng",
                    "loai": "quan_an",
                    "cum": "bo_nam",
                    "nguon": "kho",
                    "toa": [16.466, 107.591],
                    "bai_id": "foods/b.md",
                },
            ]
        },
        bang_lich_v2=SimpleNamespace(
            diem=[{"id": "d1", "ten": "Điểm Lõi", "cum": "bo_nam", "loai": ["di_tich"], "nguon": "heritages/x.md"}]
        ),
        bang_lich=None,
        toa_do_lich={"d1": [16.470, 107.580]},
        anh_lich_bang={"d1": {"src": "/anh/lich/../bi_mat.jpg", "tac_gia": "X"}},
    )
    _, client = _make_client(flags)

    near = client.get("/api/cam_nang/nha-gan").json()
    assert len(near["quan_gan"]) == 1
    assert near["quan_gan"][0]["bai_id"] == "foods/b.md"
    assert near["diem_gan"][0]["anh"] is None

    fb = client.get("/api/cam_nang/nha-bien").json()
    assert fb["che_do_goi_y"] == "khu_vuc"
    assert len(fb["quan_gan"]) == 1 and fb["quan_gan"][0]["km"] is None
    assert len(fb["diem_gan"]) == 1 and fb["diem_gan"][0]["km"] is None


@pytest.mark.parametrize(
    "bad_ma",
    [
        "khong-ton-tai",
        "116-extra",
        "CHO-O-135",
        "../etc",
        "..%2Fetc",
        "<script>alert(1)</script>",
        "%3Cscript%3E",
        "a" * 200,
    ],
)
def test_cam_nang_rejects_unknown_ma_without_reflection(full_flags, bad_ma):
    _, client = _make_client(full_flags)
    for path in (f"/api/cam_nang/{bad_ma}", f"/api/cam_nang/{bad_ma}/qr.png"):
        resp = client.get(path)
        assert resp.status_code == 404, (path, resp.status_code)
        low = resp.text.lower()
        for token in ("khong-ton-tai", "script", "cho-o-135", "etc", "alert"):
            assert token not in low


def test_cam_nang_404_when_flag_disabled(full_flags):
    disabled = dataclasses.replace(full_flags, luu_tru_lich=False)
    _, client = _make_client(disabled)
    assert client.get("/api/cam_nang/116").status_code == 404
    assert client.get("/api/cam_nang/116/qr.png").status_code == 404


def test_cam_nang_qr_scan_counter_is_zero_pii_and_fail_open(full_flags, tmp_path, caplog):
    db_file = tmp_path / "hue_state.sqlite3"
    db = StateSQLite(db_file)
    try:
        cols = [row[1] for row in db._conn.execute("PRAGMA table_info(qr_scans)").fetchall()]
        assert cols == ["ma", "ngay", "luot"]

        _, client = _make_client(full_flags, state_db=db)
        plain = client.get("/api/cam_nang/116")
        assert plain.status_code == 200 and plain.headers.get("cache-control") != "no-store"
        assert client.get("/api/cam_nang/116?nguon=share").status_code == 200
        assert client.get("/api/cam_nang/116?nguon=QR").status_code == 200
        assert client.get("/api/cam_nang/116/qr.png").status_code == 200
        assert client.get("/api/cam_nang/khong-ton-tai?nguon=qr").status_code == 404
        assert db.list_qr_scans() == []

        headers = {"User-Agent": "SecretUA/9.9", "X-Forwarded-For": "203.0.113.42"}
        client.cookies.set("conversation_id", "secret-cid")
        qr_hit = client.get("/api/cam_nang/116?nguon=qr", headers=headers)
        assert qr_hit.status_code == 200 and qr_hit.headers.get("cache-control") == "no-store"
        assert client.get("/api/cam_nang/116?nguon=qr", headers=headers).status_code == 200
        assert client.get("/api/cam_nang/cho-o-135?nguon=qr", headers=headers).status_code == 200

        today_vn = datetime.now(VN_TZ).date().isoformat()
        assert db.list_qr_scans(ma="116") == [{"ma": "116", "ngay": today_vn, "luot": 2}]
        assert db.list_qr_scans(ma="cho-o-135") == [{"ma": "cho-o-135", "ngay": today_vn, "luot": 1}]

        db.increment_qr_scan("116", "2026-12-01")
        db.increment_qr_scan("116", "2026-12-03")
        db.increment_qr_scan("cho-o-135", "2026-12-03")
        db.increment_qr_scan("116", "2026-12-02")
        recent_2_days = db.list_qr_scans(limit_days=2)
        assert [row["ngay"] for row in recent_2_days] == [today_vn, today_vn, "2026-12-03", "2026-12-03"]
        assert [row["ngay"] for row in db.list_qr_scans(ma="116", limit_days=2)] == [today_vn, "2026-12-03"]
        assert db.list_qr_scans(limit_days=0) == []
        assert db.list_qr_scans(limit_days=-5) == []
        assert db.list_qr_scans(limit_days="abc") == []
        assert db.list_qr_scans(limit_days=None) == []
    finally:
        db.close()

    raw_bytes = db_file.read_bytes()
    for secret in (b"SecretUA", b"203.0.113.42", b"secret-cid"):
        assert secret not in raw_bytes

    reopened = sqlite3.connect(str(db_file))
    try:
        count = reopened.execute("SELECT luot FROM qr_scans WHERE ma = '116' AND ngay = ?", (today_vn,)).fetchone()[0]
        assert count == 2
    finally:
        reopened.close()

    # None state_db and broken state_db both fail open without breaking GET 200
    _, no_db_client = _make_client(full_flags, state_db=None)
    assert no_db_client.get("/api/cam_nang/116?nguon=qr").status_code == 200

    class BrokenDB:
        def increment_qr_scan(self, ma: str, ngay: str) -> None:
            raise RuntimeError("disk full")

    _, broken_client = _make_client(full_flags, state_db=BrokenDB())
    with caplog.at_level(logging.WARNING, logger="api"):
        assert broken_client.get("/api/cam_nang/116?nguon=qr").status_code == 200
    assert any("QR scan" in rec.message for rec in caplog.records)


def test_cam_nang_qr_png_public_base_url_and_middlewares(full_flags, monkeypatch):
    monkeypatch.delenv(PUBLIC_BASE_URL_ENV, raising=False)
    monkeypatch.setenv("HUE_LUOT_MOI_NGAY", "1")
    _, client = _make_client(full_flags)

    qr_default = client.get("/api/cam_nang/116/qr.png", headers={"Sec-Fetch-Site": "cross-site"})
    assert qr_default.status_code == 200
    assert qr_default.headers["content-type"] == "image/png"
    assert qr_default.headers["cache-control"] == "private, max-age=3600"
    assert qr_default.headers["vary"] == "Host"
    assert qr_default.content.startswith(b"\x89PNG\r\n\x1a\n")

    # Repeated cross-site GETs are not blocked by CrossSitePostGuardMiddleware or RateLimitMiddleware
    for _ in range(3):
        res = client.get("/api/cam_nang/116?nguon=qr", headers={"Sec-Fetch-Site": "cross-site"})
        assert res.status_code == 200

    monkeypatch.setenv(PUBLIC_BASE_URL_ENV, "https://hue.id.vn/")
    info_pub = client.get("/api/cam_nang/116").json()
    assert info_pub["url_chia_se"] == "https://hue.id.vn/?noi_o=116&nguon=qr"
    qr_pub = client.get("/api/cam_nang/116/qr.png")
    assert qr_pub.status_code == 200 and qr_pub.content.startswith(b"\x89PNG\r\n\x1a\n")
    assert qr_pub.content != qr_default.content

    for bad_url in ("javascript:alert(1)", "ftp://evil.invalid", "/relative", "data:text/html,hi"):
        monkeypatch.setenv(PUBLIC_BASE_URL_ENV, bad_url)
        info_bad = client.get("/api/cam_nang/116").json()
        assert info_bad["url_chia_se"] == "http://testserver/?noi_o=116&nguon=qr", bad_url


def test_be05_record_qr_scan_runs_off_event_loop_thread_in_sync_sqlite_mode(full_flags, tmp_path):
    import asyncio
    import inspect
    import threading

    import httpx
    from api.routes import portal

    assert inspect.iscoroutinefunction(portal._record_qr_scan)

    started = threading.Event()
    release = threading.Event()
    recorded: list[tuple[str, str, int]] = []

    class SlowSyncDB:
        def increment_qr_scan(self, ma: str, ngay: str) -> None:
            recorded.append((ma, ngay, threading.get_ident()))
            started.set()
            assert release.wait(timeout=2.0)

    async def _run_non_blocking_check():
        loop_tid = threading.get_ident()
        fake_req = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(state_db=SlowSyncDB())))
        task = asyncio.create_task(portal._record_qr_scan(fake_req, "116"))

        # Chờ worker thread vào increment_qr_scan mà không chặn event loop
        other_ticks = 0
        while not started.is_set() and other_ticks < 200:
            other_ticks += 1
            await asyncio.sleep(0.005)
        assert started.is_set(), "increment_qr_scan phải chạy trong worker thread song song với event loop"

        # Khi increment_qr_scan đang bị khóa, coroutine khác trên cùng event loop vẫn tiến triển bình thường
        other_done = False

        async def _other_coro():
            nonlocal other_done
            await asyncio.sleep(0)
            other_done = True

        await _other_coro()
        assert other_done is True
        release.set()
        await task
        assert len(recorded) == 1
        assert recorded[0][0] == "116"
        assert recorded[0][2] != loop_tid

    asyncio.run(_run_non_blocking_check())

    # End-to-end với StateSQLite(async_writes=False) qua ASGI thật
    db = StateSQLite(tmp_path / "sync_qr.sqlite3", async_writes=False)
    try:
        app = create_app()
        app.state.assistant_flags = full_flags
        app.state.state_db = db

        async def _call_route():
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
                resp = await client.get("/api/cam_nang/116?nguon=qr")
                assert resp.status_code == 200
                assert resp.headers.get("cache-control") == "no-store"

        asyncio.run(_call_route())
        today_vn = datetime.now(VN_TZ).date().isoformat()
        assert db.list_qr_scans(ma="116") == [{"ma": "116", "ngay": today_vn, "luot": 1}]
    finally:
        db.close()
