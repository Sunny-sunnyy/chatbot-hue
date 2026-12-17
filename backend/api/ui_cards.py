"""Dựng danh sách đóng 4 thẻ Generative UI thuần code từ `trace` và bảng công khai ($0 token LLM).

Các quy ước cứng (HIEN_TRANG.md §4):
- Mặc định tắt sau biến môi trường `HUE_UI_CARDS_ENABLED` (`false`).
- Chỉ 4 loại `kind` đóng: `compare_matrix`, `inline_mini_map`, `weather_swap`, `visual_evidence_tray`.
- Tối đa 2 thẻ mỗi lượt; chỉ lấy dữ liệu đã có trong `trace` và bảng cấu trúc (không bịa).
- Không `[n]` chen trong chữ, không ghi công/tác giả/giấy phép ảnh, không liên kết đặt phòng ngoài.
"""
from __future__ import annotations

import logging
import math
import os
import re
import unicodedata
from collections.abc import Iterable, Sequence
from pathlib import Path
from urllib.parse import quote

from llm import itinerary_v1 as lt
from llm import itinerary_v2 as lt2
from llm import nearby_places as gd
from llm import place_comparison as ss
from llm import weather_forecast as tt
from llm.assistant_parts.trace import ROUTE_KHAN_CAP, ROUTE_NGOAI_PHAM_VI, la_luot_nguy_hiem_bao_lu
from llm.citations import normalize_citations
from llm.full_corpus_prompt import REFUSAL_ANSWERS

from api.docx_export import image_src_for_article

logger = logging.getLogger(__name__)

UI_CARDS_ENV = "HUE_UI_CARDS_ENABLED"
_TRUTHY = frozenset({"1", "true", "yes"})
ALLOWED_KINDS = frozenset({"compare_matrix", "inline_mini_map", "weather_swap", "visual_evidence_tray"})
MAX_UI_CARDS = 2
MAX_MAP_POINTS = 8
MAX_INDOOR_SUGGESTIONS = 3
MAX_EVIDENCE_ITEMS = 4
MAX_COMPARE_PLACES = 3
MAP_HREF = "#/ban-do"
PLANNER_HREF = "#/len-ke-hoach"

_COMPARE_TOOLS = frozenset({"so_sanh_diem_den", "so_sanh"})
# Không đưa `lich_dang_co` (tự bơm ở `rewrite.py:532`) hay `lich_san` (lịch âm-dương ở `tools_place.py:384`).
_ITINERARY_TOOLS = frozenset({"lich_trinh", "sua_lich", "lap_lich"})
_BLOCKED_ROUTES = frozenset({ROUTE_KHAN_CAP, ROUTE_NGOAI_PHAM_VI, "emergency", "out_of_scope", "error"})
_BLOCKED_OUTCOMES = frozenset({
    "emergency",
    "out_of_scope",
    "refusal_no_sources",
    "retracted",
    "generation_failed",
    "internal_error",
    "retrieval_unavailable",
    "error",
    "lam_thay",
    "max_turns",
    "hoi_lai",
    "sua_the",
    "lap_lich_nhap",
})
_COMPARE_COLUMNS = ("Tên", "Khu vực", "Nhóm", "Thời lượng gợi ý", "Ghi chú")

_CITATION_RE = re.compile(r"\s*\[\s*(?:nguồn\s*)?\d+\s*\]", re.IGNORECASE)
_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_ITALIC_RE = re.compile(r"\*(?!\s)([^*\n]+?)(?<!\s)\*")
_CODE_RE = re.compile(r"`([^`]+)`")
_PRICE_DIGITS_RE = re.compile(r"[\d.]+")
_SPACE_PUNCT_RE = re.compile(r"\s+([.,;:!?])")
_RAIN_LINE_RE = re.compile(r"^\s*-\s*([^:]+):\s*(.+)$")
_RAIN_PCT_RE = re.compile(r"(?:khả\s+năng|xác\s+suất)\s+mưa[^0-9]{0,28}(\d{1,3})\s*%", re.IGNORECASE)
_RAIN_MM_RE = re.compile(r"lượng\s+mưa\s+(\d+(?:[.,]\d+)?)\s*mm", re.IGNORECASE)

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_DIEM_PATH = _REPO_ROOT / "data" / "phase_9" / "lich_trinh" / "diem_v17.json"
_DEFAULT_TOA_DO_PATH = _REPO_ROOT / "data" / "phase_9" / "lich_trinh" / "diem_toa_do_v12.json"
_DEFAULT_TABLES_CACHE: tuple[lt2.BangV2, dict[str, tuple[float, float]] | None] | None = None


