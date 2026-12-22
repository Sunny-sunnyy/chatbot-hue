"""Schedule re-planning, slot search, validation, and day-swap execution helpers."""

import collections
import copy
import datetime as dt

from llm import itinerary_v2 as v2
from llm.clarify_form import NGAY_DI_TOI_DA
from llm.date_number_parser import ngay_tu_cau
from llm.schedule_edit import models as m


def luu_tu_lich(khung: dict, ngay_di: str | None, mua: dict | None) -> dict:
    """Create a deep-copied saved itinerary state after a successful turn."""
    return {
        "tham_so": copy.deepcopy(khung["tham_so"]), "ngay_di": ngay_di,
        "mua": {(k.isoformat() if isinstance(k, dt.date) else k): v for k, v in (mua or {}).items()},
        "khung": copy.deepcopy(khung), "loai": [],
    }


def _apply_dense_day_hours(bang, ts: v2.ThamSoV2, k: dict, giu: dict | None, day: list[int], khu: list[int]) -> None:
    k["day_them"] = day
    if khu:
        k["khu_them"] = khu
    giu_ids, theo_id = set(giu or ()), bang.theo_id
    ket_chieu = v2.HAN_CHE_KET_CHIEU if ts.han_che else v2.GIO_KET_CHIEU_DAY
    for ng in k["ngay"]:
        if ng["ngay"] not in day:
            continue
        is_khu = ng["ngay"] in khu
        g = v2.gio_ngay_day(bang, k["tham_so"], ng, is_khu)
        hong = {
            j for b in v2.BUOI_NGAY for j in ng["buoi"][b]
            if j not in giu_ids and (v2.dat_gio(theo_id[j], g[j][0]) != g[j] or (b == "chieu" and g[j][1] > ket_chieu))
        }
        if hong:
            for b in v2.BUOI_NGAY:
                ng["buoi"][b] = [j for j in ng["buoi"][b] if j not in hong]
            for f in ("ngoai_so_thich", "hop_so_thich"):
                k[f] = [j for j in k[f] if j not in hong]
            for j in hong:
                k["gio"].pop(j, None)
            g = v2.gio_ngay_day(bang, k["tham_so"], ng, is_khu)
        k["gio"].update({j: v2.in_gio(*x) for j, x in g.items()})


def _collect_day_marks(luu: dict, so_ngay: int, key: str, extra: int | None) -> set[int]:
    base = luu[key] if key in luu else luu["khung"].get(key)
    vals = (*(base or ()), *(() if extra is None else (extra,)))
    return {d for d in vals if d <= so_ngay}


