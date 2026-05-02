resource "aws_ecs_cluster" "this" {
  name = "${var.name}-${var.env}"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }

  tags = var.tags
}
