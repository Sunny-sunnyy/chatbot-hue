"""Load application settings from config/settings.yaml."""
import copy
import math
import os
from pathlib import Path

import yaml

BACKEND_DIR = Path(__file__).resolve().parents[1]
SETTINGS_PATH = BACKEND_DIR / "config" / "settings.yaml"

# Preset v1 (Nhịp 2 Hạng #9): gom mặc định đã chốt để `settings.yaml` gọn < 60 dòng mà giữ 100% tương thích ngược.
_PRESET_V1: dict = {
    "full_corpus": {
        "knowledge_base": {
            "root_dir": "../knowledge-base-hue",
            "include_globs": [
                "foods/**/*.md",
                "heritages/**/*.md",
                "festivals/**/*.md",
                "performing_arts/**/*.md",
                "travel/places/**/*.md",
                "travel/services/**/*.md",
                "travel/tickets/**/*.md",
            ],
            "exclude_parts": ["evaluation", "_source-dumps", "meta"],
            "exclude_files": [
                "travel/services/services-research-and-entities-inventory.md",
                "travel/tickets/tickets-research-and-entities-inventory.md",
                "performing_arts/performing-arts-entities-inventory.md",
            ],
        },
        "conditions_file": "../knowledge-base-hue/meta/full_corpus_conditions.json",
        "embedding_models": [
            {
                "id": "intfloat/multilingual-e5-small",
                "max_tokens": 512,
                "prefix": "passage: ",
                "word_segment": False,
            },
        ],
    },
    "vector_database": {"url": "http://localhost:6335", "timeout": 30},
    "full_corpus_runtime": {
        "candidate_id": "e5-small-384",
        "retrieval_treatment": "dense_bm25_rrf",
        "reranker": "none",
        "rerank_enabled": False,
        "rerank_mode": "off",
        "rerank_pool": 12,
        "rerank_timeout_seconds": 1.5,
    },
    "full_corpus_generation": {
        "provider": "openai",
        "model": "gpt-6-luna",
        "api_key_env": "OPENAI_API_KEY",
        "token_encoding": "o200k_base",
        "timeout_seconds": 45,
        "max_context_documents": 10,
        "bedrock": {
            "model": "global.anthropic.claude-sonnet-5-5",
            "region": "ap-southeast-1",
            "max_tokens": 128000,
            "sua_lich_timeout_seconds": 10,
            "reasoning_sua_lich": "high",
            "reasoning_default": "high",
            "cong_cong_cu": "tu_khoa",
            "creds_file_env": "HUE_BEDROCK_CREDS_FILE",
        },
    },
    "slide_designer_cfg": {
        "model": "gpt-6-luna",
        "use_llm": False,
        "max_retries": 1,
        "timeout_seconds": 30,
        "fallback_code_only": True,
        "reasoning_effort": "low",
    },
    "assistant": {
        "router": True,
        "today_line": False,
        "may_have_changed_notice": True,
        "router_timeout_seconds": 10,
        "so_vong_cong_cu": 5,
        "so_lan_tim_kho": 3,
        "song_song_tra_loi": True,
        "lan_tim_dau": "v0",
        "tim_them": True,
        "nho_hoi_thoai": True,
        "nho_cau_tra_loi": True,
        "nho_dap_cuoc_co_lich": True,
        "lich_trinh": False,
        "ban_do_lich": True,
        "lich_trinh_bieu_mau": True,
        "tra_web": True,
        "tra_web_timeout_seconds": 5,
        "thoi_tiet": True,
        "cong_cong_cu": "linh_hoat",
        "bao_lu_cong_cu": True,
        "khoang_cach": True,
        "vong_cuoi_chi_viet": False,
        "khoang_cach_trang_thai": False,
        "gan_diem": True,
        "gan_diem_gio": True,
        "liet_ke_bai": True,
        "su_kien_theo_ngay": True,
        "khoang_cach_tinh_san": True,
        "ngay_lich": True,
        "so_vet": False,
        "so_tay": True,
        "ho_so_chu_de": True,
        "chu_de_trang_chu": True,
        "het_luot_bo_cong_cu": True,
        "tach_cau_tim_model": True,
        "het_luot_viet_lai": True,
        "chong_lap_cong_cu": True,
        "cuu_max_turns": True,
        "siet_tro_chuyen": False,
        "goi_y_mua_nang": True,
        "so_sanh_diem_den": True,
        "kiem_du_bang_chung": False,
        "canh_bao_vong_con_lai": True,
        "toi_uu_dot2_va_viet_lai": True,
        "kiem_trich_dan_cau": True,
        "giu_chu_toi_kiem": True,
        "the_noi": True,
        "noi_khac_tu_choi": True,
        "cau_nhieu_y": True,
        "web_cau_noi_tiep": True,
        "web_chi_khi_tu_choi": True,
        "tim_theo_ve": True,
        "tim_ve_bo_cut": True,
        "len_ke_hoach_v2": True,
        "planner_engine": "greedy_v2",
        "len_ke_hoach_o_hien": [
            "so_ngay", "nguoi_lon", "tre_em",
            "kieu_di", "so_thich", "ngay_di", "ngan_sach",
        ],
        "anh_lich": True,
        "sua_lich_v2": True,
        "sua_lich_chua_ho_tro": True,
        "noi_dong_tam_ngung": True,
        "sua_lich_doi_cho_code": True,
        "sua_lich_buoi_toi": True,
        "sua_lich_doi_cho_ngay": True,
        "sua_lich_kem_hoi": True,
        "sua_lich_them_khong_the": True,
        "sua_lich_them_day": True,
        "sua_lich_them_han_che": True,
        "sua_lich_hoi_truoc": True,
        "sua_lich_hoan_tac": True,
        "sua_lich_them_khu": True,
        "toi_nhe": True,
        "toi_goi_ten": True,
        "bo_toi_hoi_lai": True,
        "bo_toi_de_trong": False,
        "nho_ten_goi_y": True,
        "cache_cau_tra_loi": True,
        "noi_that_lam_thay": True,
        "len_lich_dan_trang": True,
        "danh_sach_noi_that": True,
        "xuat_pptx": True,
        "lich_vao_hoi_thuong": True,
        "luu_tru_lich": True,
        "quan_lich": True,
        "quan_trua_kho_truoc": True,
        "len_ke_hoach_so_thich_an": ["chup_anh"],
        "xuat_nang_cao": True,
        "slide_designer": True,
        "tinh_ve_tham_quan": False,
        "goi_y_luu_tru": True,
        "dinh_tuyen_gpt6": True,
        "tro_ly_cau_noi_gpt6": True,
        "noi_dung_dai_gpt6": True,
        "ho_so_muc_reasoning": "low",
        "lap_lich_tu_do": True,
    },
    "anh": {
        "bat": True,
        "max_bytes": 10485760,
        "max_pixels": 40000000,
        "canh_dai": 1024,
        "timeout": 20,
        "che_do_tu_choi": "mac_dinh",
        "vision_cascade_enabled": False,
    },
}


