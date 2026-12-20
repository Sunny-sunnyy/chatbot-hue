"""Read-only portal API routes (`/api/kham_pha*`, `/api/thoi_tiet`, `/api/tinh_nang`, `/api/lich_mau`)."""
import asyncio
import dataclasses
import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from core.constants import (
    ITINERARY_IMAGE_PREFIX,
    LODGING_IMAGE_PREFIX,
    TILE_DARK_BASE_TEMPLATE,
    TILE_DARK_REF_TEMPLATE,
    TILE_TEMPLATE,
)
from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse, Response
from ingestion.source_state import read_source_lf
from llm import distances as kc
from llm import itinerary_lodging as ltl
from llm import itinerary_v1 as lt
from llm import itinerary_v2 as lt2
from llm import weather_forecast as tt
from llm.clarify_form import SO_NGAY_TOI_DA, SO_THICH_TOI_DA
from llm.itinerary_dining import haversine_km
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from api.docx_export import image_src_for_article
from api.partner_store import (
    MAX_GREETING_LENGTH,
    MAX_RAW_GREETING_LENGTH,
    extract_partner_token,
    get_partner_greeting,
    partner_token_attempts,
    resolve_partner_db_path,
    update_partner_greeting,
    verify_partner_token,
)
from api.route_deps import error_response, get_flags
from api.share_link import make_qr_png, public_base_url

logger = logging.getLogger("api")
router = APIRouter()

SUMMARY_MAX_CHARS = 200
NEARBY_MAX_MINUTES = 15
NEARBY_LIMIT = 3
CAM_NANG_QUAN_LIMIT = 5
CAM_NANG_DIEM_LIMIT = 4
CAM_NANG_KHU_VUC_NOTE = "Gợi ý theo khu vực (chưa có tọa độ chính xác)"
_VIETNAM_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
_NON_ARTICLE_PREFIXES = ("evaluation/", "meta/", "_source-dumps/")

MAP_CONFIG = {
    "tile": TILE_TEMPLATE,
    "tile_toi": TILE_DARK_BASE_TEMPLATE,
    "tile_toi_nhan": TILE_DARK_REF_TEMPLATE,
    "max_zoom": 18,
    "nha_cung_cap": "Esri",
    "ten_ngan": "Esri",
    "trang_nha_cung_cap": "https://www.esri.com/",
}
MODEL_PROVIDER_LABELS = {
    "openai": "OpenAI",
    "bedrock": "Amazon Bedrock, mô hình Claude của Anthropic",
}
SAMPLE_FORM_FIELDS = {
    "so_ngay": "2",
    "nguoi_lon": 2,
    "kieu_di": "can_bang",
    "so_thich": ["di_tich"],
    "ngan_sach": "vua",
}
_sample_itinerary_cache: dict[int, dict] = {}
_map_points_cache: dict[int, dict | None] = {}
_lodging_directory_cache: dict[tuple[int, bool], dict] = {}


def _is_blocked_article_id(article_id: str) -> bool:
    return ".." in article_id or article_id.startswith(("/", *_NON_ARTICLE_PREFIXES)) or "sealed" in article_id


def _extract_title(markdown: str, article_id: str) -> str:
    heading = next((line for line in markdown.splitlines() if line.startswith("# ")), None)
    return heading[2:].strip() if heading else Path(article_id).stem


def _first_paragraph_lines(markdown: str, skip_lists: bool) -> list[str]:
    lines: list[str] = []
    for line in markdown.splitlines():
        stripped = line.strip()
        ignored = stripped.startswith(("#", "|", "---")) or (skip_lists and stripped.startswith(("- ", "* ")))
        if not stripped or ignored:
            if lines:
                break
            continue
        lines.append(stripped.lstrip(">-* ").strip())
    return lines


def summarize_markdown(markdown: str) -> str:
    """Return the first prose paragraph stripped of emphasis and truncated at word boundary."""
    lines = _first_paragraph_lines(markdown, skip_lists=True) or _first_paragraph_lines(markdown, skip_lists=False)
    text = " ".join(lines).replace("*", "").replace("__", "")
    if len(text) <= SUMMARY_MAX_CHARS:
        return text
    return text[:SUMMARY_MAX_CHARS].rsplit(" ", 1)[0] + "…"