def xep(
    bang,
    luu: dict,
    ts: v2.ThamSoV2,
    giu: dict | None,
    loai,
    day_moi: int | None = None,
    khu_moi: int | None = None,
    extra_trong: set[tuple[int, str]] | None = None,
    giu_buoi_trong_cu: bool = True,
) -> dict:
    """Run `xep_v2` preserving `buoi_trong`, `day_them`, and `khu_them` flags across edits."""
    ngay = dt.date.fromisoformat(luu["ngay_di"]) if luu["ngay_di"] else None
    mua = {dt.date.fromisoformat(k): v for k, v in luu["mua"].items()} or None
    raw_trong = (*(luu.get("buoi_trong") or ()), *(luu["khung"].get("buoi_trong") or ()))
    trong_ghi = {(d, b) for d, b in raw_trong if d <= ts.so_ngay} if giu is not None else set()
    if extra_trong:
        trong_ghi |= {(d, b) for d, b in extra_trong if d <= ts.so_ngay}
    trong = set(trong_ghi)
    if giu is not None and giu_buoi_trong_cu:
        trong_san = {
            (ng["ngay"], b)
            for ng in luu["khung"]["ngay"]
            for b in v2.BUOI_NGAY
            if ng["ngay"] <= ts.so_ngay and not ng["buoi"][b]
        }
        trong |= trong_san - set(giu.values())
    kw = {"trong": frozenset(trong)} if trong else {}
    k = v2.xep_v2(bang, ts, ngay_bat_dau=ngay, mua=mua, giu=giu, loai=frozenset(loai), **kw)
    if con_trong := sorted(
        [d, b] for d, b in trong_ghi if not next(x for x in k["ngay"] if x["ngay"] == d)["buoi"][b]
    ):
        k["buoi_trong"] = con_trong
    ngay_cua = {x["ngay"]: x for x in k["ngay"]}
    ung = _collect_day_marks(luu, ts.so_ngay, "day_them", day_moi)
    ung_khu = _collect_day_marks(luu, ts.so_ngay, "khu_them", khu_moi) if v2.PHUT_KHU is not None else set()
    if ts.han_che:
        cu = luu["khung"]["tham_so"]
        was_hc = cu["tre_em"] >= 1 or cu["lon_tuoi"]
        # Đổi từ đoàn thường sang hạn chế thì gỡ dấu cũ; đoàn hạn chế chỉ nhận `khu_moi` qua "vẫn thay".
        ung = {d for d in (ung if was_hc else (() if day_moi is None else (day_moi,))) if d <= ts.so_ngay}
        ung_khu = {d for d in (ung_khu if was_hc else (() if khu_moi is None else (khu_moi,))) if d <= ts.so_ngay}
    khu = sorted(d for d in ung_khu if v2.ngay_vuot_khu(bang, ngay_cua[d]))
    if day := sorted(d for d in ung | set(khu) if d in khu or v2.ngay_vuot_nhip(bang, k["tham_so"], ngay_cua[d])):
        _apply_dense_day_hours(bang, ts, k, giu, day, khu)
    return k


def dung_luat(bang, khung: dict) -> bool:
    """Return True if `khung` has zero `kiem_khung_v2` rule violations."""
    return not v2.kiem_khung_v2(bang, khung)


def toi_xep_lai(cu: dict, moi: dict) -> list[dict] | None:
    """Return full evening lineup per day if any evening activity shifted days, else None."""
    toi_cu = m.ngay_toi(cu)
    if not any(j in toi_cu and ng["ngay"] not in toi_cu[j] for ng in moi["ngay"] for j in ng["buoi"]["toi"]):
        return None
    da_co = {j for ng in cu["ngay"] for b in v2.BUOI for j in ng["buoi"][b]}
    return [
        {"ngay": ng["ngay"], "diem": list(ng["buoi"]["toi"]),
         "moi_them": [j for j in ng["buoi"]["toi"] if j not in da_co]}
        for ng in moi["ngay"]
    ]


def cho_thu(bang, khung: dict, id_: str, ngay: int | None, buoi: str | None) -> list[tuple[int, str]]:
    """List candidate `(day, session)` slots compatible with `id_`, empty slots first."""
    d = bang.theo_id[id_]
    cho = [
        (ng["ngay"], b) for ng in khung["ngay"] for b in v2.BUOI_NGAY
        if (ngay is None or ng["ngay"] == ngay) and (buoi is None or b == buoi) and b in d["buoi"]
    ]
    return sorted(cho, key=lambda c: bool(next(ng for ng in khung["ngay"] if ng["ngay"] == c[0])["buoi"][c[1]]))


def goi_y_doi(bang, luu: dict, ts, khung: dict, vt: dict, loai, i: str, *, noi_nhip: bool = False) -> list[dict]:
    """Find valid alternative slots that place `i` can move to."""
    goi_y = []
    for cho in sorted(cho_thu(bang, khung, i, None, None), key=lambda c: (c[0], v2.BUOI_NGAY.index(c[1]))):
        if cho == vt[i]:
            continue
        res = thu_cho(bang, luu, ts, vt, loai, i, cho, True, noi_nhip=noi_nhip)
        if res[0] is not None:
            goi_y.append({"ngay": cho[0], "buoi": cho[1], "doi_voi": res[2]})
    return goi_y


