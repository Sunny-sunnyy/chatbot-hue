# Guide 4 — Kéo gói từ ECR + S3, nạp bí mật SSM, bật hệ thống & kiểm tra `7/7 OK` (`03_mang_va_may_chu`)

- **Vị trí trong bộ deploy:** Khâu `03` (bước kích hoạt ứng dụng trên máy chủ EC2). Guide trước: [`3_dung_may_chu_va_mang.md`](./3_dung_may_chu_va_mang.md). Guide kế: [`5_bat_giam_sat_va_kiem_tra.md`](../../04_giam_sat_va_quan_sat/guide/5_bat_giam_sat_va_kiem_tra.md).
- **Trạng thái kiểm chứng:** `ops.preflight --profile aws --strict-demo --json` và cấu trúc 3 hộp (`qdrant` + `app` + `caddy`) đã được kiểm chứng ở local; phần kéo ảnh ECR, nạp bí mật SSM, cấp chứng chỉ Let's Encrypt cho `.sslip.io` và chạy trực tiếp trên EC2 `ap-southeast-1` sẽ được kiểm chứng khi bạn chạy thật lần đầu.

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
Biến máy chủ EC2 trống ở Guide 3 thành trang web trợ lý Huế chạy thật qua HTTPS & HTTP/3 QUIC, mặc định bật **1 mật khẩu chung ở cửa vào** bảo vệ toàn bộ trang web:
1. Tải gói cấu hình + `qdrant.snapshot` từ S3 vào thư mục tạm theo SHA (`/srv/hue/stage/$SHA`), kiểm khớp bảng kê `SHA256SUMS` trước khi đưa vào `/srv/hue`.
2. Kéo các tham số bí mật từ **SSM Parameter Store** (`1` bắt buộc + `2` cơ bản tuỳ chọn + `3` tuỳ chọn A5) xuống `/srv/hue/hue.khoa.env` (`chmod 600`) bằng `keo_bi_mat_ssm.sh` (tuyệt đối không gõ tay hay lộ bí mật ra shell history).
3. Tạo tệp mật khẩu cửa vào mặc định tại `/srv/hue/config/auth.caddy` (`chmod 600`, nằm tách ngoài thư mục gói nâng cấp) bằng `caddy hash-password` nhập qua prompt.
4. Đăng nhập Amazon ECR Private bằng IAM Role của máy EC2 và `docker pull` ảnh `hue-rag-app:<sha>` (hoặc nạp từ `app_<sha>.tar.gz` nếu dùng gói dự phòng `--mode tar`).
5. Nạp đủ `9.540` điểm chỉ mục vào Qdrant qua `nap_chi_muc.sh`.
6. Bật 3 hộp (`qdrant`, `app`, `caddy`) bằng Docker Compose.
7. Vượt qua cổng kiểm bắt buộc **`python -m ops.preflight --profile aws --strict-demo --json` (`7/7 OK`)** ngay bên trong container `app`, và kiểm tra thực tế cửa khoá (`401` khi chưa đăng nhập, `200` khi đăng nhập), HTTPS, HTTP/3, SSE streaming trực tiếp cùng 1 câu hỏi thật.

### Chi phí
- Máy EC2 đang bật tính phí theo giờ như Guide 3 (Pha 1 mặc định `m7i-flex.large` `$0,1197/h` + EBS `50 GB` + EIP); tải gói S3 và kéo ảnh ECR cùng vùng `ap-southeast-1` tốn **`$0`**.
- Phép kiểm tra `ops.preflight` mặc định (không truyền `--live`) gọi OpenAI endpoint `/v1/models/gpt-6-luna` tốn **`$0`**; câu hỏi kiểm tra thật cuối guide tốn vài phần nghìn USD OpenAI.

### Điều kiện vào
- Đã hoàn tất **Guide 1** (đã nạp `/hue-rag/prod/OPENAI_API_KEY` vào SSM), **Guide 2** (đã đẩy ảnh `<sha>` lên ECR và gói nhẹ lên S3), và **Guide 3** (EC2 `Online`, `cloud-init status --wait` báo `done`).

---

## 2. Đầu vào cần chép từ bước trước

Chạy trên máy WSL để lấy `ID` (`instance_id`), `SITE` (`sslip_domain`) và kiểm lại `<sha>` vừa đẩy ở Guide 2:

```bash
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1
export AWS_DEFAULT_REGION=ap-southeast-1
cd /home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform
ID=$(terraform output -raw instance_id)
SITE=$(terraform output -raw sslip_domain)
echo "ID=$ID"
echo "SITE=$SITE"
```

---

## 3. Từng lệnh chạy theo thứ tự (kèm giải thích vì sao)

### Bước 1 — Mở phiên Session Manager vào máy chủ EC2

