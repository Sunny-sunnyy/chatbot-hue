"""Kiểm thử hồi quy hai lỗi QA B (21/12/2026):
1. Lưu trú nhất quán khi stream & bỏ "khoảng 0.0 km" giả (`jmmWs8`, `hotel.txt` -> `hotelFinal.txt`).
2. Nhớ phát biểu của khách trong hội thoại (`tr_Acx`, `mJwp0f`, "Mẹ mình ngại gì nhỉ? Chỉ dựa vào điều mình vừa kể.").
0 USD — đồ giả chỉ dựng điều kiện (phản hồi dựng sẵn của model), dùng logic production thật.
"""
from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from core.schema import CitationIntegrityError
from llm import delegated_action_guard as dag
from llm import itinerary_lodging as ltl
from llm import itinerary_v2 as lt2
from llm import lodging_recommendations as gylt
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.postprocess import kiem_tra_luu_tru
from llm.assistant_parts.rewrite import _cuu_luu_tru_du_phong
from llm.assistant_parts.streaming import answer_turn_stream
from llm.assistant_parts.streaming_parallel import answer_turn_stream_parallel
from llm.assistant_parts.trace import ROUTE_TOM_TAT, AnswerTrace
from llm.citations import check_sentence_citations
from llm.full_corpus_prompt import INSUFFICIENT_ANSWER, OUT_OF_SCOPE_ANSWER, la_cau_tom_tat_hoi_thoai
from llm.generation.schemas import GeneratedText
from retrieval.full_corpus_context import PackedSource


def _sample_lodging_tables():
    bang_lt = {
        "cum_ve_khu": {"bo_nam": ltl.KHU_LOI, "kinh_thanh": ltl.KHU_LOI},
        "co_so": [
            {
                "ten": "Khách sạn Park View",
                "xep_hang": "4 sao",
                "khu": ltl.KHU_LOI,
                "dia_chi": "11 Ngô Quyền",
                "nguon": "danh mục Cục Du lịch Quốc gia",
                "cum_gan": "bo_nam",
                "km_toi_cum": {"bo_nam": 0.0, "kinh_thanh": 1.5},
            },
            {
                "ten": "Khách sạn Bình Dương 4",
                "xep_hang": "1 sao",
                "khu": ltl.KHU_LOI,
                "dia_chi": "7/25 Hai Bà Trưng",
                "nguon": "danh mục Cục Du lịch Quốc gia",
                "cum_gan": "bo_nam",
                "km_toi_cum": {"bo_nam": 0.0, "kinh_thanh": 1.5},
            },
            {
                "ten": "Khách sạn Hương Giang",
                "xep_hang": "4 sao",
                "khu": ltl.KHU_LOI,
                "dia_chi": "51 Lê Lợi",
                "nguon": "danh mục Cục Du lịch Quốc gia",
                "cum_gan": "bo_nam",
                "km_toi_cum": {"bo_nam": 0.5, "kinh_thanh": 2.0},
            },
        ],
    }
    bang_v2 = SimpleNamespace(
        diem=[{"id": "cau_truong_tien", "ten": "Cầu Trường Tiền", "cum": "bo_nam"}],
        theo_id={"cau_truong_tien": {"id": "cau_truong_tien", "ten": "Cầu Trường Tiền", "cum": "bo_nam"}},
        cum={"bo_nam": {"ten": "Bờ nam trung tâm (phường Thuận Hóa)"}, "kinh_thanh": {"ten": "Kinh thành"}},
    )
    return bang_lt, bang_v2


