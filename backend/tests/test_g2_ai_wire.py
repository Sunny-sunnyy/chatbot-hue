"""Unit & integration tests (0 USD, 0 torch) for Gói 2 AI wiring (`HueRerank-Mini` + `HueVision-OOD`)."""

from __future__ import annotations

import copy
import io
import json
import logging
import math
import re
import subprocess
import sys
import time
from pathlib import Path
from types import ModuleType, SimpleNamespace

import numpy as np
import pytest
import yaml
from api.app import _init_image_route, _reset_app_state, create_app
from api.routes.chat_metrics import METRIC_FIELDS, copy_trace_metrics, new_metrics_dict
from api.routes.images import IMAGE_METRIC_FIELDS
from core.schema import ComponentNotReadyError, RetrievalConfigurationError, RetrievalDependencyError, RetrievedDocument
from core.settings_loader import (
    VALID_IMAGE_REJECTION_MODES,
    apply_env_overrides,
    load_settings,
    validate_phase6_settings,
)
from embedding.full_corpus import (
    XLMR_BOS_ID,
    XLMR_EOS_ID,
    XLMR_MASK_ID,
    XLMR_PAD_ID,
    XLMR_UNK_ID,
    encode_xlmr_pair_sentencepiece,
    map_sp_id_to_xlmr,
)
from fastapi.testclient import TestClient
from llm import image_recognition as ir
from llm.assistant_parts.trace import AnswerTrace
from llm.vision_cascade import (
    VisionCascade,
    VisionCascadeResult,
    combine_ood_score,
    compute_fdbd,
    compute_knn_margin,
    compute_knn_pos,
    compute_neg_energy,
    compute_vim,
    parse_preprocess_config,
    preprocess_image_bytes,
)
from PIL import Image
from reranking.onnx_reranker import (
    OnnxCrossEncoderReranker,
    find_onnx_rerank_paths,
    should_rerank_query,
)
from retrieval.full_corpus import (
    FullCorpusRetrievalService,
    _init_reranker_runner,
    _resolve_rerank_options,
)
from test_full_corpus_retrieval import _make_memory_hybrid_service

REPO_ROOT = Path(__file__).resolve().parents[2]


def _main_data_dir() -> Path:
    try:
        common = subprocess.check_output(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=REPO_ROOT,
            text=True,
            timeout=5,
        ).strip()
        cand = Path(common).parent / "data"
        if cand.is_dir():
            return cand
    except (OSError, subprocess.SubprocessError):
        pass
    return REPO_ROOT / "data"


REAL_RERANK_DIR = (
    _main_data_dir()
    / "anh_huan_luyen_2026-11-24"
    / "ket_qua_vast_2026-12-17"
    / "models_onnx_v2"
    / "rr_v2_all9887_ens3_kl_mmse_denoise"
)
REAL_VISION_DIR = (
    _main_data_dir()
    / "anh_huan_luyen_2026-11-24"
    / "ket_qua_vast_2026-12-17"
    / "models_onnx_v2"
    / "dinov3b_lpft_lora16"
)


class _WordSP:
    def encode(self, text: str, out_type: type = int) -> list[int]:
        assert out_type is int
        return [10 + (ord(tok[0]) % 100) for tok in text.split()]


def _jpeg_bytes(size: tuple[int, int] = (48, 36), color: tuple[int, int, int] = (204, 102, 51)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="JPEG", quality=95)
    return buf.getvalue()


def _png_bytes(size: tuple[int, int] = (32, 32), color: tuple[int, int, int] = (255, 128, 0)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, format="PNG")
    return buf.getvalue()


# ---------- 1. Shared XLM-R pair tokenizer & ONNX reranker ----------


def test_xlmr_pair_tokenizer_mapping_and_longest_first():
    assert [map_sp_id_to_xlmr(i) for i in (0, 1, 2, 3, 99)] == [XLMR_UNK_ID, XLMR_BOS_ID, XLMR_EOS_ID, 4, 100]
    sp = _WordSP()
    empty_ids, empty_mask = encode_xlmr_pair_sentencepiece(sp, [], max_length=16)
    assert empty_ids.shape == (0, 0) and empty_mask.shape == (0, 0)
    with pytest.raises(ValueError, match="max_length"):
        encode_xlmr_pair_sentencepiece(sp, [("a", "b")], max_length=3)

    ids, mask = encode_xlmr_pair_sentencepiece(sp, [("a <mask>", "b"), ("a b c", "d e f g")], max_length=16)
    assert ids.dtype == np.int64 and mask.dtype == np.int64
    q0_tok = 11 + (ord("a") % 100)
    d0_tok = 11 + (ord("b") % 100)
    assert ids[0, :7].tolist() == [XLMR_BOS_ID, q0_tok, XLMR_MASK_ID, XLMR_EOS_ID, XLMR_EOS_ID, d0_tok, XLMR_EOS_ID]
    assert (ids[0, mask[0] == 0] == XLMR_PAD_ID).all()

    # Budget = 9 - 4 = 5; query=4, doc=4 -> tie-break drops from query first (q=2, d=3).
    t_ids, _ = encode_xlmr_pair_sentencepiece(sp, [("a b c d", "e f g h")], max_length=9)
    row = t_ids[0].tolist()
    sep = row.index(XLMR_EOS_ID)
    assert len(row) == 9 and sep - 1 == 2 and row[sep : sep + 2] == [XLMR_EOS_ID, XLMR_EOS_ID]
    assert len(row) - (sep + 2) - 1 == 3

    # Query much shorter than doc -> only doc is truncated.
    t2, _ = encode_xlmr_pair_sentencepiece(sp, [("a", "b c d e f g")], max_length=8)
    assert t2[0].tolist()[1] == q0_tok and t2[0].tolist()[2:4] == [XLMR_EOS_ID, XLMR_EOS_ID] and len(t2[0]) == 8


