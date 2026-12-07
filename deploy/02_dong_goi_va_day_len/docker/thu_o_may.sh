#!/usr/bin/env bash
# Chạy thử TRỌN GÓI ở máy chủ dự án, không đụng hệ thống đang chạy (server 8010, Qdrant 6335 chỉ bị ĐỌC một bản chụp):
#   HUE_IMAGE=hue-rag-app:<sha> deploy/02_dong_goi_va_day_len/docker/thu_o_may.sh len [openai|bedrock]
#   deploy/02_dong_goi_va_day_len/docker/thu_o_may.sh kiem
#   deploy/02_dong_goi_va_day_len/docker/thu_o_may.sh don
# Tham số thứ hai của `len` = model viết của lượt thử, mặc định `openai`:
#   openai   ĐÚNG bộ file máy đích dùng — chỉ compose.yml, không file phủ; dòng `provider` của cau_hinh/settings.yaml được ghi thành `openai`.
#            Khoá: biến HUE_KHOA_ENV = đường dẫn MỘT file có dòng `OPENAI_API_KEY=…` (đúng khuôn file `hue.khoa.env` của máy đích); script chỉ đặt một
#            liên kết tới file đó, không chép, không in, và KHÔNG đọc `.env` của dự án. Không đặt biến ⇒ lượt thử là ca "thiếu khoá": app phải KHÔNG
#            sẵn sàng và lệnh phải báo đỏ — đó là kết quả ĐÚNG của ca này.
#   bedrock  model Claude qua file phủ compose.thu.yml.
set -euo pipefail
GOI=$(cd "$(dirname "$0")" && pwd)
CAY_CHINH=$(git -C "$GOI" worktree list --porcelain | head -n 1 | cut -d' ' -f2-)
THU=/tmp/hue_thu_goi
DU_AN=hue_thu_goi
COL=hue_full_corpus_7a2_e5_small_384
NGUON=http://127.0.0.1:6335
CONG=${HUE_HTTP_PORT:-8880}
dc() { docker compose -p "$DU_AN" --env-file "$THU/hue.env" -f "$THU/compose.yml" $([ -f "$THU/compose.thu.yml" ] && echo "-f $THU/compose.thu.yml") "$@"; }
dung() { echo "DỪNG: $1" >&2; exit 1; }

case "${1:-}" in
len)
  [ -n "${HUE_IMAGE:-}" ] || dung "đặt HUE_IMAGE=<ảnh do dung_anh.sh in ra>"
  DUONG=${2:-openai}
  case "$DUONG" in openai|bedrock) ;; *) dung "model viết của lượt thử phải là openai hoặc bedrock" ;; esac
  [ -e "$THU" ] && dung "còn thư mục của lượt thử trước ($THU) — chạy: $0 don"
  [ "$(free -m | awk '/^Mem:/{print $7}')" -ge 4000 ] || dung "RAM khả dụng dưới 4 GB"
  if [ "$DUONG" = bedrock ]; then
    if [ -z "${HUE_KHOA_FILE:-}" ]; then HUE_KHOA_FILE=$(head -n 1 "$CAY_CHINH/data/duong_dan_khoa_bedrock.txt"); fi
    [ -f "$HUE_KHOA_FILE" ] || dung "không thấy file khoá tạm Bedrock (biến HUE_KHOA_FILE)"
  elif [ -n "${HUE_KHOA_ENV:-}" ]; then
    [ -f "$HUE_KHOA_ENV" ] || dung "không thấy file khoá HUE_KHOA_ENV trỏ tới"
    case "$(basename "$HUE_KHOA_ENV")" in .env|.env.*) dung "HUE_KHOA_ENV không được là file .env của dự án — tạo một file riêng chỉ có dòng OPENAI_API_KEY=…" ;; esac
  fi
  ss -ltn | grep -q ":$CONG " && dung "cổng $CONG đang có người dùng"
  mkdir -p "$THU/logs" "$THU/state" && chmod 700 "$THU/state" && cp "$GOI"/compose.yml "$GOI"/Caddyfile "$GOI"/nap_chi_muc.sh "$THU/"
  # Hộp app chạy dưới USER hue (UID 10001) ⇒ trao quyền thư mục logs & state gắn từ máy trước khi `up`.
  docker run --rm --network none -v "$THU":/x -u 0 --entrypoint chown "$HUE_IMAGE" 10001:10001 /x/logs /x/state
  PHU=""; [ "$DUONG" = bedrock ] && { cp "$GOI"/compose.thu.yml "$THU/"; PHU=compose.thu.yml; }
  mkdir -p "$THU/cau_hinh" && docker run --rm --network none --entrypoint tar "$HUE_IMAGE" -C /app/backend/config -cf - . | tar -xf - -C "$THU/cau_hinh"
  sed -i "/^full_corpus_generation:/,/^[^ #]/ s/^\(  provider: \)[a-z]*/\1$DUONG/" "$THU/cau_hinh/settings.yaml"

  MO_SO_TAY_HO_SO=${HUE_MO_SO_TAY_HO_SO:-1}
  if [ "$MO_SO_TAY_HO_SO" != "1" ]; then
    for cong_tac in so_tay ho_so_chu_de; do
      sed -i "/^assistant:/,/^[^ #]/ s/^\(  $cong_tac: \)[a-z]*/\1false/" "$THU/cau_hinh/settings.yaml"
    done
  fi

  # Bản thử Docker giống máy đích luôn dùng .pptx v2 thuần code (`slide_designer_cfg.use_llm: false`, 0 USD).
  sed -i "/^slide_designer_cfg:/,/^[^ #]/ s/^\(  use_llm: \)[a-z]*/\1false/" "$THU/cau_hinh/settings.yaml"

  # Kiểm tra lại toàn bộ cây YAML bằng yaml.safe_load trong chính ảnh app để không bỏ sót sai lệch cấu trúc/indentation.
  docker run --rm --network none -v "$THU/cau_hinh:/c:ro" --entrypoint python "$HUE_IMAGE" -c "