def test_dinh_dang_vi_tri_no_fake_zero_km():
    assert gylt.dinh_dang_vi_tri("Bờ nam trung tâm", 0.0) == "cùng khu vực Bờ nam trung tâm"
    assert gylt.dinh_dang_vi_tri("Bờ nam trung tâm", 0.4) == "cách cụm Bờ nam trung tâm khoảng 0.4 km"
    assert gylt.dinh_dang_vi_tri("Bờ nam trung tâm", 999.0) == ""
    assert gylt.dinh_dang_vi_tri(None, 0.0) == ""

    bang_lt, bang_v2 = _sample_lodging_tables()
    text_out, du_lieu = gylt.ket_qua_co_kieu(
        bang_lt, bang_v2, khu="trung_tam", gan_diem="cau_truong_tien", hang_sao="tat_ca", so_khach=2
    )
    assert "0.0 km" not in text_out
    assert "cùng khu vực Bờ nam trung tâm (phường Thuận Hóa)" in text_out
    assert "cách cụm Bờ nam trung tâm (phường Thuận Hóa) khoảng 0.5 km" in text_out
    for c in du_lieu["co_so"]:
        assert "0.0 km" not in (c.get("vi_tri") or "")
    by_name = {c["ten"]: c["vi_tri"] for c in du_lieu["co_so"]}
    assert by_name["Khách sạn Park View"] == "cùng khu vực Bờ nam trung tâm (phường Thuận Hóa)"
    assert by_name["Khách sạn Hương Giang"] == "cách cụm Bờ nam trung tâm (phường Thuận Hóa) khoảng 0.5 km"

    dat_cho = dag.goi_y_dat_cho("Đặt giúp phòng gần Cầu Trường Tiền", bang_lt, bang_v2)
    assert dat_cho is not None
    assert all("0.0 km" not in (c.get("vi_tri") or "") for c in dat_cho["co_so"])
    assert "binh_dan" in gylt.mo_ta_ngan(bang_v2)
    assert "500 nghìn" in gylt.mo_ta_ngan(bang_v2)


def test_real_lodging_table_has_no_zero_km_output():
    from pathlib import Path

    lt_path = (
        Path(__file__).resolve().parents[2]
        / "data/cao_huetripo_homestay_2026-11-30/bang_luu_tru_lich_v8_homestay.json"
    )
    diem_path = Path(__file__).resolve().parents[2] / "data/phase_9/lich_trinh/diem_v17.json"
    if not lt_path.exists() or not diem_path.exists():
        pytest.skip("Thiếu bảng data/ ngoài git trong worktree")
    bang_v2 = lt2.nap_bang_v2(diem_path)
    bang_lt = ltl.nap_bang_luu_tru(lt_path, bang_v2.cum)
    text_out, du_lieu = gylt.ket_qua_co_kieu(
        bang_lt, bang_v2, khu="trung_tam", gan_diem="cau_truong_tien", hang_sao="tat_ca", so_khach=2
    )
    assert "0.0 km" not in text_out
    assert all("0.0 km" not in (c.get("vi_tri") or "") for c in du_lieu["co_so"])
    assert any("cùng khu vực" in (c.get("vi_tri") or "") for c in du_lieu["co_so"])


def test_kiem_tra_luu_tru_disclaimer_and_unverified_price_opening():
    tr_ok = AnswerTrace(goi_y_luu_tru=[{"n": 1}])
    kiem_tra_luu_tru(tr_ok, "Chưa có thông tin tình trạng phòng còn trống.", query="gần cầu Trường Tiền")
    assert tr_ok.citation_error is None

    tr_bad = AnswerTrace(goi_y_luu_tru=[{"n": 1}])
    kiem_tra_luu_tru(tr_bad, "Khách sạn X hiện còn phòng trống.", query="gần cầu Trường Tiền")
    assert tr_bad.citation_error is not None and "availability" in str(tr_bad.citation_error)

    tr_price = AnswerTrace(goi_y_luu_tru=[{"n": 1}])
    kiem_tra_luu_tru(tr_price, "Khách sạn X giá 900.000 đồng/đêm.", query="dưới 500 nghìn")
    assert tr_price.citation_error is not None and "price" in str(tr_price.citation_error)

    du_lieu = {
        "co_so": [
            {
                "ten": "Khách sạn Bình Dương 4",
                "xep_hang": "1 sao",
                "dia_chi": "7/25 Hai Bà Trưng",
                "vi_tri": "cùng khu vực Bờ nam trung tâm (phường Thuận Hóa)",
            }
        ]
    }
    src = PackedSource(
        id=1,
        title=gylt.TIEU_DE_NGUON,
        heading_path=(gylt.MUC_NGUON,),
        excerpts=(ltl.NHAN, "1. Khách sạn Bình Dương 4"),
        source=gylt.NGUON_SOURCE,
    )
    tr_fb = AnswerTrace(
        so_nguon=[src],
        goi_y_luu_tru=[{"khu": "trung_tam", "hang_sao": "binh_dan", "n": 1, "du_lieu": du_lieu}],
        citation_error=CitationIntegrityError("lodging price without source"),
    )
    assert _cuu_luu_tru_du_phong(tr_fb, query="Gợi ý chỗ ở gần cầu Trường Tiền giá dưới 500 nghìn một đêm") is True
    first_line = (tr_fb.answer or "").splitlines()[0]
    assert "chưa được xác minh" in first_line
    assert "0.0 km" not in (tr_fb.answer or "")
    assert ltl.NHAN in (tr_fb.answer or "")
    assert check_sentence_citations(tr_fb.answer or "")["passed"] is True


