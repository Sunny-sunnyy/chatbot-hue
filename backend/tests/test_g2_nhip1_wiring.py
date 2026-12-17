"""Offline wiring tests for Gói 2 Nhịp 1 (`app.py`, `llm_turns`, CB `503`, `dong_goi.sh`, config/docs)."""

import asyncio
import json
import logging
import os
import shutil
import sqlite3
import stat
import subprocess
import time
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest
from api import app as app_mod
from api.route_deps import error_response_for
from api.routes import chat as chat_mod
from api.routes import chat_stream as stream_mod
from api.routes.chat_metrics import METRIC_FIELDS, STREAM_METRIC_FIELDS, new_metrics_dict
from api.state_sqlite import StateSQLite
from core.schema import GenerationError, GeneratorNotReadyError, RetrievalDependencyError
from fastapi import FastAPI
from fastapi.testclient import TestClient
from llm.assistant import AnswerTrace, AssistantFlags
from llm.openai_retry_model import CircuitBreakerOpenError
from llm.web_fallback import SERPER_API_KEY_ENV, SerperCache

REPO_ROOT = Path(__file__).resolve().parents[2]
DONG_GOI = REPO_ROOT / "deploy/02_dong_goi_va_day_len/docker/dong_goi.sh"


def _read_llm_turns(db_path: Path) -> list[sqlite3.Row]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute(
            "SELECT gen_ai_system, gen_ai_request_model, outcome, status_code FROM llm_turns ORDER BY rowid"
        ).fetchall()
    finally:
        conn.close()


def test_build_web_search_fn_forwards_client_and_cache(monkeypatch):
    seen: list[dict] = []

    async def fake_tim_web(query, *, api_key, timeout, http_client=None, cache=None):
        seen.append(
            {
                "query": query,
                "api_key": api_key,
                "timeout": timeout,
                "http_client": http_client,
                "cache": cache,
            }
        )
        return "ok"

    monkeypatch.setattr(app_mod, "tim_web", fake_tim_web)
    monkeypatch.delenv(SERPER_API_KEY_ENV, raising=False)
    settings = {"assistant": {"tra_web_timeout_seconds": 7}}

    default_fn = app_mod.build_web_search_fn(settings)
    assert asyncio.run(default_fn("bún bò")) == "ok"
    assert seen[-1] == {"query": "bún bò", "api_key": None, "timeout": 7.0, "http_client": None, "cache": None}

    sentinel_client, cache = object(), SerperCache()
    monkeypatch.setenv(SERPER_API_KEY_ENV, "test-key-value")
    wired_fn = app_mod.build_web_search_fn(settings, http_client=sentinel_client, cache=cache)
    assert asyncio.run(wired_fn("chùa Thiên Mụ")) == "ok"
    assert seen[-1] == {
        "query": "chùa Thiên Mụ",
        "api_key": "test-key-value",
        "timeout": 7.0,
        "http_client": sentinel_client,
        "cache": cache,
    }


@pytest.mark.parametrize(
    ("tra_web", "pool_env", "cache_env", "close_raises", "expect_pool", "expect_cache"),
    [
        (True, "", "", False, False, False),
        (True, "1", "true", False, True, True),
        (True, "yes", "0", True, True, False),
        (False, "1", "1", False, False, False),
    ],
)
def test_app_lifespan_web_pool_cache_and_shutdown(
    monkeypatch, caplog, tra_web, pool_env, cache_env, close_raises, expect_pool, expect_cache
):
    events: list[str] = []
    build_calls: list[dict] = []

    class FakeClient:
        async def aclose(self):
            events.append("web_aclose")
            if close_raises:
                raise RuntimeError("close failed")

    class FakeStateDB:
        def close(self):
            events.append("state_db_close")

    def fake_tao_http_client():
        events.append("tao_http_client")
        return FakeClient()

    def fake_build_web(settings, *, http_client=None, cache=None):
        build_calls.append({"http_client": http_client, "cache": cache})
        return lambda q: q

    monkeypatch.setattr(app_mod, "setup_logging", lambda: None)
    monkeypatch.setattr(
        app_mod.AssistantFlags, "from_settings", staticmethod(lambda _s: SimpleNamespace(tra_web=tra_web))
    )
    monkeypatch.setattr(app_mod, "tao_http_client", fake_tao_http_client)
    monkeypatch.setattr(app_mod, "build_web_search_fn", fake_build_web)
    monkeypatch.setattr(app_mod, "_init_retrieval", lambda _a, _s: None)
    monkeypatch.setattr(
        app_mod, "_init_tokenizer_and_memory", lambda a, _s: setattr(a.state, "state_db", FakeStateDB())
    )
    monkeypatch.setattr(app_mod, "_init_generator_and_cache", lambda _a, _s: None)
    monkeypatch.setattr(app_mod, "_init_image_route", lambda _a, _s: None)
    monkeypatch.setattr(app_mod, "_register_frontend_and_limits", lambda _a: None)
    monkeypatch.setenv("HUE_WEB_HTTP_POOL", pool_env)
    monkeypatch.setenv("HUE_SERPER_CACHE", cache_env)

    app = app_mod.create_app(settings={})
    with caplog.at_level(logging.WARNING, logger="api"):
        with TestClient(app):
            assert (app.state.web_http_client is not None) is expect_pool
            if tra_web:
                assert len(build_calls) == 1
                assert build_calls[0]["http_client"] is app.state.web_http_client
                assert isinstance(build_calls[0]["cache"], SerperCache) is expect_cache
            else:
                assert build_calls == []
                assert app.state.tim_web is None

    assert "state_db_close" in events
    assert ("web_aclose" in events) is expect_pool
    if close_raises:
        assert any("web HTTP client" in r.getMessage() for r in caplog.records)


