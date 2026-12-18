import copy
import os
import pytest

from core.settings_loader import (
    VALID_IMAGE_REJECTION_MODES,
    VALID_PLANNER_ENGINES,
    VALID_RERANKERS,
    VALID_RETRIEVAL_TREATMENTS,
    load_settings,
    validate_phase6_settings,
)


def test_phase6_settings_are_exact():
    settings = load_settings()
    assert settings["full_corpus_runtime"] == {
        "candidate_id": "e5-small-384",
        "retrieval_treatment": "dense_bm25_rrf",
        "reranker": "none",
        "rerank_enabled": False,
        "rerank_mode": "off",
        "rerank_pool": 12,
        "rerank_timeout_seconds": 1.5,
    }
    # `provider` là công tắc đổi qua / đổi về model viết (21/11/2026) ⇒ không khoá giá trị ở đây; mọi dòng còn lại vẫn khoá đúng từng chữ
    assert settings["full_corpus_generation"].pop("provider") in ("openai", "bedrock")
    # Hai mức suy luận của đường Bedrock cũng là giá trị CHỌN SAU KHI ĐO (21/11/2026: mặc định low ⇒ high khi bật) ⇒ chỉ khoá tập giá trị hợp lệ
    for khoa in ("reasoning_default", "reasoning_sua_lich"):
        assert settings["full_corpus_generation"]["bedrock"].pop(khoa) in ("none", "low", "medium", "high")
    assert settings["full_corpus_generation"] == {
        "model": "gpt-6-luna",
        "api_key_env": "OPENAI_API_KEY",
        "token_encoding": "o200k_base",
        "timeout_seconds": 45,
        "max_context_documents": 10,
        "bedrock": {
            "model": "global.anthropic.claude-sonnet-5-5",
            "region": "ap-southeast-1",
            "max_tokens": 128000,
            "cong_cong_cu": "tu_khoa",
            "sua_lich_timeout_seconds": 10,
            "creds_file_env": "HUE_BEDROCK_CREDS_FILE",
        },
    }
    forbidden_keys = {
        "temperature",
        "top_p",
        "reasoning_effort",
        "verbosity",
        "fallback",
        "retry",
        "require_parameters",
    }
    for key in forbidden_keys:
        assert key not in settings["full_corpus_generation"]


def test_phase6_errors_are_typed():
    from core.schema import CitationIntegrityError

    assert issubclass(CitationIntegrityError, RuntimeError)


def test_openai_tokenizer_constants_and_loading():
    from llm.openai_tokenizer import (
        OPENAI_GENERATION_MODEL,
        OPENAI_TOKEN_ENCODING,
        load_openai_tokenizer,
    )

    assert OPENAI_GENERATION_MODEL == "gpt-6-luna"
    assert OPENAI_TOKEN_ENCODING == "o200k_base"

    tokenizer = load_openai_tokenizer()
    tokens = tokenizer.encode("Huế")
    assert isinstance(tokens, list)
    assert len(tokens) > 0

    # Ensure caching
    assert load_openai_tokenizer() is tokenizer


def test_openai_api_key_exists_without_leaking():
    key = os.getenv("OPENAI_API_KEY", "").strip()
    assert bool(key)


def test_load_settings_deferred_private_paths():
    settings = load_settings(validate_private_paths=False)
    assert "full_corpus_generation" in settings


def test_g2_feature_flag_defaults_remain_off():
    settings = load_settings(validate_private_paths=False)
    assert settings["full_corpus_runtime"]["retrieval_treatment"] == "dense_bm25_rrf"
    assert settings["full_corpus_runtime"]["reranker"] == "none"
    assert settings["full_corpus_runtime"]["rerank_enabled"] is False
    assert settings["full_corpus_runtime"]["rerank_mode"] == "off"
    assert settings["full_corpus_runtime"]["rerank_pool"] == 12
    assert settings["full_corpus_runtime"]["rerank_timeout_seconds"] == 1.5
    assert settings["assistant"]["planner_engine"] == "greedy_v2"
    assert settings["anh"]["che_do_tu_choi"] == "tu_do_truoc"
    assert settings["anh"]["timeout"] == 30
    assert settings["anh"]["vision_cascade_enabled"] is False


def test_g2_enum_validation_accepts_allowed_and_rejects_invalid():
    base = load_settings(validate_private_paths=False)

    from llm import itinerary_v2 as lt2

    assert set(VALID_RETRIEVAL_TREATMENTS) == {"dense_bm25_rrf", "native_hybrid_rrf"}
    assert set(VALID_RERANKERS) == {"none", "onnx_minilm"}
    assert set(VALID_PLANNER_ENGINES) == {"greedy_v2", "b1_lite", "cpsat"}
    assert VALID_PLANNER_ENGINES == lt2.VALID_PLANNER_ENGINES
    assert "conformal_cascade" in VALID_IMAGE_REJECTION_MODES

    for value in VALID_RETRIEVAL_TREATMENTS:
        cfg = copy.deepcopy(base)
        cfg["full_corpus_runtime"]["retrieval_treatment"] = value
        validate_phase6_settings(cfg)

    for value in VALID_RERANKERS:
        cfg = copy.deepcopy(base)
        cfg["full_corpus_runtime"]["reranker"] = value
        validate_phase6_settings(cfg)

    for value in (*VALID_PLANNER_ENGINES, None):
        cfg = copy.deepcopy(base)
        if value is None:
            cfg["assistant"].pop("planner_engine", None)
        else:
            cfg["assistant"]["planner_engine"] = value
        validate_phase6_settings(cfg)

    for value in (*VALID_IMAGE_REJECTION_MODES, None):
        cfg = copy.deepcopy(base)
        if value is None:
            cfg["anh"].pop("che_do_tu_choi", None)
        else:
            cfg["anh"]["che_do_tu_choi"] = value
        validate_phase6_settings(cfg)

    for section, key, bad in (
        ("full_corpus_runtime", "retrieval_treatment", "invalid_rrf"),
        ("full_corpus_runtime", "reranker", "bge_m3"),
        ("assistant", "planner_engine", "gurobi"),
        ("assistant", "planner_engine", ""),
        ("anh", "che_do_tu_choi", "unknown_mode"),
        ("anh", "che_do_tu_choi", 123),
    ):
        cfg = copy.deepcopy(base)
        cfg[section][key] = bad
        with pytest.raises(ValueError, match=f"{section}\\.{key}"):
            validate_phase6_settings(cfg)

    # `forbidden_keys` vẫn khoá `fallback`, `retry`, `base_url` (A5 dùng env var)
    for forbidden in ("fallback", "retry", "base_url"):
        cfg = copy.deepcopy(base)
        cfg["full_corpus_generation"][forbidden] = "x"
        with pytest.raises(ValueError, match="forbidden keys"):
            validate_phase6_settings(cfg)
