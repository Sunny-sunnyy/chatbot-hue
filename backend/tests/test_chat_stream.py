"""Logic thuần của route stream (spec streaming §7 "Logic thuần phía server") — chữ / mảnh có sẵn, không gọi model, không stub model.

Bảo vệ: (1) bóc chữ từ JSON `{"answer": "…"}` đang stream đúng cả khi mảnh cắt giữa thoát JSON; (2) `[Nguồn n]` chỉ chuẩn hóa khi `]`
đã tới, chữ đã gửi không bao giờ phải sửa, ghép lại = chữ cuối đã chuẩn hóa (C5); (3) thứ tự `status … delta … sources | error … done`,
`seq` tăng; (4) định dạng SSE. Đây không phải bằng chứng cho provider / mạng (đường thật ở report S2).
"""
import asyncio
import json
import random
import time

import pytest

from api.routes.chat import STREAM_METRIC_FIELDS, StreamEvents, sse_event, stream_answer_events as _answer_events
from core.schema import GenerationError
from llm.answer_stream import AnswerTextStream, decode_partial_string, displayable_prefix
from llm.citations import normalize_citations
from llm.full_corpus_prompt import EMERGENCY_ANSWER, INSUFFICIENT_ANSWER, OUT_OF_SCOPE_ANSWER
from llm.assistant import AnswerTrace, check_citations
from retrieval.full_corpus_context import PackedContext, PackedSource


def feed_all(pieces: list[str]) -> tuple[list[str], AnswerTextStream]:
    extractor = AnswerTextStream()
    return [extractor.feed(piece) for piece in pieces], extractor


def parse_sse(chunks: list[bytes]) -> list[tuple[str, object]]:
    events = []
    for chunk in chunks:
        text = chunk.decode("utf-8")
        assert text.endswith("\n\n")
        lines = text.strip("\n").split("\n")
        name = next(line[len("event: "):] for line in lines if line.startswith("event: "))
        data = "\n".join(line[len("data: "):] for line in lines if line.startswith("data: "))
        events.append((name, json.loads(data)))
    return events


# ---------- Bóc chữ JSON từng phần ----------

def test_no_text_until_json_prefix_is_complete():
    outputs, extractor = feed_all(['{"', 'answer', '":"', "Vé", " vào"])
    assert outputs == ["", "", "", "Vé", " vào"]
    assert extractor.shown == "Vé vào"


def test_unicode_escape_cut_between_pieces_is_decoded_once_complete():
    escaped = INSUFFICIENT_ANSWER.encode("ascii", "backslashreplace").decode().replace("\\x", "\\u00")
    cut = escaped.index("\\u") + 3  # cắt giữa "\uXXXX"
    outputs, extractor = feed_all(['{"answer":"' + escaped[:cut], escaped[cut:], '"}'])
    assert "\\" not in "".join(outputs)
    assert "".join(outputs) == INSUFFICIENT_ANSWER


def test_escaped_quote_and_newline_split_across_pieces():
    outputs, _ = feed_all(['{"answer":"Tên \\', '"Huế\\', '" mở cửa\\', 'n- Ý', '"}'])
    assert "".join(outputs) == 'Tên "Huế" mở cửa\n- Ý'


def test_emoji_escaped_as_surrogate_pair_cut_between_halves_is_held_then_sent_whole():
    # Review S2 m-1 (A 01/11): provider thoát ASCII ⇒ "😀" = "\\ud83d\\ude00"; mảnh cắt giữa hai nửa không được phát nửa đầu đứng lẻ
    # (sse_event sẽ ném UnicodeEncodeError ⇒ luồng lỗi).
    raw = json.dumps({"answer": "BMP 😀 rồi [1]."})
    cut = raw.index("\\ude")
    outputs, _ = feed_all([raw[:cut], raw[cut:]])
    assert outputs[0] == "BMP " and "".join(outputs) == "BMP 😀 rồi [1]."
    for text in outputs:
        sse_event("delta", {"seq": 1, "text": text})  # mã hóa UTF-8 được


def test_decode_partial_string_reports_closed_string():
    assert decode_partial_string('Ch\\u00f9a"}') == ("Chùa", True)
    assert decode_partial_string("Ch\\u00f") == ("Ch", False)


def test_nguon_citation_is_held_until_closing_bracket_then_normalized():
    outputs, _ = feed_all(['{"answer":"Mở 7 giờ [Ngu', 'ồn 2', "] và", ' [1].', '"}'])
    assert outputs == ["Mở 7 giờ ", "", "[2] và", " [1].", ""]


def test_bracket_that_cannot_become_citation_is_shown_immediately():
    assert displayable_prefix("Giá [Ngày lễ", closed=False) == "Giá [Ngày lễ"
    assert displayable_prefix("Giá [x", closed=False) == "Giá [x"
    assert displayable_prefix("Giá [ 12 ", closed=False) == "Giá "
    assert displayable_prefix("Giá [nguồn", closed=False) == "Giá "
    assert displayable_prefix("Giá [1", closed=True) == "Giá [1"  # chuỗi đã đóng ⇒ hiện hết


def test_random_cuts_always_join_to_normalized_final_answer():
    answer = 'Chùa "Thiên Mụ" mở cửa 7:00 [Nguồn 1], vé 1.000 đồng [ nguồn 12 ].\nXem thêm [3] và [Ngày hội].'
    raw = json.dumps({"answer": answer})  # ensure_ascii mặc định ⇒ có \uXXXX như provider có thể gửi
    rng = random.Random(20261101)
    for _ in range(300):
        cuts = sorted(rng.sample(range(1, len(raw)), rng.randint(1, 25)))
        pieces = [raw[a:b] for a, b in zip([0, *cuts], [*cuts, len(raw)])]
        outputs, _ = feed_all(pieces)
        assert "".join(outputs) == normalize_citations(answer)