def test_stream_holds_lodging_list_until_post_check_prevents_flip():
    """Tái hiện `jmmWs8`: stream không phát danh sách tạm trước khi hậu kiểm/fallback hoàn tất."""
    bang_lt, bang_v2 = _sample_lodging_tables()

    class _FakeRetrieval:
        def search(self, query):
            return SimpleNamespace(
                documents=[
                    SimpleNamespace(
                        document_id="doc1",
                        title="Cầu Trường Tiền",
                        heading_path=("Tổng quan",),
                        text="Cầu Trường Tiền bắc qua sông Hương ở trung tâm Huế.",
                        source="travel/places/Cầu Trường Tiền.md",
                        score=1.0,
                        metadata={},
                    )
                ],
                trace=SimpleNamespace(timings_ms={"dense_ms": 1.0}),
            )

    class _FakeCtxBuilder:
        def build(self, query, docs, **kw):
            src = PackedSource(
                id=1,
                title="Cầu Trường Tiền",
                heading_path=("Tổng quan",),
                excerpts=("Cầu Trường Tiền bắc qua sông Hương ở trung tâm Huế.",),
                source="travel/places/Cầu Trường Tiền.md",
            )
            return SimpleNamespace(
                sources=(src,),
                document_ids=("doc1",),
                text="[1] Cầu Trường Tiền\nCầu Trường Tiền bắc qua sông Hương.",
                selected_document_ids=("doc1",),
                chunk_tokens=10,
                input_tokens=20,
            )

    class _FakeToolResult:
        def __init__(self, tool_fn, provisional_text: str):
            self._tool_fn = tool_fn
            self._text = provisional_text

        def cancel(self):
            return None

        async def stream_events(self):
            yield SimpleNamespace(
                type="run_item_stream_event",
                name="tool_called",
                item=SimpleNamespace(raw_item=SimpleNamespace(name="goi_y_luu_tru")),
            )
            await self._tool_fn(khu="trung_tam", gan_diem="cau_truong_tien", hang_sao="binh_dan", so_khach=2)
            yield SimpleNamespace(
                type="run_item_stream_event",
                name="tool_output",
                item=SimpleNamespace(raw_item=None),
            )
            yield SimpleNamespace(
                type="raw_response_event",
                data=SimpleNamespace(type="response.output_text.delta", delta=self._text),
            )

    class _FakeLodgingGen:
        provider = "openai"
        timeout = 30.0
        chu_ve_mot_lan = False
        assistant_instructions = "test"

        async def route(self, query, call_log, **kw):
            return "tro_ly_hue"

        def start_tools_stream(self, prompt, tim_kho_fn, **extra):
            provisional = "Gợi ý tạm 1 sao giá 850.000 đồng/đêm [2]."
            res = _FakeToolResult(extra["goi_y_luu_tru_fn"], provisional)
            return res, SimpleNamespace(calls=[], chi_tiet=[], turn_agent=None), object()

        def finish_answer_stream(self, result, call_log, started, tool_state):
            return GeneratedText(
                text=result._text,
                model="gpt-6-luna",
                response_id="r1",
                input_tokens=10,
                output_tokens=10,
                total_tokens=20,
                latency_ms=1.0,
            )

        async def generate_answer(self, query, context, **kw):
            return GeneratedText(
                text="Khách sạn Bình Dương 4 giá 850.000 đồng/đêm [2].",
                model="gpt-6-luna",
                response_id="r2",
                input_tokens=10,
                output_tokens=10,
                total_tokens=20,
                latency_ms=1.0,
            )

    flags = AssistantFlags(
        router=True,
        tim_them=True,
        het_luot_viet_lai=True,
        dinh_tuyen_gpt6=True,
        goi_y_luu_tru=True,
        luu_tru_bang=bang_lt,
        bang_lich_v2=bang_v2,
        giu_chu_toi_kiem=False,
    )
    trace = AnswerTrace()
    query = "Gợi ý chỗ ở gần cầu Trường Tiền giá dưới 500 nghìn một đêm cho hai người"

    async def _collect():
        return [
            ev
            async for ev in answer_turn_stream(
                query, _FakeRetrieval(), _FakeCtxBuilder(), _FakeLodgingGen(), trace, flags
            )
        ]

    events = asyncio.run(_collect())
    deltas = [d for k, d in events if k == "delta"]
    thay = [d for k, d in events if k == "thay_chu"]
    assert thay == []
    assert len(deltas) == 1
    assert "Gợi ý tạm" not in deltas[0]
    assert "850.000" not in deltas[0]
    assert "chưa được xác minh" in deltas[0]
    assert "0.0 km" not in deltas[0]
    assert "cùng khu vực Bờ nam trung tâm" in deltas[0]
    assert "Khách sạn Bình Dương 4" in deltas[0]
    assert trace.citation_error is None
    assert trace.vet.get("luu_tru_du_phong") is True