def test_find_onnx_rerank_paths_priority_and_safety(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    d = tmp_path / "rr"
    d.mkdir()
    (d / "sentencepiece.bpe.model").write_bytes(b"sp")
    (d / "reranker_fp32.onnx").write_bytes(b"fp32")
    monkeypatch.delenv("HUE_RERANK_ONNX_FILE", raising=False)
    monkeypatch.setenv("HUE_RERANK_ONNX_DIR", str(d))
    assert find_onnx_rerank_paths()[0].name == "reranker_fp32.onnx"

    (d / "reranker_int8_gather_only.onnx").write_bytes(b"go")
    assert find_onnx_rerank_paths()[0].name == "reranker_int8_gather_only.onnx"

    (d / "reranker_int8_all_pc.onnx").write_bytes(b"pc")
    assert find_onnx_rerank_paths()[0].name == "reranker_int8_all_pc.onnx"

    assert find_onnx_rerank_paths(model_file="reranker_fp32.onnx")[0].name == "reranker_fp32.onnx"
    for bad in ("../escape.onnx", "/abs/model.onnx", "sub\\model.onnx"):
        with pytest.raises(ValueError, match="HUE_RERANK_ONNX_FILE"):
            find_onnx_rerank_paths(model_file=bad)
    with pytest.raises(FileNotFoundError):
        find_onnx_rerank_paths(onnx_dir=tmp_path / "missing")


def test_should_rerank_query_modes():
    assert should_rerank_query("So sánh Đại Nội và Lăng Tự Đức", "off", is_comparative=True) is False
    assert should_rerank_query("Huế", "all") is True
    assert should_rerank_query("Đại Nội Huế mở cửa mấy giờ?", "complex_only") is False
    assert should_rerank_query("So sánh Lăng Minh Mạng và Lăng Tự Đức", "complex_only") is True
    assert should_rerank_query("Đại Nội", "complex_only", is_comparative=True) is True
    assert should_rerank_query("Đi Huế hai ngày trời mưa nên ăn gì và đi đâu gần sông Hương", "complex_only") is True
    with pytest.raises(ValueError, match="rerank_mode"):
        should_rerank_query("Huế", "invalid")


def test_onnx_reranker_load_order_sort_restore_arena_and_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    model_f = tmp_path / "reranker_int8_all_pc.onnx"
    tok_f = tmp_path / "sentencepiece.bpe.model"
    model_f.write_bytes(b"onnx")
    tok_f.write_bytes(b"sp")

    events: list[tuple] = []
    batch_widths: list[int] = []
    state = {"nan": False, "bad_shape": False, "sleep": 0.0, "has_tti": True}

    class _Opts:
        def __init__(self) -> None:
            self.intra_op_num_threads = 0
            self.inter_op_num_threads = 0
            self.graph_optimization_level = None
            self.enable_cpu_mem_arena = False

    class _Sess:
        def __init__(self, path: str, sess_options: _Opts, providers: list[str]) -> None:
            assert providers == ["CPUExecutionProvider"]
            assert sess_options.enable_cpu_mem_arena is True
            assert sess_options.intra_op_num_threads == 2 and sess_options.inter_op_num_threads == 1
            events.append(("session", path))

        def get_inputs(self):
            names = ["input_ids", "attention_mask"] + (["token_type_ids"] if state["has_tti"] else [])
            return [SimpleNamespace(name=n) for n in names]

        def get_outputs(self):
            return [SimpleNamespace(name="logits")]

        def run(self, out_names, feed):
            assert out_names == ["logits"]
            if state["sleep"]:
                time.sleep(state["sleep"])
            ids = feed["input_ids"]
            mask = feed["attention_mask"]
            batch_widths.append(int(ids.shape[1]))
            if state["bad_shape"]:
                return [np.zeros((ids.shape[0], 2), dtype=np.float32)]
            # Score deterministically = number of active tokens (distinct per doc length).
            scores = mask.sum(axis=1, dtype=np.float32)[:, None]
            if state["nan"]:
                scores[0, 0] = np.nan
            return [scores]

    class _SP(_WordSP):
        def __init__(self, model_file: str) -> None:
            events.append(("sp", model_file))

    fake_ort = ModuleType("onnxruntime")
    fake_ort.SessionOptions = _Opts  # type: ignore[attr-defined]
    fake_ort.GraphOptimizationLevel = SimpleNamespace(ORT_ENABLE_ALL=99)  # type: ignore[attr-defined]
    fake_ort.InferenceSession = _Sess  # type: ignore[attr-defined]
    fake_spm = ModuleType("sentencepiece")
    fake_spm.SentencePieceProcessor = _SP  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "onnxruntime", fake_ort)
    monkeypatch.setitem(sys.modules, "sentencepiece", fake_spm)
    monkeypatch.setenv("HUE_OMP_THREADS", "2")

    rr = OnnxCrossEncoderReranker(model_f, tok_f, batch_size=2, max_length=64, sort_by_length=True)
    assert rr.score_documents("q", []) == []
    docs = [
        RetrievedDocument("a#0", 0.0, "w1 w2 w3 w4 w5", {}),
        RetrievedDocument("b#0", 0.0, "w1", {}),
        RetrievedDocument("c#0", 0.0, "w1 w2 w3", {}),
        RetrievedDocument("d#0", 0.0, "w1 w2", {}),
        RetrievedDocument("e#0", 0.0, "w1 w2 w3 w4", {}),
    ]
    scores = rr.score_documents("q", docs)
    assert [e[0] for e in events] == ["session", "sp"]
    # Batches sorted by length: (1,2), (3,4), (5) -> strictly increasing padded widths!
    assert batch_widths[0] < batch_widths[1] < batch_widths[2]
    # Original order restored: [5, 1, 3, 2, 4] + 1 query token + 4 special tokens = [10, 6, 8, 7, 9].
    assert scores == [10.0, 6.0, 8.0, 7.0, 9.0]

    state["nan"] = True
    with pytest.raises(ComponentNotReadyError):
        rr.warm_up()
    state["nan"] = False
    state["bad_shape"] = True
    with pytest.raises(RetrievalDependencyError):
        rr.score_documents("q", docs[:1])
    state["bad_shape"] = False
    state["sleep"] = 0.03
    with pytest.raises(TimeoutError):
        rr.score_documents("q", docs, timeout_s=0.02)
    state["sleep"] = 0.0
    rr.close()
    assert rr._session is None and rr._sp is None

    # Missing model fails closed on warm_up.
    missing = OnnxCrossEncoderReranker(tmp_path / "nope.onnx", tok_f)
    with pytest.raises(ComponentNotReadyError):
        missing.warm_up()
    assert "torch" not in sys.modules


