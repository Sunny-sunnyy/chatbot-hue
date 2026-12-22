"""Unit tests ($0, offline) for full X-Ray Live Trace upgrade (`feat/be-xray-trace`)."""
from __future__ import annotations

import asyncio
import datetime as dt
import json
from collections import OrderedDict
from types import SimpleNamespace

import pytest
from api import live_trace as lt
from api import monitoring as td
from api.app import create_app
from api.routes.chat_metrics import METRIC_FIELDS, copy_trace_metrics, new_metrics_dict
from api.state_sqlite import StateSQLite
from core.schema import CitationIntegrityError
from fastapi.testclient import TestClient
from llm import distances as kc
from llm import lunar_calendar as nl
from llm import weather_forecast as tt
from llm.assistant_parts import tools_place as tp
from llm.assistant_parts import tools_trip as ttr
from llm.assistant_parts.flags import AssistantFlags
from llm.assistant_parts.trace import AnswerTrace, vet_tool
from llm.generation.telemetry import CallLog
from retrieval.full_corpus_context import PackedContext, PackedSource

ADMIN_KEY = "khoa-theo-doi-xray-trace-test-01234"
ADMIN_HEADERS = {td.MONITORING_KEY_HEADER: ADMIN_KEY}


@pytest.fixture(autouse=True)
def _reset_auth_env(monkeypatch):
    monkeypatch.setattr(td, "_failed_attempts", OrderedDict())
    monkeypatch.setenv(td.MONITORING_KEY_ENV, ADMIN_KEY)
    monkeypatch.delenv(lt.LIVE_TRACE_RING_ENV, raising=False)
    monkeypatch.delenv(lt.LIVE_TRACE_SHOW_TEXT_ENV, raising=False)


def _sample_packed() -> PackedContext:
    src = PackedSource(
        id=1,
        title="Đại Nội Huế",
        heading_path=("Di tích Huế", "Giờ mở cửa"),
        excerpts=("Mở cửa từ 7h00 đến 17h30 hàng ngày.",),
        source="travel/places/dai_noi.md",
    )
    return PackedContext(text="[1] Đại Nội Huế", sources=(src,), input_tokens=50, document_ids=("doc_1",))


def _make_state(
    *,
    provider: str = "openai",
    model: str = "gpt-6-luna",
    reasoning_effort: str = "medium",
    treatment: str = "native_hybrid_rrf",
    rerank_active: bool = True,
    rerank_mode: str = "all",
    rerank_pool: int = 12,
    planner_engine: str = "cpsat",
    vision_enabled: bool = True,
    tra_web: bool = True,
    article_ids: set[str] | None = None,
) -> SimpleNamespace:
    flags = AssistantFlags(
        router=True,
        tim_them=True,
        tra_web=tra_web,
        planner_engine=planner_engine,
    )
    generator = SimpleNamespace(provider=provider, model=model, reasoning_effort=reasoning_effort)
    retrieval_service = SimpleNamespace(
        retrieval_treatment=treatment,
        _rerank_active=rerank_active,
        rerank_mode=rerank_mode,
        rerank_pool=rerank_pool,
        server_side_rrf=True,
        comparative_split=False,
        dense_runner=None,
        reranker_runner=None,
    )
    runtime_settings = {
        "full_corpus_generation": {"reasoning_effort": reasoning_effort},
        "full_corpus_runtime": {
            "retrieval_treatment": treatment,
            "rerank_enabled": rerank_active,
            "rerank_mode": rerank_mode,
            "rerank_pool": rerank_pool,
        },
        "anh": {"vision_cascade_enabled": vision_enabled},
    }
    return SimpleNamespace(
        generator=generator,
        retrieval_service=retrieval_service,
        assistant_flags=flags,
        runtime_settings=runtime_settings,
        anh={"cascade": object()} if vision_enabled else {},
        kham_pha=article_ids or {"travel/places/dai_noi.md"},
    )


def test_lich_san_today_question_exposes_solar_and_lunar_preview(monkeypatch):
    fixed_date = dt.date(2026, 12, 20)
    monkeypatch.setattr(nl, "hom_nay", lambda now=None: fixed_date)

    trace = AnswerTrace()
    trace.packed = _sample_packed()
    trace.so_nguon.extend(trace.packed.sources)
    tp.nguon_lich_san(trace, "hôm nay là ngày bao nhiêu")

    metrics = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(trace, metrics)
    metrics.update(outcome="success", status_code=200, total_ms=120.0)

    ring = lt.LiveTraceRingBuffer(enabled=True, show_text=True)
    entry = lt.build_chat_trace_entry(
        metrics,
        ring=ring,
        state=_make_state(),
        trace=trace,
        raw_query="hôm nay là ngày bao nhiêu",
        assistant_answer="Hôm nay là Chủ nhật, 20/12/2026 dương lịch [2].",
    )

    lich_tools = [t for t in entry["tools_used"] if t["name"] == "lich_san"]
    assert len(lich_tools) == 1
    tool = lich_tools[0]
    assert tool["mo_ta"] == lt.TOOL_DESCRIPTIONS["lich_san"]
    assert tool["by"] == "code"
    assert isinstance(tool["args"], dict)
    assert "hôm nay là ngày bao nhiêu" in tool["args"]["cau_hoi"]
    assert "20/12/2026" in tool["output_preview"]
    assert "dương lịch" in tool["output_preview"]
    assert "âm lịch" in tool["output_preview"]
    assert "ms" in tool and "trang_thai" in tool and "tu_cache" in tool
    assert "n_ket_qua" in tool and "usd" in tool


