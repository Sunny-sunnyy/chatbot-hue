#!/usr/bin/env bash
# Kéo bí mật từ AWS Systems Manager Parameter Store (SecureString) xuống máy EC2 và ghi nguyên tử ra /srv/hue/hue.khoa.env (chmod 600).
# Không bao giờ in giá trị bí mật ra màn hình hay log.
set +x
set -euo pipefail

DICH=${1:-/srv/hue/hue.khoa.env}
PREFIX=${HUE_SSM_PREFIX:-/hue-rag/prod}
PREFIX=${PREFIX%/}
REGION=${AWS_DEFAULT_REGION:-${AWS_REGION:-ap-southeast-1}}
export AWS_REGION="$REGION"
export AWS_DEFAULT_REGION="$REGION"

install -d -m 0750 "$(dirname "$DICH")"
TMP=""
ERR_FILE=""
trap 'rm -f ${TMP:+"$TMP"} ${ERR_FILE:+"$ERR_FILE"}' EXIT
TMP=$(mktemp "$(dirname "$DICH")/.hue.khoa.env.XXXXXX")
ERR_FILE=$(mktemp "$(dirname "$DICH")/.hue.ssm.err.XXXXXX")
chmod 600 "$TMP" "$ERR_FILE"

DA_GHI=()

lay_va_ghi() {
  local ten=$1
  local bat_buoc=$2
  local param_name="${PREFIX}/${ten}"
  local val=""
  local err=""

  if ! val=$(aws ssm get-parameter \
    --region "$REGION" \
    --name "$param_name" \
    --with-decryption \
    --query 'Parameter.Value' \
    --output text 2>"$ERR_FILE"); then
    err=$(tr '\n' ' ' < "$ERR_FILE" | sed 's/  */ /g; s/^ //; s/ $//')
    : > "$ERR_FILE"
    if [ "$bat_buoc" = "1" ]; then
      echo "DỪNG: không đọc được tham số bắt buộc $param_name từ SSM ($REGION): ${err:-lỗi không rõ}" >&2
      exit 1
    fi
    case "$err" in
      *ParameterNotFound*)
        echo "bỏ qua tham số tuỳ chọn chưa đặt: $param_name"
        return 0
        ;;
    esac
    echo "DỪNG: lỗi đọc tham số tuỳ chọn $param_name từ SSM ($REGION): ${err:-lỗi không rõ}" >&2
    exit 1
  fi
  : > "$ERR_FILE"

  if [ -z "$val" ] || [ "$val" = "None" ]; then
    if [ "$bat_buoc" = "1" ]; then
      echo "DỪNG: tham số bắt buộc $param_name đang rỗng" >&2
      exit 1
    fi
    echo "bỏ qua tham số tuỳ chọn rỗng: $param_name"
    return 0
  fi

  case "$val" in
    *$'\n'*|*$'\r'*)
      echo "DỪNG: giá trị của $param_name chứa ký tự xuống dòng không hợp lệ cho file env" >&2
      exit 1
      ;;
  esac

  printf '%s=%s\n' "$ten" "$val" >> "$TMP"
  DA_GHI+=("$ten")
}

lay_va_ghi "OPENAI_API_KEY" "1"
lay_va_ghi "SERPER_API_KEY" "0"
lay_va_ghi "HUE_KHOA_THEO_DOI" "0"
# Tuỳ chọn cho Circuit Breaker / failover A5 (không dừng nếu chưa đặt trên SSM).
lay_va_ghi "OPENROUTER_API_KEY" "0"
lay_va_ghi "HUE_FALLBACK_MODEL" "0"
lay_va_ghi "HUE_CB_ENABLED" "0"

chmod 600 "$TMP"
mv -f "$TMP" "$DICH"
echo "ĐÃ GHI $DICH (chmod 600) cho ${#DA_GHI[@]} khoá: ${DA_GHI[*]}"
