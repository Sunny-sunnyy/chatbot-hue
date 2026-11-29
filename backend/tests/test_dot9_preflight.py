"""Unit test 0 USD cho `ops.preflight` (Đợt 9 Mục 3d)."""
import asyncio
import copy
import datetime as dt
import json
import subprocess
import sys

import httpx

from core.settings_loader import BACKEND_DIR, load_settings
from llm import thoi_tiet as tt
from llm import tra_web as tw
from ops import preflight as pf


def _mock_transport(
    *,
    openai_status: int = 200,
    openai_body: dict | None = None,
    qdrant_count: int = 9540,
    serper_status: int = 200,
    meteo_date: dt.date | None = None,
    nchmf_fail_lu: bool = False,
    tile_status: int = 200,
):
    today_iso = (meteo_date or tt.hom_nay_vn()).isoformat()

    def handler(req: httpx.Request) -> httpx.Response:
        url = str(req.url)
        if url.startswith("https://api.openai.com/v1/models/"):
            return httpx.Response(openai_status, json=openai_body or {"id": "gpt-6-luna"})
        if url.endswith("/collections/hue_full_corpus_7a2_e5_small_384"):
            return httpx.Response(200, json={
                "result": {
                    "status": "green",
                    "config": {
                        "params": {
                            "vectors": {"dense": {"size": 384, "distance": "Cosine"}},
                            "sparse_vectors": {"sparse": {}},
                        }
                    },
                }
            })
        if url.endswith("/points/count"):
            return httpx.Response(200, json={"result": {"count": qdrant_count}})
        if url.endswith("/points/scroll"):
            return httpx.Response(200, json={"result": {"points": [{
                "id": "p1",
                "vector": {"dense": [0.01] * 384},
                "payload": {"source": "heritages/heritage/Đại Nội Huế.md", "text": "Đại Nội Huế"},
            }]}})
        if url.endswith("/points/search"):
            return httpx.Response(200, json={"result": [{"id": "p1", "score": 0.99, "payload": {"source": "heritages/heritage/Đại Nội Huế.md"}}]})
        if url == tw.SERPER_URL:
            return httpx.Response(serper_status, json={"organic": [
                {"title": "Đại Nội Huế", "link": "https://hue.example.vn/dai-noi", "snippet": "Kinh thành Huế."}
            ]})
        if url.startswith(tt.OPEN_METEO_URL):
            base_day = meteo_date or tt.hom_nay_vn()
            days = [(base_day + dt.timedelta(days=i)).isoformat() for i in range(tt.SO_NGAY)]
            return httpx.Response(200, json={
                "current": {"time": f"{base_day.isoformat()}T09:00", "temperature_2m": 26.5},
                "daily": {
                    "time": days,
                    "temperature_2m_max": [29.0] * tt.SO_NGAY,
                    "temperature_2m_min": [22.0] * tt.SO_NGAY,
                    "precipitation_probability_max": [20] * tt.SO_NGAY,
                    "precipitation_sum": [0.0] * tt.SO_NGAY,
                },
            })
        if url.startswith(tt.NCHMF_URL):
            return httpx.Response(200, content=b"<html>nchmf</html>")
        if url.startswith(tt.LU_QUET_URL):
            return httpx.Response(503 if nchmf_fail_lu else 200, content=b"<html>luquet</html>")
        if "openstreetmap.de" in url:
            return httpx.Response(tile_status, headers={"content-type": "image/png"}, content=b"\x89PNG\r\n\x1a\n")
        return httpx.Response(404)

    return httpx.MockTransport(handler)


def test_preflight_never_imports_api_app_or_embedding():
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys, ops.preflight; "
            "assert 'api.app' not in sys.modules; "
            "assert 'sentence_transformers' not in sys.modules; "
            "assert 'torch' not in sys.modules",
        ],
        cwd=BACKEND_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr


