"""Hồi quy Đợt 9 sau soát 6.2 Sol (P1-1..P1-5, P2-1 — 0 USD): atomic `lich_rev`, khoá phiên, commit trước `done`, semaphore `anh`/`pptx`."""
import asyncio
import copy
import dataclasses
import datetime as dt
import io
import json
import threading
import time
from types import SimpleNamespace

from fastapi import FastAPI
import httpx
from PIL import Image
import pytest

from api.concurrency import PerLoopSemaphore
from api.conversations import ConversationStore
from api.routes import chat as r_chat
from api.routes import export as r_xuat
from api.routes import images as r_anh
from api.routes.export import router as xuat_router
from llm.assistant import AnswerTrace, AssistantFlags
from test_schedule_edit import B, V2, _lich


FLAGS = dataclasses.replace(
    V2,
    sua_lich_v2=True,
    sua_lich_hoan_tac=True,
    xuat_pptx=True,
    xuat_nang_cao=True,
    slide_designer=False,
)


def _sample_jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (120, 80, 40)).save(buf, format="JPEG")
    return buf.getvalue()


def test_atomic_lay_lich_va_rev_and_hoan_tac_voi_rev():
    _, a = _lich(ngay=dt.date(2026, 12, 10))
    from llm import itinerary_v2 as lt2
    from llm import schedule_edit as sl

    ten = B.theo_id[lt2.diem_v2(a["khung"])[0]]["ten"]
    kq = sl.ap(B, a, [sl.HanhDong(loai="bo_diem", ten=ten)])
    assert kq["da_ap"]
    b = kq["luu"]
    dong = tuple(d["cau"] for d in sl.thay_doi(B, kq) if d["duoc"])

    store = ConversationStore(len)
    cid = store.ensure(None)
    assert store.get_itinerary_and_rev(cid) == (None, None)

    rev1 = store.save_itinerary(cid, copy.deepcopy(a))
    luu1, got_rev1 = store.get_itinerary_and_rev(cid)
    assert luu1 is not None and got_rev1 == rev1

    from api.conversations import itinerary_signature

    rev2 = store.save_itinerary(cid, copy.deepcopy(b), truoc=copy.deepcopy(a), dong=dong)
    luu2, got_rev2 = store.get_itinerary_and_rev(cid)
    assert got_rev2 == rev2 != rev1

    ra = store.undo_with_rev(cid, itinerary_signature(b))
    assert ra is not None
    luu3, dong3, rev3 = ra
    assert dong3 == dong and rev3 != rev2 and store.get_itinerary_and_rev(cid)[1] == rev3 and luu3 is not None


def test_lay_lock_across_event_loops_and_cleanup():
    store = ConversationStore(len, max_conversations=2)
    cid1 = store.ensure(None)
    cid2 = store.ensure(None)

    async def _use_lock(cid: str):
        lock = store.get_lock(cid)
        async with lock:
            return id(lock)

    # Hai event loop liên tiếp dùng cùng store không văng RuntimeError
    assert asyncio.run(_use_lock(cid1)) > 0
    assert asyncio.run(_use_lock(cid1)) > 0

    store.get_lock(cid2)
    assert len(store._locks) >= 1
    store.reset(cid2)
    assert cid2 not in store._locks

    c_a = store.ensure(None)
    c_b = store.ensure(None)
    asyncio.run(_use_lock(c_a))
    c_c = store.ensure(None)  # đẩy c_a khỏi kho (max_conversations=2)
    assert c_b in store._items and c_c in store._items
    assert c_a not in store._locks