def load_explore_articles(root: Path, rel_paths: list[str]) -> dict[str, dict]:
    """Load runtime corpus markdown files into RAM keyed by relative path."""
    articles = {}
    for rel in rel_paths:
        if _is_blocked_article_id(rel):
            continue
        markdown = read_source_lf(root / rel)
        parts = rel.split("/")
        articles[rel] = {
            "id": rel,
            "linh_vuc": parts[0],
            "loai_con": parts[1] if len(parts) > 2 else None,
            "tieu_de": _extract_title(markdown, rel),
            "tom_tat": summarize_markdown(markdown),
            "markdown": markdown,
        }
    return articles


def _explore_unavailable():
    return error_response(503, "kham_pha_unavailable", "Danh sách bài tạm thời chưa có.")


def _not_found():
    return error_response(404, "not_found", "Không tìm thấy.")


@router.get("/api/kham_pha")
async def list_explore_articles(request: Request):
    """Return metadata for all explore corpus articles."""
    articles = getattr(request.app.state, "kham_pha", None)
    if articles is None:
        return _explore_unavailable()
    fields = ("id", "linh_vuc", "loai_con", "tieu_de", "tom_tat")
    return {"bai": [{k: art[k] for k in fields} for art in articles.values()]}


def _valid_asset_image(src: object, prefix: str) -> str | None:
    if isinstance(src, str) and src.startswith(prefix) and src.endswith(".jpg") and ".." not in src:
        return src
    return None


def _valid_coords(coords: object) -> list[float] | None:
    if (
        not isinstance(coords, (list, tuple))
        or len(coords) != 2
        or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in coords)
    ):
        return None
    lat, lng = float(coords[0]), float(coords[1])
    (vmin, vmax), (kmin, kmax) = lt.KHUNG_HUE
    if not (vmin <= lat <= vmax and kmin <= lng <= kmax):
        return None
    return [lat, lng]


def _place_image_map(flags) -> dict[str, str | None]:
    img_table = getattr(flags, "anh_lich_bang", None) or {}
    out: dict[str, str | None] = {}
    for place_id, entry in img_table.items():
        src = entry.get("src") if isinstance(entry, dict) else entry
        out[place_id] = _valid_asset_image(src, ITINERARY_IMAGE_PREFIX)
    return out


def _nearby_points_for_article(article_id: str, flags) -> tuple[str | None, list[dict]]:
    table = getattr(flags, "bang_lich_v2", None) or getattr(flags, "bang_lich", None)
    if table is None:
        return None, []
    toa_do = getattr(flags, "toa_do_lich", None) or {}
    matches = [p for p in table.diem if isinstance(p.get("nguon"), str) and p["nguon"].strip() == article_id]
    if not matches:
        return None, []
    dist_table = getattr(flags, "khoang_cach_bang", None)
    primary = next((p for p in matches if dist_table is not None and p["id"] in dist_table.ten), None)
    if primary is None:
        primary = next((p for p in matches if p["id"] in toa_do), matches[0])
    ban_do_id = primary["id"] if primary["id"] in toa_do else None
    if dist_table is None or primary["id"] not in dist_table.ten:
        return ban_do_id, []
    by_id = {p["id"]: p for p in table.diem}
    img_by_id = _place_image_map(flags)
    candidates: list[tuple[int, float, str, dict]] = []
    for other_id, other_name in dist_table.ten.items():
        if other_id == primary["id"]:
            continue
        pair = dist_table.cap.get(f"{primary['id']}|{other_id}")
        if not pair:
            continue
        phut = int(pair["phut"] * kc.HE_SO_OSRM + 0.5) + kc.PHUT_CONG
        if phut >= NEARBY_MAX_MINUTES:
            continue
        other_place = by_id.get(other_id, {})
        raw_src = other_place.get("nguon")
        other_bai_id = raw_src.strip() if isinstance(raw_src, str) and raw_src.strip() else None
        km = round(float(pair["km"]), 1)
        candidates.append((
            phut,
            km,
            other_name,
            {
                "id": other_id,
                "ten": other_name,
                "phut": phut,
                "km": km,
                "bai_id": other_bai_id,
                "anh": img_by_id.get(other_id),
            },
        ))
    candidates.sort(key=lambda item: (item[0], item[1], item[2]))
    return ban_do_id, [item[3] for item in candidates[:NEARBY_LIMIT]]


