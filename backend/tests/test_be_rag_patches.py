"""Regression tests for Gói Vá A1 + A2 (`be-rag`: RAG, map, lodging, planning, schedule edit)."""
from __future__ import annotations

import asyncio
import datetime as dt
from pathlib import Path

from api import canonical_itinerary as ci
from api import docx_export as de
from api.routes import chat as r_chat
from api.routes import portal as r_portal
from core import pptx_deck as pd
from core.prompt_messages import build_answer_input
from fastapi.testclient import TestClient
from llm import citations as cit
from llm import delegated_action_guard as dag
from llm import full_corpus_prompt as fp
from llm import itinerary_lodging as ltl
from llm import itinerary_v2 as lt2
from llm import lodging_recommendations as lr
from llm import planning_service as ps
from llm import schedule_edit as sl
from llm import web_fallback as wf
from llm.assistant_parts import postprocess as pp
from llm.assistant_parts import rewrite as rw
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.trace import AnswerTrace
from llm.freeform_planning import (
    LapLichTuDoOutput,
    chuan_hoa_nhap,
    doc_so_ngay_tiep,
)
from llm.generator_openai_full_corpus import GeneratedText
from retrieval.full_corpus_context import PackedContext, PackedSource
from test_portal_routes import SETTINGS, flags_from


def test_p1_03_no_internal_kho_or_agoda_traveloka_strings():
    assert "kho" not in lt2.CAU_TOI["khong_co"].casefold()
    for val in lt2.CAU_GHI_CHU.values():
        assert "(theo kho)" not in val
    assert "Agoda" not in lr.MUC_NGUON and "Traveloka" not in lr.MUC_NGUON
    assert "Agoda" not in lr._MO_TA_CACH_DUNG and "Traveloka" not in lr._MO_TA_CACH_DUNG

    fl = flags_from(len_ke_hoach_v2=True, luu_tru_lich=True)
    txt, du_lieu = lr.ket_qua_co_kieu(fl.luu_tru_bang, fl.bang_lich_v2, khu="trung_tam", hang_sao="tat_ca")
    assert "tat_ca" not in txt and "[tim_gia]" not in txt and "[booking]" not in txt and "[ban_do]" not in txt
    assert "tất cả các hạng" in txt and "[Tìm giá]" in txt and "[Booking.com]" not in txt and "[Xem bản đồ]" in txt
    assert "trong bảng" not in txt
    assert du_lieu["co_so"] and "dia_chi" in du_lieu["co_so"][0]


def test_p1_04_booking_name_strips_resort_prefixes_safely():
    assert ltl._clean_booking_name("Khách sạn nghỉ dưỡng Azerai La Residence") == "Azerai La Residence"
    assert ltl._clean_booking_name("Khách sạn nghỉ dưỡng Laguna Lăng Cô") == "Laguna Lăng Cô"
    assert ltl._clean_booking_name("Khu nghỉ dưỡng và spa Sankofa Village Hill") == "Sankofa Village Hill"
    assert ltl._clean_booking_name("Khu Nghỉ Dưỡng Sinh Thái Bên Sông Hương") == "Bên Sông Hương"
    # Generic lowercase phrase must keep full name instead of degrading to "ven sông Huế"
    assert ltl._clean_booking_name("Khu nghỉ dưỡng ven sông Huế") == "Khu nghỉ dưỡng ven sông Huế"


def test_p1_05_p1_06_map_cafe_hours_and_166_lodging_pins():
    fl = flags_from(len_ke_hoach_v2=True, luu_tru_lich=True, ban_do_lich=True)
    quan = r_portal.build_map_restaurants(fl)
    cui = next(q for q in quan if q["ten"].startswith("CỦI"))
    assert cui["gio_kho"] and cui["gio_kho"] != "19:00 – 20:30"
    cho_o = r_portal.build_map_lodging(fl)
    assert len(cho_o) == 166
    homestays = [c for c in cho_o if c["xep_hang"] == ltl.HANG_HOMESTAY]
    assert len(homestays) == 40


