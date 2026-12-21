"""Schedule edit one-step undo route (`POST /api/lich/hoan_tac`)."""
import asyncio
import contextlib
import copy
from collections import Counter
from datetime import date

from fastapi import APIRouter, Request
from llm import itinerary_v2 as lt2
from llm import planning_service as ps
from llm import schedule_edit as sl
from llm.citations import CITATION_PATTERN
from llm.full_corpus_prompt import MAY_HAVE_CHANGED_NOTICE
from llm.itinerary_v2.catalog import nghi_trua as _nghi_trua
from llm.itinerary_v2.catalog import phut_noi as _phut_noi
from pydantic import BaseModel, ConfigDict, Field
from retrieval.full_corpus_context import PackedSource

from api.conversations import GHI_CHU_SUA_DAU
from api.route_deps import (
    CONVERSATION_COOKIE,
    build_saved_itinerary,
    error_response,
    explore_article_ids,
    get_flags,
    source_responses,
)

router = APIRouter()

UNDO_HISTORY_QUESTION = "Hoàn tác lần sửa lịch vừa rồi"
UNDO_SUCCESS_TEMPLATE = "Đã hoàn tác lần sửa «{dong}» — lịch trở lại như trước lần sửa đó."
UNDO_FAILED_MESSAGE = (
    "Lần sửa này không còn hoàn tác được. Bạn có thể sửa tiếp từ lịch hiện tại hoặc mở Lên kế hoạch để xem lịch."
)


class UndoRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    token: str = Field(alias="ma", min_length=1, max_length=64)


class RainSwapRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ngay: int = Field(ge=1, le=lt2.SO_NGAY_TOI_DA)


def _chuan_hoa_ts(ts: dict | None) -> dict:
    raw = ts if isinstance(ts, dict) else {}
    return {
        **raw,
        "tre_em": int(raw.get("tre_em") or 0),
        "lon_tuoi": bool(raw.get("lon_tuoi")),
        "kieu_di": raw.get("kieu_di") or lt2.KIEU_DI_MAC_DINH,
    }


def _dong_bo_khung_mua(
    bang: lt2.BangV2,
    khung: dict,
    ngay: int,
    chon: list[tuple[str, int, str, dict]],
    *,
    add_day: bool = False,
    add_khu: bool = False,
    day_du: bool = False,
    shallow: bool = False,
    target_idx: int | None = None,
) -> dict:
    """Áp danh sách đổi mưa lên bản sao `khung`, tính lại giờ tuần tự của `ngay` và đồng bộ nhãn sở thích."""
    if shallow:
        idx_d = (
            target_idx
            if target_idx is not None
            else next(k for k, d in enumerate(khung["ngay"]) if d.get("ngay") == ngay)
        )
        trial = dict(khung)
        ngay_list = list(khung["ngay"])
        orig_day = ngay_list[idx_d]
        target_day = {
            **orig_day,
            "buoi": {b: list(orig_day["buoi"].get(b) or ()) for b in orig_day["buoi"]},
        }
        ngay_list[idx_d] = target_day
        trial["ngay"] = ngay_list
        gio = dict(khung.get("gio") or {})
        trial["gio"] = gio
    else:
        trial = copy.deepcopy(khung)
        target_day = next(d for d in trial["ngay"] if d.get("ngay") == ngay)
        gio = trial.setdefault("gio", {})
    swapped_old: list[str] = []
    for buoi, idx, pid, cand in chon:
        target_day["buoi"][buoi][idx] = cand["id"]
        swapped_old.append(pid)
    if add_day:
        trial["day_them"] = sorted({*(trial.get("day_them") or ()), ngay})
    if add_khu:
        trial["khu_them"] = sorted({*(trial.get("khu_them") or ()), ngay})
    ts = _chuan_hoa_ts(trial.get("tham_so"))
    if day_du:
        khu_set = set(trial.get("khu_them") or ())
        if ngay in khu_set and not lt2.ngay_vuot_khu(bang, target_day):
            khu_set.discard(ngay)
            if khu_set:
                trial["khu_them"] = sorted(khu_set)
            else:
                trial.pop("khu_them", None)
        day_set = set(trial.get("day_them") or ())
        if ngay in day_set and ngay not in khu_set and not lt2.ngay_vuot_nhip(bang, ts, target_day):
            day_set.discard(ngay)
            if day_set:
                trial["day_them"] = sorted(day_set)
            else:
                trial.pop("day_them", None)
    is_khu = ngay in (trial.get("khu_them") or ())
    gio_ngay = lt2.gio_ngay_day(bang, ts, target_day, khu=is_khu)
    gio.update({pid: lt2.in_gio(*span) for pid, span in gio_ngay.items()})
    remaining = set(lt2.diem_v2(trial))
    removed = {pid for pid in swapped_old if pid not in remaining}
    for pid in removed:
        gio.pop(pid, None)
    if "ngoai_so_thich" in trial:
        st = set(ts.get("so_thich") or ())
        trial["ngoai_so_thich"] = (
            [
                j
                for ng in trial["ngay"]
                for b in lt2.BUOI_NGAY
                for j in ng["buoi"][b]
                if not st & set(bang.theo_id[j]["loai"])
            ]
            if st
            else []
        )
    if "hop_so_thich" in trial and removed:
        trial["hop_so_thich"] = [j for j in trial["hop_so_thich"] if j not in removed]
    return trial


