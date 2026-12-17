"""Unit test nhẹ ($0, không cần model ONNX/Qdrant/mạng) cho 2 script đo cổng G2."""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import bench_r60_rerank as br  # noqa: E402
import do_vmhwm_onnx as dv  # noqa: E402


class _FakeSentencePiece:
    def __init__(self, vocab: dict[str, int]) -> None:
        self._vocab = vocab

    def encode(self, text: str, out_type: type = int) -> list[int]:
        assert out_type is int
        return [self._vocab.get(tok, 0) for tok in text.split()]


def _clean_env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT / "backend")
    env["HF_HUB_OFFLINE"] = "1"
    return env


def test_dcg_idcg_ndcg_exact_and_edge_cases() -> None:
    qrel = {"a": 2, "b": 0, "c": 1}
    assert br.dcg_at_k([2, 0, 1], k=3) == pytest.approx(3.0 / math.log2(2) + 1.0 / math.log2(4))
    assert br.idcg_at_k(qrel, k=3) == pytest.approx(3.0 / math.log2(2) + 1.0 / math.log2(3))
    assert br.ndcg_at_k(["a", "b", "c"], qrel, k=3) == pytest.approx(3.5 / (3.0 + 1.0 / math.log2(3)))
    assert br.ndcg_at_k(["a", "c"], qrel, k=10) == pytest.approx(1.0)
    assert br.ndcg_at_k([], qrel, k=10) == 0.0
    assert br.ndcg_at_k(["a"], {"a": 0}, k=10) == 0.0
    # Fixed IDCG nhỏ hơn DCG mới: không kẹp vs kẹp <= 1.0.
    raw = br.ndcg_at_k(["a", "c"], qrel, k=3, fixed_idcg=3.0)
    assert raw > 1.0
    assert br.ndcg_at_k(["a", "c"], qrel, k=3, fixed_idcg=3.0, clamp_fixed=True) == 1.0
    with pytest.raises(ValueError):
        br.dcg_at_k([1], k=0)
    with pytest.raises(ValueError):
        br.idcg_at_k(qrel, k=0)


def test_condensed_ndcg_filters_unjudged_before_cutoff() -> None:
    qrel = {"j1": 2, "j2": 1}
    ranked = ["u1", "u2", "j1", "u3", "j2"]
    assert br.ndcg_at_k(ranked, qrel, k=2) == 0.0
    assert br.condensed_ndcg_at_k(ranked, qrel, k=2) == pytest.approx(1.0)
    assert br.condensed_ndcg_at_k(["u1", "u2"], qrel, k=2) == 0.0


def test_mrr_and_recall_at_k() -> None:
    qrel = {"d1": 0, "d2": 1, "d3": 2, "d4": 2}
    assert br.mrr_at_k(["d1", "d2", "d3"], qrel, k=10, min_rel=1) == pytest.approx(0.5)
    assert br.mrr_at_k(["d1", "d2", "d3"], qrel, k=10, min_rel=2) == pytest.approx(1.0 / 3.0)
    assert br.mrr_at_k(["d1", "d2"], qrel, k=10, min_rel=2) == 0.0
    assert br.mrr_at_k(["d1"] * 10 + ["d3"], qrel, k=10, min_rel=1) == 0.0
    assert br.recall_at_k(["d1", "d2", "d3"], qrel, k=3, min_rel=1) == pytest.approx(2.0 / 3.0)
    assert br.recall_at_k(["d1", "d2", "d3"], qrel, k=3, min_rel=2) == pytest.approx(0.5)
    assert br.recall_at_k(["d1"], {"d1": 0}, k=5, min_rel=1) == 0.0