import yaml
with open('/c/logging.yaml', encoding='utf-8') as f:
    log_cfg = yaml.safe_load(f)
assert isinstance(log_cfg, dict) and 'handlers' in log_cfg, 'logging.yaml khong hop le'
with open('/c/settings.yaml', encoding='utf-8') as f:
    cfg = yaml.safe_load(f)
assert isinstance(cfg, dict), 'settings.yaml khong hop le'
gen = cfg.get('full_corpus_generation') or {}
assert gen.get('provider') == '$DUONG', f'provider lech: {gen.get(\"provider\")!r}'
sd = cfg.get('slide_designer_cfg') or {}
assert sd.get('use_llm') is False, f'slide_designer_cfg.use_llm phai la False: {sd.get(\"use_llm\")!r}'
asst = cfg.get('assistant') or {}
if '$MO_SO_TAY_HO_SO' != '1':
    assert asst.get('so_tay') is False, f'assistant.so_tay phai la False: {asst.get(\"so_tay\")!r}'
    assert asst.get('ho_so_chu_de') is False, f'assistant.ho_so_chu_de phai la False: {asst.get(\"ho_so_chu_de\")!r}'
else:
    assert isinstance(asst.get('so_tay'), bool) and isinstance(asst.get('ho_so_chu_de'), bool)
