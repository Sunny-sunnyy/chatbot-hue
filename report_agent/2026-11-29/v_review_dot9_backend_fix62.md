# Review: Vá P1-1..P1-5 & P2-1 Backend sau Đợt 9 (`p26-b-dot9-fix62 @ f4d1835f`)

Decision: ready_for_user_confirmation
Người kiểm: verifier (Review chéo độc lập Đợt 9)
Date: 20:07 29/11/2026
Canonical guide: `/home/minhhieu/hue_rag/gửi chatgpt/2026-11-29/KET_QUA_6_2_SOL_SAU_DOT9.md`
Target: `p26-b-dot9-fix62 @ fc9bd90d8dcf4b20cc70c1f6adcb0bdd78b2502c` (so với `main @ d8753b38`; vá tiếp từ `f4d1835f`)

## 1. Phạm vi đã review

- `git diff --stat d8753b38..f4d1835f`: 15 file (`backend/**` + `report_agent/2026-11-29/b_dot9_fix62.md`, `+836 / -188`), `git diff --check`: thoát `0`.
- Đọc diff đầy đủ toàn bộ `backend/ops/preflight.py`, `backend/llm/lap_lich_tu_do.py`, `backend/llm/assistant.py`, `backend/llm/tra_web.py`, `backend/api/conversations.py`, `backend/api/routes/{chat,xuat,so_tay,hoan_tac,anh}.py` và `backend/tests/test_dot9_hau_62sol.py` trên snapshot tách ra `/tmp/hr_v_dot9_be62` (đã xoá sạch sau khi kiểm).

## 2. Findings

### `major-1`: `asyncio.Semaphore(2)` cấp module ở `anh.py:24` & `xuat.py:33` văng `RuntimeError` giữa các event loop liên tiếp
- **Vị trí:** `backend/api/routes/anh.py:24` (`_SEM_ANH = asyncio.Semaphore(2)`) và `backend/api/routes/xuat.py:33` (`_SEM_PPTX = asyncio.Semaphore(2)`).
- **Yêu cầu liên quan:** P1-4 + tính ổn định khi chạy nhiều `TestClient` / `asyncio.run` nối tiếp trong cùng tiến trình Python (`conversations.py:138-153` đã phải tách `lay_lock` theo `loop_id` đúng vì lỗi này).
- **Bằng chứng:**
  - Chạy probe độc lập trên `/tmp/hr_v_dot9_be62`: gọi 2 lượt `asyncio.run(_contend_sem(r_anh._SEM_ANH))` liên tiếp với 3 coroutine tranh chấp cùng lúc (`_SEM_ANH = 2`): lượt 1 chạy qua và gắn `_loop` của semaphore vào loop 1; lượt 2 lập tức văng:
    `RuntimeError: <asyncio.locks.Semaphore object at ... [locked]> is bound to a different event loop` (tại `asyncio/locks.py:402` → `asyncio/mixins.py:20`).
  - Trong `backend/tests/test_dot9_hau_62sol.py:221,270`, test chưa lộ lỗi vì tự `monkeypatch` đè `_SEM_ANH`/`_SEM_PPTX` bằng `asyncio.Semaphore(1)` mới trước mỗi `asyncio.run`. Nếu hai test dùng `TestClient` gọi song song `/api/anh/ung_vien` hoặc `/api/lich/pptx` mà không monkeypatch, test thứ hai sẽ sập.
- **Tác động:** Không lỗi trên 1 event loop cố định của uvicorn, nhưng dễ làm sập ngẫu nhiên các bộ test dùng nhiều `TestClient` / `asyncio.run` nối tiếp khi có tranh chấp semaphore.
- **Tiêu chí đóng:**
  1. Đổi `_SEM_ANH` (`anh.py`) và `_SEM_PPTX` (`xuat.py`) sang helper theo `asyncio.get_running_loop()` (ví dụ dùng `weakref.WeakKeyDictionary[AbstractEventLoop, asyncio.Semaphore]` hoặc dict theo `id(loop)` giống `ConversationStore.lay_lock`, hỗ trợ đặt trần kiểm thử sạch).
  2. Thêm test chứng minh 2 lượt `asyncio.run(...)` liên tiếp có contention trên semaphore thật của `anh.py` & `xuat.py` không văng `RuntimeError`.

*(Các mục P1-1, P1-2, P1-3, P1-5 và P2-1 khác đều đạt và vượt qua các ca probe độc lập.)*

## 3. Kết quả kiểm tra đã tự chạy trên snapshot `f4d1835f`