def _deep_merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def expand_preset(raw: dict) -> dict:
    """Mở rộng `preset: v1` (nếu có) thành dict cấu hình đầy đủ mà không áp biến môi trường."""
    if isinstance(raw, dict) and raw.get("preset") == "v1":
        override = {k: v for k, v in raw.items() if k != "preset"}
        return _deep_merge(_PRESET_V1, override)
    return raw


def load_settings(validate_private_paths: bool = True):
    """Load settings and validate the full-corpus groups fail-closed."""
    with SETTINGS_PATH.open() as file:
        raw = yaml.safe_load(file)
    settings = expand_preset(raw)
    apply_env_overrides(settings, os.environ)
    if "full_corpus" in settings:
        validate_full_corpus_settings(
            settings["full_corpus"], validate_private_paths=validate_private_paths
        )
    if "full_corpus_runtime" in settings or "full_corpus_generation" in settings:
        validate_phase6_settings(settings)
    return settings


# Phase 12 (bản deploy chạy Docker): các giá trị đổi theo máy chạy, đọc từ biến môi trường ở rìa — không đặt ⇒ đúng `settings.yaml` (máy User).
#   HUE_QDRANT_URL     ⇒ vector_database.url (trong compose: http://qdrant:6333 — cổng gốc của Qdrant — thay vì localhost:6335)
#   HUE_TRA_WEB        ⇒ assistant.tra_web ("true" / "false"; bản công khai tắt tới khi User quyết — review spec Phase 9 v10 M-1)
#   HUE_PLANNER_ENGINE      ⇒ assistant.planner_engine (thuộc VALID_PLANNER_ENGINES; M-7, fail-closed ở rìa)
#   HUE_RETRIEVAL_TREATMENT ⇒ full_corpus_runtime.retrieval_treatment (thuộc VALID_RETRIEVAL_TREATMENTS, fail-closed ở rìa)
#   HUE_RERANK_*            ⇒ full_corpus_runtime.{rerank_enabled, rerank_mode, rerank_pool, rerank_onnx_dir} (mặc định tắt)
#   HUE_VISION_*            ⇒ anh.{vision_cascade_enabled, vision_onnx_dir} (mặc định tắt)
PLANNER_ENGINE_ENV = "HUE_PLANNER_ENGINE"
RETRIEVAL_TREATMENT_ENV = "HUE_RETRIEVAL_TREATMENT"
RERANK_ENABLED_ENV = "HUE_RERANK_ENABLED"
RERANK_MODE_ENV = "HUE_RERANK_MODE"
RERANK_POOL_ENV = "HUE_RERANK_POOL"
RERANK_ONNX_DIR_ENV = "HUE_RERANK_ONNX_DIR"
VISION_CASCADE_ENABLED_ENV = "HUE_VISION_CASCADE_ENABLED"
VISION_ONNX_DIR_ENV = "HUE_VISION_ONNX_DIR"


