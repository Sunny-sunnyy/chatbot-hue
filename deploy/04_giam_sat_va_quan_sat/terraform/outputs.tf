output "log_group_name" {
  description = "Tên CloudWatch Log Group của ứng dụng."
  value       = aws_cloudwatch_log_group.app.name
}

output "cw_agent_ssm_parameter_name" {
  description = "Tên tham số SSM chứa cấu hình CloudWatch Agent."
  value       = aws_ssm_parameter.cw_agent_config.name
}

output "dashboard_name" {
  description = "Tên CloudWatch Dashboard."
  value       = aws_cloudwatch_dashboard.overview.dashboard_name
}

output "dashboard_url" {
  description = "Đường dẫn mở trực tiếp CloudWatch Dashboard trên AWS Console."
  value       = "https://${var.aws_region}.console.aws.amazon.com/cloudwatch/home?region=${var.aws_region}#dashboards:name=${aws_cloudwatch_dashboard.overview.dashboard_name}"
}

output "alarm_names" {
  description = "Danh sách tên 5 CloudWatch Alarms."
  value = [
    aws_cloudwatch_metric_alarm.status_check.alarm_name,
    aws_cloudwatch_metric_alarm.cpu_high.alarm_name,
    aws_cloudwatch_metric_alarm.mem_high.alarm_name,
    aws_cloudwatch_metric_alarm.disk_high.alarm_name,
    aws_cloudwatch_metric_alarm.chat_system_errors.alarm_name,
  ]
}
