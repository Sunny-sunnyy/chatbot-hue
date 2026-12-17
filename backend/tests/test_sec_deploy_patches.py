"""Regression tests (0 USD) for Security, Rate-Limit, Export, Monitoring & Deploy patches (Gói Vá A2)."""
import asyncio
import copy
import dataclasses
import datetime as dt
import json
import logging
import re
import subprocess
import sys
import threading
import time
import tomllib
from collections import OrderedDict
from pathlib import Path
from types import SimpleNamespace

import httpx
from api import concurrency as cc
from api import monitoring as td
from api import rate_limit as rl
from api.app import create_app
from api.conversations import ConversationStore
from api.routes import export as r_export
from api.routes import handbook as r_handbook
from api.routes import images as r_images
from api.routes import profiles as r_profiles
from core.constants import TILE_DARK_BASE_TEMPLATE, TILE_DARK_REF_TEMPLATE, TILE_TEMPLATE
from core.settings_loader import load_settings
from fastapi import FastAPI
from fastapi.testclient import TestClient
from llm.assistant import AssistantFlags
from llm.slide_designer import thiet_ke_slide
from ops import preflight as pf
from test_schedule_edit import _lich

REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_doc(rel: str, idx: int, text: str):
    return SimpleNamespace(
        id=f"{rel}#{idx}",
        text=text,
        metadata={
            "source": rel,
            "title": Path(rel).stem,
            "heading_path": ["Tổng quan"],
            "domain": "heritages",
            "evidence_parts": [{"role": "body", "text": text, "start": 0, "end": 1}],
        },
    )


def _handbook_app(per_ip_limit: int = 12):
    settings = load_settings(validate_private_paths=False)
    flags = dataclasses.replace(AssistantFlags.from_settings(settings), ho_so_chu_de=True)
    app = FastAPI()
    app.include_router(r_handbook.router)
    app.add_middleware(rl.RateLimitMiddleware, limiter=rl.DailyRateLimiter(per_ip_limit))
    app.state.assistant_flags = flags
    store = app.state.conversations = ConversationStore(len)
    app.state.retrieval_ready = True
    app.state.generator_ready = True

    doc = _make_doc("heritages/heritage/Đại Nội Huế.md", 0, "Điện Thái Hòa nằm ở trung tâm Hoàng thành.")
    app.state.retrieval_service = SimpleNamespace(
        search=lambda *a, **kw: SimpleNamespace(documents=[doc]),
        doan_cua_bai=lambda *a, **kw: [doc],
    )
    calls = {"n": 0}

    async def _viet_so_tay(kind, prompt, log):
        calls["n"] += 1
        log.calls.append({"input_tokens": 100, "output_tokens": 20, "cached_tokens": 0, "usd": 0.0001})
        if kind == "diem":
            return {"nen_xem": [{"chu": "Tham quan Điện Thái Hòa [1]", "nguon": [1]}], "luu_y": []}
        return {"di_lai": [{"chu": "Đi bộ quanh Kinh thành [1]", "nguon": [1]}]}

    app.state.generator = SimpleNamespace(provider="openai", model="gpt-6-luna", client=None, viet_so_tay=_viet_so_tay)
    _, lich = _lich(n=1)
    lich["khung"]["ngay"][0]["buoi"]["sang"] = ["dai_noi"]
    cid = store.ensure(None)
    rev = store.save_itinerary(cid, copy.deepcopy(lich))
    return app, store, cid, rev, calls


def test_m_p0_03_iam_ssm_send_command_and_bootstrap_marker():
    policy = json.loads(
        (REPO_ROOT / "deploy/01_nen_tang_va_bi_mat/iam/hue-rag-deploy-policy.json").read_text(encoding="utf-8")
    )
    stmts = policy["Statement"]
    send_instance = next(
        s for s in stmts if s.get("Action") == "ssm:SendCommand" and "instance/*" in str(s.get("Resource"))
    )
    assert send_instance["Condition"]["StringEquals"]["ssm:resourceTag/Project"] == "hue-rag"
    assert "ap-southeast-1" in send_instance["Resource"]

    send_doc = next(
        s for s in stmts if s.get("Action") == "ssm:SendCommand" and "AWS-RunShellScript" in str(s.get("Resource"))
    )
    assert send_doc["Resource"] == "arn:aws:ssm:ap-southeast-1::document/AWS-RunShellScript"

    read_cmd = next(s for s in stmts if isinstance(s.get("Action"), list) and "ssm:GetCommandInvocation" in s["Action"])
    assert "ssm:ListCommandInvocations" in read_cmd["Action"]
    assert read_cmd["Condition"]["StringEquals"]["aws:RequestedRegion"] == "ap-southeast-1"

    agent_doc = (REPO_ROOT / "deploy/HUONG_DAN_AGENT_DEPLOY.md").read_text(encoding="utf-8")
    assert "/var/lib/hue-bootstrap.done" not in agent_doc
    assert agent_doc.count("/var/log/hue-may-chu-san-sang") >= 2


