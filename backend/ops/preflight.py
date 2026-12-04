"""CLI Pre-flight Check (Đợt 9 Mục 3d): kiểm tra nhanh 6 nhóm dịch vụ ngoài + Qdrant + gói local/AWS.

Chạy từ `backend/`:
    uv run --env-file ../.env python -m ops.preflight --profile demo-local [--json] [--strict-demo] [--live]

Nguyên tắc:
- KHÔNG import `api.app`, KHÔNG nạp mô hình embedding, KHÔNG mở server.
- KHÔNG đọc trực tiếp file `.env` hay in/log secret, query, body phản hồi, exception thô hay chữ model.
- Timeout 4.5s mỗi đích, deadline tổng 15s, chạy đồng thời, không tự retry.
- Exit: 0 (core đạt), 1 (core không đạt / strict-demo trượt), 2 (lỗi CLI hoặc cấu hình).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import time
from dataclasses import asdict, dataclass
from importlib.util import find_spec
from typing import Any

import httpx
from core.constants import TILE_DARK_BASE_TEMPLATE, TILE_DARK_REF_TEMPLATE, TILE_TEMPLATE
from core.settings_loader import BACKEND_DIR, load_settings
from llm import weather_forecast as tt
from llm import web_fallback as tw

REPO_ROOT = BACKEND_DIR.parent
BUILD_RECORDS_DIR = REPO_ROOT / "data" / "full_corpus_builds"
CANDIDATE_BUILD_FILE = {"e5-small-384": "hue_full_corpus_7a2_e5_small_384.json"}
TARGET_TIMEOUT_S = 4.5
TOTAL_DEADLINE_S = 15.0
SLOW_THRESHOLD_MS = 2500.0
HUE_TILE_COORDS = (13, 6544, 3715)  # quanh trung tâm Huế (16.4637, 107.5909)


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: str  # OK | SLOW | DEGRADED | BLOCKED | SKIPPED
    required: bool
    elapsed_ms: float
    http_status: int | None
    code: str


def _elapsed_ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 1)


def _ok_or_slow(elapsed_ms: float) -> str:
    return "SLOW" if elapsed_ms >= SLOW_THRESHOLD_MS else "OK"


def _load_build_record(candidate_id: str) -> dict | None:
    rel = CANDIDATE_BUILD_FILE.get(candidate_id)
    if not rel:
        return None
    path = BUILD_RECORDS_DIR / rel
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _safe_error_code(resp: httpx.Response) -> str | None:
    """Chỉ rút mã lỗi chuẩn hoá (`error.code` / `error.type`), tuyệt đối không trả nội dung phản hồi."""
    try:
        data = resp.json()
        err = data.get("error") if isinstance(data, dict) else None
        if isinstance(err, dict):
            code = err.get("code") or err.get("type")
            if isinstance(code, str) and re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", code):
                return code.lower()
    except ValueError:
        pass
    return None


async def probe_openai(
    client: httpx.AsyncClient,
    settings: dict,
    *,
    env: Any = os.environ,
    required: bool = True,
) -> CheckResult:
    started = time.perf_counter()
    gen = settings.get("full_corpus_generation") or {}
    if gen.get("provider") != "openai":
        return CheckResult("openai", "SKIPPED", False, _elapsed_ms(started), None, "provider_not_openai")
    api_key = (env.get(gen.get("api_key_env", "OPENAI_API_KEY")) or "").strip()
    if not api_key:
        return CheckResult("openai", "BLOCKED", required, _elapsed_ms(started), None, "missing_api_key")
    model_id = str(gen.get("model") or "gpt-6-luna")
    url = f"https://api.openai.com/v1/models/{model_id}"
    try:
        resp = await client.get(url, headers={"Authorization": f"Bearer {api_key}"}, timeout=TARGET_TIMEOUT_S)
    except httpx.TimeoutException:
        return CheckResult("openai", "DEGRADED", required, _elapsed_ms(started), None, "timeout")
    except httpx.HTTPError:
        return CheckResult("openai", "BLOCKED", required, _elapsed_ms(started), None, "network_error")

    ms = _elapsed_ms(started)
    st = resp.status_code
    if st == 200:
        return CheckResult("openai", _ok_or_slow(ms), required, ms, st, "model_ok")
    if st in (401, 403):
        return CheckResult("openai", "BLOCKED", required, ms, st, "auth_error")
    if st == 404:
        return CheckResult("openai", "DEGRADED", required, ms, st, "model_metadata_not_found")
    if st == 429:
        err_code = _safe_error_code(resp)
        if err_code and "quota" in err_code:
            return CheckResult("openai", "BLOCKED", required, ms, st, "quota_exceeded")
        return CheckResult("openai", "DEGRADED", required, ms, st, "rate_limited")
    return CheckResult("openai", "DEGRADED", required, ms, st, f"http_{st}")


async def probe_openai_live(
    client: httpx.AsyncClient,
    base_url: str,
    *,
    required: bool = True,
) -> CheckResult:
    started = time.perf_counter()
    url = f"{base_url.rstrip('/')}/api/chat/stream"
    try:
        async with client.stream(
            "POST",
            url,
            json={"query": "Đại Nội Huế ở đâu?"},
            timeout=10.0,
        ) as resp:
            ms = _elapsed_ms(started)
            if resp.status_code != 200:
                return CheckResult("openai_live", "BLOCKED", required, ms, resp.status_code, f"http_{resp.status_code}")
            has_sources = False
            has_done_ok = False
            event_name = ""
            async for line in resp.aiter_lines():
                if line.startswith("event:"):
                    event_name = line[6:].strip()
                elif line.startswith("data:"):
                    raw_data = line[5:].strip()
                    if event_name == "sources":
                        try:
                            src = json.loads(raw_data)
                            has_sources = isinstance(src, list) and len(src) > 0
                        except ValueError:
                            pass
                    elif event_name == "done":
                        try:
                            done = json.loads(raw_data)
                            has_done_ok = isinstance(done, dict) and done.get("outcome") == "success"
                        except ValueError:
                            pass
                        break
            ms = _elapsed_ms(started)
            if has_sources and has_done_ok:
                return CheckResult("openai_live", _ok_or_slow(ms), required, ms, 200, "live_stream_ok")
            return CheckResult("openai_live", "DEGRADED", required, ms, 200, "live_stream_incomplete")
    except httpx.TimeoutException:
        return CheckResult("openai_live", "DEGRADED", required, _elapsed_ms(started), None, "timeout")
    except httpx.HTTPError:
        return CheckResult("openai_live", "BLOCKED", required, _elapsed_ms(started), None, "network_error")


async def probe_qdrant(
    client: httpx.AsyncClient,
    settings: dict,
    *,
    required: bool = True,
) -> CheckResult:
    started = time.perf_counter()
    runtime = settings.get("full_corpus_runtime") or {}
    candidate_id = str(runtime.get("candidate_id") or "")
    record = _load_build_record(candidate_id)
    if not isinstance(record, dict):
        return CheckResult("qdrant", "BLOCKED", required, _elapsed_ms(started), None, "missing_build_record")

    col = str(record.get("collection_name") or "")
    expected_count = int((record.get("qdrant") or {}).get("point_count") or 0)
    expected_dim = int((record.get("dense") or {}).get("dimension") or 0)
    expected_dense_name = str((record.get("qdrant") or {}).get("dense_vector_name") or "dense")
    expected_sparse_name = str((record.get("qdrant") or {}).get("sparse_vector_name") or "sparse")
    base_url = str((settings.get("vector_database") or {}).get("url") or "").rstrip("/")
    if not base_url or not col or expected_count <= 0:
        return CheckResult("qdrant", "BLOCKED", required, _elapsed_ms(started), None, "invalid_qdrant_config")

    col_url = f"{base_url}/collections/{col}"
    try:
        info_resp = await client.get(col_url, timeout=TARGET_TIMEOUT_S)
        if info_resp.status_code != 200:
            code = f"collection_http_{info_resp.status_code}"
            return CheckResult("qdrant", "BLOCKED", required, _elapsed_ms(started), info_resp.status_code, code)
        info = (info_resp.json() or {}).get("result") or {}
        params = (info.get("config") or {}).get("params") or {}
        vectors = params.get("vectors") or {}
        sparse_vectors = params.get("sparse_vectors") or {}
        dense_cfg = vectors.get(expected_dense_name) if isinstance(vectors, dict) else None
        if (
            not isinstance(dense_cfg, dict)
            or dense_cfg.get("size") != expected_dim
            or str(dense_cfg.get("distance") or "").lower() != "cosine"
            or expected_sparse_name not in sparse_vectors
        ):
            return CheckResult("qdrant", "BLOCKED", required, _elapsed_ms(started), 200, "schema_mismatch")

        cnt_resp = await client.post(f"{col_url}/points/count", json={"exact": True}, timeout=TARGET_TIMEOUT_S)
        if cnt_resp.status_code != 200:
            code = f"count_http_{cnt_resp.status_code}"
            return CheckResult("qdrant", "BLOCKED", required, _elapsed_ms(started), cnt_resp.status_code, code)
        exact_count = ((cnt_resp.json() or {}).get("result") or {}).get("count")
        if exact_count != expected_count:
            return CheckResult("qdrant", "BLOCKED", required, _elapsed_ms(started), 200, "point_count_mismatch")

        # Kiểm tra truy vấn thật trên collection mà không nạp embedding model:
        # lấy 1 vector thật từ scroll rồi gọi /points/search để xác nhận index trả payload hợp lệ.
        scroll_resp = await client.post(
            f"{col_url}/points/scroll",
            json={"limit": 1, "with_payload": True, "with_vector": True},
            timeout=TARGET_TIMEOUT_S,
        )
        if scroll_resp.status_code != 200:
            code = f"scroll_http_{scroll_resp.status_code}"
            return CheckResult("qdrant", "DEGRADED", required, _elapsed_ms(started), scroll_resp.status_code, code)
        points = ((scroll_resp.json() or {}).get("result") or {}).get("points") or []
        if not points:
            return CheckResult("qdrant", "BLOCKED", required, _elapsed_ms(started), 200, "empty_points")
        pt = points[0]
        vec = (pt.get("vector") or {}).get(expected_dense_name)
        payload = pt.get("payload") or {}
        valid_payload = str(payload.get("source") or "").endswith(".md")
        if not isinstance(vec, list) or len(vec) != expected_dim or not valid_payload:
            return CheckResult("qdrant", "BLOCKED", required, _elapsed_ms(started), 200, "invalid_point_payload")

        search_resp = await client.post(
            f"{col_url}/points/search",
            json={"vector": {"name": expected_dense_name, "vector": vec}, "limit": 1, "with_payload": True},
            timeout=TARGET_TIMEOUT_S,
        )
        ms = _elapsed_ms(started)
        if search_resp.status_code != 200:
            code = f"search_http_{search_resp.status_code}"
            return CheckResult("qdrant", "DEGRADED", required, ms, search_resp.status_code, code)
        hits = (search_resp.json() or {}).get("result") or []
        if not hits or not str((hits[0].get("payload") or {}).get("source") or "").endswith(".md"):
            return CheckResult("qdrant", "BLOCKED", required, ms, 200, "search_empty_or_invalid")
        return CheckResult("qdrant", _ok_or_slow(ms), required, ms, 200, "qdrant_ok")
    except httpx.TimeoutException:
        return CheckResult("qdrant", "BLOCKED", required, _elapsed_ms(started), None, "timeout")
    except (httpx.HTTPError, ValueError, TypeError):
        return CheckResult("qdrant", "BLOCKED", required, _elapsed_ms(started), None, "network_or_parse_error")


async def probe_serper(
    client: httpx.AsyncClient,
    settings: dict,
    *,
    env: Any = os.environ,
    required: bool = False,
) -> CheckResult:
    started = time.perf_counter()
    if not (settings.get("assistant") or {}).get("tra_web", False):
        return CheckResult("serper", "SKIPPED", False, _elapsed_ms(started), None, "feature_disabled")
    api_key = (env.get(tw.SERPER_API_KEY_ENV) or "").strip()
    if not api_key:
        status = "BLOCKED" if required else "DEGRADED"
        return CheckResult("serper", status, required, _elapsed_ms(started), None, "missing_api_key")
    try:
        resp = await client.post(
            tw.SERPER_URL,
            headers={"X-API-KEY": api_key},
            json={"q": "Đại Nội Huế", "gl": "vn", "hl": "vi", "num": tw.MAX_RESULTS},
            timeout=TARGET_TIMEOUT_S,
        )
    except httpx.TimeoutException:
        return CheckResult("serper", "DEGRADED", required, _elapsed_ms(started), None, "timeout")
    except httpx.HTTPError:
        return CheckResult("serper", "DEGRADED", required, _elapsed_ms(started), None, "network_error")

    ms = _elapsed_ms(started)
    st = resp.status_code
    if st in (401, 403):
        return CheckResult("serper", "BLOCKED" if required else "DEGRADED", required, ms, st, "auth_or_quota")
    if st == 429:
        return CheckResult("serper", "DEGRADED", required, ms, st, "rate_limited")
    if st != 200:
        return CheckResult("serper", "DEGRADED", required, ms, st, f"http_{st}")
    try:
        so_web = tw.doc_ket_qua(resp.json())
    except ValueError:
        so_web = None
    if so_web is None:
        return CheckResult("serper", "DEGRADED", required, ms, st, "schema_invalid")
    if not so_web:
        return CheckResult("serper", "DEGRADED", required, ms, st, "empty_results")
    return CheckResult("serper", _ok_or_slow(ms), required, ms, st, "serper_ok")


async def probe_open_meteo(
    client: httpx.AsyncClient,
    settings: dict,
    *,
    required: bool = False,
) -> CheckResult:
    started = time.perf_counter()
    if not (settings.get("assistant") or {}).get("thoi_tiet", False):
        return CheckResult("open_meteo", "SKIPPED", False, _elapsed_ms(started), None, "feature_disabled")
    params = {
        "latitude": tt.HUE_LAT,
        "longitude": tt.HUE_LON,
        "timezone": "Asia/Ho_Chi_Minh",
        "forecast_days": tt.SO_NGAY,
        "current": "temperature_2m",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,precipitation_sum",
    }
    try:
        resp = await client.get(tt.OPEN_METEO_URL, params=params, timeout=TARGET_TIMEOUT_S)
    except httpx.TimeoutException:
        return CheckResult("open_meteo", "DEGRADED", required, _elapsed_ms(started), None, "timeout")
    except httpx.HTTPError:
        return CheckResult("open_meteo", "DEGRADED", required, _elapsed_ms(started), None, "network_error")

    ms = _elapsed_ms(started)
    if resp.status_code != 200:
        return CheckResult("open_meteo", "DEGRADED", required, ms, resp.status_code, f"http_{resp.status_code}")
    try:
        du_bao = tt.doc_phan_hoi(resp.json())
    except (ValueError, KeyError, TypeError):
        return CheckResult("open_meteo", "DEGRADED", required, ms, resp.status_code, "schema_invalid")
    if not du_bao.ngay or du_bao.ngay[0]["ngay"] != tt.hom_nay_vn():
        return CheckResult("open_meteo", "DEGRADED", required, ms, resp.status_code, "date_mismatch")
    return CheckResult("open_meteo", _ok_or_slow(ms), required, ms, resp.status_code, "open_meteo_ok")


async def _head_or_bounded_get(client: httpx.AsyncClient, url: str) -> tuple[int | None, str | None]:
    try:
        async with client.stream("GET", url, timeout=TARGET_TIMEOUT_S, follow_redirects=True) as resp:
            async for _ in resp.aiter_bytes():
                break
            return resp.status_code, None
    except httpx.TimeoutException:
        return None, "timeout"
    except httpx.HTTPError:
        return None, "network_error"


async def probe_nchmf(client: httpx.AsyncClient, *, required: bool = False) -> CheckResult:
    started = time.perf_counter()
    res_main, res_lu = await asyncio.gather(
        _head_or_bounded_get(client, tt.NCHMF_URL),
        _head_or_bounded_get(client, tt.LU_QUET_URL),
    )
    ms = _elapsed_ms(started)
    ok_main = res_main[0] is not None and res_main[0] < 400
    ok_lu = res_lu[0] is not None and res_lu[0] < 400
    http_st = res_main[0] if res_main[0] is not None else res_lu[0]
    if ok_main and ok_lu:
        return CheckResult("nchmf", _ok_or_slow(ms), required, ms, http_st, "nchmf_ok")
    if ok_main or ok_lu:
        return CheckResult("nchmf", "DEGRADED", required, ms, http_st, "nchmf_partial")
    return CheckResult("nchmf", "DEGRADED", required, ms, http_st, res_main[1] or res_lu[1] or "nchmf_unreachable")


async def probe_osm_tiles(
    client: httpx.AsyncClient,
    settings: dict,
    *,
    required: bool = False,
) -> CheckResult:
    started = time.perf_counter()
    if not (settings.get("assistant") or {}).get("ban_do_lich", False):
        return CheckResult("osm_tiles", "SKIPPED", False, _elapsed_ms(started), None, "feature_disabled")
    z, x, y = HUE_TILE_COORDS
    tile_urls = (
        TILE_TEMPLATE.format(z=z, x=x, y=y),
        TILE_DARK_BASE_TEMPLATE.format(z=z, x=x, y=y),
        TILE_DARK_REF_TEMPLATE.format(z=z, x=x, y=y),
    )

    async def _fetch_one(url: str) -> tuple[int | None, str | None]:
        try:
            resp = await client.get(url, timeout=TARGET_TIMEOUT_S, headers={"User-Agent": "hue-rag-preflight/1.0"})
        except httpx.TimeoutException:
            return None, "timeout"
        except httpx.HTTPError:
            return None, "network_error"
        ctype = (resp.headers.get("content-type") or "").lower()
        if resp.status_code == 200 and ctype.startswith("image/") and len(resp.content) > 0:
            return 200, None
        if resp.status_code != 200:
            return resp.status_code, f"http_{resp.status_code}"
        return resp.status_code, "invalid_tile_content"

    results = await asyncio.gather(*(_fetch_one(url) for url in tile_urls))
    ms = _elapsed_ms(started)
    for http_st, err_code in results:
        if err_code is not None:
            return CheckResult("osm_tiles", "DEGRADED", required, ms, http_st, err_code)
    return CheckResult("osm_tiles", _ok_or_slow(ms), required, ms, 200, "osm_tile_ok")


def _check_itinerary_image_assets(assistant_cfg: dict, pub_anh: Any) -> str | None:
    if not assistant_cfg.get("anh_lich", False):
        return None
    anh_path = (BACKEND_DIR / str(assistant_cfg.get("lich_trinh_bang_anh") or "")).resolve()
    if not anh_path.is_file():
        return "missing_anh_lich_manifest"
    try:
        bang_anh = json.loads(anh_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "invalid_anh_lich_manifest"
    anh_items = bang_anh.get("anh") if isinstance(bang_anh, dict) else None
    if not isinstance(anh_items, list) or not anh_items:
        return "invalid_anh_lich_manifest"
    for item in anh_items:
        src = str(item.get("src") or "") if isinstance(item, dict) else ""
        if not src or not (pub_anh.parent / src.lstrip("/")).is_file():
            return "missing_anh_lich_file"
    return None


def _check_lodging_image_assets(assistant_cfg: dict, pub_anh: Any) -> str | None:
    if not assistant_cfg.get("luu_tru_lich", False):
        return None
    lt_path = (BACKEND_DIR / str(assistant_cfg.get("lich_trinh_bang_luu_tru") or "")).resolve()
    if not lt_path.is_file():
        return "missing_luu_tru_manifest"
    try:
        bang_lt = json.loads(lt_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "invalid_luu_tru_manifest"
    for item in (bang_lt.get("co_so") or []) if isinstance(bang_lt, dict) else []:
        anh = item.get("anh") if isinstance(item, dict) else None
        if isinstance(anh, str) and anh and not (pub_anh.parent / anh.lstrip("/")).is_file():
            return "missing_anh_ks_file"
    return None


def _check_docx_and_article_images(assistant_cfg: dict, pub_anh: Any) -> str | None:
    if not (assistant_cfg.get("so_tay") or assistant_cfg.get("ho_so_chu_de")):
        return None
    if find_spec("docx") is None:
        return "missing_python_docx"
    api_dir = BACKEND_DIR / "api"
    if not api_dir.is_dir():
        return None
    map_path = api_dir / "anh_bai_map.json"
    if not map_path.is_file():
        return "missing_anh_bai_map"
    try:
        mapping = json.loads(map_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "invalid_anh_bai_map"
    if not isinstance(mapping, dict) or not mapping:
        return "invalid_anh_bai_map"
    for src in mapping.values():
        if not isinstance(src, str) or not src.startswith("/anh/") or ".." in src:
            return "invalid_anh_bai_map"
        if not (pub_anh.parent / src.lstrip("/")).is_file():
            return "missing_anh_bai_file"
    return None


def _check_packaging_files(profile: str) -> tuple[str, str] | None:
    docker_dir = REPO_ROOT / "deploy" / "02_dong_goi_va_day_len" / "docker"
    if not (docker_dir / "dong_goi.sh").is_file() and not (docker_dir / "compose.yml").is_file():
        docker_dir = REPO_ROOT / "deploy" / "docker"
    dong_goi = docker_dir / "dong_goi.sh"
    compose = docker_dir / "compose.yml"
    if not (profile == "build-host" or dong_goi.is_file() or compose.is_file()):
        return None
    if not dong_goi.is_file() or not compose.is_file():
        return ("BLOCKED" if profile == "build-host" else "DEGRADED"), "missing_deploy_files"
    dg_text = dong_goi.read_text(encoding="utf-8")
    cp_text = compose.read_text(encoding="utf-8")
    if "so_tay" not in dg_text or "ho_so_chu_de" not in dg_text or "use_llm" not in dg_text:
        return "BLOCKED", "dong_goi_missing_guards"
    if "qdrant:" not in cp_text or "app:" not in cp_text or "caddy:" not in cp_text:
        return "BLOCKED", "compose_missing_services"
    return None


def check_local_assets_and_packaging(settings: dict, profile: str, *, required: bool = True) -> CheckResult:
    """Kiểm ảnh / manifest cục bộ và bất biến cấu hình đóng gói `deploy/docker/dong_goi.sh` + `compose.yml`."""
    started = time.perf_counter()
    pub_anh = REPO_ROOT / "frontend" / "public" / "anh"
    assistant_cfg = settings.get("assistant") or {}

    err_code = (
        _check_itinerary_image_assets(assistant_cfg, pub_anh)
        or _check_lodging_image_assets(assistant_cfg, pub_anh)
        or _check_docx_and_article_images(assistant_cfg, pub_anh)
    )
    if err_code:
        return CheckResult("local_assets", "BLOCKED", required, _elapsed_ms(started), None, err_code)

    dist_index = REPO_ROOT / "frontend" / "dist" / "index.html"
    if profile == "aws" and not dist_index.is_file():
        return CheckResult("local_assets", "BLOCKED", required, _elapsed_ms(started), None, "missing_frontend_dist")
    if profile == "demo-local" and not dist_index.is_file():
        return CheckResult("local_assets", "DEGRADED", required, _elapsed_ms(started), None, "missing_frontend_dist")

    if profile == "aws":
        return CheckResult("local_assets", "OK", required, _elapsed_ms(started), None, "assets_and_config_ok")

    pkg_err = _check_packaging_files(profile)
    if pkg_err:
        return CheckResult("local_assets", pkg_err[0], required, _elapsed_ms(started), None, pkg_err[1])

    return CheckResult("local_assets", "OK", required, _elapsed_ms(started), None, "assets_and_config_ok")


def compute_exit_code(results: list[CheckResult], *, strict_demo: bool) -> int:
    for r in results:
        if not r.required:
            continue
        if r.status == "BLOCKED":
            return 1
        if r.status == "DEGRADED":
            if strict_demo or r.name in ("qdrant", "local_assets", "openai_live"):
                return 1
    return 0


async def run_preflight(
    *,
    profile: str,
    strict_demo: bool = False,
    live: bool = False,
    base_url: str | None = None,
    settings: dict | None = None,
    env: Any = os.environ,
    transport: httpx.AsyncBaseTransport | None = None,
) -> dict[str, Any]:
    if settings is None:
        settings = load_settings(validate_private_paths=False)
    assistant_cfg = settings.get("assistant") or {}
    opt_req = bool(strict_demo)
    live_url = base_url or ("http://127.0.0.1:8010" if profile == "demo-local" else "http://127.0.0.1")

    started = time.perf_counter()
    async with httpx.AsyncClient(transport=transport) as client:
        tasks = [
            probe_openai(client, settings, env=env, required=True),
            probe_qdrant(client, settings, required=True),
            probe_serper(client, settings, env=env, required=opt_req and bool(assistant_cfg.get("tra_web", False))),
            probe_open_meteo(client, settings, required=opt_req and bool(assistant_cfg.get("thoi_tiet", False))),
            probe_nchmf(client, required=opt_req and bool(assistant_cfg.get("thoi_tiet", False))),
            probe_osm_tiles(client, settings, required=opt_req and bool(assistant_cfg.get("ban_do_lich", False))),
        ]
        if live:
            tasks.append(probe_openai_live(client, live_url, required=True))

        try:
            async with asyncio.timeout(TOTAL_DEADLINE_S):
                results = list(await asyncio.gather(*tasks))
        except TimeoutError:
            results = [CheckResult("deadline", "BLOCKED", True, _elapsed_ms(started), None, "total_deadline_exceeded")]

    results.append(check_local_assets_and_packaging(settings, profile, required=True))
    exit_code = compute_exit_code(results, strict_demo=strict_demo)
    return {
        "profile": profile,
        "strict_demo": strict_demo,
        "live": live,
        "elapsed_ms": _elapsed_ms(started),
        "exit_code": exit_code,
        "checks": [asdict(r) for r in results],
    }


def _format_human(report: dict[str, Any]) -> str:
    lines = [
        f"Pre-flight profile={report['profile']} strict_demo={report['strict_demo']} "
        f"live={report['live']} elapsed_ms={report['elapsed_ms']} exit_code={report['exit_code']}"
    ]
    for c in report["checks"]:
        req = "REQ" if c["required"] else "OPT"
        http_s = str(c["http_status"]) if c["http_status"] is not None else "-"
        lines.append(
            f"  [{c['status']:8s}] {c['name']:14s} ({req}) http={http_s:3s} "
            f"{c['elapsed_ms']:7.1f}ms code={c['code']}"
        )
    return "\n".join(lines)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Hue RAG Pre-flight Check (0 USD mặc định; không in secret/body).")
    parser.add_argument("--profile", choices=("demo-local", "aws", "build-host"), default="demo-local")
    parser.add_argument("--json", action="store_true", dest="as_json", help="In JSON sạch ra stdout.")
    parser.add_argument(
        "--strict-demo",
        action="store_true",
        help="Nâng lỗi dịch vụ demo đang bật thành chưa sẵn sàng.",
    )
    parser.add_argument("--live", action="store_true", help="Gọi thử 1 lượt /api/chat/stream công khai.")
    parser.add_argument("--base-url", default=None, help="URL server khi chạy --live.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code != 0 else 0
    try:
        settings = load_settings(validate_private_paths=False)
    except (OSError, ValueError):
        err = {"error": {"code": "invalid_config"}}
        print(json.dumps(err, ensure_ascii=False))
        return 2

    report = asyncio.run(
        run_preflight(
            profile=args.profile,
            strict_demo=args.strict_demo,
            live=args.live,
            base_url=args.base_url,
            settings=settings,
        )
    )
    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(_format_human(report))
    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