def test_p1_07_lodging_availability_exempts_honest_disclaimers_and_blocks_claims():
    for ok_msg in (
        "Nguồn không xác nhận tình trạng phòng còn trống, nên bạn cần kiểm tra qua link đặt phòng. [12]",
        "Bạn hãy xem giá và phòng còn trống trên trang đặt phòng [1].",
        "Tư liệu hiện tại chưa thể xác nhận thông tin giá phòng và tình trạng phòng còn trống [1].",
        "Hệ thống không thể kiểm tra tình trạng phòng còn trống lúc này [1].",
    ):
        tr = AnswerTrace(goi_y_luu_tru=[{"du_lieu": {"co_so": [{"ten": "A"}]}}])
        pp.kiem_tra_luu_tru(tr, ok_msg)
        assert tr.citation_error is None, ok_msg

    for bad_msg in (
        "Khách sạn hiện còn phòng trống cuối tuần này [1].",
        "Cơ sở này còn 3 phòng cho ngày mai [1].",
        "Khách sạn đã hết phòng vào thứ Bảy [1].",
        "Đảm bảo còn phòng cho đoàn 4 người [1].",
        "Hỏi lễ tân họ bảo còn phòng ngay [1].",
    ):
        tr = AnswerTrace(goi_y_luu_tru=[{"du_lieu": {"co_so": [{"ten": "A"}]}}])
        pp.kiem_tra_luu_tru(tr, bad_msg)
        assert tr.citation_error is not None, bad_msg


def test_p1_08_freeform_couple_vs_sensitive_group():
    couple = chuan_hoa_nhap(
        LapLichTuDoOutput(intent="tao_lich", so_ngay="2", nguoi_lon=2, kieu_di="can_bang"),
        query="Lên lịch Huế 2N1Đ cho cặp đôi thích di sản và tối đi quán cà phê đẹp",
    )
    assert couple is not None and couple["trang_thai"] == "san_sang"

    fam_unknown = chuan_hoa_nhap(
        LapLichTuDoOutput(intent="tao_lich", so_ngay="3", nguoi_lon=4, kieu_di="nhe_nhang"),
        query="Lên lịch đi Huế 3 ngày cho gia đình 4 người đi nhẹ nhàng",
    )
    assert fam_unknown is not None and fam_unknown["trang_thai"] == "can_bo_sung"

    fam_known = chuan_hoa_nhap(
        LapLichTuDoOutput(intent="tao_lich", so_ngay="3", tre_em=1, lon_tuoi=True),
        query="Lập lịch đi Huế 3 ngày 2 đêm cho gia đình có ông bà 70 tuổi và bé 4 tuổi",
    )
    assert fam_known is not None and fam_known["trang_thai"] == "san_sang"


def test_p1_09_thieu_ngay_payload_strict_follow_up_and_form_clears_draft():
    from api.route_deps import ChatRequest, load_conversation_state
    from test_freeform_planning import _app_with_flags, _flags

    nhap = chuan_hoa_nhap(
        LapLichTuDoOutput(intent="tao_lich", so_ngay=None),
        query="Lên lịch đi Huế giúp mình",
    )
    assert nhap is not None and nhap["trang_thai"] == "thieu_ngay"
    assert nhap["truong_mac_dinh"]["nguoi_lon"] == 2
    assert len(nhap["tinh_chinh_khi_co_ngay"]) >= 2
    assert "2 người lớn" in nhap["tom_tat_khi_co_ngay"]

    assert doc_so_ngay_tiep("gia đình đi 4 nhé") is None
    assert doc_so_ngay_tiep("mình đi 2") is None
    assert doc_so_ngay_tiep("3") == "3"
    assert doc_so_ngay_tiep("3 ngày") == "3"
    assert doc_so_ngay_tiep("3n") == "3"
    assert doc_so_ngay_tiep("mình đi 4 ngày nhé") == "4"

    fl = _flags(lap_lich_tu_do=True)
    app = _app_with_flags(fl, None)
    cid = app.state.conversations.ensure(None)
    app.state.conversations.save_planning_draft(cid, nhap)
    assert app.state.conversations.has_planning_draft(cid) is True
    req = type("Req", (), {"app": app})()
    tr = AnswerTrace()
    load_conversation_state(req, cid, ChatRequest(query="Xếp", bieu_mau=True, truong={"so_ngay": "2"}), tr, fl)
    assert tr.nhap_lap_lich_truoc is None
    assert app.state.conversations.has_planning_draft(cid) is False


