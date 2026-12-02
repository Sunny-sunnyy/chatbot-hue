"""AST import-boundary and private cross-import guard for backend production layers."""

import ast
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROD_PACKAGES = (
    "core",
    "scoring",
    "embedding",
    "reranking",
    "vectorstore",
    "ingestion",
    "retrieval",
    "llm",
    "api",
    "ops",
)
LAYER_RANK = {
    "core": 0,
    "scoring": 0,
    "embedding": 1,
    "reranking": 1,
    "vectorstore": 2,
    "ingestion": 3,
    "retrieval": 4,
    "llm": 5,
    "api": 6,
    "ops": 7,
}
FORBIDDEN_ALWAYS = frozenset({"evaluation", "experiments"})

# Only upward layer edge across all 10 prod packages is the offline verification CLI
# `ingestion/verify_incremental_update.py` instantiating `FullCorpusRetrievalService` to compare search parity.
ALLOWED_LAYER_VIOLATIONS: frozenset[tuple[str, str]] = frozenset(
    {
        ("ingestion/verify_incremental_update.py", "retrieval.full_corpus"),
    }
)

# Pre-existing `alias._priv` accesses in unowned `llm/` modules; exact equality catches any new private access.
ALLOWED_PRIVATE_IMPORTS: frozenset[tuple[str, str, str]] = frozenset(
    {
        ("llm/nearby_places.py", "llm.distances", "_km"),
        ("llm/nearby_places.py", "llm.distances", "_phut"),
        ("llm/place_comparison.py", "llm.distances", "_km"),
        ("llm/place_comparison.py", "llm.distances", "_phut"),
        ("llm/topic_profiles.py", "llm.trip_handbook", "_NHAN_GIO"),
        ("llm/topic_profiles.py", "llm.trip_handbook", "_ve_chu"),
        ("llm/weather_alternatives.py", "llm.distances", "_km"),
        ("llm/weather_alternatives.py", "llm.distances", "_phut"),
    }
)


def _resolve_import_from(src_mod: str, is_init: bool, node: ast.ImportFrom) -> str:
    mod = node.module or ""
    if node.level == 0:
        return mod
    parts = src_mod.split(".")
    pkg_parts = parts if is_init else parts[:-1]
    up = node.level - 1
    base = pkg_parts[: len(pkg_parts) - up] if up < len(pkg_parts) else []
    return ".".join([*base, mod] if mod else base)


def _is_layer_violation(src_pkg: str, target_mod: str) -> bool:
    top = target_mod.split(".", 1)[0] if target_mod else ""
    if not top:
        return False
    if top in LAYER_RANK and LAYER_RANK[top] > LAYER_RANK[src_pkg]:
        return True
    return top in FORBIDDEN_ALWAYS


def _is_private_name(name: str) -> bool:
    return name.startswith("_") and not (name.startswith("__") and name.endswith("__"))


def _resolve_attr_module(node: ast.AST, mod_aliases: dict[str, str]) -> str | None:
    if isinstance(node, ast.Name):
        return mod_aliases.get(node.id)
    if isinstance(node, ast.Attribute):
        parent = _resolve_attr_module(node.value, mod_aliases)
        return f"{parent}.{node.attr}" if parent else None
    return None


def scan_source(source: str, rel_path: str) -> tuple[set[tuple[str, str]], set[tuple[str, str, str]]]:
    """Scan one Python source file for layer violations and private cross-imports (including module aliases)."""
    src_pkg = rel_path.split("/", 1)[0]
    is_init = rel_path.endswith("/__init__.py") or rel_path == "__init__.py"
    src_mod = rel_path[:-3].replace("/", ".")
    if is_init:
        src_mod = src_mod[: -len(".__init__")]
    tree = ast.parse(source, filename=rel_path)
    layer_hits: set[tuple[str, str]] = set()
    private_hits: set[tuple[str, str, str]] = set()
    mod_aliases: dict[str, str] = {}

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if _is_layer_violation(src_pkg, alias.name):
                    layer_hits.add((rel_path, alias.name))
                local_name = alias.asname or alias.name.split(".", 1)[0]
                mod_aliases[local_name] = alias.name if alias.asname else alias.name.split(".", 1)[0]
        elif isinstance(node, ast.ImportFrom):
            full_mod = _resolve_import_from(src_mod, is_init, node)
            if _is_layer_violation(src_pkg, full_mod):
                layer_hits.add((rel_path, full_mod))
            for alias in node.names:
                if _is_private_name(alias.name):
                    if full_mod and full_mod != src_mod:
                        private_hits.add((rel_path, full_mod, alias.name))
                elif full_mod and alias.name != "*":
                    mod_aliases[alias.asname or alias.name] = f"{full_mod}.{alias.name}"

    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and _is_private_name(node.attr):
            target_mod = _resolve_attr_module(node.value, mod_aliases)
            if target_mod and target_mod != src_mod:
                private_hits.add((rel_path, target_mod, node.attr))
    return layer_hits, private_hits