```bash
aws ssm start-session --target "$ID"
```

Bên trong cửa sổ lệnh của EC2, chuyển sang `root`, vào `/srv/hue` và nạp thông tin môi trường máy (`HUE_THUNG`, `HUE_ECR_REPO`, `AWS_REGION`, `AWS_DEFAULT_REGION`, `HUE_SSM_PREFIX`):

```bash
sudo -i
cd /srv/hue
set -a; . ./may.env; set +a
echo "THUNG=$HUE_THUNG | ECR=$HUE_ECR_REPO | REGION=$AWS_DEFAULT_REGION | PREFIX=$HUE_SSM_PREFIX"
```

*(Lưu ý khi khôi phục nếu phiên Session Manager bị ngắt giữa chừng: mở lại bằng `aws ssm start-session --target "$ID"`, chạy lại 3 dòng nạp môi trường trên, kiểm tra trạng thái container `docker compose --env-file hue.env -f compose.yml ps`, đặt lại biến `SHA`, kiểm tra đã có `qdrant.snapshot` / `SHA256SUMS` chưa rồi tiếp tục đúng bước đang dở.)*

### Bước 2 — Tải gói cấu hình & snapshot vào thư mục stage theo SHA, kiểm bảng kê `SHA256SUMS` rồi mới đưa vào `/srv/hue`
*(Tuyệt đối không tải đè trực tiếp vào `/srv/hue` trước khi kiểm tra checksum xong. Cụm lệnh được bọc trong `( set -euo pipefail; ... )` để dừng ngay khi có lỗi, giữ nguyên trạng thái cũ nếu checksum sai.)*

```bash
(
  set -euo pipefail
  aws s3 ls "s3://$HUE_THUNG/"
  read -r -p "Nhap 7 ky tu SHA can trien khai: " SHA
  case "$SHA" in
    *[!0-9a-f]*|"") echo "LOI: SHA phai la chuoi hex khong rong"; exit 1 ;;
  esac
  [ "${#SHA}" -ge 7 ] || { echo "LOI: SHA toi thieu 7 ky tu"; exit 1; }

  STAGE="/srv/hue/stage/$SHA"
  rm -rf "$STAGE" && mkdir -p "$STAGE"
  aws s3 cp "s3://$HUE_THUNG/$SHA/" "$STAGE/" --recursive
  ( cd "$STAGE" && sha256sum -c SHA256SUMS )

  mkdir -p /srv/hue/cau_hinh
  cp -a "$STAGE"/compose.yml "$STAGE"/Caddyfile "$STAGE"/nap_chi_muc.sh "$STAGE"/keo_bi_mat_ssm.sh "$STAGE"/qdrant.snapshot "$STAGE"/SHA256SUMS /srv/hue/
  cp -a "$STAGE"/cau_hinh/. /srv/hue/cau_hinh/
  if [ -d "$STAGE/models" ]; then
    mkdir -p /srv/hue/models
    cp -a "$STAGE"/models/. /srv/hue/models/
    chmod -R a+rX /srv/hue/models
  fi
  [ -f "$STAGE/app_${SHA}.tar.gz" ] && cp -a "$STAGE/app_${SHA}.tar.gz" /srv/hue/ || true
  ( cd /srv/hue && sha256sum -c SHA256SUMS )
  rm -rf "$STAGE"
  echo "OK: da kiem bam va chuan bi xong SHA=$SHA trong /srv/hue"
)
```

Đặt lại biến `SHA` ở shell hiện tại để các bước kế sử dụng:

```bash
read -r -p "Xac nhan lai 7 ky tu SHA vua chuan bi: " SHA
case "$SHA" in *[!0-9a-f]*|"") echo "LOI: SHA khong hop le"; exit 1 ;; esac
```

- *Vì sao:* staging theo `$SHA` rồi mới chép sang `/srv/hue` trong subshell `set -euo pipefail` giúp dừng ngay khi tải S3 hoặc `sha256sum -c` lỗi, không bao giờ ghi đè nửa vời vào thư mục chạy. Bảng kê `SHA256SUMS` khoá đủ `7` tệp (`qdrant.snapshot`, `compose.yml`, `Caddyfile`, `nap_chi_muc.sh`, `keo_bi_mat_ssm.sh`, `cau_hinh/logging.yaml`, `cau_hinh/settings.yaml`, cộng `models/` nếu đóng gói kèm `HUE_MODELS_SRC` và `app_${SHA}.tar.gz` nếu dùng `--mode tar`). Nếu gói không kèm `models/`, nhớ đồng bộ riêng thư mục artifact ONNX vào `/srv/hue/models/` và chạy `chmod -R a+rX /srv/hue/models` trước khi bật cụm Docker ở Bước 9.

### Bước 3 — Kéo bí mật từ SSM Parameter Store ra `/srv/hue/hue.khoa.env` (`chmod 600`)

