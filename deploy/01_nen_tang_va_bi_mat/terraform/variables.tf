# Đầu vào của tầng 01 (`terraform.tfvars` chép từ `terraform.tfvars.example`, KHÔNG commit).

variable "aws_account_id" {
  description = "Mã tài khoản AWS 12 chữ số (`aws sts get-caller-identity --query Account --output text`) để khoá đúng tài khoản."
  type        = string

  validation {
    condition     = can(regex("^\\d{12}$", var.aws_account_id))
    error_message = "aws_account_id phải gồm đúng 12 chữ số."
  }
}

variable "aws_region" {
  description = "Vùng AWS dựng hạ tầng. Phải thống nhất xuyên suốt tầng 01, 03 và 04."
  type        = string
  default     = "ap-southeast-1"

  validation {
    condition     = can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]+$", var.aws_region))
    error_message = "aws_region phải là mã vùng AWS hợp lệ (ví dụ ap-southeast-1)."
  }
}

variable "project_name" {
  description = "Tiền tố tên tài nguyên và giá trị thẻ Project. Giữ nguyên hue-rag."
  type        = string
  default     = "hue-rag"

  validation {
    condition     = can(regex("^[a-z0-9-]+$", var.project_name))
    error_message = "project_name chỉ gồm chữ thường, số và dấu gạch ngang."
  }
}

variable "alert_email" {
  description = "Email nhận cảnh báo ngân sách (Budgets) và cảnh báo hệ thống (SNS / CloudWatch Alarms)."
  type        = string

  validation {
    condition     = can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.alert_email))
    error_message = "alert_email phải là một địa chỉ email hợp lệ."
  }
}

variable "monthly_budget_usd" {
  description = "Mức ngân sách theo tháng (USD) cho toàn tài khoản để cảnh báo ở 50/80/100% ACTUAL và 100% FORECASTED."
  type        = number
  default     = 50

  validation {
    condition     = var.monthly_budget_usd >= 1
    error_message = "monthly_budget_usd phải từ 1 USD trở lên."
  }
}

variable "ecr_retain_count" {
  description = "Số ảnh Docker gắn tag mới nhất được giữ lại trên Amazon ECR Private."
  type        = number
  default     = 3

  validation {
    condition     = var.ecr_retain_count >= 1 && floor(var.ecr_retain_count) == var.ecr_retain_count
    error_message = "ecr_retain_count phải là số nguyên dương."
  }
}

variable "ssm_parameter_prefix" {
  description = "Tiền tố đường dẫn trong SSM Parameter Store cho bí mật và cấu hình (mặc định /hue-rag/prod)."
  type        = string
  default     = "/hue-rag/prod"

  validation {
    condition     = startswith(var.ssm_parameter_prefix, "/") && !endswith(var.ssm_parameter_prefix, "/")
    error_message = "ssm_parameter_prefix phải bắt đầu bằng '/' và không kết thúc bằng '/'."
  }
}
