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
    # Guardrail: Region/Env enforcement
    precondition {
      condition     = local.is_valid_deployment
      error_message = "FATAL: Environment '${var.env}' is not permitted in region '${local.current_region}'."
    }

    # Guardrail: Capacity check
    precondition {
      condition     = local.is_under_limit
      error_message = "LIMIT EXCEEDED: Cannot exceed 20 tables. Current count: ${data.external.table_count.result.count}"
    }

    # Post-Validation: Ensure API confirms 'created' status
    postcondition {
      condition     = self.table_status == "ACTIVE"
      error_message = "AWS API Error: Table reached status '${self.table_status}' instead of ACTIVE."
    }
  }
}

# Post-creation Smoke Test / Readiness Probe
resource "null_resource" "smoke_test" {
  triggers = {
    table_arn = aws_dynamodb_table.this.arn
  }

  provisioner "local-exec" {
    command     = "bash ${path.module}/scripts/smoke_test.sh"
    environment = {
      TABLE_NAME = aws_dynamodb_table.this.name
      REGION     = local.current_region
    }
  }
}