"""Kiểm thử hồi quy P1 sửa lịch & rào hỏi lại sau E2E AWS (d3fc140f) — 0 USD.

Phủ đủ 3 cụm P1:
1. Lệch ngày dương lịch `DD/MM[/YYYY]`, `DD-MM-YYYY`, `ngày DD tháng MM [năm YYYY]` vs thứ trong tuần (`L1`/`T1`/`A6`)
   — kể cả chuyển năm 12 ↔ 1, ngày ngoài chuyến, ngày không hợp lệ, tỷ lệ/giờ không bắt nhầm.
2. Chặn đảo chiều "thay A bằng B" (`T5`) khi LLM đảo `ten`/`ten_moi`.
3. Chặn câu sửa lịch/hoàn tác/đổi mưa & "quán cà phê thứ 2" rơi vào RAG bịa hoặc `tra_web`
   (`B2`/`B10`/`B12`/`L8`/`S-01`), kèm negative controls không bắt nhầm câu hỏi du lịch bình thường.
"""

import asyncio
import dataclasses
import datetime as dt

import pytest
from llm import itinerary_v2 as v2
from llm import planning_service as ps
from llm import schedule_edit as s
from llm.assistant import AnswerTrace, answer_turn
from llm.assistant_parts.planning_flow import (
    CAU_CHUA_CO_LICH_SUA,
    CAU_HUONG_DAN_DOI_MUA,
    CAU_HUONG_DAN_HOAN_TAC,
    thu_thoat_som_dat_cho,
    thu_thoat_som_thao_tac_lich,
)
from llm.assistant_parts.streaming_parallel import luot_stream
from llm.schedule_edit import models as se_models
from llm.schedule_edit import parser as se_parser
from test_schedule_edit import V2, B

FL_P1 = dataclasses.replace(
    V2,
    sua_lich_v2=True,
    sua_lich_chua_ho_tro=True,
    sua_lich_doi_cho_code=True,
    sua_lich_buoi_toi=True,
    sua_lich_kem_hoi=True,
    sua_lich_them_khong_the=True,
    sua_lich_them_day=True,
    sua_lich_them_khu=True,
    sua_lich_them_han_che=True,
    sua_lich_hoi_truoc=True,
    sua_lich_hoan_tac=True,
    bo_toi_hoi_lai=True,
    toi_goi_ten=True,
    lap_lich_tu_do=True,
    tra_web=True,
)


def _lich_co_ngay(n=3, ngay_di="2026-12-28", kieu="nhe_nhang", so_thich=("di_tich",), **doan):
    ts = v2.ThamSoV2(n, kieu_di=kieu, so_thich=so_thich, **doan)
    k = v2.xep_v2(B, ts, ngay_bat_dau=dt.date.fromisoformat(ngay_di) if ngay_di else None)
    return k, s.luu_tu_lich(k, ngay_di, None)


def _lich_co_hai_quan_cafe(ngay_di="2026-12-28"):
    """Dựng khung 3 ngày có đúng 2 quán cà phê (tối ngày 1 & tối ngày 2)."""
    bang_cf = dataclasses.replace(
        B,
        thu_tu_toi=("ca_phe_ben_trang", "ca_phe_cui", "ca_hue_song_huong")
        + tuple(
            i for i in B.thu_tu_toi if i not in ("ca_phe_ben_trang", "ca_phe_cui", "ca_hue_song_huong")
        ),
    )
    ts = v2.ThamSoV2(
        3,
        kieu_di="nhe_nhang",
        so_thich=("di_tich",),
        toi_chon=((1, "ca_phe_ben_trang"), (2, "ca_phe_cui")),
    )
    k = v2.xep_v2(bang_cf, ts, ngay_bat_dau=dt.date.fromisoformat(ngay_di))
    return bang_cf, k, s.luu_tu_lich(k, ngay_di, None)


class _FakeEditGen:
    def __init__(self, actions):
        self.actions = actions
        self.calls = 0

    async def hieu_sua(self, prompt, call_log, **kw):
        self.calls += 1
        return list(self.actions)


