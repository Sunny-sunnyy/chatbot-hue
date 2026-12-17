locals {
  name_prefix = var.project_name
  llmops_ns   = "HueRag/LLMOps"

  common_tags = {
    Project   = var.project_name
    ManagedBy = "terraform"
  }

  metric_filters = {
    chat_requests = {
      metric_name = "ChatRequests"
      pattern     = "\"chat_metrics\""
    }
    chat_system_errors = {
      metric_name = "ChatSystemErrors"
      pattern = trimspace(<<-PATTERN
        ?"\"outcome\": \"internal_error\"" ?"\"outcome\": \"generation_failed\"" ?"\"outcome\": \"stream_error_after_text\"" ?"\"status\": \"loi\""
      PATTERN
      )
    }
    chat_retracted = {
      metric_name = "ChatRetracted"
      pattern = trimspace(<<-PATTERN
        "\"outcome\": \"retracted\""
      PATTERN
      )
    }
    chat_refusals = {
      metric_name = "ChatRefusals"
      pattern = trimspace(<<-PATTERN
        "\"refusal\": true"
      PATTERN
      )
    }
    chat_cache_hits = {
      metric_name = "ChatCacheHits"
      pattern = trimspace(<<-PATTERN
        "\"cache\": \"trung\""
      PATTERN
      )
    }
    chat_web_fallbacks = {
      metric_name = "ChatWebFallbacks"
      pattern = trimspace(<<-PATTERN
        "\"has_web_section\": true"
      PATTERN
      )
    }
    so_tay_requests = {
      metric_name = "SoTayRequests"
      pattern     = "\"so_tay done\""
    }
    ho_so_requests = {
      metric_name = "HoSoRequests"
      pattern     = "\"ho_so done\""
    }
    anh_requests = {
      metric_name = "AnhRequests"
      pattern     = "\"anh_metrics\""
    }
  }
}

# ---------------------------------------------------------------------------
# (1) CloudWatch Log Group & SSM Parameter cho CloudWatch Agent
# ---------------------------------------------------------------------------

resource "aws_cloudwatch_log_group" "app" {
  name              = "${var.ssm_parameter_prefix}/application"
  retention_in_days = var.log_retention_days
}

resource "aws_ssm_parameter" "cw_agent_config" {
  name        = "${var.ssm_parameter_prefix}/cloudwatch-agent-config"
  description = "Cau hinh Amazon CloudWatch Agent cho Ubuntu 24.04 (CWAgent metrics + /srv/hue/logs/application.log)"
  type        = "String"
  value = templatefile("${path.module}/cw_agent_config.json.tftpl", {
    log_group_name = aws_cloudwatch_log_group.app.name
  })
}

# ---------------------------------------------------------------------------
# (2) 9 CloudWatch Log Metric Filters (khớp chuỗi chuẩn trên dòng có tiền tố timestamp)
# ---------------------------------------------------------------------------

resource "aws_cloudwatch_log_metric_filter" "llmops" {
  for_each = local.metric_filters

  name           = "${local.name_prefix}-${each.value.metric_name}"
  pattern        = each.value.pattern
  log_group_name = aws_cloudwatch_log_group.app.name

  metric_transformation {
    name          = each.value.metric_name
    namespace     = local.llmops_ns
    value         = "1"
    default_value = "0"
  }
}

# ---------------------------------------------------------------------------
# (3) 5 CloudWatch Alarms nối SNS (alert_topic_arn từ tầng 01)
# ---------------------------------------------------------------------------

resource "aws_cloudwatch_metric_alarm" "status_check" {
  alarm_name          = "${local.name_prefix}-status-check-failed"
  alarm_description   = "hue-rag: EC2 StatusCheckFailed >= 1 trong 10 phut"
  namespace           = "AWS/EC2"
  metric_name         = "StatusCheckFailed"
  statistic           = "Maximum"
  period              = 300
  evaluation_periods  = 2
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = var.status_check_treat_missing_data

  dimensions = {
    InstanceId = var.instance_id
  }

  alarm_actions = [var.alert_topic_arn]
}

