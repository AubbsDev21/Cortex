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
  description = "Task CPU reservation in units (1024 = 1 vCPU). Soft limit on EC2."
  default     = 256
}

variable "memory" {
  type        = number
  description = "Task memory hard limit in MiB. Must not exceed the EC2 instance's available RAM."
  default     = 512
}

variable "host_port" {
  type        = number
  description = "Host port the container's port 8080 is mapped to on the EC2 instance."
  default     = 8081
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

variable "registry_secret_name" {
  type        = string
  description = "Secrets Manager secret name for non-ECR registry credentials (e.g. platform-sentinel/ghcr). Leave empty to skip."
  default     = ""
}

variable "app_env_vars" {
  type        = string
  description = "JSON-encoded list of ECS environment variable objects ({name, value})."
  default     = "[]"
}