class _NeverGen:
    async def hieu_sua(self, *a, **kw):
        raise AssertionError("Không được gọi hieu_sua trên nhánh thoát sớm 0 USD")

    async def route(self, *a, **kw):
        raise AssertionError("Không được gọi route trên nhánh thoát sớm 0 USD")

    async def generate_with_tools(self, *a, **kw):
        raise AssertionError("Không được gọi RAG/LLM trên nhánh thoát sớm 0 USD")

    async def generate_answer(self, *a, **kw):
        raise AssertionError("Không được gọi generate_answer trên nhánh thoát sớm 0 USD")


class _NeverRetrieval:
    def search(self, *a, **kw):
        raise AssertionError("Không được tìm kho trên nhánh thoát sớm 0 USD")


class _NeverCtx:
    pass


async def _never_web(*a, **kw):
    raise AssertionError("Không được gọi tra_web trên nhánh chặn sửa lịch/hoàn tác/đổi mưa")


def _run_hieu(query: str, luu: dict, actions: list, bang=B, fl=FL_P1):
    gen = _FakeEditGen(actions)
    trace = AnswerTrace(history=(("Lên kế hoạch", "(lịch)"),))
    trace.lich_luu = luu
    fl_use = dataclasses.replace(fl, bang_lich_v2=bang)
    kq = asyncio.run(ps.hieu_va_ap(query, gen, trace, fl_use))
    return kq, trace


# ---------- 1. [P1] Lệch ngày dương lịch vs thứ trong tuần (L1/T1/A6) ----------


@pytest.mark.parametrize(
    "ngay_di,cau",
    [
        # L1: 28/12/2026 là Thứ Hai (ngày 1), còn Thứ Ba là 29/12 (ngày 2)
        ("2026-12-28", "Thêm Chợ Đông Ba vào sáng thứ ba ngày 28/12/2026"),
        ("2026-12-28", "Thêm Chợ Đông Ba vào sáng thứ ba ngày 28/12"),
        ("2026-12-28", "Thêm Chợ Đông Ba vào sáng thứ ba ngày 28-12-2026"),
        ("2026-12-28", "Thêm Chợ Đông Ba vào sáng thứ ba ngày 28 tháng 12 năm 2026"),
        ("2026-12-28", "Thêm Chợ Đông Ba vào sáng thứ ba ngày 28 tháng 12"),
        # T1: thay quán tối thứ ba ngày 28/12/2026
        ("2026-12-28", "Thay Bến Trăng Café & Bar tối thứ ba ngày 28/12/2026 thành CỦI Coffee"),
    ],
)
def test_p1_l1_t1_a6_calendar_date_conflicts_with_weekday_holds_schedule(ngay_di, cau):
    k, luu = _lich_co_ngay(n=3, ngay_di=ngay_di)
    hd = [s.HanhDongToiHoiBo(loai="them_diem", ten="Chợ Đông Ba", ngay=2, buoi="sang")]
    kq, _ = _run_hieu(cau, luu, hd)
    assert kq is not None
    assert kq["da_ap"] == [] and kq["khung"] == k
    kd = kq["khong_doi"][0]
    assert kd["ma_luat"] == "thu_mau_thuan"
    assert "Ngày 1 (Thứ Hai 28/12)" in kd["cau"]
    assert "Ngày 2 (Thứ Ba 29/12)" in kd["cau"]
    dong = s.thay_doi(B, kq)[0]
    assert dong["duoc"] is False and dong["hoi"] is True


def test_p1_a6_existing_place_conflict_stops_before_suggesting_wrong_move():
    k, luu = _lich_co_ngay(n=3, ngay_di="2026-12-28")
    kq_add = s.ap(B, luu, [s.HanhDongToiHoiBo(loai="them_diem", ten="Chợ Đông Ba", ngay=1, buoi="sang")], them_day=True)
    luu_co_cho = kq_add["luu"]
    hd = [s.HanhDongToiHoiBo(loai="them_diem", ten="Chợ Đông Ba", ngay=2, buoi="sang")]
    kq, _ = _run_hieu("Thêm Chợ Đông Ba vào sáng thứ ba ngày 28/12/2026", luu_co_cho, hd)
    assert kq is not None and kq["da_ap"] == []
    assert kq["khong_doi"][0]["ma_luat"] == "thu_mau_thuan"
    assert "Ngày 1 (Thứ Hai 28/12)" in kq["khong_doi"][0]["cau"]
    assert "Ngày 2 (Thứ Ba 29/12)" in kq["khong_doi"][0]["cau"]
    assert "co_the_doi" not in kq["khong_doi"][0]


