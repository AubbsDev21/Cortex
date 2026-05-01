variable "table_arn" {
  type = string
}

variable "env" {
  type = string
}

variable "ecs_task_role_arn" {
  type        = string
  description = "ECS task role ARN allowed to assume the Bedrock invoke role at runtime"
}

variable "allowed_bedrock_role_name" {
  type        = string
  description = "IAM role name permitted to provision Bedrock resources via Terraform"
}

variable "bedrock_model_arn" {
  type        = string
  description = "Full ARN of the Bedrock foundation model this role is allowed to invoke"
}
