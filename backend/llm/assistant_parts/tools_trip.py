"""Trip-oriented tools: itinerary, weather/storm forecast, lunar calendar, tickets, and lodging."""

import time
from typing import Literal

from llm import itinerary_v1 as lt
from llm import itinerary_v2 as lt2
from llm import lodging_recommendations as gylt
from llm import lunar_calendar as nl
from llm import place_cards as thn
from llm import place_comparison as ss
from llm import ticket_pricing as tv
from llm import weather_forecast as tt
from llm.assistant_parts.retrieval_tools import lay_nguon_lich
from llm.assistant_parts.trace import (
    AnswerTrace,
    add_tool_source,
    elapsed_ms,
    la_luot_nguy_hiem_bao_lu,
    phan_hoi_lap,
    today_vn,
    vet_tool,
)
from llm.clarify_form import the_hoi_lai
from llm.date_number_parser import do_ngay_di
from llm.full_corpus_prompt import LICH_TRINH_LUAT, THOI_TIET_BAO_LU_MO_TA


def _check_repeat_or_limit(
    trace: AnswerTrace,
    entry: dict,
    tool_name: str,
    tham_so: dict,
    chong_lap: bool,
    khoa: tuple,
    da_goi: dict[tuple, int | None],
    action_label: str,
    lan: int,
    max_calls: int,
    limit_msg: str,
) -> str | None:
    if chong_lap and khoa in da_goi:
        entry["lap"] = True
        vet_tool(trace, tool_name, tham_so=tham_so, ket_qua="lap", ms=0.0)
        return phan_hoi_lap(da_goi[khoa], action_label)
    if lan >= max_calls:
        entry["het_luot"] = True
        vet_tool(trace, tool_name, tham_so=tham_so, ket_qua="het_luot", ms=0.0)
        return limit_msg
    return None


def _itinerary_steps(khung: dict, loi: list, n_xep: int, n_sources: int) -> list[dict]:
    steps = [
        {"buoc": "xep_xong", "n_diem": n_xep},
        {"buoc": "kiem_luat_ok"} if not loi else {"buoc": "kiem_luat_loi", "n_loi": len(loi)},
    ]
    for k in khung["khong_xep"]:
        ly_do = lt.CAU_KHONG_XEP[k["ma_luat"]].format(diem=k["diem"])
        steps.append({"buoc": "bo_diem", "diem": k["diem"], "ly_do": ly_do})
    steps.append({"buoc": "lay_nguon", "n_doan": n_sources})
    return steps