def test_m_p1_18b_handbook_f5_replays_cache_at_zero_usd_and_zero_quota():
    app, _store, cid, rev, calls = _handbook_app(per_ip_limit=12)
    with TestClient(app) as client:
        client.cookies.set("conversation_id", cid)
        r1 = client.post(f"/api/so_tay?rev={rev}")
        assert r1.status_code == 200
        first_calls = calls["n"]
        assert first_calls >= 2
        assert "event: xong" in r1.text and '"so_loi_goi_model":' in r1.text

        # F5 reload multiple times even though only 2/12 quota units remain -> 0 LLM calls, 0 quota deducted
        for _ in range(3):
            r_hit = client.post(f"/api/so_tay?rev={rev}")
            assert r_hit.status_code == 200
            assert calls["n"] == first_calls
            assert "event: dan_y" in r_hit.text
            assert "event: muc" in r_hit.text
            assert '"tu_dem": true' in r_hit.text
            assert '"so_loi_goi_model": 0' in r_hit.text


def _profiles_app(*, per_ip_limit: int = 50, fail_outline: bool = False, gate: asyncio.Event | None = None):
    settings = load_settings(validate_private_paths=False)
    flags = dataclasses.replace(AssistantFlags.from_settings(settings), ho_so_chu_de=True)
    app = FastAPI()
    app.include_router(r_profiles.router)
    app.add_middleware(rl.RateLimitMiddleware, limiter=rl.DailyRateLimiter(per_ip_limit))
    app.state.assistant_flags = flags
    app.state.retrieval_ready = True
    app.state.generator_ready = True

    def _doan_bai(rel):
        return [_make_doc(rel, 0, f"Nội dung {rel}")]

    app.state.retrieval_service = SimpleNamespace(doan_cua_bai=_doan_bai)
    calls = {"outline": 0, "section": 0}

    async def _viet_so_tay(kind, prompt, log):
        if kind == "ho_so_dan_y":
            calls["outline"] += 1
            if gate is not None:
                await gate.wait()
            if fail_outline:
                raise RuntimeError("outline down")
            return {"muc": [{"tieu_de": "Tổng hợp", "bai": list(range(1, 6))}]}
        calls["section"] += 1
        log.calls.append({"input_tokens": 100, "output_tokens": 20, "cached_tokens": 0, "usd": 0.0001})
        return {"y": [{"chu": "Lăng tẩm Huế cổ kính [1]", "nguon": [1]}]}

    app.state.generator = SimpleNamespace(provider="openai", model="gpt-6-luna", client=None, viet_so_tay=_viet_so_tay)
    return app, calls


def test_m_p1_19_partial_failure_saves_docx_cache_and_cache_hit_skips_weight():
    app_err, _ = _profiles_app(fail_outline=True)
    with TestClient(app_err) as client:
        r_sse = client.post("/api/ho_so", json={"ma": "lang_tam"})
        assert r_sse.status_code == 200 and '"dan_y_do_code": true' in r_sse.text
        assert "lang_tam" not in getattr(app_err.state, "ho_so_dem", {})
        r_docx = client.get("/api/ho_so/docx?ma=lang_tam")
        assert r_docx.status_code == 200 and r_docx.content[:2] == b"PK"

    app_ok, calls = _profiles_app(per_ip_limit=10)
    with TestClient(app_ok) as client:
        r1 = client.post("/api/ho_so", json={"ma": "lang_tam"})
        assert r1.status_code == 200 and calls["outline"] == 1
        # Only 2/10 units left; cached POST /api/ho_so must not deduct weight=8
        for _ in range(3):
            r_hit = client.post("/api/ho_so", json={"ma": "lang_tam"})
            assert r_hit.status_code == 200 and '"tu_dem": true' in r_hit.text
        assert calls["outline"] == 1