def test_p1_calendar_date_only_and_year_rollover_dec_jan():
    # Chuyến qua năm: 30/12/2026 (ngày 1) -> 31/12/2026 (ngày 2) -> 01/01/2027 (ngày 3) -> 02/01/2027 (ngày 4)
    _, luu_ny = _lich_co_ngay(n=4, ngay_di="2026-12-30")
    hd = [s.HanhDongToiHoiBo(loai="them_diem", ten="Chợ Đông Ba", ngay=1, buoi="sang")]

    # Thiếu năm 01/01 phải quy sang 01/01/2027 = ngày 3
    ra, loi = se_parser.doi_chieu_thu_trong_cau(hd, "Thêm Chợ Đông Ba sáng ngày 01/01", luu_ny)
    assert loi == [] and ra[0].ngay == 3

    # Ngày 01/01 có năm đúng + thứ Sáu đúng
    ra2, loi2 = se_parser.doi_chieu_thu_trong_cau(hd, "Thêm Chợ Đông Ba sáng thứ sáu 01/01/2027", luu_ny)
    assert loi2 == [] and ra2[0].ngay == 3

    # Ngày 01/01 nhưng nói "ngày 2" ⇒ mâu thuẫn với ngày số
    ra3, loi3 = se_parser.doi_chieu_thu_trong_cau(hd, "Thêm Chợ Đông Ba sáng ngày 2 (01/01)", luu_ny)
    assert ra3 == [] and loi3[0]["ma_luat"] == "thu_mau_thuan"
    assert "Ngày 2 (Thứ Năm 31/12)" in loi3[0]["cau"] and "Ngày 3 (Thứ Sáu 01/01)" in loi3[0]["cau"]

    # Chuyến bắt đầu đầu năm 02/01/2027, nhắc 31/12 (thiếu năm) ⇒ 31/12/2026 nằm ngoài chuyến
    _, luu_jan = _lich_co_ngay(n=3, ngay_di="2027-01-02")
    ra4, loi4 = se_parser.doi_chieu_thu_trong_cau(hd, "Thêm Chợ Đông Ba sáng ngày 31/12", luu_jan)
    assert ra4 == [] and loi4[0]["ma_luat"] == "ngay_ngoai_chuyen"
    assert "Ngày 1 (Thứ Bảy 02/01)" in loi4[0]["cau"]

    # Ngày ngoài chuyến rõ ràng (năm khác)
    ra5, loi5 = se_parser.doi_chieu_thu_trong_cau(hd, "Thêm Chợ Đông Ba sáng 28/12/2027", luu_ny)
    assert ra5 == [] and loi5[0]["ma_luat"] == "ngay_ngoai_chuyen"


def test_p1_calendar_date_ignores_invalid_dates_ratios_times_and_keeps_doi_ngay_di():
    _, luu = _lich_co_ngay(n=3, ngay_di="2026-12-28")
    hd = [s.HanhDongToiHoiBo(loai="them_diem", ten="Chợ Đông Ba", ngay=2, buoi="sang")]
    for cau in (
        "Thêm Chợ Đông Ba lúc 9:30 ngày 2",
        "Thêm Chợ Đông Ba vì 1/2 ngày rảnh",
        "Thêm Chợ Đông Ba tỷ lệ 1/3 người thích",
        "Thêm Chợ Đông Ba ngày 32/12/2026",
        "Thêm Chợ Đông Ba ngày 30/02/2026",
        "Thêm Chợ Đông Ba ngày 15/13",
    ):
        ra, loi = se_parser.doi_chieu_thu_trong_cau(hd, cau, luu)
        assert loi == [] and ra[0].ngay == 2, (cau, loi, ra)

    # Kiểm trường hợp "1/2 buổi sáng ngày 28/12/2026" quy đúng về ngày 1 (không nhầm 01/02/2027)
    ra_half, loi_half = se_parser.doi_chieu_thu_trong_cau(hd, "Thêm Chợ Đông Ba 1/2 buổi sáng ngày 28/12/2026", luu)
    assert loi_half == [] and ra_half[0].ngay == 1

    # Ngoại lệ doi_ngay_di không bị chặn bởi ngày ngoài chuyến
    hd_nd = [s.HanhDongToiHoiBo(loai="doi_ngay_di")]
    ra_nd, loi_nd = se_parser.doi_chieu_thu_trong_cau(hd_nd, "đổi ngày đi sang 05/01/2027", luu)
    assert loi_nd == [] and ra_nd == hd_nd

    # "dời X từ 28/12 sang 29/12" tách đúng nguồn → đích
    ra_mv, loi_mv = se_parser.doi_chieu_thu_trong_cau(
        [s.HanhDongToiHoiBo(loai="doi_buoi", ten="Chùa Thiên Mụ", ngay=1, buoi="chieu")],
        "dời Chùa Thiên Mụ từ 28/12 sang 29/12",
        luu,
    )
    assert loi_mv == [] and ra_mv[0].ngay == 2