def _parse_env_bool(env, name: str) -> bool | None:
    raw = env.get(name)
    if raw is None:
        return None
    if raw not in ("true", "false"):
        raise ValueError(f"{name} must be 'true' or 'false'")
    return raw == "true"


def apply_env_overrides(settings: dict, env) -> None:
    url = env.get("HUE_QDRANT_URL")
    if url:
        settings["vector_database"]["url"] = url
    if (tra_web := _parse_env_bool(env, "HUE_TRA_WEB")) is not None:
        settings["assistant"]["tra_web"] = tra_web
    if (so_vet := _parse_env_bool(env, "HUE_SO_VET")) is not None:  # sổ vết debug (`core/so_vet.py`) — chỉ máy local
        settings["assistant"]["so_vet"] = so_vet
    planner_engine = env.get(PLANNER_ENGINE_ENV)
    if planner_engine is not None:
        if planner_engine not in VALID_PLANNER_ENGINES:
            raise ValueError(f"{PLANNER_ENGINE_ENV} must be one of {VALID_PLANNER_ENGINES}")
        settings["assistant"]["planner_engine"] = planner_engine
    retrieval_treatment = env.get(RETRIEVAL_TREATMENT_ENV)
    if retrieval_treatment is not None:
        if retrieval_treatment not in VALID_RETRIEVAL_TREATMENTS:
            raise ValueError(f"{RETRIEVAL_TREATMENT_ENV} must be one of {VALID_RETRIEVAL_TREATMENTS}")
        settings["full_corpus_runtime"]["retrieval_treatment"] = retrieval_treatment
    if (rerank_enabled := _parse_env_bool(env, RERANK_ENABLED_ENV)) is not None:
        settings["full_corpus_runtime"]["rerank_enabled"] = rerank_enabled
    rerank_mode = env.get(RERANK_MODE_ENV)
    if rerank_mode is not None:
        if rerank_mode not in VALID_RERANK_MODES:
            raise ValueError(f"{RERANK_MODE_ENV} must be one of {VALID_RERANK_MODES}")
        settings["full_corpus_runtime"]["rerank_mode"] = rerank_mode
    rerank_pool = env.get(RERANK_POOL_ENV)
    if rerank_pool is not None:
        if not (isinstance(rerank_pool, str) and rerank_pool.isascii() and rerank_pool.isdigit()):
            raise ValueError(f"{RERANK_POOL_ENV} must be an integer in [{RERANK_POOL_MIN}, {RERANK_POOL_MAX}]")
        pool_val = int(rerank_pool)
        if not (RERANK_POOL_MIN <= pool_val <= RERANK_POOL_MAX):
            raise ValueError(f"{RERANK_POOL_ENV} must be an integer in [{RERANK_POOL_MIN}, {RERANK_POOL_MAX}]")
        settings["full_corpus_runtime"]["rerank_pool"] = pool_val
    rerank_dir = (env.get(RERANK_ONNX_DIR_ENV) or "").strip()
    if rerank_dir:
        settings["full_corpus_runtime"]["rerank_onnx_dir"] = rerank_dir
    if (vision_enabled := _parse_env_bool(env, VISION_CASCADE_ENABLED_ENV)) is not None:
        settings["anh"]["vision_cascade_enabled"] = vision_enabled
    vision_dir = (env.get(VISION_ONNX_DIR_ENV) or "").strip()
    if vision_dir:
        settings["anh"]["vision_onnx_dir"] = vision_dir