def test_retrieval_service_rerank_1rpc_2rpc_comparative_and_fail_open():
    class _StubReranker:
        def __init__(self) -> None:
            self.calls: list[tuple[str, list[str]]] = []
            self.mode = "reverse"
            self.closed = False

        def score_documents(self, query: str, documents, *, timeout_s=None):
            self.calls.append((query, [d.id for d in documents]))
            if self.mode == "boom":
                raise RuntimeError("ort crash")
            if self.mode == "timeout":
                raise TimeoutError("slow")
            if self.mode == "tie":
                return [1.0] * len(documents)
            return [float(i + 1) for i in range(len(documents))]

        def close(self) -> None:
            self.closed = True

    for server_rrf in (False, True):
        base_svc, _, _ = _make_memory_hybrid_service(server_side_rrf=server_rrf)
        base_res = base_svc.search("Cà phê Huế")
        base_ids = [d.id for d in base_res.documents]
        assert base_res.trace.rerank_status == "not_applicable"
        assert base_res.trace.counts["rerank_applied"] == 0 and "rerank" not in base_res.trace.stages
        base_svc.close()

        stub = _StubReranker()
        svc, _, _ = _make_memory_hybrid_service(server_side_rrf=server_rrf)
        svc = FullCorpusRetrievalService(
            candidate=svc.candidate,
            retrieval_treatment=svc.retrieval_treatment,
            reranker="onnx_minilm",
            dense_runner=svc.dense_runner,
            sparse_state=svc.sparse_state,
            vocabulary_index=svc.vocabulary_index,
            client=svc.client,
            candidate_pool=10,
            server_side_rrf=server_rrf,
            reranker_runner=stub,
            rerank_pool=2,
            rerank_mode="all",
        )
        # Pool=2 reorders only first 2 docs (reversed), keeping doc #3 in place.
        res = svc.search("Cà phê Huế")
        assert [d.id for d in res.documents] == [base_ids[1], base_ids[0], *base_ids[2:]]
        assert res.trace.rerank_status == "ok" and res.trace.counts["rerank_applied"] == 1
        assert len(res.trace.stages["rerank"]) == len(res.documents)
        assert len(stub.calls[0][1]) == 2

        # Tie preserves original rank order.
        stub.mode = "tie"
        assert [d.id for d in svc.search("Cà phê Huế").documents] == base_ids

        # Runtime error & timeout fail open to RRF.
        stub.mode = "boom"
        res_err = svc.search("Cà phê Huế")
        assert [d.id for d in res_err.documents] == base_ids and res_err.trace.rerank_status == "fallback_rrf"
        stub.mode = "timeout"
        res_to = svc.search("Cà phê Huế")
        assert [d.id for d in res_to.documents] == base_ids and res_to.trace.rerank_status == "timeout_fallback_rrf"
        svc.close()
        assert stub.closed is True

    # comparative_split reranks ONCE after merge (not per sub-query), both search() and search_batch().
    stub_c = _StubReranker()
    raw_svc, _, _ = _make_memory_hybrid_service(comparative_split=True, batch_embed=True)
    comp_svc = FullCorpusRetrievalService(
        candidate=raw_svc.candidate,
        retrieval_treatment=raw_svc.retrieval_treatment,
        reranker="onnx_minilm",
        dense_runner=raw_svc.dense_runner,
        sparse_state=raw_svc.sparse_state,
        vocabulary_index=raw_svc.vocabulary_index,
        client=raw_svc.client,
        candidate_pool=10,
        comparative_split=True,
        batch_embed=True,
        reranker_runner=stub_c,
        rerank_pool=10,
        rerank_mode="complex_only",
    )
    q_comp = "So sánh CỦI Coffee và RÚ Coffee"
    res_c = comp_svc.search(q_comp)
    assert res_c.trace.counts["comparative_split"] == 1 and res_c.trace.counts["rerank_applied"] == 1
    assert len(stub_c.calls) == 1 and stub_c.calls[0][0] == q_comp

    # Simple short query skipped under complex_only.
    res_simple = comp_svc.search("Cà phê Huế")
    assert res_simple.trace.rerank_status == "skipped_mode" and len(stub_c.calls) == 1

    # search_batch mixing comparative + simple: reranker runs only once for comparative.
    stub_c.calls.clear()
    batch = comp_svc.search_batch([q_comp, "Cà phê Huế"])
    assert len(stub_c.calls) == 1 and batch[0].trace.counts["rerank_applied"] == 1
    assert batch[1].trace.rerank_status == "skipped_mode"

    # search_many when first query is skipped & second is reranked preserves rerank_applied=1 / status="ok" (Giỏ 1.3).
    stub_c.calls.clear()
    many = comp_svc.search_many(["Cà phê Huế", q_comp])
    assert many.trace.counts["rerank_applied"] == 1 and many.trace.rerank_status == "ok"

    # search_many when first is skipped & second fails open propagates fallback status.
    stub_c.mode = "boom"
    many_fb = comp_svc.search_many(["Cà phê Huế", q_comp])
    assert many_fb.trace.counts["rerank_applied"] == 0 and many_fb.trace.rerank_status == "fallback_rrf"
    stub_c.mode = "timeout"
    many_to = comp_svc.search_many(["Cà phê Huế", q_comp])
    assert many_to.trace.counts["rerank_applied"] == 0 and many_to.trace.rerank_status == "timeout_fallback_rrf"
    comp_svc.close()