def test_p1_10_delegated_action_guard_lodging_only_cards():
    assert dag.la_dat_luu_tru("Đặt giúp mình 1 phòng khách sạn gần Đại Nội") is True
    assert dag.la_dat_luu_tru("Đặt giúp mình bàn ăn tối cho 4 người ở nhà hàng Sông Trăng Huế") is False
    assert dag.la_dat_luu_tru("Book giúp mình xe 7 chỗ đón sân bay Phú Bài") is False

    fl = flags_from(noi_that_lam_thay=True, luu_tru_lich=True, len_ke_hoach_v2=True)
    tr_ban = AnswerTrace(lam_thay=dag.DAT_CHO)
    pp.dat_ket_thuc_lam_thay(tr_ban, flags=fl, query="Đặt giúp mình bàn ăn tối cho 4 người")
    assert tr_ban.goi_y_luu_tru is None

    tr_phong = AnswerTrace(lam_thay=dag.DAT_CHO)
    pp.dat_ket_thuc_lam_thay(tr_phong, flags=fl, query="Đặt giúp mình phòng khách sạn gần Đại Nội")
    assert tr_phong.goi_y_luu_tru is not None


def test_p1_11_p1_12_router_finance_and_emergency_notice_guard():
    assert "ở Huế" in fp.ROUTER_INSTRUCTIONS_GPT6 and "Thừa Thiên Huế" in fp.ROUTER_INSTRUCTIONS_GPT6
    assert "ở Huế" in fp.ROUTER_INSTRUCTIONS

    src = PackedSource(1, "Chợ Đông Ba", ("Tổng quan",), ("Mở cửa 6h.",), "travel/places/cho_dong_ba.md")
    fl = AssistantFlags(may_have_changed_notice=True)
    tr_em = AnswerTrace(emergency_by="router", cited=(src,), answer="Trình báo [1].")
    pp.set_notice(tr_em, fl)
    assert tr_em.notice is None or fp.MAY_HAVE_CHANGED_NOTICE not in tr_em.notice

    tr_ok = AnswerTrace(emergency_by=None, cited=(src,), answer="Chợ mở [1].")
    pp.set_notice(tr_ok, fl)
    assert tr_ok.notice is not None and fp.MAY_HAVE_CHANGED_NOTICE in tr_ok.notice


def test_p1_13_multi_entity_rewrite_and_prompt_prefix():
    assert "[1][2]" in fp.ASSISTANT_TOOL_NOTE and fp.CAU_Y_THIEU not in fp.ASSISTANT_TOOL_NOTE
    assert fp.CAU_Y_THIEU in fp.TOOL_LIMIT_TEXT

    seen_contexts: list[str] = []

    class _FakeGen:
        async def generate_answer(self, query, context, **kw):
            seen_contexts.append(context)
            return GeneratedText(
                text=f"Lăng Tự Đức ở Thủy Xuân [1].\n{fp.CAU_Y_THIEU} Lăng Đồng Khánh.",
                response_id=None,
                model="fake",
                input_tokens=10,
                output_tokens=10,
                total_tokens=20,
                latency_ms=1,
            )

    src = PackedSource(1, "Lăng Tự Đức", (), ("Lăng ở Thủy Xuân.",), "heritages/lang_tu_duc.md")
    tr = AnswerTrace(
        nhieu_y=False,
        context_parts=["[Nguồn 1] Lăng Tự Đức", "[Nguồn 2] Lăng Minh Mạng"],
        so_nguon=[src],
        packed=PackedContext(text="ctx", sources=(src,), input_tokens=10),
    )
    fl = AssistantFlags(dinh_tuyen_gpt6=True)
    asyncio.run(rw.goi_viet_lai("Kể tên 7 lăng tẩm", _FakeGen(), tr, fl, None, None))
    assert seen_contexts and fp.VIET_LAI_NHIEU_Y_TEXT in seen_contexts[0]
    assert tr.citation_error is None


