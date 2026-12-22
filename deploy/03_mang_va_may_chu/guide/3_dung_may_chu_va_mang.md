# Guide 3 — Dựng mạng & máy chủ EC2 (`03_mang_va_may_chu`) — TỪ ĐÂY BẮT ĐẦU TÍNH TIỀN

- **Vị trí trong bộ deploy:** Tầng `03` (Terraform State 2). Guide trước: [`2_dong_goi_va_day_len.md`](../../02_dong_goi_va_day_len/guide/2_dong_goi_va_day_len.md). Guide kế: [`4_keo_goi_va_bat_he_thong.md`](./4_keo_goi_va_bat_he_thong.md).
- **Trạng thái kiểm chứng:** mã Terraform trong `deploy/03_mang_va_may_chu/terraform/` đã qua kiểm tra `terraform fmt -check`, `terraform init -backend=false` và `terraform validate`; chưa chạy `plan` / `apply` lên AWS thật.

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
Dựng bằng Terraform **`14` tài nguyên mặc định** (khi bật cả 2 lịch `auto_stop_enabled = true` và `auto_start_enabled = true`; `13` nếu bật 1 lịch, `12` nếu tắt cả 2 lịch) gồm:
1. **Mạng VPC riêng (`10.0.0.0/16`):** Public Subnet (`10.0.1.0/24`), Internet Gateway, Route Table và liên kết subnet.
2. **Security Group (`hue-rag-web`):** chỉ mở cổng vào **`TCP 80`** (HTTP / ACME), **`TCP 443`** (HTTPS), **`UDP 443`** (HTTP/3 QUIC) — **cấm hoàn toàn cổng `22` (SSH)**.
3. **Máy chủ EC2 Ubuntu 24.04 `amd64` (mặc định **`m7i-flex.large`** `2 vCPU, 8 GiB RAM` ở Pha 1; nâng **`m7i-flex.xlarge`** `4 vCPU, 16 GiB RAM` ở Pha 2):**
   - Ổ đĩa gốc **`50 GB`** EBS `gp3` bật mã hoá (`encrypted = true`).
   - `cpu_credits = "standard"` tự động gắn riêng cho họ `t*` (tránh lỗi trên `c7i-flex`/`m7i-flex`), `IMDSv2` bắt buộc (`http_tokens = "required"`, `hop_limit = 1`).
   - Gắn `instance_profile_name` của Tầng `01` để vào máy qua **SSM Session Manager**.
   - Script `user_data.sh.tftpl` chạy 1 lần lúc khởi tạo: đặt múi giờ `Asia/Ho_Chi_Minh`, tạo **Swap `4 GB`** + `zram-tools`, giới hạn `journald` `200M`, tinh chỉnh kernel `/etc/sysctl.d/99-hue-rag.conf`, cài **Docker CE + Docker Compose**, **AWS CLI v2 (.zip)**, **Amazon CloudWatch Agent**, tạo `/srv/hue`, `/srv/hue/config` (`0750`), `/srv/hue/logs` (`10001:10001`), `/srv/hue/state` (`0700`, `10001:10001` cho SQLite WAL), `/srv/hue/may.env`, cài timer `hue-backup-feedback.timer` (`22:55` sao lưu góp ý 0 PII lên S3), và ghi `/var/log/hue-may-chu-san-sang`.
4. **Elastic IP (`hue-rag-ip-tinh`):** IPv4 công khai cố định, tự ghép thành tên miền **`<ip-gach-ngang>.sslip.io`** (output `sslip_domain`) hoặc trỏ bản ghi `A` từ tên miền riêng `.id.vn`.
5. **Cặp lịch Tự dừng đêm `23:30` & Tự bật sáng `07:00` (`auto_stop_enabled`, `auto_start_enabled`):** **mặc định đều `true`** ở Pha 1 (dùng sẵn vai `hue-rag-scheduler-role` của tầng `01`, không cần gắn lại quyền Root). Trên **`Paid plan`**, có thể đặt `auto_start_enabled = false` để tiết kiệm credit (tự bật máy đúng hôm cần test). Sang Pha 2 chạy 24/7 đặt cả hai về `false`.