def test_m_p1_19_single_flight_lock_prevents_cache_stampede():
    async def _run():
        gate = asyncio.Event()
        app, calls = _profiles_app(gate=gate)
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            t1 = asyncio.create_task(client.post("/api/ho_so", json={"ma": "lang_tam"}))
            await asyncio.sleep(0.05)
            t2 = asyncio.create_task(client.post("/api/ho_so", json={"ma": "lang_tam"}))
            t3 = asyncio.create_task(client.post("/api/ho_so", json={"ma": "lang_tam"}))
            await asyncio.sleep(0.05)
            gate.set()
            res = await asyncio.gather(t1, t2, t3)
        return res, calls

    responses, calls = asyncio.run(_run())
    assert all(r.status_code == 200 for r in responses)
    assert calls["outline"] == 1
    assert sum('"tu_dem": true' in r.text for r in responses) == 2


def test_m_p1_20_docx_rate_limit_and_shared_export_semaphore(monkeypatch):
    assert rl.FILE_DOWNLOAD_PATHS == frozenset({"/api/lich/pptx", "/api/so_tay/docx", "/api/ho_so/docx"})
    assert r_handbook.DOCX_SEMAPHORE is cc.EXPORT_SEMAPHORE
    assert r_profiles.DOCX_SEMAPHORE is cc.EXPORT_SEMAPHORE
    assert r_export.PPTX_SEMAPHORE is cc.EXPORT_SEMAPHORE

    for path in ("/api/so_tay/docx", "/api/ho_so/docx?ma=lang_tam"):
        app_rl = FastAPI()
        app_rl.include_router(r_handbook.router)
        app_rl.include_router(r_profiles.router)
        app_rl.add_middleware(rl.RateLimitMiddleware, limiter=rl.DailyRateLimiter(per_ip_limit=5))
        client_rl = TestClient(app_rl)
        codes = [client_rl.get(path).status_code for _ in range(rl.MAX_FILE_DOWNLOADS_PER_DAY)]
        assert 429 not in codes
        blocked = client_rl.get(path)
        assert blocked.status_code == 429 and "Retry-After" in blocked.headers

    # Shared semaphore contention + timeout 503 across pptx/docx
    entered = threading.Event()
    release = threading.Event()

    def _slow_pptx(*_a):
        entered.set()
        release.wait(2.0)
        return b"PK-PPTX"

    sem = cc.PerLoopSemaphore(1)
    monkeypatch.setattr(r_export, "PPTX_SEMAPHORE", sem)
    monkeypatch.setattr(r_handbook, "DOCX_SEMAPHORE", sem)
    monkeypatch.setattr(r_export, "EXPORT_SEMAPHORE_TIMEOUT_S", 0.05)
    monkeypatch.setattr(r_handbook, "EXPORT_SEMAPHORE_TIMEOUT_S", 0.05)
    monkeypatch.setattr(r_export, "build_pptx_v2", _slow_pptx)
    monkeypatch.setattr(r_export, "build_pptx", _slow_pptx)

    app_busy, store, cid, rev, _ = _handbook_app()
    app_busy.include_router(r_export.router)
    store.save_handbook_cache(
        cid,
        rev,
        {"tieu_de": "Sổ tay", "so_ngay": 1, "itinerary_rev": rev, "muc": [], "nguon": []},
    )

    async def _contend():
        transport = httpx.ASGITransport(app=app_busy)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver", cookies={"conversation_id": cid}
        ) as client:
            t1 = asyncio.create_task(client.get(f"/api/lich/pptx?rev={rev}"))
            await asyncio.to_thread(entered.wait, 1.0)
            r_docx = await client.get(f"/api/so_tay/docx?rev={rev}")
            release.set()
            r_pptx = await t1
            return r_pptx, r_docx

    r_pptx, r_docx = asyncio.run(_contend())
    assert r_pptx.status_code == 200
    assert r_docx.status_code == 503 and r_docx.json()["error"]["code"] == "service_busy"


def test_m_p1_21_monitoring_runs_in_thread_with_no_store_and_vn_tz(tmp_path, monkeypatch):
    (tmp_path / "application.log").write_text("", encoding="utf-8")
    seen_tids = []
    main_tid = threading.get_ident()

    orig_read = td.read_rotated_logs

    def _read_with_tid():
        seen_tids.append(threading.get_ident())
        return orig_read(tmp_path)

    monkeypatch.setattr(td, "read_rotated_logs", _read_with_tid)
    monkeypatch.setattr(td, "_failed_attempts", OrderedDict())
    monkeypatch.setenv(td.MONITORING_KEY_ENV, "khoa-test-monitoring-0123")
    app = FastAPI()
    app.include_router(td.router)
    resp = TestClient(app).get("/api/theo_doi", headers={td.MONITORING_KEY_HEADER: "khoa-test-monitoring-0123"})
    assert resp.status_code == 200
    assert resp.headers.get("cache-control") == "no-store"
    assert seen_tids and seen_tids[0] != main_tid
    assert resp.json()["doc_luc"]


