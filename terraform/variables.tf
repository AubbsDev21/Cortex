variable "env" {
  type    = string
  default = "dev"
}

variable "aws_profile" {
  type        = string
  description = "AWS CLI profile for local development. Leave null in CI — env vars are used instead."
  default     = null
}

variable "table_name" {
  type    = string
  default = "platform-sentinel-incidents"
}

variable "region" {
  type        = string
  description = "AWS region — dev should use us-east-1, prod should use us-west-1"
  default     = "us-east-1"
}

variable "allowed_bedrock_role_name" {
  type        = string
  description = "Existing IAM role name permitted to provision Bedrock resources via Terraform"
  default     = "platform-sentinel-terraform-dev"
}

variable "bedrock_model_arn" {
  type        = string
  description = "Full ARN of the Bedrock foundation model the IAM role is allowed to invoke"
  default     = "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-haiku-20240307-v1:0"
}

variable "alarm_email" {
  type        = string
  description = "Email address to subscribe for alarm notifications. Leave null to skip."
  default     = "bodyaubre@gmail.com"
}

variable "bedrock_role_name" {
  type        = string
  description = "Name for the Bedrock invoke IAM role"
  default     = "platform-sentinel-bedrock-dev"
}

variable "ecs_task_role_name" {
  type        = string
  description = "Name for the ECS task IAM role"
  default     = "platform-sentinel-ecs-task-dev"
}

variable "ecs_execution_role_name" {
  type        = string
  description = "Name for the ECS task execution IAM role"
  default     = "platform-sentinel-ecs-exec-dev"
}

variable "backend_uri" {
  type        = string
  description = "Full HTTP URL of the FastAPI backend service swap for module output once ECS exposes a stable DNS"
  default     = "http://localhost:8080"
}

variable "auth_uri" {
  type        = string
  description = "Full HTTP URL of the FastAPI auth service swap for module output once ECS exposes a stable DNS"
  default     = "http://localhost:8081"
}

variable "jwt_public_key" {
  type        = string
  description = "RS256 public key (PEM format) from the Auth FastAPI service — safe to store in CI/CD, cannot forge tokens"
  default     = ""
}

variable "throttling_rate_limit" {
  type        = number
  default     = 100
  description = "Steady-state requests per second at the API Gateway stage"
}

variable "throttling_burst_limit" {
  type        = number
  default     = 200
  description = "Max concurrent in-flight requests at the API Gateway stage"
}

variable "container_image" {
  type        = string
  description = "ECR image URI for the Platform Sentinel FastAPI container"
  default     = "ghcr.io/aubbsdev21/task-watcher:latest"
}

variable "ghcr_secret_name" {
  type        = string
  description = "Secrets Manager secret name holding GHCR credentials (e.g. platform-sentinel/ghcr). Leave empty for ECR."
  default     = "dev/ghcr"
}

variable "anthropic_secret_name" {
  type        = string
  description = "Secrets Manager secret name for the Anthropic API key (e.g. dev/anthropic)."
  default     = "dev/anthropic"
}

variable "ec2_ssh_cidr" {
  type        = string
  description = "Your IP in CIDR for SSH access (e.g. 1.2.3.4/32). Defaults to open — restrict in production."
  default     = "0.0.0.0/0"
}

variable "ec2_ami_id" {
  type        = string
  description = "Packer-built AMI ID. Leave empty to use latest Amazon Linux 2023."
  default     = "ecs-sentinel-hardened-20260508030131"
}