def _try_insert_slot(
    bang, luu: dict, ts, vt: dict, loai, i: str, cho: tuple[int, str], day: bool, khu: bool,
) -> dict | None:
    for nd, nk in ((False, False), (True, False), (True, True)):
        if (nd and not day) or (nk and not khu):
            continue
        dm, km = (cho[0] if nd else None), (cho[0] if nk else None)
        if (kc := thu_cho(bang, luu, ts, vt, loai, i, cho, False, day_moi=dm, khu_moi=km, chen=True)[0]) is not None:
            sau = m.sau_diem_chen(kc, i, cho)[0]
            return {
                "ngay": cho[0], "buoi": cho[1], "thay": None, "chen": True,
                "truoc": m.ten_cua_diem(bang, sau), "den": kc["gio"][sau], "gui": m.cau_chen(bang, i, kc, cho),
                **({"day": True} if nd or cho[0] in (kc.get("day_them") or ()) else {}),
                **({"khu": True} if nk or cho[0] in (kc.get("khu_them") or ()) else {}),
            }
    return None


def cach_them(
    bang, luu: dict, ts, khung: dict, vt: dict, loai, i: str,
    ngay: int | None, buoi: str | None, day: bool = False, khu: bool = False, chen: bool = False,
) -> list[dict]:
    """Enumerate valid ways to add `i` (direct, dense/cross-zone, insert-before, or replace)."""
    st, ra = set(ts.so_thich), []
    for cho in sorted(cho_thu(bang, khung, i, ngay, buoi), key=lambda c: (c[0], v2.BUOI_NGAY.index(c[1]))):
        if (k1 := thu_cho(bang, luu, ts, vt, loai, i, cho, False)[0]) is not None:
            day_k = {"day": True} if cho[0] in (k1.get("day_them") or ()) else {}
            khu_k = {"khu": True} if cho[0] in (k1.get("khu_them") or ()) else {}
            ra.append({"ngay": cho[0], "buoi": cho[1], "thay": None, **day_k, **khu_k})
            continue
        if day and (k2 := thu_cho(bang, luu, ts, vt, loai, i, cho, False, day_moi=cho[0])[0]) is not None:
            khu_k = {"khu": True} if cho[0] in (k2.get("khu_them") or ()) else {}
            ra.append({"ngay": cho[0], "buoi": cho[1], "thay": None, "day": True, **khu_k})
            continue
        if khu and thu_cho(bang, luu, ts, vt, loai, i, cho, False, day_moi=cho[0], khu_moi=cho[0])[0] is not None:
            ra.append({"ngay": cho[0], "buoi": cho[1], "thay": None, "day": True, "khu": True})
            continue
        if chen and (o_chen := _try_insert_slot(bang, luu, ts, vt, loai, i, cho, day, khu)) is not None:
            ra.append(o_chen)
            continue
        cands = sorted(
            (j for j, v in vt.items() if v == cho and j != i),
            key=lambda j: bool(st & set(bang.theo_id[j]["loai"])),
        )
        for z in cands:
            giu_z = {**{x: v for x, v in vt.items() if x not in (z, i)}, i: cho}
            loai_z = [x for x in loai if x != i] + [z]
            if thu_giu(bang, luu, ts, giu_z, loai_z, can=i) is not None:
                ra.append({"ngay": cho[0], "buoi": cho[1], "thay": z})
    return ra


def hai_cach(bang, ts, cach: list[dict], ngay: int | None) -> list[dict]:
    """Select top 2 add/replace options prioritizing requested day, direct add, and low-priority targets."""
    st = set(ts.so_thich)

    def khoa(g: dict):
        d = bang.theo_id[g["thay"]] if g["thay"] is not None else None
        return (ngay is not None and g["ngay"] != ngay, d is not None, bool(d and d.get("uu_tien")),
                bool(d and st & set(d["loai"])), g["ngay"], v2.BUOI_NGAY.index(g["buoi"]))

    return sorted(cach, key=khoa)[:2]