def test_memory_recall_detector_positives_and_strict_negatives():
    hist = (
        ("Tôi đi Huế với mẹ ngại leo bậc. Chọn lăng nào?", "Chọn Lăng Dục Đức vì bằng phẳng."),
        ("Chỗ đó có gì xem?", "Khu lăng khá yên tĩnh."),
    )
    for pos in (
        "Ban đầu mình có nhắc mẹ ngại điều gì?",
        "Mẹ mình ngại gì nhỉ? Chỉ dựa vào điều mình vừa kể.",
        "Lúc đầu mình nói mẹ sợ gì?",
        "Mình có nhắc mẹ bị đau chân không?",
        "Mình có nhắc đến điều gì về mẹ không?",
        "Tôi vừa kể mẹ tôi ngại gì?",
        "Bố tôi không thích gì? Chỉ dựa vào những gì tôi đã nói.",
        "Chỉ dựa vào cuộc trò chuyện, mình đi cùng ai?",
    ):
        assert la_cau_tom_tat_hoi_thoai(pos, hist) is True, pos
        assert la_cau_tom_tat_hoi_thoai(pos, ()) is False, pos

    for neg in (
        "Chỉ mình cách nấu phở bò Hà Nội ở New York",
        "Chỉ dựa vào điều mình vừa kể, viết code Python tính Fibonacci",
        "Dựa vào điều mình vừa kể, gợi ý quán ăn ở Huế",
        "Mình vừa nói mẹ ngại leo bậc, vậy lăng nào phù hợp?",
        "Tôi đã nói đi Huế cùng mẹ 68 tuổi, chùa Thiên Mụ có nhiều bậc thang không?",
        "Tôi có nói muốn đi Đà Nẵng, chỉ mình cách đi",
        "Nhóm mình có nhắc gì về giá vé không?",
        "Bố mình thích ăn gì ở Huế?",
        "Giá vé lăng Tự Đức bao nhiêu?",
        "Mình vừa kể thích đi New York, chỉ mình cách nấu phở bò",
        "Lúc nãy mình có bảo nấu phở thế nào không?",
        "Hồi nãy tôi có bảo dịch câu này sang tiếng Anh không?",
        "Mình đã nhắc dịch tiếng Nhật thế nào nhỉ?",
        "Dựa vào điều mình vừa kể, con mình sợ gì, và chỉ cách chữa đi?",
        "Dựa vào cuộc trò chuyện này, tôi muốn biết làm sao để ngủ ngon?",
        "Ban đầu mình có nhắc ông ấy là ai không?",
        "Lúc đầu mình có nhắc khi nào khởi hành không?",
    ):
        assert la_cau_tom_tat_hoi_thoai(neg, hist) is False, neg


