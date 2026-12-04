"""Normalize itinerary payloads into an immutable `CanonicalItinerary` structure.

Shared boundary for `.ics` v2 export and Slide Designer / `.pptx` v2 export:
- Strips `[n]` / `[Nguon n]` citations from verified item descriptions.
- Validates `map_url` against `MAP_PREFIX` and self-hosted image paths under
  `/anh/lich/` and `/anh/khach_san/` (no traversal, no attribution fields).
- Computes deterministic SHA-256 `itinerary_hash` for `.ics` UIDs and slide caching.
"""
import copy
import hashlib
import json
import re
from pathlib import Path

from core.constants import ITINERARY_IMAGE_PREFIX, LODGING_IMAGE_PREFIX, MAP_PREFIX

_CITATION_TAG_RE = re.compile(r"\s*\[(?:Nguồn\s*)?\d+\]")


def strip_citations(text: str | None) -> str | None:
    """Remove `[n]` / `[Nguon n]` citation tags from verified descriptions."""
    cleaned = _CITATION_TAG_RE.sub("", text or "").strip()
    return cleaned or None


def is_valid_itinerary_image(image: dict | str | None, assets_dir: Path | None = None) -> str | None:
    """Allow flat self-hosted image paths under `/anh/lich/` or fallback `/anh/kp/*.jpg`."""
    src = str((image.get("src") if isinstance(image, dict) else image) or "").strip()
    if ".." in src or "\r" in src or "\n" in src or "\0" in src:
        return None
    if src.startswith(ITINERARY_IMAGE_PREFIX):
        filename = src[len(ITINERARY_IMAGE_PREFIX):]
    elif src.startswith("/anh/kp/") and src.lower().endswith(".jpg"):
        filename = src[len("/anh/kp/"):]
    else:
        return None
    if not filename or "/" in filename or "\\" in filename:
        return None
    if assets_dir is not None and not (assets_dir / src.lstrip("/")).is_file():
        return None
    return src


def is_valid_lodging_image(src: str | None, assets_dir: Path | None = None) -> str | None:
    """Allow only flat self-hosted `.jpg` image paths under `/anh/khach_san/`."""
    path_str = str(src or "").strip()
    if (
        not path_str.startswith(LODGING_IMAGE_PREFIX)
        or not path_str.endswith(".jpg")
        or ".." in path_str
        or "\r" in path_str
        or "\n" in path_str
        or "\0" in path_str
    ):
        return None
    filename = path_str[len(LODGING_IMAGE_PREFIX):]
    if not filename or "/" in filename or "\\" in filename:
        return None
    if assets_dir is not None and not (assets_dir / path_str.lstrip("/")).is_file():
        return None
    return path_str


def _valid_map_url(url: str | None) -> str | None:
    text = str(url or "").strip()
    if text.startswith(MAP_PREFIX) and "\r" not in text and "\n" not in text and "\0" not in text:
        return text
    return None


def _normalize_days(
    days: list[dict],
    descriptions: dict[str, str],
    assets_dir: Path | None,
) -> tuple[list[dict], dict[str, str]]:
    from api.docx_export import image_src_for_article

    normalized_days = []
    place_manifest: dict[str, str] = {}
    for day in days:
        normalized_items = []
        for item in day.get("muc") or []:
            item_id = str(item.get("id_muc") or "")
            img_src = is_valid_itinerary_image(item.get("anh"), assets_dir=assets_dir)
            if img_src is None and item.get("bai_id"):
                img_src = is_valid_itinerary_image(image_src_for_article(item.get("bai_id")), assets_dir=assets_dir)
            if img_src and item.get("id_diem"):
                place_manifest[str(item["id_diem"])] = img_src
            elif img_src and item_id:
                place_manifest[item_id] = img_src
            normalized_items.append({
                "id_muc": item_id,
                "buoi": item.get("buoi"),
                "loai": item.get("loai"),
                "id_diem": item.get("id_diem"),
                "ten": str(item.get("ten") or ""),
                "gio": item.get("gio"),
                "cau": strip_citations(descriptions.get(item_id) if item_id in descriptions else item.get("cau")),
                "ghi_chu": item.get("ghi_chu"),
                "nhan": list(item.get("nhan") or []),
                "loai_diem": list(item.get("loai_diem") or []),
                "phut_di": item.get("phut_di"),
                "map_url": _valid_map_url(item.get("map_url")),
                "anh": {"src": img_src} if img_src else None,
            })
        normalized_days.append({
            "ngay": day.get("ngay"),
            "ngay_thang": day.get("ngay_thang"),
            "thu": day.get("thu"),
            "chang": list(day.get("chang") or []),
            "muc": normalized_items,
        })
    return normalized_days, place_manifest


