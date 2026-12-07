# Biên bản Review Chéo Độc lập — Nhịp 4 (`4A` + `4B`, Cổng #6)

- **Thời gian:** `11:26 07/12/2026` (giờ `date`)
- **Người kiểm:** Sub-agent `Independent Code Reviewer` ngữ cảnh trắng (`3751c162-266a-4aad-b72d-f228880b23a2`, chỉ đọc, `$0,00 USD`)
- **Hai nhánh được kiểm:**
  - `4A`: `p36-nhip4-b1-b2-state @ b768eca8` (`7` tệp — Gói `B.1` SQLite WAL + Gói `B.2` `feedback_events.jsonl` 0 PII)
  - `4B`: `p36-nhip4-b3-deploy @ ce53c8ca` → vá Vòng 2 **`fb64c3bc`** (`22` tệp — Gói `B.3` `deploy/01..05` & Guides)
- **Chồng lấn file giữa 2 nhánh:** `0` tệp (`comm -12` rỗng).

## 1. Kết luận
- **Vòng 1:** `REQUEST_CHANGES` (`4A`: `0 blocker / 0 major`; `4B`: `1 major` ở `deploy/04_giam_sat_va_quan_sat/terraform/main.tf:135,154,173,192` — gán nhầm `var.status_check_treat_missing_data` cho 4 alarm `cpu_high`, `mem_high`, `disk_high`, `chat_system_errors`).
- **Vòng 2 (`fb64c3bc`):** **`APPROVED` (`0 blocker / 0 major`)** — Đã trả `treat_missing_data = "notBreaching"` cho 4 alarm trên, chỉ giữ `var.status_check_treat_missing_data` trên duy nhất `status_check`; đồng bộ Guide 1 `18 → 20` tài nguyên khớp Guide 7; tách `zram-tools || true` ở `user_data.sh.tftpl`.

## 2. Xác nhận các chốt rủi ro chính
- **Gói B.1 (`state_sqlite.py`, `conversations.py`, `profiles.py`, `app.py`):** 100% RAM-only khi không đặt `HUE_STATE_DB_PATH`; quy đổi `monotonic` ↔ Unix epoch hai chiều chính xác; không `pickle`; thứ tự khoá 1 chiều `_state_lock → StateSQLite._lock` (0 deadlock); đủ 14/14 điểm mutate/xoá trong `ConversationStore`; Fail-Open trên JSON hỏng / đĩa lỗi; `topic_profile_cache` gắn `GIT_SHA`.
- **Gói B.2 (`feedback.py`):** giữ nguyên 100% `FEEDBACK_FIELDS` & `logger.info`; `feedback_events.jsonl` 0 PII, Fail-Open.
- **Gói B.3 (`deploy/01..05` & Guides):** `Dockerfile` tách `pydeps` (không còn `uv`), bỏ `chown -R` trên `/app/hf` và `/app/tiktoken` (ảnh `2,63 GB`); `compose.yml` chờ Qdrant `green` & `points_count > 0`, `200/1000`, `HUE_STATE_DB_PATH`; `Caddyfile` `/health` exact match trước `auth.caddy`; tầng `01` `s3:PutObject` chỉ `feedback-backups/*` + `hue-rag-scheduler-role` có `Condition ResourceTag/Project`; tầng `03` `dynamic credit_specification` chỉ `^t[0-9]`, regex mở `c7i-flex.large`/`m7i-flex.large` & chặn ARM, timer `22:55` không tải SQLite lên S3; tầng `04` 9 metric filters & Truy vấn 2 đủ 5 nguồn OpenAI.

## 3. Minor ghi nhận (không chặn gộp)
- `backend/api/state_sqlite.py:203`: `float(expires_at_unix)` nằm ngoài `try/except` của vòng nạp dòng.
- `user_data.sh.tftpl`: chưa có `ExecStop` hook trước `shutdown.target` (đã có `Persistent=true` + lịch `22:55`).
- `backend/api/feedback.py:29`: `DEFAULT_FEEDBACK_LOG_PATH` ghi nối vào `backend/logs/feedback_events.jsonl` (đã gitignore) khi test không đặt `HUE_FEEDBACK_LOG_PATH=off`.
