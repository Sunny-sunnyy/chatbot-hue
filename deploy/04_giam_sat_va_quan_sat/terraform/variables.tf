variable "aws_account_id" {
  description = "Mã tài khoản AWS 12 chữ số (`aws sts get-caller-identity --query Account --output text`) để khoá đúng tài khoản."
  type        = string

  validation {
    condition     = can(regex("^\\d{12}$", var.aws_account_id))
    error_message = "aws_account_id phải gồm đúng 12 chữ số."
  }
}

variable "aws_region" {
  description = "Vùng AWS của hạ tầng (trùng tầng 01 và 03)."
  type        = string
  default     = "ap-southeast-1"

  validation {
    condition     = can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]+$", var.aws_region))
    error_message = "aws_region phải là mã vùng AWS hợp lệ (ví dụ ap-southeast-1)."
  }
}

variable "project_name" {
  description = "Tiền tố tên tài nguyên và giá trị thẻ Project (trùng tầng 01 và 03)."
  type        = string
  default     = "hue-rag"

  validation {
    condition     = can(regex("^[a-z0-9-]+$", var.project_name))
    error_message = "project_name chỉ gồm chữ thường, số và dấu gạch ngang."
  }
}

variable "instance_id" {
  description = "Mã máy EC2 từ tầng 03 (`terraform output -raw instance_id`)."
  type        = string

  validation {
    condition     = !startswith(var.instance_id, "DIEN-") && can(regex("^i-[0-9a-f]{8,17}$", var.instance_id))
    error_message = "instance_id phải là mã EC2 hợp lệ từ tầng 03 (dạng i-xxxxxxxx)."
  }
}

variable "alert_topic_arn" {
  description = "ARN chủ đề SNS cảnh báo từ tầng 01 (`terraform output -raw alert_topic_arn`)."
  type        = string

  validation {
    condition     = !startswith(var.alert_topic_arn, "DIEN-") && can(regex("^arn:aws:sns:[a-z0-9-]+:[0-9]{12}:[A-Za-z0-9_-]+$", var.alert_topic_arn))
    error_message = "alert_topic_arn phải là ARN chủ đề SNS hợp lệ từ tầng 01."
  }
}

variable "ssm_parameter_prefix" {
  description = "Tiền tố SSM Parameter Store (mặc định /hue-rag/prod, trùng tầng 01)."
  type        = string
  default     = "/hue-rag/prod"

  validation {
    condition     = can(regex("^/[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*$", var.ssm_parameter_prefix))
    error_message = "ssm_parameter_prefix phải bắt đầu bằng '/', không kết thúc bằng '/' và không chứa khoảng trắng."
  }
}

variable "log_retention_days" {
  description = "Số ngày lưu CloudWatch Logs cho <ssm_parameter_prefix>/application."
  type        = number
  default     = 14

  validation {
    condition     = contains([1, 3, 5, 7, 14, 30, 60, 90, 120, 150, 180, 365], var.log_retention_days)
    error_message = "log_retention_days phải là một trong các giá trị hợp lệ của CloudWatch Logs."
  }
}

variable "status_check_treat_missing_data" {
  description = "Cách xử lý mất dữ liệu cho cảnh báo EC2 StatusCheckFailed. Mặc định 'notBreaching' để tránh nổ báo động giả khi auto_stop_enabled = true ở Pha 1; đặt 'breaching' ở Pha 2 khi chạy 24/7."
  type        = string
  default     = "notBreaching"

  validation {
    condition     = contains(["breaching", "notBreaching", "ignore", "missing"], var.status_check_treat_missing_data)
    error_message = "status_check_treat_missing_data phải là một trong: breaching, notBreaching, ignore, missing."
  }
}
