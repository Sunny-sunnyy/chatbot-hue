"""Lượt biểu mẫu 'Lên kế hoạch' bản 2 (cờ `len_ke_hoach_v2`) — điều phối xếp lịch, dự báo, sửa lịch, stream câu."""
import asyncio
import contextlib
import copy
import datetime as dt
import logging
import os
import re
import secrets
import time
from collections import Counter

import anyio
from agents.exceptions import AgentsException
from core.schema import GenerationError, GeneratorNotReadyError
from core.settings_loader import PLANNER_ENGINE_ENV
from openai import OpenAIError

from llm import distances as kc
from llm import itinerary_dining as ql
from llm import itinerary_lodging as ltl
from llm import itinerary_v2 as lt2
from llm import schedule_edit as sl
from llm import weather_forecast as tt
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.planning_flow import (
    CAU_HUONG_DAN_DOI_MUA,
    CAU_HUONG_DAN_HOAN_TAC,
    loai_thao_tac_nut_lich,
)
from llm.assistant_parts.retrieval_tools import lay_nguon_lich
from llm.assistant_parts.trace import (
    ROUTE_TRO_LY_HUE,
    STREAM_DRAIN_SECONDS,
    AnswerTrace,
    check_citations,
    elapsed_ms,
    record_llm_calls,
    resolve_today,
    vet_tool,
)
from llm.citations import CITATION_PATTERN
from llm.delegated_action_guard import nho_lam_thay
from llm.freeform_planning import co_dau_hieu_chan_tu_do, co_dia_danh_ngoai_hue, goi_y_tinh_chinh
from llm.generator_openai_full_corpus import CallLog
from llm.schedule_edit.models import ngay_toi, vi_tri
from llm.schedule_edit.parser import (
    chon_goi_y_them,
    giai_quan_ca_phe_thu_tu,
    kiem_chieu_thay_diem,
    kiem_mau_thuan_ngay_trong_cau_sua,
    la_cau_quan_ca_phe_thu_tu,
)

# Một đoạn nguồn mỗi điểm: trần phủ lịch dày nhất (3 điểm × 2 buổi + 1 tối) × 5 ngày = 35.
MAX_DOAN = (lt2.TOI_DA_BUOI + 1) * 2 * lt2.SO_NGAY_TOI_DA + lt2.SO_NGAY_TOI_DA
TIM_MO_TA = "tổng quan kiến trúc cảnh quan"
LOI_MODEL = (GenerationError, TimeoutError, AgentsException, OpenAIError)
_NOI_MACH_SUA = re.compile(
    r"^(?:vậy|thế|thì|ok|ừ|uh|được|rồi|vâng|dạ)?[\s,]*(?:đổi|thay|bỏ|xếp|sửa|làm|chốt)"
    r"[\s,]*(?:đi|nhé|nha|luôn|vậy|thế|thôi|ạ)?[.!]*$",
    re.I,
)
_NOI_MACH_MO = re.compile(
    r"^(?:vậy|thế|thì|ok|ừ|uh|rồi)\b|\b(?:đó|này|kia|ấy|nãy)\b|(?:đổi|thay)\s+(?:sang|thành|bằng)\b",
    re.I,
)


async def du_bao_lich(
    flags: AssistantFlags,
    bat_dau: dt.date | None,
    n: int,
    trace: AnswerTrace,
    hom_nay: dt.date,
) -> dict | None:
    """Ngày đi có ít nhất 1 ngày trong 7 ngày tới ⇒ 1 lần lấy dự báo (cache 30 phút)."""
    if bat_dau is None or not flags.thoi_tiet or flags.du_bao is None:
        return None
    if not any(0 <= (bat_dau + dt.timedelta(days=k) - hom_nay).days < tt.SO_NGAY for k in range(n)):
        return None
    kq = await flags.du_bao()
    trace.tools.append({"name": "thoi_tiet", "ms": kq.ms, "by": "code", "trang_thai": kq.trang_thai, "loi": kq.loi})
    if kq.trang_thai != "ok":
        vet_tool(
            trace,
            "thoi_tiet",
            by="code",
            tham_so={"bat_dau": str(bat_dau), "so_ngay": n},
            ket_qua=f"{kq.trang_thai}: {kq.loi or tt.CAU_LOI}",
            ms=kq.ms,
        )
        return None
    preview = " | ".join(f"{d['ngay']}: {tt.dong_ngay(d)}" for d in kq.ngay[:n])
    vet_tool(
        trace,
        "thoi_tiet",
        by="code",
        tham_so={"bat_dau": str(bat_dau), "so_ngay": n},
        ket_qua=preview or f"ok ({len(kq.ngay)} ngày)",
        ms=kq.ms,
    )
    return {"ngay": {d["ngay"]: d for d in kq.ngay}, "nguon": tt.dong_nguon(kq)}


CAU_O_MOT_NGAY = "Lịch đi trong ngày (không có đêm nào) nên mình chưa gợi ý chỗ ở."


def dong_du_bao(bang, khung: dict, db: dict | None) -> list[dict]:
    """Dòng dự báo theo ngày của lịch + 'Nếu mưa' + dòng nguồn."""
    if db is None:
        return [{"cau": lt2.CAU_CHUA_DU_BAO}] if any(khung.get("ngay_thang") or ()) else []
    dong: list[dict] = []
    for ng, ngay in zip(khung["ngay"], khung["ngay_thang"]):
        d = db["ngay"].get(dt.date.fromisoformat(ngay)) if ngay else None
        if d is None:
            continue
        dong.append({"cau": f"Ngày {ng['ngay']} — {tt.dong_ngay(d)}.", "ngay": ng["ngay"]})
        if d["xs"] is not None and d["xs"] >= lt2.NGUONG_MUA:
            dong.append({"cau": dong_neu_mua(bang, khung, ng), "ngay": ng["ngay"]})
    return dong + [{"cau": db["nguon"]}] if dong else []


def ngay_mua_xep(db: dict | None) -> dict | None:
    """Dict `mua` cho bộ xếp: chỉ ngày có lượng mưa dự báo ≥ `MM_MUA_XEP` mm."""
    if db is None:
        return None
    return {k: v["xs"] for k, v in db["ngay"].items() if v["xs"] is not None and v["mua"] >= lt2.MM_MUA_XEP}


