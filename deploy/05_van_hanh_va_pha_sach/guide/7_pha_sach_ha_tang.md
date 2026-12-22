# Guide 7 — Phá sạch 100% hạ tầng AWS theo thứ tự ngược bắt buộc (`05_van_hanh_va_pha_sach`)

- **Vị trí trong bộ deploy:** Bước cuối cùng sau khi bảo vệ đồ án xong (hoặc sau buổi diễn tập muốn thu dọn hoàn toàn). Guide trước: [`6_van_hanh_va_nang_cap.md`](./6_van_hanh_va_nang_cap.md).
- **Trạng thái kiểm chứng:** script `deploy/05_van_hanh_va_pha_sach/scripts/kiem_tra_sach_tai_nguyen.sh` đã kiểm tra cú pháp (`bash -n`) và khớp tên mọi tài nguyên của các tầng `01`, `03`, `04`; chuỗi lệnh phá thực tế trên tài khoản AWS mới sẽ được kiểm chứng khi bạn dọn hạ tầng thật.

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
Gỡ bỏ triệt để **100%** tài nguyên đã tạo ở bộ `01 → 05` để tài khoản AWS trở về trạng thái `$0/tháng`, có bằng chứng kiểm chứng bằng lệnh AWS CLI (`kiem_tra_sach_tai_nguyen.sh` thoát mã `0`, không có dòng `[CON SOT]` hay `[UNKNOWN]`) và đối chiếu lại hoá đơn Cost Explorer ngày hôm sau. **Hệ thống chạy local trên máy WSL hoàn toàn không bị đụng tới.**

### Thứ tự phá NGƯỢC BẮT BUỘC
**`Dừng CW Agent trên EC2 → Tầng 04 (Giám sát) → Tầng 03 (Máy chủ & Mạng) → Làm rỗng S3 & ECR → Tầng 01 (Nền tảng) → Xoá tham số SSM → Kiểm sạch bằng script → Dọn IAM, khoá OpenAI & đối chiếu Billing`**

- *Vì sao tuyệt đối không phá ngược thứ tự này:*
  - Nếu chưa dừng CloudWatch Agent trên EC2 trước khi phá tầng `04`, agent vẫn giữ quyền `logs:CreateLogGroup` và có thể **tự tạo lại** Log Group `/hue-rag/prod/application` ngay sau khi Terraform vừa xoá!
  - Tầng `04` trỏ tới `instance_id` (tầng `03`) và `alert_topic_arn` (tầng `01`).
  - Tầng `03` gắn trực tiếp `hue-rag-instance-profile` của tầng `01`. Nếu phá `01` trước, máy EC2 vẫn chạy tính tiền nhưng mất quyền vào SSM Session Manager.
  - Terraform cố ý không ép xoá thùng S3 hay repo ECR khi còn dữ liệu bên trong nên phải làm rỗng (và kiểm thật không sót `failures`) trước khi `destroy` tầng `01`.
  - Phải giữ nguyên profile `hue-rag-deploy` hoạt động cho tới khi `kiem_tra_sach_tai_nguyen.sh` chạy xong (`exit 0`).

### Chi phí
- Phá sạch đưa mọi chi phí AWS về **`$0`**. (Lưu ý: nếu chỉ muốn tạm nghỉ dài ngày mà giữ lại gói ảnh/cấu hình, chỉ cần làm **Bước 0 dừng agent + Bước 1 phá `04` + Bước 2 phá `03`** rồi dừng lại — tầng `01` chỉ tốn vài xu lưu trữ S3/ECR mỗi tháng.)

### Điều kiện vào
- Đã hoàn tất việc bảo vệ/chấm điểm đồ án và **đã lưu lại toàn bộ ảnh chụp màn hình, số liệu Dashboard hoặc log cần cho báo cáo** (phá tầng `04` và `03` sẽ xoá mất log CloudWatch và dữ liệu trên đĩa EC2).
- Còn nguyên 3 file `terraform.tfstate` tại `04`, `03` và `01` (không xoá tay trước khi phá xong).
- Hồ sơ `hue-rag-deploy` vẫn hoạt động và bạn đăng nhập được vào Root user để kiểm tra Billing / dọn IAM cuối cùng.