def test_sensitivity_bounds_fixed_monotonic_and_recomp_can_drop_at_tail() -> None:
    # 1 đoạn rel=2 ở hạng 1 (nDCG=1.0) + 1 đoạn chưa chấm ở hạng 10 -> recomputed all_2 giảm nhẹ < 1.0,
    # trong khi fixed_idcg luôn đơn điệu all_0 <= all_1 <= all_2 và bản kẹp giữ <= 1.0.
    qrel = {"gold": 2, **{f"z{i}": 0 for i in range(2, 10)}}
    ranked = ["gold", *(f"z{i}" for i in range(2, 10)), "unj"]
    bounds = br.sensitivity_bounds(ranked, qrel, k=10)
    assert bounds["recomputed_idcg"]["all_0"] == pytest.approx(1.0)
    assert bounds["recomputed_idcg"]["all_2"] < bounds["recomputed_idcg"]["all_0"]
    assert bounds["fixed_idcg"]["all_0"] < bounds["fixed_idcg"]["all_1"] < bounds["fixed_idcg"]["all_2"]
    assert bounds["fixed_idcg"]["all_2"] > 1.0
    assert bounds["fixed_idcg_clamped"]["all_2"] == pytest.approx(1.0)

    # Khi tất cả đã chấm: mọi biên bằng nhau.
    full = br.sensitivity_bounds(["gold", "z2"], qrel, k=2)
    for kind in ("recomputed_idcg", "fixed_idcg", "fixed_idcg_clamped"):
        assert full[kind]["all_0"] == pytest.approx(full[kind]["all_1"])
        assert full[kind]["all_1"] == pytest.approx(full[kind]["all_2"])


def test_merge_ext_qrels_immutability_and_validation() -> None:
    orig = {"R01": {"c1": 2}, "R52": {"c2": 1}}
    ext_payload = {
        "judgments_h3_15": [
            {"query_id": "R01", "chunk_id": "c_new", "llm_rel": 2},
            {"query_id": "R01", "chunk_id": "c1", "llm_rel": 2},  # trùng giống hệt -> bỏ qua
        ],
        "judgment_candidate_16th_R52": {"query_id": "R52", "chunk_id": "c_r52", "llm_rel": 0},
    }
    merged, added = br.merge_ext_qrels(orig, ext_payload, include_r52_candidate=False)
    assert added == 1
    assert "c_new" not in orig["R01"]
    assert merged["R01"] == {"c1": 2, "c_new": 2}
    assert "c_r52" not in merged["R52"]

    merged16, added16 = br.merge_ext_qrels(orig, ext_payload, include_r52_candidate=True)
    assert added16 == 2
    assert merged16["R52"]["c_r52"] == 0

    with pytest.raises(ValueError, match="conflicts"):
        br.merge_ext_qrels(orig, {"judgments_h3_15": [{"query_id": "R01", "chunk_id": "c1", "llm_rel": 0}]})
    with pytest.raises(ValueError, match="Invalid ext llm_rel"):
        br.merge_ext_qrels(orig, {"judgments_h3_15": [{"query_id": "R01", "chunk_id": "x", "llm_rel": 3}]})


def test_evaluate_rankings_slices_ext_and_gate_g2() -> None:
    queries = [
        {"id": "Q1", "category": "direct_fact", "question": "q1"},
        {"id": "Q2", "category": "comparative", "question": "q2"},
        {"id": "Q3", "category": "multi_source", "question": "q3"},
    ]
    orig = {
        "Q1": {"a1": 2, "a2": 0},
        "Q2": {"b1": 2, "b2": 0},
        "Q3": {"c1": 2, "c2": 0},
    }
    ext = {
        "Q1": {"a1": 2, "a2": 0},
        "Q2": {"b1": 2, "b2": 0, "b_new": 2},
        "Q3": {"c1": 2, "c2": 0},
    }
    base_rank = {"Q1": ["a1", "a2"], "Q2": ["b2", "b_new", "b1"], "Q3": ["c2", "c1"]}
    base = br.evaluate_rankings(queries, base_rank, orig, qrels_ext=ext, k=2)
    assert base["qrels_orig"]["unjudged_of_600"] == 1
    assert base["qrels_orig"]["total_slots"] == 6
    assert base["qrels_orig"]["by_slice"]["comparative"]["n"] == 1
    assert base["qrels_orig"]["by_slice"]["non_comparative"]["n"] == 2
    assert base["llm_judged_ext_recomputed_idcg"]["unjudged_of_600"] == 0
    assert (
        base["qrels_orig"]["ndcg10"]
        < base["llm_judged_ext_recomputed_idcg"]["ndcg10"]
        < base["llm_judged_ext_fixed_idcg"]["ndcg10"]
    )

    # Cải thiện tổng thể nhưng tụt direct_fact -> cổng G2 phải FAIL.
    drop_df_rank = {"Q1": ["a2", "a1"], "Q2": ["b1", "b_new"], "Q3": ["c1", "c2"]}
    drop_df = br.evaluate_rankings(queries, drop_df_rank, orig, qrels_ext=ext, k=2, baseline_result=base)
    assert drop_df["vs_baseline"]["qrels_orig"]["gate_g2_quality"]["pass_direct_fact_no_drop"] is False
    assert drop_df["vs_baseline"]["qrels_orig"]["gate_g2_quality"]["pass"] is False

    # Giữ nguyên direct_fact và đưa đúng b1, c1 lên đầu -> cổng G2 PASS.
    good_rank = {"Q1": ["a1", "a2"], "Q2": ["b1", "b_new"], "Q3": ["c1", "c2"]}
    good = br.evaluate_rankings(queries, good_rank, orig, qrels_ext=ext, k=2, baseline_result=base)
    assert good["vs_baseline"]["qrels_orig"]["gate_g2_quality"]["pass"] is True

    with pytest.raises(ValueError, match="Duplicate chunk_id"):
        br.evaluate_rankings(queries, {**base_rank, "Q1": ["a1", "a1"]}, orig, k=2)
    with pytest.raises(KeyError, match="Missing ranking"):
        br.evaluate_rankings(queries, {"Q1": ["a1"]}, orig, k=2)


