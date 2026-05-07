# ============================================================
# ECS task execution role — pulls images, writes CloudWatch logs
# ============================================================
resource "aws_iam_role" "ecs_execution" {
  name = var.ecs_execution_role_name

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })

  tags = var.tags
}

resource "aws_iam_role_policy_attachment" "ecs_execution_managed" {
  role       = aws_iam_role.ecs_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# Grants the execution role access to read the GHCR credentials secret at task launch.
# Skipped entirely when ghcr_secret_name is empty (ECR path).
data "aws_secretsmanager_secret" "ghcr" {
  count = var.ghcr_secret_name != "" ? 1 : 0
  name  = var.ghcr_secret_name
}

resource "aws_iam_role_policy" "ecs_execution_ghcr_secret" {
  count = var.ghcr_secret_name != "" ? 1 : 0
  name  = "ghcr-secret-read-${var.env}"
  role  = aws_iam_role.ecs_execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid      = "ReadGhcrCredentials"
      Effect   = "Allow"
      Action   = "secretsmanager:GetSecretValue"
      Resource = data.aws_secretsmanager_secret.ghcr[0].arn
    }]
  })
}


# ============================================================
# ECS task role  runtime permissions for the FastAPI container
# ============================================================
resource "aws_iam_role" "ecs_task" {
  name = var.ecs_task_role_name

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ecs-tasks.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })

  tags = var.tags
}

# DynamoDB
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
  tags        = var.tags
}

resource "aws_iam_role_policy_attachment" "ecs_task_dynamodb" {
  role       = aws_iam_role.ecs_task.name
  policy_arn = aws_iam_policy.dynamodb.arn
}

# SNS publish
data "aws_iam_policy_document" "sns_publish" {
  statement {
    sid     = "PublishIncidentAlerts"
    effect  = "Allow"
    actions = ["sns:Publish"]
    resources = [local.sns_topic_arn]
  }
}

resource "aws_iam_policy" "sns_publish" {
  name        = "platform-sentinel-sns-publish-${var.env}"
  description = "Allows ECS task to publish incident notifications to the alerts topic"
  policy      = data.aws_iam_policy_document.sns_publish.json
  tags        = var.tags
}

resource "aws_iam_role_policy_attachment" "ecs_task_sns" {
  role       = aws_iam_role.ecs_task.name
  policy_arn = aws_iam_policy.sns_publish.arn
}

# EventBridge put events
data "aws_iam_policy_document" "eventbridge_put" {
  statement {
    sid     = "PutSentinelEvents"
    effect  = "Allow"
    actions = ["events:PutEvents"]
    resources = [local.event_bus_arn]
  }
}

resource "aws_iam_policy" "eventbridge_put" {
  name        = "platform-sentinel-eventbridge-put-${var.env}"
  description = "Allows ECS task to put events onto the Platform Sentinel event bus"
  policy      = data.aws_iam_policy_document.eventbridge_put.json
  tags        = var.tags
}

resource "aws_iam_role_policy_attachment" "ecs_task_eventbridge" {
  role       = aws_iam_role.ecs_task.name
  policy_arn = aws_iam_policy.eventbridge_put.arn
}

# Assume Bedrock invoke role
resource "aws_iam_role_policy" "ecs_task_assume_bedrock" {
  name = "assume-bedrock-invoke-${var.env}"
  role = aws_iam_role.ecs_task.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "sts:AssumeRole"
      Resource = aws_iam_role.bedrock_invoke.arn
    }]
  })
}


# ============================================================
# Bedrock invoke role — assumed by the ECS task at runtime
# ============================================================
resource "aws_iam_role" "bedrock_invoke" {
  name = var.bedrock_role_name

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        # ECS task assumes this role at runtime to invoke the model
        Effect    = "Allow"
        Principal = { AWS = aws_iam_role.ecs_task.arn }
        Action    = "sts:AssumeRole"
      },
      {
        # Terraform caller assumes this role during apply to run the verify script
        Effect    = "Allow"
        Principal = { AWS = data.aws_caller_identity.current.arn }
        Action    = "sts:AssumeRole"
      }
    ]
  })

  tags = var.tags
}

data "aws_iam_policy_document" "bedrock_invoke" {
  statement {
    sid     = "InvokeHaikuOnly"
    effect  = "Allow"
    actions = ["bedrock:InvokeModel"]
    resources = [var.bedrock_model_arn]
  }
}

resource "aws_iam_role_policy" "bedrock_invoke" {
  name   = "bedrock-invoke-${var.env}"
  role   = aws_iam_role.bedrock_invoke.id
  policy = data.aws_iam_policy_document.bedrock_invoke.json
}

# ============================================================
# EC2 instance role — DynamoDB + SNS for the EC2 deploy
# ============================================================
resource "aws_iam_role" "ec2" {
  name = "platform-sentinel-ec2-${var.env}"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })

  tags = var.tags
}

resource "aws_iam_role_policy_attachment" "ec2_dynamodb" {
  role       = aws_iam_role.ec2.name
  policy_arn = aws_iam_policy.dynamodb.arn
}

resource "aws_iam_role_policy_attachment" "ec2_sns" {
  role       = aws_iam_role.ec2.name
  policy_arn = aws_iam_policy.sns_publish.arn
}

resource "aws_iam_role_policy" "ec2_ghcr_secret" {
  name = "ghcr-secret-read-${var.env}"
  role = aws_iam_role.ec2.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "secretsmanager:GetSecretValue"
      Resource = "arn:aws:secretsmanager:${var.region}:*:secret:${var.ghcr_secret_name}*"
    }]
  })
}

resource "aws_iam_instance_profile" "ec2" {
  name = "platform-sentinel-ec2-${var.env}"
  role = aws_iam_role.ec2.name
  tags = var.tags
}


# Bedrock deny — hard restrictions on what this role cannot do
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
  tags        = var.tags
}

resource "aws_iam_role_policy_attachment" "bedrock_deny" {
  role       = aws_iam_role.bedrock_invoke.name
  policy_arn = aws_iam_policy.bedrock_deny.arn
}