" || dung "kiểm tra cấu hình YAML cau_hinh/*.yaml thất bại"
  if [ "$DUONG" = openai ]; then
    if [ -n "${HUE_KHOA_ENV:-}" ]; then ln -s "$(realpath "$HUE_KHOA_ENV")" "$THU/hue.khoa.env"
    else echo "CA THIẾU KHOÁ: không đặt HUE_KHOA_ENV ⇒ mong app KHÔNG sẵn sàng (/health degraded, generator not_ready) và lệnh này báo đỏ."; fi
  fi
  : > "$THU/auth.caddy"
  printf '%s\n' "HUE_IMAGE=$HUE_IMAGE" ${PHU:+"HUE_KHOA_FILE=$HUE_KHOA_FILE"} "HUE_AUTH_CADDY=$THU/auth.caddy" "HUE_SITE=:80" "HUE_HTTP_PORT=$CONG" "HUE_HTTPS_PORT=8443" \
    "HUE_COOKIE_SECURE=0" "HUE_LUOT_MOI_NGAY=4" "HUE_GIT_SHA=${HUE_IMAGE##*:}" > "$THU/hue.env"
  "$GOI/chup_chi_muc.sh" "$THU/qdrant.snapshot"
  ( cd "$THU" && COMPOSE_PROJECT_NAME=$DU_AN bash nap_chi_muc.sh $PHU )
  dc up -d --wait || {
    dc logs --tail 40 app
    echo "/health nhìn từ trong hộp app: $(dc exec -T app python -c "import urllib.request as u; print(u.urlopen('http://127.0.0.1:8000/health', timeout=3).read().decode()[:300])" 2>&1 | tail -n 1)"
    dung "app không sẵn sàng (model viết: $DUONG) — xem log trên; dọn: $0 don"
  }
  echo "ĐÃ LÊN (model viết: $DUONG): http://127.0.0.1:$CONG  ·  kiểm: $0 kiem  ·  dọn: $0 don"
  if [ "$DUONG" = openai ]; then echo "LƯU Ý: app chỉ kiểm CÓ khoá OpenAI, không kiểm khoá DÙNG ĐƯỢC — khoá sai / tài khoản hết tiền vẫn ra 'ĐÃ LÊN'. Chỉ một câu hỏi thật mới cho biết (lệnh in ở: $0 kiem)."; fi
  ;;
kiem)
  G=http://127.0.0.1:$CONG
  echo "model viết của lượt thử: $(grep -o '^  provider: [a-z]*' "$THU/cau_hinh/settings.yaml" | cut -d' ' -f4)   ·  file phủ: $([ -f "$THU/compose.thu.yml" ] && echo compose.thu.yml || echo 'không (đúng bộ file của máy đích)')"
  echo "trang chủ:        $(curl -s -o /dev/null -w '%{http_code}' $G/)   (mong 200)"
  echo "UID hộp app:      $(dc exec -T app id -u)   (mong 10001)"
  echo "security headers:"
  curl -sD - -o /dev/null "$G/" | grep -iE '^(x-content-type-options|x-frame-options|referrer-policy|content-security-policy):' | sed 's/^/  /'
  ASSET=$(curl -s "$G/" | grep -oE '/static/assets/[^"]+' | head -n 1 || true)
  if [ -n "$ASSET" ]; then
    echo "cache-control ($ASSET): $(curl -sI "$G$ASSET" | grep -i '^cache-control:' | tr -d '\r')"
  else
    echo "cache-control (/static/anh/dau_trang_ngo_mon.jpg): $(curl -sI "$G/static/anh/dau_trang_ngo_mon.jpg" | grep -i '^cache-control:' | tr -d '\r')"
  fi
  echo "/health:          $(curl -s $G/health | cut -c1-200)"
  echo "/docs:            $(curl -s -o /dev/null -w '%{http_code}' $G/docs)   (mong 404)"
  echo "/api/tinh_nang:   $(curl -s $G/api/tinh_nang | cut -c1-300)"
  echo "/api/kham_pha:    $(curl -s $G/api/kham_pha | python3 -c 'import json,sys; d=json.load(sys.stdin); print(len(d["bai"]), "bài")' 2>&1 | tail -n 1)   (mong số bài của bản ghi dựng)"
  echo "thân JSON 13 MB:  $( (printf '{"query": "'; head -c 13000000 /dev/zero | tr '\\0' 'a'; printf '"}') | curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' --data-binary @- $G/api/chat)   (mong 413 — trần của Caddy)"
  echo "nguồn 6335 sau lượt thử: $(curl -s $NGUON/collections/$COL/snapshots)   (mong \"result\":[])  ·  $(curl -s $NGUON/collections/$COL | grep -o '"points_count":[0-9]*')"
  dc ps --format '{{.Service}} {{.Status}}'
  docker stats --no-stream --format '{{.Name}} {{.MemUsage}}' $(dc ps -q)
  echo "Một lượt XẾP LỊCH thật (có phí): mong HTTP 200, 0 câu dự phòng do thiếu file:"
  echo "  curl -s -X POST $G/api/chat -H 'Content-Type: application/json' -d '{\"query\": \"lên lịch\", \"bieu_mau\": true, \"truong\": {\"so_ngay\": \"2\", \"nguoi_lon\": 2, \"tre_em\": 0, \"lon_tuoi\": false}}' | head -c 1200"
  echo "Một câu THẬT qua model (có phí):"
  echo "  curl -s -N -X POST $G/api/chat/stream -H 'Content-Type: application/json' -d '{\"query\": \"Vé tham quan Đại Nội bao nhiêu?\"}' | tail -c 1500"
  ;;
don)
  [ -d "$THU" ] || { echo "không có gì để dọn"; exit 0; }
  dc down --remove-orphans
  docker volume ls -q --filter "label=com.docker.compose.project=$DU_AN" | xargs -r docker volume rm >/dev/null
  docker run --rm -v "$THU":/x --entrypoint bash qdrant/qdrant@sha256:0bd98fa7977f1e75694779359ca4e212822e5a71334e28421182f72f209d5286 -c 'rm -rf /x/qdrant_storage /x/logs /x/state'
  rm -rf "$THU"
  echo "hộp thử còn lại: $(docker ps -a --format '{{.Names}}' | grep -c "^$DU_AN" || true)   (mong 0)"
  ;;
*) echo "dùng: $0 len | kiem | don"; exit 2 ;;
esac