def test_round_robin_merge_entries_and_candidate_io(tmp_path: Path) -> None:
    s1 = [{"chunk_id": "a", "score": 0.9}, {"chunk_id": "b", "score": 0.8}, {"chunk_id": "c", "score": 0.7}]
    s2 = [{"chunk_id": "b", "score": 0.95}, {"chunk_id": "d", "score": 0.85}]
    merged = br.round_robin_merge_entries([s1, s2], limit=3)
    assert [m["chunk_id"] for m in merged] == ["a", "b", "d"]

    queries = [{"id": "Q1", "category": "direct_fact", "question": "Hỏi?"}]
    cands = {
        "Q1": [
            {"chunk_id": "c1", "rank": 1, "score": 0.5, "text": "Đoạn 1", "source": "s", "title": "t"}
        ]
    }
    for suffix in (".jsonl", ".json"):
        p = tmp_path / f"cache{suffix}"
        br.save_candidates(p, queries, cands, {"pool": 30})
        loaded, meta = br.load_candidates(p, ["Q1"], require_text=True)
        assert loaded["Q1"][0]["text"] == "Đoạn 1"
        if suffix == ".json":
            assert meta["pool"] == 30

    bad = tmp_path / "bad.jsonl"
    bad.write_text(json.dumps({"query_id": "Q1", "candidates": [{"chunk_id": "c1"}, {"chunk_id": "c1"}]}) + "\n")
    with pytest.raises(ValueError, match="Duplicate candidate"):
        br.load_candidates(bad, ["Q1"])

    notext = tmp_path / "notext.json"
    notext.write_text(json.dumps([{"id": "Q1", "candidates": [{"chunk_id": "c1"}]}]))
    assert br.load_candidates(notext, ["Q1"], require_text=False)[0]["Q1"][0]["text"] == ""
    with pytest.raises(ValueError, match="Missing candidate text"):
        br.load_candidates(notext, ["Q1"], require_text=True)


