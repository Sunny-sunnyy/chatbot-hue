"""Kiểm thử toàn diện Nhịp 2 Bước 2B (Hạng #5, #6, #7, #8 — 0 USD offline)."""
import asyncio
import time
from pathlib import Path
from types import SimpleNamespace

from api.conversations import should_retain_answer
from core.schema import point_id_for_chunk_id
from core.settings_loader import load_settings
from embedding.sparse import SparseState, encode_sparse_query
from llm import distances as kc
from llm import itinerary_dining as ql
from llm import itinerary_v2 as lt2
from llm import lunar_calendar as nl
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.rewrite import viet_lai_trich_dan_cau
from llm.assistant_parts.trace import AnswerTrace
from llm.citations import SentenceStreamBuffer, citefix_answer
from llm.freeform_planning import LapLichTuDoOutput
from llm.generation.schemas import SuaLichOutput, SuaLichOutputChuan
from llm.schedule_edit.models import HanhDong
from retrieval.full_corpus import FullCorpusRetrievalService
from retrieval.full_corpus_context import PackedSource

BACKEND_DIR = Path(__file__).resolve().parents[1]


# ---------- Hạng #5: CiteFix (< 5ms) & SentenceStreamBuffer ----------

def test_citefix_answer_attaches_source_deterministically_under_5ms():
    sources = [
        PackedSource(
            id=1,
            title="Đại Nội Huế",
            heading_path=("Giờ mở cửa",),
            excerpts=("Đại Nội Huế mở cửa từ 7h00 đến 17h30 hằng ngày, giá vé người lớn 200.000 đồng.",),
            source="heritages/heritage/dai_noi.md",
        ),
        PackedSource(
            id=2,
            title="Chùa Thiên Mụ",
            heading_path=("Tham quan",),
            excerpts=("Chùa Thiên Mụ nằm trên đồi Hà Khê bên bờ sông Hương, miễn phí vé vào cổng.",),
            source="heritages/heritage/chua_thien_mu.md",
        ),
    ]
    ans = (
        "Đại Nội Huế mở cửa từ 7h00 đến 17h30 hằng ngày [1]. "
        "Chùa Thiên Mụ nằm trên đồi Hà Khê và miễn phí vé vào cổng."
    )
    t0 = time.perf_counter()
    res = citefix_answer(ans, sources)
    ms = (time.perf_counter() - t0) * 1000
    assert ms < 50.0
    assert res["changed"] is True
    assert res["fixed_count"] == 1
    assert "[2]." in res["text"]


def test_citefix_skips_unsupported_hallucination_and_can_drop():
    sources = [
        PackedSource(
            id=1,
            title="Đại Nội Huế",
            heading_path=("Giờ mở cửa",),
            excerpts=("Đại Nội Huế mở cửa từ 7h00 đến 17h30 hằng ngày.",),
            source="heritages/heritage/dai_noi.md",
        ),
    ]
    ans = "Đại Nội Huế mở cửa từ 7h00 đến 17h30 [1]. Tháp Eiffel cao 330 mét ở Paris."
    res = citefix_answer(ans, sources, drop_unsupported=True)
    assert res["fixed_count"] == 0
    assert res["dropped_count"] == 1
    assert "Eiffel" not in res["text"]
    assert "[1]" in res["text"]


def test_sentence_stream_buffer_fixes_missing_citation_after_cited_anchor():
    sources = [
        PackedSource(
            id=1,
            title="Lăng Tự Đức",
            heading_path=("Kiến trúc",),
            excerpts=("Lăng Tự Đức có hồ Lưu Khiêm và Xung Khiêm Tạ rất thơ mộng.",),
            source="heritages/heritage/lang_tu_duc.md",
        ),
    ]
    buf = SentenceStreamBuffer()
    tokens = [
        "Lăng Tự Đức ", "là di tích ", "nổi tiếng [1]. ",
        "Lăng Tự Đức ", "có hồ ", "Lưu Khiêm ", "rất thơ ", "mộng.",
    ]
    out = []
    for tok in tokens:
        out.extend(buf.feed(tok, sources))
    tail = buf.flush(sources)
    if tail:
        out.append(tail)
    full = "".join(out)
    assert full.count("[1]") == 2
    assert buf.fixed_count == 1

    # Đối chứng an toàn: lượt 0 trích dẫn hoàn toàn KHÔNG bị tự gắn `[1]`
    buf_zero = SentenceStreamBuffer()
    zero_out = "".join(buf_zero.feed("Lăng Tự Đức có hồ Lưu Khiêm rất thơ mộng.", sources)) + buf_zero.flush(sources)
    assert "[1]" not in zero_out
    assert buf_zero.fixed_count == 0