def _la_khung_day_du(khung: dict) -> bool:
    ts = khung.get("tham_so")
    return (
        isinstance(ts, dict)
        and all(k in ts for k in ("so_ngay", "tre_em", "lon_tuoi", "kieu_di", "so_thich"))
        and ts.get("tre_em") is not None
        and bool(ts.get("kieu_di"))
        and "ngoai_so_thich" in khung
    )


def _cum_hop_nhanh(cums: set[str], khu_eff: bool, pre_has: set[str]) -> bool:
    if len(cums) <= 1:
        return True
    if lt2.CUM_XA in cums and "qua_2_cum" not in pre_has:
        return False
    if not khu_eff:
        if len(cums) > 2 and "qua_2_cum" not in pre_has:
            return False
        if len(cums) == 2 and "cum_khong_ke" not in pre_has:
            c1, c2 = tuple(cums)
            if c2 not in lt2.CUM_KE.get(c1, ()) and c1 not in lt2.CUM_KE.get(c2, ()):
                return False
    return True


def _kiem_quy_buoi(
    by_id: dict, ids: list[str], day_eff: bool, khu_eff: bool, quy: int | None, pre_has: set[str]
) -> tuple[bool, bool]:
    if len(ids) <= 1:
        return True, False
    phut = lt2.PHUT[by_id[ids[0]]["thoi_luong"]]
    for a, c in zip(ids, ids[1:]):
        di = _phut_noi(by_id[a], by_id[c], khu_eff)
        if di is None:
            return "ghep_khong_ke" in pre_has, False
        if di > lt2.TRAN_PHUT_KHU and "khu_qua_xa" not in pre_has:
            return False, False
        phut += di + lt2.PHUT[by_id[c]["thoi_luong"]]
    vuot = quy is not None and phut > quy
    return (day_eff or not vuot or "vuot_quy" in pre_has), vuot


