"""Schedule edit turn coordinator (`ap`) and 6 action-type handlers."""

import copy
import re

from llm import itinerary_v2 as v2
from llm.schedule_edit import buttons as btn
from llm.schedule_edit import models as m
from llm.schedule_edit import parser as p
from llm.schedule_edit import planner as pl

_GENERIC_OTHER_EVENING_RE = re.compile(
    r"(?:quán|điểm|chỗ|nơi|hoạt động(?:\s+buổi)?\s+tối|hoạt động)"
    r"(?:\s+(?:cà\s+phê|cafe|kafe|coffee|tối|buổi\s+tối))?\s+khác",
    re.I,
)
_COFFEE_KW = ("ca phe", "cafe", "kafe", "coffee")
_VAN_THAY = re.compile(
    r"(?<!\w)(?:vẫn\s+(?:thay|đổi)|cứ\s+(?:thay|đổi)(?:\s+đi)?|(?:thay|đổi)\s+luôn)(?!\w)",
    re.I,
)


def _active_marks(luu: dict, key: str) -> set[int]:
    return set(luu[key] if key in luu else (luu["khung"].get(key) or ()))


def _sync_day_marks(luu: dict, khung: dict, *, keep_empty: bool = False) -> None:
    for key in ("day_them", "khu_them"):
        if vals := khung.get(key):
            luu[key] = list(vals)
        elif keep_empty:
            luu[key] = []
        else:
            luu.pop(key, None)


def _try_gentle_replace(s: m.EditState, giu_thay: dict, loai_thay: list[str], j: str, day_no: int) -> dict | None:
    """Hướng C: đoàn thường chỉ vượt nhẹ nhịp gợi ý (không khu xa, không mất điểm, không đổi tối)."""
    if not (s.noi_nhip() and not s.ts.han_che and day_no):
        return None
    k_day = pl.thu_giu(s.bang, s.luu, s.ts, giu_thay, loai_thay, can=j, day_moi=day_no)
    if k_day is None:
        return None
    no_new_khu = day_no not in (k_day.get("khu_them") or ()) or day_no in _active_marks(s.luu, "khu_them")
    if no_new_khu and m.vi_tri(k_day) == giu_thay and m.ngay_toi(k_day) == m.ngay_toi(s.khung):
        return k_day
    return None


def _try_force_replace(s: m.EditState, giu_thay: dict, loai_thay: list[str], j: str, day_no: int) -> dict | None:
    for d_m, k_m in ((day_no, None), (day_no, day_no), (None, day_no)):
        if (k := pl.thu_giu(s.bang, s.luu, s.ts, giu_thay, loai_thay, can=j, day_moi=d_m, khu_moi=k_m)) is not None:
            return k
    return None


def _find_same_session_drop(s: m.EditState, vt: dict, i: str, j: str) -> str | None:
    slot = vt[i]
    ngay = next(ng for ng in s.khung["ngay"] if ng["ngay"] == slot[0])
    for z in ngay["buoi"][slot[1]]:
        if z == i:
            continue
        giu_bot = {**{x: v for x, v in vt.items() if x not in (i, z)}, j: slot}
        loai_bot = [x for x in s.loai if x != j] + [i, z]
        if pl.thu_giu(s.bang, s.luu, s.ts, giu_bot, loai_bot, can=j) is not None:
            return z
    return None


def _handle_ambiguous_name(s: m.EditState, h: m.HanhDong, vt: dict, mo_ho: list[str]) -> None:
    co = {*vt, *m.ngay_toi(s.khung)} if h.loai == "them_diem" else set()
    if not (ung := [j for j in mo_ho if j not in co]):
        s.reject(h.ten, "da_co_trong_lich")
        return
    slot = (h.ngay, h.buoi) if h.loai in ("them_diem", "doi_buoi") else None
    khoa_mh = (h.loai, tuple(ung[: m.MAX_CHO_HOI]), slot, p.bo_dau(h.ten_moi or "").casefold())
    if khoa_mh in s.da_hoi_mo_ho:
        return
    s.da_hoi_mo_ho.add(khoa_mh)
    s.reject(h.ten, "ten_mo_ho", hoi_truoc=True, ung_vien=ung[: m.MAX_CHO_HOI],
             con=max(0, len(ung) - m.MAX_CHO_HOI), da_co=[s.name(j) for j in mo_ho if j in co],
             lenh=h.model_dump(exclude_none=True))


def _apply_trip_params(s: m.EditState, h: m.HanhDong, vt: dict) -> None:
    moi = {"so_ngay": h.so_ngay, "kieu_di": h.kieu_di,
           "so_thich": None if h.so_thich is None else tuple(h.so_thich),
           "tre_em": h.tre_em, "lon_tuoi": h.lon_tuoi}
    doi = {f: v for f, v in moi.items() if v is not None and v != getattr(s.ts, f)}
    chon_kieu = {"kieu_chua_chon": False} if h.kieu_di is not None and s.ts.kieu_chua_chon else {}
    if not doi and not (chon_kieu and s.ts.han_che):
        neu = {f: v for f, v in moi.items() if v is not None}
        lbl = ("; ".join(f"{m.NHAN_TRUONG[f]}: {m.gia_tri(f, v)}" for f, v in neu.items())
               if neu else m.NHAN_HANH_DONG[h.loai])
        s.reject(lbl, "tham_so_dang_dung" if neu else "tham_so_chua_ro")
        return
    ts_moi = v2.ThamSoV2(**{**s.ts.__dict__, **doi, **chon_kieu})
    st = set(ts_moi.so_thich)
    giu = {j: v for j, v in vt.items() if v[0] <= ts_moi.so_ngay and (not st or st & set(s.bang.theo_id[j]["loai"]))}
    k = (
        pl.thu_giu(s.bang, s.luu, ts_moi, giu, s.loai, giu_buoi_trong_cu=False)
        or pl.xep(s.bang, s.luu, ts_moi, None, s.loai, giu_buoi_trong_cu=False)
    )
    if not pl.dung_luat(s.bang, k):
        s.reject(m.NHAN_HANH_DONG[h.loai], "khong_hop_luat")
        return
    s.kq["doi_truong"] += [(f, getattr(s.ts, f), v) for f, v in doi.items()]
    s.truoc_doi = s.truoc_doi or s.khung
    if h.loai == "doi_tham_so":
        s.kq["xep_lai"] = m.so_cho(s.truoc_doi, k)
    s.khung, s.ts = k, ts_moi
    s.kq["da_ap"].append({"loai": h.loai})


def _apply_departure_date(s: m.EditState, vt: dict) -> None:
    nm = s.opts.ngay_moi or {"ma": "ngay_chua_ro", "diem": None}
    if "ma" in nm:
        s.reject(nm["diem"], nm["ma"])
        return
    moi, cu = nm["ngay"], s.luu["ngay_di"]
    if moi.isoformat() == cu:
        s.reject(m.dd_mm(moi), "ngay_dang_dung")
        return
    luu_moi = {**s.luu, "ngay_di": moi.isoformat(), "mua": dict(nm.get("mua") or {})}
    k = pl.thu_giu(s.bang, luu_moi, s.ts, vt, s.loai) or pl.xep(s.bang, luu_moi, s.ts, None, s.loai)
    if not pl.dung_luat(s.bang, k):
        s.reject(m.dd_mm(moi), "ngay_pham_luat")
        return
    s.kq["ngay_di"] = {"cu": cu, "moi": moi.isoformat(), "co_du_bao": bool(nm.get("co_du_bao")), **m.so_cho(s.khung, k)}
    s.luu, s.khung = luu_moi, k
    s.kq["da_ap"].append({"loai": "doi_ngay_di"})


