# Bàn giao hiện tại — hue_rag (`19:00 01/12/2026`, Kết phiên `01/12` — Đã chốt trọn Refactor Mức 2A + PA2 tiếng Anh toàn bộ `backend/`, không còn câu hỏi mở)

## Phiên sau đọc trước
- **Mốc mã nguồn hiện hành:** `main` tại `d687216b` (đã đẩy đủ lên `origin/main` cùng `34d60218` `4.2–4.3`/guide E2E và `8e8f2a8b` giáo trình).
- **Hồ sơ nghiên cứu & khung kỹ thuật đã kiểm chứng (`0 USD`, qua `@reviewer` `0` Giỏ 1):**
  - `data/nghien_cuu_fde_2026-12-01/01..04` (AI FDE 3 tuần + review cấu trúc `hue_rag`).
  - `data/nghien_cuu_sdlc_2026-12-01/01..04` (AI SDLC 2 tuần `35/35` file `9.288` dòng + `13/13` ref `accountable` + **`03_tong_hop_fde_sdlc_cho_refactor_2a.md`**).
- **Quyết định Hiếu đã chốt đủ (`18:12–18:59 01/12/2026` — KHÔNG còn câu hỏi mở):**
  1. **Chọn Refactor Mức 2A + PA2 (`~2,5–3` ngày):** vừa tách 3 file thần / cắt ngược tầng / khoá AST `test_boundaries.py` + `ruff C901 ≤ 15`, vừa chuẩn hoá tiếng Anh toàn bộ tên file `.py`, class, hàm, biến nội bộ trong `backend/` (và cập nhật tương ứng `backend/tests/`).
  2. **Ranh giới bảo toàn giao diện & deploy (PA2):** giữ nguyên đường dẫn `/api/...`, khoá JSON giao tiếp FE↔BE, entrypoint `api.app:app`, `backend/config/settings.yaml`, `deploy/` và toàn bộ chữ hiển thị tiếng Việt cho người dùng.
  3. **Nhánh, chi phí & chế độ chạy:** làm trên nhánh/worktree riêng (`refactor-2a-main` / `/tmp/hr_a_refactor_2a`, gắn tag mốc `main` trước khi đụng code, chỉ `--squash` về `main` khi xanh toàn bộ); trần OpenAI **`$5,00 USD`**; mục tiêu **`150–400` dòng/file**; **chưa cần chạy song song Session B ngay trên `main`**; Bộ B niêm phong giữ nguyên chưa mở.
- **Việc ĐẦU TIÊN khi mở Session A mới:**
  1. Đọc `HIEN_TRANG.md`, `VIEC_DANG_MO.md`, `data/bo_nho_agent/MEMORY.md` và `data/nghien_cuu_sdlc_2026-12-01/03_tong_hop_fde_sdlc_cho_refactor_2a.md`.
  2. Báo ngắn cho Hiếu, nhắc Hiếu gõ `/swarm` (hoặc nhận lệnh bắt đầu ngay nếu đã bật `/swarm`), gắn tag mốc `main`, dựng bảng ánh xạ PA2 theo từng gói `backend/` rồi chạy luôn từ **Chặng 0 → Chặng 4** (không hỏi lại PA1/PA2 hay quyền phiên nữa).
  3. **Máy:** đã dọn sạch `/tmp/ai_sdlc_docs` và `/tmp/ai_sdlc_accountable`; cổng `6335` & `8010` đang trống.
