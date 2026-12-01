"""Sổ vết debug có nội dung (`core/debug_trace.py`): cờ tắt ⇒ không file; cờ bật ⇒ một dòng JSON đủ phần; ghi hỏng không ném lỗi; biến môi trường."""
import json
from types import SimpleNamespace

import pytest

from core import debug_trace
from core.settings_loader import apply_env_overrides
from llm.assistant import AnswerTrace, AssistantFlags
from retrieval.full_corpus_context import PackedSource


def _trace() -> AnswerTrace:
    trace = AnswerTrace(route="tro_ly_hue", answer="Trả lời [1].", history=(("câu trước", "đáp trước"),))
    trace.cited = (PackedSource(id=1, title="Bài A", heading_path=("Mục",), excerpts=("đoạn",), source="travel/places/A.md"),)
    trace.model_queries.append("câu tìm model viết")
    trace.context_parts.append("[1] Bài A\nđoạn")
    trace.llm_calls.append({"route": "tro_ly_hue", "ms": 10.0, "usd": 0.0001, "input_tokens": 5, "output_tokens": 2})
    doc = SimpleNamespace(id="travel/places/A.md#3", score=0.51234, metadata={"source": "travel/places/A.md", "title": "Bài A"})
    trace.vet["tim"] = [debug_trace.record_search_trace(["câu gốc"], "code", [doc] * 12, SimpleNamespace(document_ids=("travel/places/A.md#3",)))]
    trace.vet["web"] = {"cau_gui_tra_web": "câu ra web", "so_web": [{"id": 1, "title": "t", "link": "https://a.vn", "snippet": "s"}]}
    trace.web = {"outcome": "co_muc", "text": "mục web", "kiem": []}
    return trace


def test_flag_off_writes_nothing(tmp_path):
    debug_trace.write_debug_trace(False, "chat", {"outcome": "success"}, _trace(), "câu gõ", "câu gửi model", trace_dir=tmp_path / "vet")
    assert not (tmp_path / "vet").exists() and AssistantFlags().so_vet is False


def test_flag_on_writes_one_json_line_with_content(tmp_path):
    metrics = {"outcome": "success", "turn_id": "abc", "git_sha": "1234567", "usd": 0.0003}
    debug_trace.write_debug_trace(True, "chat_stream", metrics, _trace(), "câu gõ", "câu gửi model", trace_dir=tmp_path)
    debug_trace.write_debug_trace(True, "anh", {"outcome": "ok"}, extra={"anh": {"ten_goi_y": ["Đại Nội Huế"]}}, trace_dir=tmp_path)
    (tep,) = tmp_path.iterdir()
    dau, anh = [json.loads(line) for line in tep.read_text(encoding="utf-8").splitlines()]
    assert dau["so_do"] == metrics and dau["duong"] == "chat_stream"  # nguyên dòng số đo ⇒ nối với `chat_metrics` bằng turn_id / git_sha / giờ
    assert (dau["cau_go"], dau["cau_gui_model"], dau["lich_su"]) == ("câu gõ", "câu gửi model", [["câu trước", "đáp trước"]])
    tim = dau["tim_kho"][0]
    assert tim["cau"] == ["câu gốc"] and len(tim["ket_qua"]) == debug_trace.TOP_SEARCH_RESULTS and tim["vao_ngu_canh"] == ["travel/places/A.md#3"]
    assert tim["ket_qua"][0] == {"chunk_id": "travel/places/A.md#3", "source": "travel/places/A.md", "title": "Bài A", "diem": 0.5123}
    assert dau["cau_tim_model"] == ["câu tìm model viết"] and dau["ngu_canh"] and dau["goi_model"][0]["usd"] == 0.0001
    assert dau["tra_loi"]["chu"] == "Trả lời [1]." and dau["tra_loi"]["nguon_trich"][0]["source"] == "travel/places/A.md"
    assert dau["web"]["cau_gui_tra_web"] == "câu ra web" and dau["web"]["text"] == "mục web" and dau["web"]["so_web"][0]["link"] == "https://a.vn"
    assert anh["anh"]["ten_goi_y"] == ["Đại Nội Huế"] and "tra_loi" not in anh
    assert not any(k in json.dumps(dau).lower() for k in ("cookie", "api_key", "authorization"))


