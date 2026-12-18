# Guide 2 — Dựng ảnh Docker, test trọn gói ở máy, đóng gói & đẩy lên ECR + S3 (`02_dong_goi_va_day_len`)

- **Vị trí trong bộ deploy:** Khâu `02` (chạy trên máy WSL local). Guide trước: [`1_tao_nen_tang_va_bi_mat.md`](../../01_nen_tang_va_bi_mat/guide/1_tao_nen_tang_va_bi_mat.md). Guide kế: [`3_dung_may_chu_va_mang.md`](../../03_mang_va_may_chu/guide/3_dung_may_chu_va_mang.md).
- **Trạng thái kiểm chứng:** `dung_ngu_canh.py --chi-kiem` và toàn bộ script `.sh` trong `deploy/02_dong_goi_va_day_len/docker/` đã qua kiểm tra cú pháp và đối chiếu bảng dữ liệu local; thao tác đẩy thật lên ECR/S3 của tài khoản AWS mới chưa từng chạy trên AWS thật.

---

## 1. Mục tiêu, chi phí & điều kiện vào

### Mục tiêu
1. Đối chiếu đủ `11` file dữ liệu riêng tư trong `data/` khớp với `settings.yaml` của commit phát hành (`origin/main`).
2. Dựng ảnh Docker chuẩn `linux/amd64` mang tên `hue-rag-app:<sha>` từ **đúng 1 commit** sạch, cài runtime ONNX gọn nhẹ (`onnxruntime`, `sentencepiece`, `ortools`, không gồm `torch`/nhóm `ml` và **không** nhúng mô hình embedding vào ảnh — gắn chỉ-đọc tại `/app/models/` lúc chạy) và giao diện `frontend/dist`.
3. Chạy thử trọn gói 3 hộp (`qdrant` + `app` + `caddy`) ngay trên máy local cổng `8880` (`thu_o_may.sh`) bằng khoá OpenAI riêng để chắc chắn ứng dụng trả lời thật được trước khi đưa lên AWS.
4. Đóng gói bộ vật tư sạch (`qdrant.snapshot`, `compose.yml`, `Caddyfile`, `nap_chi_muc.sh`, `keo_bi_mat_ssm.sh`, `cau_hinh/logging.yaml`, `cau_hinh/settings.yaml`, tuỳ chọn `models/` khi đặt `HUE_MODELS_SRC`, và `SHA256SUMS`) vào thư mục rỗng bằng `dong_goi.sh` (chế độ `--mode ecr`), rồi đẩy ảnh lên **Amazon ECR Private** và tải đúng các file trong bảng kê `SHA256SUMS` lên **Amazon S3** bằng `day_ecr.sh`.

### Chi phí
- **AWS:** lưu ảnh trên ECR (`$0,10/GB-tháng`, ảnh ONNX đã tách `torch` và mô hình embedding — mục tiêu `< 1,0 GB` ≈ `~$0,10/tháng`, cần đối chiếu số thật sau khi build) và lưu `qdrant.snapshot` trên S3 (`$0,025/GB-tháng`, `~80 MB` ≈ vài xu/tháng; nếu đóng gói kèm `7` tệp ONNX tối giản `models/` qua `HUE_MODELS_SRC`, thêm `~911 MiB` / `~955 MB` ≈ `~$0,024/tháng` mỗi bản). Đẩy/kéo cùng vùng `ap-southeast-1` không mất phí băng thông vào.
- **OpenAI:** test thử 2–3 lượt ở Bước 4 tốn vài xu USD.

### Điều kiện vào
- Đã hoàn tất **Guide 0** và **Guide 1**: có hồ sơ `hue-rag-deploy`, đã `terraform apply` tầng `01` lấy được tên thùng S3 và URL ECR.
- Trên máy WSL:
  - Docker đang chạy; RAM khả dụng **từ `4 GB` trở lên** (`free -m` cột `available >= 4000`) và không chạy đồng thời tác vụ nặng khác.
  - Qdrant local đang bật tại cổng **`6335`** (`scripts/bat_he_thong.sh` hoặc container Qdrant dự án) với đủ **`9.540` điểm** khớp commit sẽ build.
- Tạo tạm 1 file khoá OpenAI riêng chỉ cho bước test ở Bước 4 (tuyệt đối **không** dùng file `.env` gốc của dự án vì `thu_o_may.sh` từ chối đọc `.env`).

