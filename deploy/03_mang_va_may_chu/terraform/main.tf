locals {
  name_prefix = var.project_name

  common_tags = {
    Project   = var.project_name
    ManagedBy = "terraform"
  }

  ingress_rules = {
    http_tcp  = { port = 80, protocol = "tcp", description = "HTTP cho Caddy (ACME & redirect HTTPS)" }
    https_tcp = { port = 443, protocol = "tcp", description = "HTTPS cho Caddy" }
    https_udp = { port = 443, protocol = "udp", description = "HTTP/3 QUIC cho Caddy" }
  }
}

data "aws_caller_identity" "current" {}

data "aws_availability_zones" "available" {
  state = "available"
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# ---------------------------------------------------------------------------
# Mạng VPC + Subnet công khai + Internet Gateway
# ---------------------------------------------------------------------------

resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = { Name = "${local.name_prefix}-vpc" }
}

resource "aws_subnet" "public" {
  vpc_id                  = aws_vpc.main.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = data.aws_availability_zones.available.names[0]
  map_public_ip_on_launch = true

  tags = { Name = "${local.name_prefix}-subnet-cong-khai" }
}

resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id

  tags = { Name = "${local.name_prefix}-igw" }
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }

  tags = { Name = "${local.name_prefix}-rt-cong-khai" }
}

resource "aws_route_table_association" "public" {
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}

# ---------------------------------------------------------------------------
# Security Group: mở TCP 80, TCP 443, UDP 443 (HTTP/3); CẤM cổng 22
# ---------------------------------------------------------------------------

resource "aws_security_group" "web" {
  name        = "${local.name_prefix}-web"
  description = "hue-rag: chi mo TCP 80/443 va UDP 443 cho Caddy; cam cong 22"
  vpc_id      = aws_vpc.main.id

  tags = { Name = "${local.name_prefix}-web" }
}

resource "aws_vpc_security_group_ingress_rule" "web" {
  for_each = local.ingress_rules

  security_group_id = aws_security_group.web.id
  description       = each.value.description
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = each.value.protocol
  from_port         = each.value.port
  to_port           = each.value.port
}

resource "aws_vpc_security_group_egress_rule" "all" {
  security_group_id = aws_security_group.web.id
  description       = "Cho phep ket noi ra ngoai (ECR, S3, SSM, OpenAI, Serper, ACME)"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

# ---------------------------------------------------------------------------
# Máy chủ EC2 + Elastic IP
# ---------------------------------------------------------------------------

resource "aws_instance" "app" {
  ami                         = data.aws_ami.ubuntu.id
  instance_type               = var.instance_type
  subnet_id                   = aws_subnet.public.id
  vpc_security_group_ids      = [aws_security_group.web.id]
  associate_public_ip_address = true
  iam_instance_profile        = var.instance_profile_name

  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }

  root_block_device {
    volume_type           = "gp3"
    volume_size           = var.root_volume_gb
    encrypted             = true
    delete_on_termination = true

    tags = merge(local.common_tags, { Name = "${local.name_prefix}-dia-goc" })
  }

  dynamic "credit_specification" {
    for_each = can(regex("^t[0-9]", var.instance_type)) ? [1] : []
    content {
      cpu_credits = "standard"
    }
  }

  user_data = templatefile("${path.module}/user_data.sh.tftpl", {
    swap_gb              = var.swap_gb
    artifact_bucket_name = var.artifact_bucket_name
    ecr_repository_url   = var.ecr_repository_url
    aws_region           = var.aws_region
    ssm_parameter_prefix = var.ssm_parameter_prefix
  })

  lifecycle {
    ignore_changes = [ami, user_data, associate_public_ip_address]
  }

  tags = { Name = "${local.name_prefix}-may-chu" }

  depends_on = [
    aws_route_table_association.public,
    aws_vpc_security_group_egress_rule.all,
  ]
}

resource "aws_eip" "app" {
  domain   = "vpc"
  instance = aws_instance.app.id

  tags = { Name = "${local.name_prefix}-ip-tinh" }

  depends_on = [aws_internet_gateway.main]
}

# ---------------------------------------------------------------------------
# (Tuỳ chọn, mặc định false) Cặp lịch Tự dừng đêm 23:30 & Tự bật sáng 07:00 qua EventBridge Scheduler
# Dùng sẵn vai IAM `hue-rag-scheduler-role` tạo ở tầng 01 ⇒ bật/tắt không cần quyền Root.
# ---------------------------------------------------------------------------

locals {
  effective_scheduler_role_arn = (
    var.scheduler_role_arn != ""
    ? var.scheduler_role_arn
    : "arn:aws:iam::${data.aws_caller_identity.current.account_id}:role/${local.name_prefix}-scheduler-role"
  )
}

resource "aws_scheduler_schedule" "auto_stop" {
  count = var.auto_stop_enabled ? 1 : 0

  name                         = "${local.name_prefix}-tu-dung-dem"
  group_name                   = "default"
  description                  = "hue-rag: tu dung may EC2 moi dem luc 23:30 gio Viet Nam"
  schedule_expression          = var.auto_stop_schedule
  schedule_expression_timezone = "Asia/Ho_Chi_Minh"
  state                        = "ENABLED"

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = "arn:aws:scheduler:::aws-sdk:ec2:stopInstances"
    role_arn = local.effective_scheduler_role_arn

    input = jsonencode({
      InstanceIds = [aws_instance.app.id]
    })
  }
}

resource "aws_scheduler_schedule" "auto_start" {
  count = var.auto_start_enabled ? 1 : 0

  name                         = "${local.name_prefix}-tu-bat-sang"
  group_name                   = "default"
  description                  = "hue-rag: tu bat may EC2 moi sang luc 07:00 gio Viet Nam"
  schedule_expression          = var.auto_start_schedule
  schedule_expression_timezone = "Asia/Ho_Chi_Minh"
  state                        = "ENABLED"

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = "arn:aws:scheduler:::aws-sdk:ec2:startInstances"
    role_arn = local.effective_scheduler_role_arn

    input = jsonencode({
      InstanceIds = [aws_instance.app.id]
    })
  }
}
