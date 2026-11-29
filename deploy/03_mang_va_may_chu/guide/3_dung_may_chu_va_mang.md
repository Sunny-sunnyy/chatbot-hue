# Guide 3 — Dựng mạng & máy chủ EC2 (`03_mang_va_may_chu`) — TỪ ĐÂY BẮT ĐẦU TÍNH TIỀN

- **Vị trí trong bộ deploy:** Tầng `03` (Terraform State 2). Guide trước: [`2_dong_goi_va_day_len.md`](../../02_dong_goi_va_day_len/guide/2_dong_goi_va_day_len.md). Guide kế: [`4_keo_goi_va_bat_he_thong.md`](./4_keo_goi_va_bat_he_thong.md).
- **Trạng thái kiểm chứng:** mã Terraform trong `deploy/03_mang_va_may_chu/terraform/` đã qua kiểm tra `terraform fmt -check`, `terraform init -backend=false` và `terraform validate`; chưa chạy `plan` / `apply` lên AWS thật.

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
Dựng bằng Terraform **12 tài nguyên** mặc định (hoặc **15 tài nguyên** nếu bật lịch tự dừng ban đêm `auto_stop_enabled = true`) gồm:
1. **Mạng VPC riêng (`10.0.0.0/16`):** Public Subnet (`10.0.1.0/24`), Internet Gateway, Route Table và liên kết subnet.
2. **Security Group (`hue-rag-web`):** chỉ mở cổng vào **`TCP 80`** (HTTP / ACME), **`TCP 443`** (HTTPS), **`UDP 443`** (HTTP/3 QUIC) — **cấm hoàn toàn cổng `22` (SSH)**.
3. **Máy chủ EC2 Ubuntu 24.04 `amd64` (`t3a.medium`, `2 vCPU, 4 GB RAM`):**
   - Ổ đĩa gốc `40 GB` EBS `gp3` bật mã hoá (`encrypted = true`).
   - `cpu_credits = "standard"` (tránh phát sinh phụ phí burst không kiểm soát), `IMDSv2` bắt buộc (`http_tokens = "required"`, `hop_limit = 1`).
   - Gắn `instance_profile_name` của Tầng `01` để vào máy qua **SSM Session Manager**.
   - Script `user_data.sh.tftpl` chạy 1 lần lúc khởi tạo: tạo **Swap `4 GB`**, tinh chỉnh kernel `/etc/sysctl.d/99-hue-rag.conf` (`vm.swappiness=10`, bộ đệm UDP cho HTTP/3 QUIC), cài **Docker CE + Docker Compose**, **AWS CLI**, **Amazon CloudWatch Agent**, tạo `/srv/hue`, `/srv/hue/logs` (`10001:10001`), và `/srv/hue/may.env`.
4. **Elastic IP (`hue-rag-ip-tinh`):** IPv4 công khai cố định, tự ghép thành tên miền **`<ip-gach-ngang>.sslip.io`** (output `sslip_domain`).
5. **Tuỳ chọn lịch tự dừng ban đêm (`auto_stop_enabled`):** mặc định `false` để chạy 24/7 trong 45 ngày chấm đồ án. Khi bật `true`, tạo EventBridge Scheduler `hue-rag-tu-dung-dem` dừng máy lúc `23:30` giờ Việt Nam.

### Chi phí (BẮT ĐẦU TÍNH TIỀN từ lệnh `terraform apply`)
- **Máy bật (`t3a.medium`):** **`$0,0472 / giờ`** (`~$34,46 / tháng` nếu chạy 24/7).
- **Ổ đĩa `40 GB gp3`:** **`~$3,84 / tháng`** (`~$0,096 / GB-tháng`, sẵn `3.000 IOPS` miễn phí).
- **Elastic IP:** **`$0,005 / giờ`** (`~$3,60 / tháng` — tính cả lúc máy dừng, chỉ hết khi `destroy` tầng `03`).
- **Tổng chạy 24/7 trong 45 ngày** (cộng thêm chi phí nhỏ của tầng `01`/`04`): **`~$64–68 USD`** trong gói `$100 USD` tín dụng.

### Điều kiện vào
- Đã hoàn tất **Guide 0, Guide 1** (có tầng `01`) và nên xong **Guide 2** (gói & ảnh đã nằm sẵn trên ECR + S3 để khỏi để máy chạy không tải).
- Trên máy WSL đã cài `session-manager-plugin` (Guide 0 Bước 6).

---

## 2. Đầu vào cần chép từ bước trước

Lấy 3 giá trị đầu ra từ Tầng `01` (`deploy/01_nen_tang_va_bi_mat/terraform/`):

```bash
cd /home/minhhieu/hue_rag/deploy/01_nen_tang_va_bi_mat/terraform
terraform output -raw instance_profile_name; echo
terraform output -raw artifact_bucket_name; echo
terraform output -raw ecr_repository_url; echo
```

