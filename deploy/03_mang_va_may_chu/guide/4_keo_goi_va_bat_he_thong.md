# Guide 4 — Kéo gói từ ECR + S3, nạp bí mật SSM, bật hệ thống & kiểm tra `7/7 OK` (`03_mang_va_may_chu`)

- **Vị trí trong bộ deploy:** Khâu `03` (bước kích hoạt ứng dụng trên máy chủ EC2). Guide trước: [`3_dung_may_chu_va_mang.md`](./3_dung_may_chu_va_mang.md). Guide kế: [`5_bat_giam_sat_va_kiem_tra.md`](../../04_giam_sat_va_quan_sat/guide/5_bat_giam_sat_va_kiem_tra.md).
- **Trạng thái kiểm chứng:** `ops.preflight --profile aws --strict-demo --json` và cấu trúc 3 hộp (`qdrant` + `app` + `caddy`) đã được kiểm chứng ở local; phần kéo ảnh ECR, nạp bí mật SSM, cấp chứng chỉ Let's Encrypt cho `.sslip.io` và chạy trực tiếp trên EC2 `ap-southeast-1` sẽ được kiểm chứng khi bạn chạy thật lần đầu.

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
Biến máy chủ EC2 trống ở Guide 3 thành trang web trợ lý Huế chạy thật qua HTTPS & HTTP/3 QUIC:
1. Tải gói cấu hình + `qdrant.snapshot` từ S3 và kiểm khớp `sha256sum`.
2. Kéo 3 bí mật từ **SSM Parameter Store** xuống `/srv/hue/hue.khoa.env` (`chmod 600`) bằng `keo_bi_mat_ssm.sh` (tuyệt đối không gõ tay hay lộ bí mật ra shell history).
3. Đăng nhập Amazon ECR Private bằng IAM Role của máy EC2 và `docker pull` ảnh `hue-rag-app:<sha>`.
4. Nạp đủ `9.540` điểm chỉ mục vào Qdrant qua `nap_chi_muc.sh`.
5. Bật 3 hộp (`qdrant`, `app`, `caddy`) bằng Docker Compose.
6. Vượt qua cổng kiểm bắt buộc **`python -m ops.preflight --profile aws --strict-demo --json` (`7/7 OK`)** ngay bên trong container `app`, và kiểm tra thực tế HTTPS, HTTP/3, SSE streaming cùng 1 câu hỏi thật.

### Chi phí
- Máy EC2 đang bật tính phí theo giờ như Guide 3 (`$0,0472/h` + EBS + EIP); tải gói S3 và kéo ảnh ECR cùng vùng `ap-southeast-1` tốn **`$0`**.
- Phép kiểm tra `ops.preflight` mặc định (không truyền `--live`) gọi OpenAI endpoint `/v1/models/gpt-6-luna` tốn **`$0`**; câu hỏi kiểm tra thật cuối guide tốn vài phần nghìn USD OpenAI.

### Điều kiện vào
- Đã hoàn tất **Guide 1** (đã nạp `/hue-rag/prod/OPENAI_API_KEY` vào SSM), **Guide 2** (đã đẩy ảnh `<sha>` lên ECR và gói nhẹ lên S3), và **Guide 3** (EC2 `Online`, `cloud-init status --wait` báo `done`).

---

## 2. Đầu vào cần chép từ bước trước

Chạy trên máy WSL để lấy `ID` (`instance_id`), `SITE` (`sslip_domain`) và kiểm lại `<sha>` vừa đẩy ở Guide 2:

```bash
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1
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

Bên trong cửa sổ lệnh của EC2, chuyển sang `root`, vào `/srv/hue` và nạp thông tin môi trường máy (`HUE_THUNG`, `HUE_ECR_REPO`, `AWS_DEFAULT_REGION`, `HUE_SSM_PREFIX`):

```bash
sudo -i
cd /srv/hue
set -a; . ./may.env; set +a
echo "THUNG=$HUE_THUNG | ECR=$HUE_ECR_REPO | PREFIX=$HUE_SSM_PREFIX"
```

*(Lưu ý: nếu phiên Session Manager để lâu bị ngắt giữa chừng, mở lại bằng `aws ssm start-session --target "$ID"`, chạy lại 4 dòng trên và đặt lại biến `SHA=<sha>` rồi làm tiếp từ bước đang dở.)*

### Bước 2 — Tải gói cấu hình & snapshot từ S3, kiểm băm SHA256
Liệt kê để xác nhận đúng `<sha>` trên S3 rồi tải về `/srv/hue`:

```bash
aws s3 ls "s3://$HUE_THUNG/"
SHA=<7-ky-tu-sha-cua-ban>
aws s3 cp "s3://$HUE_THUNG/$SHA/" . --recursive
sha256sum -c SHA256SUMS
```

- *Vì sao:* kiểm băm xác nhận 7 mục (`qdrant.snapshot`, `compose.yml`, `Caddyfile`, `nap_chi_muc.sh`, `keo_bi_mat_ssm.sh`, `cau_hinh/settings.yaml`, `cau_hinh/logging.yaml`) không bị hỏng khi truyền qua mạng. Nếu có dòng `FAILED` → dừng ngay, không chạy bước tiếp.

### Bước 3 — Kéo bí mật từ SSM Parameter Store ra `/srv/hue/hue.khoa.env` (`chmod 600`)

```bash
bash /srv/hue/keo_bi_mat_ssm.sh
ls -l /srv/hue/hue.khoa.env
```

- *Vì sao:* script dùng quyền IAM của máy EC2 lấy `/hue-rag/prod/OPENAI_API_KEY` (bắt buộc) và `SERPER_API_KEY`, `HUE_KHOA_THEO_DOI` (nếu đã nạp ở Guide 1), ghi nguyên tử ra file quyền `-rw-------` (`600`) mà không in nội dung bí mật ra màn hình.

### Bước 4 — Đăng nhập ECR và kéo ảnh Docker `hue-rag-app:<sha>`

```bash
ECR_REGISTRY=${HUE_ECR_REPO%%/*}
aws ecr get-login-password --region "$AWS_DEFAULT_REGION" | docker login --username AWS --password-stdin "$ECR_REGISTRY"
docker pull "${HUE_ECR_REPO}:${SHA}"
```

- *Vì sao:* ảnh nằm sẵn trong Amazon ECR Private cùng vùng Singapore nên kéo về máy EC2 rất nhanh và miễn phí lưu lượng.

### Bước 5 — Tạo file cấu hình không bí mật `/srv/hue/hue.env`
*(Thay `<sslip_domain>` bằng giá trị `SITE` đã lấy ở mục 2, ví dụ `13-250-1-2.sslip.io`, hoặc tên miền riêng đã trỏ A record về IP tĩnh.)*

```bash
cat > /srv/hue/hue.env <<EOF
HUE_IMAGE=${HUE_ECR_REPO}:${SHA}
HUE_SITE=<sslip_domain>
HUE_GIT_SHA=${SHA}
HUE_LUOT_MOI_NGAY=50
HUE_LUOT_TONG_MOI_NGAY=500
HUE_TRA_WEB=false
HUE_OMP_THREADS=2
EOF
cat /srv/hue/hue.env
```

*(Nếu bạn đã nạp `SERPER_API_KEY` vào SSM và muốn bật mục "Tham khảo thêm từ web", đổi `HUE_TRA_WEB=true`.)*

### Bước 6 — Kiểm tra `provider: openai` & đủ `11` file dữ liệu riêng tư trong ảnh

```bash
grep -n '^  provider:' /srv/hue/cau_hinh/settings.yaml

docker run --rm --network none -v "$PWD/cau_hinh:/c:ro" --entrypoint sh "${HUE_ECR_REPO}:${SHA}" -c '
  cd /app/backend; t=0
  for f in $(grep -o "\.\./data/[^\"[:space:]]*" /c/settings.yaml | sort -u); do
    [ -e "$f" ] || { echo "THIEU trong anh: $f"; t=1; }
  done
  [ "$t" = 0 ] && echo "DU: moi file bang ma cau hinh tro toi deu co trong anh"; exit $t'
```

- *Vì sao:* `compose.yml` gắn **cả thư mục** `./cau_hinh` vào `/app/backend/config` (bài học thực tế: gắn đơn lẻ 1 file khiến `docker compose restart` lỗi khi sửa file bằng `sed`/`nano` do đổi inode). Lệnh kiểm tra này đảm bảo `cau_hinh/settings.yaml` ngoài host khớp 100% với các file bảng bên trong ảnh Docker.

### Bước 7 — Nạp chỉ mục Qdrant & kiểm khớp chính xác `9.540` điểm

```bash
cd /srv/hue
bash /srv/hue/nap_chi_muc.sh
```

- *Vì sao:* chạy `bash` (vì tải qua S3 làm mất quyền thực thi `+x`), khởi động hộp `qdrant`, nạp `qdrant.snapshot`, rồi đếm chính xác số điểm so với bản ghi dựng trong ảnh (`/app/data/full_corpus_builds/hue_full_corpus_7a2_e5_small_384.json`). Lệch số điểm → script tự dừng ngay.

### Bước 8 — Bật trọn bộ 3 hộp Docker (`qdrant`, `app`, `caddy`)

```bash
cd /srv/hue
install -d -m 755 -o 10001 -g 10001 /srv/hue/logs
docker compose --env-file hue.env -f compose.yml up -d --wait
docker compose --env-file hue.env -f compose.yml ps
```

- *Vì sao:* `logs` thuộc sở hữu `10001:10001` (UID của user `hue` trong container `app`); `up -d --wait` đợi cho tới khi `/health` báo `"status": "ok"` (khoảng 15–45 giây). Khi Caddy lên lần đầu với `HUE_SITE`, Caddy sẽ tự động gọi Let's Encrypt qua cổng `80`/`443` xin chứng chỉ TLS và lưu vào volume `caddy_data`.

### Bước 9 — BẮT BUỘC: Chạy cổng kiểm `ops.preflight` (`7/7 OK`) ngay trong container `app`

```bash
cd /srv/hue
docker compose --env-file hue.env -f compose.yml exec app \
  python -m ops.preflight --profile aws --strict-demo --json
```

- *Vì sao:* sau bản vá hậu GPT 6.2 Sol, lệnh `ops.preflight --profile aws --strict-demo --json` chạy trực tiếp bên trong container đích kiểm tra đồng loạt **`7` hạng mục**: `openai` (khoá & model `gpt-6-luna`), `qdrant` (`9.540` điểm + tìm kiếm thật), `serper` (`SKIPPED` nếu `HUE_TRA_WEB=false`, hoặc `OK` nếu `true`), `open_meteo`, `nchmf`, `osm_tiles`, và `local_assets` (`frontend/dist/index.html`, `47` ảnh lịch, `136` cơ sở lưu trú). Bắt buộc `exit_code: 0` và không có mục nào `BLOCKED`/`DEGRADED`!

Thoát phiên máy chủ về máy WSL của bạn (`exit` 2 lần):

```bash
exit
exit
```

### Bước 10 — BẮT BUỘC: Kiểm tra HTTPS, HTTP/3, SSE streaming & 1 câu hỏi thật từ bên ngoài (trên máy WSL)
*(Thay `<sslip_domain>` bằng giá trị `$SITE` của bạn.)*

```bash
SITE=<sslip_domain>

# 1. Kiểm tra /health và /docs (404) qua HTTPS
curl -s "https://$SITE/health"; echo
curl -s -o /dev/null -w '/docs status: %{http_code}\n' "https://$SITE/docs"

# 2. Kiểm tra phản hồi HTTP/2 hoặc HTTP/3 QUIC và nén zstd/gzip cho tài nguyên tĩnh
curl -sI -H 'Accept-Encoding: zstd, gzip' "https://$SITE/" | grep -iE '^(http/|content-encoding:|strict-transport-security:|alt-svc:)'

# 3. BẮT BUỘC: hỏi 1 câu thật qua luồng SSE (tránh lỗi "xanh giả" của /health)
curl -s -N -X POST "https://$SITE/api/chat/stream" -H 'Content-Type: application/json' \
  -d '{"query": "Vé tham quan Đại Nội bao nhiêu?"}' | tail -c 1500
```

Cuối cùng, mở trình duyệt tại `https://<sslip_domain>`: kiểm tra biểu tượng ổ khoá HTTPS hợp lệ, hỏi thử 1 câu (chữ chảy dần từng cụm, không hiện 1 cục) và bấm xếp thử 1 lịch trình 2 ngày trên trang Lên kế hoạch.

---

## 4. Đầu ra đúng phải thấy

- `sha256sum -c SHA256SUMS`: mọi dòng kết thúc bằng `OK`.
- `keo_bi_mat_ssm.sh`: `ĐÃ GHI /srv/hue/hue.khoa.env (chmod 600) cho ... khoá: OPENAI_API_KEY ...`.
- `nap_chi_muc.sh`: `chỉ mục trong Qdrant của gói: 9540 điểm · bản ghi dựng trong ảnh: 9540 điểm`.
- `docker compose ... ps`: cả 3 dịch vụ `qdrant`, `app`, `caddy` đều ở trạng thái `Up ... (healthy)` / `running`.
- `ops.preflight --profile aws --strict-demo --json`: `"exit_code": 0`, các mục cần thiết đều `"status": "OK"` (hoặc `"SKIPPED"` riêng `serper` nếu tắt tra web).
- `curl https://$SITE/health`: `{"status":"ok", ...}` và câu hỏi thật trả về giá vé Đại Nội kèm nguồn (chữ chảy mượt qua SSE).

---

## 5. Lệnh tự kiểm tra PASS / FAIL

Chạy từ máy WSL sau khi hoàn tất Bước 10:

```bash
# 1. Trang chủ HTTPS 200 & /docs bị khoá 404
[ "$(curl -s -o /dev/null -w '%{http_code}' "https://$SITE/")" = "200" ] && echo "PASS: HTTPS 200" || echo "FAIL: HTTPS"
[ "$(curl -s -o /dev/null -w '%{http_code}' "https://$SITE/docs")" = "404" ] && echo "PASS: /docs 404" || echo "FAIL: /docs"

# 2. Cổng nội bộ 8000 của FastAPI KHÔNG lộ ra internet (PASS khi timeout/connection refused)
IP=$(cd /home/minhhieu/hue_rag/deploy/03_mang_va_may_chu/terraform && terraform output -raw elastic_ip)
curl -m 4 -s "http://$IP:8000/health" >/dev/null && echo "FAIL: port 8000 lo ra ngoai!" || echo "PASS: port 8000 duoc bao ve"

# 3. Chặn thân yêu cầu quá 12 MB ở Caddy (PASS khi trả 413)
CODE413=$( (printf '{"query": "'; head -c 13000000 /dev/zero | tr '\0' 'a'; printf '"}') | \
  curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' --data-binary @- "https://$SITE/api/chat" )
[ "$CODE413" = "413" ] && echo "PASS: 413 payload limit" || echo "FAIL: got $CODE413"

# 4. Hỏi 1 lượt live qua preflight --live
aws ssm start-session --target "$ID" --document-name AWS-StartInteractiveCommand \
  --parameters '{"command":["sudo bash -lc \"cd /srv/hue && docker compose --env-file hue.env -f compose.yml exec -T app python -m ops.preflight --profile aws --strict-demo --live --json\""]}'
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
| `ops.preflight` báo `osm_tiles` hoặc `nchmf` `DEGRADED` khi bật `--strict-demo` | Nguồn ngoài tạm chập chờn từ AWS | Chờ 30s chạy lại `ops.preflight`; nếu `osm_tiles` bị chặn UA thì kiểm tra log kết nối ra ngoài của SG. |

*(Cảnh báo bảo mật: tuyệt đối không chạy `docker compose config` rồi dán đầu ra ra ngoài vì lệnh đó in nguyên nội dung `hue.khoa.env`.)*

### Lệnh tắt riêng cụm Docker (giữ máy & dữ liệu)
Nếu chỉ muốn tạm tắt 3 hộp Docker trên máy chủ mà **giữ nguyên** chứng chỉ HTTPS (`caddy_data`), chỉ mục Qdrant và 2 file `hue*.env`:

```bash
cd /srv/hue
docker compose --env-file hue.env -f compose.yml down
```

**Tuyệt đối không dùng `down -v`**: tham số `-v` sẽ xoá sạch volume `caddy_data` chứa chứng chỉ HTTPS Let's Encrypt. Muốn phá hẳn máy ảo để ngừng tính tiền EC2/EIP, quay về mục 6 của Guide 3 (hoặc Guide 7).
