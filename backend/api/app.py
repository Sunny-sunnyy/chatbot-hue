"""FastAPI application factory for Phase 6 Full-Corpus RAG API."""
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

from core.constants import TILE_TEMPLATE
from core.logging_setup import setup_logging
from core.schema import (
    ComponentNotReadyError,
    RetrievalConfigurationError,
    RetrievalDependencyError,
)
from core.settings_loader import BACKEND_DIR, load_settings
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from ingestion.source_state import discover_full_corpus_files
from llm import itinerary_v2 as lt2
from llm.assistant import BOOL_FIELDS, AssistantFlags
from llm.full_corpus_prompt import ANSWER_SYSTEM_INSTRUCTIONS
from llm.generator_openai_full_corpus import OpenAIFullCorpusGenerator
from llm.image_recognition import nap_danh_sach, tao_agent, tao_agent_doi_chieu, tao_agent_doi_chieu_canh_tranh
from llm.openai_tokenizer import load_openai_tokenizer
from llm.vision_cascade import VisionCascade
from llm.web_fallback import SERPER_API_KEY_ENV, SerperCache, tao_http_client, tim_web
from PIL import Image
from retrieval.full_corpus import build_full_corpus_retrieval_service, build_record_path, candidate_by_id
from retrieval.full_corpus_context import FullCorpusContextBuilder
from starlette.datastructures import MutableHeaders

from api.answer_cache import AnswerCache, version_digest
from api.conversations import ConversationStore
from api.feedback import FeedbackTurns
from api.feedback import router as feedback_router
from api.health import router as health_router
from api.live_trace import LiveTraceRingBuffer, VisionRuntimeStats
from api.monitoring import router as monitoring_router
from api.rate_limit import (
    TOTAL_DAILY_LIMIT_ENV,
    DailyRateLimiter,
    RateLimitMiddleware,
    limit_from_env,
    minute_limit_from_env,
)
from api.routes.chat import GIT_SHA
from api.routes.chat import router as chat_router
from api.routes.export import router as export_router
from api.routes.handbook import router as handbook_router
from api.routes.images import router as images_router
from api.routes.portal import load_explore_articles
from api.routes.portal import router as portal_router
from api.routes.profiles import router as profiles_router
from api.routes.undo import router as undo_router
from api.share_link import PUBLIC_BASE_URL_ENV
from api.state_sqlite import open_state_db

logger = logging.getLogger("api")
DISABLE_DOCS_ENV = "HUE_TAT_DOCS"
TRUTHY = {"1", "true", "yes"}
REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = REPO_ROOT / "frontend" / "dist"

FRONTEND_CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' blob:; connect-src 'self'; "
    "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)
TILE_HOST = "/".join(TILE_TEMPLATE.split("/")[:3])
FRONTEND_CSP_BAN_DO = FRONTEND_CSP.replace("img-src 'self' blob:;", f"img-src 'self' blob: data: {TILE_HOST};")


def frontend_csp(app_state) -> str:
    """Select CSP header with optional map tile host when `ban_do_lich` is enabled."""
    flags = getattr(app_state, "assistant_flags", None)
    return FRONTEND_CSP_BAN_DO if flags is not None and flags.ban_do_lich else FRONTEND_CSP


def _origin_tuple(raw: str) -> tuple[str, str, int | None] | None:
    """Chuẩn hoá origin `http(s)` thành `(scheme, hostname, port_hoac_none_neu_mac_dinh)`."""
    try:
        parsed = urlsplit(raw.strip())
    except ValueError:
        return None
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        return None
    try:
        port = parsed.port
    except ValueError:
        return None
    default_port = 80 if scheme == "http" else 443
    return scheme, parsed.hostname.lower(), None if port == default_port else port


