"""Health endpoint: application aliveness vs component readiness (returns 503 when degraded)."""
import asyncio
import time
import weakref

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter()
QDRANT_PROBE_TTL_S = 10.0
QDRANT_PROBE_TIMEOUT_S = 2.0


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


def _get_probe_tasks(
    state,
) -> weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, tuple[object, asyncio.Task[bool]]]:
    tasks = getattr(state, "_health_qdrant_tasks", None)
    if tasks is None:
        tasks = weakref.WeakKeyDictionary()
        state._health_qdrant_tasks = tasks
    return tasks


async def _run_qdrant_probe(state, service, gen: int) -> bool:
    try:
        ok = await asyncio.wait_for(
            asyncio.to_thread(_probe_qdrant_alive, service),
            timeout=QDRANT_PROBE_TIMEOUT_S,
        )
    except Exception:  # includes TimeoutError; CancelledError (BaseException) propagates
        ok = False
    if getattr(state, "_health_qdrant_gen", 0) == gen:
        state._health_qdrant_cache = (time.monotonic() + QDRANT_PROBE_TTL_S, ok)
    return ok


async def _check_qdrant_live(state, retrieval_ready: bool) -> bool:
    if not retrieval_ready:
        return False
    service = getattr(state, "retrieval_service", None)
    if getattr(service, "client", None) is None:
        return True
    cached = getattr(state, "_health_qdrant_cache", None)
    if cached is not None and time.monotonic() < cached[0]:
        return bool(cached[1])
    # Single-flight per event loop + shield so concurrent or cancelled callers share 1 threadpool probe.
    loop = asyncio.get_running_loop()
    tasks = _get_probe_tasks(state)
    entry = tasks.get(loop)
    if entry is not None and entry[0] is service and not entry[1].done():
        task = entry[1]
    else:
        gen = int(getattr(state, "_health_qdrant_gen", 0)) + 1
        state._health_qdrant_gen = gen
        task = loop.create_task(_run_qdrant_probe(state, service, gen))
        tasks[loop] = (service, task)

        def _cleanup(done_task: asyncio.Task[bool], _loop=loop) -> None:
            current = tasks.get(_loop)
            if current is not None and current[1] is done_task:
                tasks.pop(_loop, None)

        task.add_done_callback(_cleanup)
    return await asyncio.shield(task)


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
