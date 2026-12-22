# `deploy/` — Cổng tra nhanh triển khai `hue_rag` lên AWS (`01 → 05`)

- **Cập nhật:** `22/12/2026`
- **Trạng thái:** bộ tài liệu & hạ tầng chuẩn hoá `01 → 05` cho `hue_rag` (model `gpt-6-luna` qua OpenAI, `269` bài kho / `9.540` điểm Qdrant, `76` tính năng mở / `9` tắt, mặc định khoá mật khẩu chung tại `/srv/hue/config/auth.caddy` kèm hướng dẫn mở tự do ~1 phút sát ngày demo). **Nhóm agent chưa tạo tài nguyên AWS nào thật**; bạn tự chạy từng bước theo hướng dẫn dưới đây (hoặc phối hợp cùng AI coding agent theo sổ tay phân vai).
- **Dành cho phiên deploy cùng AI Agent (Gemini 4 Hydrogen (High), Claude Code, Codex…):** đọc thêm [`HUONG_DAN_AGENT_DEPLOY.md`](./HUONG_DAN_AGENT_DEPLOY.md) để tách rõ bước bạn tự làm (tạo khoá, SSM, mật khẩu cửa vào), bước agent chạy qua WSL / `aws ssm send-command`, và các cổng bắt buộc hỏi duyệt trước khi phát sinh chi phí hoặc huỷ tài nguyên.

---

## 1. Kiến trúc tóm tắt & Dự toán ngân sách

- **Mô hình vận hành:** 1 máy chủ **EC2 `m7i-flex.large`** (`2 vCPU, 8 GiB RAM`, `4 GB` swap, `50 GB` đĩa EBS `gp3` — Pha 1 mặc định; nâng lên **`m7i-flex.xlarge`** `4 vCPU, 16 GiB RAM` ở Pha 2 bảo vệ 24/7) tại vùng Singapore **`ap-southeast-1`**, chạy 3 container Docker (`qdrant` + `app` + `caddy` tự cấp HTTPS / HTTP/3 QUIC + `zstd`/`gzip` loại trừ luồng SSE, `keepalive 60s` ↔ Uvicorn `--timeout-keep-alive 75`, và cửa vào mặc định bật mật khẩu chung bảo vệ toàn bộ trang web lưu ở `/srv/hue/config/auth.caddy`).
- **Kho ảnh & Bí mật:** dùng **Amazon ECR Private** để đẩy/lùi bản ảnh nhanh và **SSM Parameter Store (`SecureString` cấp Standard, `$0`)** để máy EC2 kéo khoá OpenAI (và các khoá tuỳ chọn) xuống `/srv/hue/hue.khoa.env` khi bạn chạy `keo_bi_mat_ssm.sh` ở Guide 4 (tối đa `6` tham số SSM: `3` cơ bản + `3` tuỳ chọn failover A5; lúc khởi tạo máy ở Guide 3 chỉ tạo `/srv/hue/may.env` và thư mục `/srv/hue/config`, `/srv/hue/state`, không tự kéo bí mật khi boot và không lưu bí mật trong ảnh, git hay `terraform.tfstate`).
- **Giám sát & An toàn chi phí:** **CloudWatch Logs** (`/hue-rag/prod/application`, lưu `14` ngày), **CloudWatch Agent** (CPU, RAM, Swap, Disk `/`), **9 Metric Filters** (kiểm trước bằng `aws logs test-metric-filter`), **5 Alarms** nối **SNS email**, **Dashboard `hue-rag-overview`** (kèm widget `EC2 CPU & RAM Peak (%, 5 phút — m7i-flex)`), **AWS Budgets** (`50 USD/tháng`), và lịch tự dừng/bật ban đêm `23:30–07:00 VN` qua EventBridge Scheduler (`auto_stop_enabled = true`, `auto_start_enabled = true` mặc định ở Pha 1; trên `Paid plan` có thể đặt `auto_start_enabled = false` để tiết kiệm còn `~$43–$45` thay vì `~$74–$76` qua T12+T1; đặt cả hai `false` khi chạy 24/7 ở Pha 2).
- **Dự toán ngân sách:** trong gói trả phí **`Paid plan`** có **`$100 USD` tín dụng AWS**, vận hành 2 pha (`m7i-flex.large` `$0,1197/h` bật `07:00–23:30 VN` ở Pha 1, nâng tạm lên `m7i-flex.xlarge` `16 GiB` `$0,2394/h` 24/7 tuần bảo vệ ở Pha 2; xem `03_mang_va_may_chu/terraform/terraform.tfvars.example`). Phân tích chi tiết và bảng so sánh công nghệ (EC2 vs Fargate/App Runner/Lambda, Qdrant EBS vs S3 Vectors/Aurora `pgvector`, ECR vs S3 tar.gz, CloudWatch vs Grafana/Langfuse/Phoenix) xem tại:
  - [`00_KIEN_TRUC_VA_CHON_CONG_NGHE.md`](./00_KIEN_TRUC_VA_CHON_CONG_NGHE.md)

