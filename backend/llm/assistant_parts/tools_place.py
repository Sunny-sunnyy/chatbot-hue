"""Place-oriented tools and pre-model deterministic place/event/calendar sources."""

import dataclasses
import time
from enum import Enum
from typing import Literal

from llm import corpus_catalog as lk
from llm import distances as kc
from llm import events_by_date as sk
from llm import itinerary_v2 as lt2
from llm import lunar_calendar as nl
from llm import nearby_places as gd
from llm import place_cards as thn
from llm import place_comparison as ss
from llm import weather_alternatives as mn
from llm import weather_forecast as tt
from llm.assistant_parts.trace import (
    AnswerTrace,
    add_tool_source,
    elapsed_ms,
    la_luot_nguy_hiem_bao_lu,
    phan_hoi_lap,
    today_vn,
    vet_tool,
)


def khoang_cach_for_turn(
    trace: AnswerTrace,
    bang: kc.BangKhoangCach,
    trang_thai: bool = False,
    chong_lap: bool = False,
):
    """Hàm `khoang_cach` của **một lượt** (plan 16/11): model gửi mã hai điểm, code tra bảng."""
    MaDiemKhoangCach = Enum("MaDiemKhoangCach", {x: x for x in (*bang.ids, kc.KHAC)}, type=str)
    da_goi: dict[tuple, int | None] = {}

    async def khoang_cach(diem_a: MaDiemKhoangCach, diem_b: MaDiemKhoangCach) -> str:
        raw_a = diem_a.value if isinstance(diem_a, Enum) else str(diem_a)
        raw_b = diem_b.value if isinstance(diem_b, Enum) else str(diem_b)
        ma_a = kc.chuan_ma(bang, raw_a)
        ma_b = kc.chuan_ma(bang, raw_b)
        entry: dict = {"name": "khoang_cach", "ms": 0.0, "diem_a": ma_a, "diem_b": ma_b}
        trace.tools.append(entry)
        tham_so = {"diem_a": ma_a, "diem_b": ma_b}
        khoa = (ma_a.casefold(), ma_b.casefold())
        if chong_lap and khoa in da_goi:
            entry["lap"] = True
            vet_tool(trace, "khoang_cach", by="model", tham_so=tham_so, ket_qua="lap", ms=0.0)
            return phan_hoi_lap(da_goi[khoa], "tra khoảng cách")
        if trace.khoang_cach and any(t.get("name") == "khoang_cach_san" for t in trace.tools):
            for prev in trace.khoang_cach:
                if {prev.get("diem_a"), prev.get("diem_b")} == {ma_a, ma_b}:
                    src_id = next((s.id for s in reversed(trace.so_nguon) if s.source == kc.NGUON_SOURCE), None)
                    if src_id is not None:
                        entry["lap"] = True
                        vet_tool(trace, "khoang_cach", by="model", tham_so=tham_so, ket_qua="lap", ms=0.0)
                        return phan_hoi_lap(src_id, "tra khoảng cách")
        if trace.khoang_cach is not None and len(trace.khoang_cach) >= 3:
            entry["het_luot"] = True
            vet_tool(trace, "khoang_cach", by="model", tham_so=tham_so, ket_qua="het_luot", ms=0.0)
            return "Đã tra khoảng cách ở các lần gọi trước trong lượt này; hãy viết câu trả lời."
        dong = kc.ket_qua(bang, ma_a, ma_b)
        trace.khoang_cach = (trace.khoang_cach or []) + [{"diem_a": ma_a, "diem_b": ma_b, "dong": dong}]
        src, chu = add_tool_source(
            trace, title=kc.TIEU_DE_NGUON, heading_path=(kc.MUC_NGUON,), excerpts=dong, source=kc.NGUON_SOURCE
        )
        da_goi[khoa] = src.id
        vet_tool(trace, "khoang_cach", by="model", tham_so=tham_so, ket_qua=" | ".join(dong), ms=0.0)
        if trang_thai and len(dong) == 1:
            entry["khong_co"] = True
            return f"{kc.TRANG_THAI_KHONG_CO}\n\n{chu}"
        return chu

    khoang_cach.__doc__ = kc.mo_ta_cong_cu(bang)
    return khoang_cach