# ---------- Chuỗi sự kiện ----------

def packed_two_sources() -> PackedContext:
    sources = tuple(PackedSource(id=i, title=f"Nguồn thử {i}", heading_path=("Mục",), excerpts=(f"đoạn {i}",)) for i in (1, 2))
    return PackedContext(text="", sources=sources, input_tokens=0)


def stream_with_text(answer: str, first_block: str = "") -> tuple[StreamEvents, list[bytes], AnswerTrace]:
    """Đi như `_answer_events`: status ⇒ các delta bóc từ JSON ⇒ kiểm citation chữ cuối ⇒ sự kiện kết.
    `first_block`: chữ của một khối chữ model phát TRƯỚC khối trả lời cuối trong cùng một lần trả lời (vòng đọc của lõi đưa mọi mảnh
    chữ vào một bộ bóc); chữ cuối (`trace.answer`) vẫn là của khối cuối, như `final_output`."""
    metrics = dict.fromkeys(STREAM_METRIC_FIELDS)
    stream = StreamEvents(metrics, time.perf_counter())
    packed = packed_two_sources()
    trace = AnswerTrace(packed=packed, so_nguon=list(packed.sources), answer=answer)  # như `tim_kho` ghi sổ nguồn
    chunks = [stream.status({"stage": "searched", "n_sources": 2}), stream.status({"stage": "generating"})]
    extractor = AnswerTextStream()
    raw = first_block + json.dumps({"answer": answer}, ensure_ascii=False)
    for start in range(0, len(raw), 7):
        text = extractor.feed(raw[start:start + 7])
        if text:
            chunks.append(stream.delta(text))
    check_citations(trace)
    chunks += stream.finish(trace)
    return stream, chunks, trace


def test_success_order_seq_and_only_cited_sources():
    stream, chunks, _ = stream_with_text("Mở cửa từ 7 giờ [Nguồn 2].")
    events = parse_sse(chunks)
    names = [name for name, _ in events]
    assert names[:2] == ["status", "status"] and names[-2:] == ["sources", "done"]
    assert set(names[2:-2]) == {"delta"}
    seqs = [data["seq"] for name, data in events if name == "delta"]
    assert seqs == list(range(1, len(seqs) + 1))
    assert "".join(data["text"] for name, data in events if name == "delta") == "Mở cửa từ 7 giờ [2]."
    assert [source["id"] for source in events[-2][1]] == [2]
    assert events[-1][1] == {"outcome": "success"}
    assert stream.metrics["delta_matches_final"] is True and stream.metrics["refusal"] is False
    assert isinstance(stream.metrics["first_event_ms"], float) and isinstance(stream.metrics["first_text_ms"], float)


def test_answer_still_reaches_user_when_an_earlier_text_block_hid_every_piece():
    # 19/11: model phát 2–3 khối chữ trong MỘT lần trả lời; khối đầu không phải `{"answer":"…"}` (hoặc là answer rỗng) ⇒ bộ bóc không ra mảnh
    # nào dù chữ cuối hợp lệ ⇒ lượt "success" mà người dùng không thấy chữ. Lưới cuối: chưa phát mảnh nào ⇒ phát cả câu trước `sources`.
    for first_block in ("Để mình tìm thêm.", '{"answer":""}'):
        stream, chunks, _ = stream_with_text("Mở cửa từ 7 giờ [Nguồn 2].", first_block)
        events = parse_sse(chunks)
        names = [name for name, _ in events]
        assert names == ["status", "status", "delta", "sources", "done"], first_block
        assert events[2][1] == {"seq": 1, "text": "Mở cửa từ 7 giờ [2]."}
        assert stream.metrics["delta_matches_final"] is True and isinstance(stream.metrics["first_text_ms"], float)
    stream, chunks, _ = stream_with_text(INSUFFICIENT_ANSWER, '{"answer":""}')  # câu từ chối của model cũng phải hiện
    events = parse_sse(chunks)
    assert [name for name, _ in events] == ["status", "status", "delta", "sources", "done"]
    assert events[2][1]["text"] == INSUFFICIENT_ANSWER and stream.metrics["refusal"] is True