---

## 2. Đầu vào cần chép từ bước trước

Ghi lại `EXPECTED_ACCOUNT_ID`, `HUE_SSM_PREFIX`, `THUNG`, `ID`, `SITE` và `LOG_GROUP` từ output Terraform **trước khi phá** và đối chiếu khớp với `aws sts get-caller-identity` (vì sau khi `terraform destroy`, không còn output để hỏi nữa; truyền `EXPECTED_ACCOUNT_ID` và `HUE_SSM_PREFIX` vào script kiểm sạch để không bao giờ kiểm nhầm tài khoản hay prefix):

```bash
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1
export AWS_DEFAULT_REGION=ap-southeast-1

GOC=/home/minhhieu/hue_rag/deploy
EXPECTED_ACCOUNT_ID=$(terraform -chdir="$GOC/01_nen_tang_va_bi_mat/terraform" output -raw account_id)
HUE_SSM_PREFIX=$(terraform -chdir="$GOC/01_nen_tang_va_bi_mat/terraform" output -raw ssm_parameter_prefix)
CURRENT_ACCOUNT=$(aws sts get-caller-identity --query 'Account' --output text)
[ "$CURRENT_ACCOUNT" = "$EXPECTED_ACCOUNT_ID" ] || {
  echo "LOI: dang o nham tai khoan AWS ($CURRENT_ACCOUNT != $EXPECTED_ACCOUNT_ID)" >&2
  exit 1
}
aws sts get-caller-identity --query '[Account,Arn]' --output text

THUNG=$(terraform -chdir="$GOC/01_nen_tang_va_bi_mat/terraform" output -raw artifact_bucket_name)
ID=$(terraform -chdir="$GOC/03_mang_va_may_chu/terraform" output -raw instance_id 2>/dev/null || true)
SITE=$(terraform -chdir="$GOC/03_mang_va_may_chu/terraform" output -raw sslip_domain 2>/dev/null || true)
LOG_GROUP=$(terraform -chdir="$GOC/04_giam_sat_va_quan_sat/terraform" output -raw log_group_name 2>/dev/null || echo "${HUE_SSM_PREFIX%/}/application")
echo "EXPECTED_ACCOUNT_ID=$EXPECTED_ACCOUNT_ID | HUE_SSM_PREFIX=$HUE_SSM_PREFIX | THUNG=$THUNG | ID=$ID | SITE=$SITE | LOG_GROUP=$LOG_GROUP"
```

---

## 3. Từng lệnh chạy theo thứ tự (kèm giải thích vì sao)

*(Dùng `terraform -chdir=...` cho mọi lệnh để tránh rủi ro `cd` lỗi làm chạy nhầm ở thư mục trước. Đọc kỹ output của từng `plan -destroy` trước khi gõ `yes`, chắc chắn mọi tài nguyên đều mang tiền tố `hue-rag-` hoặc `/hue-rag/`.)*

### Bước 0 — BẮT BUỘC: Dừng & tắt tự khởi động CloudWatch Agent trên EC2 (`disable --now`) trước khi phá Tầng `04`
*(Nếu chỉ `stop` mà không `disable`, hoặc bỏ qua bước này, dịch vụ agent vẫn được bật sẵn từ lúc `fetch-config -s` và có thể tự lên lại khi reboot hoặc tạo lại Log Group `/hue-rag/prod/application` sau khi Terraform xoá.)*

Nếu EC2 `$ID` đang ở trạng thái `running` (kiểm tra bằng `aws ec2 describe-instances --instance-ids "$ID" --query 'Reservations[0].Instances[0].State.Name' --output text`), vào phiên SSM và chạy `systemctl disable --now`:

```bash
aws ssm start-session --target "$ID"
# --- Bên trong phiên EC2, chạy tiếp: ---
# sudo systemctl disable --now amazon-cloudwatch-agent
# sudo systemctl is-active amazon-cloudwatch-agent || true
# sudo systemctl is-enabled amazon-cloudwatch-agent || true
# exit
```

*(Bắt buộc thấy cả **`inactive`** lẫn **`disabled`** rồi mới thoát phiên về máy WSL.)*

