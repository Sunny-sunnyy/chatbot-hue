# Report 4A — Gói B.1 (`SQLite WAL`) & Gói B.2 (`feedback_events.jsonl`, `0` PII)

- **Thời gian:** `11:06 07/12/2026` (giờ `date`)
- **Nhánh:** `p36-nhip4-b1-b2-state` (nền `main @ 52ee0cf0`)
- **Chi phí API trả phí:** `$0,00 USD`

## 1. Người dùng / hệ thống làm được gì ↔ chưa làm được gì

| Hạng mục | Trạng thái | Chi tiết |
|---|---|---|
| Lưu bền hội thoại (`3` lượt), lịch trình (`lich`), hoàn tác 1 bước (`lich_truoc`, `sua_truoc`), `slide_cache`, `handbook_cache`, `nhap_lap_lich` qua restart/reboot | **Làm được** | Kích hoạt duy nhất khi đặt `HUE_STATE_DB_PATH` (`backend/api/state_sqlite.py` nối `conversations.py` & `app.py`). Quy đổi `time.monotonic()` ↔ Unix epoch, JSON tường minh (không `pickle`), WAL + `busy_timeout=5000`, quyền `0700`/`0600`, Fail-Open khi dòng hỏng hoặc lỗi đĩa. |
| Lưu bền bộ đệm Hồ sơ chủ đề (`ho_so_dem` + `ho_so_dem_json`) gắn `GIT_SHA` | **Làm được** | Tự động nạp lại khi trùng `GIT_SHA`, tự làm mới và xoá dòng cũ khi deploy bản `GIT_SHA` mới (`profiles.py` + `app.py`). |
| Giữ nguyên hành vi RAM-only khi không đặt `HUE_STATE_DB_PATH` | **Làm được** | Mặc định ở dev & `pytest` không tạo bất kỳ tệp đĩa nào (`0` ảnh hưởng test cũ). |
| Ghi nối tiếp `feedback_events.jsonl` (`0` PII) cho `POST /api/feedback` và `POST /api/bao_sai` | **Làm được** | Giữ nguyên format `logger.info` cũ; ghi thêm JSONL (`event`, `timestamp`, `git_sha` + trường đếm/mã bài, không IP/cookie/chữ người dùng) vào `HUE_FEEDBACK_LOG_PATH` hoặc mặc định `backend/logs/feedback_events.jsonl`, Fail-Open. |
| Gắn volume `./state:/app/state`, timer S3, IAM và vá `deploy/01..05` | **Chưa làm (bước `4B`)** | Sẽ thi công ở nhánh `p36-nhip4-b3-deploy`. |

## 2. Lệnh kiểm & đầu ra

- `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv uv run --active ruff check backend` → `All checks passed!` (`0` lỗi).
- `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv uv run --active pytest -q backend/tests/test_sqlite_state_persistence.py backend/tests/test_deploy_guards.py backend/tests/test_topic_profiles.py backend/tests/test_nhip1_sec_api.py backend/tests/test_feedback.py -k "not test_chat_turn_id_feedback_logs_counts_only"` → **`43 passed, 1 deselected` in `10.67s`**.
- `VIRTUAL_ENV=/home/minhhieu/hue_rag/.venv bash scripts/check_fast.sh` → **`28 passed` in `17.31s`**.
- `git diff --check` → `0` lỗi.

## 3. Tự hoãn & dòng kết

- **Tự hoãn:** Chưa chạy `test_chat_turn_id_feedback_logs_counts_only` (cần Qdrant `:6335` đang bật) — sẽ kiểm lại cùng vòng tổng ở `4C`. `DailyRateLimiter` tách `_file_counts` và đuổi LRU đã có sẵn từ Nhịp 1 (`rate_limit.py`), chỉ thêm test khóa hồi quy trong `test_sqlite_state_persistence.py`.
- **Phép này KHÔNG cho biết gì:** Chưa kiểm tra `docker restart` thực tế trên container Docker (thuộc Cổng #5 ở bước `4B`). **Hướng rộng hơn:** Không có. **Đếm rẻ nhất:** Kiểm trên ảnh Docker thật ở `4B` (`0 USD`).
