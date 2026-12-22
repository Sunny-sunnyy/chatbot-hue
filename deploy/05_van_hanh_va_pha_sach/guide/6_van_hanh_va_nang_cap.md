# Guide 6 — Vận hành hằng ngày, nâng máy `m7i-flex.xlarge`, cập nhật/lùi bản & xử lý lỗi (`05_van_hanh_va_pha_sach`)

- **Vị trí trong bộ deploy:** Khâu `05` (vận hành thực tế suốt quá trình chấm đồ án). Guide trước: [`5_bat_giam_sat_va_kiem_tra.md`](../../04_giam_sat_va_quan_sat/guide/5_bat_giam_sat_va_kiem_tra.md). Guide kế: [`7_pha_sach_ha_tang.md`](./7_pha_sach_ha_tang.md).
- **Trạng thái kiểm chứng:** quy trình cập nhật/lùi bản và giữ nguyên volume đã được kiểm chứng ở local với Docker Compose; các lệnh nâng cấp từ ECR, đổi loại máy EC2 `m7i-flex.large` ↔ `m7i-flex.xlarge` và lịch EventBridge Scheduler cần xác nhận trực tiếp khi thao tác trên AWS thật.

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
Làm chủ mọi thao tác vận hành an toàn từ nay đến ngày bảo vệ (`09/01/2027`):
1. **Dừng tạm & bật lại làm ấm** máy chủ trước giờ bảo vệ.
2. **Đổi cấu hình máy `m7i-flex.large` (`8 GiB`, Pha 1) ↔ `m7i-flex.xlarge` (`16 GiB`, Pha 2)** trong tuần lễ chấm điểm chỉ bằng 1 dòng `terraform.tfvars`.
3. **Nâng cấp phiên bản mới qua Amazon ECR Private (stage theo SHA trước khi chuyển, không mất mật khẩu) & lùi bản hỏng.**
4. **Bật / tắt chế độ tự dừng máy ban đêm `23:30` giờ Việt Nam** qua EventBridge Scheduler.
5. **Tắt mật khẩu mở cửa tự do sát ngày demo (~1 phút) và bật khoá lại (~1 phút)** trên `/srv/hue/config/auth.caddy`.
6. **Xử lý nhanh mọi sự cố** theo bảng *"Thấy gì → Xem gì → Làm gì"*.

### Chi phí
- **Dừng tạm máy EC2:** ngừng trả tiền giờ máy (Pha 1 `m7i-flex.large` `$0,1197/h`), chỉ còn phí đĩa EBS `50 GB` `gp3` + Elastic IP.
- **Nâng cấp lên `m7i-flex.xlarge` (`4 vCPU, 16 GiB RAM`, Pha 2 24/7):** **`$0,2394 / giờ`** tại `ap-southeast-1` (tăng thêm `+$0,1197/h` so với `m7i-flex.large`).

### Điều kiện vào
- Hệ thống đã được dựng và kiểm tra đạt ở **Guide 3, 4, 5**.
- **Lưu ý quan trọng về trạng thái & SQLite WAL:** khi bật `HUE_STATE_DB_PATH` (`/app/state/hue_state.sqlite3` gắn từ `/srv/hue/state`), lịch sử `trace_logs` và trạng thái bền vững được ghi xuống SQLite WAL. Tuy nhiên kết nối SSE đang chảy và bộ đếm lượt rate-limit vẫn nằm trong RAM của 1 tiến trình `app`. Do đó **KHÔNG nâng cấp, restart container hoặc dừng/bật máy giữa lúc giảng viên đang thử nghiệm trên web**.

---

## 2. Đầu vào cần chép từ bước trước

Khởi tạo biến trên máy WSL ở đầu mỗi phiên làm việc:

