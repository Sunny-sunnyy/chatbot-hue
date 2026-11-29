variable "aws_region" {
  description = "Vùng AWS của hạ tầng (trùng tầng 01 và 03)."
  type        = string
  default     = "ap-southeast-1"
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
    condition     = !startswith(var.instance_id, "DIEN-")
    error_message = "Thay giá trị mẫu DIEN-… bằng output instance_id của tầng 03."
  }
}

variable "alert_topic_arn" {
  description = "ARN chủ đề SNS cảnh báo từ tầng 01 (`terraform output -raw alert_topic_arn`)."
  type        = string

  validation {
    condition     = !startswith(var.alert_topic_arn, "DIEN-")
    error_message = "Thay giá trị mẫu DIEN-… bằng output alert_topic_arn của tầng 01."
  }
}

variable "ssm_parameter_prefix" {
  description = "Tiền tố SSM Parameter Store (mặc định /hue-rag/prod, trùng tầng 01)."
  type        = string
  default     = "/hue-rag/prod"

  validation {
    condition     = startswith(var.ssm_parameter_prefix, "/") && !endswith(var.ssm_parameter_prefix, "/")
    error_message = "ssm_parameter_prefix phải bắt đầu bằng '/' và không kết thúc bằng '/'."
  }
}

variable "log_retention_days" {
  description = "Số ngày lưu CloudWatch Logs cho /hue-rag/prod/application."
  type        = number
  default     = 14

  validation {
    condition     = contains([1, 3, 5, 7, 14, 30, 60, 90, 120, 150, 180, 365], var.log_retention_days)
    error_message = "log_retention_days phải là một trong các giá trị hợp lệ của CloudWatch Logs."
  }
}
