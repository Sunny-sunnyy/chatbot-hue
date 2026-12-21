"""Thuật toán xếp lịch tham quan v2 (`xep_v2`) và tính giờ ngày dày."""
import copy
import datetime as dt
import itertools
import time
from collections import Counter
from collections.abc import Iterable

from core.settings_loader import VALID_PLANNER_ENGINES

from llm import itinerary_lodging as ltl
from llm.itinerary_v1 import BUOI, CUM_XA, cum_hop
from llm.itinerary_v2.catalog import (
    BUOI_NGAY,
    CUM_TOI,
    DI_CUM_KE,
    GIO_BAT_DAU,
    GIO_KET_CHIEU_DAY,
    KIEU_DI_MAC_DINH,
    NGHI_TRUA,
    NGUONG_MUA,
    PHUT,
    QUY,
    THU_TU_MUA,
    TOI_DA_BUOI,
    TRAN_PHUT_KHU,
    BangV2,
    ThamSoV2,
    dat_gio,
    diem_ban_ngay,
    dung_thu,
    in_gio,
    la_qua_song,
    nghi_trua,
    phut_di,
    phut_di_thuc,
    phut_noi,
    tam_dung,
)

DEFAULT_CPSAT_TIMEOUT_S = 0.50
DEFAULT_CPSAT_DET_TIME = 0.06
DEFAULT_CPSAT_SEED = 42


def _xen_ke(ds: list[list[str]]) -> list[str]:
    """A1, B1, A2, B2… bỏ id đã có."""
    out: list[str] = []
    for k in range(max((len(x) for x in ds), default=0)):
        for x in ds:
            if k < len(x) and x[k] not in out:
                out.append(x[k])
    return out


def thu_tu_xet(
    bang: BangV2,
    so_thich: tuple[str, ...],
    bo: set[str] = frozenset(),
) -> tuple[list[str], list[str], set[str]]:
    """5c.4: (thứ tự điểm sở thích, danh sách di tích lấp, tập điểm ưu tiên)."""
    khoa = list(so_thich) or ["chung"]
    uu = _xen_ke([[i for i in bang.uu_tien.get(k, []) if i not in bo] for k in khoa])
    loai = list(so_thich) or ["di_tich"]
    hop = _xen_ke([[d["id"] for d in bang.diem if loai_id in d["loai"] and d["id"] not in bo] for loai_id in loai])
    lap = [d["id"] for d in bang.diem if "di_tich" in d["loai"] and d["id"] not in bo]
    return uu + [i for i in hop if i not in uu], lap, set(uu)


def _xep_toi(
    bang: BangV2,
    ts: ThamSoV2,
    ngay: list[dict],
    ngays: list,
    da_dung: set[str],
) -> dict[int, str]:
    """Bước (e): chọn hoạt động tối ở hai cụm trung tâm SAU khi khung ban ngày đã chốt."""
    T, nghi = bang.theo_id, {}
    so_thich = set(ts.so_thich)
    nhe = ts.han_che and bool(bang.toi_nhe)
    thu_tu = bang.toi_nhe if nhe else bang.thu_tu_toi
    ghim = {n: j for n, j in ts.toi_chon if n <= len(ngay)}
    ghim_ids = set(ghim.values())
    ung_vien = sorted(
        (
            d
            for d in bang.diem
            if "toi" in d["buoi"]
            and (d["cum"] in CUM_TOI or (d.get("la_quan") and d["id"] in ghim_ids))
            and d["id"] not in da_dung
            and not (ts.han_che and d.get("bac_thang") == "nhieu" and d["id"] not in ghim_ids)
            and (not nhe or d["id"] in bang.toi_nhe or (d.get("la_quan") and d["id"] in ghim_ids))
        ),
        key=lambda d: (
            not (so_thich & set(d["loai"])),
            thu_tu.index(d["id"]) if d["id"] in thu_tu else len(thu_tu),
        ),
    )
    da_toi: list[str] = []
    for ng, ngay_that in zip(ngay, ngays):
        if ng["ngay"] in ts.toi_trong:
            nghi[ng["ngay"]] = "da_bo"
            continue
        if ts.han_che and not nhe:
            nghi[ng["ngay"]] = "tre_em" if ts.tre_em else "lon_tuoi"
            continue
        if any(T[j]["cum"] == CUM_XA for b in BUOI_NGAY for j in ng["buoi"][b]):
            nghi[ng["ngay"]] = "xa"
            continue
        hop = [d["id"] for d in ung_vien if dung_thu(d, ngay_that) and not tam_dung(d, ngay_that)]
        g = ghim.get(ng["ngay"])
        moi = [g] if g in hop and g not in da_toi else [j for j in hop if j not in da_toi and j not in ghim.values()]
        lai = [] if nhe else [j for j in hop if not T[j].get("ngay_hoat_dong")]
        chon = moi[0] if moi else (lai[0] if lai else None)
        if chon is None:
            nghi[ng["ngay"]] = "het_nhe" if nhe else "khong_co"
            continue
        ng["buoi"]["toi"].append(chon)
        da_toi.append(chon)
    return nghi


def _mark_used(ids: list[str], cums: list[str], used: set[str], by_id: dict) -> None:
    for id_ in ids:
        used.add(id_)
        if by_id[id_]["cum"] not in cums:
            cums.append(by_id[id_]["cum"])