```bash
bash /srv/hue/keo_bi_mat_ssm.sh
ls -l /srv/hue/hue.khoa.env
```

- *Vì sao:* script dùng quyền IAM của máy EC2 lấy `/hue-rag/prod/OPENAI_API_KEY` (bắt buộc), cùng các tham số tuỳ chọn đã nạp ở Guide 1 (`SERPER_API_KEY`, `HUE_KHOA_THEO_DOI` và bộ A5 `OPENROUTER_API_KEY`, `HUE_FALLBACK_MODEL`, `HUE_CB_ENABLED`), ghi nguyên tử ra file quyền `-rw-------` (`600`) mà không in nội dung bí mật ra màn hình (chỉ bỏ qua `ParameterNotFound`, dừng ngay nếu gặp lỗi quyền/mạng).

### Bước 4 — Tạo mật khẩu cửa vào mặc định tại `/srv/hue/config/auth.caddy` (`chmod 600`, fail-closed)
Caddy đọc tệp `/srv/hue/config/auth.caddy` (nằm **ngoài** thư mục gói nâng cấp, gắn vào `/etc/caddy/auth.caddy:ro`) để bảo vệ toàn bộ trang web bằng 1 mật khẩu chung mặc định (chặn người lạ / bot tự động gọi tốn tiền OpenAI; sát ngày demo bạn có thể gỡ tạm trong ~1 phút theo Guide 6).

Chạy lệnh dưới đây để **nhập mật khẩu qua prompt ẩn chữ** (tuyệt đối không truyền `--plaintext` lên dòng lệnh để tránh lưu vào shell history/`ps`), ghi vào tệp tạm `chmod 600`, kiểm tra chứa khối `basic_auth` hợp lệ rồi mới thay nguyên tử sang `/srv/hue/config/auth.caddy` (nếu huỷ giữa chừng sẽ không tạo tệp rỗng mở cửa):

```bash
read -r -p "Chon ten dang nhap cua vao [mac dinh: demo]: " AUTH_USER
AUTH_USER=${AUTH_USER:-demo}

# 1. Tạo chuỗi băm bcrypt qua prompt (gõ mật khẩu 2 lần, chữ không hiện lên màn hình)
docker run -it --rm caddy:2.11.7@sha256:36c24ad91a7ff7bc4c87fe22bfa8df3c4b18da0773d73fc12ee2c52b98c0bb7e caddy hash-password

# 2. Ghi nguyên tử qua tệp tạm chmod 600, kiểm tra hợp lệ rồi mới mv sang /srv/hue/config/auth.caddy
(
  set -euo pipefail
  install -d -m 0750 /srv/hue/config
  TMP_AUTH=$(mktemp /srv/hue/config/.auth.caddy.XXXXXX)
  trap 'rm -f "$TMP_AUTH"' EXIT
  chmod 600 "$TMP_AUTH"
  read -r -p "Dan chuoi bam \$2a\$... vua in o tren: " AUTH_HASH
  case "$AUTH_HASH" in
    \$2*) ;;
    *) echo "LOI: chuoi bam khong hop le (khong ghi de auth.caddy)"; exit 1 ;;
  esac
  printf 'basic_auth {\n\t%s %s\n}\n' "$AUTH_USER" "$AUTH_HASH" > "$TMP_AUTH"
  unset AUTH_HASH
  grep -q 'basic_auth' "$TMP_AUTH"
  mv -f "$TMP_AUTH" /srv/hue/config/auth.caddy
  chmod 600 /srv/hue/config/auth.caddy
)
ls -l /srv/hue/config/auth.caddy
```

*(Ghi nhớ tên `$AUTH_USER` vừa đặt để dùng nhất quán ở Bước 11 và Guide 6.)*

### Bước 5 — Kéo ảnh Docker `hue-rag-app:<sha>` từ ECR (hoặc nạp từ tar ngoại tuyến)

```bash
if [ -f "/srv/hue/app_${SHA}.tar.gz" ]; then
  gunzip -c "/srv/hue/app_${SHA}.tar.gz" | docker load
  HUE_IMAGE="hue-rag-app:${SHA}"
else
  ECR_REGISTRY=${HUE_ECR_REPO%%/*}
  aws ecr get-login-password --region "$AWS_DEFAULT_REGION" | docker login --username AWS --password-stdin "$ECR_REGISTRY"
  docker pull "${HUE_ECR_REPO}:${SHA}"
  HUE_IMAGE="${HUE_ECR_REPO}:${SHA}"
fi
echo "HUE_IMAGE=$HUE_IMAGE"
```

