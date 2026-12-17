#!/usr/bin/env bash
# Đóng gói vật tư deploy vào một thư mục SẠCH (mặc định ~/hue_goi_<sha>, đổi bằng HUE_GOI_RA):
#   dong_goi.sh <sha> [openai|bedrock] [--mode ecr|tar]
#   --mode ecr (mặc định): không nén app_<sha>.tar.gz; đóng qdrant.snapshot, compose.yml, Caddyfile, nap_chi_muc.sh,
#                          keo_bi_mat_ssm.sh, cau_hinh/, SHA256SUMS (ảnh đẩy qua Amazon ECR bằng day_ecr.sh).
#   --mode tar (dự phòng): đóng thêm app_<sha>.tar.gz để chuyển ngoại tuyến.
#   HUE_MODELS_SRC (tuỳ chọn): thư mục local chứa artifact ONNX (vd e5-small/, reranker/, vision-ood/);
#                              nếu được đặt phải tồn tại và có ít nhất 1 tệp (nếu không script dừng mã 1);
#                              chép giải symlink `-L`, đặt `chmod -R a+rX` vào `models/` và ghi vào SHA256SUMS.
#                              Không bắt buộc: ảnh ECR không nướng model.onnx (~448 MiB), có thể đồng bộ riêng lên /srv/hue/models/.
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

if [ -n "${HUE_MODELS_SRC:-}" ]; then
  [ -d "$HUE_MODELS_SRC" ] || { echo "DỪNG: thư mục model HUE_MODELS_SRC không tồn tại: $HUE_MODELS_SRC" >&2; exit 1; }
  HUE_MODELS_SRC="$(cd "$HUE_MODELS_SRC" && pwd)"
  if [ -z "$(find -L "$HUE_MODELS_SRC" -type f -print -quit 2>/dev/null || true)" ]; then
    echo "DỪNG: thư mục model HUE_MODELS_SRC không có tệp nào: $HUE_MODELS_SRC" >&2
    exit 1
  fi
fi

RA=${HUE_GOI_RA:-$HOME/hue_goi_$SHA}
docker image inspect "hue-rag-app:$SHA" >/dev/null 2>&1 || { echo "DỪNG: chưa có ảnh hue-rag-app:$SHA — chạy dung_anh.sh trước" >&2; exit 1; }

if [ -e "$RA" ] && [ -n "$(ls -A "$RA" 2>/dev/null)" ]; then
  echo "DỪNG: thư mục đích $RA đã tồn tại và không trống — xoá thư mục cũ hoặc đặt HUE_GOI_RA khác để tránh lẫn tệp ngoài danh sách SHA256SUMS" >&2
  exit 1
fi
mkdir -p "$RA" && cd "$RA"

TAR_FILE=""
if [ "$MODE" = "tar" ]; then
  TAR_FILE="app_$SHA.tar.gz"
  docker save "hue-rag-app:$SHA" | gzip -1 > "$TAR_FILE"
fi

"$GOI/chup_chi_muc.sh" "$RA/qdrant.snapshot"
cp "$GOI/compose.yml" "$GOI/Caddyfile" "$GOI/nap_chi_muc.sh" "$GOI/keo_bi_mat_ssm.sh" .
chmod +x nap_chi_muc.sh keo_bi_mat_ssm.sh
PHU=""; [ "$PROVIDER" = bedrock ] && { cp "$GOI/compose.vai-may.yml" .; PHU=compose.vai-may.yml; }

# Thư mục cấu hình app: lấy ĐÚNG bản nằm trong ảnh và chuẩn hoá cấu hình deploy theo đúng đường dẫn khoá YAML.
mkdir -p cau_hinh && docker run --rm --network none --entrypoint tar "hue-rag-app:$SHA" -C /app/backend/config -cf - . | tar -xf - -C cau_hinh

sed -i "/^full_corpus_generation:/,/^[^ #]/ s/^\(  provider: \)[a-z]*/\1$PROVIDER/" cau_hinh/settings.yaml

MO_SO_TAY_HO_SO=${HUE_MO_SO_TAY_HO_SO:-1}
if [ "$MO_SO_TAY_HO_SO" != "1" ]; then
  for cong_tac in so_tay ho_so_chu_de; do
    sed -i "/^assistant:/,/^[^ #]/ s/^\(  $cong_tac: \)[a-z]*/\1false/" cau_hinh/settings.yaml
  done
