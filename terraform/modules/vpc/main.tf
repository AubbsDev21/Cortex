data "aws_availability_zones" "available" { state = "available" }

resource "aws_vpc" "this" {
  cidr_block           = var.vpc_cidr
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags                 = merge(var.tags, { Name = "${var.name}-${var.env}" })
}

resource "aws_internet_gateway" "this" {
  vpc_id = aws_vpc.this.id
  tags   = merge(var.tags, { Name = "${var.name}-${var.env}" })
}

resource "aws_subnet" "public" {
  count                   = length(var.public_subnet_cidrs)
  vpc_id                  = aws_vpc.this.id
  cidr_block              = var.public_subnet_cidrs[count.index]
  availability_zone       = data.aws_availability_zones.available.names[count.index]
  map_public_ip_on_launch = true
  tags                    = merge(var.tags, { Name = "${var.name}-${var.env}-public-${count.index}" })
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.this.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.this.id
  }
  tags = merge(var.tags, { Name = "${var.name}-${var.env}-public" })
}

resource "aws_route_table_association" "public" {
  count          = length(aws_subnet.public)
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}

resource "aws_security_group" "ecs_tasks" {
  name        = "${var.name}-ecs-tasks-${var.env}"
  description = "Ingress from VPC only on container port; egress HTTPS only"
  vpc_id      = aws_vpc.this.id

  # Only accept traffic from within the VPC (e.g. API Gateway VPC Link)
  # No public internet ingress — 0.0.0.0/0 is intentionally absent
  ingress {
    description = "container port from VPC only"
    from_port   = var.container_port
    to_port     = var.container_port
    protocol    = "tcp"
    cidr_blocks = [var.vpc_cidr]
  }

  # HTTPS only — required for ECR image pulls, CloudWatch Logs, Bedrock, DynamoDB, SNS
  # All other egress ports are implicitly denied:
  # blocks 21 (FTP), 22 (SSH), 23 (Telnet), 25 (SMTP), 3306 (MySQL),
  # 3389 (RDP), 5432 (Postgres), 1433 (MSSQL), and all others
  egress {
    description = "HTTPS to AWS APIs only"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = var.tags
}
