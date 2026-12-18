# Tầng 03 — Mạng & Máy chủ (bắt đầu tính tiền): VPC, Subnet, SG (TCP 80/443 + UDP 443), EIP, EC2 m7i-flex.large, Scheduler tuỳ chọn.
terraform {
  required_version = ">= 1.17.0, < 2.0.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.73"
    }
  }
}

provider "aws" {
  region              = var.aws_region
  allowed_account_ids = [var.aws_account_id]

  default_tags {
    tags = local.common_tags
  }
}
