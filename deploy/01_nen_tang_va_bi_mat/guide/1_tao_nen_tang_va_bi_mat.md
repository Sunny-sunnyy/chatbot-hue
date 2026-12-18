# Guide 1 — Tạo tầng nền & nạp bí mật SSM (`01_nen_tang_va_bi_mat`)

- **Vị trí trong bộ deploy:** Tầng `01` (Terraform State 1). Guide trước: [`0_chuan_bi_tai_khoan_iam.md`](./0_chuan_bi_tai_khoan_iam.md). Guide kế: [`2_dong_goi_va_day_len.md`](../../02_dong_goi_va_day_len/guide/2_dong_goi_va_day_len.md).
- **Trạng thái kiểm chứng:** mã Terraform trong `deploy/01_nen_tang_va_bi_mat/terraform/` đã kiểm tra `terraform fmt -check`, `terraform init -backend=false` và `terraform validate`; chưa chạy `plan` / `apply` lên tài khoản AWS thật.

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
Dựng bằng Terraform **20 tài nguyên** nền tảng dùng chung lâu dài (kèm `hue-rag-scheduler-role`) và nạp tối đa **6 tham số bí mật** (`3` cơ bản + `3` tuỳ chọn failover A5 OpenRouter) vào SSM Parameter Store:
1. **Ngân sách tháng (`aws_budgets_budget.monthly`):** tên `hue-rag-monthly`, mặc định `$50 USD/tháng`, cảnh báo qua email tại `50%`, `80%`, `100%` chi phí thực tế (*ACTUAL*) và `100%` dự báo (*FORECASTED*) — cấu hình `include_credit = false` để cảnh báo đúng tiền tiêu thật trước khi trừ tín dụng `$100`.
2. **Chủ đề email cảnh báo (`aws_sns_topic.alerts`):** tên `hue-rag-alerts` + đăng ký email + chính sách cho phép CloudWatch gửi tin nhắn báo động ở Tầng `04`.
3. **Thùng chứa gói & snapshot (`aws_s3_bucket.artifacts`):** tên `hue-rag-artifacts-<account_id>`, chặn hoàn toàn truy cập công khai (`BlockPublicAccess`), mã hoá AES256, tự huỷ mảnh upload dở sau `3` ngày.
4. **Kho ảnh Docker riêng (`aws_ecr_repository.app`):** tên `hue-rag-app`, gắn tag bất biến (`IMMUTABLE`), tự quét lỗ hổng khi đẩy ảnh (`scan_on_push = true`), tự dọn ảnh không tag sau `1` ngày và giữ tối đa `ecr_retain_count = 3` ảnh mới nhất.
5. **Vai & Hồ sơ gắn máy EC2 (`aws_iam_role.instance`, `aws_iam_instance_profile.instance`):** tên `hue-rag-instance-role` / `hue-rag-instance-profile`, chỉ cho phép máy chủ EC2 đọc thùng S3 snapshot, kéo ảnh từ ECR, đọc tham số dưới `/hue-rag/prod/*`, dùng SSM Session Manager và đẩy metric/log CloudWatch.
6. **Tối đa 6 tham số trong AWS SSM Parameter Store (`SecureString`, tạo tay bằng AWS CLI — KHÔNG nằm trong Terraform state):**
   - `/hue-rag/prod/OPENAI_API_KEY` *(bắt buộc)*
   - `/hue-rag/prod/SERPER_API_KEY` *(tuỳ chọn, chỉ cần nếu bật `HUE_TRA_WEB=true`)*
   - `/hue-rag/prod/HUE_KHOA_THEO_DOI` *(tuỳ chọn, chuỗi ≥ 16 ký tự để mở trang `#/theo-doi`)*
   - `/hue-rag/prod/OPENROUTER_API_KEY` *(tuỳ chọn A5 — đã duyệt bật từ Pha 1, khoá API OpenRouter dự phòng)*
   - `/hue-rag/prod/HUE_FALLBACK_MODEL` *(tuỳ chọn A5 — đặt đúng **`qwen/qwen4-35b-a3b`**, KHÔNG ghi `qwen/qwen-4-35b-a3b` vì OpenRouter trả `404`)*
   - `/hue-rag/prod/HUE_CB_ENABLED` *(tuỳ chọn A5 — đặt `true` khi muốn mở Circuit Breaker sau khi chạy smoke thật)*