def lich_trinh_for_turn(
    query: str,
    retrieval_service,
    context_builder,
    trace: AnswerTrace,
    today: str | None,
    instructions: str | None,
    bang,
    du_bao=None,
):
    """Hàm `lich_trinh` của **một lượt** (plan B5 bản 7 D1, D6, D14, D15)."""

    async def lich_trinh(
        so_ngay: lt.SoNgay | None,
        di_cung: lt.DiCung | None,
        kieu_di: lt.KieuDi | None,
        so_thich: lt.SoThich | None,
        them_diem: list[str] | None,
    ) -> str | dict:
        """Xếp lịch tham quan.

        Args:
            so_ngay: số ngày người dùng nói (1, 2, 3, 4+); chưa nói thì null.
            di_cung: người đi cùng nếu người dùng nói; chưa nói thì null.
            kieu_di: thong_tha hoặc day_lich nếu người dùng nói; chưa nói thì null.
            so_thich: sở thích chính nếu người dùng nói; chưa nói thì null.
            them_diem: tên điểm người dùng muốn ghé, đúng chữ người dùng gõ (tối đa 3); không có thì null.
        """
        started = time.perf_counter()
        trace.lich_calls += 1
        entry: dict = {"name": "lich_trinh"}
        try:
            if trace.lich_calls > 1:
                entry["het_luot"] = True
                return "Lịch đã xếp ở lần gọi trước trong lượt này; hãy viết câu trả lời theo khung đó."
            truong = trace.truong
            so_ngay_chot, tam = lt.chot_so_ngay(truong, so_ngay, query)
            if so_ngay_chot is None:
                entry["hoi_lai"] = True
                return the_hoi_lai("lich_trinh", ["so_ngay"], trace.search_query or query)
            tu_nut = truong or {}
            ts = lt.ThamSo(
                so_ngay=so_ngay_chot,
                di_cung=di_cung or tu_nut.get("di_cung"),
                kieu_di=kieu_di or tu_nut.get("kieu_di"),
                so_thich=so_thich or tu_nut.get("so_thich"),
                them_diem=tuple(them_diem or ()),
                so_ngay_tam=tam,
                hoi_toi=lt.hoi_buoi_toi(query),
            )
            khung = lt.xep(bang, ts)
            n_xep = len(lt.diem_trong_khung(khung))
            packed, nguon, nguon_ve = await lay_nguon_lich(
                bang, khung, query, retrieval_service, context_builder, trace, today, instructions
            )
            loi = lt.kiem_khung(bang, khung)
            trace.lich = {"khung": khung, "nguon": nguon, "nguon_ve": nguon_ve, "loi_khung": loi}
            if du_bao is not None:
                trace.lich["them_dong"] = await dong_thoi_tiet_lich(bang, khung, query, du_bao, trace)
            trace.buoc_lich += _itinerary_steps(khung, loi, n_xep, len(packed.sources))
            n_diem = len(lt.diem_trong_khung(khung))
            entry.update(n_diem=n_diem, n_new=len(packed.sources), n_khong_xep=len(khung["khong_xep"]))
            chu = lt.khung_chu(bang, khung, nguon, LICH_TRINH_LUAT, nguon_ve)
            trace.context_parts.append(chu)
            return f"{chu}\n\n{packed.text}" if packed.text else chu
        finally:
            entry["ms"] = elapsed_ms(started)
            trace.tools.append(entry)
            n_diem, n_new = entry.get("n_diem", 0), entry.get("n_new", 0)
            ket_qua = (
                "hoi_lai"
                if entry.get("hoi_lai")
                else ("het_luot" if entry.get("het_luot") else f"{n_diem} điểm, {n_new} đoạn mới")
            )
            vet_tool(
                trace,
                "lich_trinh",
                by="model",
                tham_so={
                    "so_ngay": so_ngay, "di_cung": di_cung, "kieu_di": kieu_di,
                    "so_thich": so_thich, "them_diem": them_diem,
                },
                ket_qua=ket_qua,
                ms=entry["ms"],
            )

    return lich_trinh


def _rain_replacement_line(bang, ngay: dict, co: set[str]) -> str | None:
    ngoai = [i for b in lt.BUOI for i in ngay["buoi"][b] if bang.theo_id[i].get("trong_nha") == "ngoai_troi"]
    for i in ngoai:
        thay = next(
            (
                x["id"]
                for x in bang.diem
                if (
                    x.get("trong_nha") in ("trong_nha", "ca_hai")
                    and x["cum"] == bang.theo_id[i]["cum"]
                    and x["id"] not in co
                )
            ),
            None,
        )
        if thay is not None:
            ten_cu, ten_moi = bang.theo_id[i]["ten"], bang.theo_id[thay]["ten"]
            return f"Nếu mưa ngày {ngay['ngay']}: có thể thay {ten_cu} bằng {ten_moi} (trong nhà)."
    return None