def test_tail_of_final_answer_is_sent_when_the_shown_text_is_only_its_beginning():
    # Soát khác hãng 20/11: khối đầu là một answer NGẮN đã đóng, chữ cuối dài hơn (câu thêm có thể là cảnh báo của nguồn) ⇒ trước đây người dùng chỉ
    # thấy câu đầu mà lượt vẫn "success". Chữ đã phát là tiền tố của chữ cuối ⇒ phát nốt phần đuôi, trước `sources`.
    dau, cuoi = "Bến có chuyến buổi sáng [2].", "Bến có chuyến buổi sáng [Nguồn 2]. Bến tạm ngừng khi nước sông dâng [Nguồn 2]."
    stream, chunks, _ = stream_with_text(cuoi, json.dumps({"answer": dau}, ensure_ascii=False))
    events = parse_sse(chunks)
    assert "".join(data["text"] for name, data in events if name == "delta") == "Bến có chuyến buổi sáng [2]. Bến tạm ngừng khi nước sông dâng [2]."
    assert [name for name, _ in events][-3:] == ["delta", "sources", "done"] and stream.metrics["delta_matches_final"] is True
    seqs = [data["seq"] for name, data in events if name == "delta"]
    assert seqs == list(range(1, len(seqs) + 1))
    assert stream.metrics["thay_chu"] is None  # đường thường: không có sự kiện thay chữ
    # chữ đã phát KHÔNG phải tiền tố của chữ cuối (21/11/2026: code gỡ một câu sau khi kiểm) ⇒ không ghép hai bản khác nhau: MỘT sự kiện `thay_chu`
    # mang cả chữ cuối, đứng trước `sources`; không phát thêm `delta`; cờ `thay_chu` ghi để đếm
    stream, chunks, _ = stream_with_text("Bến tạm ngừng khi nước sông dâng [Nguồn 2].", json.dumps({"answer": dau}, ensure_ascii=False))
    events = parse_sse(chunks)
    assert "".join(data["text"] for name, data in events if name == "delta") == dau
    assert [(name, data) for name, data in events if name == "thay_chu"] == [("thay_chu", {"text": "Bến tạm ngừng khi nước sông dâng [2]."})]
    assert [name for name, _ in events][-3:] == ["thay_chu", "sources", "done"]
    assert stream.metrics["outcome"] == "success" and stream.metrics["thay_chu"] is True and stream.metrics["delta_matches_final"] is True


def test_whitespace_only_first_block_does_not_leave_the_answer_empty():
    # Soát đợt sửa 20/11: khối đầu của model chỉ là khoảng trắng ⇒ trước đây coi như "đã phát" nên không bù, người dùng thấy ô trả lời trống mà lượt "success".
    stream, chunks, _ = stream_with_text("Mở cửa từ 7 giờ [Nguồn 2].", json.dumps({"answer": " "}))
    events = parse_sse(chunks)
    assert "".join(data["text"] for name, data in events if name == "delta").strip() == "Mở cửa từ 7 giờ [2]."
    assert [name for name, _ in events][-3:] == ["delta", "sources", "done"] and stream.metrics["outcome"] == "success"


def test_hidden_answer_that_fails_citation_check_is_not_sent():
    stream, chunks, _ = stream_with_text("Mở cửa từ 7 giờ.", "Để mình tìm thêm.")  # chữ cuối thiếu trích dẫn ⇒ vẫn rút, không phát bù
    events = parse_sse(chunks)
    assert [name for name, _ in events] == ["status", "status", "error", "done"]
    assert events[2][1]["after_text"] is False and stream.metrics["outcome"] == "retracted"


def test_final_answer_without_citation_is_retracted_without_sources():
    stream, chunks, trace = stream_with_text("Mở cửa từ 7 giờ.")
    events = parse_sse(chunks)
    assert trace.citation_error is not None
    assert [name for name, _ in events][-2:] == ["error", "done"]
    assert "sources" not in [name for name, _ in events]
    assert events[-2][1]["code"] == "citation_integrity_error" and events[-2][1]["after_text"] is True
    assert stream.metrics["outcome"] == "retracted"


def test_unknown_citation_number_is_retracted():
    _, chunks, _ = stream_with_text("Mở cửa từ 7 giờ [9].")
    assert parse_sse(chunks)[-2][1]["code"] == "citation_integrity_error"


def test_luot_bao_bi_rut_lai_van_giu_cau_112_trong_loi_bao():
    """Soát khác hãng 18/11: lượt bão / lũ có chữ model bị rút lại vì lỗi trích dẫn ⇒ giao diện xoá hết chữ, kể cả câu chỉ bản tin chính thức + 112 do
    code nối. Lời báo lỗi phải mang câu đó (giao diện hiện nguyên `message`); lượt thường bị rút lại thì lời báo như cũ."""
    from llm import weather_forecast as tt
    from core.schema import CitationIntegrityError

    def loi_bao(noi):
        answer = "Có thể ngập ở vùng trũng [999]." + (f"\n\n{noi}" if noi else "")
        trace = AnswerTrace(answer=answer, cited=(), thoi_tiet_noi=noi, citation_error=CitationIntegrityError("unknown citation"))
        events = parse_sse(StreamEvents(dict.fromkeys(STREAM_METRIC_FIELDS), time.perf_counter()).finish(trace))
        assert events[0][0] == "error" and events[0][1]["code"] == "citation_integrity_error"
        return events[0][1]["message"]

    assert "112" in loi_bao(tt.CAU_BAO_LU) and tt.CAU_BAO_LU in loi_bao(tt.CAU_BAO_LU)
    assert loi_bao(None) == "Câu trả lời không đáp ứng yêu cầu trích dẫn."
    assert "112" not in loi_bao(tt.CAU_NGOAI_7_NGAY)  # phần nối khác (câu "ngoài 7 ngày") không kéo theo câu bão


def test_model_refusal_streams_with_empty_sources():
    stream, chunks, _ = stream_with_text(INSUFFICIENT_ANSWER)
    events = parse_sse(chunks)
    assert events[-2] == ("sources", []) and stream.metrics["refusal"] is True and stream.metrics["outcome"] == "success"


