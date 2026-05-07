variable "table_arn" {
  type = string
}

variable "env" {
  type        = string
  description = "Deployment environment (dev, staging, prod)"
}

variable "sns_topic_name" {
  type        = string
  description = "Name of the SNS topic the ECS task role is allowed to publish to"
}

variable "event_bus_name" {
  type        = string
  description = "Name of the EventBridge event bus the ECS task role is allowed to put events on"
}

variable "allowed_bedrock_role_name" {
  type        = string
  description = "Existing IAM role name permitted to provision Bedrock resources via Terraform"
}

variable "bedrock_model_arn" {
  type        = string
  description = "Full ARN of the Bedrock foundation model the IAM role is allowed to invoke"
}

variable "bedrock_role_name" {
  type        = string
  description = "Name for the Bedrock invoke IAM role"

  validation {
    condition     = can(regex("^[\\w+=,.@-]{1,64}$", var.bedrock_role_name))
    error_message = "IAM role name must be 1–64 characters: alphanumeric and +=,.@- only."
  }
}

variable "ecs_task_role_name" {
  type        = string
  description = "Name for the ECS task IAM role"

  validation {
    condition     = can(regex("^[\\w+=,.@-]{1,64}$", var.ecs_task_role_name))
    error_message = "IAM role name must be 1–64 characters: alphanumeric and +=,.@- only."
  }
}

variable "ecs_execution_role_name" {
  type        = string
  description = "Name for the ECS task execution IAM role"

  validation {
    condition     = can(regex("^[\\w+=,.@-]{1,64}$", var.ecs_execution_role_name))
    error_message = "IAM role name must be 1–64 characters: alphanumeric and +=,.@- only."
  }
}

variable "ghcr_secret_name" {
  type        = string
  description = "Secrets Manager secret name for GHCR credentials. Leave empty if not using GHCR."
  default     = ""
}

variable "region" {
  type    = string
  default = "us-east-1"
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to all taggable IAM resources. Must include 'env', 'service', and 'user'."
  default = {
    service = "platform-sentinel"
    user    = "terraform"
  }
}