def _can_use_daytime(
    by_id: dict,
    used: set[str],
    id_: str,
    ngay_i: int,
    buoi: str,
    cums: list[str],
    t_start: int,
    ngay_that: dt.date | None,
    n: int,
    ngay_1_khong_xa: bool,
    *,
    han_che: bool = False,
) -> bool:
    d = by_id[id_]
    if han_che and d["bac_thang"] == "nhieu":
        return False
    if id_ in used or buoi not in d["buoi"] or not cum_hop(d["cum"], cums):
        return False
    if dat_gio(d, t_start) is None:
        return False
    if tam_dung(d, ngay_that) or not dung_thu(d, ngay_that):
        return False
    return d["cum"] != CUM_XA or (n >= 3 and (ngay_i > 1 or not ngay_1_khong_xa))


def _avoid_many_stairs(
    by_id: dict,
    han_che: bool,
    uu: set[str],
    bi_thay: dict[str, str],
    pool_all: list[str],
    id_: str,
    can_use,
) -> str | None:
    if not han_che or by_id[id_]["bac_thang"] != "nhieu":
        return id_
    thay = next(
        (
            j
            for j in pool_all
            if j != id_
            and by_id[j]["cum"] == by_id[id_]["cum"]
            and by_id[j]["bac_thang"] != "nhieu"
            and can_use(j)
        ),
        None,
    )
    if thay is None:
        thay = next(
            (
                j
                for j in pool_all
                if j != id_
                and by_id[j]["bac_thang"] != "nhieu"
                and can_use(j)
            ),
            None,
        )
    if thay is None:
        return None
    if id_ in uu:
        bi_thay.setdefault(id_, thay)
    return thay


def _pick_first_place(
    *,
    by_id: dict,
    used: set[str],
    ts: ThamSoV2,
    uu: set[str],
    bi_thay: dict[str, str],
    pool: list[str],
    lap: list[str],
    thien_nhien: list[str],
    ngay_i: int,
    buoi: str,
    cums: list[str],
    tn_hom_nay: bool,
    rainy: bool,
    can_use,
) -> str | None:
    pool_all = pool + lap
    if buoi == "chieu" and not ts.so_thich and not tn_hom_nay and not rainy:
        id_ = next(
            (
                j
                for j in thien_nhien
                if can_use(j) and not (ts.han_che and by_id[j]["bac_thang"] == "nhieu")
            ),
            None,
        )
        if id_ is not None:
            return id_
    if buoi == "sang":
        id_ = next(
            (
                j
                for j in pool
                if can_use(j)
                and any(
                    p != j
                    and p not in used
                    and "chieu" in by_id[p]["buoi"]
                    and cum_hop(by_id[p]["cum"], [by_id[j]["cum"]])
                    for p in pool
                )
            ),
            None,
        )
        if id_ is not None:
            picked = _avoid_many_stairs(by_id, ts.han_che, uu, bi_thay, pool_all, id_, can_use)
            if picked is not None:
                return picked
    id_ = next((j for j in pool_all if can_use(j)), None)
    return None if id_ is None else _avoid_many_stairs(by_id, ts.han_che, uu, bi_thay, pool_all, id_, can_use)


def _place_pinned_for_day(
    *,
    ngay_i: int,
    giu: dict[str, tuple[int, str]],
    by_id: dict,
    bat_dau: dict[str, int],
    slots: dict[str, list[str]],
    cums: list[str],
    used: set[str],
    gio: dict[str, tuple[int, int]],
) -> tuple[bool, set[str]]:
    tn_hom_nay = False
    giu_buoi: set[str] = set()
    for id_, (ng_g, b_g) in giu.items():
        if ng_g != ngay_i:
            continue
        truoc = slots[b_g][-1] if slots[b_g] else None
        t = bat_dau[b_g] if truoc is None else gio[truoc][1] + (phut_di(by_id[truoc], by_id[id_]) or DI_CUM_KE)
        _mark_used([id_], cums, used, by_id)
        slots[b_g].append(id_)
        gio[id_] = dat_gio(by_id[id_], t) or (t, t + PHUT[by_id[id_]["thoi_luong"]])
        tn_hom_nay = tn_hom_nay or "thien_nhien" in by_id[id_]["loai"]
        giu_buoi.add(b_g)
    return tn_hom_nay, giu_buoi


def _fill_extra_in_session(
    *,
    buoi: str,
    slots: dict[str, list[str]],
    quy: int | None,
    bat_dau: dict[str, int],
    by_id: dict,
    gio: dict[str, tuple[int, int]],
    pool_all: list[str],
    cums: list[str],
    used: set[str],
    can_use_at,
) -> None:
    tong = PHUT[by_id[slots[buoi][0]]["thoi_luong"]]
    het_sang = (gio[slots["chieu"][0]][0] if slots["chieu"] else bat_dau["chieu"]) - NGHI_TRUA
    while quy is not None and len(slots[buoi]) < TOI_DA_BUOI:
        truoc = by_id[slots[buoi][-1]]
        t_den = gio[slots[buoi][-1]][1]
        tiep = next(
            (
                j
                for j in pool_all
                if (di := phut_di(truoc, by_id[j])) is not None
                and can_use_at(j, t_den + di)
                and tong + di + PHUT[by_id[j]["thoi_luong"]] <= quy
                and (buoi != "sang" or dat_gio(by_id[j], t_den + di)[1] <= het_sang)
            ),
            None,
        )
        if tiep is None:
            break
        di = phut_di(truoc, by_id[tiep])
        tong += di + PHUT[by_id[tiep]["thoi_luong"]]
        gio[tiep] = dat_gio(by_id[tiep], t_den + di)
        _mark_used([tiep], cums, used, by_id)
        slots[buoi].append(tiep)


