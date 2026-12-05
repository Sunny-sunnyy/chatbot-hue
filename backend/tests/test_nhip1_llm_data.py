"""Focused offline tests for Nhip 1 (`p33-nhip1-llm-data`) fixes."""
import asyncio
import dataclasses
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from core.settings_loader import load_settings
from llm import itinerary_v2 as lt2
from llm import place_comparison as pc
from llm import schedule_edit as se
from llm import weather_alternatives as wa
from llm.assistant import AnswerTrace, answer_turn
from llm.assistant_parts.planning_flow import lich_extra, thu_thoat_som_dat_cho
from llm.assistant_parts.postprocess import finish_generated
from llm.assistant_parts.streaming_parallel import answer_core, sua_song_song
from llm.freeform_planning import (
    LapLichTuDoOutput,
    chuan_hoa_nhap,
    co_the_lap_lich,
    doc_so_ngay_tiep,
)
from llm.generator_openai_full_corpus import GeneratedText
from llm.lunar_calendar import co_tu_ngay
from llm.planning_service import answer_sua
from retrieval.full_corpus_context import TOOL_PATH_OVERHEAD
from test_portal_routes import flags_from
from test_schedule_edit import V2, B, _lich


def test_lang_tu_duc_bac_thang_vua_and_three_comparison_labels():
    settings = load_settings(validate_private_paths=False)
    bang = lt2.nap_bang_v2(Path(__file__).resolve().parents[1] / settings["assistant"]["lich_trinh_bang_v2"])
    assert bang.theo_id["lang_tu_duc"]["bac_thang"] == "vua"
    for heavy_id in ("lang_khai_dinh", "doi_vong_canh", "nui_ngu_binh"):
        assert bang.theo_id[heavy_id]["bac_thang"] == "nhieu"

    # Đoàn người lớn tuổi vẫn giữ Lăng Tự Đức (không bị thay bởi _avoid_many_stairs)
    k = lt2.xep_v2(bang, lt2.ThamSoV2(so_ngay=3, lon_tuoi=True, kieu_di="nhe_nhang", so_thich=("di_tich",)))
    assert not any(x.get("diem") == "lang_tu_duc" for x in k.get("thay_bac_thang") or ())

    # 3 mức nhãn rõ nghĩa ở place_comparison
    mini_bang = dataclasses.replace(
        B,
        diem=(
            {**B.diem[0], "id": "it_b", "ten": "Điểm Ít", "bac_thang": None},
            {**B.diem[0], "id": "vua_b", "ten": "Lăng Tự Đức", "bac_thang": "vua"},
            {**B.diem[0], "id": "nhieu_b", "ten": "Lăng Khải Định", "bac_thang": "nhieu"},
        ),
        theo_id={
            "it_b": {**B.diem[0], "id": "it_b", "ten": "Điểm Ít", "bac_thang": None},
            "vua_b": {**B.diem[0], "id": "vua_b", "ten": "Lăng Tự Đức", "bac_thang": "vua"},
            "nhieu_b": {**B.diem[0], "id": "nhieu_b", "ten": "Lăng Khải Định", "bac_thang": "nhieu"},
        },
    )
    out, _ = pc.ket_qua(mini_bang, None, None, ["it_b", "vua_b", "nhieu_b"])
    text_out = "\n".join(out)
    assert "ít bậc" in text_out
    assert "bậc cấp vừa phải" in text_out
    assert "nhiều bậc thang, dốc cao" in text_out


def test_planning_flow_keeps_lodging_tool_and_fast_exits_dat_cho():
    flags = flags_from(tim_them=True, goi_y_luu_tru=True, noi_that_lam_thay=True, thoi_tiet=True)
    tr_storm = AnswerTrace()
    extra = lich_extra("Bão lũ ngập đường có khách sạn nào an toàn?", None, None, tr_storm, None, None, flags)
    assert "goi_y_luu_tru_fn" in extra

    # Thoát sớm < 5ms (0 USD) cho dat_cho lưu trú đơn ý; giữ nguyên đặt bàn quán ăn & bão lũ
    tr_stay = AnswerTrace()
    assert thu_thoat_som_dat_cho("Đặt giúp mình phòng khách sạn 3 sao gần sông Hương", tr_stay, flags) is True
    assert tr_stay.fixed_outcome == "lam_thay" and tr_stay.lam_thay == "dat_cho"
    assert tr_stay.goi_y_luu_tru is not None

    tr_table = AnswerTrace()
    assert thu_thoat_som_dat_cho("Đặt bàn quán ăn bún bò giúp mình", tr_table, flags) is False

    tr_bao = AnswerTrace()
    assert thu_thoat_som_dat_cho("Đặt phòng khách sạn tối nay khi Huế đang bão lũ", tr_bao, flags) is False

    # answer_turn & answer_core đều thoát sớm không gọi generator/pick_route
    tr_sync = AnswerTrace()
    asyncio.run(answer_turn("Đặt giúp mình phòng homestay gần Đại Nội", None, None, None, tr_sync, flags))
    assert tr_sync.fixed_outcome == "lam_thay" and tr_sync.llm_calls == []

    async def collect_stream():
        tr_st = AnswerTrace()
        q_stay = "Đặt giúp mình phòng khách sạn gần Đại Nội"
        evs = [ev async for ev in answer_core(q_stay, None, None, None, tr_st, flags)]
        return tr_st, evs

    tr_st, evs = asyncio.run(collect_stream())
    assert tr_st.fixed_outcome == "lam_thay" and evs == [("delta", tr_st.answer)]