@router.get("/api/kham_pha/bai")
async def get_explore_article(request: Request, id: str = Query(min_length=1, max_length=300)):
    """Return full markdown for an exact known explore article ID."""
    articles = getattr(request.app.state, "kham_pha", None)
    if articles is None:
        return _explore_unavailable()
    article = None if _is_blocked_article_id(id) else articles.get(id)
    if article is None:
        return _not_found()
    flags = get_flags(request.app.state)
    ban_do_id, diem_gan = _nearby_points_for_article(article["id"], flags)
    payload = {k: article[k] for k in ("id", "linh_vuc", "loai_con", "tieu_de", "markdown")}
    payload["ban_do_id"] = ban_do_id
    payload["diem_gan"] = diem_gan
    return payload


@router.get("/api/thoi_tiet")
async def get_weather(request: Request):
    """Return today's Open-Meteo summary for the homepage widget."""
    flags = get_flags(request.app.state)
    if not flags.thoi_tiet:
        return _not_found()
    forecast = await flags.du_bao()
    if forecast.trang_thai != "ok":
        return {"trang_thai": "loi"}
    today = forecast.ngay[0]
    return {
        "trang_thai": "ok",
        "hom_nay": {"tmax": today["tmax"], "tmin": today["tmin"], "xs_mua": today["xs"]},
        "cap_nhat": forecast.cap_nhat,
        "ghi_cong": tt.GHI_CONG,
    }


@router.get("/api/tinh_nang")
async def get_features(request: Request):
    """Expose active UI feature flags and v2 form limits."""
    state = request.app.state
    flags = get_flags(state)
    features: dict = {
        "lich_trinh_bieu_mau": flags.lich_trinh_bieu_mau,
        "thoi_tiet": flags.thoi_tiet,
        "anh": getattr(state, "anh", None) is not None,
        "tra_web": flags.tra_web,
        "ban_do_lich": flags.ban_do_lich,
    }
    provider_label = MODEL_PROVIDER_LABELS.get(getattr(getattr(state, "generator", None), "provider", None))
    if provider_label:
        features["mo_hinh"] = provider_label
    if flags.ban_do_lich:
        features["ban_do"] = MAP_CONFIG
    if flags.xuat_pptx:
        features["xuat_pptx"] = True
    if getattr(flags, "so_tay", False):
        features["so_tay"] = True
    if getattr(flags, "ho_so_chu_de", False):
        features["ho_so_chu_de"] = True
        if getattr(flags, "chu_de_trang_chu", False):
            features["chu_de_trang_chu"] = True
    if getattr(flags, "sua_lich_hoan_tac", False):
        features["sua_lich_hoan_tac"] = True
    if getattr(flags, "xuat_nang_cao", False):
        features["xuat_nang_cao"] = True
    if getattr(flags, "slide_designer", False):
        features["slide_designer"] = True
        if bool((getattr(flags, "slide_designer_cfg", None) or {}).get("use_llm")):
            features["slide_designer_ai"] = True
    if flags.len_ke_hoach_v2:
        features["len_ke_hoach_v2"] = {
            "o_hien": list(flags.len_ke_hoach_o_hien),
            "so_ngay_toi_da": SO_NGAY_TOI_DA,
            "so_thich_toi_da": SO_THICH_TOI_DA,
            "so_thich_hien": list(flags.so_thich_hien),
        }
    return features


def build_sample_itinerary(flags) -> dict:
    """Build deterministic sample v2 itinerary for the Planning page."""
    from llm.planning_service import gan_o_an

    table = flags.bang_lich_v2
    frame = lt2.xep_v2(table, lt2.tu_truong(SAMPLE_FORM_FIELDS))
    itinerary = lt2.dung_lich(
        table,
        frame,
        {},
        None,
        (),
        flags.toa_do_lich if flags.ban_do_lich else None,
        flags.anh_lich_bang if flags.anh_lich else None,
    )
    if flags.quan_lich:
        filtered_dining = {c: [q for q in places if q["nguon"] == "kho"] for c, places in flags.quan_bang.items()}
        flags = dataclasses.replace(flags, quan_bang=filtered_dining)
    gan_o_an(itinerary, table, frame, flags)
    descriptions = {item["id_muc"]: "" for item in lt2.moi_muc(itinerary)}
    return {"lich": itinerary, "cau": descriptions, "truong": SAMPLE_FORM_FIELDS}