def mot_cach_khong_mat(bang, ts, cach: list[dict], ngay: int | None, khung: dict | None = None) -> list[dict]:
    """Return a single non-destructive add option if available, otherwise fall back to `hai_cach`."""
    khong_mat = [g for g in cach if g["thay"] is None]
    if khung is not None:
        rong = {(x["ngay"], b) for x in khung["ngay"] for b in v2.BUOI_NGAY if not x["buoi"][b]}
        khong_mat = [g for g in khong_mat if (g["ngay"], g["buoi"]) in rong] or khong_mat
    return hai_cach(bang, ts, khong_mat, ngay)[:1] if khong_mat else hai_cach(bang, ts, cach, ngay)


def thu_giu(
    bang, luu: dict, ts, giu: dict, loai, can: str | None = None,
    *, day_moi: int | None = None, khu_moi: int | None = None,
    giu_buoi_trong_cu: bool = True,
) -> dict | None:
    """Try `xep` with pinned `giu` and return the frame only if rule-clean and containing `can`."""
    k = xep(
        bang, luu, ts, giu, loai,
        day_moi=day_moi, khu_moi=khu_moi, giu_buoi_trong_cu=giu_buoi_trong_cu,
    )
    return k if dung_luat(bang, k) and (can is None or can in m.vi_tri(k)) else None


def dat_toi(
    bang, luu: dict, ts, khung: dict, vt: dict, loai, m_id: str, d: int,
) -> tuple[tuple | None, str | None, int | None, str | None]:
    """Pin evening activity `m_id` on day `d`, swapping evenings if `m_id` already appears elsewhere."""
    toi = {ng["ngay"]: ng["buoi"]["toi"][0] for ng in khung["ngay"] if ng["buoi"]["toi"]}
    x, d2 = toi.get(d), next((n for n, j in toi.items() if j == m_id and n != d), None)
    ghim = {**dict(ts.toi_chon), **toi, d: m_id}
    if d2 is not None:
        if x is not None:
            ghim[d2] = x
        else:
            ghim.pop(d2)
    ts_moi = v2.ThamSoV2(**{
        **ts.__dict__, "toi_chon": tuple(sorted(ghim.items())),
        "toi_trong": tuple(n for n in ts.toi_trong if n != d),
    })
    loai_moi = [j for j in loai if j != m_id]
    k = thu_giu(bang, luu, ts_moi, dict(vt), loai_moi)
    if k is not None and next(ng["buoi"]["toi"] for ng in k["ngay"] if ng["ngay"] == d) == [m_id]:
        return (k, ts_moi, loai_moi), x, d2, None
    ng = next(ng for ng in khung["ngay"] if ng["ngay"] == d)
    ma = (
        "toi_ten_ban_ngay" if m_id in vt else
        "toi_ten_han_che" if ts.han_che and not bang.toi_nhe else
        "toi_ten_khong_nhe" if ts.han_che and m_id not in bang.toi_nhe and not bang.theo_id[m_id].get("la_quan") else
        "toi_ten_ngay_xa" if any(bang.theo_id[j]["cum"] == v2.CUM_XA for b in v2.BUOI_NGAY for j in ng["buoi"][b]) else
        "toi_ten_theo_thu" if bang.theo_id[m_id].get("ngay_hoat_dong") else "khong_hop_luat"
    )
    return None, x, d2, ma