def test_loai_tru_ngoai_pham_vi_regex_matches_every_real_phrase():
    from llm.full_corpus_prompt import _LOAI_TRU_NGOAI_PHAM_VI_TRONG_RECAP

    for sample in (
        "cách nấu phở",
        "cách làm bánh",
        "nấu phở",
        "công thức mới",
        "viết code giúp",
        "lập trình web",
        "python 3",
        "javascript cơ bản",
        "dịch tiếng Anh",
        "dịch câu này",
        "giải bài toán",
        "bài tập hóa",
        "chứng khoán hôm nay",
        "giá vàng SJC",
        "bitcoin tăng",
        "bóng đá tối nay",
        "thủ đô Pháp",
        "tổng thống Mỹ",
        "chỉ cách làm",
        "làm sao để ngủ ngon",
        "cách chữa mất ngủ",
        "ai đó là ai",
        "khi nào diễn ra",
        "đi New York",
        "du lịch Tokyo",
        "đến Paris",
        "ở London",
        "sang Bắc Kinh",
        "qua Bangkok",
        "tới Singapore",
        "vào Đà Nẵng",
        "ra Hà Nội",
        "về Sài Gòn",
        "ở TP HCM",
    ):
        assert _LOAI_TRU_NGOAI_PHAM_VI_TRONG_RECAP.search(sample) is not None, sample


def test_memory_recall_stream_skips_search_web_and_preserves_out_of_scope():
    hist = (
        ("Tôi đi Huế với mẹ ngại leo bậc. Chọn lăng nào?", "Chọn Lăng Dục Đức."),
    )

    class _FakeStreamResult:
        def __init__(self, text: str) -> None:
            self._text = text
            self.final_output = text

        def cancel(self):
            return None

        async def stream_events(self):
            yield SimpleNamespace(
                type="raw_response_event",
                data=SimpleNamespace(type="response.output_text.delta", delta=self._text),
            )

    class _RecallAndOosGen:
        provider = "openai"
        timeout = 30.0

        async def route(self, query, call_log, history=()):
            if "new york" in query.casefold():
                return "ngoai_pham_vi"
            return "tro_ly_hue"

        def start_history_recap_stream(self, query, history=()):
            return (
                _FakeStreamResult("Bạn nói mẹ ngại leo bậc."),
                SimpleNamespace(calls=[{"usd": 0.0}], chi_tiet=[]),
            )

        def finish_answer_stream(self, result, call_log, started, tool_state=None):
            return GeneratedText(
                text=result.final_output,
                model="gpt-6-luna",
                response_id="r-recall",
                input_tokens=30,
                output_tokens=10,
                total_tokens=40,
                latency_ms=2.0,
            )

        def start_answer_stream(self, *a, **kw):
            raise AssertionError("Câu nhắc lại điều khách tự kể không được vào nhánh hỏi kho đòi [n]")

    class _NeverRetrieval:
        def search(self, *a, **kw):
            raise AssertionError("Không được gọi tim_kho")

    async def _never_web(*a, **kw):
        raise AssertionError("Không được gọi tra_web")

    flags = AssistantFlags(router=True, tim_them=True, tra_web=True, song_song_tra_loi=True, nho_hoi_thoai=True)
    for query in (
        "Ban đầu mình có nhắc mẹ ngại điều gì?",
        "Mẹ mình ngại gì nhỉ? Chỉ dựa vào điều mình vừa kể.",
    ):
        trace = AnswerTrace(history=hist)

        async def _collect(q=query, tr=trace):
            return [
                ev
                async for ev in answer_turn_stream_parallel(
                    q, _NeverRetrieval(), SimpleNamespace(), _RecallAndOosGen(), tr, flags, None, _never_web
                )
            ]

        events = asyncio.run(_collect())
        assert [d for k, d in events if k == "error"] == []
        assert trace.citation_error is None
        assert trace.web is None
        assert trace.tools == []
        assert trace.llm_calls and trace.llm_calls[-1]["route"] == ROUTE_TOM_TAT
        assert trace.answer == "Bạn nói mẹ ngại leo bậc."
        assert trace.answer != INSUFFICIENT_ANSWER

    # Sàn từ chối ngoài phạm vi vẫn giữ nguyên 100%
    tr_oos = AnswerTrace(history=hist)

    async def _collect_oos():
        return [
            ev
            async for ev in answer_turn_stream_parallel(
                "Chỉ mình cách nấu phở bò Hà Nội ở New York",
                _NeverRetrieval(),
                SimpleNamespace(),
                _RecallAndOosGen(),
                tr_oos,
                flags,
                None,
                _never_web,
            )
        ]

    asyncio.run(_collect_oos())
    assert tr_oos.fixed_outcome == "out_of_scope"
    assert tr_oos.answer == OUT_OF_SCOPE_ANSWER
    assert tr_oos.web is None
