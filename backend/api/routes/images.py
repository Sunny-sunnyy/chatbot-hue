"""Image identification routes (`GET/POST /api/anh/ung_vien`)."""
import asyncio
import json
import logging
import time

from core import debug_trace
from core.schema import GenerationError
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from llm.generator_openai_full_corpus import CallLog
from llm.image_recognition import AnhKhongHopLe, chuan_bi_anh, doan_ten

from api.concurrency import PerLoopSemaphore
from api.live_trace import extract_client_ip, record_image_live_trace
from api.route_deps import CONVERSATION_COOKIE, error_response
from api.routes.chat_metrics import GIT_SHA

logger = logging.getLogger("chat")
router = APIRouter()

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
IMAGE_SEMAPHORE = PerLoopSemaphore(2)
IMAGE_SEMAPHORE_TIMEOUT_S = 5.0
IMAGE_ERROR_MESSAGES = {
    "not_found": "Tính năng tìm bằng ảnh hiện chưa bật.",
    "cross_site": "Yêu cầu từ nguồn bên ngoài không được phép.",
    "cross_origin": "Yêu cầu từ trang khác không được phép.",
    "unsupported_media_type": "Chỉ hỗ trợ ảnh JPEG, PNG hoặc WEBP.",
    "payload_too_large": "Ảnh vượt quá dung lượng cho phép.",
    "image_too_large": "Ảnh có kích thước quá lớn.",
    "unsupported_image": "Tệp gửi lên không phải ảnh hợp lệ.",
    "service_busy": "Hệ thống xem ảnh đang bận. Vui lòng thử lại sau.",
    "generator_unavailable": "Hệ thống xem ảnh tạm thời chưa sẵn sàng.",
}
IMAGE_METRIC_FIELDS = (
    "outcome",
    "status_code",
    "bytes_vao",
    "w",
    "h",
    "n_ung_vien",
    "n_llm_calls",
    "input_tokens",
    "cached_tokens",
    "output_tokens",
    "reasoning_tokens",
    "usd",
    "ms_xu_ly",
    "vision_ms",
    "ms_model",
    "ms_tong",
    "vision_cascade_decision",
    "model",
    "git_sha",
)


def validate_image_headers(headers, server_origin: str, max_bytes: int) -> tuple[int, str] | None:
    """Enforce origin, content-type, and optional content-length limits before reading request body."""
    site = headers.get("sec-fetch-site")
    if site is not None and site.strip().lower() != "same-origin":
        return 403, "cross_site"
    origin = headers.get("origin")
    if origin is not None and origin.strip().rstrip("/").lower() != server_origin.rstrip("/").lower():
        return 403, "cross_origin"
    if (headers.get("content-type") or "").split(";")[0].strip().lower() not in ALLOWED_IMAGE_TYPES:
        return 415, "unsupported_media_type"
    length = headers.get("content-length")
    if length is not None:
        clean_len = length.strip()
        if not clean_len.isdigit() or int(clean_len) > max_bytes:
            return 413, "payload_too_large"
    return None


async def read_image_body(request: Request, max_bytes: int) -> bytes | None:
    """Stream raw request bytes up to `max_bytes`, returning None if exceeded."""
    chunks, total = [], 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > max_bytes:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


def _metrics_response(metrics: dict, status: int, body: dict) -> JSONResponse:
    metrics["status_code"] = status
    logger.info("anh_metrics %s", json.dumps({k: metrics.get(k) for k in IMAGE_METRIC_FIELDS}))
    return JSONResponse(status_code=status, content=body)


def _error_metrics_response(metrics: dict, status: int, code: str, message: str | None = None) -> JSONResponse:
    metrics["status_code"] = status
    logger.info("anh_metrics %s", json.dumps({k: metrics.get(k) for k in IMAGE_METRIC_FIELDS}))
    return error_response(status, code, message or IMAGE_ERROR_MESSAGES.get(code, "Chưa xem được ảnh lúc này."))