def _kiem_buoi_nhanh(
    by_id: dict,
    ids: list[str],
    buoi: str,
    *,
    day_eff: bool,
    khu_eff: bool,
    han_che: bool,
    quy: int | None,
    bat_dau: dict[str, int],
    ket_gio: int | None,
    pre_has: set[str],
    het_sang: int | None = None,
    cuoi_sang: str | None = None,
) -> tuple[bool, int | None, str | None, bool]:
    if not ids:
        return True, None, None, False
    ok_q, vuot_q = _kiem_quy_buoi(by_id, ids, day_eff, khu_eff, quy, pre_has)
    if not ok_q:
        return False, None, None, False
    t = bat_dau[buoi]
    if buoi == "chieu" and het_sang is not None and cuoi_sang is not None:
        if khu_eff:
            m_k = _phut_noi(by_id[cuoi_sang], by_id[ids[0]], True)
            if (m_k is None or m_k > lt2.TRAN_PHUT_KHU) and "khu_qua_xa" not in pre_has:
                return False, None, None, False
        t = max(t, het_sang + (_nghi_trua(by_id[cuoi_sang], by_id[ids[0]], khu_eff) or lt2.NGHI_TRUA))
    truoc: str | None = None
    end_prev = 0
    for j in ids:
        gap = _phut_noi(by_id[truoc], by_id[j], khu_eff) if truoc is not None else None
        if truoc is not None:
            t = end_prev + (gap or lt2.DI_CUM_KE)
        span = lt2.dat_gio(by_id[j], t)
        if span is None:
            if "ngoai_gio_mo" not in pre_has:
                return False, None, None, False
            span = (t, t + lt2.PHUT[by_id[j]["thoi_luong"]])
        if truoc is not None and span[0] < end_prev + (gap or 0) and "gio_chong" not in pre_has:
            return False, None, None, False
        truoc, end_prev = j, span[1]
    vuot_nhip = vuot_q or len(ids) > lt2.TOI_DA_BUOI or (han_che and len(ids) > 1)
    if ket_gio is not None and vuot_nhip and end_prev > ket_gio and "day_qua_gio" not in pre_has:
        return False, None, None, False
    return True, end_prev, truoc, vuot_nhip