def test_postprocess_catches_chi_y_thieu_even_when_nhieu_y_false():
    from llm.full_corpus_prompt import CAU_Y_THIEU

    tr = AnswerTrace(
        nhieu_y=False,
        generated=GeneratedText(f"{CAU_Y_THIEU} giá vé năm 2027.", None, "m", 10, 10, 20, 1),
    )
    finish_generated(tr, V2, "Hỏi vé")
    assert tr.chi_y_thieu is True


def test_freeform_planning_durations_group_and_max_days_prompt():
    assert co_the_lap_lich("2n1đ huế đi đâu") is True
    assert co_the_lap_lich("3 ngày 2 đêm ở huế đi chơi gì") is True
    assert doc_so_ngay_tiep("3 ngày 2 đêm") == "3"
    assert doc_so_ngay_tiep("3n2đ") == "3"

    # Nhóm bạn không kích nhầm can_bo_sung
    out = LapLichTuDoOutput(intent="tao_lich", so_ngay="3", nguoi_lon=None, kieu_di=None)
    nhap_friends = chuan_hoa_nhap(out, query="Lập lịch đi Huế 3 ngày cho nhóm bạn")
    assert nhap_friends is not None and nhap_friends["trang_thai"] == "san_sang"

    # Xin 7 ngày -> hỏi lại rõ trần 1–5 ngày
    out_over = LapLichTuDoOutput(intent="tao_lich", so_ngay=None)
    nhap_over = chuan_hoa_nhap(out_over, query="Lập lịch đi Huế 7 ngày")
    assert nhap_over is not None and nhap_over["trang_thai"] == "thieu_ngay"
    assert "1 đến 5 ngày" in nhap_over["cau_hoi"]


def test_lunar_calendar_ignores_banh_co_so_buoi_ordinals():
    for phrase in ("món bánh thứ hai ở Huế", "cơ sở thứ hai nằm ở đâu", "buổi thứ hai đi đâu"):
        assert co_tu_ngay(phrase) is False, phrase


def test_schedule_edit_missing_or_question_mark_returns_tham_so_chua_ro_and_answer_sua_sets_sua_the():
    _, saved = _lich()
    kq_empty = se.ap(B, saved, [se.HanhDong(loai="thay_diem", ten="?")])
    assert kq_empty["khong_doi"][0]["ma_luat"] == "tham_so_chua_ro"
    assert "?" not in se.CAU_KHONG_DOI["tham_so_chua_ro"]

    # answer_sua gán trace.sua_the khi ra thẻ chọn
    first_id = lt2.diem_v2(saved["khung"])[0]
    kq_card = se.ap(B, saved, [se.HanhDong(loai="thay_diem", ten=B.theo_id[first_id]["ten"])])
    assert kq_card["the"] is not None
    tr = AnswerTrace(lich_luu=saved)
    asyncio.run(answer_sua("Thay điểm", None, None, None, tr, dataclasses.replace(V2, sua_lich_v2=True), kq_card))
    assert tr.fixed_outcome == "sua_the" and tr.sua_the is not None and tr.sua_the["cu"] == first_id


