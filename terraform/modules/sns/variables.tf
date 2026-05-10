variable "name" {
  type        = string
  description = "Base name for the SNS topic — env will be appended as a suffix"
}

variable "env" {
  type        = string
  description = "Deployment environment (dev, staging, prod)"
}

variable "tags" {
  type        = map(string)
  description = "Tags to apply to the SNS topic. Must include 'env' and 'service'."

  validation {
    condition     = contains(keys(var.tags), "env") && contains(keys(var.tags), "service")
    error_message = "Tags must include both 'env' and 'service' keys."
  }
}

variable "alarm_email" {
  type        = string
  description = "Email address to subscribe for alarm notifications. Leave null to skip."
  default     = null
}