def test_multiple_tools_include_descriptions_by_args_and_output_preview():
    trace = AnswerTrace()
    # 1. khoang_cach_san (code)
    bang_kc = kc.BangKhoangCach(
        ten={"dai_noi": "Đại Nội", "chua_thien_mu": "Chùa Thiên Mụ"},
        ten_khac={"dai_noi": (), "chua_thien_mu": ()},
        cap={"dai_noi|chua_thien_mu": {"km": 4.8, "phut": 12}},
    )
    tp.nguon_khoang_cach_san(trace, bang_kc, ("dai_noi", "chua_thien_mu"))

    # 2. khoang_cach (model)
    kc_fn = tp.khoang_cach_for_turn(trace, bang_kc, chong_lap=False)
    asyncio.run(kc_fn("chua_thien_mu", "dai_noi"))

    # 3. su_kien_san (code)
    tp.nguon_su_kien(trace, ["Lễ hội Áo dài Huế diễn ra ngày 20/12 tại Quảng trường Ngọ Môn."])

    # 4. thoi_tiet (model)
    kq_tt = tt.DuBao(
        trang_thai="ok",
        ngay=[
            {
                "ngay": dt.date(2026, 12, 20),
                "tmin": 18,
                "tmax": 24,
                "mua": 1.2,
                "xs": 30,
            },
        ],
        cap_nhat="18:00 20/12",
        ms=15.4,
        tu_cache=True,
    )

    async def fake_du_bao():
        return kq_tt

    tt_fn = ttr.thoi_tiet_for_turn(trace, fake_du_bao)
    asyncio.run(tt_fn(0, 0))

    # 5. tim_kho / gan_diem / liet_ke_bai / goi_y_phuong_an_mua_nang / so_sanh_diem_den / tra_web via trace+vet
    for name, by, args, preview, extra in (
        ("tim_kho", "model", {"by": "model", "queries": ["vé Đại Nội"]}, "2 đoạn mới: [1] Đại Nội Huế", {"n_new": 2}),
        ("gan_diem", "model", {"diem": "dai_noi", "loai": "quan_an"}, "Bún bò Mệ Kéo (0.6 km)", {"n": 1}),
        ("liet_ke_bai", "model", {"nhom": "di_tich", "cum_tu": ["lăng"]}, "3 bài: Lăng Tự Đức | Lăng Minh Mạng", {}),
        ("goi_y_phuong_an_mua_nang", "model", {"tinh_huong": "mua"}, "Bảo tàng Cổ vật Cung đình Huế", {}),
        ("so_sanh_diem_den", "model", {"diem_1": "dai_noi", "diem_2": "lang_tu_duc"}, "Đại Nội vs Lăng Tự Đức", {}),
        (
            "tra_web",
            "code",
            {"cau": "giờ mở cửa Huế 2026"},
            "ok (2 kết quả): Trang A (https://a.example)",
            {"n_ket_qua": 2, "usd": 0.001},
        ),
    ):
        trace.tools.append({"name": name, "ms": 20.0, "by": by, **extra})
        vet_tool(trace, name, by=by, tham_so=args, ket_qua=preview, ms=20.0)

    metrics = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(trace, metrics)
    ring = lt.LiveTraceRingBuffer(enabled=True, show_text=True)
    entry = lt.build_chat_trace_entry(metrics, ring=ring, state=_make_state(), trace=trace)

    by_name = {t["name"]: t for t in entry["tools_used"]}
    for expected in (
        "khoang_cach_san",
        "khoang_cach",
        "su_kien_san",
        "thoi_tiet",
        "tim_kho",
        "gan_diem",
        "liet_ke_bai",
        "goi_y_phuong_an_mua_nang",
        "so_sanh_diem_den",
        "tra_web",
    ):
        item = by_name[expected]
        assert item["mo_ta"] == lt.TOOL_DESCRIPTIONS[expected]
        assert item["by"] in ("code", "model")
        assert item["args"] is not None
        assert item["output_preview"]

    assert by_name["khoang_cach_san"]["by"] == "code"
    # `khoang_cach.ket_qua` writes "khoảng X km"
    kc_prev = by_name["khoang_cach_san"]["output_preview"]
    assert "4,8 km" in kc_prev or "4.8 km" in kc_prev
    assert by_name["khoang_cach"]["by"] == "model"
    assert by_name["su_kien_san"]["by"] == "code"
    assert "Áo dài" in by_name["su_kien_san"]["output_preview"]
    assert by_name["thoi_tiet"]["by"] == "model"
    assert "20/12" in by_name["thoi_tiet"]["output_preview"]
    assert "18" in by_name["thoi_tiet"]["output_preview"]
    assert by_name["tim_kho"]["output_preview"].startswith("2 đoạn mới")
    assert by_name["tra_web"]["by"] == "code"
    assert by_name["tra_web"]["n_ket_qua"] == 2
    assert by_name["tra_web"]["usd"] == 0.001


def test_tool_args_secret_scrubbing_and_truncation_limits():
    trace = AnswerTrace()
    long_arg = "x" * 700
    long_out = "y" * 900
    trace.tools.append({"name": "tra_web", "ms": 5.0})
    vet_tool(
        trace,
        "tra_web",
        by="code",
        tham_so={
            "api_key": "super-secret-value",
            "token": "tok_abc",
            "cau": f"Bearer secret_token_123 sk-test123456789 {long_arg}",
        },
        ket_qua=f"sk-live987654321 {long_out}",
        ms=5.0,
    )
    metrics = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(trace, metrics)
    entry = lt.build_chat_trace_entry(metrics, ring=lt.LiveTraceRingBuffer(), trace=trace)
    tool = entry["tools_used"][0]
    raw_args = tool["args"] if isinstance(tool["args"], str) else json.dumps(tool["args"], ensure_ascii=False)
    assert len(raw_args) <= lt.MAX_TOOL_ARGS_CHARS
    assert len(tool["output_preview"]) <= lt.MAX_TOOL_OUTPUT_CHARS
    assert "super-secret-value" not in raw_args
    assert "tok_abc" not in raw_args
    assert "secret_token_123" not in raw_args
    assert "sk-test123456789" not in raw_args
    assert "sk-live987654321" not in tool["output_preview"]


def test_tool_pairing_handles_missing_vet_entries_without_drifting():
    trace = AnswerTrace()
    trace.tools.append({"name": "lam_thay", "ms": 0.0})
    trace.tools.append({"name": "tim_kho", "ms": 12.0, "by": "model", "n_new": 1})
    vet_tool(trace, "tim_kho", by="model", tham_so={"cau_tim": "bún bò"}, ket_qua="1 đoạn: Bún bò Huế", ms=12.0)

    metrics = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(trace, metrics)
    entry = lt.build_chat_trace_entry(metrics, ring=lt.LiveTraceRingBuffer(), trace=trace)
    assert [t["name"] for t in entry["tools_used"]] == ["lam_thay", "tim_kho"]
    assert entry["tools_used"][0]["by"] == "code"
    assert entry["tools_used"][1]["by"] == "model"
    assert entry["tools_used"][1]["args"] == {"cau_tim": "bún bò"}
    assert "Bún bò Huế" in entry["tools_used"][1]["output_preview"]