_LOAI_THAY_MUA_THEO_DIEM = {"dai_noi": frozenset({"duyet_thi_duong"})}


def ds_diem_thay_mua(
    bang,
    old: dict,
    buoi: str,
    da_dung: set[str],
    han_che: bool,
    ngay_thuc: dt.date | None,
    *,
    chi_cung_cum: bool = False,
    uu_tien_gon: bool = False,
    extra_loai_tru=None,
) -> list[dict]:
    """Liệt kê và xếp hạng các điểm trong nhà / có mái che thay cho `old` khi trời mưa."""
    loai_tru = set(_LOAI_THAY_MUA_THEO_DIEM.get(old["id"], ()))
    if extra_loai_tru:
        loai_tru.update(extra_loai_tru)
    old_phut = lt2.PHUT.get(old.get("thoi_luong")) if uu_tien_gon else None
    ung_vien = [
        d
        for d in bang.diem
        if d["id"] not in da_dung
        and d["id"] not in loai_tru
        and not d.get("la_quan")
        and not d.get("chi_muc_toi")
        and d.get("trong_nha") in ("trong_nha", "ca_hai")
        and (not chi_cung_cum or d.get("cum") == old.get("cum"))
        and buoi in (d.get("buoi") or ())
        and not (han_che and d.get("bac_thang") == "nhieu")
        and (ngay_thuc is None or (lt2.dung_thu(d, ngay_thuc) and not lt2.tam_dung(d, ngay_thuc)))
    ]
    ung_vien.sort(
        key=lambda d: (
            old_phut is not None and (lt2.PHUT.get(d.get("thoi_luong")) or 0) > old_phut,
            d.get("trong_nha") != "trong_nha",
            d.get("cum") != old.get("cum"),
            d["id"],
        )
    )
    return ung_vien


def chon_diem_thay_mua(
    bang,
    old: dict,
    buoi: str,
    da_dung: set[str],
    han_che: bool,
    ngay_thuc: dt.date | None,
    *,
    chi_cung_cum: bool = False,
    extra_loai_tru=None,
) -> dict | None:
    """Chọn 1 điểm trong nhà / có mái che thay cho `old` khi trời mưa (dùng chung cho gợi ý & F5)."""
    ds = ds_diem_thay_mua(
        bang, old, buoi, da_dung, han_che, ngay_thuc,
        chi_cung_cum=chi_cung_cum, extra_loai_tru=extra_loai_tru,
    )
    return ds[0] if ds else None


def dong_neu_mua(bang, khung: dict, ng: dict) -> str:
    """Ngày dự báo mưa ≥ ngưỡng ⇒ luôn đúng 1 dòng 'Nếu mưa', đồng bộ bộ lọc đoàn & ngày mở cửa với F5."""
    by_id = bang.theo_id
    ts = khung.get("tham_so") or {}
    han_che = bool((ts.get("tre_em") or 0) >= 1 or ts.get("lon_tuoi"))
    ngay_thuc = None
    ngay_thang = khung.get("ngay_thang") or ()
    idx_ngay = ng.get("ngay")
    if isinstance(idx_ngay, int) and 1 <= idx_ngay <= len(ngay_thang) and isinstance(ngay_thang[idx_ngay - 1], str):
        with contextlib.suppress(ValueError):
            ngay_thuc = dt.date.fromisoformat(ngay_thang[idx_ngay - 1])
    da_dung = set(lt2.diem_v2(khung))
    ngoai: list[str] = []
    for b in lt2.BUOI_NGAY:
        for j in ng["buoi"][b]:
            if by_id[j]["trong_nha"] != "ngoai_troi":
                continue
            ngoai.append(j)
            cand = chon_diem_thay_mua(
                bang, by_id[j], b, da_dung, han_che, ngay_thuc,
                chi_cung_cum=True, extra_loai_tru=ts.get("loai_tru"),
            )
            if cand is not None:
                nhan = "trong nhà" if cand["trong_nha"] == "trong_nha" else "có phần trong nhà"
                return f"Nếu mưa ngày {ng['ngay']}: có thể thay {by_id[j]['ten']} bằng {cand['ten']} ({nhan})."
    if ngoai:
        return (
            f"Nếu mưa ngày {ng['ngay']}: {by_id[ngoai[0]]['ten']} ở ngoài trời và gần đó "
            "chưa có điểm trong nhà để thay — mang áo mưa hoặc đổi ngày."
        )
    return (
        f"Nếu mưa ngày {ng['ngay']}: các điểm trong ngày đều trong nhà hoặc có phần trong nhà, "
        "vẫn đi được — nhớ mang áo mưa."
    )


logger = logging.getLogger(__name__)


def _resolve_planner_engine(flags: AssistantFlags) -> str:
    """Ưu tiên `HUE_PLANNER_ENGINE` > `flags.planner_engine` > `'greedy_v2'`; sai giá trị thì fail-open."""
    env_raw = os.getenv(PLANNER_ENGINE_ENV)
    raw = env_raw if (env_raw is not None and env_raw.strip()) else getattr(flags, "planner_engine", None)
    eng = str(raw or "greedy_v2").strip().lower() or "greedy_v2"
    if eng not in lt2.VALID_PLANNER_ENGINES:
        logger.warning("planner_engine không hợp lệ (%r) — fail-open về 'greedy_v2'.", raw)
        return "greedy_v2"
    return eng