async def dong_thoi_tiet_lich(bang, khung: dict, query: str, du_bao, trace: AnswerTrace) -> list[str]:
    """B5b D9/D10: dòng dự báo theo ngày đi + gợi ý thay điểm khi mưa + nhắc bậc thang."""
    ids = lt.diem_trong_khung(khung)
    dong = [
        f"{bang.theo_id[i]['ten']} có nhiều bậc thang."
        for i in ids
        if khung["tham_so"].get("di_cung") == "nguoi_lon_tuoi" and bang.theo_id[i].get("bac_thang") == "nhieu"
    ]
    if do_ngay_di(query, today_vn()) is None:
        return dong
    kq = await du_bao()
    trace.lich["thoi_tiet"] = {"trang_thai": kq.trang_thai, "loi": kq.loi, "ms": kq.ms, "tu_cache": kq.tu_cache}
    trace.tools.append({"name": "thoi_tiet", "ms": kq.ms, "by": "code", "trang_thai": kq.trang_thai, "loi": kq.loi})
    if kq.trang_thai != "ok":
        vet_tool(
            trace,
            "thoi_tiet",
            by="code",
            tham_so={"nguon": "lich"},
            ket_qua=f"{kq.trang_thai}: {kq.loi or tt.CAU_LOI}",
            ms=kq.ms,
        )
        return dong + [tt.CAU_LOI]
    bat_dau = do_ngay_di(query, kq.ngay[0]["ngay"])
    if bat_dau is None:
        vet_tool(trace, "thoi_tiet", by="code", tham_so={"nguon": "lich"}, ket_qua=kq.trang_thai, ms=kq.ms)
        return dong
    co = set(ids)
    for k, ngay in enumerate(khung["ngay"]):
        n = bat_dau + k
        if n >= tt.SO_NGAY:
            break
        d = kq.ngay[n]
        dong.append(f"Ngày {ngay['ngay']} — {tt.dong_ngay(d)}.")
        if d["xs"] is not None and d["xs"] >= tt.NGUONG_MUA:
            alt = _rain_replacement_line(bang, ngay, co)
            if alt:
                dong.append(alt)
    out_dong = dong + [tt.dong_nguon(kq)]
    vet_tool(
        trace,
        "thoi_tiet",
        by="code",
        tham_so={"nguon": "lich", "so_ngay": len(khung["ngay"])},
        ket_qua=" | ".join(out_dong),
        ms=kq.ms,
    )
    return out_dong


def nguon_thoi_tiet(trace: AnswerTrace, title: str, excerpts: tuple[str, ...]) -> str:
    """Đăng kết quả công cụ thời tiết thành một nguồn thật trong sổ nguồn."""
    src, chu = add_tool_source(
        trace, title=title, heading_path=(tt.MUC_NGUON,), excerpts=excerpts, source=tt.NGUON_SOURCE
    )
    trace.thoi_tiet["nguon_id"] = src.id
    return chu