def test_m_p1_23_p1_24_p2_01_deploy_configs_and_docs():
    caddy = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/Caddyfile").read_text(encoding="utf-8")
    assert "@anh path /api/anh/ung_vien" in caddy and "max_size 12MB" in caddy
    assert "@khac not path /api/anh/ung_vien" in caddy and "max_size 64KB" in caddy
    assert "Permissions-Policy" in caddy

    dockerfile = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/Dockerfile").read_text(encoding="utf-8")
    compose = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/compose.yml").read_text(encoding="utf-8")
    assert '"--limit-concurrency", "64"' in dockerfile
    assert "--limit-concurrency 64" in compose
    assert '"--forwarded-allow-ips", "172.16.0.0/12,127.0.0.1"' in dockerfile
    assert '"--forwarded-allow-ips", "*"' not in dockerfile
    assert "--forwarded-allow-ips '172.16.0.0/12,127.0.0.1'" in compose
    assert "--forwarded-allow-ips '*'" not in compose
    import yaml

    compose_cfg = yaml.safe_load(compose)
    assert compose_cfg["services"]["qdrant"]["stop_grace_period"] == "20s"
    dockerignore = (REPO_ROOT / ".dockerignore").read_text(encoding="utf-8")
    for entry in (".git", ".env", "data", "tài liệu viêt bao cao", "frontend/node_modules", ".venv"):
        assert entry in dockerignore

    dong_goi = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/dong_goi.sh").read_text(encoding="utf-8")
    thu_o_may = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/thu_o_may.sh").read_text(encoding="utf-8")
    guide2 = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/guide/2_dong_goi_va_day_len.md").read_text(encoding="utf-8")
    assert "HUE_MO_SO_TAY_HO_SO:-1" in dong_goi
    assert "HUE_MO_SO_TAY_HO_SO:-1" in thu_o_may
    assert "HUE_MO_SO_TAY_HO_SO=1" in guide2

    dung_anh = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/dung_anh.sh").read_text(encoding="utf-8")
    assert "import docx" in dung_anh and "anh_bai_map.json" in dung_anh and "/tmp/smoke_test.docx" in dung_anh

    arch = (REPO_ROOT / "deploy/00_KIEN_TRUC_VA_CHON_CONG_NGHE.md").read_text(encoding="utf-8")
    guide4 = (REPO_ROOT / "deploy/03_mang_va_may_chu/guide/4_keo_goi_va_bat_he_thong.md").read_text(encoding="utf-8")
    for text in (arch, guide4):
        assert "OpenStreetMap" not in text and "OSM tiles" not in text
        assert "136 cơ sở" not in text and ".ics" not in text
    assert "attributionControl: false" in arch and "Esri" in arch
    assert "176` cơ sở lưu trú" in guide4 and ".docx" in guide4


