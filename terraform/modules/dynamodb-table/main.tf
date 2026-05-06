resource "aws_dynamodb_table" "this" {
  name           = var.table_name
  billing_mode   = "PROVISIONED"
  read_capacity  = 1
  write_capacity = 1
  hash_key       = "incident_id"

  attribute {
    name = "incident_id"
    type = "S"
  }

  server_side_encryption {
    enabled = true
  }

  tags = local.tags

  lifecycle {
    precondition {
      condition     = local.is_valid_deployment
      error_message = "FATAL: Environment '${var.env}' is not permitted in region '${local.current_region}'."
    }

    precondition {
      condition     = local.is_under_limit
      error_message = "LIMIT EXCEEDED: Cannot exceed 20 tables. Current count: ${data.external.table_count.result.count}"
    }

    postcondition {
      condition     = self.server_side_encryption[0].enabled == true
      error_message = "Table '${self.name}' must have server-side encryption enabled."
    }
  }
}