def thoi_tiet_for_turn(trace: AnswerTrace, du_bao, chong_lap: bool = False):
    """Hàm `thoi_tiet` của **một lượt** (B5b D3, D5, D7)."""
    Ngay = Literal[0, 1, 2, 3, 4, 5, 6]
    da_goi: dict[tuple, int | None] = {}

    async def thoi_tiet(tu_ngay: Ngay, den_ngay: Ngay) -> str:
        """Lấy dự báo thời tiết Huế theo ngày.

        Args:
            tu_ngay: ngày đầu, tính từ hôm nay (0 = hôm nay, 1 = mai, … 6).
            den_ngay: ngày cuối, tính từ hôm nay (0–6); một ngày thì bằng tu_ngay.
        """
        tham_so = {"tu_ngay": tu_ngay, "den_ngay": den_ngay}
        if (trace.thoi_tiet_ctx or {}).get("ngoai_7"):
            trace.tools.append({"name": "thoi_tiet", "ms": 0.0, "ngoai_7": True})
            vet_tool(trace, "thoi_tiet", tham_so=tham_so, ket_qua="ngoai_7", ms=0.0)
            return (
                "Trạng thái: ngày hỏi vượt quá phạm vi dự báo 7 ngày tới — "
                "không có dữ liệu dự báo thời tiết cho ngày này; hãy trả lời rõ giới hạn 7 ngày."
            )
        if (trace.thoi_tiet_ctx or {}).get("dau_hieu_thoi_tiet") is False:
            trace.tools.append({"name": "thoi_tiet", "ms": 0.0, "chan_khong_thoi_tiet": True})
            vet_tool(trace, "thoi_tiet", tham_so=tham_so, ket_qua="chan_khong_thoi_tiet", ms=0.0)
            return (
                "Trạng thái: câu hỏi hiện tại không liên quan đến thời tiết hay thiên tai/bão lũ. "
                "Không dùng công cụ thời tiết cho câu này; hãy trả lời phần còn lại từ bằng chứng đã có."
            )
        khoa = ("du_bao", int(tu_ngay), int(den_ngay))
        if chong_lap and khoa in da_goi:
            trace.tools.append({"name": "thoi_tiet", "ms": 0.0, "lap": True})
            vet_tool(trace, "thoi_tiet", tham_so=tham_so, ket_qua="lap", ms=0.0)
            return phan_hoi_lap(da_goi[khoa], "dự báo thời tiết")
        entry: dict = {"name": "thoi_tiet"}
        try:
            if trace.thoi_tiet is not None:
                entry["het_luot"] = True
                return "Đã lấy dự báo ở lần gọi trước trong lượt này; hãy viết câu trả lời."
            kq = await du_bao()
            trace.thoi_tiet = {
                "trang_thai": kq.trang_thai, "loi": kq.loi, "ms": kq.ms, "tu_cache": kq.tu_cache, "khoi": None,
            }
            entry.update(ms=kq.ms, trang_thai=kq.trang_thai, loi=kq.loi)
            if kq.trang_thai != "ok":
                out = nguon_thoi_tiet(trace, tt.TIEU_DE_NGUON_LOI, (tt.CAU_LOI,))
                da_goi[khoa] = trace.thoi_tiet.get("nguon_id")
                return out
            tuan_sau = (trace.thoi_tiet_ctx or {}).get("tuan_sau")
            if tuan_sau:
                tu_ngay, den_ngay = tuan_sau
            has_buoi = bool(trace.thoi_tiet_ctx and trace.thoi_tiet_ctx["buoi"])
            khoi = tt.khoi_du_bao(kq, tu_ngay, den_ngay, has_buoi, tuan_sau=bool(tuan_sau))
            trace.thoi_tiet.update(khoi=khoi, n_ngay=abs(den_ngay - tu_ngay) + 1)
            out = nguon_thoi_tiet(trace, tt.TIEU_DE_NGUON, tuple(x for x in khoi.splitlines()[1:] if x))
            da_goi[khoa] = trace.thoi_tiet.get("nguon_id")
            return out
        finally:
            entry.setdefault("ms", 0.0)
            trace.tools.append(entry)
            khoi_tt = (trace.thoi_tiet or {}).get("khoi")
            n_ngay = (trace.thoi_tiet or {}).get("n_ngay", 0)
            if entry.get("het_luot"):
                kq_txt = "het_luot"
            elif khoi_tt:
                kq_txt = khoi_tt
            elif entry.get("trang_thai") and entry.get("trang_thai") != "ok":
                kq_txt = f"{entry.get('trang_thai')}: {entry.get('loi') or tt.CAU_LOI}"
            else:
                kq_txt = f"{entry.get('trang_thai', '-')} ({n_ngay} ngày)"
            vet_tool(trace, "thoi_tiet", by="model", tham_so=tham_so, ket_qua=kq_txt, ms=entry["ms"])

    if (trace.thoi_tiet_ctx or {}).get("bao_lu_cong_cu"):
        return thoi_tiet_bao_lu(trace, du_bao, thoi_tiet, chong_lap=chong_lap)
    return thoi_tiet


async def _bao_lu_fetch(trace: AnswerTrace, du_bao, ctx: dict, tu_ngay: int, den_ngay: int) -> str:
    entry: dict = {"name": "thoi_tiet", "loai": "bao_lu"}
    try:
        kq = await du_bao()
        trace.thoi_tiet = {
            "trang_thai": kq.trang_thai, "loi": kq.loi, "ms": kq.ms,
            "tu_cache": kq.tu_cache, "khoi": None, "bao_lu": True,
        }
        entry.update(ms=kq.ms, trang_thai=kq.trang_thai, loi=kq.loi)
        if kq.trang_thai != "ok":
            return nguon_thoi_tiet(trace, tt.TIEU_DE_NGUON_LOI, (tt.CAU_LOI,))
        if ctx.get("tuan_sau"):
            tu_ngay, den_ngay = ctx["tuan_sau"]
        khoi = tt.khoi_du_bao(kq, tu_ngay, den_ngay, bool(ctx["buoi"]), tuan_sau=bool(ctx.get("tuan_sau")))
        trace.thoi_tiet.update(khoi=f"{tt.CAU_KHONG_PHAI_TIN_BAO}\n\n{khoi}", n_ngay=abs(den_ngay - tu_ngay) + 1)
        return nguon_thoi_tiet(trace, tt.TIEU_DE_NGUON_BAO_LU, (tt.KET_QUA_BAO_LU,))
    finally:
        entry.setdefault("ms", 0.0)
        trace.tools.append(entry)
        khoi_bl = (trace.thoi_tiet or {}).get("khoi")
        vet_tool(
            trace,
            "thoi_tiet",
            by="model",
            tham_so={"loai": "bao_lu", "tu_ngay": tu_ngay, "den_ngay": den_ngay},
            ket_qua=khoi_bl or entry.get("trang_thai", "-"),
            ms=entry["ms"],
        )