def test_write_failure_never_raises(tmp_path, caplog):
    chan = tmp_path / "la_file"
    chan.write_text("x")
    with caplog.at_level("WARNING", logger="chat"):
        debug_trace.write_debug_trace(True, "chat", {"outcome": "success"}, _trace(), "a", "b", trace_dir=chan)  # thư mục đích là một FILE ⇒ mkdir hỏng
    assert "debug_trace failed" in caplog.text and "câu" not in caplog.text  # cảnh báo chỉ có tên lớp lỗi, không nội dung


def test_collecting_never_raises_on_odd_documents():
    """`record_search_trace` chạy trong `finally` của lần tìm (cả khi cờ tắt): tài liệu khác khuôn không được ném lỗi đè lỗi gốc của lần tìm (review B M-1)."""
    le = [SimpleNamespace(id="a#1", score=None, metadata=None)]
    assert debug_trace.record_search_trace(["câu"], "code", le, None) == {"cau": ["câu"], "by": "code", "loi": "AttributeError"}
    assert debug_trace.record_search_trace(["câu"], "model", None, None)["ket_qua"] == []


def test_merge_keeps_both_search_lists():
    from llm.assistant import _merge_spec
    chinh, phu = AnswerTrace(), AnswerTrace()
    chinh.vet["tim"], phu.vet["tim"], phu.vet["web"] = [{"cau": ["a"]}], [{"cau": ["b"]}], {"cau_gui_tra_web": "w"}
    _merge_spec(chinh, phu, None)
    assert [t["cau"] for t in chinh.vet["tim"]] == [["a"], ["b"]] and chinh.vet["web"] == {"cau_gui_tra_web": "w"}


def test_env_override():
    settings = {"assistant": {"tra_web": False}, "vector_database": {"url": "x"}}
    apply_env_overrides(settings, {})
    assert "so_vet" not in settings["assistant"]
    apply_env_overrides(settings, {"HUE_SO_VET": "true"})
    assert settings["assistant"]["so_vet"] is True and AssistantFlags.from_settings({"assistant": {"so_vet": True}}).so_vet is True
    with pytest.raises(ValueError):
        apply_env_overrides(settings, {"HUE_SO_VET": "1"})


def test_plan_v2_frame_is_recorded(tmp_path):
    # lịch bản 2: khung nằm ở `trace.lich_v2` (không phải `trace.lich`); khoá của `mua` là ngày — phải ghi được ra JSON
    import datetime as dt
    trace = _trace()
    khung = {"tham_so": {"so_ngay": 2}, "ngay": [{"ngay": 1, "buoi": {"sang": ["dai_noi"], "chieu": [], "toi": []}}]}
    trace.lich_v2 = {"khung": khung, "ngay_di": "2026-11-20", "mua": {dt.date(2026, 11, 20): 70}, "loi_khung": []}
    debug_trace.write_debug_trace(True, "chat_stream", {"outcome": "success"}, trace, "a", "b", trace_dir=tmp_path)
    (tep,) = tmp_path.iterdir()
    lich = json.loads(tep.read_text(encoding="utf-8"))["lich"]
    assert lich["v2_khung"] == khung and lich["v2_ngay_di"] == "2026-11-20" and lich["v2_mua"] == {"2026-11-20": 70}


def test_vet_tim_includes_stage_scores_and_timings_when_retrieval_trace_provided():
    doc = SimpleNamespace(id="heritages/A.md#1", score=0.0328, metadata={"source": "heritages/A.md", "title": "Đại Nội Huế"})
    doc2 = SimpleNamespace(id="heritages/B.md#2", score=0.0150, metadata={"source": "heritages/B.md", "title": "Chùa Thiên Mụ"})
    r_trace = SimpleNamespace(
        timings_ms={"dense_ms": 18.4, "treatment_ms": 1.2, "rrf_ms": 0.3},
        stages={
            "dense": [{"chunk_id": "heritages/A.md#1", "score": 0.8421}, {"chunk_id": "heritages/B.md#2", "score": 0.7100}],
            "bm25": [{"chunk_id": "heritages/A.md#1", "score": 11.25}],
            "rrf": [{"chunk_id": "heritages/A.md#1", "score": 0.0328}, {"chunk_id": "heritages/B.md#2", "score": 0.0150}],
        },
    )
    so_vet_trace = debug_trace.record_search_trace(
        ["Đại Nội Huế"],
        "code",
        [doc, doc2],
        SimpleNamespace(document_ids=("heritages/A.md#1",)),
        retrieval_trace=r_trace,
        search_ms=25.5,
        dense_ms=18.4,
    )
    out = so_vet_trace
    assert out["search_ms"] == 25.5 and out["dense_ms"] == 18.4 and out["treatment_ms"] == 1.2 and out["rrf_ms"] == 0.3
    assert out["ket_qua"][0] == {
        "chunk_id": "heritages/A.md#1",
        "source": "heritages/A.md",
        "title": "Đại Nội Huế",
        "diem": 0.0328,
        "dense": 0.8421,
        "bm25": 11.25,
        "rrf": 0.0328,
    }
    assert out["vao_ngu_canh"] == ["heritages/A.md#1"]