def test_rerank_option_resolution_and_startup_fail_closed():
    assert _resolve_rerank_options(
        "none",
        {"rerank_enabled": False},
        rerank_enabled=None,
        rerank_mode=None,
        rerank_pool=None,
        rerank_timeout_s=None,
    ) == (False, "none", "off", 12, 1.5)
    assert _resolve_rerank_options(
        "none",
        {"rerank_enabled": True, "rerank_mode": "off"},
        rerank_enabled=None,
        rerank_mode=None,
        rerank_pool=None,
        rerank_timeout_s=None,
    ) == (True, "onnx_minilm", "all", 12, 1.5)
    assert _resolve_rerank_options(
        "onnx_minilm", {}, rerank_enabled=True, rerank_mode="complex_only", rerank_pool=15, rerank_timeout_s=2.0
    ) == (True, "onnx_minilm", "complex_only", 15, 2.0)
    # Fail-closed when reranker="onnx_minilm" conflicts with rerank_enabled=False (no silent downgrade, Giỏ 1.4).
    with pytest.raises(RetrievalConfigurationError, match="Conflicting"):
        _resolve_rerank_options(
            "onnx_minilm",
            load_settings(validate_private_paths=False)["full_corpus_runtime"],
            rerank_enabled=None,
            rerank_mode=None,
            rerank_pool=None,
            rerank_timeout_s=None,
        )
    with pytest.raises(RetrievalConfigurationError, match="Conflicting"):
        _resolve_rerank_options(
            "onnx_minilm", {}, rerank_enabled=None, rerank_mode="all", rerank_pool=12, rerank_timeout_s=1.5
        )
    with pytest.raises(RetrievalConfigurationError):
        _resolve_rerank_options(
            "none", {}, rerank_enabled=True, rerank_mode="bad", rerank_pool=12, rerank_timeout_s=1.5
        )
    with pytest.raises(RetrievalConfigurationError):
        _resolve_rerank_options(
            "none", {}, rerank_enabled=True, rerank_mode="all", rerank_pool=True, rerank_timeout_s=1.5
        )  # type: ignore[arg-type]

    # Non-finite timeout_s rejected across all 3 boundaries (Giỏ 2.1).
    for bad_t in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError, match="timeout_s"):
            VisionCascade("/tmp", timeout_s=bad_t)
        with pytest.raises(ValueError, match="timeout_s"):
            OnnxCrossEncoderReranker("/tmp/m.onnx", "/tmp/t.model").score_documents("q", ["d"], timeout_s=bad_t)
        base_s, _, _ = _make_memory_hybrid_service()
        try:
            with pytest.raises(RetrievalConfigurationError, match="rerank_timeout_s"):
                FullCorpusRetrievalService(
                    candidate=base_s.candidate,
                    retrieval_treatment=base_s.retrieval_treatment,
                    reranker="none",
                    dense_runner=base_s.dense_runner,
                    sparse_state=base_s.sparse_state,
                    vocabulary_index=base_s.vocabulary_index,
                    client=base_s.client,
                    rerank_timeout_s=bad_t,
                )
        finally:
            base_s.close()

    closed = {"dense": False, "client": False, "runner": False}

    class _Dense:
        def close(self) -> None:
            closed["dense"] = True

    class _Client:
        def close(self) -> None:
            closed["client"] = True

    class _BadRR:
        def load(self) -> None:
            return None

        def warm_up(self) -> None:
            raise ComponentNotReadyError("bad")

        def close(self) -> None:
            closed["runner"] = True

    with pytest.raises(RetrievalDependencyError):
        _init_reranker_runner({}, _BadRR(), _Dense(), _Client())
    assert closed["dense"] is True and closed["client"] is True and closed["runner"] is False

    # chat_metrics carries rerank_ms & rerank_applied without PII.
    m = new_metrics_dict(METRIC_FIELDS)
    copy_trace_metrics(AnswerTrace(rerank_ms=12.4, rerank_applied=True), m)
    assert m["rerank_ms"] == 12.4 and m["rerank_applied"] is True


@pytest.mark.skipif(
    not (REAL_RERANK_DIR / "reranker_int8_all_pc.onnx").is_file(),
    reason="local reranker_int8_all_pc.onnx not present",
)
def test_real_onnx_reranker_int8_all_pc_integration():
    model_p, tok_p = find_onnx_rerank_paths(onnx_dir=REAL_RERANK_DIR)
    assert model_p.name == "reranker_int8_all_pc.onnx"
    rr = OnnxCrossEncoderReranker(model_p, tok_p, intra_op_num_threads=2, batch_size=8, max_length=256)
    try:
        warm = rr.warm_up()
        assert math.isfinite(warm)
        query = "Đại Nội Huế nằm ở đâu và có gì nổi bật?"
        rel_doc = RetrievedDocument(
            "heritages/dn.md#0",
            0.0,
            "Đại Nội Huế (Hoàng thành Huế) là trung tâm di tích triều Nguyễn với Ngọ Môn và Điện Thái Hòa.",
            {},
        )
        irrel_doc = RetrievedDocument(
            "foods/x.md#0",
            0.0,
            "Công thức pha cà phê lạnh với sữa đặc và đá viên trong ly thủy tinh cao.",
            {},
        )
        s_ab = rr.score_documents(query, [rel_doc, irrel_doc])
        s_ba = rr.score_documents(query, [irrel_doc, rel_doc])
        assert s_ab[0] > s_ab[1]
        assert math.isclose(s_ab[0], s_ba[1], rel_tol=1e-4, abs_tol=1e-4)
        assert math.isclose(s_ab[1], s_ba[0], rel_tol=1e-4, abs_tol=1e-4)
        assert "torch" not in sys.modules
    finally:
        rr.close()


# ---------- 2. Vision OOD cascade (`HueVision-OOD`) ----------


