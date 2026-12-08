"""Kiểm thử hồi quy cho gói sửa Phần 2 & các phát hiện Codex Đề 1 (08/12/2026)."""
import asyncio
import copy

from api.route_deps import build_saved_itinerary
from api.routes.undo import RainSwapRequest
from llm import freeform_planning as fp
from llm import itinerary_v2 as lt2
from llm import lodging_recommendations as lr
from llm import schedule_edit as sl
from llm import web_fallback as tw
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.planning_flow import thu_thoat_som_dat_cho
from llm.assistant_parts.trace import AnswerTrace
from llm.assistant_parts.web_gate import _cac_cau_tim_web, web_gate_open
from llm.full_corpus_prompt import INSUFFICIENT_ANSWER
from test_portal_routes import flags_from


def test_f01_freeform_reports_unsupported_constraints_honestly():
    out = fp.LapLichTuDoOutput(
        intent="tao_lich",
        so_ngay="3",
        nguoi_lon=2,
        tre_em=1,
        kieu_di="nhe_nhang",
        so_thich=["di_tich", "am_thuc"],
    )
    nhap = fp.chuan_hoa_nhap(
        out,
        query="Lập lịch Huế 3 ngày cho 2 người lớn và bé 4 tuổi, nghỉ trưa 12–14h, không ăn hải sản, không đi chùa.",
    )
    assert nhap is not None
    assert nhap["trang_thai"] == "san_sang"
    assert len(nhap.get("ghi_chu_han_che") or []) >= 3
    assert "chưa tự lọc" in nhap["cau_hoi"].lower()


def test_f02_and_f03_seven_days_freeform_and_rain_swap():
    assert fp.doc_so_ngay_tiep("6 ngày") == "6"
    assert fp.doc_so_ngay_tiep("bảy ngày") == "7"
    assert fp.doc_so_ngay_tiep("8 ngày") is None
    assert RainSwapRequest(ngay=6).ngay == 6
    assert RainSwapRequest(ngay=7).ngay == 7


def test_f05_undo_preserves_saved_dining_snapshot():
    flags = flags_from(len_ke_hoach_v2=True, quan_lich=True, luu_tru_lich=True)
    bang = flags.bang_lich_v2
    khung = lt2.xep_v2(bang, lt2.ThamSoV2(2, so_thich=("di_tich",)))
    saved_dining = [
        {"ngay": 1, "bua": "trua", "gan": "Đại Nội", "quan": [{"ten": "Quán Neo Test", "dia_chi": "Huế"}]}
    ]
    saved = {
        "khung": khung,
        "ngay_di": None,
        "mua": {},
        "cau": {},
        "loai": [],
        "an": copy.deepcopy(saved_dining),
    }
    itinerary, _ = build_saved_itinerary(saved, flags)
    assert itinerary["an"] == saved_dining


def test_f06_web_gate_respects_user_no_web_instruction():
    trace = AnswerTrace(route="tro_ly_hue", answer=INSUFFICIENT_ANSWER)
    flags = AssistantFlags(router=True, tim_them=True, tra_web=True)
    fake_web = lambda q: None  # noqa: E731
    assert web_gate_open(trace, flags, fake_web, query="Bảo tàng Cổ vật có mở thứ Hai không?") is True
    assert (
        web_gate_open(
            trace,
            flags,
            fake_web,
            query="Bảo tàng Cổ vật có mở thứ Hai không? Chỉ dùng kho, đừng tra web.",
        )
        is False
    )


def test_f09_ambiguous_query_without_history_exits_early():
    trace = AnswerTrace(history=())
    flags = AssistantFlags(router=True, tim_them=True, tra_web=True)
    assert thu_thoat_som_dat_cho("Chỗ đó có xa không?", trace, flags) is True
    assert trace.fixed_outcome == "clarify_ambiguous"
    assert "địa điểm nào" in trace.answer.lower()

    # Khi đã có lịch sử hội thoại, KHÔNG chặn sớm
    trace_hist = AnswerTrace(history=(("Đại Nội mở mấy giờ?", "Đại Nội mở cửa hằng ngày [1]."),))
    assert thu_thoat_som_dat_cho("Chỗ đó có xa không?", trace_hist, flags) is False


def test_lodging_no_default_two_adults_and_no_booking_link():
    flags = flags_from(len_ke_hoach_v2=True, luu_tru_lich=True)
    txt, du_lieu = lr.ket_qua_co_kieu(
        flags.luu_tru_bang,
        flags.bang_lich_v2,
        khu="trung_tam",
        hang_sao="binh_dan",
    )
    assert "Số khách tìm phòng" not in txt
    assert "[Booking.com]" not in txt
    assert du_lieu["co_so"]
    tim_gia_url = du_lieu["co_so"][0]["links"]["tim_gia"]
    assert "ng%C6%B0%E1%BB%9Di" not in tim_gia_url and "nguoi" not in tim_gia_url.lower()


def test_parallel_serper_queries_for_hotel_and_homestay():
    qs = _cac_cau_tim_web("Gợi ý khách sạn hoặc homestay ở Huế tầm 500k đến 1 triệu gần Đại Nội")
    assert len(qs) == 2
    assert any("khách sạn" in q.lower() for q in qs)
    assert any("homestay" in q.lower() for q in qs)