```bash
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1
export AWS_DEFAULT_REGION=ap-southeast-1
aws sts get-caller-identity --query '[Account,Arn]' --output text

ID=$(terraform -chdir=/home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform output -raw instance_id)
SITE=$(terraform -chdir=/home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform output -raw sslip_domain)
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

**Bật lại & làm ấm** (khuyến nghị bật **trước giờ bảo vệ ít nhất 30 phút**; Docker tự khởi động cả 3 hộp khi máy lên; dùng `-u "$AUTH_USER"` để `curl` hỏi mật khẩu tương tác nếu đang khoá cửa vào, hoặc bỏ `-u "$AUTH_USER"` nếu vừa mở cửa tự do ở mục 3.6):
```bash
aws ec2 start-instances --instance-ids "$ID"
aws ec2 wait instance-status-ok --instance-ids "$ID"
read -r -p "Nhap ten dang nhap cua vao [mac dinh: demo]: " AUTH_USER
AUTH_USER=${AUTH_USER:-demo}
curl -s -u "$AUTH_USER" "https://$SITE/health"; echo
curl -s -N -u "$AUTH_USER" -X POST "https://$SITE/api/chat/stream" -H 'Content-Type: application/json' \
  -d '{"query": "Vé tham quan Đại Nội bao nhiêu?"}'
echo
```
- *Vì sao:* IP tĩnh không đổi nên `sslip_domain` và chứng chỉ HTTPS trong volume `caddy_data` được giữ nguyên. Tuy nhiên `/health` không gọi model nên luôn phải thử kèm 1 câu hỏi thật và mở trình duyệt xếp thử 1 lịch 2 ngày.

---

### 3.2 Nâng / Hạ máy `m7i-flex.large` (`8 GiB`) ↔ `m7i-flex.xlarge` (`16 GiB`)
*(Giữ nguyên IP tĩnh, ổ đĩa EBS, `/srv/hue`, chứng chỉ HTTPS; chỉ mất khoảng 1–2 phút máy khởi động lại để đổi phần cứng.)*

1. Trên máy WSL, mở `terraform.tfvars` của Tầng `03`:
   ```bash
   cd /home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform
   nano terraform.tfvars
   ```
2. Sửa hoặc bỏ dấu `#` ở dòng `instance_type`:
   - Nâng cấp: `instance_type = "m7i-flex.xlarge"`
   - Hạ về tiết kiệm: `instance_type = "m7i-flex.large"`
3. Kiểm tra `plan` rồi áp dụng:
   ```bash
   terraform plan -out=doi_may.tfplan
   # ĐỌC KỸ: chỉ thấy "1 to change" (update in-place trên aws_instance.app), KHÔNG có "destroy" / "replace"
   terraform apply doi_may.tfplan
   rm -f doi_may.tfplan
   aws ec2 wait instance-status-ok --instance-ids "$ID"
   ```
   - *Lưu ý:* sau khi đổi phần cứng, cập nhật đồng bộ `/srv/hue/hue.env` trên EC2 rồi chạy **`dc up -d`** (áp lại cả `app` lẫn `qdrant`, vì `restart` không nạp lại `hue.env` và `HUE_QDRANT_MEM_LIMIT` thuộc hộp `qdrant`):
     - **Pha 1 (`m7i-flex.large`, `2 vCPU, 8 GiB`):** `hue.env` đặt `HUE_OMP_THREADS=2`, `HUE_APP_MEM_LIMIT=4500m`, `HUE_QDRANT_MEM_LIMIT=1536m`, `HUE_RERANK_POOL=12` (PA1, nới `p95` `260 → ~400 ms`); `terraform.tfvars` giữ `auto_stop_enabled = true`, `auto_start_enabled = true`.
     - **Pha 2 (`m7i-flex.xlarge`, `4 vCPU, 16 GiB`, chạy 24/7):** `hue.env` đặt `HUE_OMP_THREADS=4`, `HUE_APP_MEM_LIMIT=9000m`, `HUE_QDRANT_MEM_LIMIT=3072m`, `HUE_RERANK_POOL=20`; `terraform.tfvars` đặt `auto_stop_enabled = false`, `auto_start_enabled = false`.

---

### 3.3 Nâng cấp phiên bản mới qua Amazon ECR Private & S3 (stage theo SHA trước khi chuyển)
*(Trước đó: chạy Guide 2 với commit mới để có `<sha_moi>` trên ECR và gói nhẹ trên S3. Tệp mật khẩu `/srv/hue/config/auth.caddy` nằm ngoài thư mục gói nên được giữ nguyên 100% qua mọi lần nâng cấp.)*

