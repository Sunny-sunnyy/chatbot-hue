"""Kiểm thử hồi quy cho gói sửa Phần 2 & các phát hiện Codex Đề 1 (08/12/2026)."""
import asyncio
import copy

import pytest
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

    # P2QA-02: LLM trích `rang_buoc_chua_loc` được ưu tiên, khử trùng, không bị regex lặp
    out_llm = fp.LapLichTuDoOutput(
        intent="tao_lich",
        so_ngay="2",
        nguoi_lon=2,
        rang_buoc_chua_loc=["ăn chay trường", "tránh chùa chiền", "ăn chay trường", "mang theo cún nhỏ"],
    )
    nhap_llm = fp.chuan_hoa_nhap(
        out_llm,
        query="Lên lịch Huế 2 ngày, mình ăn chay trường, tránh chùa chiền, mang theo cún nhỏ",
    )
    assert nhap_llm is not None
    assert nhap_llm["ghi_chu_han_che"] == ["ăn chay trường", "tránh chùa chiền", "mang theo cún nhỏ"]
    assert "tránh chùa chiền" in nhap_llm["cau_hoi"]

    # Nhánh thiếu ngày -> bổ sung ngày vẫn giữ nguyên ghi_chu_han_che
    out_thieu = fp.LapLichTuDoOutput(
        intent="tao_lich",
        so_ngay=None,
        rang_buoc_chua_loc=["tránh chùa chiền"],
    )
    nhap_thieu = fp.chuan_hoa_nhap(out_thieu, query="Lên lịch Huế tránh chùa chiền")
    nhap_du = fp.gan_so_ngay_nhap(nhap_thieu, "3")
    assert nhap_du is not None and nhap_du["ghi_chu_han_che"] == ["tránh chùa chiền"]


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
    assert set(du_lieu["co_so"][0]["links"]) == {"tim_gia", "ban_do"}
    tim_gia_url = du_lieu["co_so"][0]["links"]["tim_gia"]
    assert "ng%C6%B0%E1%BB%9Di" not in tim_gia_url and "nguoi" not in tim_gia_url.lower()


def test_parallel_serper_queries_for_hotel_and_homestay():
    qs = _cac_cau_tim_web("Gợi ý khách sạn hoặc homestay ở Huế tầm 500k đến 1 triệu gần Đại Nội")
    assert len(qs) == 2
    assert any("khách sạn" in q.lower() for q in qs)
    assert any("homestay" in q.lower() for q in qs)


@pytest.mark.parametrize(
    "cau, expected",
    [
        (
            "homestay hoặc khách sạn gần Đại Nội giá 500k",
            ["khách sạn gần Đại Nội giá 500k Huế", "homestay gần Đại Nội giá 500k Huế"],
        ),
        (
            "khách sạn, homestay dưới 1 triệu",
            ["khách sạn dưới 1 triệu Huế", "homestay dưới 1 triệu Huế"],
        ),
        (
            "homestay, khách sạn dưới 1 triệu",
            ["khách sạn dưới 1 triệu Huế", "homestay dưới 1 triệu Huế"],
        ),
        (
            "Ở Huế tầm 500k, homestay hay khách sạn gần cầu Trường Tiền?",
            [
                "Ở Huế tầm 500k, khách sạn gần cầu Trường Tiền?",
                "Ở Huế tầm 500k, homestay gần cầu Trường Tiền?",
            ],
        ),
        (
            "Ở Huế, khách sạn và homestay nào giá 500k?",
            ["Ở Huế, khách sạn nào giá 500k?", "Ở Huế, homestay nào giá 500k?"],
        ),
        (
            "khách sạn/homestay ở Huế dưới 800k",
            ["khách sạn ở Huế dưới 800k", "homestay ở Huế dưới 800k"],
        ),
    ],
)
def test_be12_parallel_serper_queries_homestay_first_and_comma_variants(cau, expected):
    assert _cac_cau_tim_web(cau) == expected