def test_llm_calls_provider_reasoning_model_config_and_citations():
    trace = AnswerTrace()
    long_excerpt = "Đại Nội Huế là hoàng cung triều Nguyễn. " * 20
    src_corpus = PackedSource(
        id=1,
        title="Đại Nội Huế",
        heading_path=("Di tích lịch sử", "Tổng quan"),
        excerpts=(long_excerpt, nl.GHI_CHU_NAM),
        source="travel/places/dai_noi.md",
    )
    src_web = PackedSource(
        id=2,
        title="Trang Huế",
        heading_path=("Web",),
        excerpts=("Thông tin giờ mở cửa cập nhật.",),
        source="https://hue.gov.vn/dai-noi",
    )
    trace.so_nguon = [src_corpus, src_web]
    trace.cited = (src_corpus, src_web)
    trace.citation_ms = 2.4
    trace.kiem_so_go = {"nac": 1, "thoi_tiet": [], "khoang_cach": [], "so_ky_tu_go": 0}
    trace.packed = PackedContext(text="[1] ...", sources=(src_corpus, src_web), input_tokens=100, document_ids=("d1",))
    trace.llm_calls = [
        {
            "route": "router",
            "model": "gpt-6-luna",
            "ms": 80.0,
            "input_tokens": 200,
            "cached_tokens": 100,
            "output_tokens": 15,
            "reasoning_tokens": 5,
            "usd": 0.0001,
        },
        {
            "route": "tro_ly_hue",
            "model": "qwen/qwen4-35b-a3b",
            "ms": 420.0,
            "input_tokens": 900,
            "cached_tokens": 0,
            "output_tokens": 180,
            "reasoning_tokens": 20,
            "usd": 0.0005,
        },
    ]
    trace.vet["llm_calls"] = [
        {"route": "router", "provider": "openai", "reasoning_effort": "low", "model": "gpt-6-luna"},
        {"route": "tro_ly_hue", "provider": "openrouter", "reasoning_effort": "medium", "model": "qwen/qwen4-35b-a3b"},
    ]

    metrics = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(trace, metrics)
    metrics.update(outcome="success", status_code=200, total_ms=520.0, model="qwen/qwen4-35b-a3b")

    state = _make_state(
        provider="openai",
        model="gpt-6-luna",
        reasoning_effort="medium",
        treatment="native_hybrid_rrf",
        rerank_active=True,
        rerank_mode="all",
        rerank_pool=12,
        planner_engine="cpsat",
        vision_enabled=True,
        tra_web=True,
    )
    entry = lt.build_chat_trace_entry(
        metrics,
        ring=lt.LiveTraceRingBuffer(enabled=True, show_text=True),
        state=state,
        trace=trace,
        provider="openai",
        request_model="gpt-6-luna",
        fallback_model="qwen/qwen4-35b-a3b",
    )

    assert len(entry["llm_calls"]) == 2
    assert entry["llm_calls"][0]["provider"] == "openai"
    assert entry["llm_calls"][0]["reasoning_effort"] == "low"
    assert entry["llm_calls"][1]["provider"] == "openrouter"
    assert entry["llm_calls"][1]["reasoning_effort"] == "medium"

    assert entry["model_config"] == {
        "provider": "openrouter",
        "model": "qwen/qwen4-35b-a3b",
        "reasoning_effort": "medium",
        "retrieval_treatment": "native_hybrid_rrf",
        "rerank_enabled": True,
        "rerank_mode": "all",
        "rerank_pool": 12,
        "planner_engine": "cpsat",
        "vision_cascade_enabled": True,
        "tra_web_enabled": True,
    }

    assert len(entry["cited_sources"]) == 2
    c1, c2 = entry["cited_sources"]
    assert (c1["index"], c1["id"], c1["title"], c1["domain"]) == (1, 1, "Đại Nội Huế", "Di tích lịch sử")
    assert c1["url"] is None and c1["article_id"] == "travel/places/dai_noi.md"
    assert len(c1["snippet"]) <= lt.MAX_CITED_SNIPPET_CHARS
    assert nl.GHI_CHU_NAM not in c1["snippet"]
    assert (c2["index"], c2["id"], c2["domain"], c2["url"]) == (2, 2, "hue.gov.vn", "https://hue.gov.vn/dai-noi")

    assert entry["citation_check"] == {
        "checked_by_code": True,
        "n_cited": 2,
        "n_context": 2,
        "n_context_initial": 2,
        "n_unique_articles": 2,
        "max_cited_id": 2,
        "citation_ms": 2.4,
        "loi_kiem": None,
        "kiem_so_go": {"nac": 1, "n_thoi_tiet": 0, "n_khoang_cach": 0, "so_ky_tu_go": 0},
    }


def test_call_log_captures_provider_and_reasoning_effort():
    log = CallLog()
    fake_agent = SimpleNamespace(
        name="hue_assistant",
        model=SimpleNamespace(provider="bedrock", model="anthropic.claude-sonnet"),
        model_settings=SimpleNamespace(reasoning=SimpleNamespace(effort="high")),
    )
    fake_response = SimpleNamespace(
        output=[],
        usage=SimpleNamespace(
            input_tokens=100,
            output_tokens=20,
            input_tokens_details=None,
            output_tokens_details=None,
        ),
    )

    async def _run():
        await log.on_llm_start(None, fake_agent, "sys", [])
        await log.on_llm_end(None, fake_agent, fake_response)

    asyncio.run(_run())
    assert log.chi_tiet[0]["provider"] == "bedrock"
    assert log.chi_tiet[0]["reasoning_effort"] == "high"
    # CallLog.calls remains unchanged (no unexpected keys)
    assert "provider" not in log.calls[0]
    assert "reasoning_effort" not in log.calls[0]