def test_encode_xlmr_pair_sentencepiece_and_truncation() -> None:
    sp = _FakeSentencePiece({"bos": 1, "eos": 2, "a": 10, "b": 20, "c": 30, "d": 40})
    ids, mask = br.encode_xlmr_pair_sentencepiece(
        sp,
        [("a <mask> unk", "b bos"), ("", "")],
        max_length=16,
    )
    assert ids.dtype == np.int64 and mask.dtype == np.int64
    assert ids[0].tolist() == [0, 11, 250001, 3, 2, 2, 21, 0, 2]
    assert mask[0].tolist() == [1] * 9
    assert ids[1].tolist() == [0, 2, 2, 2, 1, 1, 1, 1, 1]
    assert mask[1].tolist() == [1, 1, 1, 1, 0, 0, 0, 0, 0]

    # Đối chiếu cắt O(1) với vòng lặp chuẩn `longest_first` (hòa cắt `q` trước).
    for lq in range(12):
        for ld in range(12):
            for max_len in range(4, 20):
                q, d = list(range(lq)), list(range(100, 100 + ld))
                got_q, got_d = br._truncate_longest_first(q, d, max_len - 4)
                exp_q, exp_d = list(q), list(d)
                while len(exp_q) + len(exp_d) > max_len - 4:
                    if len(exp_q) >= len(exp_d):
                        exp_q.pop()
                    else:
                        exp_d.pop()
                assert (got_q, got_d) == (exp_q, exp_d)

    empty_ids, empty_mask = br.encode_xlmr_pair_sentencepiece(sp, [], max_length=16)
    assert empty_ids.shape == (0, 0) and empty_mask.shape == (0, 0)
    with pytest.raises(ValueError):
        br.encode_xlmr_pair_sentencepiece(sp, [("a", "b")], max_length=3)

    # Đối chứng check_tokenizer_parity (giả lập HF khớp và lệch).
    def _fake_hf_match(qs, ds, **_kw):
        out_ids, out_mask = br.encode_xlmr_pair_sentencepiece(sp, list(zip(qs, ds)), max_length=16)
        return {"input_ids": out_ids, "attention_mask": out_mask}

    rep_ok = br.check_tokenizer_parity(sp, _fake_hf_match, [("a", "b"), ("c", "d")], max_length=16)
    assert rep_ok["exact_match_pairs"] == 2 and rep_ok["token_id_mismatches"] == 0

    def _fake_hf_diff(qs, ds, **_kw):
        out_ids, out_mask = br.encode_xlmr_pair_sentencepiece(sp, list(zip(qs, ds)), max_length=16)
        out_ids[0, 1] += 7
        return {"input_ids": out_ids, "attention_mask": out_mask}

    rep_bad = br.check_tokenizer_parity(sp, _fake_hf_diff, [("a", "b")], max_length=16)
    assert rep_bad["token_id_mismatches"] == 1 and rep_bad["max_token_id_diff"] == 7


def test_private_eval_guard_and_symlink(tmp_path: Path) -> None:
    ok_path = tmp_path / "ok.json"
    assert br.reject_sealed_path(ok_path) == ok_path
    with pytest.raises(ValueError, match="sealed"):
        br.reject_sealed_path(tmp_path / "SEALED_eval.json")
    target = tmp_path / "sealed_dir" / "secret.json"
    target.parent.mkdir()
    target.write_text("{}", encoding="utf-8")
    link = tmp_path / "innocent.json"
    link.symlink_to(target)
    with pytest.raises(ValueError, match="sealed"):
        br.reject_sealed_path(link)


def test_protected_output_and_model_spec(tmp_path: Path) -> None:
    inp = tmp_path / "input.json"
    inp.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="protected"):
        br.guard_output_path(tmp_path / "qrels_R60.json", (inp,), "out")
    with pytest.raises(ValueError, match="protected"):
        br.guard_output_path(tmp_path / "bench_r60_a3.json", (inp,), "out")
    with pytest.raises(ValueError, match="overwrite input"):
        br.guard_output_path(inp, (inp,), "out")

    fake_onnx = tmp_path / "reranker_int8.onnx"
    fake_onnx.write_bytes(b"onnx")
    assert br.parse_model_spec(f"int8={fake_onnx}") == ("int8", fake_onnx)
    assert br.parse_model_spec(str(fake_onnx)) == ("reranker_int8", fake_onnx)
    with pytest.raises(ValueError, match="reserved"):
        br.parse_model_spec(f"baseline_rrf={fake_onnx}")
    with pytest.raises(FileNotFoundError):
        br.parse_model_spec(f"int8={tmp_path / 'missing.onnx'}")


def test_vmhwm_parsers_and_preprocess(tmp_path: Path) -> None:
    sample = "Name:\tpython\nVmSize:\t1048576 kB\nVmRSS:\t204800 kB\nVmHWM:\t524288 kB\n"
    parsed = dv.parse_proc_status_mib(sample)
    assert parsed["VmHWM"] == pytest.approx(512.0)
    assert parsed["VmRSS"] == pytest.approx(200.0)
    assert parsed["VmSize"] == pytest.approx(1024.0)
    assert dv.parse_proc_status_mib("VmRSS:\t128 MB\nVmHWM:\t1048576 B\n") == {
        "VmRSS": pytest.approx(128.0),
        "VmHWM": pytest.approx(1.0),
    }
    with pytest.raises(ValueError, match="Unsupported unit"):
        dv.parse_proc_status_mib("VmRSS:\t10 GB\n")

    assert dv.parse_components(None, has_vision=False, has_rerank=False) == ["e5"]
    assert dv.parse_components(None, has_vision=True, has_rerank=True) == ["e5", "vision", "rerank"]
    assert dv.parse_components("rerank, e5", has_vision=False, has_rerank=False) == ["e5", "rerank"]
    with pytest.raises(ValueError):
        dv.parse_components("", has_vision=False, has_rerank=False)
    with pytest.raises(ValueError):
        dv.parse_components("e5,bogus", has_vision=False, has_rerank=False)

    model_file = tmp_path / "model_fp32.onnx"
    model_file.write_bytes(b"x")
    assert dv._read_vision_preprocess(model_file, "auto", 0) == ("imagenet", 224)
    (tmp_path / "calibration.json").write_text(
        json.dumps({"preprocess": {"norm": "siglip", "resize": [384, 384]}}), encoding="utf-8"
    )
    assert dv._read_vision_preprocess(model_file, "auto", 0) == ("siglip", 384)
    assert dv._read_vision_preprocess(model_file, "imagenet", 224) == ("imagenet", 224)