- *Vì sao:* mặc định ảnh nằm sẵn trong Amazon ECR Private cùng vùng Singapore nên kéo về máy EC2 rất nhanh và miễn phí lưu lượng; nhánh `if [ -f ...tar.gz ]` tự động phục vụ khi bạn dùng gói dự phòng `--mode tar`.

### Bước 6 — Tạo file cấu hình không bí mật `/srv/hue/hue.env` (Pha 1 · `m7i-flex.large`)

```bash
read -r -p "Nhap ten mien SITE (vd ten-cua-ban.id.vn hoac 13-250-1-2.sslip.io): " HUE_SITE_IN
[ -n "$HUE_SITE_IN" ] || { echo "Thieu SITE"; exit 1; }

cat > /srv/hue/hue.env <<EOF
HUE_IMAGE=${HUE_IMAGE}
HUE_SITE=${HUE_SITE_IN}
HUE_GIT_SHA=${SHA}
HUE_LUOT_MOI_NGAY=200
HUE_LUOT_TONG_MOI_NGAY=1000
HUE_LUOT_MOI_PHUT=15
# Live Trace X-Ray (#/theo-doi): lưu vào SQLite WAL /app/state/hue_state.sqlite3. Đặt SHOW_TEXT=0 nếu muốn ẩn chữ câu hỏi/đáp.
HUE_LIVE_TRACE_RING=1
HUE_LIVE_TRACE_SHOW_TEXT=1
# TUYỆT ĐỐI KHÔNG đặt HUE_THEO_DOI_KHONG_KHOA_LOCAL trên AWS (chỉ dùng local). Bảo vệ #/theo-doi bằng HUE_KHOA_THEO_DOI trong SSM.
# Doi HUE_TRA_WEB=true neu da nap SERPER_API_KEY vao SSM o Guide 1 va muon bat muc Tham khao them tu web.
HUE_TRA_WEB=false
HUE_OMP_THREADS=2
HUE_APP_MEM_LIMIT=4500m
HUE_QDRANT_MEM_LIMIT=1536m
HUE_CADDY_MEM_LIMIT=256m
# Nhip 3 - cac muc da duyet (mac dinh trong settings.yaml & compose.yml giu TAT; doi tai day roi chay dc up -d app, khong can rebuild).
# Giu reranker: none trong cau_hinh/settings.yaml vinh vien (doi sang onnx_minilm khi HUE_RERANK_ENABLED=false se fail-closed).
HUE_SQLITE_ASYNC_WRITES=1
HUE_PLANNER_ENGINE=cpsat
HUE_RETRIEVAL_TREATMENT=native_hybrid_rrf
HUE_RETRIEVAL_SERVER_RRF=true
HUE_RETRIEVAL_COMPARATIVE_SPLIT=true
HUE_RERANK_ENABLED=true
HUE_RERANK_MODE=all
HUE_RERANK_POOL=12
HUE_RERANK_ONNX_DIR=/app/models/reranker
HUE_VISION_CASCADE_ENABLED=true
HUE_VISION_ONNX_DIR=/app/models/vision-ood
HUE_UI_CARDS_ENABLED=true
# A2a - 4 co an toan da duyet 09:04 18/12 (chi co hieu luc khi HUE_TRA_WEB=true; mac dinh compose.yml giu 0; giu HUE_WEB_EARLY_EXIT_LUU_TRU ngoai compose).
HUE_WEB_HTTP_POOL=1
HUE_SERPER_CACHE=1
HUE_WEB_SPOTLIGHTING=1
HUE_WEB_SPECULATIVE=1
EOF
cat /srv/hue/hue.env
```