resource "aws_cloudwatch_metric_alarm" "cpu_high" {
  alarm_name          = "${local.name_prefix}-cpu-high"
  alarm_description   = "hue-rag: EC2 CPUUtilization >= 85% trong 15 phut"
  namespace           = "AWS/EC2"
  metric_name         = "CPUUtilization"
  statistic           = "Average"
  period              = 300
  evaluation_periods  = 3
  threshold           = 85
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"

  dimensions = {
    InstanceId = var.instance_id
  }

  alarm_actions = [var.alert_topic_arn]
}

resource "aws_cloudwatch_metric_alarm" "mem_high" {
  alarm_name          = "${local.name_prefix}-mem-high"
  alarm_description   = "hue-rag: RAM mem_used_percent >= 85% trong 15 phut"
  namespace           = "CWAgent"
  metric_name         = "mem_used_percent"
  statistic           = "Average"
  period              = 300
  evaluation_periods  = 3
  threshold           = 85
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"

  dimensions = {
    InstanceId = var.instance_id
  }

  alarm_actions = [var.alert_topic_arn]
}

resource "aws_cloudwatch_metric_alarm" "disk_high" {
  alarm_name          = "${local.name_prefix}-disk-high"
  alarm_description   = "hue-rag: Disk / disk_used_percent >= 80% trong 10 phut"
  namespace           = "CWAgent"
  metric_name         = "disk_used_percent"
  statistic           = "Maximum"
  period              = 300
  evaluation_periods  = 2
  threshold           = 80
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"

  dimensions = {
    InstanceId = var.instance_id
  }

  alarm_actions = [var.alert_topic_arn]
}

resource "aws_cloudwatch_metric_alarm" "chat_system_errors" {
  alarm_name          = "${local.name_prefix}-chat-system-errors"
  alarm_description   = "hue-rag: ChatSystemErrors >= 5 trong 5 phut"
  namespace           = local.llmops_ns
  metric_name         = "ChatSystemErrors"
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 5
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"

  alarm_actions = [var.alert_topic_arn]
}

# ---------------------------------------------------------------------------
# (4) CloudWatch Dashboard tổng hợp EC2 + CWAgent + LLMOps + Logs Insights
# ---------------------------------------------------------------------------