def xep_v2(
    bang: BangV2,
    ts: ThamSoV2,
    ngay_1_khong_xa: bool = True,
    ngay_bat_dau: dt.date | None = None,
    mua: dict | None = None,
    giu: dict[str, tuple[int, str]] | None = None,
    loai: frozenset[str] = frozenset(),
    trong: frozenset[tuple[int, str]] = frozenset(),
) -> dict:
    """Khung tham quan sáng / chiều + bước (e) buổi tối theo luật ở đầu module."""
    n = ts.so_ngay
    loai_tru_hop_le = tuple(dict.fromkeys(i for i in ts.loai_tru if i in bang.theo_id))
    loai_eff = frozenset(loai) | frozenset(loai_tru_hop_le)
    giu = {i: v for i, v in (giu or {}).items() if v[0] <= n and v[1] in BUOI_NGAY and i not in loai_eff}
    ngays = [None if ngay_bat_dau is None else ngay_bat_dau + dt.timedelta(days=i - 1) for i in range(1, n + 1)]
    kieu = ts.kieu_di or KIEU_DI_MAC_DINH
    chua_chon = ts.kieu_di is None or ts.kieu_chua_chon
    quy = None if ts.han_che else QUY[kieu]
    bo = ({d["id"] for d in bang.diem if d["cum"] == CUM_XA} if n < 3 else set()) | set(loai_eff)
    pool_goc, lap_goc, uu = thu_tu_xet(bang, ts.so_thich, bo)
    lap_goc = [j for j in lap_goc if j not in loai_eff]
    hop_so_thich = set(pool_goc) - uu if ts.so_thich else set()
    thien_nhien = [
        d["id"] for d in bang.diem if not ts.so_thich and "thien_nhien" in d["loai"] and d["id"] not in loai_eff
    ]
    by_id = bang.theo_id
    used: set[str] = set(giu)
    bi_thay: dict[str, str] = {}
    bat_dau = GIO_BAT_DAU["kham_pha" if kieu == "kham_pha" and not ts.han_che else "khac"]
    gio: dict[str, tuple[int, int]] = {}
    ngay = []

    for i, ngay_that in enumerate(ngays, start=1):
        rainy = bool(mua) and (mua.get(ngay_that) or 0) >= NGUONG_MUA
        if rainy:
            pool = [j for j in pool_goc if j in uu] + sorted(
                [j for j in pool_goc if j not in uu],
                key=lambda j: THU_TU_MUA[by_id[j]["trong_nha"]],
            )
            lap = sorted(lap_goc, key=lambda j: THU_TU_MUA[by_id[j]["trong_nha"]])
        else:
            pool, lap = pool_goc, lap_goc

        cums: list[str] = []
        slots: dict[str, list[str]] = {b: [] for b in BUOI}
        tn_hom_nay, giu_buoi = _place_pinned_for_day(
            ngay_i=i,
            giu=giu,
            by_id=by_id,
            bat_dau=bat_dau,
            slots=slots,
            cums=cums,
            used=used,
            gio=gio,
        )
        giu_buoi |= {b for d, b in trong if d == i}

        for buoi in BUOI_NGAY:
            if buoi in giu_buoi:
                continue
            dau = _pick_first_place(
                by_id=by_id,
                used=used,
                ts=ts,
                uu=uu,
                bi_thay=bi_thay,
                pool=pool,
                lap=lap,
                thien_nhien=thien_nhien,
                ngay_i=i,
                buoi=buoi,
                cums=cums,
                tn_hom_nay=tn_hom_nay,
                rainy=rainy,
                can_use=lambda j, b=buoi: _can_use_daytime(
                    by_id, used, j, i, b, cums, bat_dau[b], ngay_that, n, ngay_1_khong_xa
                ),
            )
            if dau is None:
                continue
            tn_hom_nay = tn_hom_nay or "thien_nhien" in by_id[dau]["loai"]
            _mark_used([dau], cums, used, by_id)
            slots[buoi].append(dau)
            gio[dau] = dat_gio(by_id[dau], bat_dau[buoi])

        for buoi in BUOI_NGAY:
            if not slots[buoi] or buoi in giu_buoi:
                continue
            _fill_extra_in_session(
                buoi=buoi,
                slots=slots,
                quy=quy,
                bat_dau=bat_dau,
                by_id=by_id,
                gio=gio,
                pool_all=pool + lap,
                cums=cums,
                used=used,
                can_use_at=lambda j, t, b=buoi: _can_use_daytime(
                    by_id, used, j, i, b, cums, t, ngay_that, n, ngay_1_khong_xa, han_che=ts.han_che
                ),
            )
        ngay.append({"ngay": i, "buoi": slots})

    toi_nghi = _xep_toi(bang, ts, ngay, ngays, set(used) | set(loai_eff))
    da_xep = [j for ng in ngay for b in BUOI for j in ng["buoi"][b]]
    toi_all = [x for ng in ngay for x in ng["buoi"]["toi"]]
    ngoai = [j for j in da_xep if ts.so_thich and not set(ts.so_thich) & set(by_id[j]["loai"]) and j not in toi_all]
    thieu = [s for s in ts.so_thich if not any(j in da_xep for j in bang.uu_tien.get(s, []))]
    gia_dinh = (
        (["kieu_di"] if ts.kieu_di is None and not ts.han_che else [])
        + (["han_che_doi_kieu"] if ts.han_che and not chua_chon and ts.kieu_di != "nhe_nhang" else [])
        + ([("han_che_toi" if bang.toi_nhe else "han_che")] if ts.han_che else [])
        + (["so_thich"] if not ts.so_thich else [])
    )
    tam_dung_uu = [j for j in uu if j not in da_xep and any(tam_dung(by_id[j], x) for x in ngays)]
    loai_tru_thieu = (
        [
            ng["ngay"]
            for ng in ngay
            if not ng["buoi"]["sang"]
            and not ng["buoi"]["chieu"]
            and not all((ng["ngay"], b) in trong for b in BUOI_NGAY)
        ]
        if loai_tru_hop_le
        else []
    )
    return {
        "phien_ban": 2,
        "tham_so": {
            "so_ngay": n,
            "nguoi_lon": ts.nguoi_lon,
            "tre_em": ts.tre_em,
            "lon_tuoi": ts.lon_tuoi,
            "kieu_di": "nhe_nhang" if (ts.han_che and chua_chon) else kieu,
            "so_thich": list(ts.so_thich),
            **({"ngan_sach": ts.ngan_sach} if ts.ngan_sach else {}),
            **({"toi_trong": list(ts.toi_trong)} if ts.toi_trong else {}),
            **({"toi_chon": [list(x) for x in ts.toi_chon]} if ts.toi_chon else {}),
            **({"kieu_chua_chon": True} if chua_chon else {}),
            **({"loai_tru": list(loai_tru_hop_le)} if loai_tru_hop_le else {}),
        },
        "ngay": ngay,
        "ngoai_so_thich": ngoai,
        "hop_so_thich": sorted(hop_so_thich & set(da_xep)),
        "thieu_uu_tien": thieu,
        "thay_bac_thang": [{"diem": k, "thay": v} for k, v in bi_thay.items() if k not in da_xep],
        "gia_dinh": gia_dinh,
        "ngay_thang": [None if x is None else x.isoformat() for x in ngays],
        "tam_dung_mua": tam_dung_uu,
        "gio": {j: in_gio(*gio[j]) for j in gio},
        "toi_nghi": toi_nghi,
        "mua_mua": bool(bang.nhac_mua_chung)
        and any(x is not None and x.month in bang.nhac_mua_chung["thang"] for x in ngays),
        "khong_xep": [],
        **({"loai_tru_thieu": loai_tru_thieu} if loai_tru_thieu else {}),
    }


