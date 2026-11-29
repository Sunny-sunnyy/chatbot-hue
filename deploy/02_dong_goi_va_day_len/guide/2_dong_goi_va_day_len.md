# Guide 2 — Dựng ảnh Docker, test trọn gói ở máy, đóng gói & đẩy lên ECR + S3 (`02_dong_goi_va_day_len`)

- **Vị trí trong bộ deploy:** Khâu `02` (chạy trên máy WSL local). Guide trước: [`1_tao_nen_tang_va_bi_mat.md`](../../01_nen_tang_va_bi_mat/guide/1_tao_nen_tang_va_bi_mat.md). Guide kế: [`3_dung_may_chu_va_mang.md`](../../03_mang_va_may_chu/guide/3_dung_may_chu_va_mang.md).
- **Trạng thái kiểm chứng:** `dung_ngu_canh.py --chi-kiem` và toàn bộ script `.sh` trong `deploy/02_dong_goi_va_day_len/docker/` đã qua kiểm tra cú pháp và đối chiếu bảng dữ liệu local; thao tác đẩy thật lên ECR/S3 của tài khoản AWS mới chưa từng chạy trên AWS thật.

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
1. Đối chiếu đủ `11` file dữ liệu riêng tư trong `data/` khớp với `settings.yaml` của commit phát hành (`origin/main`).
2. Dựng ảnh Docker chuẩn `linux/amd64` mang tên `hue-rag-app:<sha>` từ **đúng 1 commit** sạch, tích hợp sẵn mô hình nhúng `intfloat/multilingual-e5-small` offline và giao diện `frontend/dist`.
3. Chạy thử trọn gói 3 hộp (`qdrant` + `app` + `caddy`) ngay trên máy local cổng `8880` (`thu_o_may.sh`) bằng khoá OpenAI riêng để chắc chắn ứng dụng trả lời thật được trước khi đưa lên AWS.
4. Đóng gói bộ vật tư nhẹ (`qdrant.snapshot`, `compose.yml`, `Caddyfile`, `nap_chi_muc.sh`, `keo_bi_mat_ssm.sh`, `cau_hinh/`, `SHA256SUMS`) bằng `dong_goi.sh` (chế độ `--mode ecr`), rồi đẩy ảnh lên **Amazon ECR Private** và đẩy gói nhẹ lên **Amazon S3** bằng `day_ecr.sh`.

### Chi phí
- **AWS:** lưu ảnh trên ECR (`$0,10/GB-tháng`, ảnh `~3,6 GB` ≈ `$0,36/tháng`) và lưu `qdrant.snapshot` trên S3 (`$0,025/GB-tháng`, `~80 MB` ≈ vài xu/tháng). Đẩy/kéo cùng vùng `ap-southeast-1` không mất phí băng thông vào.
- **OpenAI:** test thử 2–3 lượt ở Bước 4 tốn vài xu USD.

### Điều kiện vào
- Đã hoàn tất **Guide 0** và **Guide 1**: có hồ sơ `hue-rag-deploy`, đã `terraform apply` tầng `01` lấy được tên thùng S3 và URL ECR.
- Trên máy WSL:
  - Docker đang chạy; RAM khả dụng **từ `4 GB` trở lên** (`free -m` cột `available >= 4000`) và không chạy đồng thời tác vụ nặng khác.
  - Qdrant local đang bật tại cổng **`6335`** (`scripts/bat_he_thong.sh` hoặc container Qdrant dự án) với đủ **`9.540` điểm** khớp commit sẽ build.
- Tạo tạm 1 file khoá OpenAI riêng chỉ cho bước test ở Bước 4 (tuyệt đối **không** dùng file `.env` gốc của dự án vì `thu_o_may.sh` từ chối đọc `.env`).

---

## 2. Đầu vào cần chép từ bước trước

Lấy từ `deploy/01_nen_tang_va_bi_mat/terraform/` (Guide 1):

```bash
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1
cd /home/minhhieu/hue_rag/deploy/01_nen_tang_va_bi_mat/terraform
THUNG=$(terraform output -raw artifact_bucket_name)
ECR_URL=$(terraform output -raw ecr_repository_url)
echo "THUNG=$THUNG"
echo "ECR_URL=$ECR_URL"
```