def is_ui_cards_enabled() -> bool:
    """Kiểm cờ `HUE_UI_CARDS_ENABLED` (mặc định tắt để giữ nguyên luồng SSE cũ)."""
    return os.getenv(UI_CARDS_ENV, "").strip().lower() in _TRUTHY


def _clean_text(value: object) -> str:
    """Chuẩn hoá NFC, bỏ ký tự điều khiển, link Markdown và mã `[n]` chen trong chữ."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = _CTRL_RE.sub("", text)
    text = _MD_LINK_RE.sub(r"\1", text)
    text = _CITATION_RE.sub("", text)
    text = _BOLD_RE.sub(r"\1", text)
    text = _ITALIC_RE.sub(r"\1", text)
    text = _CODE_RE.sub(r"\1", text)
    text = text.replace("|", " ")
    text = _SPACE_PUNCT_RE.sub(r"\1", text)
    return " ".join(text.split()).strip()


def _bai_href(article_id: str | None) -> str | None:
    if not isinstance(article_id, str):
        return None
    clean = article_id.strip()
    if not clean or "sealed" in clean or ".." in clean or not clean.endswith(".md"):
        return None
    return "#/kham-pha/bai/" + "/".join(quote(part, safe="") for part in clean.split("/"))


def _valid_coord(lat: object, lon: object) -> tuple[float, float] | None:
    if isinstance(lat, bool) or isinstance(lon, bool):
        return None
    if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
        return None
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return None
    (vmin, vmax), (kmin, kmax) = lt.KHUNG_HUE
    if not (vmin <= lat <= vmax and kmin <= lon <= kmax):
        return None
    return round(float(lat), 6), round(float(lon), 6)


def _valid_image_src(src: object) -> str | None:
    if not isinstance(src, str):
        return None
    clean = src.strip()
    if not clean.startswith("/anh/") or not clean.endswith(".jpg") or ".." in clean:
        return None
    return clean


def _default_tables() -> tuple[lt2.BangV2 | None, dict[str, tuple[float, float]] | None]:
    """Chỉ nạp bảng công khai từ `data/` khi caller gọi với `flags=None`; không cache `(None, None)` vĩnh viễn."""
    global _DEFAULT_TABLES_CACHE
    if _DEFAULT_TABLES_CACHE is not None:
        return _DEFAULT_TABLES_CACHE
    if not _DEFAULT_DIEM_PATH.is_file():
        return None, None
    try:
        bang = lt2.nap_bang_v2(_DEFAULT_DIEM_PATH)
        toa_do = lt.nap_toa_do(_DEFAULT_TOA_DO_PATH, bang) if _DEFAULT_TOA_DO_PATH.is_file() else None
        _DEFAULT_TABLES_CACHE = (bang, toa_do)
        return _DEFAULT_TABLES_CACHE
    except Exception:
        return None, None


def _resolve_tables(flags) -> tuple[lt2.BangV2 | None, dict | None, dict | None, object, object]:
    if flags is not None:
        bang = getattr(flags, "bang_lich_v2", None)
        toa_do = getattr(flags, "toa_do_lich", None) or getattr(flags, "quan_toa_do", None)
        return (
            bang,
            toa_do,
            getattr(flags, "quan_bang", None),
            getattr(flags, "khoang_cach_bang", None),
            getattr(flags, "the_noi_bang", None),
        )
    bang, toa_do = _default_tables()
    return bang, toa_do, None, None, None


def _is_blocked_trace(trace) -> bool:
    if trace is None:
        return True
    for attr in ("citation_error", "tool_error", "route_error", "clarify", "lap_lich_nhap", "sua_the"):
        if getattr(trace, attr, None) is not None:
            return True
    if getattr(trace, "route", None) in _BLOCKED_ROUTES:
        return True
    if getattr(trace, "fixed_outcome", None) in _BLOCKED_OUTCOMES:
        return True
    answer = getattr(trace, "answer", None)
    if isinstance(answer, str) and answer.strip():
        if normalize_citations(answer).strip() in REFUSAL_ANSWERS:
            return True
    return False


def _trace_tools(trace) -> list[dict]:
    raw = getattr(trace, "tools", None)
    return [t for t in raw if isinstance(t, dict)] if isinstance(raw, list | tuple) else []


def _iter_sources(trace, sources: Sequence[dict] | None, article_ids) -> list[dict]:
    """Chuẩn hoá nguồn đã trích từ `sources`, `trace.cited` hoặc `trace.sources` (fail-closed theo `article_ids`)."""
    if sources is not None:
        raw_items: Iterable = sources
    else:
        cited = getattr(trace, "cited", None)
        raw_items = cited if cited else (getattr(trace, "sources", None) or ())

    out: list[dict] = []
    for item in raw_items:
        if isinstance(item, dict):
            title = _clean_text(item.get("title") or item.get("ten") or "")
            raw_source = item.get("source")
            bai_id = item.get("bai_id")
        else:
            title = _clean_text(getattr(item, "title", "") or "")
            raw_source = getattr(item, "source", None)
            bai_id = getattr(item, "article_id", None)
        if bai_id is None and isinstance(raw_source, str):
            bai_id = raw_source if (article_ids is None or raw_source in article_ids) else None
        elif isinstance(bai_id, str) and article_ids is not None and bai_id not in article_ids:
            bai_id = None
        out.append({"title": title, "bai_id": bai_id, "source": raw_source or bai_id, "item": item})
    return out


def _collect_compare_ids(trace, tools: list[dict], bang: lt2.BangV2) -> tuple[str, ...]:
    raw_ids: list[str | None] = []
    for entry in tools:
        if entry.get("name") not in _COMPARE_TOOLS or entry.get("lap") or entry.get("het_luot"):
            continue
        for key in ("diem_1", "diem_2", "diem_3"):
            val = entry.get(key)
            if isinstance(val, str):
                raw_ids.append(val)
        extra = entry.get("diem")
        if isinstance(extra, list | tuple):
            raw_ids.extend(x for x in extra if isinstance(x, str))
    if not raw_ids and any(t.get("name") in _COMPARE_TOOLS for t in tools):
        trace_diem = getattr(trace, "diem", None)
        if isinstance(trace_diem, list | tuple):
            raw_ids.extend(x for x in trace_diem if isinstance(x, str))
    return ss.chuan_danh_sach_ma(bang, raw_ids)[:MAX_COMPARE_PLACES]


def _format_ticket_price(raw: str) -> str | None:
    clean = raw.strip()
    if not clean:
        return None
    if _PRICE_DIGITS_RE.fullmatch(clean):
        return f"{clean} đồng"
    if clean.casefold() in ("miễn phí", "mien phi"):
        return "miễn phí"
    return None


def _format_ticket_note(raw_ve: object, ve_dau: str = "") -> str | None:
    """Chuyển hàng bảng vé lẻ Markdown (`Noi.ve`) sang chuỗi có nhãn gọn (bỏ qua nếu không khớp)."""
    if not isinstance(raw_ve, str) or not raw_ve.strip():
        return None
    if "|" not in raw_ve:
        return _clean_text(raw_ve) or None
    cells = [x.strip() for x in raw_ve.strip().strip("|").split("|")]
    if len(cells) < 2:
        return None
    if ve_dau and "|" in ve_dau:
        header_cells = [x.strip() for x in ve_dau.strip().strip("|").split("|")]
        if len(header_cells) != len(cells):
            return None
    lon = _format_ticket_price(cells[-2])
    tre = _format_ticket_price(cells[-1])
    if lon is None or tre is None:
        return None
    return f"người lớn {lon}, trẻ em 7–12 tuổi {tre}"


def _format_compare_note(place: dict, card_by_rel: dict, ve_dau: str = "") -> str:
    parts: list[str] = []
    space = ss.TRONG_NHA_NHAN.get(place.get("trong_nha"))
    if space:
        parts.append(space)
    stairs = place.get("bac_thang")
    if stairs == "nhieu":
        parts.append("nhiều bậc thang, dốc cao")
    elif stairs == "vua":
        parts.append("bậc cấp vừa phải")
    card = card_by_rel.get(place.get("nguon"))
    if card is not None and getattr(card, "ve", None):
        ticket = _format_ticket_note(card.ve, ve_dau=ve_dau)
        if ticket:
            parts.append(f"vé lẻ tham khảo: {ticket}")
    return _clean_text("; ".join(parts))


def _format_group_label(place: dict) -> str:
    loai = place.get("loai") or ()
    labels = [lt2.NHAN_LOAI[x] for x in loai if x in lt2.NHAN_LOAI]
    if not labels:
        return ""
    joined = ", ".join(labels)
    return joined[0].upper() + joined[1:]


def _build_compare_card(trace, tools: list[dict], bang: lt2.BangV2 | None, the_noi_bang) -> dict | None:
    if bang is None:
        return None
    ids = _collect_compare_ids(trace, tools, bang)
    if len(ids) < 2:
        return None
    card_by_rel = {n.rel: n for n in the_noi_bang.noi} if the_noi_bang is not None else {}
    ve_dau = str(getattr(the_noi_bang, "ve_dau", "") or "") if the_noi_bang is not None else ""
    raw_rows: list[dict[str, str]] = []
    names: list[str] = []
    for pid in ids:
        place = bang.theo_id[pid]
        ten = _clean_text(place.get("ten"))
        if not ten:
            continue
        names.append(ten)
        raw_rows.append({
            "Tên": ten,
            "Khu vực": _clean_text(bang.cum.get(place.get("cum"), "")),
            "Nhóm": _format_group_label(place),
            "Thời lượng gợi ý": _clean_text(ss.THOI_LUONG_NHAN.get(place.get("thoi_luong"), "")),
            "Ghi chú": _format_compare_note(place, card_by_rel, ve_dau=ve_dau),
        })
    if len(raw_rows) < 2:
        return None
    columns = [col for col in _COMPARE_COLUMNS if any(row[col] for row in raw_rows)]
    if "Tên" not in columns:
        return None
    rows = [{col: row[col] for col in columns} for row in raw_rows]
    title = f"So sánh {' và '.join(names)}" if len(names) == 2 else f"So sánh {', '.join(names[:-1])} và {names[-1]}"
    return {"kind": "compare_matrix", "title": title, "columns": columns, "rows": rows}


def _parse_rain_percent(value: object) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)) and math.isfinite(value):
        pct = round(value)
        return pct if 0 <= pct <= 100 else None
    if isinstance(value, str):
        m = _RAIN_PCT_RE.search(value) or re.search(r"(\d{1,3})\s*%", value)
        if m:
            pct = int(m.group(1))
            return pct if 0 <= pct <= 100 else None
    return None


def _rain_day_from_entry(entry: dict) -> tuple[str, str, int | None] | None:
    ngay = _clean_text(entry.get("ngay"))
    if not ngay:
        return None
    pct = _parse_rain_percent(entry.get("xac_suat_mua") if "xac_suat_mua" in entry else entry.get("xs"))
    mua_raw = entry.get("mua")
    mua = float(mua_raw) if isinstance(mua_raw, (int, float)) and not isinstance(mua_raw, bool) else None
    flagged = bool(entry.get("canh_bao_mua") or entry.get("co_mua"))
    is_rain = (pct is not None and pct >= tt.NGUONG_MUA) or (pct is None and mua is not None and mua >= lt2.MM_MUA_XEP)
    if not (is_rain or flagged):
        return None
    mo_ta = _clean_text(entry.get("mo_ta"))
    if not mo_ta:
        parts: list[str] = []
        tmin, tmax = entry.get("tmin"), entry.get("tmax")
        if isinstance(tmin, (int, float)) and isinstance(tmax, (int, float)):
            parts.append(f"{round(tmin)}–{round(tmax)} °C")
        if pct is not None:
            parts.append(f"khả năng mưa cao nhất trong ngày {pct} %")
        if mua is not None and math.isfinite(mua):
            parts.append(f"lượng mưa {f'{mua:.1f}'.replace('.', ',')} mm")
        mo_ta = ", ".join(parts) or "Dự báo có mưa"
    return ngay, mo_ta, pct


def _rain_days_from_khoi(khoi: str) -> list[tuple[str, str, int | None]]:
    hits: list[tuple[str, str, int | None]] = []
    for line in khoi.splitlines():
        m = _RAIN_LINE_RE.match(line)
        if not m:
            continue
        ngay, mo_ta = _clean_text(m.group(1)), _clean_text(m.group(2))
        if not ngay or not mo_ta:
            continue
        pct = _parse_rain_percent(mo_ta)
        mm_match = _RAIN_MM_RE.search(mo_ta)
        mua = float(mm_match.group(1).replace(",", ".")) if mm_match else None
        if (pct is not None and pct >= tt.NGUONG_MUA) or (pct is None and mua is not None and mua >= lt2.MM_MUA_XEP):
            hits.append((ngay, mo_ta, pct))
    return hits


def _indoor_suggestions(bang: lt2.BangV2 | None, article_ids) -> list[dict]:
    if bang is None:
        return []
    candidates = [
        d for d in bang.diem
        if d.get("trong_nha") == "trong_nha" and any(b in ("sang", "chieu") for b in (d.get("buoi") or ()))
    ]
    candidates.sort(key=lambda d: ((d.get("uu_tien") or {}).get("chung", 999), _clean_text(d.get("ten"))))
    out: list[dict] = []
    for place in candidates[:MAX_INDOOR_SUGGESTIONS]:
        nguon = place.get("nguon")
        allow_href = article_ids is None or nguon in article_ids
        href = _bai_href(nguon) if allow_href else None
        item: dict = {
            "id": str(place["id"]),
            "ten": _clean_text(place.get("ten")),
            "khu_vuc": _clean_text(bang.cum.get(place.get("cum"), "")),
        }
        if href:
            item["href"] = href
        out.append(item)
    return out


def _is_storm_turn(trace, tt_data: dict, query: str) -> bool:
    """Chặn gợi ý đổi điểm tham quan khi lượt mang dấu hiệu/cảnh báo bão, lũ (ưu tiên tin chính thức & 112)."""
    if tt_data.get("bao_lu"):
        return True
    ctx = getattr(trace, "thoi_tiet_ctx", None)
    if isinstance(ctx, dict) and (ctx.get("bao_lu") or ctx.get("bao_lu_model") or ctx.get("bao_lu_cau")):
        return True
    if getattr(trace, "bao_lu_lan_dau", False):
        return True
    if all(hasattr(trace, attr) for attr in ("thoi_tiet_ctx", "bao_lu_lan_dau", "history")):
        if la_luot_nguy_hiem_bao_lu(query, trace):
            return True
    history = getattr(trace, "history", ()) or ()
    if tt.la_luot_bao_lu(query or "", history):
        return True
    combined = f"{getattr(trace, 'notice', None) or ''}\n{getattr(trace, 'thoi_tiet_noi', None) or ''}"
    return tt.CAU_BAO_LU in combined


def _build_weather_card(
    trace,
    tools: list[dict],
    bang: lt2.BangV2 | None,
    article_ids,
    query: str = "",
) -> dict | None:
    tt_data = getattr(trace, "thoi_tiet", None)
    if not isinstance(tt_data, dict):
        return None
    if tt_data.get("trang_thai") not in (None, "ok"):
        return None
    if _is_storm_turn(trace, tt_data, query):
        return None
    called = any(t.get("name") == "thoi_tiet" for t in tools)
    if not called and not tt_data.get("khoi") and not tt_data.get("ngay"):
        return None

    hits: list[tuple[str, str, int | None]] = []
    ngay_field = tt_data.get("ngay")
    if isinstance(ngay_field, list):
        for entry in ngay_field:
            if isinstance(entry, dict):
                hit = _rain_day_from_entry(entry)
                if hit is not None:
                    hits.append(hit)
    elif isinstance(ngay_field, str):
        hit = _rain_day_from_entry(tt_data)
        if hit is not None:
            hits.append(hit)
    if not hits and isinstance(tt_data.get("khoi"), str):
        hits = _rain_days_from_khoi(tt_data["khoi"])
    if not hits:
        return None

    ngay, mo_ta, xac_suat_mua = max(hits, key=lambda item: item[2] if item[2] is not None else tt.NGUONG_MUA)
    return {
        "kind": "weather_swap",
        "title": f"Gợi ý tránh mưa · {ngay}",
        "ngay": ngay,
        "mo_ta": mo_ta,
        "xac_suat_mua": xac_suat_mua,
        "goi_y_trong_nha": _indoor_suggestions(bang, article_ids),
        "action_href": PLANNER_HREF,
    }


def _place_category(place: dict | None, fallback: str = "diem_den") -> str:
    if not isinstance(place, dict):
        return fallback
    loai = place.get("loai")
    if isinstance(loai, list | tuple) and loai:
        return str(loai[0])
    return fallback


class _PointCollector:
    """Gom điểm bản đồ hợp lệ trong khung Huế, khử trùng theo `id` và giữ trần `MAX_MAP_POINTS`."""

    def __init__(self, bang: lt2.BangV2 | None, toa_do: dict | None) -> None:
        self.bang = bang
        self.toa_do = toa_do or {}
        self.points: list[dict] = []
        self._seen: set[str] = set()

    def add(self, pid: str, ten: str, lat: object, lon: object, nhom: str = "diem_den") -> bool:
        if len(self.points) >= MAX_MAP_POINTS or not pid or pid in self._seen:
            return False
        coord = _valid_coord(lat, lon)
        clean_ten = _clean_text(ten)
        if coord is None or not clean_ten:
            return False
        self._seen.add(pid)
        self.points.append({"id": pid, "ten": clean_ten, "lat": coord[0], "lon": coord[1], "nhom": nhom})
        return True

    def add_place_id(self, pid: str | None) -> bool:
        if not isinstance(pid, str) or pid not in self.toa_do:
            return False
        raw = self.toa_do[pid]
        if not isinstance(raw, list | tuple) or len(raw) != 2:
            return False
        place = self.bang.theo_id.get(pid) if self.bang is not None else None
        ten = (place or {}).get("ten") or pid
        return self.add(pid, ten, raw[0], raw[1], _place_category(place))


def _add_nearby_points(collector: _PointCollector, trace, bang_kc, quan_bang) -> str | None:
    anchor_name: str | None = None
    for entry in getattr(trace, "gan_diem", None) or ():
        if not isinstance(entry, dict):
            continue
        pid = entry.get("diem")
        loai = entry.get("loai")
        if not isinstance(pid, str) or pid == gd.KHAC:
            continue
        if collector.add_place_id(pid) and anchor_name is None:
            anchor_name = collector.points[-1]["ten"]
        if loai == "diem_tham_quan" and bang_kc is not None:
            for near_id, _, _ in gd.diem_gan(bang_kc, pid):
                collector.add_place_id(near_id)
        elif quan_bang is not None and pid in collector.toa_do:
            for quan, _ in gd.quan_gan(quan_bang, collector.toa_do[pid], str(loai or "")):
                toa = quan.get("toa")
                if isinstance(toa, list | tuple) and len(toa) == 2:
                    qid = str(quan.get("id") or quan.get("bai_id") or quan.get("ten") or "")
                    collector.add(qid, quan.get("ten", ""), toa[0], toa[1], str(quan.get("loai") or "am_thuc"))
    return anchor_name


def _cites_saved_itinerary(trace) -> bool:
    for src in getattr(trace, "cited", None) or ():
        source_val = src.get("source") if isinstance(src, dict) else getattr(src, "source", None)
        if source_val == lt2.NGUON_LICH_SOURCE:
            return True
    return False


def _should_use_saved_itinerary(trace, tools: list[dict]) -> bool:
    """Opt-in chặt: chỉ dùng `lich_luu` khi lượt thật sự lập/sửa lịch hoặc trích nguồn `lich-dang-co`."""
    if getattr(trace, "lich_luu", None) is None or getattr(trace, "lich_v2", None) is not None:
        return False
    if getattr(trace, "lich", None) is not None:
        return True
    if any(t.get("name") in _ITINERARY_TOOLS for t in tools):
        return True
    return _cites_saved_itinerary(trace)


def _add_itinerary_points(collector: _PointCollector, lich_luu: object) -> bool:
    if not isinstance(lich_luu, dict):
        return False
    before = len(collector.points)
    khung = lich_luu.get("khung") if isinstance(lich_luu.get("khung"), dict) else lich_luu
    for day in khung.get("ngay") or ():
        if not isinstance(day, dict):
            continue
        buoi = day.get("buoi")
        if isinstance(buoi, dict):
            for slot_ids in buoi.values():
                for pid in slot_ids or ():
                    collector.add_place_id(pid)
        for muc in day.get("muc") or ():
            if isinstance(muc, dict):
                collector.add_place_id(muc.get("id") or muc.get("diem_id"))
    for pin in lich_luu.get("ban_do") or ():
        if not isinstance(pin, dict):
            continue
        toa = pin.get("toa_do")
        if isinstance(toa, list | tuple) and len(toa) == 2:
            pid = str(pin.get("id") or pin.get("id_muc") or pin.get("ten") or "")
            collector.add(pid, pin.get("ten", ""), toa[0], toa[1], str(pin.get("nhom") or "diem_den"))
        elif "lat" in pin and "lon" in pin:
            pid = str(pin.get("id") or pin.get("ten") or "")
            collector.add(pid, pin.get("ten", ""), pin["lat"], pin["lon"], str(pin.get("nhom") or "diem_den"))
    return len(collector.points) > before


def _add_source_points(
    collector: _PointCollector,
    norm_sources: list[dict],
    bang: lt2.BangV2 | None,
    quan_bang: dict | None,
) -> None:
    if bang is None or not collector.toa_do:
        return
    by_rel = {d.get("nguon"): d["id"] for d in bang.diem if d.get("nguon")}
    quan_by_rel = (
        {q.get("bai_id"): q for ds in quan_bang.values() for q in ds if q.get("nguon") == "kho" and q.get("bai_id")}
        if isinstance(quan_bang, dict)
        else {}
    )
    for src in norm_sources:
        bai_id = src.get("bai_id")
        if not isinstance(bai_id, str):
            continue
        if bai_id in by_rel:
            collector.add_place_id(by_rel[bai_id])
        elif bai_id in quan_by_rel:
            quan = quan_by_rel[bai_id]
            toa = quan.get("toa")
            if isinstance(toa, list | tuple) and len(toa) == 2:
                qid = str(quan.get("id") or bai_id)
                collector.add(qid, quan.get("ten", ""), toa[0], toa[1], str(quan.get("loai") or "am_thuc"))


def _build_mini_map_card(
    trace,
    tools: list[dict],
    norm_sources: list[dict],
    bang: lt2.BangV2 | None,
    toa_do: dict | None,
    quan_bang: dict | None,
    bang_kc,
) -> dict | None:
    if getattr(trace, "lich_v2", None) is not None:
        return None
    collector = _PointCollector(bang, toa_do)
    anchor_name = _add_nearby_points(collector, trace, bang_kc, quan_bang)

    from_compare = False
    if bang is not None:
        for pid in _collect_compare_ids(trace, tools, bang):
            if collector.add_place_id(pid):
                from_compare = True
    for entry in getattr(trace, "khoang_cach", None) or ():
        if isinstance(entry, dict):
            collector.add_place_id(entry.get("diem_a"))
            collector.add_place_id(entry.get("diem_b"))

    has_turn_tool_points = bool(collector.points)
    _add_source_points(collector, norm_sources, bang, quan_bang)

    from_itinerary = False
    if not has_turn_tool_points and _should_use_saved_itinerary(trace, tools):
        from_itinerary = _add_itinerary_points(collector, getattr(trace, "lich_luu", None))

    if len(collector.points) < 2:
        return None
    if anchor_name:
        title = f"Bản đồ quanh {anchor_name}"
    elif from_compare:
        title = "Vị trí các điểm đang so sánh"
    elif from_itinerary:
        title = "Bản đồ nhanh các điểm trong lịch"
    else:
        title = "Vị trí các địa điểm liên quan"
    return {"kind": "inline_mini_map", "title": title, "points": collector.points, "map_href": MAP_HREF}


def _build_visual_evidence_card(norm_sources: list[dict]) -> dict | None:
    items: list[dict] = []
    seen: set[str] = set()
    for src in norm_sources:
        bai_id = src.get("bai_id")
        if not isinstance(bai_id, str):
            continue
        clean_id = bai_id.strip()
        if not clean_id or clean_id in seen or "sealed" in clean_id:
            continue
        href = _bai_href(clean_id)
        img_src = _valid_image_src(image_src_for_article(clean_id))
        ten = src.get("title") or ""
        if not href or not img_src or not ten:
            continue
        seen.add(clean_id)
        items.append({"bai_id": clean_id, "ten": ten, "src": img_src, "href": href})
        if len(items) >= MAX_EVIDENCE_ITEMS:
            break
    if len(items) < 2:
        return None
    return {"kind": "visual_evidence_tray", "title": "Hình ảnh từ nguồn tham khảo", "items": items}


def build_ui_cards(
    trace,
    *,
    flags=None,
    enabled: bool = False,
    sources: Sequence[dict] | None = None,
    article_ids=None,
    query: str = "",
) -> list[dict]:
    """Dựng tối đa 2 thẻ Generative UI đóng từ `trace` & bảng công khai; trả `[]` khi tắt hoặc lỗi."""
    if not enabled or _is_blocked_trace(trace):
        return []

    tools = _trace_tools(trace)
    norm_sources = _iter_sources(trace, sources, article_ids)
    bang, toa_do, quan_bang, bang_kc, the_noi_bang = _resolve_tables(flags)

    builders = (
        lambda: _build_compare_card(trace, tools, bang, the_noi_bang),
        lambda: _build_weather_card(trace, tools, bang, article_ids, query=query),
        lambda: _build_mini_map_card(trace, tools, norm_sources, bang, toa_do, quan_bang, bang_kc),
        lambda: _build_visual_evidence_card(norm_sources),
    )
    cards: list[dict] = []
    for make in builders:
        try:
            card = make()
        except Exception as exc:
            logger.warning("ui_card builder skipped: %s", type(exc).__name__)
            continue
        if card is not None and card.get("kind") in ALLOWED_KINDS:
            cards.append(card)
            if len(cards) >= MAX_UI_CARDS:
                break
    return cards