def _o_dau_homestay(
    bang_luu_tru: dict,
    cums: list[str],
    so_ngay: int,
    han_che: bool = False,
    co_toi: bool = False,
    ngay_di: str | None = None,
    nguoi_lon: int | None = None,
    tre_em: int = 0,
) -> dict | None:
    if so_ngay < 2:
        return None
    from llm.delegated_action_guard import tao_the_co_so

    ung = [c for c in bang_luu_tru.get("co_so", ()) if c.get("xep_hang") == ltl.HANG_HOMESTAY]
    if not ung:
        return None
    if co_toi:
        khu = ltl.KHU_LOI
        ly_do = "Khu trung tâm — các hoạt động buổi tối của lịch đều ở trung tâm, về chỗ ở gần."
    else:
        khu, _ = ltl.chon_khu(bang_luu_tru, cums, han_che)
        ly_do = f"Ưu tiên homestay trong khu {ltl.TEN_KHU[khu].lower()} để tiện di chuyển."
    cum_trong_khu = [c for c in cums if bang_luu_tru["cum_ve_khu"][c] == khu]
    cum_dau = Counter(cum_trong_khu).most_common(1)[0][0] if cum_trong_khu else (cums[0] if cums else None)
    phia = ltl.PHIA_CUM.get(cum_dau) if khu == ltl.KHU_BIEN else None
    trong_khu = [
        c for c in ung
        if c.get("khu") == khu and (phia is None or c.get("phia_bien") == phia)
    ]
    if not trong_khu:
        khu = ltl.KHU_LOI
        ly_do = (
            "Khu trung tâm — ven biển phía này chưa có homestay trong danh mục."
            if phia is not None
            else f"Ưu tiên homestay trong khu {ltl.TEN_KHU[khu].lower()} để tiện di chuyển."
        )
        trong_khu = [c for c in ung if c.get("khu") == khu] or ung
    trong_khu.sort(
        key=lambda c: (
            float((c.get("km_toi_cum") or {}).get(cum_dau, 999.0)) if cum_dau else 999.0,
            c["ten"],
        )
    )
    co_so = [
        tao_the_co_so(c, ngay_di=ngay_di, so_ngay=so_ngay, nguoi_lon=nguoi_lon, tre_em=tre_em)
        for c in trong_khu[:5]
    ]
    nguon = next((c.get("nguon") for c in trong_khu[:5] if c.get("nguon")), "")
    return {
        "khu": khu,
        "ten_khu": ltl.TEN_KHU[khu],
        "ly_do": ly_do,
        "co_so": co_so,
        "nhan": ltl.NHAN,
        "nguon": nguon,
    }


