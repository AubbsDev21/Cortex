#!/bin/bash
set -euo pipefail

dnf update -y

# Docker
dnf install -y docker
systemctl enable docker
systemctl start docker

# Docker Compose (standalone binary)
curl -fsSL "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" \
  -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Add ec2-user to docker group (no sudo needed for docker commands)
usermod -aG docker ec2-user

# Tools
dnf install -y git tar unzip python3 python3-pip

# AWS CLI v2
if ! command -v aws &>/dev/null; then
  curl -fsSL "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o /tmp/awscliv2.zip
  unzip -q /tmp/awscliv2.zip -d /tmp
  /tmp/aws/install
  rm -rf /tmp/aws /tmp/awscliv2.zip
fi

# Poetry
curl -sSL https://install.python-poetry.org | python3 -
echo 'export PATH="$HOME/.local/bin:$PATH"' >> /etc/profile.d/poetry.sh
chmod +x /etc/profile.d/poetry.sh

docker --version
docker-compose --version
aws --version
/root/.local/bin/poetry --version