### Chi phí (BẮT ĐẦU TÍNH TIỀN từ lệnh `terraform apply`)
- **Máy bật (`m7i-flex.large`, Pha 1):** **`$0,1197 / giờ`** (Pha 2 `m7i-flex.xlarge`: **`$0,2394 / giờ`**).
- **Ổ đĩa `50 GB gp3`:** **`~$4,80 / tháng`** (`~$0,096 / GB-tháng`, sẵn `3.000 IOPS` miễn phí).
- **Elastic IP:** **`$0,005 / giờ`** (`~$3,60 / tháng` — tính cả lúc máy dừng, chỉ hết khi `destroy` tầng `03`).
- **Ước tính đợt `18/12/2026 → 10/01/2027` (`24` ngày, `Paid plan`):**
  - Mặc định (`auto_stop = true`, `auto_start = true`, `16,5 h/ngày` Pha 1 + `5` ngày Pha 2 `xlarge` 24/7): **`~$74–$76 USD`** *(T12 `~$33` + T1 `~$43`, không tháng nào chạm mốc `$50` Budget vì reset `01/01/2027`)*.
  - Tiết kiệm (đặt **`auto_start_enabled = false`** ở Pha 1, giữ `auto_stop = true` lúc `23:30` chống quên tắt): **`~$43–$45 USD`**.

### Điều kiện vào
- Đã hoàn tất **Guide 0, Guide 1** (có tầng `01`) và nên xong **Guide 2** (gói & ảnh đã nằm sẵn trên ECR + S3 để khỏi để máy chạy không tải).
- Trên máy WSL đã cài `session-manager-plugin` (Guide 0 Bước 6).

---

## 2. Đầu vào cần chép từ bước trước

Nạp 3 giá trị đầu ra từ Tầng `01` (hoặc từ `~/.hue_rag_01_outputs.env`):

```bash
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1
export AWS_DEFAULT_REGION=ap-southeast-1
if [ -f "$HOME/.hue_rag_01_outputs.env" ]; then
  set -a; . "$HOME/.hue_rag_01_outputs.env"; set +a
else
  cd /home/minhhieu/hue_rag/deploy/01_nen_tang_va_bi_mat/terraform
  INSTANCE_PROFILE=$(terraform output -raw instance_profile_name)
  THUNG=$(terraform output -raw artifact_bucket_name)
  ECR_URL=$(terraform output -raw ecr_repository_url)
fi
ACCOUNT_ID=$(aws sts get-caller-identity --query 'Account' --output text)
echo "ACCOUNT_ID=$ACCOUNT_ID | INSTANCE_PROFILE=$INSTANCE_PROFILE | THUNG=$THUNG | ECR_URL=$ECR_URL"
```

---

## 3. Từng lệnh chạy theo thứ tự (kèm giải thích vì sao)

### Bước 1 — Chọn hồ sơ AWS, kiểm tra tài khoản & vào thư mục Tầng `03`

```bash
aws sts get-caller-identity --query '[Account,Arn]' --output text
cd /home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform
```

### Bước 2 — Tạo và điền `terraform.tfvars`

```bash
[ -e terraform.tfvars ] || cp terraform.tfvars.example terraform.tfvars
nano terraform.tfvars
```

Thay đúng `4` chuỗi `DIEN-...` bằng `ACCOUNT_ID` (`aws_account_id` 12 chữ số) và 3 đầu ra vừa lấy ở mục 2 (giữ nguyên dấu ngoặc kép):

```hcl
aws_account_id        = "<12-chu-so-tai-khoan-aws-cua-ban>"
instance_profile_name = "<instance_profile_name từ tầng 01>"
artifact_bucket_name  = "<artifact_bucket_name từ tầng 01>"
ecr_repository_url    = "<ecr_repository_url từ tầng 01>"

# Để nguyên mặc định hoặc bỏ dấu # khi cần chỉnh:
# instance_type      = "m7i-flex.large"   # Pha 2 bảo vệ 24/7 đổi sang "m7i-flex.xlarge" (16 GiB RAM)
# root_volume_gb     = 50
# auto_stop_enabled  = true               # mặc định true (tự dừng 23:30 VN; vai scheduler đã tạo sẵn ở tầng 01)
# auto_start_enabled = false              # gợi ý đặt false trên Paid plan để tiết kiệm credit (mặc định true)
```

Kiểm tra chắc chắn không còn chữ mẫu `DIEN-`:

```bash
grep -n 'DIEN-' terraform.tfvars || echo "OK: khong con chu mau"
chmod 600 terraform.tfvars
```