class _RainSearch:
    """Tìm tổ hợp đổi mưa hợp lệ theo DFS có tỉa nhánh sớm theo cụm và khung giờ."""

    def __init__(
        self,
        bang: lt2.BangV2,
        khung: dict,
        ngay: int,
        target_idx: int,
        slots: list[tuple[str, int, str]],
        ung_vien_theo_slot: list[list[dict]],
        pre_errors: Counter[str],
        han_che: bool,
    ) -> None:
        self.bang = bang
        self.by_id = bang.theo_id
        self.khung = khung
        self.ngay = ngay
        self.target_idx = target_idx
        self.slots = slots
        self.ung_vien = ung_vien_theo_slot
        self.pre_errors = pre_errors
        self.pre_has = set(pre_errors)
        self.han_che = han_che
        target_day = khung["ngay"][target_idx]
        ts = _chuan_hoa_ts(khung.get("tham_so"))
        self.n_days = ts["so_ngay"]
        self.quy = lt2.QUY.get(ts["kieu_di"])
        kieu_gio = "kham_pha" if ts["kieu_di"] == "kham_pha" and not han_che else "khac"
        self.bat_dau = lt2.GIO_BAT_DAU[kieu_gio]
        self.ket_gio = {
            "sang": lt2.HAN_CHE_KET_SANG if han_che else lt2.GIO_KET_SANG_DAY,
            "chieu": lt2.HAN_CHE_KET_CHIEU if han_che else lt2.GIO_KET_CHIEU_DAY,
        }
        self.has_toi = bool(target_day["buoi"].get("toi"))
        self.orig_day_them = set(khung.get("day_them") or ())
        self.orig_khu_them = set(khung.get("khu_them") or ())
        self.work_buoi = {b: list(target_day["buoi"].get(b) or ()) for b in lt2.BUOI_NGAY}
        slot_set = {(b, i) for b, i, _ in slots}
        self.fixed_cums: Counter[str] = Counter(
            self.by_id[pid]["cum"]
            for b in lt2.BUOI_NGAY
            for i, pid in enumerate(self.work_buoi[b])
            if (b, i) not in slot_set
        )
        self.last_of = {
            b: max((p for p, (sb, _, _) in enumerate(slots) if sb == b), default=-1)
            for b in lt2.BUOI_NGAY
        }
        self.muc_tieu = 0
        self.add_day = False
        self.add_khu = False
        self.day_eff = False
        self.khu_eff = False
        self.leaf_budget = 0
        self.node_budget = 0
        self.cum_cnt: Counter[str] = Counter()

    def _cand_cum_ok(self, pid: str) -> bool:
        cum = self.by_id[pid]["cum"]
        if cum == lt2.CUM_XA:
            if (self.n_days < 3 or self.ngay == 1) and "cum_xa" not in self.pre_has:
                return False
            if self.has_toi and "toi_ngay_xa" not in self.pre_has:
                return False
        if self.cum_cnt[cum] == 0:
            return _cum_hop_nhanh({*self.cum_cnt, cum}, self.khu_eff, self.pre_has)
        return True

    def _check_buoi(
        self,
        buoi: str,
        ids: list[str],
        het_sang: int | None = None,
        cuoi_sang: str | None = None,
        *,
        sang_vuot: bool = False,
    ):
        ket = self.ket_gio[buoi] if self.day_eff else None
        ok, end_p, last_j, vuot = _kiem_buoi_nhanh(
            self.by_id, ids, buoi,
            day_eff=self.day_eff, khu_eff=self.khu_eff, han_che=self.han_che, quy=self.quy,
            bat_dau=self.bat_dau, ket_gio=ket, pre_has=self.pre_has, het_sang=het_sang, cuoi_sang=cuoi_sang,
        )
        qua_chieu = (
            buoi == "chieu" and ket is not None and sang_vuot
            and end_p is not None and end_p > ket and "day_qua_gio" not in self.pre_has
        )
        if ok and qua_chieu:
            return False, None, None, False
        return ok, end_p, last_j, vuot or sang_vuot

    def _after_assign(
        self, pos: int, da_chon: list, dung: set[str], het_sang: int | None, cuoi_sang: str | None, sang_vuot: bool
    ):
        buoi, idx, _ = self.slots[pos]
        if buoi == "sang":
            ids = self.work_buoi["sang"] if pos == self.last_of["sang"] else self.work_buoi["sang"][: idx + 1]
            ok, end_p, last_j, vuot = self._check_buoi("sang", ids)
            if not ok:
                return None
            if pos == self.last_of["sang"]:
                het_sang, cuoi_sang, sang_vuot = end_p, last_j, vuot
        else:
            ids = self.work_buoi["chieu"] if pos == self.last_of["chieu"] else self.work_buoi["chieu"][: idx + 1]
            if not self._check_buoi("chieu", ids, het_sang, cuoi_sang, sang_vuot=sang_vuot)[0]:
                return None
        return self._dfs(pos + 1, da_chon, dung, het_sang, cuoi_sang, sang_vuot)

    def _step_cum(self, pid: str, pos: int, da_chon: list, dung: set[str], het_sang, cuoi_sang, sang_vuot: bool):
        cum = self.by_id[pid]["cum"]
        self.cum_cnt[cum] += 1
        try:
            return self._after_assign(pos, da_chon, dung, het_sang, cuoi_sang, sang_vuot)
        finally:
            self.cum_cnt[cum] -= 1
            if self.cum_cnt[cum] == 0:
                del self.cum_cnt[cum]

    def _check_leaf(self, da_chon: list):
        self.leaf_budget -= 1
        trial = _dong_bo_khung_mua(
            self.bang, self.khung, self.ngay, da_chon,
            add_day=self.add_day, add_khu=self.add_khu, day_du=True, shallow=True, target_idx=self.target_idx,
        )
        if Counter(lt2.kiem_khung_v2(self.bang, trial)) <= self.pre_errors:
            return copy.deepcopy(trial), list(da_chon)
        return None

    def _dfs(
        self, pos: int, da_chon: list, dung: set[str], het_sang: int | None, cuoi_sang: str | None, sang_vuot: bool
    ):
        n = len(self.slots)
        if self.leaf_budget <= 0 or self.node_budget <= 0 or len(da_chon) + (n - pos) < self.muc_tieu:
            return None
        self.node_budget -= 1
        if pos == n:
            return self._check_leaf(da_chon)
        buoi, idx, pid = self.slots[pos]
        if len(da_chon) < self.muc_tieu:
            for cand in self.ung_vien[pos]:
                cid = cand["id"]
                if cid in dung or not self._cand_cum_ok(cid):
                    continue
                dung.add(cid)
                self.work_buoi[buoi][idx] = cid
                da_chon.append((buoi, idx, pid, cand))
                hit = self._step_cum(cid, pos, da_chon, dung, het_sang, cuoi_sang, sang_vuot)
                da_chon.pop()
                self.work_buoi[buoi][idx] = pid
                dung.remove(cid)
                if hit is not None:
                    return hit
        if len(da_chon) + (n - pos - 1) >= self.muc_tieu and self._cand_cum_ok(pid):
            return self._step_cum(pid, pos, da_chon, dung, het_sang, cuoi_sang, sang_vuot)
        return None

    def _run_mode(self, muc_tieu: int, add_day: bool, add_khu: bool):
        self.muc_tieu, self.add_day, self.add_khu = muc_tieu, add_day, add_khu
        if not _cum_hop_nhanh(set(self.fixed_cums), self.khu_eff, self.pre_has):
            return None
        het_sang: int | None = None
        cuoi_sang: str | None = None
        sang_vuot = False
        if self.last_of["sang"] == -1:
            ok_s, het_sang, cuoi_sang, sang_vuot = self._check_buoi("sang", self.work_buoi["sang"])
            if not ok_s:
                return None
        self.leaf_budget, self.node_budget = 400, 12000
        self.cum_cnt = Counter(self.fixed_cums)
        return self._dfs(0, [], set(), het_sang, cuoi_sang, sang_vuot)

    def search(self) -> tuple[dict, list[tuple[str, int, str, dict]]] | None:
        modes = [(False, False), (True, False)]
        if not self.han_che and lt2.PHUT_KHU is not None:
            modes.append((True, True))
        for muc_tieu in range(len(self.slots), 0, -1):
            seen_eff: set[tuple[bool, bool]] = set()
            for add_day, add_khu in modes:
                self.day_eff = add_day or (self.ngay in self.orig_day_them)
                self.khu_eff = (
                    self.day_eff and lt2.PHUT_KHU is not None and (add_khu or self.ngay in self.orig_khu_them)
                )
                eff = (self.day_eff, self.khu_eff)
                if eff in seen_eff:
                    continue
                seen_eff.add(eff)
                if (hit := self._run_mode(muc_tieu, add_day, add_khu)) is not None:
                    return hit
        return None