def _apply_lodging_tier(s: m.EditState, h: m.HanhDong) -> None:
    if (ma := pl.ly_do_giu_hang(s.bang, s.opts.luu_tru, s.khung, h.ngan_sach)) is not None:
        s.reject(None if h.ngan_sach is None else m.ten_muc_o(h.ngan_sach), ma)
        return
    s.kq["doi_truong"].append(("ngan_sach", s.ts.ngan_sach, h.ngan_sach))
    s.ts = v2.ThamSoV2(**{**s.ts.__dict__, "ngan_sach": h.ngan_sach})
    s.khung = {**s.khung, "tham_so": {**s.khung["tham_so"], "ngan_sach": h.ngan_sach}}
    s.kq["da_ap"].append({"loai": "doi_hang_o"})


def _is_coffee_place(d: dict) -> bool:
    return bool(d.get("la_quan") or any(kw in p.bo_dau(d["ten"]).casefold() for kw in _COFFEE_KW))


def _wants_coffee(cau: str | None, ten_moi: str | None) -> bool:
    return any(kw in p.bo_dau(txt).casefold() for txt in (cau or "", ten_moi or "") if txt for kw in _COFFEE_KW)


def _is_generic_other_evening(ten_moi: str | None) -> bool:
    if ten_moi is None:
        return True
    cleaned = " ".join(ten_moi.strip().split())
    return not cleaned or bool(_GENERIC_OTHER_EVENING_RE.fullmatch(cleaned))


def _pick_coffee_evening(
    s: m.EditState, vt: dict, i: str, o_ngay: list[int], n: int,
) -> tuple[tuple, str] | None:
    exclude = {*m.ngay_toi(s.khung), *vt, *s.loai, i}
    order = list(s.bang.thu_tu_toi) + [d["id"] for d in s.bang.diem if d["id"] not in s.bang.thu_tu_toi]
    loai_moi = s.loai if len(o_ngay) > 1 else [*s.loai, i]
    for cand in order:
        d = s.bang.theo_id[cand]
        if "toi" not in d["buoi"] or cand in exclude or not _is_coffee_place(d):
            continue
        dat, _, roi, _ = pl.dat_toi(s.bang, s.luu, s.ts, s.khung, vt, loai_moi, cand, n)
        if dat is not None and roi is None:
            return dat, cand
    return None


def _format_cho_nguoi(ngay_di: str | None, ngay: int, buoi: str) -> str:
    return f"buổi {m.NHAN_BUOI[buoi]} {m.nhan_ngay_day_du(ngay_di, ngay)}"


def _reject_slot_mismatch(
    s: m.EditState,
    h: m.HanhDong,
    vt: dict,
    i: str,
    real_slots: list[tuple[int, str]],
    *,
    loai_lenh: str,
) -> None:
    """Giữ nguyên lịch khi khách nêu ngày/buổi khác vị trí thực (hoặc điểm ở nhiều ngày mà thiếu ngày)."""
    ngay_di = s.luu.get("ngay_di")
    ten_i = s.name(i)
    so_ngay = len(s.khung["ngay"])
    real_txt = ", ".join(_format_cho_nguoi(ngay_di, n, b) for n, b in real_slots)
    j_m = (
        p.tim_diem(s.bang, "them_diem", h.ten_moi, {*vt, *m.ngay_toi(s.khung)})[0]
        if loai_lenh == "thay_diem" and h.ten_moi
        else None
    )
    ten_moi_hien = s.name(j_m) if j_m else (h.ten_moi if loai_lenh == "thay_diem" else None)
    if h.ngay is None and len(real_slots) > 1:
        cau = (
            f"{ten_i} đang có ở {real_txt}. "
            f"Bạn muốn {'bỏ' if loai_lenh == 'bo_diem' else 'thay'} {ten_i} ở buổi nào? Lịch chưa đổi gì."
        )
    else:
        if h.ngay is not None and h.buoi is not None:
            neu_txt = _format_cho_nguoi(ngay_di, h.ngay, h.buoi)
        elif h.ngay is not None:
            neu_txt = m.nhan_ngay_day_du(ngay_di, h.ngay)
        else:
            neu_txt = f"buổi {m.NHAN_BUOI[h.buoi]}"
        cau = (
            f"{ten_i} không ở {neu_txt} — thực tế {ten_i} đang ở {real_txt}. "
            "Mình chưa sửa để tránh nhầm buổi; bạn xác nhận muốn sửa ở đâu nhé."
        )
    nut: list[dict] = []
    for n_r, b_r in real_slots[: m.MAX_CHO_HOI]:
        nhan_r = _format_cho_nguoi(ngay_di, n_r, b_r)
        if loai_lenh == "bo_diem":
            nut.append({
                "nhan": f"Bỏ {ten_i} ({nhan_r})",
                "gui": f"bỏ {ten_i} ở buổi {m.NHAN_BUOI[b_r]} ngày {n_r}",
            })
        elif ten_moi_hien:
            nut.append({
                "nhan": f"Thay {ten_i} ({nhan_r}) bằng {ten_moi_hien}",
                "gui": f"thay {ten_i} ở buổi {m.NHAN_BUOI[b_r]} ngày {n_r} bằng {ten_moi_hien}",
            })
        else:
            nut.append({
                "nhan": f"Thay {ten_i} ({nhan_r})",
                "gui": f"thay {ten_i} ở buổi {m.NHAN_BUOI[b_r]} ngày {n_r}",
            })
    if loai_lenh == "thay_diem" and h.ngay is not None and 1 <= h.ngay <= so_ngay and ten_moi_hien:
        b_dich = h.buoi or real_slots[0][1]
        ng_dich = next(ng for ng in s.khung["ngay"] if ng["ngay"] == h.ngay)
        o_dich = [z for z in ng_dich["buoi"][b_dich] if z != i and z != j_m]
        if o_dich:
            z = o_dich[0]
            ten_z = s.name(z)
            nhan_d = _format_cho_nguoi(ngay_di, h.ngay, b_dich)
            nut.append({
                "nhan": f"Thay {ten_z} ({nhan_d}) bằng {ten_moi_hien}",
                "gui": f"thay {ten_z} ở buổi {m.NHAN_BUOI[b_dich]} ngày {h.ngay} bằng {ten_moi_hien}",
            })
    s.reject(
        ten_i,
        "sai_vi_tri_diem",
        cau=cau,
        cho_cu=[list(x) for x in real_slots],
        dich=[h.ngay, h.buoi],
        nut_goi_y=nut,
    )


