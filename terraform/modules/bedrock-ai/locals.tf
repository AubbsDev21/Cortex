# Data sources evaluated before any resource in this module.
# Fresh values on every plan/apply.

data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

# Confirms the model is accessible in this account and region.
# Fails at plan time if Bedrock access has not been granted for this model.
data "aws_bedrock_foundation_model" "haiku" {
  model_id = "anthropic.claude-haiku-4-5-20251001-v1:0"
}

locals {
  # Pulled from the data source so it is always the verified, accessible model
  model_id        = data.aws_bedrock_foundation_model.haiku.model_id
  allowed_region  = "us-east-1"

  # Daily budget limits — alarms use a 24-hour window (period = 86400)
  # Token budget: 100k tokens/day ≈ $0.08/day ≈ $2.40/month (well under $5)
  # Invocation budget: 100 calls/day is far more than test usage needs
  max_invocations = 100
  max_tokens      = 100000

  caller_arn     = data.aws_caller_identity.current.arn
  current_region = data.aws_region.current.name

  is_allowed_role = can(regex("assumed-role/${var.allowed_bedrock_role_name}/", local.caller_arn))

  guardrail_name = "platform-sentinel-guardrail-${var.env}"
}