def test_chat_and_stream_wire_llm_turns_and_fail_open(tmp_path, monkeypatch):
    db_path = tmp_path / "state.sqlite3"
    db = StateSQLite(db_path)

    async def fake_stream_turn(query, _rs, _cb, _gen, trace, *_args, **_kwargs):
        trace.fixed_outcome = "out_of_scope"
        trace.answer = f"Chào: {query}"
        yield ("delta", trace.answer)

    app = FastAPI()
    app.include_router(chat_mod.router)
    app.state.assistant_flags = AssistantFlags(
        nho_hoi_thoai=False,
        cache_cau_tra_loi=False,
        so_vet=False,
        len_ke_hoach_v2=False,
    )
    app.state.retrieval_ready = True
    app.state.retrieval_service = object()
    app.state.context_builder = object()
    app.state.generator_ready = True
    app.state.generator = SimpleNamespace(provider="openai", model="gpt-6-luna")
    app.state.kham_pha = {}
    app.state.feedback_turns = None

    async def fake_answer_turn(_q, _rs, _cb, _gen, trace, _flags, _rec, _web):
        trace.fixed_outcome = "out_of_scope"
        trace.answer = "Câu trả lời mẫu."

    monkeypatch.setattr(chat_mod, "answer_turn", fake_answer_turn)
    monkeypatch.setattr(stream_mod, "answer_turn_stream_parallel", fake_stream_turn)
    client = TestClient(app)

    try:
        # 1. state_db is None -> backwards-compatible, no writes
        app.state.state_db = None
        assert client.post("/api/chat", json={"query": "Huế ở đâu?"}).status_code == 200
        assert _read_llm_turns(db_path) == []

        # 2. /api/chat with state_db -> records provider & request_model
        app.state.state_db = db
        assert client.post("/api/chat", json={"query": "Huế ở đâu?"}).status_code == 200

        # 3. /api/chat with broken state_db -> fail-open
        class BrokenDB:
            def record_llm_turn(self, _payload):
                raise RuntimeError("disk full")

        app.state.state_db = BrokenDB()
        assert client.post("/api/chat", json={"query": "Huế ở đâu?"}).status_code == 200

        # 4. /api/chat/stream opened stream -> records provider & request_model
        app.state.state_db = db
        with client.stream("POST", "/api/chat/stream", json={"query": "Huế ở đâu?"}) as resp:
            assert resp.status_code == 200
            list(resp.iter_lines())

        # 5. /api/chat/stream pre-stream error -> keeps gen_ai_system=None & request_model=None
        app.state.retrieval_ready = False
        app.state.retrieval_error_status = 503
        app.state.retrieval_error_code = "retrieval_unavailable"
        app.state.retrieval_error_message = "Tạm ngưng."
        assert client.post("/api/chat/stream", json={"query": "Huế ở đâu?"}).status_code == 503

        # 6. stream_answer_events legacy & explicit calls
        async def _consume(gen):
            return [chunk async for chunk in gen]

        async def _empty():
            if False:
                yield ("delta", "")

        def _fixed_trace() -> AnswerTrace:
            return AnswerTrace(answer="Chào.", fixed_outcome="out_of_scope")

        asyncio.run(
            _consume(
                stream_mod.stream_answer_events(
                    _empty(), _fixed_trace(), new_metrics_dict(STREAM_METRIC_FIELDS), time.perf_counter()
                )
            )
        )
        asyncio.run(
            _consume(
                stream_mod.stream_answer_events(
                    _empty(),
                    _fixed_trace(),
                    new_metrics_dict(STREAM_METRIC_FIELDS),
                    time.perf_counter(),
                    state_db=db,
                    gen_ai_system="bedrock",
                    request_model="claude-test",
                )
            )
        )
    finally:
        db.close()

    rows = [tuple(r) for r in _read_llm_turns(db_path)]
    assert rows == [
        ("openai", "gpt-6-luna", "out_of_scope", 200),
        ("openai", "gpt-6-luna", "out_of_scope", 200),
        (None, None, "retrieval_unavailable", 503),
        ("bedrock", "claude-test", "out_of_scope", 200),
    ]