def test_p1_c3_empty_hieu_sua_still_catches_weekday_date_conflict():
    k, luu = _lich_co_ngay(n=3, ngay_di="2026-12-28")
    cau = "bỏ điểm đầu sáng thứ ba ngày 28/12/2026"
    kq, trace = _run_hieu(cau, luu, [])
    assert kq is not None
    assert kq["da_ap"] == [] and kq["khung"] == k
    kd = kq["khong_doi"][0]
    assert kd["ma_luat"] == "thu_mau_thuan"
    assert "Ngày 1 (Thứ Hai 28/12)" in kd["cau"]
    assert "Ngày 2 (Thứ Ba 29/12)" in kd["cau"]
    assert trace.vet["sua"]["thu_loi"] == 1
    dong = s.thay_doi(B, kq)[0]
    assert dong["duoc"] is False and dong["hoi"] is True

    # Chặn trước khi rơi xuống chua_ho_tro nếu hieu_sua trả chua_ho_tro kèm hanh_dong=[]
    kq_cht, _ = _run_hieu(cau, luu, [s.HanhDongToiHoiBo(loai="chua_ho_tro")])
    assert kq_cht is not None
    assert kq_cht["da_ap"] == [] and kq_cht["chua_lam"] == []
    assert kq_cht["khong_doi"][0]["ma_luat"] == "thu_mau_thuan"

    # Kiểm nhánh tách "từ ... sang ...", ngoài chuyến, chưa có ngày đi
    loi_ts = se_parser.kiem_mau_thuan_ngay_trong_cau_sua(
        "dời Đại Nội từ sáng thứ ba ngày 28/12/2026 sang chiều thứ tư ngày 30/12/2026",
        luu,
    )
    assert len(loi_ts) == 1 and loi_ts[0]["ma_luat"] == "thu_mau_thuan"
    assert se_parser.kiem_mau_thuan_ngay_trong_cau_sua(
        "dời Chùa Thiên Mụ từ 28/12 sang 29/12",
        luu,
    ) == []
    loi_ngoai = se_parser.kiem_mau_thuan_ngay_trong_cau_sua("bỏ điểm đầu ngày 05/01/2027", luu)
    assert loi_ngoai and loi_ngoai[0]["ma_luat"] == "ngay_ngoai_chuyen"
    _, luu_ko_ngay = _lich_co_ngay(n=3, ngay_di=None)
    loi_ko_ngay = se_parser.kiem_mau_thuan_ngay_trong_cau_sua(cau, luu_ko_ngay)
    assert loi_ko_ngay and loi_ko_ngay[0]["ma_luat"] == "thu_chua_co_ngay_di"


@pytest.mark.parametrize(
    "cau",
    [
        "Thứ ba ngày 28/12/2026 Huế có mưa không?",
        "đổi ngày khởi hành sang thứ ba 29/12/2026",
        "sáng thứ ba ngày 28/12/2026 Đại Nội mở cửa mấy giờ?",
        "đổi tiền ở Huế sáng thứ ba ngày 28/12/2026",
        "dời chuyến sang thứ ba ngày 28/12/2026",
        "khởi hành ngày thứ ba 28/12/2026",
    ],
)
def test_p1_c3_empty_hieu_sua_negative_controls_return_none(cau):
    _, luu = _lich_co_ngay(n=3, ngay_di="2026-12-28")
    kq, trace = _run_hieu(cau, luu, [])
    assert kq is None, (cau, kq)
    assert trace.sua == {"n_hanh_dong": 0}