def thoi_tiet_bao_lu(trace: AnswerTrace, du_bao, cu, chong_lap: bool = False):
    """Bản công cụ của cờ `bao_lu_cong_cu` (plan 17/11 §2): thêm `loai` (`du_bao` | `bao_lu`)."""
    Ngay = Literal[0, 1, 2, 3, 4, 5, 6]
    Loai = Literal["du_bao", "bao_lu"]
    da_goi: dict[tuple, int | None] = {}

    async def thoi_tiet(loai: Loai, tu_ngay: Ngay, den_ngay: Ngay) -> str:
        ctx = trace.thoi_tiet_ctx
        tham_so = {"loai": loai, "tu_ngay": tu_ngay, "den_ngay": den_ngay}
        if ctx is not None and ctx.get("ngoai_7"):
            trace.tools.append({"name": "thoi_tiet", "loai": loai, "ms": 0.0, "ngoai_7": True})
            vet_tool(trace, "thoi_tiet", tham_so=tham_so, ket_qua="ngoai_7", ms=0.0)
            return (
                "Trạng thái: ngày hỏi vượt quá phạm vi dự báo 7 ngày tới — "
                "không có dữ liệu dự báo thời tiết cho ngày này; hãy trả lời rõ giới hạn 7 ngày."
            )
        if ctx is not None and ctx.get("dau_hieu_thoi_tiet") is False:
            trace.tools.append({"name": "thoi_tiet", "loai": loai, "ms": 0.0, "chan_khong_thoi_tiet": True})
            vet_tool(trace, "thoi_tiet", tham_so=tham_so, ket_qua="chan_khong_thoi_tiet", ms=0.0)
            return (
                "Trạng thái: câu hỏi hiện tại không liên quan đến thời tiết hay thiên tai/bão lũ. "
                "Không dùng công cụ thời tiết cho câu này; hãy trả lời phần còn lại từ bằng chứng đã có."
            )
        khoa = (str(loai).strip().casefold(), int(tu_ngay), int(den_ngay))
        if chong_lap and khoa in da_goi:
            trace.tools.append({"name": "thoi_tiet", "loai": loai, "ms": 0.0, "lap": True})
            vet_tool(trace, "thoi_tiet", tham_so=tham_so, ket_qua="lap", ms=0.0)
            return phan_hoi_lap(da_goi[khoa], "dự báo thời tiết")
        if loai == "bao_lu":
            ctx["bao_lu"] = ctx["bao_lu_model"] = True
        need_bao_lu_tag = (
            ctx["bao_lu"] and trace.thoi_tiet is not None
            and not trace.thoi_tiet.get("bao_lu") and trace.thoi_tiet.get("khoi")
        )
        if need_bao_lu_tag:
            trace.thoi_tiet.update(bao_lu=True, khoi=f"{tt.CAU_KHONG_PHAI_TIN_BAO}\n\n{trace.thoi_tiet['khoi']}")
            trace.tools.append({"name": "thoi_tiet", "loai": "bao_lu", "ms": 0.0, "sau_du_bao": True})
            vet_tool(trace, "thoi_tiet", tham_so=tham_so, ket_qua="sau_du_bao", ms=0.0)
            out = nguon_thoi_tiet(trace, tt.TIEU_DE_NGUON_BAO_LU, (tt.KET_QUA_BAO_LU,))
            da_goi[khoa] = trace.thoi_tiet.get("nguon_id")
            return out
        if not ctx["bao_lu"] or trace.thoi_tiet is not None:
            return await cu(tu_ngay, den_ngay)
        out = await _bao_lu_fetch(trace, du_bao, ctx, tu_ngay, den_ngay)
        da_goi[khoa] = trace.thoi_tiet.get("nguon_id")
        return out

    thoi_tiet.mo_ta = THOI_TIET_BAO_LU_MO_TA
    return thoi_tiet