---

## 2. Thứ tự thực hiện (`01 → 05`)

Mỗi tầng Terraform (`01`, `03`, `04`) giữ **1 file `terraform.tfstate` riêng** và khoá chặt đúng tài khoản qua `allowed_account_ids = [var.aws_account_id]` — tuyệt đối không dùng `-target`, không dùng workspace, không dùng `-auto-approve`:

| Khối / Bước | Hướng dẫn | Làm xong có gì | Chi phí AWS |
|---|---|---|---|
| **00 (Đọc trước)** | [`00_KIEN_TRUC_VA_CHON_CONG_NGHE.md`](./00_KIEN_TRUC_VA_CHON_CONG_NGHE.md) | Hiểu DevOps/MLOps/LLMOps/AIOps bằng lời thường, lý do chọn/loại từng khâu, dự toán `$100` | `$0` |
| **01 · Nền tảng** | [`01_nen_tang_va_bi_mat/guide/0_chuan_bi_tai_khoan_iam.md`](./01_nen_tang_va_bi_mat/guide/0_chuan_bi_tai_khoan_iam.md) | Xác nhận gói `Paid plan` + hạn tín dụng `$100`, bật MFA root, tách quyền bootstrap / vận hành IAM, cài công cụ WSL, tạo OpenAI key có **trần cứng** | `$0` |
| **01 · Bí mật** | [`01_nen_tang_va_bi_mat/guide/1_tao_nen_tang_va_bi_mat.md`](./01_nen_tang_va_bi_mat/guide/1_tao_nen_tang_va_bi_mat.md) | Dựng S3 snapshot, ECR Private, SNS email (bấm xác nhận + kiểm ARN thật), Budgets, IAM Role EC2 & Scheduler (20 tài nguyên) + nạp tối đa 6 bí mật SSM (3 cơ bản + 3 tuỳ chọn A5) không lộ argv | `~$0` (chỉ phí lưu trữ nhỏ khi đẩy gói) |
| **02 · Đóng gói** | [`02_dong_goi_va_day_len/guide/2_dong_goi_va_day_len.md`](./02_dong_goi_va_day_len/guide/2_dong_goi_va_day_len.md) | Build ảnh `linux/amd64` từ 1 commit, test trọn gói local (`thu_o_may.sh`), đóng gói sạch có manifest, đẩy ảnh lên ECR (kiểm quét qua `describe-image-scan-findings`) & gói lên S3 (hỗ trợ resume `--chi-s3`) | Vài xu lưu trữ + vài xu OpenAI test |
| **03 · Máy chủ** | [`03_mang_va_may_chu/guide/3_dung_may_chu_va_mang.md`](./03_mang_va_may_chu/guide/3_dung_may_chu_va_mang.md) | VPC, SG (mở TCP 80/443 & UDP 443; cấm cổng 22), Elastic IP, EC2 `m7i-flex.large` (`14` tài nguyên mặc định; `Paid plan` gợi ý `auto_start_enabled = false` còn `~$43–$45`), kiểm đủ thứ tự `EC2 running → SSM Online → cloud-init done → marker` | **BẮT ĐẦU TÍNH TIỀN** (Pha 1 `~$0,1197/h` + EBS `50 GB` + EIP) |
| **03 · Bật App** | [`03_mang_va_may_chu/guide/4_keo_goi_va_bat_he_thong.md`](./03_mang_va_may_chu/guide/4_keo_goi_va_bat_he_thong.md) | Stage gói theo SHA, kéo bí mật SSM, tạo mật khẩu cửa vào `/srv/hue/config/auth.caddy` (fail-closed), pull ảnh ECR, nạp 9.540 điểm Qdrant, bật Compose, đạt **`7/7 OK` `ops.preflight`** (`--base-url http://127.0.0.1:8000`) & kiểm 401/200/HTTP3/SSE + `#/theo-doi` | Đang tính giờ máy |
| **04 · Giám sát** | [`04_giam_sat_va_quan_sat/guide/5_bat_giam_sat_va_kiem_tra.md`](./04_giam_sat_va_quan_sat/guide/5_bat_giam_sat_va_kiem_tra.md) | Cổng kiểm `aws logs test-metric-filter` (9 filter), bật CW Agent, 5 Alarms, Dashboard `hue-rag-overview` (có widget `EC2 CPU & RAM Peak (%, 5 phút — m7i-flex)`), 5 truy vấn Logs Insights, đếm `13` series & kiểm datapoint/email thật (`17` tài nguyên) | Theo Free Tier / vài xu (`~$0,90–$2/tháng` nếu vượt `10` series) |
| **05 · Vận hành** | [`05_van_hanh_va_pha_sach/guide/6_van_hanh_va_nang_cap.md`](./05_van_hanh_va_pha_sach/guide/6_van_hanh_va_nang_cap.md) | Dừng/bật máy, đổi `m7i-flex.large` ↔ `m7i-flex.xlarge`, stage & nâng cấp/lùi bản giữ nguyên `/srv/hue/config/auth.caddy`, tắt/bật mật khẩu cửa vào ~1 phút sát ngày demo (an toàn chạy lặp lại) | Dừng tạm: còn phí EBS `50 GB` + EIP |
| **05 · Phá sạch** | [`05_van_hanh_va_pha_sach/guide/7_pha_sach_ha_tang.md`](./05_van_hanh_va_pha_sach/guide/7_pha_sach_ha_tang.md) | `disable --now` CW Agent trước khi phá `04`, rồi **phá NGƯỢC BẮT BUỘC `04 → 03 → rỗng S3 & ECR → 01`** (`terraform -chdir=...`) + xoá SSM/IAM/OpenAI + `kiem_tra_sach_tai_nguyen.sh` (`EXPECTED_ACCOUNT_ID`) + soát Billing | Về **`$0`** |

