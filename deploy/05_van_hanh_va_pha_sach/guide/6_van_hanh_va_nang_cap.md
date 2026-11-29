# Guide 6 — Vận hành hằng ngày, nâng máy `t3a.large`, cập nhật/lùi bản & xử lý lỗi (`05_van_hanh_va_pha_sach`)

- **Vị trí trong bộ deploy:** Khâu `05` (vận hành thực tế suốt quá trình chấm đồ án). Guide trước: [`5_bat_giam_sat_va_kiem_tra.md`](../../04_giam_sat_va_quan_sat/guide/5_bat_giam_sat_va_kiem_tra.md). Guide kế: [`7_pha_sach_ha_tang.md`](./7_pha_sach_ha_tang.md).
- **Trạng thái kiểm chứng:** quy trình cập nhật/lùi bản và giữ nguyên volume đã được kiểm chứng ở local với Docker Compose; các lệnh nâng cấp từ ECR, đổi loại máy EC2 `t3a.medium` ↔ `t3a.large` và lịch EventBridge Scheduler cần xác nhận trực tiếp khi thao tác trên AWS thật.

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
Làm chủ mọi thao tác vận hành an toàn từ nay đến ngày bảo vệ (`12/01/2027`):
1. **Dừng tạm & bật lại làm ấm** máy chủ trước giờ bảo vệ.
2. **Đổi cấu hình máy `t3a.medium` (`4 GB`) ↔ `t3a.large` (`8 GB`)** trong tuần lễ chấm điểm chỉ bằng 1 dòng `terraform.tfvars`.
3. **Nâng cấp phiên bản mới qua ECR Private & lùi bản hỏng trong ~30 giây.**
4. **Bật / tắt chế độ tự dừng máy ban đêm `23:30` giờ Việt Nam** qua EventBridge Scheduler.
5. **Khoá mật khẩu tạm bằng Caddy (`basic_auth`)** khi cần giới hạn đúng giảng viên chấm bài truy cập.
6. **Xử lý nhanh mọi sự cố** theo bảng *"Thấy gì → Xem gì → Làm gì"*.

### Chi phí
- **Dừng tạm máy EC2:** ngừng trả tiền giờ máy (`$0,0472/h`), chỉ còn phí EBS `40 GB` + Elastic IP (`~$7,44/tháng`).
- **Nâng cấp lên `t3a.large` (`8 GB RAM`):** **`$0,0944 / giờ`** (tăng thêm `+$0,0472/h` ≈ `+$1,13/ngày`, rất nhẹ trong phần dư `~$32–36 USD` của gói `$100`).

### Điều kiện vào
- Hệ thống đã được dựng và kiểm tra đạt ở **Guide 3, 4, 5**.
- **Lưu ý quan trọng về kiến trúc RAM:** mọi cuộc trò chuyện, lịch đang chỉnh sửa (`CanonicalItinerary`), `lich_rev` và bộ đếm lượt nằm trong RAM của container `app`. Do đó **KHÔNG nâng cấp, restart container hoặc dừng/bật máy giữa lúc giảng viên đang thử nghiệm trên web**.

---

## 2. Đầu vào cần chép từ bước trước

Khởi tạo biến trên máy WSL ở đầu mỗi phiên làm việc:

```bash
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1
aws sts get-caller-identity --query 'Arn' --output text

cd /home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform
ID=$(terraform output -raw instance_id)
SITE=$(terraform output -raw sslip_domain)
echo "ID=$ID | SITE=$SITE"
```

Khi vào trong máy EC2 (`aws ssm start-session --target "$ID"`), luôn nạp 2 dòng viết tắt sau để thao tác gọn trong `/srv/hue`:

```bash
sudo -i
cd /srv/hue && set -a && . ./may.env && set +a
dc() { docker compose --env-file hue.env -f compose.yml "$@"; }
```

---

## 3. Từng lệnh chạy theo thứ tự (kèm giải thích vì sao)

### 3.1 Dừng tạm & Bật lại làm ấm trước buổi bảo vệ

