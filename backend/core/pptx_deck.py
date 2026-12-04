"""Pure canonical-itinerary to PPTX v2 slide-deck conversion helpers (no python-pptx or FastAPI)."""
import datetime as dt
import re

from core.constants import ITINERARY_IMAGE_PREFIX, MAP_PREFIX
from core.pptx_contract import ALLOWED_THEMES, chon_layout_ngay, chon_theme_mac_dinh

TIEU_DE = "Lịch trình Huế {n} ngày"
DONG_THAY_DOI = "Giờ mở cửa, giá vé, lịch lễ hội có thể đã thay đổi — hãy kiểm lại với nơi đến trước khi đi."
DONG_DU_BAO = "Thời tiết: xem dự báo trước ngày đi; trời mưa lớn thì đổi điểm ngoài trời sang điểm trong nhà."
DONG_NGUON = "Thông tin tổng hợp từ cẩm nang du lịch Huế; lịch do chương trình xếp, câu mô tả đã đối chiếu nguồn."
DISCLAIMER_O_DAU = "Gợi ý theo vị trí và hạng sao. Hãy xem giá và phòng còn trống trên trang đặt phòng."
TEN_BUOI = {"sang": "Sáng", "chieu": "Chiều", "toi": "Tối"}
THU = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật")
_MA_NGUON = re.compile(r"\s*\[(?:Nguồn\s*)?\d+\]")
MA_NGUON_PATTERN = _MA_NGUON
DONG_LUU_Y_MOI_TRANG = 8
DIEM_CHINH_TREN_BIA = 4
_MUC_TOI_DA_V2 = 6  # ngày > 6 điểm tự tách thành Phần 1 / Phần 2 để không bóp khung chữ


def valid_itinerary_image(anh: dict | None) -> dict | None:
    """Ảnh tự host của lịch: `/anh/lich/<file>` hoặc fallback `/anh/kp/<file>.jpg` (không thư mục con, không "..")."""
    src = str((anh or {}).get("src") or "").strip()
    if ".." in src or "\r" in src or "\n" in src or "\0" in src:
        return None
    if src.startswith(ITINERARY_IMAGE_PREFIX):
        fname = src[len(ITINERARY_IMAGE_PREFIX) :]
        if fname and "/" not in fname and "\\" not in fname:
            return {"src": src}
    if src.startswith("/anh/kp/") and src.lower().endswith(".jpg"):
        fname = src[len("/anh/kp/") :]
        if fname and "/" not in fname and "\\" not in fname:
            return {"src": src}
    return None


def format_date_vn(ng: dict) -> str | None:
    if not ng.get("ngay_thang"):
        return None
    d = dt.date.fromisoformat(ng["ngay_thang"])
    return f"{THU[d.weekday()]} {d.day}/{d.month}/{d.year}"


_anh_hop_le = valid_itinerary_image
_ngay_chu = format_date_vn


def _ten_ngay_vn(ng: dict) -> str:
    chu = format_date_vn(ng)
    return f"Ngày {ng['ngay']} · {chu}" if chu else f"Ngày {ng['ngay']}"


def _muc_chuan_v2(m: dict, copy_override: str | None = None) -> dict:
    anh_src = None
    if isinstance(m.get("anh"), dict) and m["anh"].get("src"):
        a = valid_itinerary_image(m["anh"])
        anh_src = a["src"] if a else None
    cau = copy_override if copy_override is not None else m.get("cau")
    return {
        "id_muc": m.get("id_muc"),
        "buoi": TEN_BUOI.get(m.get("buoi"), str(m.get("buoi") or "")),
        "ma_buoi": m.get("buoi") or "sang",
        "gio": m.get("gio"),
        "ten": m.get("ten") or "",
        "nghi": m.get("loai") == "nghi",
        "cau": _MA_NGUON.sub("", cau or "").strip() or None,
        "ghi_chu": m.get("ghi_chu"),
        "anh_src": anh_src,
    }