def test_vision_preprocess_and_ood_math():
    assert parse_preprocess_config({"preprocess": {"resize": [336, 336], "norm": "siglip"}}) == ((336, 336), "siglip")
    assert parse_preprocess_config({"meta": {"preprocess": {"resize": [224, 224], "norm": "imagenet"}}}) == (
        (224, 224),
        "imagenet",
    )
    with pytest.raises(ValueError, match="norm"):
        parse_preprocess_config({"preprocess": {"resize": [224, 224], "norm": "unknown"}})

    raw = _png_bytes((20, 20), (255, 0, 128))
    pv_sig = preprocess_image_bytes(raw, (336, 336), "siglip")
    assert pv_sig.shape == (1, 3, 336, 336) and pv_sig.dtype == np.float32
    assert np.isclose(pv_sig[0, 0, 0, 0], 1.0, atol=1e-4)
    assert np.isclose(pv_sig[0, 1, 0, 0], -1.0, atol=1e-4)
    pv_img = preprocess_image_bytes(raw, (224, 224), "imagenet")
    assert pv_img.shape == (1, 3, 224, 224) and np.isclose(pv_img[0, 0, 0, 0], (1.0 - 0.485) / 0.229, atol=1e-4)

    logits = np.array([10.0, 2.0, -1.0], dtype=np.float32)
    assert math.isclose(
        compute_neg_energy(logits, 1.0), 10.0 + math.log(1 + math.exp(-8) + math.exp(-11)), rel_tol=1e-6
    )
    emb = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    pos = np.array([[1.0, 0.0, 0.0], [0.8, 0.6, 0.0], [0.6, 0.8, 0.0], [0.0, 1.0, 0.0]], dtype=np.float32)
    ood = np.array([[0.5, 0.866, 0.0], [0.2, 0.98, 0.0], [0.1, 0.995, 0.0]], dtype=np.float32)
    assert math.isclose(compute_knn_pos(emb, pos, k=3), 0.6, abs_tol=1e-6)
    assert math.isclose(compute_knn_margin(emb, pos, ood, k=1), 0.5, abs_tol=1e-6)
    assert math.isclose(compute_knn_margin(emb, pos, ood, k=3), (2.4 / 3.0) - (0.8 / 3.0), abs_tol=1e-5)
    assert math.isclose(compute_knn_margin(emb, pos, ood, k=10), (2.4 / 4.0) - (0.8 / 3.0), abs_tol=1e-5)

    sub = np.stack([np.eye(3, dtype=np.float32), -np.eye(3, dtype=np.float32)], axis=1)  # (3, 2, 3)
    mu = np.zeros(3, dtype=np.float32)
    assert compute_fdbd(emb, logits, sub, train_mean=mu, scale=1.0) > compute_fdbd(
        emb, np.array([1.1, 1.0, 1.0], dtype=np.float32), sub, train_mean=mu, scale=1.0
    )
    ns = np.array([[0.0], [0.0], [1.0]], dtype=np.float32)
    assert math.isclose(
        compute_vim(np.array([1.0, 0.0, 2.0], dtype=np.float32), logits, mu, ns, 3.0),
        compute_neg_energy(logits, 1.0) - 6.0,
        abs_tol=1e-5,
    )

    # Phase 1 combined_z vs Phase 2 oof_fusion (dict & list LogReg).
    feats = {"energy": 14.0, "knn_margin": 0.5, "fdbd": 2.0}
    c_p1 = {
        "ood": {"combined_z_stats": {"energy": {"mean": 10.0, "std": 2.0}, "knn_margin": {"mean": 0.3, "std": 0.1}}}
    }
    assert combine_ood_score(feats, c_p1) == ("combined_z", pytest.approx(2.0))
    c_p2_dict = {
        "oof_fusion": {
            "name": "lr_v2",
            "weights": {"energy": 0.5, "fdbd": 1.0},
            "stats": {"energy": {"mean": 10.0, "std": 2.0}},
            "intercept": -1.0,
        }
    }
    assert combine_ood_score(feats, c_p2_dict) == ("lr_v2", pytest.approx(2.0))
    c_p2_prob = {
        "oof_fusion": {
            "features": ["energy", "fdbd"],
            "coef": [0.5, 1.0],
            "mean": [10.0, 0.0],
            "std": [2.0, 1.0],
            "intercept": -1.0,
            "output": "prob",
        }
    }
    assert combine_ood_score(feats, c_p2_prob) == ("oof_fusion", pytest.approx(1.0 / (1.0 + math.exp(-2.0))))


def _write_fake_vision_dir(
    root: Path,
    *,
    resize: tuple[int, int] = (224, 224),
    norm: str = "imagenet",
    oof_fusion: dict | None = None,
) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "model_fp32.onnx").write_bytes(b"onnx")
    ids = np.array(["dai_noi", "aeon_mall_hue", "chua_thien_mu"])
    trong_55 = np.array([True, False, True], dtype=bool)
    pos_emb = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]], dtype=np.float16)
    ood_emb = np.array([[-1.0, 0.0, 0.0]], dtype=np.float16)
    sub = np.eye(3, dtype=np.float16)[:, None, :]
    np.savez_compressed(
        root / "gallery.npz",
        pos_emb=pos_emb,
        pos_y=np.array([0, 1, 2], dtype=np.int32),
        ood_emb=ood_emb,
        ids=ids,
        trong_55=trong_55,
        subcenters=sub,
    )
    calib: dict = {
        "schema_version": "huevision_calib_v2",
        "preprocess": {"resize": resize, "norm": norm},
        "meta": {"energy_temp": 1.0, "scale": 1.0},
        "temperature_scaling": {"temperature": 1.0},
        "ood": {"combined_z_stats": {"knn_margin": {"mean": 0.0, "std": 1.0}}},
        "scrc": {"tau_reject_fnr03": -0.5, "alpha_0.05": {"p_thresh_lac": 0.2, "tau_accept_scrc": 0.5}},
    }
    if oof_fusion is not None:
        calib["oof_fusion"] = oof_fusion
    (root / "calibration.json").write_text(json.dumps(calib), encoding="utf-8")


