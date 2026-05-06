# Internal lookups - module is now self-aware
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

# External check for table limits
data "external" "table_count" {
  program = ["bash", "-c", "echo '{\"count\": \"'$(aws dynamodb list-tables --query 'length(TableNames)' --output text 2>/dev/null || echo 0)'\"}'"]
}

locals {
  current_region = data.aws_region.current.name
  user_arn       = data.aws_caller_identity.current.arn

  # Logic Matrix: us-east-1 allows dev/prod. us-west-1 is a hard fail for prod.
  # This evaluates to true only if the conditions are met.
  is_valid_deployment = (
    (var.env == "prod" && local.current_region == "us-east-1") ||
    (var.env == "dev"  && local.current_region == "us-east-1")
  )

  # Check table limit guardrail
  is_under_limit = tonumber(data.external.table_count.result.count) < 20

  tags = {
    Environment = var.env
    DeployedBy  = local.user_arn
    ManagedBy   = "terraform"
    user        = "terraform"
  }
}