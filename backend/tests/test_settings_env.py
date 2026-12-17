"""Phase 12 bản deploy: biến môi trường ghi đè đúng 2 giá trị của `settings.yaml`; không đặt ⇒ giống hệt file (máy User không đổi)."""
import copy

import pytest
import yaml

from core.settings_loader import SETTINGS_PATH, apply_env_overrides, expand_preset, load_settings


def from_file() -> dict:
    return expand_preset(yaml.safe_load(SETTINGS_PATH.read_text()))


def test_no_env_keeps_file_values(monkeypatch):
    monkeypatch.delenv("HUE_QDRANT_URL", raising=False)
    monkeypatch.delenv("HUE_TRA_WEB", raising=False)
    monkeypatch.delenv("HUE_SO_VET", raising=False)
    monkeypatch.delenv("HUE_PLANNER_ENGINE", raising=False)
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
