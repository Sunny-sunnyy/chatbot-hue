"""Ranh giới của trợ lý Phase 9 (plan B0 `docs/superpowers/plans/2026-11-02-phase-9-b0-plan.md` D2, D3; T-3, T-4) — chỉ đọc mã nguồn, 0 mạng.

T-3: trong cây import của chatbot (`api.app`) chỉ module được phép mới import thư viện gọi mạng, mỗi nhà cung cấp một module; module khác chỉ được
import lớp lỗi. Cây dựng **tĩnh bằng AST**, gồm cả import nằm trong hàm (nạp lười) — `sys.modules` sau `import api.app` sót loại này (review C124 m-1).
Giới hạn: import động (`importlib`, `__import__`) không theo được. Thêm module / nhà cung cấp mới (vd Serper ở B6) ⇒ sửa `ALLOWED` có chủ đích.

T-4: mọi công cụ chỉ nhận đúng tham số đã khai (tham số model thấy = tham số vị trí; phần code điền = keyword-only); không tham số nào là URL.
"""
import ast
import inspect
from pathlib import Path

from llm.assistant import TOOLS

BACKEND = Path(__file__).resolve().parents[1]
NETWORK_PACKAGES = ("openai", "agents", "httpx", "requests", "aiohttp", "urllib.request", "http.client", "socket", "websockets",
                    "huggingface_hub")
ALLOWED = {
    "llm.generator_openai_full_corpus": {"openai", "agents"},  # OpenAI — mọi lần gọi model
    "llm.bedrock_model": {"httpx"},  # 21/11/2026: lớp nối Claude trên Amazon Bedrock — tự ký yêu cầu rồi gọi `/model/<mã>/invoke`; mang cùng nội dung như lời gọi model ở dòng trên
    "embedding.full_corpus": {"httpx", "huggingface_hub"},  # OpenRouter (candidate Qwen3) + tải model e5 từ HF Hub (không mang chữ người dùng)
    "llm.web_fallback": {"httpx"},  # B6 D3: Serper — module duy nhất gọi web (truy vấn = câu hỏi lượt này, đã bỏ SĐT / email)
    "llm.weather_forecast": {"httpx"},  # B5b D2: Open-Meteo — module duy nhất gọi dịch vụ thời tiết (chỉ toạ độ cố định + tham số do code, không chữ người dùng)
}
# Module chỉ được import vài TÊN của một gói mạng, không cả gói. Phase 10 A1 (plan D3): `image_recognition` chỉ DỰNG `Agent` / `ModelSettings`;
# lần gọi model vẫn qua `generator._run` (hạn giờ, lỗi, tiền) — import thêm `Runner` (gọi model thẳng) phải làm test đỏ.
ALLOWED_NAMES = {
    "llm.image_recognition": {"agents": {"Agent", "ModelSettings"}},
    # Lớp mỏng quanh model OpenAI của SDK (đường `provider: openai`, 23/11/2026): kế thừa ĐÚNG lớp model đó để ghi loại lỗi + gọi lại một lần khi 5xx / rớt
    # kết nối; không tự gọi mạng — lời gọi vẫn là của lớp cha, dựng trong `generator_openai_full_corpus`. Import thêm client của OpenAI hay `Runner` ở
    # file đó phải làm test đỏ (lớp LỖI của `openai` thì module nào cũng được import).
    "llm.openai_retry_model": {"agents": {"OpenAIResponsesModel"}},
    "llm.generation.telemetry": {"agents": {"RunHooks", "RunConfig"}},
    "llm.generation.agent_factory": {
        "agents": {"Agent", "ModelSettings", "function_tool", "ToolsToFinalOutputResult"},
        "openai.types.shared": {"Reasoning"},
    },
    # Slide Designer Agent (Đợt 5A): tách biệt hoàn toàn khỏi RAG Agent — chỉ dùng AsyncOpenAI cho Structured Outputs (không agents/httpx/web).
    "llm.slide_designer": {"openai": {"AsyncOpenAI"}},
    # Lớp nối Bedrock chỉ mượn KIỂU DỮ LIỆU của Agents SDK / OpenAI để trả kết quả đúng khuôn; lời gọi mạng duy nhất của nó là httpx (ở `ALLOWED`).
    # Import thêm client của OpenAI hay `Runner` ở file đó phải làm test đỏ.
    "llm.bedrock_model": {
        "agents.items": {"ModelResponse"}, "agents.models.interface": {"Model"}, "agents.tool": {"FunctionTool"}, "agents.usage": {"Usage"},
        "openai.types.responses": {"Response", "ResponseCompletedEvent", "ResponseTextDeltaEvent"},
        "openai.types.responses.response_usage": {"InputTokensDetails", "OutputTokensDetails"},
    },
}
EXPECTED_TOOLS = {"tim_kho": ("cau_tim",)}


def _module_file(name: str) -> Path | None:
    path = BACKEND / name.replace(".", "/")
    for candidate in (path.with_suffix(".py"), path / "__init__.py"):
        if candidate.is_file():
            return candidate
    return None


def _resolve_import_from(src_mod: str, is_init: bool, node: ast.ImportFrom) -> str:
    mod = node.module or ""
    if node.level == 0:
        return mod
    parts = src_mod.split(".") if src_mod else []
    pkg_parts = parts if is_init else parts[:-1]
    up = node.level - 1
    base = pkg_parts[: len(pkg_parts) - up] if up < len(pkg_parts) else []
    return ".".join([*base, mod] if mod else base)


