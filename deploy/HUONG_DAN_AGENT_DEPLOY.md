# `HUONG_DAN_AGENT_DEPLOY.md` — Sổ tay cho AI Coding Agent cùng Chủ dự án deploy `hue_rag` lên AWS (`01 → 05`)

- **Cập nhật:** `22/12/2026`
- **Mục tiêu:** giúp một phiên AI coding agent (ví dụ **Gemini 4 Hydrogen (High)**, Claude Code, Codex…) đọc vào là nắm ngay **phần nào agent tự chạy được**, **phần nào chủ dự án tự làm**, và **ở đâu bắt buộc dừng xin duyệt** — giữ đúng luật an toàn của `AGENTS.md`, không lộ bí mật, không tự mở tài nguyên tính tiền hoặc phá nhầm hạ tầng.
- **Đọc cùng:** [`README.md`](./README.md) (tổng quan) · [`00_KIEN_TRUC_VA_CHON_CONG_NGHE.md`](./00_KIEN_TRUC_VA_CHON_CONG_NGHE.md) (kiến trúc & dự toán) · các Guide `0 → 7` trong từng thư mục `01` → `05`.

---

## 1. Luật cứng cho Agent khi chạm `deploy/`

1. **STOP & ASK trước mọi tác động AWS thật (`AGENTS.md`):**
   - Mọi lệnh tạo, sửa, bật, tắt, đẩy ảnh lên kho công ty/cá nhân hoặc huỷ hạ tầng (`terraform apply`, `day_ecr.sh` / đẩy S3, thay loại máy EC2, `terraform destroy`, xoá S3/ECR/SSM) **đều phải trình rõ tóm tắt + chi phí phát sinh (nếu có) và chờ chủ dự án đồng ý** trước khi chạy.
   - Phần **chỉ đọc / chuẩn bị / kiểm tra** (`aws sts get-caller-identity`, `terraform fmt/init/validate/plan`, `aws logs test-metric-filter`, `dung_ngu_canh.py --chi-kiem`, `thu_o_may.sh`, `ops.preflight`) agent có thể chạy trước để chuẩn bị sẵn số liệu báo chủ dự án.
2. **Không bao giờ đọc, in, chụp màn hình hay truyền bí mật qua argv:**
   - Cấm `cat`, `read_file`, `grep`, `echo` vào: `.env`, `~/hue_khoa_thu.env`, `/srv/hue/hue.khoa.env`, `/srv/hue/config/auth.caddy`, `terraform.tfvars`, `terraform.tfstate`.
   - Tuyệt đối **không** chạy `docker compose config` (lệnh này bung nguyên giá trị biến môi trường bí mật).
   - Khi cần kiểm tra trang đang bật Basic Auth (`auth.caddy`), agent chỉ kiểm phần **không cần mật khẩu** (`401` khi chưa đăng nhập, `/docs` trả `404`, hoặc `ops.preflight` nội bộ trên EC2); lượt `curl -u "$AUTH_USER"` kiểm `200`/HTTPS/SSE hoặc test trình duyệt dùng mật khẩu để **chủ dự án tự chạy** trên terminal riêng để mật khẩu không lọt vào lịch sử hội thoại của agent.
3. **Đúng tài khoản & vùng AWS ở mọi lệnh:**
   ```bash
   export AWS_PROFILE=hue-rag-deploy
   export AWS_REGION=ap-southeast-1
   export AWS_DEFAULT_REGION=ap-southeast-1
   aws sts get-caller-identity
   ```
   Khớp đúng `account_id` 12 chữ số và ARN `user/hue-rag-deploy` mới đi tiếp. Mỗi tầng Terraform (`01`, `03`, `04`) giữ **1 state riêng** và có `allowed_account_ids = [var.aws_account_id]` — **cấm** `-auto-approve`, `-target`, `terraform workspace`, `--no-verify`, `--force`.
4. **Hạn mức RAM máy WSL (15 GB):**
   - Trước khi build ảnh (`dung_anh.sh`), bật cụm 3 container thử (`thu_o_may.sh len`), hoặc chạy bộ test nặng: kiểm tra `free -m | awk '/^Mem:/{print $7}'` `>= 4000`, chỉ chạy **một việc nặng một lúc**, và tuyệt đối không đụng container/tiến trình của dự án khác. Nếu `thu_o_may.sh len` dùng xong thì chạy ngay `thu_o_may.sh don`.
