output "aws_region" {
  description = "Vùng AWS đã cấu hình cho tầng 01."
  value       = var.aws_region
}

output "account_id" {
  description = "Mã tài khoản AWS hiện hành."
  value       = data.aws_caller_identity.current.account_id
}

output "artifact_bucket_name" {
  description = "Tên thùng S3 chứa gói deploy nhẹ và qdrant.snapshot."
  value       = aws_s3_bucket.artifacts.bucket
}

output "ecr_repository_url" {
  description = "URL đầy đủ của kho ảnh Amazon ECR Private."
  value       = aws_ecr_repository.app.repository_url
}

output "ecr_repository_name" {
  description = "Tên kho ảnh Amazon ECR Private."
  value       = aws_ecr_repository.app.name
}

output "instance_profile_name" {
  description = "Tên IAM Instance Profile gắn cho máy EC2 ở tầng 03."
  value       = aws_iam_instance_profile.instance.name
}

output "instance_role_name" {
  description = "Tên IAM Role gắn cho máy EC2."
  value       = aws_iam_role.instance.name
}

output "alert_topic_arn" {
  description = "ARN chủ đề SNS cảnh báo dùng cho tầng 04."
  value       = aws_sns_topic.alerts.arn
}

output "ssm_parameter_prefix" {
  description = "Tiền tố SSM Parameter Store (/hue-rag/prod)."
  value       = var.ssm_parameter_prefix
}

output "scheduler_role_arn" {
  description = "ARN vai IAM của EventBridge Scheduler (dùng cho lịch tự tắt/bật máy ở tầng 03)."
  value       = aws_iam_role.scheduler.arn
}