def test_refusal_without_model_still_goes_through_stream():
    """B1: lõi phát chữ từ chối thành một `delta`; route kết bằng `sources` rỗng + `done` mang outcome của câu cố định."""
    metrics = dict.fromkeys(STREAM_METRIC_FIELDS)
    stream = StreamEvents(metrics, time.perf_counter())
    trace = AnswerTrace(answer=INSUFFICIENT_ANSWER, cited=(), fixed_outcome="refusal_no_sources")
    events = parse_sse([stream.delta(trace.answer), *stream.fixed(trace)])
    assert events == [("delta", {"seq": 1, "text": INSUFFICIENT_ANSWER}), ("sources", []), ("done", {"outcome": "refusal_no_sources", "tu_choi_kho": True})]
    assert metrics["refusal"] is True and metrics["delta_matches_final"] is True


def test_luot_bao_cham_tran_van_la_tu_choi_trong_so_do():
    """Lượt bão / lũ chạm trần lượt: code nối câu chỉ bản tin chính thức + 112 SAU câu từ chối (sửa tích hợp 18/11) ⇒ cờ `refusal` của sổ số đo
    và `tu_choi_kho` của sự kiện `done` phải tính trên chữ trước phần nối — không thì lượt này bị ghi là "đã trả lời" và giao diện mất gợi ý cách hỏi."""
    from llm import weather_forecast as tt

    metrics = dict.fromkeys(STREAM_METRIC_FIELDS)
    stream = StreamEvents(metrics, time.perf_counter())
    answer = f"{INSUFFICIENT_ANSWER}\n\n{tt.CAU_BAO_LU}"
    trace = AnswerTrace(answer=answer, cited=(), fixed_outcome="max_turns", thoi_tiet_noi=tt.CAU_BAO_LU)
    events = parse_sse([stream.delta(trace.answer), *stream.fixed(trace)])
    assert events[-1] == ("done", {"outcome": "max_turns", "tu_choi_kho": True})
    assert metrics["refusal"] is True and metrics["delta_matches_final"] is True  # chữ người dùng thấy vẫn là cả câu + phần nối


def test_retrieval_error_inside_stream_keeps_old_503_message():
    """B1 D6 (đổi cố ý): lỗi Qdrant giữa luồng ⇒ sự kiện `error` mang đúng mã + câu của JSON 503 trước B1 (review C129 m-3)."""
    from core.schema import RetrievalDependencyError

    metrics = dict.fromkeys(STREAM_METRIC_FIELDS)
    events = parse_sse(StreamEvents(metrics, time.perf_counter()).failure(RetrievalDependencyError("x")))
    assert events[0] == ("error", {"code": "retrieval_unavailable", "message": "Hệ thống tra cứu tạm thời không khả dụng.", "after_text": False})
    assert events[1][0] == "done" and metrics["outcome"] == "retrieval_unavailable"


def test_notice_event_follows_sources_when_set():
    stream, chunks, trace = stream_with_text("Mở cửa từ 7 giờ [1].")
    assert "notice" not in [name for name, _ in parse_sse(chunks)]  # không đặt notice ⇒ không có sự kiện
    trace.notice = "dòng thử"
    names = [name for name, _ in parse_sse(stream.finish(trace))]  # cùng `stream` đã phát chữ (stream mới chưa phát mảnh nào ⇒ lưới cuối phát bù)
    assert names == ["sources", "notice", "done"]


def test_kho_refusal_marks_done_so_ui_shows_ask_tips():
    """Việc nhỏ (5) 08/11: kho không đủ (model từ chối / từ chối trước model) ⇒ `done` có `tu_choi_kho`; câu trả lời thường và câu ngoài phạm vi ⇒ không."""
    assert parse_sse(stream_with_text(INSUFFICIENT_ANSWER)[1])[-1] == ("done", {"outcome": "success", "tu_choi_kho": True})
    assert parse_sse(stream_with_text("Mở cửa từ 7 giờ [1].")[1])[-1] == ("done", {"outcome": "success"})
    out = StreamEvents(dict.fromkeys(STREAM_METRIC_FIELDS), time.perf_counter())
    events = parse_sse(out.fixed(AnswerTrace(answer=OUT_OF_SCOPE_ANSWER, cited=(), fixed_outcome="out_of_scope")))
    assert events[-1] == ("done", {"outcome": "out_of_scope"})
    em_metrics = dict.fromkeys(STREAM_METRIC_FIELDS)
    em_stream = StreamEvents(em_metrics, time.perf_counter())
    em_events = parse_sse(em_stream.fixed(AnswerTrace(answer=EMERGENCY_ANSWER, cited=(), fixed_outcome="emergency", emergency_by="router")))
    assert em_events[-1] == ("done", {"outcome": "emergency"})
    assert em_metrics["refusal"] is False and "tu_choi_kho" not in em_events[-1][1]


def test_any_error_after_stream_opened_ends_with_error_then_done():
    metrics = dict.fromkeys(STREAM_METRIC_FIELDS)
    stream = StreamEvents(metrics, time.perf_counter())
    before = parse_sse(stream.failure(GenerationError("x")))
    assert [name for name, _ in before] == ["error", "done"]
    assert before[0][1]["code"] == "generation_unavailable" and before[0][1]["after_text"] is False
    assert metrics["outcome"] == "generation_failed"

    metrics = dict.fromkeys(STREAM_METRIC_FIELDS)
    stream = StreamEvents(metrics, time.perf_counter())
    stream.delta("Mở cửa")
    after = parse_sse(stream.failure(TimeoutError()))
    assert after[0][1]["after_text"] is True and metrics["outcome"] == "stream_error_after_text"

    metrics = dict.fromkeys(STREAM_METRIC_FIELDS)
    unexpected = parse_sse(StreamEvents(metrics, time.perf_counter()).failure(KeyError("x")))
    assert unexpected[0][1]["code"] == "internal_error" and metrics["outcome"] == "internal_error"