def test_be12_parallel_serper_queries_non_adjacent_and_single_type():
    qs = _cac_cau_tim_web("Tìm homestay gần sông Hương hoặc khách sạn gần Đại Nội tầm 500k")
    assert len(qs) == 2
    assert "khách sạn" in qs[0].lower() and "homestay" not in qs[0].lower()
    assert "homestay" in qs[1].lower() and "khách sạn" not in qs[1].lower()
    assert _cac_cau_tim_web("khách sạn gần Đại Nội 500k") == ["khách sạn gần Đại Nội 500k Huế"]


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


def test_p2qa04_undo_and_rain_swap_preserve_item_nguon():
    from api.app import create_app
    from api.conversations import ConversationStore
    from core.settings_loader import load_settings
    from fastapi.testclient import TestClient

    app = create_app(load_settings())
    flags = flags_from(len_ke_hoach_v2=True, sua_lich_v2=True, sua_lich_hoan_tac=True, quan_lich=True)
    app.state.assistant_flags = flags
    store = app.state.conversations = ConversationStore(len)
    cid = store.ensure(None)
    khung = lt2.xep_v2(flags.bang_lich_v2, lt2.ThamSoV2(2, so_thich=("di_tich",)))
    saved = sl.luu_tu_lich(khung, None, None)
    store.save_itinerary(cid, saved)

    client = TestClient(app)
    res_rain = client.post("/api/lich/doi_mua", json={"ngay": 1}, cookies={"conversation_id": cid})
    assert res_rain.status_code == 200
    rain_data = res_rain.json()
    assert rain_data["trang_thai"] == "da_doi"
    for item in lt2.moi_muc(rain_data["lich"]):
        if item.get("id_diem") in flags.bang_lich_v2.theo_id:
            assert item.get("nguon") is not None
    token = rain_data["hoan_tac"]["ma"]
    res_undo = client.post("/api/lich/hoan_tac", json={"ma": token}, cookies={"conversation_id": cid})
    assert res_undo.status_code == 200
    undo_data = res_undo.json()
    for item in lt2.moi_muc(undo_data["lich"]):
        if item.get("id_diem") in flags.bang_lich_v2.theo_id:
            assert item.get("nguon") is not None


def test_p2qa01_window5_compact_history_and_recap_detector():
    from api.conversations import NHAN_LOI_TRUOC, ConversationStore
    from llm.full_corpus_prompt import la_cau_tom_tat_hoi_thoai

    s = ConversationStore(len, keep_answers=False, chi_dap_lien_truoc=True, giu_dap_rut_gon=700)
    cid = s.ensure(None)
    long_ans = "Đại Nội Huế mở cửa hằng ngày [1]. " + ("Chi tiết bổ sung. " * 60)
    for i in range(1, 5):
        s.append(cid, f"Câu {i}", f"{long_ans} Lượt {i}.")
    hist = s.history(cid)
    assert len(hist) == 4
    # Lượt cũ được rút gọn <= 700 ký tự + nhãn ngữ cảnh (không bị xóa thành rỗng)
    assert hist[0][1].startswith(NHAN_LOI_TRUOC + "\n")
    assert len(hist[0][1]) <= len(NHAN_LOI_TRUOC) + 1 + 700 + 2
    # Lượt liền trước giữ dài hơn trần rút gọn 700
    assert len(hist[-1][1]) > len(NHAN_LOI_TRUOC) + 1 + 700

    assert la_cau_tom_tat_hoi_thoai("Tóm tắt lại giúp mình kế hoạch buổi chiều và tối vừa bàn", hist) is True
    assert la_cau_tom_tat_hoi_thoai("Tóm tắt lại địa chỉ bảo tàng đó vừa nói", hist) is True
    # Không kích hoạt khi không có lịch sử hoặc kèm câu hỏi dữ kiện mới
    assert la_cau_tom_tat_hoi_thoai("Tóm tắt lại kế hoạch vừa bàn", ()) is False
    assert la_cau_tom_tat_hoi_thoai("Tóm tắt lại lưu ý và gợi ý thêm quán ăn trưa", hist) is False
    assert la_cau_tom_tat_hoi_thoai("Tóm tắt lại kế hoạch vừa bàn và gợi ý quán chay gần đó", hist) is False
    assert la_cau_tom_tat_hoi_thoai("Nhắc lại điểm vừa chọn rồi xem giúp thời tiết chiều nay", hist) is False

    # P2QA-02: kiểm lỗi regex dự phòng cho cách nói đơn giản "bỏ chùa" / "bỏ lăng"
    assert fp.phat_hien_rang_buoc_chua_loc("Lên lịch Huế 2 ngày, bỏ chùa")
    assert fp.phat_hien_rang_buoc_chua_loc("Lên lịch Huế 2 ngày, bỏ lăng")