async def chuan_bi(
    query: str,
    retrieval_service,
    context_builder,
    trace: AnswerTrace,
    flags: AssistantFlags,
    today: str | None,
    sua: dict | None = None,
) -> str:
    """Xếp + lấy nguồn + dựng `lich` (lưu ở `trace.lich_v2`); trả tin nhắn gửi model."""
    bang = flags.bang_lich_v2
    ngay_di = sua["ngay_di"] if sua else trace.truong.get("ngay_di")
    bat_dau = dt.date.fromisoformat(ngay_di) if ngay_di else None
    khung = sua["khung"] if sua else None
    ts = lt2.tu_truong(trace.truong) if khung is None else None
    db = await du_bao_lich(flags, bat_dau, (ts.so_ngay if ts else khung["tham_so"]["so_ngay"]), trace, tt.hom_nay_vn())
    mua = ngay_mua_xep(db)
    if khung is None:
        engine = _resolve_planner_engine(flags)
        loai_tru = frozenset(i for i in ts.loai_tru if i in bang.theo_id)
        plan_kw: dict = {"engine": engine, **({"loai": loai_tru} if loai_tru else {})}
        if engine != "greedy_v2" and lt2.PHUT_KHU is None and flags.khoang_cach_bang is not None:
            plan_kw["phut_bang"] = lt2.bu_phut_khu(bang, kc.bang_phut(flags.khoang_cach_bang))
        if engine != "greedy_v2" and flags.toa_do_lich is not None:
            plan_kw["toa_do"] = flags.toa_do_lich
        if engine != "greedy_v2":
            khung = await asyncio.to_thread(
                lt2.plan_itinerary, bang, ts, ngay_bat_dau=bat_dau, mua=mua, **plan_kw
            )
        else:
            khung = lt2.plan_itinerary(bang, ts, ngay_bat_dau=bat_dau, mua=mua, **plan_kw)
    nhap = lt2.tin_nhan_model(lt2.dung_lich(bang, khung, dict.fromkeys(lt2.diem_v2(khung), 0)), "")
    chon = {
        j: bang.theo_id[j]["doan_mo_ta"]
        for j in dict.fromkeys(lt2.diem_v2(khung))
        if bang.theo_id[j].get("doan_mo_ta")
    }
    co = await asyncio.to_thread(retrieval_service.lay_doan, list(chon.values())) if chon else {}
    doan_chon = {j: co[c] for j, c in chon.items() if c in co}
    packed, nguon, _ = await lay_nguon_lich(
        bang, khung, query, retrieval_service, context_builder, trace, today, None,
        nhap=nhap, lay_ve=False, max_doan=MAX_DOAN, tim_mo_ta=TIM_MO_TA, doan_chon=doan_chon,
    )
    lich = lt2.dung_lich(
        bang, khung, nguon, ngay_di, dong_du_bao(bang, khung, db),
        flags.toa_do_lich if flags.ban_do_lich else None, flags.anh_lich_bang if flags.anh_lich else None,
    )
    lich_id = (sua.get("lich_id") if sua else None) or secrets.token_hex(8)
    sua_khong_doi = sua is not None and not any(d.get("duoc") for d in (sua.get("thay_doi") or ()))
    lich_rev = trace.rev_lich_cu if (sua_khong_doi and trace.rev_lich_cu) else secrets.token_hex(6)
    lich["lich_id"] = lich_id
    lich["lich_rev"] = lich_rev
    lich["tinh_chinh"] = goi_y_tinh_chinh(khung["tham_so"])
    gan_o_an(
        lich,
        bang,
        khung,
        flags,
        khung_cu=sua.get("khung_cu") if sua else None,
        an_cu=sua.get("an_cu") if sua else None,
    )
    giu_cau: dict[str, str] = {}
    if sua:
        lich["thay_doi"] = sua["thay_doi"]
        lich["sua_ap"] = sua["sua_ap"]
        nut = sl.nut_hoan_tac(khung, ngay_di, sua["thay_doi"]) if flags.sua_lich_hoan_tac else None
        if nut:
            lich["hoan_tac"] = nut
    cau_cu = sua["cau_cu"] if sua else (trace.lich_luu.get("cau") if trace.lich_luu else None)
    if cau_cu:
        for m in lt2.moi_muc(lich):
            cu = cau_cu.get(m["id_diem"])
            if cu and m["nguon"] is not None:
                giu_cau[m["id_muc"]] = CITATION_PATTERN.sub(f"[{m['nguon']}]", cu)
    trace.lich_v2 = {
        "lich": lich,
        "loi_khung": lt2.kiem_khung_v2(bang, khung),
        "cau": None,
        "loi_cau": None,
        "khung": khung,
        "ngay_di": ngay_di,
        "mua": mua,
        "giu_cau": giu_cau,
        "lich_id": lich_id,
        "lich_rev": lich_rev,
    }
    trace.buoc_lich += [
        {"buoc": "xep_xong", "n_diem": len(lt2.diem_v2(khung))},
        {"buoc": "lay_nguon", "n_doan": len(packed.sources)},
    ]
    moi = {**lich, "ngay": [{**ng, "muc": [m for m in ng["muc"] if m["id_muc"] not in giu_cau]} for ng in lich["ngay"]]}
    return lt2.tin_nhan_model(moi, packed.text)


def gan_o_an(
    lich: dict,
    bang,
    khung: dict,
    flags: AssistantFlags,
    *,
    khung_cu: dict | None = None,
    an_cu: list[dict] | None = None,
) -> None:
    """Theo cờ: nơi ở (`o_dau`) và quán mỗi bữa (`an`) — đều do code chọn (neo quán cũ cho ngày không sửa)."""
    if flags.luu_tru_lich:
        muc = khung["tham_so"].get("ngan_sach")
        if muc:
            lich["o_dau"] = lt2.o_dau_khung(flags.luu_tru_bang, bang, khung, muc)
            if getattr(flags, "xuat_nang_cao", False) and lich["o_dau"] is not None and muc != "homestay":
                ngay_di = (lich.get("tham_so") or {}).get("ngay_di") or ((khung.get("ngay_thang") or [None])[0])
                ltl.gan_xuat_nang_cao_o_dau(
                    lich["o_dau"],
                    {**khung["tham_so"], "ngay_di": ngay_di},
                    bang_luu_tru=flags.luu_tru_bang,
                )
            if len(khung["ngay"]) < 2:
                lich.setdefault("ghi_chu", []).append({"ma": "o_dau_mot_ngay", "cau": CAU_O_MOT_NGAY})
        elif len(khung["ngay"]) >= 2:
            lich["cho_o_link"] = True
    if flags.quan_lich:
        if khung_cu is khung and isinstance(an_cu, list):
            lich["an"] = copy.deepcopy(an_cu)
        else:
            lich["an"] = ql.an_uong(
                flags.quan_bang,
                bang,
                khung,
                flags.quan_toa_do,
                flags.quan_trua_kho_truoc,
                khung_cu=khung_cu,
                an_cu=an_cu,
            )


