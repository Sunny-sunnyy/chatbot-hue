"""Bộ kiểm độc lập toàn khung lịch v2 (`kiem_khung_v2`) và kiểm tra nhịp/khu từng ngày."""
import datetime as dt
import re

from llm.itinerary_v1 import BUOI, CUM_KE, CUM_XA
from llm.itinerary_v2 import catalog
from llm.itinerary_v2.catalog import (
    BUOI_NGAY,
    CUM_TOI,
    GIO_BAT_DAU,
    GIO_KET_CHIEU_DAY,
    GIO_KET_SANG_DAY,
    HAN_CHE_BUOI_DAY,
    HAN_CHE_KET_CHIEU,
    HAN_CHE_KET_SANG,
    HAN_CHE_NGAY_DAY,
    KHE_TOI,
    MUC_HAN_CHE,
    NGHI_TRUA,
    NHAN_BUOI,
    NHAN_KIEU_DI,
    PHUT,
    QUY,
    TOI_DA_BUOI,
    TRAN_PHUT_KHU,
    BangV2,
    dung_thu,
    nghi_trua,
    phut_di,
    phut_noi,
    ra_phut,
    tam_dung,
)


def _check_evening(by_id: dict, ng: dict, bang: BangV2, han_che: bool, loi: list[str]) -> None:
    toi = ng["buoi"].get("toi") or []
    if len(toi) > 1 or (toi and han_che and not all(j in bang.toi_nhe or by_id[j].get("la_quan") for j in toi)):
        loi.append("toi_qua_day")
    for j in toi:
        if "toi" not in by_id[j]["buoi"] or (not by_id[j].get("la_quan") and by_id[j]["cum"] not in CUM_TOI):
            loi.append("toi_sai_diem")
        if any(by_id[x]["cum"] == CUM_XA for b in BUOI_NGAY for x in ng["buoi"][b]):
            loi.append("toi_ngay_xa")


def _check_day_times(by_id: dict, ng: dict, gio_k: dict, khu: bool, loi: list[str]) -> None:
    for b in BUOI_NGAY:
        truoc = None
        for j in ng["buoi"][b]:
            if j not in gio_k:
                loi.append("thieu_gio")
                continue
            s, e = (ra_phut(x.strip()) for x in gio_k[j].split("–"))
            gio_mo = by_id[j].get("gio_mo")
            in_open = not gio_mo or any(ra_phut(o) <= s and e <= ra_phut(c) for o, c in gio_mo)
            if e - s != PHUT[by_id[j]["thoi_luong"]] or not in_open:
                loi.append("ngoai_gio_mo")
            if b == "chieu" and s < GIO_BAT_DAU["kham_pha"]["chieu"]:
                loi.append("gio_buoi_sai")
            if truoc is not None and s < truoc[1] + (phut_noi(by_id[truoc[0]], by_id[j], khu) or 0):
                loi.append("gio_chong")
            truoc = (j, e)
    sang, chieu = ng["buoi"]["sang"], ng["buoi"]["chieu"]
    if sang and chieu and sang[-1] in gio_k and chieu[0] in gio_k:
        if ra_phut(gio_k[sang[-1]].split("–")[1].strip()) > ra_phut(gio_k[chieu[0]].split("–")[0].strip()):
            loi.append("sang_chong_chieu")


def _check_dense_day(
    by_id: dict,
    ng: dict,
    gio_k: dict,
    khu: bool,
    ket_sang: int,
    ket_chieu: int,
    loi: list[str],
) -> None:
    sang, chieu = ng["buoi"]["sang"], ng["buoi"]["chieu"]
    nghi = (nghi_trua(by_id[sang[-1]], by_id[chieu[0]], khu) if sang and chieu else None) or NGHI_TRUA
    if sang and chieu and sang[-1] in gio_k and chieu[0] in gio_k:
        if ra_phut(gio_k[sang[-1]].split("–")[1].strip()) + nghi > ra_phut(gio_k[chieu[0]].split("–")[0].strip()):
            loi.append("day_qua_gio")
    if khu and sang and chieu:
        m = phut_noi(by_id[sang[-1]], by_id[chieu[0]], True)
        if m is None or m > TRAN_PHUT_KHU:
            loi.append("khu_qua_xa")
    if chieu and chieu[-1] in gio_k and ra_phut(gio_k[chieu[-1]].split("–")[1].strip()) > ket_chieu:
        loi.append("day_qua_gio")
    if sang and sang[-1] in gio_k and ra_phut(gio_k[sang[-1]].split("–")[1].strip()) > ket_sang:
        loi.append("day_qua_gio")


