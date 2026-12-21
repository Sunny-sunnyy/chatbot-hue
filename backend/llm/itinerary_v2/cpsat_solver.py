"""Bộ giải lập lịch TD-OPTW + MUS bằng OR-Tools CP-SAT (`B1-Full`, sau cờ `planner_engine="cpsat"`).

Kiến trúc phân rã hai tầng chính xác (ngân sách tất định `max_deterministic_time=0.06`, kèm trần an toàn
wall-clock theo `CLOCK_MONOTONIC` `max_time_in_seconds=0.50` cho `so_ngay` 1–7):
- Tầng 1 (CP-SAT): chọn tập điểm theo ngày `x[i, d]` và cụm `y[c, d]` thỏa luật `<= 2` cụm liền kề,
  cụm `nam_xa` đi riêng từ ngày 2 (chuyến `>= 3` ngày), quỹ giờ/nhịp buổi (`pair_c` cho phép ghép
  `nua_buoi + ngan` cùng cụm khi `kham_pha`), `bat_buoc`, `khong_muon`, `han_che`, `giu`, `locked_days`,
  `trong`, mùa tạm dừng, thứ đóng cửa, kèm cắt bỏ nghiệm xấu lười (lazy no-good cut) nếu cửa sổ giờ
  `gio_mo` không khớp ở Tầng 2.
- Tầng 2 (chính xác `<= 4! = 24`, `< 0,1 ms`): hoán vị nội ngày (`toi_uu_thu_tu_ngay`) theo phút OSRM
  (`phut_di_thuc`), cửa sổ `gio_mo`, nghỉ trưa `NGHI_TRUA` và phạt qua sông Hương.
- Giải thích xung đột (`MUS`): khi vô nghiệm (`INFEASIBLE`), dựng mô hình gắn `add_assumptions` và gọi
  `sufficient_assumptions_for_infeasibility()` (kèm thu gọn theo phép xóa) để trả tập lý do tối tiểu
  bằng tiếng Việt tự nhiên, rồi nới lỏng/fallback mượt về lịch hợp lệ `kiem_khung_v2`.

Tham chiếu bài toán OPTW lợi ích biến thiên: Gao et al. (2026),
"Learning to Solve Orienteering Problem with Time Windows and Variable Profits" (arXiv:2603.06260).
Import `ortools` được nạp lười để fail-open mượt về `xep_v2` khi môi trường chưa cài gói.
"""
from __future__ import annotations

import dataclasses
import datetime as dt
import logging
import math
import os
import selectors
import threading
import time
from dataclasses import dataclass
from typing import Any

from llm.itinerary_v1 import BUOI, CUM_KE, CUM_XA
from llm.itinerary_v2.catalog import (
    BO_BAC_CUM,
    BUOI_NGAY,
    GIO_BAT_DAU,
    GIO_KET_CHIEU_DAY,
    KIEU_DI_MAC_DINH,
    NGHI_TRUA,
    NGUONG_MUA,
    NHAN_BUOI,
    NHAN_KIEU_DI,
    QUY,
    THU_TU_MUA,
    TOI_DA_BUOI,
    TRAN_PHUT_KHU,
    BangV2,
    ThamSoV2,
    dat_gio,
    diem_v2,
    dung_thu,
    phut_di,
    phut_di_thuc,
    tam_dung,
)
from llm.itinerary_v2.planner import (
    DEFAULT_CPSAT_DET_TIME,
    DEFAULT_CPSAT_SEED,
    DEFAULT_CPSAT_TIMEOUT_S,
    dong_goi_khung,
    thu_tu_xet,
    toi_uu_thu_tu_ngay,
    xep_gio_buoi,
    xep_v2,
)
from llm.itinerary_v2.validator import kiem_khung_v2

# Trọng số nguyên cho hàm mục tiêu CP-SAT (chất lượng điểm luôn vượt chi phí di chuyển nội đô).
W_BAT_BUOC_SOFT = 3600
W_TOP1 = 3200
W_UU_TIEN = 1120
W_HOP_SO_THICH = 740
W_HOP_THEM_LOAI = 40
W_LAP_DI_TICH = 500
W_LAP_KHAC = 430
W_TIE_MAX = 40
W_NATURE_DAY = 260
W_GIU_CU = 120

LAM_TIME_MODE = 8
LAM_TIME_SINGLE = 2
LAM_RIVER = 240
LAM_CROSS_CLUSTER = 75
LAM_FAR_PAIR = 6
LAM_OUTLIER = 3
LAM_RAIN_OUTDOOR = 240
LAM_RAIN_BOTH = 80
FAR_PAIR_THRESHOLD_MIN = 35
MAX_LAZY_CUTS = 3
HEADROOM_SECONDS = 0.015
MUS_BUDGET_SECONDS = 0.20
MUS_DET_TIME = 0.04
RELAXED_BUDGET_SECONDS = 0.20
RELAXED_DET_TIME = 0.03


logger = logging.getLogger(__name__)


def _load_cp_model() -> Any | None:
    try:
        from ortools.sat.python import cp_model
    except (ImportError, OSError) as exc:
        logger.warning("Không thể nạp ortools (%s): %s — fail-open về greedy_v2.", type(exc).__name__, exc)
        return None
    return cp_model


@dataclass(frozen=True)
class _DayContext:
    day_idx: int  # 0-based
    ngay_that: dt.date | None
    rainy: bool
    can_far: bool
    trong_b: frozenset[str]
    open_sessions: int
    frozen_split: tuple[tuple[str, ...], tuple[str, ...]] | None
    giu_sang: tuple[str, ...]
    giu_chieu: tuple[str, ...]
    closed_ids: frozenset[str]
    old_ids: frozenset[str]


@dataclass(frozen=True)
class _ProblemData:
    bang: BangV2
    ts: ThamSoV2
    kieu: str
    quy: int | None
    max_b: int
    bat_dau: dict[str, int]
    ngays: list[dt.date | None]
    days: tuple[_DayContext, ...]
    ids: tuple[str, ...]
    idx_of: dict[str, int]
    cums: tuple[str, ...]
    adj_pairs: tuple[tuple[str, str], ...]
    non_adj_pairs: tuple[tuple[str, str], ...]
    is_long: tuple[bool, ...]
    long_short_pairs: tuple[tuple[int, int], ...]
    only_sang: tuple[bool, ...]
    only_chieu: tuple[bool, ...]
    weights: dict[str, int]
    uu: set[str]
    hop_so_thich: set[str]
    pair_pen: dict[tuple[str, str], int]
    single_pen: dict[str, int]
    far_pairs: tuple[tuple[int, int, int], ...]
    giu_all: dict[str, tuple[int, str]]
    loai_all: frozenset[str]
    bat_buoc_day: tuple[str, ...]
    bat_buoc_eve: tuple[str, ...]
    bat_buoc_unknown: tuple[str, ...]
    phut_bang: dict[str, int] | None
    toa_do: dict[str, tuple[float, float] | None] | None


def _can_pair_same_session(
    d1: dict,
    d2: dict,
    bat_dau: dict[str, int],
    quy: int | None,
    phut_bang: dict[str, int] | None,
    toa_do: dict[str, tuple[float, float] | None] | None,
) -> bool:
    if quy is None:
        return False
    pd = phut_di(d1, d2)
    if pd is None or pd > TRAN_PHUT_KHU:
        return False
    by_id = {d1["id"]: d1, d2["id"]: d2}
    for buoi in BUOI_NGAY:
        for order in ((d1["id"], d2["id"]), (d2["id"], d1["id"])):
            g = xep_gio_buoi(by_id, order, buoi, bat_dau[buoi], quy, phut_bang, toa_do, strict_real=True)
            if g is None:
                continue
            if buoi == "sang" and g[order[-1]][1] > bat_dau["chieu"] - NGHI_TRUA:
                continue
            if buoi == "chieu" and g[order[-1]][1] > GIO_KET_CHIEU_DAY:
                continue
            return True
    return False


def _extract_locked_and_old(
    khung_cu: dict | None,
    locked_days: frozenset[int],
    giu_clean: dict[str, tuple[int, str]],
    n_days: int,
    valid_ids: set[str],
) -> tuple[dict[int, tuple[tuple[str, ...], tuple[str, ...]]], dict[int, set[str]], dict[int, str]]:
    frozen: dict[int, tuple[tuple[str, ...], tuple[str, ...]]] = {}
    old_by_day: dict[int, set[str]] = {}
    old_toi: dict[int, str] = {}
    if isinstance(khung_cu, dict):
        for ng in khung_cu.get("ngay") or ():
            d_num = ng.get("ngay")
            if not isinstance(d_num, int) or not (1 <= d_num <= n_days):
                continue
            sang = tuple(j for j in (ng.get("buoi") or {}).get("sang") or () if j in valid_ids)
            chieu = tuple(j for j in (ng.get("buoi") or {}).get("chieu") or () if j in valid_ids)
            old_by_day[d_num] = set(sang) | set(chieu)
            toi = (ng.get("buoi") or {}).get("toi") or ()
            if d_num in locked_days:
                if sang or chieu:
                    frozen[d_num] = (sang, chieu)
                if toi:
                    old_toi[d_num] = toi[0]
    for d_num in sorted(locked_days):
        if 1 <= d_num <= n_days and d_num not in frozen:
            s_g = tuple(i for i, (dg, bg) in giu_clean.items() if dg == d_num and bg == "sang")
            c_g = tuple(i for i, (dg, bg) in giu_clean.items() if dg == d_num and bg == "chieu")
            if s_g or c_g:
                frozen[d_num] = (s_g, c_g)
    return frozen, old_by_day, old_toi