def test_sqlite_wal_roundtrip_and_api_endpoint_preserve_xray_fields(tmp_path, monkeypatch):
    fixed_date = dt.date(2026, 12, 20)
    monkeypatch.setattr(nl, "hom_nay", lambda now=None: fixed_date)

    trace = AnswerTrace()
    src = PackedSource(
        id=1,
        title="Lịch dương – âm (giờ Việt Nam)",
        heading_path=("Ngày và âm lịch Việt Nam",),
        excerpts=("Hôm nay: 20/12/2026 dương lịch.",),
        source="he-thong-lich",
    )
    trace.packed = PackedContext(text="[1] ...", sources=(src,), input_tokens=20, document_ids=("d1",))
    trace.so_nguon = [src]
    tp.nguon_lich_san(trace, "hôm nay là ngày bao nhiêu")
    trace.cited = (src,)
    trace.citation_ms = 1.1
    trace.citation_error = CitationIntegrityError("Unknown citation IDs: [9]")
    trace.llm_calls = [
        {
            "route": "tro_ly_hue",
            "model": "gpt-6-luna",
            "ms": 150.0,
            "input_tokens": 300,
            "cached_tokens": 100,
            "output_tokens": 40,
            "reasoning_tokens": 10,
            "usd": 0.0002,
        }
    ]
    trace.vet["llm_calls"] = [
        {"route": "tro_ly_hue", "provider": "openai", "reasoning_effort": "low", "model": "gpt-6-luna"}
    ]

    metrics = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(trace, metrics)
    metrics.update(turn_id="xray_rt_1", outcome="success", status_code=200, total_ms=200.0, model="gpt-6-luna")

    entry = lt.build_chat_trace_entry(
        metrics,
        ring=lt.LiveTraceRingBuffer(enabled=True, show_text=True),
        state=_make_state(reasoning_effort="low"),
        trace=trace,
        session_id="sess_xray",
        client_ip="127.0.0.1",
        raw_query="hôm nay là ngày bao nhiêu",
        assistant_answer="Hôm nay là 20/12/2026.",
    )

    db = StateSQLite(tmp_path / "xray_state.sqlite3", async_writes=False)
    try:
        db.record_trace_log(entry)
        loaded = db.list_trace_logs(limit=10)
        assert len(loaded) == 1
        rt = loaded[0]
        assert rt["model_config"] == entry["model_config"]
        assert rt["tools_used"] == entry["tools_used"]
        assert rt["llm_calls"] == entry["llm_calls"]
        assert rt["cited_sources"] == entry["cited_sources"]
        assert rt["citation_check"] == entry["citation_check"]
        assert rt["citation_check"]["loi_kiem"] == "ma_nguon_la"

        app = create_app()
        app.state.assistant_flags = AssistantFlags()
        app.state.state_db = db
        client = TestClient(app)
        resp = client.get("/api/theo_doi/traces", headers=ADMIN_HEADERS)
        assert resp.status_code == 200
        api_trace = resp.json()["traces"][0]
        assert api_trace["model_config"] == entry["model_config"]
        assert api_trace["tools_used"][0]["mo_ta"] == lt.TOOL_DESCRIPTIONS["lich_san"]
        assert "20/12/2026" in api_trace["tools_used"][0]["output_preview"]
        assert api_trace["cited_sources"] == entry["cited_sources"]
        assert api_trace["citation_check"] == entry["citation_check"]
    finally:
        db.close()


def test_image_trace_entry_enriches_vision_tool_and_llm_call():
    entry = lt.build_image_trace_entry(
        {
            "vision_cascade_decision": "escalate_vlm",
            "vision_ms": 42.0,
            "ms_xu_ly": 10.0,
            "ms_model": 320.0,
            "ms_tong": 350.0,
            "n_ung_vien": 1,
            "n_llm_calls": 1,
            "model": "gpt-6-luna",
            "outcome": "ok",
            "status_code": 200,
            "input_tokens": 200,
            "output_tokens": 30,
            "usd": 0.0001,
        },
        ring=lt.LiveTraceRingBuffer(),
        candidates=[{"id": "dai_noi", "ten": "Đại Nội Huế"}],
        calls=[{"model": "gpt-6-luna", "ms": 280.0, "input_tokens": 200, "output_tokens": 30, "usd": 0.0001}],
    )
    vtool = entry["tools_used"][0]
    assert vtool["name"] == "vision_ood_onnx"
    assert vtool["mo_ta"] == lt.TOOL_DESCRIPTIONS["vision_ood_onnx"]
    assert vtool["by"] == "code"
    assert vtool["args"] == {"decision": "escalate_vlm"}
    assert "Đại Nội Huế" in vtool["output_preview"]
    assert entry["llm_calls"][0]["provider"] == "openai"
    assert entry["llm_calls"][0]["reasoning_effort"] is None


def test_tim_kho_output_preview_shows_shown_ratio_over_8():
    import time

    from llm.assistant_parts.retrieval_tools import _record_search_trace
    from retrieval.full_corpus_context import PackedContext, PackedSource

    def _make_packed(n: int) -> PackedContext:
        sources = tuple(
            PackedSource(id=i, title=f"Bài {i}", heading_path=(), excerpts=())
            for i in range(1, n + 1)
        )
        return PackedContext(text="ctx", sources=sources, input_tokens=10)

    trace10 = AnswerTrace()
    _record_search_trace(
        trace10,
        ["chùa Thiên Mụ"],
        "code",
        True,
        None,
        _make_packed(10),
        (),
        None,
        time.perf_counter(),
        12.0,
        4.0,
    )
    out10 = trace10.vet["tools"][-1]["ket_qua"]
    assert out10.startswith("10 đoạn mới (hiện 8/10): ")
    assert "[8] Bài 8" in out10
    assert "[9]" not in out10

    trace2 = AnswerTrace()
    _record_search_trace(
        trace2,
        ["chùa Thiên Mụ"],
        "code",
        True,
        None,
        _make_packed(2),
        (),
        None,
        time.perf_counter(),
        5.0,
        2.0,
    )
    out2 = trace2.vet["tools"][-1]["ket_qua"]
    assert out2.startswith("2 đoạn mới: ")
    assert "(hiện " not in out2