---

## 3. Từng lệnh chạy theo thứ tự (kèm giải thích vì sao)

*(Giữ nguyên cửa sổ terminal đã có biến `THUNG` và `ECR_URL` ở trên; nếu mở cửa sổ mới thì chạy lại 6 dòng ở mục 2.)*

### Bước 1 — Đối chiếu 0 đồng các file dữ liệu riêng tư trước khi dựng ảnh
Vào thư mục gốc của cây làm việc (thường là `/home/minhhieu/hue_rag`):

```bash
cd /home/minhhieu/hue_rag
git fetch origin
uv run --project backend --no-sync python deploy/02_dong_goi_va_day_len/docker/dung_ngu_canh.py \
  --ref origin/main --du-lieu /home/minhhieu/hue_rag/data --chi-kiem
```

- *Vì sao:* ảnh Docker của `hue_rag` phải mang theo các file bảng dữ liệu riêng từ `data/` (`9` file bảng cấu hình trong `settings.yaml` + `2` file bản ghi chỉ mục). Lệnh `--chi-kiem` kiểm tra đủ `11/11` file tồn tại và khớp mã băm trước khi mất vài phút build Docker.
- **Kỳ vọng:** mọi dòng đều kết thúc bằng `có`, dòng cuối ghi `thiếu 0`. Nếu có dòng `THIẾU` → dừng ngay.

### Bước 2 — Dựng ảnh Docker `linux/amd64` từ commit `origin/main`

```bash
cd /home/minhhieu/hue_rag
deploy/02_dong_goi_va_day_len/docker/dung_anh.sh origin/main
```

- *Vì sao:* script tạo thư mục ngữ cảnh tạm `/tmp/hue_ngu_canh.*`, build ảnh nền `x86_64` (`linux/amd64`, khớp máy EC2 `t3a`), kiểm tra `0` file cấm (`*sealed*`, `.env`, `/rieng/`, `_source-dumps`, `/evaluation/`), kiểm tra đủ `269` bài kho, kiểm tra `e5-small` và `tiktoken` nạp offline được khi ngắt mạng (`--network none`), rồi tự xoá thư mục tạm.
- **Ghi lại mã `<sha>` 7 ký tự** in ở dòng cuối (ví dụ `f62cd51`). Đặt thành biến để các bước sau không gõ nhầm:

```bash
SHA=<7-ky-tu-sha-vua-in>
echo "SHA=$SHA"
```

### Bước 3 — Tạo file khoá tạm riêng cho lượt test local
*(Không dán khoá vào cửa sổ agent; dùng `install -m 600` để cấp quyền chỉ-chủ-sở-hữu-đọc ngay từ lúc tạo file rỗng.)*

```bash
install -m 600 /dev/null ~/hue_khoa_thu.env
nano ~/hue_khoa_thu.env
# Gõ đúng 1 dòng: OPENAI_API_KEY=<khoá từ project hue-rag-deploy ở Guide 0>
# Lưu (Ctrl+O, Enter) rồi thoát (Ctrl+X)
ls -l ~/hue_khoa_thu.env
```

### Bước 4 — Chạy thử trọn gói 3 hộp trên máy local (cổng `8880`)
Bật bộ 3 hộp thử nghiệm (`qdrant` + `app` + `caddy`, không đụng server local `8010` và chỉ đọc snapshot từ Qdrant `6335`):

```bash
cd /home/minhhieu/hue_rag
HUE_IMAGE="hue-rag-app:$SHA" HUE_KHOA_ENV="$HOME/hue_khoa_thu.env" \
  deploy/02_dong_goi_va_day_len/docker/thu_o_may.sh len
deploy/02_dong_goi_va_day_len/docker/thu_o_may.sh kiem
```

