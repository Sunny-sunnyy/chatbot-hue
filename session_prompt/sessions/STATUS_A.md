# Trạng thái Session A (`Điều phối`, `17:44 01/12/2026` — Xong `4.2–4.3`, Guide E2E & Giáo trình, `main @ 8e8f2a8b`)

## 1. Đang ở đâu
- Hoàn tất qua `/swarm` + `@reviewer` (`0` Giỏ 1) trọn 3 việc:
  - `main @ 34d60218`: vá `4.2–4.3` Lập lịch câu tự do (`backend/llm/lap_lich_tu_do.py`, `backend/tests/test_dot9_lap_lich_tu_do.py` +`37` ca, `80 + 29 + 19` pytest PASS, `0/176` Golden, `3/3` lượt thật `gpt-6-luna` `$0,000323`) và đồng bộ 4 chỗ lệch trong `guides/KICH_BAN_TEST_E2E_TOAN_BO_DU_AN.md` (`1.1`, `1.2`, `4.2–4.3`, `7.1–7.3`).
  - `main @ 8e8f2a8b`: đồng bộ trọn `28` file trong `bai_hoc/giao_trinh/` phủ `p29`, `01/12` (`REVIEWER.md`, Giỏ 1, Hỏi ảnh đi thẳng, E2E `$0,02042`) và `4.2–4.3` (`0` từ `"cờ"`).

## 2. Thứ đang chạy & Vệ sinh máy (`WORKFLOW.md §8`)
- `main @ 8e8f2a8b`, cây làm việc sạch (chỉ giữ `report_agent/2026-11-30/nhận xét của hiếu/` untracked theo phiên trước).
- Cổng `:6335` và `:8010` đang trống (`NO_PORTS`); 18 worktree `swarm-*` giữ nguyên chờ Hiếu duyệt dọn cùng các nhánh `p26..p30-*`.

## 3. Việc giao / trạng thái worker `/swarm`
- Toàn bộ 5 thành viên (`/swarm` đợt `4.2–4.3`): `backend-42-43` (`a1c474d8`), `docs-e2e` (`921f62ad`), `docs-giaotrinh` (`40911821`), `reviewer` (đã duyệt 0 Giỏ 1), `monitor` đều ở trạng thái `waiting`, đã gộp `--squash` toàn bộ vào `main` và đẩy `origin/main` trước khi báo xong.

## 4. Thay đổi cấu hình & chi phí
- `backend/config/settings.yaml`: không đổi (`76` mở / `9` tắt, `gpt-6-luna`).
- Phí OpenAI đợt này: **`$0,000323`** cho `3` lượt kiểm thật `gpt-6-luna` ở `4.2–4.3` (`backend-42-43`); đồng bộ guide E2E, giáo trình, review và pytest đều `0 USD`.

## 5. Bẫy ghi nhận
- Trong `test_sua_lich_hoi_truoc.py`, nếu chạy chung 1 tiến trình ngay sau `test_sua_lich_v2.py` thì ca `Duyệt Thị Đường` bị lỗi tương tác sẵn có từ `main` (chạy riêng `19 passed`).
- Trong `bai_hoc/giao_trinh/`, phải phân biệt đúng vai trò `LapLichTuDoCard`: `"Xác nhận thông tin lịch trình"` (tiêu đề), `"Dùng lịch mới này (sẽ thay lịch đang mở)"` (dòng cảnh báo), `"Xếp lịch"` (nút bấm).

## 6. Việc dở / Tồn đọng sang chặng sau
- Đón kết quả Hiếu test tối `01/12` → chấm **Bộ B niêm phong** (`1` lần) → Docker `02` → AWS `01 → 05` → duyệt dọn nhánh/worktree cũ.