Vào EC2 (`aws ssm start-session --target "$ID"` + 3 dòng ở mục 2) rồi chạy từng nhóm lệnh (mỗi nhóm bọc trong `( set -euo pipefail; ... )` — nếu tải S3 hoặc kiểm băm lỗi sẽ dừng ngay trước khi dừng bản cũ và giữ nguyên thư mục stage để kiểm tra):

**Nhóm (1) — Nhập và kiểm định dạng SHA hex, tải gói vào `/srv/hue/stage/$MOI`, kiểm bảng kê `SHA256SUMS` & kéo ảnh mới (web vẫn đang phục vụ bản cũ):**
```bash
read -r -p "Nhap 7 ky tu SHA moi: " MOI
case "$MOI" in
  *[!0-9a-f]*|"") echo "LOI: MOI phai la chuoi hex khong rong"; exit 1 ;;
esac
[ "${#MOI}" -ge 7 ] || { echo "LOI: MOI toi thieu 7 ky tu"; exit 1; }
STAGE="/srv/hue/stage/$MOI"

(
  set -euo pipefail
  rm -rf "$STAGE" && mkdir -p "$STAGE"
  aws s3 cp "s3://$HUE_THUNG/$MOI/" "$STAGE/" --recursive
  ( cd "$STAGE" && sha256sum -c SHA256SUMS )

  ECR_REGISTRY=${HUE_ECR_REPO%%/*}
  aws ecr get-login-password --region "$AWS_DEFAULT_REGION" | docker login --username AWS --password-stdin "$ECR_REGISTRY"
  docker pull "${HUE_ECR_REPO}:${MOI}"
  echo "OK Nhom (1): da stage va pull xong ${MOI}"
)
```

**Nhóm (2) — Kiểm tra cấu hình + đủ `11` file dữ liệu trong ảnh mới (vẫn chưa chạm bản đang chạy):**
```bash
(
  set -euo pipefail
  docker run --rm --network none -v "$STAGE/cau_hinh:/c:ro" --entrypoint python "${HUE_ECR_REPO}:${MOI}" -c '
import pathlib, yaml
cfg = yaml.safe_load(open("/c/settings.yaml", encoding="utf-8"))
print("provider:", cfg["full_corpus_generation"]["provider"],
      "| slide_use_llm:", cfg["slide_designer_cfg"]["use_llm"])
paths = []
def walk(n):
    if isinstance(n, dict):
        for v in n.values(): walk(v)
    elif isinstance(n, list):
        for v in n: walk(v)
    elif isinstance(n, str) and n.startswith("../data/"):
        paths.append("/app/" + n[3:])
walk(cfg)
paths += [
    "/app/data/full_corpus_builds/hue_full_corpus_7a2_e5_small_384.json",
    "/app/data/full_corpus_builds/full_corpus_sparse_state.json",
]
missing = [p for p in sorted(set(paths)) if not pathlib.Path(p).is_file()]
if missing: raise SystemExit(f"THIEU: {missing}")
print(f"DU: {len(set(paths))} tep rieng tu")
'
)
```

