variable "aws_region" {
  description = "Vùng AWS dựng máy chủ. Phải trùng vùng với tầng 01 và tầng 04."
  type        = string
  default     = "ap-southeast-1"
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
    condition     = !can(regex("^[a-z]+[0-9]+g", var.instance_type))
    error_message = "Không dùng họ ARM (t4g…): ảnh Docker dựng cho linux/amd64."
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
    condition     = !startswith(var.instance_profile_name, "DIEN-")
    error_message = "Thay giá trị mẫu DIEN-… bằng output instance_profile_name của tầng 01."
  }
}

variable "artifact_bucket_name" {
  description = "Tên thùng S3 từ tầng 01 (`terraform output -raw artifact_bucket_name`)."
  type        = string

  validation {
    condition     = !startswith(var.artifact_bucket_name, "DIEN-")
    error_message = "Thay giá trị mẫu DIEN-… bằng output artifact_bucket_name của tầng 01."
  }
}

variable "ecr_repository_url" {
  description = "URL kho ảnh ECR từ tầng 01 (`terraform output -raw ecr_repository_url`)."
  type        = string

  validation {
    condition     = !startswith(var.ecr_repository_url, "DIEN-")
    error_message = "Thay giá trị mẫu DIEN-… bằng output ecr_repository_url của tầng 01."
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
    condition     = can(regex("^(cron|rate)\\(.+\\)$", var.auto_stop_schedule))
    error_message = "auto_stop_schedule phải theo dạng cron(...) hoặc rate(...)."
  }
}