class CrossSitePostGuardMiddleware:
    """Reject cross-site `POST /api/*` requests (`Sec-Fetch-Site: cross-site`, or foreign `Origin` when absent)."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["method"] == "POST" and scope["path"].startswith("/api/"):
            sec_fetch_site = ""
            origins: list[str] = []
            host = ""
            blocked = False
            for raw_key, raw_val in scope.get("headers") or ():
                key = raw_key.lower()
                if key == b"sec-fetch-site":
                    val = raw_val.decode("latin-1").strip().lower()
                    if val == "cross-site":
                        blocked = True
                        break
                    if val and not sec_fetch_site:
                        sec_fetch_site = val
                elif key == b"origin":
                    origins.append(raw_val.decode("latin-1").strip())
                elif key == b"host" and not host:
                    host = raw_val.decode("latin-1").strip()
            if not blocked and not sec_fetch_site and origins:
                allowed = set()
                if host:
                    scheme = (scope.get("scheme") or "http").lower()
                    host_origin = _origin_tuple(f"{scheme}://{host}")
                    if host_origin is not None:
                        allowed.add(host_origin)
                configured = os.getenv(PUBLIC_BASE_URL_ENV, "").strip()
                if configured:
                    pub_origin = _origin_tuple(configured)
                    if pub_origin is not None:
                        allowed.add(pub_origin)
                if any((parsed := _origin_tuple(o)) is None or parsed not in allowed for o in origins):
                    blocked = True
            if blocked:
                resp = JSONResponse(
                    status_code=403,
                    content={
                        "error": {
                            "code": "cross_site",
                            "message": "Yêu cầu từ nguồn bên ngoài không được phép.",
                        }
                    },
                )
                await resp(scope, receive, send)
                return
        await self.app(scope, receive, send)


class SecurityHeadersMiddleware:
    """Pure ASGI middleware attaching baseline defense-in-depth headers without buffering SSE."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.setdefault("x-content-type-options", "nosniff")
                headers.setdefault("permissions-policy", "camera=(), microphone=(), geolocation=()")
            await send(message)

        await self.app(scope, receive, send_with_headers)


class FrontendStaticFiles(StaticFiles):
    """Serve static frontend assets while attaching CSP on HTML and Cache-Control on assets."""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if response.media_type == "text/html":
            response.headers["Content-Security-Policy"] = frontend_csp(scope["app"].state)
        elif response.status_code == 200:
            norm = path.lstrip("/")
            if norm.startswith("assets/"):
                response.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable")
            elif norm.startswith("anh/"):
                response.headers.setdefault("Cache-Control", "public, max-age=86400")
        return response


def build_web_search_fn(settings: dict, *, http_client=None, cache=None):
    """Build per-turn Serper search function reading API key dynamically per call."""
    timeout = float((settings.get("assistant") or {}).get("tra_web_timeout_seconds", 5))

    async def search(query: str):
        return await tim_web(
            query,
            api_key=os.getenv(SERPER_API_KEY_ENV, "").strip() or None,
            timeout=timeout,
            http_client=http_client,
            cache=cache,
        )

    return search


def _init_retrieval(app: FastAPI, settings: dict) -> None:
    try:
        runtime = settings["full_corpus_runtime"]
        app.state.retrieval_service = build_full_corpus_retrieval_service(
            candidate_id=runtime["candidate_id"],
            retrieval_treatment=runtime["retrieval_treatment"],
            reranker=runtime["reranker"],
            settings=settings,
        )
        app.state.retrieval_ready = True
        logger.info("Full-corpus retrieval service started successfully")
    except (ComponentNotReadyError, RetrievalConfigurationError):
        logger.error("Retrieval configuration or snapshot error during startup")
        app.state.retrieval_error_status = 409
        app.state.retrieval_error_code = "corpus_reingest_required"
        app.state.retrieval_error_message = "Dữ liệu tra cứu cần được lập chỉ mục lại."
    except RetrievalDependencyError:
        logger.error("Retrieval dependency error during startup")
    except Exception:
        logger.error("Unexpected retrieval startup failure")

    if app.state.retrieval_ready and app.state.assistant_flags.len_ke_hoach_v2:
        lt2.kiem_doan_mo_ta(app.state.assistant_flags.bang_lich_v2, app.state.retrieval_service.lay_doan)

    if app.state.retrieval_ready:
        try:
            app.state.kham_pha = load_explore_articles(*discover_full_corpus_files(settings))
        except Exception:
            logger.error("Explore list startup failed")


def _init_tokenizer_and_memory(app: FastAPI, settings: dict) -> None:
    try:
        tokenizer = load_openai_tokenizer()
        generation = settings["full_corpus_generation"]
        app.state.context_builder = FullCorpusContextBuilder(
            tokenizer,
            max_documents=generation["max_context_documents"],
            default_instructions=ANSWER_SYSTEM_INSTRUCTIONS,
        )
        app.state.tokenizer = tokenizer
        flags = app.state.assistant_flags
        state_db = open_state_db()
        app.state.state_db = state_db
        if state_db is not None:
            events_cache, json_cache = state_db.load_topic_profiles(GIT_SHA)
            app.state.ho_so_dem = events_cache
            app.state.ho_so_dem_json = json_cache
        app.state.conversations = (
            ConversationStore(
                lambda text: len(tokenizer.encode(text)),
                keep_answers=False,
                chi_dap_lien_truoc=flags.nho_cau_tra_loi,
                giu_dap_rut_gon=700 if flags.nho_cau_tra_loi else None,
                state_db=state_db,
            )
            if flags.nho_hoi_thoai
            else None
        )
        app.state.tokenizer_ready = True
        logger.info("OpenAI tokenizer and context builder initialized successfully")
    except Exception:
        logger.error("Tokenizer or context builder startup failed")