---

## 2. Đầu vào cần chép từ bước trước

Nạp lại từ `~/.hue_rag_01_outputs.env` (hoặc lấy trực tiếp từ `deploy/01_nen_tang_va_bi_mat/terraform/` ở Guide 1):

```bash
export AWS_PROFILE=hue-rag-deploy
export AWS_REGION=ap-southeast-1
export AWS_DEFAULT_REGION=ap-southeast-1
if [ -f "$HOME/.hue_rag_01_outputs.env" ]; then
  set -a; . "$HOME/.hue_rag_01_outputs.env"; set +a
else
  cd /home/minhhieu/hue_rag/deploy/01_nen_tang_va_bi_mat/terraform
  THUNG=$(terraform output -raw artifact_bucket_name)
  ECR_URL=$(terraform output -raw ecr_repository_url)
fi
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

- *Vì sao:* ảnh Docker của `hue_rag` phải mang theo các file bảng dữ liệu riêng từ `data/` (`9` file bảng cấu hình trong `settings.yaml` + `2` file bản ghi chỉ mục). Lệnh `--chi-kiem` chỉ đọc nhanh `settings.yaml` của `origin/main` để kiểm tra đủ file bảng trên máy và đếm số file `.json` ứng viên trong `data/full_corpus_builds/`; phần đối chiếu mã băm `sha256` từng bài kho và `full_corpus_sparse_state.json` với chỉ mục sẽ chạy thực sự ở Bước 2 (`dung_anh.sh`).
- **Kỳ vọng:** mọi dòng đều kết thúc bằng `có`, dòng cuối ghi `thiếu 0`. Nếu có dòng `THIẾU` → dừng ngay.

### Bước 2 — Dựng ảnh Docker `linux/amd64` từ commit `origin/main`

```bash
cd /home/minhhieu/hue_rag
deploy/02_dong_goi_va_day_len/docker/dung_anh.sh origin/main
```

- *Vì sao:* script tạo thư mục ngữ cảnh tạm `/tmp/hue_ngu_canh.*`, đối chiếu băm `269` bài kho với bản ghi dựng, build ảnh nền `x86_64` (`linux/amd64`, khớp máy EC2 `m7i-flex.large` / `m7i-flex.xlarge`), kiểm tra `0` file cấm (`*sealed*`, `.env`, `/rieng/`, `_source-dumps`, `/evaluation/`), kiểm tra trong container không mạng (`--network none`) import được các thư viện native (`PIL`, `tiktoken`, `pptx`, `docx`, `onnxruntime`, `sentencepiece`, `ortools`), xác nhận `0` gói `torch`/`transformers`, `import api.app`, đối chiếu `anh_bai_map.json` và tạo file `.pptx`/`.docx` tối thiểu trong `/tmp`, rồi tự xoá thư mục tạm.
- **Lấy đúng mã `<sha>` 7 ký tự** vừa build (khớp dòng cuối `dung_anh.sh` in ra) vào biến `SHA`:

```bash
SHA=$(git -C /home/minhhieu/hue_rag rev-parse --short=7 origin/main)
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

- *Vì sao:* `len` ép cấu hình thử sang `provider: openai`, user `hue` (UID `10001`), tự lấy artifact ONNX từ `HUE_MODELS_SRC` (hoặc cache HuggingFace local SHA `614241f622f53c4eeff9890bdc4f31cfecc418b3`, dừng lỗi nếu thiếu) gắn chỉ-đọc vào `/app/models`, nạp snapshot Qdrant và chờ `/health` báo `ok`. *(Lưu ý: `thu_o_may.sh` mặc định chỉ chép `e5-small/` và giữ các cờ Nhịp 3 tắt để smoke nhanh; không tự bật reranker/vision ONNX.)* `kiem` kiểm tra `0 USD`: HTTP `200`, Security Headers, `Cache-Control`, `/docs` trả `404`, `269 bài`, và thân `13 MB` bị Caddy chặn trả `413`.
- **Chạy tiếp 2 lệnh `curl` có phí** do `thu_o_may.sh kiem` in ra ở cuối để kiểm chứng:
  1. Một lượt **Xếp lịch thật** (kiểm chứng ảnh mang đủ bảng điểm/quán, không bị rơi vào câu dự phòng).
  2. Một câu hỏi **Streaming thật** (`"Vé tham quan Đại Nội bao nhiêu?"`) để chắc chắn khoá OpenAI hoạt động thật (không bị "xanh giả" của `/health`).