def ngay_lich_for_turn(trace: AnswerTrace, query: str = "", chong_lap: bool = False):
    """Hàm `ngay_lich` của **một lượt** (T1): tính ngày dương ↔ âm lịch Việt Nam."""
    LoaiLich = Literal["hom_nay", "duong", "am"]
    da_goi: dict[tuple, int | None] = {}

    async def ngay_lich(loai: LoaiLich, ngay: int, thang: int, nam: int, thang_nhuan: bool) -> str:
        """Hôm nay theo giờ Việt Nam và đổi ngày dương ↔ âm lịch Việt Nam.

        Args:
            loai: "hom_nay" (chỉ hôm nay), "duong" (đổi ngày dương sang âm) hoặc "am" (đổi ngày âm sang dương).
            ngay: ngày cần đổi (0 khi loai là "hom_nay").
            thang: tháng cần đổi (0 khi loai là "hom_nay").
            nam: năm cần đổi; 0 = người dùng không nêu năm (công cụ trả lần gần nhất đã qua và lần sắp tới).
            thang_nhuan: true nếu là tháng âm nhuận.
        """
        lan = sum(t["name"] == "ngay_lich" for t in trace.tools)
        entry: dict = {"name": "ngay_lich", "ms": 0.0, "loai": loai, "nam": nam}
        trace.tools.append(entry)
        loai_chuan = str(loai).strip().casefold()
        khoa = (
            ("hom_nay",)
            if loai_chuan == "hom_nay"
            else (loai_chuan, int(ngay), int(thang), int(nam), bool(thang_nhuan))
        )
        tham_so = {"loai": loai, "ngay": ngay, "thang": thang, "nam": nam, "thang_nhuan": thang_nhuan}
        blocked = _check_repeat_or_limit(
            trace, entry, "ngay_lich", tham_so, chong_lap, khoa, da_goi, "đổi ngày âm/dương", lan, 2,
            "Đã đổi ngày ở các lần gọi trước trong lượt này; hãy viết câu trả lời.",
        )
        if blocked is not None:
            return blocked
        cau = " ".join([query] + ([trace.history[-1][0]] if trace.history else []))
        dong = nl.ket_qua(loai, ngay, thang, nam, thang_nhuan, cau=cau).splitlines()
        src, chu = add_tool_source(
            trace, title=nl.TIEU_DE_NGUON, heading_path=(nl.MUC_NGUON,), excerpts=tuple(dong), source=nl.NGUON_SOURCE
        )
        da_goi[khoa] = src.id
        vet_tool(trace, "ngay_lich", by="model", tham_so=tham_so, ket_qua=" | ".join(dong), ms=0.0)
        return chu

    return ngay_lich