# ---------- 2. [P1] Chặn đảo chiều "thay A bằng B" (T5) ----------


def test_p1_t5_prevents_llm_swapping_replace_direction():
    bang_cf, k, luu = _lich_co_hai_quan_cafe("2026-12-28")
    # Ép tối ngày 2 là CỦI Coffee (không có Bến Trăng) để tái hiện đúng trạng thái T5
    k2 = s.ap(
        bang_cf,
        luu,
        [s.HanhDongToiHoiBo(loai="bo_diem", ten="Bến Trăng Café & Bar", ngay=1, buoi="toi", cach_toi="de_trong")],
        bo_toi_hoi_lai=True,
        bo_toi_de_trong=True,
        toi_goi_ten=True,
    )["luu"]
    assert "ca_phe_ben_trang" not in se_models.ngay_toi(k2["khung"])
    assert se_models.ngay_toi(k2["khung"])["ca_phe_cui"] == [2]

    # LLM bị đảo chiều: trả thay CỦI Coffee bằng Bến Trăng Café & Bar
    swapped_llm_actions = [
        s.HanhDongToiHoiBo(loai="thay_diem", ten="CỦI Coffee", ten_moi="Bến Trăng Café & Bar", ngay=2, buoi="toi")
    ]
    kq, trace = _run_hieu(
        "thay Bến Trăng Café & Bar tối ngày 2 bằng CỦI Coffee",
        k2,
        swapped_llm_actions,
        bang=bang_cf,
    )
    assert kq is not None
    assert trace.vet["sua"].get("sua_dao_chieu_thay") is True
    assert kq["da_ap"] == []
    assert kq["khong_doi"][0]["ma_luat"] == "khong_co_trong_lich"
    assert "Bến Trăng Café & Bar" in s.thay_doi(bang_cf, kq)[0]["cau"]
    assert se_models.ngay_toi(kq["khung"])["ca_phe_cui"] == [2]

    # Kiểm thẳng hàm thuần kiem_chieu_thay_diem với nhiều cách diễn đạt "đổi ... thành ..."
    fixed, did_swap = se_parser.kiem_chieu_thay_diem(
        bang_cf,
        swapped_llm_actions,
        "thay đổi quán cà phê Bến Trăng Café & Bar tối ngày 2 thành đi quán cà phê CỦI Coffee",
        k2,
    )
    assert did_swap is True
    assert fixed[0].ten == "Bến Trăng Café & Bar" and fixed[0].ten_moi == "CỦI Coffee"


# ---------- 3A. [P1] Chưa có lịch lưu (B2/B10/B12/L8) + negative controls ----------


@pytest.mark.parametrize(
    "cau",
    [
        "Thêm Bến Trăng Café & Bar vào tối thứ 3",
        "thay đổi quán cà phê Bến Trăng Café & Bar tối thứ 3 thành đi quán cà phê CỦI Coffee",
        "Bỏ Bến Trăng Café & Bar sáng thứ hai",
        "them cho dong ba vao sang thu 2",
        "Thêm quán cà phê Sao Hỏa QZX72 vào tối ngày 1",
        "Thay Điện Hòn Chén bằng Vườn quốc gia Bạch Mã chiều ngày 1",
        "Dời Đại Nội sang chiều ngày 2",
        "bỏ quán cà phê thứ 2",
        "Hoàn tác",
        "Hủy thay đổi vừa rồi giúp mình",
        "Quay lại lịch cũ",
        "Đổi buổi mưa ngày 2",
        "Chuyển ngày 2 sang phương án mưa",
    ],
)
def test_p1_no_schedule_guard_blocks_edits_undo_rain_without_rag_or_web(cau):
    trace = AnswerTrace()
    asyncio.run(answer_turn(cau, _NeverRetrieval(), _NeverCtx(), _NeverGen(), trace, FL_P1, tim_web=_never_web))
    assert trace.fixed_outcome == "clarify_ambiguous", cau
    assert trace.answer == CAU_CHUA_CO_LICH_SUA
    assert trace.llm_calls == []