def o_dau_khung(bang_luu_tru: dict, bang: BangV2, khung: dict, ngan_sach: str | None) -> dict | None:
    """Ô 'Nơi ở' của một khung với mức hạng `ngan_sach`."""
    ts = khung["tham_so"]
    cums = [bang.theo_id[j]["cum"] for j in diem_ban_ngay(khung)]
    toi = [j for ng in khung["ngay"] for j in ng["buoi"]["toi"] if j in bang.theo_id]
    co_toi = bool(toi) and all(bang_luu_tru["cum_ve_khu"][bang.theo_id[j]["cum"]] == ltl.KHU_LOI for j in toi)
    if ngan_sach == "homestay":
        ngay_di = (khung.get("ngay_thang") or [None])[0]
        return _o_dau_homestay(
            bang_luu_tru, cums, len(khung["ngay"]),
            han_che=bool(ts["tre_em"] or ts["lon_tuoi"]),
            co_toi=co_toi,
            ngay_di=ngay_di, nguoi_lon=ts.get("nguoi_lon"), tre_em=ts.get("tre_em") or 0,
        )
    return ltl.o_dau(
        bang_luu_tru,
        cums,
        len(khung["ngay"]),
        bool(ts["tre_em"] or ts["lon_tuoi"]),
        co_toi,
        ngan_sach,
    )


def gio_ngay_day(bang: BangV2, tham_so: dict, ng: dict, khu: bool = False) -> dict[str, tuple[int, int]]:
    """Tính giờ các điểm ban ngày cho ngày mang dấu `day_them`."""
    by_id = bang.theo_id
    han_che = tham_so["tre_em"] >= 1 or tham_so["lon_tuoi"]
    bat_dau = GIO_BAT_DAU["kham_pha" if tham_so["kieu_di"] == "kham_pha" and not han_che else "khac"]
    gio: dict[str, tuple[int, int]] = {}
    het_sang = None
    cuoi_sang = None
    for b in BUOI_NGAY:
        t = bat_dau[b]
        if het_sang is not None and ng["buoi"][b]:
            t = max(bat_dau[b], het_sang + (nghi_trua(by_id[cuoi_sang], by_id[ng["buoi"][b][0]], khu) or NGHI_TRUA))
        truoc = None
        for j in ng["buoi"][b]:
            if truoc is not None:
                t = gio[truoc][1] + (phut_noi(by_id[truoc], by_id[j], khu) or DI_CUM_KE)
            gio[j] = dat_gio(by_id[j], t) or (t, t + PHUT[by_id[j]["thoi_luong"]])
            truoc = j
        if b == "sang" and truoc is not None:
            het_sang, cuoi_sang = gio[truoc][1], truoc
    return gio


def _giu_hop_le(ids: tuple[str, ...], pinned: tuple[str, ...]) -> bool:
    """Mọi điểm ghim của buổi vẫn nằm trong `ids` và giữ nguyên thứ tự tương đối."""
    if not pinned:
        return True
    if not all(p in ids for p in pinned):
        return False
    return [j for j in ids if j in pinned] == list(pinned)


def xep_gio_buoi(
    by_id: dict,
    ids: tuple[str, ...],
    buoi: str,
    t_start: int,
    quy: int | None,
    phut_bang: dict[str, int] | None,
    toa_do: dict[str, tuple[float, float] | None] | None,
    strict_real: bool,
) -> dict[str, tuple[int, int]] | None:
    if not ids:
        return {}
    if any(buoi not in by_id[j]["buoi"] for j in ids):
        return None
    gio: dict[str, tuple[int, int]] = {}
    dau = dat_gio(by_id[ids[0]], t_start)
    if dau is None:
        return None
    gio[ids[0]] = dau
    tong_pd = tong_eff = PHUT[by_id[ids[0]]["thoi_luong"]]
    prev_id, prev_end = ids[0], dau[1]
    for cur in ids[1:]:
        pd = phut_di(by_id[prev_id], by_id[cur])
        if pd is None or pd > TRAN_PHUT_KHU:
            return None
        dt_ = phut_di_thuc(by_id[prev_id], by_id[cur], phut_bang=phut_bang, toa_do=toa_do)
        eff = max(pd, dt_) if (strict_real and dt_ is not None) else pd
        if strict_real and eff > TRAN_PHUT_KHU:
            return None
        dai = PHUT[by_id[cur]["thoi_luong"]]
        tong_pd += pd + dai
        tong_eff += eff + dai
        if quy is not None and (tong_pd > quy or (strict_real and tong_eff > quy)):
            return None
        khung = dat_gio(by_id[cur], prev_end + eff)
        if khung is None:
            return None
        gio[cur] = khung
        prev_id, prev_end = cur, khung[1]
    return gio