def test_stream_commits_lich_before_done_event_and_releases_lock_on_close():
    store = ConversationStore(len)
    cid = store.ensure(None)
    _, luu_a = _lich(ngay=dt.date(2026, 12, 10))
    trace = AnswerTrace()
    metrics = {"first_event_ms": None, "first_text_ms": None, "outcome": "success"}

    commits = []

    def _commit():
        rev = store.save_itinerary(cid, copy.deepcopy(luu_a))
        trace.lich_v2["lich"]["lich_rev"] = rev
        commits.append(rev)

    async def _fake_turn():
        trace.lich_v2 = {"lich": {"ngay": [], "tham_so": {"ngay_di": None}}, "cau_muc": {}, "an_toan": None, "loi_khung": []}
        trace.answer = "Đã lập lịch [1]."
        trace.cited = ()
        yield ("delta", "Đã lập lịch [1].")

    async def _run():
        conv_lock = store.get_lock(cid)
        gen = r_chat.stream_answer_events(
            _fake_turn(),
            trace,
            metrics,
            time.perf_counter(),
            commit_truoc_done=_commit,
            conv_lock=conv_lock,
        )
        seen_rev_at_done = None
        async for raw in gen:
            text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
            if text.startswith("event: done\n"):
                seen_rev_at_done = (trace.lich_v2["lich"]["lich_rev"], store.get_itinerary_rev(cid))
                break
        await gen.aclose()
        assert not conv_lock.locked()
        return seen_rev_at_done

    rev_payload, rev_store = asyncio.run(_run())
    assert rev_payload == rev_store and len(commits) == 1

    # Kiểm tra đóng giữa chừng (abort) cũng nhả conv_lock
    async def _abort():
        conv_lock = store.get_lock(cid)
        gen = r_chat.stream_answer_events(_fake_turn(), AnswerTrace(), dict(metrics), time.perf_counter(), conv_lock=conv_lock)
        await anext(gen)
        assert conv_lock.locked()
        await gen.aclose()
        assert not conv_lock.locked()

    asyncio.run(_abort())


def test_post_pptx_reads_json_before_atomic_rev_check(monkeypatch):
    app = FastAPI()
    app.include_router(xuat_router)
    flags = dataclasses.replace(
        FLAGS,
        slide_designer=True,
        slide_designer_cfg={"use_llm": True, "timeout_seconds": 30, "max_retries": 0, "fallback_code_only": True},
    )
    app.state.assistant_flags = flags
    store = ConversationStore(len)
    app.state.conversations = store
    cid = store.ensure(None)
    _, luu_a = _lich(ngay=dt.date(2026, 12, 10))
    _, luu_b = _lich(ngay=dt.date(2026, 12, 11))
    rev1 = store.save_itinerary(cid, copy.deepcopy(luu_a))

    orig_json = httpx.Request  # giữ nguyên, vá Request.json của starlette trên route

    from starlette.requests import Request as StarletteRequest

    orig_req_json = StarletteRequest.json

    async def _mutating_json(self):
        # Giả lập một request khác vừa commit lịch mới trong lúc server đang đọc body JSON
        store.save_itinerary(cid, copy.deepcopy(luu_b))
        return {"rev": rev1}

    monkeypatch.setattr(StarletteRequest, "json", _mutating_json)

    async def _go():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver", cookies={r_chat.CONVERSATION_COOKIE: cid}) as client:
            return await client.post("/api/lich/pptx", content=b"{}", headers={"content-type": "application/json"})

    resp = asyncio.run(_go())
    monkeypatch.setattr(StarletteRequest, "json", orig_req_json)
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "lich_da_cu"