- *Vì sao:* `len` ép cấu hình thử sang `provider: openai`, user `hue` (UID `10001`), nạp snapshot Qdrant và chờ `/health` báo `ok`. `kiem` kiểm tra `0 USD`: HTTP `200`, Security Headers, `Cache-Control`, `/docs` trả `404`, `269 bài`, và thân `13 MB` bị Caddy chặn trả `413`.
- **Chạy tiếp 2 lệnh `curl` có phí** do `thu_o_may.sh kiem` in ra ở cuối để kiểm chứng:
  1. Một lượt **Xếp lịch thật** (kiểm chứng ảnh mang đủ bảng điểm/quán, không bị rơi vào câu dự phòng).
  2. Một câu hỏi **Streaming thật** (`"Vé tham quan Đại Nội bao nhiêu?"`) để chắc chắn khoá OpenAI hoạt động thật (không bị "xanh giả" của `/health`).
- Sau khi kiểm tra xong, **dọn sạch ngay cụm thử nghiệm và xoá file khoá tạm**:

```bash
deploy/02_dong_goi_va_day_len/docker/thu_o_may.sh don
rm -f ~/hue_khoa_thu.env
```

### Bước 5 — Đóng gói bộ vật tư nhẹ cho chế độ ECR (`--mode ecr`)

```bash
cd /home/minhhieu/hue_rag
deploy/02_dong_goi_va_day_len/docker/dong_goi.sh "$SHA" openai --mode ecr
```

- *Vì sao:* xuất ra thư mục `~/hue_goi_<sha>/` gồm `qdrant.snapshot` (chụp từ Qdrant `6335`), `compose.yml`, `Caddyfile`, `nap_chi_muc.sh`, `keo_bi_mat_ssm.sh`, thư mục `cau_hinh/` (đã ghi sẵn `provider: openai`, ép tắt `so_tay: false`, `ho_so_chu_de: false`, `slide_designer_cfg.use_llm: false` để bảo vệ RAM `2 GiB` và chi phí OpenAI), và `SHA256SUMS`. Chế độ `--mode ecr` không nén `app_<sha>.tar.gz` vì ảnh sẽ đi trực tiếp qua Amazon ECR Private.

### Bước 6 — Đẩy ảnh Docker lên ECR Private & đẩy gói nhẹ lên S3

```bash
cd /home/minhhieu/hue_rag
deploy/02_dong_goi_va_day_len/docker/day_ecr.sh "$SHA" "$ECR_URL" "$THUNG"
```

- *Vì sao:* script kiểm lại `sha256sum -c SHA256SUMS`, đăng nhập ECR bằng profile `hue-rag-deploy`, đẩy `${ECR_URL}:${SHA}`, chờ đọc kết quả quét lỗ hổng `scan_on_push`, và đồng bộ thư mục `~/hue_goi_<sha>/` lên `s3://${THUNG}/${SHA}/`.

---

## 4. Đầu ra đúng phải thấy

- Cuối Bước 2 (`dung_anh.sh`):
  `XONG: hue-rag-app:<sha> · 3.xGB · 269 bài kho · 0 file cấm`
- Cuối Bước 4 (`thu_o_may.sh kiem` + 2 lệnh `curl`):
  - `trang chủ: 200`, `UID hộp app: 10001`, `/docs: 404`, `269 bài`, `thân JSON 13 MB: 413`.
  - Lượt Xếp lịch trả HTTP `200` với mô tả đầy đủ từng điểm.
  - Câu `"Vé tham quan Đại Nội bao nhiêu?"` stream ra câu trả lời có giá vé và nguồn (không báo `"Không thể tạo câu trả lời vào lúc này."`).
- Cuối Bước 5 (`dong_goi.sh`):
  `chế độ: ecr · model viết của gói: openai — máy đích kéo bí mật từ SSM bằng keo_bi_mat_ssm.sh`
  `XONG: /home/<user>/hue_goi_<sha> ...`
- Cuối Bước 6 (`day_ecr.sh`):
  In ra `==> ECR Digest: sha256:...`, `==> Scan status: COMPLETE ...`, danh sách `7` mục trên S3 (`Caddyfile`, `SHA256SUMS`, `cau_hinh/`, `compose.yml`, `keo_bi_mat_ssm.sh`, `nap_chi_muc.sh`, `qdrant.snapshot`), và dòng cuối:
  `XONG: ảnh <ECR_URL>:<sha> (sha256:...) và gói nhẹ s3://<THUNG>/<sha>/ đã sẵn sàng.`

---

## 5. Lệnh tự kiểm tra PASS / FAIL

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1