@router.get("/api/lich_mau")
async def get_sample_itinerary(request: Request):
    """Return cached sample itinerary when `len_ke_hoach_v2` is enabled."""
    flags = get_flags(request.app.state)
    if not flags.len_ke_hoach_v2:
        return _not_found()
    if id(flags) not in _sample_itinerary_cache:
        _sample_itinerary_cache[id(flags)] = build_sample_itinerary(flags)
    return _sample_itinerary_cache[id(flags)]


def _collect_map_points(table, toa_do: dict, img_by_id: dict[str, str | None]) -> list[dict]:
    out = []
    for place in table.diem:
        if place["id"] not in toa_do or place.get("la_quan"):
            continue
        source = place.get("nguon")
        article_id = source.strip() if isinstance(source, str) and source.strip() else None
        out.append({
            "id": place["id"],
            "ten": place["ten"],
            "loai": list(place.get("loai") or []),
            "toa_do": list(toa_do[place["id"]]),
            "map_url": lt.map_url(place["ten"]),
            "bai_id": article_id,
            "anh": img_by_id.get(place["id"]),
        })
    return out


def build_map_points(flags) -> list[dict] | None:
    """Return map pins for itinerary attraction places (`la_quan` lives in `quan` layer)."""
    table = flags.bang_lich_v2 or flags.bang_lich
    if not flags.ban_do_lich or table is None:
        return None
    return _collect_map_points(table, flags.toa_do_lich, _place_image_map(flags))


def _cafe_id_by_article(table) -> dict[str, str]:
    mapping: dict[str, str] = {}
    if table is None:
        return mapping
    for place in table.diem:
        src = place.get("nguon")
        if place.get("la_quan") and isinstance(src, str) and src.strip():
            mapping.setdefault(src.strip(), place["id"])
    return mapping


def _collect_quan_bang_pins(
    quan_bang: dict,
    bai_to_diem_id: dict[str, str],
    seen_ids: set[str],
    seen_bai: set[str],
) -> list[dict]:
    pins: list[dict] = []
    for places in quan_bang.values():
        for idx, q in enumerate(places):
            if q.get("nguon") != "kho":
                continue
            coords = _valid_coords(q.get("toa"))
            if coords is None:
                continue
            bai_id = q.get("bai_id")
            clean_bai = bai_id.strip() if isinstance(bai_id, str) and bai_id.strip() else None
            pin_id = (
                bai_to_diem_id[clean_bai]
                if clean_bai and clean_bai in bai_to_diem_id
                else (f"quan:{clean_bai}" if clean_bai else f"quan:{q['cum']}:{idx}")
            )
            if pin_id in seen_ids or (clean_bai and clean_bai in seen_bai):
                continue
            seen_ids.add(pin_id)
            if clean_bai:
                seen_bai.add(clean_bai)
            pins.append({
                "id": pin_id,
                "ten": q["ten"],
                "loai": q["loai"],
                "cum": q["cum"],
                "toa_do": coords,
                "map_url": lt.map_url(q["ten"]),
                "bai_id": clean_bai,
                "gio_kho": q.get("gio_kho"),
            })
    return pins


def _collect_table_cafe_pins(
    table,
    toa_do: dict,
    seen_ids: set[str],
    seen_bai: set[str],
) -> list[dict]:
    pins: list[dict] = []
    if table is None:
        return pins
    for place in table.diem:
        if not place.get("la_quan") or place["id"] not in toa_do:
            continue
        src = place.get("nguon")
        clean_bai = src.strip() if isinstance(src, str) and src.strip() else None
        if not clean_bai or clean_bai in seen_bai or place["id"] in seen_ids:
            continue
        coords = _valid_coords(list(toa_do[place["id"]]))
        if coords is None:
            continue
        seen_ids.add(place["id"])
        seen_bai.add(clean_bai)
        pins.append({
            "id": place["id"],
            "ten": place["ten"],
            "loai": "ca_phe",
            "cum": place["cum"],
            "toa_do": coords,
            "map_url": lt.map_url(place["ten"]),
            "bai_id": clean_bai,
            "gio_kho": place.get("gio_mo_cua"),
        })
    return pins