def _phut_canh(
    a: dict,
    b: dict,
    phut_bang: dict[str, int] | None,
    toa_do: dict[str, tuple[float, float] | None] | None,
) -> int:
    dt_ = phut_di_thuc(a, b, phut_bang=phut_bang, toa_do=toa_do)
    if dt_ is not None:
        return dt_
    pd = phut_di(a, b)
    return DI_CUM_KE if pd is None else pd


def _cham_phuong_an_ngay(
    by_id: dict,
    s_ids: tuple[str, ...],
    c_ids: tuple[str, ...],
    *,
    bat_dau: dict[str, int],
    quy: int | None,
    phut_bang: dict[str, int] | None,
    toa_do: dict[str, tuple[float, float] | None] | None,
    strict_real: bool,
    orig_split: tuple[tuple[str, ...], tuple[str, ...]] | None,
) -> tuple[tuple[int, int, int, int, int], dict[str, tuple[int, int]]] | None:
    gio_s = xep_gio_buoi(by_id, s_ids, "sang", bat_dau["sang"], quy, phut_bang, toa_do, strict_real)
    if gio_s is None:
        return None
    t_chieu = bat_dau["chieu"]
    if s_ids and c_ids:
        dt_lunch = phut_di_thuc(by_id[s_ids[-1]], by_id[c_ids[0]], phut_bang=phut_bang, toa_do=toa_do)
        gap = NGHI_TRUA + dt_lunch if (strict_real and dt_lunch is not None and dt_lunch > TRAN_PHUT_KHU) else NGHI_TRUA
        t_chieu = max(t_chieu, gio_s[s_ids[-1]][1] + gap)
    gio_c = xep_gio_buoi(by_id, c_ids, "chieu", t_chieu, quy, phut_bang, toa_do, strict_real)
    if gio_c is None:
        return None
    if strict_real and c_ids and gio_c[c_ids[-1]][1] > GIO_KET_CHIEU_DAY:
        return None
    seq = (*s_ids, *c_ids)
    tong_thuc = sum(
        _phut_canh(by_id[a], by_id[b], phut_bang, toa_do)
        for a, b in zip(seq, seq[1:])
    )
    qua_song = sum(1 for a, b in zip(seq, seq[1:]) if la_qua_song(by_id[a], by_id[b]))
    doi_cum = sum(1 for a, b in zip(seq, seq[1:]) if by_id[a]["cum"] != by_id[b]["cum"])
    is_orig = 0 if (orig_split is not None and (s_ids, c_ids) == orig_split) else 1
    score = (0 if strict_real else 1, tong_thuc, qua_song, doi_cum, is_orig)
    return score, {**gio_s, **gio_c}


def toi_uu_thu_tu_ngay(
    by_id: dict,
    items: list[str] | tuple[str, ...],
    *,
    kieu: str,
    han_che: bool,
    trong_buoi: frozenset[str] = frozenset(),
    giu_sang: tuple[str, ...] = (),
    giu_chieu: tuple[str, ...] = (),
    orig_split: tuple[tuple[str, ...], tuple[str, ...]] | None = None,
    phut_bang: dict[str, int] | None = None,
    toa_do: dict[str, tuple[float, float] | None] | None = None,
    require_strict_real: bool = False,
) -> tuple[list[str], list[str], dict[str, tuple[int, int]], bool] | None:
    """Hoán vị vét cạn nội ngày (`<= 4! = 24`, `< 0,1 ms`) tối thiểu phút OSRM và qua sông.

    Trả về `(sang, chieu, gio_ngay, da_dat_thuc)` hoặc `None` nếu không có phương án hợp lệ.
    Tôn trọng giờ mở cửa `gio_mo`, nghỉ trưa `NGHI_TRUA`, buổi trống `trong_buoi` và thứ tự điểm ghim.
    """
    ds = tuple(items)
    if not ds:
        return [], [], {}, True
    if len(ds) > TOI_DA_BUOI * 2:
        return None
    quy = None if han_che else QUY[kieu]
    max_b = 1 if (han_che or kieu == "nhe_nhang") else TOI_DA_BUOI
    bat_dau = GIO_BAT_DAU["kham_pha" if kieu == "kham_pha" and not han_che else "khac"]
    k_lo = 0 if "sang" in trong_buoi else max(len(giu_sang), len(ds) - (0 if "chieu" in trong_buoi else max_b))
    k_hi = 0 if "sang" in trong_buoi else min(max_b, len(ds) - len(giu_chieu))
    if k_lo > k_hi:
        return None
    modes = (True,) if require_strict_real else (True, False)
    best: tuple[tuple[int, int, int, int, int], tuple[str, ...], tuple[str, ...], dict[str, tuple[int, int]]] | None
    best = None
    for strict in modes:
        for perm in itertools.permutations(ds):
            for k in range(k_lo, k_hi + 1):
                s_ids, c_ids = perm[:k], perm[k:]
                if not (_giu_hop_le(s_ids, giu_sang) and _giu_hop_le(c_ids, giu_chieu)):
                    continue
                res = _cham_phuong_an_ngay(
                    by_id,
                    s_ids,
                    c_ids,
                    bat_dau=bat_dau,
                    quy=quy,
                    phut_bang=phut_bang,
                    toa_do=toa_do,
                    strict_real=strict,
                    orig_split=orig_split,
                )
                if res is not None and (best is None or res[0] < best[0]):
                    best = (res[0], s_ids, c_ids, res[1])
        if best is not None:
            return list(best[1]), list(best[2]), best[3], strict
    return None


