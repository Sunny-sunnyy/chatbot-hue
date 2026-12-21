"""Kiểm thử trích xuất & thực thi loại trừ điểm (`loai_tru`) khi lập lịch tự do (Q5–Q6)."""
from pathlib import Path

import pytest
from api.route_deps import ChatRequest
from llm import itinerary_v2 as lt2
from llm import planning_service as ps
from llm.clarify_form import TruongInput, co_gia_tri_moi
from llm.freeform_planning import (
    LapLichTuDoOutput,
    chuan_hoa_nhap,
    gan_so_ngay_nhap,
    trich_loai_tru,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DIEM_V17 = REPO_ROOT / "data" / "phase_9" / "lich_trinh" / "diem_v17.json"


@pytest.fixture(scope="module")
def bang():
    return lt2.nap_bang_v2(DIEM_V17)


def test_trich_loai_tru_q5_exact_and_variants(bang):
    q5 = "Từ thông tin trên, lập lịch 2 ngày cho mình và mẹ, nhịp nhẹ, ưu tiên di tích, không đi lăng Khải Định."
    assert trich_loai_tru(q5, bang) == ["lang_khai_dinh"]

    assert trich_loai_tru("bỏ qua Lăng Tự Đức và Khải Định, tránh Đại Nội", bang) == [
        "lang_tu_duc",
        "lang_khai_dinh",
        "dai_noi",
    ]
    assert trich_loai_tru("khong di lang khai dinh, tranh chua thien mu", bang) == [
        "lang_khai_dinh",
        "chua_thien_mu",
    ]
    assert trich_loai_tru("lập lịch 2 ngày, đừng ghé Điện Hòn Chén", bang) == ["dien_hon_chen"]
    # Không khớp nhầm thể loại chung hoặc "bố mẹ"
    assert trich_loai_tru("lập lịch 2 ngày, không đi lăng", bang) == []
    assert trich_loai_tru("lập lịch 2 ngày, không đi chùa chiền", bang) == []
    assert trich_loai_tru("lập lịch 2 ngày cùng bố mẹ", bang) == []
    assert trich_loai_tru("so sánh lăng Tự Đức và Khải Định, không đi lăng Khải Định", bang) == [
        "lang_khai_dinh"
    ]


def test_chuan_hoa_nhap_q5_filters_ghi_chu_and_keeps_other_constraints(bang):
    # Q5: LLM có lỡ lặp lại "không đi lăng Khải Định" vào rang_buoc_chua_loc -> vẫn loại khỏi ghi_chu_han_che
    out_q5 = LapLichTuDoOutput(
        intent="tao_lich",
        so_ngay="2",
        nguoi_lon=2,
        kieu_di="nhe_nhang",
        so_thich=["di_tich"],
        rang_buoc_chua_loc=["không đi lăng Khải Định"],
    )
    q5 = "Từ thông tin trên, lập lịch 2 ngày cho mình và mẹ, nhịp nhẹ, ưu tiên di tích, không đi lăng Khải Định."
    nhap = chuan_hoa_nhap(out_q5, query=q5, bang=bang)
    assert nhap is not None
    assert nhap["truong"]["loai_tru"] == ["lang_khai_dinh"]
    assert "tránh Lăng Khải Định" in nhap["tom_tat"]
    assert "ghi_chu_han_che" not in nhap
    assert nhap["cau_hoi"] == ""

    # Hỗn hợp: điểm cụ thể đã lọc + ăn kiêng & xe lăn chưa tự lọc -> giữ lại phần chưa lọc
    out_mix = LapLichTuDoOutput(
        intent="tao_lich",
        so_ngay="2",
        nguoi_lon=2,
        so_thich=["di_tich"],
        rang_buoc_chua_loc=["không đi Lăng Khải Định", "không ăn hải sản"],
    )
    q_mix = "Lập lịch 2 ngày, không đi lăng Khải Định, không ăn hải sản"
    nhap_mix = chuan_hoa_nhap(out_mix, query=q_mix, bang=bang)
    assert nhap_mix["truong"]["loai_tru"] == ["lang_khai_dinh"]
    assert nhap_mix["ghi_chu_han_che"] == ["không ăn hải sản"]
    assert "Lưu ý" in nhap_mix["cau_hoi"]

    # Fallback regex (khi LLM không trả rang_buoc_chua_loc): không báo giả "loại trừ nhóm lăng"
    out_empty = LapLichTuDoOutput(intent="tao_lich", so_ngay="2", nguoi_lon=2, so_thich=["di_tich"])
    nhap_fb = chuan_hoa_nhap(out_empty, query=q5, bang=bang)
    assert nhap_fb["truong"]["loai_tru"] == ["lang_khai_dinh"]
    assert "ghi_chu_han_che" not in nhap_fb

    # Nhưng nói chung "không đi lăng" thì vẫn giữ cảnh báo trung thực
    nhap_gen = chuan_hoa_nhap(out_empty, query="Lập lịch 2 ngày, không đi lăng", bang=bang)
    assert "loai_tru" not in nhap_gen["truong"]
    assert nhap_gen.get("ghi_chu_han_che")

    # Lazy default bang=None cũng tự nạp diem_v17
    nhap_lazy = chuan_hoa_nhap(out_empty, query=q5)
    assert nhap_lazy["truong"]["loai_tru"] == ["lang_khai_dinh"]


def test_gan_so_ngay_nhap_preserves_loai_tru(bang):
    out_no_day = LapLichTuDoOutput(intent="tao_lich", so_thich=["di_tich"])
    q = "Lập lịch đi Huế, tránh lăng Khải Định và chùa Thiên Mụ"
    nhap1 = chuan_hoa_nhap(out_no_day, query=q, bang=bang)
    assert nhap1["trang_thai"] == "thieu_ngay"
    assert nhap1["truong"]["loai_tru"] == ["lang_khai_dinh", "chua_thien_mu"]
    assert "tránh Lăng Khải Định, Chùa Thiên Mụ" in nhap1["tom_tat"]

    nhap2 = gan_so_ngay_nhap(nhap1, "2", bang=bang)
    assert nhap2 is not None
    assert nhap2["trang_thai"] == "san_sang"
    assert nhap2["truong"]["loai_tru"] == ["lang_khai_dinh", "chua_thien_mu"]
    assert "tránh Lăng Khải Định, Chùa Thiên Mụ" in nhap2["tom_tat"]


def test_truong_input_and_chat_request_accept_loai_tru():
    ti = TruongInput(so_ngay="2", loai_tru=["lang_khai_dinh"])
    assert co_gia_tri_moi(ti) is True
    req = ChatRequest.model_validate({
        "query": "Lập lịch trình du lịch Huế",
        "bieu_mau": True,
        "truong": {"so_ngay": "2", "nguoi_lon": 2, "loai_tru": ["lang_khai_dinh"]},
    })
    assert req.form_fields.loai_tru == ["lang_khai_dinh"]


@pytest.mark.parametrize("engine", ["greedy_v2", "b1_lite", "cpsat"])
def test_planner_excludes_loai_tru_and_notes_in_lich(bang, engine):
    ts = lt2.tu_truong({
        "so_ngay": "2",
        "nguoi_lon": 2,
        "kieu_di": "nhe_nhang",
        "so_thich": ["di_tich"],
        "loai_tru": ["lang_khai_dinh", "ca_phe_ben_trang"],
    })
    khung = lt2.plan_itinerary(bang, ts, engine=engine)
    da_xep = lt2.diem_v2(khung)
    assert "lang_khai_dinh" not in da_xep
    assert "ca_phe_ben_trang" not in da_xep
    assert khung["tham_so"]["loai_tru"] == ["lang_khai_dinh", "ca_phe_ben_trang"]
    assert lt2.kiem_khung_v2(bang, khung) == []

    lich = lt2.dung_lich(bang, khung, dict.fromkeys(da_xep, 1))
    assert lich["tham_so"]["loai_tru"] == ["lang_khai_dinh", "ca_phe_ben_trang"]
    notes = [g["cau"] for g in lich["ghi_chu"] if g["ma"] == "loai_tru"]
    assert len(notes) == 1
    assert "Lăng Khải Định" in notes[0]
    assert "Bến Trăng" in notes[0]


def test_planner_reports_missing_days_when_exclusions_exhaust_catalog(bang):
    all_day_ids = [d["id"] for d in bang.diem if set(d["buoi"]) & {"sang", "chieu"}]
    ts = lt2.tu_truong({"so_ngay": "2", "nguoi_lon": 2, "loai_tru": all_day_ids})
    khung = lt2.xep_v2(bang, ts)
    assert khung["loai_tru_thieu"] == [1, 2]
    assert lt2.kiem_khung_v2(bang, khung) == []
    lich = lt2.dung_lich(bang, khung, {})
    assert any(g["ma"] == "loai_tru_thieu" for g in lich["ghi_chu"])


def test_validator_catches_vi_pham_loai_tru(bang):
    ts = lt2.tu_truong({"so_ngay": "2", "nguoi_lon": 2, "kieu_di": "nhe_nhang", "so_thich": ["di_tich"]})
    khung = lt2.xep_v2(bang, ts)
    picked = lt2.diem_v2(khung)[0]
    khung["tham_so"]["loai_tru"] = [picked]
    assert "vi_pham_loai_tru" in lt2.kiem_khung_v2(bang, khung)


def test_rain_replacement_respects_extra_loai_tru(bang):
    old = bang.theo_id["lang_tu_duc"]
    all_cands = ps.ds_diem_thay_mua(bang, old, "sang", set(), False, None)
    assert all_cands
    first_id = all_cands[0]["id"]
    filtered = ps.ds_diem_thay_mua(bang, old, "sang", set(), False, None, extra_loai_tru=[first_id])
    assert all(d["id"] != first_id for d in filtered)


def test_ts_from_dict_preserves_loai_tru_on_day_change(bang):
    from llm.schedule_edit import models as se_models

    ts_goc = lt2.tu_truong({
        "so_ngay": "2",
        "nguoi_lon": 2,
        "kieu_di": "nhe_nhang",
        "so_thich": ["di_tich"],
        "loai_tru": ["lang_khai_dinh", "ca_phe_ben_trang"],
    })
    khung = lt2.xep_v2(bang, ts_goc)
    ts_rebuilt = se_models.ts_from_dict({**khung["tham_so"], "so_ngay": 3})
    assert ts_rebuilt.loai_tru == ("lang_khai_dinh", "ca_phe_ben_trang")
    khung_3 = lt2.xep_v2(bang, ts_rebuilt)
    assert "lang_khai_dinh" not in lt2.diem_v2(khung_3)
    assert "ca_phe_ben_trang" not in lt2.diem_v2(khung_3)
    assert khung_3["tham_so"]["loai_tru"] == ["lang_khai_dinh", "ca_phe_ben_trang"]
    assert lt2.kiem_khung_v2(bang, khung_3) == []


def test_undo_rain_swap_respects_loai_tru(bang):
    from api.routes.undo import doi_buoi_mua_khung

    ts = lt2.tu_truong({
        "so_ngay": "2",
        "nguoi_lon": 2,
        "kieu_di": "nhe_nhang",
        "so_thich": ["di_tich"],
    })
    khung = lt2.xep_v2(bang, ts)
    ngay_1_ngoai = next(
        pid for b in ("sang", "chieu") for pid in khung["ngay"][0]["buoi"][b]
        if bang.theo_id[pid]["trong_nha"] == "ngoai_troi"
    )
    da_dung = set(lt2.diem_v2(khung))
    ung_vien = ps.ds_diem_thay_mua(bang, bang.theo_id[ngay_1_ngoai], "sang", da_dung, False, None)
    assert ung_vien
    cam_id = ung_vien[0]["id"]
    khung["tham_so"]["loai_tru"] = [cam_id]
    new_khung, _ = doi_buoi_mua_khung(bang, khung, 1)
    assert cam_id not in lt2.diem_v2(new_khung)


def test_dong_goi_khung_skips_intentionally_empty_day_from_loai_tru_thieu(bang):
    from llm.itinerary_v2.planner import dong_goi_khung

    ts = lt2.tu_truong({"so_ngay": "1", "nguoi_lon": 2, "loai_tru": ["lang_khai_dinh"]})
    ngay = [{"ngay": 1, "buoi": {"sang": [], "chieu": [], "toi": []}}]
    khung = dong_goi_khung(
        bang, ts, ngay, [None], {}, set(), frozenset({"lang_khai_dinh"}),
        uu=set(), hop_so_thich=set(), bi_thay={},
        trong=frozenset({(1, "sang"), (1, "chieu")}),
    )
    assert "loai_tru_thieu" not in khung
