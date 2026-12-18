"""Phase 12 bản deploy: biến môi trường ghi đè đúng 2 giá trị của `settings.yaml`; không đặt ⇒ giống hệt file (máy User không đổi)."""
import copy

import pytest
import yaml

from core.settings_loader import SETTINGS_PATH, apply_env_overrides, expand_preset, load_settings


def from_file() -> dict:
    return expand_preset(yaml.safe_load(SETTINGS_PATH.read_text()))


def test_no_env_keeps_file_values(monkeypatch):
    for key in (
        "HUE_QDRANT_URL",
        "HUE_TRA_WEB",
        "HUE_SO_VET",
        "HUE_PLANNER_ENGINE",
        "HUE_RETRIEVAL_TREATMENT",
        "HUE_RERANK_ENABLED",
        "HUE_RERANK_MODE",
        "HUE_RERANK_POOL",
        "HUE_RERANK_ONNX_DIR",
        "HUE_VISION_CASCADE_ENABLED",
        "HUE_VISION_ONNX_DIR",
    ):
        monkeypatch.delenv(key, raising=False)
    assert load_settings(validate_private_paths=False) == from_file()


def test_env_overrides_only_the_two_values():
    base = from_file()
    got = copy.deepcopy(base)
    apply_env_overrides(got, {"HUE_QDRANT_URL": "http://qdrant:6335", "HUE_TRA_WEB": "false"})
    assert got["vector_database"]["url"] == "http://qdrant:6335" and got["assistant"]["tra_web"] is False
    got["vector_database"]["url"], got["assistant"]["tra_web"] = base["vector_database"]["url"], base["assistant"]["tra_web"]
    assert got == base


@pytest.mark.parametrize("value", ["0", "False", "no", ""])
def test_bad_web_flag_fails_closed(value):
    with pytest.raises(ValueError):
        apply_env_overrides(from_file(), {"HUE_TRA_WEB": value})


@pytest.mark.parametrize("engine", ["greedy_v2", "b1_lite", "cpsat"])
def test_planner_engine_env_override_accepts_valid(engine):
    base = from_file()
    got = copy.deepcopy(base)
    apply_env_overrides(got, {"HUE_PLANNER_ENGINE": engine})
    assert got["assistant"]["planner_engine"] == engine
    got["assistant"]["planner_engine"] = base["assistant"]["planner_engine"]
    assert got == base


def test_planner_engine_env_overrides_settings_via_load_settings(monkeypatch):
    monkeypatch.setenv("HUE_PLANNER_ENGINE", "cpsat")
    assert load_settings(validate_private_paths=False)["assistant"]["planner_engine"] == "cpsat"
    cfg = from_file()
    cfg["assistant"]["planner_engine"] = "cpsat"
    apply_env_overrides(cfg, {"HUE_PLANNER_ENGINE": "greedy_v2"})
    assert cfg["assistant"]["planner_engine"] == "greedy_v2"


@pytest.mark.parametrize("value", ["gurobi", "cp-sat", "CPSAT", "", " "])
def test_bad_planner_engine_env_fails_closed(value):
    with pytest.raises(ValueError, match="HUE_PLANNER_ENGINE"):
        apply_env_overrides(from_file(), {"HUE_PLANNER_ENGINE": value})


@pytest.mark.parametrize("treatment", ["dense_bm25_rrf", "native_hybrid_rrf"])
def test_retrieval_treatment_env_override_accepts_valid(treatment):
    base = from_file()
    got = copy.deepcopy(base)
    apply_env_overrides(got, {"HUE_RETRIEVAL_TREATMENT": treatment})
    assert got["full_corpus_runtime"]["retrieval_treatment"] == treatment
    got["full_corpus_runtime"]["retrieval_treatment"] = base["full_corpus_runtime"]["retrieval_treatment"]
    assert got == base


def test_retrieval_treatment_env_overrides_via_load_settings_and_fails_closed(monkeypatch):
    monkeypatch.setenv("HUE_RETRIEVAL_TREATMENT", "native_hybrid_rrf")
    assert load_settings(validate_private_paths=False)["full_corpus_runtime"]["retrieval_treatment"] == "native_hybrid_rrf"
    for bad in ("bm25_only", "NATIVE_HYBRID_RRF", "dense_only", "", " "):
        with pytest.raises(ValueError, match="HUE_RETRIEVAL_TREATMENT"):
            apply_env_overrides(from_file(), {"HUE_RETRIEVAL_TREATMENT": bad})


def test_ai_wire_env_overrides_accept_valid_and_fail_closed():
    got = from_file()
    apply_env_overrides(
        got,
        {
            "HUE_RERANK_ENABLED": "true",
            "HUE_RERANK_MODE": "complex_only",
            "HUE_RERANK_POOL": "20",
            "HUE_RERANK_ONNX_DIR": "/app/models/reranker",
            "HUE_VISION_CASCADE_ENABLED": "true",
            "HUE_VISION_ONNX_DIR": "/app/models/vision-ood",
        },
    )
    rt = got["full_corpus_runtime"]
    assert rt["rerank_enabled"] is True and rt["rerank_mode"] == "complex_only" and rt["rerank_pool"] == 20
    assert rt["rerank_onnx_dir"] == "/app/models/reranker"
    assert got["anh"]["vision_cascade_enabled"] is True and got["anh"]["vision_onnx_dir"] == "/app/models/vision-ood"

    for pool in ("10", "12", "15", "20", "30"):
        cfg = from_file()
        apply_env_overrides(cfg, {"HUE_RERANK_POOL": pool})
        assert cfg["full_corpus_runtime"]["rerank_pool"] == int(pool)

    for env_key, bad_values in (
        ("HUE_RERANK_ENABLED", ("1", "True", "yes", "")),
        ("HUE_VISION_CASCADE_ENABLED", ("0", "False", "no", "")),
        ("HUE_RERANK_MODE", ("on", "ALL", "auto", "")),
        ("HUE_RERANK_POOL", ("0", "-1", "31", "12.5", "abc", "", " 12")),
    ):
        for bad in bad_values:
            with pytest.raises(ValueError, match=env_key):
                apply_env_overrides(from_file(), {env_key: bad})