def test_trace_monotonic_seq_in_sqlite_and_ram_ring(tmp_path):
    """(1) `seq` đơn điệu tăng theo thứ tự ghi, không đảo khi `ts_utc` lùi (Tsession/Esession)."""
    ring = lt.LiveTraceRingBuffer(enabled=True, show_text=True, capacity=10)
    t4 = {
        "turn_id": "t4_create",
        "session_id": "sess_t",
        "ts_utc": "2026-12-21T10:27:40.044Z",
        "kind": "chat",
        "route": "tro_ly_hue",
        "outcome": "success",
        "user_query": "Lập lịch trình du lịch Huế",
    }
    t5 = {
        "turn_id": "t5_edit",
        "session_id": "sess_t",
        "ts_utc": "2026-12-21T10:27:37.421Z",  # lùi 2,623 s
        "kind": "chat",
        "route": "tro_ly_hue",
        "outcome": "success",
        "user_query": "Thay Lăng Khải Định bằng Lăng Thiệu Trị.",
    }
    ring.record(t4)
    ring.record(t5)
    ram_rows = ring.list_traces(limit=10, session_id="sess_t")
    ram_by_id = {r["turn_id"]: r for r in ram_rows}
    assert ram_by_id["t4_create"]["seq"] < ram_by_id["t5_edit"]["seq"]
    # Input dicts are not mutated
    assert "seq" not in t4 and "seq" not in t5

    db = StateSQLite(tmp_path / "seq_order.sqlite3", async_writes=False)
    try:
        db.record_trace_log(t4)
        db.record_trace_log(t5)
        db_rows = db.list_trace_logs(limit=10, session_id="sess_t")
        db_by_id = {r["turn_id"]: r for r in db_rows}
        assert db_by_id["t4_create"]["seq"] < db_by_id["t5_edit"]["seq"]
        # Khi sắp xếp theo (seq ASC, ts_utc ASC), T4 đứng trước T5 dù ts_utc lùi.
        ordered = sorted(db_rows, key=lambda r: (r["seq"], r["ts_utc"]))
        assert [r["turn_id"] for r in ordered] == ["t4_create", "t5_edit"]
    finally:
        db.close()


def test_client_outcome_distinguishes_all_states():
    """(2) Phân biệt `client_outcome` / `client_summary` cho tr_Acx, tr_WyP, E1/E2/F3/F4, clarify, refusal, error."""
    ring = lt.LiveTraceRingBuffer(enabled=True, show_text=True)

    # 1. retracted (tr_Acx)
    t_ret = AnswerTrace()
    t_ret.citation_error = CitationIntegrityError("Grounded answer has no citation")
    m_ret = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(t_ret, m_ret)
    m_ret.update(outcome="retracted", status_code=200, route="tro_ly_hue")
    e_ret = lt.build_chat_trace_entry(m_ret, ring=ring, trace=t_ret, assistant_answer="Bạn nói mẹ ngại leo bậc.")
    assert e_ret["client_outcome"] == "retracted"
    assert e_ret["retracted_reason"] == "khong_trich_dan"
    assert "thu hồi" in e_ret["client_summary"].lower()

    # 2. lap_lich_nhap (tr_WyP)
    t_draft = AnswerTrace()
    t_draft.lap_lich_nhap = {"trang_thai": "san_sang"}
    m_draft = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(t_draft, m_draft)
    m_draft.update(outcome="lap_lich_nhap", status_code=200, route="tro_ly_hue")
    e_draft = lt.build_chat_trace_entry(m_draft, ring=ring, trace=t_draft, assistant_answer="")
    assert e_draft["client_outcome"] == "lap_lich_nhap"
    assert "xác nhận" in e_draft["client_summary"].lower()
    assert "sẵn sàng" in e_draft["client_summary"].lower()

    # 3. itinerary_unchanged (E1/E2/F3/F4: n_hanh_dong=1, n_ap=0)
    m_unchanged = new_metrics_dict(METRIC_FIELDS)
    m_unchanged.update(
        outcome="success",
        status_code=200,
        route="tro_ly_hue",
        sua_lich={"n_hanh_dong": 1, "n_ap": 0, "n_khong": 1, "the": False},
    )
    e_unchanged = lt.build_chat_trace_entry(m_unchanged, ring=ring)
    assert e_unchanged["client_outcome"] == "itinerary_unchanged"
    assert e_unchanged["sua_lich_n_hanh_dong"] == 1
    assert e_unchanged["sua_lich_n_ap"] == 0
    assert "giữ nguyên" in e_unchanged["client_summary"].lower()

    # 4. itinerary_updated (n_ap > 0)
    m_updated = new_metrics_dict(METRIC_FIELDS)
    m_updated.update(
        outcome="success",
        status_code=200,
        route="tro_ly_hue",
        sua_lich={"n_hanh_dong": 2, "n_ap": 1, "n_khong": 1, "the": False},
    )
    e_updated = lt.build_chat_trace_entry(m_updated, ring=ring)
    assert e_updated["client_outcome"] == "itinerary_updated"
    assert e_updated["sua_lich_n_ap"] == 1
    assert "1/2" in e_updated["client_summary"]

    # 5. clarify
    m_clarify = new_metrics_dict(METRIC_FIELDS)
    m_clarify.update(outcome="hoi_lai", status_code=200, route="tro_ly_hue")
    assert lt.build_chat_trace_entry(m_clarify, ring=ring)["client_outcome"] == "clarify"

    # 6. refusal
    m_refusal = new_metrics_dict(METRIC_FIELDS)
    m_refusal.update(outcome="out_of_scope", status_code=200, route="ngoai_pham_vi", refusal=True)
    assert lt.build_chat_trace_entry(m_refusal, ring=ring)["client_outcome"] == "refusal"

    # 7. error
    m_err = new_metrics_dict(METRIC_FIELDS)
    m_err.update(outcome="generation_failed", status_code=502, route="tro_ly_hue")
    assert lt.build_chat_trace_entry(m_err, ring=ring)["client_outcome"] == "error"

    # 8. answered (normal Q&A even when sua_lich fallthrough has n_hanh_dong=0 without n_ap)
    m_ans = new_metrics_dict(METRIC_FIELDS)
    m_ans.update(outcome="success", status_code=200, route="tro_ly_hue", sua_lich={"n_hanh_dong": 0})
    e_ans = lt.build_chat_trace_entry(m_ans, ring=ring, assistant_answer="Ngày 2 bạn đi Lăng Tự Đức.")
    assert e_ans["client_outcome"] == "answered"
    assert e_ans["sua_lich_n_ap"] is None


