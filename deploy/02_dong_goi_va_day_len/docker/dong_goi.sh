#!/usr/bin/env bash
# Đóng gói vật tư deploy vào một thư mục (mặc định ~/hue_goi_<sha>, đổi bằng HUE_GOI_RA):
#   dong_goi.sh <sha> [openai|bedrock] [--mode ecr|tar]
#   --mode ecr (mặc định): không nén app_<sha>.tar.gz; đóng qdrant.snapshot, compose.yml, Caddyfile, nap_chi_muc.sh,
#                          keo_bi_mat_ssm.sh, cau_hinh/, SHA256SUMS (ảnh đẩy qua Amazon ECR bằng day_ecr.sh).
#   --mode tar (dự phòng): đóng thêm app_<sha>.tar.gz để chuyển ngoại tuyến.
set -euo pipefail
GOI=$(cd "$(dirname "$0")" && pwd)

MODE="ecr"
POSITIONAL=()
while [ $# -gt 0 ]; do
  case "$1" in
    --mode)
      [ $# -ge 2 ] || { echo "DỪNG: thiếu giá trị cho --mode (ecr|tar)" >&2; exit 2; }
      MODE=$2
      shift 2
      ;;
    --mode=*)
      MODE=${1#--mode=}
      shift
      ;;
    -h|--help)
      echo "dùng: dong_goi.sh <sha của ảnh hue-rag-app:<sha>> [openai|bedrock] [--mode ecr|tar]"
      exit 0
      ;;
    -*)
      echo "DỪNG: tham số không hợp lệ: $1" >&2
      exit 2
      ;;
    *)
      POSITIONAL+=("$1")
      shift
      ;;
  esac
done

case "$MODE" in ecr|tar) ;; *) echo "DỪNG: --mode phải là ecr hoặc tar (nhận: $MODE)" >&2; exit 2 ;; esac
SHA=${POSITIONAL[0]:?dùng: dong_goi.sh <sha của ảnh hue-rag-app:<sha>> [openai|bedrock] [--mode ecr|tar]}
PROVIDER=${POSITIONAL[1]:-openai}
case "$PROVIDER" in openai|bedrock) ;; *) echo "DỪNG: model viết phải là openai hoặc bedrock" >&2; exit 1 ;; esac

RA=${HUE_GOI_RA:-$HOME/hue_goi_$SHA}
docker image inspect "hue-rag-app:$SHA" >/dev/null 2>&1 || { echo "DỪNG: chưa có ảnh hue-rag-app:$SHA — chạy dung_anh.sh trước" >&2; exit 1; }
mkdir -p "$RA" && cd "$RA"

TAR_FILE=""
if [ "$MODE" = "tar" ]; then
  TAR_FILE="app_$SHA.tar.gz"
  docker save "hue-rag-app:$SHA" | gzip -1 > "$TAR_FILE"
else
  rm -f "app_$SHA.tar.gz"
fi

"$GOI/chup_chi_muc.sh" "$RA/qdrant.snapshot"
cp "$GOI/compose.yml" "$GOI/Caddyfile" "$GOI/nap_chi_muc.sh" "$GOI/keo_bi_mat_ssm.sh" .
chmod +x nap_chi_muc.sh keo_bi_mat_ssm.sh
PHU=""; [ "$PROVIDER" = bedrock ] && { cp "$GOI/compose.vai-may.yml" .; PHU=compose.vai-may.yml; }

# Thư mục cấu hình app: lấy ĐÚNG bản nằm trong ảnh và chuẩn hoá cấu hình deploy.
mkdir -p cau_hinh && docker run --rm --network none --entrypoint tar "hue-rag-app:$SHA" -C /app/backend/config -cf - . | tar -xf - -C cau_hinh
sed -i "s/^\(  provider: \)[a-z]*/\1$PROVIDER/" cau_hinh/settings.yaml
grep -q "^  provider: $PROVIDER\b" cau_hinh/settings.yaml || { echo "DỪNG: không ghi được dòng provider vào cau_hinh/settings.yaml" >&2; exit 1; }

# Hai công tắc nặng chi phí/RAM — mặc định (HUE_MO_SO_TAY_HO_SO=0) ép tắt khi đóng gói deploy.
MO_SO_TAY_HO_SO=${HUE_MO_SO_TAY_HO_SO:-0}
if [ "$MO_SO_TAY_HO_SO" != "1" ]; then
  for cong_tac in so_tay ho_so_chu_de; do
    if grep -q "^  $cong_tac:" cau_hinh/settings.yaml; then
      sed -i "s/^\(  $cong_tac: \)true/\1false/" cau_hinh/settings.yaml
      grep -q "^  $cong_tac: false" cau_hinh/settings.yaml || { echo "DỪNG: không ghi được dòng $cong_tac: false vào cau_hinh/settings.yaml" >&2; exit 1; }
    fi
  done
fi

# Bản đóng gói deploy luôn dùng .pptx v2 thuần code (`slide_designer_cfg.use_llm: false`, 0 USD).
if grep -q "^  use_llm:" cau_hinh/settings.yaml; then
  sed -i "s/^\(  use_llm: \)true/\1false/" cau_hinh/settings.yaml
  grep -q "^  use_llm: false" cau_hinh/settings.yaml || { echo "DỪNG: không ghi được dòng use_llm: false vào cau_hinh/settings.yaml" >&2; exit 1; }
fi

sha256sum ${TAR_FILE:+"$TAR_FILE"} qdrant.snapshot compose.yml $PHU Caddyfile nap_chi_muc.sh keo_bi_mat_ssm.sh cau_hinh/* > SHA256SUMS
ls -la "$RA"
echo "chế độ: $MODE · model viết của gói: $PROVIDER$([ "$PROVIDER" = openai ] && echo ' — máy đích kéo bí mật từ SSM bằng keo_bi_mat_ssm.sh')"
if [ "$MODE" = "ecr" ]; then
  echo "XONG: $RA — bước tiếp: $GOI/day_ecr.sh $SHA <ECR_REPO_URL> <ARTIFACT_BUCKET_NAME>"
else
  echo "XONG: $RA — trên máy đích: sha256sum -c SHA256SUMS && gunzip -c app_$SHA.tar.gz | docker load && bash nap_chi_muc.sh $PHU"
fi