@router.get("/api/anh/ung_vien")
async def get_image_status(request: Request):
    """Report whether image search is enabled (`404` when disabled)."""
    if getattr(request.app.state, "anh", None) is None:
        return error_response(404, "not_found", IMAGE_ERROR_MESSAGES["not_found"])
    return {"bat": True}


async def _prepare_jpeg(data: bytes, cfg: dict, metrics: dict) -> tuple[bytes | None, JSONResponse | None]:
    sem = IMAGE_SEMAPHORE.get()
    try:
        await asyncio.wait_for(sem.acquire(), timeout=IMAGE_SEMAPHORE_TIMEOUT_S)
    except asyncio.TimeoutError:
        metrics["outcome"] = "qua_tai"
        return None, _error_metrics_response(metrics, 503, "service_busy")
    t0 = time.perf_counter()
    try:
        jpeg, metrics["w"], metrics["h"] = await asyncio.to_thread(
            chuan_bi_anh,
            data,
            max_pixels=cfg["max_pixels"],
            canh_dai=cfg["canh_dai"],
        )
    except AnhKhongHopLe as exc:
        metrics["outcome"] = f"tu_choi_{exc.code}"
        return None, _error_metrics_response(metrics, exc.status, exc.code)
    finally:
        sem.release()
    metrics["ms_xu_ly"] = round((time.perf_counter() - t0) * 1000, 1)
    return jpeg, None


async def _run_vision_cascade(jpeg: bytes, cfg: dict, metrics: dict) -> tuple[list[dict] | None, bool]:
    """Chạy tầng ONNX Vision trước VLM trong `IMAGE_SEMAPHORE`; lỗi/timeout ⇒ fail-open sang VLM."""
    cascade = cfg.get("cascade")
    if cascade is None:
        metrics["vision_cascade_decision"] = "off"
        return None, False
    danh_sach = cfg["danh_sach"]
    name_by_id = cfg.get("theo_id_ten") or {m["id"]: m["ten"] for m in danh_sach}
    confirm_by_id = cfg.get("theo_id_xac_nhan") or {m["id"]: bool(m.get("xac_nhan_truoc")) for m in danh_sach}
    timeout_s = float(getattr(cascade, "timeout_s", 2.0))
    sem = IMAGE_SEMAPHORE.get()
    acquired = False
    t_vis = time.perf_counter()
    try:
        await asyncio.wait_for(sem.acquire(), timeout=min(IMAGE_SEMAPHORE_TIMEOUT_S, timeout_s))
        acquired = True
        res = await asyncio.wait_for(
            asyncio.to_thread(cascade.predict, jpeg, name_by_id=name_by_id),
            timeout=timeout_s,
        )
    except (TimeoutError, Exception) as exc:
        logger.warning("vision_cascade_fallback_vlm reason=%s", type(exc).__name__)
        metrics["vision_ms"] = round((time.perf_counter() - t_vis) * 1000, 1)
        metrics["vision_cascade_decision"] = "escalate_vlm"
        return None, False
    finally:
        if acquired:
            sem.release()

    metrics["vision_ms"] = round(float(res.latency_ms), 1)
    if res.decision == "direct_accept" and res.top_id in name_by_id:
        metrics["vision_cascade_decision"] = "direct_accept"
        extra = {"xac_nhan_truoc": True} if confirm_by_id.get(res.top_id) else {}
        return [{"id": res.top_id, "ten": name_by_id[res.top_id], **extra}], True
    if res.decision == "direct_reject":
        metrics["vision_cascade_decision"] = "direct_reject"
        return [], True
    metrics["vision_cascade_decision"] = "escalate_vlm"
    return None, False