def test_anh_semaphore_bounds_concurrency_and_times_out_503(monkeypatch):
    app = FastAPI()
    app.include_router(r_anh.router)
    app.state.generator = SimpleNamespace()
    app.state.anh = {
        "max_bytes": 5_000_000,
        "max_pixels": 4_000_000,
        "canh_dai": 1024,
        "timeout": 5.0,
        "agent": object(),
        "danh_sach": [],
    }

    entered = threading.Event()
    release = threading.Event()

    def _slow_prep(data, **kw):
        entered.set()
        release.wait(timeout=2.0)
        return data, 64, 64

    async def _fake_doan_ten(*a, **kw):
        return ["dai_noi"], {"n_llm_calls": 1, "input_tokens": 10, "cached_tokens": 0, "output_tokens": 5, "reasoning_tokens": 0, "usd": 0.0}

    monkeypatch.setattr(r_anh, "chuan_bi_anh", _slow_prep)
    monkeypatch.setattr(r_anh, "doan_ten", _fake_doan_ten)
    monkeypatch.setattr(r_anh, "IMAGE_SEMAPHORE", PerLoopSemaphore(1))
    monkeypatch.setattr(r_anh, "IMAGE_SEMAPHORE_TIMEOUT_S", 0.05)

    jpeg = _sample_jpeg_bytes()
    headers = {"content-type": "image/jpeg", "origin": "http://testserver", "sec-fetch-site": "same-origin"}

    async def _go():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            t1 = asyncio.create_task(client.post("/api/anh/ung_vien", content=jpeg, headers=headers))
            await asyncio.to_thread(entered.wait, 1.0)
            r2 = await client.post("/api/anh/ung_vien", content=jpeg, headers=headers)
            release.set()
            r1 = await t1
            return r1, r2

    r1, r2 = asyncio.run(_go())
    assert r1.status_code == 200
    assert r2.status_code == 503 and r2.json()["error"]["code"] == "service_busy"


def test_pptx_offloads_to_thread_under_semaphore(monkeypatch):
    app = FastAPI()
    app.include_router(xuat_router)
    app.state.assistant_flags = FLAGS
    store = ConversationStore(len)
    app.state.conversations = store
    cid = store.ensure(None)
    _, luu_a = _lich(ngay=dt.date(2026, 12, 10))
    rev = store.save_itinerary(cid, copy.deepcopy(luu_a))

    main_tid = threading.get_ident()
    seen_tids = []
    in_flight = 0
    max_in_flight = 0
    lock = threading.Lock()

    def _fake_dung_pptx(trang, thu_muc):
        nonlocal in_flight, max_in_flight
        seen_tids.append(threading.get_ident())
        with lock:
            in_flight += 1
            max_in_flight = max(max_in_flight, in_flight)
        time.sleep(0.05)
        with lock:
            in_flight -= 1
        return b"PK-FAKE-PPTX"

    monkeypatch.setattr(r_xuat, "build_pptx", _fake_dung_pptx)
    monkeypatch.setattr(r_xuat, "PPTX_SEMAPHORE", PerLoopSemaphore(1))

    async def _go():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver", cookies={r_chat.CONVERSATION_COOKIE: cid}) as client:
            return await asyncio.gather(
                client.get(f"/api/lich/pptx?rev={rev}"),
                client.get(f"/api/lich/pptx?rev={rev}"),
            )

    r1, r2 = asyncio.run(_go())
    assert r1.status_code == 200 and r2.status_code == 200
    assert all(tid != main_tid for tid in seen_tids) and max_in_flight == 1