def test_vision_cascade_three_branches_absorbing_class_and_fp32_cast(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    vdir = tmp_path / "vis"
    _write_fake_vision_dir(
        vdir,
        resize=(336, 336),
        norm="siglip",
        oof_fusion={"features": ["knn_margin_k1", "knn_margin_k3", "fdbd"], "coef": [1.0, 0.0, 0.0], "intercept": 0.0},
    )
    next_out = {
        "emb": np.array([[1.0, 0.0, 0.0]], dtype=np.float32),
        "logits": np.array([[8.0, 0.0, 0.0]], dtype=np.float32),
    }
    seen_shapes: list[tuple] = []

    class _Opts:
        intra_op_num_threads = 0
        inter_op_num_threads = 0
        graph_optimization_level = None
        enable_cpu_mem_arena = False

    class _Sess:
        def __init__(self, path, sess_options, providers):
            assert providers == ["CPUExecutionProvider"]

        def get_inputs(self):
            return [SimpleNamespace(name="pixel_values")]

        def get_outputs(self):
            return [
                SimpleNamespace(name="embedding"),
                SimpleNamespace(name="logits"),
                SimpleNamespace(name="patch_tokens"),
            ]

        def run(self, out_names, feed):
            assert out_names == ["embedding", "logits"]
            seen_shapes.append(tuple(feed["pixel_values"].shape))
            return [next_out["emb"].copy(), next_out["logits"].copy()]

    fake_ort = ModuleType("onnxruntime")
    fake_ort.SessionOptions = _Opts  # type: ignore[attr-defined]
    fake_ort.GraphOptimizationLevel = SimpleNamespace(ORT_ENABLE_ALL=99)  # type: ignore[attr-defined]
    fake_ort.InferenceSession = _Sess  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "onnxruntime", fake_ort)

    vc = VisionCascade(vdir)
    vc.warm_up()
    assert seen_shapes[0] == (1, 3, 336, 336)
    assert vc._pos_emb.dtype == np.float32 and vc._ood_emb.dtype == np.float32 and vc._subcenters is not None
    assert vc._subcenters.dtype == np.float32

    jpg = _jpeg_bytes()
    names = {"dai_noi": "Đại Nội Huế", "chua_thien_mu": "Chùa Thiên Mụ"}
    # 1) direct_accept (trong_55=True, set_size=1, ood_score=2.0 >= 0.5)
    r_acc = vc.predict(jpg, name_by_id=names)
    assert r_acc.decision == "direct_accept" and r_acc.top_id == "dai_noi" and r_acc.top_name == "Đại Nội Huế"

    # 2) Absorbing class (aeon_mall_hue, trong_55=False): confident set_size=1 -> direct_reject!
    next_out["emb"] = np.array([[0.0, 1.0, 0.0]], dtype=np.float32)
    next_out["logits"] = np.array([[0.0, 9.0, 0.0]], dtype=np.float32)
    r_abs = vc.predict(jpg, name_by_id=names)
    assert r_abs.decision == "direct_reject" and r_abs.trong_55 is False and r_abs.top_name is None

    # 3) Low OOD score -> direct_reject
    next_out["emb"] = np.array([[-1.0, 0.0, 0.0]], dtype=np.float32)
    next_out["logits"] = np.array([[1.0, 1.0, 0.0]], dtype=np.float32)
    r_rej = vc.predict(jpg, name_by_id=names)
    assert r_rej.decision == "direct_reject"

    # 4) Uncertain middle (set_size=2, ood_score=0.0 in (-0.5, 0.5)) -> escalate_vlm
    next_out["emb"] = np.array([[0.0, 0.0, 0.0]], dtype=np.float32)
    next_out["logits"] = np.array([[2.0, 2.0, -5.0]], dtype=np.float32)
    r_esc = vc.predict(jpg, name_by_id=names)
    assert r_esc.decision == "escalate_vlm"

    # 5) Defensive: trong_55=True id missing from name_by_id -> escalate_vlm
    next_out["emb"] = np.array([[1.0, 0.0, 0.0]], dtype=np.float32)
    next_out["logits"] = np.array([[8.0, 0.0, 0.0]], dtype=np.float32)
    assert vc.predict(jpg, name_by_id={"chua_thien_mu": "Chùa Thiên Mụ"}).decision == "escalate_vlm"

    # 6) Startup fail-closed on NaN, emb_dim mismatch, and unknown OOD feature (Giỏ 1.2 & 2.3).
    next_out["logits"] = np.array([[np.nan, 0.0, 0.0]], dtype=np.float32)
    with pytest.raises(ComponentNotReadyError):
        vc.warm_up()
    next_out["logits"] = np.array([[1.0, 0.0, 0.0]], dtype=np.float32)
    next_out["emb"] = np.array([[1.0, 0.0, 0.0, 0.0]], dtype=np.float32)  # dim 4 != gallery dim 3
    with pytest.raises(ComponentNotReadyError):
        vc.warm_up()
    next_out["emb"] = np.array([[1.0, 0.0, 0.0]], dtype=np.float32)
    vc.close()
    assert vc._session is None and vc._scorer_spec is None

    vdir_bad_feat = tmp_path / "vis_bad_feat"
    _write_fake_vision_dir(vdir_bad_feat, oof_fusion={"features": ["neco_unknown_feat"], "coef": [1.0]})
    with pytest.raises(ComponentNotReadyError):
        VisionCascade(vdir_bad_feat).warm_up()

    with pytest.raises(ValueError, match="features"):
        combine_ood_score({"a": 1.0, "b": 2.0}, {"oof_fusion": {"features": "ab", "coef": [1.0, 1.0]}})
    with pytest.raises(ComponentNotReadyError):
        VisionCascade(tmp_path / "absent").warm_up()