def test_citation_check_uses_full_context_and_counts_unique_articles():
    """(3) Không còn lỗi `[35]/10` (KHpKRz) và đếm đúng bài riêng (K4Ejw8)."""
    trace = AnswerTrace()
    # Vòng 1 đóng gói 10 đoạn ban đầu.
    initial_sources = tuple(
        PackedSource(
            id=i,
            title=f"Bài chung {((i - 1) % 2) + 1}",
            heading_path=("Di tích",),
            excerpts=(f"Đoạn {i}",),
            source=f"travel/bai_{((i - 1) % 2) + 1}.md",
        )
        for i in range(1, 11)
    )
    trace.packed = PackedContext(text="ctx", sources=initial_sources, input_tokens=100)
    trace.so_nguon = list(initial_sources)
    # Các vòng tìm thêm / công cụ đẩy thêm 25 đoạn (tổng 35 đoạn).
    for i in range(11, 36):
        trace.so_nguon.append(
            PackedSource(
                id=i,
                title="Vé biểu diễn" if i in (12, 14, 35) else f"Nguồn thêm {i}",
                heading_path=("Sự kiện",),
                excerpts=(f"Chi tiết {i}",),
                source="travel/ve_bieu_dien.md" if i in (12, 14, 35) else f"travel/extra_{i}.md",
            )
        )
    # Trích dẫn 6 đoạn thuộc 3 bài riêng (id=1,4 -> bai_1; id=2 -> bai_2; id=12,14,35 -> ve_bieu_dien).
    cited_ids = {1, 2, 4, 12, 14, 35}
    trace.cited = tuple(s for s in trace.so_nguon if s.id in cited_ids)
    trace.citation_ms = 0.5

    metrics = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(trace, metrics)
    assert metrics["n_context_sources"] == 10  # chỉ vòng đầu

    entry = lt.build_chat_trace_entry(metrics, ring=lt.LiveTraceRingBuffer(), state=_make_state(), trace=trace)
    cc = entry["citation_check"]
    assert cc["n_cited"] == 6
    assert cc["n_context"] == 35
    assert cc["n_context_initial"] == 10
    assert cc["n_context"] >= cc["max_cited_id"] == 35
    assert cc["n_unique_articles"] == 3

    # Bất biến an toàn: không bao giờ tự nâng giả n_context theo max_cited_id ngoài so_nguon.
    trace_bad = AnswerTrace()
    trace_bad.packed = PackedContext(text="ctx", sources=initial_sources, input_tokens=100)
    trace_bad.so_nguon = list(initial_sources)  # chỉ id 1..10
    trace_bad.cited = (
        PackedSource(id=35, title="Ngoài ngữ cảnh", heading_path=(), excerpts=(), source="travel/unknown.md"),
    )
    m_bad = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(trace_bad, m_bad)
    cc_bad = lt.build_chat_trace_entry(
        m_bad, ring=lt.LiveTraceRingBuffer(), state=_make_state(), trace=trace_bad
    )["citation_check"]
    assert cc_bad["n_context"] == 10
    assert cc_bad["n_context_initial"] == 10
    assert cc_bad["max_cited_id"] == 35
    assert cc_bad["n_unique_articles"] == 1


def test_call_log_captures_deep_fields_redacts_secrets_and_pii_and_caps_lengths():
    log = CallLog()
    fake_tool = SimpleNamespace(
        name="tim_kho",
        description="Tìm trong kho du lịch Huế " + ("d" * 400),
        params_json_schema={
            "type": "object",
            "properties": {
                "cau": {"type": "string"},
                "api_key": {"type": "string", "default": "super-secret-schema-key"},
            },
        },
    )
    fake_agent = SimpleNamespace(
        name="tro_ly_hue",
        model=SimpleNamespace(provider="openai", model="gpt-6-luna"),
        model_settings=SimpleNamespace(reasoning=SimpleNamespace(effort="medium")),
        tools=[fake_tool],
    )
    fake_sk = "sk-" + "test1234567890abcdef"
    secret_sys = (
        f"Bạn là trợ lý Huế.\n"
        f"Key {fake_sk} Bearer tok_secret_xyz "
        "email user@example.com sdt 0912345678 cccd 046099123456 card 4111-1111-1111-1111\n"
        + ("A" * 20_000)
    )
    input_items = [
        {"role": "user", "content": "Hỏi trước email a@b.co sdt 0905123456"},
        {"role": "assistant", "content": "Đáp trước"},
        {"type": "function_call_output", "call_id": "call_1", "name": "tim_kho", "output": "B" * 30_000},
        {"role": "user", "content": "C" * 30_000},
    ]
    fake_response = SimpleNamespace(
        choices=[SimpleNamespace(finish_reason="tool_calls")],
        output=[
            SimpleNamespace(type="reasoning", summary=[SimpleNamespace(text="Suy luận email test@hue.vn")]),
            SimpleNamespace(
                type="function_call",
                call_id="call_2",
                name="tim_kho",
                arguments='{"cau": "Đại Nội sk-live999999999"}',
            ),
            SimpleNamespace(
                type="message",
                content=[SimpleNamespace(text="Trả lời Bearer abc_token_999 0987654321")],
            ),
        ],
        usage=SimpleNamespace(
            input_tokens=500,
            output_tokens=100,
            input_tokens_details=SimpleNamespace(cached_tokens=200),
            output_tokens_details=SimpleNamespace(reasoning_tokens=30),
        ),
    )

    async def _run():
        await log.on_llm_start(None, fake_agent, secret_sys, input_items)
        await log.on_llm_end(None, fake_agent, fake_response)

    asyncio.run(_run())
    d = log.chi_tiet[0]
    assert d["finish_reason"] == "tool_calls"
    # System prompt capped at 16,000 and redacted
    assert len(d["system_prompt"]) == 16_000
    assert fake_sk not in d["system_prompt"]
    assert "tok_secret_xyz" not in d["system_prompt"]
    assert "user@example.com" not in d["system_prompt"]
    assert "0912345678" not in d["system_prompt"]
    assert "046099123456" not in d["system_prompt"]
    assert "4111-1111-1111-1111" not in d["system_prompt"]
    assert "[REDACTED]" in d["system_prompt"]
    assert "[EMAIL]" in d["system_prompt"]
    assert "[SDT]" in d["system_prompt"]
    assert "[ID]" in d["system_prompt"]
    assert "[THE]" in d["system_prompt"]

    # Tools schema captured, description truncated <= 300, secret key scrubbed
    ts = d["tools_schema"]
    assert len(ts) == 1 and ts[0]["name"] == "tim_kho"
    assert len(ts[0]["description"]) <= 300
    assert ts[0]["parameters"]["properties"]["api_key"] == "[REDACTED]"

    # Input items total capped at 48,000 and redacted
    total_input_chars = sum(len(it["content"]) for it in d["input_items"])
    assert total_input_chars <= 48_000
    assert "a@b.co" not in d["input_items"][0]["content"]
    assert "0905123456" not in d["input_items"][0]["content"]

    # Output items capture reasoning, function_call, message and redact secrets/PII
    outs = {it["type"]: it for it in d["output_items"]}
    assert "test@hue.vn" not in outs["reasoning"]["content"]
    assert outs["function_call"]["call_id"] == "call_2"
    assert "sk-live999999999" not in outs["function_call"]["arguments"]
    assert "abc_token_999" not in outs["message"]["content"]
    assert "0987654321" not in outs["message"]["content"]

    # CallLog.calls remains lightweight
    assert "system_prompt" not in log.calls[0]
    assert "input_items" not in log.calls[0]