5. **Thao tác từ xa lên EC2 KHÔNG dùng phiên shell tương tác (`ssm start-session`):**
   - `aws ssm start-session` là shell tương tác dễ kẹt/treo ở công cụ chạy lệnh của agent.
   - Mọi bước **không tương tác** trên EC2 (tải gói từ S3 + `sha256sum -c`, chạy `keo_bi_mat_ssm.sh`, `docker pull` + `docker compose up -d --wait`, `nap_chi_muc.sh`, `ops.preflight`, bật/tắt CW Agent) agent dùng **`aws ssm send-command` + `aws ssm get-command-invocation`** (xem mẫu ở Mục 3).
   - Bước nhập tay mật khẩu qua terminal ẩn (`caddy hash-password` tạo `/srv/hue/config/auth.caddy`) bàn giao **chủ dự án tự mở `aws ssm start-session`** gõ trực tiếp.
6. **Thứ tự phá ngược là BẮT BUỘC (`04 → 03 → rỗng S3 & ECR → 01`):**
   - Trước khi phá `04`, bắt buộc chạy `sudo systemctl disable --now amazon-cloudwatch-agent` trên EC2.
   - Không bao giờ phá `01` khi `03` hoặc `04` còn sống.

---

## 2. Bảng phân vai chi tiết từng Guide (`0 → 7`)

> Mẹo: khi dẫn đường cho chủ dự án làm phần của họ, đưa đúng 1 bước rõ ràng (vào đâu, bấm gì, gõ gì), chờ chủ dự án báo xong rồi agent chạy bước kiểm chứng phía dưới.