def _tim_phuong_an_mua(
    bang: lt2.BangV2,
    khung: dict,
    ngay: int,
    target_idx: int,
    slots: list[tuple[str, int, str]],
    ung_vien_theo_slot: list[list[dict]],
    pre_errors: Counter[str],
    han_che: bool,
) -> tuple[dict, list[tuple[str, int, str, dict]]] | None:
    """Chọn tổ hợp đổi được nhiều điểm ngoài trời nhất mà không phát sinh lỗi `kiem_khung_v2` mới."""
    return _RainSearch(bang, khung, ngay, target_idx, slots, ung_vien_theo_slot, pre_errors, han_che).search()


def doi_buoi_mua_khung(bang: lt2.BangV2, khung: dict, ngay: int) -> tuple[dict, list[dict]]:
    """Đổi tất định (`0 USD`) các điểm ngoài trời trong ngày `ngay` sang điểm trong nhà / có mái che."""
    ngay_list = khung.get("ngay") or ()
    target_idx = next((k for k, d in enumerate(ngay_list) if d.get("ngay") == ngay), None)
    if target_idx is None:
        return copy.deepcopy(khung), []
    target_day = ngay_list[target_idx]
    ts = _chuan_hoa_ts(khung.get("tham_so"))
    han_che = bool(ts["tre_em"] >= 1 or ts["lon_tuoi"])
    ngay_thuc: date | None = None
    ngay_thang = khung.get("ngay_thang") or ()
    if 1 <= ngay <= len(ngay_thang) and isinstance(ngay_thang[ngay - 1], str):
        with contextlib.suppress(ValueError):
            ngay_thuc = date.fromisoformat(ngay_thang[ngay - 1])
    slots: list[tuple[str, int, str]] = []
    uu_tien_gon: list[bool] = []
    for buoi in ("sang", "chieu"):
        ds = list(target_day["buoi"].get(buoi) or ())
        for idx, pid in enumerate(ds):
            old = bang.theo_id.get(pid)
            if old and old.get("trong_nha") == "ngoai_troi":
                slots.append((buoi, idx, pid))
                uu_tien_gon.append(len(ds) > 1)
    if not slots:
        return copy.deepcopy(khung), []
    da_dung = set(lt2.diem_v2(khung))
    loai_tru_khung = (khung.get("tham_so") or {}).get("loai_tru")
    ung_vien_theo_slot = [
        ps.ds_diem_thay_mua(
            bang,
            bang.theo_id[pid],
            buoi,
            da_dung,
            han_che,
            ngay_thuc,
            chi_cung_cum=False,
            uu_tien_gon=gon,
            extra_loai_tru=loai_tru_khung,
        )
        for (buoi, _, pid), gon in zip(slots, uu_tien_gon)
    ]
    chon: list[tuple[str, int, str, dict]] = []
    if _la_khung_day_du(khung):
        pre_errors = Counter(lt2.kiem_khung_v2(bang, khung))
        found = _tim_phuong_an_mua(bang, khung, ngay, target_idx, slots, ung_vien_theo_slot, pre_errors, han_che)
        if found is None:
            return copy.deepcopy(khung), []
        new_khung, chon = found
    else:
        dung_them: set[str] = set()
        for (buoi, idx, pid), cands in zip(slots, ung_vien_theo_slot):
            cand = next((c for c in cands if c["id"] not in dung_them), None)
            if cand is not None:
                dung_them.add(cand["id"])
                chon.append((buoi, idx, pid, cand))
        if not chon:
            return copy.deepcopy(khung), []
        new_khung = _dong_bo_khung_mua(bang, khung, ngay, chon)
    thay_doi = [
        {
            "cau": f"Đã đổi {bang.theo_id[pid]['ten']} sang {cand['ten']} (có mái che) ở ngày {ngay}.",
            "duoc": True,
        }
        for _, _, pid, cand in chon
    ]
    return new_khung, thay_doi