### Bước 1 — Phá Tầng `04` (`04_giam_sat_va_quan_sat` — `17` tài nguyên)
```bash
terraform -chdir="$GOC/04_giam_sat_va_quan_sat/terraform" plan -destroy
# ĐỌC: Plan: 0 to add, 0 to change, 17 to destroy.
terraform -chdir="$GOC/04_giam_sat_va_quan_sat/terraform" destroy
```
*(Gõ `yes` khi được hỏi xác nhận.)*

### Bước 2 — Phá Tầng `03` (`03_mang_va_may_chu` — `12–14` tài nguyên)
*(Lưu ý: vì `hue-rag-scheduler-role` đã dời về tầng `01`, Bước 2 không cần gắn lại `HueRagBootstrapIAMAccess` ngay cả khi bạn bật cặp lịch `auto_stop_enabled` / `auto_start_enabled`.)*

```bash
terraform -chdir="$GOC/03_mang_va_may_chu/terraform" plan -destroy
# ĐỌC: Plan: 0 to add, 0 to change, 14 to destroy. (mặc định bật cả 2 lịch; 13 nếu bật 1 lịch; 12 nếu tắt cả 2 lịch)
terraform -chdir="$GOC/03_mang_va_may_chu/terraform" destroy
```

Kiểm tra ngay lập tức máy EC2, Elastic IP, **EBS Volume** và Log Group đã sạch (Elastic IP nếu còn treo dù không gắn máy vẫn tính `$0,005/giờ`; ổ EBS nếu sót sẽ vẫn tính phí lưu trữ):

```bash
aws ec2 describe-instances --filters "Name=tag:Project,Values=hue-rag" \
  --query 'Reservations[].Instances[].[InstanceId,State.Name]' --output text
aws ec2 describe-addresses --filters "Name=tag:Project,Values=hue-rag" \
  --query 'Addresses[].[PublicIp,AllocationId]' --output text
aws ec2 describe-volumes --filters "Name=tag:Project,Values=hue-rag" \
  --query 'Volumes[].[VolumeId,State]' --output text
aws logs describe-log-groups --log-group-name-prefix "${LOG_GROUP%/*}" \
  --query 'logGroups[].logGroupName' --output text
```
*(Mong: `describe-instances` rỗng hoặc chỉ hiện `terminated`; `describe-addresses`, `describe-volumes` và `describe-log-groups` **bắt buộc rỗng hoàn toàn**.)*

### Bước 3 — Tải sao lưu góp ý về máy, rồi làm rỗng thùng S3 & kho ECR Private (bắt buộc trước Bước 4, kiểm lỗi thật)
```bash
# 0. BẮT BUỘC: tải toàn bộ bản sao lưu góp ý 0-PII (`feedback-backups/`) về máy WSL trước khi xóa thùng S3
mkdir -p ~/hue_feedback_backups
aws s3 sync "s3://$THUNG/feedback-backups/" ~/hue_feedback_backups/

# 1. Làm rỗng thùng S3, kiểm mảnh upload dở & object versions (nếu từng bật versioning)
aws s3 rm "s3://$THUNG" --recursive
aws s3 ls "s3://$THUNG/" --recursive --summarize
aws s3api list-multipart-uploads --bucket "$THUNG" --query 'Uploads[].[Key,UploadId]' --output text
aws s3api list-object-versions --bucket "$THUNG" --query '[Versions[].{Key:Key,VersionId:VersionId},DeleteMarkers[].{Key:Key,VersionId:VersionId}]' --output json

# 2. Xoá toàn bộ ảnh trong repo ECR hue-rag-app (theo lô <= 100 ảnh, kiểm thật trường `failures`)
while :; do
  BATCH=$(aws ecr list-images --repository-name hue-rag-app --max-items 100 --query 'imageIds[*]' --output json)
  [ "$BATCH" = "[]" ] && break
  RESP=$(aws ecr batch-delete-image --repository-name hue-rag-app --image-ids "$BATCH" --output json)
  echo "$RESP" | grep -q '"failures": \[\]' || { echo "LOI xoa ECR: $RESP" >&2; exit 1; }
done
aws ecr list-images --repository-name hue-rag-app --query 'imageIds[*]' --output json
```