def gan_diem_for_turn(
    trace: AnswerTrace,
    bang: kc.BangKhoangCach,
    quan_theo_cum: dict,
    toa_do: dict,
    bai_theo_rel: dict | None = None,
    bai_diem: dict | None = None,
    in_gio: bool = False,
    chong_lap: bool = False,
):
    """Hàm `gan_diem` của **một lượt** (cờ `gan_diem`): tìm quán/điểm gần điểm chuẩn."""
    Loai = Literal[gd.LOAI]
    da_goi: dict[tuple, int | None] = {}

    async def gan_diem(diem: str, loai: Loai) -> str:
        diem = kc.chuan_ma(bang, diem)
        entry: dict = {"name": "gan_diem", "ms": 0.0, "diem": diem, "loai": loai}
        trace.tools.append(entry)
        tham_so = {"diem": diem, "loai": loai}
        khoa = (str(diem).strip().casefold(), str(loai).strip().casefold())
        if chong_lap and khoa in da_goi:
            entry["lap"] = True
            vet_tool(trace, "gan_diem", tham_so=tham_so, ket_qua="lap", ms=0.0)
            return phan_hoi_lap(da_goi[khoa], "tìm điểm ở gần")
        if trace.gan_diem is not None and len(trace.gan_diem) >= 3:
            entry["het_luot"] = True
            vet_tool(trace, "gan_diem", tham_so=tham_so, ket_qua="het_luot", ms=0.0)
            return "Đã tra những gì ở gần ở các lần gọi trước trong lượt này; hãy viết câu trả lời."
        dong, n = gd.ket_qua(bang, quan_theo_cum, toa_do, diem, loai, in_gio=in_gio)
        entry["n"] = n
        trace.gan_diem = (trace.gan_diem or []) + [{"diem": diem, "loai": loai, "dong": dong}]
        src, chu = add_tool_source(
            trace,
            title=gd.tieu_de(bang, diem, loai),
            heading_path=(gd.MUC_NGUON,),
            excerpts=dong,
            source=gd.NGUON_SOURCE,
        )
        da_goi[khoa] = src.id
        if bai_theo_rel:
            trace.muc_luc_bai[src.id] = tuple(
                dataclasses.replace(bai_theo_rel[rel], tieu_de=ten)
                for ten, rel in gd.noi_co_bai(bang, quan_theo_cum, toa_do, bai_diem or {}, diem, loai)
                if rel in bai_theo_rel
            )
        vet_tool(
            trace,
            "gan_diem",
            by="model",
            tham_so=tham_so,
            ket_qua=(" | ".join(dong) if dong else f"{n} điểm gần nhất"),
            ms=0.0,
        )
        return chu

    gan_diem.__doc__ = gd.mo_ta_cong_cu(bang)
    gan_diem.mo_ta_ngan = gd.mo_ta_ngan
    return gan_diem