- *Vì sao:* Terraform kiểm tra `allowed_account_ids = [var.aws_account_id]`, chặn nếu còn `DIEN-`, ký tự lạ, hoặc chọn họ máy ARM (`t4g...`), vì thông số thùng S3 và ECR URL được ghi 1 lần vào `/srv/hue/may.env` lúc khởi tạo máy.

### Bước 3 — Chuỗi kiểm tra Terraform trước khi dựng (`fmt` → `init` → `validate` → `plan`)

```bash
terraform fmt -check
terraform init -lockfile=readonly
terraform validate
terraform plan -out=may_chu.tfplan
```

- **Đọc kỹ dòng cuối của `plan`:** phải thấy **`Plan: 14 to add, 0 to change, 0 to destroy.`** (mặc định bật cả 2 lịch; **`13 to add`** nếu bật 1 lịch, **`12 to add`** nếu tắt cả 2 lịch). Tuyệt đối không có dòng `destroy` hay `replace`.

### Bước 4 — Dựng máy chủ (`terraform apply` — BẮT ĐẦU TÍNH TIỀN)

```bash
terraform apply may_chu.tfplan
rm -f may_chu.tfplan
terraform output
```

- *Vì sao:* `terraform apply may_chu.tfplan` thực thi đúng bản kế hoạch bạn đã đọc ở Bước 3 mà không hỏi lại `yes`. Thời gian tạo máy khoảng `1–2 phút`; sau đó máy mất thêm khoảng `3–5 phút` chạy `cloud-init` (`user_data.sh.tftpl`) để cài Docker, AWS CLI và CloudWatch Agent.

### Bước 5 — Chờ đúng thứ tự `EC2 running → SSM Online → cloud-init complete → marker`
Lấy `instance_id` và kiểm tra **đủ 2 lớp trạng thái ngoài trước** (chỉ chuyển bước khi lần lượt đạt `running  ok  ok` rồi `Online`):

```bash
ID=$(terraform output -raw instance_id)
echo "ID=$ID"
# 1. Lớp EC2 (đợi ra: running  ok  ok)
aws ec2 describe-instance-status --instance-ids "$ID" \
  --query 'InstanceStatuses[0].[InstanceState.Name,SystemStatus.Status,InstanceStatus.Status]' --output text
# 2. Lớp SSM Agent (đợi ra: Online)
aws ssm describe-instance-information --filters "Key=InstanceIds,Values=$ID" \
  --query 'InstanceInformationList[0].PingStatus' --output text
```

Khi EC2 đã báo `running  ok  ok` **và** SSM báo `Online`, mở cửa sổ lệnh vào máy chủ (tuyệt đối không dùng `AWS-StartInteractiveCommand` vì policy chỉ mở document phiên mặc định `SSM-SessionManagerRunShell`):

```bash
aws ssm start-session --target "$ID"
```

Bên trong cửa sổ lệnh máy chủ (user mặc định là `ssm-user`), kiểm tra tiếp **lớp 3 (`cloud-init` xong) → lớp 4 (có tệp marker)** rồi mới kiểm các dịch vụ nền:

```bash
sudo -i
# 3. Lớp cloud-init (đợi ra: status: done)
cloud-init status --wait
# 4. Lớp marker hoàn tất bootstrap (bắt buộc tồn tại trước khi sang Guide 4)
cat /var/log/hue-may-chu-san-sang
ls -ld /srv/hue /srv/hue/config /srv/hue/logs /srv/hue/state
docker --version && docker compose version
swapon --show
cat /srv/hue/may.env
exit
exit
```

- *Vì sao:* EC2 lên `running` và SSM lên `Online` **trước** khi `user_data` cài xong Docker và CloudWatch Agent. Phải tuân thủ đúng thứ tự `EC2 running → SSM Online → cloud-init status: done → có file /var/log/hue-may-chu-san-sang` để tránh chạy Guide 4 khi bootstrap còn dang dở. `user_data` chỉ ghi `/srv/hue/may.env` và tạo sẵn `/srv/hue/config`, **không** tự kéo bí mật SSM lúc khởi động (bước kéo bí mật chạy ở Guide 4).

---

## 4. Đầu ra đúng phải thấy