def _collect_map_restaurants(flags, toa_do: dict) -> list[dict]:
    table = getattr(flags, "bang_lich_v2", None) or getattr(flags, "bang_lich", None)
    quan_bang = getattr(flags, "quan_bang", None)
    bai_to_diem_id = _cafe_id_by_article(table)
    seen_ids: set[str] = set()
    seen_bai: set[str] = set()
    out = _collect_quan_bang_pins(quan_bang, bai_to_diem_id, seen_ids, seen_bai) if isinstance(quan_bang, dict) else []
    out.extend(_collect_table_cafe_pins(table, toa_do, seen_ids, seen_bai))
    out.sort(key=lambda item: item["ten"])
    return out


def build_map_restaurants(flags) -> list[dict]:
    """Return map pins for corpus-backed restaurants/cafes (`quan_bang` + `diem_v17` `la_quan`)."""
    if not getattr(flags, "ban_do_lich", False):
        return []
    return _collect_map_restaurants(flags, getattr(flags, "toa_do_lich", None) or {})


def build_map_lodging(flags) -> list[dict]:
    """Return map pins for lodging facilities that have coordinates (`toa_do` or `toa_do_uoc`)."""
    luu_tru_bang = getattr(flags, "luu_tru_bang", None)
    if not getattr(flags, "ban_do_lich", False) or not isinstance(luu_tru_bang, dict):
        return []
    out: list[dict] = []
    for idx, c in enumerate(luu_tru_bang.get("co_so") or []):
        coords = _valid_coords(c.get("toa_do") or c.get("toa_do_uoc"))
        if coords is None:
            continue
        links = ltl.tao_deep_links_co_so(c["ten"], dia_chi=c.get("dia_chi"))
        out.append({
            "id": f"cho_o:{idx}",
            "ten": c["ten"],
            "xep_hang": c["xep_hang"],
            "dia_chi": c.get("dia_chi"),
            "khu": c.get("khu"),
            "toa_do": coords,
            "anh": _valid_asset_image(c.get("anh"), LODGING_IMAGE_PREFIX),
            "map_url": links["ban_do"],
            "deep_links": links,
        })
    return out


def build_map_payload(flags) -> dict | None:
    """Return all 3 map layers (`diem`, `quan`, `cho_o`) or `None` when map is disabled."""
    points = build_map_points(flags)
    if points is None:
        return None
    return {
        "diem": points,
        "quan": build_map_restaurants(flags),
        "cho_o": build_map_lodging(flags),
    }


@router.get("/api/ban_do")
async def get_map_points(request: Request):
    """Return cached 3-layer map pins for the Map page (`404` when disabled)."""
    flags = get_flags(request.app.state)
    if id(flags) not in _map_points_cache:
        _map_points_cache[id(flags)] = build_map_payload(flags)
    payload = _map_points_cache[id(flags)]
    return _not_found() if payload is None else payload


@router.get("/api/cho_o")
async def get_lodging_directory(request: Request):
    """Return lodging directory grouped by area and tier (`404` when disabled)."""
    flags = get_flags(request.app.state)
    if not flags.luu_tru_lich:
        return _not_found()
    advanced = bool(getattr(flags, "xuat_nang_cao", False))
    key = (id(flags), advanced)
    if key not in _lodging_directory_cache:
        _lodging_directory_cache[key] = ltl.trang_cho_o(flags.luu_tru_bang, xuat_nang_cao=advanced)
    return _lodging_directory_cache[key]


def _find_lodging_by_ma(flags, ma: str) -> tuple[int, dict, dict] | None:
    if not getattr(flags, "luu_tru_lich", False):
        return None
    luu_tru_bang = getattr(flags, "luu_tru_bang", None)
    if not isinstance(luu_tru_bang, dict) or not ma or len(ma) > 128:
        return None
    for idx, facility in enumerate(luu_tru_bang.get("co_so") or ()):
        if ltl.ma_co_so(idx, facility) == ma:
            return idx, facility, luu_tru_bang
    return None


