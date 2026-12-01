# Bàn giao hiện tại — hue_rag (`18:31 01/12/2026`, Kết phiên `01/12` — Sẵn sàng mở phiên mới thực hiện Refactor Mức 2A song song Session B test)

## Phiên sau đọc trước
- **Mốc mã nguồn hiện hành:** `main` tại `137d42d7` (đã đẩy đủ lên `origin/main`):
  - `34d60218`: vá xong mục `4.2–4.3` Lập lịch tự do (`backend/llm/lap_lich_tu_do.py`, `backend/tests/test_dot9_lap_lich_tu_do.py` +`37` ca, `80 + 29 + 19` pytest PASS, `0/176` Golden, `3/3` live `gpt-6-luna` `$0,000323`) + đồng bộ 4 chỗ lệch trong `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` (`1.1`, `1.2`, `4.2–4.3`, `7.1–7.3`).
  - `8e8f2a8b`: đồng bộ trọn `28` file `bai_hoc/giao_trinh/` phủ `p29`, `01/12` (`REVIEWER.md`, 5 lỗi Giỏ 1, Hỏi ảnh đi thẳng, E2E `$0,02042`) và `4.2–4.3` (`0` từ `"cờ"`).
- **Hồ sơ nghiên cứu & khung kỹ thuật đã hoàn tất (`0 USD`, qua `@reviewer` `0` Giỏ 1):**
  - `data/nghien_cuu_fde_2026-12-01/01..04` (AI FDE 3 tuần + review cấu trúc `hue_rag`).
  - `data/nghien_cuu_sdlc_2026-12-01/01_ai_sdlc_summary_va_ban_do.md` (`35/35` file `9.288` dòng AI SDLC), `02_repo_accountable_cac_nhanh.md` (`13/13` ref `ed-donner/accountable`), **`03_tong_hop_fde_sdlc_cho_refactor_2a.md`** (bản đồ tách `assistant.py` `3.481`, `sua_lich_v2.py` `2.071`, `generator_openai_full_corpus.py` `1.270`, DAG 1 chiều, 5 chặng, cơ chế A ↔ B), và `04_kiem_chung_doc_lap.md`.
- **Quyết định Hiếu vừa chốt lúc `18:12 01/12/2026`:**
  1. Chọn **Refactor Mức 2A** (`~1,5–2` ngày, trên nhánh/worktree riêng có tag mốc, chỉ `--squash` về `main` khi xanh toàn bộ).
  2. Trần OpenAI cho đợt Refactor là **`$5,00 USD`** (dự kiến thực tế chỉ tốn `$0,05–$0,50`); quy chuẩn file mục tiêu `150–400` dòng (cảnh báo `> 500–600`).
  3. Mở song song **Session B đi cùng Hiếu test trên `main` (`:8010`)** trong lúc **Session A** Refactor ở worktree `/tmp/hr_a_refactor_2a` (kiểm thử `:8011`, đọc file nhận xét `data/nhan_xet_test_hieu_2026-12-01.md` nhưng KHÔNG trộn đổi hành vi vào nhánh Refactor).
- **Việc ĐẦU TIÊN khi mở Session A mới:**
  1. Đọc `data/nghien_cuu_sdlc_2026-12-01/03_tong_hop_fde_sdlc_cho_refactor_2a.md` + `HIEN_TRANG.md` + `VIEC_DANG_MO.md`.
  2. Hỏi Hiếu **chốt 1 câu** về đặt tên tiếng Anh (**PA1 khuyến nghị:** tiếng Anh cho module tách mới + facade tương thích giữ `123` file test ↔ **PA2:** đổi tên toàn bộ file/mã backend) và xác nhận bản thiết kế 5 chặng, rồi mới nhắc Hiếu `/swarm` để chạy Chặng 0 → Chặng 4.
  3. **Máy & vệ sinh:** đã dọn sạch `/tmp/ai_sdlc_docs` và `/tmp/ai_sdlc_accountable`; cổng `6335` & `8010` đang trống; Bộ B niêm phong giữ nguyên chưa mở.
