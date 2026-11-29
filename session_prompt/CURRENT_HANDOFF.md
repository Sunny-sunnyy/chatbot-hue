# Bàn giao hiện tại — hue_rag (`20:41 29/11/2026`, Kết phiên sạch sau vá 6.2 Sol, Spec Deploy `01 → 05` & Vòng tự cải tiến)

## Phiên sau đọc trước
- **Đã đóng gọn toàn bộ công việc ngày `29/11` trên `main` (`e192cb78` → `73a69e14` → `9ac6302d` → `3187c173`):**
  - **Code (`73a69e14`):** trọn Đợt 9 (`lap_lich_tu_do: true`, 2 gia cố từ `hermes-agent`, bỏ `Alias` & `I1/I2`) + vá đủ **P0** (`LapLichTuDoCard` bấm chip chuyển `san_sang` không ghi đè lịch đang mở), **5 P1** (`ops.preflight` `"anh"` & profile `aws`, chặn khẩn cấp/đặt phòng trước `lap_lich_tu_do`, `lay_lock(cid)` + `lay_lich_va_rev` + `commit_truoc_done` + `POST /api/lich/pptx`, `PerLoopSemaphore(2)` cho ảnh/`.pptx`, `kiem_muc_web` khoảng tiền & `"miễn phí"`), **2 P2** (`_TAO_LICH_MOI`, `SoTay 409`). Trực tiếp trên `main`: `260 passed`, `ops.preflight` `7/7 OK`, Playwright `:8019` `5/5` (`KIEM_DINH_HAU_62SOL.md`).
  - **Giáo trình (`9ac6302d`):** đồng bộ đủ Đợt 9 + §5 soát 6.2 Sol (`0` từ `"cờ"`).
  - **Spec Deploy mới (`3187c173`):** `docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md` (`$100` AWS mới của Hiếu tới `12/01/2027`, EC2 `t3a` 24/7 + ECR + SSM Parameter Store + S3 + CloudWatch + 5 khối `01 → 05` + so sánh S3 Vectors; giữ ẩn ghi nguồn OSM theo xác nhận `20:19 29/11`).
  - **Vòng tự cải tiến tối `29/11`:** `0` luật chữ mới; đã gọt `data/bo_nho_agent/MEMORY.md` (`23.760 B → 11.576 B`, dời nhật ký `25–29/11` sang `claude_memory/lich_su_memory_25_29_11_2026.md`) và ghi 3 bẫy mới vào `SO_CAI_TIEN_CACH_LAM.md`.
- **Lộ trình 4 bước cho phiên mới khi Hiếu quay lại:**
  1. Nhận kết quả Hiếu tự test toàn bộ bản local (`scripts/bat_he_thong.sh`) & vá gọn lần cuối (nếu có).
  2. Chạy `1` lượt cuối trên bộ câu kín (`*sealed*`) sẵn có + viết đề bài gửi **GPT 6.2 Sol** sinh bộ câu kín mù mới (do Hiếu hoặc 1 phiên độc lập duyệt, chấm đúng `1` lần).
  3. Chốt chi tiết & dựng trọn bộ code Terraform + Docker + Guide `deploy/` mới `01 → 05` theo spec (`terraform validate`, đóng gói Docker local sẵn sàng cho Hiếu chạy lên AWS).
  4. Dọn `10` nhánh `p26-*` + `stash@{0}` (khi Hiếu duyệt) & cập nhật giáo trình cuối.