*(Nếu `list-multipart-uploads` có in `<Key> <UploadId>`, chạy `aws s3api abort-multipart-upload --bucket "$THUNG" --key "<Key>" --upload-id "<UploadId>"`. Nếu `list-object-versions` có đối tượng cũ, xoá từng `Key`/`VersionId` qua `aws s3api delete-object` trước khi sang Bước 4.)*

### Bước 4 — Phá Tầng `01` (`01_nen_tang_va_bi_mat` — 20 tài nguyên)
*(Trước khi chạy Bước 4: vào AWS Console bằng Root user → IAM → User groups → `HueRagDeploy` → gắn tạm lại **`HueRagBootstrapIAMAccess`** để Terraform xoá được `hue-rag-instance-role`, `hue-rag-scheduler-role` và `hue-rag-instance-profile`.)*

```bash
terraform -chdir="$GOC/01_nen_tang_va_bi_mat/terraform" plan -destroy
# ĐỌC: Plan: 0 to add, 0 to change, 20 to destroy.
terraform -chdir="$GOC/01_nen_tang_va_bi_mat/terraform" destroy
```

### Bước 5 — Xoá các tham số bí mật SSM theo đúng `$HUE_SSM_PREFIX` (`3` cơ bản + `3` tuỳ chọn A5; chỉ bỏ qua `ParameterNotFound`, không nuốt lỗi mạng/quyền)
```bash
SSM_BASE=${HUE_SSM_PREFIX%/}
for KEY in OPENAI_API_KEY SERPER_API_KEY HUE_KHOA_THEO_DOI OPENROUTER_API_KEY HUE_FALLBACK_MODEL HUE_CB_ENABLED; do
  P="${SSM_BASE}/${KEY}"
  if ERR=$(aws ssm delete-parameter --name "$P" 2>&1); then
    echo "Da xoa: $P"
  elif printf '%s' "$ERR" | grep -q 'ParameterNotFound'; then
    echo "Khong ton tai (bo qua): $P"
  else
    echo "LOI xoa SSM $P: $ERR" >&2
    exit 1
  fi
done
```

### Bước 6 — Chạy script kiểm chứng sạch 100% ở `ap-southeast-1`
*(Truyền đủ `EXPECTED_ACCOUNT_ID` và `HUE_SSM_PREFIX` đã lấy từ output Tầng `01` ở Mục 2 để đối chiếu đúng tài khoản và đúng nhánh SSM/Log Group; nếu từng đổi prefix từ nhánh cũ sang nhánh mới, chạy thêm 1 lần với nhánh cũ để kiểm không sót tham số cũ.)*

```bash
cd /home/minhhieu/hue_rag
EXPECTED_ACCOUNT_ID="$EXPECTED_ACCOUNT_ID" HUE_SSM_PREFIX="$HUE_SSM_PREFIX" \
  bash deploy/05_van_hanh_va_pha_sach/scripts/kiem_tra_sach_tai_nguyen.sh
```

- *Vì sao:* `"Destroy complete!"` chỉ nói Terraform đã xoá những gì ghi trong state. Script này hỏi trực tiếp AWS API trên tất cả **`17` mục kiểm** (`Tag Project=hue-rag`, EC2, EIP, EBS, VPC, SG, ECR, S3, SSM theo `$HUE_SSM_PREFIX`, CW Logs theo `$HUE_SSM_PREFIX`, CW Alarms, CW Dashboards, Budgets, SNS, Scheduler, IAM Roles & IAM Instance Profiles):
  - Thoát **`0`**: `SẠCH 100%` (mọi mục đều `[OK] ... 0`).
  - Thoát **`1`**: tài khoản sai (`EXPECTED_ACCOUNT_ID` lệch) hoặc còn tài nguyên thật (`[CON SOT]`) và không có lỗi probe → xử lý nốt theo mục 6.
  - Thoát **`2`**: lỗi `sts get-caller-identity` hoặc có bất kỳ lệnh kiểm tra nào lỗi API/quyền/mạng (`[UNKNOWN]`) — **`UNKNOWN` luôn ưu tiên thoát `2` trước `1`**, tuyệt đối **không được coi là sạch**, phải sửa lỗi truy vấn và chạy lại trước khi dọn IAM user!