def scan_backend_tree(root: Path = BACKEND_DIR) -> tuple[set[tuple[str, str]], set[tuple[str, str, str]]]:
    """Scan all product modules across all 10 production packages."""
    all_layers: set[tuple[str, str]] = set()
    all_privates: set[tuple[str, str, str]] = set()
    for pkg in PROD_PACKAGES:
        pkg_dir = root / pkg
        if not pkg_dir.is_dir():
            continue
        for py_file in sorted(pkg_dir.rglob("*.py")):
            rel_path = py_file.relative_to(root).as_posix()
            layers, privates = scan_source(py_file.read_text(encoding="utf-8"), rel_path)
            all_layers |= layers
            all_privates |= privates
    return all_layers, all_privates


def test_dag_layer_boundaries_exact_baseline():
    found, _ = scan_backend_tree()
    unexpected = sorted(found - ALLOWED_LAYER_VIOLATIONS)
    stale = sorted(ALLOWED_LAYER_VIOLATIONS - found)
    assert not unexpected, f"New upward/forbidden layer imports detected: {unexpected}"
    assert not stale, f"Stale entries in ALLOWED_LAYER_VIOLATIONS (remove fixed edges): {stale}"


def test_private_cross_imports_exact_baseline():
    _, found = scan_backend_tree()
    unexpected = sorted(found - ALLOWED_PRIVATE_IMPORTS)
    stale = sorted(ALLOWED_PRIVATE_IMPORTS - found)
    assert not unexpected, f"New private cross-imports detected: {unexpected}"
    assert not stale, f"Stale entries in ALLOWED_PRIVATE_IMPORTS (remove fixed edges): {stale}"


def test_boundary_scanner_positive_self_check(tmp_path: Path):
    """Positive self-check against false-green passes: synthetic violations must be caught."""
    (tmp_path / "core").mkdir()
    (tmp_path / "retrieval").mkdir()
    (tmp_path / "llm").mkdir()
    (tmp_path / "api").mkdir()

    (tmp_path / "core" / "bad_core.py").write_text("from llm.assistant import AssistantFlags\n", encoding="utf-8")
    (tmp_path / "retrieval" / "bad_ret.py").write_text("import api.app\n", encoding="utf-8")
    (tmp_path / "llm" / "bad_llm.py").write_text(
        "import ops.preflight\nfrom .other import _private_helper\n",
        encoding="utf-8",
    )
    (tmp_path / "api" / "bad_api.py").write_text("from evaluation.full_corpus_eval import main\n", encoding="utf-8")

    layers, privates = scan_backend_tree(tmp_path)
    assert ("core/bad_core.py", "llm.assistant") in layers
    assert ("retrieval/bad_ret.py", "api.app") in layers
    assert ("llm/bad_llm.py", "ops.preflight") in layers
    assert ("api/bad_api.py", "evaluation.full_corpus_eval") in layers
    assert ("llm/bad_llm.py", "llm.other", "_private_helper") in privates

    # Verify ops -> llm is permitted while ops -> evaluation is forbidden.
    (tmp_path / "ops").mkdir()
    (tmp_path / "ops" / "ok_and_bad.py").write_text(
        "from llm.assistant import AssistantFlags\nfrom experiments.x import y\n",
        encoding="utf-8",
    )
    ops_layers, _ = scan_source((tmp_path / "ops" / "ok_and_bad.py").read_text(encoding="utf-8"), "ops/ok_and_bad.py")
    assert ops_layers == {("ops/ok_and_bad.py", "experiments.x")}

    # Verify __init__.py relative imports resolve within package (no false layer hit, accurate private target).
    core_init_layers, _ = scan_source("from .evaluation import x\n", "core/__init__.py")
    assert core_init_layers == set()
    init_layers, init_privates = scan_source("from .flags import _helper\n", "llm/assistant_parts/__init__.py")
    assert init_layers == set()
    assert init_privates == {("llm/assistant_parts/__init__.py", "llm.assistant_parts.flags", "_helper")}

    # Verify expanded lower/pipeline layers and alias-based private accesses are caught.
    _, alias_priv = scan_source(
        "import llm.other as mod_a\nfrom . import sibling as mod_b\nimport llm.third\n"
        "mod_a._secret()\nmod_b._internal()\nllm.third._hidden()\n",
        "llm/caller.py",
    )
    assert alias_priv == {
        ("llm/caller.py", "llm.other", "_secret"),
        ("llm/caller.py", "llm.sibling", "_internal"),
        ("llm/caller.py", "llm.third", "_hidden"),
    }
    emb_layers, _ = scan_source("from retrieval.full_corpus import FullCorpusResult\n", "embedding/bad_emb.py")
    assert ("embedding/bad_emb.py", "retrieval.full_corpus") in emb_layers
    vec_layers, _ = scan_source("import ingestion.source_state\n", "vectorstore/bad_vec.py")
    assert ("vectorstore/bad_vec.py", "ingestion.source_state") in vec_layers