@pytest.mark.parametrize(
    "cau",
    [
        "đổi tiền ở đâu",
        "đổi tiền ở Huế chỗ nào uy tín?",
        "ngày 2/9 có gì",
        "Ngày 2 tháng 9 ở Huế có lễ hội gì không?",
        "thứ ba Đại Nội có mở cửa không",
        "thứ ba Đại Nội có mở cửa không?",
        "thêm thông tin về Đại Nội Huế",
        "bỏ túi kinh nghiệm đi Huế mùa mưa",
        "Mùa mưa ở Huế tháng mấy?",
        "Đổi sang đi tàu hỏa từ Đà Nẵng ra Huế có tiện không?",
        "Hủy tour du lịch Huế ở đâu?",
        "đổi 100 USD sang VND buổi sáng ngày 1",
        "chuyển tiền ở Huế sáng thứ hai",
        "nút hoàn tác dùng để làm gì?",
        "hoàn tác là gì?",
    ],
)
def test_p1_no_schedule_guard_negative_controls_do_not_trigger(cau):
    trace = AnswerTrace()
    assert thu_thoat_som_dat_cho(cau, trace, FL_P1) is False, cau
    assert trace.fixed_outcome is None


# ---------- 3B. [P1] Đã có lịch lưu: Hoàn tác & Đổi buổi mưa chỉ dẫn nút, 0 USD, không gọi tra_web ----------


@pytest.mark.parametrize(
    "cau,expected_msg",
    [
        ("Hoàn tác", CAU_HUONG_DAN_HOAN_TAC),
        ("Hủy thay đổi vừa rồi giúp mình", CAU_HUONG_DAN_HOAN_TAC),
        ("quay lại lịch trước", CAU_HUONG_DAN_HOAN_TAC),
        ("đổi buổi mưa ngày 2", CAU_HUONG_DAN_DOI_MUA),
        ("chuyển ngày 2 sang phương án mưa", CAU_HUONG_DAN_DOI_MUA),
    ],
)
def test_p1_with_schedule_undo_and_rain_switch_guide_button_zero_usd(cau, expected_msg):
    _, luu = _lich_co_ngay(n=3, ngay_di="2026-12-28")

    # 1) Non-streaming answer_turn
    tr1 = AnswerTrace()
    tr1.lich_luu = luu
    asyncio.run(answer_turn(cau, _NeverRetrieval(), _NeverCtx(), _NeverGen(), tr1, FL_P1, tim_web=_never_web))
    assert tr1.fixed_outcome == "clarify_ambiguous"
    assert tr1.answer == expected_msg
    assert tr1.llm_calls == []

    # 2) Streaming luot_stream
    async def _collect():
        out = []
        tr2 = AnswerTrace()
        tr2.lich_luu = luu
        async for ev in luot_stream(cau, _NeverRetrieval(), _NeverCtx(), _NeverGen(), tr2, FL_P1, tim_web=_never_web):
            out.append(ev)
        return out, tr2

    events, tr2 = asyncio.run(_collect())
    assert tr2.fixed_outcome == "clarify_ambiguous"
    assert tr2.answer == expected_msg
    assert tr2.llm_calls == []
    assert any(k == "delta" and v == expected_msg for k, v in events)

    # 3) Direct hieu_va_ap fallback (không rơi về None -> RAG/tra_web)
    kq, _ = _run_hieu(cau, luu, [])
    assert kq is not None and kq["da_ap"] == []
    assert kq["khong_doi"][0]["ma_luat"] == "huong_dan_nut"
    assert s.thay_doi(B, kq)[0]["cau"] == expected_msg


def test_p1_with_schedule_normal_rain_question_not_blocked():
    _, luu = _lich_co_ngay(n=3, ngay_di="2026-12-28")
    for cau in (
        "Mùa mưa ở Huế tháng mấy?",
        "Trời mưa đi đâu ở Huế?",
        "Thay Đại Nội bằng Lăng Khải Định",
        "nút hoàn tác dùng để làm gì?",
        "hoàn tác là gì?",
    ):
        tr = AnswerTrace()
        tr.lich_luu = luu
        assert thu_thoat_som_thao_tac_lich(cau, tr) is False, cau