**Dừng tạm** (khi không dùng trong vài ngày):
```bash
aws ec2 stop-instances --instance-ids "$ID"
aws ec2 wait instance-stopped --instance-ids "$ID"
aws ec2 describe-instances --instance-ids "$ID" --query 'Reservations[0].Instances[0].State.Name' --output text
```

**Bật lại & làm ấm** (khuyến nghị bật **trước giờ bảo vệ ít nhất 30 phút**; Docker tự khởi động cả 3 hộp khi máy lên):
```bash
aws ec2 start-instances --instance-ids "$ID"
aws ec2 wait instance-status-ok --instance-ids "$ID"
curl -s "https://$SITE/health"; echo
curl -s -N -X POST "https://$SITE/api/chat/stream" -H 'Content-Type: application/json' \
  -d '{"query": "Vé tham quan Đại Nội bao nhiêu?"}' | tail -c 1500
```
- *Vì sao:* IP tĩnh không đổi nên `sslip_domain` và chứng chỉ HTTPS trong volume `caddy_data` được giữ nguyên. Tuy nhiên `/health` không gọi model nên luôn phải thử kèm 1 câu hỏi thật và mở trình duyệt xếp thử 1 lịch 2 ngày.

---

### 3.2 Nâng / Hạ máy `t3a.medium` (`4 GB`) ↔ `t3a.large` (`8 GB`)
*(Giữ nguyên IP tĩnh, ổ đĩa EBS, `/srv/hue`, chứng chỉ HTTPS; chỉ mất khoảng 1–2 phút máy khởi động lại để đổi phần cứng.)*

1. Trên máy WSL, mở `terraform.tfvars` của Tầng `03`:
   ```bash
   cd /home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform
   nano terraform.tfvars
   ```
2. Sửa hoặc bỏ dấu `#` ở dòng `instance_type`:
   - Nâng cấp: `instance_type = "t3a.large"`
   - Hạ về tiết kiệm: `instance_type = "t3a.medium"`
3. Kiểm tra `plan` rồi áp dụng:
   ```bash
   terraform plan -out=doi_may.tfplan
   # ĐỌC KỸ: chỉ thấy "1 to change" (update in-place trên aws_instance.app), KHÔNG có "destroy" / "replace"
   terraform apply doi_may.tfplan
   rm -f doi_may.tfplan
   aws ec2 wait instance-status-ok --instance-ids "$ID"
   ```
   - *Lưu ý:* cả `t3a.medium` và `t3a.large` đều dùng `2 vCPU` (khác RAM `4 GB` → `8 GB` và baseline CPU credit cao hơn từ 20% lên 30%), nên giữ nguyên `HUE_OMP_THREADS=2` trong `hue.env` là tối ưu.

---

### 3.3 Nâng cấp phiên bản mới qua Amazon ECR Private & S3
*(Trước đó: chạy Guide 2 với commit mới để có `<sha_moi>` trên ECR và gói nhẹ trên S3.)*

Vào EC2 (`aws ssm start-session --target "$ID"` + 3 dòng ở mục 2) rồi chạy từng nhóm lệnh:

**Nhóm (1) — Sao lưu bản đang chạy vào `/srv/hue/truoc/` để lùi trong 30s:**
```bash
MOI=<7-ky-tu-sha-moi>
rm -rf truoc && mkdir -p truoc
cp -a compose.yml Caddyfile nap_chi_muc.sh keo_bi_mat_ssm.sh hue.env cau_hinh truoc/
ls truoc
```

**Nhóm (2) — Tải gói nhẹ mới từ S3, kiểm băm & kéo ảnh mới từ ECR (web vẫn phục vụ bản cũ):**
```bash
aws s3 cp "s3://$HUE_THUNG/$MOI/" . --recursive
sha256sum -c SHA256SUMS

ECR_REGISTRY=${HUE_ECR_REPO%%/*}
aws ecr get-login-password --region "$AWS_DEFAULT_REGION" | docker login --username AWS --password-stdin "$ECR_REGISTRY"
docker pull "${HUE_ECR_REPO}:${MOI}"
```