def _cluster_penalties(
    ids: tuple[str, ...],
    by_id: dict,
    cums: tuple[str, ...],
    adj_pairs: tuple[tuple[str, str], ...],
    phut_bang: dict[str, int] | None,
    toa_do: dict[str, tuple[float, float] | None] | None,
) -> tuple[dict[str, int], dict[tuple[str, str], int], dict[str, int]]:
    single_pen: dict[str, int] = {}
    outlier_pen: dict[str, int] = {}
    for c in cums:
        pts = [i for i in ids if by_id[i]["cum"] == c]
        if len(pts) <= 1:
            single_pen[c] = 0
            continue
        avgs: dict[str, float] = {}
        all_vals: list[int] = []
        for a in pts:
            row = [
                m
                for b in pts
                if b != a
                and (m := phut_di_thuc(by_id[a], by_id[b], phut_bang=phut_bang, toa_do=toa_do)) is not None
            ]
            if row:
                avgs[a] = sum(row) / len(row)
                all_vals.extend(row)
        single_pen[c] = int(LAM_TIME_SINGLE * (sum(all_vals) / len(all_vals))) if all_vals else 0
        if avgs:
            min_avg = min(avgs.values())
            for a, val in avgs.items():
                if val > min_avg + 3:
                    outlier_pen[a] = int(LAM_OUTLIER * (val - min_avg))
    pair_pen: dict[tuple[str, str], int] = {}
    for c1, c2 in adj_pairs:
        p1 = [i for i in ids if by_id[i]["cum"] == c1]
        p2 = [i for i in ids if by_id[i]["cum"] == c2]
        vals = [
            m
            for a in p1
            for b in p2
            if (m := phut_di_thuc(by_id[a], by_id[b], phut_bang=phut_bang, toa_do=toa_do)) is not None
        ]
        avg = (sum(vals) / len(vals)) if vals else 30.0
        riv = int((c1 in BO_BAC_CUM) != (c2 in BO_BAC_CUM))
        pair_pen[(c1, c2)] = int(LAM_TIME_MODE * avg) + LAM_RIVER * riv + LAM_CROSS_CLUSTER
    return single_pen, pair_pen, outlier_pen


def _compute_weights(
    bang: BangV2,
    ts: ThamSoV2,
    ids: tuple[str, ...],
    pool: list[str],
    lap: list[str],
    uu: set[str],
    outlier_pen: dict[str, int],
) -> dict[str, int]:
    by_id = bang.theo_id
    st_set = set(ts.so_thich)
    khoa = list(ts.so_thich) or ["chung"]
    top1: set[str] = set()
    for s in khoa:
        dau = next(
            (
                i
                for i in bang.uu_tien.get(s, [])
                if i in by_id
                and (by_id[i]["cum"] != CUM_XA or ts.so_ngay >= 3)
                and not (ts.han_che and by_id[i]["bac_thang"] == "nhieu")
            ),
            None,
        )
        if dau:
            top1.add(dau)
    order = pool + [j for j in lap if j not in pool]
    rank_of = {id_: r for r, id_ in enumerate(order)}
    weights: dict[str, int] = {}
    for i in ids:
        d = by_id[i]
        tie = max(0, W_TIE_MAX - rank_of.get(i, W_TIE_MAX))
        if i in top1:
            base = W_TOP1
        elif i in uu:
            base = W_UU_TIEN
        elif st_set and (st_set & set(d["loai"])):
            base = W_HOP_SO_THICH + W_HOP_THEM_LOAI * (len(st_set & set(d["loai"])) - 1)
        else:
            base = W_LAP_DI_TICH if "di_tich" in d["loai"] else W_LAP_KHAC
        weights[i] = max(120, base + tie - outlier_pen.get(i, 0))
    return weights


def _build_day_contexts(
    ids: tuple[str, ...],
    by_id: dict,
    ngays: list[dt.date | None],
    mua: dict | None,
    ngay_1_khong_xa: bool,
    trong: frozenset[tuple[int, str]],
    frozen: dict[int, tuple[tuple[str, ...], tuple[str, ...]]],
    giu_clean: dict[str, tuple[int, str]],
    old_by_day: dict[int, set[str]],
) -> tuple[_DayContext, ...]:
    n_days = len(ngays)
    days: list[_DayContext] = []
    for d_idx, ngay_that in enumerate(ngays):
        d_num = d_idx + 1
        trong_b = frozenset(b for d, b in trong if d == d_num and b in BUOI_NGAY)
        f_split = frozen.get(d_num)
        if f_split is not None:
            g_s, g_c = f_split
            open_s = (0 if (not g_s and "sang" in trong_b) else 1) + (0 if (not g_c and "chieu" in trong_b) else 1)
        else:
            g_s = tuple(i for i, (dg, bg) in giu_clean.items() if dg == d_num and bg == "sang")
            g_c = tuple(i for i, (dg, bg) in giu_clean.items() if dg == d_num and bg == "chieu")
            open_s = sum(1 for b in BUOI_NGAY if b not in trong_b)
        closed = frozenset(i for i in ids if tam_dung(by_id[i], ngay_that) or not dung_thu(by_id[i], ngay_that))
        days.append(_DayContext(
            day_idx=d_idx,
            ngay_that=ngay_that,
            rainy=bool(mua) and (mua.get(ngay_that) or 0) >= NGUONG_MUA,
            can_far=n_days >= 3 and (d_num > 1 or not ngay_1_khong_xa),
            trong_b=trong_b,
            open_sessions=open_s,
            frozen_split=f_split,
            giu_sang=g_s,
            giu_chieu=g_c,
            closed_ids=closed,
            old_ids=frozenset(old_by_day.get(d_num, ())),
        ))
    return tuple(days)


def _compute_pairable_and_far(
    ids: tuple[str, ...],
    by_id: dict,
    is_long: tuple[bool, ...],
    bat_dau: dict[str, int],
    quy: int | None,
    phut_bang: dict[str, int] | None,
    toa_do: dict[str, tuple[float, float] | None] | None,
) -> tuple[tuple[tuple[int, int], ...], tuple[tuple[int, int, int], ...]]:
    ls_pairs: list[tuple[int, int]] = []
    if quy is not None:
        for i_k, i_id in enumerate(ids):
            if not is_long[i_k]:
                continue
            for j_k, j_id in enumerate(ids):
                if i_k == j_k or is_long[j_k] or by_id[i_id]["cum"] != by_id[j_id]["cum"]:
                    continue
                if _can_pair_same_session(by_id[i_id], by_id[j_id], bat_dau, quy, phut_bang, toa_do):
                    ls_pairs.append((i_k, j_k))
    far_pairs: list[tuple[int, int, int]] = []
    for a_k, a_id in enumerate(ids):
        for b_k in range(a_k + 1, len(ids)):
            b_id = ids[b_k]
            if phut_di(by_id[a_id], by_id[b_id]) is None:
                continue
            d_ab = phut_di_thuc(by_id[a_id], by_id[b_id], phut_bang=phut_bang, toa_do=toa_do)
            d_ba = phut_di_thuc(by_id[b_id], by_id[a_id], phut_bang=phut_bang, toa_do=toa_do)
            vals = [v for v in (d_ab, d_ba) if v is not None]
            if vals and min(vals) >= FAR_PAIR_THRESHOLD_MIN:
                far_pairs.append((a_k, b_k, min(vals)))
    return tuple(ls_pairs), tuple(far_pairs)


