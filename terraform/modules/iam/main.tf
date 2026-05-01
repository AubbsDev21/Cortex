# DynamoDB access policy
data "aws_iam_policy_document" "dynamodb" {
  statement {
    sid    = "RestrictedDynamoAccess"
    effect = "Allow"
    actions = [
      "dynamodb:PutItem",
      "dynamodb:GetItem",
      "dynamodb:UpdateItem",
      "dynamodb:Query"
    ]
    resources = [var.table_arn]
  }
}

resource "aws_iam_policy" "dynamodb" {
  name        = "platform-sentinel-dynamodb-${var.env}"
  description = "DynamoDB access for Platform Sentinel"
  policy      = data.aws_iam_policy_document.dynamodb.json
}


# 
# Bedrock invoke role moved here from the bedrock-agent module
resource "aws_iam_role" "bedrock_invoke" {
  name = local.bedrock_role_name

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { AWS = var.ecs_task_role_arn }
      Action    = "sts:AssumeRole"
    }]
  })
}

data "aws_iam_policy_document" "bedrock_invoke" {
  statement {
    sid     = "InvokeHaikuOnly"
    effect  = "Allow"
    actions = ["bedrock:InvokeModel"]
    # Locked to the exact model ARN no wildcard
    resources = [var.bedrock_model_arn]
  }
}

resource "aws_iam_role_policy" "bedrock_invoke" {
  name   = "bedrock-invoke-${var.env}"
  role   = aws_iam_role.bedrock_invoke.id
  policy = data.aws_iam_policy_document.bedrock_invoke.json
}



# Bedrock deny policy hard restrictions on what this role cannot do
data "aws_iam_policy_document" "bedrock_deny" {
  statement {
    sid     = "DenyModelAgreements"
    effect  = "Deny"
    actions = [
      "bedrock:CreateFoundationModelAgreement",
      "bedrock:DeleteFoundationModelAgreement",
      "bedrock:PutUseCaseForModelAccess",
    ]
    resources = ["*"]
  }

  statement {
    sid     = "DenyKnowledgeBases"
    effect  = "Deny"
    actions = [
      "bedrock:CreateKnowledgeBase",
      "bedrock:UpdateKnowledgeBase",
      "bedrock:DeleteKnowledgeBase",
      "bedrock:AssociateAgentKnowledgeBase",
      "bedrock:DisassociateAgentKnowledgeBase",
      "bedrock:IngestKnowledgeBaseDocuments",
    ]
    resources = ["*"]
  }

  statement {
    sid     = "DenyAgentsAndAgentCore"
    effect  = "Deny"
    actions = [
      "bedrock:CreateAgent",
      "bedrock:UpdateAgent",
      "bedrock:DeleteAgent",
      "bedrock:InvokeAgent",
      "bedrock:PrepareAgent",
      "bedrock:CreateAgentAlias",
      "bedrock:UpdateAgentAlias",
      "bedrock:DeleteAgentAlias",
    ]
    resources = ["*"]
  }

  statement {
    sid     = "DenyBedrockStudio"
    effect  = "Deny"
    actions = [
      "bedrock:CreateApplication",
      "bedrock:UpdateApplication",
      "bedrock:DeleteApplication",
      "bedrock:GetApplication",
      "bedrock:ListApplications",
    ]
    resources = ["*"]
  }
}

resource "aws_iam_policy" "bedrock_deny" {
  name        = "platform-sentinel-bedrock-deny-${var.env}"
  description = "Restricts Bedrock to invoke-only. Blocks agents, knowledge bases, studio, and model agreements."
  policy      = data.aws_iam_policy_document.bedrock_deny.json
}

resource "aws_iam_role_policy_attachment" "bedrock_deny" {
  role       = aws_iam_role.bedrock_invoke.name
  policy_arn = aws_iam_policy.bedrock_deny.arn
}
