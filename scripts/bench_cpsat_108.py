"""Đo đối chứng $0 USD trên 108 cấu hình + 14 phiên đa lượt: `greedy_v2` vs `b1_lite` vs `cpsat`.

Lưu kết quả JSON tại `data/kiem_chung_pa3_2026-12-17/bench_cpsat_108.json` (tự động trỏ về
cây chính khi chạy trong git worktree). Không gọi mạng, không bật Qdrant, không đọc `.env`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import itertools
import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from llm import distances as kc  # noqa: E402
from llm import itinerary_v2 as lt2  # noqa: E402
from llm import schedule_edit as sl  # noqa: E402
from llm.itinerary_v2.planner import DEFAULT_CPSAT_DET_TIME, DEFAULT_CPSAT_SEED, DEFAULT_CPSAT_TIMEOUT_S  # noqa: E402

# Lưới 108 cấu hình phân biệt hoàn toàn: 6 số ngày × 3 hồ sơ (nhịp/hạn chế) × 6 bộ sở thích = 108.
# Bao phủ ngày lẻ 1, ngưỡng cụm xa 2->3, dài ngày 5 và trần 7; chứa lát 36 cấu hình (2/3/5 × can_bang/kham_pha × 6).
DAYS_6 = (1, 2, 3, 4, 5, 7)
PROFILES_3 = (
    ("can_bang", 0, False),
    ("kham_pha", 0, False),
    ("nhe_nhang", 1, False),
)
INTERESTS_6: tuple[tuple[str, ...], ...] = (
    (),
    ("di_tich",),
    ("thien_nhien",),
    ("am_thuc",),
    ("di_tich", "thien_nhien"),
    ("di_tich", "le_hoi_nghe_thuat"),
)
# Bổ sung lát phủ nhe_nhang (đoàn thường) + so_ngay=6 để mọi giá trị 1..7 và 3 nhịp đều được kiểm.
EXTRA_CONFIGS = [
    (6, kieu, te, lt_, st)
    for (kieu, te, lt_), st in itertools.product(PROFILES_3, INTERESTS_6)
] + [
    (n, "nhe_nhang", 0, False, st)
    for n, st in itertools.product((1, 2, 3, 4, 5, 6, 7), INTERESTS_6)
]
DEFAULT_BASE_DATE = dt.date(2026, 12, 18)


def _find_main_repo() -> Path:
    if (REPO_ROOT / "data").is_dir():
        return REPO_ROOT
    try:
        out = subprocess.check_output(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "--git-common-dir"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        common = Path(out)
        if not common.is_absolute():
            common = (REPO_ROOT / common).resolve()
        candidate = common.parent
        if (candidate / "data").is_dir():
            return candidate
    except (OSError, subprocess.SubprocessError):
        pass
    return REPO_ROOT


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return round(sorted_vals[0], 2)
    idx = (len(sorted_vals) - 1) * (pct / 100.0)
    lo = int(idx)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return round(sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * frac, 2)


def _pair_km(bkc: kc.BangKhoangCach, by_id: dict, a: str, b: str, km_cum: dict[tuple[str, str], float]) -> float:
    entry = bkc.cap.get(f"{a}|{b}") or bkc.cap.get(f"{b}|{a}")
    if entry is not None:
        return float(entry["km"])
    if a in bkc.toa_do and b in bkc.toa_do:
        return kc.uoc_tinh_haversine(*bkc.toa_do[a], *bkc.toa_do[b])[0]
    key = (by_id[a]["cum"], by_id[b]["cum"])
    return km_cum.get(key, 3.0 if key[0] == key[1] else 7.0)


def _cluster_avg_km(bkc: kc.BangKhoangCach, by_id: dict) -> dict[tuple[str, str], float]:
    buckets: dict[tuple[str, str], list[float]] = {}
    for khoa, val in bkc.cap.items():
        a, b = khoa.split("|")
        if a in by_id and b in by_id:
            buckets.setdefault((by_id[a]["cum"], by_id[b]["cum"]), []).append(float(val["km"]))
    return {k: sum(v) / len(v) for k, v in buckets.items()}


def _measure_khung(
    bang: lt2.BangV2,
    bkc: kc.BangKhoangCach,
    phut_bang: dict[str, int],
    km_cum: dict[tuple[str, str], float],
    khung: dict,
    ts: lt2.ThamSoV2,
) -> dict:
    by_id = bang.theo_id
    loi = lt2.kiem_khung_v2(bang, khung)
    km = 0.0
    mins = 0
    river = 0
    cross_cluster = 0
    day_pts = 0
    legs = 0
    for ng in khung["ngay"]:
        seq = ng["buoi"]["sang"] + ng["buoi"]["chieu"]
        day_pts += len(seq)
        for a, b in zip(seq, seq[1:]):
            legs += 1
            km += _pair_km(bkc, by_id, a, b, km_cum)
            m = lt2.phut_di_thuc(by_id[a], by_id[b], phut_bang=phut_bang)
            mins += m if m is not None else (lt2.phut_di(by_id[a], by_id[b]) or lt2.DI_CUM_KE)
            river += int(lt2.la_qua_song(by_id[a], by_id[b]))
            cross_cluster += int(by_id[a]["cum"] != by_id[b]["cum"])
    all_ids = set(lt2.diem_v2(khung))
    heavy_stairs = sum(1 for i in all_ids if by_id[i]["bac_thang"] == "nhieu")
    khoa = list(ts.so_thich) or ["chung"]
    top1_ok = 0
    top1_tot = 0
    for s in khoa:
        dau = next(
            (
                i for i in bang.uu_tien.get(s, [])
                if i in by_id
                and (by_id[i]["cum"] != lt2.CUM_XA or ts.so_ngay >= 3)
                and not (ts.han_che and by_id[i]["bac_thang"] == "nhieu")
            ),
            None,
        )
        if dau is not None:
            top1_tot += 1
            top1_ok += int(dau in all_ids)
    return {
        "n_loi": len(loi),
        "loi": loi,
        "km": km,
        "mins": mins,
        "river": river,
        "cross_cluster": cross_cluster,
        "day_pts": day_pts,
        "legs": legs,
        "heavy_stairs_violation": int(ts.han_che and heavy_stairs > 0),
        "top1_ok": top1_ok,
        "top1_tot": top1_tot,
    }


def _summarize(rows: list[dict], baseline: dict | None = None) -> dict:
    n = len(rows)
    ms_sorted = sorted(r["ms"] for r in rows)
    tot_km = sum(r["km"] for r in rows)
    tot_min = sum(r["mins"] for r in rows)
    tot_riv = sum(r["river"] for r in rows)
    tot_pts = sum(r["day_pts"] for r in rows)
    tot_legs = sum(r["legs"] for r in rows)
    tot_cc = sum(r["cross_cluster"] for r in rows)
    statuses = Counter(r["status"] for r in rows)
    engines_used = Counter(r["engine_used"] for r in rows)
    out = {
        "n": n,
        "validator_errors": sum(r["n_loi"] for r in rows),
        "heavy_stairs_violations": sum(r["heavy_stairs_violation"] for r in rows),
        "total_day_places": tot_pts,
        "avg_day_places": round(tot_pts / n, 2) if n else 0.0,
        "total_legs": tot_legs,
        "total_km": round(tot_km, 2),
        "km_per_leg": round(tot_km / tot_legs, 2) if tot_legs else 0.0,
        "km_per_place": round(tot_km / tot_pts, 2) if tot_pts else 0.0,
        "total_osrm_min": tot_min,
        "min_per_leg": round(tot_min / tot_legs, 2) if tot_legs else 0.0,
        "river_crossings": tot_riv,
        "cross_cluster_legs": tot_cc,
        "top1_hit": f"{sum(r['top1_ok'] for r in rows)}/{sum(r['top1_tot'] for r in rows)}",
        "p50_ms": _percentile(ms_sorted, 50),
        "p95_ms": _percentile(ms_sorted, 95),
        "max_ms": round(ms_sorted[-1], 2) if ms_sorted else 0.0,
        "status_counts": dict(statuses),
        "engine_used_counts": dict(engines_used),
        "fallback_count": sum(1 for r in rows if r["fallback"]),
    }
    if baseline is not None:
        b_km, b_min, b_riv = baseline["total_km"], baseline["total_osrm_min"], baseline["river_crossings"]
        b_kpl = baseline["km_per_leg"]
        out["delta_km_pct"] = round((tot_km - b_km) / b_km * 100.0, 2) if b_km else 0.0
        out["delta_km_per_leg_pct"] = round((out["km_per_leg"] - b_kpl) / b_kpl * 100.0, 2) if b_kpl else 0.0
        out["delta_min_pct"] = round((tot_min - b_min) / b_min * 100.0, 2) if b_min else 0.0
        out["delta_river_pct"] = round((tot_riv - b_riv) / b_riv * 100.0, 2) if b_riv else 0.0
        out["delta_places_pct"] = round(
            (tot_pts - baseline["total_day_places"]) / baseline["total_day_places"] * 100.0, 2
        ) if baseline["total_day_places"] else 0.0
    return out


def _run_grid(
    configs: list[tuple],
    bang: lt2.BangV2,
    bkc: kc.BangKhoangCach,
    phut_bang: dict[str, int],
    km_cum: dict[tuple[str, str], float],
    *,
    max_time_s: float = DEFAULT_CPSAT_TIMEOUT_S,
    max_det_time: float | None = DEFAULT_CPSAT_DET_TIME,
) -> tuple[dict[str, list[dict]], dict[str, dict]]:
    results: dict[str, list[dict]] = {eng: [] for eng in lt2.VALID_PLANNER_ENGINES}
    # Warm-up 1 lượt để không tính chi phí import lười `ortools` vào cấu hình đầu tiên.
    lt2.plan_itinerary(
        bang, lt2.ThamSoV2(2, kieu_di="can_bang"), engine="cpsat", phut_bang=phut_bang,
        max_time_in_seconds=max_time_s, max_deterministic_time=max_det_time, random_seed=DEFAULT_CPSAT_SEED,
    )
    for n, kieu, te, lt_, st in configs:
        ts = lt2.ThamSoV2(n, tre_em=te, lon_tuoi=lt_, kieu_di=kieu, so_thich=st)
        for eng in lt2.VALID_PLANNER_ENGINES:
            t0 = time.perf_counter()
            khung = lt2.plan_itinerary(
                bang, ts, engine=eng, phut_bang=phut_bang,
                max_time_in_seconds=max_time_s, max_deterministic_time=max_det_time, random_seed=DEFAULT_CPSAT_SEED,
            )
            ms = (time.perf_counter() - t0) * 1000.0
            meta = khung.get("planner_meta") or {}
            m = _measure_khung(bang, bkc, phut_bang, km_cum, khung, ts)
            m.update({
                "cfg": {"so_ngay": n, "kieu_di": kieu, "tre_em": te, "lon_tuoi": lt_, "so_thich": list(st)},
                "ms": ms,
                "status": meta.get("solver_status", "GREEDY"),
                "engine_used": meta.get("engine_used", "greedy_v2"),
                "fallback": bool(meta.get("fallback_reason")),
            })
            results[eng].append(m)
    base_sum = _summarize(results["greedy_v2"])
    summaries = {
        "greedy_v2": base_sum,
        "b1_lite": _summarize(results["b1_lite"], base_sum),
        "cpsat": _summarize(results["cpsat"], base_sum),
    }
    return results, summaries


def _session_ts(sess: dict) -> tuple[lt2.ThamSoV2, dt.date | None, dict]:
    turns = sess["turns"]
    t1 = turns[0]
    truong = (t1.get("payload") or {}).get("truong")
    hard = dict((t1.get("constraint_ledger") or {}).get("hard") or {})
    if truong:
        offset = int(truong.get("ngay_di_offset") or 0)
        ngay_di = DEFAULT_BASE_DATE + dt.timedelta(days=offset) if offset else None
        return lt2.tu_truong(truong), ngay_di, hard
    for t in turns:
        if t["action"] == "confirm_lap_lich_nhap":
            hard = dict((t.get("constraint_ledger") or {}).get("hard") or {})
            break
    ts = lt2.ThamSoV2(
        so_ngay=int(hard.get("so_ngay", sess["target_days"])),
        tre_em=int(hard.get("tre_em", 0)),
        lon_tuoi=bool(hard.get("lon_tuoi", False)),
        kieu_di=hard.get("kieu_di"),
        so_thich=tuple(hard.get("so_thich") or ()),
        ngan_sach=hard.get("ngan_sach"),
    )
    return ts, DEFAULT_BASE_DATE, hard


def _run_sessions_14(
    sessions_path: Path,
    bang: lt2.BangV2,
    phut_bang: dict[str, int],
    *,
    max_time_s: float = DEFAULT_CPSAT_TIMEOUT_S,
    max_det_time: float | None = DEFAULT_CPSAT_DET_TIME,
) -> dict:
    if not sessions_path.is_file():
        return {"status": "missing_file", "path": str(sessions_path), "n": 0}
    raw = json.loads(sessions_path.read_text(encoding="utf-8"))
    by_id = bang.theo_id
    rows = []
    for sess in raw["sessions"]:
        ts, ngay_di, hard = _session_ts(sess)
        t0 = time.perf_counter()
        k = lt2.plan_itinerary(
            bang, ts, ngay_bat_dau=ngay_di, engine="cpsat", phut_bang=phut_bang,
            max_time_in_seconds=max_time_s, max_deterministic_time=max_det_time, random_seed=DEFAULT_CPSAT_SEED,
        )
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        loi = lt2.kiem_khung_v2(bang, k)
        heavy = sum(1 for i in lt2.diem_v2(k) if by_id[i]["bac_thang"] == "nhieu")
        max_slot = max(len(ng["buoi"][b]) for ng in k["ngay"] for b in lt2.BUOI_NGAY)
        # Kiểm tra khóa ngày 1 khi lập lại lịch với `locked_days={1}` và `khung_cu=k`.
        d1_before = (list(k["ngay"][0]["buoi"]["sang"]), list(k["ngay"][0]["buoi"]["chieu"]))
        k_lock = lt2.plan_itinerary(
            bang, ts, ngay_bat_dau=ngay_di, engine="cpsat", locked_days={1}, khung_cu=k,
            phut_bang=phut_bang, max_time_in_seconds=max_time_s, max_deterministic_time=max_det_time,
            random_seed=DEFAULT_CPSAT_SEED,
        )
        d1_after = (list(k_lock["ngay"][0]["buoi"]["sang"]), list(k_lock["ngay"][0]["buoi"]["chieu"]))
        lock_ok = d1_before == d1_after and not lt2.kiem_khung_v2(bang, k_lock)
        # Kiểm tra tương thích ngược với `schedule_edit` (lưu khung + bỏ 1 điểm nếu có >= 2 điểm).
        edit_ok = True
        luu = sl.luu_tu_lich(k, ngay_di.isoformat() if ngay_di else None, None)
        day_ids = lt2.diem_ban_ngay(k)
        if len(day_ids) >= 2:
            kq_edit = sl.ap(bang, luu, [sl.HanhDong(loai="bo_diem", ten=by_id[day_ids[-1]]["ten"])])
            edit_ok = not lt2.kiem_khung_v2(bang, kq_edit["khung"])
        rows.append({
            "session_id": sess["session_id"],
            "so_ngay": ts.so_ngay,
            "mode": sess["initial_mode"],
            "ms": ms,
            "status": (k.get("planner_meta") or {}).get("solver_status"),
            "engine_used": (k.get("planner_meta") or {}).get("engine_used"),
            "validator_ok": not loi,
            "loi": loi,
            "stairs_ok": not (hard.get("forbid_bac_thang_nhieu") and heavy > 0),
            "slot_cap_ok": max_slot <= int(hard.get("max_day_items_per_slot", lt2.TOI_DA_BUOI)),
            "lock_day1_ok": lock_ok,
            "schedule_edit_ok": edit_ok,
        })
    return {
        "status": "ok",
        "note": "Kiểm offline $0 phần tạo lịch khởi tạo + khóa ngày 1 + tương thích schedule_edit (không gọi LLM).",
        "n": len(rows),
        "validator_pass": sum(r["validator_ok"] for r in rows),
        "stairs_pass": sum(r["stairs_ok"] for r in rows),
        "slot_cap_pass": sum(r["slot_cap_ok"] for r in rows),
        "lock_day1_violations": sum(not r["lock_day1_ok"] for r in rows),
        "schedule_edit_pass": sum(r["schedule_edit_ok"] for r in rows),
        "rows": rows,
    }


def _print_table(title: str, summaries: dict[str, dict]) -> None:
    print(f"\n=== {title} ===")
    hdr = (
        f"{'Engine':10s} | {'Lỗi':>3s} | {'Điểm/lịch':>9s} | {'Tổng km':>8s} | {'Δkm%':>7s} | "
        f"{'km/chặng':>8s} | {'Tổng phút':>9s} | {'Δp%':>7s} | {'Qua sông':>8s} | {'Δsông%':>7s} | "
        f"{'p50':>6s} | {'p95':>6s} | {'max':>6s} | {'Trạng thái'}"
    )
    print(hdr)
    print("-" * len(hdr))
    for eng in lt2.VALID_PLANNER_ENGINES:
        s = summaries[eng]
        dkm = f"{s.get('delta_km_pct', 0.0):+.1f}%" if eng != "greedy_v2" else "—"
        dm = f"{s.get('delta_min_pct', 0.0):+.1f}%" if eng != "greedy_v2" else "—"
        dr = f"{s.get('delta_river_pct', 0.0):+.1f}%" if eng != "greedy_v2" else "—"
        print(
            f"{eng:10s} | {s['validator_errors']:3d} | {s['avg_day_places']:9.2f} | {s['total_km']:8.1f} | "
            f"{dkm:>7s} | {s['km_per_leg']:8.2f} | {s['total_osrm_min']:9d} | {dm:>7s} | "
            f"{s['river_crossings']:8d} | {dr:>7s} | {s['p50_ms']:6.1f} | {s['p95_ms']:6.1f} | "
            f"{s['max_ms']:6.1f} | {s['status_counts']} (fb={s['fallback_count']})"
        )


def main() -> int:
    main_repo = _find_main_repo()
    parser = argparse.ArgumentParser(description="Đo đối chứng $0 bộ lập lịch trên 108 cấu hình.")
    parser.add_argument("--data-dir", type=Path, default=main_repo / "data")
    parser.add_argument("--out", type=Path, default=main_repo / "data/kiem_chung_pa3_2026-12-17/bench_cpsat_108.json")
    parser.add_argument("--max-deterministic-time", type=float, default=DEFAULT_CPSAT_DET_TIME)
    parser.add_argument("--max-time-in-seconds", type=float, default=DEFAULT_CPSAT_TIMEOUT_S)
    args = parser.parse_args()

    lt_dir = args.data_dir / "phase_9/lich_trinh"
    bang = lt2.nap_bang_v2(lt_dir / "diem_v17.json")
    bkc = kc.nap_bang(lt_dir / "khoang_cach_v1.json", lt_dir / "diem_v17.json", lt_dir / "diem_toa_do_v12.json")
    phut_bang = lt2.bu_phut_khu(bang, kc.bang_phut(bkc))
    lt2.dat_phut_khu(phut_bang)
    km_cum = _cluster_avg_km(bkc, bang.theo_id)

    configs_108 = [
        (n, kieu, te, lt_, st)
        for n, (kieu, te, lt_), st in itertools.product(DAYS_6, PROFILES_3, INTERESTS_6)
    ]
    assert len(configs_108) == 108
    rows_108, sum_108 = _run_grid(
        configs_108, bang, bkc, phut_bang, km_cum,
        max_time_s=args.max_time_in_seconds, max_det_time=args.max_deterministic_time,
    )

    # Lát 36 cấu hình gốc (2/3/5 ngày × can_bang/kham_pha × 6 sở thích).
    def _is_36(r: dict) -> bool:
        c = r["cfg"]
        return c["so_ngay"] in (2, 3, 5) and c["tre_em"] == 0 and c["kieu_di"] in ("can_bang", "kham_pha")

    base_36 = _summarize([r for r in rows_108["greedy_v2"] if _is_36(r)])
    sum_36 = {
        "greedy_v2": base_36,
        "b1_lite": _summarize([r for r in rows_108["b1_lite"] if _is_36(r)], base_36),
        "cpsat": _summarize([r for r in rows_108["cpsat"] if _is_36(r)], base_36),
    }
    _, sum_extra = _run_grid(
        EXTRA_CONFIGS, bang, bkc, phut_bang, km_cum,
        max_time_s=args.max_time_in_seconds, max_det_time=args.max_deterministic_time,
    )

    sessions_path = args.data_dir / "thuc_nghiem_chuong4_2026-12-09/truc3_agent/m_sessions_14.json"
    sessions_14 = _run_sessions_14(
        sessions_path, bang, phut_bang,
        max_time_s=args.max_time_in_seconds, max_det_time=args.max_deterministic_time,
    )

    _print_table("Lưới 108 cấu hình (1/2/3/4/5/7 ngày × 3 hồ sơ × 6 sở thích)", sum_108)
    _print_table("Lát 36 cấu hình (2/3/5 ngày × can_bang/kham_pha × 6 sở thích)", sum_36)
    _print_table(f"Lát bổ sung ({len(EXTRA_CONFIGS)} cấu hình: 6 ngày + nhe_nhang thường)", sum_extra)
    sess_brief = {k: v for k, v in sessions_14.items() if k != "rows"}
    print(f"\n=== 14 phiên đa lượt (offline) ===\n{json.dumps(sess_brief, ensure_ascii=False)}")

    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).astimezone().isoformat(),
        "cost_usd": 0.0,
        "solver_params": {
            "max_deterministic_time": args.max_deterministic_time,
            "max_time_in_seconds": args.max_time_in_seconds,
            "random_seed": DEFAULT_CPSAT_SEED,
            "num_search_workers": 1,
        },
        "grid_108_spec": {
            "so_ngay": list(DAYS_6),
            "profiles": [list(p) for p in PROFILES_3],
            "so_thich": [list(s) for s in INTERESTS_6],
        },
        "summary_108": sum_108,
        "summary_36_slice": sum_36,
        "summary_extra": sum_extra,
        "sessions_14": sessions_14,
        "rows_108": rows_108,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nĐã lưu: {args.out}")
    lt2.dat_phut_khu(None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