def test_m_p1_25_preflight_esri_dark_docx_and_health_503(tmp_path, monkeypatch):
    # 1. Preflight probes all 3 Esri URLs
    seen_urls: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        url = str(req.url)
        seen_urls.append(url)
        if "World_Dark_Gray_Reference" in url:
            return httpx.Response(503)
        return httpx.Response(200, headers={"content-type": "image/png"}, content=b"\x89PNG\r\n\x1a\n")

    settings = copy.deepcopy(load_settings(validate_private_paths=False))
    res_fail = asyncio.run(
        pf.run_preflight(profile="build-host", settings=settings, env={}, transport=httpx.MockTransport(handler))
    )
    tile_check = next(c for c in res_fail["checks"] if c["name"] == "osm_tiles")
    assert tile_check["status"] == "DEGRADED" and tile_check["code"] == "http_503"
    z, x, y = pf.HUE_TILE_COORDS
    assert set(seen_urls) >= {
        TILE_TEMPLATE.format(z=z, x=x, y=y),
        TILE_DARK_BASE_TEMPLATE.format(z=z, x=x, y=y),
        TILE_DARK_REF_TEMPLATE.format(z=z, x=x, y=y),
    }

    # 2. Preflight local_assets checks python-docx and anh_bai_map.json
    real_res = pf.check_local_assets_and_packaging(settings, "aws")
    assert real_res.status == "OK"

    root = tmp_path / "repo"
    (root / "backend" / "api").mkdir(parents=True)
    (root / "frontend" / "dist").mkdir(parents=True)
    (root / "frontend" / "dist" / "index.html").write_text("<html></html>", encoding="utf-8")
    (root / "frontend" / "public" / "anh").mkdir(parents=True)
    s_min = {"assistant": {"so_tay": True, "anh_lich": False, "luu_tru_lich": False}}
    monkeypatch.setattr(pf, "REPO_ROOT", root)
    monkeypatch.setattr(pf, "BACKEND_DIR", root / "backend")
    assert pf.check_local_assets_and_packaging(s_min, "aws").code == "missing_anh_bai_map"
    (root / "backend" / "api" / "anh_bai_map.json").write_text('{"k1": "/anh/thieu.jpg"}', encoding="utf-8")
    assert pf.check_local_assets_and_packaging(s_min, "aws").code == "missing_anh_bai_file"
    monkeypatch.setattr(pf, "find_spec", lambda name: None if name == "docx" else object())
    assert pf.check_local_assets_and_packaging(s_min, "aws").code == "missing_python_docx"

    # 3. /health returns 503 when degraded, 200 when ready, and caches Qdrant probe for 10s
    app = create_app()
    c = TestClient(app)
    r_deg = c.get("/health")
    assert r_deg.status_code == 503 and r_deg.json()["status"] == "degraded"

    probe_calls = {"n": 0, "alive": True}

    class FakeQdrantClient:
        def collection_exists(self, _name):
            probe_calls["n"] += 1
            return probe_calls["alive"]

    app.state.retrieval_ready = True
    app.state.tokenizer_ready = True
    app.state.generator_ready = True
    app.state.retrieval_service = SimpleNamespace(
        client=FakeQdrantClient(),
        candidate=SimpleNamespace(collection_name="col"),
    )
    r_ok = c.get("/health")
    assert r_ok.status_code == 200 and r_ok.json()["status"] == "ok"
    assert c.get("/health").status_code == 200 and probe_calls["n"] == 1  # cached within 10s

    probe_calls["alive"] = False
    app.state._health_qdrant_cache = (time.monotonic() - 1.0, True)
    r_qfail = c.get("/health")
    assert r_qfail.status_code == 503 and r_qfail.json()["components"]["qdrant"] == "not_ready"


def test_m_p2_04_four_log_sources_and_dem_chat_metrics_sums_5_sources(tmp_path, caplog, monkeypatch):
    monkeypatch.setenv("HUE_GIT_SHA", "testsha1")
    # Slide designer log includes git_sha & model
    with caplog.at_level(logging.INFO, logger="slide_designer"):
        asyncio.run(
            thiet_ke_slide(
                {"so_ngay": 1, "ngay": [], "an": [], "tham_so": {"so_ngay": 1}},
                cfg={"model": "gpt-6-luna"},
                use_llm=False,
                git_sha="testsha1",
            )
        )
    sd_line = next(rec.message for rec in caplog.records if rec.message.startswith("slide_designer "))
    sd_obj = json.loads(sd_line.split("slide_designer ", 1)[1])
    assert sd_obj["git_sha"] == "testsha1" and "model" in sd_obj

    # anh_metrics, so_tay done, ho_so done include git_sha & model
    assert "git_sha" in r_images.IMAGE_METRIC_FIELDS and "model" in r_images.IMAGE_METRIC_FIELDS
    with caplog.at_level(logging.INFO):
        app_hb, _, cid, rev, _ = _handbook_app()
        TestClient(app_hb, cookies={"conversation_id": cid}).post(f"/api/so_tay?rev={rev}")
        app_pf, _ = _profiles_app()
        TestClient(app_pf).post("/api/ho_so", json={"ma": "lang_tam"})
    st_line = next(rec.message for rec in caplog.records if rec.message.startswith("so_tay done "))
    st_obj = json.loads(st_line.split("so_tay done ", 1)[1])
    assert st_obj["model"] == "gpt-6-luna" and st_obj["git_sha"]
    hs_line = next(rec.message for rec in caplog.records if rec.message.startswith("ho_so done "))
    hs_obj = json.loads(hs_line.split("ho_so done ", 1)[1])
    assert hs_obj["model"] == "gpt-6-luna" and hs_obj["git_sha"]

    # Script dem_chat_metrics sums all 5 OpenAI sources for matching SHA and excludes probe/0 USD/other SHA
    log_path = tmp_path / "application.log"
    rows = [
        (
            "chat",
            "chat_metrics",
            {
                "route": "tro_ly_hue",
                "model": "gpt-6-luna",
                "git_sha": "abc1234",
                "usd": 0.01,
                "llm_calls": [{"usd": 0.01}],
                "first_text_ms": 500,
                "total_ms": 2000,
                "refusal": False,
            },
        ),
        (
            "chat",
            "anh_metrics",
            {"outcome": "ok", "model": "gpt-6-luna", "git_sha": "abc1234", "usd": 0.002, "ms_tong": 1500},
        ),
        (
            "so_tay",
            "so_tay done",
            {"status": "hoan_tat", "model": "gpt-6-luna", "git_sha": "abc1234", "usd": 0.003, "seconds": 4.0},
        ),
        (
            "ho_so",
            "ho_so done",
            {"status": "hoan_tat", "model": "gpt-6-luna", "git_sha": "abc1234", "usd": 0.004, "seconds": 6.0},
        ),
        (
            "slide_designer",
            "slide_designer",
            {"slide_designer": True, "used_llm": True, "model": "gpt-6-luna", "git_sha": "abc1234", "usd": 0.005},
        ),
        (
            "chat",
            "chat_metrics",
            {"route": "tro_ly_hue", "model": "probe", "git_sha": "abc1234", "usd": 0.99, "llm_calls": [{"usd": 0.99}]},
        ),
        (
            "ho_so",
            "ho_so done",
            {"status": "hoan_tat", "model": "gpt-6-luna", "git_sha": "other99", "usd": 0.50, "seconds": 2.0},
        ),
    ]
    log_path.write_text(
        "".join(
            f"[2026-12-04 01:00:0{i}] INFO - {mod} - {prefix} {json.dumps(payload)}\n"
            for i, (mod, prefix, payload) in enumerate(rows)
        ),
        encoding="utf-8",
    )
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/dem_chat_metrics.py"), "--log", str(log_path), "--sha", "abc1234"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "5 lượt · 0.0240 USD" in proc.stdout
    for src_label in ("tro_ly_hue", "anh", "so_tay", "ho_so", "slide_designer"):
        assert src_label in proc.stdout