def test_usd_bo_no_double_count_on_sua_lich_and_dem_chat_metrics(monkeypatch):
    scripts_dir = str(Path(__file__).resolve().parents[2] / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import dem_chat_metrics as dcm

    # sua_lich already merged into `usd` -> _usd_of must not add `usd_bo` again
    assert dcm._usd_of({"usd": 0.01, "usd_bo": 0.005, "sua_lich": {"da_ap": 1}}) == pytest.approx(0.01)
    # non-sua_lich parallel cancellation -> _usd_of adds `usd_bo`
    assert dcm._usd_of({"usd": 0.001, "usd_bo": 0.002, "sua_lich": None}) == pytest.approx(0.003)

    # Verify sua_song_song leaves trace.usd_bo = None when kq is chosen
    from llm import planning_service as ps

    async def fake_hieu(query, generator, trace, flags):
        _, luu = _lich()
        return {"the": None, "da_ap": [{"loai": "bo_diem"}], "khung": luu["khung"], "luu": {**luu, "loai": []}}

    async def fake_stream_sua(query, rs, cb, gen, trace, flags, kq):
        trace.lich_v2 = {"lich": {"ngay": [], "tham_so": {"ngay_di": None}, "thay_doi": []}}
        if False:
            yield

    monkeypatch.setattr(ps, "hieu_va_ap", fake_hieu)
    monkeypatch.setattr(ps, "stream_sua", fake_stream_sua)

    async def fake_core(*a, **kw):
        yield "delta", "early"

    import llm.assistant_parts.streaming_parallel as sp

    monkeypatch.setattr(sp, "_resolve_answer_core", lambda: fake_core)

    async def run_sua():
        tr = AnswerTrace(lich_luu=_lich()[1])
        fl = dataclasses.replace(V2, router=False, tra_web=False)
        evs = [ev async for ev in sua_song_song("Bỏ điểm", None, None, SimpleNamespace(), tr, fl)]
        return tr, evs

    tr, _ = asyncio.run(run_sua())
    assert tr.usd_bo is None


def test_answer_sua_mixed_da_ap_and_the_sets_sua_the(monkeypatch):
    from llm import planning_service as ps

    _, saved = _lich()
    diem_ids = lt2.diem_v2(saved["khung"])
    assert len(diem_ids) >= 2
    base_kq = se.ap(B, saved, [])
    kq_mixed = {
        **base_kq,
        "da_ap": [{"loai": "bo_diem", "diem": diem_ids[0]}],
        "the": {
            "cu": diem_ids[1],
            "ten_cu": B.theo_id[diem_ids[1]]["ten"],
            "lua_chon": [{"id": "new_1", "ten": "Điểm mới"}],
        },
        "luu": {**saved, "loai": ["bo_diem"]},
    }

    async def fake_answer_v2(query, rs, cb, gen, trace, flags, today, sua=None):
        trace.lich_v2 = {"lich": {"ngay": [], "tham_so": {"ngay_di": None}, "thay_doi": []}}
        trace.answer = "Đã cập nhật phần bỏ điểm; bạn muốn thay điểm còn lại bằng điểm nào?"

    monkeypatch.setattr(ps, "answer_v2", fake_answer_v2)

    tr = AnswerTrace(lich_luu=saved)
    flags = dataclasses.replace(V2, sua_lich_v2=True)
    asyncio.run(answer_sua("Bỏ 1 điểm và thay 1 điểm", None, None, None, tr, flags, kq_mixed))
    assert tr.fixed_outcome is None
    assert tr.lich_v2["loai"] == kq_mixed["luu"]["loai"]
    assert tr.sua_the is not None
    assert tr.sua_the["cu"] == diem_ids[1]
    assert "thay_doi" in tr.sua_the and "sua_ap" in tr.sua_the


def test_weather_alternatives_and_overhead_sanity():
    assert TOOL_PATH_OVERHEAD == 8325
    assert wa.MAX_QUAN_TOI == 2

    # MAX_QUAN_TOI = 2 cho buổi tối và không rò rỉ d["luu_y"] vào dòng nguồn trả về
    base = {**B.diem[0], "trong_nha": "trong_nha", "buoi": ("toi",), "thoi_luong": "ngan", "cum": "bo_nam"}
    items = (
        {**base, "id": "q1", "ten": "Quán 1", "la_quan": True, "luu_y": "SECRET_LUU_Y_DO_NOT_LEAK"},
        {**base, "id": "q2", "ten": "Quán 2", "la_quan": True, "luu_y": "SECRET_LUU_Y_DO_NOT_LEAK"},
        {**base, "id": "q3", "ten": "Quán 3", "la_quan": True, "luu_y": "SECRET_LUU_Y_DO_NOT_LEAK"},
        {**base, "id": "d1", "ten": "Bảo tàng Đêm", "la_quan": False, "luu_y": "SECRET_LUU_Y_DO_NOT_LEAK"},
    )
    mini = dataclasses.replace(B, diem=items, theo_id={d["id"]: d for d in items}, cum={"bo_nam": "Bờ Nam"})
    dong, chon, bi_chan = wa.ket_qua(mini, None, "mua", wa.KHONG_RO, "toi", None)
    assert bi_chan is False
    assert sum(1 for d in chon if d.get("la_quan")) <= wa.MAX_QUAN_TOI
    assert any(d["id"] == "d1" for d in chon)
    joined = "\n".join(dong)
    assert "SECRET_LUU_Y_DO_NOT_LEAK" not in joined