| Khâu / Tài liệu | Chủ dự án tự làm | Agent thực hiện được | Cổng STOP & ASK bắt buộc |
|---|---|---|---|
| **Guide 0** · Tài khoản, IAM & khoá ([`0_chuan_bi_tai_khoan_iam.md`](./01_nen_tang_va_bi_mat/guide/0_chuan_bi_tai_khoan_iam.md)) | Đăng nhập Root (bật MFA); tạo 2 IAM policy từ `01_nen_tang_va_bi_mat/iam/*.json`, group `HueRagDeploy`, user `hue-rag-deploy` + Access Key; chạy `aws configure --profile hue-rag-deploy` tự dán Secret Key; tạo `OPENAI_API_KEY` riêng có trần cứng (`Enforce a hard limit`); đăng xuất Root. | Kiểm tra bộ công cụ WSL (`aws`, `terraform`, `docker`, `uv`, `git`, `python3`), xác nhận `AWS_PROFILE`/`AWS_REGION`, chạy 4 lệnh PASS/FAIL mục 5 (kiểm `AccessDenied` ở dịch vụ cấm & vùng ngoài `ap-southeast-1`, cho phép `ec2 describe-instances` ở Singapore). | Chưa tốn tiền AWS (`$0`). Hỏi xác nhận 12 chữ số `aws_account_id` để điền bước sau (lưu ngoài git). |
| **Guide 1** · Tầng nền `01` & SSM ([`1_tao_nen_tang_va_bi_mat.md`](./01_nen_tang_va_bi_mat/guide/1_tao_nen_tang_va_bi_mat.md)) | Điền `alert_email` nếu muốn giữ riêng; bấm link **Confirm subscription** trong email SNS; tự chạy lệnh nạp tối đa 6 tham số bí mật `SecureString` vào SSM (`/hue-rag/prod/OPENAI_API_KEY` bắt buộc; `SERPER_API_KEY`, `HUE_KHOA_THEO_DOI` và bộ A5 `OPENROUTER_API_KEY`, `HUE_FALLBACK_MODEL=qwen/qwen4-35b-a3b`, `HUE_CB_ENABLED` tuỳ chọn). | Tạo `01_nen_tang_va_bi_mat/terraform/terraform.tfvars` từ `.example` (chỉ biến phi-bí-mật), chạy `terraform fmt`, `init`, `validate`, `plan`; sau khi `apply` xong, xuất 4 output (`artifact_bucket_name`, `ecr_repository_url`, `instance_profile_name`, `alert_topic_arn`) vào file trạng thái ngoài git (`~/hue_deploy_state.env`); chạy 6 kiểm PASS/FAIL (bao gồm xác nhận ARN SNS không còn `PendingConfirmation` và check metadata các tham số SSM `--no-with-decryption`). | Dừng trước `terraform apply` tầng `01` (tạo 20 tài nguyên: S3, ECR, SNS, Budgets `$50`, IAM Role EC2 & Scheduler). |
| **Guide 2** · Build, test local & đẩy ([`2_dong_goi_va_day_len.md`](./02_dong_goi_va_day_len/guide/2_dong_goi_va_day_len.md)) | Tự tạo `~/hue_khoa_thu.env` (`chmod 600`, chứa 1 dòng `OPENAI_API_KEY=...`) cho lượt test local; chạy 2 lệnh `curl` có phí (lập lịch & hỏi streaming) mà `thu_o_may.sh kiem` in ra (hoặc đồng ý cho agent chạy 2 lệnh kiểm ngắn); kiểm và giữ `~/hue_khoa_thu.env` đã được xoá. | Chạy `dung_ngu_canh.py --ref origin/main --du-lieu /home/minhhieu/hue_rag/data --chi-kiem`; chạy `dung_anh.sh origin/main` (kiểm `free -m >= 4000`, build `linux/amd64`, kiểm 11 file, smoke không mạng); chạy `thu_o_may.sh len` + `kiem` (cổng `8880`, không đụng hệ thống khác) + `don` và xoá `~/hue_khoa_thu.env`; chạy `dong_goi.sh "$SHA" openai --mode ecr`; sau khi đẩy ECR+S3, kiểm `sha256sum -c`, `aws ecr describe-image-scan-findings`, và kiểm đủ file trên `s3://$THUNG/$SHA/`. | Dừng hỏi trước `day_ecr.sh "$SHA" "$ECR_URL" "$THUNG"` (đẩy image + gói lên ECR/S3 thật) và trước mọi lượt test có gọi OpenAI API. |
| **Guide 3** · Mạng & EC2 `03` ([`3_dung_may_chu_va_mang.md`](./03_mang_va_may_chu/guide/3_dung_may_chu_va_mang.md)) | Duyệt chi phí trước khi dựng EC2 (không cần gắn lại `HueRagBootstrapIAMAccess` khi dùng lịch `auto_stop_enabled` / `auto_start_enabled` vì `hue-rag-scheduler-role` đã tạo sẵn ở tầng `01`). | Điền `03_mang_va_may_chu/terraform/terraform.tfvars` từ output tầng `01` (Pha 1 `m7i-flex.large`; trên `Paid plan` gợi ý đặt `auto_start_enabled = false` để tiết kiệm còn `~$43–$45`), chạy `fmt/init/validate/plan`; sau `apply`, poll tuần tự `EC2 running (2/2)` → `SSM Online` → `cloud-init status: done` → marker `/var/log/hue-may-chu-san-sang` (qua `aws ssm send-command`); kiểm SG khoá port `22`, chỉ mở `80/443 TCP` + `443 UDP`; lưu `instance_id`, `elastic_ip`, `sslip_domain` vào `~/hue_deploy_state.env`. | **CỔNG QUAN TRỌNG — BẮT ĐẦU TÍNH TIỀN** (`~$0,1197/h` `m7i-flex.large` + EBS 50 GB + EIP): bắt buộc dừng xin duyệt trước `terraform apply` tầng `03`. |
| **Guide 4** · Bật App trên EC2 ([`4_keo_goi_va_bat_he_thong.md`](./03_mang_va_may_chu/guide/4_keo_goi_va_bat_he_thong.md)) | Mở `aws ssm start-session` tự tạo `/srv/hue/config/auth.caddy` (`caddy hash-password`, nhập mật khẩu 2 lần không hiện chữ); sau khi App bật, tự kiểm `curl -u "$AUTH_USER"` (hoặc mở trình duyệt) thử `200`, HTTPS, HTTP/3, SSE stream, 1 câu hỏi thật & `#/theo-doi` (nhập `HUE_KHOA_THEO_DOI`). | Dùng `aws ssm send-command` lần lượt: stage gói S3 theo `$SHA` + `sha256sum -c`, chạy `keo_bi_mat_ssm.sh`, `docker pull` ảnh từ ECR, tạo `/srv/hue/hue.env` (tuyệt đối KHÔNG đặt `HUE_THEO_DOI_KHONG_KHOA_LOCAL`), kiểm `provider: openai` + 11 file riêng tư trong ảnh, chạy `nap_chi_muc.sh` (khớp `9.540` điểm), tạo `/srv/hue/logs` (`10001:10001`) + kiểm `/srv/hue/state` (`0700`, `10001:10001`) + `docker compose up -d --wait`, chạy `ops.preflight --profile aws --strict-demo --json` (`7/7 OK`); từ WSL kiểm phần không cần auth (`401` khi chưa đăng nhập, `/docs` `404`, cổng `8000` không lộ, body `>12 MB` `413`). | Hỏi trước khi kéo/bật Compose lần đầu; hỏi nếu chạy `ops.preflight --live` (có 1 lượt gọi OpenAI vài xu). Nếu `auth.caddy` chưa có, Caddy đang cấu hình fail-closed — **không** tự tạo mật khẩu hộ chủ dự án. |
| **Guide 5** · Giám sát `04` ([`5_bat_giam_sat_va_kiem_tra.md`](./04_giam_sat_va_quan_sat/guide/5_bat_giam_sat_va_kiem_tra.md)) | Kiểm tra hộp thư SNS nhận cảnh báo thật ở Bước 7; chốt các ngưỡng alert nếu muốn chỉnh. | Điền `04_giam_sat_va_quan_sat/terraform/terraform.tfvars` từ `instance_id` + `alert_topic_arn`; **bắt buộc** chạy cổng `aws logs test-metric-filter` trên cả **9 Metric Filters** trước `plan`; chạy `plan`; sau `apply`, dùng `aws ssm send-command` kích hoạt CloudWatch Agent; kiểm Log Group/Stream, đủ **9 filters + 5 alarms**, Dashboard `hue-rag-overview`, đếm custom metric series (`9 + 4 = 13`, có thể vượt 10 series Free Tier), thử trigger cảnh báo SNS test (`set-alarm-state`). | Dừng trước `terraform apply` tầng `04` (**17 tài nguyên**: CW Log Group, CW Agent SSM param, **9 Metric Filters**, 5 Alarms, Dashboard). |
| **Guide 6** · Vận hành & nâng/lùi ([`6_van_hanh_va_nang_cap.md`](./05_van_hanh_va_pha_sach/guide/6_van_hanh_va_nang_cap.md)) | Duyệt thời điểm bảo trì (vì kết nối SSE đang chảy và bộ đếm lượt nằm trong RAM 1 tiến trình FastAPI); trực tiếp thao tác khi gỡ/bật tạm `/srv/hue/config/auth.caddy` sát giờ demo; tự bấm nút khẩn cấp thu hồi OpenAI key nếu nghi sự cố. | Tra trạng thái máy, đọc `EC2 CPU & RAM Peak (%, 5 phút — m7i-flex)` / RAM / Logs Insights, dựng bản mới (Guide 2), stage & rollout nâng cấp hoặc rollback an toàn khi được duyệt; bật/tắt `auto_stop_enabled` / `auto_start_enabled` qua Terraform tầng `03` (không cần gắn IAM tạm). | Mọi thay đổi máy đang chạy (`stop`/`start`/`m7i-flex.xlarge`/restart container/gỡ `auth.caddy`/nâng cấp SHA) **đều phải STOP & ASK**. |
| **Guide 7** · Phá sạch `05` ([`7_pha_sach_ha_tang.md`](./05_van_hanh_va_pha_sach/guide/7_pha_sach_ha_tang.md)) | Duyệt rõ từng bước huỷ; thu hồi/xoá `OPENAI_API_KEY` (và `OPENROUTER_API_KEY` nếu đã bật A5), IAM access key/user/group/policy và đối chiếu AWS Billing sau 24 giờ. | Kiểm chắc giữ thứ tự **NGƯỢC BẮT BUỘC**: dùng `aws ssm send-command` chạy `sudo systemctl disable --now amazon-cloudwatch-agent` trước khi phá `04` → `terraform -chdir=... destroy` tầng `04` (`17`) → tầng `03` (`12`/`14`) → làm rỗng S3 (kể cả version/multipart) & xoá toàn bộ ảnh ECR → tầng `01` (`20`) → xoá tối đa 6 tham số SSM (`3` cơ bản + `3` tuỳ chọn A5) → chạy `05_van_hanh_va_pha_sach/scripts/kiem_tra_sach_tai_nguyen.sh` (`exit 0`, đặt `EXPECTED_ACCOUNT_ID`). | **STOP & ASK trước TỪNG TẦNG** (`04`, `03`, rỗng S3/ECR, `01`, SSM) — lệnh phá không lùi được. |