def dong_quan_doi(bang, cu: dict, moi: dict, flags: AssistantFlags, an_cu: list[dict] | None = None) -> list[dict]:
    """Lượt sửa: 1 dòng báo thật khi quán gợi ý của ngày không sửa cũng đổi theo chống trùng."""
    if not flags.quan_lich:
        return []

    an_ban_cu = (
        an_cu
        if an_cu is not None
        else ql.an_uong(flags.quan_bang, bang, cu, flags.quan_toa_do, flags.quan_trua_kho_truoc)
    )
    an_ban_moi = ql.an_uong(
        flags.quan_bang,
        bang,
        moi,
        flags.quan_toa_do,
        flags.quan_trua_kho_truoc,
        khung_cu=cu,
        an_cu=an_ban_cu,
    )
    q_cu = {(a["ngay"], a["bua"]): [q["ten"] for q in a["quan"]] for a in an_ban_cu}
    q_moi = {(a["ngay"], a["bua"]): [q["ten"] for q in a["quan"]] for a in an_ban_moi}
    nguyen = {a["ngay"] for a, b in zip(cu["ngay"], moi["ngay"]) if a["buoi"] == b["buoi"]}
    ngay = sorted(
        {n for n, bua in q_cu.keys() | q_moi.keys() if n in nguyen and q_cu.get((n, bua)) != q_moi.get((n, bua))}
    )
    if not ngay:
        return []
    msg = f"Quán ăn gợi ý của ngày {', '.join(map(str, ngay))} cũng đổi theo để các ngày không trùng quán."
    return [{"cau": msg, "duoc": True}]


def ghi_cau_bi_loai(trace: AnswerTrace, id_muc: str, ma: str, cau: str) -> None:
    """Câu model viết bị `kiem_cau` loại ⇒ giữ nguyên văn cho sổ vết."""
    trace.lich_v2.setdefault("cau_bi_loai", []).append({"id_muc": id_muc, "ma": ma, "cau": cau[:500]})


def hoan_tat(trace: AnswerTrace, flags: AssistantFlags, cau: dict[str, str], loi: dict[str, str]) -> None:
    """Câu cuối ⇒ `answer` chữ thuần + kiểm citation trên sổ nguồn."""
    trace.lich_v2.update(cau=cau, loi_cau=dict(Counter(loi.values())), so_cau_du_phong=len(loi))
    trace.answer = lt2.ghep_chu(trace.lich_v2["lich"], cau)
    check_citations(trace)


def _verify_kept_sentences(bang, lich: dict, giu_cau: dict[str, str]) -> dict[str, str]:
    """Kiểm từng câu tái dùng từ lịch trước; sai quy tắc thì thay bằng câu dự phòng 0 USD."""
    by_id = {m["id_muc"]: m for m in lt2.moi_muc(lich)}
    out: dict[str, str] = {}
    for id_muc, cu in giu_cau.items():
        item = by_id[id_muc]
        out[id_muc] = cu if not lt2.kiem_cau(bang, item, cu) else lt2.cau_du_phong(bang, item)
    return out


async def answer_v2(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    today: str | None,
    sua: dict | None = None,
) -> None:
    """`POST /api/chat`: một lần gọi không stream (dùng chung cho biểu mẫu và sửa lịch v2)."""
    if generator is None:
        raise GeneratorNotReadyError("generator is not ready")
    prompt = await chuan_bi(query, retrieval_service, context_builder, trace, flags, today, sua)
    bang, lich = flags.bang_lich_v2, trace.lich_v2["lich"]
    giu_cau = trace.lich_v2["giu_cau"]
    muc = {m["id_muc"]: m for m in lt2.moi_muc(lich) if m["id_muc"] not in giu_cau}
    cau = _verify_kept_sentences(bang, lich, giu_cau)
    loi: dict[str, str] = {}
    if not muc:
        trace.lich_v2["loi_model"] = None
        hoan_tat(trace, flags, cau, loi)
        return
    call_log, started = CallLog(), time.perf_counter()
    tu_model: list[dict] = []
    try:
        trace.generated, tu_model = await generator.generate_lich_v2(prompt, call_log)
    except LOI_MODEL as exc:
        trace.lich_v2["loi_model"] = type(exc).__name__
    finally:
        trace.generation_ms = elapsed_ms(started)
        record_llm_calls(trace, call_log.calls, ROUTE_TRO_LY_HUE, chi_tiet=getattr(call_log, "chi_tiet", None))
    sub_lich = {
        **lich,
        "ngay": [{**ng, "muc": [m for m in ng["muc"] if m["id_muc"] not in giu_cau]} for ng in lich["ngay"]],
    }
    cau_moi, loi_moi = lt2.chon_cau(bang, sub_lich, tu_model)
    cau.update(cau_moi)
    loi.update(loi_moi)
    da_ghi: set[str] = set()
    for x in tu_model:
        if loi_moi.get(x.get("id_muc")) not in (None, "thieu") and x["id_muc"] not in da_ghi:
            da_ghi.add(x["id_muc"])
            ghi_cau_bi_loai(trace, x["id_muc"], loi_moi[x["id_muc"]], x.get("cau") or "")
    hoan_tat(trace, flags, cau, loi)


async def _drain_stream_events(
    result,
    generator,
    extractor: lt2.CauStream,
    bang,
    muc: dict[str, dict],
    da_phat: dict[str, str],
    loi: dict[str, str],
    trace: AnswerTrace,
):
    stream_live = True
    events = result.stream_events()
    deadline = asyncio.get_running_loop().time() + generator.timeout
    try:
        while True:
            try:
                async with asyncio.timeout_at(deadline):
                    event = await anext(events)
            except StopAsyncIteration:
                stream_live = False
                break
            except TimeoutError:
                raise
            except Exception:
                stream_live = False
                raise
            if event.type == "raw_response_event" and event.data.type == "response.output_text.delta":
                for x in extractor.feed(event.data.delta):
                    id_muc = x.get("id_muc")
                    if id_muc in muc and id_muc not in da_phat:
                        ma = lt2.kiem_cau(bang, muc[id_muc], x.get("cau") or "")
                        da_phat[id_muc] = lt2.cau_du_phong(bang, muc[id_muc]) if ma else x["cau"].strip()
                        if ma:
                            loi[id_muc] = ma
                            ghi_cau_bi_loai(trace, id_muc, ma, x.get("cau") or "")
                        yield "lich_cau", {"id_muc": id_muc, "cau": da_phat[id_muc]}
    finally:
        if stream_live:
            result.cancel()
            with anyio.CancelScope(shield=True):
                with anyio.move_on_after(STREAM_DRAIN_SECONDS):
                    async for _ in result.stream_events():
                        pass