- Sau khi kiểm tra xong, **dọn sạch ngay cụm thử nghiệm và xoá file khoá tạm**:

```bash
deploy/02_dong_goi_va_day_len/docker/thu_o_may.sh don
rm -f ~/hue_khoa_thu.env
```

### Bước 5 — Đóng gói bộ vật tư nhẹ vào thư mục rỗng cho chế độ ECR (`--mode ecr`)

Lần đẩy đầu (hoặc khi đổi mô hình ONNX), tạo thư mục gom tạm **đúng `7` tệp ONNX cần chạy** (`~911 MiB` / `~955 MB`, nằm **ngoài** repo git; dùng symlink vì `dong_goi.sh` giải symlink bằng `cp -aL` — **không** chép cả thư mục nguồn để tránh mang theo `reranker_fp32.onnx`, các bản INT8 phụ hay `val_preds_xt.npz`/`vim_params.npz`/`subcenters.npy` vì `gallery.npz` đã chứa sẵn `subcenters`):

```bash
(
  set -euo pipefail
  cd /home/minhhieu/hue_rag
  E5_DIR="$HOME/.cache/huggingface/hub/models--intfloat--multilingual-e5-small/snapshots/614241f622f53c4eeff9890bdc4f31cfecc418b3"
  VAST_DIR="/home/minhhieu/hue_rag/data/anh_huan_luyen_2026-11-24/ket_qua_vast_2026-12-17/models_onnx_v2"
  MODELS_STAGE=""
  trap 'rm -rf ${MODELS_STAGE:+"$MODELS_STAGE"}' EXIT
  MODELS_STAGE=$(mktemp -d "${TMPDIR:-/tmp}/hue_models_src.XXXXXX")
  mkdir -p "$MODELS_STAGE"/{e5-small,reranker,vision-ood}

  for f in \
    "$E5_DIR/onnx/model.onnx" \
    "$E5_DIR/sentencepiece.bpe.model" \
    "$VAST_DIR/rr_v2_all9887_ens3_kl_mmse_denoise/reranker_int8_all_pc.onnx" \
    "$VAST_DIR/rr_v2_all9887_ens3_kl_mmse_denoise/sentencepiece.bpe.model" \
    "$VAST_DIR/d2_v3_dinov3b_ft6_336_p121/model_fp32.onnx" \
    "$VAST_DIR/d2_v3_dinov3b_ft6_336_p121/gallery.npz" \
    "$VAST_DIR/d2_v3_dinov3b_ft6_336_p121/calibration.json"; do
    test -f "$f" || { echo "THIEU tep ONNX nguon: $f" >&2; exit 1; }
  done

  ln -s "$E5_DIR/onnx/model.onnx" "$E5_DIR/sentencepiece.bpe.model" "$MODELS_STAGE/e5-small/"
  ln -s "$VAST_DIR/rr_v2_all9887_ens3_kl_mmse_denoise/reranker_int8_all_pc.onnx" \
        "$VAST_DIR/rr_v2_all9887_ens3_kl_mmse_denoise/sentencepiece.bpe.model" "$MODELS_STAGE/reranker/"
  ln -s "$VAST_DIR/d2_v3_dinov3b_ft6_336_p121/model_fp32.onnx" \
        "$VAST_DIR/d2_v3_dinov3b_ft6_336_p121/gallery.npz" \
        "$VAST_DIR/d2_v3_dinov3b_ft6_336_p121/calibration.json" "$MODELS_STAGE/vision-ood/"

  test "$(find "$MODELS_STAGE" -type l | wc -l)" -eq 7 || { echo "KHONG du 7 symlink ONNX" >&2; exit 1; }
  HUE_MODELS_SRC="$MODELS_STAGE" deploy/02_dong_goi_va_day_len/docker/dong_goi.sh "$SHA" openai --mode ecr
)
```

*(Các lần nâng cấp chỉ đổi code khi `/srv/hue/models/` trên EC2 đã khớp, bỏ `HUE_MODELS_SRC=...` để tránh tải lại `~955 MB`: `deploy/02_dong_goi_va_day_len/docker/dong_goi.sh "$SHA" openai --mode ecr`.)*

