"""Deterministic tests for full-corpus dense embedding specifications and preprocessing."""

from importlib.util import find_spec
import math
import os
from pathlib import Path
import subprocess
import sys
from types import ModuleType, SimpleNamespace
import numpy as np
import pytest

from embedding import full_corpus as fc
from embedding.full_corpus import (
    DENSE_MODEL_SPECS,
    DenseModelSpec,
    FullCorpusDenseRunner,
    OnnxE5Embedder,
    XLMR_BOS_ID,
    XLMR_EOS_ID,
    XLMR_PAD_ID,
    create_dense_runner,
    encode_xlmr_sentencepiece,
    find_onnx_e5_paths,
    mean_pool_and_normalize,
    parse_embeddings_response,
    prepare_document,
    prepare_query,
    validate_snapshot_path,
    validate_vector_matrix,
    validate_vectors,
)


def test_dense_specs_are_exact_and_ordered() -> None:
    assert [
        (
            s.key,
            s.model_id,
            s.revision,
            s.dimension,
            s.max_tokens,
            s.input_contract,
            s.device,
            s.dtype,
            s.batch_size,
            s.provider,
        )
        for s in DENSE_MODEL_SPECS
    ] == [
        (
            "e5-small-384",
            "intfloat/multilingual-e5-small",
            "614241f622f53c4eeff9890bdc4f31cfecc418b3",
            384,
            512,
            "e5",
            "cpu",
            "float32",
            8,
            "local",
        ),
        (
            "qwen3-embedding-8b-4096",
            "qwen/qwen3-embedding-8b",
            None,
            4096,
            32768,
            "qwen3",
            None,
            None,
            64,
            "openrouter",
        ),
    ]


def test_role_preprocessing_is_exact() -> None:
    e5_small, qwen = DENSE_MODEL_SPECS
    assert prepare_document(e5_small, "Văn bản") == "passage: Văn bản"
    assert prepare_query(e5_small, "Câu hỏi") == "query: Câu hỏi"
    assert prepare_document(qwen, "Văn bản") == "Văn bản"
    assert prepare_query(qwen, "Câu hỏi") == (
        "Instruct: Given a Vietnamese question about Hue culture, heritage, "
        "festivals, performing arts, food, and travel, retrieve relevant "
        "Vietnamese passages that answer the question.\nQuery: Câu hỏi"
    )


def test_role_preprocessing_rejects_empty_or_whitespace() -> None:
    spec = DENSE_MODEL_SPECS[0]
    for invalid in ("", "   ", "\n\t"):
        with pytest.raises(ValueError, match="non-empty"):
            prepare_document(spec, invalid)
        with pytest.raises(ValueError, match="non-empty"):
            prepare_query(spec, invalid)


def test_role_preprocessing_rejects_unknown_contract() -> None:
    invalid_spec = DenseModelSpec(
        key="unknown",
        model_id="org/unknown",
        revision="0" * 40,
        dimension=128,
        max_tokens=128,
        input_contract="invalid",  # type: ignore[arg-type]
        device="cpu",
        dtype="float32",
        batch_size=1,
        provider="local",
    )
    with pytest.raises(ValueError, match="Unknown input contract"):
        prepare_document(invalid_spec, "Hợp lệ")
    with pytest.raises(ValueError, match="Unknown input contract"):
        prepare_query(invalid_spec, "Hợp lệ")


def test_validate_snapshot_path_success(tmp_path: Path) -> None:
    revision = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
    rev_dir = tmp_path / revision
    rev_dir.mkdir()
    resolved = validate_snapshot_path(rev_dir, revision)
    assert resolved == rev_dir.resolve()


def test_validate_snapshot_path_mismatch(tmp_path: Path) -> None:
    revision = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
    wrong_dir = tmp_path / "wrong_revision_name"
    wrong_dir.mkdir()
    with pytest.raises(ValueError, match="does not match expected revision"):
        validate_snapshot_path(wrong_dir, revision)


def test_validate_snapshot_path_missing(tmp_path: Path) -> None:
    revision = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
    missing_dir = tmp_path / revision
    with pytest.raises(ValueError, match="does not exist or is not a directory"):
        validate_snapshot_path(missing_dir, revision)


def test_validate_vectors_success() -> None:
    vec1 = [1.0, 0.0, 0.0]
    vec2 = [0.0, 1.0, 0.0]
    validated = validate_vectors([vec1, vec2], expected_count=2, expected_dim=3)
    assert len(validated) == 2
    assert validated[0] == vec1
    assert validated[1] == vec2