async def stream_v2(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    today: str | None,
    sua: dict | None = None,
):
    """`POST /api/chat/stream`: phát `lich_khung` trước khi gọi model, rồi `lich_cau`, `lich_xong`, `delta`."""
    if generator is None:
        raise GeneratorNotReadyError("generator is not ready")
    yield "status", {"stage": "lich_trinh", "buoc": "dang_xep"}
    prompt = await chuan_bi(query, retrieval_service, context_builder, trace, flags, today, sua)
    bang, lich = flags.bang_lich_v2, trace.lich_v2["lich"]
    giu_cau = trace.lich_v2["giu_cau"]
    muc = {m["id_muc"]: m for m in lt2.moi_muc(lich) if m["id_muc"] not in giu_cau}
    yield "lich_khung", lich
    da_phat = _verify_kept_sentences(bang, lich, giu_cau)
    loi: dict[str, str] = {}
    for id_muc, cau in da_phat.items():
        yield "lich_cau", {"id_muc": id_muc, "cau": cau}
    if not muc:
        trace.lich_v2["loi_model"] = None
        yield "lich_xong", {"so_cau_du_phong": 0}
        hoan_tat(trace, flags, da_phat, loi)
        yield "delta", trace.answer
        return
    yield "status", {"stage": "generating"}
    result, call_log = generator.start_lich_v2_stream(prompt)
    started, generator_started = time.perf_counter(), time.monotonic()
    extractor = lt2.CauStream()
    try:
        async with contextlib.aclosing(
            _drain_stream_events(result, generator, extractor, bang, muc, da_phat, loi, trace)
        ) as drained:
            async for ev in drained:
                yield ev
        trace.generated, _ = generator.finish_lich_v2_stream(result, call_log, generator_started)
    except LOI_MODEL as exc:
        trace.lich_v2["loi_model"] = type(exc).__name__
    finally:
        trace.generation_ms = elapsed_ms(started)
        record_llm_calls(trace, call_log.calls, ROUTE_TRO_LY_HUE, chi_tiet=getattr(call_log, "chi_tiet", None))
    for id_muc, m in muc.items():
        if id_muc not in da_phat:
            da_phat[id_muc], loi[id_muc] = lt2.cau_du_phong(bang, m), "thieu"
            yield "lich_cau", {"id_muc": id_muc, "cau": da_phat[id_muc]}
    hoan_tat(trace, flags, dict(da_phat), loi)
    yield "lich_xong", {"so_cau_du_phong": len(loi)}
    yield "delta", trace.answer


async def _parse_edit_actions(
    query: str,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    bang,
    luu: dict,
) -> tuple[list, list, int, int, bool, list]:
    call_log = CallLog()
    try:
        goi_y = tuple(trace.goi_y_sua or ()) if flags.sua_lich_them_khong_the else ()
        hist = tuple(trace.history[-2:]) if trace.history else ()
        tin_nhan_kw = {**({"goi_y": goi_y} if goi_y else {}), **({"history": hist} if hist else {})}
        ra = await generator.hieu_sua(
            sl.tin_nhan_hieu(bang, luu, query, **tin_nhan_kw),
            call_log,
            **({"chua_ho_tro": True} if flags.sua_lich_chua_ho_tro else {}),
            **({"buoi_toi": True} if flags.sua_lich_buoi_toi else {}),
            **({"kem_hoi": True} if flags.sua_lich_kem_hoi else {}),
            **({"bo_toi_hoi": True} if flags.bo_toi_hoi_lai else {}),
        )
        hoi_them = any(h.loai == sl.HOI_THEM for h in ra)
        ra = [h for h in ra if h.loai != sl.HOI_THEM]
        hanh_dong, bi_chan = sl.loc_hanh_dong([h for h in ra if h.loai != sl.CHUA_HO_TRO], query, luu, bang)
        trong = {*vi_tri(luu["khung"]), *ngay_toi(luu["khung"])}
        hanh_dong, khong_neo = (
            (hanh_dong, [])
            if goi_y
            else sl.loc_bo_thay(bang, hanh_dong, query, trong)
        )
        q_clean = (query or "").strip()
        if khong_neo and hist and (
            _NOI_MACH_SUA.fullmatch(q_clean) or (_NOI_MACH_MO.search(q_clean) and "?" not in q_clean)
        ):
            ctx_cau = " ".join(f"{u or ''} {a or ''}" for u, a in hist)
            _, khong_neo_ctx = sl.loc_bo_thay(bang, khong_neo, ctx_cau, trong)
            rescued = [h for h in khong_neo if h not in khong_neo_ctx]
            if rescued:
                hanh_dong = hanh_dong + rescued
                khong_neo = khong_neo_ctx
        cht = len(ra) - len([h for h in ra if h.loai != sl.CHUA_HO_TRO])
    except GenerationError:
        ra, hanh_dong, bi_chan, cht, hoi_them, khong_neo = [], [], 0, 0, False, []
    finally:
        record_llm_calls(trace, call_log.calls, "sua_lich", chi_tiet=getattr(call_log, "chi_tiet", None))
    return ra, hanh_dong, bi_chan, cht, hoi_them, khong_neo