*Lưu ý:*
- *Tên miền: sinh viên/công dân Việt Nam 18–23 tuổi có thể đăng ký miễn phí 2 năm tên miền `.id.vn` của VNNIC rồi trỏ bản ghi `A` về Elastic IP của máy chủ để tránh tường lửa mạng trường học chặn `.sslip.io`. Nếu đã nạp `SERPER_API_KEY` vào SSM và muốn bật mục "Tham khảo thêm từ web", đổi `HUE_TRA_WEB=true`.*
- *Điều kiện ONNX: trước khi bật `HUE_RERANK_ENABLED=true` và `HUE_VISION_CASCADE_ENABLED=true`, `/srv/hue/models/{e5-small,reranker,vision-ood}/` phải có đủ `7` tệp từ Bước 2 (hoặc đồng bộ riêng). Thiếu `reranker/` làm `/health` trả `503` fail-closed; thiếu `vision-ood/` tắt route ảnh (`/api/tinh_nang` trả `"anh": false`) trong khi `/health` vẫn `200`.*
- *Reranker PA1, tầng ảnh & A5 / A2a: Pha 1 `2 vCPU` dùng `HUE_RERANK_POOL=12` (nới ngưỡng `p95` từ `260 → ~400 ms`); khi nâng Pha 2 `m7i-flex.xlarge` (`4 vCPU`) tăng `HUE_RERANK_POOL=20` theo Guide 6 §3.2. Tầng ảnh dự phòng trong `settings.yaml` đã bật `anh.che_do_tu_choi: tu_do_truoc` và `anh.timeout: 30` (chỉ chạy ở nhánh `escalate_vlm` / fail-open khi bật `VisionCascade`; không đặt `conformal_cascade` vì `_che_do_vlm` ép về `mac_dinh`). Bộ failover **A5** (`OPENROUTER_API_KEY`, `HUE_FALLBACK_MODEL=qwen/qwen4-35b-a3b`, `HUE_CB_ENABLED`) là **tuỳ chọn, mặc định giữ `HUE_CB_ENABLED` tắt** cho tới khi chốt smoke OpenRouter (đi qua `/srv/hue/hue.khoa.env` từ Bước 3, không ghi vào `hue.env`, không nằm trong `compose.yml` `environment:` để tránh ghi đè). `4` biến **A2a** an toàn (`HUE_WEB_HTTP_POOL`, `HUE_SERPER_CACHE`, `HUE_WEB_SPOTLIGHTING`, `HUE_WEB_SPECULATIVE`) đã duyệt bật (`09:04 18/12`, nới `p95_web` `8,5 → 11,5s`) trong mẫu `hue.env` trên (mặc định `compose.yml` vẫn giữ `0`); `HUE_WEB_EARLY_EXIT_LUU_TRU` và `HUE_RETRIEVAL_BATCH_EMBED` giữ tắt/ngoài `compose.yml`.*

### Bước 7 — Kiểm tra bảng kê, `provider: openai` & đủ `11` file dữ liệu riêng tư trong ảnh

```bash
HUE_IMAGE=$(grep '^HUE_IMAGE=' /srv/hue/hue.env | cut -d= -f2-)
docker run --rm --network none -v /srv/hue/cau_hinh:/c:ro --entrypoint python "$HUE_IMAGE" -c '
import pathlib, yaml
cfg = yaml.safe_load(open("/c/settings.yaml", encoding="utf-8"))
print("provider:", cfg["full_corpus_generation"]["provider"],
      "| so_tay:", cfg["assistant"]["so_tay"],
      "| ho_so_chu_de:", cfg["assistant"]["ho_so_chu_de"],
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
print(f"Kiem {len(set(paths))} tep rieng tu: thieu {len(missing)}")
if missing:
    raise SystemExit(f"THIEU: {missing}")
'
```

- *Vì sao:* `compose.yml` gắn **cả thư mục** `./cau_hinh` vào `/app/backend/config` (tránh lỗi đổi inode khi sửa file bằng `sed`/`nano`). Lệnh Python trên kiểm tra chính xác nhánh khoá cấu hình từ `yaml.safe_load` và xác nhận đủ `9` bảng dữ liệu + `2` tệp bản ghi chỉ mục (tổng `11` tệp) tồn tại sẵn trong ảnh Docker.

### Bước 8 — Nạp chỉ mục Qdrant & kiểm khớp chính xác `9.540` điểm

```bash
cd /srv/hue
bash /srv/hue/nap_chi_muc.sh
```

- *Vì sao:* chạy `bash` (vì tải qua S3 làm mất quyền thực thi `+x`), khởi động hộp `qdrant`, nạp `qdrant.snapshot`, rồi đếm chính xác số điểm so với bản ghi dựng trong ảnh (`/app/data/full_corpus_builds/hue_full_corpus_7a2_e5_small_384.json`). Lệch số điểm → script tự dừng ngay.

### Bước 9 — Bật trọn bộ 3 hộp Docker (`qdrant`, `app`, `caddy`)

```bash
cd /srv/hue
install -d -m 755 -o 10001 -g 10001 /srv/hue/logs
install -d -m 700 -o 10001 -g 10001 /srv/hue/state
ls -ld /srv/hue/logs /srv/hue/state
docker compose --env-file hue.env -f compose.yml up -d --wait
docker compose --env-file hue.env -f compose.yml ps
```