def test_validate_vectors_from_numpy() -> None:
    arr = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
    validated = validate_vectors(arr, expected_count=2, expected_dim=2)
    assert len(validated) == 2
    assert validated[0] == [1.0, 0.0]


def test_validate_vectors_wrong_count() -> None:
    vec = [[1.0, 0.0]]
    with pytest.raises(ValueError, match="Vector count 1 != expected 2"):
        validate_vectors(vec, expected_count=2, expected_dim=2)


def test_validate_vectors_wrong_dim() -> None:
    vec = [[1.0, 0.0, 0.0]]
    with pytest.raises(ValueError, match="Vector dimension 3 != expected 2"):
        validate_vectors(vec, expected_count=1, expected_dim=2)


def test_validate_vectors_non_finite() -> None:
    vec_inf = [[1.0, float("inf")]]
    with pytest.raises(ValueError, match="non-finite value"):
        validate_vectors(vec_inf, expected_count=1, expected_dim=2)

    vec_nan = [[1.0, float("nan")]]
    with pytest.raises(ValueError, match="non-finite value"):
        validate_vectors(vec_nan, expected_count=1, expected_dim=2)


def test_validate_vectors_non_unit_norm() -> None:
    vec_unnorm = [[2.0, 0.0]]
    with pytest.raises(ValueError, match="expected unit vector"):
        validate_vectors(vec_unnorm, expected_count=1, expected_dim=2)


def test_validate_vector_matrix_preserves_numpy_storage() -> None:
    matrix = np.asarray([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
    validated = validate_vector_matrix(matrix, expected_count=2, expected_dim=2)
    assert validated is matrix
    assert validated.dtype == np.float32


def test_validate_vector_matrix_rejects_wrong_shape() -> None:
    with pytest.raises(ValueError, match="shape"):
        validate_vector_matrix(
            np.ones((2, 3), dtype=np.float32), expected_count=1, expected_dim=2
        )


@pytest.mark.parametrize(
    ("matrix", "message"),
    [
        (np.asarray([[float("nan"), 0.0]], dtype=np.float32), "non-finite"),
        (np.asarray([[2.0, 0.0]], dtype=np.float32), "unit vector"),
        (np.asarray([[1, 0]], dtype=np.int64), "floating dtype"),
    ],
)
def test_validate_vector_matrix_rejects_invalid_values(
    matrix: np.ndarray, message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        validate_vector_matrix(matrix, expected_count=1, expected_dim=2)


def test_parse_embeddings_response_orders_by_index_and_checks_dimension() -> None:
    body = {"provider": "Nebius", "data": [
        {"index": 1, "embedding": [0.0, 1.0]},
        {"index": 0, "embedding": [1.0, 0.0]},
    ]}
    vectors, provider = parse_embeddings_response(body, expected_count=2, dimension=2)
    assert vectors.tolist() == [[1.0, 0.0], [0.0, 1.0]]
    assert provider == "Nebius"


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({"provider": "Nebius", "data": [{"index": 0, "embedding": [1.0]}]}, "shape"),
        ({"provider": "Nebius", "data": [{"index": 0, "embedding": [1.0, 0.0]}]}, "index"),
        ({"provider": "Nebius", "data": [
            {"index": 0, "embedding": [1.0, 0.0]},
            {"index": 2, "embedding": [0.0, 1.0]},
        ]}, "index"),
        ({"error": {"code": 429}}, "no data"),
        ({"provider": "SiliconFlow", "data": [
            {"index": 0, "embedding": [1.0, 0.0]},
            {"index": 1, "embedding": [0.0, 1.0]},
        ]}, "provider"),
    ],
)
def test_parse_embeddings_response_rejects_wrong_dimension_count_or_error(
    body: dict, message: str
) -> None:
    expected_count = 1 if message == "shape" else 2
    with pytest.raises(ValueError, match=message):
        parse_embeddings_response(body, expected_count=expected_count, dimension=2)


def _cached_e5_snapshot() -> Path:
    spec = DENSE_MODEL_SPECS[0]
    hf_home = os.environ.get("HF_HOME")
    hub = Path(hf_home) / "hub" if hf_home else Path(
        os.environ.get("HF_HUB_CACHE", Path.home() / ".cache" / "huggingface" / "hub")
    )
    return hub / f"models--{spec.model_id.replace('/', '--')}" / "snapshots" / str(spec.revision)


def test_embedding_module_imports_lazily_without_torch(tmp_path: Path) -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    rev = str(DENSE_MODEL_SPECS[0].revision)
    snap = tmp_path / rev
    snap.mkdir()
    script = (
        "import sys\n"
        "from pathlib import Path\n"
        "class _Block:\n"
        "    def find_spec(self, name, path, target=None):\n"
        "        root = name.split('.')[0]\n"
        "        if root in ('torch', 'sentence_transformers', 'transformers'):\n"
        "            raise ModuleNotFoundError(f'blocked {name}')\n"
        "        return None\n"
        "sys.meta_path.insert(0, _Block())\n"
        "from embedding.full_corpus import DENSE_MODEL_SPECS, FullCorpusDenseRunner, OnnxE5Embedder\n"
        "assert 'torch' not in sys.modules\n"
        "assert 'sentence_transformers' not in sys.modules\n"
        f"r = FullCorpusDenseRunner(DENSE_MODEL_SPECS[0], Path({str(snap)!r}))\n"
        "r.close()\n"
        "assert 'torch' not in sys.modules\n"
        "print('NO_TORCH_OK')\n"
    )
    proc = subprocess.run(
        [sys.executable, "-c", script],
        cwd=backend_dir,
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, "PYTHONPATH": str(backend_dir)},
    )
    assert proc.stdout.strip().splitlines()[-1] == "NO_TORCH_OK"