**Nhóm (3) — Kiểm lại stage trước khi dừng bản cũ, sao lưu `/srv/hue/truoc/`, chuyển bản mới sang `/srv/hue` (giữ nguyên `/srv/hue/config/auth.caddy`) & bật lại:**
```bash
(
  set -euo pipefail
  [ -d "$STAGE" ] && ( cd "$STAGE" && sha256sum -c SHA256SUMS )
  HASH_CU=$(sha256sum /srv/hue/qdrant.snapshot | cut -d' ' -f1)
  HASH_MOI=$(sha256sum "$STAGE/qdrant.snapshot" | cut -d' ' -f1)

  rm -rf truoc && mkdir -p truoc
  cp -a compose.yml Caddyfile nap_chi_muc.sh keo_bi_mat_ssm.sh hue.env qdrant.snapshot SHA256SUMS cau_hinh truoc/
  if [ -d /srv/hue/models ] && grep -qE '[[:space:]]\*?models/' /srv/hue/SHA256SUMS; then
    cp -a /srv/hue/models truoc/models
  fi

  dc stop caddy app
  cp -a "$STAGE"/compose.yml "$STAGE"/Caddyfile "$STAGE"/nap_chi_muc.sh "$STAGE"/keo_bi_mat_ssm.sh "$STAGE"/qdrant.snapshot "$STAGE"/SHA256SUMS /srv/hue/
  rm -rf /srv/hue/cau_hinh && cp -a "$STAGE/cau_hinh" /srv/hue/cau_hinh
  if [ -d "$STAGE/models" ]; then
    mkdir -p /srv/hue/models
    cp -a "$STAGE"/models/. /srv/hue/models/
    chmod -R a+rX /srv/hue/models
  fi
  ( cd /srv/hue && sha256sum -c SHA256SUMS )
  rm -rf "$STAGE"

  sed -i "s|^HUE_IMAGE=.*|HUE_IMAGE=${HUE_ECR_REPO}:${MOI}|; s|^HUE_GIT_SHA=.*|HUE_GIT_SHA=${MOI}|" hue.env
  bash keo_bi_mat_ssm.sh
  if [ "$HASH_CU" != "$HASH_MOI" ]; then
    echo "Chi muc da doi -> nap lai Qdrant snapshot"
    bash nap_chi_muc.sh
  else
    echo "Chi muc khong doi -> giu nguyen qdrant_storage"
  fi
  dc up -d --wait
  dc exec -T app python -m ops.preflight --profile aws --strict-demo --json
)
```
*(Sau khi preflight đạt `7/7 OK`, quay ra WSL kiểm lại HTTP `401`/`200`, `/api/tinh_nang` có `"anh": true` nếu bật Vision Cascade, và gửi 1 câu SSE thật qua `https://$SITE/api/chat/stream` để xác nhận không bị lỗi "xanh giả" sau nâng cấp. Lưu ý: lệnh `cp -a "$STAGE"/models/. /srv/hue/models/` gộp tệp; nếu đổi tên tệp mô hình trong `reranker/` sang bản khác, xoá tệp `reranker_int8_all_pc.onnx` cũ trong `/srv/hue/models/reranker/` vì mã mặc định ưu tiên tên đó trước và `compose.yml` không truyền `HUE_RERANK_ONNX_FILE`.)*

---

### 3.4 Lùi bản hỏng về bản trước (chỉ restore Qdrant khi hash chỉ mục đổi)
*(Ảnh cũ vẫn còn trong Docker cache của EC2 và tệp `/srv/hue/config/auth.caddy` nằm ngoài gói nên không bị ảnh hưởng. Toàn bộ khối lùi bản bọc trong `( set -euo pipefail; ... )`, kiểm băm bản sao lưu `truoc/` TRƯỚC khi dừng bản đang chạy; chỉ chạy `nap_chi_muc.sh` khi hash `qdrant.snapshot` khác nhau.)*

Trong phiên root tại `/srv/hue` (đã có `dc` và `may.env`):