def liet_ke_for_turn(trace: AnswerTrace, muc_luc: tuple[lk.Bai, ...], chong_lap: bool = False):
    """Hàm `liet_ke_bai` của **một lượt**: lọc mục lục kho theo nhóm + cụm từ."""
    Nhom = Literal[tuple(lk.NHOM) + (lk.TAT_CA,)]
    da_goi: dict[tuple, int | None] = {}

    async def liet_ke_bai(nhom: Nhom, cum_tu: list[str]) -> str:
        """Liệt kê bài của kho theo nhóm, lọc theo cụm từ.

        Args:
            nhom: nhóm bài — quan_an, quan_ca_phe, mon_dac_san, le_hoi, di_tich, nghe_thuat,
                diem_den, dich_vu, ve; tat_ca khi không chắc nhóm.
            cum_tu: 0 đến 3 cụm từ ngắn, có dấu; mảng rỗng = mọi bài của nhóm.
        """
        lan = sum(t["name"] == "liet_ke_bai" for t in trace.tools)
        entry: dict = {"name": "liet_ke_bai", "ms": 0.0, "nhom": nhom, "n_cum_tu": len(cum_tu)}
        trace.tools.append(entry)
        tham_so = {"nhom": nhom, "cum_tu": list(cum_tu)}
        cuoi = "\n\n" + lk.LAN_CUOI if lan == lk.SO_LAN_MOI_LUOT - 1 else ""
        if chong_lap:
            cum_chuan = tuple(
                sorted(
                    dict.fromkeys(
                        c
                        for c in (lk.chuan(x) for x in cum_tu[: lk.TOI_DA_CUM_TU])
                        if c and len(c) <= lk.CUM_TU_DAI_NHAT
                    )
                )
            )
            khoa_chuan = (str(nhom).strip().casefold(), cum_chuan)
            if khoa_chuan in da_goi:
                entry["lap"] = True
                vet_tool(trace, "liet_ke_bai", tham_so=tham_so, ket_qua="lap", ms=0.0)
                return phan_hoi_lap(da_goi[khoa_chuan], "liệt kê bài") + cuoi
        if lan >= lk.SO_LAN_MOI_LUOT:
            entry["het_luot"] = True
            vet_tool(trace, "liet_ke_bai", tham_so=tham_so, ket_qua="het_luot", ms=0.0)
            return "Trạng thái: đã dùng hết lượt của công cụ này trong câu — viết câu trả lời từ Bằng chứng đã có."
        kq = lk.loc(muc_luc, nhom, cum_tu)
        entry.update(n_bai=kq.tong, n_o_ten=kq.o_ten)
        khoa = (str(nhom).strip().casefold(), tuple(sorted(kq.cum_tu))) if chong_lap else (nhom, kq.cum_tu)
        if khoa in da_goi:
            entry["lap"] = True
            vet_tool(trace, "liet_ke_bai", tham_so=tham_so, ket_qua="lap", ms=0.0)
            msg = phan_hoi_lap(da_goi[khoa], "liệt kê bài") if chong_lap else lk.trang_thai_lap(da_goi[khoa])
            return msg + cuoi
        if kq.tong == 0:
            da_goi[khoa] = None
            vet_tool(trace, "liet_ke_bai", tham_so=tham_so, ket_qua="0 bài", ms=0.0)
            return lk.trang_thai(kq) + cuoi
        src, chu = add_tool_source(
            trace,
            title=lk.TIEU_DE_NGUON,
            heading_path=(lk.muc_nguon(nhom, kq),),
            excerpts=kq.dong,
            source=lk.NGUON_SOURCE,
        )
        trace.muc_luc_bai[src.id] = kq.bai
        da_goi[khoa] = src.id
        vet_tool(
            trace,
            "liet_ke_bai",
            by="model",
            tham_so=tham_so,
            ket_qua=(
                f"{kq.tong} bài ({kq.o_ten} ở tên): " + " | ".join(kq.dong)
                if kq.dong
                else f"{kq.tong} bài ({kq.o_ten} ở tên)"
            ),
            ms=0.0,
        )
        return f"{lk.trang_thai(kq)}\n\n{chu}{cuoi}"

    liet_ke_bai.con_luot = lambda: sum(t["name"] == "liet_ke_bai" for t in trace.tools) < lk.SO_LAN_MOI_LUOT
    return liet_ke_bai