---

## 3. Mẫu lệnh `aws ssm send-command` an toàn cho Agent

Thay vì mở shell tương tác `aws ssm start-session`, agent gửi gói lệnh qua AWS-RunShellScript rồi chờ kết quả bằng `get-command-invocation`:

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1

# Ví dụ: kiểm tra marker bootstrap + số container đang chạy (chỉ đọc, 0 bí mật)
CMD_ID=$(aws ssm send-command \
  --instance-ids "$INSTANCE_ID" \
  --document-name "AWS-RunShellScript" \
  --comment "hue-rag check status" \
  --parameters 'commands=["ls -l /var/log/hue-may-chu-san-sang","cd /srv/hue && docker compose --env-file hue.env -f compose.yml ps"]' \
  --query 'Command.CommandId' --output text)

aws ssm wait command-executed --command-id "$CMD_ID" --instance-id "$INSTANCE_ID"
aws ssm get-command-invocation \
  --command-id "$CMD_ID" \
  --instance-id "$INSTANCE_ID" \
  --query '[Status,StandardOutputContent,StandardErrorContent]' --output text
```

**Quy tắc khi dùng `aws ssm send-command`:**
- Không bao giờ in ra `StandardOutputContent` nội dung của `/srv/hue/hue.khoa.env`, `/srv/hue/config/auth.caddy`, hoặc bất kỳ tham số SSM `--with-decryption` nào (`StandardOutputContent` bị lưu lịch sử trên AWS SSM và màn hình agent).
- Với `keo_bi_mat_ssm.sh`, dùng tham số mặc định ghi thẳng ra `/srv/hue/hue.khoa.env` (`chmod 600`), chỉ kiểm tra `stat -c '%a %U:%G' /srv/hue/hue.khoa.env`.
- Luôn tải `sha256sum` vào subshell `( set -euo pipefail; ... )` ở `/srv/hue/stage/$SHA` trước khi chép sang `/srv/hue/` như Guide 4 & Guide 6 quy định.

---

## 4. File trạng thái phi-bí-mật ngoài Git (`~/hue_deploy_state.env`)

Để các phiên agent nối tiếp nhau không phải đoán lại `bucket`, `ecr`, `instance_id` hay `SHA`, lưu duy nhất các giá trị **không phải bí mật** ở ngoài repo, ví dụ `~/hue_deploy_state.env`:

```env
# CHỈ CHỨA ĐỊNH DANH HẠ TẦNG (PHI-BÍ-MẬT) — KHÔNG GHI KEY / MẬT KHẨU / .env
AWS_PROFILE=hue-rag-deploy
AWS_REGION=ap-southeast-1
HUE_PROJECT_NAME=hue-rag
HUE_SSM_PREFIX=/hue-rag/prod
EXPECTED_ACCOUNT_ID=
HUE_SHA=
HUE_THUNG=
HUE_ECR_REPO=
INSTANCE_PROFILE_NAME=
ALERT_TOPIC_ARN=
INSTANCE_ID=
ELASTIC_IP=
HUE_SITE=
LOG_GROUP=
```

Agent tuyệt đối không commit file này vào repo công khai (và luôn đặt ngoài `/home/minhhieu/hue_rag/`).

---

## 5. Mẫu lời giao việc sẵn cho Chủ dự án khi mở phiên Deploy

Khi muốn chạy cùng **Gemini 4 Hydrogen (High)** ở một phiên mới, bạn có thể copy-paste đoạn dưới đây:

> *"Đọc `/home/minhhieu/hue_rag/deploy/README.md` và `/home/minhhieu/hue_rag/deploy/HUONG_DAN_AGENT_DEPLOY.md`, đồng thời đối chiếu thêm Guide tiếp theo ta sắp làm (từ Guide `...`). Kiểm tra `AWS_PROFILE=hue-rag-deploy`, `AWS_REGION=ap-southeast-1`, `aws sts get-caller-identity`, đọc `~/hue_deploy_state.env` (nếu đã có), rồi liệt kê gọn cho tôi: (1) tôi cần tự làm bước nào ngay bây giờ (nếu có), và (2) lệnh/plan nào bạn đã kiểm tra sẵn chờ tôi duyệt để chạy tiếp."*