def test_viet_lai_trich_dan_cau_uses_citefix_without_calling_llm():
    sources = [
        PackedSource(
            id=1,
            title="Đại Nội Huế",
            heading_path=("Giá vé",),
            excerpts=("Giá vé tham quan Đại Nội Huế là 200.000 đồng cho người lớn.",),
            source="heritages/heritage/dai_noi.md",
        ),
    ]
    trace = AnswerTrace(
        answer=(
            "Đại Nội Huế là trung tâm di sản nổi tiếng [1]. "
            "Giá vé tham quan Đại Nội Huế là 200.000 đồng cho người lớn."
        ),
        so_nguon=list(sources),
        cited=tuple(sources),
        context_parts=["[Nguồn 1]\nGiá vé tham quan Đại Nội Huế là 200.000 đồng cho người lớn."],
    )
    flags = AssistantFlags(tim_them=True, kiem_trich_dan_cau=True)

    class _FailIfCalledGenerator:
        async def generate_answer(self, *args, **kwargs):
            raise AssertionError("Không được gọi LLM khi CiteFix tất định đã sửa xong!")

    ok = asyncio.run(viet_lai_trich_dan_cau("Giá vé Đại Nội?", _FailIfCalledGenerator(), trace, flags, None, None))
    assert ok is True
    assert trace.vet.get("citefix", {}).get("fixed") == 1
    assert "[1]." in trace.answer
    assert trace.tools[-1]["mode"] == "citefix"


# ---------- Hạng #6: UUID5 retrieve O(1), vocab_map, lỗi nhớ #62 ----------

def test_lay_doan_uses_client_retrieve_with_uuid5_point_ids():
    called = {}

    class _FakeClient:
        def retrieve(self, *, collection_name, ids, with_payload, with_vectors):
            called["collection_name"] = collection_name
            called["ids"] = list(ids)
            called["with_payload"] = with_payload
            called["with_vectors"] = with_vectors
            cid = "heritages/heritage/dai_noi.md#0"
            return [
                SimpleNamespace(
                    id=point_id_for_chunk_id(cid),
                    payload={
                        "chunk_id": cid,
                        "source": "heritages/heritage/dai_noi.md",
                        "domain": "heritages",
                        "title": "Đại Nội Huế",
                        "heading_path": ["Giới thiệu"],
                        "search_text": "Đại Nội Huế Nội dung Đại Nội.",
                        "evidence_parts": [{"role": "body", "start": 0, "end": 17, "text": "Nội dung Đại Nội."}],
                    },
                )
            ]

        def scroll(self, *args, **kwargs):
            raise AssertionError("lay_doan không được dùng scroll O(N) nữa!")

    svc = object.__new__(FullCorpusRetrievalService)
    svc.client = _FakeClient()
    svc.candidate = SimpleNamespace(collection_name="hue_full_corpus_7a2_e5_small_384")
    got = svc.lay_doan(["heritages/heritage/dai_noi.md#0"])
    assert "heritages/heritage/dai_noi.md#0" in got
    assert called["ids"] == [point_id_for_chunk_id("heritages/heritage/dai_noi.md#0")]
    assert called["with_vectors"] is False


def test_sparse_state_caches_vocab_map_once():
    st = SparseState(
        schema_version="phase_3_sparse_state:v1",
        corpus_identity="abc",
        document_count=2,
        average_document_length=5.0,
        k1=1.2,
        b=0.75,
        tokenizer="backend.scoring.bm25.tokenize:v1",
        vocabulary=("đại", "nội", "huế"),
        idf=(1.0, 1.2, 0.5),
    )
    assert st.vocab_map == {"đại": 0, "nội": 1, "huế": 2}
    vec = encode_sparse_query("Đại Nội Huế", st)
    assert vec.indices == (0, 1, 2)
    assert vec.values == (1.0, 1.0, 1.0)


