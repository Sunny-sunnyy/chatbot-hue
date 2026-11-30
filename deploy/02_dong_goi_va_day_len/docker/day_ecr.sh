#!/usr/bin/env bash
# Đẩy ảnh Docker lên Amazon ECR Private và đẩy gói nhẹ theo danh sách SHA256SUMS lên S3:
#   day_ecr.sh <sha> [ecr_repo_url] [s3_bucket]
# Biến môi trường dự phòng (nếu không truyền tham số): ECR_REPO_URL (hoặc HUE_ECR_REPO), BUCKET (hoặc HUE_THUNG),
# HUE_GOI_RA (mặc định ~/hue_goi_<sha>), AWS_REGION / AWS_DEFAULT_REGION (mặc định lấy từ ECR URL hoặc ap-southeast-1).
set -euo pipefail

SHA=${1:?dùng: day_ecr.sh <sha> <ecr_repo_url> <s3_bucket>}
ECR_REPO_URL=${2:-${ECR_REPO_URL:-${HUE_ECR_REPO:-}}}
BUCKET=${3:-${BUCKET:-${HUE_THUNG:-}}}
[ -n "$ECR_REPO_URL" ] || { echo "DỪNG: thiếu ecr_repo_url (truyền tham số 2 hoặc đặt ECR_REPO_URL)" >&2; exit 2; }
[ -n "$BUCKET" ] || { echo "DỪNG: thiếu s3_bucket (truyền tham số 3 hoặc đặt BUCKET)" >&2; exit 2; }

GOI_DIR=${HUE_GOI_RA:-$HOME/hue_goi_$SHA}
ECR_REGISTRY=${ECR_REPO_URL%%/*}
ECR_REPO_NAME=${ECR_REPO_URL#*/}
REGION=${AWS_DEFAULT_REGION:-${AWS_REGION:-$(echo "$ECR_REGISTRY" | cut -d. -f4)}}
[ -n "$REGION" ] || REGION="ap-southeast-1"
export AWS_REGION="$REGION"
export AWS_DEFAULT_REGION="$REGION"

docker image inspect "hue-rag-app:$SHA" >/dev/null 2>&1 || { echo "DỪNG: chưa có ảnh hue-rag-app:$SHA — chạy dung_anh.sh trước" >&2; exit 1; }
[ -f "$GOI_DIR/SHA256SUMS" ] && [ ! -L "$GOI_DIR/SHA256SUMS" ] || { echo "DỪNG: thiếu hoặc không hợp lệ $GOI_DIR/SHA256SUMS — chạy dong_goi.sh $SHA trước" >&2; exit 1; }
( cd "$GOI_DIR" && sha256sum -c SHA256SUMS )

aws sts get-caller-identity >/dev/null

echo "==> Đăng nhập ECR: $ECR_REGISTRY ($REGION)"
aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "$ECR_REGISTRY"

echo "==> Gắn tag và đẩy ảnh: ${ECR_REPO_URL}:${SHA}"
docker tag "hue-rag-app:$SHA" "${ECR_REPO_URL}:${SHA}"
docker push "${ECR_REPO_URL}:${SHA}"

DIGEST=$(aws ecr describe-images \
  --region "$REGION" \
  --repository-name "$ECR_REPO_NAME" \
  --image-ids "imageTag=$SHA" \
  --query 'imageDetails[0].imageDigest' \
  --output text)
[ -n "$DIGEST" ] && [ "$DIGEST" != "None" ] || { echo "DỪNG: không đọc được digest của ${ECR_REPO_URL}:${SHA} trên ECR" >&2; exit 1; }
echo "==> ECR Digest: $DIGEST"

echo "==> Chờ và kiểm tra kết quả quét lỗ hổng ECR theo digest (scan_on_push)"
WAIT_OK=1
if ! aws ecr wait image-scan-complete \
  --region "$REGION" \
  --repository-name "$ECR_REPO_NAME" \
  --image-id "imageDigest=$DIGEST"; then
  WAIT_OK=0
  echo "CẢNH BÁO: aws ecr wait image-scan-complete không kết thúc sạch — kiểm tra trực tiếp qua describe-image-scan-findings" >&2
fi

SCAN_JSON=$(aws ecr describe-image-scan-findings \
  --region "$REGION" \
  --repository-name "$ECR_REPO_NAME" \
  --image-id "imageDigest=$DIGEST" \
  --output json) || { echo "DỪNG: describe-image-scan-findings thất bại cho $DIGEST" >&2; exit 1; }

read -r SCAN_STATUS SCAN_DESC SCAN_SUMMARY < <(python3 -c '
import json, sys
d = json.loads(sys.stdin.read())
st = d.get("imageScanStatus", {})
counts = d.get("imageScanFindings", {}).get("findingSeverityCounts", {})
desc = (st.get("description") or "-").replace("\n", " ")
print(st.get("status", "UNKNOWN"), repr(desc), json.dumps(counts, separators=(",", ":"), sort_keys=True))
' <<< "$SCAN_JSON")
echo "==> Scan status: $SCAN_STATUS (wait_ok=$WAIT_OK) · Detail: $SCAN_DESC · Severity summary: $SCAN_SUMMARY"
if [ "$SCAN_STATUS" != "COMPLETE" ]; then
  echo "DỪNG: quá trình quét lỗ hổng ECR chưa hoàn tất sạch (status=$SCAN_STATUS)" >&2
  exit 1
fi

echo "==> Đẩy gói nhẹ theo danh sách manifest SHA256SUMS lên S3: s3://${BUCKET}/${SHA}/"
FILES_UPLOADED=0
while IFS= read -r relpath; do
  [ -n "$relpath" ] || continue
  case "$relpath" in
    /*|*../*|..|*/..)
      echo "DỪNG: đường dẫn không hợp lệ trong SHA256SUMS: $relpath" >&2
      exit 1
      ;;
  esac
  src="$GOI_DIR/$relpath"
  if [ -L "$src" ] || [ ! -f "$src" ]; then
    echo "DỪNG: mục trong SHA256SUMS không phải tệp thường (hoặc là symlink): $src" >&2
    exit 1
  fi
  aws s3 cp "$src" "s3://${BUCKET}/${SHA}/${relpath}" --region "$REGION" --no-follow-symlinks
  FILES_UPLOADED=$((FILES_UPLOADED + 1))
done < <(sed -n 's/^[0-9a-fA-F]\{64\}  //p' "$GOI_DIR/SHA256SUMS")

[ "$FILES_UPLOADED" -gt 0 ] || { echo "DỪNG: không đọc được tệp nào từ $GOI_DIR/SHA256SUMS" >&2; exit 1; }
aws s3 cp "$GOI_DIR/SHA256SUMS" "s3://${BUCKET}/${SHA}/SHA256SUMS" --region "$REGION" --no-follow-symlinks
aws s3 ls "s3://${BUCKET}/${SHA}/" --recursive --region "$REGION"

echo "XONG: ảnh ${ECR_REPO_URL}:${SHA} ($DIGEST) và $FILES_UPLOADED tệp + SHA256SUMS tại s3://${BUCKET}/${SHA}/ đã sẵn sàng."