def _module_identity(path: Path, module_name: str | None = None) -> tuple[str, bool]:
    if module_name is not None:
        return module_name, path.name == "__init__.py"
    if path.is_relative_to(BACKEND):
        rel = path.relative_to(BACKEND).as_posix()
        is_init = rel.endswith("/__init__.py") or rel == "__init__.py"
        mod = rel[:-3].replace("/", ".")
        if is_init:
            mod = mod[: -len(".__init__")]
        return mod, is_init
    return path.stem, path.name == "__init__.py"


def _imports(path: Path, module_name: str | None = None) -> list[tuple[str, list[str]]]:
    """(module, tên được import) của mọi câu import trong file, ở mọi độ sâu (kể cả trong hàm và relative import)."""
    src_mod, is_init = _module_identity(path, module_name)
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.extend((alias.name, []) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            resolved = _resolve_import_from(src_mod, is_init, node)
            if resolved:
                found.append((resolved, [alias.name for alias in node.names]))
    return found


def _project_targets(module: str, names: list[str]) -> list[str]:
    """Module dự án mà một câu import nạp: chính nó, các gói cha, và `from gói import module_con`."""
    parts = module.split(".")
    targets = [".".join(parts[:i]) for i in range(1, len(parts) + 1)]
    targets += [f"{module}.{name}" for name in names]
    return [t for t in targets if _module_file(t) is not None]


def import_tree(root: str = "api.app") -> dict[str, list[tuple[str, list[str]]]]:
    tree, todo = {}, [root]
    while todo:
        name = todo.pop()
        if name in tree:
            continue
        tree[name] = _imports(_module_file(name), module_name=name)
        for module, names in tree[name]:
            todo.extend(_project_targets(module, names))
    return tree


def _network_package(module: str, names: list[str] | tuple[str, ...] = ()) -> str | None:
    direct = next((p for p in NETWORK_PACKAGES if module == p or module.startswith(p + ".")), None)
    if direct is not None:
        return direct
    for name in names:
        sub = f"{module}.{name}"
        hit = next((p for p in NETWORK_PACKAGES if sub == p or sub.startswith(p + ".")), None)
        if hit is not None:
            return hit
    return None


def _only_error_classes(module: str, names: list[str]) -> bool:
    if module == "agents.exceptions":
        return True
    return module == "openai" and bool(names) and all(n.endswith(("Error", "Exception")) for n in names)


def test_tree_follows_lazy_imports():
    tree = import_tree()
    # chạm cả ba nơi cần kiểm + một module chỉ nạp trong hàm (`ingestion/chunking/full_corpus_chunker.py`) ⇒ cây đi đúng đường
    assert {"api.routes.chat", "llm.assistant", "llm.generator_openai_full_corpus", "embedding.full_corpus", "ingestion.preview"} <= set(tree)


def _find_network_violations(tree: dict[str, list[tuple[str, list[str]]]]) -> list[str]:
    violations = []
    for name, imports in tree.items():
        for module, names in imports:
            package = _network_package(module, names)
            if package is None or package in ALLOWED.get(name, set()) or _only_error_classes(module, names):
                continue
            if names and set(names) <= ALLOWED_NAMES.get(name, {}).get(module, set()):
                continue
            violations.append(f"{name}: {module} {names}")
    return violations


def test_only_allowed_modules_import_network_clients():
    assert _find_network_violations(import_tree()) == []


def test_assistant_core_imports_no_network_or_sdk():
    tree = import_tree()
    parts = [k for k in sorted(tree) if k.startswith("llm.assistant_parts.")]
    assert parts  # không được pass rỗng khi đổi cấu trúc package
    for mod in ("llm.assistant", *parts):
        assert [
            (m, names) for m, names in tree[mod] if _network_package(m, names)
        ] == [], f"Unexpected network/SDK import in {mod}"


def test_boundary_scanner_catches_assistant_parts_relative_and_submodule_imports(tmp_path: Path):
    """Carbon 1 #16 + Codex 1 #12: chứng minh bắt được 3 lỗ hổng: `llm.assistant_parts.*`, relative import, `from urllib import request` / `from http import client`."""
    # 1. `from urllib import request` và `from http import client` phải bị bắt (trong khi `from urllib import parse` hợp lệ)
    assert _network_package("urllib", ["request"]) == "urllib.request"
    assert _network_package("http", ["client"]) == "http.client"
    assert _network_package("urllib", ["parse"]) is None
    assert _find_network_violations({"llm.sample": [("urllib", ["request"]), ("http", ["client"])]}) == [
        "llm.sample: urllib ['request']",
        "llm.sample: http ['client']",
    ]

    # 2. Relative import (`node.level > 0`) được phân giải chính xác sang module đích
    sample_file = tmp_path / "flags.py"
    sample_file.write_text("from ..web_fallback import search_web\nfrom . import tools_place\n", encoding="utf-8")
    resolved = _imports(sample_file, module_name="llm.assistant_parts.flags")
    assert ("llm.web_fallback", ["search_web"]) in resolved
    assert ("llm.assistant_parts", ["tools_place"]) in resolved

    # 3. `llm.assistant_parts.*` nhập gói mạng phải bị lộ khi quét
    fake_tree = {"llm.assistant_parts.flags": [("httpx", [])]}
    assert _find_network_violations(fake_tree) == ["llm.assistant_parts.flags: httpx []"]


def test_tools_take_only_declared_parameters_and_no_url():
    assert set(TOOLS) == set(EXPECTED_TOOLS)
    model_kinds = (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    for name, tool in TOOLS.items():
        params = tuple(p.name for p in inspect.signature(tool).parameters.values() if p.kind in model_kinds)
        assert params == EXPECTED_TOOLS[name]
        assert not [p for p in params if any(bad in p.lower() for bad in ("url", "link", "href", "uri"))]