def test_real_semaphores_and_conv_lock_survive_contention_across_two_asyncio_runs(monkeypatch):
    """Kiểm định không monkeypatch đè `IMAGE_SEMAPHORE` / `PPTX_SEMAPHORE`: 2 lần `asyncio.run(...)` liên tiếp có contention thật (3 coroutine) không văng lỗi loop."""
    assert isinstance(r_anh.IMAGE_SEMAPHORE, PerLoopSemaphore)
    assert isinstance(r_xuat.PPTX_SEMAPHORE, PerLoopSemaphore)

    app_anh = FastAPI()
    app_anh.include_router(r_anh.router)
    app_anh.state.generator = SimpleNamespace()
    app_anh.state.anh = {"max_bytes": 5_000_000, "max_pixels": 4_000_000, "canh_dai": 1024, "timeout": 5.0, "agent": object(), "danh_sach": []}

    anh_in_flight = 0
    anh_max = 0
    anh_lock = threading.Lock()

    def _prep(data, **kw):
        nonlocal anh_in_flight, anh_max
        with anh_lock:
            anh_in_flight += 1
            anh_max = max(anh_max, anh_in_flight)
        time.sleep(0.05)
        with anh_lock:
            anh_in_flight -= 1
        return data, 64, 64

    async def _doan_ten(*a, **kw):
        return ["dai_noi"], {"n_llm_calls": 1, "input_tokens": 10, "cached_tokens": 0, "output_tokens": 5, "reasoning_tokens": 0, "usd": 0.0}

    monkeypatch.setattr(r_anh, "chuan_bi_anh", _prep)
    monkeypatch.setattr(r_anh, "doan_ten", _doan_ten)

    jpeg = _sample_jpeg_bytes()
    headers = {"content-type": "image/jpeg", "origin": "http://testserver", "sec-fetch-site": "same-origin"}

    async def _run_anh_batch():
        transport = httpx.ASGITransport(app=app_anh)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            return await asyncio.gather(*(client.post("/api/anh/ung_vien", content=jpeg, headers=headers) for _ in range(3)))

    res_anh_1 = asyncio.run(_run_anh_batch())
    res_anh_2 = asyncio.run(_run_anh_batch())
    assert [r.status_code for r in res_anh_1] == [200, 200, 200]
    assert [r.status_code for r in res_anh_2] == [200, 200, 200]
    assert 1 <= anh_max <= r_anh.IMAGE_SEMAPHORE.limit

    app_pptx = FastAPI()
    app_pptx.include_router(xuat_router)
    app_pptx.state.assistant_flags = FLAGS
    store = ConversationStore(len)
    app_pptx.state.conversations = store
    cid = store.ensure(None)
    _, luu_a = _lich(ngay=dt.date(2026, 12, 10))
    rev = store.save_itinerary(cid, copy.deepcopy(luu_a))

    pptx_in_flight = 0
    pptx_max = 0
    pptx_lock = threading.Lock()

    def _pptx_slow(trang, thu_muc):
        nonlocal pptx_in_flight, pptx_max
        with pptx_lock:
            pptx_in_flight += 1
            pptx_max = max(pptx_max, pptx_in_flight)
        time.sleep(0.05)
        with pptx_lock:
            pptx_in_flight -= 1
        return b"PK-FAKE-PPTX"

    monkeypatch.setattr(r_xuat, "build_pptx", _pptx_slow)

    async def _run_pptx_batch():
        transport = httpx.ASGITransport(app=app_pptx)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver", cookies={r_chat.CONVERSATION_COOKIE: cid}) as client:
            return await asyncio.gather(*(client.get(f"/api/lich/pptx?rev={rev}") for _ in range(3)))

    res_pptx_1 = asyncio.run(_run_pptx_batch())
    res_pptx_2 = asyncio.run(_run_pptx_batch())
    assert [r.status_code for r in res_pptx_1] == [200, 200, 200]
    assert [r.status_code for r in res_pptx_2] == [200, 200, 200]
    assert 1 <= pptx_max <= r_xuat.PPTX_SEMAPHORE.limit

    # Contention trên cùng `cid` với ConversationStore.get_lock qua 2 lần asyncio.run liên tiếp
    async def _contend_conv():
        async def _step(i: int):
            async with store.get_lock(cid):
                await asyncio.sleep(0.01)
                return i

        return await asyncio.gather(_step(1), _step(2), _step(3))

    assert asyncio.run(_contend_conv()) == [1, 2, 3]
    assert asyncio.run(_contend_conv()) == [1, 2, 3]


def test_is_locked_and_needs_conversation_lock_waits_for_turn1():
    from api.route_deps import ChatRequest, needs_conversation_lock

    store = ConversationStore(len)
    cid = store.ensure(None)
    assert store.is_locked(cid) is False
    req = ChatRequest(query="Huế có gì vui?")

    async def _check():
        assert needs_conversation_lock(store, cid, req, FLAGS, req.query) is False
        async with store.get_lock(cid):
            assert store.is_locked(cid) is True
            assert needs_conversation_lock(store, cid, req, FLAGS, req.query) is True
        assert store.is_locked(cid) is False
        assert needs_conversation_lock(store, cid, req, FLAGS, req.query) is False

    asyncio.run(_check())