def test_error_response_for_circuit_breaker_returns_503():
    m_direct = new_metrics_dict(METRIC_FIELDS)
    r_direct = error_response_for(CircuitBreakerOpenError("open"), None, m_direct)
    assert r_direct.status_code == 503
    assert json.loads(r_direct.body)["error"]["code"] == "generation_unavailable"
    assert m_direct["outcome"] == "generation_failed"

    wrapped = GenerationError("OpenAI generation encountered unexpected failure")
    wrapped.__cause__ = CircuitBreakerOpenError("open")
    m_wrapped = new_metrics_dict(METRIC_FIELDS)
    r_wrapped = error_response_for(wrapped, None, m_wrapped)
    assert r_wrapped.status_code == 503
    assert m_wrapped["outcome"] == "generation_failed"

    m_plain = new_metrics_dict(METRIC_FIELDS)
    assert error_response_for(GenerationError("boom"), None, m_plain).status_code == 502
    assert m_plain["outcome"] == "generation_failed"

    m_ready = new_metrics_dict(METRIC_FIELDS)
    assert error_response_for(GeneratorNotReadyError("not ready"), None, m_ready).status_code == 502
    assert m_ready["outcome"] is None

    m_ret = new_metrics_dict(METRIC_FIELDS)
    assert error_response_for(RetrievalDependencyError("down"), None, m_ret).status_code == 503