def _build_problem(
    bang: BangV2,
    ts: ThamSoV2,
    *,
    ngay_1_khong_xa: bool,
    ngay_bat_dau: dt.date | None,
    mua: dict | None,
    giu: dict[str, tuple[int, str]] | None,
    loai_all: frozenset[str],
    trong: frozenset[tuple[int, str]],
    bat_buoc: tuple[str, ...],
    locked_days: frozenset[int],
    khung_cu: dict | None,
    phut_bang: dict[str, int] | None,
    toa_do: dict[str, tuple[float, float] | None] | None,
) -> tuple[_ProblemData, dict[int, str]]:
    by_id = bang.theo_id
    n_days = ts.so_ngay
    kieu = ts.kieu_di or KIEU_DI_MAC_DINH
    quy = None if ts.han_che else QUY[kieu]
    max_b = 1 if quy is None else TOI_DA_BUOI
    bat_dau = GIO_BAT_DAU["kham_pha" if kieu == "kham_pha" and not ts.han_che else "khac"]
    ngays = [None if ngay_bat_dau is None else ngay_bat_dau + dt.timedelta(days=i) for i in range(n_days)]
    ids = tuple(d["id"] for d in bang.diem if set(d["buoi"]) & set(BUOI_NGAY))
    loai_all = frozenset(loai_all) | frozenset(i for i in ts.loai_tru if i in by_id)
    id_set = set(ids)
    idx_of = {i: k for k, i in enumerate(ids)}
    giu_clean = {
        i: v for i, v in (giu or {}).items()
        if i in id_set and i not in loai_all and 1 <= v[0] <= n_days and v[1] in BUOI_NGAY
    }
    frozen, old_by_day, old_toi = _extract_locked_and_old(khung_cu, locked_days, giu_clean, n_days, id_set)
    for d_num, (fs, fc) in frozen.items():
        for i in fs:
            giu_clean[i] = (d_num, "sang")
        for i in fc:
            giu_clean[i] = (d_num, "chieu")

    bb_unknown = tuple(i for i in bat_buoc if i not in by_id)
    bb_day = tuple(i for i in bat_buoc if i in id_set)
    bb_eve = tuple(i for i in bat_buoc if i in by_id and i not in id_set and "toi" in by_id[i]["buoi"])
    days = _build_day_contexts(ids, by_id, ngays, mua, ngay_1_khong_xa, trong, frozen, giu_clean, old_by_day)

    cums = tuple(sorted(bang.cum))
    adj_pairs = tuple(
        (c1, c2)
        for a, c1 in enumerate(cums)
        for c2 in cums[a + 1 :]
        if c2 in CUM_KE.get(c1, ()) and CUM_XA not in (c1, c2)
    )
    adj_set = set(adj_pairs)
    non_adj_pairs = tuple(
        (c1, c2) for a, c1 in enumerate(cums) for c2 in cums[a + 1 :] if (c1, c2) not in adj_set
    )
    is_long = tuple(by_id[i]["thoi_luong"] == "nua_buoi" for i in ids)
    ls_pairs, far_pairs = _compute_pairable_and_far(ids, by_id, is_long, bat_dau, quy, phut_bang, toa_do)
    only_sang = tuple(
        ("sang" in by_id[i]["buoi"] and dat_gio(by_id[i], bat_dau["sang"]) is not None)
        and not ("chieu" in by_id[i]["buoi"] and dat_gio(by_id[i], bat_dau["chieu"]) is not None)
        for i in ids
    )
    only_chieu = tuple(
        ("chieu" in by_id[i]["buoi"] and dat_gio(by_id[i], bat_dau["chieu"]) is not None)
        and not ("sang" in by_id[i]["buoi"] and dat_gio(by_id[i], bat_dau["sang"]) is not None)
        for i in ids
    )
    bo = ({d["id"] for d in bang.diem if d["cum"] == CUM_XA} if n_days < 3 else set()) | set(loai_all)
    pool, lap, uu = thu_tu_xet(bang, ts.so_thich, bo)
    hop_so_thich = (set(pool) - uu) if ts.so_thich else set()
    single_pen, pair_pen, outlier_pen = _cluster_penalties(ids, by_id, cums, adj_pairs, phut_bang, toa_do)
    weights = _compute_weights(bang, ts, ids, pool, lap, uu, outlier_pen)
    return _ProblemData(
        bang=bang, ts=ts, kieu=kieu, quy=quy, max_b=max_b, bat_dau=bat_dau, ngays=ngays,
        days=days, ids=ids, idx_of=idx_of, cums=cums, adj_pairs=adj_pairs,
        non_adj_pairs=non_adj_pairs, is_long=is_long, long_short_pairs=ls_pairs,
        only_sang=only_sang, only_chieu=only_chieu,
        weights=weights, uu=uu, hop_so_thich=hop_so_thich, pair_pen=pair_pen,
        single_pen=single_pen, far_pairs=far_pairs, giu_all=giu_clean, loai_all=loai_all,
        bat_buoc_day=bb_day, bat_buoc_eve=bb_eve, bat_buoc_unknown=bb_unknown,
        phut_bang=phut_bang, toa_do=toa_do,
    ), old_toi


def _day_sym_key(dc: _DayContext) -> tuple | None:
    if dc.frozen_split is not None or dc.giu_sang or dc.giu_chieu or dc.old_ids:
        return None
    return (dc.can_far, dc.rainy, dc.trong_b, dc.closed_ids)


def _add_long_short_matching(
    model: Any,
    prob: _ProblemData,
    x: dict[tuple[int, int], Any],
    d: int,
) -> list[Any]:
    pair_vars = []
    by_node: dict[int, list[Any]] = {}
    for i_k, j_k in prob.long_short_pairs:
        pv = model.new_bool_var("")
        pair_vars.append(pv)
        by_node.setdefault(i_k, []).append(pv)
        by_node.setdefault(j_k, []).append(pv)
    for node, pvs in by_node.items():
        model.add(sum(pvs) <= x[node, d])
    return pair_vars


def _add_session_capacity(
    model: Any,
    prob: _ProblemData,
    x: dict[tuple[int, int], Any],
    dc: _DayContext,
    enforce_lit: Any = None,
) -> None:
    d = dc.day_idx
    n_pts = len(prob.ids)
    tot = sum(x[i, d] for i in range(n_pts))
    open_s = dc.open_sessions
    ct_list = []
    if open_s == 0:
        ct_list.append(model.add(tot == 0))
    else:
        ct_list.append(model.add(tot <= prob.max_b * open_s))
        if prob.quy is not None:
            long_sum = sum(x[i, d] for i in range(n_pts) if prob.is_long[i])
            short_sum = sum(x[i, d] for i in range(n_pts) if not prob.is_long[i])
            ct_list.append(model.add(long_sum <= open_s))
            pair_vars = _add_long_short_matching(model, prob, x, d)
            ct_list.append(model.add(2 * long_sum + short_sum - sum(pair_vars) <= 2 * open_s))
        s_cap = 0 if "sang" in dc.trong_b else prob.max_b
        c_cap = 0 if "chieu" in dc.trong_b else prob.max_b
        os_ids = [i for i in range(n_pts) if prob.only_sang[i]]
        oc_ids = [i for i in range(n_pts) if prob.only_chieu[i]]
        if os_ids:
            ct_list.append(model.add(sum(x[i, d] for i in os_ids) <= s_cap))
            osl = [i for i in os_ids if prob.is_long[i]]
            if osl:
                ct_list.append(model.add(sum(x[i, d] for i in osl) <= (0 if "sang" in dc.trong_b else 1)))
        if oc_ids:
            ct_list.append(model.add(sum(x[i, d] for i in oc_ids) <= c_cap))
            ocl = [i for i in oc_ids if prob.is_long[i]]
            if ocl:
                ct_list.append(model.add(sum(x[i, d] for i in ocl) <= (0 if "chieu" in dc.trong_b else 1)))
    if enforce_lit is not None:
        for ct in ct_list:
            ct.only_enforce_if(enforce_lit)


def _place_disallowed_on_day(prob: _ProblemData, dc: _DayContext, i_id: str, place: dict) -> bool:
    if i_id in prob.loai_all or i_id in dc.closed_ids:
        return True
    if prob.ts.han_che and place["bac_thang"] == "nhieu":
        return True
    return not any(b in place["buoi"] and dat_gio(place, prob.bat_dau[b]) is not None for b in BUOI_NGAY)


def _add_day_cluster_penalties(
    model: Any,
    prob: _ProblemData,
    x: dict[tuple[int, int], Any],
    y: dict[tuple[str, int], Any],
    dc: _DayContext,
    obj: list[Any],
) -> None:
    d = dc.day_idx
    up_vars = []
    for c1, c2 in prob.adj_pairs:
        up = model.new_bool_var("")
        model.add(up >= y[c1, d] + y[c2, d] - 1)
        model.add(up <= y[c1, d])
        model.add(up <= y[c2, d])
        up_vars.append(up)
        obj.append(-prob.pair_pen[(c1, c2)] * up)
    if dc.open_sessions > 0:
        model.add(sum(y[c, d] for c in prob.cums) >= 1)
        model.add(sum(up_vars) == sum(y[c, d] for c in prob.cums) - 1)
    else:
        model.add(sum(y[c, d] for c in prob.cums) == 0)
    for c in prob.cums:
        if prob.single_pen[c]:
            obj.append(-prob.single_pen[c] * y[c, d])
    for a_k, b_k, mins in prob.far_pairs:
        uf = model.new_bool_var("")
        model.add(uf >= x[a_k, d] + x[b_k, d] - 1)
        obj.append(-(LAM_FAR_PAIR * mins) * uf)