def test_noop_edit_with_safety_notice_preserves_lich_rev_and_chuan_bi_reuses_rev_lich_cu():
    from api.conversations import itinerary_signature
    from api.route_deps import save_turn_itinerary
    from llm import itinerary_v2 as lt2
    from llm import planning_service as ps
    from llm import schedule_edit as sl
    from llm import weather_forecast as tt
    from retrieval.full_corpus_context import PackedContext

    _, a = _lich(ngay=dt.date(2026, 12, 10))
    ten = B.theo_id[lt2.diem_v2(a["khung"])[0]]["ten"]
    kq = sl.ap(B, a, [sl.HanhDong(loai="bo_diem", ten=ten)])
    assert kq["da_ap"]
    b = kq["luu"]
    dong = tuple(d["cau"] for d in sl.thay_doi(B, kq) if d["duoc"])

    store = ConversationStore(len)
    cid = store.ensure(None)
    store.save_itinerary(cid, copy.deepcopy(a))
    rev2 = store.save_itinerary(cid, copy.deepcopy(b), truoc=copy.deepcopy(a), dong=dong)
    store.save_slide_cache(cid, "hash-cu", "di_san_tram", {"slides": []})

    saved_b, got_rev2 = store.get_itinerary_and_rev(cid)
    assert got_rev2 == rev2

    lich_noop = {
        **lt2.dung_lich(B, saved_b["khung"], {}),
        "thay_doi": [{"cau": "Không đổi được.", "duoc": False}],
        "lich_rev": rev2,
    }
    trace = AnswerTrace(
        lich_luu=saved_b,
        rev_lich_cu=rev2,
        notice=tt.CAU_BAO_LU,
        lich_v2={
            "lich": lich_noop,
            "cau": {},
            "loi_khung": [],
            "khung": saved_b["khung"],
            "ngay_di": saved_b["ngay_di"],
            "mua": None,
            "loai": [],
            "lich_rev": rev2,
        },
    )
    save_turn_itinerary(store, cid, trace, FLAGS)
    assert store.get_itinerary_rev(cid) == rev2
    assert trace.lich_v2["lich"]["lich_rev"] == rev2
    assert store.get_itinerary(cid)["an_toan"] == tt.CAU_BAO_LU
    assert store.get_slide_cache(cid, "hash-cu", "di_san_tram") is None
    ra = store.undo_with_rev(cid, itinerary_signature(b))
    assert ra is not None and ra[0]["an_toan"] == tt.CAU_BAO_LU

    # `chuan_bi()` giữ `trace.rev_lich_cu` khi lượt sửa không áp thay đổi nào, và phát mã mới khi có thay đổi
    fake_retrieval = SimpleNamespace(
        lay_doan=lambda ids: {},
        search=lambda *a, **kw: SimpleNamespace(documents=[], search_ms=0.0, dense_ms=0.0),
    )
    fake_builder = SimpleNamespace(
        build=lambda *a, **kw: PackedContext(text="", sources=(), input_tokens=0),
    )

    async def _run_chuan_bi(sua_payload):
        tr = AnswerTrace(truong={"so_ngay": 2, "nguoi_lon": 2}, rev_lich_cu=rev2)
        await ps.chuan_bi("Sửa lịch", fake_retrieval, fake_builder, tr, FLAGS, None, sua=sua_payload)
        return tr

    tr_noop = asyncio.run(_run_chuan_bi({
        "khung": b["khung"],
        "ngay_di": b["ngay_di"],
        "thay_doi": [{"cau": "Không đổi được.", "duoc": False}],
        "cau_cu": {},
        "sua_ap": {},
        "lich_id": b.get("lich_id"),
    }))
    assert tr_noop.lich_v2["lich_rev"] == rev2
    assert tr_noop.lich_v2["lich"]["lich_rev"] == rev2

    tr_changed = asyncio.run(_run_chuan_bi({
        "khung": b["khung"],
        "ngay_di": b["ngay_di"],
        "thay_doi": [{"cau": "Đã bỏ điểm.", "duoc": True}],
        "cau_cu": {},
        "sua_ap": {},
        "lich_id": b.get("lich_id"),
    }))
    assert tr_changed.lich_v2["lich_rev"] != rev2
    assert tr_changed.lich_v2["lich"]["lich_rev"] == tr_changed.lich_v2["lich_rev"]
