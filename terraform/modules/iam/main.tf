data "aws_iam_policy_document" "sentinel_policy" {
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

resource "aws_iam_policy" "this" {
  name        = "platform-sentinel-policy-${var.env}"
  description = "Managed policy for Sentinel DynamoDB access"
  policy      = data.aws_iam_policy_document.sentinel_policy.json
}