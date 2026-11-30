# Tầng 04 — Giám sát & Quan sát: CloudWatch Logs, CloudWatch Agent SSM config,
# 6 LLMOps Metric Filters, 5 Alarms nối SNS và Dashboard hue-rag-overview.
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
