# Báo cáo Session B — Vá P1 & P2-1 Đợt 9 sau soát 6.2 Sol (`2026-11-29 20:03 +0700`)

Nhánh: `p26-b-dot9-fix62` (tách từ `origin/main` `d8753b38`). Phạm vi chỉ chạm `backend/**` + báo cáo này (không đụng `frontend/**`, `bai_hoc/**`, `session_prompt/**`, `backend/retrieval/**`).

## 1. Các thay đổi đã thực hiện

- **P1-1 (`backend/ops/preflight.py`) — sửa đọc manifest ảnh & tách hồ sơ `build-host`:**
  - `check_local_assets_and_packaging` đọc đúng khoá `"anh"` của `bang_anh.json` (bắt buộc list không rỗng và từng `src` tồn tại dưới `frontend/public/anh/..`, trả `invalid_anh_lich_manifest` / `missing_anh_lich_file` nếu sai).
  - Bổ sung profile `build-host` (kiểm `deploy/docker/dong_goi.sh` + `deploy/docker/compose.yml`, không đòi `frontend/dist/index.html`).
  - `aws` bắt buộc `frontend/dist/index.html` (`BLOCKED missing_frontend_dist` khi thiếu) và bỏ đòi thư mục `deploy/`; `demo-local` trả `DEGRADED missing_frontend_dist` khi thiếu bản build và chỉ kiểm `deploy/` nếu hiện diện.
- **P1-2 & P2-1 (`backend/llm/lap_lich_tu_do.py`, `backend/llm/assistant.py`) — chặn khẩn cấp / làm-thay ghép & nới hẹp tạo lịch mới tự nhiên:**
  - Thêm `_KHAN_CAP_TU_DO`, `_LAM_THAY_GHEP` và `co_dau_hieu_chan_tu_do(query)` vào cả `co_the_lap_lich()` và `_co_the_thu_lap_lich()` để câu khẩn cấp (`115`, `112`, `bão lũ`, `ngập sâu`, `tai nạn`…) và yêu cầu làm-thay ghép (`đặt phòng`, `book vé`, `đặt bàn`…) đi đúng cổng an toàn / từ chối chuẩn.
  - Mở rộng `_DEM` thêm `lại` và nới hẹp `_TAO_LICH_MOI` (thêm động từ `làm`, cho phép cụm thời gian/địa điểm trước `mới`) để khớp `"Lên lại giúp mình lịch 3 ngày mới hoàn toàn"`, `"Lập lại cho mình lịch trình 2 ngày mới"`, `"Làm lại lịch đi Huế 3 ngày mới"` nhưng giữ nguyên ranh giới âm với câu sửa lịch (`"Đổi ngày 2..."`, `"Sửa buổi chiều..."`) và hỏi đáp thường.
- **P1-3 (`backend/api/conversations.py`, `backend/api/routes/chat.py`, `backend/api/routes/xuat.py`, `backend/api/routes/so_tay.py`, `backend/api/routes/hoan_tac.py`) — nguyên tử hoá `lich_rev`, khoá phiên & commit trước `done`:**
  - `ConversationStore`: thêm `_state_lock` (`threading.Lock`), `lay_lock(cid)` theo `weakref.WeakKeyDictionary` gắn với từng `AbstractEventLoop` đang chạy kèm dọn trong `_drop_expired`/`ensure`/`reset`, `lay_lich_va_rev(cid) -> (luu, rev)`, và `hoan_tac_voi_rev(cid, ma) -> (luu, dong, rev)`.
  - `chat.py`: tuần tự hoá lượt tạo/sửa lịch theo `store.lay_lock(cid)` ở cả `POST /api/chat` và `POST /api/chat/stream`; `_answer_events` nạp lịch sử/trạng thái sau khi giữ khoá (`prep_turn`), và `_commit_once()` ghi lịch/lịch sử/cache ngay sau khi dựng `tail` và TRƯỚC khi phát `lich_trinh` / `done` (có cờ `da_commit` chống ghi hai lần, `async with lock_cm` bảo đảm nhả khoá khi `CancelledError`/`GeneratorExit`).
  - `xuat.py`, `so_tay.py`, `hoan_tac.py`: đọc `(luu, rev)` nguyên tử qua `_lay_lich_va_kiem_rev` / `lay_lich_va_rev` / `hoan_tac_voi_rev`; riêng `POST /api/lich/pptx` đọc `await request.json()` TRƯỚC khi chụp `(luu, rev)` để không kiểm trên bản chụp cũ qua điểm `await`.