def test_preflight_all_ok_returns_exit_0_and_no_secret_leak():
    settings = copy.deepcopy(load_settings(validate_private_paths=False))
    env = {"OPENAI_API_KEY": "dummy-openai-token-12345", "SERPER_API_KEY": "dummy-serper-token-67890"}
    report = asyncio.run(
        pf.run_preflight(
            profile="aws",
            strict_demo=True,
            settings=settings,
            env=env,
            transport=_mock_transport(),
        )
    )
    dumped = json.dumps(report, ensure_ascii=False)
    assert report["exit_code"] == 0
    assert "dummy-openai-token-12345" not in dumped and "dummy-serper-token-67890" not in dumped
    statuses = {c["name"]: c["status"] for c in report["checks"]}
    assert statuses == {
        "openai": "OK",
        "qdrant": "OK",
        "serper": "OK",
        "open_meteo": "OK",
        "nchmf": "OK",
        "osm_tiles": "OK",
        "local_assets": "OK",
    }


def test_preflight_qdrant_count_mismatch_blocks_with_exit_1():
    settings = copy.deepcopy(load_settings(validate_private_paths=False))
    env = {"OPENAI_API_KEY": "sk-test", "SERPER_API_KEY": "serper-test"}
    report = asyncio.run(
        pf.run_preflight(
            profile="aws",
            settings=settings,
            env=env,
            transport=_mock_transport(qdrant_count=9539),
        )
    )
    q = next(c for c in report["checks"] if c["name"] == "qdrant")
    assert q["status"] == "BLOCKED" and q["code"] == "point_count_mismatch"
    assert report["exit_code"] == 1


def test_preflight_serper_skipped_when_disabled_and_strict_demo_upgrades_degraded():
    settings = copy.deepcopy(load_settings(validate_private_paths=False))
    settings["assistant"]["tra_web"] = False
    env = {"OPENAI_API_KEY": "sk-test"}

    non_strict = asyncio.run(
        pf.run_preflight(
            profile="aws",
            strict_demo=False,
            settings=settings,
            env=env,
            transport=_mock_transport(nchmf_fail_lu=True),
        )
    )
    by_name = {c["name"]: c for c in non_strict["checks"]}
    assert by_name["serper"]["status"] == "SKIPPED" and by_name["serper"]["code"] == "feature_disabled"
    assert by_name["nchmf"]["status"] == "DEGRADED"
    assert non_strict["exit_code"] == 0

    strict = asyncio.run(
        pf.run_preflight(
            profile="aws",
            strict_demo=True,
            settings=settings,
            env=env,
            transport=_mock_transport(nchmf_fail_lu=True),
        )
    )
    assert strict["exit_code"] == 1


def test_preflight_openai_404_vs_429_quota_and_cli_exit_2(capsys):
    settings = copy.deepcopy(load_settings(validate_private_paths=False))
    env = {"OPENAI_API_KEY": "sk-test", "SERPER_API_KEY": "serper-test"}

    r_404 = asyncio.run(
        pf.run_preflight(
            profile="aws",
            strict_demo=False,
            settings=settings,
            env=env,
            transport=_mock_transport(openai_status=404),
        )
    )
    o_404 = next(c for c in r_404["checks"] if c["name"] == "openai")
    assert o_404["status"] == "DEGRADED" and o_404["code"] == "model_metadata_not_found"
    assert r_404["exit_code"] == 0

    r_quota = asyncio.run(
        pf.run_preflight(
            profile="aws",
            settings=settings,
            env=env,
            transport=_mock_transport(openai_status=429, openai_body={"error": {"code": "insufficient_quota"}}),
        )
    )
    o_quota = next(c for c in r_quota["checks"] if c["name"] == "openai")
    assert o_quota["status"] == "BLOCKED" and o_quota["code"] == "quota_exceeded"
    assert r_quota["exit_code"] == 1

    # CLI lỗi tham số trả exit 2
    assert pf.main(["--profile", "unknown-profile"]) == 2
