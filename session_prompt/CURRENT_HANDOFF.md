# Bàn giao hiện tại — hue_rag (`11:12 02/12/2026`, Kết phiên `02/12` — Hoàn tất Refactor 2A+PA2 & 2 đợt vá hậu đối chiếu Codex↔Carbon, đã đẩy GitHub)

## 1. Mốc mã nguồn & hạ tầng local
- **GitHub (`origin/main`) đang khớp `HEAD` cục bộ:**
  - `9a666c0b`: Refactor Mức 2A + PA2 tiếng Anh toàn bộ `backend/` (giữ nguyên hợp đồng `/api/...`, JSON FE↔BE, `api.app:app`, `settings.yaml`, `deploy/`, chữ hiển thị tiếng Việt, và tên hàm/hằng nội bộ tiếng Việt trong `llm/assistant.py` & `llm/*.py` theo chốt của chủ dự án `06:40 02/12`). Tag lùi cục bộ **`truoc-refactor-2a-2026-12-01`** tại `e24250dd`.
  - `bbb0784e` (đã đẩy `c6145e79`): Đợt 1 vá `23` cụm lỗi kỹ thuật/hồi quy hậu đối chiếu 4 báo cáo Codex + Carbon (`ClosingStreamingResponse`, `conv_lock`/`lich_rev`/`undo`, `logging.yaml` `disable_existing_loggers: false` + `httpx`/`httpcore` `WARNING`, khôi phục `9` docstring schema `26/26` SHA-256 khớp `e24250dd`, `postprocess`/`rewrite`/`monitoring`/`export`, `incremental_update`, `test_boundaries` 10 gói; `@reviewer-4` `APPROVE`).
  - `3b53bec8`: Đợt 2 vá trọn nhóm UI (`chat.jsx`, `App.jsx`, `SoTay.jsx`, `LichV2.jsx`, `TrangBanDo.jsx`, `index.css`, `tl.css`, `so_tay.css`, rebuild `frontend/dist/`), hành vi sửa lịch (`schedule_edit/*`, `planning_service.py`, `undo.py` — đổi hoạt động tối, `ten_mo_ho` ở `ten_moi`, Carbon `#13a` 2 lượt + `#13b`, chặn `"thêm 1 ngày đi Đà Nẵng"`, `"ok"`/`"Xếp giúp mình"` sau `them_hoi`), đồng bộ `thu_o_may.sh`/`Dockerfile`/`RUNBOOK_BAN_GIAO.md` (`limit_from_env`) và bổ sung **`deploy/HUONG_DAN_AGENT_DEPLOY.md`** + link trong `deploy/README.md` (`@reviewer-5` `APPROVE`, `0` Giỏ 1).
- **Hồ sơ đối chiếu khác hãng:** `data/review_khac_hang/2026-12-02_refactor_2a/TONG_HOP_DOI_CHIEU_CODEX_CARBON.md` (riêng tư ngoài Git).
- **Trạng thái kiểm chứng trên `main @ 3b53bec8`:**
  - `ruff check backend/` → `All checks passed!`.
  - `18` file test offline → `327 passed, 0 failed`; `7` file test tích hợp Qdrant `:6335` + `--env-file .env` → `204 passed, 0 failed`.
  - `ops.preflight --profile demo-local --strict-demo --live` → `8/8` PASS.
  - Playwright Chromium + OpenAI E2E thật qua toàn bộ luồng lõi + mới → PASS (`0` `Traceback`, `0` lộ secret, `0` `pageerror`, `0` HTTP `5xx`, `0` `console.error` ngoài ý muốn; xác nhận `so_tay`, `ho_so`, `slide_designer` đều ghi log thật vào `backend/logs/application.log`; tổng chi phí OpenAI của đợt E2E là **`$0,039408 USD`**).
- **Trạng thái máy khi kết phiên:** server tạm `:8011` đã tắt gọn (`port 8011 empty`); chưa tạo tài nguyên AWS thật nào; 2 thư mục untracked cục bộ của chủ dự án trong `report_agent/` (`nhận xét của hiếu/`, `ảnh của hiếu/`) giữ nguyên không đụng.

## 2. Quyết định & giới hạn đang giữ (không tự đổi)
- Giữ nguyên tên hàm/hằng nội bộ tiếng Việt trong `backend/llm/assistant.py` & `llm/*.py` (`06:40 02/12`).
- Giữ `operationId`/4 tên schema PA2 + `populate_by_name=True`, giữ giới hạn `sua_song_song` đã ghi ở `RUNBOOK_BAN_GIAO.md` §10.3b, giữ rào neo `loc_bo_thay` (lệnh thay điểm cần nêu tên điểm cũ; gõ cộc lốc `"đổi thành ANH KAFE"` không nêu điểm cũ bị rào neo bỏ qua).
- **Trần OpenAI hiện tại chủ dự án đặt là `$1,00 USD`** (`10:45 02/12`): trước mọi lượt chạy có phí lớn (như chấm trọn Bộ B), phải ước tính chi phí và **báo chủ dự án nạp thêm nếu có nguy cơ vượt trần**.
- **Chủ dự án đã chốt để phiên mới thực hiện Bộ B:** tối `02/12` chủ dự án sẽ bấm test tay lần cuối trên máy; **chưa mở** `data/bo_kin_moi_2026-11-29/sealed/bo_b_final_sealed.jsonl` (`35` ca / `60` lượt).

## 3. Việc ĐẦU TIÊN khi mở phiên sau
1. Đọc `session_prompt/START_SESSION.md` → `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, và `data/bo_nho_agent/MEMORY.md`.
2. Hỏi chủ dự án kết quả buổi test tay tối `02/12` (có cần chỉnh thêm điểm nào không; nếu không → chốt commit đóng băng).
3. Báo ước tính chi phí OpenAI cho **Bộ B niêm phong** (`35` ca / `60` lượt) so với trần `$1,00 USD`; được gật thì chấm đúng **`1` lần duy nhất** trên bản đóng băng.
4. Sau Bộ B: kiểm gói Docker local (`deploy/02_dong_goi_va_day_len/guide/2_dong_goi_va_day_len.md`) rồi triển khai AWS (`01 → 05`) từng bước có **STOP & ASK** theo `deploy/HUONG_DAN_AGENT_DEPLOY.md`; xin duyệt dọn các nhánh/worktree `p26`–`p30` cũ.
