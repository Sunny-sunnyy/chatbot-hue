# STATUS_A — KẾT PHIÊN `18:59 04/12/2026`

1. Đang dở: **KẾT PHIÊN SẠCH.** Đã hoàn tất Gói Vá B (`b4d24ead`, `$0,0087 USD`), hoàn tất báo cáo **Đề bài 03 DevOps** (`KET_QUA_03_DEVOPS_DEPLOY.md`, `0 USD`) & **Đề bài 02** (`KET_QUA_02_DINH_HUONG_NANG_CAP.md`, `0 USD`), và ghi trọn hồ sơ kiểm toán + đặc tả **Phương án B Deploy AWS `$100` Credit** đã được chủ dự án xác nhận (`KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`). Chưa sửa bất kỳ tệp code hay `deploy/` nào.
2. Đã soạn / đã review, chưa gộp: không có nhánh code chờ gộp (`origin/main` giữ nguyên code sản phẩm tại `b4d24ead`). Hồ sơ nghiên cứu & đặc tả ngoài Git nằm tại `data/danh_gia_carbon_2026-12-04/`.
3. Việc kế + "xong khi":
   - Chạy nốt **Đề bài 01 E2E** nửa đêm (`<= $1,00 USD`, cổng `:8021`) → tổng hợp & đối chứng `KET_QUA_01 + KET_QUA_02` trình Hiếu chốt gói nâng cấp hệ thống.
   - Khi Hiếu chốt xong đợt nâng cấp và nói `"làm đi"`: thi công đợt vá hợp nhất + **Phương án B Deploy AWS** (3 gói `B.1 SQLite WAL`, `B.2 S3 bao_sai`, `B.3 deploy/01 → 05`, vượt đủ 6 cổng nghiệm thu tại `KE_HOACH_DEPLOY_AWS_100USD_PHUONG_AN_B.md`).
4. Ai chờ mình ↔ mình chờ ai: chờ kết quả Đề bài 01 E2E nửa đêm từ Hiếu và lệnh mở đợt thi công kế tiếp.
5. Câu treo: chọn gói nâng cấp sau khi đối chiếu `KET_QUA_01 + KET_QUA_02`, và duyệt xoá 18 worktree/nhánh cũ (`VIEC_DANG_MO.md` mục `A.2`). *(Nền tảng deploy đã chốt xong: AWS `$100` credit — Phương án B.)*
6. Thứ đang chạy / rác (kiểm bằng máy lúc `18:59 04/12/2026`):
   - `git worktree list`: cây chính `/home/minhhieu/hue_rag [main]` + `18` worktree swarm cũ từ `p26..p30` chờ duyệt xoá (không tạo worktree mới trong phiên này); `/tmp/hr_*`: rỗng (`0` thư mục tạm).
   - `ss -ltn | grep -E ':80[0-9][0-9]|:6335'`: chỉ có `127.0.0.1:6335` (Qdrant `9.540` điểm); toàn bộ cổng `:8010–8099` đóng sạch (`0` server tạm, `0` subagent đang chạy).
   - Chi phí OpenAI thực tế phiên Đề bài 03 & lập kế hoạch AWS: **`$0,0000 USD`** (tổng toàn ngày `04/12` giữ nguyên **`$0,1437 USD`**).
7. Bẫy của phiên (phải nhớ khi thi công Phương án B & đợt vá tới):
   - Khi viết lưu bền SQLite cho `ConversationStore` (`conversations.py:129`), `expires_at` dùng `time.monotonic()` nên **bắt buộc quy đổi sang giờ thực Unix khi ghi đĩa** và dùng JSON thuần cho các trường/khoá `tuple` (`slide_cache`), chỉ kích hoạt khi có `HUE_STATE_DB_PATH` và giữ cục bộ `/srv/hue/state/` quyền `0700` (không bao giờ đẩy lên S3/CloudWatch).
   - Regex `instance_type` tại `deploy/03_mang_va_may_chu/terraform/variables.tf:39` (`^[a-z0-9]+\.[a-z0-9]+$`) hiện chặn dấu `-` của họ máy `c7i-flex.large` / `m7i-flex.large` trên AWS Free Plan; máy WSL hiện chưa cài `session-manager-plugin`.
   - Câu lưu trú kèm ngân sách (`500k–1tr`) còn rơi từ chối kho + `tra_web` `17,4s` dù giữ 5 thẻ `luu_tru`; chạy `pytest` không truyền `--env-file .env` sẽ báo thiếu `OPENAI_API_KEY` ở 5 bài test.