def tinh_ve_for_turn(
    trace: AnswerTrace,
    bang: "lt2.BangV2 | None" = None,
    the_noi_bang: "thn.Bang | None" = None,
    bai_theo_rel: dict | None = None,
    chong_lap: bool = False,
    toi_uu: bool = False,
):
    """Hàm `tinh_ve_va_gio_tham_quan` của **một lượt** (Đợt 6)."""
    Diem = Literal[tv.DIEM_IDS]
    da_goi: dict[tuple, int | None] = {}
    bai_map = bai_theo_rel or ({n.rel: n.bai for n in the_noi_bang.noi} if the_noi_bang is not None else {})

    async def tinh_ve_va_gio_tham_quan(
        diem: list[Diem],
        ngay: str = "",
        gio_bat_dau: str = "",
        so_nguoi_lon: int = 1,
        so_tre_7_12: int = 0,
        so_tre_duoi_7: int = 0,
        so_nguoi_cao_tuoi_vn: int = 0,
        la_cong_dan_vn: bool = True,
        cu_tru_hue: bool = False,
    ) -> str:
        """Tính vé tham quan Huế (lẻ vs tuyến gộp tối ưu) và kiểm tra ngày nghỉ / kịp giờ đóng cửa."""
        lan = sum(t["name"] == "tinh_ve_va_gio_tham_quan" for t in trace.tools)
        diem_list = [str(x).strip() for x in (diem or ()) if str(x).strip()]
        entry: dict = {"name": "tinh_ve_va_gio_tham_quan", "ms": 0.0, "n_diem": len(diem_list)}
        trace.tools.append(entry)
        khoa = (
            tuple(sorted(x.casefold() for x in diem_list)),
            (ngay or "").strip(), (gio_bat_dau or "").strip(),
            int(so_nguoi_lon), int(so_tre_7_12), int(so_tre_duoi_7), int(so_nguoi_cao_tuoi_vn),
            bool(la_cong_dan_vn), bool(cu_tru_hue),
        )
        tham_so = {"diem": diem_list, "ngay": ngay, "gio_bat_dau": gio_bat_dau}
        blocked = _check_repeat_or_limit(
            trace, entry, "tinh_ve_va_gio_tham_quan", tham_so, chong_lap, khoa, da_goi,
            "tính vé và giờ tham quan", lan, 3,
            "Trạng thái: đã tính vé ở các lần gọi trước trong lượt này; "
            "hãy viết câu trả lời từ Bằng chứng đã có.",
        )
        if blocked is not None:
            return blocked
        started = time.perf_counter()
        text_out, sources = tv.ket_qua(
            diem_list, ngay=ngay, gio_bat_dau=gio_bat_dau, so_nguoi_lon=so_nguoi_lon,
            so_tre_7_12=so_tre_7_12, so_tre_duoi_7=so_tre_duoi_7, so_nguoi_cao_tuoi_vn=so_nguoi_cao_tuoi_vn,
            la_cong_dan_vn=la_cong_dan_vn, cu_tru_hue=cu_tru_hue, bang_v2=bang, the_noi_bang=the_noi_bang,
        )
        entry["ms"] = elapsed_ms(started)
        vet_tool(trace, "tinh_ve_va_gio_tham_quan", by="model", tham_so=tham_so, ket_qua=text_out, ms=entry["ms"])
        trace.tinh_ve = (trace.tinh_ve or []) + [tham_so]
        src_rel = sources[0]
        src, chu = add_tool_source(
            trace,
            title=tv.TEN_NGUON.get(src_rel, "Vé tham quan Huế"),
            heading_path=("Bảng tính vé và giờ tham quan",),
            excerpts=tuple(line for line in text_out.splitlines() if line.strip()),
            source=src_rel,
        )
        da_goi[khoa] = src.id
        if bai_map:
            trace.muc_luc_bai[src.id] = tuple(bai_map[s] for s in sources if s in bai_map)
        return chu

    tinh_ve_va_gio_tham_quan.__doc__ = tv.mo_ta_cong_cu(toi_uu=False)
    tinh_ve_va_gio_tham_quan.mo_ta_toi_uu = tv.mo_ta_cong_cu(toi_uu=True)
    return tinh_ve_va_gio_tham_quan


