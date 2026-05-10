packer {
  required_version = ">= 1.7.0"
  required_plugins {
    amazon = {
      version = ">= 1.0.0"
      source  = "github.com/hashicorp/amazon"
    }
  }
}

variable "ami_prefix" {
  default = "ecs-sentinel-hardened"
}

variable "instance_type" {
  default = "t3.micro"
}

variable "region" {
  default = "us-east-1"
}

variable "ebs_volume_size" {
  type    = number
  default = 30
}

variable "app_name" {
  default = "sentinel"
}

locals {
  timestamp   = formatdate("YYYYMMDDhhmmss", timestamp())
  build_date  = formatdate("YYYY-MM-DD", timestamp())
  run_as_root = "sudo bash {{.Path}}"
}

source "amazon-ebs" "sentinel" {
  region = var.region

  source_ami_filter {
    filters = {
      name                = "amzn2-ami-ecs-hvm-*-x86_64-ebs"
      root-device-type    = "ebs"
      virtualization-type = "hvm"
    }
    owners      = ["amazon"]
    most_recent = true
  }

  instance_type   = var.instance_type
  ssh_username    = "ec2-user"
  ami_name        = "${var.ami_prefix}-${local.timestamp}"
  ami_description = "Hardened ECS AMI for ${var.app_name} - ${local.build_date}"
  encrypt_boot    = true
  ebs_optimized   = false

  tags = {
    Name      = var.ami_prefix
    BuildDate = local.build_date
    Hardened  = "true"
  }

  snapshot_tags = {
    Name      = "${var.ami_prefix}-snapshot"
    BuildDate = local.build_date
  }

  launch_block_device_mappings {
    device_name           = "/dev/xvda"
    volume_size           = var.ebs_volume_size
    volume_type           = "gp2"
    delete_on_termination = true
  }
}

build {
  sources = ["source.amazon-ebs.sentinel"]

  provisioner "shell" {
    execute_command = local.run_as_root
    pause_before    = "30s"
    inline = [
      "while fuser /var/run/yum.pid > /dev/null 2>&1; do echo 'yum locked, retrying in 5s...'; sleep 5; done",
      "yum update -y"
    ]
  }

  provisioner "shell" {
    execute_command = local.run_as_root
    inline = [
      "echo '=== SSH Hardening ==='",
      "cp /etc/ssh/sshd_config /etc/ssh/sshd_config.backup",
      "sed -i 's/#PermitRootLogin yes/PermitRootLogin no/' /etc/ssh/sshd_config",
      "sed -i 's/#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config",
      "echo 'PermitEmptyPasswords no' >> /etc/ssh/sshd_config",
      "echo 'MaxAuthTries 3' >> /etc/ssh/sshd_config",
      "echo 'ClientAliveInterval 300' >> /etc/ssh/sshd_config",
      "echo 'ClientAliveCountMax 2' >> /etc/ssh/sshd_config",
      "sshd -t || echo 'SSH config validation warnings, continuing'"
    ]
  }

  provisioner "shell" {
    execute_command = local.run_as_root
    inline = [
      "echo '=== ECS Agent Configuration ==='",
      "mkdir -p /etc/ecs",
      "tee /etc/ecs/ecs.config > /dev/null <<'EOF'",
      "ECS_ENABLE_CONTAINER_METADATA=true",
      "ECS_ENABLE_SPOT_INSTANCE_DRAINING=true",
      "ECS_AVAILABLE_LOGGING_DRIVERS=[\"json-file\",\"awslogs\"]",
      "ECS_ENABLE_TASK_ROLE_ASSUMPTION=true",
      "EOF"
    ]
  }

  provisioner "shell" {
    execute_command = local.run_as_root
    inline = [
      "echo '=== Cleanup ==='",
      "while fuser /var/run/yum.pid > /dev/null 2>&1; do echo 'yum locked, retrying in 5s...'; sleep 5; done",
      "yum clean all",
      "rm -rf /tmp/*",
      "cat /dev/null > /root/.bash_history",
      "history -c"
    ]
  }
}
