variable "name" {
  type        = string
  description = "Base name for the ECS cluster — env will be appended as a suffix"
}

variable "env" {
  type        = string
  description = "Deployment environment (dev, staging, prod)"
}

variable "tags" {
  type        = map(string)
  description = "Tags to apply to the ECS cluster. Must include 'env' and 'service'."

  validation {
    condition     = contains(keys(var.tags), "env") && contains(keys(var.tags), "service")
    error_message = "Tags must include both 'env' and 'service' keys."
  }
}

variable "container_image" {
  type        = string
  description = "Full ECR image URI (e.g. 123456789.dkr.ecr.us-east-1.amazonaws.com/platform-sentinel:latest)"
}

variable "cpu" {
  type        = number
  description = "Fargate task vCPU units (256 = 0.25 vCPU)"
  default     = 256

  validation {
    condition     = contains([256, 512, 1024, 2048, 4096], var.cpu)
    error_message = "cpu must be a valid Fargate value: 256, 512, 1024, 2048, or 4096."
  }
}

variable "memory" {
  type        = number
  description = "Fargate task memory in MiB"
  default     = 512
}

variable "desired_count" {
  type        = number
  description = "Number of ECS service tasks to run"
  default     = 1
}

variable "task_role_arn" {
  type        = string
  description = "IAM role ARN assumed by the running container (runtime permissions)"
}

variable "execution_role_arn" {
  type        = string
  description = "IAM role ARN used by ECS agent to pull images and write logs"
}

variable "subnet_ids" {
  type        = list(string)
  description = "VPC subnet IDs into which Fargate tasks are placed"
}

variable "security_group_ids" {
  type        = list(string)
  description = "Security group IDs attached to Fargate tasks"
}

variable "target_group_arn" {
  type        = string
  description = "ALB target group ARN to register ECS tasks against"
}

variable "registry_secret_name" {
  type        = string
  description = "Secrets Manager secret name for non-ECR registry credentials (e.g. platform-sentinel/ghcr). Leave empty to skip."
  default     = ""
}