def _add_day_cluster_and_obj(
    model: Any,
    prob: _ProblemData,
    x: dict[tuple[int, int], Any],
    y: dict[tuple[str, int], Any],
    dc: _DayContext,
    obj: list[Any],
    bb_set: set[str],
    soft_bat_buoc: bool,
) -> None:
    d = dc.day_idx
    by_id = prob.bang.theo_id
    if not dc.can_far and CUM_XA in prob.cums:
        model.add(y[CUM_XA, d] == 0)
    model.add(sum(y[c, d] for c in prob.cums) <= 2)
    for c1, c2 in prob.non_adj_pairs:
        model.add(y[c1, d] + y[c2, d] <= 1)
    if dc.open_sessions > 0:
        model.add(sum(x[i, d] for i in range(len(prob.ids))) >= 1)
    pinned_set = set(dc.giu_sang) | set(dc.giu_chieu)
    frozen_set = (set(dc.frozen_split[0]) | set(dc.frozen_split[1])) if dc.frozen_split is not None else None
    for i_k, i_id in enumerate(prob.ids):
        place = by_id[i_id]
        model.add(x[i_k, d] <= y[place["cum"], d])
        if frozen_set is not None:
            model.add(x[i_k, d] == (1 if i_id in frozen_set else 0))
        elif i_id in pinned_set:
            model.add(x[i_k, d] == 1)
        elif _place_disallowed_on_day(prob, dc, i_id, place):
            model.add(x[i_k, d] == 0)
        gain = prob.weights[i_id] + (W_BAT_BUOC_SOFT if (soft_bat_buoc and i_id in bb_set) else 0)
        if i_id in dc.old_ids:
            gain += W_GIU_CU
        if dc.rainy and i_id not in prob.uu:
            gain -= (0, LAM_RAIN_BOTH, LAM_RAIN_OUTDOOR)[THU_TU_MUA[place["trong_nha"]]]
        obj.append(gain * x[i_k, d])

    if not prob.ts.so_thich and not dc.rainy and dc.open_sessions > 0:
        tn = [i for i, i_id in enumerate(prob.ids) if "thien_nhien" in by_id[i_id]["loai"]]
        if tn:
            has_tn = model.new_bool_var("")
            model.add(has_tn <= sum(x[i, d] for i in tn))
            obj.append(W_NATURE_DAY * has_tn)
    _add_day_cluster_penalties(model, prob, x, y, dc, obj)


def _apply_hint_from_greedy(
    model: Any,
    prob: _ProblemData,
    x: dict[tuple[int, int], Any],
    y: dict[tuple[str, int], Any],
    hint_khung: dict | None,
) -> None:
    if hint_khung is None:
        return
    by_id = prob.bang.theo_id
    cum_bit = {c: 1 << k for k, c in enumerate(prob.cums)}
    day_sets = [
        set(ng["buoi"]["sang"]) | set(ng["buoi"]["chieu"]) for ng in hint_khung.get("ngay") or ()
    ]
    if len(day_sets) != len(prob.days):
        return
    # Sắp xếp các ngày đối xứng liền kề theo bitmask cụm để hint khớp ràng buộc phá đối xứng.
    n = len(prob.days)
    i = 0
    while i < n:
        key = _day_sym_key(prob.days[i])
        if key is None:
            i += 1
            continue
        j = i + 1
        while j < n and _day_sym_key(prob.days[j]) == key:
            j += 1
        day_sets[i:j] = sorted(
            day_sets[i:j],
            key=lambda s: sum(cum_bit.get(c, 0) for c in {by_id[p]["cum"] for p in s if p in by_id}),
        )
        i = j
    for d, pts in enumerate(day_sets):
        cs = {by_id[p]["cum"] for p in pts if p in by_id}
        for i_k, i_id in enumerate(prob.ids):
            model.add_hint(x[i_k, d], 1 if i_id in pts else 0)
        for c in prob.cums:
            model.add_hint(y[c, d], 1 if c in cs else 0)


def _add_eve_pin_constraints(
    model: Any,
    prob: _ProblemData,
    y: dict[tuple[str, int], Any],
    eve_cands: dict[str, tuple[int, ...]],
    *,
    soft_bat_buoc: bool,
    obj: list[Any],
) -> dict[tuple[str, int], Any]:
    e_day: dict[tuple[str, int], Any] = {}
    if not eve_cands:
        return e_day
    by_day: dict[int, list[Any]] = {}
    for i_id, c_days in eve_cands.items():
        vars_i = []
        for d_idx in c_days:
            v = model.new_bool_var("")
            e_day[(i_id, d_idx)] = v
            vars_i.append(v)
            by_day.setdefault(d_idx, []).append(v)
        if soft_bat_buoc:
            model.add(sum(vars_i) <= 1)
            obj.append(W_BAT_BUOC_SOFT * sum(vars_i))
        else:
            model.add(sum(vars_i) == 1)
    for d_idx, d_vars in by_day.items():
        if CUM_XA in prob.cums:
            model.add(sum(d_vars) + y[CUM_XA, d_idx] <= 1)
        else:
            model.add(sum(d_vars) <= 1)
    return e_day


def _build_assignment_model(
    cp_model: Any,
    prob: _ProblemData,
    *,
    soft_bat_buoc: bool,
    hint_khung: dict | None,
    eve_cands: dict[str, tuple[int, ...]] | None = None,
) -> tuple[Any, dict[tuple[int, int], Any], dict[tuple[str, int], Any]]:
    model = cp_model.CpModel()
    n_pts, n_days = len(prob.ids), len(prob.days)
    x = {(i, d): model.new_bool_var("") for i in range(n_pts) for d in range(n_days)}
    y = {(c, d): model.new_bool_var("") for c in prob.cums for d in range(n_days)}
    bb_set = set(prob.bat_buoc_day)
    for i_k, i_id in enumerate(prob.ids):
        tot_i = sum(x[i_k, d] for d in range(n_days))
        if not soft_bat_buoc and i_id in bb_set:
            model.add(tot_i == 1)
        else:
            model.add(tot_i <= 1)
    obj: list[Any] = []
    for dc in prob.days:
        _add_day_cluster_and_obj(model, prob, x, y, dc, obj, bb_set, soft_bat_buoc)
        _add_session_capacity(model, prob, x, dc)
    e_day = _add_eve_pin_constraints(model, prob, y, eve_cands or {}, soft_bat_buoc=soft_bat_buoc, obj=obj)
    # Nếu có điểm tối bắt buộc đang tranh ngày, bỏ phá đối xứng ngày để tránh chặn phép gán né `CUM_XA`.
    if not eve_cands:
        cum_bit = {c: 1 << k for k, c in enumerate(prob.cums)}
        for d in range(1, n_days):
            k_prev, k_cur = _day_sym_key(prob.days[d - 1]), _day_sym_key(prob.days[d])
            if k_prev is not None and k_prev == k_cur:
                model.add(
                    sum(cum_bit[c] * y[c, d - 1] for c in prob.cums)
                    <= sum(cum_bit[c] * y[c, d] for c in prob.cums)
                )
    _apply_hint_from_greedy(model, prob, x, y, hint_khung)
    model.maximize(sum(obj))
    return model, x, e_day


def _add_mus_place_assumptions(
    model: Any,
    prob: _ProblemData,
    x: dict[tuple[int, int], Any],
    reg,
) -> None:
    by_id = prob.bang.theo_id
    n_days = len(prob.days)
    for i_id in prob.bat_buoc_day:
        a = reg(f"bat_buoc:{i_id}", f"Yêu cầu bắt buộc đi {by_id[i_id]['ten']}.")
        model.add(sum(x[prob.idx_of[i_id], d] for d in range(n_days)) == 1).only_enforce_if(a)
    for i_id in sorted(prob.loai_all):
        if i_id in prob.idx_of:
            a = reg(f"khong_muon:{i_id}", f"Yêu cầu không đi / loại trừ {by_id[i_id]['ten']}.")
            model.add(sum(x[prob.idx_of[i_id], d] for d in range(n_days)) == 0).only_enforce_if(a)
    for i_id, (d_num, buoi) in prob.giu_all.items():
        if i_id in prob.idx_of:
            msg = f"{by_id[i_id]['ten']} đang được ghim ở buổi {NHAN_BUOI[buoi].lower()} ngày {d_num}."
            model.add(x[prob.idx_of[i_id], d_num - 1] == 1).only_enforce_if(reg(f"giu:{i_id}", msg))
    for i_k, i_id in enumerate(prob.ids):
        place = by_id[i_id]
        if prob.ts.han_che and place["bac_thang"] == "nhieu" and i_id not in prob.giu_all:
            msg = f"{place['ten']} có nhiều bậc thang, tránh khi đi cùng trẻ nhỏ hoặc người lớn tuổi."
            model.add(sum(x[i_k, d] for d in range(n_days)) == 0).only_enforce_if(reg(f"han_che_bac_thang:{i_id}", msg))
        if place["cum"] == CUM_XA:
            bad_d = [dc.day_idx for dc in prob.days if not dc.can_far]
            if bad_d:
                msg = f"{place['ten']} thuộc cụm phía nam xa, chỉ xếp từ ngày 2 của chuyến đi từ 3 ngày trở lên."
                model.add(sum(x[i_k, d] for d in bad_d) == 0).only_enforce_if(reg(f"cum_xa:{i_id}", msg))
        closed_d = [
            dc.day_idx for dc in prob.days
            if i_id in dc.closed_ids and i_id not in dc.giu_sang and i_id not in dc.giu_chieu
        ]
        if closed_d:
            msg = f"{place['ten']} tạm dừng theo mùa hoặc đóng cửa vào ngày dự kiến."
            model.add(sum(x[i_k, d] for d in closed_d) == 0).only_enforce_if(reg(f"dong_cua:{i_id}", msg))


