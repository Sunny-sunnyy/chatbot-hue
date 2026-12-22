"""Quick-action and confirmation button builders for schedule edit cards."""

import copy
import hashlib
import json

from llm import itinerary_v2 as v2
from llm.schedule_edit.models import CAU_TU_XEP, MAX_CHO_HOI, NHAN_BUOI, NHAN_HOAN_TAC, ten_cua_diem

_DONG_TU_LENH = {"bo_diem": "bỏ", "them_diem": "thêm", "doi_buoi": "dời"}


def dau_khung(khung: dict, ngay_di: str | None) -> str:
    """Compute short SHA-256 fingerprint of `(khung, ngay_di)` for undo verification."""
    chu = json.dumps({"khung": khung, "ngay_di": ngay_di}, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(chu.encode("utf-8")).hexdigest()[:12]


def nut_hoan_tac(khung: dict, ngay_di: str | None, thay_doi: list[dict]) -> dict | None:
    """Build the undo button payload if the turn produced at least one applied change."""
    return {"nhan": NHAN_HOAN_TAC, "ma": dau_khung(khung, ngay_di)} if any(d["duoc"] for d in thay_doi) else None


def cau_cach(bang: v2.BangV2, x: str, g: dict, kem_cho: bool) -> str:
    """Format an add/replace command suggestion string from a `cach_them` entry."""
    cho = f"buổi {NHAN_BUOI[g['buoi']]} ngày {g['ngay']}"
    if g["thay"] is None:
        return f"thêm {x} vào {cho}"
    return f"thay {ten_cua_diem(bang, g['thay'])} bằng {x}" + (f" ({cho})" if kem_cho else "")


def cau_bo_toi(k: dict) -> tuple[str, str]:
    """Build the two command choices after an ambiguous evening-drop prompt."""
    ngay = ", ".join(str(n) for n in k["ngay"])
    return (
        f"đổi {k['diem']} (buổi tối ngày {ngay}) sang hoạt động tối khác",
        f"bỏ {k['diem']}, để trống buổi tối ngày {ngay}",
    )


def la_khu_xa(k: dict) -> bool:
    """Return True if an unapplied add failed solely because the place is in a far zone."""
    return not k.get("cach") and (k.get("ly_do") == "khu_xa" or k.get("ly_do_cho") == ["khu_xa"])


def cau_lenh(lenh: dict, ten: str) -> str:
    """Rebuild an unambiguous command string from a disambiguated place name."""
    buoi_part = f" buổi {NHAN_BUOI[lenh['buoi']]}" if lenh.get("buoi") else ""
    ngay_part = f" ngày {lenh['ngay']}" if lenh.get("ngay") else ""
    cho = (buoi_part + ngay_part).strip()
    if lenh["loai"] == "thay_diem":
        if lenh.get("ten_cu"):
            return f"thay {lenh['ten_cu']} bằng {ten}"
        return f"thay {ten}" + (f" bằng {lenh['ten_moi']}" if lenh.get("ten_moi") else "")
    if lenh["loai"] == "doi_buoi":
        return f"dời {ten} sang {cho}" if cho else f"dời {ten}"
    return f"{_DONG_TU_LENH[lenh['loai']]} {ten}" + (f" vào {cho}" if cho and lenh["loai"] == "them_diem" else "")


def _doi_gui(bang: v2.BangV2, k: dict, g: dict) -> dict:
    cho = f"buổi {NHAN_BUOI[g['buoi']]} ngày {g['ngay']}"
    doi = ten_cua_diem(bang, g["doi_voi"]) if g["doi_voi"] else None
    return {
        "nhan": f"Dời sang {cho}" + (f" (đổi chỗ với {doi})" if doi else ""),
        "gui": f"dời {k['diem']} sang {cho}" + (f", đổi chỗ với {doi}" if doi else ""),
    }


def nut_khong_doi(bang: v2.BangV2, kq: dict, k: dict) -> list[dict]:
    """Build action buttons for a non-clarify `khong_doi` item."""
    ma = k["ma_luat"]
    if ma == "thay_bi_chan":
        nut: list[dict] = []
        if k.get("van_thay") and k.get("cu_id") and k.get("moi_id"):
            nut.append({
                "nhan": f"Vẫn thay {k['cu']} bằng {k['diem']}",
                "gui": f"vẫn thay {k['cu']} bằng {k['diem']}",
                "huong": "van_thay",
                "chon": {"cu": k["cu_id"], "moi": k["moi_id"], "van_thay": True},
            })
        if k.get("bo_bot"):
            z_name = ten_cua_diem(bang, k["bo_bot"])
            nut.append({
                "nhan": f"Bỏ bớt {z_name} cùng buổi rồi thay",
                "gui": f"bỏ {z_name}, thay {k['cu']} bằng {k['diem']}",
                "huong": "bo_bot_cung_buoi",
            })
        for g in k.get("cach") or ():
            c = cau_cach(bang, k["diem"], g, True)
            nut.append({
                "nhan": c[0].upper() + c[1:],
                "gui": cau_cach(bang, k["diem"], g, False),
                "huong": "doi_buoi_khac",
            })
        return nut
    if k.get("cach"):
        return [
            {
                "nhan": (c := cau_cach(bang, k["diem"], g, True))[0].upper() + c[1:],
                "gui": cau_cach(bang, k["diem"], g, False),
            }
            for g in k["cach"]
        ]
    if ma == "bo_toi_hoi":
        doi, trong = cau_bo_toi(k)
        return [{"nhan": "Đổi sang hoạt động tối khác", "gui": doi}, {"nhan": "Để trống tối đó", "gui": trong}]
    if ma == "toi_chua_thay_hoi":
        return [
            {"nhan": "Đổi sang hoạt động tối khác", "gui": f"đổi {k['diem']} sang hoạt động tối khác"},
            {"nhan": "Bỏ, để trống tối đó", "gui": f"bỏ {k['diem']}, để trống"},
        ]
    if ma == "toi_doi_cho_hoi":
        gui = (
            f"đổi chỗ hai tối: {k['diem']} sang tối ngày {k['ngay']}, "
            f"{k['diem_kia']} sang tối ngày {k['ngay_kia']}"
        )
        return [{"nhan": "Đổi chỗ hai tối", "gui": gui, "chon": k["chon"]}]
    if k.get("nut_doi"):
        return [_doi_gui(bang, k, g) for g in k["goi_y"][:MAX_CHO_HOI]]
    if "ngay_duoc" in k:
        nut = [{"nhan": f"Tối ngày {d}", "gui": f"tối ngày {d} đi {k['diem']}"} for d in k["ngay_duoc"]]
        if ma == "toi_ten_theo_thu" and not kq["luu"].get("ngay_di"):
            nut.append({"nhan": "Mở biểu mẫu để chọn ngày đi", "mo": "bieu_mau"})
        return nut
    if ma == "toi_ten_thieu_ngay":
        return [
            {"nhan": f"Tối ngày {ng['ngay']}", "gui": f"tối ngày {ng['ngay']} đi {k['diem']}"}
            for ng in kq["khung"]["ngay"]
        ]
    if ma == "sai_vi_tri_diem":
        return list(k.get("nut_goi_y") or ())
    if ma == "da_co_trong_lich" and k.get("co_the_doi") and k.get("dich") and k.get("gui_doi"):
        n_d, b_d = k["dich"]
        return [{"nhan": f"Dời sang buổi {NHAN_BUOI[b_d]} ngày {n_d}", "gui": k["gui_doi"]}]
    return []


def nut_them(bang: v2.BangV2, k: dict) -> list[dict]:
    """Build action buttons for `hoi_truoc` clarification or add-suggestion entries."""
    x = k["diem"]
    if k["ma_luat"] == "ten_mo_ho":
        return [
            {"nhan": ten_cua_diem(bang, j), "gui": cau_lenh(k["lenh"], ten_cua_diem(bang, j))}
            for j in k["ung_vien"]
        ]
    if k["ma_luat"] == "doi_cho_hoi":
        cho = f"buổi {NHAN_BUOI[k['dich'][1]]} ngày {k['dich'][0]}"
        return [{"nhan": f"Dời {x} sang {cho} (đổi chỗ với {k['kia']})", "gui": k["gui"]}]
    if k["ma_luat"] == "them_chen_hoi":
        return [{"nhan": f"Đặt {x} trước {k['truoc']}", "gui": k["gui"]}]
    if k["ma_luat"] == "them_hoi":
        return [
            {
                "nhan": (
                    f"{NHAN_BUOI[g['buoi']].capitalize()} ngày {g['ngay']}"
                    + (" (gợi ý)" if n == 0 and k["goi_y"] else "")
                ),
                "gui": cau_cach(bang, x, g, False),
            }
            for n, g in enumerate(k["cho"])
        ] + [{"nhan": "Xếp giúp mình", "gui": f"thêm {x}, {CAU_TU_XEP}"}]
    if la_khu_xa(k):
        return [{"nhan": "Mở biểu mẫu Lên kế hoạch", "mo": "bieu_mau"}]
    ra = []
    for g in k.get("cach") or ():
        cau = cau_cach(bang, x, g, False)
        cho = f"buổi {NHAN_BUOI[g['buoi']]} ngày {g['ngay']}"
        if g.get("chen"):
            ra.append({"nhan": f"Đặt {x} trước {g['truoc']} ({cho})", "gui": g["gui"]})
        elif g["thay"] is None:
            ra.append({"nhan": f"Thêm vào {cho}", "gui": cau})
        else:
            ra.append({"nhan": cau[0].upper() + cau[1:], "gui": cau, "chon": {"cu": g["thay"], "moi": k["id"]}})
    return ra


def nut_bo_trong(bang: v2.BangV2, a: dict) -> dict:
    """Build replacement-suggestion button after dropping the sole place in a session."""
    x = ten_cua_diem(bang, a["goi_y_thay"])
    return {
        "nhan": f"Gợi ý điểm thay: {x}",
        "gui": f"thêm {x} vào buổi {NHAN_BUOI[a['trong'][1]]} ngày {a['trong'][0]}",
    }


def build_replace_card(
    bang: v2.BangV2, luu: dict, kq: dict, i: str, lua_chon: list[str], chua_lam: list[str] | None = None
) -> dict:
    """Build interactive place-replacement choice card payload."""
    kq["the"] = {
        "cu": i,
        "ten_cu": ten_cua_diem(bang, i),
        "lua_chon": [{"gia_tri": j, "nhan": ten_cua_diem(bang, j)} for j in lua_chon]
        + [{"gia_tri": "bo", "nhan": "Bỏ điểm này, không thay"}],
    }
    if chua_lam is not None:
        kq["chua_lam"] = chua_lam
    return {**kq, "khung": copy.deepcopy(luu["khung"]), "luu": luu}