def _apply_edit_fallback_outcomes(
    kq: dict,
    bang,
    luu: dict,
    query: str,
    flags: AssistantFlags,
    *,
    bi_chan: int,
    cht: int,
    doc_cau: list,
    hoi_them: bool,
) -> dict:
    if sl.la_viec_ngay_chua_lam(query) and not any(f == "so_ngay" for f, _, _ in kq["doi_truong"]):
        sach = not (kq["da_ap"] or kq["khong_doi"] or kq["doi_truong"] or kq["ngay_di"] or kq["the"] or bi_chan)
        so_ngay = luu["khung"]["tham_so"]["so_ngay"]
        cap = sl.cap_ngay_doi_cho(query, so_ngay) if flags.sua_lich_doi_cho_ngay and sach else None
        if cap is None and hoi_them and flags.sua_lich_doi_cho_ngay and sach:
            cap = sl.cap_ngay_doi_cho_kem_hoi(query, luu["khung"]["tham_so"]["so_ngay"])
        if cap:
            kq = sl.doi_cho_ngay(bang, luu, *cap)
        else:
            kq["chua_lam"].append(sl.VIEC_KHAC)
    elif cht and not doc_cau:
        kq["chua_lam"].append(sl.CHUA_HO_TRO)
    elif bi_chan:
        kq["chua_lam"].append("doi_so_ngay")
    if co_dia_danh_ngoai_hue(query) and not kq["da_ap"] and all(f == "so_ngay" for f, _, _ in kq["doi_truong"]):
        kq["doi_truong"] = []
        kq["xep_lai"] = None
        kq["khung"] = copy.deepcopy(luu["khung"])
        kq["luu"] = copy.deepcopy(luu)
        kq["khong_doi"] = [k for k in kq["khong_doi"] if k.get("ma_luat") != "ngoai_bang"]
        kq["chua_lam"] = [sl.NGOAI_HUE]
    if hoi_them:
        kq["hoi_them"] = True
    return kq


def _finalize_edit_trace(bang, trace: AnswerTrace, flags: AssistantFlags, kq: dict, **vet_extra) -> None:
    if flags.sua_lich_them_khong_the:
        trace.goi_y_moi = sl.cau_goi_y(bang, kq)
    thay_doi = sl.thay_doi(bang, kq)
    if kq["the"] is None or kq["da_ap"]:
        # các dòng của lượt sửa ⇒ ô lịch sử (`api.conversations.format_schedule_edit_note`)
        trace.sua_dong = tuple(d["cau"] for d in thay_doi)
    trace.vet.setdefault("sua", {}).update(chon_the=trace.sua_chon, thay_doi=thay_doi, **vet_extra)
    trace.sua = {
        "n_hanh_dong": len(kq["da_ap"]) + len(kq["khong_doi"]) + len(kq["chua_lam"]),
        "n_ap": len(kq["da_ap"]) + len(kq["doi_truong"]),
        "n_khong": len(kq["khong_doi"]),
        "the": kq["the"] is not None,
        **({"hoi_them": True} if kq.get("hoi_them") else {}),
    }


def _empty_khong_doi_kq(luu: dict, khong_doi: list[dict], *, hoi_them: bool = False) -> dict:
    kq = {
        "da_ap": [], "khong_doi": list(khong_doi), "chua_lam": [], "doi_truong": [],
        "the": None, "ngay_di": None, "xep_lai": None,
        "khung": copy.deepcopy(luu["khung"]), "luu": copy.deepcopy(luu),
    }
    if hoi_them:
        kq["hoi_them"] = True
    return kq


def _resolve_deterministic_fallbacks(
    bang,
    luu: dict,
    query: str,
    hanh_dong: list,
    doc_cau: list,
    trace: AnswerTrace,
    flags: AssistantFlags,
    *,
    bi_chan: int,
    hoi_them: bool,
) -> tuple[list, list, dict | None]:
    """Xử lý tất định quán cà phê theo thứ tự, buổi nghỉ, và chỉ dẫn nút Hoàn tác/Đổi buổi mưa."""
    if not hanh_dong and not bi_chan and not doc_cau:
        cf_hd, cf_loi = giai_quan_ca_phe_thu_tu(bang, luu, query)
        if cf_loi is not None:
            kq = _empty_khong_doi_kq(luu, [cf_loi], hoi_them=hoi_them)
            _finalize_edit_trace(bang, trace, flags, kq, quan_ca_phe_loi=True)
            return hanh_dong, doc_cau, kq
        if cf_hd:
            trace.vet["sua"]["doc_cau"] = True
            trace.vet["sua"]["quan_ca_phe_thu_tu"] = True
            return cf_hd, cf_hd, None
    elif len(hanh_dong) == 1 and hanh_dong[0].loai in ("bo_diem", "thay_diem") and la_cau_quan_ca_phe_thu_tu(
        hanh_dong[0].ten
    ):
        cf_hd, cf_loi = giai_quan_ca_phe_thu_tu(bang, luu, query)
        if cf_loi is not None:
            kq = _empty_khong_doi_kq(luu, [cf_loi], hoi_them=hoi_them)
            _finalize_edit_trace(bang, trace, flags, kq, quan_ca_phe_loi=True)
            return hanh_dong, doc_cau, kq
        if cf_hd:
            trace.vet["sua"]["quan_ca_phe_thu_tu"] = True
            return cf_hd, doc_cau, None
    if not hanh_dong and not bi_chan and not doc_cau:
        nghi_slot = sl.nghi_buoi_tu_cau(luu, query)
        if nghi_slot is not None:
            kq = sl.bo_buoi_nghi(bang, luu, *nghi_slot)
            if hoi_them:
                kq["hoi_them"] = True
            _finalize_edit_trace(bang, trace, flags, kq, nghi_buoi=list(nghi_slot))
            return hanh_dong, doc_cau, kq
        thao_tac = loai_thao_tac_nut_lich(query)
        if thao_tac is not None:
            cau_hd = CAU_HUONG_DAN_HOAN_TAC if thao_tac == "hoan_tac" else CAU_HUONG_DAN_DOI_MUA
            diem_hd = "hoàn tác" if thao_tac == "hoan_tac" else "đổi buổi mưa"
            kq = _empty_khong_doi_kq(
                luu, [{"diem": diem_hd, "ma_luat": "huong_dan_nut", "cau": cau_hd}], hoi_them=hoi_them
            )
            _finalize_edit_trace(bang, trace, flags, kq, huong_dan_nut=thao_tac)
            return hanh_dong, doc_cau, kq
    return hanh_dong, doc_cau, None


