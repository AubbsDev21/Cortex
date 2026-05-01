variable "env" {
  type        = string
  description = "Deployment environment (dev, staging, prod)"
}

variable "allowed_bedrock_role_name" {
  type        = string
  description = "IAM role name permitted to provision Bedrock resources via Terraform"
}

variable "bedrock_role_arn" {
  type        = string
  description = "Bedrock invoke role ARN from the IAM module"
}

variable "alarm_sns_topic_arn" {
  type        = string
  description = "SNS topic ARN to notify when invocation or token alarms fire"
}