def _drop_evening_place(s: m.EditState, h: m.HanhDong, vt: dict, i: str) -> bool:
    cach = getattr(h, "cach_toi", None) if s.opts.bo_toi_hoi_lai else None
    o_ngay = m.ngay_toi(s.khung)[i]
    if h.buoi in ("sang", "chieu") or (h.ngay is not None and h.ngay not in o_ngay) or (
        h.ngay is None and len(o_ngay) > 1
    ):
        _reject_slot_mismatch(s, h, vt, i, [(n, "toi") for n in o_ngay], loai_lenh="bo_diem")
        return True
    bo_ngay = [h.ngay] if h.ngay is not None else [o_ngay[0]]
    if s.opts.bo_toi_hoi_lai and cach is None:
        s.reject(s.name(i), "bo_toi_hoi", ngay=bo_ngay)
        return True
    if cach != "doi" and not (s.opts.bo_toi_de_trong or cach == "de_trong"):
        return False
    if cach == "doi" and len(bo_ngay) == 1 and _wants_coffee(s.opts.cau, None):
        if picked := _pick_coffee_evening(s, vt, i, o_ngay, bo_ngay[0]):
            dat, cand = picked
            xep_toi = pl.toi_xep_lai(s.khung, dat[0])
            s.khung, s.ts, s.loai = dat
            s.kq["da_ap"].append({
                "loai": "bo_diem", "diem": i, "toi_doi": [{"ngay": bo_ngay[0], "diem": cand}],
                **({"toi_xep_lai": xep_toi} if xep_toi else {}),
            })
            return True
    ghim = {**dict(s.ts.toi_chon), **{ng["ngay"]: ng["buoi"]["toi"][0] for ng in s.khung["ngay"] if ng["buoi"]["toi"]}}
    extra_ts = ({"toi_chon": tuple(sorted((n, j) for n, j in ghim.items() if n not in bo_ngay))}
                if cach == "doi" else {"toi_trong": tuple(sorted(set(s.ts.toi_trong) | set(bo_ngay)))})
    ts_moi = v2.ThamSoV2(**{**s.ts.__dict__, **extra_ts})
    loai_moi = s.loai if set(o_ngay) - set(bo_ngay) else s.loai + [i]
    if (k := pl.thu_giu(s.bang, s.luu, ts_moi, dict(vt), loai_moi)) is None:
        s.reject(s.name(i), "khong_hop_luat")
        return True
    xep_toi = pl.toi_xep_lai(s.khung, k)
    moi = {ng["ngay"]: (ng["buoi"]["toi"][0] if ng["buoi"]["toi"] else None) for ng in k["ngay"]}
    payload = {"toi_doi": [{"ngay": n, "diem": moi[n]} for n in bo_ngay]} if cach == "doi" else {"toi_trong": bo_ngay}
    s.khung, s.loai, s.ts = k, loai_moi, ts_moi
    s.kq["da_ap"].append({"loai": "bo_diem", "diem": i, **payload, **({"toi_xep_lai": xep_toi} if xep_toi else {})})
    return True


def _reject_missing(s: m.EditState, ten: str | None) -> None:
    if not ten or not str(ten).strip() or str(ten).strip() == "?":
        s.reject("thay hoặc chỉnh điểm nào", "tham_so_chua_ro")
    else:
        s.reject(ten, "ngoai_bang")


def _apply_drop_place(s: m.EditState, h: m.HanhDong, vt: dict, i: str | None) -> None:
    toi = {j for ng in s.khung["ngay"] for j in ng["buoi"]["toi"]}
    if i is None:
        _reject_missing(s, h.ten)
        return
    if i not in vt and i not in toi:
        s.reject(s.name(i), "khong_co_trong_lich")
        return
    if i in toi and i not in vt and _drop_evening_place(s, h, vt, i):
        return
    if i in vt and ((h.ngay is not None and h.ngay != vt[i][0]) or (h.buoi is not None and h.buoi != vt[i][1])):
        _reject_slot_mismatch(s, h, vt, i, [vt[i]], loai_lenh="bo_diem")
        return
    k = pl.thu_giu(s.bang, s.luu, s.ts, {j: v for j, v in vt.items() if j != i}, s.loai + [i])
    duy_nhat = s.opts.them_hoi_truoc and i in vt and not any(v == vt[i] for j, v in vt.items() if j != i)
    if k is None and not duy_nhat:
        s.reject(s.name(i), "khong_hop_luat")
        return
    bo_trong = {}
    if duy_nhat:
        k2, ts_bo, bo_trong = pl.mark_empty_session_drop(s.bang, s.luu, s.khung, s.ts, vt, s.loai, i, k)
        if k2 is None:
            s.reject(s.name(i), "khong_hop_luat")
            return
        k, s.ts = k2, ts_bo
    truoc = set(vt) | toi
    lap = [{"diem": j, "ngay": ng["ngay"], "buoi": b}
           for ng in k["ngay"] for b in v2.BUOI for j in ng["buoi"][b] if j not in truoc]
    xep_toi = pl.toi_xep_lai(s.khung, k)
    s.khung, s.loai = k, s.loai + [i]
    s.kq["da_ap"].append({"loai": "bo_diem", "diem": i, **({"lap": lap} if lap else {}),
                          **({"toi_xep_lai": xep_toi} if xep_toi else {}), **bo_trong})


def _pin_evening(
    s: m.EditState, vt: dict, target: str, d: int, loai_ap: str, old_place: str | None, duoc: list[int] | None,
) -> None:
    dat, cu, roi, ma = pl.dat_toi(s.bang, s.luu, s.ts, s.khung, vt, s.loai, target, d)
    if dat is None:
        s.reject(s.name(target), ma, ngay=d, **({} if duoc is None else {"ngay_duoc": duoc}))
        return
    kia = old_place if old_place is not None else cu
    if s.opts.them_hoi_truoc and roi is not None and kia is not None and not s.opts.dong_y_doi_toi:
        s.reject(s.name(target), "toi_doi_cho_hoi", ngay=d, ngay_kia=roi, diem_kia=s.name(kia),
                 chon={"cu": kia, "moi": target})
        return
    xep_toi = None if roi is not None and kia is not None else pl.toi_xep_lai(s.khung, dat[0])
    s.khung, s.ts, s.loai = dat
    swap_note = {"toi_doi_cho": {"diem": kia, "ngay": roi}} if roi is not None and kia is not None else {}
    if loai_ap == "thay_diem":
        base = {"loai": "thay_diem", "diem": old_place, "moi": target, "toi_ngay": d}
    else:
        the_cho = cu if roi is None or cu is None else None
        base = {"loai": "them_diem", "diem": target, "ngay": d, "buoi": "toi", "the_cho": the_cho}
    s.kq["da_ap"].append({**base, **swap_note, **({"toi_xep_lai": xep_toi} if xep_toi else {})})