resource "aws_cloudwatch_dashboard" "overview" {
  dashboard_name = "${local.name_prefix}-overview"

  dashboard_body = jsonencode({
    widgets = [
      {
        type   = "metric"
        x      = 0
        y      = 0
        width  = 12
        height = 6
        properties = {
          title   = "EC2 CPU & Active CPU (%)"
          region  = var.aws_region
          view    = "timeSeries"
          stacked = false
          stat    = "Average"
          period  = 60
          metrics = [
            ["AWS/EC2", "CPUUtilization", "InstanceId", var.instance_id, { label = "EC2 CPUUtilization" }],
            ["CWAgent", "cpu_usage_active", "InstanceId", var.instance_id, { label = "CWAgent cpu_usage_active" }]
          ]
          yAxis = {
            left = { min = 0, max = 100 }
          }
        }
      },
      {
        type   = "metric"
        x      = 12
        y      = 0
        width  = 12
        height = 6
        properties = {
          title   = "RAM, Swap & Disk Usage (%)"
          region  = var.aws_region
          view    = "timeSeries"
          stacked = false
          stat    = "Average"
          period  = 60
          metrics = [
            ["CWAgent", "mem_used_percent", "InstanceId", var.instance_id, { label = "RAM (%)" }],
            ["CWAgent", "swap_used_percent", "InstanceId", var.instance_id, { label = "Swap (%)" }],
            ["CWAgent", "disk_used_percent", "InstanceId", var.instance_id, { label = "Disk / (%)" }]
          ]
          yAxis = {
            left = { min = 0, max = 100 }
          }
        }
      },
      # Thay widget CPUCreditBalance (chỉ phát sinh ở họ t*, luôn trống trên m7i-flex/c7i-flex) bằng đỉnh CPU/RAM/Swap/Disk 5 phút.
      {
        type   = "metric"
        x      = 0
        y      = 6
        width  = 24
        height = 5
        properties = {
          title   = "EC2 CPU & RAM Peak (%, 5 phút — m7i-flex)"
          region  = var.aws_region
          view    = "timeSeries"
          stacked = false
          stat    = "Maximum"
          period  = 300
          metrics = [
            ["AWS/EC2", "CPUUtilization", "InstanceId", var.instance_id, { label = "CPUUtilization (Max)" }],
            ["CWAgent", "mem_used_percent", "InstanceId", var.instance_id, { label = "RAM mem_used_percent (Max)" }],
            ["CWAgent", "swap_used_percent", "InstanceId", var.instance_id, { label = "Swap swap_used_percent (Max)" }],
            ["CWAgent", "disk_used_percent", "InstanceId", var.instance_id, { label = "Disk / disk_used_percent (Max)" }]
          ]
          yAxis = {
            left = { min = 0, max = 100 }
          }
          annotations = {
            horizontal = [
              { label = "Ngưỡng cảnh báo Disk (80%)", value = 80 },
              { label = "Ngưỡng cảnh báo CPU/RAM (85%)", value = 85 }
            ]
          }
        }
      },
      {
        type   = "metric"
        x      = 0
        y      = 11
        width  = 12
        height = 6
        properties = {
          title   = "LLMOps — Lưu lượng Chat, Từ chối, Cache & Tra web"
          region  = var.aws_region
          view    = "timeSeries"
          stacked = false
          stat    = "Sum"
          period  = 300
          metrics = [
            [local.llmops_ns, "ChatRequests", { label = "Lượt chat qua handler (chat_metrics)" }],
            [local.llmops_ns, "SoTayRequests", { label = "Sổ tay chuyến đi (so_tay done)" }],
            [local.llmops_ns, "HoSoRequests", { label = "Hồ sơ chủ đề (ho_so done)" }],
            [local.llmops_ns, "AnhRequests", { label = "Hỏi bằng ảnh (anh_metrics)" }],
            [local.llmops_ns, "ChatRefusals", { label = "Từ chối ngoài kho" }],
            [local.llmops_ns, "ChatCacheHits", { label = "Trúng cache" }],
            [local.llmops_ns, "ChatWebFallbacks", { label = "Có mục tra web (co_muc)" }]
          ]
        }
      },
      {
        type   = "metric"
        x      = 12
        y      = 11
        width  = 12
        height = 6
        properties = {
          title   = "LLMOps — Lỗi hệ thống & Lượt bị rút"
          region  = var.aws_region
          view    = "timeSeries"
          stacked = false
          stat    = "Sum"
          period  = 300
          metrics = [
            [local.llmops_ns, "ChatSystemErrors", { label = "Lỗi hệ thống (internal/generation/stream)" }],
            [local.llmops_ns, "ChatRetracted", { label = "Bị rút sau kiểm nguồn" }]
          ]
        }
      },
      {
        type   = "log"
        x      = 0
        y      = 17
        width  = 24
        height = 6
        properties = {
          title  = "Logs Insights — 5 nguồn OpenAI (chat/sổ tay/hồ sơ/ảnh/slide), WARNING & ERROR gần đây"
          region = var.aws_region
          view   = "table"
          query  = "SOURCE '${aws_cloudwatch_log_group.app.name}'\n| filter @message like /chat_metrics|so_tay done|ho_so done|anh_metrics|slide_designer|ERROR|WARNING/\n| fields @timestamp, @message\n| sort @timestamp desc\n| limit 25"
        }
      }
    ]
  })
}