- **14 file offline (`0 USD`):** `223 passed, 18 warnings in 24.09s` (`test_dot9_lich_rev.py`, `test_dot9_bao_mat_harness.py`, `test_dot9_preflight.py`, `test_dot9_lap_lich_tu_do.py`, `test_dot6_local.py`, `test_dot9_hau_62sol.py`, `test_lich_pptx.py`, `test_dot5a_ics_deeplink.py`, `test_dot5a_slide_designer.py`, `test_so_tay.py`, `test_hoan_tac.py`, `test_p10_anh.py`, `test_anh_tra_loi.py`, `test_chat_stream.py`).
- **Qdrant `:6335` (`test_b6_tra_web.py` + `test_api_chat.py`, trừ `test_health_is_cached_and_ready_after_real_lifespan`):** `179 passed, 3 failed, 1 deselected in 54.72s` — `test_b6_tra_web.py` qua đủ `168` ca; 3 ca fail đều ở `test_api_chat.py` (`test_real_error_after_search_has_no_partial_answer`, `test_git_sha_bien_moi_truong_thang_git`, `test_git_sha_co_o_ca_hai_route`) chỉ vì snapshot tách bằng `git archive` không có `.git` (`git rev-parse --short HEAD` trả rỗng).
- **Probe độc lập (`0 USD`):**
  - `TRA_WEB_PROBE_OK`: `"100–200 nghìn đồng"` ↔ `"100.000–200.000đ"`, `"100 - 200k"`, `"miễn phí"` bịa ↔ nguồn có giá, `"không miễn phí"`, `"trẻ em miễn phí"` kèm `"free"` trong nguồn.
  - `LAP_LICH_PROBE_OK`: khẩn cấp (`tai nạn chảy máu`), làm thay ghép (`đặt phòng khách sạn`, `giữ chỗ`), `"Lên lại giúp mình lịch 3 ngày mới hoàn toàn"`, `"Lập lại cho mình lịch trình 2 ngày mới"`, và câu sửa lịch giữ nguyên âm tính.
  - `PREFLIGHT_PROBE_OK`: `build-host` → `OK assets_and_config_ok` (đọc đủ 47 mục `"anh"` của `bang_anh_v10.json`), `aws` (không có `frontend/dist`) → `BLOCKED missing_frontend_dist` (không đòi `deploy/`).
  - Probe `_SEM_ANH` qua 2 `asyncio.run` có contention → tái hiện `major-1` (`RuntimeError: ... bound to a different event loop`).

## 4. Bước tiếp theo

- Ping `@backend` sửa `major-1` (`anh.py` & `xuat.py` theo loop đang chạy + test 2 event loop liên tiếp), chạy lại `test_dot9_hau_62sol.py` và các test liên quan, push lên `p26-b-dot9-fix62` rồi báo lại `@verifier`.

---

## Đóng `major-1` sau vá của `@backend` (`20:07 29/11/2026`, `p26-b-dot9-fix62 @ fc9bd90d8dcf4b20cc70c1f6adcb0bdd78b2502c`)

- **Diff đã kiểm (`git diff f4d1835f..fc9bd90d` & `git diff --stat d8753b38..fc9bd90d`):** 16 file (`backend/**` + `report_agent/2026-11-29/b_dot9_fix62.md`, `+957 / -188`), `git diff --check d8753b38..fc9bd90d`: thoát `0`. Thêm `backend/api/concurrency.py` (`PerLoopSemaphore` dùng `weakref.WeakKeyDictionary`), chuyển `anh._SEM_ANH` và `xuat._SEM_PPTX` sang `PerLoopSemaphore(2)`, đồng thời nâng `ConversationStore._locks` lên `WeakKeyDictionary`.
- **Kết quả tự chạy trên snapshot `/tmp/hr_v_dot9_be62_fix` (đã xoá):**
  - `test_dot9_hau_62sol.py`, `test_dot9_lich_rev.py`, `test_p10_anh.py`, `test_lich_pptx.py`, `test_dot5a_ics_deeplink.py`, `test_dot5a_slide_designer.py`, `test_so_tay.py`, `test_hoan_tac.py`, `test_chat_stream.py`: **`149 passed, 18 warnings in 19.38s`**.
  - Probe độc lập `PER_LOOP_SEMAPHORE_PROBE_OK`: gọi trực tiếp `_SEM_ANH.get()` và `_SEM_PPTX.get()` qua 2 lượt `asyncio.run(...)` liên tiếp có contention (`3` coroutine đồng thời), không monkeypatch — đạt `0` lỗi.
  - Bằng chứng dùng lại từ `f4d1835f` cho các phần không sửa trong `f4d1835f..fc9bd90d` (`preflight.py`, `lap_lich_tu_do.py`, `tra_web.py`): `test_dot9_bao_mat_harness.py` + `test_dot9_preflight.py` + `test_dot9_lap_lich_tu_do.py` + `test_dot6_local.py` + `test_anh_tra_loi.py` (`223 passed` tổng cụm 14 file ở lượt gốc) và `test_b6_tra_web.py` trên Qdrant `:6335` (`168 passed`).
- **Decision mới:** **READY** (`ready_for_user_confirmation` — đủ điều kiện để `@coordinator` gộp cùng `p26-c-dot9-fix62 @ d921de32` và chạy lại Playwright `:8019`).
- *Lượt review này KHÔNG kiểm trình duyệt sống (`:8019` Playwright chạy sau khi gộp cả hai nhánh); hướng rộng hơn tôi thấy: sau khi gộp `p26-c-dot9-fix62` + `p26-b-dot9-fix62`, chạy lại các ca Playwright P0 (lịch 2 ngày → chip `"3 ngày"` → xác nhận / `"Sửa thông tin"` → Back), Sổ tay `409`, `ops.preflight --profile aws`, và cuộc đua 2 lượt ghi + xuất.*