def _cam_nang_share_url(request: Request, ma: str) -> str:
    base = public_base_url(str(request.base_url)).rstrip("/")
    return f"{base}/?noi_o={ma}&nguon=qr"


def _select_khu_pool(
    items: list[dict],
    khu: str | None,
    cum_ve_khu: dict[str, str],
    phia_bien: str | None = None,
) -> list[dict]:
    def _by_khu(target_khu: str | None, target_side: str | None = None) -> list[dict]:
        if not target_khu:
            return []
        return [
            item
            for item in items
            if cum_ve_khu.get(item.get("cum")) == target_khu
            and (target_side is None or ltl.PHIA_CUM.get(item.get("cum")) == target_side)
        ]

    # Khu ven biển trải ~40 km (Thuận An/Tam Giang ↔ Lăng Cô): chỉ lùi sang cả khu khi cùng `phia_bien` rỗng.
    pool = _by_khu(khu, phia_bien) if (khu == ltl.KHU_BIEN and phia_bien) else []
    pool = pool or _by_khu(khu) or _by_khu(ltl.KHU_LOI) or list(items)
    pool.sort(key=lambda item: (not item.get("anh"), item["ten"]))
    return pool


def _pick_cam_nang_items(
    items: list[dict],
    *,
    coords: list[float] | None,
    khu: str | None,
    phia_bien: str | None = None,
    cum_ve_khu: dict[str, str],
    limit: int,
    dedup_name: bool,
) -> list[dict]:
    if coords is not None:
        with_dist = [
            (haversine_km(coords, target), item["ten"], item)
            for item in items
            if (target := _valid_coords(item.get("toa_do"))) is not None
        ]
        with_dist.sort(key=lambda entry: (entry[0], entry[1]))
        ranked: list[tuple[dict, float | None]] = [(item, round(dist, 1)) for dist, _, item in with_dist]
    else:
        ranked = [(item, None) for item in _select_khu_pool(items, khu, cum_ve_khu, phia_bien=phia_bien)]

    picked: list[dict] = []
    seen_names: set[str] = set()
    for item, km in ranked:
        if dedup_name:
            name_key = " ".join(item["ten"].split()).casefold()
            if name_key in seen_names:
                continue
            seen_names.add(name_key)
        picked.append({**item, "km": km})
        if len(picked) >= limit:
            break
    return picked


def _cam_nang_suggestions(
    flags,
    luu_tru_bang: dict,
    coords: list[float] | None,
    khu: str | None,
    phia_bien: str | None = None,
) -> tuple[list[dict], list[dict]]:
    table = getattr(flags, "bang_lich_v2", None) or getattr(flags, "bang_lich", None)
    toa_do = getattr(flags, "toa_do_lich", None) or getattr(flags, "quan_toa_do", None) or {}
    img_by_id = _place_image_map(flags)
    cum_ve_khu = luu_tru_bang.get("cum_ve_khu") or {}

    raw_quan = [
        {**pin, "anh": img_by_id.get(pin["id"]) or image_src_for_article(pin.get("bai_id"))}
        for pin in _collect_map_restaurants(flags, toa_do)
    ]
    quan_picked = _pick_cam_nang_items(
        raw_quan,
        coords=coords,
        khu=khu,
        phia_bien=phia_bien,
        cum_ve_khu=cum_ve_khu,
        limit=CAM_NANG_QUAN_LIMIT,
        dedup_name=True,
    )
    quan_gan = [
        {
            "id": q["id"],
            "ten": q["ten"],
            "loai": q["loai"],
            "dia_chi": q.get("dia_chi"),
            "km": q["km"],
            "bai_id": q.get("bai_id"),
            "anh": q.get("anh"),
        }
        for q in quan_picked
    ]

    cum_by_id = {p["id"]: p.get("cum") for p in table.diem} if table is not None else {}
    raw_diem = [
        {
            **pin,
            "cum": cum_by_id.get(pin["id"]),
            "anh": pin.get("anh") or image_src_for_article(pin.get("bai_id")),
        }
        for pin in (_collect_map_points(table, toa_do, img_by_id) if table is not None else ())
    ]
    diem_picked = _pick_cam_nang_items(
        raw_diem,
        coords=coords,
        khu=khu,
        phia_bien=phia_bien,
        cum_ve_khu=cum_ve_khu,
        limit=CAM_NANG_DIEM_LIMIT,
        dedup_name=False,
    )
    diem_gan = [
        {
            "id": d["id"],
            "ten": d["ten"],
            "loai": d["loai"],
            "km": d["km"],
            "bai_id": d.get("bai_id"),
            "anh": d.get("anh"),
        }
        for d in diem_picked
    ]
    return quan_gan, diem_gan