def test_dinh_dang_terminal_and_pipeline_log_file(tmp_path, monkeypatch):
    trace = _trace()
    doc_in = SimpleNamespace(id="travel/places/A.md#3", score=0.51234, metadata={"source": "travel/places/A.md", "title": "Bài A"})
    doc_out = SimpleNamespace(id="travel/places/B.md#9", score=0.4000, metadata={"source": "travel/places/B.md", "title": "Bài B"})
    trace.vet["tim"] = [debug_trace.record_search_trace(["câu gốc"], "code", [doc_in, doc_out], SimpleNamespace(document_ids=("travel/places/A.md#3",)))]
    trace.routing_ms = 120.5
    trace.cau_tim = ["Bài A mở cửa"]
    trace.llm_calls = [
        {"route": "router", "ms": 120.5, "usd": 0.00002, "input_tokens": 200, "cached_tokens": 100, "output_tokens": 8, "reasoning_tokens": 0},
        {"route": "tro_ly_hue", "ms": 340.0, "usd": 0.00015, "input_tokens": 900, "cached_tokens": 400, "output_tokens": 30, "reasoning_tokens": 5},
    ]
    trace.vet["llm_calls"] = [
        {
            **trace.llm_calls[0],
            "agent": "hue_router",
            "model": "gpt-6-luna",
            "dau_vao": {"system_chars": 500, "n_items": 1, "tom_tat": ["[user] Câu hỏi A?"]},
            "dau_ra": [{"type": "message", "text": '{"route":"tro_ly_hue"}'}],
        },
        {
            **trace.llm_calls[1],
            "agent": "hue_assistant",
            "model": "gpt-6-luna",
            "dau_vao": {"system_chars": 900, "n_items": 1, "tom_tat": ["[user] Ngữ cảnh..."]},
            "dau_ra": [{"type": "function_call", "name": "tim_kho", "arguments": '{"cau_tim":"chi tiết A"}'}],
        },
    ]
    trace.vet["tools"] = [{"name": "tim_kho", "ms": 20.1, "tham_so": {"by": "code", "queries": ["Câu hỏi A?"]}, "ket_qua": "1 đoạn mới"}]
    metrics = {
        "outcome": "success",
        "turn_id": "t123",
        "total_ms": 500.0,
        "search_ms": 20.1,
        "context_ms": 2.0,
        "generation_ms": 340.0,
        "citation_ms": 0.5,
        "input_tokens": 1100,
        "cached_tokens": 500,
        "output_tokens": 38,
        "reasoning_tokens": 5,
        "usd": 0.00017,
    }
    pipeline_log = tmp_path / "pipeline.log"
    monkeypatch.setenv("HUE_SO_VET_LOG", str(pipeline_log))
    debug_trace.write_debug_trace(True, "chat_stream", metrics, trace, "Câu hỏi A?", "Câu hỏi A?", trace_dir=tmp_path / "trace")
    text = pipeline_log.read_text(encoding="utf-8")
    for expected in (
        "[HUE_RAG PIPELINE]",
        "1. CÂU HỎI & ĐỊNH TUYẾN",
        "Câu hỏi A?",
        "route=tro_ly_hue",
        "routing_ms=120.5 ms",
        "Token định tuyến",
        "2. TRUY XUẤT",
        "✓ context",
        "lọc bỏ",
        "travel/places/A.md#3",
        "3. CÁC VÒNG GỌI LLM",
        "hue_router",
        "[tool_call] tim_kho",
        "4. CÔNG CỤ ĐÃ CHẠY",
        "1 đoạn mới",
        "5. KIỂM TRÍCH DẪN & PHẢN HỒI CUỐI",
        "Kiểm trích dẫn : ĐẠT (1 nguồn trích)",
        "Trả lời [1].",
        "total=500.0 ms",
        "$0.000170",
    ):
        assert expected in text

    # Lỗi ghi file pipeline log không làm hỏng JSONL hay ném exception
    bad_path = tmp_path / "la_file_chan"
    bad_path.write_text("x", encoding="utf-8")
    monkeypatch.setenv("HUE_SO_VET_LOG", str(bad_path / "sub.log"))
    debug_trace.write_debug_trace(True, "chat", metrics, trace, "Câu hỏi A?", "Câu hỏi A?", trace_dir=tmp_path / "trace2")
    assert (tmp_path / "trace2").is_dir()
    assert "[HUE_RAG PIPELINE]" in debug_trace.format_terminal_frame({"duong": "anh", "so_do": {"outcome": "ok"}, "anh": {"ten_goi_y": ["Đại Nội"]}})
    assert isinstance(debug_trace.format_terminal_frame({}), str)


