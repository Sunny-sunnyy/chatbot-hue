#!/usr/bin/env bash
# Script CHỈ ĐỌC kiểm tra đã phá sạch 100% tài nguyên AWS của dự án hue-rag hay chưa.
# Thoát 0 khi sạch 100%; thoát 1 nếu còn tài nguyên ([CON SOT]) hoặc sai EXPECTED_ACCOUNT_ID; thoát 2 nếu có truy vấn lỗi ([UNKNOWN]).
set -euo pipefail

PROJECT=${HUE_PROJECT_NAME:-hue-rag}
REGION=${AWS_DEFAULT_REGION:-${AWS_REGION:-ap-southeast-1}}
export AWS_REGION="$REGION"
export AWS_DEFAULT_REGION="$REGION"
SSM_PREFIX=${HUE_SSM_PREFIX:-/$PROJECT/prod}
SSM_PREFIX="/${SSM_PREFIX#/}"
SSM_PREFIX=${SSM_PREFIX%/}

if ! ACCOUNT_ID=$(aws sts get-caller-identity --query 'Account' --output text 2>&1); then
  printf '[UNKNOWN] %-38s lỗi truy vấn STS: %s\n' "AWS Caller Identity" "$(echo "$ACCOUNT_ID" | tr '\n' ' ' | head -c 200)"
  echo "CHƯA XÁC ĐỊNH (UNKNOWN): không gọi được aws sts get-caller-identity — kiểm tra profile/mạng và chạy lại."
  exit 2
fi
ACCOUNT_ID=$(echo "$ACCOUNT_ID" | xargs)
if [ -z "$ACCOUNT_ID" ] || [ "$ACCOUNT_ID" = "None" ]; then
  printf '[UNKNOWN] %-38s kết quả STS rỗng\n' "AWS Caller Identity"
  echo "CHƯA XÁC ĐỊNH (UNKNOWN): aws sts get-caller-identity trả rỗng — không thể xác nhận tài khoản."
  exit 2
fi

EXPECTED_ID=${EXPECTED_ACCOUNT_ID:-}
if [ -n "$EXPECTED_ID" ] && [ "$ACCOUNT_ID" != "$EXPECTED_ID" ]; then
  printf '[SAI TAI KHOAN] đang dùng Account=%s, kỳ vọng EXPECTED_ACCOUNT_ID=%s — DỪNG (không kiểm trên nhầm tài khoản)\n' "$ACCOUNT_ID" "$EXPECTED_ID" >&2
  exit 1
fi

echo "==> Kiểm tra sạch tài nguyên: Account=$ACCOUNT_ID · Region=$REGION · Project=$PROJECT · SSM_PREFIX=$SSM_PREFIX"

CON_SOT=0
LOI_KIEM=0

kiem_muc_cmd() {
  local nhan=$1
  shift
  local ket_qua=""
  if ! ket_qua=$("$@" 2>&1); then
    printf '[UNKNOWN] %-38s lỗi truy vấn: %s\n' "$nhan" "$(echo "$ket_qua" | tr '\n' ' ' | head -c 200)"
    LOI_KIEM=$((LOI_KIEM + 1))
    return 0
  fi
  ket_qua=$(echo "$ket_qua" | xargs)
  if [ -z "$ket_qua" ] || [ "$ket_qua" = "None" ]; then
    printf '[OK]      %-38s 0\n' "$nhan"
  else
    printf '[CON SOT] %-38s %s\n' "$nhan" "$ket_qua"
    CON_SOT=$((CON_SOT + 1))
  fi
}

# 1. Tag Project=hue-rag (Resource Groups Tagging API)
kiem_muc_cmd "Tag Project=$PROJECT (region)" \
  aws resourcegroupstaggingapi get-resources \
    --region "$REGION" \
    --tag-filters "Key=Project,Values=$PROJECT" \
    --query 'ResourceTagMappingList[].ResourceARN' \
    --output text

# 2. EC2 Instances (không tính terminated), VPC, EIP, EBS, Security Groups
kiem_muc_cmd "EC2 Instances" \
  aws ec2 describe-instances \
    --region "$REGION" \
    --filters "Name=tag:Project,Values=$PROJECT" "Name=instance-state-name,Values=pending,running,stopping,stopped" \
    --query 'Reservations[].Instances[].InstanceId' \
    --output text

kiem_muc_cmd "Elastic IPs" \
  aws ec2 describe-addresses \
    --region "$REGION" \
    --filters "Name=tag:Project,Values=$PROJECT" \
    --query 'Addresses[].AllocationId' \
    --output text