def _undo_item_descriptions(itinerary: dict, item_descriptions: dict, flags) -> dict[str, str]:
    bang = getattr(flags, "bang_lich_v2", None)
    full: dict[str, str] = {}
    for item in lt2.moi_muc(itinerary):
        id_muc = item["id_muc"]
        if id_muc in item_descriptions:
            full[id_muc] = item_descriptions[id_muc]
        elif bang is not None and item.get("id_diem") in bang.theo_id:
            loai = ", ".join(lt2.NHAN_LOAI[x] for x in bang.theo_id[item["id_diem"]]["loai"])
            full[id_muc] = f"{item['ten']} — điểm {loai}."
        else:
            full[id_muc] = item["ten"]
    return full


def _undo_sources_with_map(itinerary: dict, flags, state) -> tuple[list[dict], dict[str, int]]:
    bang = getattr(flags, "bang_lich_v2", None)
    muc_luc = getattr(flags, "muc_luc", None)
    if bang is None or muc_luc is None:
        return [], {}
    bai_theo_rel = {bai.rel: bai for bai in muc_luc}
    article_ids = explore_article_ids(state)
    packed: list[PackedSource] = []
    rel_to_id: dict[str, int] = {}
    for item in lt2.moi_muc(itinerary):
        id_diem = item.get("id_diem")
        if not id_diem or id_diem not in bang.theo_id:
            continue
        rel = bang.theo_id[id_diem]["nguon"]
        if rel in rel_to_id:
            continue
        bai = bai_theo_rel.get(rel)
        if bai is None:
            continue
        source_id = len(packed) + 1
        rel_to_id[rel] = source_id
        excerpts = (bai.tom_tat,) if bai.tom_tat else ((bai.dong[0],) if bai.dong else ())
        packed.append(
            PackedSource(
                id=source_id,
                title=bai.tieu_de,
                heading_path=(),
                excerpts=excerpts,
                source=bai.rel,
            )
        )
    return [src.model_dump(by_alias=True) for src in source_responses(packed, article_ids)], rel_to_id