def test_disconnect_while_route_sends_text_still_logs_calls_the_core_records_on_close():
    """C132 m-1: người dùng ngắt đúng lúc route đang ở `yield` (gửi mảnh chữ) ⇒ route phải đóng lõi trước khi chép số đo vào dòng log,
    vì lõi chỉ ghi `llm_calls` ở `finally` của nó. Lõi ở đây là generator chữ có sẵn (không model)."""
    async def core(trace: AnswerTrace):
        try:
            yield "delta", "Mở cửa"
            yield "delta", " từ 7 giờ"
        finally:
            trace.llm_calls.append({"route": "tro_ly_hue", "usd": 0.0001})  # như `record_llm_calls` ở `finally` của lõi

    async def run() -> dict:
        metrics = dict.fromkeys(STREAM_METRIC_FIELDS)
        trace = AnswerTrace()
        events = _answer_events(core(trace), trace, metrics, time.perf_counter())
        await anext(events)  # route đứng ở `yield` của mảnh chữ đầu
        await events.aclose()  # Starlette đóng generator khi người dùng ngắt ⇒ GeneratorExit tại `yield`
        return metrics

    metrics = asyncio.run(run())
    assert metrics["outcome"] == "client_disconnected"
    assert metrics["n_llm_calls"] == 1 and metrics["usd"] == 0.0001


def test_sse_format_keeps_vietnamese_and_puts_multiline_text_on_one_data_line():
    chunk = sse_event("delta", {"seq": 1, "text": "Huế\nđẹp"})
    assert chunk == 'event: delta\ndata: {"seq": 1, "text": "Huế\\nđẹp"}\n\n'.encode("utf-8")


@pytest.mark.parametrize("chu_model, ma", [
    ("Mở cửa từ 7 giờ [Nguồn 2].", None),                                         # qua kiểm ⇒ không có mã
    ("tim_kho", "khong_trich_dan"),                                              # chữ rác, không [n] nào (bộ câu khó 21/11)
    (f"{INSUFFICIENT_ANSWER} Nhưng bến có chuyến buổi sáng [1].", "tu_choi_kem_trich_dan"),
    ("Mở cửa từ 7 giờ [9].", "ma_nguon_la"),
])
def test_metrics_record_which_check_retracted_the_turn_without_changing_the_outcome(chu_model, ma):
    """21/11/2026: số đo `loi_kiem` chỉ GHI loại phép kiểm làm lượt bị rút; lượt vẫn bị rút y như trước (sự kiện `error`, outcome `retracted`)."""
    from api.routes.chat import classify_citation_error as loai_loi_kiem, copy_trace_metrics as _copy_trace_metrics
    from core.schema import CitationIntegrityError

    stream, chunks, trace = stream_with_text(chu_model)
    _copy_trace_metrics(trace, stream.metrics)
    assert stream.metrics["loi_kiem"] == ma and (stream.metrics["outcome"] == "retracted") is (ma is not None)
    assert ("error" in [name for name, _ in parse_sse(chunks)]) is (ma is not None)
    assert [loai_loi_kiem(CitationIntegrityError(loi)) for loi in ("itinerary check failed: gio_chong", "weather numbers without source: 2",
                                                                   "distance numbers without source: 1", "lời lạ")] == [
        "kiem_lich", "so_thoi_tiet", "so_khoang_cach", "khac"]


def _mini_v2_table(tmp_path):
    from llm import itinerary_v2 as v2

    cum = {c: c for c in ("kinh_thanh", "bo_nam", "an_cuu", "thuy_xuan", "kim_long", "lang_xa", "dong_bien", "nam_xa")}
    diem = [
        {
            "id": i, "ten": i, "cum": c, "loai": ["di_tich"], "thoi_luong": "ngan", "gio_mo_cua": None,
            "nguon": f"x/{i}.md", "buoi": ["sang", "chieu"], "quan_the": False, "luu_y": None,
            "ten_khac": [], "trong_nha": "ngoai_troi", "bac_thang": None, "uu_tien": {},
        }
        for i, c in (("d1", "bo_nam"), ("d2", "kinh_thanh"))
    ]
    path = tmp_path / "bang_v2.json"
    path.write_text(json.dumps({"cum": cum, "diem": diem, "uu_tien_theo_so_thich": {"chung": ["d1", "d2"]}}), encoding="utf-8")
    return v2.nap_bang_v2(path)


class _OfflineRetrieval:
    def __init__(self):
        from types import SimpleNamespace

        self._docs = [
            SimpleNamespace(
                id=f"doc_{i}",
                text=f"{i} mở cửa 7 giờ.",
                metadata={"source": f"x/{i}.md", "title": f"Nguồn {i}", "heading_path": ("Mục",)},
            )
            for i in ("d1", "d2")
        ]

    def search(self, query):
        from types import SimpleNamespace

        return SimpleNamespace(documents=self._docs, trace=SimpleNamespace(timings_ms={"dense_ms": 1.0}))

    def search_many(self, queries):
        return self.search(queries[0])

    def lay_doan(self, ids):
        return {}


class _OfflineContextBuilder:
    def build(self, cau_hoi, docs, *, first_id=1, **kwargs):
        sources = tuple(
            PackedSource(
                id=first_id + idx,
                title=d.metadata["title"],
                heading_path=d.metadata["heading_path"],
                excerpts=(d.text,),
            )
            for idx, d in enumerate(docs)
        )
        return PackedContext(
            text="\n".join(f"[{s.id}] {s.excerpts[0]}" for s in sources),
            sources=sources,
            input_tokens=50,
            document_ids=tuple(d.id for d in docs),
        )