def _tach_trang_ngay(
    ng: dict,
    layout_id: str,
    day_header: str,
    route_summary: str,
    muc_ds: list[dict],
    an_ds: list[dict],
    dining_note: str | None,
) -> list[dict]:
    if not muc_ds:
        return [{
            "kieu": "ngay",
            "layout_id": layout_id,
            "so": ng["ngay"],
            "tiep": False,
            "ngay_tieu_de": day_header,
            "ngay_chu": format_date_vn(ng),
            "chang": route_summary,
            "muc": [],
            "an": an_ds,
            "dining_note": dining_note,
        }]
    per_page = 4 if layout_id == "day_cards_2col" and len(muc_ds) > 4 else _MUC_TOI_DA_V2
    if len(muc_ds) <= per_page:
        chunks = [muc_ds]
    else:
        so_trang = max(2, -(-len(muc_ds) // per_page))
        moi = -(-len(muc_ds) // so_trang)
        chunks = [muc_ds[i : i + moi] for i in range(0, len(muc_ds), moi)]
    out = []
    for k, phan in enumerate(chunks):
        sub_lay = layout_id
        if k > 0 and layout_id == "day_photo_feature" and len(phan) >= 3:
            sub_lay = "day_timeline"
        out.append({
            "kieu": "ngay",
            "layout_id": sub_lay,
            "so": ng["ngay"],
            "tiep": k > 0,
            "ngay_tieu_de": f"{day_header} (tiếp)" if k > 0 else day_header,
            "ngay_chu": format_date_vn(ng),
            "chang": route_summary,
            "muc": phan,
            "an": an_ds if k == len(chunks) - 1 else [],
            "dining_note": dining_note if k == len(chunks) - 1 else None,
        })
    return out


def _slides_chung(
    canonical: dict,
    theme_id: str,
    slides: list[dict],
    ngay_tao: str | None,
    o_dau_header: str | None = None,
    o_dau_indices: list[int] | None = None,
    notes_header: str | None = None,
    include_lodging: bool = True,
) -> dict:
    an_toan = canonical.get("an_toan")
    o_dau = canonical.get("o_dau")
    an_all = canonical.get("an") or []

    if include_lodging and isinstance(o_dau, dict) and (o_dau.get("co_so") or []):
        co_so_goc = o_dau["co_so"]
        idxs = [i for i in (o_dau_indices or [0, 1, 2]) if 0 <= i < len(co_so_goc)][:3]
        if not idxs:
            idxs = list(range(min(3, len(co_so_goc))))
        co_so_chon = [co_so_goc[i] for i in idxs]
        disclaimer = o_dau.get("nhan") or DISCLAIMER_O_DAU
        if "chưa kiểm" in disclaimer.lower():
            disclaimer = DISCLAIMER_O_DAU
        elif DISCLAIMER_O_DAU not in disclaimer:
            disclaimer = f"{disclaimer} — {DISCLAIMER_O_DAU}"
        slides.append({
            "kieu": "o_dau",
            "layout_id": "lodging_dining",
            "header": o_dau_header or f"Gợi ý lưu trú: khu {o_dau.get('ten_khu') or 'Huế'}",
            "ly_do": o_dau.get("ly_do") or "",
            "co_so": co_so_chon,
            "an_tong": an_all,
            "disclaimer": disclaimer,
        })

    luu_y = (
        ([an_toan] if an_toan else [])
        + [g["cau"] for g in (canonical.get("ghi_chu") or []) if g.get("ma") != "du_bao" and g.get("cau")]
        + [DONG_DU_BAO, DONG_THAY_DOI, DONG_NGUON]
    )
    diem_all = [m for ng in (canonical.get("ngay") or []) for m in (ng.get("muc") or []) if m.get("loai") != "nghi"]
    ban_do = [
        {"ten": m["ten"], "url": m["map_url"]}
        for m in diem_all
        if isinstance(m.get("map_url"), str) and m["map_url"].startswith(MAP_PREFIX)
    ]
    for i in range(0, len(luu_y), DONG_LUU_Y_MOI_TRANG):
        cuoi = i + DONG_LUU_Y_MOI_TRANG >= len(luu_y)
        slides.append({
            "kieu": "luu_y",
            "layout_id": "notes_map",
            "header": (notes_header or "Lưu ý trước khi đi") + (" (tiếp)" if i > 0 else ""),
            "tiep": i > 0,
            "dong": luu_y[i : i + DONG_LUU_Y_MOI_TRANG],
            "ban_do": ban_do if cuoi else [],
            "an_toan": bool(an_toan) and i == 0,
            "an_toan_cau": an_toan if (an_toan and i == 0) else None,
        })
    return {"theme_id": theme_id, "ngay_tao": ngay_tao, "slides": slides}


def _an_ngay_from_canonical(canonical: dict, ngay_so: int) -> list[dict]:
    return [
        {
            "bua": "Trưa" if a["bua"] == "trua" else "Tối",
            "gan": a.get("gan") or "",
            "quan": [q["ten"] for q in (a.get("quan") or [])],
        }
        for a in (canonical.get("an") or [])
        if a.get("ngay") == ngay_so and a.get("quan")
    ]


def _format_dining_note(an_ngay: list[dict]) -> str | None:
    if not an_ngay:
        return None
    return " · ".join(f"{a['bua']} gần {a['gan']}: {', '.join(a['quan'])}" for a in an_ngay)


def trang_lich_v2(canonical: dict, theme_id: str | None = None, ngay_tao: str | None = None) -> dict:
    """Bộ dựng slide thuần code v2 (`0 USD`) dùng đủ 3 theme + 9 layout từ `CanonicalItinerary`."""
    ts = canonical.get("tham_so") or {}
    theme = theme_id if theme_id in ALLOWED_THEMES else chon_theme_mac_dinh(ts)
    ngay_ds = canonical.get("ngay") or []
    an_toan = canonical.get("an_toan")
    minh_hieu = str(canonical.get("minh_hieu") or "")
    tom_tat = minh_hieu.removeprefix("Mình hiểu: ").split(" — sai thì bấm")[0]
    diem_all = [m for ng in ngay_ds for m in (ng.get("muc") or []) if m.get("loai") != "nghi"]
    manifest_diem = (canonical.get("anh_manifest") or {}).get("diem") or {}
    anh_srcs = list(dict.fromkeys(manifest_diem.values()))
    if not anh_srcs:
        anh_srcs = list(
            dict.fromkeys(
                m["anh"]["src"] for m in diem_all if isinstance(m.get("anh"), dict) and m["anh"].get("src")
            )
        )

    cover_layout = "cover_hero" if anh_srcs else "cover_split"
    slides: list[dict] = [{
        "kieu": "bia",
        "layout_id": cover_layout,
        "tieu_de": TIEU_DE.format(n=len(ngay_ds)),
        "tom_tat": tom_tat,
        "anh_srcs": anh_srcs[:3],
        "so_diem": len(diem_all),
        "diem_chinh": [m["ten"] for m in diem_all if m.get("buoi") != "toi"][:DIEM_CHINH_TREN_BIA],
        "ngay_tao": ngay_tao,
        "ngay_di": ts.get("ngay_di"),
        "an_toan": an_toan,
    }]

    if len(ngay_ds) >= 2:
        slides.append({
            "kieu": "tong_quan",
            "layout_id": "overview_route",
            "header": f"Tổng quan hành trình {len(ngay_ds)} ngày",
            "ngay_tom_tat": [
                {
                    "ngay": ng["ngay"],
                    "ngay_tieu_de": _ten_ngay_vn(ng),
                    "chang": " → ".join(ng.get("chang") or []) or "Trung tâm Huế",
                    "diem": [m["ten"] for m in (ng.get("muc") or []) if m.get("loai") != "nghi"],
                }
                for ng in ngay_ds
            ],
        })

    for ng in ngay_ds:
        an_ngay = _an_ngay_from_canonical(canonical, ng["ngay"])
        muc_goc = [m for m in (ng.get("muc") or []) if m.get("loai") != "nghi"]
        co_anh = any(isinstance(m.get("anh"), dict) and m["anh"].get("src") for m in muc_goc)
        lay = chon_layout_ngay(ng, co_anh=co_anh)
        muc_v2 = [_muc_chuan_v2(m) for m in (ng.get("muc") or []) if m.get("loai") != "nghi"]
        if not muc_v2:
            muc_v2 = [_muc_chuan_v2(m) for m in (ng.get("muc") or [])]
        route_str = " → ".join(ng.get("chang") or []) or "Lịch trình trong ngày"
        slides.extend(
            _tach_trang_ngay(ng, lay, _ten_ngay_vn(ng), route_str, muc_v2, an_ngay, _format_dining_note(an_ngay))
        )

    return _slides_chung(canonical, theme, slides, ngay_tao)


def _select_plan_images(plan: dict, manifest_diem: dict) -> list[str]:
    anh_srcs: list[str] = []
    for key in [plan.get("hero_image_id"), *(plan.get("secondary_image_ids") or [])]:
        if key and key in manifest_diem and manifest_diem[key] not in anh_srcs:
            anh_srcs.append(manifest_diem[key])
    for src in manifest_diem.values():
        if src not in anh_srcs and len(anh_srcs) < 3:
            anh_srcs.append(src)
    return anh_srcs[:3]


def plan_sang_cac_trang(plan: dict, canonical: dict, ngay_tao: str | None = None) -> dict:
    """Chuyển `SlideDeckPlan` (đã hậu kiểm) sang cấu trúc slides cho `dung_pptx_v2`, ép giữ bất biến từ `canonical`."""
    ts = canonical.get("tham_so") or {}
    theme = plan.get("theme_id") if plan.get("theme_id") in ALLOWED_THEMES else chon_theme_mac_dinh(ts)
    ngay_ds = canonical.get("ngay") or []
    ngay_theo_so = {ng["ngay"]: ng for ng in ngay_ds}
    muc_theo_id = {m["id_muc"]: m for ng in ngay_ds for m in (ng.get("muc") or [])}
    diem_all = [m for ng in ngay_ds for m in (ng.get("muc") or []) if m.get("loai") != "nghi"]
    manifest_diem = (canonical.get("anh_manifest") or {}).get("diem") or {}

    default_highlights = [m["ten"] for m in diem_all if m.get("buoi") != "toi"][:DIEM_CHINH_TREN_BIA]
    slides: list[dict] = [{
        "kieu": "bia",
        "layout_id": plan.get("cover_layout") or "cover_hero",
        "tieu_de": plan.get("deck_title") or TIEU_DE.format(n=len(ngay_ds)),
        "tom_tat": plan.get("deck_subtitle") or "",
        "anh_srcs": _select_plan_images(plan, manifest_diem),
        "so_diem": len(diem_all),
        "diem_chinh": list(plan.get("highlights") or default_highlights),
        "ngay_tao": ngay_tao,
        "ngay_di": ts.get("ngay_di"),
        "an_toan": canonical.get("an_toan"),
    }]

    if plan.get("include_overview") and len(ngay_ds) >= 2:
        ov_map = {x["ngay"]: x["summary"] for x in (plan.get("overview_summaries") or [])}
        slides.append({
            "kieu": "tong_quan",
            "layout_id": "overview_route",
            "header": f"Tổng quan hành trình {len(ngay_ds)} ngày",
            "ngay_tom_tat": [
                {
                    "ngay": ng["ngay"],
                    "ngay_tieu_de": _ten_ngay_vn(ng),
                    "chang": ov_map.get(ng["ngay"]) or (" → ".join(ng.get("chang") or []) or "Trung tâm Huế"),
                    "diem": [m["ten"] for m in (ng.get("muc") or []) if m.get("loai") != "nghi"],
                }
                for ng in ngay_ds
            ],
        })

    for d_plan in plan.get("days") or []:
        ng_so = d_plan["day_number"]
        ng_goc = ngay_theo_so.get(ng_so) or {"ngay": ng_so, "ngay_thang": None, "chang": [], "muc": []}
        an_ngay = _an_ngay_from_canonical(canonical, ng_so)
        muc_v2 = []
        for slot in d_plan.get("items") or []:
            goc = muc_theo_id.get(slot["id_muc"])
            if goc is None:
                continue
            item = _muc_chuan_v2(goc, copy_override=slot.get("short_copy"))
            if not slot.get("show_image", True):
                item["anh_src"] = None
            muc_v2.append(item)
        dining_note = d_plan.get("dining_note") or _format_dining_note(an_ngay)
        slides.extend(
            _tach_trang_ngay(
                ng_goc,
                d_plan["layout_id"],
                d_plan.get("day_header") or _ten_ngay_vn(ng_goc),
                d_plan.get("route_summary") or (" → ".join(ng_goc.get("chang") or []) or "Lịch trình trong ngày"),
                muc_v2,
                an_ngay,
                dining_note,
            )
        )

    return _slides_chung(
        canonical,
        theme,
        slides,
        ngay_tao,
        o_dau_header=plan.get("lodging_header"),
        o_dau_indices=plan.get("lodging_indices"),
        notes_header=plan.get("notes_header"),
        include_lodging=bool(canonical.get("o_dau")),
    )