- *Vì sao:* script yêu cầu thư mục đích `~/hue_goi_<sha>/` phải trống (tránh trộn file thừa/bản cũ), xuất ra `qdrant.snapshot` (chụp từ Qdrant `6335`), `compose.yml`, `Caddyfile`, `nap_chi_muc.sh`, `keo_bi_mat_ssm.sh`, `cau_hinh/logging.yaml`, `cau_hinh/settings.yaml` (đã ghi sẵn và kiểm bằng `yaml.safe_load` đúng nhánh khoá `full_corpus_generation.provider: openai`, mặc định `HUE_MO_SO_TAY_HO_SO=1` giữ `assistant.so_tay: true`, `assistant.ho_so_chu_de: true` đã có rate-limit & semaphore xuất `.docx`, vẫn hỗ trợ đặt `HUE_MO_SO_TAY_HO_SO=0` khi cần tắt khẩn cấp, và luôn ép `slide_designer_cfg.use_llm: false`), và bảng kê kiểm băm `SHA256SUMS`. Nếu đặt thêm `HUE_MODELS_SRC=<thư mục>`, script bắt buộc thư mục tồn tại và có ít nhất 1 tệp (nếu không sẽ dừng mã `1`), giải symlink `-L`, đặt `chmod -R a+rX` vào `models/` và ghi vào `SHA256SUMS`; nếu bỏ trống thì đồng bộ riêng lên `/srv/hue/models/` trên máy đích. Chế độ `--mode ecr` không nén `app_<sha>.tar.gz` vì ảnh sẽ đi trực tiếp qua Amazon ECR Private.

### Bước 6 — Đẩy ảnh Docker lên ECR Private & đẩy đúng bảng kê lên S3

```bash
cd /home/minhhieu/hue_rag
deploy/02_dong_goi_va_day_len/docker/day_ecr.sh "$SHA" "$ECR_URL" "$THUNG"
```

- *Vì sao:* script kiểm lại `sha256sum -c SHA256SUMS`, đăng nhập ECR bằng profile `hue-rag-deploy`, đẩy `${ECR_URL}:${SHA}`, lấy đúng `imageDigest` và đọc kết quả quét lỗ hổng qua `aws ecr describe-image-scan-findings` (không nuốt lỗi chờ quét), rồi tải đúng từng file có trong `SHA256SUMS` (cộng `SHA256SUMS`, dùng `--no-follow-symlinks`) lên `s3://${THUNG}/${SHA}/`.

---

## 4. Đầu ra đúng phải thấy

- Cuối Bước 2 (`dung_anh.sh`):
  `XONG: hue-rag-app:<sha> · <kích_thước> · 269 bài kho · 0 file cấm · smoke không mạng OK`
- Cuối Bước 4 (`thu_o_may.sh kiem` + 2 lệnh `curl`):
  - `trang chủ: 200`, `UID hộp app: 10001`, `/docs: 404`, `269 bài`, `thân JSON 13 MB: 413`.
  - Lượt Xếp lịch trả HTTP `200` với mô tả đầy đủ từng điểm.
  - Câu `"Vé tham quan Đại Nội bao nhiêu?"` stream ra câu trả lời có giá vé và nguồn (không báo `"Không thể tạo câu trả lời vào lúc này."`).
- Cuối Bước 5 (`dong_goi.sh`):
  `chế độ: ecr · model viết của gói: openai — máy đích kéo bí mật từ SSM bằng keo_bi_mat_ssm.sh`
  `XONG: /home/<user>/hue_goi_<sha> ...`
- Cuối Bước 6 (`day_ecr.sh`):
  In ra `==> ECR Digest: sha256:...`, trạng thái quét từ `describe-image-scan-findings` (`COMPLETE` + bảng đếm mức độ lỗ hổng), danh sách đủ `8` tệp nền trên S3 (`Caddyfile`, `SHA256SUMS`, `cau_hinh/logging.yaml`, `cau_hinh/settings.yaml`, `compose.yml`, `keo_bi_mat_ssm.sh`, `nap_chi_muc.sh`, `qdrant.snapshot`; cộng `7` tệp trong `models/` = `15` tệp nếu đóng gói kèm `HUE_MODELS_SRC` chuẩn Nhịp 3), và dòng cuối:
  `XONG: ảnh <ECR_URL>:<sha> (sha256:...) và gói nhẹ s3://<THUNG>/<sha>/ đã sẵn sàng.`

