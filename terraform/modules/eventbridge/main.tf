resource "aws_cloudwatch_event_bus" "this" {
  name = "${var.name}-${var.env}"
  tags = var.tags
}