def _add_mus_trong_capacity(
    model: Any,
    prob: _ProblemData,
    x: dict[tuple[int, int], Any],
    dc: _DayContext,
    a_cap: Any,
    t_lit_map: dict[str, Any],
) -> None:
    d = dc.day_idx
    n_pts = len(prob.ids)
    open_eff = 2 - sum(t_lit_map.values())
    tot_d = sum(x[i_k, d] for i_k in range(n_pts))
    model.add(tot_d <= prob.max_b * open_eff).only_enforce_if(a_cap)
    if prob.quy is not None:
        long_sum = sum(x[i_k, d] for i_k in range(n_pts) if prob.is_long[i_k])
        short_sum = sum(x[i_k, d] for i_k in range(n_pts) if not prob.is_long[i_k])
        model.add(long_sum <= open_eff).only_enforce_if(a_cap)
        pair_vars = _add_long_short_matching(model, prob, x, d)
        model.add(2 * long_sum + short_sum - sum(pair_vars) <= 2 * open_eff).only_enforce_if(a_cap)
    for buoi, only_flags in (("sang", prob.only_sang), ("chieu", prob.only_chieu)):
        o_ids = [i_k for i_k in range(n_pts) if only_flags[i_k]]
        if not o_ids:
            continue
        if buoi in t_lit_map:
            model.add(sum(x[i_k, d] for i_k in o_ids) == 0).only_enforce_if([a_cap, t_lit_map[buoi]])
        model.add(sum(x[i_k, d] for i_k in o_ids) <= prob.max_b).only_enforce_if(a_cap)
        o_long = [i_k for i_k in o_ids if prob.is_long[i_k]]
        if o_long:
            model.add(sum(x[i_k, d] for i_k in o_long) <= 1).only_enforce_if(a_cap)


def _add_mus_assumptions(
    model: Any,
    prob: _ProblemData,
    x: dict[tuple[int, int], Any],
    y: dict[tuple[str, int], Any],
    eve_cands: dict[str, tuple[int, ...]] | None = None,
) -> tuple[list[Any], dict[int, tuple[str, str]]]:
    by_id = prob.bang.theo_id
    n_days = len(prob.days)
    avars: list[Any] = []
    labels: dict[int, tuple[str, str]] = {}

    def _reg(code: str, msg: str) -> Any:
        v = model.new_bool_var(code)
        avars.append(v)
        labels[v.index] = (code, msg)
        return v

    _add_mus_place_assumptions(model, prob, x, _reg)
    if eve_cands:
        a_toi_xa = _reg("toi_ngay_xa", "Ngày đi cụm phía nam xa không xếp thêm hoạt động buổi tối.")
        by_day_e: dict[int, list[Any]] = {}
        for i_id, c_days in eve_cands.items():
            ae = _reg(f"bat_buoc:{i_id}", f"Yêu cầu bắt buộc đi {by_id[i_id]['ten']}.")
            v_list = [model.new_bool_var("") for _ in c_days]
            for d_idx, v in zip(c_days, v_list):
                by_day_e.setdefault(d_idx, []).append(v)
            model.add(sum(v_list) == 1).only_enforce_if(ae)
        for d_idx, v_list in by_day_e.items():
            model.add(sum(v_list) <= 1)
            if CUM_XA in prob.cums:
                model.add(sum(v_list) + y[CUM_XA, d_idx] <= 1).only_enforce_if(a_toi_xa)
    kieu_label = NHAN_KIEU_DI["nhe_nhang" if prob.ts.han_che else prob.kieu]
    a_cap = _reg(
        "suc_chua",
        f"Giới hạn sức chứa theo nhịp {kieu_label} trong {n_days} ngày (tối đa {prob.max_b} điểm/buổi).",
    )
    a_cum = _reg("quy_tac_cum", "Quy tắc mỗi ngày đi tối đa 2 cụm liền kề và cụm phía nam xa đi riêng cả ngày.")
    for dc in prob.days:
        d = dc.day_idx
        if dc.trong_b:
            t_lit_map = {
                b: _reg(f"trong:{d + 1}:{b}", f"Buổi {NHAN_BUOI[b].lower()} ngày {d + 1} được yêu cầu để trống.")
                for b in sorted(dc.trong_b)
            }
            _add_mus_trong_capacity(model, prob, x, dc, a_cap, t_lit_map)
        else:
            _add_session_capacity(model, prob, x, dc, enforce_lit=a_cap)
        if dc.frozen_split is not None:
            keep = set(dc.frozen_split[0]) | set(dc.frozen_split[1])
            af = _reg(f"khoa_ngay:{d + 1}", f"Ngày {d + 1} đang bị khóa giữ nguyên lịch cũ.")
            for i_k, i_id in enumerate(prob.ids):
                model.add(x[i_k, d] == (1 if i_id in keep else 0)).only_enforce_if(af)
        for i_k, i_id in enumerate(prob.ids):
            model.add(x[i_k, d] <= y[by_id[i_id]["cum"], d]).only_enforce_if(a_cum)
        model.add(sum(y[c, d] for c in prob.cums) <= 2).only_enforce_if(a_cum)
        for c1, c2 in prob.non_adj_pairs:
            model.add(y[c1, d] + y[c2, d] <= 1).only_enforce_if(a_cum)
    return avars, labels


def _solve_with_monotonic_cap(solver: Any, model: Any, max_wall_s: float) -> int:
    """Chạy `solver.solve` với trần `CLOCK_MONOTONIC` qua `selectors` (tránh `CLOCK_REALTIME` của OR-Tools/Timer)."""
    if math.isinf(max_wall_s) and max_wall_s > 0:
        return solver.solve(model)
    r_fd, w_fd = os.pipe()
    sel: selectors.BaseSelector | None = None
    watcher: threading.Thread | None = None
    end_mono = time.perf_counter() + (0.0 if math.isnan(max_wall_s) else max_wall_s)

    def _watch() -> None:
        assert sel is not None
        while True:
            rem = end_mono - time.perf_counter()
            if rem <= 0.0:
                # Lặp nhẹ 2 ms tới khi pipe báo xong: OR-Tools chỉ gán `__solve_wrapper` bên trong `solve()`,
                # nên một lần `stop_search()` bắn sớm hơn `solve()` sẽ là no-op.
                solver.stop_search()
                if sel.select(timeout=0.002):
                    return
            elif sel.select(timeout=rem):
                return

    try:
        sel = selectors.DefaultSelector()
        sel.register(r_fd, selectors.EVENT_READ)
        t = threading.Thread(target=_watch, daemon=True)
        t.start()
        watcher = t
        return solver.solve(model)
    finally:
        os.write(w_fd, b"\x00")
        if watcher is not None:
            watcher.join()
        if sel is not None:
            sel.close()
        os.close(r_fd)
        os.close(w_fd)