# 1. Xác nhận mã băm gói ở máy khớp 100% (PASS khi mọi dòng đều OK)
( cd "$HOME/hue_goi_$SHA" && sha256sum -c SHA256SUMS )

# 2. Xác nhận cấu hình gói đã đặt provider: openai và tắt tính năng tốn RAM/chi phí
grep -nE '^\s*(provider|so_tay|ho_so_chu_de|use_llm):' "$HOME/hue_goi_$SHA/cau_hinh/settings.yaml"

# 3. Xác nhận ảnh có mặt trên Amazon ECR Private (PASS khi in ra tag đúng $SHA)
aws ecr describe-images --repository-name hue-rag-app --image-ids "imageTag=$SHA" \
  --query 'imageDetails[0].[imageTags[0],imageSizeInBytes,imageScanStatus.status]' --output text

# 4. Xác nhận gói nhẹ đủ file trên S3 (PASS khi liệt kê đủ các file trong s3://$THUNG/$SHA/)
aws s3 ls "s3://$THUNG/$SHA/" --recursive --human-readable
```

---

## 6. Cách lùi, gỡ lỗi hay gặp & lệnh huỷ riêng tầng này

### Gỡ lỗi hay gặp

| Thấy gì | Nguyên nhân | Làm gì |
|---|---|---|
| `dung_ngu_canh.py` báo `THIẾU data/...` | Bảng dữ liệu riêng trong `data/` chưa khớp với `settings.yaml` của commit | Kiểm tra lại file trong `data/`; không sửa bừa `settings.yaml` để ép qua. |
| `dung_anh.sh` dừng vì *"kho lệch băm với chỉ mục"* | Kho ở commit mới hơn bản chụp chỉ mục Qdrant `6335` đang chạy | Cập nhật lại chỉ mục Qdrant local rồi mới chạy `dung_anh.sh`. |
| `thu_o_may.sh len` báo `RAM khả dụng dưới 4 GB` | Máy WSL đang mở quá nhiều tiến trình nặng | Tắt bớt ứng dụng / container khác rồi chạy lại. |
| `thu_o_may.sh len` xanh nhưng hỏi câu thật ra `"Không thể tạo câu trả lời vào lúc này."` | Sai khoá OpenAI trong `~/hue_khoa_thu.env`, khoá bị thu hồi, hoặc hết số dư ("xanh giả") | Kiểm tra lại project `hue-rag-deploy` trên trang OpenAI → sửa `~/hue_khoa_thu.env` → `thu_o_may.sh don` rồi `len` lại. |
| `day_ecr.sh` báo `ImageTagAlreadyExistsException` khi đẩy cùng `<sha>` | Repo ECR cấu hình `IMMUTABLE` không cho ghi đè cùng tag | Đây là cơ chế an toàn chống ghi đè nhầm; nếu đã sửa code thì commit mới sẽ có `<sha>` mới, hoặc giữ nguyên nếu ảnh `<sha>` đó đã đẩy thành công trước đó. |
| Cần chuyển gói ngoại tuyến không qua ECR *(tuỳ chọn)* | Mạng máy chủ không kéo được ECR hoặc muốn lưu file nén dự phòng | Chạy `dong_goi.sh "$SHA" openai --mode tar` để tạo thêm `app_<sha>.tar.gz` rồi đẩy lên S3. |

### Lệnh dọn dẹp / Huỷ riêng khâu này
*(Giữ lại gói hiện tại và gói liền trước để dùng cho bước 4 và tính năng lùi bản trong 30 giây ở Guide 6. Chỉ xoá các bản cũ hơn hoặc file khoá thử.)*

```bash
# Bắt buộc: chắc chắn không còn ~/hue_khoa_thu.env sau khi test xong
rm -f ~/hue_khoa_thu.env

# Dọn bản cũ trên máy WSL (thay <sha_cu>)
rm -rf "$HOME/hue_goi_<sha_cu>"
docker image rm "hue-rag-app:<sha_cu>" 2>/dev/null || true

# Dọn gói nhẹ cũ trên S3 (thay <sha_cu>)
aws s3 rm "s3://$THUNG/<sha_cu>/" --recursive
```