def test_score_pairs_onnx_shape_token_type_ids_and_nonfinite() -> None:
    seen_feeds: list[set[str]] = []

    class _FakeSess:
        def __init__(self, vals: np.ndarray) -> None:
            self._vals = vals
            self._pos = 0

        def run(self, _outs, feed):
            seen_feeds.append(set(feed.keys()))
            n = feed["input_ids"].shape[0]
            chunk = self._vals[self._pos : self._pos + n]
            self._pos += n
            return [chunk]

    sp = _FakeSentencePiece({"a": 10, "b": 20})

    def _enc(pairs, max_length=16):
        return br.encode_xlmr_pair_sentencepiece(sp, pairs, max_length=max_length)

    sess = _FakeSess(np.array([[0.5], [1.5], [0.5]], dtype=np.float32))
    scores = br._score_pairs_onnx(
        sess,
        frozenset({"input_ids", "attention_mask", "token_type_ids"}),
        "logits",
        [("a", "b")] * 3,
        encode_fn=_enc,
        batch_size=2,
        max_length=16,
    )
    assert scores == pytest.approx([0.5, 1.5, 0.5])
    assert all("token_type_ids" in keys for keys in seen_feeds)

    bad_sess = _FakeSess(np.array([float("nan")], dtype=np.float32))
    with pytest.raises(ValueError, match="Non-finite"):
        br._score_pairs_onnx(
            bad_sess, frozenset({"input_ids", "attention_mask"}), "logits",
            [("a", "b")], encode_fn=_enc, batch_size=2, max_length=16,
        )


def test_cli_dry_run_and_offline_baseline(tmp_path: Path) -> None:
    empty_data = tmp_path / "empty_data"
    empty_data.mkdir()
    r1 = subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / "bench_r60_rerank.py"), "--dry-run", "--data-dir", str(empty_data)],
        capture_output=True, text=True, check=True, env=_clean_env(),
    )
    d1 = json.loads(r1.stdout)
    assert d1["dry_run"] is True and d1["torch_loaded"] is False and d1["transformers_loaded"] is False
    assert d1["source"] == "synthetic_qrels_and_ranking"

    r2 = subprocess.run(
        [
            sys.executable, str(SCRIPTS_DIR / "do_vmhwm_onnx.py"),
            "--dry-run", "--components", "e5,vision,rerank", "--data-dir", str(empty_data),
        ],
        capture_output=True, text=True, check=True, env=_clean_env(),
    )
    d2 = json.loads(r2.stdout)
    assert d2["dry_run"] is True and d2["torch_loaded"] is False and d2["transformers_loaded"] is False
    assert d2["start_vmhwm_mib"] > 0

    # Chặn đường dẫn *sealed* ngay cả ở chế độ --dry-run.
    r_bad1 = subprocess.run(
        [
            sys.executable, str(SCRIPTS_DIR / "bench_r60_rerank.py"),
            "--dry-run", "--qrels", str(tmp_path / "sealed.json"),
        ],
        capture_output=True, text=True, env=_clean_env(),
    )
    assert r_bad1.returncode != 0
    r_bad2 = subprocess.run(
        [
            sys.executable, str(SCRIPTS_DIR / "do_vmhwm_onnx.py"),
            "--dry-run", "--vision-model", str(tmp_path / "sealed/m.onnx"),
        ],
        capture_output=True, text=True, env=_clean_env(),
    )
    assert r_bad2.returncode != 0

    # Chạy offline đầy đủ từ file cache JSONL (chỉ baseline_rrf, không model ONNX).
    qrels_p = tmp_path / "qrels.json"
    qrels_data = {
        "queries": [
            {"id": "Q1", "category": "direct_fact", "question": "Huế?", "judgments": [{"chunk_id": "c1", "rel": 2}]}
        ]
    }
    qrels_p.write_text(json.dumps(qrels_data), encoding="utf-8")
    cands_p = tmp_path / "cands.jsonl"
    cands_p.write_text(
        json.dumps({"query_id": "Q1", "candidates": [{"chunk_id": "c1", "rank": 1, "score": 0.9}]}) + "\n",
        encoding="utf-8",
    )
    out_p = tmp_path / "report.json"
    subprocess.run(
        [
            sys.executable, str(SCRIPTS_DIR / "bench_r60_rerank.py"),
            "--qrels", str(qrels_p), "--candidates", str(cands_p), "--no-ext-labels", "--out", str(out_p),
        ],
        capture_output=True, text=True, check=True, env=_clean_env(),
    )
    rep = json.loads(out_p.read_text(encoding="utf-8"))
    assert rep["torch_loaded"] is False
    assert rep["results"]["baseline_rrf"]["metrics"]["qrels_orig"]["ndcg10"] == pytest.approx(1.0)