### Chi phí
- Budgets, SNS topic/email, IAM role/profile, tạo repo ECR & thùng S3 trống, và SSM Parameter Store cấp Standard đều **`$0`**.
- Chỉ bắt đầu phát sinh vài xu/tháng sau bước `02` khi bạn đẩy ảnh Docker lên ECR (`$0,10/GB-tháng`) và `qdrant.snapshot` lên S3 (`$0,025/GB-tháng`).

### Điều kiện vào
- Đã hoàn tất **Guide 0**: tài khoản thuộc gói `Paid plan` (`$100` tín dụng), có profile AWS CLI `hue-rag-deploy` ở vùng `ap-southeast-1`, đã có khoá API OpenAI của project `hue-rag-deploy`.
- Nhóm `HueRagDeploy` đang được **gắn tạm `HueRagBootstrapIAMAccess`** (để Terraform tạo `hue-rag-instance-role` & `hue-rag-instance-profile`; sẽ gỡ ngay sau Bước 4).
- Có một địa chỉ email kiểm tra hằng ngày.

---

## 2. Đầu vào cần chép từ bước trước

| Đầu vào | Lấy từ đâu | Giá trị / Ghi chú |
|---|---|---|
| Hồ sơ AWS CLI & Account ID | Guide 0 Bước 5–6 | `AWS_PROFILE=hue-rag-deploy`, `AWS_REGION=ap-southeast-1`, `AWS_DEFAULT_REGION=ap-southeast-1`, mã `12` chữ số `aws_account_id` |
| Email nhận cảnh báo | Cá nhân bạn | Điền vào `alert_email` trong `terraform.tfvars` |
| Khoá API OpenAI | Guide 0 Bước 7 | Nạp vào `/hue-rag/prod/OPENAI_API_KEY` ở Bước 6 |
| Khoá Serper & khoá theo dõi *(tuỳ chọn)* | Tài khoản Serper / tự đặt ≥ 16 ký tự | Nạp nếu bật tra web hoặc mở trang `#/theo-doi` |

---

## 3. Từng lệnh chạy theo thứ tự (kèm giải thích vì sao)

### Bước 1 — Chọn đúng hồ sơ AWS, kiểm tra tài khoản & vào đúng thư mục tầng `01`

```bash
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1
export AWS_DEFAULT_REGION=ap-southeast-1
aws sts get-caller-identity --query '[Account,Arn]' --output text
cd /home/minhhieu/hue_rag/deploy/01_nen_tang_va_bi_mat/terraform
```

- *Vì sao:* đảm bảo mọi lệnh chạy bằng người dùng `hue-rag-deploy` và đứng đúng thư mục giữ file `terraform.tfstate` riêng của tầng `01`.

### Bước 2 — Tạo file `terraform.tfvars` từ mẫu
*(Các file `terraform.tfvars` và `terraform.tfstate*` đều bị `.gitignore` chặn; tuyệt đối không commit chúng.)*

```bash
[ -e terraform.tfvars ] || cp terraform.tfvars.example terraform.tfvars
nano terraform.tfvars
```

Trong `nano`, điền đúng `aws_account_id` (mã `12` chữ số từ `aws sts get-caller-identity`, thay thế mẫu `DIEN-12-CHU-SO-TAI-KHOAN`) và `alert_email` thành email thật của bạn, giữ nguyên các giá trị còn lại (lưu bằng `Ctrl+O`, `Enter`, thoát bằng `Ctrl+X`):

```hcl
aws_account_id       = "<12-chu-so-tai-khoan-aws-cua-ban>"
aws_region           = "ap-southeast-1"
project_name         = "hue-rag"
alert_email          = "email-that-cua-ban@example.com"
monthly_budget_usd   = 50
ecr_retain_count     = 3
ssm_parameter_prefix = "/hue-rag/prod"
```