def toi_uu_lich_noi_ngay(
    bang: BangV2,
    khung: dict,
    *,
    giu: dict[str, tuple[int, str]] | None = None,
    locked_days: Iterable[int] = (),
    trong: frozenset[tuple[int, str]] = frozenset(),
    phut_bang: dict[str, int] | None = None,
    toa_do: dict[str, tuple[float, float] | None] | None = None,
) -> tuple[dict, int]:
    """Áp `B1-Lite` (hoán vị nội ngày `4!`) lên bản sao của `khung`; giữ nguyên ngày khóa và `day_them`/`khu_them`."""
    moi = copy.deepcopy(khung)
    ts = moi["tham_so"]
    han_che = bool(ts["tre_em"] >= 1 or ts["lon_tuoi"])
    kieu = ts["kieu_di"]
    skip_days = set(locked_days) | set(moi.get("day_them") or ()) | set(moi.get("khu_them") or ())
    empty_all = set(trong) | {tuple(x) for x in moi.get("buoi_trong") or ()}
    giu_map = giu or {}
    reordered = 0
    for ng in moi["ngay"]:
        d_idx = ng["ngay"]
        if d_idx in skip_days:
            continue
        orig_s, orig_c = tuple(ng["buoi"]["sang"]), tuple(ng["buoi"]["chieu"])
        items = (*orig_s, *orig_c)
        if len(items) < 2 or len(items) > TOI_DA_BUOI * 2:
            continue
        trong_b = frozenset(b for d, b in empty_all if d == d_idx)
        giu_s = tuple(i for i in orig_s if giu_map.get(i) == (d_idx, "sang"))
        giu_c = tuple(i for i in orig_c if giu_map.get(i) == (d_idx, "chieu"))
        kq = toi_uu_thu_tu_ngay(
            bang.theo_id,
            items,
            kieu=kieu,
            han_che=han_che,
            trong_buoi=trong_b,
            giu_sang=giu_s,
            giu_chieu=giu_c,
            orig_split=(orig_s, orig_c),
            phut_bang=phut_bang,
            toa_do=toa_do,
            require_strict_real=False,
        )
        if kq is None:
            continue
        new_s, new_c, new_gio, _ = kq
        if tuple(new_s) != orig_s or tuple(new_c) != orig_c:
            ng["buoi"]["sang"] = new_s
            ng["buoi"]["chieu"] = new_c
            for j, pair in new_gio.items():
                moi["gio"][j] = in_gio(*pair)
            reordered += 1
    return moi, reordered


def dong_goi_khung(
    bang: BangV2,
    ts: ThamSoV2,
    ngay: list[dict],
    ngays: list[dt.date | None],
    gio: dict[str, tuple[int, int]],
    used_day: set[str],
    loai: frozenset[str],
    *,
    uu: set[str],
    hop_so_thich: set[str],
    bi_thay: dict[str, str],
    khong_xep: list[dict] | None = None,
    trong: frozenset[tuple[int, str]] = frozenset(),
) -> dict:
    """Đóng gói khung chuẩn `phien_ban=2` (dùng chung cho bộ giải mới để khớp `xep_v2` và `kiem_khung_v2`)."""
    by_id = bang.theo_id
    kieu = ts.kieu_di or KIEU_DI_MAC_DINH
    chua_chon = ts.kieu_di is None or ts.kieu_chua_chon
    loai_tru_hop_le = tuple(dict.fromkeys(i for i in ts.loai_tru if i in bang.theo_id))
    loai_eff = frozenset(loai) | frozenset(loai_tru_hop_le)
    toi_nghi = _xep_toi(bang, ts, ngay, ngays, set(used_day) | set(loai_eff))
    da_xep = [j for ng in ngay for b in BUOI for j in ng["buoi"][b]]
    toi_all = [x for ng in ngay for x in ng["buoi"]["toi"]]
    ngoai = [j for j in da_xep if ts.so_thich and not set(ts.so_thich) & set(by_id[j]["loai"]) and j not in toi_all]
    thieu = [s for s in ts.so_thich if not any(j in da_xep for j in bang.uu_tien.get(s, []))]
    gia_dinh = (
        (["kieu_di"] if ts.kieu_di is None and not ts.han_che else [])
        + (["han_che_doi_kieu"] if ts.han_che and not chua_chon and ts.kieu_di != "nhe_nhang" else [])
        + ([("han_che_toi" if bang.toi_nhe else "han_che")] if ts.han_che else [])
        + (["so_thich"] if not ts.so_thich else [])
    )
    tam_dung_uu = [j for j in uu if j not in da_xep and any(tam_dung(by_id[j], x) for x in ngays)]
    loai_tru_thieu = (
        [
            ng["ngay"]
            for ng in ngay
            if not ng["buoi"]["sang"]
            and not ng["buoi"]["chieu"]
            and not all((ng["ngay"], b) in trong for b in BUOI_NGAY)
        ]
        if loai_tru_hop_le
        else []
    )
    return {
        "phien_ban": 2,
        "tham_so": {
            "so_ngay": ts.so_ngay,
            "nguoi_lon": ts.nguoi_lon,
            "tre_em": ts.tre_em,
            "lon_tuoi": ts.lon_tuoi,
            "kieu_di": "nhe_nhang" if (ts.han_che and chua_chon) else kieu,
            "so_thich": list(ts.so_thich),
            **({"ngan_sach": ts.ngan_sach} if ts.ngan_sach else {}),
            **({"toi_trong": list(ts.toi_trong)} if ts.toi_trong else {}),
            **({"toi_chon": [list(x) for x in ts.toi_chon]} if ts.toi_chon else {}),
            **({"kieu_chua_chon": True} if chua_chon else {}),
            **({"loai_tru": list(loai_tru_hop_le)} if loai_tru_hop_le else {}),
        },
        "ngay": ngay,
        "ngoai_so_thich": ngoai,
        "hop_so_thich": sorted(hop_so_thich & set(da_xep)),
        "thieu_uu_tien": thieu,
        "thay_bac_thang": [{"diem": k, "thay": v} for k, v in bi_thay.items() if k not in da_xep],
        "gia_dinh": gia_dinh,
        "ngay_thang": [None if x is None else x.isoformat() for x in ngays],
        "tam_dung_mua": tam_dung_uu,
        "gio": {j: in_gio(*gio[j]) for j in gio},
        "toi_nghi": toi_nghi,
        "mua_mua": bool(bang.nhac_mua_chung)
        and any(x is not None and x.month in bang.nhac_mua_chung["thang"] for x in ngays),
        "khong_xep": list(khong_xep or ()),
        **({"loai_tru_thieu": loai_tru_thieu} if loai_tru_thieu else {}),
    }