def _extract_mus(
    cp_model: Any,
    prob: _ProblemData,
    random_seed: int,
    eve_cands: dict[str, tuple[int, ...]] | None = None,
    max_time_in_seconds: float = MUS_BUDGET_SECONDS,
    max_deterministic_time: float | None = MUS_DET_TIME,
) -> tuple[list[str], list[str]]:
    """Rút tập ràng buộc xung đột tối tiểu (MUS) bằng `add_assumptions` + thu gọn theo phép xóa."""
    if max_time_in_seconds <= 0.002 or (max_deterministic_time is not None and max_deterministic_time <= 0.0):
        return [], []
    deadline = time.perf_counter() + max_time_in_seconds
    model = cp_model.CpModel()
    n_pts, n_days = len(prob.ids), len(prob.days)
    x = {(i, d): model.new_bool_var("") for i in range(n_pts) for d in range(n_days)}
    y = {(c, d): model.new_bool_var("") for c in prob.cums for d in range(n_days)}
    for i_k in range(n_pts):
        model.add(sum(x[i_k, d] for d in range(n_days)) <= 1)
    avars, labels = _add_mus_assumptions(model, prob, x, y, eve_cands=eve_cands)
    var_by_idx = {v.index: v for v in avars}
    model.add_assumptions(avars)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.random_seed = random_seed
    det_rem = max_deterministic_time
    init_rem = min(max_time_in_seconds / 2, deadline - time.perf_counter())
    if init_rem <= 0.002:
        return [], []
    if det_rem is not None:
        solver.parameters.max_deterministic_time = det_rem / 2
    status = _solve_with_monotonic_cap(solver, model, init_rem)
    if status != cp_model.INFEASIBLE:
        return [], []
    if det_rem is not None:
        det_rem -= solver.deterministic_time
    core = list(solver.sufficient_assumptions_for_infeasibility())
    # Thu gọn tham lam (deletion-based) để đảm bảo tập tối tiểu khi core > 2.
    if len(core) > 2:
        minimal = list(core)
        for cand in list(core):
            rem = deadline - time.perf_counter()
            if rem <= 0.002 or (det_rem is not None and det_rem <= 0.0):
                break
            trial = [c for c in minimal if c != cand]
            if not trial:
                continue
            model.clear_assumptions()
            model.add_assumptions([var_by_idx[c] for c in trial])
            if det_rem is not None:
                solver.parameters.max_deterministic_time = det_rem
            st_try = _solve_with_monotonic_cap(solver, model, rem)
            if det_rem is not None:
                det_rem -= solver.deterministic_time
            if st_try == cp_model.INFEASIBLE:
                minimal = trial
        core = minimal
    items = [labels[idx] for idx in core if idx in labels]
    items.sort(key=lambda kv: (kv[0].split(":")[0] in ("suc_chua", "quy_tac_cum"), kv[0]))
    return [c for c, _ in items], [m for _, m in items]


def _static_mus_checks(
    prob: _ProblemData,
    old_toi: dict[int, str],
) -> tuple[list[str], list[str], dict[str, tuple[int, ...]]]:
    codes: list[str] = []
    reasons: list[str] = []
    by_id = prob.bang.theo_id
    for i_id in prob.bat_buoc_unknown:
        codes.append(f"ngoai_bang:{i_id}")
        reasons.append(f"Không tìm thấy điểm «{i_id}» trong bảng điểm Huế.")
    existing_toi = {**{d: i for d, i in prob.ts.toi_chon if 1 <= d <= len(prob.days)}, **old_toi}
    frozen_far = {
        dc.day_idx + 1
        for dc in prob.days
        if dc.frozen_split is not None
        and any(by_id[j]["cum"] == CUM_XA for j in (*dc.frozen_split[0], *dc.frozen_split[1]))
    }
    used_days = set(existing_toi)
    eve_cands: dict[str, tuple[int, ...]] = {}
    for i_id in prob.bat_buoc_eve:
        d = by_id[i_id]
        if i_id in prob.loai_all:
            codes.extend([f"bat_buoc:{i_id}", f"khong_muon:{i_id}"])
            reasons.extend([f"Yêu cầu bắt buộc đi {d['ten']}.", f"Yêu cầu không đi / loại trừ {d['ten']}."])
            continue
        if prob.ts.han_che and (not prob.bang.toi_nhe or i_id not in prob.bang.toi_nhe):
            codes.extend([f"bat_buoc:{i_id}", f"han_che_toi:{i_id}"])
            reasons.extend([
                f"Yêu cầu bắt buộc đi {d['ten']}.",
                f"Đoàn có trẻ nhỏ hoặc người lớn tuổi không xếp hoạt động tối {d['ten']}.",
            ])
            continue
        already_ok = any(
            v == i_id and d_num not in prob.ts.toi_trong and d_num not in frozen_far
            and dung_thu(d, prob.days[d_num - 1].ngay_that) and not tam_dung(d, prob.days[d_num - 1].ngay_that)
            for d_num, v in existing_toi.items()
        )
        if already_ok:
            continue
        cands = tuple(
            dc.day_idx
            for dc in prob.days
            if (dc.day_idx + 1) not in used_days
            and (dc.day_idx + 1) not in prob.ts.toi_trong
            and (dc.day_idx + 1) not in frozen_far
            and dung_thu(d, dc.ngay_that)
            and not tam_dung(d, dc.ngay_that)
        )
        if cands:
            eve_cands[i_id] = cands
        else:
            codes.append(f"toi_khong_xep:{i_id}")
            reasons.append(f"Không có buổi tối phù hợp (đúng thứ/không trống/chưa bị giữ) cho {d['ten']}.")
    return codes, reasons, eve_cands


def _route_solution(
    prob: _ProblemData,
    chosen_by_day: list[list[str]],
    khung_cu: dict | None,
) -> tuple[list[dict] | None, dict[str, tuple[int, int]] | None, list[tuple[int, list[str]]]]:
    by_id = prob.bang.theo_id
    gio_cu = (khung_cu or {}).get("gio") or {}
    ngay: list[dict] = []
    gio: dict[str, tuple[int, int]] = {}
    bad_days: list[tuple[int, list[str]]] = []
    for dc, items in zip(prob.days, chosen_by_day):
        d_num = dc.day_idx + 1
        if dc.frozen_split is not None:
            s_ids, c_ids = list(dc.frozen_split[0]), list(dc.frozen_split[1])
            kq = toi_uu_thu_tu_ngay(
                by_id, [*s_ids, *c_ids], kieu=prob.kieu, han_che=prob.ts.han_che,
                trong_buoi=dc.trong_b, giu_sang=dc.frozen_split[0], giu_chieu=dc.frozen_split[1],
                orig_split=dc.frozen_split, phut_bang=prob.phut_bang, toa_do=prob.toa_do,
                require_strict_real=False,
            )
            if kq is None and all(j in gio_cu for j in (*s_ids, *c_ids)):
                from llm.itinerary_v2.catalog import doc_gio

                parsed = {j: doc_gio(gio_cu[j]) for j in (*s_ids, *c_ids)}
                if all(v is not None for v in parsed.values()):
                    gio.update({j: v for j, v in parsed.items() if v is not None})
                    ngay.append({"ngay": d_num, "buoi": {"sang": s_ids, "chieu": c_ids, "toi": []}})
                    continue
            if kq is None:
                bad_days.append((dc.day_idx, items))
                continue
            ngay.append({"ngay": d_num, "buoi": {"sang": s_ids, "chieu": c_ids, "toi": []}})
            gio.update(kq[2])
            continue
        kq = toi_uu_thu_tu_ngay(
            by_id, items, kieu=prob.kieu, han_che=prob.ts.han_che,
            trong_buoi=dc.trong_b, giu_sang=dc.giu_sang, giu_chieu=dc.giu_chieu,
            phut_bang=prob.phut_bang, toa_do=prob.toa_do, require_strict_real=True,
        )
        if kq is None:
            bad_days.append((dc.day_idx, items))
            continue
        s_ids, c_ids, g_day, _ = kq
        ngay.append({"ngay": d_num, "buoi": {"sang": s_ids, "chieu": c_ids, "toi": []}})
        gio.update(g_day)
    if bad_days:
        return None, None, bad_days
    return ngay, gio, []


def _solve_with_cuts(
    cp_model: Any,
    prob: _ProblemData,
    *,
    soft_bat_buoc: bool,
    hint_khung: dict | None,
    khung_cu: dict | None,
    eve_cands: dict[str, tuple[int, ...]] | None,
    deadline: float,
    workers: int,
    random_seed: int,
    max_deterministic_time: float | None = DEFAULT_CPSAT_DET_TIME,
) -> tuple[str, list[dict] | None, dict[str, tuple[int, int]] | None, dict[int, str], int]:
    model, x, e_day = _build_assignment_model(
        cp_model, prob, soft_bat_buoc=soft_bat_buoc, hint_khung=hint_khung, eve_cands=eve_cands,
    )
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = workers
    solver.parameters.random_seed = random_seed
    solver.parameters.relative_gap_limit = 0.01
    if workers > 1 and max_deterministic_time is not None:
        solver.parameters.interleave_search = True
    det_rem = max_deterministic_time
    last_status = "UNKNOWN"
    for cut_idx in range(MAX_LAZY_CUTS + 1):
        rem = deadline - time.perf_counter()
        if rem <= 0.002 or (det_rem is not None and det_rem <= 0.0):
            return "UNKNOWN", None, None, {}, cut_idx
        if det_rem is not None:
            solver.parameters.max_deterministic_time = det_rem
        st = _solve_with_monotonic_cap(solver, model, rem)
        last_status = solver.status_name(st)
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return last_status, None, None, {}, cut_idx
        if det_rem is not None:
            det_rem -= solver.deterministic_time
        chosen = [
            [prob.ids[i_k] for i_k in range(len(prob.ids)) if solver.value(x[i_k, dc.day_idx])]
            for dc in prob.days
        ]
        ngay, gio, bad = _route_solution(prob, chosen, khung_cu)
        if not bad:
            eve_pins = {d_idx + 1: i_id for (i_id, d_idx), v in e_day.items() if solver.value(v)}
            return last_status, ngay, gio, eve_pins, cut_idx
        for d_idx, items in bad:
            dc_bad = prob.days[d_idx]
            can_broadcast = not dc_bad.giu_sang and not dc_bad.giu_chieu and dc_bad.frozen_split is None
            targets = (
                [
                    dd for dd, dc_d in enumerate(prob.days)
                    if dc_d.trong_b == dc_bad.trong_b
                    and not dc_d.giu_sang and not dc_d.giu_chieu and dc_d.frozen_split is None
                ]
                if can_broadcast
                else [d_idx]
            )
            for dd in targets:
                model.add(sum(x[prob.idx_of[i_id], dd] for i_id in items) <= len(items) - 1)
    return last_status, None, None, {}, MAX_LAZY_CUTS


