# ============================================================
# Bedrock Guardrail — content filtering and topic restrictions
# ============================================================
resource "aws_bedrock_guardrail" "this" {
  name        = local.guardrail_name
  description = "Content filtering for Platform Sentinel Bedrock invocations. Budget: 100k tokens/day (~$2.40/month), 100 invocations/day."
  tags        = var.tags

  blocked_input_messaging   = "This request is not permitted by Platform Sentinel policy."
  blocked_outputs_messaging = "This response was filtered by Platform Sentinel policy."

  content_policy_config {
    filters_config {
      type            = "HATE"
      input_strength  = "HIGH"
      output_strength = "HIGH"
    }
    filters_config {
      type            = "VIOLENCE"
      input_strength  = "HIGH"
      output_strength = "HIGH"
    }
    filters_config {
      type            = "SEXUAL"
      input_strength  = "HIGH"
      output_strength = "HIGH"
    }
    filters_config {
      type            = "INSULTS"
      input_strength  = "HIGH"
      output_strength = "HIGH"
    }
    filters_config {
      type            = "MISCONDUCT"
      input_strength  = "HIGH"
      output_strength = "HIGH"
    }
    filters_config {
      type            = "PROMPT_ATTACK"
      input_strength  = "HIGH"
      output_strength = "NONE"
    }
  }

  # Strip personal data from log content before it reaches the model
  sensitive_information_policy_config {
    pii_entities_config {
      type   = "EMAIL"
      action = "ANONYMIZE"
    }
    pii_entities_config {
      type   = "PHONE"
      action = "ANONYMIZE"
    }
    pii_entities_config {
      type   = "NAME"
      action = "ANONYMIZE"
    }
    pii_entities_config {
      type   = "AWS_ACCESS_KEY"
      action = "BLOCK"
    }
    pii_entities_config {
      type   = "PASSWORD"
      action = "BLOCK"
    }
  }

  # Deny topics that are outside the scope of this service
  topic_policy_config {
    topics_config {
      name       = "bedrock-agents"
      definition = "Any request to create, invoke, or interact with a Bedrock Agent or AgentCore"
      examples   = ["create an agent", "invoke bedrock agent", "use agent core"]
      type       = "DENY"
    }
    topics_config {
      name       = "knowledge-bases"
      definition = "Any request related to creating or querying Bedrock Knowledge Bases"
      examples   = ["create a knowledge base", "query knowledge base", "ingest documents"]
      type       = "DENY"
    }
    topics_config {
      name       = "bedrock-studio"
      definition = "Any reference to or request to use Bedrock Studio"
      examples   = ["open bedrock studio", "use bedrock studio", "create studio application"]
      type       = "DENY"
    }
  }

  lifecycle {
    precondition {
      condition     = local.current_region == local.allowed_region
      error_message = "Bedrock resources can only be deployed in ${local.allowed_region}. Current region: ${local.current_region}."
    }

    # precondition {
    #   condition     = local.is_allowed_role
    #   error_message = "Caller '${local.caller_arn}' is not in the required role '${var.allowed_bedrock_role_name}'."
    # }

    postcondition {
      condition     = self.name == local.guardrail_name
      error_message = "Guardrail name mismatch. Expected '${local.guardrail_name}', got '${self.name}'."
    }
  }
}


# ============================================================
# CloudWatch alarms — invocation count and token usage limits
# ============================================================

# Fires when invocations exceed 100 in a 24-hour window
resource "aws_cloudwatch_metric_alarm" "invocation_limit" {
  alarm_name          = "bedrock-invocation-limit-${var.env}"
  alarm_description   = "Bedrock model invocations exceeded ${local.max_invocations} in 24 hours"
  namespace           = "AWS/Bedrock"
  metric_name         = "Invocations"
  statistic           = "Sum"
  period              = 86400
  evaluation_periods  = 1
  threshold           = local.max_invocations
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"

  dimensions = {
    ModelId = local.model_id
  }

  alarm_actions = [var.alarm_sns_topic_arn]
  ok_actions    = [var.alarm_sns_topic_arn]
  tags          = var.tags
}

# Fires when total tokens processed exceed 100,000 in a 24-hour window (~$0.08/day, ~$2.40/month)
resource "aws_cloudwatch_metric_alarm" "token_limit" {
  alarm_name          = "bedrock-token-limit-${var.env}"
  alarm_description   = "Bedrock token usage exceeded ${local.max_tokens} in 24 hours — ~$2.40/month budget"
  namespace           = "AWS/Bedrock"
  metric_name         = "TotalTokenCount"
  statistic           = "Sum"
  period              = 86400
  evaluation_periods  = 1
  threshold           = local.max_tokens
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "notBreaching"

  dimensions = {
    ModelId = local.model_id
  }

  alarm_actions = [var.alarm_sns_topic_arn]
  ok_actions    = [var.alarm_sns_topic_arn]
  tags          = var.tags
}


# ============================================================
# Post-apply verification via local-exec
# ============================================================
# resource "null_resource" "verify_bedrock_access" {
#   depends_on = [aws_bedrock_guardrail.this]
#
#   triggers = {
#     guardrail_id = aws_bedrock_guardrail.this.guardrail_id
#     model_id     = local.model_id
#   }
#
#   provisioner "local-exec" {
#     command     = "bash ${path.module}/scripts/verify_bedrock_access.sh ${var.bedrock_role_arn}"
#     environment = var.aws_profile != null ? { AWS_PROFILE = var.aws_profile } : {}
#   }
# }