**Nhóm (3) — Cập nhật `hue.env` sang `<sha_moi>` & kiểm tra cấu hình + `11` file bảng:**
```bash
sed -i "s|^HUE_IMAGE=.*|HUE_IMAGE=${HUE_ECR_REPO}:${MOI}|; s|^HUE_GIT_SHA=.*|HUE_GIT_SHA=${MOI}|" hue.env
grep -n '^  provider:' cau_hinh/settings.yaml
docker run --rm --network none -v "$PWD/cau_hinh:/c:ro" --entrypoint sh "${HUE_ECR_REPO}:${MOI}" -c '
  cd /app/backend; t=0
  for f in $(grep -o "\.\./data/[^\"[:space:]]*" /c/settings.yaml | sort -u); do
    [ -e "$f" ] || { echo "THIEU: $f"; t=1; }
  done
  [ "$t" = 0 ] && echo "DU: 100% file bang khop"; exit $t'
```

**Nhóm (4) — Đổi bản, nạp chỉ mục mới, bật lại & kiểm tra `ops.preflight`:**
```bash
dc stop caddy app
bash keo_bi_mat_ssm.sh
bash nap_chi_muc.sh
dc up -d --wait
dc exec app python -m ops.preflight --profile aws --strict-demo --json
```

---

### 3.4 Lùi bản hỏng về bản trước trong ~30 giây
*(Ảnh cũ vẫn còn trong Docker cache của EC2; nếu gói mới không đổi chỉ mục thì gần như chỉ tráo lại file cấu hình và khởi động lại container.)*

Trong phiên root tại `/srv/hue` (đã có `dc` và `may.env`):

```bash
dc stop caddy app
cp -a truoc/compose.yml truoc/Caddyfile truoc/nap_chi_muc.sh truoc/keo_bi_mat_ssm.sh truoc/hue.env .
rm -rf cau_hinh && cp -a truoc/cau_hinh .
CU=$(grep '^HUE_GIT_SHA=' hue.env | cut -d= -f2)
echo "Dang lui ve ban: $CU"

# Nếu ảnh cũ lỡ bị xoá thì kéo lại ngay từ ECR:
docker image inspect "${HUE_ECR_REPO}:${CU}" >/dev/null 2>&1 || {
  ECR_REGISTRY=${HUE_ECR_REPO%%/*}
  aws ecr get-login-password --region "$AWS_DEFAULT_REGION" | docker login --username AWS --password-stdin "$ECR_REGISTRY"
  docker pull "${HUE_ECR_REPO}:${CU}"
}

# Tải lại snapshot tương ứng bản cũ từ S3 nếu chỉ mục đã đổi:
aws s3 cp "s3://$HUE_THUNG/$CU/qdrant.snapshot" .
bash nap_chi_muc.sh
dc up -d --wait
dc exec app python -m ops.preflight --profile aws --strict-demo --json
```

---

### 3.5 Bật / tắt tự dừng máy lúc `23:30` giờ Việt Nam (`EventBridge Scheduler`)
Mặc định `auto_stop_enabled = false` để web mở 24/7. Nếu bạn muốn máy tự tắt mỗi đêm lúc `23:30` (nhằm tiết kiệm khi ít dùng):

```bash
cd /home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform
nano terraform.tfvars
# Đặt: auto_stop_enabled = true   (hoặc false để tắt lịch)
terraform plan -out=lich_dung.tfplan
terraform apply lich_dung.tfplan
rm -f lich_dung.tfplan
```

---

### 3.6 Khoá tạm trang web bằng mật khẩu Caddy (`basic_auth`) cho buổi chấm
Nếu chỉ muốn giảng viên có tài khoản/mật khẩu mới vào được link `https://<sslip_domain>`:

Trong EC2 tại `/srv/hue`:
```bash
# 1. Tạo chuỗi băm bcrypt của mật khẩu (thay <mat_khau> bằng mật khẩu bạn chọn)
docker run --rm caddy:2.11.7 caddy hash-password --plaintext '<mat_khau>'

# 2. Mở Caddyfile, bỏ dấu # ở 3 dòng basic_auth và dán chuỗi băm $2a$... vừa in
nano /srv/hue/Caddyfile

# 3. Bắt buộc dùng --force-recreate để Caddy nạp Caddyfile mới
dc up -d --force-recreate caddy
```

