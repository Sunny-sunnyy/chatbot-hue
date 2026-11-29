# Trạng thái Session A (`Điều phối`, `20:29 29/11/2026`)

## 1. Đang ở đâu
- Đã hoàn tất **vá toàn bộ P0/P1/P2 từ `KET_QUA_6_2_SOL_SAU_DOT9.md`**, đồng bộ giáo trình và viết spec chuẩn hoá `deploy/` `01 → 05`:
  - Code (`main @ 73a69e14`): `260 passed` trực tiếp trên `main`, `ops.preflight --strict-demo` `7/7 OK`, Playwright E2E `:8019` đạt `5/5` (`1536×695` & `390×844`).
  - Giáo trình (`main @ 9ac6302d`): đồng bộ 6 tệp theo §5 của 6.2 Sol (`0` từ `"cờ"`).
  - Spec Deploy (`docs/superpowers/specs/2026-11-29-deploy-aws-chuan-hoa-01-05.md`): sẵn sàng chờ Hiếu duyệt thực thi.

## 2. Vừa kiểm / chốt với Hiếu
- Hiếu đã có tài khoản AWS **`$100` tín dụng** (dự kiến bảo vệ **`12/01/2027`**, chỉ dùng cho `hue_rag`).
- Hiếu chốt theo khuyến nghị của nhóm cho kiến trúc AWS `01 → 05` (EC2 `t3a` 24/7 + ECR + SSM Parameter Store + S3 + CloudWatch + giữ Qdrant + so sánh S3 Vectors trong tài liệu).
- **Xác nhận `20:19 29/11`:** Hiếu chọn giữ ẩn dòng ghi nguồn OSM trên 2 bản đồ (`BanDoLich.jsx`, `TrangBanDo.jsx`) vì đồ án chỉ dùng trình bày giáo viên, không thương mại.

## 3. Việc giao / trạng thái worker
- `frontend` (`d921de32`), `backend` (`fc9bd90d`), `eval` (`5/5` Playwright), `docs` (`ce805c60`), `verifier` (review chéo `READY` cả code lẫn docs), `hermes`, `monitor`: đều hoàn thành và đang `waiting`.

## 4. Thay đổi cấu hình đã áp dụng
- Không đổi công tắc (`settings.yaml` giữ **`76 MỞ / 9 TẮT`**, `anh.che_do_tu_choi: mac_dinh` `A0`). Bổ sung `PerLoopSemaphore(2)` bảo vệ RAM `2 GiB`, `lay_lock(cid)` + `commit_truoc_done`, `ops.preflight --profile aws`.

## 5. Tồn đọng chờ Hiếu
- Hiếu tự test toàn bộ bản local rồi báo chỗ cần chỉnh cuối (nếu có).
- Duyệt bắt đầu dựng bộ `deploy/` mới `01 → 05` theo spec (`"làm đi"`).
- Chốt chạy bộ câu kín (`*sealed*`, và/hoặc câu mù của 6.2 Sol) & duyệt xoá 10 nhánh `p26-*` + `stash@{0}`.

## 6. Rủi ro / Lệch đã rà
- Server `:8019` và worktree `/tmp/hr_a_dot9_fix62` đã dọn sạch; cổng `:8010` không bị chạm.

## 7. Bước tiếp khi mở phiên sau
- Tiếp nhận phản hồi test local của Hiếu, xây bộ `deploy/` `01 → 05` sau khi Hiếu duyệt, chạy chốt câu kín cuối và đồng hành Hiếu deploy lên tài khoản AWS mới.
