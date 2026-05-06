data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

data "aws_iam_role" "allowed_bedrock" {
  name = var.allowed_bedrock_role_name
}

locals {
  account_id               = data.aws_caller_identity.current.account_id
  region                   = data.aws_region.current.name
  allowed_bedrock_role_arn = data.aws_iam_role.allowed_bedrock.arn

  sns_topic_arn   = "arn:aws:sns:${local.region}:${local.account_id}:${var.sns_topic_name}"
  event_bus_arn   = "arn:aws:events:${local.region}:${local.account_id}:event-bus/${var.event_bus_name}"
}