def _apply_evening_request(s: m.EditState, h: m.HanhDong, vt: dict, i: str, ngay: int | None) -> None:
    toi, ten_i = m.ngay_toi(s.khung), s.name(i)
    if i in toi and (h.ngay is None or h.ngay in toi[i]):
        s.reject(ten_i, "toi_dang_o", ngay=h.ngay if h.ngay is not None else toi[i][0])
        return
    if h.loai == "them_diem" and i in toi and h.ngay is not None and h.ngay not in toi[i]:
        so_ngay = len(s.khung["ngay"])
        can_move = (
            s.opts.toi_goi_ten
            and 1 <= h.ngay <= so_ngay
            and pl.dat_toi(s.bang, s.luu, s.ts, s.khung, vt, s.loai, i, h.ngay)[0] is not None
        )
        s.reject(
            ten_i,
            "da_co_trong_lich",
            cho_cu=[toi[i][0], "toi"],
            dich=[h.ngay, "toi"],
            id=i,
            ngay_di=s.luu.get("ngay_di"),
            co_the_doi=can_move,
            **({"gui_doi": f"dời {ten_i} sang buổi tối ngày {h.ngay}"} if can_move else {}),
        )
        return
    if s.opts.toi_goi_ten and "toi" in s.bang.theo_id[i]["buoi"]:
        so_ngay = len(s.khung["ngay"])
        duoc = ([d for d in range(1, so_ngay + 1) if d != h.ngay
                 and pl.dat_toi(s.bang, s.luu, s.ts, s.khung, vt, s.loai, i, d)[0] is not None]
                if s.opts.them_hoi_truoc else None)
        if h.ngay is None or h.ngay > so_ngay:
            if duoc == []:
                ma = pl.dat_toi(s.bang, s.luu, s.ts, s.khung, vt, s.loai, i, 1)[3]
                s.reject(ten_i, ma, ngay=1, ngay_duoc=[], khong_ngay=True)
            else:
                s.reject(ten_i, "toi_ten_thieu_ngay", **({} if duoc is None else {"ngay_duoc": duoc}))
            return
        _pin_evening(s, vt, i, h.ngay, "them_diem", None, duoc)
        return
    if "toi" in s.bang.theo_id[i]["buoi"]:
        s.reject(ten_i, "toi_chua_xep_hoi" if s.opts.bo_toi_hoi_lai else (
            "toi_chua_xep_trong" if s.opts.bo_toi_de_trong else "toi_chua_xep"))
    elif h.loai == "doi_buoi" and i in vt:
        s.reject(ten_i, "khong_buoi_hop_le", dich=[ngay, "toi"], ly_do="ban_ngay",
                 goi_y=pl.goi_y_doi(s.bang, s.luu, s.ts, s.khung, vt, s.loai, i),
                 **({"nut_doi": True} if s.opts.them_hoi_truoc else {}))
    else:
        s.reject(ten_i, "ban_ngay_khong_toi")


def _commit_place_change(
    s: m.EditState, h: m.HanhDong, k: dict, vt: dict, i: str, the_cho: str | None, kia_doi: str | None,
) -> None:
    xep_toi = pl.toi_xep_lai(s.khung, k)
    s.khung, s.loai = k, [x for x in s.loai if x != i]
    vt_k = m.vi_tri(k)
    ng_i, bu_i = vt_k[i]
    moi_day = ng_i in (k.get("day_them") or ()) and ng_i not in _active_marks(s.luu, "day_them")
    bao = h.loai == "them_diem" or vt.get(i, (ng_i,))[0] != ng_i or (h.loai == "doi_buoi" and moi_day)
    da_khu = h.loai != "them_diem" and ng_i in _active_marks(s.luu, "khu_them")
    khu_marks = k.get("khu_them") or ()
    khu = ng_i if bao and not da_khu and ng_i in khu_marks else None
    khu_van = ng_i if (not bao or da_khu) and ng_i in khu_marks else None
    ng_obj = next(x for x in k["ngay"] if x["ngay"] == ng_i)
    vuot = ng_i in (k.get("day_them") or ()) and v2.ngay_vuot_nhip(s.bang, k["tham_so"], ng_obj, ng_i in khu_marks)
    day = ng_i if bao and vuot else None
    cung_buoi = ng_obj["buoi"][bu_i]
    dung_sau = ([{"diem": j, "gio": k["gio"][j]} for j in cung_buoi[cung_buoi.index(i) + 1 :]]
                if h.loai == "them_diem" else [])
    doi_voi = ({"diem": kia_doi, "ngay": vt_k[kia_doi][0], "buoi": vt_k[kia_doi][1]}
               if h.loai == "doi_buoi" and kia_doi in vt_k and kia_doi not in s.tu_doi else None)
    s.kq["da_ap"].append({
        "loai": h.loai, "diem": i, "ngay": ng_i, "buoi": bu_i, "the_cho": the_cho,
        **({"doi_voi": doi_voi} if doi_voi else {}), **({"dung_sau": dung_sau} if dung_sau else {}),
        **({"toi_xep_lai": xep_toi} if xep_toi else {}),
        **({"day": m.tin_day(k, day, s.bang)} if day is not None else {}),
        **({"khu": m.chang_khu(s.bang, k, khu)} if khu is not None else {}),
        **({"khu_van": m.chang_khu(s.bang, k, khu_van)} if khu_van is not None else {}),
    })


def _try_add_loop(
    s: m.EditState, vt: dict, i: str, ngay: int | None, buoi: str | None, day_moi: bool = False,
) -> tuple[dict | None, list[str], list[list[str]]]:
    k, loi, ma_cho = None, [], []
    for cho in pl.cho_thu(s.bang, s.khung, i, ngay, buoi):
        k, loi, _ = pl.thu_cho(s.bang, s.luu, s.ts, vt, s.loai, i, cho, False, day_moi=cho[0] if day_moi else None)
        ma_cho.append(loi)
        if k is not None:
            break
    return k, loi, ma_cho


def _try_ask_add_slots(s: m.EditState, h: m.HanhDong, vt: dict, i: str, ngay: int | None) -> tuple[bool, bool]:
    if not (s.opts.them_hoi_truoc and not s.opts.tu_xep and (ngay is None or h.buoi is None)):
        return False, False
    all_ways = pl.cach_them(
        s.bang, s.luu, s.ts, s.khung, vt, s.loai, i, ngay, h.buoi, day=s.noi_nhip(), khu=s.noi_khu(), chen=True)
    thang = [g for g in all_ways if g["thay"] is None]
    chi_chen, thang = bool(thang) and all(g.get("chen") for g in thang), [g for g in thang if not g.get("chen")]
    if not thang:
        return False, chi_chen
    hd_sub = [m.HanhDong(loai="them_diem", ten=i, ngay=ngay, buoi=h.buoi)]
    cu = ap(s.bang, {**s.luu, "khung": s.khung, "loai": s.loai}, hd_sub, luu_tru=s.opts.luu_tru,
            them_khong_the=s.opts.them_khong_the, them_day=s.opts.them_day,
            them_khu=s.opts.them_khu, them_han_che=s.opts.them_han_che)["da_ap"]
    dau = next(((a["ngay"], a["buoi"]) for a in cu if a["loai"] == "them_diem"), None)
    thang.sort(key=lambda g: ((g["ngay"], g["buoi"]) != dau, g["ngay"], v2.BUOI_NGAY.index(g["buoi"])))
    s.reject(s.name(i), "them_hoi", dich=[ngay, h.buoi], hoi_truoc=True, id=i, cho=thang[: m.MAX_CHO_HOI],
             con=max(0, len(thang) - m.MAX_CHO_HOI), goi_y=dau is not None,
             buoi_di=[b for b in v2.BUOI_NGAY if b in s.bang.theo_id[i]["buoi"]],
             **({"han_che": True} if s.ts.han_che else {}), **({"chua_chon": True} if s.ts.kieu_chua_chon else {}))
    return True, chi_chen