fi

# Bản đóng gói deploy luôn dùng .pptx v2 thuần code (`slide_designer_cfg.use_llm: false`, 0 USD).
sed -i "/^slide_designer_cfg:/,/^[^ #]/ s/^\(  use_llm: \)[a-z]*/\1false/" cau_hinh/settings.yaml

# Kiểm tra lại toàn bộ cây YAML bằng yaml.safe_load trong chính ảnh app để không bỏ sót sai lệch cấu trúc/indentation.
docker run --rm --network none -v "$RA/cau_hinh:/c:ro" --entrypoint python "hue-rag-app:$SHA" -c "
import yaml
with open('/c/logging.yaml', encoding='utf-8') as f:
    log_cfg = yaml.safe_load(f)
assert isinstance(log_cfg, dict) and 'handlers' in log_cfg, 'logging.yaml khong hop le'
with open('/c/settings.yaml', encoding='utf-8') as f:
    cfg = yaml.safe_load(f)
assert isinstance(cfg, dict), 'settings.yaml khong hop le'
gen = cfg.get('full_corpus_generation') or {}
assert gen.get('provider') == '$PROVIDER', f'provider lech: {gen.get(\"provider\")!r}'
sd = cfg.get('slide_designer_cfg') or {}
assert sd.get('use_llm') is False, f'slide_designer_cfg.use_llm phai la False: {sd.get(\"use_llm\")!r}'
asst = cfg.get('assistant') or {}
if '$MO_SO_TAY_HO_SO' != '1':
    assert asst.get('so_tay') is False, f'assistant.so_tay phai la False: {asst.get(\"so_tay\")!r}'
    assert asst.get('ho_so_chu_de') is False, f'assistant.ho_so_chu_de phai la False: {asst.get(\"ho_so_chu_de\")!r}'
else:
    assert isinstance(asst.get('so_tay'), bool) and isinstance(asst.get('ho_so_chu_de'), bool)
" || { echo "DỪNG: kiểm tra cấu hình YAML cau_hinh/*.yaml thất bại" >&2; exit 1; }

MODELS_FILES=()
if [ -n "${HUE_MODELS_SRC:-}" ]; then
  [ -d "$HUE_MODELS_SRC" ] || { echo "DỪNG: thư mục model HUE_MODELS_SRC không tồn tại: $HUE_MODELS_SRC" >&2; exit 1; }
  # Dùng -L để giải symlink (ví dụ từ HuggingFace cache) vì day_ecr.sh từ chối symlink trong SHA256SUMS.
  mkdir -p models
  cp -aL "$HUE_MODELS_SRC"/. models/
  chmod -R a+rX models
  mapfile -t MODELS_FILES < <(find models -type f | LC_ALL=C sort)
  if [ "${#MODELS_FILES[@]}" -eq 0 ]; then
    rm -rf models
    echo "DỪNG: HUE_MODELS_SRC ($HUE_MODELS_SRC) không có tệp model nào" >&2
    exit 1
  fi
  echo "đã đóng gói ${#MODELS_FILES[@]} tệp model từ $HUE_MODELS_SRC vào models/"
else
  echo "LƯU Ý: không đặt HUE_MODELS_SRC — gói không kèm models/ (đồng bộ riêng /srv/hue/models/{e5-small,reranker,vision-ood}/ trên máy đích; ảnh ECR không nướng model.onnx)"
fi

sha256sum ${TAR_FILE:+"$TAR_FILE"} qdrant.snapshot compose.yml $PHU Caddyfile nap_chi_muc.sh keo_bi_mat_ssm.sh cau_hinh/* ${MODELS_FILES[@]+"${MODELS_FILES[@]}"} > SHA256SUMS
ls -la "$RA"
echo "chế độ: $MODE · model viết của gói: $PROVIDER$([ "$PROVIDER" = openai ] && echo ' — máy đích kéo bí mật từ SSM bằng keo_bi_mat_ssm.sh')"
if [ "$MODE" = "ecr" ]; then
  echo "XONG: $RA — bước tiếp: $GOI/day_ecr.sh $SHA <ECR_REPO_URL> <ARTIFACT_BUCKET_NAME>"
else
  echo "XONG: $RA — trên máy đích: sha256sum -c SHA256SUMS && gunzip -c app_$SHA.tar.gz | docker load && bash nap_chi_muc.sh $PHU"
fi