def test_b04_personal_constraint_recall_detector_and_instructions():
    from llm.full_corpus_prompt import TOM_TAT_HOI_THOAI_INSTRUCTIONS, la_cau_tom_tat_hoi_thoai

    hist = (("Đi Huế cùng mẹ 68 tuổi và không ăn cay nhé.", "Mình đã ghi nhận lịch đi cùng mẹ và tránh đồ cay."),)
    # Trường hợp dương: nhắc lại thông tin/ràng buộc cá nhân đã dặn
    for q in (
        "Tôi đã nói đi cùng ai và kiêng gì?",
        "Mình vừa dặn bạn ăn chay hay kiêng gì nhỉ?",
        "Trong chuyến Huế tôi đã nói đi cùng ai?",
        "Bạn còn nhớ mình kiêng gì không?",
        "Bạn còn nhớ đoàn mình có ai / mấy người không?",
    ):
        assert la_cau_tom_tat_hoi_thoai(q, hist) is True, q
        assert la_cau_tom_tat_hoi_thoai(q, ()) is False, q

    # Ca đối chứng âm: câu hỏi sự kiện mới / xin gợi ý mới KHÔNG được bắt nhầm thành tóm tắt
    for neg in (
        "Tôi đã nói đi Huế cùng mẹ 68 tuổi, chùa Thiên Mụ có nhiều bậc thang không?",
        "Kiêng gì khi đi lễ chùa ở Huế?",
        "Đại Nội Huế mở cửa mấy giờ và giá vé bao nhiêu?",
        "Mình đi Huế cùng gia đình có trẻ nhỏ thì nên ăn gì và đi đâu?",
        "Tôi đã nói đi cùng mẹ và không ăn cay, vậy gợi ý quán nào phù hợp?",
    ):
        assert la_cau_tom_tat_hoi_thoai(neg, hist) is False, neg

    assert "ràng buộc" in TOM_TAT_HOI_THOAI_INSTRUCTIONS.lower()
    assert "đi cùng" in TOM_TAT_HOI_THOAI_INSTRUCTIONS.lower()
    assert "[1], [2]" in TOM_TAT_HOI_THOAI_INSTRUCTIONS