def _unscheduled_bat_buoc_raw(bang: BangV2, ts: ThamSoV2, bat_buoc: tuple[str, ...], khung: dict) -> list[dict]:
    if not bat_buoc:
        return []
    by_id = bang.theo_id
    da_xep = set(diem_v2(khung))
    out: list[dict] = []
    for i_id in bat_buoc:
        if i_id not in by_id:
            out.append({"diem": i_id, "ma_luat": "ngoai_bang"})
        elif i_id not in da_xep:
            d = by_id[i_id]
            ma = "khong_buoi_hop_le" if (ts.han_che and d["bac_thang"] == "nhieu") else "het_suat"
            out.append({"diem": d["ten"], "ma_luat": ma})
    return out


def _unscheduled_bat_buoc(prob: _ProblemData, khung: dict) -> list[dict]:
    return _unscheduled_bat_buoc_raw(
        prob.bang, prob.ts, (*prob.bat_buoc_unknown, *prob.bat_buoc_day, *prob.bat_buoc_eve), khung,
    )


def _build_khung_from_days(
    prob: _ProblemData,
    ngay: list[dict],
    gio: dict[str, tuple[int, int]],
    old_toi: dict[int, str],
    eve_pins: dict[int, str],
    trong: frozenset[tuple[int, str]],
) -> dict:
    merged_toi = dict(prob.ts.toi_chon)
    for d_num, i_id in eve_pins.items():
        merged_toi.setdefault(d_num, i_id)
    for d_num, i_id in old_toi.items():
        merged_toi[d_num] = i_id
    ts_eff = dataclasses.replace(prob.ts, toi_chon=tuple(sorted(merged_toi.items()))) if merged_toi else prob.ts
    used_day = {j for ng in ngay for b in BUOI_NGAY for j in ng["buoi"][b]}
    used_day_sorted = sorted(used_day)
    by_id = prob.bang.theo_id
    bi_thay: dict[str, str] = {}
    if prob.ts.han_che:
        for u in prob.uu:
            if u in by_id and by_id[u]["bac_thang"] == "nhieu" and u not in used_day:
                thay = next((v for v in used_day_sorted if by_id[v]["cum"] == by_id[u]["cum"]), None)
                if thay is None and used_day_sorted:
                    thay = used_day_sorted[0]
                if thay is not None:
                    bi_thay[u] = thay
    khung = dong_goi_khung(
        prob.bang, ts_eff, ngay, prob.ngays, gio, used_day, prob.loai_all,
        uu=prob.uu, hop_so_thich=prob.hop_so_thich, bi_thay=bi_thay, trong=trong,
    )
    khung["khong_xep"] = _unscheduled_bat_buoc(prob, khung)
    if trong:
        con = sorted(
            [d, b] for d, b in trong if 1 <= d <= prob.ts.so_ngay and b in BUOI
            and not next(x for x in khung["ngay"] if x["ngay"] == d)["buoi"][b]
        )
        if con:
            khung["buoi_trong"] = con
    return khung


def _prepare_fallback_inputs(
    bang: BangV2,
    ts: ThamSoV2,
    giu: dict[str, tuple[int, str]] | None,
    loai: frozenset[str],
    trong: frozenset[tuple[int, str]],
    locked_days: frozenset[int],
    khung_cu: dict | None,
) -> tuple[ThamSoV2, dict[str, tuple[int, str]] | None, frozenset[str], frozenset[tuple[int, str]]]:
    """Bảo toàn `locked_days` (ban ngày qua `giu`, buổi tối qua `toi_chon`, gỡ `frozen` khỏi `loai`) khi fallback."""
    id_set = {d["id"] for d in bang.diem if set(d["buoi"]) & set(BUOI_NGAY)}
    giu_merged = {
        i: v for i, v in (giu or {}).items()
        if i in id_set and i not in loai and 1 <= v[0] <= ts.so_ngay and v[1] in BUOI_NGAY
    }
    frozen, _, old_toi = _extract_locked_and_old(khung_cu, locked_days, giu_merged, ts.so_ngay, id_set)
    frozen_ids: set[str] = set()
    trong_merged = set(trong)
    for d_num, (fs, fc) in frozen.items():
        for i_id in fs:
            giu_merged[i_id] = (d_num, "sang")
            frozen_ids.add(i_id)
        for i_id in fc:
            giu_merged[i_id] = (d_num, "chieu")
            frozen_ids.add(i_id)
        if not fs:
            trong_merged.add((d_num, "sang"))
        if not fc:
            trong_merged.add((d_num, "chieu"))
    loai_eff = frozenset(loai) - frozen_ids - set(old_toi.values())
    if old_toi:
        merged_toi = dict(ts.toi_chon)
        merged_toi.update(old_toi)
        ts_eff = dataclasses.replace(ts, toi_chon=tuple(sorted(merged_toi.items())))
    else:
        ts_eff = ts
    return ts_eff, (giu_merged or None), loai_eff, frozenset(trong_merged)


def _fallback_greedy(
    bang: BangV2,
    ts: ThamSoV2,
    *,
    ngay_1_khong_xa: bool,
    ngay_bat_dau: dt.date | None,
    mua: dict | None,
    giu: dict[str, tuple[int, str]] | None,
    loai: frozenset[str],
    trong: frozenset[tuple[int, str]],
    solver_status: str,
    fallback_reason: str,
    t0: float,
    bat_buoc: tuple[str, ...] = (),
    locked_days: frozenset[int] = frozenset(),
    khung_cu: dict | None = None,
    mus_codes: list[str] | None = None,
    mus_reasons: list[str] | None = None,
    khong_xep: list[dict] | None = None,
    lazy_cuts: int = 0,
) -> dict:
    ts_eff, giu_eff, loai_eff, trong_eff = _prepare_fallback_inputs(
        bang, ts, giu, loai, trong, locked_days, khung_cu,
    )
    khung = xep_v2(
        bang, ts_eff, ngay_1_khong_xa=ngay_1_khong_xa, ngay_bat_dau=ngay_bat_dau,
        mua=mua, giu=giu_eff, loai=loai_eff, trong=trong_eff,
    )
    if khong_xep is not None:
        khung["khong_xep"] = list(khong_xep)
    elif bat_buoc:
        khung["khong_xep"] = _unscheduled_bat_buoc_raw(bang, ts, bat_buoc, khung)
    if trong_eff:
        con = sorted(
            [d, b] for d, b in trong_eff if 1 <= d <= ts.so_ngay and b in BUOI
            and not next(x for x in khung["ngay"] if x["ngay"] == d)["buoi"][b]
        )
        if con:
            khung["buoi_trong"] = con
    khung["planner_meta"] = {
        "engine_requested": "cpsat",
        "engine_used": "greedy_v2",
        "solver_status": solver_status,
        "fallback_reason": fallback_reason,
        "solve_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "mus_codes": list(mus_codes or ()),
        "mus_reasons": list(mus_reasons or ()),
        "lazy_cuts": lazy_cuts,
    }
    return khung


def _append_missing_eve_mus(
    prob: _ProblemData,
    eve_cands: dict[str, tuple[int, ...]],
    khung: dict,
    mus_codes: list[str],
    mus_reasons: list[str],
) -> None:
    if not eve_cands:
        return
    da_xep = set(diem_v2(khung))
    existing = set(mus_codes)
    for i_id in eve_cands:
        if i_id not in da_xep and f"toi_khong_xep:{i_id}" not in existing:
            mus_codes.append(f"toi_khong_xep:{i_id}")
            mus_reasons.append(
                f"Không có buổi tối phù hợp (tránh ngày đi cụm xa/đã khóa/trống) cho {prob.bang.theo_id[i_id]['ten']}."
            )
            existing.add(f"toi_khong_xep:{i_id}")