def _check_day_sessions(
    by_id: dict,
    ng: dict,
    ts: dict,
    n: int,
    han_che: bool,
    day: bool,
    khu: bool,
    loi: list[str],
) -> tuple[list[str], int]:
    cums: list[str] = []
    so = 0
    for b in BUOI_NGAY:
        ids = ng["buoi"][b]
        so += len(ids)
        for id_ in ids:
            d = by_id[id_]
            if b not in d["buoi"]:
                loi.append("buoi_ngoai_buoi")
            if d["cum"] == CUM_XA and (n < 3 or ng["ngay"] == 1):
                loi.append("cum_xa")
            if d["cum"] not in cums:
                cums.append(d["cum"])
        max_b = (HAN_CHE_BUOI_DAY if han_che else TOI_DA_BUOI + 1) if day else TOI_DA_BUOI
        if len(ids) > max_b or (not day and len(ids) > 1 and (han_che or ts["kieu_di"] == "nhe_nhang")):
            loi.append("qua_day_buoi")
        if len(ids) > 1:
            _check_session_minutes(by_id, ids, ts, day, khu, loi)
    return cums, so


def _check_session_minutes(
    by_id: dict,
    ids: list[str],
    ts: dict,
    day: bool,
    khu: bool,
    loi: list[str],
) -> None:
    phut = PHUT[by_id[ids[0]]["thoi_luong"]]
    for a, c in zip(ids, ids[1:]):
        di = phut_noi(by_id[a], by_id[c], khu)
        if di is None:
            loi.append("ghep_khong_ke")
            break
        if di > TRAN_PHUT_KHU:
            loi.append("khu_qua_xa")
        phut += di + PHUT[by_id[c]["thoi_luong"]]
    if not day and QUY.get(ts["kieu_di"]) is not None and phut > QUY[ts["kieu_di"]]:
        loi.append("vuot_quy")


def _check_day_zones_and_season(
    by_id: dict,
    khung: dict,
    ng: dict,
    cums: list[str],
    so: int,
    n: int,
    han_che: bool,
    day: bool,
    khu: bool,
    loi: list[str],
) -> None:
    empty_slots = {tuple(x) for x in khung.get("buoi_trong") or ()}
    loai_tru_thieu = set(khung.get("loai_tru_thieu") or ())
    if so == 0 and ng["ngay"] not in loai_tru_thieu and not all((ng["ngay"], b) in empty_slots for b in BUOI_NGAY):
        loi.append("ngay_rong")
    if (len(cums) > 2 and not khu) or (CUM_XA in cums and len(cums) > 1):
        loi.append("qua_2_cum")
    if not khu and len(cums) == 2 and cums[1] not in CUM_KE.get(cums[0], ()):
        loi.append("cum_khong_ke")
    if han_che and so > (HAN_CHE_NGAY_DAY if day else 2):
        loi.append("han_che_qua_day")
    ngay_that = khung.get("ngay_thang", [None] * n)[ng["ngay"] - 1] if khung.get("ngay_thang") else None
    ngay_that = None if ngay_that is None else dt.date.fromisoformat(ngay_that)
    for id_ in (j for b in BUOI for j in ng["buoi"][b]):
        if tam_dung(by_id[id_], ngay_that):
            loi.append("tam_dung_mua")
        if not dung_thu(by_id[id_], ngay_that):
            loi.append("sai_thu")


