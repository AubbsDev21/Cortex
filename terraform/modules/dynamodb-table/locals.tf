# Data sources for pre-validation
data "aws_caller_identity" "current" {}

data "aws_region" "current" {}

locals {
  # Current account information
  current_account_id = data.aws_caller_identity.current.account_id
  current_user_arn   = data.aws_caller_identity.current.arn
  current_user_id    = data.aws_caller_identity.current.user_id
  current_region     = data.aws_region.current.name

  # Account validation
  account_allowed = length(var.allowed_account_ids) == 0 ? true : contains(var.allowed_account_ids, local.current_account_id)

  # Check if user is root
  is_root_user = strcontains(local.current_user_arn, ":root")

  # Security validations
  using_root_account = local.is_root_user

  # Resource naming
  table_name_final = var.table_name

  
  attribute_definitions = concat(
    [{
      name = var.hash_key
      type = var.hash_key_type
    }],
    var.range_key != null ? [{
      name = var.range_key
      type = var.range_key_type
    }] : [],
    # Add attributes from GSI
    flatten([
      for gsi in var.global_secondary_indexes : [
        {
          name = gsi.hash_key
          type = "S"
        },
        gsi.range_key != null ? {
          name = gsi.range_key
          type = "S"
        } : null
      ]
    ]),
    # Add attributes from LSI
    flatten([
      for lsi in var.local_secondary_indexes : [
        {
          name = lsi.range_key
          type = "S"
        }
      ]
    ])
  )

  # Remove null and duplicate attributes
  unique_attributes = distinct([
    for attr in local.attribute_definitions :
    attr if attr != null
  ])

  # Validation flags
  validations = {
    account_check = local.account_allowed
    root_warning  = !local.using_root_account
    region_check  = local.current_region == var.region
  }

  # Combined validation status
  all_validations_passed = alltrue([
    for k, v in local.validations : v
  ])

  # Validation messages
  validation_messages = {
    account = local.account_allowed ? "✓ Account ${local.current_account_id} is authorized" : "✗ Account ${local.current_account_id} is not in allowed list"
    root    = !local.using_root_account ? "✓ Not using root account" : "⚠ WARNING: Using root account is not recommended"
    region  = local.current_region == var.region ? "✓ Region matches (${local.current_region})" : "✗ Current region (${local.current_region}) does not match specified region (${var.region})"
    user    = "Current user: ${local.current_user_arn}"
  }

  # Tags with metadata
  final_tags = merge(
    var.tags,
    {
      ManagedBy         = "Terraform"
      CreatedBy         = local.current_user_arn
      CreatedDate       = timestamp()
      AccountId         = local.current_account_id
      Module            = "dynamodb-table"
      BillingMode       = var.billing_mode
      EncryptionEnabled = tostring(var.enable_encryption)
    }
  )
}

# Pre-validation checks with preconditions
resource "null_resource" "pre_validation" {
  lifecycle {
    precondition {
      condition     = local.account_allowed
      error_message = "Deployment to account ${local.current_account_id} is not allowed. Allowed accounts: ${join(", ", var.allowed_account_ids)}"
    }

    precondition {
      condition     = !local.using_root_account
      error_message = "Root account usage detected! For security best practices, use an IAM user or role instead of the root account."
    }

    precondition {
      condition     = local.current_region == var.region
      error_message = "Region mismatch: Current region is ${local.current_region} but table should be created in ${var.region}. Please configure the AWS provider correctly."
    }

    precondition {
      condition     = length(var.table_name) > 0
      error_message = "Table name cannot be empty."
    }

    precondition {
      condition     = var.billing_mode == "PAY_PER_REQUEST" || (var.read_capacity > 0 && var.write_capacity > 0)
      error_message = "For PROVISIONED billing mode, read_capacity and write_capacity must be greater than 0."
    }

    precondition {
      condition     = !var.ttl_enabled || (var.ttl_enabled && length(var.ttl_attribute_name) > 0)
      error_message = "When TTL is enabled, ttl_attribute_name must be specified."
    }

    precondition {
      condition     = !var.stream_enabled || (var.stream_enabled && var.stream_view_type != "")
      error_message = "When streams are enabled, stream_view_type must be specified."
    }
  }
}