```bash
(
  set -euo pipefail
  # 1. Kiểm tra bản sao lưu /srv/hue/truoc/ nguyên vẹn TRƯỚC khi dừng container
  ( cd /srv/hue/truoc && sha256sum -c SHA256SUMS )

  HASH_DANG_CHAY=$(sha256sum /srv/hue/qdrant.snapshot | cut -d' ' -f1)
  HASH_TRUOC=$(sha256sum /srv/hue/truoc/qdrant.snapshot | cut -d' ' -f1)

  dc stop caddy app
  cp -a truoc/compose.yml truoc/Caddyfile truoc/nap_chi_muc.sh truoc/keo_bi_mat_ssm.sh truoc/hue.env truoc/qdrant.snapshot truoc/SHA256SUMS .
  rm -rf cau_hinh && cp -a truoc/cau_hinh .
  if [ -d truoc/models ]; then
    mkdir -p /srv/hue/models
    cp -a truoc/models/. /srv/hue/models/
    chmod -R a+rX /srv/hue/models
  fi
  ( cd /srv/hue && sha256sum -c SHA256SUMS )
  CU=$(grep '^HUE_GIT_SHA=' hue.env | cut -d= -f2)
  echo "Dang lui ve ban: $CU"

  # 2. Nếu ảnh cũ lỡ bị xoá thì kéo lại ngay từ ECR:
  docker image inspect "${HUE_ECR_REPO}:${CU}" >/dev/null 2>&1 || {
    ECR_REGISTRY=${HUE_ECR_REPO%%/*}
    aws ecr get-login-password --region "$AWS_DEFAULT_REGION" | docker login --username AWS --password-stdin "$ECR_REGISTRY"
    docker pull "${HUE_ECR_REPO}:${CU}"
  }

  # 3. CHỈ restore Qdrant khi hash chỉ mục đã đổi (tiết kiệm thời gian, tránh nạp thừa)
  if [ "$HASH_DANG_CHAY" != "$HASH_TRUOC" ]; then
    echo "Hash chi muc thay doi -> dang nap lai Qdrant cho ban $CU..."
    bash nap_chi_muc.sh
  else
    echo "Hash chi muc khong doi -> giu nguyen qdrant_storage hien co"
  fi

  dc up -d --wait
  dc exec -T app python -m ops.preflight --profile aws --strict-demo --json
)
```
*(Sau khi lùi bản xong, quay ra WSL kiểm thêm 1 câu SSE thật qua `https://$SITE/api/chat/stream` để chắc chắn bản lùi trả lời bình thường.)*

---

### 3.5 Bật / tắt cặp lịch Tự dừng `23:30` & Tự bật `07:00` giờ Việt Nam (`EventBridge Scheduler`)
Mặc định ở Pha 1 (tầng `03`), `auto_stop_enabled = true` và `auto_start_enabled = true` để máy tự tắt mỗi đêm lúc `23:30` và tự bật lại lúc `07:00` sáng (tiết kiệm ~30% tiền máy); sang Pha 2 bảo vệ 24/7 thì đặt cả hai về `false`:
*(Vai IAM `hue-rag-scheduler-role` đã tạo sẵn ở tầng `01`, nên thao tác bật/tắt dưới đây chạy thẳng bằng profile thường, KHÔNG cần gắn lại `HueRagBootstrapIAMAccess`! Nhớ đặt thêm `status_check_treat_missing_data = "notBreaching"` ở tầng `04` nếu bật `auto_stop_enabled = true` để không nhận email báo động giả lúc máy ngủ đêm.)*

```bash
cd /home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform
nano terraform.tfvars
# Đặt:
#   auto_stop_enabled  = true
#   auto_start_enabled = true
# (hoặc đặt cả hai về false khi chạy 24/7 tuần bảo vệ)
terraform plan -out=lich_dung.tfplan
terraform apply lich_dung.tfplan
rm -f lich_dung.tfplan
```

---

### 3.6 Tắt mật khẩu mở cửa tự do sát ngày demo (~1 phút) và Bật khoá lại (~1 phút)
Mặc định ở Guide 4, toàn bộ trang web luôn được khoá bằng tệp `/srv/hue/config/auth.caddy` (nằm ngoài gói nâng cấp). Tệp này phải luôn tồn tại trên máy vì Docker gắn trực tiếp nó vào `/etc/caddy/auth.caddy:ro`.

- **Nguyên tắc an toàn chạy lặp lại (`khoá → mở → mở lại → khoá` cho `401 → 200 → 200 → 401`):**
  - Nhánh mở cửa tự do **CHỈ** sao lưu sang `/srv/hue/config/auth.caddy.khoa` khi `/srv/hue/config/auth.caddy` đang thật sự có `basic_auth` (nếu vô tình chạy lại thao tác mở lần thứ hai, bản khoá gốc trong `auth.caddy.khoa` vẫn còn nguyên, không bị ghi đè mất).
  - Nhánh bật khoá lại **từ chối chạy** nếu `/srv/hue/config/auth.caddy.khoa` thiếu hoặc không chứa `basic_auth`.