def test_image_route_cascade_decisions_fail_open_and_startup_fail_closed(caplog, tmp_path: Path):
    assert set(ir.CHE_DO_TU_CHOI) == set(VALID_IMAGE_REJECTION_MODES)
    ds = [{"id": "dai_noi", "ten": "Đại Nội Huế"}]
    Out = ir.kieu_dau_ra(ds, che_do_tu_choi="conformal_cascade")
    assert set(Out.model_fields) == {"ung_vien", "khong_nhan_ra"}

    # _init_image_route fails closed when vision_cascade_enabled=True and model dir is missing.
    app_init = create_app()
    _reset_app_state(app_init)
    app_init.state.generator = SimpleNamespace(responses_model="gpt-6-luna")
    cfg = copy.deepcopy(load_settings(validate_private_paths=False))
    ds_file = tmp_path / "ds.json"
    ds_file.write_text(json.dumps(ds), encoding="utf-8")
    cfg["anh"]["danh_sach"] = str(ds_file)
    cfg["anh"]["vision_cascade_enabled"] = True
    cfg["anh"]["vision_onnx_dir"] = str(tmp_path / "missing_vision")
    _init_image_route(app_init, cfg)
    assert app_init.state.anh is None

    vlm_calls = {"n": 0}

    class _FakeGen:
        model = "gpt-6-luna"

        async def _run(self, agent, items, call_log, timeout):
            vlm_calls["n"] += 1
            call_log.calls.append({"input_tokens": 100, "output_tokens": 10, "usd": 0.0001, "model": "gpt-6-luna"})
            return SimpleNamespace(final_output=Out(ung_vien=["dai_noi"], khong_nhan_ra=False))

    class _FakeCascade:
        timeout_s = 0.05

        def __init__(self, mode: str) -> None:
            self.mode = mode

        def predict(self, jpeg: bytes, *, name_by_id=None) -> VisionCascadeResult:
            if self.mode == "error":
                raise RuntimeError("ort err")
            if self.mode == "timeout":
                time.sleep(0.15)
            if self.mode == "accept":
                return VisionCascadeResult("direct_accept", "dai_noi", "Đại Nội Huế", True, 1, "lr", 2.5, 1.0)
            return VisionCascadeResult("direct_reject", "aeon_mall_hue", None, False, 1, "lr", 2.5, 1.0)

    def _call(cascade_obj):
        caplog.clear()
        vlm_calls["n"] = 0
        app = create_app()
        app.state.generator = _FakeGen()
        app.state.anh = {
            "danh_sach": ds,
            "agent": SimpleNamespace(),
            "cascade": cascade_obj,
            "che_do_tu_choi": "conformal_cascade",
            "max_bytes": 100_000,
            "max_pixels": 1_000_000,
            "canh_dai": 1024,
            "timeout": 10,
        }
        with caplog.at_level(logging.INFO, logger="chat"):
            resp = TestClient(app).post(
                "/api/anh/ung_vien", content=_jpeg_bytes(), headers={"content-type": "image/jpeg"}
            )
        line = next(r.message for r in caplog.records if r.message.startswith("anh_metrics "))
        return resp, json.loads(line.split("anh_metrics ", 1)[1]), line

    r_acc, m_acc, raw_line = _call(_FakeCascade("accept"))
    assert r_acc.status_code == 200 and r_acc.json() == {
        "ung_vien": [{"id": "dai_noi", "ten": "Đại Nội Huế"}],
        "khong_nhan_ra": False,
    }
    for hidden in ("ood_score", "set_size", "trong_55", "score_name"):
        assert hidden not in json.dumps(r_acc.json())
    assert "Đại Nội" not in raw_line and tuple(m_acc.keys()) == IMAGE_METRIC_FIELDS
    assert (
        m_acc["vision_cascade_decision"] == "direct_accept"
        and m_acc["n_llm_calls"] == 0
        and m_acc["usd"] == 0.0
        and vlm_calls["n"] == 0
    )

    r_rej, m_rej, _ = _call(_FakeCascade("reject"))
    assert r_rej.status_code == 200 and r_rej.json() == {"ung_vien": [], "khong_nhan_ra": True}
    assert m_rej["vision_cascade_decision"] == "direct_reject" and m_rej["n_llm_calls"] == 0 and vlm_calls["n"] == 0

    for mode in ("error", "timeout"):
        r_fb, m_fb, _ = _call(_FakeCascade(mode))
        assert r_fb.status_code == 200 and m_fb["vision_cascade_decision"] == "escalate_vlm" and vlm_calls["n"] == 1

    _, m_off, _ = _call(None)
    assert m_off["vision_cascade_decision"] == "off" and vlm_calls["n"] == 1


@pytest.mark.skipif(
    not (REAL_VISION_DIR / "calibration.json").is_file() or not (REAL_VISION_DIR / "gallery.npz").is_file(),
    reason="local Phase 1 vision calibration/gallery not present",
)
def test_vision_cascade_loads_real_phase1_calibration_schema(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    vdir = tmp_path / "real_vis"
    vdir.mkdir()
    (vdir / "model_fp32.onnx").write_bytes(b"stub")
    for fname in ("calibration.json", "gallery.npz", "vim_params.npz"):
        (vdir / fname).symlink_to(REAL_VISION_DIR / fname)

    class _Opts:
        intra_op_num_threads = 0
        inter_op_num_threads = 0
        graph_optimization_level = None
        enable_cpu_mem_arena = False

    class _Sess:
        def __init__(self, *a, **kw):
            pass

        def get_inputs(self):
            return [SimpleNamespace(name="pixel_values")]

        def get_outputs(self):
            return [SimpleNamespace(name="embedding"), SimpleNamespace(name="logits")]

        def run(self, out_names, feed):
            return [np.zeros((1, 768), dtype=np.float32), np.zeros((1, 93), dtype=np.float32)]

    fake_ort = ModuleType("onnxruntime")
    fake_ort.SessionOptions = _Opts  # type: ignore[attr-defined]
    fake_ort.GraphOptimizationLevel = SimpleNamespace(ORT_ENABLE_ALL=99)  # type: ignore[attr-defined]
    fake_ort.InferenceSession = _Sess  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "onnxruntime", fake_ort)

    vc = VisionCascade(vdir)
    vc.warm_up()
    assert len(vc._ids) == 93 and int(vc._trong_55.sum()) == 55
    assert vc._pos_emb.dtype == np.float32 and vc._vim is not None
    res = vc.predict(_jpeg_bytes())
    assert res.decision in ("direct_accept", "direct_reject", "escalate_vlm") and res.score_name == "combined_z"
    vc.close()


# ---------- 3. Config & deploy invariants ----------