def _make_disconnect_generator(first_muc_id: str | None, *, emit_cau: bool):
    from types import SimpleNamespace
    from llm.schedule_edit.models import HanhDong

    state = {"cancelled": False}
    call_entry = {
        "kind": ["message"], "ms": 5.0, "usd": 0.001, "input_tokens": 50,
        "output_tokens": 10, "reasoning_tokens": 0, "cached_tokens": 0, "cache_write_tokens": 0,
    }

    class _FakeResult:
        def cancel(self):
            state["cancelled"] = True

        async def stream_events(self):
            if emit_cau:
                payload = json.dumps({"cau": [{"id_muc": first_muc_id, "cau": "Gợi ý ngắn."}]}, ensure_ascii=False)[:-1]
            else:
                payload = '{"answer":"Mở cửa 7 giờ [1]."}'[:-1]
            delta = SimpleNamespace(type="response.output_text.delta", delta=payload)
            yield SimpleNamespace(type="raw_response_event", data=delta)
            await asyncio.sleep(10)

    class _FakeGen:
        timeout = 5.0

        def _start(self):
            return _FakeResult(), SimpleNamespace(calls=[dict(call_entry)], chi_tiet=[])

        def start_lich_v2_stream(self, prompt):
            return self._start()

        def start_answer_stream(self, query, context, today=None, history=(), **kwargs):
            return self._start()

        async def hieu_sua(self, prompt, call_log, **kwargs):
            call_log.calls.append(dict(call_entry))
            return [HanhDong(loai="doi_tham_so", kieu_di="nhe_nhang")]

    return _FakeGen(), state


@pytest.mark.parametrize("mode", ["form_v2", "sua_song_song", "qa_no_parallel"])
@pytest.mark.parametrize("disconnect_via", ["aclose", "cancelled_error"])
def test_stream_disconnect_cancels_inner_stream_and_preserves_metrics(tmp_path, mode, disconnect_via):
    """Giỏ 1.1: ngắt giữa chừng qua `stream_answer_events(answer_turn_stream_parallel(...))` phải truyền huỷ xuống `result.cancel()` và giữ đủ metrics."""
    from llm import itinerary_v2 as v2, schedule_edit as sl
    from llm.assistant import AssistantFlags, answer_turn_stream_parallel

    bang = _mini_v2_table(tmp_path)
    khung = v2.xep_v2(bang, v2.ThamSoV2(1, kieu_di="can_bang"))
    lich = v2.dung_lich(bang, khung, {})
    first_id = v2.moi_muc(lich)[0]["id_muc"]
    gen, state = _make_disconnect_generator(first_id, emit_cau=(mode != "qa_no_parallel"))

    if mode == "form_v2":
        flags = AssistantFlags(
            lich_trinh_bieu_mau=True, bang_lich=object(), len_ke_hoach_v2=True, bang_lich_v2=bang,
            ban_do_lich=False, anh_lich=False, luu_tru_lich=False, quan_lich=False,
        )
        trace = AnswerTrace(bieu_mau=True, truong={"so_ngay": "1", "kieu_di": "can_bang"})
        target_event = b"event: lich_cau\n"
    elif mode == "sua_song_song":
        flags = AssistantFlags(
            lich_trinh_bieu_mau=True, bang_lich=object(), sua_lich_v2=True, len_ke_hoach_v2=True,
            bang_lich_v2=bang, router=False, song_song_tra_loi=False,
            ban_do_lich=False, anh_lich=False, luu_tru_lich=False, quan_lich=False,
        )
        luu = sl.luu_tu_lich(khung, None, None)
        luu.update(lich_id="lich1", lich_rev="rev1", cau={}, loai=[])
        trace = AnswerTrace(lich_luu=luu)
        target_event = b"event: lich_cau\n"
    else:
        flags = AssistantFlags(router=False, song_song_tra_loi=False, tim_them=False)
        trace = AnswerTrace()
        target_event = b"event: delta\n"

    async def exercise():
        metrics = dict.fromkeys(STREAM_METRIC_FIELDS)
        turn = answer_turn_stream_parallel("Huế có gì?", _OfflineRetrieval(), _OfflineContextBuilder(), gen, trace, flags)
        events = _answer_events(turn, trace, metrics, time.perf_counter())
        seen = []
        if disconnect_via == "aclose":
            try:
                async for chunk in events:
                    seen.append(chunk)
                    if chunk.startswith(target_event):
                        break
            finally:
                await events.aclose()
        else:
            ready = asyncio.Event()

            async def consume():
                async for chunk in events:
                    seen.append(chunk)
                    if chunk.startswith(target_event):
                        ready.set()

            task = asyncio.create_task(consume())
            await ready.wait()
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            await events.aclose()
        assert state["cancelled"] is True
        return seen, metrics

    seen, metrics = asyncio.run(exercise())
    assert any(chunk.startswith(target_event) for chunk in seen)
    assert metrics["outcome"] == "client_disconnected"
    assert metrics["n_llm_calls"] >= (2 if mode == "sua_song_song" else 1)
    assert metrics["usd"] > 0
    assert metrics["generation_ms"] is not None