*(Để mở khoá lại, thêm `#` lại trước 3 dòng `basic_auth` rồi chạy `dc up -d --force-recreate caddy`.)*

---

### 3.7 Đổi nhanh cấu hình trên máy chủ (không build lại ảnh)
- **Đổi `cau_hinh/settings.yaml`** (ví dụ tắt/bật 1 tính năng): sửa file rồi chạy `dc restart app` (~15s). *Lưu ý:* nếu bật lại `so_tay` hoặc `ho_so_chu_de`, kiểm tra lại `Caddyfile` vẫn còn dòng `@nen not path /api/chat/stream /api/so_tay /api/ho_so`.
- **Đổi biến trong `hue.env` hoặc đổi khoá trong `hue.khoa.env`** (sau khi cập nhật SSM và chạy `bash keo_bi_mat_ssm.sh`): bắt buộc dùng **`dc up -d app`** (lệnh `restart` KHÔNG nạp lại `env_file`).

---

## 4. Đầu ra đúng phải thấy

- **Dừng/Bật lại:** `State.Name` in `stopped` hoặc `running`, `/health` trả `{"status":"ok",...}` và câu hỏi thật trả lời đầy đủ có nguồn.
- **Đổi `t3a.medium` ↔ `t3a.large`:** `aws ec2 describe-instances --instance-ids "$ID" --query 'Reservations[0].Instances[0].InstanceType' --output text` in đúng loại máy mới; `elastic_ip` giữ nguyên.
- **Nâng cấp / Lùi bản:** `grep HUE_GIT_SHA /srv/hue/hue.env` khớp bản mong muốn và `ops.preflight --profile aws --strict-demo --json` đạt `exit_code: 0` (`7/7 OK`).
- **Caddy `basic_auth`:** `curl -s -o /dev/null -w '%{http_code}\n' "https://$SITE/"` trả về `401` khi chưa nhập mật khẩu, và `200` khi truyền `-u demo:<mat_khau>`.

---

## 5. Lệnh tự kiểm tra PASS / FAIL

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1

# 1. Kiểm tra loại máy, IP tĩnh & trạng thái từ WSL
aws ec2 describe-instances --instance-ids "$ID" \
  --query 'Reservations[0].Instances[0].[State.Name,InstanceType,PublicIpAddress]' --output text

# 2. Kiểm tra lịch tự dừng (in tên lịch nếu bật, hoặc rỗng nếu đang chạy 24/7)
aws scheduler list-schedules --name-prefix "hue-rag-" \
  --query 'Schedules[].[Name,State]' --output text

# 3. Kiểm tra trang sống và preflight sau mọi lần nâng cấp / đổi máy
curl -s "https://$SITE/health" && echo
aws ssm start-session --target "$ID" --document-name AWS-StartInteractiveCommand \
  --parameters '{"command":["sudo bash -lc \"cd /srv/hue && docker compose --env-file hue.env -f compose.yml exec -T app python -m ops.preflight --profile aws --strict-demo --json\""]}'