### Bước 7 — Dọn thứ ngoài AWS CLI & Đối chiếu Billing sau 24 giờ
*(Lưu ý: xoá AWS Budgets chỉ là xoá cảnh báo ngân sách, không xoá chi phí đã phát sinh trước đó; đối chiếu Cost Explorer sau cửa sổ cập nhật 24 giờ là phép kiểm độc lập cuối cùng.)*
1. **Thu hồi khoá OpenAI (và OpenRouter nếu đã bật A5) của bản deploy:** vào `https://platform.openai.com` → project `hue-rag-deploy` → **API Keys** → xoá khoá (không cần xoá số dư trả trước chung của tài khoản OpenAI); nếu từng nạp `OPENROUTER_API_KEY`, vào `https://openrouter.ai/settings/keys` thu hồi luôn khoá OpenRouter của bản deploy.
2. **Dọn người dùng IAM `hue-rag-deploy` (bằng Root user trên AWS Console — CHỈ làm sau khi Bước 6 thoát mã `0`):**
   - IAM → Users → `hue-rag-deploy` → Security credentials → **Deactivate** (và **Delete** sau khi kiểm tra hoá đơn sạch) Access Key.
   - Xoá User `hue-rag-deploy` → Group `HueRagDeploy` → 2 Policy `HueRagDeployAccess` và `HueRagBootstrapIAMAccess`.
   - Trên máy WSL: xoá khối `[hue-rag-deploy]` trong `~/.aws/credentials`, `[profile hue-rag-deploy]` trong `~/.aws/config`, và `rm -f "$HOME/.hue_rag_01_outputs.env"`.
3. **Soát lại mọi vùng trên AWS Console & đối chiếu Billing (bằng Root user):**
   - Tìm **Tag Editor** (Resource Groups) → chọn **All regions**, Resource types **All**, Tag `Project = hue-rag` → **Search resources** → phải trả về `0` tài nguyên (và kiểm tra mục **EC2 → Snapshots / AMIs / Recycle Bin** nếu từng tạo thủ công).
   - Chờ **24 giờ sau khi phá** (qua cửa sổ cập nhật dữ liệu chi phí), mở **Billing and Cost Management → Cost Explorer** (chọn `Daily`, `Group by: Service` và `Region`): từ ngày hôm sau trở đi, chi phí phát sinh mới phải bằng **`$0`** (chỉ còn tiền trong đúng ngày chạy phá là bình thường).
4. **Dọn file state & file tạm trên máy WSL (sau khi mọi kiểm tra đều sạch):**
   ```bash
   rm -f "$GOC"/01_nen_tang_va_bi_mat/terraform/terraform.tfstate* \
         "$GOC"/01_nen_tang_va_bi_mat/terraform/terraform.tfvars \
         "$GOC"/03_mang_va_may_chu/terraform/terraform.tfstate* \
         "$GOC"/03_mang_va_may_chu/terraform/terraform.tfvars \
         "$GOC"/04_giam_sat_va_quan_sat/terraform/terraform.tfstate* \
         "$GOC"/04_giam_sat_va_quan_sat/terraform/terraform.tfvars
   rm -rf "$GOC"/*/terraform/.terraform
   rm -rf "$HOME"/hue_goi_*
   ```
   *(Giữ nguyên các file `.terraform.lock.hcl` vì chúng nằm trong git.)*

---

## 4. Đầu ra đúng phải thấy

- `04`: `Destroy complete! Resources: 17 destroyed.`
- `03`: `Destroy complete! Resources: 14 destroyed.` (mặc định; `13 destroyed.` nếu bật 1 lịch, `12 destroyed.` nếu tắt cả 2 lịch)
- `01`: `Destroy complete! Resources: 20 destroyed.`
- `kiem_tra_sach_tai_nguyen.sh`: mọi dòng đều hiện **`[OK] ... 0`**, không có `[CON SOT]` hay `[UNKNOWN]`, và kết thúc bằng mã thoát **`0`**:
  `SẠCH 100%: không còn tài nguyên hue-rag nào sót lại ở ap-southeast-1 ...`