---

## 3. Quy tắc sống còn khi thao tác (đọc nhanh trước khi gõ lệnh)

1. **Đúng hồ sơ, đúng tài khoản & đúng vùng AWS CLI ở mọi cửa sổ lệnh:** luôn `export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1` và kiểm tra `aws sts get-caller-identity` khớp đúng mã 12 chữ số `aws_account_id` và `user/hue-rag-deploy` trước khi chạy `terraform` hay `aws`.
2. **Không đưa bí mật vào Git, Docker image hay Terraform state:**
   - Khoá `OPENAI_API_KEY`, `SERPER_API_KEY`, `HUE_KHOA_THEO_DOI` đi qua **SSM Parameter Store (`SecureString`)** xuống `/srv/hue/hue.khoa.env` (`chmod 600`).
   - Mật khẩu cửa vào trang web lưu dạng băm bcrypt trong `/srv/hue/config/auth.caddy` (`chmod 600`) trên máy EC2, tách hoàn toàn khỏi thư mục gói phiên bản và không nằm trong Git hay ảnh Docker.
   - `terraform.tfvars` và `terraform.tfstate` nằm ở máy cá nhân và bị `.gitignore` chặn; không bao giờ chạy `docker compose config` rồi dán ra ngoài (lệnh đó in nguyên biến môi trường bí mật).
3. **Thứ tự phá ngược là BẮT BUỘC (`04 → 03 → rỗng S3 & ECR → 01`):** tầng `04` trỏ tới `instance_id` của `03` và `alert_topic_arn` của `01`; tầng `03` gắn IAM Instance Profile của `01`. Phá `01` trước sẽ làm máy `03` mất quyền vào SSM Session Manager trong khi vẫn đang chạy tính tiền.
4. **Vì sao không dùng CI/CD tự động:** ảnh Docker của `hue_rag` đóng gói kèm `11` file bảng dữ liệu riêng tư từ `data/` (`/app/DANH_SACH.txt`), trong khi repo GitHub là công khai nên không thể dựng ảnh trên GitHub Actions public runner. Nếu sau này muốn tự động hoá CI/CD, hướng chuẩn là **GitHub OIDC → đẩy ảnh lên ECR Private → gửi lệnh cập nhật qua SSM Run Command** sau khi tách `11` file dữ liệu riêng ra S3.
5. **Trạng thái RAM, SQLite WAL & Khởi động lại:** khi bật `HUE_STATE_DB_PATH` (`/app/state/hue_state.sqlite3` gắn từ `/srv/hue/state` quyền `0700`, `10001:10001`), lịch sử `trace_logs` của Live Trace X-Ray và trạng thái bền vững được ghi xuyên thấu xuống SQLite WAL. Tuy nhiên kết nối SSE đang chảy và bộ đếm lượt rate-limit vẫn nằm trong RAM của đúng 1 tiến trình FastAPI (`--workers = 1`). Không cập nhật hay restart container `app` giữa lúc giảng viên đang chấm.