Kiểm tra nhanh không còn chữ mẫu `DIEN-` và file không bị theo dõi bởi git:

```bash
grep -n 'DIEN-' terraform.tfvars || echo "OK: khong con chu mau"
git status --short .
```

### Bước 3 — Chuỗi lệnh chuẩn Terraform: `fmt` → `init` → `validate` → `plan`

```bash
terraform fmt -check
terraform init -lockfile=readonly
terraform validate
terraform plan -out=nen_tang.tfplan
```

- *Vì sao:* `fmt` kiểm tra định dạng; `init -lockfile=readonly` tải đúng phiên bản provider AWS đã khoá trong `.terraform.lock.hcl` mà không tự nâng ngoài ý muốn; `validate` kiểm tra cú pháp; `plan -out=nen_tang.tfplan` chốt danh sách thay đổi ra file để bạn đọc kỹ trước khi dựng thật.
- **Đọc kỹ dòng cuối của `plan`:** phải đúng **`Plan: 20 to add, 0 to change, 0 to destroy.`**, mọi tên tài nguyên đều mang tiền tố `hue-rag-`.

### Bước 4 — Dựng tầng nền (`terraform apply`)

```bash
terraform apply nen_tang.tfplan
```

Sau khi `apply` xong, xoá file plan tạm, xem các giá trị đầu ra, **và gỡ ngay quyền tạm `HueRagBootstrapIAMAccess` khỏi nhóm `HueRagDeploy`** (vào AWS Console bằng Root user → IAM → User groups → `HueRagDeploy` → Permissions → Detach `HueRagBootstrapIAMAccess`):

```bash
rm -f nen_tang.tfplan
terraform output
```

### Bước 5 — BẮT BUỘC: Bấm xác nhận email SNS & kiểm tra ARN subscription thật
1. Mở hộp thư của `alert_email` (kiểm tra cả mục *Spam / Quảng cáo* nếu chưa thấy sau 1–2 phút).
2. Tìm email từ **`AWS Notifications`** có tiêu đề **`AWS Notification - Subscription Confirmation`**.
3. Bấm vào đường link **`Confirm subscription`** trong email đó.
4. Quay lại WSL kiểm tra chắc chắn trạng thái đã chuyển thành ARN đăng ký thật (không còn chữ `PendingConfirmation`):

```bash
aws sns list-subscriptions-by-topic --topic-arn "$(terraform output -raw alert_topic_arn)" \
  --query 'Subscriptions[].SubscriptionArn' --output text
```

- *Bài học thực tế:* bước này là bắt buộc đối với đường cảnh báo **CloudWatch Alarms → SNS → Email**. Nếu bạn quên bấm link xác nhận (kết quả vẫn hiện `PendingConfirmation`), toàn bộ 5 cảnh báo hệ thống ở Tầng `04` khi kêu sẽ không gửi được thư nào (còn email từ AWS Budgets được gửi trực tiếp không đi qua SNS).

### Bước 6 — Nạp bí mật vào AWS SSM Parameter Store (`SecureString`, `$0`)
Chạy đoạn lệnh dùng `read -rs` kết hợp file tạm quyền `600` (`--value "file://$TMP"`, xoá ngay bằng `trap` sau khi nạp) để đưa khoá kín vào SSM **mà không lưu khoá vào lịch sử shell (`~/.bash_history`), không truyền khoá qua danh sách tham số dòng lệnh (`argv` / `ps`), và không đưa vào `terraform.tfstate`**:

*(Lưu ý kỹ thuật: tránh bật `set -x` trong phiên gõ bí mật; cách `--value "file://$TMP"` với `printf '%s'` giữ nguyên từng ký tự của khoá mà không gắn ký tự xuống dòng thừa.)*