def test_m_p2_11_max_tracked_ips_retry_after_and_security_headers(monkeypatch):
    today = dt.date(2026, 12, 4)
    limiter = rl.DailyRateLimiter(50, max_tracked_ips=2)
    assert limiter.check("1.1.1.1", today) is None
    assert limiter.check("2.2.2.2", today) is None
    assert limiter.check("1.1.1.1", today) is None  # tracked IP still allowed
    assert limiter.check("3.3.3.3", today) is None  # LRU evicts least-recent 2.2.2.2
    assert len(limiter._counts) == 2
    assert "1.1.1.1" in limiter._counts and "3.3.3.3" in limiter._counts
    assert "2.2.2.2" not in limiter._counts
    assert limiter.check("3.3.3.3", today + dt.timedelta(days=1)) is None  # resets next day

    monkeypatch.setenv("HUE_LUOT_MOI_NGAY", "2")
    app = create_app()
    c = TestClient(app)
    r_bad = c.post("/api/chat", json={"query": ""})
    assert r_bad.status_code == 422
    assert r_bad.headers.get("x-content-type-options") == "nosniff"
    assert r_bad.headers.get("permissions-policy") == "camera=(), microphone=(), geolocation=()"

    assert c.post("/api/chat", json={"query": "Huế"}).status_code == 503
    r_429 = c.post("/api/chat", json={"query": "Huế"})
    assert r_429.status_code == 429
    assert int(r_429.headers["retry-after"]) >= 1
    assert r_429.headers.get("x-content-type-options") == "nosniff"
    assert r_429.headers.get("permissions-policy") == "camera=(), microphone=(), geolocation=()"


def test_frontend_static_cache_control_and_csp(tmp_path, monkeypatch):
    import api.app as app_mod

    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "anh").mkdir(parents=True)
    (dist / "index.html").write_text("<html><body>ok</body></html>", encoding="utf-8")
    (dist / "assets" / "app-abc123.js").write_text("console.log(1);", encoding="utf-8")
    (dist / "anh" / "hue.jpg").write_bytes(b"\xff\xd8\xff\xd9")
    monkeypatch.setattr(app_mod, "FRONTEND_DIR", dist)

    app = create_app()
    c = TestClient(app)

    r_idx = c.get("/")
    assert r_idx.status_code == 200
    assert r_idx.headers.get("cache-control") == "no-cache"
    assert "default-src 'self'" in r_idx.headers.get("content-security-policy", "")

    r_js = c.get("/static/assets/app-abc123.js")
    assert r_js.status_code == 200
    assert r_js.headers.get("cache-control") == "public, max-age=31536000, immutable"

    r_img = c.get("/static/anh/hue.jpg")
    assert r_img.status_code == 200
    assert r_img.headers.get("cache-control") == "public, max-age=86400"


