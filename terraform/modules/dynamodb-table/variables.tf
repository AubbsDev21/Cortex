variable "table_name" {
  description = "Name of the DynamoDB table"
  type        = string
  default     = "platform-sentinel-incidents"

  validation {
    condition     = length(var.table_name) >= 3 && length(var.table_name) <= 255
    error_message = "Table name must be between 3 and 255 characters."
  }

  validation {
    condition     = can(regex("^[a-zA-Z0-9._-]+$", var.table_name))
    error_message = "Table name can only contain alphanumeric characters, dots, hyphens, and underscores."
  }
}

variable "hash_key" {
  description = "Attribute to use as the hash (partition) key"
  type        = string
  default     = "id"
}

variable "hash_key_type" {
  description = "Type of hash key attribute (S, N, or B)"
  type        = string
  default     = "S"

  validation {
    condition     = contains(["S", "N", "B"], var.hash_key_type)
    error_message = "Hash key type must be S (String), N (Number), or B (Binary)."
  }
}

variable "range_key" {
  description = "Attribute to use as the range (sort) key. Leave empty for no range key."
  type        = string
  default     = null
}

variable "range_key_type" {
  description = "Type of range key attribute (S, N, or B)"
  type        = string
  default     = "S"

  validation {
    condition     = contains(["S", "N", "B"], var.range_key_type)
    error_message = "Range key type must be S (String), N (Number), or B (Binary)."
  }
}

variable "billing_mode" {
  description = "Billing mode for the table (PROVISIONED or PAY_PER_REQUEST)"
  type        = string
  default     = "PAY_PER_REQUEST"

  validation {
    condition     = contains(["PROVISIONED", "PAY_PER_REQUEST"], var.billing_mode)
    error_message = "Billing mode must be either PROVISIONED or PAY_PER_REQUEST."
  }
}

variable "read_capacity" {
  description = "Read capacity units (only for PROVISIONED billing mode)"
  type        = number
  default     = 5
}

variable "write_capacity" {
  description = "Write capacity units (only for PROVISIONED billing mode)"
  type        = number
  default     = 5
}

variable "enable_point_in_time_recovery" {
  description = "Enable point-in-time recovery for the table"
  type        = bool
  default     = true
}

variable "enable_encryption" {
  description = "Enable server-side encryption"
  type        = bool
  default     = true
}

variable "kms_key_arn" {
  description = "ARN of KMS key for encryption. If not specified, AWS owned key is used."
  type        = string
  default     = null
}

variable "ttl_enabled" {
  description = "Enable TTL for the table"
  type        = bool
  default     = false
}

variable "ttl_attribute_name" {
  description = "Name of the table attribute to store TTL timestamp"
  type        = string
  default     = "ttl"
}

variable "stream_enabled" {
  description = "Enable DynamoDB Streams"
  type        = bool
  default     = false
}

variable "stream_view_type" {
  description = "Stream view type (KEYS_ONLY, NEW_IMAGE, OLD_IMAGE, NEW_AND_OLD_IMAGES)"
  type        = string
  default     = "NEW_AND_OLD_IMAGES"

  validation {
    condition = contains([
      "KEYS_ONLY",
      "NEW_IMAGE",
      "OLD_IMAGE",
      "NEW_AND_OLD_IMAGES"
    ], var.stream_view_type)
    error_message = "Invalid stream view type."
  }
}

variable "global_secondary_indexes" {
  description = "List of global secondary indexes"
  type = list(object({
    name            = string
    hash_key        = string
    range_key       = optional(string)
    projection_type = string
    read_capacity   = optional(number)
    write_capacity  = optional(number)
  }))
  default = []
}

variable "local_secondary_indexes" {
  description = "List of local secondary indexes"
  type = list(object({
    name            = string
    range_key       = string
    projection_type = string
  }))
  default = []
}

variable "tags" {
  description = "Tags to apply to the DynamoDB table"
  type        = map(string)
  default     = {}
}

variable "allowed_account_ids" {
  description = "List of allowed AWS account IDs for deployment"
  type        = list(string)
  default     = []
}

variable "enable_seed_data" {
  description = "Enable seed data insertion after table creation"
  type        = bool
  default     = true
}

variable "seed_data_item" {
  description = "Seed data item to insert for validation"
  type        = map(string)
  default = {
    id     = "seed-test-item"
    status = "active"
  }
}

variable "deletion_protection_enabled" {
  description = "Enable deletion protection for the table"
  type        = bool
  default     = false
}

variable "region" {
  description = "AWS region for the DynamoDB table"
  type        = string
  default     = "us-east-1"
}

variable "env" {
  type        = string
  description = "Deployment environment (dev, staging, prod)"
}

variable "aws_profile" {
  type        = string
  description = "AWS CLI profile for local-exec scripts. Null in CI — env vars are used instead."
  default     = null
}