def mua_nang_for_turn(
    trace: AnswerTrace,
    query: str,
    bang: lt2.BangV2,
    bang_kc: kc.BangKhoangCach | None,
    du_bao,
    bai_theo_rel: dict | None = None,
    chong_lap: bool = False,
    toi_uu: bool = False,
):
    """Hàm `goi_y_phuong_an_mua_nang` của **một lượt** (Đợt 2)."""
    TinhHuong = Literal[mn.TINH_HUONG]
    Buoi = Literal[mn.BUOI_LUA_CHON]
    Ngay = Literal[0, 1, 2, 3, 4, 5, 6]
    da_goi: dict[tuple, int | None] = {}

    async def goi_y_phuong_an_mua_nang(
        tinh_huong: TinhHuong,
        diem_goc: str = mn.KHONG_RO,
        buoi: Buoi = "ca_ngay",
        ngay: Ngay | None = None,
    ) -> str:
        if diem_goc and diem_goc.strip().casefold() != mn.KHONG_RO:
            diem_goc = ss.chuan_ma_diem(bang, diem_goc) or mn.KHONG_RO
        else:
            diem_goc = mn.KHONG_RO
        lan = sum(t["name"] == "goi_y_phuong_an_mua_nang" for t in trace.tools)
        tham_so = {"tinh_huong": tinh_huong, "diem_goc": diem_goc, "buoi": buoi, "ngay": ngay}
        entry: dict = {"name": "goi_y_phuong_an_mua_nang", "ms": 0.0, **tham_so}
        trace.tools.append(entry)
        ngay_chuan = int(ngay) if ngay is not None else None
        khoa = (
            str(tinh_huong).strip().casefold(),
            str(diem_goc).strip().casefold(),
            str(buoi).strip().casefold(),
            ngay_chuan,
        )
        if chong_lap and khoa in da_goi:
            entry["lap"] = True
            vet_tool(trace, "goi_y_phuong_an_mua_nang", tham_so=tham_so, ket_qua="lap", ms=0.0)
            return phan_hoi_lap(da_goi[khoa], "gợi ý điểm tránh mưa/nắng")
        if lan >= mn.SO_LAN_MOI_LUOT:
            entry["het_luot"] = True
            vet_tool(trace, "goi_y_phuong_an_mua_nang", tham_so=tham_so, ket_qua="het_luot", ms=0.0)
            return (
                "Trạng thái: đã dùng hết lượt của công cụ gợi ý mưa/nắng trong câu "
                "— hãy viết câu trả lời từ Bằng chứng đã có."
            )
        ctx = trace.thoi_tiet_ctx or {}
        if la_luot_nguy_hiem_bao_lu(query, trace):
            trace.thoi_tiet_ctx = {**ctx, "bao_lu": True, "bao_lu_model": True}
            entry["bao_lu"] = True
            vet_tool(trace, "goi_y_phuong_an_mua_nang", tham_so=tham_so, ket_qua="chan_bao_lu", ms=0.0)
            return mn.CAU_CHAN_BAO_LU
        kq_du_bao = None
        if du_bao is not None and (ngay_chuan is not None or tt.co_tu_khoa_luot_rong(query, trace.history)):
            kq_du_bao = await du_bao()
        started = time.perf_counter()
        dong, chon, nguy_hiem = mn.ket_qua(
            bang,
            bang_kc,
            tinh_huong,
            diem_goc,
            buoi,
            ngay_chuan,
            kq_du_bao=kq_du_bao,
            hom_nay=today_vn(),
            toi_uu=toi_uu,
        )
        entry["ms"] = elapsed_ms(started)
        if nguy_hiem:
            trace.thoi_tiet_ctx = {**ctx, "bao_lu": True, "bao_lu_model": True}
            entry["bao_lu"] = True
            vet_tool(trace, "goi_y_phuong_an_mua_nang", tham_so=tham_so, ket_qua="chan_bao_lu", ms=entry["ms"])
            return mn.CAU_CHAN_BAO_LU
        entry["n_ket_qua"] = len(chon)
        vet_tool(
            trace,
            "goi_y_phuong_an_mua_nang",
            by="model",
            tham_so=tham_so,
            ket_qua=(" | ".join(dong) if dong else f"{len(chon)} điểm"),
            ms=entry["ms"],
        )
        if not chon:
            da_goi[khoa] = None
            return dong[0]
        src, chu = add_tool_source(
            trace, title=mn.TIEU_DE_NGUON, heading_path=(mn.MUC_NGUON,), excerpts=dong, source=mn.NGUON_SOURCE
        )
        da_goi[khoa] = src.id
        if bai_theo_rel:
            trace.muc_luc_bai[src.id] = tuple(
                dataclasses.replace(bai_theo_rel[d["nguon"]], tieu_de=d["ten"])
                for d in chon
                if d.get("nguon") in bai_theo_rel
            )
        return chu

    goi_y_phuong_an_mua_nang.__doc__ = mn.mo_ta_cong_cu(bang)
    goi_y_phuong_an_mua_nang.mo_ta_ngan = mn.mo_ta_ngan
    goi_y_phuong_an_mua_nang.mo_ta_toi_uu = mn.mo_ta_cong_cu(bang, toi_uu=True)
    return goi_y_phuong_an_mua_nang


