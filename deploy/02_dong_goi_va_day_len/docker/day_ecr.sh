#!/usr/bin/env bash
# Đẩy ảnh Docker lên Amazon ECR Private và đẩy gói nhẹ lên S3:
#   day_ecr.sh <sha> [ecr_repo_url] [s3_bucket]
# Biến môi trường dự phòng (nếu không truyền tham số): ECR_REPO_URL (hoặc HUE_ECR_REPO), BUCKET (hoặc HUE_THUNG),
# HUE_GOI_RA (mặc định ~/hue_goi_<sha>), AWS_DEFAULT_REGION (mặc định lấy từ ECR URL hoặc ap-southeast-1).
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

docker image inspect "hue-rag-app:$SHA" >/dev/null 2>&1 || { echo "DỪNG: chưa có ảnh hue-rag-app:$SHA — chạy dung_anh.sh trước" >&2; exit 1; }
[ -f "$GOI_DIR/SHA256SUMS" ] || { echo "DỪNG: thiếu $GOI_DIR/SHA256SUMS — chạy dong_goi.sh $SHA trước" >&2; exit 1; }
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

echo "==> Chờ/kiểm tra trạng thái quét lỗ hổng ECR (scan_on_push)"
aws ecr wait image-scan-complete \
  --region "$REGION" \
  --repository-name "$ECR_REPO_NAME" \
  --image-id "imageTag=$SHA" >/dev/null 2>&1 || true

SCAN_STATUS=$(aws ecr describe-images \
  --region "$REGION" \
  --repository-name "$ECR_REPO_NAME" \
  --image-ids "imageTag=$SHA" \
  --query 'imageDetails[0].imageScanStatus.status' \
  --output text 2>/dev/null || echo "UNKNOWN")
SCAN_SUMMARY=$(aws ecr describe-images \
  --region "$REGION" \
  --repository-name "$ECR_REPO_NAME" \
  --image-ids "imageTag=$SHA" \
  --query 'imageDetails[0].imageScanFindingsSummary.findingSeverityCounts' \
  --output json 2>/dev/null || echo "{}")
echo "==> Scan status: $SCAN_STATUS · Severity summary: $SCAN_SUMMARY"

echo "==> Đẩy gói nhẹ lên S3: s3://${BUCKET}/${SHA}/"
aws s3 sync "$GOI_DIR" "s3://${BUCKET}/${SHA}/" --region "$REGION" --delete
aws s3 ls "s3://${BUCKET}/${SHA}/" --region "$REGION"

echo "XONG: ảnh ${ECR_REPO_URL}:${SHA} ($DIGEST) và gói nhẹ s3://${BUCKET}/${SHA}/ đã sẵn sàng."