def test_dump_candidates_overrides_vector_database_url_and_closes_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import types

    import retrieval.full_corpus as fc

    monkeypatch.setenv("HUE_QDRANT_URL", "http://env-qdrant:6333")
    captured: dict[str, object] = {}
    client_closed = False

    class _FakeDense:
        def close(self) -> None:
            raise RuntimeError("dense close boom")

    class _FakeClient:
        def close(self) -> None:
            nonlocal client_closed
            client_closed = True

    class _FakeSvc:
        comparative_split = False
        batch_embed = False
        dense_runner = _FakeDense()
        client = _FakeClient()

        def search(self, _q: str):
            entry = {"chunk_id": "c1", "score": 0.7}
            return types.SimpleNamespace(trace=types.SimpleNamespace(stages={"rrf": [entry]}))

        def lay_doan(self, ids):
            return {
                cid: types.SimpleNamespace(
                    text="Nội dung thật", metadata={"source": "s.md", "title": "T", "heading_path": ["H"]}
                )
                for cid in ids
            }

    def _fake_build(cand_id, treatment, reranker, *, settings, **_kw):
        captured["settings"] = settings
        return _FakeSvc()

    monkeypatch.setattr(fc, "build_full_corpus_retrieval_service", _fake_build)
    queries = [{"id": "Q1", "category": "direct_fact", "question": "Huế?"}]
    with pytest.raises(RuntimeError, match="dense close boom"):
        br.dump_candidates_from_qdrant(
            queries,
            data_dir=tmp_path,
            treatment="native_hybrid_rrf",
            server_rrf=True,
            comparative_split=False,
            batch_embed=False,
            pool=5,
            rrf_k=60,
            qdrant_url="http://127.0.0.1:9999",
        )
    settings = captured["settings"]
    assert isinstance(settings, dict)
    assert settings["vector_database"]["url"] == "http://127.0.0.1:9999"
    assert "qdrant" not in settings
    assert client_closed is True