async def _record_qr_scan(request: Request, ma: str) -> None:
    state_db = getattr(request.app.state, "state_db", None)
    if state_db is None:
        return
    try:
        ngay = datetime.now(_VIETNAM_TZ).date().isoformat()
        await asyncio.to_thread(state_db.increment_qr_scan, ma, ngay)
    except Exception:
        logger.warning("Failed to record QR scan for %s", ma)


MAX_GREETING_BODY_BYTES = 8192


class PartnerGreetingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    loi_chao: str = Field(max_length=MAX_RAW_GREETING_LENGTH)


async def _read_and_validate_greeting(request: Request) -> PartnerGreetingRequest | JSONResponse:
    """Read bounded JSON body (`<= 8192` bytes) and validate `PartnerGreetingRequest` with `no-store` errors."""
    raw_len = request.headers.get("content-length")
    if raw_len is not None:
        try:
            if int(raw_len) > MAX_GREETING_BODY_BYTES:
                return _no_store_error(413, "payload_too_large", "Dữ liệu gửi lên vượt quá giới hạn cho phép.")
        except ValueError:
            pass
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > MAX_GREETING_BODY_BYTES:
            return _no_store_error(413, "payload_too_large", "Dữ liệu gửi lên vượt quá giới hạn cho phép.")
        chunks.append(chunk)
    try:
        payload = json.loads(b"".join(chunks).decode("utf-8"))
        return PartnerGreetingRequest.model_validate(payload)
    except (UnicodeDecodeError, ValueError, ValidationError):
        return _no_store_error(422, "invalid_request", "Yêu cầu không hợp lệ.")


async def _load_partner_greeting(request: Request, ma: str) -> str | None:
    """Read optional partner welcome note fail-open; strictly isolated from chat memory and RAG prompts."""
    db_path = resolve_partner_db_path(request.app.state)
    if db_path is None:
        return None
    try:
        return await asyncio.to_thread(get_partner_greeting, db_path, ma)
    except Exception:
        logger.warning("Failed to load partner greeting for %s", ma)
        return None


def _no_store_error(status_code: int, code: str, message: str, *, extra_headers: dict[str, str] | None = None):
    resp = error_response(status_code, code, message)
    resp.headers["Cache-Control"] = "no-store"
    for key, val in (extra_headers or {}).items():
        resp.headers[key] = val
    return resp


@router.get("/api/cam_nang/{ma}")
async def get_lodging_guide(request: Request, response: Response, ma: str, nguon: str | None = None):
    """Return lodging QR guide with nearby corpus restaurants/attractions (`404` when off or unknown `ma`)."""
    flags = get_flags(request.app.state)
    found = _find_lodging_by_ma(flags, ma)
    if found is None:
        return _not_found()
    idx, facility, luu_tru_bang = found
    if nguon == "qr":
        response.headers["Cache-Control"] = "no-store"
        await _record_qr_scan(request, ma)

    coords = _valid_coords(facility.get("toa_do") or facility.get("toa_do_uoc"))
    khu = facility.get("khu")
    links = ltl.tao_deep_links_co_so(facility["ten"], dia_chi=facility.get("dia_chi"))
    la_homestay = (
        "homestay" in f"{facility['ten']} {facility.get('xep_hang') or ''} {facility.get('loai_hinh') or ''}".lower()
    )
    ban_do_id = f"cho_o:{idx}" if (coords is not None and getattr(flags, "ban_do_lich", False)) else None
    quan_gan, diem_gan = _cam_nang_suggestions(
        flags, luu_tru_bang, coords, khu, phia_bien=facility.get("phia_bien")
    )
    loi_chao_doi_tac = await _load_partner_greeting(request, ma)
    return {
        "co_so": {
            "ma": ma,
            "ten": facility["ten"],
            "xep_hang": facility.get("xep_hang"),
            "loai_hinh": facility.get("loai_hinh"),
            "la_homestay": la_homestay,
            "dia_chi": facility.get("dia_chi"),
            "khu": khu,
            "ten_khu": ltl.TEN_KHU.get(khu),
            "anh": _valid_asset_image(facility.get("anh"), LODGING_IMAGE_PREFIX),
            "co_toa_do": coords is not None,
            "ban_do_id": ban_do_id,
            "map_url": links["ban_do"],
        },
        "che_do_goi_y": "toa_do" if coords is not None else "khu_vuc",
        "ghi_chu_vi_tri": None if coords is not None else CAM_NANG_KHU_VUC_NOTE,
        "loi_chao_doi_tac": loi_chao_doi_tac,
        "quan_gan": quan_gan,
        "diem_gan": diem_gan,
        "url_chia_se": _cam_nang_share_url(request, ma),
        "qr_png_url": f"/api/cam_nang/{ma}/qr.png",
    }