- `terraform output` của Tầng `03` in đủ **`8` giá trị**:
  - `instance_id`: dạng `i-0...`
  - `instance_arn`: `arn:aws:ec2:ap-southeast-1:...`
  - `elastic_ip`: địa chỉ IPv4 công khai tĩnh
  - `sslip_domain`: dạng `<a-b-c-d>.sslip.io` (dùng cho `HUE_SITE` ở Guide 4)
  - `vpc_id`, `security_group_id`
  - `auto_stop_schedule_name`: `hue-rag-tu-dung-dem` (mặc định khi `auto_stop_enabled = true`) hoặc rỗng `""`
  - `auto_start_schedule_name`: `hue-rag-tu-bat-sang` (mặc định khi `auto_start_enabled = true`) hoặc rỗng `""`
- Bên trong EC2:
  - `cloud-init status --wait` → `status: done`
  - `cat /var/log/hue-may-chu-san-sang` → `may chu san sang luc ...`
  - `swapon --show` → `/swapfile file 4G ...`
  - `cat /srv/hue/may.env` → hiện đủ 5 biến `HUE_THUNG`, `HUE_ECR_REPO`, `AWS_REGION`, `AWS_DEFAULT_REGION`, `HUE_SSM_PREFIX`.
  - `ls -ld /srv/hue/config` → tồn tại thư mục `drwx--x---` (`0750`) chờ Guide 4 tạo `auth.caddy`.

---

## 5. Lệnh tự kiểm tra PASS / FAIL

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1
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
```

**4. Kiểm tra bên trong EC2 qua phiên SSM chuẩn** *(mở phiên bằng `aws ssm start-session --target "$ID"`, rồi chạy cụm lệnh dưới đây trong phiên EC2 để xác nhận IAM Role đọc được S3 và trạng thái CloudWatch Agent; quyền kéo ảnh ECR sẽ kiểm bằng chính `docker pull` ở Guide 4 vì role EC2 không cấp thừa `ecr:DescribeRepositories`):*

```bash
aws ssm start-session --target "$ID"
# --- Bên trong phiên EC2, chạy tiếp: ---
# sudo bash -lc 'set -a; . /srv/hue/may.env; set +a; aws s3 ls "s3://$HUE_THUNG/" >/dev/null && echo "PASS: S3 OK"; /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a status'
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
| `cloud-init status` báo `error` hoặc thiếu `/var/log/hue-may-chu-san-sang` (bootstrap dở) | `user_data` bị ngắt giữa chừng (lỗi tải snap/apt) hoặc thiếu thư mục; lưu ý `ignore_changes = [user_data]` nên sửa template rồi `apply` sẽ không tự chạy lại trên máy cũ | **Cách khôi phục bootstrap dở:**<br>1. Vào SSM (`aws ssm start-session --target "$ID"`), chạy `sudo tail -n 100 /var/log/cloud-init-output.log` để xem dừng ở bước nào (Docker, AWS CLI, CW Agent, hay `/srv/hue`).<br>2. Nếu SSM đã Online và máy chưa có dữ liệu app (mới xong Guide 3): nhanh nhất là `terraform -chdir=/home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform destroy` rồi `apply` lại.<br>3. Nếu muốn vá tiếp tại chỗ trên EC2: kiểm `swapon --show` và `grep /swapfile /etc/fstab`, kiểm `docker --version`, `aws --version`, `ls /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl`, `/srv/hue/config`, `/srv/hue/may.env`, chạy bù phần thiếu (hoặc chạy lại đúng đoạn cuối của `user_data.sh.tftpl` với giá trị thật) rồi mới ghi `/var/log/hue-may-chu-san-sang`. |
| Máy vừa tạo bị chuyển sang `terminated` | Tài khoản có bật mã hoá EBS mặc định bằng khoá KMS riêng mà user IAM chưa có quyền | Kiểm tra `aws ec2 describe-instances --instance-ids "$ID" --query 'Reservations[0].Instances[0].StateReason'`. |

### Lệnh huỷ riêng tầng `03` (CHỈ chạy khi Tầng `04` đã huỷ trước, hoặc chưa dựng Tầng `04`)
*(Cảnh báo: phá tầng `03` sẽ xoá mất ổ đĩa EC2, Elastic IP, `/srv/hue/hue.khoa.env`, `/srv/hue/config/auth.caddy`, `/srv/hue/state`, chứng chỉ HTTPS trong `caddy_data`, và mọi kết nối đang mở. Tầng `01` vẫn giữ nguyên — không cần gắn lại `HueRagBootstrapIAMAccess` vì `hue-rag-scheduler-role` nằm ở tầng `01`.)*

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1
terraform -chdir=/home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform plan -destroy
terraform -chdir=/home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform destroy
```
