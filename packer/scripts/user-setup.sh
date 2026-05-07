#!/bin/bash
set -euo pipefail

# Create deploy user
useradd -m -s /bin/bash sentinel
usermod -aG wheel sentinel

# Add sentinel to docker group (no sudo needed for docker commands)
usermod -aG docker sentinel

# Passwordless sudo for docker only
echo "sentinel ALL=(ALL) NOPASSWD: /usr/bin/docker" \
  > /etc/sudoers.d/sentinel
chmod 440 /etc/sudoers.d/sentinel

# SSH directory — public key injected at EC2 launch via key pair
mkdir -p /home/sentinel/.ssh
chmod 700 /home/sentinel/.ssh
chown sentinel:sentinel /home/sentinel/.ssh

# Log directory — owned by sentinel, no access for other users
mkdir -p /var/log/sentinel
chown sentinel:sentinel /var/log/sentinel
chmod 750 /var/log/sentinel

# Bash profile
cat >> /home/sentinel/.bashrc << 'EOF'
export AWS_REGION=us-east-1
export BASE_URL=http://localhost:8081

alias dps="docker ps"
alias dlogs="docker logs -f platform-sentinel-api"
alias dup="docker-compose up -d"
alias ddown="docker-compose down"
EOF

chown sentinel:sentinel /home/sentinel/.bashrc