---

## 5. Lệnh tự kiểm tra PASS / FAIL

```bash
export AWS_PROFILE=hue-rag-deploy AWS_REGION=ap-southeast-1 AWS_DEFAULT_REGION=ap-southeast-1

# 1. Xác nhận mã băm gói ở máy khớp 100% (PASS khi mọi dòng đều OK)
( cd "$HOME/hue_goi_$SHA" && sha256sum -c SHA256SUMS )

# 2. Xác nhận cấu hình gói đặt đúng provider: openai, bật so_tay/ho_so_chu_de (đã có rate-limit & semaphore) và tắt slide_use_llm (0 USD)
uv run --project /home/minhhieu/hue_rag/backend --no-sync python -c '
import yaml
d = yaml.safe_load(open("'"$HOME/hue_goi_$SHA/cau_hinh/settings.yaml"'", encoding="utf-8"))
print("provider:", d["full_corpus_generation"]["provider"],
      "| so_tay:", d["assistant"]["so_tay"],
      "| ho_so_chu_de:", d["assistant"]["ho_so_chu_de"],
      "| slide_use_llm:", d["slide_designer_cfg"]["use_llm"])
'

# 3. Lấy digest ảnh trên ECR và kiểm tra kết quả quét lỗ hổng theo describe-image-scan-findings
DIGEST=$(aws ecr describe-images --repository-name hue-rag-app --image-ids "imageTag=$SHA" \
  --query 'imageDetails[0].imageDigest' --output text)
echo "DIGEST=$DIGEST"
aws ecr describe-image-scan-findings --repository-name hue-rag-app --image-id "imageDigest=$DIGEST" \
  --query '[imageScanStatus.status,imageScanFindings.findingSeverityCounts]' --output json

# 4. Xác nhận gói nhẹ đủ 8 tệp nền (hoặc 15 tệp nếu kèm 7 tệp models/) khớp bảng kê trên S3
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
| `day_ecr.sh` báo `ImageTagAlreadyExistsException` khi đẩy cùng `<sha>` | Repo ECR cấu hình `IMMUTABLE` không cho ghi đè cùng tag | Đây là cơ chế an toàn chống ghi đè nhầm; nếu đã sửa code thì commit mới sẽ có `<sha>` mới, hoặc nếu ảnh `<sha>` đó đã đẩy xong và chỉ muốn tải gói S3 thì dùng tuỳ chọn `--chi-s3` bên dưới. |
| Đẩy ảnh ECR xong nhưng tải gói lên S3 bị lỗi mạng / ngắt giữa chừng | Mạng gián đoạn sau bước `docker push` (chạy lại `day_ecr.sh` thường sẽ vướng tag `IMMUTABLE`) | **Không cần build lại** và không đổi tag: chạy lại với tuỳ chọn `--chi-s3` (`deploy/02_dong_goi_va_day_len/docker/day_ecr.sh "$SHA" "$ECR_URL" "$THUNG" --chi-s3`). Lệnh này bỏ qua `docker tag`/`push`, kiểm `SHA256SUMS` ở máy, đọc đúng `imageDigest` đã có trên ECR, kiểm `describe-image-scan-findings`, rồi tải đủ 8 tệp trong `SHA256SUMS` lên `s3://$THUNG/$SHA/` với `--no-follow-symlinks`. |
| Cần chuyển gói ngoại tuyến không qua ECR *(tuỳ chọn dự phòng)* | Mạng máy chủ không kéo được ECR hoặc muốn lưu file nén dự phòng | Chạy `rm -rf "$HOME/hue_goi_$SHA"` rồi `dong_goi.sh "$SHA" openai --mode tar` để tạo thêm `app_${SHA}.tar.gz` trong `SHA256SUMS` và tải lên `s3://$THUNG/$SHA/`. Khi nạp trên EC2 (Guide 4): chạy `sha256sum -c SHA256SUMS`, nạp ảnh bằng `gunzip -c app_${SHA}.tar.gz \| docker load`, và đặt `HUE_IMAGE=hue-rag-app:${SHA}` trong `/srv/hue/hue.env` thay vì URL ECR (các bước `nap_chi_muc.sh`, `keo_bi_mat_ssm.sh`, `compose.yml` giữ nguyên). |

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