def _init_generator_and_cache(app: FastAPI, settings: dict) -> None:
    try:
        app.state.generator = OpenAIFullCorpusGenerator.from_environment(settings)
        app.state.generator_ready = True
        logger.info("OpenAI full-corpus generator initialized successfully")
    except Exception:
        logger.error("Generator startup failed")

    if app.state.assistant_flags.cache_cau_tra_loi and app.state.retrieval_ready and app.state.generator_ready:
        flags, generator = app.state.assistant_flags, app.state.generator
        record = build_record_path(candidate_by_id(settings["full_corpus_runtime"]["candidate_id"])).read_bytes()
        flag_repr = repr(sorted((name, getattr(flags, name)) for name in BOOL_FIELDS)) + flags.lan_tim_dau
        digest = version_digest(record, generator.assistant_instructions, generator.model, flag_repr, GIT_SHA)
        app.state.cache_tra_loi = AnswerCache(digest)


def _init_image_route(app: FastAPI, settings: dict) -> None:
    image_cfg = settings.get("anh") or {}
    if not image_cfg.get("bat") or app.state.generator is None:
        return
    cascade = None
    try:
        Image.MAX_IMAGE_PIXELS = image_cfg["max_pixels"]
        candidates = nap_danh_sach((BACKEND_DIR / image_cfg["danh_sach"]).resolve())
        rejection_mode = image_cfg.get("che_do_tu_choi", "mac_dinh")
        if rejection_mode == "doi_chieu_mau":
            verify_agent = tao_agent_doi_chieu(app.state.generator, candidates)
        elif rejection_mode == "doi_chieu_canh_tranh":
            verify_agent = tao_agent_doi_chieu_canh_tranh(app.state.generator)
        else:
            verify_agent = None
        if image_cfg.get("vision_cascade_enabled"):
            # Startup fail-closed: thiếu artifact hoặc warm-up lỗi ⇒ bắt ở except ngoài, route ảnh không bật nửa vời.
            cascade = VisionCascade(
                model_dir=image_cfg.get("vision_onnx_dir"),
                alpha_key=str(image_cfg.get("vision_cascade_alpha") or "alpha_0.05"),
                timeout_s=float(image_cfg.get("vision_cascade_timeout_seconds", 2.0)),
            )
            cascade.warm_up()
        app.state.anh = {
            "danh_sach": candidates,
            "theo_id_ten": {m["id"]: m["ten"] for m in candidates},
            "theo_id_xac_nhan": {m["id"]: bool(m.get("xac_nhan_truoc")) for m in candidates},
            "agent": tao_agent(app.state.generator, candidates, che_do_tu_choi=rejection_mode),
            "doi_chieu_agent": verify_agent,
            "cascade": cascade,
            "thu_muc_anh": REPO_ROOT / "frontend" / "public" / "anh",
            "che_do_tu_choi": rejection_mode,
            "max_bytes": image_cfg["max_bytes"],
            "max_pixels": image_cfg["max_pixels"],
            "canh_dai": image_cfg["canh_dai"],
            "timeout": image_cfg["timeout"],
        }
        logger.info("Image route enabled (%d names)", len(candidates))
    except Exception:
        if cascade is not None:
            try:
                cascade.close()
            except Exception:
                pass
        logger.error("Image route startup failed")


async def _shutdown_services(app: FastAPI) -> None:
    logger.info("Stopping Hue Full-Corpus RAG API")
    anh_cfg = getattr(app.state, "anh", None)
    if isinstance(anh_cfg, dict) and anh_cfg.get("cascade") is not None:
        try:
            anh_cfg["cascade"].close()
        except Exception:
            logger.warning("Error closing vision cascade during shutdown")
    if getattr(app.state, "retrieval_service", None) is not None:
        try:
            app.state.retrieval_service.close()
        except Exception:
            logger.warning("Error closing retrieval service during shutdown")
    if getattr(app.state, "generator", None) is not None:
        try:
            await app.state.generator.aclose()
        except Exception:
            logger.warning("Error closing generator during shutdown")
    if getattr(app.state, "state_db", None) is not None:
        try:
            app.state.state_db.close()
        except Exception:
            logger.warning("Error closing SQLite state database during shutdown")
    if getattr(app.state, "web_http_client", None) is not None:
        try:
            await app.state.web_http_client.aclose()
        except Exception:
            logger.warning("Error closing web HTTP client during shutdown")