def test_build_chat_trace_detail_contract_and_lightweight_summary():
    long_tool_out = "Kết quả Đại Nội Huế. " * 60  # > 1200 chars (> 600 preview cap)
    trace = AnswerTrace()
    src = _sample_packed().sources[0]
    trace.packed = _sample_packed()
    trace.so_nguon = [src]
    trace.cited = (src,)
    trace.citation_ms = 1.5
    trace.thoi_tiet = {"trang_thai": "ok"}
    trace.thoi_tiet_noi = None
    trace.thoi_tiet_kiem = []
    trace.tools.append({"name": "lich_san", "ms": 0.5, "by": "code"})
    vet_tool(trace, "lich_san", by="code", tham_so={"cau_hoi": "hôm nay"}, ket_qua="22/12/2026")
    trace.tools.append({"name": "tim_kho", "ms": 25.0, "by": "model", "n_new": 3})
    vet_tool(trace, "tim_kho", by="model", tham_so={"queries": ["Đại Nội"]}, ket_qua=long_tool_out[:600])
    trace.llm_calls = [
        {
            "route": "tro_ly_hue",
            "model": "gpt-6-luna",
            "ms": 150.0,
            "input_tokens": 1000,
            "cached_tokens": 400,
            "output_tokens": 30,
            "reasoning_tokens": 5,
            "usd": 0.0002,
        },
        {
            "route": "tro_ly_hue",
            "model": "gpt-6-luna",
            "ms": 250.0,
            "input_tokens": 1500,
            "cached_tokens": 1000,
            "output_tokens": 80,
            "reasoning_tokens": 10,
            "usd": 0.0003,
        },
    ]
    trace.vet["llm_calls"] = [
        {
            "route": "tro_ly_hue",
            "agent": "tro_ly_hue",
            "model": "gpt-6-luna",
            "provider": "openai",
            "reasoning_effort": "medium",
            "finish_reason": "tool_calls",
            "system_prompt": "SYS PROMPT SECRET",
            "tools_schema": [{"name": "tim_kho", "description": "Tìm kho", "parameters": {"type": "object"}}],
            "input_items": [
                {"role": "user", "type": None, "name": None, "call_id": None, "content": "Hỏi giờ Đại Nội?"}
            ],
            "output_items": [
                {
                    "type": "function_call",
                    "call_id": "fc_1",
                    "name": "tim_kho",
                    "arguments": '{"queries":["Đại Nội"]}',
                    "content": None,
                }
            ],
        },
        {
            "route": "tro_ly_hue",
            "agent": "tro_ly_hue",
            "model": "gpt-6-luna",
            "provider": "openai",
            "reasoning_effort": "medium",
            "finish_reason": "stop",
            "system_prompt": "SYS PROMPT SECRET",
            "tools_schema": [{"name": "tim_kho", "description": "Tìm kho", "parameters": {"type": "object"}}],
            "input_items": [
                {"role": "user", "type": None, "name": None, "call_id": None, "content": "Câu trước"},
                {"role": "assistant", "type": None, "name": None, "call_id": None, "content": "Đáp trước"},
                {
                    "role": None,
                    "type": "function_call_output",
                    "name": "tim_kho",
                    "call_id": "fc_1",
                    "content": long_tool_out,
                },
                {"role": "user", "type": None, "name": None, "call_id": None, "content": "Hỏi giờ Đại Nội?"},
            ],
            "output_items": [
                {
                    "type": "message",
                    "call_id": None,
                    "name": None,
                    "arguments": None,
                    "content": "Đại Nội mở cửa từ 7h00.",
                }
            ],
        },
    ]

    metrics = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(trace, metrics)
    metrics.update(turn_id="deep_1", outcome="success", status_code=200, total_ms=450.0, model="gpt-6-luna")

    entry = lt.build_chat_trace_entry(
        metrics,
        ring=lt.LiveTraceRingBuffer(),
        state=_make_state(),
        trace=trace,
        raw_query="Hỏi giờ Đại Nội?",
    )
    # Lightweight summary MUST NOT contain heavy detail
    assert "system_prompt" not in json.dumps(entry)
    assert "input_items" not in entry
    assert "tools_schema" not in entry

    detail = lt.build_chat_trace_detail(entry, metrics, trace=trace)
    assert detail["trace_id"] == "deep_1"
    assert detail["available"] is True
    assert detail["summary_totals"]["input_tokens"] == 2500
    assert detail["summary_totals"]["cached_tokens"] == 1400
    assert len(detail["llm_steps"]) == 2
    assert detail["llm_steps"][0]["step"] == 1
    assert detail["llm_steps"][0]["system_prompt"] == "SYS PROMPT SECRET"
    assert detail["llm_steps"][1]["finish_reason"] == "stop"

    # Timeline merges pre-tool -> llm_call 1 -> tool_call (with full >600 chars output) -> llm_call 2
    kinds = [(it["kind"], it["name"]) for it in detail["agent_timeline"]]
    assert kinds == [
        ("tool_call", "lich_san"),
        ("llm_call", "tro_ly_hue"),
        ("tool_call", "tim_kho"),
        ("llm_call", "tro_ly_hue"),
    ]
    tk_item = detail["agent_timeline"][2]
    assert tk_item["call_id"] == "fc_1"
    assert len(tk_item["output_full"]) > 600

    # Context budget has 5 segments and cache hit pct
    cb = detail["context_budget"]
    assert cb["total_input_tokens"] == 2500
    assert cb["cached_tokens"] == 1400
    assert cb["cache_hit_pct"] == 56.0
    assert [s["key"] for s in cb["segments"]] == [
        "system_prompt",
        "tools_schema",
        "history",
        "tool_results",
        "user_query",
    ]
    assert cb["segments"][3]["chars"] == len(long_tool_out)

    # Decision audit has route, web_gate, guardrails (3 required), retrieval
    da = detail["decision_audit"]
    assert da["route"] == "tro_ly_hue"
    assert da["web_gate"]["triggered"] is False
    assert {g["name"] for g in da["guardrails"]} == {"citation_check", "so_thoi_tiet", "thoi_tiet_noi"}
    assert da["retrieval"]["mode"] == "native_hybrid_rrf"
    assert "rerank_applied" in da["retrieval"] and "n_docs" in da["retrieval"]


