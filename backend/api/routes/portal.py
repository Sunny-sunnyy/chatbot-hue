"""Read-only portal API routes (`/api/kham_pha*`, `/api/thoi_tiet`, `/api/tinh_nang`, `/api/lich_mau`)."""
import dataclasses
from pathlib import Path

from core.constants import ITINERARY_IMAGE_PREFIX, TILE_TEMPLATE
from fastapi import APIRouter, Query, Request
from ingestion.source_state import read_source_lf
from llm import itinerary_lodging as ltl
from llm import itinerary_v1 as lt
from llm import itinerary_v2 as lt2
from llm import weather_forecast as tt
from llm.clarify_form import SO_NGAY_TOI_DA, SO_THICH_TOI_DA

from api.route_deps import error_response, get_flags

router = APIRouter()

SUMMARY_MAX_CHARS = 200
_NON_ARTICLE_PREFIXES = ("evaluation/", "meta/", "_source-dumps/")

MAP_CONFIG = {
    "tile": TILE_TEMPLATE,
    "nha_cung_cap": "OpenStreetMap Đức (FOSSGIS)",
    "ten_ngan": "OSM Đức",
    "trang_nha_cung_cap": "https://www.openstreetmap.de/",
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
_map_points_cache: dict[int, list | None] = {}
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


@router.get("/api/kham_pha/bai")
async def get_explore_article(request: Request, id: str = Query(min_length=1, max_length=300)):
    """Return full markdown for an exact known explore article ID."""
    articles = getattr(request.app.state, "kham_pha", None)
    if articles is None:
        return _explore_unavailable()
    article = None if _is_blocked_article_id(id) else articles.get(id)
    if article is None:
        return _not_found()
    return {k: article[k] for k in ("id", "linh_vuc", "loai_con", "tieu_de", "markdown")}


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
        None,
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


def build_map_points(flags) -> list[dict] | None:
    """Return map pins for all itinerary places with coordinates."""
    table = flags.bang_lich_v2 or flags.bang_lich
    if not flags.ban_do_lich or table is None:
        return None
    img_table = flags.anh_lich_bang or {}
    out = []
    for place in table.diem:
        if place["id"] not in flags.toa_do_lich:
            continue
        source = place.get("nguon")
        article_id = source.strip() if isinstance(source, str) and source.strip() else None
        img_entry = img_table.get(place["id"])
        src = img_entry.get("src") if isinstance(img_entry, dict) else img_entry
        valid_img = (
            isinstance(src, str)
            and src.startswith(ITINERARY_IMAGE_PREFIX)
            and src.endswith(".jpg")
            and ".." not in src
        )
        img = src if valid_img else None
        out.append({
            "id": place["id"],
            "ten": place["ten"],
            "loai": list(place.get("loai") or []),
            "toa_do": list(flags.toa_do_lich[place["id"]]),
            "map_url": lt.map_url(place["ten"]),
            "bai_id": article_id,
            "anh": img,
        })
    return out


@router.get("/api/ban_do")
async def get_map_points(request: Request):
    """Return cached map pins for the Map page (`404` when disabled)."""
    flags = get_flags(request.app.state)
    if id(flags) not in _map_points_cache:
        _map_points_cache[id(flags)] = build_map_points(flags)
    points = _map_points_cache[id(flags)]
    return _not_found() if points is None else {"diem": points}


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