def test_mean_pool_and_normalize_ignores_padding() -> None:
    lhs = np.array(
        [
            [[3.0, 0.0], [3.0, 0.0], [1e6, -1e6]],
            [[0.0, 4.0], [9e5, 9e5], [9e5, 9e5]],
        ],
        dtype=np.float32,
    )
    mask = np.array([[1, 1, 0], [1, 0, 0]], dtype=np.int64)
    out = mean_pool_and_normalize(lhs, mask)
    assert out.dtype == np.float32
    np.testing.assert_allclose(out, [[1.0, 0.0], [0.0, 1.0]], atol=1e-6)
    np.testing.assert_allclose(np.linalg.norm(out, axis=1), [1.0, 1.0], atol=1e-6)


def test_encode_xlmr_sentencepiece_parity_and_truncation_over_512() -> None:
    import sentencepiece as spm

    snap = _cached_e5_snapshot()
    sp_path = snap / "sentencepiece.bpe.model"
    if not sp_path.is_file():
        pytest.skip(f"Missing cached SentencePiece model at {sp_path}")

    sp = spm.SentencePieceProcessor(model_file=str(sp_path))
    long_passage = "passage: " + (
        "Đại Nội Huế là di sản văn hóa thế giới tại cố đô Huế, Việt Nam. " * 80
    )
    long_mask = "query: " + ("Huế <mask> " * 300)
    cases = [
        "",
        "query: Giá vé Đại Nội Huế bao nhiêu?",
        "query: Dòng 1\nDòng 2\tTab\r\nDòng 3",
        "query: <s> <pad> </s> <unk> <mask>",
        "query: Huế   nhiều    dấu cách",
        "query: emoji 🏛️🍜🎉 café naïve №123",
        "query: tiếng Nhật 京都 và 한글 và 中文",
        "query: " + ("a " * 508),
        "query: " + ("a " * 515),
        long_passage,
        long_mask,
    ]
    assert len(sp.encode(long_passage, out_type=int)) > 512
    assert len(sp.encode(long_mask, out_type=int)) > 512

    ids, mask = encode_xlmr_sentencepiece(sp, cases, max_length=512)
    assert ids.shape == (len(cases), 512)
    assert mask.shape == (len(cases), 512)
    assert (ids[:, 0] == XLMR_BOS_ID).all()
    for row in range(len(cases)):
        length = int(mask[row].sum())
        assert 2 <= length <= 512
        assert ids[row, length - 1] == XLMR_EOS_ID
        if length < 512:
            assert (ids[row, length:] == XLMR_PAD_ID).all()
            assert (mask[row, length:] == 0).all()

    if find_spec("transformers") is not None:
        from transformers import AutoTokenizer

        hf_tok = AutoTokenizer.from_pretrained(str(snap), local_files_only=True)
        hf_batch = hf_tok(cases, padding=True, truncation=True, max_length=512, return_tensors="np")
        np.testing.assert_array_equal(ids, hf_batch["input_ids"])
        np.testing.assert_array_equal(mask, hf_batch["attention_mask"])