---

## 3. Từng lệnh chạy theo thứ tự (kèm giải thích vì sao)

### Bước 1 — Chọn hồ sơ AWS & vào thư mục Tầng `03`

```bash
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1
aws sts get-caller-identity --query 'Arn' --output text
cd /home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform
```

### Bước 2 — Tạo và điền `terraform.tfvars`

```bash
[ -e terraform.tfvars ] || cp terraform.tfvars.example terraform.tfvars
nano terraform.tfvars
```

Thay đúng `3` chuỗi `DIEN-...` bằng 3 đầu ra vừa lấy ở mục 2 (giữ nguyên dấu ngoặc kép):

```hcl
instance_profile_name = "<instance_profile_name từ tầng 01>"
artifact_bucket_name  = "<artifact_bucket_name từ tầng 01>"
ecr_repository_url    = "<ecr_repository_url từ tầng 01>"

# Để nguyên mặc định hoặc bỏ dấu # khi cần chỉnh:
# instance_type     = "t3a.medium"   # đổi sang "t3a.large" khi muốn 8 GB RAM
# auto_stop_enabled = false          # đặt true nếu muốn tự dừng lúc 23:30 VN
```

Kiểm tra chắc chắn không còn chữ mẫu `DIEN-`:

```bash
grep -n 'DIEN-' terraform.tfvars || echo "OK: khong con chu mau"
```

- *Vì sao:* Terraform có kiểm tra chặn nếu còn `DIEN-` hoặc chọn họ máy ARM (`t4g...`), vì thông số thùng S3 và ECR URL được ghi 1 lần vào `/srv/hue/may.env` lúc khởi tạo máy.

### Bước 3 — Chuỗi kiểm tra Terraform trước khi dựng (`fmt` → `init` → `validate` → `plan`)

```bash
terraform fmt -check
terraform init
terraform validate
terraform plan -out=may_chu.tfplan
```

- **Đọc kỹ dòng cuối của `plan`:** phải thấy **`Plan: 12 to add, 0 to change, 0 to destroy.`** (hoặc **`15 to add`** nếu bạn bật `auto_stop_enabled = true`). Tuyệt đối không có dòng `destroy` hay `replace`.

### Bước 4 — Dựng máy chủ (`terraform apply` — BẮT ĐẦU TÍNH TIỀN)

```bash
terraform apply may_chu.tfplan
rm -f may_chu.tfplan
terraform output
```

- *Vì sao:* `terraform apply may_chu.tfplan` thực thi đúng bản kế hoạch bạn đã đọc ở Bước 3 mà không hỏi lại `yes`. Thời gian tạo máy khoảng `1–2 phút`; sau đó máy mất thêm khoảng `3–5 phút` chạy `cloud-init` (`user_data.sh.tftpl`) để cài Docker, AWS CLI và CloudWatch Agent.

### Bước 5 — Chờ `cloud-init` hoàn tất & kiểm tra máy bên trong qua SSM Session Manager
Lấy `instance_id` và kiểm tra trạng thái ngoài trước:

```bash
ID=$(terraform output -raw instance_id)
echo "ID=$ID"
aws ec2 describe-instance-status --instance-ids "$ID" \
  --query 'InstanceStatuses[0].[InstanceState.Name,SystemStatus.Status,InstanceStatus.Status]' --output text
aws ssm describe-instance-information --filters "Key=InstanceIds,Values=$ID" \
  --query 'InstanceInformationList[0].PingStatus' --output text
```

Khi EC2 báo `running  ok  ok` và SSM báo `Online`, mở cửa sổ lệnh vào máy chủ:

```bash
aws ssm start-session --target "$ID"
```

Bên trong cửa sổ lệnh máy chủ (user mặc định là `ssm-user`):

```bash
sudo -i
cloud-init status --wait
cat /var/log/hue-may-chu-san-sang
docker --version && docker compose version
swapon --show
cat /srv/hue/may.env
exit
exit
```

- *Vì sao:* `sudo -i` chuyển sang quyền `root` quản lý `/srv/hue` và Docker; `cloud-init status --wait` chờ kịch bản cài đặt tự động kết thúc hoàn toàn (`status: done`) để chắc chắn Docker, Swap `4G`, CloudWatch Agent và file `/srv/hue/may.env` đã sẵn sàng.

---

## 4. Đầu ra đúng phải thấy

- `terraform output` của Tầng `03` in đủ `7` giá trị:
  - `instance_id`: dạng `i-0...`
  - `instance_arn`: `arn:aws:ec2:ap-southeast-1:...`
  - `elastic_ip`: địa chỉ IPv4 công khai tĩnh
  - `sslip_domain`: dạng `<a-b-c-d>.sslip.io` (dùng cho `HUE_SITE` ở Guide 4)
  - `vpc_id`, `security_group_id`
  - `auto_stop_schedule_name`: rỗng `""` (nếu `auto_stop_enabled = false`) hoặc `hue-rag-tu-dung-dem` (nếu `true`).
