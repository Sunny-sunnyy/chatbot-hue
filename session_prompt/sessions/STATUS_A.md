# STATUS_A — KẾT PHIÊN SẠCH `11/12/2026` (`10:51`, XÁC NHẬN DEPLOY AWS SẴN SÀNG & CÀI XONG SSM PLUGIN)

1. Đang dở:
   - Không có việc dở; kết phiên sạch chờ Hiếu tạo tài khoản IAM `hue-rag-deploy` và cấu hình AWS CLI theo Guide 0 rồi mở phiên Deploy AWS.
2. Đã hoàn thành sáng `11/12/2026` (`$0,00 USD` chi phí API):
   - **Đối chiếu toàn bộ `deploy/` (từ mốc `435ded62`) với `main @ 8cbb8aa7`:** xác nhận `pyproject.toml`, `uv.lock`, `frontend/package.json`, `.env.example`, kho `269` bài và route API không đổi; `backend/config/settings.yaml` chỉ đổi `ho_so_chu_de: false` (tương thích `dong_goi.sh` & `thu_o_may.sh`); chạy khô `dung_ngu_canh.py --ref HEAD --chi-kiem` khớp `9/9` file bảng riêng tư + `2` file bản ghi dựng (`0` thiếu); Terraform 3 tầng `01`/`03`/`04` + `compose.yml` + `user_data.sh.tftpl` đã đủ Phương án B (`c7i-flex`/`m7i-flex`, `auto_stop 23:30` + `auto_start 07:00`, `SQLite WAL`, sao lưu `feedback_events.jsonl` lên S3).
   - **Kiểm tra bộ công cụ WSL & cài hoàn tất `session-manager-plugin 1.2.896.0`:** xác nhận sẵn có `uv 0.12.5`, `terraform 1.17.2`, `aws-cli 2.36.25`, `docker 29.7.2`, `docker compose v5.4.0`; cài xong công cụ duy nhất còn thiếu là `session-manager-plugin 1.2.896.0`.
   - **Ghi nhận 3 lưu ý trước khi chạy Guide 1–4:** (a) nạp thêm `/hue-rag/prod/SERPER_API_KEY` + đặt `HUE_TRA_WEB=true` ở Guide 4 nếu muốn bật tra web ngầm & lưu trú ngân sách giống local; (b) 2 file tóm tắt `deploy/README.md` và `deploy/HUONG_DAN_AGENT_DEPLOY.md` còn vài dòng chữ cũ từ `02/12` (không ảnh hưởng lệnh chạy, có thể dọn gọn đầu phiên deploy); (c) tách profile `hue-rag-deploy` không đụng profile `default`/`r2` cũ.
   - **Đọc `STATUS_B.md`:** ghi nhận B đã hoàn tất Báo cáo ĐATN Tiếng Việt v2.5 tối `10/12` (`102` trang, `36` bảng APA 7th, `36` hình, bộ thực nghiệm v3 `N_ret=100`/`N_qa=80`, đang chờ Hiếu duyệt trước khi dịch Tiếng Anh & làm Slide).
3. Việc kế tiếp + "xong khi":
   - Khi Hiếu tạo xong IAM `hue-rag-deploy` và chạy `aws configure --profile hue-rag-deploy` → mở phiên mới kiểm tra PASS/FAIL Guide 0 Mục 5 (`sts get-caller-identity`, chặn `iam list-users`, chặn vùng ngoài `ap-southeast-1`) rồi đi từng cổng Guide 1 → 4 (luôn STOP & ASK trước mọi `terraform apply` / đẩy ECR–S3 / thao tác tính phí).
   - Tùy chọn khác: dọn vài dòng cũ trong `deploy/README.md` & `deploy/HUONG_DAN_AGENT_DEPLOY.md`, chấm tay `Judge–Human` $\kappa$, tích hợp `4` ảnh nhóm sạch, dọn 2 nợ nhỏ (`parser.py:428`, `freeform_planning.py:118`), hoặc kiểm chéo bản v2.5 của B nếu Hiếu yêu cầu.
4. Ai chờ mình ↔ mình chờ ai:
   - A chờ Hiếu tạo xong IAM `hue-rag-deploy` (và/hoặc duyệt bản Việt v2.5 bên Session B).
5. Câu treo:
   - Tài khoản AWS của Hiếu đang ở `Free plan` (`c7i-flex.large`/`m7i-flex.large`) hay `Paid plan` (`t3a.medium`); có bật `HUE_TRA_WEB=true` (nạp `SERPER_API_KEY`) trên AWS không; `4` ảnh nhóm sạch; chấm tay `20` ca.
6. Thứ đang chạy / rác (`10:51 11/12/2026`):
   - `git worktree list`: `/home/minhhieu/hue_rag  8cbb8aa7 [main]` (`0` worktree phụ).
   - `ls -d /tmp/hr_*`: `NO_TMP_HR`.
   - `ss -ltn | grep -E ':80[0-9][0-9]|:6335'`: `NO_PORTS`.
   - Worker `/swarm` đang chạy: `0`; `session-manager-plugin`: `1.2.896.0`.
7. Bẫy của phiên:
   - Terminal Hiếu tự ngắt dòng khi copy lệnh URL dài ⇒ đưa lệnh ngắn `< 75` ký tự hoặc agent tải sẵn vào `/tmp`.
   - Giữ nguyên `session_prompt/sessions/STATUS_B.md` không chạm hay stage.
   - Giữ `HIEN_TRANG.md <= 13.800 B` và `MEMORY.md < 12 KB`.