def test_b03_proxy_headers_trusts_only_docker_bridge_and_loopback():
    from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

    seen: list[str] = []

    async def inner(scope, receive, send):
        seen.append(scope["client"][0])
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    mw = ProxyHeadersMiddleware(inner, trusted_hosts="172.16.0.0/12,127.0.0.1")

    async def _run():
        async def recv():
            return {"type": "http.request", "body": b""}

        async def send(_msg):
            pass

        for peer in ("203.0.113.5", "172.18.0.2", "127.0.0.1"):
            scope = {
                "type": "http",
                "scheme": "http",
                "client": (peer, 1234),
                "headers": [(b"x-forwarded-for", b"9.9.9.9")],
            }
            await mw(scope, recv, send)

    asyncio.run(_run())
    assert seen == ["203.0.113.5", "9.9.9.9", "9.9.9.9"]


def test_g2_iam_policies_valid_size_and_unique_sids():
    iam_dir = REPO_ROOT / "deploy/01_nen_tang_va_bi_mat/iam"
    policy_files = sorted(iam_dir.glob("*.json"))
    assert policy_files, f"Không tìm thấy tệp IAM policy trong {iam_dir}"
    for path in policy_files:
        raw = path.read_text(encoding="utf-8")
        policy = json.loads(raw)
        non_ws_len = len("".join(raw.split()))
        assert non_ws_len <= 6144, f"{path.name}: {non_ws_len} > 6144 ký tự (trần AWS managed policy)"
        sids: list[str] = []
        for idx, stmt in enumerate(policy["Statement"]):
            sid = stmt.get("Sid")
            assert isinstance(sid, str) and re.fullmatch(r"[A-Za-z0-9]+", sid), (
                f"{path.name} Statement[{idx}] Sid không hợp lệ: {sid!r}"
            )
            sids.append(sid)
        assert len(sids) == len(set(sids)), f"{path.name} trùng Sid: {sids}"


def test_g2_guards_g1_v1_g1_v5_and_pyproject_deps():
    # G1-V1: cấm đơn giá us-east-1 (0.192) và vùng us-east-1 trong deploy/
    # (trừ đúng 1 lệnh kiểm thử âm xác nhận bị chặn UnauthorizedOperation trong guide IAM).
    allowed_neg_test = (
        "deploy/01_nen_tang_va_bi_mat/guide/0_chuan_bi_tai_khoan_iam.md",
        "aws ec2 describe-vpcs --region us-east-1",
    )
    deploy_dir = REPO_ROOT / "deploy"
    for path in sorted(deploy_dir.rglob("*")):
        if not path.is_file() or ".terraform" in path.parts:
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        assert "0.192" not in text, f"G1-V1: phát hiện 0.192 trong {rel}"
        for lineno, line in enumerate(text.splitlines(), start=1):
            if "us-east-1" in line and not (rel == allowed_neg_test[0] and allowed_neg_test[1] in line):
                raise AssertionError(f"G1-V1: phát hiện us-east-1 tại {rel}:{lineno}: {line}")

    # G1-V5: giữ geolocation=(), /health trước auth.caddy, không file_server
    caddy = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/Caddyfile").read_text(encoding="utf-8")
    assert "geolocation=()" in caddy
    assert "file_server" not in caddy
    assert caddy.index("@health path /health") < caddy.index("import /etc/caddy/auth.caddy")

    # G1-V5: cấm duckdb/umami/postgres trong pyproject.toml, backend/api/ và tệp cấu hình deploy/
    banned_stack = re.compile(r"duckdb|umami|postgres", re.IGNORECASE)
    py_raw = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert not banned_stack.search(py_raw)
    for path in sorted((REPO_ROOT / "backend/api").rglob("*.py")):
        assert not banned_stack.search(path.read_text(encoding="utf-8")), path
    for path in sorted(deploy_dir.rglob("*")):
        if not path.is_file() or ".terraform" in path.parts:
            continue
        rel = path.relative_to(REPO_ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"duckdb|umami", text, re.IGNORECASE), rel
        if rel != "deploy/00_KIEN_TRUC_VA_CHON_CONG_NGHE.md":
            assert not re.search(r"postgres", text, re.IGNORECASE), rel

    # pyproject.toml: tách torch/sentence-transformers/onnx sang nhóm `ml`, giữ onnxruntime + ortools + sentencepiece
    py = tomllib.loads(py_raw)
    prod_names = {re.split(r"[\[<>=!~; ]", d, maxsplit=1)[0].lower() for d in py["project"]["dependencies"]}
    ml_names = {re.split(r"[\[<>=!~; ]", d, maxsplit=1)[0].lower() for d in py["dependency-groups"]["ml"]}
    assert {"onnxruntime", "ortools", "sentencepiece", "httpx"} <= prod_names
    assert prod_names.isdisjoint(
        {"torch", "sentence-transformers", "transformers", "fastembed", "opentelemetry-sdk", "opentelemetry-api"}
    )
    assert {"torch", "sentence-transformers", "onnx"} <= ml_names


