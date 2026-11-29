# Bàn giao hiện tại — hue_rag (`20:29 29/11/2026`, sau vá hậu 6.2 Sol & Spec Deploy `01 → 05`)

## Phiên sau đọc trước
- **Code & Giáo trình sau soát GPT 6.2 Sol ĐÃ XONG & `--squash` lên `main`:**
  - **Code (`73a69e14`):** đã vá trọn P0 (`LapLichTuDoCard` bấm chip chuyển `san_sang` không ghi đè lịch đang mở), 5 P1 (`ops/preflight.py` đọc khoá `"anh"` + tách profile `aws`, chặn khẩn cấp & đặt phòng trước `lap_lich_tu_do`, `lay_lock(cid)` + `lay_lich_va_rev` nguyên tử + `commit_truoc_done` + `POST /api/lich/pptx` await json trước, `PerLoopSemaphore(2)` cho ảnh/`.pptx` bảo vệ RAM `2 GiB`, `tra_web.kiem_muc_web` khoảng tiền + chặn `"miễn phí"` trái nguồn), và 2 P2 (mở rộng mẫu *"Lên lại giúp mình lịch 3 ngày mới hoàn toàn"*, sửa câu lặp `409` ở `SoTay.jsx`).
  - **Kiểm chứng thật:** `260 passed` trên `main @ 73a69e14`, `ops.preflight --profile demo-local --strict-demo` `7/7 OK`, Playwright E2E trên `:8019` (`KIEM_DINH_HAU_62SOL.md`) đạt `5/5` cả `1536×695` và `390×844` (`0` tràn, `0 pageerror`).
  - **Giáo trình (`9ac6302d`):** đồng bộ đủ 6 tệp (`00`, `PL_B`, `PL_F`, `PL_G`, `PL_I`, `PL_J`) theo §5 của 6.2 Sol & bản vá mới (`0` từ `"cờ"`).
- **Deploy AWS (`100 USD` tài khoản mới, bảo vệ `12/01/2027`):**
  - Đã viết bản thiết kế chi tiết `docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md` (EC2 `t3a` 24/7 + ECR + SSM Parameter Store miễn phí + S3 + CloudWatch Logs/Dashboard/Alarms + 5 khối `01 → 05` + so sánh S3 Vectors; KHÔNG ghi nguồn OSM trên 2 bản đồ theo xác nhận `20:19 29/11` của Hiếu).
- **Việc tiếp theo khi Hiếu quay lại:**
  - Hiếu test toàn bộ ở local (`scripts/bat_he_thong.sh`) → nhóm vá nốt (nếu có) → chốt chạy bộ câu kín cuối (nếu Hiếu chọn) → Hiếu nói **"làm đi"** để nhóm dựng bộ `deploy/` chuẩn hoá `01 → 05` rồi Hiếu tự chạy trên tài khoản AWS mới.