def _apply_add_place(s: m.EditState, h: m.HanhDong, vt: dict, i: str, ngay: int | None) -> None:
    handled, chi_chen = _try_ask_add_slots(s, h, vt, i, ngay)
    if handled:
        return
    k, loi, ma_cho = _try_add_loop(s, vt, i, ngay, h.buoi)
    if k is None and s.noi_nhip():
        k, loi, ma_cho = _try_add_loop(s, vt, i, ngay, h.buoi, day_moi=True)
    if k is None and s.noi_khu():
        k, loi, ma_cho = pl.find_cross_zone_add(s.bang, s.luu, s.ts, s.khung, vt, s.loai, i, ngay, h.buoi)
    can_chen = (ngay is not None and h.buoi is not None) or s.opts.tu_xep or chi_chen
    if k is None and s.opts.them_hoi_truoc and i not in vt and can_chen:
        hit = pl.find_insert_before_slot(
            s.bang, s.luu, s.ts, s.khung, vt, s.loai, i, ngay, h.buoi, s.noi_nhip(), s.noi_khu())
        if hit is not None:
            kc, cho_c, nd, nk = hit
            if not (s.opts.dong_y_chen or m.cau_chen(s.bang, i, kc, cho_c) in s.opts.chen_da_hoi):
                sau = m.sau_diem_chen(kc, i, cho_c)
                s.reject(s.name(i), "them_chen_hoi", dich=list(cho_c), hoi_truoc=True, id=i, truoc=s.name(sau[0]),
                         gui=m.cau_chen(s.bang, i, kc, cho_c),
                         lui=[{"diem": s.name(j), "tu": s.khung["gio"][j], "den": kc["gio"][j]} for j in sau],
                         **({"khu": True} if nk or cho_c[0] in (kc.get("khu_them") or ()) else {}),
                         **({"han_che": True} if s.ts.han_che else {}),
                         **({"day": True} if nd or cho_c[0] in (kc.get("day_them") or ()) else {}),
                         **({"chua_chon": True} if s.ts.kieu_chua_chon else {}))
                return
            k = kc
    the_cho = None
    if k is None and s.opts.them_khong_the:
        s.kq["khong_doi"].append(pl.build_blocked_add_entry(
            s.bang, s.luu, s.ts, s.khung, vt, s.loai, i, ngay, h.buoi, loi, ma_cho,
            s.opts.them_day, s.opts.them_han_che, s.opts.them_khu, s.opts.them_hoi_truoc))
        return
    if k is None:
        k, the_cho = pl.find_fallback_replace_add(s.bang, s.luu, s.ts, s.khung, vt, s.loai, i, ngay, h.buoi)
    if k is None:
        s.reject(s.name(i), "khong_hop_luat")
        return
    _commit_place_change(s, h, k, vt, i, the_cho, None)


def _apply_move_place(s: m.EditState, h: m.HanhDong, vt: dict, i: str, ngay: int | None) -> None:
    doi_cho, k, loi, kia_doi, cho_doi = i in vt, None, [], None, None
    noi_nhip_doi = s.noi_nhip() and not s.ts.han_che
    for cho in pl.cho_thu(s.bang, s.khung, i, ngay, h.buoi):
        k, loi, kia = pl.thu_cho(s.bang, s.luu, s.ts, vt, s.loai, i, cho, doi_cho, noi_nhip=noi_nhip_doi)
        if k is not None:
            kia_doi, cho_doi = kia, cho
            break
    if (k is not None and kia_doi is not None and s.opts.them_hoi_truoc
            and kia_doi not in s.opts.dong_y_doi_cho and kia_doi not in s.tu_doi
            and m.cau_doi_cho(s.bang, i, cho_doi, kia_doi) not in s.opts.chen_da_hoi):
        s.reject(s.name(i), "doi_cho_hoi", hoi_truoc=True, id=i, dich=list(cho_doi),
                 kia=s.name(kia_doi), cho_cu=list(vt[i]), gui=m.cau_doi_cho(s.bang, i, cho_doi, kia_doi))
        return
    if k is None and doi_cho:
        s.reject(s.name(i), "khong_hop_luat", dich=[ngay, h.buoi],
                 goi_y=pl.goi_y_doi(s.bang, s.luu, s.ts, s.khung, vt, s.loai, i, noi_nhip=noi_nhip_doi),
                 ly_do=m.loai_ly_do(loi), **({"nut_doi": True} if s.opts.them_hoi_truoc else {}))
        return
    if k is None:
        s.reject(s.name(i), "khong_hop_luat")
        return
    _commit_place_change(s, h, k, vt, i, None, kia_doi)


def _reject_ambiguous_replace_target(
    s: m.EditState, h: m.HanhDong, i: str, mo_ho: list[str], co: set[str], empty_ma: str,
) -> None:
    if not (ung := [j for j in mo_ho if j not in co]):
        extra = ({"ngay": h.ngay if h.ngay in m.ngay_toi(s.khung)[i] else m.ngay_toi(s.khung)[i][0]}
                 if empty_ma == "toi_dang_o" else {})
        diem = s.name(mo_ho[0]) if len(mo_ho) == 1 else h.ten_moi
        s.reject(diem, empty_ma, **extra)
        return
    khoa_mh = ("thay_diem_moi", i, tuple(ung[: m.MAX_CHO_HOI]))
    if khoa_mh in s.da_hoi_mo_ho:
        return
    s.da_hoi_mo_ho.add(khoa_mh)
    s.reject(
        h.ten_moi, "ten_mo_ho", hoi_truoc=True, ung_vien=ung[: m.MAX_CHO_HOI],
        con=max(0, len(ung) - m.MAX_CHO_HOI), da_co=[s.name(j) for j in mo_ho if j in co],
        lenh={**h.model_dump(exclude_none=True), "ten_cu": s.name(i)},
    )