@router.post("/api/anh/ung_vien")
async def identify_image_candidates(request: Request):
    """Identify candidate Hue places/dishes from an uploaded raw image."""
    started = time.perf_counter()
    metrics: dict = {"n_llm_calls": 0, "vision_cascade_decision": "off", "git_sha": GIT_SHA}
    cfg = getattr(request.app.state, "anh", None)
    if cfg is None:
        metrics["outcome"] = "tat"
        return _error_metrics_response(metrics, 404, "not_found")

    header_err = validate_image_headers(
        request.headers,
        f"{request.url.scheme}://{request.url.netloc}",
        cfg["max_bytes"],
    )
    if header_err is not None:
        metrics["outcome"] = f"tu_choi_{header_err[1]}"
        return _error_metrics_response(metrics, header_err[0], header_err[1])
    data = await read_image_body(request, cfg["max_bytes"])
    if data is None:
        metrics["outcome"] = "tu_choi_payload_too_large"
        return _error_metrics_response(metrics, 413, "payload_too_large")
    metrics["bytes_vao"] = len(data)

    generator = getattr(request.app.state, "generator", None)
    if generator is None:
        metrics["outcome"] = "generator_unavailable"
        return _error_metrics_response(metrics, 503, "generator_unavailable")

    jpeg, prep_err = await _prepare_jpeg(data, cfg, metrics)
    if prep_err is not None or jpeg is None:
        return prep_err

    call_log = CallLog()
    t1 = time.perf_counter()
    cascade_candidates, handled_by_cascade = await _run_vision_cascade(jpeg, cfg, metrics)
    if handled_by_cascade:
        candidates = cascade_candidates or []
        metrics["outcome"] = "ok" if candidates else "khong_nhan_ra"
        body = {"ung_vien": candidates, "khong_nhan_ra": not candidates}
    else:
        try:
            candidates = await doan_ten(
                generator,
                cfg["agent"],
                jpeg,
                cfg["danh_sach"],
                call_log,
                cfg["timeout"],
                che_do_tu_choi=cfg.get("che_do_tu_choi", "mac_dinh"),
                doi_chieu_agent=cfg.get("doi_chieu_agent"),
                thu_muc_anh=cfg.get("thu_muc_anh"),
            )
            metrics["outcome"] = "ok" if candidates else "khong_nhan_ra"
            body = {"ung_vien": candidates, "khong_nhan_ra": not candidates}
        except (GenerationError, TimeoutError):
            candidates, metrics["outcome"] = [], "loi_model"
            body = {"ung_vien": [], "khong_nhan_ra": True, "loi": "khong_doan_duoc"}
    metrics["ms_model"] = round((time.perf_counter() - t1) * 1000, 1)
    calls = call_log.calls
    metrics.update(
        n_ung_vien=len(candidates),
        n_llm_calls=len(calls),
        ms_tong=round((time.perf_counter() - started) * 1000, 1),
        model=(
            "vision_cascade_onnx"
            if handled_by_cascade
            else ((calls[-1].get("model") if calls else None) or getattr(generator, "model", None))
        ),
    )
    for key in ("input_tokens", "cached_tokens", "output_tokens", "reasoning_tokens", "usd"):
        values = [c.get(key) for c in calls if c.get(key) is not None]
        metrics[key] = round(sum(values), 8) if values else (0.0 if handled_by_cascade and key == "usd" else None)
    flags = getattr(request.app.state, "assistant_flags", None)
    vision_stats = getattr(request.app.state, "vision_stats", None)
    record_vision_stat = getattr(vision_stats, "record", None)
    if callable(record_vision_stat):
        try:
            record_vision_stat(metrics.get("vision_cascade_decision"))
        except Exception:
            logger.warning("Failed to record vision runtime stats")
    record_image_live_trace(
        request.app.state,
        {**metrics, "status_code": 200},
        session_id=request.cookies.get(CONVERSATION_COOKIE),
        client_ip=extract_client_ip(request),
        candidates=candidates,
        calls=calls,
    )
    debug_trace.write_debug_trace(
        getattr(flags, "so_vet", False) is True,
        "anh",
        {k: metrics.get(k) for k in IMAGE_METRIC_FIELDS} | {"status_code": 200},
        extra={"anh": {"ten_goi_y": candidates, "goi_model": calls}},
    )
    return _metrics_response(metrics, 200, body)