def test_p1_s01_natural_variants_resolve():
    bang_cf, _, luu = _lich_co_hai_quan_cafe("2026-12-28")
    for cau in (
        "bỏ quán cà phê thứ 2.",
        "bỏ quán cà phê thứ 2 đi",
        "bỏ quán cà phê thứ 2 trong lịch",
        "xóa quán cà phê thứ 2 đi.",
        "bỏ quán cà phê thứ 2 trong lịch đi nhé!",
    ):
        hds, loi = se_parser.giai_quan_ca_phe_thu_tu(bang_cf, luu, cau)
        assert loi is None and len(hds) == 1, (cau, hds, loi)
        assert hds[0].loai == "bo_diem" and hds[0].ten == "CỦI Coffee"
        assert hds[0].ngay == 2 and hds[0].buoi == "toi"


# ---------- 3C. [P1] Bộ giải tất định "quán cà phê thứ 2" (S-01) ----------


def test_p1_s01_ordinal_coffee_resolves_when_llm_returns_empty():
    bang_cf, k, luu = _lich_co_hai_quan_cafe("2026-12-28")
    # 2 quán: #1 Bến Trăng (tối ngày 1), #2 CỦI Coffee (tối ngày 2)
    kq_drop, trace_drop = _run_hieu("bỏ quán cà phê thứ 2", luu, [], bang=bang_cf)
    assert kq_drop is not None
    assert trace_drop.vet["sua"].get("quan_ca_phe_thu_tu") is True
    assert kq_drop["khong_doi"][0]["ma_luat"] == "bo_toi_hoi"
    assert kq_drop["khong_doi"][0]["diem"] == "CỦI Coffee"

    # Bỏ quán cafe đầu tiên kèm để trống ⇒ áp trực tiếp bỏ Bến Trăng
    kq_first, _ = _run_hieu("bỏ quán cafe đầu tiên, để trống", luu, [], bang=bang_cf)
    assert kq_first is not None and kq_first["da_ap"][0]["diem"] == "ca_phe_ben_trang"
    assert "ca_phe_ben_trang" not in se_models.ngay_toi(kq_first["khung"])

    # Đổi quán cà phê thứ 2 sang Midori Coffee & Bakery
    kq_rep, _ = _run_hieu("đổi quán cà phê thứ 2 sang Midori Coffee & Bakery", luu, [], bang=bang_cf)
    assert kq_rep is not None and kq_rep["da_ap"][0]["loai"] == "thay_diem"
    assert kq_rep["da_ap"][0]["diem"] == "ca_phe_cui"
    assert kq_rep["da_ap"][0]["moi"] == "ca_phe_midori"


def test_p1_s01_ordinal_coffee_out_of_range_and_weekday_hint():
    bang_cf, _, luu = _lich_co_hai_quan_cafe("2026-12-28")
    # Có 2 quán, hỏi quán thứ 3 ⇒ báo rõ chỉ có 2 quán
    kq_3, _ = _run_hieu("bỏ quán cà phê thứ 3", luu, [], bang=bang_cf)
    assert kq_3 is not None and kq_3["da_ap"] == []
    assert kq_3["khong_doi"][0]["ma_luat"] == "khong_du_quan_ca_phe"
    assert "chỉ có 2 quán cà phê" in s.thay_doi(bang_cf, kq_3)[0]["cau"]

    # Có 1 quán (Bến Trăng ở ngày 1 = Thứ Hai), hỏi "đổi quán cà phê thứ 2 thành CỦI Coffee" ⇒ không đoán bừa
    k_one = s.ap(
        bang_cf,
        luu,
        [s.HanhDongToiHoiBo(loai="bo_diem", ten="CỦI Coffee", ngay=2, buoi="toi", cach_toi="de_trong")],
        bo_toi_hoi_lai=True,
        bo_toi_de_trong=True,
        toi_goi_ten=True,
    )["luu"]
    kq_one, _ = _run_hieu("đổi quán cà phê thứ 2 thành CỦI Coffee", k_one, [], bang=bang_cf)
    assert kq_one is not None and kq_one["da_ap"] == []
    assert kq_one["khong_doi"][0]["ma_luat"] == "khong_du_quan_ca_phe"
    cau_loi = s.thay_doi(bang_cf, kq_one)[0]["cau"]
    assert "chỉ có 1 quán cà phê" in cau_loi
    assert "Bến Trăng Café & Bar" in cau_loi