@pytest.mark.parametrize("while_sending", [True, False])
def test_asgi_closing_streaming_response_closes_iterator_without_manual_aclose(caplog, while_sending):
    """Codex 1 #1: ASGI ngắt kết nối cả khi `send()` đang chờ lẫn khi đang chờ iterator đều phải đóng sạch `stream_answer_events`."""
    import logging
    from api.route_deps import ClosingStreamingResponse

    state = {"closed": False}

    async def core(trace: AnswerTrace):
        try:
            yield "delta", "Mở cửa"
            await asyncio.sleep(10)
        finally:
            trace.llm_calls.append({"route": "tro_ly_hue", "usd": 0.0001})
            state["closed"] = True

    async def run():
        metrics = dict.fromkeys(STREAM_METRIC_FIELDS)
        trace = AnswerTrace()
        events = _answer_events(core(trace), trace, metrics, time.perf_counter())
        response = ClosingStreamingResponse(events, media_type="text/event-stream")
        scope = {"type": "http", "asgi": {"spec_version": "2.3"}, "method": "POST", "path": "/api/chat/stream", "headers": []}

        trigger_disconnect = asyncio.Event()
        sent_bodies = []

        async def send(message):
            if message["type"] == "http.response.body":
                sent_bodies.append(message)
                trigger_disconnect.set()
                if while_sending:
                    await asyncio.sleep(10)

        async def receive():
            await trigger_disconnect.wait()
            if not while_sending:
                await asyncio.sleep(0.01)
            return {"type": "http.disconnect"}

        await response(scope, receive, send)
        return metrics, sent_bodies

    with caplog.at_level(logging.INFO, logger="chat"):
        metrics, sent_bodies = asyncio.run(run())

    assert len(sent_bodies) == 1
    assert state["closed"] is True
    assert metrics["outcome"] == "client_disconnected"
    assert metrics["n_llm_calls"] == 1 and metrics["usd"] == 0.0001
    metric_logs = [r.getMessage() for r in caplog.records if r.name == "chat" and r.getMessage().startswith("chat_metrics ")]
    assert len(metric_logs) == 1


def test_cancel_while_waiting_on_conv_lock_logs_single_chat_metrics_without_remember(caplog):
    """Codex 1 #9 + Carbon 1 #8: huỷ khi đang chờ `conv_lock` vẫn ghi đúng 1 dòng `chat_metrics` và không gọi `remember()`."""
    import logging
    from api.conversations import ConversationStore

    store = ConversationStore(len)
    cid = store.ensure(None)
    remember_calls = []
    prep_calls = []

    async def run():
        conv_lock = store.get_lock(cid)
        metrics = dict.fromkeys(STREAM_METRIC_FIELDS)
        trace = AnswerTrace()
        events = _answer_events(
            None,
            trace,
            metrics,
            time.perf_counter(),
            remember=lambda: remember_calls.append(True),
            conv_lock=conv_lock,
            prep_turn=lambda: prep_calls.append(True),
        )
        async with conv_lock:
            task = asyncio.create_task(anext(events))
            await asyncio.sleep(0.01)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        return metrics

    with caplog.at_level(logging.INFO, logger="chat"):
        metrics = asyncio.run(run())

    assert prep_calls == []
    assert remember_calls == []
    assert metrics["outcome"] == "client_disconnected"
    assert isinstance(metrics["total_ms"], float)
    metric_logs = [
        json.loads(r.getMessage().removeprefix("chat_metrics "))
        for r in caplog.records
        if r.name == "chat" and r.getMessage().startswith("chat_metrics ")
    ]
    assert len(metric_logs) == 1
    assert metric_logs[0]["outcome"] == "client_disconnected"
    assert isinstance(metric_logs[0]["total_ms"], float)