```bash
# 1. Nạp OPENAI_API_KEY (BẮT BUỘC)
read -rs -p "Dan OPENAI_API_KEY (se an chu): " VAL; echo
TMP=$(mktemp /tmp/hue_ssm.XXXXXX) && chmod 600 "$TMP"
trap 'rm -f "$TMP"; unset VAL' EXIT
printf '%s' "$VAL" > "$TMP"
unset VAL
aws ssm put-parameter \
  --name "/hue-rag/prod/OPENAI_API_KEY" \
  --type "SecureString" \
  --value "file://$TMP" \
  --overwrite
rm -f "$TMP"
```

Nếu bạn bật tính năng tra web (`HUE_TRA_WEB=true`), mở trang thống kê `#/theo-doi`, hoặc bật failover A5 sang OpenRouter (đã duyệt từ Pha 1), nạp thêm các tham số tuỳ chọn tương tự (bỏ qua từng mục nếu chưa dùng):

```bash
# 2. (Tuỳ chọn) Nạp SERPER_API_KEY nếu bật tra web
read -rs -p "Dan SERPER_API_KEY (Enter de bo qua): " VAL; echo
if [ -n "$VAL" ]; then
  TMP=$(mktemp /tmp/hue_ssm.XXXXXX) && chmod 600 "$TMP"
  printf '%s' "$VAL" > "$TMP"
  unset VAL
  aws ssm put-parameter --name "/hue-rag/prod/SERPER_API_KEY" --type "SecureString" --value "file://$TMP" --overwrite
  rm -f "$TMP"
fi
unset VAL

# 3. (Tuỳ chọn) Nạp HUE_KHOA_THEO_DOI (>= 16 ký tự) cho trang #/theo-doi
read -rs -p "Nhap HUE_KHOA_THEO_DOI >=16 ky tu (Enter de bo qua): " VAL; echo
if [ -n "$VAL" ]; then
  TMP=$(mktemp /tmp/hue_ssm.XXXXXX) && chmod 600 "$TMP"
  printf '%s' "$VAL" > "$TMP"
  unset VAL
  aws ssm put-parameter --name "/hue-rag/prod/HUE_KHOA_THEO_DOI" --type "SecureString" --value "file://$TMP" --overwrite
  rm -f "$TMP"
fi
unset VAL

# 4. (Tuỳ chọn A5) Nạp OPENROUTER_API_KEY cho failover dự phòng (Pha 1)
read -rs -p "Dan OPENROUTER_API_KEY (Enter de bo qua): " VAL; echo
if [ -n "$VAL" ]; then
  TMP=$(mktemp /tmp/hue_ssm.XXXXXX) && chmod 600 "$TMP"
  printf '%s' "$VAL" > "$TMP"
  unset VAL
  aws ssm put-parameter --name "/hue-rag/prod/OPENROUTER_API_KEY" --type "SecureString" --value "file://$TMP" --overwrite
  rm -f "$TMP"
fi
unset VAL

# 5. (Tuỳ chọn A5) Nạp HUE_FALLBACK_MODEL (đúng slug qwen/qwen4-35b-a3b; KHÔNG dùng qwen/qwen-4-35b-a3b)
read -r -p "Nhap HUE_FALLBACK_MODEL (mac dinh qwen/qwen4-35b-a3b, go '-' de bo qua): " VAL
if [ "$VAL" != "-" ]; then
  VAL=${VAL:-qwen/qwen4-35b-a3b}
  TMP=$(mktemp /tmp/hue_ssm.XXXXXX) && chmod 600 "$TMP"
  printf '%s' "$VAL" > "$TMP"
  aws ssm put-parameter --name "/hue-rag/prod/HUE_FALLBACK_MODEL" --type "SecureString" --value "file://$TMP" --overwrite
  rm -f "$TMP"
fi
unset VAL

# 6. (Tuỳ chọn A5) Nạp HUE_CB_ENABLED=true để mở Circuit Breaker (chỉ bật sau 1 lượt smoke OpenRouter thật)
read -r -p "Bat HUE_CB_ENABLED=true? (go 'true' de bat, Enter de bo qua): " VAL
if [ -n "$VAL" ]; then
  TMP=$(mktemp /tmp/hue_ssm.XXXXXX) && chmod 600 "$TMP"
  printf '%s' "$VAL" > "$TMP"
  aws ssm put-parameter --name "/hue-rag/prod/HUE_CB_ENABLED" --type "SecureString" --value "file://$TMP" --overwrite
  rm -f "$TMP"
fi
unset VAL
```