def so_sanh_for_turn(
    trace: AnswerTrace,
    bang: lt2.BangV2,
    bang_kc: kc.BangKhoangCach | None,
    the_noi_bang: thn.Bang | None,
    bai_theo_rel: dict | None = None,
    chong_lap: bool = False,
    toi_uu: bool = False,
):
    """Hàm `so_sanh_diem_den` của **một lượt** (Đợt 2): so sánh 2–3 điểm từ bảng điểm + thẻ nơi + khoảng cách."""
    da_goi: dict[tuple, int | None] = {}
    bai_map = bai_theo_rel or ({n.rel: n.bai for n in the_noi_bang.noi} if the_noi_bang is not None else {})

    async def so_sanh_diem_den(diem_1: str, diem_2: str, diem_3: str = ss.KHONG_CO) -> str:
        lan = sum(t["name"] == "so_sanh_diem_den" for t in trace.tools)
        tham_so = {"diem_1": diem_1, "diem_2": diem_2, "diem_3": diem_3}
        entry: dict = {"name": "so_sanh_diem_den", "ms": 0.0, **tham_so}
        trace.tools.append(entry)
        ids_chuan = ss.chuan_danh_sach_ma(bang, (diem_1, diem_2, diem_3))
        khoa = tuple(sorted(ids_chuan))
        if chong_lap and khoa and khoa in da_goi:
            entry["lap"] = True
            vet_tool(trace, "so_sanh_diem_den", tham_so=tham_so, ket_qua="lap", ms=0.0)
            return phan_hoi_lap(da_goi[khoa], "so sánh điểm đến")
        if lan >= ss.SO_LAN_MOI_LUOT:
            entry["het_luot"] = True
            vet_tool(trace, "so_sanh_diem_den", tham_so=tham_so, ket_qua="het_luot", ms=0.0)
            return (
                "Trạng thái: đã dùng hết lượt của công cụ so sánh trong câu "
                "— hãy viết câu trả lời từ Bằng chứng đã có."
            )
        started = time.perf_counter()
        dong, chon = ss.ket_qua(bang, bang_kc, the_noi_bang, (diem_1, diem_2, diem_3), toi_uu=toi_uu)
        entry["ms"] = elapsed_ms(started)
        entry["n_ket_qua"] = len(chon)
        vet_tool(
            trace,
            "so_sanh_diem_den",
            by="model",
            tham_so=tham_so,
            ket_qua=(" | ".join(dong) if dong else f"{len(chon)} điểm"),
            ms=entry["ms"],
        )
        if not chon:
            return ss.CAU_THIEU_DIEM
        src, chu = add_tool_source(
            trace, title=ss.TIEU_DE_NGUON, heading_path=(ss.MUC_NGUON,), excerpts=dong, source=ss.NGUON_SOURCE
        )
        da_goi[khoa] = src.id
        if bai_map:
            trace.muc_luc_bai[src.id] = tuple(
                dataclasses.replace(bai_map[d["nguon"]], tieu_de=d["ten"])
                for d in chon
                if d.get("nguon") in bai_map
            )
        return chu

    so_sanh_diem_den.__doc__ = ss.mo_ta_cong_cu(bang)
    so_sanh_diem_den.mo_ta_ngan = ss.mo_ta_ngan
    so_sanh_diem_den.mo_ta_toi_uu = ss.mo_ta_cong_cu(bang, toi_uu=True)
    return so_sanh_diem_den


def nguon_khoang_cach_san(trace: AnswerTrace, bang: kc.BangKhoangCach, cap: tuple[str, str]) -> str:
    """Khoảng cách tính sẵn từ câu đang gõ (`kc.cap_tinh_san`)."""
    dong = kc.ket_qua(bang, *cap)
    trace.khoang_cach = [{"diem_a": cap[0], "diem_b": cap[1], "dong": dong}]
    _, chu = add_tool_source(
        trace, title=kc.TIEU_DE_NGUON, heading_path=(kc.MUC_NGUON,), excerpts=dong, source=kc.NGUON_SOURCE
    )
    tham_so = {"diem_a": cap[0], "diem_b": cap[1]}
    trace.tools.append({"name": "khoang_cach_san", "ms": 0.0, **tham_so})
    vet_tool(trace, "khoang_cach_san", by="code", tham_so=tham_so, ket_qua=" | ".join(dong), ms=0.0)
    return chu


def nguon_su_kien(trace: AnswerTrace, dong: list[str]) -> str:
    """Cờ `su_kien_theo_ngay`: các dòng code tra từ bảng lễ hội / hoạt động theo ngày."""
    _, chu = add_tool_source(
        trace, title=sk.TIEU_DE_NGUON, heading_path=(sk.MUC_NGUON,), excerpts=tuple(dong), source=sk.NGUON_SOURCE
    )
    trace.tools.append({"name": "su_kien_san", "ms": 0.0, "n_dong": len(dong)})
    vet_tool(
        trace,
        "su_kien_san",
        by="code",
        tham_so={"n_dong": len(dong)},
        ket_qua=(" | ".join(dong) if dong else f"{len(dong)} dòng"),
        ms=0.0,
    )
    return chu


def nguon_lich_san(trace: AnswerTrace, query: str) -> str:
    """T1 nhanh: code tính sẵn hôm nay / mai / tuần / ngày âm nêu trong câu và đoạn kho lần đầu."""
    started = time.perf_counter()
    cau = " ".join([query] + ([trace.history[-1][0]] if trace.history else []))
    dong, n_am = nl.lich_san(cau, trace.packed.text)
    _, chu = add_tool_source(
        trace, title=nl.TIEU_DE_NGUON, heading_path=(nl.MUC_NGUON,), excerpts=tuple(dong), source=nl.NGUON_SOURCE
    )
    ms = elapsed_ms(started)
    trace.tools.append({"name": "lich_san", "ms": ms, "n_dong": len(dong), "n_am": n_am})
    vet_tool(
        trace,
        "lich_san",
        by="code",
        tham_so={"cau_hoi": cau[:200], "n_am": n_am},
        ket_qua=(" | ".join(dong) if dong else f"{len(dong)} dòng ({n_am} ngày âm)"),
        ms=ms,
    )
    return chu
