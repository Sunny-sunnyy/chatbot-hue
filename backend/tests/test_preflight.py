"""Unit test 0 USD cho `ops.preflight` (Đợt 9 Mục 3d)."""
import asyncio
import copy
import datetime as dt
import json
import subprocess
import sys

import httpx

from core.settings_loader import BACKEND_DIR, load_settings
from llm import weather_forecast as tt
from llm import web_fallback as tw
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
        if "arcgisonline.com" in url or "openstreetmap.de" in url:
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
            profile="build-host",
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
            profile="build-host",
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
            profile="build-host",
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
            profile="build-host",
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
            profile="build-host",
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
            profile="build-host",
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


def _seed_local_repo(
    root,
    *,
    with_dist: bool = True,
    with_deploy: bool = True,
    deploy_subdir: str = "deploy/docker",
    manifest: dict | None = None,
    with_img: bool = True,
):
    (root / "backend" / "config").mkdir(parents=True, exist_ok=True)
    (root / "backend" / "config" / "settings.yaml").write_text("assistant: {}\n", encoding="utf-8")
    pub_anh = root / "frontend" / "public" / "anh" / "lich"
    pub_anh.mkdir(parents=True, exist_ok=True)
    data = {"anh": [{"id_diem": "d1", "src": "/anh/lich/a.jpg"}]} if manifest is None else manifest
    (pub_anh / "bang_anh.json").write_text(json.dumps(data), encoding="utf-8")
    if with_img:
        (pub_anh / "a.jpg").write_bytes(b"fake-jpg")
    if with_dist:
        (root / "frontend" / "dist").mkdir(parents=True, exist_ok=True)
        (root / "frontend" / "dist" / "index.html").write_text("<html></html>", encoding="utf-8")
    if with_deploy:
        target = root / deploy_subdir
        target.mkdir(parents=True, exist_ok=True)
        (target / "dong_goi.sh").write_text("#!/bin/sh\n# so_tay ho_so_chu_de use_llm\n", encoding="utf-8")
        (target / "compose.yml").write_text("services:\n  qdrant: {}\n  app: {}\n  caddy: {}\n", encoding="utf-8")


def test_preflight_p1_profiles_and_anh_manifest(tmp_path, monkeypatch):
    settings = copy.deepcopy(load_settings(validate_private_paths=False))
    settings["assistant"]["anh_lich"] = True
    settings["assistant"]["luu_tru_lich"] = False
    settings["assistant"]["lich_trinh_bang_anh"] = "../frontend/public/anh/lich/bang_anh.json"

    def _check(root, profile: str):
        monkeypatch.setattr(pf, "REPO_ROOT", root)
        monkeypatch.setattr(pf, "BACKEND_DIR", root / "backend")
        return pf.check_local_assets_and_packaging(settings, profile)

    # aws trong ảnh Docker: bắt buộc frontend/dist/index.html, không bắt buộc deploy/compose
    aws_ok = tmp_path / "aws_ok"
    _seed_local_repo(aws_ok, with_dist=True, with_deploy=False)
    r_aws_ok = _check(aws_ok, "aws")
    assert r_aws_ok.status == "OK" and r_aws_ok.code == "assets_and_config_ok"

    aws_no_dist = tmp_path / "aws_no_dist"
    _seed_local_repo(aws_no_dist, with_dist=False, with_deploy=True)
    r_no_dist = _check(aws_no_dist, "aws")
    assert r_no_dist.status == "BLOCKED" and r_no_dist.code == "missing_frontend_dist"

    # demo-local thiếu dist chỉ DEGRADED
    r_demo = _check(aws_no_dist, "demo-local")
    assert r_demo.status == "DEGRADED" and r_demo.code == "missing_frontend_dist"

    # build-host không cần dist nhưng bắt buộc dong_goi.sh + compose.yml (fallback deploy/docker)
    r_bh_ok = _check(aws_no_dist, "build-host")
    assert r_bh_ok.status == "OK"
    r_bh_miss = _check(aws_ok, "build-host")
    assert r_bh_miss.status == "BLOCKED" and r_bh_miss.code == "missing_deploy_files"

    # ưu tiên deploy/02_dong_goi_va_day_len/docker/ khi tồn tại (kể cả khi thiếu 1 trong 2 file ở 02)
    bh_02_ok = tmp_path / "bh_02_ok"
    _seed_local_repo(bh_02_ok, with_dist=False, with_deploy=True, deploy_subdir="deploy/02_dong_goi_va_day_len/docker")
    r_02_ok = _check(bh_02_ok, "build-host")
    assert r_02_ok.status == "OK"

    bh_02_broken = tmp_path / "bh_02_broken"
    _seed_local_repo(bh_02_broken, with_dist=False, with_deploy=True, deploy_subdir="deploy/docker")
    (bh_02_broken / "deploy" / "02_dong_goi_va_day_len" / "docker").mkdir(parents=True, exist_ok=True)
    (bh_02_broken / "deploy" / "02_dong_goi_va_day_len" / "docker" / "dong_goi.sh").write_text("#!/bin/sh\n# so_tay ho_so_chu_de use_llm\n", encoding="utf-8")
    r_02_broken = _check(bh_02_broken, "build-host")
    assert r_02_broken.status == "BLOCKED" and r_02_broken.code == "missing_deploy_files"

    # sai khoá manifest (`diem` thay vì `anh`) hoặc thiếu file ảnh => BLOCKED
    bad_key = tmp_path / "bad_key"
    _seed_local_repo(bad_key, with_dist=True, with_deploy=False, manifest={"diem": [{"id_diem": "d1", "src": "/anh/lich/a.jpg"}]})
    r_bad_key = _check(bad_key, "aws")
    assert r_bad_key.status == "BLOCKED" and r_bad_key.code == "invalid_anh_lich_manifest"

    miss_img = tmp_path / "miss_img"
    _seed_local_repo(miss_img, with_dist=True, with_deploy=False, with_img=False)
    r_miss_img = _check(miss_img, "aws")
    assert r_miss_img.status == "BLOCKED" and r_miss_img.code == "missing_anh_lich_file"