def _replace_evening_place(s: m.EditState, h: m.HanhDong, vt: dict, i: str) -> None:
    if not s.opts.toi_goi_ten:
        toi_ma = ("toi_chua_thay_hoi" if s.opts.bo_toi_hoi_lai
                  else "toi_chua_thay_trong" if s.opts.bo_toi_de_trong else "toi_chua_thay")
        s.reject(s.name(i), toi_ma)
        return
    o_ngay = m.ngay_toi(s.khung)[i]
    if h.buoi in ("sang", "chieu") or (h.ngay is not None and h.ngay not in o_ngay) or (
        h.ngay is None and len(o_ngay) > 1
    ):
        _reject_slot_mismatch(s, h, vt, i, [(n, "toi") for n in o_ngay], loai_lenh="thay_diem")
        return
    n = h.ngay if h.ngay is not None else o_ngay[0]
    if not _is_generic_other_evening(h.ten_moi):
        j_toi, mo_ho_moi = p.tim_diem(s.bang, "them_diem", h.ten_moi, {*vt, *m.ngay_toi(s.khung)})
        if mo_ho_moi and s.opts.them_hoi_truoc:
            _reject_ambiguous_replace_target(s, h, i, mo_ho_moi, {i}, "toi_dang_o")
            return
        if j_toi is None:
            _reject_missing(s, h.ten_moi)
            return
        if "toi" not in s.bang.theo_id[j_toi]["buoi"]:
            s.reject(s.name(j_toi), "toi_ten_ban_ngay" if s.opts.toi_goi_ten else "ban_ngay_khong_toi")
            return
        if j_toi == i:
            s.reject(s.name(j_toi), "toi_dang_o", ngay=n)
            return
        _pin_evening(s, vt, j_toi, n, "thay_diem", i, None)
        return
    if s.opts.bo_toi_hoi_lai:
        if _wants_coffee(s.opts.cau, h.ten_moi):
            if picked := _pick_coffee_evening(s, vt, i, o_ngay, n):
                dat, cand = picked
                xep_toi = pl.toi_xep_lai(s.khung, dat[0])
                s.khung, s.ts, s.loai = dat
                s.kq["da_ap"].append({
                    "loai": "thay_diem", "diem": i, "moi": cand, "toi_ngay": n,
                    **({"toi_xep_lai": xep_toi} if xep_toi else {}),
                })
                return
        ghim = {
            **dict(s.ts.toi_chon),
            **{ng["ngay"]: ng["buoi"]["toi"][0] for ng in s.khung["ngay"] if ng["buoi"]["toi"]},
        }
        ts_moi = v2.ThamSoV2(**{
            **s.ts.__dict__, "toi_chon": tuple(sorted((ng_i, j) for ng_i, j in ghim.items() if ng_i != n)),
        })
        loai_moi = s.loai if len(o_ngay) > 1 else s.loai + [i]
        k = pl.thu_giu(s.bang, s.luu, ts_moi, dict(vt), loai_moi)
        moi_n = (
            next((ng["buoi"]["toi"][0] for ng in k["ngay"] if ng["ngay"] == n and ng["buoi"]["toi"]), None)
            if k is not None else None
        )
        if k is not None and moi_n is not None and moi_n != i and moi_n not in m.ngay_toi(s.khung):
            ts_sau = v2.ThamSoV2(**{
                **ts_moi.__dict__, "toi_chon": tuple(sorted({**dict(ts_moi.toi_chon), n: moi_n}.items())),
            })
            xep_toi = pl.toi_xep_lai(s.khung, k)
            s.khung, s.loai, s.ts = k, loai_moi, ts_sau
            s.kq["da_ap"].append({
                "loai": "thay_diem", "diem": i, "moi": moi_n, "toi_ngay": n,
                **({"toi_xep_lai": xep_toi} if xep_toi else {}),
            })
            return
        s.reject(s.name(i), "toi_chua_thay_trong")
        return
    s.reject(s.name(i), "toi_chua_thay_trong" if s.opts.bo_toi_de_trong else "toi_chua_thay")


def _check_replace_target_allowed(s: m.EditState, vt: dict, i: str, j: str) -> bool:
    if j not in vt:
        return True
    if j == i or vt[j] == vt[i]:
        s.reject(s.name(j), "da_co_trong_lich")
        return False
    if vt[i][1] not in s.bang.theo_id[j]["buoi"]:
        s.reject(s.name(j), "khong_buoi_hop_le")
        return False
    return True


def _apply_replace_place(s: m.EditState, h: m.HanhDong, vt: dict, i: str | None) -> dict | None:
    if i is not None and i not in vt and i in m.ngay_toi(s.khung):
        _replace_evening_place(s, h, vt, i)
        return None
    if i is None:
        _reject_missing(s, h.ten)
        return
    if i not in vt:
        s.reject(s.name(i), "khong_co_trong_lich")
        return None
    if (h.ngay is not None and h.ngay != vt[i][0]) or (h.buoi is not None and h.buoi != vt[i][1]):
        _reject_slot_mismatch(s, h, vt, i, [vt[i]], loai_lenh="thay_diem")
        return None
    if h.ten_moi is None:
        if s.kq["da_ap"]:
            luu_hien = {
                **s.luu, "khung": copy.deepcopy(s.khung), "loai": list(s.loai),
                "tham_so": copy.deepcopy(s.khung["tham_so"]),
            }
            _sync_day_marks(luu_hien, s.khung)
        else:
            luu_hien = s.luu
        if not (lua_chon := pl.lua_chon_thay(s.bang, luu_hien, s.ts, s.khung, s.loai, i)):
            s.reject(s.name(i), "het_diem_thay")
            return None
        return btn.build_replace_card(s.bang, luu_hien, s.kq, i, lua_chon)
    j, mo_ho_moi = p.tim_diem(s.bang, "them_diem", h.ten_moi, vt)
    if mo_ho_moi and s.opts.them_hoi_truoc:
        _reject_ambiguous_replace_target(s, h, i, mo_ho_moi, set(vt), "da_co_trong_lich")
        return None
    if j is None:
        _reject_missing(s, h.ten_moi)
        return
    if not _check_replace_target_allowed(s, vt, i, j):
        return None
    giu_thay, loai_thay = {**{x: v for x, v in vt.items() if x != i}, j: vt[i]}, [x for x in s.loai if x != j] + [i]
    k = pl.thu_giu(s.bang, s.luu, s.ts, giu_thay, loai_thay, can=j)
    if k is None and vt[i][1] in s.bang.theo_id[j]["buoi"]:
        k = _try_gentle_replace(s, giu_thay, loai_thay, j, vt[i][0])
    if k is None and s.opts.cau and _VAN_THAY.search(s.opts.cau) and vt[i][1] in s.bang.theo_id[j]["buoi"]:
        k = _try_force_replace(s, giu_thay, loai_thay, j, vt[i][0])
    if k is None and s.opts.them_khong_the and vt[i][1] in s.bang.theo_id[j]["buoi"]:
        ma = v2.kiem_khung_v2(s.bang, pl.xep(s.bang, s.luu, s.ts, giu_thay, loai_thay))
        raw_c = pl.cach_them(s.bang, s.luu, s.ts, s.khung, vt, s.loai, j, None, None)
        khoa = p.ngay_giu_nguyen(s.opts.cau, s.ts.so_ngay)
        all_c = [g for g in raw_c if g["ngay"] not in khoa] if khoa else raw_c
        van_thay_ok = _try_force_replace(s, giu_thay, loai_thay, j, vt[i][0]) is not None
        bo_bot_id = _find_same_session_drop(s, vt, i, j)
        s.reject(s.name(j), "thay_bi_chan", cu=s.name(i), cu_id=i, moi_id=j, dich=list(vt[i]),
                 ly_do=m.loai_ly_do(ma), cach=pl.hai_cach(s.bang, s.ts, all_c, vt[i][0]),
                 van_thay=van_thay_ok, bo_bot=bo_bot_id,
                 **({"khoa_ngay": True} if raw_c and not all_c else {}))
        return None
    if k is None:
        s.reject(s.name(j), "khong_buoi_hop_le" if vt[i][1] not in s.bang.theo_id[j]["buoi"] else "khong_hop_luat")
        return None
    xep_toi = pl.toi_xep_lai(s.khung, k)
    s.khung, s.loai = k, loai_thay
    ng_j = m.vi_tri(k)[j][0]
    da_khu = ng_j in _active_marks(s.luu, "khu_them")
    khu_marks = k.get("khu_them") or ()
    khu_key = "khu_van" if da_khu else "khu"
    khu_val = {khu_key: m.chang_khu(s.bang, k, ng_j)} if ng_j in khu_marks else {}
    ng_obj = next(x for x in k["ngay"] if x["ngay"] == ng_j)
    vuot = ng_j in (k.get("day_them") or ()) and v2.ngay_vuot_nhip(s.bang, k["tham_so"], ng_obj, ng_j in khu_marks)
    day_val = {"day": m.tin_day(k, ng_j, s.bang)} if vuot else {}
    xep_k = {"toi_xep_lai": xep_toi} if xep_toi else {}
    s.kq["da_ap"].append({"loai": "thay_diem", "diem": i, "moi": j, **xep_k, **day_val, **khu_val})
    return None