def _solve_cpsat_body(
    cp_model: Any,
    bang: BangV2,
    ts: ThamSoV2,
    *,
    ngay_1_khong_xa: bool,
    ngay_bat_dau: dt.date | None,
    mua: dict | None,
    giu: dict[str, tuple[int, str]] | None,
    loai: frozenset[str],
    trong: frozenset[tuple[int, str]],
    bat_buoc: tuple[str, ...],
    locked_days: frozenset[int],
    khung_cu: dict | None,
    phut_bang: dict[str, int] | None,
    toa_do: dict[str, tuple[float, float] | None] | None,
    max_time_in_seconds: float,
    max_deterministic_time: float | None,
    random_seed: int,
    num_search_workers: int | None,
    t0: float,
    fb_kw: dict[str, Any],
) -> dict:
    prob, old_toi = _build_problem(
        bang, ts, ngay_1_khong_xa=ngay_1_khong_xa, ngay_bat_dau=ngay_bat_dau, mua=mua,
        giu=giu, loai_all=loai, trong=trong, bat_buoc=bat_buoc, locked_days=locked_days,
        khung_cu=khung_cu, phut_bang=phut_bang, toa_do=toa_do,
    )
    mus_codes, mus_reasons, eve_cands = _static_mus_checks(prob, old_toi)
    hint = xep_v2(
        bang, ts, ngay_1_khong_xa=ngay_1_khong_xa, ngay_bat_dau=ngay_bat_dau,
        mua=mua, giu=prob.giu_all or None, loai=loai, trong=trong,
    )
    # Mặc định 1 worker (tránh vọt đuôi 2,3–4,86s của OR-Tools 9.15 ở n=7 khi workers=2);
    # nếu caller truyền tường minh vẫn kẹp trần `min(2, cpu_count)`.
    max_workers = min(2, os.cpu_count() or 1)
    workers = 1 if num_search_workers is None else max(1, min(max_workers, int(num_search_workers)))
    headroom = min(HEADROOM_SECONDS, max_time_in_seconds * 0.2)
    hard_deadline = t0 + max_time_in_seconds
    deadline = hard_deadline - headroom
    status, ngay, gio, eve_pins, cuts = _solve_with_cuts(
        cp_model, prob, soft_bat_buoc=False, hint_khung=hint, khung_cu=khung_cu,
        eve_cands=eve_cands, deadline=deadline, workers=workers, random_seed=random_seed,
        max_deterministic_time=max_deterministic_time,
    )
    engine_used = "cpsat"
    fallback_reason: str | None = None
    if status == "INFEASIBLE":
        mus_rem = min(MUS_BUDGET_SECONDS, max(0.0, hard_deadline - time.perf_counter()))
        mus_det = None if max_deterministic_time is None else min(MUS_DET_TIME, max_deterministic_time)
        c_mus, r_mus = _extract_mus(
            cp_model, prob, random_seed, eve_cands=eve_cands,
            max_time_in_seconds=mus_rem, max_deterministic_time=mus_det,
        )
        mus_codes.extend(c_mus)
        mus_reasons.extend(r_mus)
        if not mus_reasons:
            mus_codes.append("infeasible")
            mus_reasons.append("Các ràng buộc hiện tại mâu thuẫn nhau nên không thể xếp đủ cùng lúc.")
        rel_rem = min(RELAXED_BUDGET_SECONDS, max(0.0, hard_deadline - time.perf_counter()))
        rel_deadline = time.perf_counter() + rel_rem
        rel_det = None if max_deterministic_time is None else min(RELAXED_DET_TIME, max_deterministic_time)
        r_st, ngay, gio, eve_pins, r_cuts = _solve_with_cuts(
            cp_model, prob, soft_bat_buoc=True, hint_khung=hint, khung_cu=khung_cu,
            eve_cands=eve_cands, deadline=rel_deadline, workers=1, random_seed=random_seed,
            max_deterministic_time=rel_det,
        )
        cuts += r_cuts
        if ngay is not None and gio is not None and r_st in ("OPTIMAL", "FEASIBLE"):
            engine_used = "cpsat_relaxed"
            fallback_reason = "infeasible_relaxed"
        else:
            return _fallback_greedy(
                bang, ts, solver_status="INFEASIBLE", fallback_reason="infeasible_greedy_fallback",
                mus_codes=mus_codes, mus_reasons=mus_reasons, lazy_cuts=cuts, **fb_kw,
            )
    elif ngay is None or gio is None:
        reason = (
            "lazy_cuts_exhausted"
            if cuts >= MAX_LAZY_CUTS and status in ("OPTIMAL", "FEASIBLE")
            else "timeout_or_unsolved"
        )
        return _fallback_greedy(
            bang, ts, solver_status=status, fallback_reason=reason,
            mus_codes=mus_codes, mus_reasons=mus_reasons, lazy_cuts=cuts, **fb_kw,
        )

    khung = _build_khung_from_days(prob, ngay, gio, old_toi, eve_pins, trong)
    loi = kiem_khung_v2(bang, khung)
    if loi:
        return _fallback_greedy(
            bang, ts, solver_status=status, fallback_reason=f"validator_rejected:{','.join(sorted(set(loi)))}",
            mus_codes=mus_codes, mus_reasons=mus_reasons, lazy_cuts=cuts, **fb_kw,
        )
    _append_missing_eve_mus(prob, eve_cands, khung, mus_codes, mus_reasons)
    khung["planner_meta"] = {
        "engine_requested": "cpsat",
        "engine_used": engine_used,
        "solver_status": status,
        "fallback_reason": fallback_reason,
        "solve_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "mus_codes": mus_codes,
        "mus_reasons": mus_reasons,
        "lazy_cuts": cuts,
    }
    return khung


def solve_cpsat(
    bang: BangV2,
    ts: ThamSoV2,
    ngay_1_khong_xa: bool = True,
    ngay_bat_dau: dt.date | None = None,
    mua: dict | None = None,
    giu: dict[str, tuple[int, str]] | None = None,
    loai: frozenset[str] = frozenset(),
    trong: frozenset[tuple[int, str]] = frozenset(),
    *,
    bat_buoc: tuple[str, ...] = (),
    locked_days: frozenset[int] = frozenset(),
    khung_cu: dict | None = None,
    phut_bang: dict[str, int] | None = None,
    toa_do: dict[str, tuple[float, float] | None] | None = None,
    max_time_in_seconds: float = DEFAULT_CPSAT_TIMEOUT_S,
    max_deterministic_time: float | None = DEFAULT_CPSAT_DET_TIME,
    random_seed: int = DEFAULT_CPSAT_SEED,
    num_search_workers: int | None = None,
) -> dict:
    """Giải lịch trình TD-OPTW bằng OR-Tools CP-SAT; fallback mượt về `xep_v2` khi thiếu gói/quá giờ/lỗi."""
    loai_eff = frozenset(loai) | frozenset(i for i in ts.loai_tru if i in bang.theo_id)
    cp_model = _load_cp_model()
    t0 = time.perf_counter()
    fb_kw: dict[str, Any] = dict(
        ngay_1_khong_xa=ngay_1_khong_xa, ngay_bat_dau=ngay_bat_dau, mua=mua, giu=giu,
        loai=loai_eff, trong=trong, bat_buoc=bat_buoc, locked_days=locked_days, khung_cu=khung_cu, t0=t0,
    )
    if cp_model is None:
        return _fallback_greedy(bang, ts, solver_status="UNAVAILABLE", fallback_reason="ortools_missing", **fb_kw)
    if math.isnan(max_time_in_seconds) or max_time_in_seconds <= 0.002 or (
        max_deterministic_time is not None and (math.isnan(max_deterministic_time) or max_deterministic_time <= 0.0)
    ):
        return _fallback_greedy(bang, ts, solver_status="UNKNOWN", fallback_reason="timeout_budget", **fb_kw)
    try:
        return _solve_cpsat_body(
            cp_model, bang, ts, ngay_1_khong_xa=ngay_1_khong_xa, ngay_bat_dau=ngay_bat_dau,
            mua=mua, giu=giu, loai=loai_eff, trong=trong, bat_buoc=bat_buoc, locked_days=locked_days,
            khung_cu=khung_cu, phut_bang=phut_bang, toa_do=toa_do, max_time_in_seconds=max_time_in_seconds,
            max_deterministic_time=max_deterministic_time, random_seed=random_seed,
            num_search_workers=num_search_workers, t0=t0, fb_kw=fb_kw,
        )
    except Exception as exc:
        logger.warning("CP-SAT gặp lỗi %s: %s — fail-open về greedy_v2.", type(exc).__name__, exc)
        return _fallback_greedy(
            bang, ts, solver_status="ERROR", fallback_reason=f"exception:{type(exc).__name__}", **fb_kw,
        )