def kiem_khung_v2(bang: BangV2, khung: dict) -> list[str]:
    """Luật xếp kiểm độc lập với `xep_v2` (mỗi lỗi một mã; khung đúng ⇒ [])."""
    by_id, ts = bang.theo_id, khung["tham_so"]
    n, han_che = ts["so_ngay"], ts["tre_em"] >= 1 or ts["lon_tuoi"]
    loi: list[str] = []
    day_them = set(khung.get("day_them") or ())
    ket_sang, ket_chieu = (HAN_CHE_KET_SANG, HAN_CHE_KET_CHIEU) if han_che else (GIO_KET_SANG_DAY, GIO_KET_CHIEU_DAY)
    # Đoàn hạn chế vẫn chặn khu khi thêm tự động (`s.noi_khu() == False`), chỉ nhận `khu_them` khi chọn "vẫn thay".
    khu_them = set() if catalog.PHUT_KHU is None else set(khung.get("khu_them") or ()) & day_them
    if len(khung["ngay"]) != n or [ng["ngay"] for ng in khung["ngay"]] != list(range(1, n + 1)):
        loi.append("so_ngay")
    gio_k = khung.get("gio", {})
    for ng in khung["ngay"]:
        khu = ng["ngay"] in khu_them
        day = ng["ngay"] in day_them
        _check_evening(by_id, ng, bang, han_che, loi)
        _check_day_times(by_id, ng, gio_k, khu, loi)
        if day:
            _check_dense_day(by_id, ng, gio_k, khu, ket_sang, ket_chieu, loi)
        cums, so = _check_day_sessions(by_id, ng, ts, n, han_che, day, khu, loi)
        _check_day_zones_and_season(by_id, khung, ng, cums, so, n, han_che, day, khu, loi)
    ban_ngay = [j for ng in khung["ngay"] for b in BUOI_NGAY for j in ng["buoi"][b]]
    toi_all = [j for ng in khung["ngay"] for j in ng["buoi"].get("toi") or []]
    loai_tru_set = set(ts.get("loai_tru") or ())
    if loai_tru_set and (set(ban_ngay) | set(toi_all)) & loai_tru_set:
        loi.append("vi_pham_loai_tru")
    if len(ban_ngay) != len(set(ban_ngay)) or set(ban_ngay) & set(toi_all):
        loi.append("trung_diem")
    if any(toi_all.count(j) > 1 and by_id[j].get("ngay_hoat_dong") for j in set(toi_all)):
        loi.append("toi_lap_sai")
    if ts["so_thich"]:
        ngoai = {
            j
            for ng in khung["ngay"]
            for b in BUOI_NGAY
            for j in ng["buoi"][b]
            if not set(ts["so_thich"]) & set(by_id[j]["loai"])
        }
        if ngoai != set(khung["ngoai_so_thich"]):
            loi.append("lap_khong_nhan")
    return loi


def ngay_vuot_nhip(bang: BangV2, tham_so: dict, ng: dict, khu: bool = False) -> bool:
    """Kiểm tra ngày `ng` có vượt nhịp đi của đoàn thường / đoàn hạn chế hay không."""
    by_id, quy = bang.theo_id, QUY.get(tham_so["kieu_di"])
    if tham_so["tre_em"] >= 1 or tham_so["lon_tuoi"]:
        return any(len(ng["buoi"][b]) > 1 for b in BUOI_NGAY) or sum(len(ng["buoi"][b]) for b in BUOI_NGAY) > 2
    for b in BUOI_NGAY:
        ids = ng["buoi"][b]
        if len(ids) > TOI_DA_BUOI or (len(ids) > 1 and tham_so["kieu_di"] == "nhe_nhang"):
            return True
        if len(ids) > 1 and quy is not None:
            phut = PHUT[by_id[ids[0]]["thoi_luong"]]
            for a, c in zip(ids, ids[1:]):
                di = phut_noi(by_id[a], by_id[c], khu)
                if di is None:
                    break
                phut += di + PHUT[by_id[c]["thoi_luong"]]
            if phut > quy:
                return True
    return False