def thu_cho(
    bang, luu: dict, ts, vt: dict, loai, i: str, cho: tuple[int, str], doi_cho: bool,
    day_moi: int | None = None, khu_moi: int | None = None, chen: bool = False,
    *, noi_nhip: bool = False,
) -> tuple[dict | None, list[str], str | None]:
    """Try placing `i` at `cho`, optionally swapping with a single occupant or inserting before existing items."""
    if (
        ts.han_che
        and khu_moi != cho[0]
        and i not in vt
        and cho[0] in _collect_day_marks(luu, ts.so_ngay, "khu_them", None)
    ):
        cums_d = {bang.theo_id[j]["cum"] for j, (ng_j, _) in vt.items() if ng_j == cho[0]}
        if cums_d and bang.theo_id[i]["cum"] not in cums_d:
            return None, ["qua_2_cum"], None
    giu = {**{j: v for j, v in vt.items() if j != i}, i: cho}
    o_kia = [j for j, v in giu.items() if v == cho and j != i]
    if chen:
        for p in o_kia:
            giu2 = {}
            for j, v in giu.items():
                if j == p:
                    giu2[i] = cho
                if j != i:
                    giu2[j] = v
            extra_trong_chen = (
                {vt[i]}
                if (i in vt and vt[i] != cho and vt[i] not in giu2.values())
                else None
            )
            k2 = xep(bang, luu, ts, giu2, [x for x in loai if x != i], day_moi, khu_moi, extra_trong=extra_trong_chen)
            if not v2.kiem_khung_v2(bang, k2) and i in m.vi_tri(k2):
                return k2, [], None
        return None, [], None
    if doi_cho and len(o_kia) == 1 and i in vt:
        # Hướng C: thử xếp chung không hoán đổi trước (thường, rồi nới nhịp nhẹ nếu được phép)
        # để không làm xáo trộn điểm khác khi vẫn còn chỗ hợp lệ.
        vt_khac = {j: v for j, v in vt.items() if j != i}
        extra_ns = {vt[i]} if (vt[i] != cho and vt[i] not in giu.values()) else None
        khu_cu = _collect_day_marks(luu, ts.so_ngay, "khu_them", None)
        bac_day = (day_moi,) + ((cho[0],) if noi_nhip and not ts.han_che and day_moi is None else ())
        for dm in bac_day:
            k_ns = xep(bang, luu, ts, giu, [x for x in loai if x != i], dm, khu_moi, extra_trong=extra_ns)
            if v2.kiem_khung_v2(bang, k_ns):
                continue
            vt_ns = m.vi_tri(k_ns)
            no_new_khu = (
                dm == day_moi
                or cho[0] in khu_cu
                or cho[0] not in (k_ns.get("khu_them") or ())
            )
            if i in vt_ns and {j: v for j, v in vt_ns.items() if j != i} == vt_khac and no_new_khu:
                return k_ns, [], None
    kia = o_kia[0] if doi_cho and len(o_kia) == 1 else None
    if kia is not None:
        giu[kia] = vt[i]
    extra_trong = (
        {vt[i]}
        if (kia is None and i in vt and vt[i] != cho and vt[i] not in giu.values())
        else None
    )
    k = xep(bang, luu, ts, giu, [x for x in loai if x != i], day_moi, khu_moi, extra_trong=extra_trong)
    loi = v2.kiem_khung_v2(bang, k)
    return (k if not loi and i in m.vi_tri(k) else None), loi, kia


def lua_chon_thay(bang, luu: dict, ts, khung: dict, loai: list[str], cu: str) -> list[str]:
    """Pick up to `MAX_LUA_CHON` valid replacement places for `cu` in the exact same slot."""
    vt = m.vi_tri(khung)
    cho, st, giu0 = vt[cu], set(ts.so_thich), {i: v for i, v in vt.items() if i != cu}
    ung = [d for d in bang.diem if d["id"] not in vt and d["id"] not in loai and d["id"] != cu and cho[1] in d["buoi"]]
    ung.sort(key=lambda d: (d["cum"] != bang.theo_id[cu]["cum"], bool(st) and not (st & set(d["loai"]))))
    out = []
    for d in ung:
        if thu_giu(bang, luu, ts, {**giu0, d["id"]: cho}, loai + [cu], can=d["id"]) is not None:
            out.append(d["id"])
        if len(out) == m.MAX_LUA_CHON:
            break
    return out


def ngay_di_moi(cau: str, hom_nay: dt.date) -> dict:
    """Parse departure date from `cau` within `[hom_nay, hom_nay + NGAY_DI_TOI_DA]`."""
    ngay = ngay_tu_cau(cau, hom_nay)
    if isinstance(ngay, str):
        return {"ma": ngay, "diem": None}
    if not hom_nay <= ngay <= hom_nay + dt.timedelta(days=NGAY_DI_TOI_DA):
        return {"ma": "ngay_ngoai_han", "diem": m.dd_mm(ngay, hom_nay)}
    return {"ngay": ngay}