def test_onnx_e5_embedder_load_order_threads_and_batches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    model_file = tmp_path / "model.onnx"
    tok_file = tmp_path / "sentencepiece.bpe.model"
    model_file.write_bytes(b"fake-onnx")
    tok_file.write_bytes(b"fake-sp")

    events: list[tuple[str, object]] = []
    seen_feeds: list[dict[str, np.ndarray]] = []
    seen_texts: list[str] = []

    class _FakeSessionOptions:
        def __init__(self) -> None:
            self.intra_op_num_threads = 0
            self.inter_op_num_threads = 0
            self.graph_optimization_level = None

    class _FakeSession:
        def __init__(self, path: str, sess_options: _FakeSessionOptions, providers: list[str]) -> None:
            events.append(("session", (path, sess_options.intra_op_num_threads, sess_options.inter_op_num_threads)))
            assert providers == ["CPUExecutionProvider"]

        def get_inputs(self) -> list[SimpleNamespace]:
            return [SimpleNamespace(name=n) for n in ("input_ids", "attention_mask", "token_type_ids")]

        def get_outputs(self) -> list[SimpleNamespace]:
            return [SimpleNamespace(name="last_hidden_state", shape=["batch", "seq", 384])]

        def run(self, output_names: list[str], feed: dict[str, np.ndarray]) -> list[np.ndarray]:
            assert output_names == ["last_hidden_state"]
            assert "token_type_ids" in feed
            assert (feed["token_type_ids"] == 0).all()
            seen_feeds.append(feed)
            bsz, seq = feed["input_ids"].shape
            lhs = np.zeros((bsz, seq, 384), dtype=np.float32)
            for row in range(bsz):
                lhs[row, :, row % 384] = 2.0
            lhs[feed["attention_mask"] == 0] = 9999.0
            return [lhs]

    class _FakeSP:
        def __init__(self, model_file: str) -> None:
            events.append(("sp", model_file))

        def encode(self, text: str, out_type: type = int) -> list[int]:
            assert out_type is int
            seen_texts.append(text)
            return [10 + (i % 50) for i in range(len(text.split()))]

    fake_ort = ModuleType("onnxruntime")
    fake_ort.SessionOptions = _FakeSessionOptions  # type: ignore[attr-defined]
    fake_ort.GraphOptimizationLevel = SimpleNamespace(ORT_ENABLE_ALL=99)  # type: ignore[attr-defined]
    fake_ort.InferenceSession = _FakeSession  # type: ignore[attr-defined]
    fake_spm = ModuleType("sentencepiece")
    fake_spm.SentencePieceProcessor = _FakeSP  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "onnxruntime", fake_ort)
    monkeypatch.setitem(sys.modules, "sentencepiece", fake_spm)
    monkeypatch.setenv("HUE_OMP_THREADS", "3")

    spec = DENSE_MODEL_SPECS[0]
    embedder = OnnxE5Embedder(spec, model_file, tok_file)
    assert embedder.embed_queries([]) == []
    assert embedder.embed_passages([]) == []
    assert embedder.embed_documents_matrix([]).shape == (0, 384)
    assert events == []

    q_vecs = embedder.embed_queries(["Đại Nội", "Chùa Thiên Mụ ở Huế"])
    assert len(q_vecs) == 2 and len(q_vecs[0]) == 384
    # Nạp InferenceSession trước SentencePieceProcessor để tránh chồng đỉnh RAM protobuf
    assert [e[0] for e in events] == ["session", "sp"]
    assert events[0][1] == (str(model_file), 3, 1)
    assert seen_texts == ["query: Đại Nội", "query: Chùa Thiên Mụ ở Huế"]
    assert (seen_feeds[0]["input_ids"][0][seen_feeds[0]["attention_mask"][0] == 0] == XLMR_PAD_ID).all()

    p_vecs = embedder.embed_passages([f"đoạn {i}" for i in range(10)])
    assert len(p_vecs) == 10
    assert len(seen_feeds) == 3  # 1 query batch + 2 passage batches (8 + 2)
    assert all(t.startswith("passage: ") for t in seen_texts[2:])

    embedder.close()
    assert embedder._session is None and embedder._sp is None