kiem_muc_cmd "EBS Volumes" \
  aws ec2 describe-volumes \
    --region "$REGION" \
    --filters "Name=tag:Project,Values=$PROJECT" \
    --query 'Volumes[].VolumeId' \
    --output text

kiem_muc_cmd "VPCs" \
  aws ec2 describe-vpcs \
    --region "$REGION" \
    --filters "Name=tag:Project,Values=$PROJECT" \
    --query 'Vpcs[].VpcId' \
    --output text

kiem_muc_cmd "Security Groups" \
  aws ec2 describe-security-groups \
    --region "$REGION" \
    --filters "Name=tag:Project,Values=$PROJECT" \
    --query 'SecurityGroups[].GroupId' \
    --output text

# 3. ECR Repositories (KHÔNG nuốt lỗi thành OK)
kiem_muc_cmd "ECR Repositories" \
  aws ecr describe-repositories \
    --region "$REGION" \
    --query "repositories[?starts_with(repositoryName, '${PROJECT}')].repositoryName" \
    --output text

# 4. S3 Buckets
kiem_muc_cmd "S3 Artifact Buckets" \
  aws s3api list-buckets \
    --query "Buckets[?starts_with(Name, '${PROJECT}-artifacts-')].Name" \
    --output text

# 5. SSM Parameters (${SSM_PREFIX}/*)
kiem_muc_cmd "SSM Parameters (${SSM_PREFIX}/*)" \
  aws ssm describe-parameters \
    --region "$REGION" \
    --parameter-filters "Key=Name,Option=BeginsWith,Values=${SSM_PREFIX}/" \
    --query 'Parameters[].Name' \
    --output text

# 6. CloudWatch Log Groups (${SSM_PREFIX}/*), Alarms, Dashboards
kiem_muc_cmd "CloudWatch Log Groups (${SSM_PREFIX}/*)" \
  aws logs describe-log-groups \
    --region "$REGION" \
    --log-group-name-prefix "${SSM_PREFIX}/" \
    --query 'logGroups[].logGroupName' \
    --output text

kiem_muc_cmd "CloudWatch Alarms" \
  aws cloudwatch describe-alarms \
    --region "$REGION" \
    --alarm-name-prefix "${PROJECT}-" \
    --query 'MetricAlarms[].AlarmName' \
    --output text

kiem_muc_cmd "CloudWatch Dashboards" \
  aws cloudwatch list-dashboards \
    --region "$REGION" \
    --dashboard-name-prefix "${PROJECT}-" \
    --query 'DashboardEntries[].DashboardName' \
    --output text

# 7. Budgets & SNS Topics (KHÔNG nuốt lỗi Budgets thành OK)
kiem_muc_cmd "AWS Budgets" \
  aws budgets describe-budgets \
    --account-id "$ACCOUNT_ID" \
    --query "Budgets[?starts_with(BudgetName, '${PROJECT}-')].BudgetName" \
    --output text

kiem_muc_cmd "SNS Topics" \
  aws sns list-topics \
    --region "$REGION" \
    --query "Topics[?contains(TopicArn, ':${PROJECT}-')].TopicArn" \
    --output text

# 8. EventBridge Scheduler
kiem_muc_cmd "EventBridge Schedules" \
  aws scheduler list-schedules \
    --region "$REGION" \
    --name-prefix "${PROJECT}-" \
    --query 'Schedules[].Name' \
    --output text

# 9. IAM Roles & Instance Profiles
kiem_muc_cmd "IAM Roles" \
  aws iam list-roles \
    --query "Roles[?starts_with(RoleName, '${PROJECT}-')].RoleName" \
    --output text

kiem_muc_cmd "IAM Instance Profiles" \
  aws iam list-instance-profiles \
    --query "InstanceProfiles[?starts_with(InstanceProfileName, '${PROJECT}-')].InstanceProfileName" \
    --output text

echo "----------------------------------------------------------------"
if [ "$LOI_KIEM" -gt 0 ]; then
  echo "CHƯA XÁC ĐỊNH (UNKNOWN): $LOI_KIEM mục truy vấn lỗi (và $CON_SOT mục [CON SOT]) — không thể kết luận sạch; kiểm tra quyền/mạng và chạy lại."
  exit 2
elif [ "$CON_SOT" -gt 0 ]; then
  echo "CẢNH BÁO: còn $CON_SOT nhóm tài nguyên chưa dọn sạch — kiểm tra các dòng [CON SOT] ở trên."
  exit 1
else
  echo "SẠCH 100%: không còn tài nguyên $PROJECT nào sót lại ở $REGION (lưu ý kiểm thêm EC2 ở vùng khác và IAM user/OpenAI key theo guide 7)."
  exit 0
fi