- *Vì sao:* `logs` thuộc sở hữu `10001:10001` (UID của user `hue` trong container `app`); `up -d --wait` đợi cho tới khi `/health` báo `"status": "ok"` (khoảng 15–45 giây). Khi Caddy lên lần đầu với `HUE_SITE`, Caddy sẽ tự động gọi ACME (Let's Encrypt) qua cổng `80`/`443` xin chứng chỉ TLS và lưu vào volume `caddy_data`, đồng thời khoá toàn bộ trang web bằng `/srv/hue/config/auth.caddy`.

### Bước 10 — BẮT BUỘC: Chạy cổng kiểm `ops.preflight` (`7/7 OK`) ngay trong container `app`

```bash
cd /srv/hue
docker compose --env-file hue.env -f compose.yml exec app \
  python -m ops.preflight --profile aws --strict-demo --json
```

- *Vì sao:* lệnh `ops.preflight --profile aws --strict-demo --json` chạy trực tiếp bên trong container đích kiểm tra đồng loạt **`7` hạng mục**: `openai` (khoá & model `gpt-6-luna`), `qdrant` (`9.540` điểm + tìm kiếm thật), `serper` (`SKIPPED` nếu `HUE_TRA_WEB=false`, hoặc `OK` nếu `true`), `open_meteo`, `nchmf`, `osm_tiles` (3 lớp tile Esri Sáng + Tối), và `local_assets` (`frontend/dist/index.html`, `python-docx`, `anh_bai_map.json` `217` ảnh bài viết, bảng ảnh lịch và `176` cơ sở lưu trú). Bắt buộc `exit_code: 0` và không có mục nào `BLOCKED`/`DEGRADED`!

Thoát phiên máy chủ về máy WSL của bạn (`exit` 2 lần):

```bash
exit
exit
```

### Bước 11 — BẮT BUỘC: Kiểm tra cửa khoá (`401`/`200`), HTTPS, HTTP/3, SSE trực tiếp & 1 câu hỏi thật (trên máy WSL)
*(Dùng `curl -u "$AUTH_USER"` để `curl` tự hỏi mật khẩu tương tác trên terminal, không đưa mật khẩu vào danh sách tham số dòng lệnh.)*

```bash
SITE=$(terraform -chdir=/home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform output -raw sslip_domain)
read -r -p "Nhap ten dang nhap cua vao da dat o Buoc 4 [mac dinh: demo]: " AUTH_USER
AUTH_USER=${AUTH_USER:-demo}

# 1. Kiểm tra cửa khoá Caddy: chưa đăng nhập BẮT BUỘC trả 401; đăng nhập đúng trả 200; /docs trả 404
curl -s -o /dev/null -w 'Khong dang nhap /: %{http_code} (mong 401)\n' "https://$SITE/"
curl -s -o /dev/null -w 'Co dang nhap /:    %{http_code} (mong 200)\n' -u "$AUTH_USER" "https://$SITE/"
curl -s -u "$AUTH_USER" "https://$SITE/health"; echo
curl -s -u "$AUTH_USER" "https://$SITE/api/tinh_nang"; echo   # kiem "anh": true khi bat HUE_VISION_CASCADE_ENABLED=true
curl -s -o /dev/null -w '/docs status: %{http_code} (mong 404)\n' -u "$AUTH_USER" "https://$SITE/docs"

# 2. Kiểm tra phản hồi HTTPS, HSTS, Alt-Svc (quảng bá HTTP/3) và nén/Cache-Control trên file tĩnh thật
curl -sI -u "$AUTH_USER" -H 'Accept-Encoding: zstd, gzip' "https://$SITE/" | \
  grep -iE '^(http/|content-encoding:|strict-transport-security:|alt-svc:)'
ASSET=$(curl -s -u "$AUTH_USER" "https://$SITE/" | grep -oE '/static/assets/[^"]+' | head -n 1 || true)
[ -n "$ASSET" ] && curl -sI -u "$AUTH_USER" -H 'Accept-Encoding: zstd, gzip' "https://$SITE$ASSET" | \
  grep -iE '^(http/|content-encoding:|cache-control:)'

# 3. BẮT BUỘC: hỏi 1 câu thật qua luồng SSE TRỰC TIẾP (không dùng `tail` vì `tail` đợi EOF mới in)
curl -s -N -u "$AUTH_USER" -X POST "https://$SITE/api/chat/stream" -H 'Content-Type: application/json' \
  -d '{"query": "Vé tham quan Đại Nội bao nhiêu?"}'
echo
```

*(Giải thích về HTTP/3 & SSE: header `alt-svc` chỉ báo trình duyệt có thể nâng lên HTTP/3 qua UDP `443` ở lượt sau; để xác minh HTTP/3 hoạt động thật, mở DevTools trình duyệt → thẻ **Network** → bật cột **Protocol** xem giá trị `h3` — nếu mạng chặn UDP, hệ thống tự lùi về HTTP/2 `h2` — hoặc thử `curl --http3-only` nếu phiên bản curl máy bạn hỗ trợ. Mở trình duyệt vào `https://<sslip_domain>`, đăng nhập bằng `$AUTH_USER` + mật khẩu vừa tạo, kiểm tra biểu tượng ổ khoá HTTPS hợp lệ, tải trang/CSS/JS, hỏi thử 1 câu thấy chữ chảy từng nhịp và kết thúc bằng sự kiện `done`, và bấm xếp thử 1 lịch trình 2 ngày cùng xuất `.pptx` và Sổ tay `.docx`.)*

**4. Kiểm nhanh dashboard `#/theo-doi` (khi đã đặt `HUE_KHOA_THEO_DOI` trong SSM):**
- Mở `https://$SITE/#/theo-doi` trên trình duyệt (qua Basic Auth cửa vào).
- Khi chưa nhập khoá quản trị: API dò trả `403` (F5 nhiều lần **không** tự khoá IP).
- Nhập đúng `HUE_KHOA_THEO_DOI`: xem tab **Live Trace X-Ray** cho câu hỏi vừa chạy.
- *(Nếu chưa đặt khoá quản trị trong SSM, API trả `503` báo chưa cấu hình; **TUYỆT ĐỐI** không bật `HUE_THEO_DOI_KHONG_KHOA_LOCAL` trên AWS.)*

---

## 4. Đầu ra đúng phải thấy

- `sha256sum -c SHA256SUMS`: mọi dòng kết thúc bằng `OK`.
- `keo_bi_mat_ssm.sh`: `ĐÃ GHI /srv/hue/hue.khoa.env (chmod 600) cho ... khoá: OPENAI_API_KEY ...`.
- `/srv/hue/config/auth.caddy`: quyền `-rw-------` (`600`), chứa khối `basic_auth`.
- `nap_chi_muc.sh`: `chỉ mục trong Qdrant của gói: 9540 điểm · bản ghi dựng trong ảnh: 9540 điểm`.
- `docker compose ... ps`: cả 3 dịch vụ `qdrant`, `app`, `caddy` đều ở trạng thái `Up ... (healthy)` / `running`.
- `ops.preflight --profile aws --strict-demo --json`: `"exit_code": 0`, các mục cần thiết đều `"status": "OK"` (hoặc `"SKIPPED"` riêng `serper` nếu tắt tra web).
- Cửa khoá HTTPS: không đăng nhập trả `401`, đăng nhập đúng trả `200`, `curl ... /health` trả `{"status":"ok", ...}`, câu hỏi thật chảy trực tiếp qua SSE có giá vé Đại Nội kèm nguồn.

---

## 5. Lệnh tự kiểm tra PASS / FAIL

Chạy từ máy WSL sau khi hoàn tất Bước 11 (đặt `SITE`, `ID`, `IP` từ output Tầng `03`):

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1
SITE=$(terraform -chdir=/home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform output -raw sslip_domain)
ID=$(terraform -chdir=/home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform output -raw instance_id)
IP=$(terraform -chdir=/home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform output -raw elastic_ip)
read -r -p "Nhap ten dang nhap cua vao [mac dinh: demo]: " AUTH_USER
AUTH_USER=${AUTH_USER:-demo}

# 1. Cửa khoá Caddy chặn chưa đăng nhập (401), cho qua khi đăng nhập (200) & /docs bị khoá 404
[ "$(curl -s -o /dev/null -w '%{http_code}' "https://$SITE/")" = "401" ] && echo "PASS: Chua dang nhap bi chan 401" || echo "FAIL: Khong chan 401"
[ "$(curl -s -o /dev/null -w '%{http_code}' -u "$AUTH_USER" "https://$SITE/")" = "200" ] && echo "PASS: HTTPS 200 sau dang nhap" || echo "FAIL: HTTPS"
[ "$(curl -s -o /dev/null -w '%{http_code}' -u "$AUTH_USER" "https://$SITE/docs")" = "404" ] && echo "PASS: /docs 404" || echo "FAIL: /docs"

# 2. Cổng nội bộ 8000 của FastAPI KHÔNG lộ ra internet (PASS khi timeout/connection refused)
curl -m 4 -s "http://$IP:8000/health" >/dev/null && echo "FAIL: port 8000 lo ra ngoai!" || echo "PASS: port 8000 duoc bao ve"

# 3. Chặn thân yêu cầu quá 12 MB ở Caddy (PASS khi trả 413)
CODE413=$( (printf '{"query": "'; head -c 13000000 /dev/zero | tr '\0' 'a'; printf '"}') | \
  curl -s -o /dev/null -w '%{http_code}' -u "$AUTH_USER" -X POST -H 'Content-Type: application/json' --data-binary @- "https://$SITE/api/chat" )
[ "$CODE413" = "413" ] && echo "PASS: 413 payload limit" || echo "FAIL: got $CODE413"
```

**4. Chạy `ops.preflight --live` trong container qua phiên SSM chuẩn** *(tốn 1 lượt model OpenAI; bắt buộc truyền `--base-url http://127.0.0.1:8000` vì từ trong container `app` lắng nghe ở cổng `8000`, mặc định profile `aws` gọi cổng `80` sẽ lỗi kết nối)*:

```bash
aws ssm start-session --target "$ID"
# --- Bên trong phiên EC2, chạy tiếp: ---
# sudo bash -lc 'cd /srv/hue && docker compose --env-file hue.env -f compose.yml exec -T app python -m ops.preflight --profile aws --strict-demo --live --json --base-url http://127.0.0.1:8000'
```

---

## 6. Cách lùi, gỡ lỗi hay gặp & lệnh huỷ riêng tầng này

### Gỡ lỗi hay gặp

| Thấy gì | Nguyên nhân | Làm gì |
|---|---|---|
| `keo_bi_mat_ssm.sh` dừng *"không đọc được tham số bắt buộc /hue-rag/prod/OPENAI_API_KEY"* | Chưa nạp bí mật vào SSM ở Guide 1 Bước 6, hoặc sai vùng | Quay lại Guide 1 Bước 6 chạy `aws ssm put-parameter` rồi chạy lại `bash /srv/hue/keo_bi_mat_ssm.sh`. |
| `up -d --wait` báo lỗi, `/health` `degraded`, `generator: not_ready` | Thiếu dòng `OPENAI_API_KEY` trong `hue.khoa.env` hoặc `provider` không phải `openai` | Kiểm tra `hue.khoa.env` và `cau_hinh/settings.yaml`, sau đó chạy `docker compose --env-file hue.env -f compose.yml up -d app` (lưu ý: **`restart` không nạp lại `env_file`**). |
| Mọi thứ xanh nhưng câu hỏi ra `"Không thể tạo câu trả lời vào lúc này."` | Khoá OpenAI sai, bị thu hồi hoặc hết tiền nạp ("xanh giả") | Kiểm tra project trên trang OpenAI → sửa lại SSM (`/hue-rag/prod/OPENAI_API_KEY`) → chạy lại `bash keo_bi_mat_ssm.sh` → `docker compose --env-file hue.env -f compose.yml up -d app`. |
| Trình duyệt báo chứng chỉ không hợp lệ / không xin được TLS | `HUE_SITE` sai, cổng `80`/`443` bị chặn, hoặc chạm hạn mức dùng chung của `sslip.io` với Let's Encrypt | Xem `docker compose --env-file hue.env -f compose.yml logs --tail 80 caddy`; kiểm tra `nslookup "$SITE"` phải ra đúng `elastic_ip`; nếu chạm giới hạn 5 cert/tuần của tên miền thì chờ hoặc dùng tên miền riêng. |
| Chữ trả lời dồn một cục mới hiện, không stream từng chữ | Bị mất `flush_interval -1` hoặc bị nén ở `Caddyfile` | Kiểm tra `Caddyfile` gốc từ S3 rồi chạy `docker compose --env-file hue.env -f compose.yml up -d --force-recreate caddy`. |
| `caddy` báo lỗi thiếu `/etc/caddy/auth.caddy` hoặc không khởi động | Chưa tạo tệp `/srv/hue/config/auth.caddy` (tệp mount với `create_host_path: false`) | Chạy lại Bước 4 tạo `/srv/hue/config/auth.caddy` quyền `600`, rồi chạy `docker compose --env-file hue.env -f compose.yml up -d --force-recreate caddy`. |
| `ops.preflight --live` trong container báo lỗi kết nối cổng 80 | Chạy trong container `app` nhưng quên truyền `--base-url http://127.0.0.1:8000` | Thêm `--base-url http://127.0.0.1:8000` vào lệnh `ops.preflight --live` (app nghe ở cổng `8000`, không phải `80`). |
| `ops.preflight` báo `osm_tiles` hoặc `nchmf` `DEGRADED` khi bật `--strict-demo` | Nguồn ngoài tạm chập chờn từ AWS | Chờ 30s chạy lại `ops.preflight`; nếu `osm_tiles` bị chặn UA thì kiểm tra log kết nối ra ngoài của SG. |

*(Cảnh báo bảo mật: tuyệt đối không chạy `docker compose config` rồi dán đầu ra ra ngoài vì lệnh đó in nguyên nội dung `hue.khoa.env`.)*

### Lệnh tắt riêng cụm Docker (giữ máy & dữ liệu)
Nếu chỉ muốn tạm tắt 3 hộp Docker trên máy chủ mà **giữ nguyên** chứng chỉ HTTPS (`caddy_data`), chỉ mục Qdrant và 2 file `hue*.env`:

```bash
cd /srv/hue
docker compose --env-file hue.env -f compose.yml down
```

**Tuyệt đối không dùng `down -v`**: tham số `-v` sẽ xoá sạch volume `caddy_data` chứa chứng chỉ HTTPS Let's Encrypt. Muốn phá hẳn máy ảo để ngừng tính tiền EC2/EIP, quay về mục 6 của Guide 3 (hoặc Guide 7).