def _undo_sources(itinerary: dict, flags, state) -> list[dict]:
    sources, _ = _undo_sources_with_map(itinerary, flags, state)
    return sources


def _sync_item_citations(
    item_descriptions: dict[str, str],
    itinerary: dict,
    flags,
    rel_to_id: dict[str, int],
) -> dict[str, str]:
    """Realign `[n]` markers in `item_descriptions` so shared-article places never shift subsequent indices."""
    bang = getattr(flags, "bang_lich_v2", None)
    if bang is None or not rel_to_id:
        return item_descriptions
    synced = dict(item_descriptions)
    for item in lt2.moi_muc(itinerary):
        id_muc = item["id_muc"]
        id_diem = item.get("id_diem")
        if id_muc not in synced or not id_diem or id_diem not in bang.theo_id:
            continue
        rel = bang.theo_id[id_diem]["nguon"]
        source_id = rel_to_id.get(rel)
        if source_id is not None and CITATION_PATTERN.search(synced[id_muc]):
            synced[id_muc] = CITATION_PATTERN.sub(f"[{source_id}]", synced[id_muc])
    return synced


def _sync_item_source_ids(itinerary: dict, flags, rel_to_id: dict[str, int]) -> None:
    """Restore per-item `nguon` index after rebuilding itinerary in undo or rain-swap."""
    bang = getattr(flags, "bang_lich_v2", None)
    if bang is None or not rel_to_id:
        return
    for item in lt2.moi_muc(itinerary):
        id_diem = item.get("id_diem")
        if not id_diem or id_diem not in bang.theo_id:
            continue
        rel = bang.theo_id[id_diem].get("nguon")
        if rel in rel_to_id:
            item["nguon"] = rel_to_id[rel]


@router.post("/api/lich/hoan_tac")
async def undo_schedule_edit(body: UndoRequest, request: Request):
    """Revert the saved itinerary by one step when the undo token matches."""
    state = request.app.state
    flags = get_flags(state)
    if not getattr(flags, "sua_lich_hoan_tac", False):
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    store = getattr(state, "conversations", None)
    cid = request.cookies.get(CONVERSATION_COOKIE)
    if store is None:
        return error_response(409, "khong_hoan_tac_duoc", UNDO_FAILED_MESSAGE)
    lock_cm = store.get_lock(cid) if (cid and hasattr(store, "get_lock")) else contextlib.nullcontext()
    async with lock_cm:
        if hasattr(store, "undo_with_rev"):
            result = store.undo_with_rev(cid, body.token)
            if result is None:
                return error_response(409, "khong_hoan_tac_duoc", UNDO_FAILED_MESSAGE)
            saved, lines, rev = result
        else:
            old_result = store.undo(cid, body.token)
            if old_result is None:
                return error_response(409, "khong_hoan_tac_duoc", UNDO_FAILED_MESSAGE)
            saved, lines = old_result
            rev = store.get_itinerary_rev(cid) if hasattr(store, "get_itinerary_rev") else None
        message = UNDO_SUCCESS_TEMPLATE.format(dong=" ".join(lines))
        store.append(cid, UNDO_HISTORY_QUESTION, "", f"{GHI_CHU_SUA_DAU}{message}]")
    itinerary, item_descriptions = build_saved_itinerary(saved, flags)
    if rev:
        itinerary["lich_rev"] = rev
    sources, rel_to_id = _undo_sources_with_map(itinerary, flags, state)
    _sync_item_source_ids(itinerary, flags, rel_to_id)
    item_descriptions = _sync_item_citations(item_descriptions, itinerary, flags, rel_to_id)
    van_ban = f"{message}\n\n{lt2.ghep_chu(itinerary, _undo_item_descriptions(itinerary, item_descriptions, flags))}"
    return {
        "trang_thai": "da_hoan_tac",
        "cau": message,
        "van_ban": van_ban,
        "notice": MAY_HAVE_CHANGED_NOTICE,
        "nguon": sources,
        "lich": itinerary,
        "cau_muc": item_descriptions,
        "an_toan": saved.get("an_toan"),
        **({"lich_rev": rev} if rev else {}),
    }


