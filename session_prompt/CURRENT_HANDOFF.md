# Bàn giao hiện tại — hue_rag (`17:44 01/12/2026`, Xong mục `4.2–4.3` + đồng bộ Guide E2E & Giáo trình tại `main @ 8e8f2a8b`)

## Phiên sau đọc trước
- **Bối cảnh chốt lại tại `main @ 8e8f2a8b` (nối sau `34d60218` và `328694cf`):**
  1. **Vá mục `4.2–4.3` + Đồng bộ Guide E2E (`main @ 34d60218`, `$0,000323`, qua `@reviewer` `0` Giỏ 1):**
     - `backend/llm/lap_lich_tu_do.py`: thêm `"hành trình"` vào `_LICH`/`_KHONG` giữ nguyên rào âm không nới câu kể mơ hồ; mở rộng hẹp `_TAO_LICH_MOI` + `LAP_LICH_TU_DO_INSTRUCTIONS` nhận đổi ý / bỏ-huỷ lịch cũ / làm lại từ đầu / `lịch ... mới|khác` / `tạo lại|lập lại` kèm `_DEM`, đồng thời chặn sửa cục bộ về `sua_lich_v2`.
     - `backend/tests/test_dot9_lap_lich_tu_do.py`: thêm `37` ca mới (`35` đối chứng + `1` SSE stream + `1` instructions). Kiểm trên `main`: `80 + 29 + 19` pytest PASS, `0/176` Golden, `3/3` lượt thật `gpt-6-luna` đạt (`$0,000323`).
     - `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md`: đồng bộ 4 chỗ lệch (`1.1`, `1.2`, `4.2–4.3`, `7.1–7.3`) khớp 100% UI và code mới.
  2. **Đồng bộ giáo trình (`main @ 8e8f2a8b`, `0 USD`, qua `@reviewer` `0` Giỏ 1):** cập nhật `28` file trong `bai_hoc/giao_trinh/` phủ trọn `p29` + `01/12` (`REVIEWER.md`, 5 lỗi Giỏ 1, Hỏi ảnh đi thẳng, E2E `$0,02042`) + `4.2–4.3`, `0` từ `"cờ"`.
- **Việc ĐẦU TIÊN khi mở phiên sau:**
  1. Đón kết quả buổi **Hiếu tự test tối `01/12`** (`scripts/bat_he_thong.sh` — kiểm Hỏi ảnh mới, `4.2–4.3`, `Sao chép lịch`, sơ đồ HTML, chốt câu Trang chủ *"Khám phá Huế"* & `#34 Nhà nghỉ Mỹ Lem`).
  2. Chấm **Bộ B niêm phong (`35` ca / `60` lượt — CHƯA TỪNG MỞ)** đúng `1` lần trên bản đóng băng cuối → Docker local (`02`) → AWS `01 → 05`.
  3. **Lưu ý máy:** cổng `6335` (Qdrant) và `8010` đang trống; bật lại bằng `scripts/bat_he_thong.sh`. Giữ 18 worktree `swarm-*` tới khi Hiếu duyệt xoá và thư mục `report_agent/2026-11-30/nhận xét của hiếu/` untracked ngoài git.
