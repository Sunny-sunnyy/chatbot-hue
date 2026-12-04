"""Health endpoint: application aliveness vs component readiness (returns 503 when degraded)."""
import asyncio
import time

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter()
QDRANT_PROBE_TTL_S = 10.0


def _probe_qdrant_alive(service) -> bool:
    client = getattr(service, "client", None)
    candidate = getattr(service, "candidate", None)
    collection = getattr(candidate, "collection_name", None)
    if client is None or not collection:
        return True
    try:
        return bool(client.collection_exists(collection))
    except Exception:
        return False


async def _check_qdrant_live(state, retrieval_ready: bool) -> bool:
    if not retrieval_ready:
        return False
    service = getattr(state, "retrieval_service", None)
    if getattr(service, "client", None) is None:
        return True
    now = time.monotonic()
    cached = getattr(state, "_health_qdrant_cache", None)
    if cached is not None and now < cached[0]:
        return bool(cached[1])
    ok = await asyncio.to_thread(_probe_qdrant_alive, service)
    state._health_qdrant_cache = (now + QDRANT_PROBE_TTL_S, ok)
    return ok


@router.get("/health")
async def health(request: Request):
    """Return component readiness (`200` when ok, `503` when degraded) with cached 10s Qdrant probe."""
    state = request.app.state
    retrieval_ready = bool(getattr(state, "retrieval_ready", False))
    tokenizer_ready = bool(getattr(state, "tokenizer_ready", False))
    generator_ready = bool(getattr(state, "generator_ready", False))
    qdrant_ready = await _check_qdrant_live(state, retrieval_ready)

    components = {
        "app": "alive",
        "qdrant": "ready" if qdrant_ready else "not_ready",
        "retrieval": "ready" if retrieval_ready else "not_ready",
        "tokenizer": "ready" if tokenizer_ready else "not_ready",
        "generator": "ready" if generator_ready else "not_ready",
    }
    all_ready = qdrant_ready and retrieval_ready and tokenizer_ready and generator_ready
    status = "ok" if all_ready else "degraded"
    return JSONResponse(
        content={"status": status, "components": components},
        status_code=200 if all_ready else 503,
    )
