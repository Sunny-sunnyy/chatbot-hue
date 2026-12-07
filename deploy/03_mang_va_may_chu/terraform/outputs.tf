output "instance_id" {
  description = "Mã máy EC2 — dùng cho Session Manager và tầng 04 giám sát."
  value       = aws_instance.app.id
}

output "instance_arn" {
  description = "ARN của máy EC2."
  value       = aws_instance.app.arn
}

output "elastic_ip" {
  description = "Địa chỉ IP tĩnh (Elastic IP) của máy EC2."
  value       = aws_eip.app.public_ip
}

output "sslip_domain" {
  description = "Tên miền sslip.io ghép từ Elastic IP (dùng cho HUE_SITE của Caddy)."
  value       = "${replace(aws_eip.app.public_ip, ".", "-")}.sslip.io"
}

output "vpc_id" {
  description = "ID của VPC."
  value       = aws_vpc.main.id
}

output "security_group_id" {
  description = "ID của Security Group gắn máy EC2."
  value       = aws_security_group.web.id
}

output "auto_stop_schedule_name" {
  description = "Tên lịch tự dừng máy ban đêm (rỗng nếu auto_stop_enabled = false)."
  value       = var.auto_stop_enabled ? aws_scheduler_schedule.auto_stop[0].name : ""
}

output "auto_start_schedule_name" {
  description = "Tên lịch tự bật máy buổi sáng (rỗng nếu auto_start_enabled = false)."
  value       = var.auto_start_enabled ? aws_scheduler_schedule.auto_start[0].name : ""
}