- Nếu thử `curl -m 5 "https://$SITE/health"`, kết nối không còn phản hồi (timeout / `000`).

---

## 5. Lệnh tự kiểm tra PASS / FAIL

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1

# 1. Chạy script kiểm sạch tổng quát (PASS chỉ khi exit code = 0; 1 = còn sót/lệch account; 2 = UNKNOWN ưu tiên trước 1)
EXPECTED_ACCOUNT_ID="$EXPECTED_ACCOUNT_ID" HUE_SSM_PREFIX="$HUE_SSM_PREFIX" \
  bash /home/minhhieu/hue_rag/deploy/05_van_hanh_va_pha_sach/scripts/kiem_tra_sach_tai_nguyen.sh && echo "PASS: SACH 100%" || echo "FAIL: xem ma thoat (1=CON SOT, 2=UNKNOWN)"

# 2. Kiểm tra địa chỉ web cũ đã tắt hẳn (PASS khi trả về 000)
[ -n "$SITE" ] && curl -m 5 -s -o /dev/null -w 'HTTPS status: %{http_code} (PASS neu 000)\n' "https://$SITE/health" || true

# 3. Kiểm tra git tree sạch (PASS khi không in file nào trong deploy/)
git -C /home/minhhieu/hue_rag status --short deploy/
```

---

## 6. Cách lùi, gỡ lỗi hay gặp & lệnh huỷ riêng tầng này

### Gỡ lỗi hay gặp

| Thấy gì | Vì sao | Làm gì |
|---|---|---|
| Bước 4 báo `BucketNotEmpty` hoặc `RepositoryNotEmptyException` | Thùng S3 còn file/multipart upload hoặc ECR còn ảnh | Quay lại Bước 3 làm rỗng S3 + xoá hết ảnh ECR rồi chạy lại `terraform destroy` ở tầng `01`. |
| Lỡ phá Tầng `01` TRƯỚC khi phá Tầng `03`/`04` | Chạy nhầm thứ tự | **Không dựng lại `01`**: chạy `terraform destroy` ở Tầng `04` và `03` ngay (không cần vào EC2 hay dùng role của `01`), rồi chạy lại `terraform destroy` ở `01` cho phần còn dở và chạy `kiem_tra_sach_tai_nguyen.sh`. |
| `Still destroying...` treo lâu ở VPC / Internet Gateway | AWS chờ trả Elastic IP và ENI của máy EC2 trước khi xoá IGW | Kiên nhẫn chờ 2–3 phút, không nhấn `Ctrl+C` ngắt ngang. |
| `kiem_tra_sach_tai_nguyen.sh` báo `[CON SOT]` ở Elastic IPs hoặc EBS Volumes | Lần `destroy` trước bị đứt giữa chừng | Dùng đúng ID in ra để xoá: `aws ec2 release-address --allocation-id <eipalloc-...>` hoặc `aws ec2 delete-volume --volume-id <vol-...>`. |
| Mất file `terraform.tfstate` trước khi kịp `destroy` | Lỡ xoá nhầm file state ở máy WSL | Không chạy `apply` lại; dùng danh sách của `kiem_tra_sach_tai_nguyen.sh` + Tag Editor trên AWS Console (Root user) xoá tay đúng theo thứ tự `04 → 03 → rỗng S3/ECR → 01`. |
| Cost Explorer ngày hôm sau vẫn thấy dòng nhỏ của `EC2 - Other` / `VPC` | Elastic IP chưa release hoặc ổ EBS còn `available` | Chạy `aws ec2 describe-addresses` và `aws ec2 describe-volumes` (không lọc thẻ) để kiểm tra và giải phóng ngay. |

### Muốn dựng lại sau khi đã phá sạch
Khi cần dựng lại từ đầu cho một đợt demo mới:
- Nếu đã xoá IAM user `hue-rag-deploy` và khoá OpenAI → bắt đầu lại từ **Guide 0 → 1 → 2 → 3 → 4 → 5**.
- Nếu chỉ mới phá `04` + `03` (giữ nguyên Tầng `01` và gói trên ECR/S3) → bắt đầu lại từ **Guide 3 → 4 → 5**.
