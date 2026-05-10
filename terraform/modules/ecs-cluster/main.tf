data "aws_region" "current" {}

data "aws_secretsmanager_secret" "registry" {
  count = var.registry_secret_name != "" ? 1 : 0
  name  = var.registry_secret_name
}

resource "aws_ecs_cluster" "this" {
  name = "${var.name}-${var.env}"

  setting {
    name  = "containerInsights"
    value = "disabled"
  }

  tags = var.tags
}

resource "aws_cloudwatch_log_group" "this" {
  name              = "/ecs/${var.name}-${var.env}"
  retention_in_days = 14
  tags              = var.tags
}

resource "aws_ecs_task_definition" "this" {
  family                   = "${var.name}-${var.env}"
  requires_compatibilities = ["EC2"]
  network_mode             = "bridge"
  cpu                      = var.cpu
  memory                   = var.memory
  task_role_arn            = var.task_role_arn
  execution_role_arn       = var.execution_role_arn

  container_definitions = jsonencode([merge(
    {
      name      = "${var.name}-${var.env}"
      image     = var.container_image
      essential = true
      portMappings = [{ containerPort = 8080, hostPort = var.host_port, protocol = "tcp" }]
      environment = jsondecode(var.app_env_vars)
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.this.name
          "awslogs-region"        = data.aws_region.current.name
          "awslogs-stream-prefix" = "ecs"
        }
      }
    },
    var.registry_secret_name != "" ? {
      repositoryCredentials = { credentialsParameter = data.aws_secretsmanager_secret.registry[0].arn }
    } : {}
  )])

  tags = var.tags
}

resource "aws_ecs_service" "this" {
  name                 = "${var.name}-${var.env}"
  cluster              = aws_ecs_cluster.this.id
  task_definition      = aws_ecs_task_definition.this.arn
  desired_count        = var.desired_count
  launch_type          = "EC2"
  force_new_deployment = true

  tags = var.tags
}