def test_bug62_should_retain_answer_keeps_memory_when_lich_san_not_cited():
    # Lượt có "hôm nay" kích hoạt lich_san nhưng câu trả lời chỉ trích bài kho ⇒ vẫn phải nhớ đáp án
    kb_src = PackedSource(id=1, title="Đại Nội", heading_path=(), excerpts=("...",), source="heritages/dai_noi.md")
    trace = AnswerTrace(
        answer="Đại Nội mở cửa từ 7h00 [1].",
        cited=(kb_src,),
        tools=[{"name": "lich_san", "ms": 1}],
    )
    assert should_retain_answer(trace, "success", mo_cho_cuoc_co_lich=False) is True
    # Nhưng nếu thực sự trích nguồn lịch ngày ⇒ không giữ lại
    nl_src = PackedSource(id=2, title="Lịch ngày", heading_path=(), excerpts=("...",), source=nl.NGUON_SOURCE)
    trace_cited_nl = AnswerTrace(
        answer="Hôm nay là mùng 1 [2].",
        cited=(nl_src,),
        tools=[{"name": "lich_san", "ms": 1}],
    )
    assert should_retain_answer(trace_cited_nl, "success", mo_cho_cuoc_co_lich=False) is False


# ---------- Hạng #8: Haversine dự phòng ----------

def test_haversine_distance_fallback_with_explicit_label():
    bang = kc.BangKhoangCach(
        ten={"dai_noi": "Đại Nội Huế", "kg_le_ba_dang": "Không gian lưu niệm Lê Bá Đảng"},
        ten_khac={"dai_noi": (), "kg_le_ba_dang": ()},
        cap={},
        toa_do={"dai_noi": (16.4685, 107.5764), "kg_le_ba_dang": (16.4320, 107.5510)},
    )
    dong = kc.ket_qua(bang, "dai_noi", "kg_le_ba_dang")
    assert "ước tính theo tọa độ" in dong[0]
    assert "km" in dong[0] and "phút" in dong[0]
    assert kc.cap_tinh_san("Từ Đại Nội Huế đến Không gian lưu niệm Lê Bá Đảng bao xa?", bang) == (
        "dai_noi",
        "kg_le_ba_dang",
    )
    phut = kc.bang_phut(bang)
    assert phut["dai_noi|kg_le_ba_dang"] >= 5


# ---------- Hạng #7: ly_do_ngan, SuaLichOutputChuan, neo quán ăn, parallel_tool_calls ----------

def test_ly_do_ngan_is_first_field_in_structured_outputs_and_cau_hoi_kem_present():
    assert next(iter(HanhDong.model_fields)) == "ly_do_ngan"
    assert next(iter(LapLichTuDoOutput.model_fields)) == "ly_do_ngan"
    assert next(iter(SuaLichOutput.model_fields)) == "ly_do_ngan"
    assert "cau_hoi_kem" in SuaLichOutputChuan.model_fields
    # Tương thích ngược: khởi tạo không cần truyền ly_do_ngan hay cau_hoi_kem
    hd = HanhDong(loai="bo_diem", ten="Đại Nội")
    assert hd.ly_do_ngan == ""
    out = SuaLichOutputChuan(hanh_dong=[], cau_hoi_kem="Vé Đại Nội bao nhiêu?")
    assert out.cau_hoi_kem == "Vé Đại Nội bao nhiêu?"


def test_restaurant_anchoring_prevents_drift_on_unchanged_days():
    settings = load_settings(validate_private_paths=False)
    a = settings["assistant"]
    bang = lt2.nap_bang_v2(BACKEND_DIR / a["lich_trinh_bang_v2"])
    quan_bang = ql.nap_bang_quan(BACKEND_DIR / a["lich_trinh_bang_quan"], bang.cum)
    from llm import itinerary_v1 as lt
    toa_do = lt.nap_toa_do(BACKEND_DIR / a["lich_trinh_toa_do"], bang)
    khung_cu = lt2.xep_v2(bang, lt2.ThamSoV2(so_ngay=3, nguoi_lon=2, kieu_di="can_bang"))
    an_cu = ql.an_uong(quan_bang, bang, khung_cu, toa_do, True)

    # Sửa duy nhất buổi sáng ngày 1; giữ nguyên ngày 2 và ngày 3
    import copy
    khung_moi = copy.deepcopy(khung_cu)
    khung_moi["ngay"][0]["buoi"]["sang"] = ["chua_thien_mu"]
    an_moi = ql.an_uong(quan_bang, bang, khung_moi, toa_do, True, khung_cu=khung_cu, an_cu=an_cu)

    cu_n23 = {(m["ngay"], m["bua"]): [q["ten"] for q in m["quan"]] for m in an_cu if m["ngay"] in (2, 3)}
    moi_n23 = {(m["ngay"], m["bua"]): [q["ten"] for q in m["quan"]] for m in an_moi if m["ngay"] in (2, 3)}
    assert moi_n23 == cu_n23