def test_load_vision_aux_export_schema_fp32_and_runner_matmul(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import argparse
    import types

    np.savez_compressed(
        tmp_path / "gallery.npz",
        pos_emb=np.ones((4, 8), dtype=np.float16),
        pos_y=np.arange(4, dtype=np.int32),
        pos_files=np.array(["a.jpg", "b.jpg", "c.jpg", "d.jpg"]),
        ood_emb=np.full((3, 8), 2.0, dtype=np.float16),
        ood_clusters=np.array(["k1", "k2", "k3"]),
        ids=np.array(["cls0", "cls1"]),
        trong_55=np.array([True, False]),
        subcenters=np.zeros((2, 1, 8), dtype=np.float16),
    )
    # Tệp subcenters.npy trùng khóa với gallery.npz:subcenters -> phải bỏ qua không nạp đôi.
    np.save(tmp_path / "subcenters.npy", np.zeros((2, 1, 8), dtype=np.float32))
    np.savez_compressed(
        tmp_path / "vim_params.npz",
        mu=np.zeros((8,), dtype=np.float32),
        ns=np.eye(8, 4, dtype=np.float32),
        alpha=np.array([1.0], dtype=np.float32),
    )
    loaded, total_mib, gmats, kept = dv._load_vision_aux(tmp_path)
    assert loaded == ["gallery.npz", "vim_params.npz"]
    assert "subcenters.npy" not in kept
    assert set(gmats.keys()) == {"pos_emb", "ood_emb"}
    assert gmats["pos_emb"].dtype == np.float32 and gmats["ood_emb"].dtype == np.float32
    assert kept["gallery.npz:subcenters"].dtype == np.float32
    expected_mib = sum(a.nbytes for a in kept.values()) / (1024.0 * 1024.0)
    assert total_mib == pytest.approx(expected_mib)

    model_p = tmp_path / "model_fp32.onnx"
    model_p.write_bytes(b"x")

    class _FakeOrt:
        def __init__(self, dim: int) -> None:
            self._dim = dim

        def get_inputs(self):
            return [types.SimpleNamespace(name="pixel_values")]

        def get_outputs(self):
            return [types.SimpleNamespace(name="embedding")]

        def run(self, _outs, _feed):
            return [np.ones((1, self._dim), dtype=np.float32)]

    ns = argparse.Namespace(
        vision_model=model_p, vision_dir=None, vision_norm="imagenet", vision_size=16,
        vision_image=[], load_gallery=True, threads=1, disable_arena=False, lock_sessions=False, warmup=0,
    )
    monkeypatch.setattr(dv, "_load_vision_images", lambda _a: ([], "synthetic"))
    monkeypatch.setattr(dv, "_make_ort_session", lambda *_a, **_kw: _FakeOrt(8))
    runner, info = dv._build_vision_runner(ns)
    assert info["gallery_keys"] == ["ood_emb", "pos_emb"]
    runner(0)  # warmup=0 -> check_idx0 tự kích hoạt xác minh chiều và hữu hạn

    monkeypatch.setattr(dv, "_make_ort_session", lambda *_a, **_kw: _FakeOrt(6))
    bad_runner, _ = dv._build_vision_runner(ns)
    with pytest.raises(ValueError, match="dim mismatch"):
        bad_runner(0)


def test_hf_token_type_ids_and_cli_validation_guards(tmp_path: Path) -> None:
    captured_types: list[list[int]] = []

    class _FakeSess:
        def run(self, _outs, feed):
            captured_types.append(feed["token_type_ids"][0].tolist())
            return [np.array([0.4], dtype=np.float32)]

    def _fake_hf(qs, ds, **_kw):
        assert qs == ["q"] and ds == ["d"]
        return {
            "input_ids": np.array([[101, 10, 102, 20, 102]], dtype=np.int64),
            "attention_mask": np.array([[1, 1, 1, 1, 1]], dtype=np.int64),
            "token_type_ids": np.array([[0, 0, 0, 1, 1]], dtype=np.int64),
        }

    br._score_pairs_onnx(
        _FakeSess(),
        frozenset({"input_ids", "attention_mask", "token_type_ids"}),
        "logits",
        [("q", "d")],
        encode_fn=lambda pairs, max_length=16: br.encode_xlmr_pair_hf(_fake_hf, pairs, max_length=max_length),
        batch_size=4,
        max_length=16,
    )
    assert captured_types == [[0, 0, 0, 1, 1]]

    q_file = tmp_path / "q.json"
    q_file.write_text("[]", encoding="utf-8")
    dv_py = str(SCRIPTS_DIR / "do_vmhwm_onnx.py")
    br_py = str(SCRIPTS_DIR / "bench_r60_rerank.py")
    sealed_d = str(tmp_path / "sealed_d")
    for cmd in (
        [sys.executable, dv_py, "--dry-run", "--max-app-gib", "nan"],
        [sys.executable, dv_py, "--dry-run", "--timeout-s", "inf"],
        [sys.executable, dv_py, "--dry-run", "--data-dir", sealed_d],
        [sys.executable, dv_py, "--dry-run", "--queries-path", str(q_file), "--out", str(q_file)],
        [sys.executable, br_py, "--dry-run", "--data-dir", sealed_d],
    ):
        res = subprocess.run(cmd, capture_output=True, text=True, env=_clean_env())
        assert res.returncode != 0, f"Expected failure for {cmd}"