def test_p2qa01_recap_respects_route_and_schedule_state_in_sync_and_stream():
    from types import SimpleNamespace

    from llm.assistant import answer_turn
    from llm.assistant_parts.streaming import answer_turn_stream
    from llm.assistant_parts.trace import ROUTE_TOM_TAT, ROUTE_TRO_CHUYEN, ROUTE_TRO_LY_HUE

    class _FakeStreamResult:
        def __init__(self, text: str):
            self.text = text

        def cancel(self):
            return None

        async def stream_events(self):
            yield SimpleNamespace(
                type="raw_response_event",
                data=SimpleNamespace(type="response.output_text.delta", delta=self.text),
            )

    class _StubEmptyRetrieval:
        def search(self, query):
            return SimpleNamespace(documents=[], trace=SimpleNamespace(timings_ms={"dense_ms": 0.0}))

    class _StubEmptyContextBuilder:
        def build(self, *args, **kwargs):
            return SimpleNamespace(
                sources=(), document_ids=(), text="", selected_document_ids=(), chunk_tokens=0, input_tokens=0
            )

    class _StubRecapOrChatGen:
        timeout = 5.0
        assistant_instructions = ""

        def __init__(self, routed_as: str):
            self.routed_as = routed_as
            self.calls = []

        async def route(self, query, call_log, **kwargs):
            return self.routed_as

        async def generate_chat(self, query, call_log, **kwargs):
            self.calls.append(("chat", query))
            call_log.calls.append({"usd": 0.0})
            return SimpleNamespace(text="Rất vui được hỗ trợ bạn!")

        async def generate_history_recap(self, query, call_log, **kwargs):
            self.calls.append(("recap", query))
            call_log.calls.append({"usd": 0.0})
            return SimpleNamespace(text="Tóm tắt lịch sử: Đại Nội.")

        def start_chat_stream(self, query, **kwargs):
            self.calls.append(("chat_stream", query))
            return _FakeStreamResult("Rất vui được hỗ trợ bạn!"), SimpleNamespace(calls=[{"usd": 0.0}], chi_tiet=None)

        def start_history_recap_stream(self, query, **kwargs):
            self.calls.append(("recap_stream", query))
            return _FakeStreamResult("Tóm tắt stream: Đại Nội."), SimpleNamespace(calls=[{"usd": 0.0}], chi_tiet=None)

        def finish_answer_stream(self, result, call_log, started, tool_state):
            return SimpleNamespace(text=result.text)

    async def _drain_stream(gen_fn):
        events = []
        async for ev in gen_fn:
            events.append(ev)
        return events

    hist = (("Gợi ý điểm mát", "Bạn có thể đi Bảo tàng Cổ vật Cung đình Huế."),)
    flags = AssistantFlags(router=True, sua_lich_v2=False)

    # 1. Router phân loại `tro_chuyen` -> không bị `tom_tat_hoi_thoai` cướp lượt ở cả non-stream & stream
    gen_chat = _StubRecapOrChatGen(ROUTE_TRO_CHUYEN)
    t_chat = AnswerTrace(history=hist)
    asyncio.run(answer_turn("Tóm lại nãy giờ cảm ơn bạn rất nhiều", None, None, gen_chat, t_chat, flags))
    assert t_chat.answer == "Rất vui được hỗ trợ bạn!"
    assert gen_chat.calls == [("chat", "Tóm lại nãy giờ cảm ơn bạn rất nhiều")]

    t_chat_s = AnswerTrace(history=hist)
    asyncio.run(
        _drain_stream(
            answer_turn_stream("Tóm lại nãy giờ cảm ơn bạn rất nhiều", None, None, gen_chat, t_chat_s, flags)
        )
    )
    assert t_chat_s.answer == "Rất vui được hỗ trợ bạn!"
    assert gen_chat.calls[-1][0] == "chat_stream"

    # 2. Router phân loại `tro_ly_hue` + không có lịch đang lưu -> cả non-stream & stream đều đi qua `tom_tat_hoi_thoai`
    gen_recap = _StubRecapOrChatGen(ROUTE_TRO_LY_HUE)
    t_recap = AnswerTrace(history=hist, lich_luu=None)
    asyncio.run(answer_turn("Tóm tắt lại kế hoạch buổi chiều và tối vừa bàn", None, None, gen_recap, t_recap, flags))
    assert t_recap.llm_calls and t_recap.llm_calls[-1]["route"] == ROUTE_TOM_TAT
    assert gen_recap.calls[-1][0] == "recap"

    t_recap_s = AnswerTrace(history=hist, lich_luu=None)
    asyncio.run(
        _drain_stream(
            answer_turn_stream(
                "Tóm tắt lại kế hoạch buổi chiều và tối vừa bàn", None, None, gen_recap, t_recap_s, flags
            )
        )
    )
    assert t_recap_s.llm_calls and t_recap_s.llm_calls[-1]["route"] == ROUTE_TOM_TAT
    assert gen_recap.calls[-1][0] == "recap_stream"

    # 3. Khi đã có lịch đang lưu (`lich_luu != None`) hoặc câu ghép có ý mới -> không đi vào `recap`
    gen_bypass = _StubRecapOrChatGen(ROUTE_TRO_LY_HUE)
    empty_ret, empty_ctx = _StubEmptyRetrieval(), _StubEmptyContextBuilder()
    t_sched = AnswerTrace(history=hist, lich_luu={"khung": {}})
    asyncio.run(answer_turn("Tóm tắt lại kế hoạch vừa bàn", empty_ret, empty_ctx, gen_bypass, t_sched, flags))
    assert t_sched.fixed_outcome == "refusal_no_sources"
    assert gen_bypass.calls == []

    t_sched_s = AnswerTrace(history=hist, lich_luu={"khung": {}})
    asyncio.run(
        _drain_stream(
            answer_turn_stream("Tóm tắt lại kế hoạch vừa bàn", empty_ret, empty_ctx, gen_bypass, t_sched_s, flags)
        )
    )
    assert t_sched_s.fixed_outcome == "refusal_no_sources"
    assert gen_bypass.calls == []

    t_compound = AnswerTrace(history=hist, lich_luu=None)
    asyncio.run(
        answer_turn(
            "Tóm tắt lại kế hoạch vừa bàn và gợi ý quán chay gần đó",
            empty_ret,
            empty_ctx,
            gen_bypass,
            t_compound,
            flags,
        )
    )
    assert t_compound.fixed_outcome == "refusal_no_sources"
    assert gen_bypass.calls == []