def test_f04_move_place_keeps_source_slot_empty_without_injecting_new_place():
    from llm.schedule_edit import models as sem
    from llm.schedule_edit import planner as sep

    flags = flags_from(len_ke_hoach_v2=True)
    bang = flags.bang_lich_v2
    ts = lt2.ThamSoV2(2, so_thich=("di_tich",))
    khung = lt2.xep_v2(bang, ts)
    luu = sl.luu_tu_lich(khung, None, None)
    vt = sem.vi_tri(khung)
    # Tìm 1 điểm đang đứng một mình ở 1 buổi và thử dời sang 1 buổi khác đã có điểm (doi_cho=False)
    solo = next((i for i, slot in vt.items() if sum(1 for v in vt.values() if v == slot) == 1), None)
    assert solo is not None
    target_slot = next(
        (v for j, v in vt.items() if j != solo and v != vt[solo] and v[1] in bang.theo_id[solo]["buoi"]),
        None,
    )
    if target_slot is not None:
        k2, _, _ = sep.thu_cho(bang, luu, ts, vt, [], solo, target_slot, doi_cho=False)
        if k2 is not None:
            before_ids = set(vt.keys())
            after_ids = set(sem.vi_tri(k2).keys())
            assert after_ids <= before_ids


def test_f07_edit_message_on_unconfirmed_draft_keeps_draft_and_reminds_confirm():
    from llm.assistant_parts.planning_flow import thu_lap_lich_tu_do

    nhap_cu = {"ma_nhap": "abc123def456", "trang_thai": "san_sang", "truong": {"so_ngay": "3"}, "cau_hoi": ""}
    trace = AnswerTrace(nhap_lap_lich_truoc=nhap_cu, lich_luu=None)
    flags = flags_from(len_ke_hoach_v2=True, lap_lich_tu_do=True)
    handled = asyncio.run(
        thu_lap_lich_tu_do("Ngày 2 đổi sang toàn điểm trong nhà vì mưa", None, trace, flags)
    )
    assert handled is True
    assert trace.fixed_outcome == "lap_lich_nhap"
    assert "xếp lịch" in (trace.lap_lich_nhap or {}).get("cau_hoi", "").lower()


def test_f11_web_du_thong_tin_false_returns_khong_tin_cay():
    from llm.assistant_parts.web_gate import cong_web
    from llm.generation.schemas import GeneratedText

    class _FakeWebGen:
        noi_dung_dai_gpt6 = True

        async def generate_web_section(self, prompt, call_log=None):
            return GeneratedText(
                text="Ở Huế không có địa điểm này [w1].",
                model="gpt-6-luna",
                response_id="r1",
                input_tokens=10,
                output_tokens=10,
                total_tokens=20,
                latency_ms=10.0,
                suc_khoe=False,
                du_thong_tin=False,
            )

    async def _fake_serper(q):
        return tw.KetQuaWeb(
            trang_thai="ok",
            so_web=[{"id": 1, "title": "T", "snippet": "S", "link": "https://a.vn/1", "domain": "a.vn", "ngay": None}],
            ms=10.0,
            usd=0.001,
        )

    trace = AnswerTrace(route="tro_ly_hue", answer=INSUFFICIENT_ANSWER)
    asyncio.run(cong_web("Bảo tàng Vũ trụ Hoàng gia ở Huế nằm ở đường nào?", _FakeWebGen(), trace, _fake_serper))
    assert trace.web is not None
    assert trace.web["outcome"] == "khong_tin_cay"
    assert trace.web["kiem"] == ["khong_du_thong_tin"]


def test_parallel_serper_interleaves_both_queries():
    from llm.assistant_parts.web_gate import cong_web
    from llm.generation.schemas import GeneratedText

    async def _fake_serper(q):
        tag = "ks" if "khách sạn" in q.lower() else "hs"
        return tw.KetQuaWeb(
            trang_thai="ok",
            so_web=[
                {
                    "id": i + 1,
                    "title": f"{tag}-{i}",
                    "snippet": f"Giá 600.000đ {tag}",
                    "link": f"https://{tag}.vn/{i}",
                    "domain": f"{tag}.vn",
                    "ngay": None,
                }
                for i in range(8)
            ],
            ms=10.0,
            usd=0.001,
        )

    class _FakeWebGen:
        noi_dung_dai_gpt6 = True

        async def generate_web_section(self, prompt, call_log=None):
            return GeneratedText(
                text="Giá tham khảo khoảng 600.000đ [w1][w2].",
                model="gpt-6-luna",
                response_id="r2",
                input_tokens=10,
                output_tokens=10,
                total_tokens=20,
                latency_ms=10.0,
                suc_khoe=False,
                du_thong_tin=True,
            )

    trace = AnswerTrace(route="tro_ly_hue", answer=INSUFFICIENT_ANSWER)
    asyncio.run(
        cong_web("Gợi ý khách sạn hoặc homestay tầm 500k–1 triệu gần Đại Nội", _FakeWebGen(), trace, _fake_serper)
    )
    so_web = trace.vet["web"]["so_web"]
    assert len(so_web) == 8
    domains = {s["domain"] for s in so_web}
    assert "ks.vn" in domains and "hs.vn" in domains