### Bước 7 — Lưu 4 đầu ra ra file ngoài git để truyền sang bước `02`, `03`, `04`
Lưu sẵn các đầu ra của tầng `01` ra file `~/.hue_rag_01_outputs.env` (nằm ngoài cây git, quyền `600`) để các bước sau mở terminal mới chỉ cần `source` lại mà không gõ nhầm, đồng thời khoá quyền đọc hẹp cho `terraform.tfvars` và `terraform.tfstate`:

```bash
cd /home/minhhieu/hue_rag/deploy/01_nen_tang_va_bi_mat/terraform
chmod 600 terraform.tfvars terraform.tfstate* 2>/dev/null || true
install -m 600 /dev/null "$HOME/.hue_rag_01_outputs.env"
{
  printf 'THUNG=%s\n' "$(terraform output -raw artifact_bucket_name)"
  printf 'ECR_URL=%s\n' "$(terraform output -raw ecr_repository_url)"
  printf 'INSTANCE_PROFILE=%s\n' "$(terraform output -raw instance_profile_name)"
  printf 'ALERT_ARN=%s\n' "$(terraform output -raw alert_topic_arn)"
} > "$HOME/.hue_rag_01_outputs.env"
cat "$HOME/.hue_rag_01_outputs.env"
```

---

## 4. Đầu ra đúng phải thấy

- Cuối `terraform apply nen_tang.tfplan`:
  `Apply complete! Resources: 20 added, 0 changed, 0 destroyed.`
- `terraform output` in ra đủ `9` đầu ra:
  - `account_id`: mã 12 số tài khoản AWS
  - `alert_topic_arn`: `arn:aws:sns:ap-southeast-1:<account_id>:hue-rag-alerts`
  - `artifact_bucket_name`: `hue-rag-artifacts-<account_id>`
  - `aws_region`: `ap-southeast-1`
  - `ecr_repository_name`: `hue-rag-app`
  - `ecr_repository_url`: `<account_id>.dkr.ecr.ap-southeast-1.amazonaws.com/hue-rag-app`
  - `instance_profile_name`: `hue-rag-instance-profile`
  - `instance_role_name`: `hue-rag-instance-role`
  - `ssm_parameter_prefix`: `/hue-rag/prod`
- `git status --short .` không in ra dòng nào (chứng tỏ `terraform.tfvars` và `terraform.tfstate` không lọt vào git).

---

## 5. Lệnh tự kiểm tra PASS / FAIL

Chạy lần lượt các lệnh sau tại `/home/minhhieu/hue_rag/deploy/01_nen_tang_va_bi_mat/terraform`:

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1
cd /home/minhhieu/hue_rag/deploy/01_nen_tang_va_bi_mat/terraform

# 1. State khớp hạ tầng thật (PASS khi báo "No changes.")
terraform plan

# 2. Thùng S3 chặn công khai 4/4 (PASS khi cả 4 dòng là true)
THUNG=$(terraform output -raw artifact_bucket_name)
aws s3api get-public-access-block --bucket "$THUNG"

# 3. Kho ECR Private tồn tại và bật quét ảnh (PASS khi scanOnPush = true, mutability = IMMUTABLE)
aws ecr describe-repositories --repository-names hue-rag-app \
  --query 'repositories[0].[repositoryName,imageTagMutability,imageScanningConfiguration.scanOnPush]' --output text

# 4. Email SNS đã bấm xác nhận (PASS khi là ARN thật; FAIL nếu còn chữ "PendingConfirmation")
aws sns list-subscriptions-by-topic --topic-arn "$(terraform output -raw alert_topic_arn)" \
  --query 'Subscriptions[].SubscriptionArn' --output text

