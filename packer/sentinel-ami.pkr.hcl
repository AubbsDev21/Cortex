packer {
  required_plugins {
    amazon = {
      version = ">= 1.2.0"
      source  = "github.com/hashicorp/amazon"
    }
  }
}

variable "aws_region" {
  default = "us-east-1"
}

variable "aws_profile" {
  default = "abody-user"
}

locals {
  timestamp = formatdate("YYYYMMDDhhmmss", timestamp())
}

source "amazon-ebs" "sentinel" {
  profile       = var.aws_profile
  region        = var.aws_region
  instance_type = "t3.micro"

  source_ami_filter {
    filters = {
      name                = "al2023-ami-2023*-x86_64"
      root-device-type    = "ebs"
      virtualization-type = "hvm"
    }
    owners      = ["amazon"]
    most_recent = true
  }

  ssh_username    = "ec2-user"
  ami_name        = "platform-sentinel-${local.timestamp}"
  ami_description = "Platform Sentinel — Podman, Podman Compose, Poetry on Amazon Linux 2023"

  tags = {
    Name      = "platform-sentinel"
    ManagedBy = "packer"
    Env       = "dev"
  }
}

build {
  sources = ["source.amazon-ebs.sentinel"]

  provisioner "shell" {
    execute_command = "sudo -S sh -c '{{ .Vars }} {{ .Path }}'"
    scripts = [
      "scripts/install.sh",
      "scripts/user-setup.sh"
    ]
  }
}
