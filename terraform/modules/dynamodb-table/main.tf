resource "aws_dynamodb_table" "this" {
  name         = var.table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "incident_id"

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
      condition     = self.billing_mode == "PAY_PER_REQUEST"
      error_message = "Table '${self.name}' must use PAY_PER_REQUEST billing to avoid capacity planning."
    }

    postcondition {
      condition     = self.server_side_encryption[0].enabled == true
      error_message = "Table '${self.name}' must have server-side encryption enabled."
    }
  }
}