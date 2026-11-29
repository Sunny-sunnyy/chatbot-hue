#!/usr/bin/env bash
# Script CHỈ ĐỌC kiểm tra đã phá sạch 100% tài nguyên AWS của dự án hue-rag hay chưa.
# Thoát 0 khi mọi hạng mục đều bằng 0; thoát 1 nếu còn bất kỳ tài nguyên nào sót lại.
set -euo pipefail

PROJECT=${HUE_PROJECT_NAME:-hue-rag}
REGION=${AWS_DEFAULT_REGION:-${AWS_REGION:-ap-southeast-1}}
SSM_PREFIX=${HUE_SSM_PREFIX:-/$PROJECT/prod}
SSM_PREFIX=${SSM_PREFIX%/}

ACCOUNT_ID=$(aws sts get-caller-identity --query 'Account' --output text)
echo "==> Kiểm tra sạch tài nguyên: Account=$ACCOUNT_ID · Region=$REGION · Project=$PROJECT"

CON_SOT=0

kiem_muc() {
  local nhan=$1
  local ket_qua=$2
  ket_qua=$(echo "$ket_qua" | xargs)
  if [ -z "$ket_qua" ] || [ "$ket_qua" = "None" ]; then
    printf '[OK]      %-34s 0\n' "$nhan"
  else
    printf '[CON SOT] %-34s %s\n' "$nhan" "$ket_qua"
    CON_SOT=$((CON_SOT + 1))
  fi
}

# 1. Tag Project=hue-rag (Resource Groups Tagging API)
TAGGED=$(aws resourcegroupstaggingapi get-resources \
  --region "$REGION" \
  --tag-filters "Key=Project,Values=$PROJECT" \
  --query 'ResourceTagMappingList[].ResourceARN' \
  --output text)
kiem_muc "Tag Project=$PROJECT (region)" "$TAGGED"

# 2. EC2 Instances (không tính terminated), VPC, EIP, EBS, Security Groups
EC2_INSTANCES=$(aws ec2 describe-instances \
  --region "$REGION" \
  --filters "Name=tag:Project,Values=$PROJECT" "Name=instance-state-name,Values=pending,running,stopping,stopped" \
  --query 'Reservations[].Instances[].InstanceId' \
  --output text)
kiem_muc "EC2 Instances" "$EC2_INSTANCES"

EC2_EIPS=$(aws ec2 describe-addresses \
  --region "$REGION" \
  --filters "Name=tag:Project,Values=$PROJECT" \
  --query 'Addresses[].AllocationId' \
  --output text)
kiem_muc "Elastic IPs" "$EC2_EIPS"

EC2_VOLS=$(aws ec2 describe-volumes \
  --region "$REGION" \
  --filters "Name=tag:Project,Values=$PROJECT" \
  --query 'Volumes[].VolumeId' \
  --output text)
kiem_muc "EBS Volumes" "$EC2_VOLS"

EC2_VPCS=$(aws ec2 describe-vpcs \
  --region "$REGION" \
  --filters "Name=tag:Project,Values=$PROJECT" \
  --query 'Vpcs[].VpcId' \
  --output text)
kiem_muc "VPCs" "$EC2_VPCS"

EC2_SGS=$(aws ec2 describe-security-groups \
  --region "$REGION" \
  --filters "Name=tag:Project,Values=$PROJECT" \
  --query 'SecurityGroups[].GroupId' \
  --output text)
kiem_muc "Security Groups" "$EC2_SGS"

# 3. ECR Repositories
ECR_REPOS=$(aws ecr describe-repositories \
  --region "$REGION" \
  --query "repositories[?starts_with(repositoryName, '${PROJECT}')].repositoryName" \
  --output text 2>/dev/null || true)
kiem_muc "ECR Repositories" "$ECR_REPOS"

# 4. S3 Buckets
S3_BUCKETS=$(aws s3api list-buckets \
  --query "Buckets[?starts_with(Name, '${PROJECT}-artifacts-')].Name" \
  --output text)
kiem_muc "S3 Artifact Buckets" "$S3_BUCKETS"

# 5. SSM Parameters (/hue-rag/*)
SSM_PARAMS=$(aws ssm describe-parameters \
  --region "$REGION" \
  --parameter-filters "Key=Name,Option=BeginsWith,Values=/${PROJECT}/" \
  --query 'Parameters[].Name' \
  --output text)
kiem_muc "SSM Parameters (/${PROJECT}/*)" "$SSM_PARAMS"

# 6. CloudWatch Log Groups, Alarms, Dashboards
CW_LOGS=$(aws logs describe-log-groups \
  --region "$REGION" \
  --log-group-name-prefix "/${PROJECT}/" \
  --query 'logGroups[].logGroupName' \
  --output text)
kiem_muc "CloudWatch Log Groups" "$CW_LOGS"

CW_ALARMS=$(aws cloudwatch describe-alarms \
  --region "$REGION" \
  --alarm-name-prefix "${PROJECT}-" \
  --query 'MetricAlarms[].AlarmName' \
  --output text)
kiem_muc "CloudWatch Alarms" "$CW_ALARMS"

CW_DASHBOARDS=$(aws cloudwatch list-dashboards \
  --region "$REGION" \
  --dashboard-name-prefix "${PROJECT}-" \
  --query 'DashboardEntries[].DashboardName' \
  --output text)
kiem_muc "CloudWatch Dashboards" "$CW_DASHBOARDS"

# 7. Budgets & SNS Topics
BUDGETS=$(aws budgets describe-budgets \
  --account-id "$ACCOUNT_ID" \
  --query "Budgets[?starts_with(BudgetName, '${PROJECT}-')].BudgetName" \
  --output text 2>/dev/null || true)
kiem_muc "AWS Budgets" "$BUDGETS"

SNS_TOPICS=$(aws sns list-topics \
  --region "$REGION" \
  --query "Topics[?contains(TopicArn, ':${PROJECT}-')].TopicArn" \
  --output text)
kiem_muc "SNS Topics" "$SNS_TOPICS"

# 8. EventBridge Scheduler
SCHEDULES=$(aws scheduler list-schedules \
  --region "$REGION" \
  --name-prefix "${PROJECT}-" \
  --query 'Schedules[].Name' \
  --output text)
kiem_muc "EventBridge Schedules" "$SCHEDULES"

# 9. IAM Roles & Instance Profiles
IAM_ROLES=$(aws iam list-roles \
  --query "Roles[?starts_with(RoleName, '${PROJECT}-')].RoleName" \
  --output text)
kiem_muc "IAM Roles" "$IAM_ROLES"

IAM_PROFILES=$(aws iam list-instance-profiles \
  --query "InstanceProfiles[?starts_with(InstanceProfileName, '${PROJECT}-')].InstanceProfileName" \
  --output text)
kiem_muc "IAM Instance Profiles" "$IAM_PROFILES"

echo "----------------------------------------------------------------"
if [ "$CON_SOT" -eq 0 ]; then
  echo "SẠCH 100%: không còn tài nguyên $PROJECT nào sót lại ở $REGION (lưu ý kiểm thêm EC2 ở vùng khác và IAM user/OpenAI key theo guide 7)."
  exit 0
else
  echo "CẢNH BÁO: còn $CON_SOT nhóm tài nguyên chưa dọn sạch — kiểm tra các dòng [CON SOT] ở trên."
  exit 1
fi