# 5. Ngân sách hue-rag-monthly đã dựng (PASS khi in "hue-rag-monthly  50")
ACCOUNT_ID=$(terraform output -raw account_id)
aws budgets describe-budget --account-id "$ACCOUNT_ID" --budget-name hue-rag-monthly \
  --query 'Budget.[BudgetName,BudgetLimit.Amount]' --output text

# 6. Tham số SSM đã tồn tại kiểu SecureString (KHÔNG in giá trị bí mật)
aws ssm describe-parameters \
  --parameter-filters "Key=Name,Option=BeginsWith,Values=/hue-rag/prod/" \
  --query 'Parameters[].[Name,Type,Tier]' --output text
```

---

## 6. Cách lùi, gỡ lỗi hay gặp & lệnh huỷ riêng tầng này

### Gỡ lỗi hay gặp

| Thấy gì | Vì sao | Làm gì |
|---|---|---|
| `No valid credential sources found` | Quên đặt `AWS_PROFILE` ở cửa sổ terminal mới | Chạy lại `export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1`. |
| `alert_email phải là một địa chỉ email hợp lệ` | Quên sửa giá trị mẫu hoặc gõ sai cú pháp email trong `terraform.tfvars` | Mở `terraform.tfvars` sửa lại đúng địa chỉ email. |
| `SNS list-subscriptions` vẫn hiện `PendingConfirmation` | Chưa bấm link xác nhận trong email, hoặc email rơi vào mục Spam | Tìm thư `AWS Notification - Subscription Confirmation`; sai email thì sửa `terraform.tfvars` rồi chạy `terraform plan` + `terraform apply` lại. |
| `Inconsistent dependency lock file` | Phiên bản provider trong `.terraform/` khác `.terraform.lock.hcl` | Chạy lại `terraform init` (không tự thêm `-upgrade`). |
| `BucketAlreadyExists` / `RepositoryAlreadyExistsException` | Tầng `01` từng được tạo nhưng mất file `terraform.tfstate` | Đừng đổi tên bừa; tìm lại file state cũ hoặc dùng `terraform import` / xoá tài nguyên cũ theo Guide 7. |

### Lệnh huỷ riêng tầng `01` (CHỈ chạy khi tầng `04` và `03` đã phá sạch)
*(Thứ tự ngược là bắt buộc: KHÔNG phá tầng `01` khi máy chủ `03` hoặc hệ thống giám sát `04` đang tồn tại. Trước khi phá tầng `01`, gắn tạm lại `HueRagBootstrapIAMAccess` vào nhóm `HueRagDeploy` để Terraform xoá được IAM role/instance profile, rồi gỡ sau khi xong.)*

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1
cd /home/minhhieu/hue_rag/deploy/01_nen_tang_va_bi_mat/terraform

# 1. Làm rỗng S3 (Terraform không xoá được thùng còn file)
THUNG=$(terraform output -raw artifact_bucket_name)
aws s3 rm "s3://$THUNG" --recursive

# 2. Xoá toàn bộ ảnh trên ECR (nếu đã đẩy ảnh ở Khâu 02)
DIGESTS=$(aws ecr list-images --repository-name hue-rag-app --query 'imageIds[*]' --output json)
[ "$DIGESTS" != "[]" ] && aws ecr batch-delete-image --repository-name hue-rag-app --image-ids "$DIGESTS" || true

# 3. Huỷ 20 tài nguyên Terraform tầng 01
terraform plan -destroy
terraform destroy

# 4. Xoá tối đa 6 tham số bí mật SSM (3 cơ bản + 3 tuỳ chọn A5; nằm ngoài Terraform)
for P in \
  /hue-rag/prod/OPENAI_API_KEY \
  /hue-rag/prod/SERPER_API_KEY \
  /hue-rag/prod/HUE_KHOA_THEO_DOI \
  /hue-rag/prod/OPENROUTER_API_KEY \
  /hue-rag/prod/HUE_FALLBACK_MODEL \
  /hue-rag/prod/HUE_CB_ENABLED; do
  aws ssm delete-parameter --name "$P" 2>/dev/null || true
done
```