VALID_RETRIEVAL_TREATMENTS = ("dense_bm25_rrf", "native_hybrid_rrf")
VALID_RERANKERS = ("none", "onnx_minilm")
VALID_RERANK_MODES = ("off", "all", "complex_only")
RERANK_POOL_MIN = 1
RERANK_POOL_MAX = 30
VALID_PLANNER_ENGINES = ("greedy_v2", "b1_lite", "cpsat")
# Khớp `llm.image_recognition.CHE_DO_TU_CHOI` + `"conformal_cascade"` (Nhịp 3 `g2-ai-wire`; tránh import `llm` vào `core`).
VALID_IMAGE_REJECTION_MODES = (
    "mac_dinh",
    "confidence_gate",
    "doi_chieu_mau",
    "doi_chieu_canh_tranh",
    "tu_do_truoc",
    "conformal_cascade",
)


def _validate_ai_wire_settings(runtime: dict, anh: dict) -> None:
    rerank_enabled = runtime.get("rerank_enabled")
    if rerank_enabled is not None and not isinstance(rerank_enabled, bool):
        raise ValueError(f"Invalid full_corpus_runtime.rerank_enabled: {rerank_enabled!r}")
    rerank_mode = runtime.get("rerank_mode")
    if rerank_mode is not None and rerank_mode not in VALID_RERANK_MODES:
        raise ValueError(f"Invalid full_corpus_runtime.rerank_mode: {rerank_mode!r}")
    rerank_pool = runtime.get("rerank_pool")
    if rerank_pool is not None and (
        isinstance(rerank_pool, bool)
        or not isinstance(rerank_pool, int)
        or not (RERANK_POOL_MIN <= rerank_pool <= RERANK_POOL_MAX)
    ):
        raise ValueError(f"Invalid full_corpus_runtime.rerank_pool: {rerank_pool!r}")
    rerank_timeout = runtime.get("rerank_timeout_seconds")
    if rerank_timeout is not None and (
        isinstance(rerank_timeout, bool)
        or not isinstance(rerank_timeout, (int, float))
        or not math.isfinite(float(rerank_timeout))
        or rerank_timeout <= 0
    ):
        raise ValueError(f"Invalid full_corpus_runtime.rerank_timeout_seconds: {rerank_timeout!r}")
    vision_enabled = anh.get("vision_cascade_enabled")
    if vision_enabled is not None and not isinstance(vision_enabled, bool):
        raise ValueError(f"Invalid anh.vision_cascade_enabled: {vision_enabled!r}")