def _dispatch_add_or_move(s: m.EditState, h: m.HanhDong, vt: dict, i: str | None) -> None:
    if i is None:
        _reject_missing(s, h.ten)
        return
    if h.loai == "them_diem" and i in vt and h.buoi != "toi":
        if h.buoi is not None and h.buoi not in s.bang.theo_id[i]["buoi"]:
            s.reject(s.name(i), "khong_buoi_hop_le")
            return
        if h.ngay is not None and h.buoi is not None and vt[i] != (h.ngay, h.buoi):
            so_ngay = len(s.khung["ngay"])
            can_move = (
                1 <= h.ngay <= so_ngay
                and pl.thu_cho(
                    s.bang, s.luu, s.ts, vt, s.loai, i, (h.ngay, h.buoi), True,
                    noi_nhip=s.noi_nhip() and not s.ts.han_che,
                )[0] is not None
            )
            ten_i = s.name(i)
            s.reject(
                ten_i,
                "da_co_trong_lich",
                cho_cu=list(vt[i]),
                dich=[h.ngay, h.buoi],
                id=i,
                ngay_di=s.luu.get("ngay_di"),
                co_the_doi=can_move,
                **({"gui_doi": f"dời {ten_i} sang buổi {m.NHAN_BUOI[h.buoi]} ngày {h.ngay}"} if can_move else {}),
            )
            return
        s.reject(s.name(i), "da_co_trong_lich", cho_cu=list(vt[i]), id=i, ngay_di=s.luu.get("ngay_di"))
        return
    if h.loai == "doi_buoi" and h.buoi is None:
        s.reject(s.name(i), "thieu_cho")
        return
    if h.loai == "doi_buoi" and i not in vt and i not in m.ngay_toi(s.khung):
        if h.buoi == "toi" and "toi" not in s.bang.theo_id[i]["buoi"]:
            s.reject(s.name(i), "ban_ngay_khong_toi")
            return
        s.reject(s.name(i), "khong_co_trong_lich")
        return
    ngay = h.ngay if h.ngay is not None else (vt[i][0] if h.loai == "doi_buoi" and i in vt else None)
    if h.buoi == "toi" or (h.loai == "them_diem" and h.buoi is None and set(s.bang.theo_id[i]["buoi"]) == {"toi"}):
        _apply_evening_request(s, h, vt, i, ngay)
        return
    if h.buoi is not None and h.buoi not in s.bang.theo_id[i]["buoi"]:
        s.reject(s.name(i), "khong_buoi_hop_le")
        return
    (_apply_add_place if h.loai == "them_diem" else _apply_move_place)(s, h, vt, i, ngay)


def _precheck_replace_card(
    bang: v2.BangV2, luu: dict, ts: v2.ThamSoV2, loai: list[str], hanh_dong: list[m.HanhDong], kq: dict,
) -> dict | None:
    khung = luu["khung"]
    for h in hanh_dong:
        i = p.tim_diem(bang, h.loai, h.ten, {*m.vi_tri(khung), *m.ngay_toi(khung)})[0]
        if h.loai == "thay_diem" and h.ten_moi is None and i is not None and i in m.vi_tri(khung):
            if lua_chon := pl.lua_chon_thay(bang, luu, ts, khung, loai, i):
                return btn.build_replace_card(bang, luu, kq, i, lua_chon, [x.loai for x in hanh_dong if x is not h])
            break
    return None


def _resolve_sua_chon(sua_chon: dict, cau: str | None) -> tuple[list[m.HanhDong], str | None]:
    vt_chon = sua_chon.get("van_thay")
    if vt_chon is True:
        return [m.HanhDong(loai="thay_diem", ten=sua_chon["cu"], ten_moi=sua_chon["moi"])], cau or "vẫn thay"
    if isinstance(vt_chon, dict):
        return [m.HanhDong(loai="thay_diem", ten=vt_chon["cu"], ten_moi=vt_chon["moi"])], cau or "vẫn thay"
    if sua_chon["moi"] == "bo":
        return [m.HanhDong(loai="bo_diem", ten=sua_chon["cu"])], cau
    return [m.HanhDong(loai="thay_diem", ten=sua_chon["cu"], ten_moi=sua_chon["moi"])], cau