#### A. Tắt mật khẩu để mở cửa tự do sát ngày demo (~1 phút)
Trong phiên root trên EC2 tại `/srv/hue`:

```bash
(
  set -euo pipefail
  # 1. CHỈ sao lưu khi auth.caddy hiện đang có basic_auth (chạy mở lần 2 sẽ giữ nguyên bản khoá cũ!)
  if grep -q 'basic_auth' /srv/hue/config/auth.caddy; then
    cp -a /srv/hue/config/auth.caddy /srv/hue/config/auth.caddy.khoa
    chmod 600 /srv/hue/config/auth.caddy.khoa
  fi
  [ -s /srv/hue/config/auth.caddy.khoa ] && grep -q 'basic_auth' /srv/hue/config/auth.caddy.khoa \
    || { echo "LOI: khong co ban sao luu auth.caddy.khoa hop le, dung lai de khong mat mat khau"; exit 1; }

  # 2. Mở cửa tự do (giữ nguyên file tồn tại, quyền 600) và recreate riêng container caddy
  printf '# Tam mo cua tu do ngay demo\n' > /srv/hue/config/auth.caddy
  chmod 600 /srv/hue/config/auth.caddy
  dc up -d --no-deps --force-recreate caddy
)
```

Kiểm tra nhanh từ máy WSL (mong trả về **`200`** ngay cả khi không nhập mật khẩu):

```bash
curl -s -o /dev/null -w 'Trang chu (mo tu do): %{http_code} (mong 200)\n' "https://$SITE/"
```

#### B. Bật khoá mật khẩu lại sau buổi demo (~1 phút)
Trong phiên root trên EC2 tại `/srv/hue`:

```bash
(
  set -euo pipefail
  # 1. Kiểm tra bắt buộc phải có bản sao lưu hợp lệ chứa basic_auth mới cho khôi phục
  [ -s /srv/hue/config/auth.caddy.khoa ] && grep -q 'basic_auth' /srv/hue/config/auth.caddy.khoa \
    || { echo "LOI: thieu /srv/hue/config/auth.caddy.khoa hoac thieu basic_auth — hay tao lai bang Guide 4 Buoc 4"; exit 1; }

  TMP_AUTH=$(mktemp /srv/hue/config/.auth.caddy.XXXXXX)
  trap 'rm -f "$TMP_AUTH"' EXIT
  chmod 600 "$TMP_AUTH"
  cat /srv/hue/config/auth.caddy.khoa > "$TMP_AUTH"
  grep -q 'basic_auth' "$TMP_AUTH"
  mv -f "$TMP_AUTH" /srv/hue/config/auth.caddy
  chmod 600 /srv/hue/config/auth.caddy

  # 2. Buộc riêng container caddy nạp lại khoá cửa vào
  dc up -d --no-deps --force-recreate caddy
)
```

Kiểm tra nhanh từ máy WSL (chưa đăng nhập BẮT BUỘC trả **`401`**, đăng nhập đúng bằng `curl -u "$AUTH_USER"` trả **`200`**):

```bash
read -r -p "Nhap ten dang nhap cua vao [mac dinh: demo]: " AUTH_USER
AUTH_USER=${AUTH_USER:-demo}
[ "$(curl -s -o /dev/null -w '%{http_code}' "https://$SITE/")" = "401" ] && echo "PASS: Chua dang nhap bi chan 401" || { echo "FAIL: Khong chan 401"; exit 1; }
[ "$(curl -s -o /dev/null -w '%{http_code}' -u "$AUTH_USER" "https://$SITE/")" = "200" ] && echo "PASS: Da dang nhap tra 200" || { echo "FAIL: Dang nhap khong tra 200"; exit 1; }
```

---