def test_p1_14_homestay_respects_phia_bien_and_co_toi():
    fl = flags_from(len_ke_hoach_v2=True, luu_tru_lich=True)
    bang = fl.bang_lich_v2
    khung_bac = {
        "ngay": [
            {"ngay": 1, "buoi": {"sang": ["bien_thuan_an"], "chieu": ["pha_tam_giang"], "toi": []}},
            {"ngay": 2, "buoi": {"sang": ["dam_chuon"], "chieu": ["cho_dong_ba"], "toi": []}},
        ],
        "tham_so": {"tre_em": 0, "lon_tuoi": False, "nguoi_lon": 2},
        "ngay_thang": [],
    }
    o_dau = lt2.o_dau_khung(fl.luu_tru_bang, bang, khung_bac, "homestay")
    assert o_dau is not None and o_dau["khu"] == ltl.KHU_BIEN
    names = {c["ten"] for c in o_dau["co_so"]}
    assert names == {"Rose Villa Beach Homestay", "Nhà nghỉ Mỹ Lem"}

    khung_toi = {
        "ngay": [
            {"ngay": 1, "buoi": {"sang": ["bien_thuan_an"], "chieu": ["pha_tam_giang"], "toi": ["pho_di_bo"]}},
            {"ngay": 2, "buoi": {"sang": ["dam_chuon"], "chieu": ["cho_dong_ba"], "toi": ["cau_truong_tien"]}},
        ],
        "tham_so": {"tre_em": 0, "lon_tuoi": False, "nguoi_lon": 2},
        "ngay_thang": [],
    }
    if "pho_di_bo" in bang.theo_id and "cau_truong_tien" in bang.theo_id:
        o_toi = lt2.o_dau_khung(fl.luu_tru_bang, bang, khung_toi, "homestay")
        assert o_toi is not None and o_toi["khu"] == ltl.KHU_LOI


def test_p1_15_schedule_edit_van_thay_and_evening_cafe_reason():
    from test_schedule_edit import B, _lich

    flags_from(
        lich_trinh_bieu_mau=True,
        len_ke_hoach_v2=True,
        sua_lich_v2=True,
        khoang_cach=True,
        sua_lich_them_khong_the=True,
        sua_lich_them_day=True,
        sua_lich_them_khu=True,
    )
    try:
        k, luu = _lich(kieu="nhe_nhang", so_thich=("di_tich",))
        ng1_chieu = k["ngay"][0]["buoi"]["chieu"][0]
        ng2_sang = k["ngay"][1]["buoi"]["sang"][0]
        ten_cu = B.theo_id[ng1_chieu]["ten"]
        ten_bo = B.theo_id[ng2_sang]["ten"]
        sang_ng1 = B.theo_id[k["ngay"][0]["buoi"]["sang"][0]]
        far_id = next(
            d["id"] for d in B.diem
            if "chieu" in d["buoi"] and d["id"] not in sl.models.vi_tri(k)
            and d["cum"] not in (sang_ng1["cum"], *lt2.CUM_KE[sang_ng1["cum"]])
            and lt2.catalog.phut_noi(sang_ng1, d, khu=True) is not None
        )
        ten_moi = B.theo_id[far_id]["ten"]
        kq = sl.ap(
            B,
            luu,
            [sl.HanhDong(loai="thay_diem", ten=ten_cu, ten_moi=ten_moi), sl.HanhDong(loai="bo_diem", ten=ten_bo)],
            cau=f"cứ thay {ten_cu} bằng {ten_moi}, bỏ {ten_bo}",
            them_khu=True,
            them_khong_the=True,
        )
        assert [a["loai"] for a in kq["da_ap"]] == ["thay_diem", "bo_diem"]
        assert "khu" in kq["da_ap"][0] and "khu_van" not in kq["da_ap"][0]
    finally:
        lt2.dat_phut_khu(None)

    b_nhe = flags_from(lich_trinh_bieu_mau=True, len_ke_hoach_v2=True, toi_nhe=True).bang_lich_v2
    ts_xa = lt2.ThamSoV2(so_ngay=3, lon_tuoi=True, kieu_di="nhe_nhang", so_thich=("thien_nhien",))
    k_xa = lt2.xep_v2(b_nhe, ts_xa)
    far_day = next(
        (
            ng["ngay"]
            for ng in k_xa["ngay"]
            if any(b_nhe.theo_id[j]["cum"] == lt2.CUM_XA for b in lt2.BUOI_NGAY for j in ng["buoi"][b])
        ),
        None,
    )
    assert far_day is not None and "ca_phe_tron_studio" in b_nhe.theo_id
    _, _, _, ma = sl.planner.dat_toi(
        b_nhe,
        sl.luu_tu_lich(k_xa, None, None),
        ts_xa,
        k_xa,
        sl.models.vi_tri(k_xa),
        [],
        "ca_phe_tron_studio",
        far_day,
    )
    assert ma == "toi_ten_ngay_xa"