def _kiem_thu_va_chieu_thay(
    bang,
    luu: dict,
    query: str,
    hanh_dong: list,
    trace: AnswerTrace,
    flags: AssistantFlags,
    *,
    goi_y_them,
    bi_chan: int,
    hoi_them: bool,
) -> tuple[list, list[dict], dict | None]:
    """Đối chiếu thứ/ngày dương lịch (kể cả khi `hieu_sua` trả rỗng) và chặn đảo chiều thay điểm."""
    if hanh_dong and goi_y_them is None:
        hanh_dong, thu_loi = sl.doi_chieu_thu_trong_cau(hanh_dong, query, luu)
        if hanh_dong:
            hanh_dong, da_dao = kiem_chieu_thay_diem(bang, hanh_dong, query, luu)
            if da_dao:
                trace.vet["sua"]["sua_dao_chieu_thay"] = True
        return hanh_dong, thu_loi, None
    if goi_y_them is None and not hanh_dong and not bi_chan:
        thu_loi = kiem_mau_thuan_ngay_trong_cau_sua(query, luu)
        if thu_loi:
            kq = _empty_khong_doi_kq(luu, thu_loi, hoi_them=hoi_them)
            _finalize_edit_trace(bang, trace, flags, kq, thu_loi=len(thu_loi))
            return hanh_dong, thu_loi, kq
    return hanh_dong, [], None


def _empty_outside_hue_kq(bang, luu: dict, trace: AnswerTrace) -> dict:
    kq = {
        "da_ap": [], "khong_doi": [], "chua_lam": [sl.NGOAI_HUE], "doi_truong": [],
        "the": None, "ngay_di": None, "xep_lai": None,
        "khung": copy.deepcopy(luu["khung"]), "luu": copy.deepcopy(luu),
    }
    thay_doi = sl.thay_doi(bang, kq)
    trace.sua_dong = tuple(d["cau"] for d in thay_doi)
    trace.vet.setdefault("sua", {}).update(chon_the=trace.sua_chon, thay_doi=thay_doi)
    trace.sua = {"n_hanh_dong": 1, "n_ap": 0, "n_khong": 0, "the": False}
    return kq


async def hieu_va_ap(query: str, generator, trace: AnswerTrace, flags: AssistantFlags) -> dict | None:
    """Câu người dùng ⇒ hiểu ý ⇒ áp trên lịch đã lưu; trả None khi không phải lệnh sửa."""
    bang, luu = flags.bang_lich_v2, trace.lich_luu
    luu_tru = flags.luu_tru_bang if flags.luu_tru_lich else None
    chon = trace.sua_chon
    if chon is None and (co_dau_hieu_chan_tu_do(query) or nho_lam_thay(query) is not None):
        trace.sua = {"n_hanh_dong": 0}
        return None
    if chon is None and flags.sua_lich_hoi_truoc and flags.toi_goi_ten:
        chon = sl.chon_doi_toi(bang, query, trace.goi_y_sua)
    if chon is not None:
        extra = (
            {"them_hoi_truoc": True, "dong_y_doi_toi": True, **({"toi_goi_ten": True} if flags.toi_goi_ten else {})}
            if flags.sua_lich_hoi_truoc
            else {}
        )
        kq = sl.ap(bang, luu, [], sua_chon=chon, luu_tru=luu_tru, **extra)
        _finalize_edit_trace(bang, trace, flags, kq)
        return kq
    goi_y_them = chon_goi_y_them(bang, query, trace.goi_y_sua) if flags.sua_lich_hoi_truoc else None
    if goi_y_them is not None:
        hanh_dong, tu_xep_goi_y = goi_y_them
        ra, bi_chan, cht, hoi_them, khong_neo, doc_cau = hanh_dong, 0, 0, False, [], []
    else:
        tu_xep_goi_y = False
        ra, hanh_dong, bi_chan, cht, hoi_them, khong_neo = await _parse_edit_actions(
            query, generator, trace, flags, bang, luu
        )
        doc_cau = (
            sl.doi_buoi_tu_cau(bang, luu, query)
            if flags.sua_lich_doi_cho_code and cht and not hanh_dong and not bi_chan
            else []
        )
        if doc_cau:
            hanh_dong = doc_cau
    trace.vet["sua"] = {
        "hanh_dong": [h.model_dump(exclude_none=True) for h in hanh_dong],
        "bi_chan": bi_chan,
        "chua_ho_tro": cht,
        "doc_cau": bool(doc_cau),
        "model_ra": [h.model_dump(exclude_none=True) for h in ra],
        **({"hoi_them": True} if hoi_them else {}),
        **({"khong_neo": len(khong_neo)} if khong_neo else {}),
    }
    hanh_dong, doc_cau, early_kq = _resolve_deterministic_fallbacks(
        bang, luu, query, hanh_dong, doc_cau, trace, flags, bi_chan=bi_chan, hoi_them=hoi_them
    )
    if early_kq is not None:
        return early_kq
    hanh_dong, thu_loi, early_kq = _kiem_thu_va_chieu_thay(
        bang, luu, query, hanh_dong, trace, flags,
        goi_y_them=goi_y_them, bi_chan=bi_chan, hoi_them=hoi_them,
    )
    if early_kq is not None:
        return early_kq
    if thu_loi and not hanh_dong and not bi_chan and not cht:
        kq = _empty_khong_doi_kq(luu, thu_loi, hoi_them=hoi_them)
        _finalize_edit_trace(bang, trace, flags, kq, thu_loi=len(thu_loi))
        return kq
    if not hanh_dong and not bi_chan and not cht:
        if co_dia_danh_ngoai_hue(query):
            return _empty_outside_hue_kq(bang, luu, trace)
        trace.sua = {"n_hanh_dong": 0}
        return None
    ngay_moi = None
    if any(h.loai == "doi_ngay_di" for h in hanh_dong):
        hom = tt.hom_nay_vn()
        ngay_moi = sl.ngay_di_moi(query, hom)
        if "ngay" in ngay_moi:
            db = await du_bao_lich(flags, ngay_moi["ngay"], lt2.SO_NGAY_TOI_DA, trace, hom)
            mua_iso = {k.isoformat(): v for k, v in (ngay_mua_xep(db) or {}).items()}
            ngay_moi.update(mua=mua_iso, co_du_bao=db is not None)
    hoi_truoc_kw = (
        {
            "them_hoi_truoc": True,
            "tu_xep": sl.cho_tu_xep(query) or tu_xep_goi_y,
            "dong_y_chen": sl.dong_y_chen_cau(query),
            "chen_da_hoi": tuple(trace.goi_y_sua or ()),
            "dong_y_doi_cho": sl.diem_dong_y_doi_cho(
                bang, query, {*vi_tri(luu["khung"]), *ngay_toi(luu["khung"])}
            ),
        }
        if flags.sua_lich_hoi_truoc
        else {}
    )
    kq = sl.ap(
        bang,
        luu,
        hanh_dong,
        luu_tru=luu_tru,
        ngay_moi=ngay_moi,
        cau=query,
        **({"them_khong_the": True} if flags.sua_lich_them_khong_the else {}),
        **({"them_day": True} if flags.sua_lich_them_day else {}),
        **({"them_khu": True} if flags.sua_lich_them_khu else {}),
        **({"them_han_che": True} if flags.sua_lich_them_han_che else {}),
        **hoi_truoc_kw,
        **({"bo_toi_de_trong": True} if flags.bo_toi_de_trong else {}),
        **({"bo_toi_hoi_lai": True} if flags.bo_toi_hoi_lai else {}),
        **({"toi_goi_ten": True} if flags.toi_goi_ten else {}),
    )
    kq["chua_lam"] += [h.loai for h in khong_neo]
    if thu_loi:
        kq["khong_doi"] = list(thu_loi) + kq["khong_doi"]
    kq = _apply_edit_fallback_outcomes(
        kq, bang, luu, query, flags, bi_chan=bi_chan, cht=cht, doc_cau=doc_cau, hoi_them=hoi_them
    )
    _finalize_edit_trace(bang, trace, flags, kq)
    return kq