### 3.7 Đổi nhanh cấu hình trên máy chủ & Lưu ý khi chấm Bộ B qua web
- **Đổi `cau_hinh/settings.yaml`** (ví dụ tắt/bật 1 tính năng): sửa file rồi chạy `dc restart app` (~15s). *Lưu ý:* nếu bật lại `so_tay` hoặc `ho_so_chu_de`, kiểm tra lại `Caddyfile` vẫn còn dòng `@nen not path /api/chat/stream /api/so_tay /api/ho_so`.
- **Đổi biến trong `hue.env` hoặc đổi khoá trong `hue.khoa.env`** (sau khi cập nhật SSM và chạy `bash keo_bi_mat_ssm.sh`): bắt buộc dùng **`dc up -d app`** (hoặc `dc up -d` nếu đổi `HUE_QDRANT_MEM_LIMIT`/`HUE_CADDY_MEM_LIMIT`; lệnh `restart` KHÔNG nạp lại `env_file`). Tắt khẩn cấp từng mục Nhịp 3 (`HUE_RERANK_ENABLED=false`, `HUE_VISION_CASCADE_ENABLED=false`, `HUE_PLANNER_ENGINE=greedy_v2`, `HUE_RETRIEVAL_TREATMENT=dense_bm25_rrf`, `HUE_RETRIEVAL_SERVER_RRF=false`, `HUE_RETRIEVAL_COMPARATIVE_SPLIT=false`, `HUE_SQLITE_ASYNC_WRITES=0`, `HUE_UI_CARDS_ENABLED=false`) ngay trong `hue.env` không cần rebuild; luôn giữ `reranker: none` trong `cau_hinh/settings.yaml`.
- **Chấm Bộ B hoặc kiểm thử dồn từ 1 IP qua web AWS:** mặc định `compose.yml` đặt **`HUE_LUOT_MOI_NGAY=200`** (đủ dư cho `54` lượt Bộ B), **`HUE_LUOT_TONG_MOI_NGAY=1000`**, và **`HUE_LUOT_MOI_PHUT=15`** (cửa sổ trượt 60s). Nếu chạy script dồn liên tục nhiều lượt trong 1 phút từ 1 IP dễ chạm `429`, hãy giãn nhịp hoặc tạm nâng `HUE_LUOT_MOI_PHUT` trong `/srv/hue/hue.env` rồi chạy `dc up -d app` (và nếu runner chấm không có tham số Basic Auth, tạm mở cửa tự do theo mục 3.6A rồi bật khoá lại ở 3.6B sau khi chấm xong).

---

## 4. Đầu ra đúng phải thấy

- **Dừng/Bật lại:** `State.Name` in `stopped` hoặc `running`, `/health` trả `{"status":"ok",...}` và câu hỏi thật trả lời đầy đủ có nguồn.
- **Đổi `m7i-flex.large` ↔ `m7i-flex.xlarge`:** `aws ec2 describe-instances --instance-ids "$ID" --query 'Reservations[0].Instances[0].InstanceType' --output text` in đúng loại máy mới; `elastic_ip` giữ nguyên.
- **Nâng cấp / Lùi bản:** `grep HUE_GIT_SHA /srv/hue/hue.env` khớp bản mong muốn và `ops.preflight --profile aws --strict-demo --json` đạt `exit_code: 0` (`7/7 OK`).
- **Cửa vào `/srv/hue/config/auth.caddy`:** khi khoá trả `401` (không mật khẩu) và `200` (đúng mật khẩu); khi mở tự do sát ngày demo trả `200` (không mật khẩu).

---

## 5. Lệnh tự kiểm tra PASS / FAIL

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1

# 1. Kiểm tra loại máy, IP tĩnh & trạng thái từ WSL
aws ec2 describe-instances --instance-ids "$ID" \
  --query 'Reservations[0].Instances[0].[State.Name,InstanceType,PublicIpAddress]' --output text

# 2. Kiểm tra lịch tự dừng (in tên lịch nếu bật, hoặc rỗng nếu đang chạy 24/7)
aws scheduler list-schedules --name-prefix "hue-rag-" \
  --query 'Schedules[].[Name,State]' --output text

