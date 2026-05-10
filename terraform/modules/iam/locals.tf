data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

locals {
  account_id = data.aws_caller_identity.current.account_id
  region     = data.aws_region.current.name

  sns_topic_arn = "arn:aws:sns:${local.region}:${local.account_id}:${var.sns_topic_name}"
  event_bus_arn = "arn:aws:events:${local.region}:${local.account_id}:event-bus/${var.event_bus_name}"
}