def validate_phase6_settings(settings: dict) -> None:
    """Validate Phase 6 full-corpus runtime and generation settings fail-closed."""
    if not isinstance(settings, dict):
        raise ValueError("settings must be a dictionary")

    runtime = settings.get("full_corpus_runtime")
    if not isinstance(runtime, dict):
        raise ValueError("full_corpus_runtime configuration must be a dictionary")
    if runtime.get("candidate_id") != "e5-small-384":
        raise ValueError(f"Invalid full_corpus_runtime.candidate_id: {runtime.get('candidate_id')!r}")
    if runtime.get("retrieval_treatment") not in VALID_RETRIEVAL_TREATMENTS:
        raise ValueError(f"Invalid full_corpus_runtime.retrieval_treatment: {runtime.get('retrieval_treatment')!r}")
    if runtime.get("reranker") not in VALID_RERANKERS:
        raise ValueError(f"Invalid full_corpus_runtime.reranker: {runtime.get('reranker')!r}")
    _validate_ai_wire_settings(runtime, settings.get("anh") or {})

    # Bậc 1b (21/11/2026): hai con số của vòng công cụ là khoá cấu hình ⇒ kiểm kiểu ở rìa (thiếu khoá = dùng giá trị mặc định trong code)
    assistant = settings.get("assistant") or {}
    for key in ("so_vong_cong_cu", "so_lan_tim_kho"):
        value = assistant.get(key)
        if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 1):
            raise ValueError(f"Invalid assistant.{key}: {value!r}")
    planner_engine = assistant.get("planner_engine")
    if planner_engine is not None and planner_engine not in VALID_PLANNER_ENGINES:
        raise ValueError(f"Invalid assistant.planner_engine: {planner_engine!r}")
    rejection_mode = (settings.get("anh") or {}).get("che_do_tu_choi")
    if rejection_mode is not None and rejection_mode not in VALID_IMAGE_REJECTION_MODES:
        raise ValueError(f"Invalid anh.che_do_tu_choi: {rejection_mode!r}")

    generation = settings.get("full_corpus_generation")
    if not isinstance(generation, dict):
        raise ValueError("full_corpus_generation configuration must be a dictionary")

    forbidden_keys = {
        "temperature",
        "top_p",
        "reasoning_effort",
        "verbosity",
        "fallback",
        "retry",
        "require_parameters",
        "base_url",
    }
    found_forbidden = forbidden_keys.intersection(generation.keys())
    if found_forbidden:
        raise ValueError(f"full_corpus_generation contains forbidden keys: {sorted(found_forbidden)}")

    if generation.get("provider") not in ("openai", "bedrock"):
        raise ValueError(f"Invalid provider: {generation.get('provider')!r}")
    if generation["provider"] == "bedrock":  # đổi tạm 21/11/2026: các dòng dưới (model luna, khoá OpenAI) vẫn kiểm — người chấm và đường về dùng chúng
        bedrock = generation.get("bedrock")
        if not isinstance(bedrock, dict):
            raise ValueError("full_corpus_generation.bedrock must be a dictionary when provider is bedrock")
        for key in ("model", "region", "creds_file_env"):
            if not isinstance(bedrock.get(key), str) or not bedrock[key]:
                raise ValueError(f"Invalid full_corpus_generation.bedrock.{key}: {bedrock.get(key)!r}")
        if not isinstance(bedrock.get("max_tokens"), int) or bedrock["max_tokens"] <= 0:
            raise ValueError(f"Invalid full_corpus_generation.bedrock.max_tokens: {bedrock.get('max_tokens')!r}")
        if bedrock.get("cong_cong_cu", "tu_khoa") not in ("tu_khoa", "luon"):
            raise ValueError(f"Invalid full_corpus_generation.bedrock.cong_cong_cu: {bedrock.get('cong_cong_cu')!r}")
        timeout = bedrock.get("sua_lich_timeout_seconds")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
            raise ValueError(f"Invalid full_corpus_generation.bedrock.sua_lich_timeout_seconds: {timeout!r}")
        for key in ("reasoning_default", "reasoning_sua_lich"):
            if bedrock.get(key) not in ("none", "low", "medium", "high"):
                raise ValueError(f"Invalid full_corpus_generation.bedrock.{key}: {bedrock.get(key)!r}")
    if generation.get("model") != "gpt-6-luna":
        raise ValueError(f"Invalid model: {generation.get('model')!r}")
    if generation.get("api_key_env") != "OPENAI_API_KEY":
        raise ValueError(f"Invalid api_key_env: {generation.get('api_key_env')!r}")
    if generation.get("token_encoding") != "o200k_base":
        raise ValueError(f"Invalid token_encoding: {generation.get('token_encoding')!r}")
    if generation.get("timeout_seconds") != 45:
        raise ValueError(f"Invalid timeout_seconds: {generation.get('timeout_seconds')!r}")
    if generation.get("max_context_documents") != 10:
        raise ValueError(f"Invalid max_context_documents: {generation.get('max_context_documents')!r}")