@pytest.mark.parametrize("endpoint", ["/api/chat/stream", "/api/chat"])
def test_concurrent_turns_refresh_lich_su_khong_dap_and_history_tokens_after_conv_lock(monkeypatch, caplog, endpoint):
    """Codex 1 #3 + Carbon 1 #7b: 2 lượt tranh `conv_lock`, lượt 2 sau khi qua lock phải thấy `lich_su_khong_dap` mới và `history_tokens` khớp `len(trace.history)`."""
    import logging
    import httpx
    from fastapi import FastAPI
    from api.conversations import NHAN_LOI_TRUOC, ConversationStore
    from api.route_deps import CONVERSATION_COOKIE
    from api.routes import chat as chat_mod
    from api.routes import chat_stream as chat_stream_mod
    from llm.assistant import AssistantFlags

    store = ConversationStore(len, chi_dap_lien_truoc=True)
    cid = store.ensure(None)
    turn1_entered = asyncio.Event()
    release_turn1 = asyncio.Event()
    observed_traces = []

    async def fake_stream(query, retrieval, ctx_builder, generator, trace, flags, recorder=None, web_fn=None):
        observed_traces.append((query, trace.history, trace.lich_su_khong_dap))
        if len(observed_traces) == 1:
            turn1_entered.set()
            await release_turn1.wait()
        trace.answer = "Đại Nội mở cửa từ 7 giờ [1]."
        trace.cited = (PackedSource(id=1, title="Nguồn d1", heading_path=("Mục",), excerpts=("d1 mở cửa 7 giờ.",)),)
        yield "delta", trace.answer

    async def fake_answer(query, retrieval, ctx_builder, generator, trace, flags, recorder=None, web_fn=None):
        observed_traces.append((query, trace.history, trace.lich_su_khong_dap))
        if len(observed_traces) == 1:
            turn1_entered.set()
            await release_turn1.wait()
        trace.answer = "Đại Nội mở cửa từ 7 giờ [1]."
        trace.cited = (PackedSource(id=1, title="Nguồn d1", heading_path=("Mục",), excerpts=("d1 mở cửa 7 giờ.",)),)

    monkeypatch.setattr(chat_stream_mod, "needs_conversation_lock", lambda *a: True)
    monkeypatch.setattr(chat_mod, "needs_conversation_lock", lambda *a: True)
    monkeypatch.setattr(chat_stream_mod, "answer_turn_stream_parallel", fake_stream)
    monkeypatch.setattr(chat_mod, "answer_turn", fake_answer)

    app = FastAPI()
    app.include_router(chat_mod.router)
    app.state.retrieval_ready = True
    app.state.generator_ready = True
    app.state.generator = object()
    app.state.retrieval_service = _OfflineRetrieval()
    app.state.context_builder = _OfflineContextBuilder()
    app.state.conversations = store
    app.state.assistant_flags = AssistantFlags(
        router=False, song_song_tra_loi=False, tim_them=False, nho_hoi_thoai=True, nho_cau_tra_loi=True,
    )

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver", cookies={CONVERSATION_COOKIE: cid},
        ) as client:
            t1 = asyncio.create_task(client.post(endpoint, json={"query": "Đại Nội Huế mở cửa lúc nào?"}))
            await turn1_entered.wait()
            t2 = asyncio.create_task(client.post(endpoint, json={"query": "Vé trẻ em bao nhiêu?"}))
            await asyncio.sleep(0.02)
            release_turn1.set()
            r1, r2 = await asyncio.gather(t1, t2)
            return r1, r2

    with caplog.at_level(logging.INFO, logger="chat"):
        r1, r2 = asyncio.run(run())

    assert r1.status_code == 200 and r2.status_code == 200
    assert len(observed_traces) == 2
    _, turn2_history, turn2_no_ans = observed_traces[1]
    assert len(turn2_history) == 1
    assert turn2_history[0][0] == "Đại Nội Huế mở cửa lúc nào?"
    assert turn2_history[0][1].startswith(NHAN_LOI_TRUOC)
    assert turn2_no_ans == (("Đại Nội Huế mở cửa lúc nào?", ""),)

    metric_logs = [
        json.loads(r.getMessage().removeprefix("chat_metrics "))
        for r in caplog.records
        if r.name == "chat" and r.getMessage().startswith("chat_metrics ")
    ]
    assert len(metric_logs) == 2
    turn2_metrics = metric_logs[1]
    assert turn2_metrics["n_history_turns"] == len(turn2_history) == 1
    assert turn2_metrics["history_tokens"] == store.tokens_of(turn2_history) > 0


def test_stream_commits_and_sets_outcome_before_emitting_lich_trinh_rev(monkeypatch, tmp_path):
    """Carbon 1 #1 / Codex 1 #2: `metrics['outcome'] == 'success'` phải được đặt trước `remember()`, và SSE `lich_trinh` mang đúng `lich_rev` sau commit."""
    import httpx
    from fastapi import FastAPI
    from api.conversations import ConversationStore
    from api.route_deps import CONVERSATION_COOKIE
    from api.routes import chat_stream as chat_stream_mod
    from llm import itinerary_v2 as v2
    from llm.assistant import AssistantFlags

    bang = _mini_v2_table(tmp_path)
    khung = v2.xep_v2(bang, v2.ThamSoV2(1, kieu_di="can_bang"))
    lich = v2.dung_lich(bang, khung, {})

    store = ConversationStore(len)
    cid = store.ensure(None)

    async def fake_stream(query, retrieval, ctx_builder, generator, trace, flags, recorder=None, web_fn=None):
        trace.lich_v2 = {"khung": khung, "ngay_di": None, "mua": None, "lich": lich, "cau": {}, "loi_khung": []}
        trace.answer = "Đã lập lịch [1]."
        trace.cited = ()
        yield "delta", trace.answer

    monkeypatch.setattr(chat_stream_mod, "answer_turn_stream_parallel", fake_stream)

    app = FastAPI()
    app.include_router(chat_stream_mod.router)
    app.state.retrieval_ready = True
    app.state.generator_ready = True
    app.state.generator = object()
    app.state.retrieval_service = _OfflineRetrieval()
    app.state.context_builder = _OfflineContextBuilder()
    app.state.conversations = store
    app.state.assistant_flags = AssistantFlags(
        lich_trinh_bieu_mau=True, bang_lich=object(), sua_lich_v2=True, len_ke_hoach_v2=True,
        bang_lich_v2=bang, router=False, song_song_tra_loi=False, tim_them=False,
        ban_do_lich=False, anh_lich=False, luu_tru_lich=False, quan_lich=False, nho_hoi_thoai=True,
    )

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://testserver", cookies={CONVERSATION_COOKIE: cid},
        ) as client:
            return await client.post("/api/chat/stream", json={"query": "Lên lịch Huế 1 ngày"})

    resp = asyncio.run(run())
    assert resp.status_code == 200
    events = parse_sse([block.encode() + b"\n\n" for block in resp.text.split("\n\n") if block.strip()])
    by_name = dict(events)
    assert by_name["done"]["outcome"] == "success"
    assert "lich_trinh" in by_name

    saved_lich, committed_rev = store.get_itinerary_and_rev(cid)
    assert saved_lich is not None and committed_rev
    assert by_name["lich_trinh"]["lich_rev"] == committed_rev
    assert by_name["lich_trinh"]["lich"]["lich_rev"] == committed_rev
    assert len(store.history(cid)) == 1