def test_dong_goi_models_src_fail_closed_and_permissions(tmp_path):
    script_text = DONG_GOI.read_text(encoding="utf-8")
    assert "chmod -R a+rX models" in script_text
    assert "rm -rf models" in script_text
    assert "rmdir " not in script_text

    # Fail-closed: non-existent directory
    out_missing = tmp_path / "out_missing"
    res = subprocess.run(
        ["bash", str(DONG_GOI), "abc1234", "openai", "--mode", "ecr"],
        env={**os.environ, "HUE_MODELS_SRC": str(tmp_path / "nope"), "HUE_GOI_RA": str(out_missing)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 1 and "DỪNG:" in res.stderr
    assert not out_missing.exists()

    # Fail-closed: directory with only an empty subdir
    empty_models = tmp_path / "empty_models"
    (empty_models / "e5-small").mkdir(parents=True)
    out_empty = tmp_path / "out_empty"
    res_empty = subprocess.run(
        ["bash", str(DONG_GOI), "abc1234", "openai", "--mode", "ecr"],
        env={**os.environ, "HUE_MODELS_SRC": str(empty_models), "HUE_GOI_RA": str(out_empty)},
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_empty.returncode == 1 and "DỪNG:" in res_empty.stderr
    assert not out_empty.exists()

    # Happy path with 0700 dir, 0600 file, and symlink to 0600 file (fake docker + chup_chi_muc.sh)
    stage_bin = tmp_path / "bin"
    stage_bin.mkdir()
    fake_docker = stage_bin / "docker"
    cfg_src = tmp_path / "cfg_src"
    cfg_src.mkdir()
    (cfg_src / "logging.yaml").write_text("handlers: {}\n", encoding="utf-8")
    (cfg_src / "settings.yaml").write_text(
        "full_corpus_generation:\n  provider: bedrock\n"
        "assistant:\n  so_tay: true\n  ho_so_chu_de: true\n"
        "slide_designer_cfg:\n  use_llm: true\n",
        encoding="utf-8",
    )
    fake_docker.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'if [ "$1" = "image" ] && [ "$2" = "inspect" ]; then exit 0; fi\n'
        'if [ "$1" = "run" ] && [[ "$*" == *"--entrypoint tar"* ]]; then\n'
        f'  tar -C "{cfg_src}" -cf - .\n'
        "  exit 0\n"
        "fi\n"
        'if [ "$1" = "run" ] && [[ "$*" == *"--entrypoint python"* ]]; then exit 0; fi\n'
        "exit 1\n",
        encoding="utf-8",
    )
    fake_docker.chmod(0o755)

    goi_dir = tmp_path / "goi_src"
    goi_dir.mkdir()
    for name in ("dong_goi.sh", "compose.yml", "Caddyfile", "nap_chi_muc.sh", "keo_bi_mat_ssm.sh"):
        shutil.copy2(DONG_GOI.parent / name, goi_dir / name)
    chup = goi_dir / "chup_chi_muc.sh"
    chup.write_text('#!/usr/bin/env bash\nprintf "snap" > "$1"\n', encoding="utf-8")
    chup.chmod(0o755)

    ext_tok = tmp_path / "tok.model"
    ext_tok.write_bytes(b"tok")
    ext_tok.chmod(0o600)
    models_src = tmp_path / "models_src"
    e5_dir = models_src / "e5-small"
    e5_dir.mkdir(parents=True)
    model_file = e5_dir / "model.onnx"
    model_file.write_bytes(b"onnx")
    model_file.chmod(0o600)
    (e5_dir / "sentencepiece.bpe.model").symlink_to(ext_tok)
    e5_dir.chmod(0o700)

    out_ok = tmp_path / "out_ok"
    res_ok = subprocess.run(
        ["bash", str(goi_dir / "dong_goi.sh"), "abc1234", "openai", "--mode", "ecr"],
        env={
            **os.environ,
            "PATH": f"{stage_bin}:{os.environ.get('PATH', '')}",
            "HUE_MODELS_SRC": str(models_src),
            "HUE_GOI_RA": str(out_ok),
        },
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_ok.returncode == 0, res_ok.stderr
    packed_dir = out_ok / "models" / "e5-small"
    packed_model = packed_dir / "model.onnx"
    packed_tok = packed_dir / "sentencepiece.bpe.model"
    assert not packed_tok.is_symlink()
    assert stat.S_IMODE(packed_dir.stat().st_mode) & 0o555 == 0o555
    assert stat.S_IMODE(packed_model.stat().st_mode) & 0o444 == 0o444
    assert stat.S_IMODE(packed_tok.stat().st_mode) & 0o444 == 0o444
    sums = (out_ok / "SHA256SUMS").read_text(encoding="utf-8")
    assert "models/e5-small/model.onnx" in sums and "models/e5-small/sentencepiece.bpe.model" in sums
    chk = subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=out_ok, capture_output=True, text=True, check=False)
    assert chk.returncode == 0, chk.stderr


def test_pyproject_default_groups_precommit_and_docs():
    py = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert py["tool"]["uv"]["default-groups"] == ["dev", "ml", "evaluation"]

    hook = (REPO_ROOT / ".githooks/pre-commit").read_text(encoding="utf-8")
    assert 'uv run --quiet --no-sync --project "$main_root" python .githooks/overlap_scan.py --staged' in hook

    guide4 = (REPO_ROOT / "deploy/03_mang_va_may_chu/guide/4_keo_goi_va_bat_he_thong.md").read_text(encoding="utf-8")
    assert 'if [ -d "$STAGE/models" ]' in guide4 and "/srv/hue/models" in guide4

    guide6 = (REPO_ROOT / "deploy/05_van_hanh_va_pha_sach/guide/6_van_hanh_va_nang_cap.md").read_text(encoding="utf-8")
    assert "truoc/models" in guide6 and 'if [ -d "$STAGE/models" ]' in guide6

    for rel in (
        "deploy/02_dong_goi_va_day_len/guide/2_dong_goi_va_day_len.md",
        "deploy/03_mang_va_may_chu/guide/4_keo_goi_va_bat_he_thong.md",
        "deploy/04_giam_sat_va_quan_sat/guide/5_bat_giam_sat_va_kiem_tra.md",
        "deploy/05_van_hanh_va_pha_sach/guide/6_van_hanh_va_nang_cap.md",
        "deploy/README.md",
    ):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        for stale in ("t3a.medium", "t3a.large", "CPUCreditBalance"):
            assert stale not in text, f"{rel} still contains {stale}"