def chieu_sat_toi(bang: BangV2, khung: dict, ngay: int) -> dict | None:
    """Ngày xin thêm điểm mà chiều kết sát giờ đầu mục tối (< `KHE_TOI` phút) ⇒ {ket, ten, tu}."""
    ng = next(x for x in khung["ngay"] if x["ngay"] == ngay)
    if not ng["buoi"]["chieu"] or not ng["buoi"]["toi"]:
        return None
    d = bang.theo_id[ng["buoi"]["toi"][0]]
    m = re.search(r"(\d{1,2}):(\d{2})", d.get("gio_toi") or "")
    if m is None:
        return None
    ket = khung["gio"][ng["buoi"]["chieu"][-1]].split("–")[1].strip()
    if int(m.group(1)) * 60 + int(m.group(2)) - ra_phut(ket) >= KHE_TOI:
        return None
    return {"ket": ket, "ten": d["ten"], "tu": f"{int(m.group(1))}:{m.group(2)}"}


def cau_sat_toi(s: dict) -> str:
    return f" Buổi chiều kết {s['ket']}, sát mục buổi tối {s['ten']} (từ {s['tu']}) — nên đi mục tối muộn hơn."


def cau_ngay_day(khung: dict, ngay: int, bang: BangV2 | None = None) -> str:
    """Dòng ghi chú của một ngày người dùng đã xin thêm điểm (dấu `day_them`)."""
    ng = next(x for x in khung["ngay"] if x["ngay"] == ngay)
    buoi = "; ".join(
        f"buổi {NHAN_BUOI[b].lower()} {len(ng['buoi'][b])} điểm, "
        f"{khung['gio'][ng['buoi'][b][0]].split('–')[0].strip()} – "
        f"{khung['gio'][ng['buoi'][b][-1]].split('–')[1].strip()}"
        for b in BUOI_NGAY
        if ng["buoi"][b]
    )
    ts = khung["tham_so"]
    han_che = ts["tre_em"] >= 1 or ts["lon_tuoi"]
    muc = (
        MUC_HAN_CHE
        if han_che
        else f"nhịp {NHAN_KIEU_DI[ts['kieu_di']]} {'của lịch' if ts.get('kieu_chua_chon') else 'bạn chọn'}"
    )
    sat = chieu_sat_toi(bang, khung, ngay) if bang is not None else None
    suffix = cau_sat_toi(sat) if sat else ""
    return f"Ngày {ngay} {'dày hơn' if han_che else 'có buổi dày hơn'} {muc} vì bạn đã xin thêm điểm: {buoi}.{suffix}"


def chang_khu(bang: BangV2, ng: dict) -> tuple[int, list[tuple[str, str, int]]]:
    """(số khu của ngày, các chặng sang khu không kề nối hai điểm liền nhau kèm số phút)."""
    by_id = bang.theo_id
    day = [j for b in BUOI_NGAY for j in ng["buoi"][b]]
    return len({by_id[j]["cum"] for j in day}), [
        (by_id[a]["ten"], by_id[b]["ten"], phut_noi(by_id[a], by_id[b], True) or 0)
        for a, b in zip(day, day[1:])
        if phut_di(by_id[a], by_id[b]) is None
    ]


def ngay_vuot_khu(bang: BangV2, ng: dict) -> bool:
    """Nội dung ngày có vượt luật khu (quá 2 khu, 2 khu không kề, hay chặng không kề)."""
    by_id = bang.theo_id
    cums = list(dict.fromkeys(by_id[j]["cum"] for b in BUOI_NGAY for j in ng["buoi"][b]))
    return len(cums) > 2 or (len(cums) == 2 and cums[1] not in CUM_KE.get(cums[0], ())) or bool(chang_khu(bang, ng)[1])


def cau_ngay_khu(bang: BangV2, khung: dict, ngay: int) -> str:
    """Dòng ghi chú của một ngày người dùng đã xin đi sang khu không kề (dấu `khu_them`)."""
    so_khu, chang = chang_khu(bang, next(x for x in khung["ngay"] if x["ngay"] == ngay))
    noi = "; ".join(f"từ {a} sang {b} là hai khu không liền nhau, đi mất khoảng {m} phút" for a, b, m in chang)
    tail = f": {noi}." if noi else " (lịch tự xếp chỉ đi nhiều nhất hai khu một ngày)."
    return f"Ngày {ngay} đi qua {so_khu} khu vì bạn đã xin thêm điểm{tail}"