def plan_itinerary(
    bang: BangV2,
    ts: ThamSoV2,
    ngay_1_khong_xa: bool = True,
    ngay_bat_dau: dt.date | None = None,
    mua: dict | None = None,
    giu: dict[str, tuple[int, str]] | None = None,
    loai: frozenset[str] = frozenset(),
    trong: frozenset[tuple[int, str]] = frozenset(),
    *,
    engine: str = "greedy_v2",
    bat_buoc: Iterable[str] = (),
    khong_muon: Iterable[str] = (),
    locked_days: Iterable[int] = (),
    khung_cu: dict | None = None,
    phut_bang: dict[str, int] | None = None,
    toa_do: dict[str, tuple[float, float] | None] | None = None,
    max_time_in_seconds: float = DEFAULT_CPSAT_TIMEOUT_S,
    max_deterministic_time: float | None = DEFAULT_CPSAT_DET_TIME,
    random_seed: int = DEFAULT_CPSAT_SEED,
    num_search_workers: int | None = None,
) -> dict:
    """Cổng lập lịch thống nhất (`greedy_v2` mặc định, `b1_lite`, `cpsat`).

    Khi `engine == "greedy_v2"`, giữ nguyên 100% kết quả của `xep_v2` (không thêm khoá lạ).
    Khi `engine == "cpsat"`, gọi bộ giải OR-Tools CP-SAT TD-OPTW + MUS (lazy import) và fallback mượt về `xep_v2`.
    """
    eng = (engine or "greedy_v2").strip().lower()
    if eng not in VALID_PLANNER_ENGINES:
        raise ValueError(f"engine không hợp lệ: {engine!r} (chỉ nhận {VALID_PLANNER_ENGINES})")
    loai_all = frozenset(loai) | frozenset(khong_muon) | frozenset(i for i in ts.loai_tru if i in bang.theo_id)
    if eng == "greedy_v2":
        return xep_v2(
            bang, ts, ngay_1_khong_xa=ngay_1_khong_xa, ngay_bat_dau=ngay_bat_dau,
            mua=mua, giu=giu, loai=loai_all, trong=trong,
        )
    if eng == "b1_lite":
        t0 = time.perf_counter()
        goc = xep_v2(
            bang, ts, ngay_1_khong_xa=ngay_1_khong_xa, ngay_bat_dau=ngay_bat_dau,
            mua=mua, giu=giu, loai=loai_all, trong=trong,
        )
        moi, n_doi = toi_uu_lich_noi_ngay(
            bang, goc, giu=giu, locked_days=locked_days, trong=trong, phut_bang=phut_bang, toa_do=toa_do,
        )
        moi["planner_meta"] = {
            "engine_requested": "b1_lite",
            "engine_used": "b1_lite",
            "solver_status": "PERMUTATION",
            "fallback_reason": None,
            "days_reordered": n_doi,
            "solve_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "mus_reasons": [],
            "mus_codes": [],
        }
        return moi
    from llm.itinerary_v2.cpsat_solver import solve_cpsat

    return solve_cpsat(
        bang,
        ts,
        ngay_1_khong_xa=ngay_1_khong_xa,
        ngay_bat_dau=ngay_bat_dau,
        mua=mua,
        giu=giu,
        loai=loai_all,
        trong=trong,
        bat_buoc=tuple(dict.fromkeys(bat_buoc)),
        locked_days=frozenset(locked_days),
        khung_cu=khung_cu,
        phut_bang=phut_bang,
        toa_do=toa_do,
        max_time_in_seconds=max_time_in_seconds,
        max_deterministic_time=max_deterministic_time,
        random_seed=random_seed,
        num_search_workers=num_search_workers,
    )