def test_create_dense_runner_backend_selection(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = DENSE_MODEL_SPECS[0]
    model_dir = tmp_path / "e5-small"
    model_dir.mkdir()
    (model_dir / "model.onnx").write_bytes(b"onnx")
    (model_dir / "e5_int8_gather_only.onnx").write_bytes(b"gather")
    (model_dir / "sentencepiece.bpe.model").write_bytes(b"sp")

    monkeypatch.setenv("HUE_EMBED_ONNX_DIR", str(model_dir))
    monkeypatch.delenv("HUE_EMBED_ONNX_FILE", raising=False)
    monkeypatch.setenv("HUE_EMBED_BACKEND", "auto")
    monkeypatch.setattr(fc, "_has_onnx_runtime", lambda: True)
    monkeypatch.setattr(fc, "_has_torch_runtime", lambda: True)

    runner = create_dense_runner(spec)
    assert isinstance(runner, OnnxE5Embedder)
    assert runner.model_path == model_dir / "model.onnx"

    monkeypatch.setenv("HUE_EMBED_ONNX_FILE", "e5_int8_gather_only.onnx")
    runner_g = create_dense_runner(spec)
    assert isinstance(runner_g, OnnxE5Embedder)
    assert runner_g.model_path == model_dir / "e5_int8_gather_only.onnx"

    monkeypatch.setenv("HUE_EMBED_ONNX_FILE", "../escape.onnx")
    with pytest.raises(ValueError, match="HUE_EMBED_ONNX_FILE"):
        find_onnx_e5_paths(spec)

    # HUE_EMBED_ONNX_DIR đặt tường minh nhưng thiếu tệp ⇒ fail-closed ngay cả ở `auto`
    monkeypatch.setenv("HUE_EMBED_ONNX_FILE", "missing.onnx")
    with pytest.raises(FileNotFoundError, match="HUE_EMBED_ONNX_DIR"):
        create_dense_runner(spec)

    monkeypatch.setenv("HUE_EMBED_BACKEND", "bad_backend")
    with pytest.raises(ValueError, match="HUE_EMBED_BACKEND"):
        create_dense_runner(spec)

    # Khi thiếu onnxruntime và có torch ⇒ `auto` lùi sang FullCorpusDenseRunner
    monkeypatch.delenv("HUE_EMBED_ONNX_DIR", raising=False)
    monkeypatch.delenv("HUE_EMBED_ONNX_FILE", raising=False)
    monkeypatch.setenv("HUE_EMBED_BACKEND", "auto")
    snap = tmp_path / str(spec.revision)
    snap.mkdir()
    monkeypatch.setattr(fc, "_has_onnx_runtime", lambda: False)
    monkeypatch.setattr(fc, "resolve_snapshot", lambda _s, allow_download=False: snap)
    assert isinstance(create_dense_runner(spec), FullCorpusDenseRunner)

    monkeypatch.setenv("HUE_EMBED_BACKEND", "torch")
    monkeypatch.setattr(fc, "_has_torch_runtime", lambda: False)
    with pytest.raises(ImportError, match="ml"):
        create_dense_runner(spec)


def test_onnx_e5_embedder_real_model_smoke_no_torch() -> None:
    if find_spec("onnxruntime") is None:
        pytest.skip("onnxruntime not installed in active interpreter")
    snap = _cached_e5_snapshot()
    model_path = snap / "onnx" / "model.onnx"
    sp_path = snap / "sentencepiece.bpe.model"
    if not (model_path.is_file() and sp_path.is_file()):
        pytest.skip(f"Missing cached ONNX e5-small at {model_path}")

    spec = DENSE_MODEL_SPECS[0]
    embedder = OnnxE5Embedder(spec, model_path, sp_path, intra_op_num_threads=2)
    try:
        q_single = embedder.embed_queries(["Đại Nội Huế"])
        q_batch = embedder.embed_queries(["Đại Nội Huế", "Huế! " * 600])
        p_batch = embedder.embed_passages(["Hoàng thành Huế và Tử Cấm Thành.", "Bánh mì tại Tokyo Nhật Bản."])
        assert len(q_batch) == 2 and len(q_batch[1]) == 384
        assert len(p_batch) == 2 and len(p_batch[0]) == 384
        np.testing.assert_allclose(q_single[0], q_batch[0], atol=1e-5)
        sim_hue = float(np.dot(q_single[0], p_batch[0]))
        sim_tokyo = float(np.dot(q_single[0], p_batch[1]))
        assert sim_hue > sim_tokyo + 0.05
    finally:
        embedder.close()