def test_g2_deploy_two_phase_docker_and_terraform_invariants():
    import yaml

    dockerfile = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/Dockerfile").read_text(encoding="utf-8")
    assert "--no-dev --no-group ml --no-group evaluation" in dockerfile
    assert "model.safetensors" not in dockerfile and "snapshot_download" not in dockerfile

    compose_raw = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/compose.yml").read_text(encoding="utf-8")
    compose = yaml.safe_load(compose_raw)
    assert compose["services"]["app"]["mem_limit"] == "${HUE_APP_MEM_LIMIT:-4500m}"
    assert compose["services"]["qdrant"]["mem_limit"] == "${HUE_QDRANT_MEM_LIMIT:-1536m}"
    assert compose["services"]["caddy"]["mem_limit"] == "${HUE_CADDY_MEM_LIMIT:-256m}"
    app_env = compose["services"]["app"]["environment"]
    assert "HUE_OMP_THREADS" in app_env
    assert "/app/models/e5-small" in str(app_env.get("HUE_EMBED_ONNX_DIR", ""))
    assert "./models:/app/models:ro" in compose["services"]["app"]["volumes"]
    for svc in ("qdrant", "app", "caddy"):
        assert "no-new-privileges:true" in compose["services"][svc].get("security_opt", []), svc

    ssm = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/keo_bi_mat_ssm.sh").read_text(encoding="utf-8")
    assert 'lay_va_ghi "OPENAI_API_KEY" "1"' in ssm
    for opt_key in ("OPENROUTER_API_KEY", "HUE_FALLBACK_MODEL", "HUE_CB_ENABLED"):
        assert f'lay_va_ghi "{opt_key}" "0"' in ssm

    dong_goi = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/dong_goi.sh").read_text(encoding="utf-8")
    assert "HUE_MODELS_SRC" in dong_goi

    vars_tf = (REPO_ROOT / "deploy/03_mang_va_may_chu/terraform/variables.tf").read_text(encoding="utf-8")
    tfvars_ex = (REPO_ROOT / "deploy/03_mang_va_may_chu/terraform/terraform.tfvars.example").read_text(
        encoding="utf-8"
    )
    assert 'default     = "m7i-flex.large"' in vars_tf
    assert "default     = 50" in vars_tf
    assert vars_tf.count("default     = true") >= 2
    for token in ("m7i-flex.large", "m7i-flex.xlarge", "root_volume_gb       = 50", "auto_stop_enabled    = true",
                  "auto_start_enabled   = true"):
        assert token in tfvars_ex

    obs_tf = (REPO_ROOT / "deploy/04_giam_sat_va_quan_sat/terraform/main.tf").read_text(encoding="utf-8")
    obs_code = "\n".join(line for line in obs_tf.splitlines() if not line.lstrip().startswith("#"))
    assert "CPUCreditBalance" not in obs_code
    assert "mem_used_percent" in obs_code and "CPUUtilization" in obs_code

    dung_anh = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/dung_anh.sh").read_text(encoding="utf-8")
    for token in ("import onnxruntime", "import sentencepiece", "import ortools", "import api.app"):
        assert token in dung_anh
    for forbidden in ("import torch", "SentenceTransformer", "snapshot_download"):
        assert forbidden not in dung_anh

    thu_o_may = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/thu_o_may.sh").read_text(encoding="utf-8")
    for token in (
        "HUE_MODELS_SRC",
        "models/e5-small",
        "614241f622f53c4eeff9890bdc4f31cfecc418b3",
        "model.onnx",
        "sentencepiece.bpe.model",
        "cp -L",
    ):
        assert token in thu_o_may

    user_data = (REPO_ROOT / "deploy/03_mang_va_may_chu/terraform/user_data.sh.tftpl").read_text(encoding="utf-8")
    assert "install -d -m 0755 -o root -g root /srv/hue/models" in user_data

    obs_vars = (REPO_ROOT / "deploy/04_giam_sat_va_quan_sat/terraform/variables.tf").read_text(encoding="utf-8")
    obs_ex = (REPO_ROOT / "deploy/04_giam_sat_va_quan_sat/terraform/terraform.tfvars.example").read_text(
        encoding="utf-8"
    )
    assert 'default     = "notBreaching"' in obs_vars
    assert 'status_check_treat_missing_data = "notBreaching"' in obs_ex