def ap(
    bang: v2.BangV2, luu: dict, hanh_dong: list[m.HanhDong], sua_chon: dict | None = None,
    luu_tru: dict | None = None, ngay_moi: dict | None = None, them_khong_the: bool = False,
    them_day: bool = False, them_khu: bool = False, them_han_che: bool = False,
    bo_toi_de_trong: bool = False, bo_toi_hoi_lai: bool = False, toi_goi_ten: bool = False,
    them_hoi_truoc: bool = False, tu_xep: bool = False, dong_y_doi_toi: bool = False,
    dong_y_chen: bool = False, chen_da_hoi: tuple = (), dong_y_doi_cho=frozenset(),
    cau: str | None = None,
) -> dict:
    """Apply up to `MAX_AP` schedule edit actions on a deep copy of `luu`."""
    luu = copy.deepcopy(luu)
    khung, loai = luu["khung"], list(luu["loai"])
    ts = m.ts_from_dict(khung["tham_so"])
    kq = {"da_ap": [], "khong_doi": [], "chua_lam": [], "doi_truong": [], "the": None, "ngay_di": None, "xep_lai": None}
    if sua_chon is not None:
        hanh_dong, cau = _resolve_sua_chon(sua_chon, cau)
    hanh_dong = m.hang_o_sau_cung(list(hanh_dong)[: m.MAX_HANH_DONG])
    if sua_chon is None and (early := _precheck_replace_card(bang, luu, ts, loai, hanh_dong, kq)) is not None:
        return early
    kq["chua_lam"] = [h.loai for h in hanh_dong[m.MAX_AP :]]
    opts = m.EditOptions(
        luu_tru, ngay_moi, them_khong_the, them_day, them_khu, them_han_che, bo_toi_de_trong,
        bo_toi_hoi_lai, toi_goi_ten, them_hoi_truoc, tu_xep, dong_y_doi_toi, dong_y_chen, chen_da_hoi,
        dong_y_doi_cho, cau)
    slots0 = {*m.vi_tri(khung), *m.ngay_toi(khung)}
    tu_doi = {j for h in hanh_dong[: m.MAX_AP] if h.loai == "doi_buoi"
              for j in [p.tim_diem(bang, h.loai, h.ten, slots0)[0]] if j}
    s = m.EditState(bang=bang, luu=luu, khung=khung, loai=loai, ts=ts, kq=kq, opts=opts, tu_doi=tu_doi)
    for h in hanh_dong[: m.MAX_AP]:
        prev_ap = len(s.kq["da_ap"])
        vt = m.vi_tri(s.khung)
        i, mo_ho = p.tim_diem(bang, h.loai, h.ten, {*vt, *m.ngay_toi(s.khung)})
        if mo_ho and them_hoi_truoc and h.loai in ("bo_diem", "them_diem", "thay_diem", "doi_buoi"):
            _handle_ambiguous_name(s, h, vt, mo_ho)
        elif h.loai in ("doi_so_ngay", "doi_tham_so"):
            _apply_trip_params(s, h, vt)
        elif h.loai == "doi_ngay_di":
            _apply_departure_date(s, vt)
        elif h.loai == "doi_hang_o":
            _apply_lodging_tier(s, h)
        elif h.loai == "bo_diem":
            _apply_drop_place(s, h, vt, i)
        elif h.loai in ("them_diem", "doi_buoi"):
            _dispatch_add_or_move(s, h, vt, i)
        elif h.loai == "thay_diem" and (early_card := _apply_replace_place(s, h, vt, i)) is not None:
            return early_card
        if len(s.kq["da_ap"]) > prev_ap:
            _sync_day_marks(s.luu, s.khung, keep_empty=True)
    vt_cu, vt_moi = m.vi_tri(s.luu["khung"]), m.vi_tri(s.khung)
    van_cu = [a for a in s.kq["da_ap"]
              if a["loai"] == "doi_buoi" and a["diem"] in vt_moi and vt_cu.get(a["diem"]) == vt_moi[a["diem"]]]
    for a in van_cu:
        s.kq["da_ap"].remove(a)
        s.reject(s.name(a["diem"]), "van_cho_cu")
    if not s.kq["da_ap"]:
        s.khung = copy.deepcopy(s.luu["khung"])
    s.luu.pop("buoi_trong", None)
    _sync_day_marks(s.luu, s.khung)
    s.luu.update(tham_so=copy.deepcopy(s.khung["tham_so"]), khung=copy.deepcopy(s.khung), loai=s.loai)
    return {**s.kq, "khung": s.khung, "luu": s.luu}


def bo_buoi_nghi(bang: v2.BangV2, luu: dict, ngay: int, buoi: str) -> dict:
    """Bỏ toàn bộ điểm tham quan trong `(ngay, buoi)` và giữ trống buổi nghỉ (`buoi_trong`/`toi_trong`)."""
    luu_moi = copy.deepcopy(luu)
    khung = luu_moi["khung"]
    loai = list(luu_moi["loai"])
    ts = m.ts_from_dict(khung["tham_so"])
    ng_obj = next((ng for ng in khung["ngay"] if ng["ngay"] == ngay), None)
    ds = list(ng_obj["buoi"][buoi]) if ng_obj is not None else []
    if buoi == "toi":
        if ds:
            return ap(
                bang,
                luu_moi,
                [m.HanhDongToiHoiBo(loai="bo_diem", ten=ds[0], ngay=ngay, cach_toi="de_trong")],
                bo_toi_hoi_lai=True,
                bo_toi_de_trong=True,
            )
        return {
            "da_ap": [],
            "khong_doi": [{"diem": f"buổi tối ngày {ngay} trống", "ma_luat": "tham_so_dang_dung"}],
            "chua_lam": [],
            "doi_truong": [],
            "the": None,
            "ngay_di": None,
            "xep_lai": None,
            "khung": khung,
            "luu": luu_moi,
        }
    if not ds:
        return {
            "da_ap": [],
            "khong_doi": [{"diem": f"buổi {m.NHAN_BUOI[buoi]} ngày {ngay} trống", "ma_luat": "tham_so_dang_dung"}],
            "chua_lam": [],
            "doi_truong": [],
            "the": None,
            "ngay_di": None,
            "xep_lai": None,
            "khung": khung,
            "luu": luu_moi,
        }
    vt = m.vi_tri(khung)
    giu_con = {j: v for j, v in vt.items() if j not in ds}
    cuoi = not any(v[0] == ngay and v[1] != buoi for v in giu_con.values())
    da_co = [list(x) for x in (*(luu_moi.get("buoi_trong") or ()), *(khung.get("buoi_trong") or ()))]
    extra = [[ngay, b] for b in v2.BUOI_NGAY if b != buoi] if cuoi else []
    dau = [x for x in ([[ngay, buoi]] + extra) if x not in da_co]
    luu_moi["buoi_trong"] = [*(luu_moi.get("buoi_trong") or ()), *dau]
    nghi = khung.get("toi_nghi") or {}
    is_xa = cuoi and nghi.get(ngay, nghi.get(str(ngay))) == "xa"
    ts_bo = v2.ThamSoV2(**{**ts.__dict__, "toi_trong": tuple(sorted({*ts.toi_trong, ngay}))}) if is_xa else ts
    loai_moi = loai + [j for j in ds if j not in loai]
    k2 = pl.thu_giu(bang, luu_moi, ts_bo, giu_con, loai_moi)
    luu_moi.pop("buoi_trong", None)
    if k2 is None:
        return {
            "da_ap": [],
            "khong_doi": [{"diem": m.ten_cua_diem(bang, ds[0]), "ma_luat": "khong_hop_luat"}],
            "chua_lam": [],
            "doi_truong": [],
            "the": None,
            "ngay_di": None,
            "xep_lai": None,
            "khung": copy.deepcopy(luu["khung"]),
            "luu": copy.deepcopy(luu),
        }
    xep_toi = pl.toi_xep_lai(khung, k2)
    da_ap = [
        {
            "loai": "bo_diem",
            "diem": j,
            **(
                {
                    "trong": [ngay, buoi],
                    **({"ngay_trong": ngay} if cuoi else {}),
                    **({"toi_xep_lai": xep_toi} if xep_toi else {}),
                }
                if idx == len(ds) - 1
                else {}
            ),
        }
        for idx, j in enumerate(ds)
    ]
    luu_moi.update(tham_so=copy.deepcopy(k2["tham_so"]), khung=copy.deepcopy(k2), loai=loai_moi)
    return {
        "da_ap": da_ap,
        "khong_doi": [],
        "chua_lam": [],
        "doi_truong": [],
        "the": None,
        "ngay_di": None,
        "xep_lai": None,
        "khung": k2,
        "luu": luu_moi,
    }