def ly_do_giu_hang(bang: v2.BangV2, luu_tru: dict | None, khung: dict, moi: str | None) -> str | None:
    """Return error key if lodging tier cannot be changed to `moi`, else None."""
    if moi is None:
        return "hang_chua_ro"
    o = v2.o_dau_khung(luu_tru, bang, khung, moi) if luu_tru is not None else None
    if o is None:
        return "khong_muc_o"
    if moi == khung["tham_so"].get("ngan_sach"):
        return "hang_dang_dung"
    if moi == "homestay":
        if any(c.get("xep_hang") != v2.ltl.HANG_HOMESTAY for c in o["co_so"]):
            return "hang_khong_co"
    elif any(v2.ltl.MUC_HANG[c["xep_hang"]] != v2.ltl.MUC_NGAN_SACH[moi] for c in o["co_so"]):
        return "hang_khong_co"
    return None


def find_cross_zone_add(
    bang, luu: dict, ts, khung: dict, vt: dict, loai, i: str, ngay: int | None, buoi: str | None,
) -> tuple[dict | None, list[str], list[list[str]]]:
    """Find best cross-zone add frame minimizing cross-zone legs then travel minutes."""
    ung, ma_cho = [], []
    for cho in cho_thu(bang, khung, i, ngay, buoi):
        k2, loi, _ = thu_cho(bang, luu, ts, vt, loai, i, cho, False, day_moi=cho[0], khu_moi=cho[0])
        ma_cho.append(loi)
        if k2 is not None:
            c = m.chang_khu(bang, k2, cho[0])
            ung.append((len(c["chang"]), sum(x[2] for x in c["chang"]), len(ung), k2))
    return (min(ung, key=lambda u: u[:3])[-1] if ung else None), (ma_cho[-1] if ma_cho else []), ma_cho


def find_fallback_replace_add(
    bang, luu: dict, ts, khung: dict, vt: dict, loai, i: str, ngay: int | None, buoi: str | None,
) -> tuple[dict | None, str | None]:
    """Fallback for legacy mode: replace an existing slot occupant when adding `i` to a full slot."""
    giu0, st = {j: v for j, v in vt.items() if j != i}, set(ts.so_thich)
    for cho in cho_thu(bang, khung, i, ngay, buoi):
        cands = sorted(
            (j for j, v in giu0.items() if v == cho),
            key=lambda j: bool(st & set(bang.theo_id[j]["loai"])),
        )
        for z in cands:
            giu_z = {**{j: v for j, v in giu0.items() if j != z}, i: cho}
            if (k := thu_giu(bang, luu, ts, giu_z, [x for x in loai if x != i], can=i)) is not None:
                return k, z
    return None, None


def mark_empty_session_drop(
    bang, luu: dict, khung: dict, ts: v2.ThamSoV2, vt: dict, loai: list[str], i: str, k: dict | None,
) -> tuple[dict | None, v2.ThamSoV2, dict]:
    """Mark emptied session(s) on `buoi_trong` and preserve far-day `toi_trong` when dropping `i`."""
    giu_con = {j: v for j, v in vt.items() if j != i}
    cuoi = not any(v[0] == vt[i][0] for j, v in vt.items() if j != i)
    da_co = [list(x) for x in (*(luu.get("buoi_trong") or ()), *(khung.get("buoi_trong") or ()))]
    extra = [[vt[i][0], b] for b in v2.BUOI_NGAY if b != vt[i][1]] if cuoi else []
    dau = [x for x in ([list(vt[i])] + extra) if x not in da_co]
    luu["buoi_trong"] = [*(luu.get("buoi_trong") or ()), *dau]
    nghi = khung.get("toi_nghi") or {}
    is_xa = cuoi and nghi.get(vt[i][0], nghi.get(str(vt[i][0]))) == "xa"
    ts_bo = v2.ThamSoV2(**{**ts.__dict__, "toi_trong": tuple(sorted({*ts.toi_trong, vt[i][0]}))}) if is_xa else ts
    k2 = thu_giu(bang, luu, ts_bo, giu_con, loai + [i])
    if k2 is None:
        del luu["buoi_trong"][len(luu["buoi_trong"]) - len(dau) :]
        return None, ts, {}
    lap_cu = next(x for x in k["ngay"] if x["ngay"] == vt[i][0])["buoi"][vt[i][1]] if k is not None else []
    goi_y_k = {"goi_y_thay": lap_cu[0]} if lap_cu else {}
    ng_tr_k = {"ngay_trong": vt[i][0]} if cuoi else {}
    return k2, ts_bo, {"trong": list(vt[i]), **goi_y_k, **ng_tr_k}