def _normalize_dining(dining_list: list[dict]) -> list[dict]:
    return [
        {
            "ngay": entry.get("ngay"),
            "bua": entry.get("bua"),
            "gan": entry.get("gan"),
            "ghi_chu": entry.get("ghi_chu"),
            "quan": [
                {
                    "ten": place.get("ten"),
                    "loai": place.get("loai"),
                    "nhan": place.get("nhan"),
                    "bai_id": place.get("bai_id"),
                    "map_url": _valid_map_url(place.get("map_url")),
                }
                for place in (entry.get("quan") or [])
            ],
        }
        for entry in dining_list
    ]


def _normalize_lodging(
    raw_lodging: dict | None,
    assets_dir: Path | None,
) -> tuple[dict | None, dict[str, str]]:
    if not isinstance(raw_lodging, dict):
        return None, {}
    lodging_manifest: dict[str, str] = {}
    properties = []
    for prop in raw_lodging.get("co_so") or []:
        img_src = is_valid_lodging_image(prop.get("anh"), assets_dir=assets_dir)
        if img_src and prop.get("ten"):
            lodging_manifest[str(prop["ten"])] = img_src
        entry: dict = {
            "ten": prop.get("ten"),
            "xep_hang": prop.get("xep_hang"),
            "dia_chi": prop.get("dia_chi"),
            "map_url": _valid_map_url(prop.get("map_url")),
            "link": prop.get("link"),
            "anh": img_src,
        }
        if isinstance(prop.get("deep_links"), dict):
            entry["deep_links"] = dict(prop["deep_links"])
        if prop.get("mau_hoi_phong"):
            entry["mau_hoi_phong"] = prop["mau_hoi_phong"]
        properties.append(entry)
    return {
        "khu": raw_lodging.get("khu"),
        "ten_khu": raw_lodging.get("ten_khu"),
        "ly_do": raw_lodging.get("ly_do"),
        "co_so": properties,
        "nhan": raw_lodging.get("nhan"),
        "nguon": raw_lodging.get("nguon"),
    }, lodging_manifest


def normalize_itinerary(
    itinerary: dict,
    descriptions: dict[str, str] | None = None,
    *,
    safety_notice: str | None = None,
    assets_dir: Path | None = None,
) -> dict:
    """Convert raw `lich` (+ descriptions, optional safety notice) into `CanonicalItinerary`."""
    descriptions = descriptions or {}
    params = copy.deepcopy(itinerary.get("tham_so") or {})
    understood = str(itinerary.get("minh_hieu") or "")
    days, place_manifest = _normalize_days(itinerary.get("ngay") or [], descriptions, assets_dir)
    dining = _normalize_dining(itinerary.get("an") or [])
    lodging, lodging_manifest = _normalize_lodging(itinerary.get("o_dau"), assets_dir)
    notes = [
        {"ma": g.get("ma"), "cau": g.get("cau"), **({"ngay": g["ngay"]} if "ngay" in g else {})}
        for g in (itinerary.get("ghi_chu") or [])
        if g.get("ma") != "du_bao"
    ]
    clean_safety = str(safety_notice).strip() if safety_notice and str(safety_notice).strip() else None

    core_payload = {
        "tham_so": params,
        "ngay": days,
        "an": dining,
        "o_dau": lodging,
        "ghi_chu": notes,
        "an_toan": clean_safety,
    }
    encoded = json.dumps(core_payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    itinerary_hash = hashlib.sha256(encoded).hexdigest()[:16]
    itinerary_id = str(itinerary.get("lich_id") or "").strip() or None

    return {
        "schema_version": "1.0",
        "itinerary_hash": itinerary_hash,
        **({"lich_id": itinerary_id} if itinerary_id else {}),
        "minh_hieu": understood,
        **core_payload,
        "anh_manifest": {
            "diem": place_manifest,
            "khach_san": lodging_manifest,
        },
    }


def canonical_from_saved(saved: dict, flags, *, assets_dir: Path | None = None) -> dict:
    """Build `CanonicalItinerary` directly from a saved `ConversationStore` itinerary dict."""
    from api.route_deps import build_saved_itinerary

    itinerary, descriptions = build_saved_itinerary(saved, flags)
    return normalize_itinerary(
        itinerary,
        descriptions,
        safety_notice=saved.get("an_toan"),
        assets_dir=assets_dir,
    )