@router.post("/api/cam_nang/{ma}/loi_chao")
async def update_lodging_greeting(request: Request, ma: str):
    """Allow a partner holding an active token to update their sanitized welcome note (<= 240 chars)."""
    flags = get_flags(request.app.state)
    if _find_lodging_by_ma(flags, ma) is None:
        return _no_store_error(404, "not_found", "Không tìm thấy.")
    ip = request.client.host if request.client else "unknown"
    retry_after = partner_token_attempts.retry_after(ip)
    if retry_after is not None:
        return _no_store_error(
            429,
            "rate_limited",
            "Thử sai token quá nhiều lần. Chờ 15 phút rồi thử lại.",
            extra_headers={"Retry-After": str(retry_after)},
        )
    token = extract_partner_token(request.headers)
    db_path = resolve_partner_db_path(request.app.state)
    if not token or db_path is None:
        partner_token_attempts.record_failure(ip)
        return _no_store_error(401, "unauthorized", "Token đối tác không hợp lệ hoặc đã bị thu hồi.")
    try:
        is_valid = await asyncio.to_thread(verify_partner_token, db_path, ma, token)
    except (sqlite3.Error, OSError) as exc:
        logger.warning("Failed to verify partner token: %s", type(exc).__name__)
        return _no_store_error(503, "storage_unavailable", "Không thể cập nhật lời chào lúc này.")
    if not is_valid:
        partner_token_attempts.record_failure(ip)
        return _no_store_error(401, "unauthorized", "Token đối tác không hợp lệ hoặc đã bị thu hồi.")
    partner_token_attempts.reset(ip)
    parsed = await _read_and_validate_greeting(request)
    if isinstance(parsed, JSONResponse):
        return parsed
    status, cleaned, updated_at = await asyncio.to_thread(update_partner_greeting, db_path, ma, token, parsed.loi_chao)
    if status == "unauthorized":
        partner_token_attempts.record_failure(ip)
        return _no_store_error(401, "unauthorized", "Token đối tác không hợp lệ hoặc đã bị thu hồi.")
    if status == "unavailable":
        return _no_store_error(503, "storage_unavailable", "Không thể cập nhật lời chào lúc này.")
    if status == "too_long":
        return _no_store_error(422, "invalid_request", f"Lời chào tối đa {MAX_GREETING_LENGTH} ký tự.")
    return JSONResponse(
        content={"ok": True, "ma": ma, "loi_chao": cleaned, "updated_at": updated_at},
        headers={"Cache-Control": "no-store"},
    )


@router.get("/api/cam_nang/{ma}/qr.png")
async def get_lodging_guide_qr(request: Request, ma: str):
    """Return PNG QR code pointing to the public lodging guide URL (`404` when off or unknown `ma`)."""
    flags = get_flags(request.app.state)
    if _find_lodging_by_ma(flags, ma) is None:
        return _not_found()
    buf = make_qr_png(_cam_nang_share_url(request, ma), scale=8, border=2)
    return Response(
        content=buf.getvalue(),
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=3600", "Vary": "Host"},
    )
