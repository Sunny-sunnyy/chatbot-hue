"""Đồng bộ bất đồng bộ tách theo từng event loop (`asyncio.Semaphore` không dùng nhầm loop đã đóng)."""
import asyncio
import threading
import weakref


class PerLoopSemaphore:
    """Cấp `asyncio.Semaphore(limit)` riêng cho mỗi event loop đang chạy, tự giải phóng khi loop tắt."""

    def __init__(self, limit: int) -> None:
        if limit < 1:
            raise ValueError("limit must be >= 1")
        self.limit = limit
        self._lock = threading.Lock()
        self._by_loop: weakref.WeakKeyDictionary[
            asyncio.AbstractEventLoop, asyncio.Semaphore
        ] = weakref.WeakKeyDictionary()

    def get(self) -> asyncio.Semaphore:
        loop = asyncio.get_running_loop()
        with self._lock:
            sem = self._by_loop.get(loop)
            if sem is None:
                sem = asyncio.Semaphore(self.limit)
                self._by_loop[loop] = sem
            return sem


EXPORT_SEMAPHORE = PerLoopSemaphore(2)
EXPORT_SEMAPHORE_TIMEOUT_S = 10.0


async def run_bounded_task(sem: PerLoopSemaphore, timeout_s: float, fn, *args):
    """Acquire `sem` within `timeout_s` and run synchronous `fn(*args)` in a worker thread."""
    s = sem.get()
    await asyncio.wait_for(s.acquire(), timeout=timeout_s)
    try:
        return await asyncio.to_thread(fn, *args)
    finally:
        s.release()