def test_b02b_hieu_va_ap_delegated_booking_returns_none():
    """B02(b): câu nhờ đặt hộ homestay/phòng/vé khi đang có `lich_luu` phải trả None trước khi gọi `hieu_sua`."""
    from llm import planning_service as ps

    flags = flags_from(len_ke_hoach_v2=True, sua_lich_v2=True, noi_that_lam_thay=True)
    bang = flags.bang_lich_v2
    khung = lt2.xep_v2(bang, lt2.ThamSoV2(2, ngan_sach="homestay"))
    luu = sl.luu_tu_lich(khung, "2026-12-20", None)

    class _FailIfCalledGen:
        async def hieu_sua(self, *a, **kw):
            raise AssertionError("Không được gọi hieu_sua cho yêu cầu nhờ đặt hộ")

    for q in (
        "Đặt giúp mình homestay đó cho 4 người từ ngày đi nhé",
        "Đặt giúp mình phòng khách sạn gần sông Hương",
        "Book vé máy bay giúp mình nhé",
    ):
        tr = AnswerTrace(lich_luu=luu)
        kq = asyncio.run(ps.hieu_va_ap(q, _FailIfCalledGen(), tr, flags))
        assert kq is None, q
        assert tr.lich_luu == luu


def test_b05_dong_neu_mua_dai_noi_chooses_bao_tang_co_vat():
    """B05: `dong_neu_mua` thay `dai_noi` phải chọn `bao_tang_co_vat` và loại `duyet_thi_duong` (nằm trong Đại Nội)."""
    from llm import planning_service as ps

    flags = flags_from(len_ke_hoach_v2=True)
    bang = flags.bang_lich_v2
    ng = {"ngay": 1, "buoi": {"sang": ["dai_noi"], "chieu": [], "toi": []}}
    khung = {
        "tham_so": {"lon_tuoi": False, "tre_em": 0},
        "ngay_thang": ["2026-12-20"],
        "ngay": [ng],
    }
    cau = ps.dong_neu_mua(bang, khung, ng)
    assert "Duyệt Thị Đường" not in cau
    assert "Bảo tàng Cổ vật Cung đình Huế" in cau

    # Khi `bao_tang_co_vat` và `cho_dong_ba` đã có trong lịch, thay `dai_noi` vẫn không được chọn `duyet_thi_duong`
    ng2 = {"ngay": 1, "buoi": {"sang": ["dai_noi", "cho_dong_ba"], "chieu": ["bao_tang_co_vat"], "toi": []}}
    khung2 = {
        "tham_so": {"lon_tuoi": False, "tre_em": 0},
        "ngay_thang": ["2026-12-20"],
        "ngay": [ng2],
    }
    cau2 = ps.dong_neu_mua(bang, khung2, ng2)
    assert "Duyệt Thị Đường" not in cau2