def validate_full_corpus_settings(
    full_corpus: dict, validate_private_paths: bool = True
) -> None:
    """Validate full-corpus settings fail-closed."""
    if not isinstance(full_corpus, dict):
        raise ValueError("full_corpus configuration must be a dictionary")
    kb = full_corpus.get("knowledge_base")
    if not isinstance(kb, dict):
        raise ValueError("full_corpus.knowledge_base must be a dictionary")
    root_dir = kb.get("root_dir")
    if not root_dir or not isinstance(root_dir, str):
        raise ValueError("full_corpus.knowledge_base.root_dir must be a non-empty string")
    resolved_root = (BACKEND_DIR / root_dir).resolve()
    if validate_private_paths and not resolved_root.is_dir():
        raise ValueError(f"full_corpus knowledge base root does not exist: {resolved_root}")

    include_globs = kb.get("include_globs")
    if not isinstance(include_globs, list) or not include_globs:
        raise ValueError("full_corpus.knowledge_base.include_globs must be a non-empty list of strings")
    if not all(isinstance(g, str) and g.strip() for g in include_globs):
        raise ValueError("full_corpus.knowledge_base.include_globs elements must be non-empty strings")

    exclude_parts = kb.get("exclude_parts")
    if not isinstance(exclude_parts, list) or not exclude_parts:
        raise ValueError("full_corpus.knowledge_base.exclude_parts must be a non-empty list of strings")

    exclude_files = kb.get("exclude_files")
    if exclude_files is not None and not isinstance(exclude_files, list):
        raise ValueError("full_corpus.knowledge_base.exclude_files must be a list of strings")

    conditions_file = full_corpus.get("conditions_file")
    if not conditions_file or not isinstance(conditions_file, str):
        raise ValueError("full_corpus.conditions_file must be a non-empty string")
    resolved_cond = (BACKEND_DIR / conditions_file).resolve()
    if validate_private_paths and not resolved_cond.is_file():
        raise ValueError(f"full_corpus conditions file does not exist: {resolved_cond}")

    embedding_models = full_corpus.get("embedding_models")
    if not isinstance(embedding_models, list) or not embedding_models:
        raise ValueError("full_corpus.embedding_models must be a non-empty list")
    for m in embedding_models:
        if not isinstance(m, dict):
            raise ValueError("Each item in full_corpus.embedding_models must be a dictionary")
        if not m.get("id") or not isinstance(m["id"], str):
            raise ValueError("embedding_models item missing valid 'id' string")
        if not isinstance(m.get("max_tokens"), int) or m["max_tokens"] <= 0:
            raise ValueError("embedding_models item missing positive integer 'max_tokens'")
        if "prefix" not in m or not isinstance(m["prefix"], str):
            raise ValueError("embedding_models item missing string 'prefix'")
        if not isinstance(m.get("word_segment"), bool):
            raise ValueError("embedding_models item missing boolean 'word_segment'")


def get_full_corpus_settings(settings: dict | None = None) -> dict:
    """Return validated full_corpus settings dictionary."""
    if settings is None:
        settings = load_settings()
    full_corpus = settings.get("full_corpus")
    if not full_corpus:
        raise ValueError("full_corpus settings missing from configuration")
    validate_full_corpus_settings(full_corpus)
    return full_corpus
