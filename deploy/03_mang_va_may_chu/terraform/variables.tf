variable "aws_account_id" {
  description = "Mã tài khoản AWS 12 chữ số (`aws sts get-caller-identity --query Account --output text`) để khoá đúng tài khoản."
  type        = string

  validation {
    condition     = can(regex("^\\d{12}$", var.aws_account_id))
    error_message = "aws_account_id phải gồm đúng 12 chữ số."
  }
}

variable "aws_region" {
  description = "Vùng AWS dựng máy chủ. Phải trùng vùng với tầng 01 và tầng 04."
  type        = string
  default     = "ap-southeast-1"

  validation {
    condition     = can(regex("^[a-z]{2}(-[a-z]+)+-[0-9]+$", var.aws_region))
    error_message = "aws_region phải là mã vùng AWS hợp lệ (ví dụ ap-southeast-1)."
  }
}

variable "project_name" {
  description = "Tiền tố tên mọi tài nguyên và giá trị thẻ Project. Phải trùng với tầng 01."
  type        = string
  default     = "hue-rag"

  validation {
    condition     = can(regex("^[a-z0-9-]+$", var.project_name))
    error_message = "project_name chỉ gồm chữ thường, số và dấu gạch ngang."
  }
}

variable "instance_type" {
  description = "Loại máy EC2 x86_64. Mặc định t3a.medium (2 vCPU, 4 GB RAM); có thể nâng lên t3a.large (8 GB RAM) tuần bảo vệ."
  type        = string
  default     = "t3a.medium"

  validation {
    condition     = !can(regex("^[a-z]+[0-9]+g", var.instance_type)) && can(regex("^[a-z0-9]+\\.[a-z0-9]+$", var.instance_type))
    error_message = "instance_type phải là loại EC2 x86_64 hợp lệ (không dùng họ ARM t4g…)."
  }
}

variable "root_volume_gb" {
  description = "Dung lượng đĩa gốc gp3 mã hoá (GB)."
  type        = number
  default     = 40

  validation {
    condition     = var.root_volume_gb >= 30
    error_message = "root_volume_gb phải từ 30 GB trở lên."
  }
}

variable "swap_gb" {
  description = "Dung lượng vùng nhớ tráo (swap) tính bằng GB (mặc định 4 GB cho máy 4 GB RAM)."
  type        = number
  default     = 4

  validation {
    condition     = var.swap_gb >= 0 && var.swap_gb <= 8 && floor(var.swap_gb) == var.swap_gb
    error_message = "swap_gb phải là số nguyên từ 0 tới 8."
  }
}

variable "instance_profile_name" {
  description = "Tên IAM Instance Profile từ tầng 01 (`terraform output -raw instance_profile_name`)."
  type        = string

  validation {
    condition     = !startswith(var.instance_profile_name, "DIEN-") && can(regex("^[A-Za-z0-9+=,.@_-]{1,128}$", var.instance_profile_name))
    error_message = "instance_profile_name phải là tên IAM Instance Profile hợp lệ từ tầng 01 (không chứa ký tự shell)."
  }
}

variable "artifact_bucket_name" {
  description = "Tên thùng S3 từ tầng 01 (`terraform output -raw artifact_bucket_name`)."
  type        = string

  validation {
    condition     = !startswith(var.artifact_bucket_name, "DIEN-") && can(regex("^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", var.artifact_bucket_name))
    error_message = "artifact_bucket_name phải là tên bucket S3 hợp lệ từ tầng 01 (chữ thường, số, dấu chấm, gạch ngang)."
  }
}

variable "ecr_repository_url" {
  description = "URL kho ảnh ECR từ tầng 01 (`terraform output -raw ecr_repository_url`)."
  type        = string

  validation {
    condition     = !startswith(var.ecr_repository_url, "DIEN-") && can(regex("^[0-9]{12}\\.dkr\\.ecr\\.[a-z0-9-]+\\.amazonaws\\.com/[a-z0-9._/-]+$", var.ecr_repository_url))
    error_message = "ecr_repository_url phải đúng dạng <account>.dkr.ecr.<region>.amazonaws.com/<repo> từ tầng 01."
  }
}

variable "ssm_parameter_prefix" {
  description = "Tiền tố SSM Parameter Store (mặc định /hue-rag/prod, trùng tầng 01)."
  type        = string
  default     = "/hue-rag/prod"

  validation {
    condition     = can(regex("^/[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*$", var.ssm_parameter_prefix))
    error_message = "ssm_parameter_prefix phải bắt đầu bằng '/', không kết thúc bằng '/' và không chứa khoảng trắng hay ký tự shell."
  }
}

variable "auto_stop_enabled" {
  description = "Mặc định false (chạy 24/7 trong giai đoạn chấm điểm). Đặt true để bật EventBridge Scheduler tự dừng máy ban đêm."
  type        = bool
  default     = false
}

variable "auto_stop_schedule" {
  description = "Biểu thức lịch tự dừng máy theo múi giờ Asia/Ho_Chi_Minh (khi auto_stop_enabled = true)."
  type        = string
  default     = "cron(30 23 * * ? *)"

  validation {
    condition     = can(regex("^(cron|rate)\\([A-Za-z0-9 *,/?#_-]+\\)$", var.auto_stop_schedule))
    error_message = "auto_stop_schedule phải theo dạng cron(...) hoặc rate(...), không chứa ký tự shell."
  }
}