def find_insert_before_slot(
    bang, luu: dict, ts, khung: dict, vt: dict, loai, i: str,
    ngay: int | None, buoi: str | None, noi_nhip: bool, noi_khu: bool,
) -> tuple[dict, tuple[int, str], bool, bool] | None:
    """Search for the first valid insert-before slot across normal, dense, and cross-zone tiers."""
    bac = [(False, False)] + ([(True, False)] if noi_nhip else []) + ([(True, True)] if noi_khu else [])
    for nd, nk in bac:
        duoc = []
        for cho in cho_thu(bang, khung, i, ngay, buoi):
            dm, km = (cho[0] if nd else None), (cho[0] if nk else None)
            res = thu_cho(bang, luu, ts, vt, loai, i, cho, False, day_moi=dm, khu_moi=km, chen=True)
            if res[0] is not None:
                duoc.append((res[0], cho))
        if duoc:
            def zone_key(u):
                c = m.chang_khu(bang, u[0], u[1][0])
                return len(c["chang"]), sum(x[2] for x in c["chang"])
            kc, cho_c = min(duoc, key=zone_key) if nk else duoc[0]
            return kc, cho_c, nd, nk
    return None


def build_blocked_add_entry(
    bang, luu: dict, ts, khung: dict, vt: dict, loai, i: str, ngay: int | None, buoi: str | None,
    loi: list[str], ma_cho: list[list[str]], them_day: bool, them_han_che: bool, them_khu: bool, them_hoi_truoc: bool,
) -> dict:
    """Build `them_can_thay` or `them_bi_chan` diagnostic entry when adding `i` fails."""
    noi_nhip = them_day and (not ts.han_che or them_han_che)
    noi_khu = them_khu and them_day and not ts.han_che and v2.PHUT_KHU is not None
    trong = cach_them(bang, luu, ts, khung, vt, loai, i, ngay, buoi, day=noi_nhip, khu=noi_khu)
    need_other = noi_nhip and (ngay is not None or buoi is not None) and not any(g["thay"] is None for g in trong)
    khac = ([g for g in cach_them(bang, luu, ts, khung, vt, loai, i, None, None, day=True, khu=noi_khu)
             if g["thay"] is None] if need_other else [])
    ma = set(loi) if ngay is not None and buoi is not None else set()
    ly_do = m.loai_ly_do_cho(ma, noi_khu) if noi_nhip else m.loai_ly_do(ma)
    counts = collections.Counter(filter(None, (m.loai_ly_do_cho(c, noi_khu) for c in ma_cho)))
    theo_cho = ({
        "ly_do_cho": [x for x, _ in counts.most_common()] if ly_do is None else [],
        **({"han_che": True} if ts.han_che else {}),
        **({"chua_chon": True} if ts.kieu_chua_chon else {}),
    } if noi_nhip else {})
    hoi_k = {"hoi_truoc": True, "id": i} if them_hoi_truoc else {}
    uu_trong, ten = ({"khung": khung} if them_hoi_truoc else {}), m.ten_cua_diem(bang, i)
    if trong:
        cach = (mot_cach_khong_mat(bang, ts, khac + trong, ngay, **uu_trong)
                if them_day else hai_cach(bang, ts, trong, ngay))
        dang_co = [m.ten_cua_diem(bang, j) for j, v in vt.items() if v == (ngay, buoi)]
        return {"diem": ten, "ma_luat": "them_can_thay", "dich": [ngay, buoi],
                **hoi_k, "cach": cach, "ly_do": ly_do, **theo_cho, "dang_co": dang_co}
    if ngay is None and buoi is None:
        cach_bi_chan = []
    elif them_day:
        fallback = khac or cach_them(bang, luu, ts, khung, vt, loai, i, None, None)
        cach_bi_chan = mot_cach_khong_mat(bang, ts, fallback, ngay, **uu_trong)
    else:
        cach_bi_chan = hai_cach(bang, ts, cach_them(bang, luu, ts, khung, vt, loai, i, None, None), ngay)
    muc = {"diem": ten, "ma_luat": "them_bi_chan", "dich": [ngay, buoi],
           "ly_do": ly_do, **theo_cho, **hoi_k, "cach": cach_bi_chan}
    if them_hoi_truoc and not muc["cach"] and (ngay is not None or buoi is not None):
        chen_all = cach_them(bang, luu, ts, khung, vt, loai, i, None, None, day=noi_nhip, khu=noi_khu, chen=True)
        muc["cach"] = hai_cach(bang, ts, [g for g in chen_all if g.get("chen")], ngay)[:1]
    return muc