```

---

## 6. Cách lùi, gỡ lỗi hay gặp & lệnh huỷ riêng tầng này

### Bảng xử lý lỗi *"Thấy gì → Xem gì → Làm gì"*

| Thấy gì | Xem gì | Làm gì |
|---|---|---|
| `/health` báo `ok`, 3 hộp `healthy`, nhưng mọi câu hỏi trả `"Không thể tạo câu trả lời vào lúc này."` | Trang OpenAI (còn tiền / khoá chưa bị thu hồi?); `grep '^  provider:' /srv/hue/cau_hinh/settings.yaml` | Lỗi **"xanh giả"**: cập nhật lại khoá vào SSM (`/hue-rag/prod/OPENAI_API_KEY`) → trên EC2 chạy `bash keo_bi_mat_ssm.sh` → `dc up -d app`. |
| Câu nào cũng báo `"Hệ thống tra cứu tạm thời không khả dụng."` | `dc ps` và `dc logs --tail 50 app` (có lặp *"chờ Qdrant có collection…"*) | Nếu Qdrant tắt: `dc up -d --wait`; nếu chưa nạp chỉ mục hoặc lệch băm: chạy `bash nap_chi_muc.sh` rồi `dc restart app`. |
| Lỗi `409` *"Dữ liệu tra cứu cần được lập chỉ mục lại"* | Mã `<sha>` trong `hue.env` có khớp bản `qdrant.snapshot` đã nạp không | Chạy lại `bash nap_chi_muc.sh` bằng đúng gói của `<sha>` đang chạy (hoặc lùi bản theo mục 3.4). |
| Chữ không chạy dần mà hiện một cục mới ra | `grep -n flush_interval /srv/hue/Caddyfile` và `grep -n '@nen' /srv/hue/Caddyfile` | Khôi phục `Caddyfile` chuẩn từ S3 rồi chạy `dc up -d --force-recreate caddy` (`up -d caddy` đơn thuần không đọc lại file bind đổi inode). |
| Báo hết lượt `429` *"Bạn đã dùng hết số lượt hỏi hôm nay..."* | `grep HUE_LUOT /srv/hue/hue.env` | Nếu nhiều người dùng chung 1 mạng Wi-Fi phòng học (chung 1 IP public) bị đụng trần `50`: tăng `HUE_LUOT_MOI_NGAY` trong `hue.env` rồi chạy `dc up -d app`. |
| Trang chậm bất thường (`> 20s` cho câu đơn), RAM sát trần | Trên EC2: `docker stats --no-stream` và `free -m`; trên Dashboard `hue-rag-overview`: xem `mem_used_percent`, `swap_used_percent`, và `CPUCreditBalance` của `t3a.medium` | Nếu RAM chạm 85%+: chạy `dc restart app` (mất cuộc trò chuyện đang mở) hoặc nâng lên `t3a.large` theo mục 3.2; nếu `CPUCreditBalance` cạn do spam embedding liên tục, giảm nhịp hỏi hoặc tạm nâng `t3a.large`. |
| Sửa `cau_hinh/settings.yaml` làm hộp `app` chết không lên được | `dc logs --tail 50 app` | Phục hồi bản gốc từ ngay trong ảnh Docker: `docker run --rm --entrypoint cat $(grep '^HUE_IMAGE=' hue.env \| cut -d= -f2) /app/backend/config/settings.yaml > cau_hinh/settings.yaml` rồi `dc up -d app`. |
| Mở tab 2 bị mất lịch tab 1, hoặc F5 mất cuộc trò chuyện | Đối chiếu `guides/RUNBOOK_BAN_GIAO.md` mục 10 | Đây là hành vi thiết kế mặc định (trạng thái lưu trong RAM 1 tiến trình); khi bảo vệ đồ án thao tác trên **1 tab duy nhất** và không reload giữa phiên. |
| Ổ đĩa EC2 báo đầy (`disk_used_percent >= 80%`) | `docker image ls` và `df -h` trên EC2 | Xoá các ảnh Docker cũ hơn bản liền trước (`docker image rm <ecr_url>:<sha_cu>`) hoặc chạy `docker image prune` (cẩn thận không xoá ảnh đang chạy và ảnh lùi `truoc/`). |

### Nút khẩn cấp (khi nghi lộ khoá hoặc chi phí OpenAI bất thường)
1. **Khoá ngay trang web từ máy WSL (1 lệnh):** `aws ec2 stop-instances --instance-ids "$ID"`
2. **Thu hồi khoá OpenAI ngay lập tức:** vào `platform.openai.com` → project `hue-rag-deploy` → **API Keys** → xoá khoá (dừng EC2 không chặn được người đã cầm khoá API gọi trực tiếp OpenAI).

### Dọn dẹp định kỳ (khâu `05` chưa phá hạ tầng)
Sau khi bản mới chạy ổn định vài ngày, xoá bớt ảnh cũ trên EC2 để giữ đĩa thoáng, nhưng luôn **giữ lại tối thiểu ảnh đang chạy + 1 ảnh liền trước** để dự phòng lùi bản trong 30 giây. Khi bảo vệ đồ án xong hoàn toàn, chuyển sang [`7_pha_sach_ha_tang.md`](./7_pha_sach_ha_tang.md).