# 3. Kiểm tra trang sống từ WSL (thêm -u "$AUTH_USER" nếu đang bật khoá cửa vào)
curl -s -o /dev/null -w 'Trang chu status: %{http_code}\n' "https://$SITE/"
```

**4. Kiểm tra `ops.preflight` trong container sau mỗi lần nâng cấp / lùi bản / đổi máy** *(vào phiên SSM chuẩn)*:

```bash
aws ssm start-session --target "$ID"
# --- Bên trong phiên EC2, chạy tiếp (nếu thêm --live có phí, gắn thêm --base-url http://127.0.0.1:8000): ---
# sudo bash -lc 'cd /srv/hue && docker compose --env-file hue.env -f compose.yml exec -T app python -m ops.preflight --profile aws --strict-demo --json'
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
| Báo hết lượt `429` *"Bạn đã dùng hết số lượt hỏi hôm nay..."* hoặc gọi quá nhanh | `grep HUE_LUOT /srv/hue/hue.env` | Mặc định `HUE_LUOT_MOI_NGAY=200`, `HUE_LUOT_MOI_PHUT=15`. Nếu nhiều người dùng chung 1 mạng Wi-Fi hoặc chạy test dồn từ 1 IP bị đụng trần: tạm nâng giá trị tương ứng trong `hue.env` rồi chạy `dc up -d app`. |
| Trang chậm bất thường (`> 20s` cho câu đơn), RAM sát trần | Trên EC2: `docker stats --no-stream` và `free -m`; trên Dashboard `hue-rag-overview`: xem `mem_used_percent`, `swap_used_percent`, và ô `EC2 CPU & RAM Peak (%, 5 phút — m7i-flex)` | Nếu RAM chạm 85%+: chạy `dc restart app` (mất cuộc trò chuyện đang mở) hoặc nâng lên `m7i-flex.xlarge` theo mục 3.2; nếu đỉnh CPU/RAM 5 phút chạm sát trần 85% liên tục do hỏi dồn dập, giảm nhịp hỏi hoặc tạm nâng `m7i-flex.xlarge`. |
| Sửa `cau_hinh/settings.yaml` làm hộp `app` chết không lên được | `dc logs --tail 50 app` | Phục hồi bản gốc từ ngay trong ảnh Docker: `docker run --rm --entrypoint cat $(grep '^HUE_IMAGE=' hue.env \| cut -d= -f2) /app/backend/config/settings.yaml > cau_hinh/settings.yaml` rồi `dc up -d app`. |
| Mở tab 2 bị mất lịch tab 1, hoặc F5 mất cuộc trò chuyện | Đối chiếu `guides/RUNBOOK_BAN_GIAO.md` mục 10 | Đây là hành vi thiết kế mặc định (trạng thái lưu trong RAM 1 tiến trình); khi bảo vệ đồ án thao tác trên **1 tab duy nhất** và không reload giữa phiên. |
| Ổ đĩa EC2 báo đầy (`disk_used_percent >= 80%`) | `docker image ls` và `df -h` trên EC2 | Xoá các ảnh Docker cũ hơn bản liền trước (`docker image rm <ecr_url>:<sha_cu>`) hoặc chạy `docker image prune` (cẩn thận không xoá ảnh đang chạy và ảnh lùi `truoc/`). |

### Nút khẩn cấp (khi nghi lộ khoá hoặc chi phí OpenAI bất thường)
1. **Khoá ngay trang web từ máy WSL (1 lệnh):** `aws ec2 stop-instances --instance-ids "$ID"`
2. **Thu hồi khoá OpenAI ngay lập tức:** vào `platform.openai.com` → project `hue-rag-deploy` → **API Keys** → xoá khoá (dừng EC2 không chặn được người đã cầm khoá API gọi trực tiếp OpenAI).

### Dọn dẹp định kỳ (khâu `05` chưa phá hạ tầng)
Sau khi bản mới chạy ổn định vài ngày, xoá bớt ảnh cũ trên EC2 để giữ đĩa thoáng, nhưng luôn **giữ lại tối thiểu ảnh đang chạy + 1 ảnh liền trước** để dự phòng lùi bản trong 30 giây. Khi bảo vệ đồ án xong hoàn toàn, chuyển sang [`7_pha_sach_ha_tang.md`](./7_pha_sach_ha_tang.md).