def test_settings_yaml_and_compose_keep_new_toggles_off():
    settings_path = REPO_ROOT / "backend" / "config" / "settings.yaml"
    lines = settings_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) < 60
    raw = yaml.safe_load(settings_path.read_text(encoding="utf-8"))
    rt = raw["full_corpus_runtime"]
    assert (
        rt["reranker"] == "none"
        and rt["rerank_enabled"] is False
        and rt["rerank_mode"] == "off"
        and rt["rerank_pool"] == 12
    )
    assert raw["anh"]["vision_cascade_enabled"] is False and raw["anh"]["che_do_tu_choi"] == "tu_do_truoc"
    assert raw["anh"]["timeout"] == 30
    assert "../data/" not in json.dumps(rt)
    assert "vision_onnx_dir" not in raw["anh"]

    compose = yaml.safe_load(
        (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/compose.yml").read_text(encoding="utf-8")
    )
    env = compose["services"]["app"]["environment"]
    assert env["HUE_RERANK_ENABLED"] == "${HUE_RERANK_ENABLED:-false}"
    assert env["HUE_RERANK_MODE"] == "${HUE_RERANK_MODE:-off}"
    assert env["HUE_RERANK_POOL"] == "${HUE_RERANK_POOL:-12}"
    assert env["HUE_RERANK_ONNX_DIR"] == "${HUE_RERANK_ONNX_DIR:-/app/models/reranker}"
    assert env["HUE_VISION_CASCADE_ENABLED"] == "${HUE_VISION_CASCADE_ENABLED:-false}"
    assert env["HUE_VISION_ONNX_DIR"] == "${HUE_VISION_ONNX_DIR:-/app/models/vision-ood}"
    assert env["HUE_SQLITE_ASYNC_WRITES"] == "${HUE_SQLITE_ASYNC_WRITES:-0}"
    assert env["HUE_PLANNER_ENGINE"] == "${HUE_PLANNER_ENGINE:-greedy_v2}"
    assert env["HUE_RETRIEVAL_TREATMENT"] == "${HUE_RETRIEVAL_TREATMENT:-dense_bm25_rrf}"
    assert env["HUE_RETRIEVAL_SERVER_RRF"] == "${HUE_RETRIEVAL_SERVER_RRF:-false}"
    assert env["HUE_RETRIEVAL_COMPARATIVE_SPLIT"] == "${HUE_RETRIEVAL_COMPARATIVE_SPLIT:-false}"
    assert env["HUE_UI_CARDS_ENABLED"] == "${HUE_UI_CARDS_ENABLED:-false}"
    # 4 biến A2a an toàn giữ mặc định 0 trong compose.yml (Guide 4 bật = 1); EARLY_EXIT giữ ngoài compose.
    for a2a_var in ("HUE_WEB_HTTP_POOL", "HUE_SERPER_CACHE", "HUE_WEB_SPOTLIGHTING", "HUE_WEB_SPECULATIVE"):
        assert env[a2a_var] == f"${{{a2a_var}:-0}}"
    assert compose["services"]["app"]["stop_grace_period"] == "45s"

    # Không chèn đè cờ tắt vĩnh viễn/chưa duyệt và bí mật A5 (nạp qua env_file hue.khoa.env).
    for unapproved_or_secret in (
        "HUE_WEB_EARLY_EXIT_LUU_TRU",
        "HUE_RETRIEVAL_BATCH_EMBED",
        "OPENROUTER_API_KEY",
        "HUE_FALLBACK_MODEL",
        "HUE_CB_ENABLED",
    ):
        assert unapproved_or_secret not in env


def test_guide4_hue_env_template_keys_are_consumed_by_compose_and_valid():
    compose_raw = (REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/compose.yml").read_text(encoding="utf-8")
    compose_vars = set(re.findall(r"\$\{([A-Z0-9_]+)(?::[?-][^}]*)?\}", compose_raw))
    guide4 = (REPO_ROOT / "deploy/03_mang_va_may_chu/guide/4_keo_goi_va_bat_he_thong.md").read_text(encoding="utf-8")
    match = re.search(r"cat > /srv/hue/hue\.env <<EOF\n(.*?)\nEOF", guide4, re.DOTALL)
    assert match is not None, "Không tìm thấy khối mẫu /srv/hue/hue.env trong Guide 4"
    # Heredoc `<<EOF` không bọc nháy: cấm backtick / `$(...)` để tránh bash thực thi khi copy-paste.
    assert "`" not in match.group(1) and "$(" not in match.group(1)
    template_env: dict[str, str] = {}
    for line in match.group(1).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        key, val = stripped.split("=", 1)
        template_env[key] = val
    extra = sorted(set(template_env) - compose_vars)
    assert not extra, f"Biến thừa không được compose.yml đọc: {extra}"
    expected_nhip3 = {
        "HUE_SQLITE_ASYNC_WRITES": "1",
        "HUE_PLANNER_ENGINE": "cpsat",
        "HUE_RETRIEVAL_TREATMENT": "native_hybrid_rrf",
        "HUE_RETRIEVAL_SERVER_RRF": "true",
        "HUE_RETRIEVAL_COMPARATIVE_SPLIT": "true",
        "HUE_RERANK_ENABLED": "true",
        "HUE_RERANK_MODE": "all",
        "HUE_RERANK_POOL": "12",
        "HUE_RERANK_ONNX_DIR": "/app/models/reranker",
        "HUE_VISION_CASCADE_ENABLED": "true",
        "HUE_VISION_ONNX_DIR": "/app/models/vision-ood",
        "HUE_UI_CARDS_ENABLED": "true",
        "HUE_WEB_HTTP_POOL": "1",
        "HUE_SERPER_CACHE": "1",
        "HUE_WEB_SPOTLIGHTING": "1",
        "HUE_WEB_SPECULATIVE": "1",
    }
    for key, expected in expected_nhip3.items():
        assert template_env.get(key) == expected, f"Guide 4 {key}={template_env.get(key)!r} != {expected!r}"
    # Mọi biến literal trong mẫu hue.env phải qua apply_env_overrides + validate_phase6_settings (fail-closed).
    cfg = copy.deepcopy(load_settings(validate_private_paths=False))
    literal_env = {k: v for k, v in template_env.items() if not v.startswith("${")}
    apply_env_overrides(cfg, literal_env)
    validate_phase6_settings(cfg)
    assert cfg["full_corpus_runtime"]["reranker"] == "none"
    assert cfg["full_corpus_runtime"]["retrieval_treatment"] == "native_hybrid_rrf"
    assert cfg["assistant"]["planner_engine"] == "cpsat"