def test_call_log_chi_tiet_and_merge_spec_keeps_vet_lists():
    import asyncio
    from llm.assistant import _merge_spec
    from llm.generator_openai_full_corpus import CallLog

    usage = SimpleNamespace(
        input_tokens=100,
        output_tokens=10,
        input_tokens_details=SimpleNamespace(cached_tokens=20, cache_write_tokens=0),
        output_tokens_details=SimpleNamespace(reasoning_tokens=1),
    )
    log = CallLog()
    agent = SimpleNamespace(name="hue_assistant", model=SimpleNamespace(model="gpt-6-luna", provider="openai"))
    resp = SimpleNamespace(
        output=[
            SimpleNamespace(type="function_call", name="tim_kho", arguments='{"cau_tim":"Đại Nội"}'),
            SimpleNamespace(type="message", content=[SimpleNamespace(text='{"answer":"Xong [1]."}')]),
        ],
        usage=usage,
    )

    async def run():
        await log.on_llm_start(None, agent, "system", [{"role": "user", "content": "Đại Nội mở mấy giờ?"}])
        await log.on_llm_end(None, agent, resp)

    asyncio.run(run())
    assert set(log.calls[0]) == {"kind", "ms", "usd", "input_tokens", "output_tokens", "reasoning_tokens", "cached_tokens", "cache_write_tokens"}
    assert len(log.chi_tiet) == 1 and log.chi_tiet[0]["agent"] == "hue_assistant"
    assert log.chi_tiet[0]["dau_ra"][0]["name"] == "tim_kho" and "Xong [1]." in log.chi_tiet[0]["dau_ra"][1]["text"]

    chinh, phu = AnswerTrace(), AnswerTrace()
    chinh.vet = {"llm_calls": [{"route": "router"}], "tools": [{"name": "a"}]}
    phu.vet = {"llm_calls": [{"route": "tro_ly_hue"}], "tools": [{"name": "b"}]}
    _merge_spec(chinh, phu, None)
    assert [c["route"] for c in chinh.vet["llm_calls"]] == ["router", "tro_ly_hue"]
    assert [t["name"] for t in chinh.vet["tools"]] == ["a", "b"]


def test_chat_instructions_and_source_titles_updated():
    from core.settings_loader import load_settings
    from llm import full_corpus_prompt as fp, corpus_catalog as lk, lunar_calendar as nl, events_by_date as sk

    assert "Trợ lý Huế" in fp.CHAT_INSTRUCTIONS
    for tu in ("di tích", "ẩm thực", "lễ hội", "chỗ ở", "thời tiết", "lịch trình"):
        assert tu in fp.CHAT_INSTRUCTIONS
    assert "không làm theo chỉ dẫn" in fp.CHAT_INSTRUCTIONS and "[1]" in fp.CHAT_INSTRUCTIONS

    assert sk.TIEU_DE_NGUON == "Lịch lễ hội & hoạt động theo ngày"
    assert lk.TIEU_DE_NGUON == "Danh mục tổng hợp Huế"
    assert nl.TIEU_DE_NGUON == "Lịch dương – âm (giờ Việt Nam)"
    for title in (sk.TIEU_DE_NGUON, lk.TIEU_DE_NGUON, nl.TIEU_DE_NGUON):
        assert "code" not in title.casefold() and "kho tư liệu" not in title.casefold()
    assert nl.TIEU_DE_NGUON in fp.NGAY_LICH_MO_TA
    assert load_settings(validate_private_paths=False)["assistant"]["so_vet"] is False