def test_p1_16_p2_02_chat_sync_edit_and_zero_usd_budget_chip():
    from test_freeform_planning import _app_with_flags, _BangRetrieval, _lich, _MultiContextBuilder

    gen_calls: list[str] = []

    class _FakeGen:
        provider = "openai"
        timeout = 5.0

        async def route(self, query, call_log, history=()):
            return "tro_ly_hue"

        async def hieu_sua(self, prompt, call_log, **kw):
            return [sl.HanhDong(loai="bo_diem", ten=self.drop_target)]

        async def generate_lich_v2(self, prompt, call_log):
            gen_calls.append("lich_v2")
            return GeneratedText(
                text="{}",
                response_id=None,
                model="fake",
                input_tokens=5,
                output_tokens=5,
                total_tokens=10,
                latency_ms=1,
            ), []

    gen = _FakeGen()
    fl = flags_from(
        router=True,
        lich_trinh_bieu_mau=True,
        len_ke_hoach_v2=True,
        luu_tru_lich=True,
        sua_lich_v2=True,
        lap_lich_tu_do=False,
    )
    app = _app_with_flags(fl, gen)
    app.state.retrieval_service = _BangRetrieval(fl.bang_lich_v2)
    app.state.context_builder = _MultiContextBuilder()

    khung, luu = _lich(ngay=dt.date(2026, 12, 10))
    first_place_id = khung["ngay"][0]["buoi"]["sang"][0]
    gen.drop_target = fl.bang_lich_v2.theo_id[first_place_id]["ten"]
    luu["cau"] = {m_id: "Điểm hấp dẫn ở Huế [1]." for m_id in lt2.diem_v2(khung)}
    cid = app.state.conversations.ensure(None)
    old_rev = app.state.conversations.save_itinerary(cid, luu)

    with TestClient(app) as client:
        client.cookies.set(r_chat.CONVERSATION_COOKIE, cid)
        # M-P2-02: switching ngan_sach via bieu_mau=True on saved itinerary reuses giu_cau at 0 LLM calls
        ts = khung["tham_so"]
        calls_before_chip = len(gen_calls)
        r_chip = client.post(
            "/api/chat",
            json={
                "query": "Đổi chỗ ở sang Homestay",
                "bieu_mau": True,
                "truong": {
                    "so_ngay": str(ts["so_ngay"]),
                    "kieu_di": ts["kieu_di"],
                    "so_thich": list(ts["so_thich"]),
                    "nguoi_lon": ts.get("nguoi_lon") or 2,
                    "ngan_sach": "homestay",
                },
            },
        )
        assert r_chip.status_code == 200
        assert len(gen_calls) == calls_before_chip
        assert r_chip.json()["lich_trinh"]["lich"]["o_dau"]["ten_khu"]

        # M-P1-16: POST /api/chat applies schedule edit and updates ConversationStore
        r_sync = client.post("/api/chat", json={"query": f"Bỏ {gen.drop_target}"})
        assert r_sync.status_code == 200
        body = r_sync.json()
        assert body["lich_trinh"] is not None
        new_rev = app.state.conversations.get_itinerary_rev(cid)
        assert new_rev != old_rev
        saved_after = app.state.conversations.get_itinerary(cid)
        assert first_place_id not in lt2.diem_v2(saved_after["khung"])


def test_p2_03_web_negation_matches_tu_cac_nguon():
    assert wf._co_phu_dinh_khong_xac_nhan(
        "Các đoạn trích chưa xác minh được từ các nguồn này về tuyến tàu điện ngầm ở Huế [w1]."
    ) is True
    assert wf._co_phu_dinh_khong_xac_nhan(
        "Chưa có thông tin xác nhận quán X [w1]. Đường Lê Lợi trong kết quả tìm kiếm chỉ nhắc Azerai [w2]."
    ) is True