def goi_y_luu_tru_for_turn(
    trace: AnswerTrace,
    bang_luu_tru: dict,
    bang: "lt2.BangV2 | None" = None,
    chong_lap: bool = False,
    toi_uu: bool = False,
    query: str = "",
):
    """Hàm `goi_y_luu_tru` của **một lượt** (Đợt 6)."""
    Khu = Literal[gylt.KHU_LUA_CHON]
    Hang = Literal[gylt.HANG_LUA_CHON]
    da_goi: dict[tuple, int | None] = {}

    async def goi_y_luu_tru(
        khu: Khu = "bat_ky",
        gan_diem: str = "khong",
        hang_sao: Hang = "tat_ca",
        ngay_nhan: str = "",
        ngay_tra: str = "",
        so_khach: int = 0,
    ) -> str:
        """Gợi ý cơ sở lưu trú Huế theo khu vực, hạng sao hoặc gần điểm tham quan, kèm link tìm phòng OTA."""
        if bang is not None and gan_diem and gan_diem.strip().casefold() != "khong":
            gan_diem = ss.chuan_ma_diem(bang, gan_diem) or "khong"
        else:
            gan_diem = "khong"
        tham_so = {"khu": khu, "gan_diem": gan_diem, "hang_sao": hang_sao}
        if la_luot_nguy_hiem_bao_lu(query, trace):
            trace.tools.append({"name": "goi_y_luu_tru", "ms": 0.0, "chan_bao_lu": True})
            vet_tool(trace, "goi_y_luu_tru", tham_so=tham_so, ket_qua="chan_bao_lu", ms=0.0)
            return (
                "Trạng thái: lượt này đang hỏi về bão/lũ hoặc ngập lụt — không dùng gợi ý lưu trú lúc này; "
                "hãy trả lời theo cảnh báo an toàn chính thức và số 112."
            )
        if trace.lam_thay is not None and not trace.nhieu_y:
            trace.tools.append({"name": "goi_y_luu_tru", "ms": 0.0, "chan_lam_thay": True})
            vet_tool(trace, "goi_y_luu_tru", tham_so=tham_so, ket_qua="chan_lam_thay", ms=0.0)
            return (
                "Trạng thái: lượt này là yêu cầu đặt phòng/làm thay đơn ý — không dùng công cụ gợi ý lưu trú; "
                "hãy từ chối trực tiếp việc đặt thay và dẫn người dùng tới trang Chỗ ở."
            )
        lan = sum(t["name"] == "goi_y_luu_tru" for t in trace.tools)
        entry: dict = {"name": "goi_y_luu_tru", "ms": 0.0, **tham_so}
        trace.tools.append(entry)
        khoa = (
            str(khu).strip().casefold(), str(gan_diem).strip().casefold(), str(hang_sao).strip().casefold(),
            (ngay_nhan or "").strip(), (ngay_tra or "").strip(), int(so_khach),
        )
        blocked = _check_repeat_or_limit(
            trace, entry, "goi_y_luu_tru", tham_so, chong_lap, khoa, da_goi, "gợi ý lưu trú", lan, 3,
            "Trạng thái: đã tra gợi ý lưu trú ở các lần gọi trước trong lượt này; "
            "hãy viết câu trả lời từ Bằng chứng đã có.",
        )
        if blocked is not None:
            return blocked
        started = time.perf_counter()
        text_out, du_lieu = gylt.ket_qua_co_kieu(
            bang_luu_tru, bang, khu=khu, gan_diem=gan_diem, hang_sao=hang_sao,
            ngay_nhan=ngay_nhan, ngay_tra=ngay_tra, so_khach=(so_khach if so_khach > 0 else None),
        )
        n = len(du_lieu["co_so"])
        entry["ms"] = elapsed_ms(started)
        entry["n_ket_qua"] = n
        vet_tool(
            trace,
            "goi_y_luu_tru",
            by="model",
            tham_so={**tham_so, "so_khach": so_khach},
            ket_qua=(text_out if text_out else f"{n} cơ sở"),
            ms=entry["ms"],
        )
        trace.goi_y_luu_tru = (trace.goi_y_luu_tru or []) + [{**tham_so, "n": n, "du_lieu": du_lieu}]
        src, chu = add_tool_source(
            trace,
            title=gylt.TIEU_DE_NGUON,
            heading_path=(gylt.MUC_NGUON,),
            excerpts=tuple(line for line in text_out.splitlines() if line.strip()),
            source=gylt.NGUON_SOURCE,
        )
        da_goi[khoa] = src.id
        return chu

    goi_y_luu_tru.__doc__ = gylt.mo_ta_cong_cu(bang, toi_uu=toi_uu)
    goi_y_luu_tru.mo_ta_ngan = gylt.mo_ta_ngan
    return goi_y_luu_tru