- **P1-4 (`backend/api/concurrency.py`, `backend/api/routes/anh.py`, `backend/api/routes/xuat.py`) — giới hạn concurrency `to_thread` theo từng event loop (gồm vá `major-1` review):**
  - Thêm `PerLoopSemaphore` dùng `weakref.WeakKeyDictionary[AbstractEventLoop, Semaphore]` để mỗi `asyncio.run(...)` có `asyncio.Semaphore(2)` riêng, không giữ nhầm loop cũ khi có contention chéo loop.
  - `anh.py`: bọc `asyncio.to_thread(chuan_bi_anh, ...)` bằng `_SEM_ANH = PerLoopSemaphore(2)` + timeout `_ANH_SEM_TIMEOUT_S = 5.0` (quá hạn trả HTTP `503 {"code": "service_busy"}`).
  - `xuat.py`: đưa `dung_pptx` và `dung_pptx_v2` qua `_chay_pptx` (`asyncio.to_thread` dưới `_SEM_PPTX = PerLoopSemaphore(2)`).
- **P1-5 (`backend/llm/tra_web.py`) — khoảng tiền & khẳng định `"miễn phí"` ngoài trích dẫn:**
  - Thêm `_chuan_hoa_khoang_tien` (tách `"100–200 nghìn"`, `"100-200k"`, `"100.000–200.000đ"` thành hai mốc tiền có cùng đơn vị; không chạm giờ `"7:00-17:00"` hay `"nghìn người"`), dùng trong cả `_so_tien_chuan` và `_chuoi_so`.
  - Bổ sung kiểm khẳng định `"miễn phí"` chưa phủ định khi nguồn `[w n]` trích dẫn có giá `> 0` và không mang dấu hiệu miễn phí (`miễn phí`, `free`, `0đ`/`0 đồng`, `không thu phí`, `vào cửa tự do`) ⇒ gắn `mien_phi_ngoai_trich`.

## 2. Kiểm thử đã chạy (`0 USD`)

- Bộ offline Đợt 9 + hồi quy + xuất/sổ tay/ảnh/stream sau lần sửa cuối (`uv run --no-sync python -m pytest backend/tests/test_dot9_lich_rev.py backend/tests/test_dot9_bao_mat_harness.py backend/tests/test_dot9_preflight.py backend/tests/test_dot9_lap_lich_tu_do.py backend/tests/test_dot6_local.py backend/tests/test_dot9_hau_62sol.py backend/tests/test_assistant_boundary.py backend/tests/test_hoan_tac.py backend/tests/test_dot5a_ics_deeplink.py backend/tests/test_dot5a_slide_designer.py backend/tests/test_so_tay.py backend/tests/test_p10_anh.py backend/tests/test_chat_stream.py -q`): **`211 passed`** (gồm test contention 2 `asyncio.run(...)` liên tiếp trên `_SEM_ANH`, `_SEM_PPTX` và `lay_lock` thật).
- Mục web + Qdrant `:6335` (`uv run --no-sync python -m pytest backend/tests/test_b6_tra_web.py -q`): **`168 passed`** (gồm test P1-5).
- Route `POST /api/chat` + `POST /api/chat/stream` với Qdrant `:6335` sau lần sửa cuối (`uv run --no-sync python -m pytest backend/tests/test_api_chat.py -k "not test_health_is_cached_and_ready_after_real_lifespan" -q`): **`14 passed, 1 deselected`** (bỏ 1 ca live cần `OPENAI_API_KEY` để giữ `0 USD`).
- `git diff --check`: exit `0`. Lưu ý: worktree backend không chứa `frontend/dist` nên `test_static_ui.py` không chạy tại đây (do nhịp kiểm cuối / frontend có bản build chạy).