- Bên trong EC2:
  - `cloud-init status --wait` → `status: done`
  - `cat /var/log/hue-may-chu-san-sang` → `may chu san sang luc ...`
  - `swapon --show` → `/swapfile file 4G ...`
  - `cat /srv/hue/may.env` → hiện đủ 4 biến `HUE_THUNG`, `HUE_ECR_REPO`, `AWS_DEFAULT_REGION`, `HUE_SSM_PREFIX`.

---

## 5. Lệnh tự kiểm tra PASS / FAIL

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1
cd /home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform
ID=$(terraform output -raw instance_id)

# 1. State khớp hạ tầng (PASS khi in "No changes.")
terraform plan

# 2. Máy chạy khoẻ và SSM Online (PASS khi ra "running  ok  ok" và "Online")
aws ec2 describe-instance-status --instance-ids "$ID" \
  --query 'InstanceStatuses[0].[InstanceState.Name,SystemStatus.Status,InstanceStatus.Status]' --output text
aws ssm describe-instance-information --filters "Key=InstanceIds,Values=$ID" \
  --query 'InstanceInformationList[0].PingStatus' --output text

# 3. Cổng SSH 22 đã bị khoá, chỉ mở TCP 80/443 và UDP 443 (PASS khi chỉ thấy 80 tcp, 443 tcp, 443 udp)
SG_ID=$(terraform output -raw security_group_id)
aws ec2 describe-security-groups --group-ids "$SG_ID" \
  --query 'SecurityGroups[0].IpPermissions[].[IpProtocol,FromPort,ToPort]' --output text

# 4. Kiểm tra trong EC2: máy đọc được S3 và ECR bằng IAM Role (không cần khoá AWS trên máy)
aws ssm start-session --target "$ID" --document-name AWS-StartInteractiveCommand \
  --parameters '{"command":["sudo bash -lc \"set -a; . /srv/hue/may.env; set +a; aws s3 ls s3://$HUE_THUNG/ >/dev/null && aws ecr describe-repositories --repository-names hue-rag-app --query repositories[0].repositoryName --output text && /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status\""]}'
```

*(Nếu chưa muốn làm tiếp Guide 4 ngay lúc này và muốn tiết kiệm chi phí giờ máy, tạm dừng máy bằng `aws ec2 stop-instances --instance-ids "$ID"`.)*

---

## 6. Cách lùi, gỡ lỗi hay gặp & lệnh huỷ riêng tầng này

### Gỡ lỗi hay gặp

| Thấy gì | Vì sao | Làm gì |
|---|---|---|
| `terraform fmt -check` in tên `terraform.tfvars` | Khoảng trắng trong `terraform.tfvars` chưa thẳng cột | Chạy `terraform fmt terraform.tfvars` rồi chạy lại `terraform fmt -check`. |
| Lỗi `"Thay giá trị mẫu DIEN-…"` hoặc `"Không dùng họ ARM"` | Quên điền 1 trong 3 biến bắt buộc hoặc gõ `t4g...` | Mở `terraform.tfvars` sửa đúng output Tầng `01` và giữ `t3a.medium` / `t3a.large`. |
| `PingStatus` không ra `Online` sau 10 phút | `cloud-init` đang chạy hoặc thiếu policy trên `hue-rag-instance-role` | Kiểm tra `aws ec2 get-console-output --instance-id "$ID" --output text \| tail -n 60`; đảm bảo Tầng `01` đã gắn `AmazonSSMManagedInstanceCore`. |
| `cloud-init status` báo `error` | Mạng tải gói Docker/CloudWatch Agent bị đứt giữa chừng lúc khởi tạo | Xem `sudo tail -n 80 /var/log/cloud-init-output.log`; nhanh nhất là chạy `terraform destroy` rồi `terraform apply` lại tầng `03`. |
| Máy vừa tạo bị chuyển sang `terminated` | Tài khoản có bật mã hoá EBS mặc định bằng khoá KMS riêng mà user IAM chưa có quyền | Kiểm tra `aws ec2 describe-instances --instance-ids "$ID" --query 'Reservations[0].Instances[0].StateReason'`. |

### Lệnh huỷ riêng tầng `03` (CHỈ chạy khi Tầng `04` đã huỷ trước, hoặc chưa dựng Tầng `04`)
*(Cảnh báo: phá tầng `03` sẽ xoá mất ổ đĩa EC2, Elastic IP, `/srv/hue/hue.khoa.env`, chứng chỉ HTTPS trong `caddy_data`, và mọi cuộc trò chuyện đang mở. Tầng `01` vẫn giữ nguyên.)*

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1
cd /home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform
terraform plan -destroy
terraform destroy
```