def test_sqlite_trace_details_zlib_roundtrip_old_db_safe_and_prune_100(tmp_path):
    import sqlite3
    import zlib

    db_path = tmp_path / "old_schema.sqlite3"
    # Simulate an old database with existing trace_logs schema but without trace_details table
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        "CREATE TABLE trace_logs ("
        "turn_id TEXT PRIMARY KEY, session_id TEXT, client_ip TEXT, ts_utc TEXT NOT NULL, "
        "kind TEXT NOT NULL, route TEXT, outcome TEXT, status_code INTEGER, git_sha TEXT, "
        "total_ms REAL, usd REAL, input_tokens INTEGER, output_tokens INTEGER, feedback TEXT, "
        "payload_json TEXT NOT NULL)"
    )
    conn.commit()
    conn.close()

    db = StateSQLite(db_path, async_writes=False)
    try:
        # Insert 105 detail rows; only newest 100 should remain
        for i in range(105):
            db.record_trace_detail(
                f"tr_{i:03d}",
                {"trace_id": f"tr_{i:03d}", "available": True, "payload": "Huế " * 50},
            )
        # Verify zlib compression in DB directly
        raw_blob = db._conn.execute(
            "SELECT detail_gz FROM trace_details WHERE trace_id = ?",
            ("tr_104",),
        ).fetchone()[0]
        decompressed = json.loads(zlib.decompress(bytes(raw_blob)).decode("utf-8"))
        assert decompressed["trace_id"] == "tr_104"

        count = db._conn.execute("SELECT COUNT(*) FROM trace_details").fetchone()[0]
        assert count == 100
        assert db.get_trace_detail("tr_000") is None
        assert db.get_trace_detail("tr_004") is None
        assert db.get_trace_detail("tr_104")["available"] is True

        # Verify clear_trace_logs also clears trace_details
        db.clear_trace_logs()
        assert db._conn.execute("SELECT COUNT(*) FROM trace_details").fetchone()[0] == 0
    finally:
        db.close()

    # RAM detail ring buffer also caps at 100
    ring = lt.LiveTraceRingBuffer(enabled=True, show_text=True)
    for i in range(105):
        ring.record_detail(f"rm_{i:03d}", {"trace_id": f"rm_{i:03d}", "available": True})
    assert ring.get_detail("rm_000") is None
    assert ring.get_detail("rm_004") is None
    assert ring.get_detail("rm_104") == {"trace_id": "rm_104", "available": True}


def test_detail_endpoint_200_404_403_and_traces_list_lightweight(tmp_path):
    db = StateSQLite(tmp_path / "detail_api.sqlite3", async_writes=False)
    ring = lt.LiveTraceRingBuffer(enabled=True, show_text=True)
    try:
        app = create_app()
        app.state.assistant_flags = AssistantFlags()
        app.state.state_db = db
        app.state.live_traces = ring

        trace = AnswerTrace()
        trace.vet["llm_calls"] = [
            {
                "route": "tro_ly_hue",
                "agent": "tro_ly_hue",
                "model": "gpt-6-luna",
                "provider": "openai",
                "system_prompt": "BÍ MẬT SYSTEM PROMPT",
                "tools_schema": [],
                "input_items": [{"role": "user", "type": None, "name": None, "call_id": None, "content": "hi"}],
                "output_items": [
                    {"type": "message", "call_id": None, "name": None, "arguments": None, "content": "chào"}
                ],
            }
        ]
        metrics = new_metrics_dict(METRIC_FIELDS)
        metrics.update(turn_id="ep_1", outcome="success", status_code=200, total_ms=100.0, model="gpt-6-luna")
        lt.record_chat_live_trace(app.state, metrics, trace=trace, raw_query="hi", assistant_answer="chào")

        client = TestClient(app)
        # /traces list must be lightweight (no system_prompt)
        list_resp = client.get("/api/theo_doi/traces", headers=ADMIN_HEADERS)
        assert list_resp.status_code == 200
        assert "system_prompt" not in list_resp.text
        assert "BÍ MẬT SYSTEM PROMPT" not in list_resp.text

        # /detail 200
        det_resp = client.get("/api/theo_doi/traces/ep_1/detail", headers=ADMIN_HEADERS)
        assert det_resp.status_code == 200
        det = det_resp.json()
        assert det["trace_id"] == "ep_1"
        assert det["available"] is True
        assert det["llm_steps"][0]["system_prompt"] == "BÍ MẬT SYSTEM PROMPT"

        # /detail 404
        miss_resp = client.get("/api/theo_doi/traces/khong_ton_tai/detail", headers=ADMIN_HEADERS)
        assert miss_resp.status_code == 404
        assert miss_resp.json()["available"] is False

        # /detail 403
        bad_resp = client.get(
            "/api/theo_doi/traces/ep_1/detail",
            headers={td.MONITORING_KEY_HEADER: "sai-khoa-hoan-toan"},
        )
        assert bad_resp.status_code == 403
    finally:
        db.close()