def _reset_app_state(app: FastAPI) -> None:
    app.state.retrieval_ready = False
    app.state.retrieval_service = None
    app.state.kham_pha = None
    app.state.retrieval_error_status = 503
    app.state.retrieval_error_code = "retrieval_unavailable"
    app.state.retrieval_error_message = "Hệ thống tra cứu tạm thời không khả dụng."
    app.state.tokenizer_ready = False
    app.state.tokenizer = None
    app.state.context_builder = None
    app.state.conversations = None
    app.state.state_db = None
    app.state.cache_tra_loi = None
    app.state.generator_ready = False
    app.state.generator = None
    app.state.anh = None


def _register_routers(app: FastAPI) -> None:
    for rtr in (
        health_router,
        chat_router,
        images_router,
        feedback_router,
        portal_router,
        profiles_router,
        undo_router,
        handbook_router,
        export_router,
        monitoring_router,
    ):
        app.include_router(rtr)


def _register_frontend_and_limits(app: FastAPI) -> None:
    per_ip_limit, total_limit = limit_from_env(), limit_from_env(TOTAL_DAILY_LIMIT_ENV)
    per_minute_limit = minute_limit_from_env()
    limiter = DailyRateLimiter(per_ip_limit, total_limit, per_minute_limit=per_minute_limit)
    app.state.rate_limiter = limiter
    # Starlette wraps later middleware outermost:
    # SecurityHeaders -> (Auth if enabled) -> CrossSitePostGuard -> RateLimit.
    app.add_middleware(RateLimitMiddleware, limiter=limiter)
    app.add_middleware(CrossSitePostGuardMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)

    if not FRONTEND_DIR.is_dir():
        logger.warning("Frontend build not found at frontend/dist — run `npm ci && npm run build` in frontend/")
        return
    app.mount("/static", FrontendStaticFiles(directory=FRONTEND_DIR), name="static")

    @app.get("/", include_in_schema=False)
    async def frontend_index(request: Request):
        return FileResponse(
            FRONTEND_DIR / "index.html",
            headers={
                "Content-Security-Policy": frontend_csp(request.app.state),
                "Cache-Control": "no-cache",
            },
        )


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, error: RequestValidationError):
        logger.warning("Invalid API request: %s", request.url.path)
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "invalid_request", "message": "Yêu cầu không hợp lệ."}},
        )

    @app.exception_handler(Exception)
    async def unhandled_handler(request: Request, error: Exception):
        logger.error("Unexpected request failure on %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "Đã xảy ra lỗi trong hệ thống. Vui lòng thử lại sau.",
                }
            },
        )


def create_app(settings=None):
    """Build and configure the FastAPI application instance."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        nonlocal settings
        if settings is None:
            settings = load_settings(validate_private_paths=False)
        setup_logging()
        logger.info("Starting Hue Full-Corpus RAG API")
        app.state.started_at_monotonic = time.monotonic()
        app.state.runtime_settings = settings
        app.state.live_traces = LiveTraceRingBuffer.from_env()
        app.state.vision_stats = VisionRuntimeStats()
        app.state.assistant_flags = AssistantFlags.from_settings(settings)
        use_web = app.state.assistant_flags.tra_web
        app.state.web_http_client = (
            tao_http_client() if use_web and os.getenv("HUE_WEB_HTTP_POOL", "").strip().lower() in TRUTHY else None
        )
        web_cache = (
            SerperCache() if use_web and os.getenv("HUE_SERPER_CACHE", "").strip().lower() in TRUTHY else None
        )
        app.state.serper_cache = web_cache
        app.state.tim_web = (
            build_web_search_fn(settings, http_client=app.state.web_http_client, cache=web_cache) if use_web else None
        )
        _reset_app_state(app)
        _init_retrieval(app, settings)
        _init_tokenizer_and_memory(app, settings)
        _init_generator_and_cache(app, settings)
        _init_image_route(app, settings)
        try:
            yield
        finally:
            await _shutdown_services(app)

    disable_docs = os.getenv(DISABLE_DOCS_ENV, "").strip().lower() in TRUTHY
    app = FastAPI(
        title="Hue Full-Corpus RAG API",
        lifespan=lifespan,
        **({"docs_url": None, "redoc_url": None, "openapi_url": None} if disable_docs else {}),
    )
    _reset_app_state(app)
    app.state.started_at_monotonic = time.monotonic()
    app.state.runtime_settings = settings
    app.state.serper_cache = None
    app.state.live_traces = LiveTraceRingBuffer.from_env()
    app.state.vision_stats = VisionRuntimeStats()
    _register_routers(app)
    app.state.feedback_turns = FeedbackTurns()
    _register_frontend_and_limits(app)
    _register_exception_handlers(app)
    return app


app = create_app()