def doi_cho_ngay(bang: v2.BangV2, luu: dict, a: int, b: int) -> dict:
    """Swap daytime contents of day `a` and day `b` while preserving evening order and checking rules."""
    luu, khung = copy.deepcopy(luu), copy.deepcopy(luu["khung"])
    kq = {"da_ap": [], "khong_doi": [], "chua_lam": [], "doi_truong": [], "the": None, "ngay_di": None, "xep_lai": None}
    doi = {a: b, b: a}
    giu = {j: (doi.get(ngay, ngay), buoi) for j, (ngay, buoi) in m.vi_tri(khung).items()}
    if khung.get("day_them"):
        luu["day_them"] = sorted({doi.get(d, d) for d in khung["day_them"]})
        if khung.get("khu_them"):
            luu["khu_them"] = sorted({doi.get(d, d) for d in khung["khu_them"]})
    if khung.get("buoi_trong"):
        luu["buoi_trong"] = [[doi.get(d, d), s] for d, s in khung["buoi_trong"]]
    k = xep(bang, luu, m.ts_from_dict(khung["tham_so"]), giu, list(luu["loai"]))
    ma, vt_moi = set(v2.kiem_khung_v2(bang, k)), m.vi_tri(k)
    if ma or any(vt_moi.get(j) != cho for j, cho in giu.items()):
        reason = ("xa_ngay_dau" if "cum_xa" in ma else "khu" if ma & m.MA_LUAT_KHU else
                  "kin" if ma & m.MA_LUAT_KIN else "gio_mo" if "ngoai_gio_mo" in ma else
                  "khong_giu_cho" if not ma else None)
        kq["khong_doi"].append({"diem": f"ngày {a} với ngày {b}", "ma_luat": "ngay_khong_doi_cho", "ly_do": reason})
        return {**kq, "khung": khung, "luu": luu}
    mong = copy.deepcopy(khung)
    na, nb = (next(ng for ng in mong["ngay"] if ng["ngay"] == n) for n in (a, b))
    for buoi in v2.BUOI_NGAY:
        na["buoi"][buoi], nb["buoi"][buoi] = nb["buoi"][buoi], na["buoi"][buoi]
    them = m.so_cho(mong, k)
    xep_k = them if any(them.values()) else None
    kq["da_ap"].append({"loai": "doi_cho_ngay", "ngay_a": a, "ngay_b": b, "xep_them": xep_k})
    luu.update(tham_so=copy.deepcopy(k["tham_so"]), khung=copy.deepcopy(k))
    return {**kq, "khung": k, "luu": luu}