@router.post("/api/lich/doi_mua")
async def rain_swap_schedule(body: RainSwapRequest, request: Request):
    """F5 (0 USD): đổi 1 chạm các điểm ngoài trời của ngày dự báo mưa sang điểm có mái che, kèm Hoàn tác."""
    state = request.app.state
    flags = get_flags(state)
    bang = getattr(flags, "bang_lich_v2", None)
    if not getattr(flags, "sua_lich_v2", False) or bang is None:
        return error_response(404, "not_found", "Tính năng này chưa bật.")
    store = getattr(state, "conversations", None)
    cid = request.cookies.get(CONVERSATION_COOKIE)
    saved = store.get_itinerary(cid) if (store is not None and cid) else None
    if saved is None or not isinstance(saved.get("khung"), dict):
        return error_response(409, "khong_co_lich", "Hiện chưa có lịch trình đang lưu để đổi buổi mưa.")
    lock_cm = store.get_lock(cid) if hasattr(store, "get_lock") else contextlib.nullcontext()
    async with lock_cm:
        saved = store.get_itinerary(cid)
        if saved is None or not isinstance(saved.get("khung"), dict):
            return error_response(409, "khong_co_lich", "Hiện chưa có lịch trình đang lưu để đổi buổi mưa.")
        new_khung, thay_doi = await asyncio.to_thread(doi_buoi_mua_khung, bang, saved["khung"], body.ngay)
        if not thay_doi:
            return {
                "trang_thai": "khong_doi",
                "cau": f"Ngày {body.ngay} đã toàn điểm trong nhà / có mái che hoặc chưa còn điểm thay phù hợp.",
            }
        saved_new = {**saved, "khung": new_khung}
        for _key in ("day_them", "khu_them"):
            if new_khung.get(_key):
                saved_new[_key] = list(new_khung[_key])
            else:
                saved_new.pop(_key, None)
        if getattr(flags, "quan_lich", False):
            from llm import itinerary_dining as ql
            saved_new["an"] = ql.an_uong(
                flags.quan_bang,
                bang,
                new_khung,
                flags.quan_toa_do,
                flags.quan_trua_kho_truoc,
                khung_cu=saved["khung"],
                an_cu=saved.get("an") if isinstance(saved.get("an"), list) else None,
            )
        else:
            saved_new.pop("an", None)
        lines = tuple(d["cau"] for d in thay_doi)
        rev = store.save_itinerary(cid, saved_new, truoc=saved, dong=lines)
        store.append(
            cid,
            f"Đổi buổi mưa ngày {body.ngay} sang điểm có mái che",
            "",
            f"{GHI_CHU_SUA_DAU}{' '.join(lines)}]",
        )
    itinerary, item_descriptions = build_saved_itinerary(saved_new, flags)
    if rev:
        itinerary["lich_rev"] = rev
    hoan_tac = sl.nut_hoan_tac(new_khung, saved_new.get("ngay_di"), thay_doi) if flags.sua_lich_hoan_tac else None
    if hoan_tac:
        itinerary["hoan_tac"] = hoan_tac
    sources, rel_to_id = _undo_sources_with_map(itinerary, flags, state)
    _sync_item_source_ids(itinerary, flags, rel_to_id)
    item_descriptions = _sync_item_citations(item_descriptions, itinerary, flags, rel_to_id)
    full_descriptions = _undo_item_descriptions(itinerary, item_descriptions, flags)
    summary = " ".join(lines)
    van_ban = f"{summary}\n\n{lt2.ghep_chu(itinerary, full_descriptions)}"
    return {
        "trang_thai": "da_doi",
        "cau": summary,
        "van_ban": van_ban,
        "notice": MAY_HAVE_CHANGED_NOTICE,
        "nguon": sources,
        "lich": itinerary,
        "thay_doi": thay_doi,
        "hoan_tac": hoan_tac,
        "cau_muc": full_descriptions,
        "an_toan": saved_new.get("an_toan"),
        **({"lich_rev": rev} if rev else {}),
    }