def _build_sua_payload(bang, luu: dict, kq: dict, flags: AssistantFlags) -> tuple[list[dict], dict]:
    an_cu = (
        copy.deepcopy(luu["an"])
        if flags.quan_lich and isinstance(luu.get("an"), list)
        else (
            ql.an_uong(flags.quan_bang, bang, luu["khung"], flags.quan_toa_do, flags.quan_trua_kho_truoc)
            if flags.quan_lich
            else None
        )
    )
    thay_doi = sl.thay_doi(bang, kq)
    n_duoc = sum(d["duoc"] for d in thay_doi)
    thay_doi[n_duoc:n_duoc] = dong_quan_doi(bang, luu["khung"], kq["khung"], flags, an_cu=an_cu)
    sua = {
        "khung": kq["khung"],
        "khung_cu": luu["khung"],
        "an_cu": an_cu,
        "ngay_di": kq["luu"]["ngay_di"],
        "thay_doi": thay_doi,
        "cau_cu": dict(luu.get("cau") or {}),
        "sua_ap": sl.sua_ap(kq),
        "lich_id": luu.get("lich_id"),
    }
    return thay_doi, sua


async def answer_sua(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    kq: dict,
) -> None:
    """Lượt sửa không stream (`POST /api/chat`): thẻ chọn `sua_the` hoặc cập nhật lịch v2."""
    bang = flags.bang_lich_v2
    if kq["the"] is not None and not kq["da_ap"]:
        trace.answer = f"Bạn muốn thay {kq['the']['ten_cu']} bằng điểm nào?"
        trace.sua_the = {**kq["the"], "thay_doi": sl.thay_doi(bang, kq), "sua_ap": sl.sua_ap(kq)}
        trace.fixed_outcome = "sua_the"
        return
    thay_doi, sua = _build_sua_payload(bang, trace.lich_luu, kq, flags)
    await answer_v2(
        query, retrieval_service, context_builder, generator, trace, flags, _today_v2(flags, trace), sua=sua
    )
    trace.lich_v2["loai"] = kq["luu"]["loai"]
    if kq["the"] is not None:
        trace.sua_the = {**kq["the"], "thay_doi": thay_doi, "sua_ap": sua["sua_ap"]}


async def stream_sua(
    query: str,
    retrieval_service,
    context_builder,
    generator,
    trace: AnswerTrace,
    flags: AssistantFlags,
    kq: dict,
):
    """Lượt sửa: thẻ chọn ⇒ một sự kiện `sua_the`; còn lại ⇒ stream sự kiện lịch v2 trên khung mới."""
    bang = flags.bang_lich_v2
    if kq["the"] is not None and not kq["da_ap"]:
        trace.answer = f"Bạn muốn thay {kq['the']['ten_cu']} bằng điểm nào?"
        trace.fixed_outcome = "sua_the"
        yield "sua_the", {**kq["the"], "thay_doi": sl.thay_doi(bang, kq), "sua_ap": sl.sua_ap(kq)}
        yield "delta", trace.answer
        return
    thay_doi, sua = _build_sua_payload(bang, trace.lich_luu, kq, flags)
    async with contextlib.aclosing(
        stream_v2(query, retrieval_service, context_builder, generator, trace, flags, _today_v2(flags, trace), sua)
    ) as stream:
        async for event in stream:
            yield event
    trace.lich_v2["loai"] = kq["luu"]["loai"]
    if kq["the"] is not None:
        yield "sua_the", {**kq["the"], "thay_doi": thay_doi, "sua_ap": sua["sua_ap"]}


def _today_v2(flags: AssistantFlags, trace: AnswerTrace) -> str | None:
    return resolve_today(flags, trace)


def luu_sau_luot(trace: AnswerTrace, flags: AssistantFlags) -> dict | None:
    """Sau lượt lịch bản 2 đạt: trạng thái lưu của cuộc."""
    v = trace.lich_v2
    if v is None or v.get("cau") is None or v.get("loi_khung"):
        return None
    thay_doi = v["lich"].get("thay_doi")
    if thay_doi is not None and not any(d["duoc"] for d in thay_doi):
        return None
    luu = sl.luu_tu_lich(v["khung"], v["ngay_di"], v["mua"])
    luu["lich_id"] = v.get("lich_id") or (v.get("lich") or {}).get("lich_id") or secrets.token_hex(8)
    luu["lich_rev"] = v.get("lich_rev") or (v.get("lich") or {}).get("lich_rev") or secrets.token_hex(6)
    luu["loai"] = list(v.get("loai") or [])
    muc = {m["id_muc"]: m["id_diem"] for m in lt2.moi_muc(v["lich"]) if m.get("id_diem")}
    luu["cau"] = {muc[k]: c for k, c in v["cau"].items() if k in muc}
    if isinstance((v.get("lich") or {}).get("an"), list):
        luu["an"] = copy.deepcopy(v["lich"]["an"])
    return luu