def test_p2_07_pptx_and_canonical_fallback_anh_kp():
    src_kp = de.image_src_for_article("foods/cafes/cui coffee.md")
    assert src_kp and src_kp.startswith("/anh/kp/")
    assert pd.valid_itinerary_image({"src": src_kp}) == {"src": src_kp}
    assert ci.is_valid_itinerary_image(src_kp) == src_kp

    assets_dir = Path(__file__).resolve().parents[2] / "frontend" / "public"
    norm = ci.normalize_itinerary(
        {
            "tham_so": {"so_ngay": 1},
            "minh_hieu": "Mình hiểu: 1 ngày",
            "ngay": [{
                "ngay": 1,
                "muc": [{
                    "id_muc": "n1-toi-1",
                    "buoi": "toi",
                    "loai": "toi",
                    "id_diem": "ca_phe_cui",
                    "bai_id": "foods/cafes/cui coffee.md",
                    "ten": "CỦI Coffee",
                    "anh": None,
                }],
            }],
        },
        assets_dir=assets_dir,
    )
    assert norm["ngay"][0]["muc"][0]["anh"] == {"src": src_kp}
    assert norm["anh_manifest"]["diem"]["ca_phe_cui"] == src_kp


def test_p2_08_docx_clean_markdown_and_followup_edit_context():
    assert de._clean_text("**Đại Nội Huế** mở cửa từ `07:00` [1].") == "Đại Nội Huế mở cửa từ 07:00."

    from test_schedule_edit import B, _lich

    k, luu = _lich()
    long_ans = (
        "Các địa điểm buổi tối đáng ghé ở Huế gồm nhiều lựa chọn thú vị " * 4
        + "như Phố đi bộ Nguyễn Đình Chiểu."
    )
    luu_hc = {
        **luu,
        "khung": {**luu["khung"], "tham_so": {**luu["khung"]["tham_so"], "tre_em": 1, "lon_tuoi": True}},
    }
    msg = sl.tin_nhan_hieu(B, luu_hc, "ok", history=(("hỏi", long_ans),))
    assert "1 trẻ em" in msg and "có người lớn tuổi" in msg
    assert "Phố đi bộ Nguyễn Đình Chiểu" in msg

    cu_toi = k["ngay"][0]["buoi"]["toi"][0]
    ten_toi = B.theo_id[cu_toi]["ten"]

    class _FakeGen:
        async def hieu_sua(self, prompt, call_log, **kw):
            return [sl.HanhDong(loai="thay_diem", ten=ten_toi, ten_moi="CỦI Coffee")]

    tr = AnswerTrace(history=((f"Cho hỏi về {ten_toi}", f"{ten_toi} rất đẹp."),))
    fl = flags_from(sua_lich_v2=True)
    _, hd, _, _, _, khong_neo = asyncio.run(
        ps._parse_edit_actions("vậy đổi sang CỦI Coffee đi", _FakeGen(), tr, fl, B, luu)
    )
    assert len(hd) == 1 and khong_neo == []


def test_p2_09_p2_10_p2_11_grouped_citations_settings_and_invisible_query():
    assert cit.normalize_citations("Mở 7h [1, 2] và vé [3-5].") == "Mở 7h [1][2] và vé [3][4][5]."
    s1 = PackedSource(1, "A", (), ("x",), "a.md")
    s2 = PackedSource(2, "B", (), ("y",), "b.md")
    s3 = PackedSource(3, "C", (), ("z",), "c.md")
    assert cit.select_cited_sources("Đoạn này nêu [1, 2] và [1-3].", (s1, s2, s3)) == (s1, s2, s3)
    assert cit.check_sentence_citations("Đại Nội mở 7h [1, 2].")["passed"] is True

    assert SETTINGS["assistant"]["xuat_nang_cao"] is True
    settings_txt = (Path(__file__).resolve().parents[1] / "config" / "settings.yaml").read_text(encoding="utf-8")
    xuat_line = next(ln for ln in settings_txt.splitlines() if ln.strip().startswith("xuat_nang_cao:"))
    assert "Booking.com" in xuat_line and ".ics v2" not in xuat_line

    cleaned = build_answer_input("Huế\u200b\U000e0041 có gì?", "Ngữ cảnh")
    assert "\u200b" not in cleaned and "\U000e0041" not in cleaned and "Huế có gì?" in cleaned
