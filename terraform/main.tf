data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
}

locals {
  common_tags = {
    env     = var.env
    service = "platform-sentinel"
    user    = "terraform"
  }
}

module "dynamodb" {
  source      = "./modules/dynamodb-table"
  table_name  = var.table_name
  region      = var.region
  env         = var.env
  aws_profile = var.aws_profile
}

module "iam" {
  source                    = "./modules/iam"
  table_arn                 = module.dynamodb.table_arn
  env                       = var.env
  tags                      = local.common_tags
  sns_topic_name            = "platform-sentinel-alerts-${var.env}"
  event_bus_name            = "platform-sentinel-${var.env}"
  allowed_bedrock_role_name = var.allowed_bedrock_role_name
  bedrock_model_arn         = var.bedrock_model_arn
  bedrock_role_name         = var.bedrock_role_name
  ecs_task_role_name        = var.ecs_task_role_name
  ecs_execution_role_name   = var.ecs_execution_role_name
  ghcr_secret_name          = var.ghcr_secret_name
  region                    = var.region

  depends_on = [module.dynamodb]
}

module "sns" {
  source      = "./modules/sns"
  name        = "platform-sentinel-alerts"
  env         = var.env
  tags        = local.common_tags
  alarm_email = var.alarm_email

  depends_on = [module.iam]
}

# module "eventbridge" {
#   source = "./modules/eventbridge"
#   name   = "platform-sentinel"
#   env    = var.env
#   tags   = local.common_tags

#   depends_on = [module.iam]
# }

# module "ecs_cluster" {
#   source = "./modules/ecs-cluster"
#   name   = "platform-sentinel"
#   env    = var.env
#   tags   = local.common_tags

#   container_image      = var.container_image
#   registry_secret_name = var.ghcr_secret_name
#   task_role_arn        = module.iam.ecs_task_role_arn
#   execution_role_arn   = module.iam.ecs_execution_role_arn

#   app_env_vars = jsonencode([
#     { name = "AWS_REGION",            value = var.region },
#     { name = "DYNAMODB_TABLE",        value = var.table_name },
#     { name = "SNS_TOPIC_ARN",         value = module.sns.topic_arn },
#     { name = "ECS_CLUSTER",           value = "platform-sentinel-${var.env}" },
#     { name = "ANTHROPIC_MODEL_ID",    value = "claude-haiku-4-5-20251001" },
#     { name = "ANTHROPIC_SECRET_NAME", value = var.anthropic_secret_name },
#     { name = "ANTHROPIC_MAX_TOKENS",  value = "512" },
#     { name = "ANTHROPIC_PROMPT",      value = "You are a platform engineer assistant. Analyze these ECS task failure logs and explain in plain English what went wrong and why. Keep it short and actionable. Be mindful of token cost." },
#     { name = "ENV",                   value = var.env },
#     { name = "LOG_LEVEL",             value = "INFO" },
#   ])

#   depends_on = [module.iam, module.sns]
# }

# module "ec2" {
#   source                = "./modules/ec2"
#   name                  = "platform-sentinel"
#   env                   = var.env
#   tags                  = local.common_tags
#   ssh_cidr              = var.ec2_ssh_cidr
#   instance_profile_name = module.iam.ec2_instance_profile_name
#   ami_id                = var.ec2_ami_id
#   cluster_name          = module.ecs_cluster.cluster_name

#   depends_on = [module.iam, module.ecs_cluster]
# }

# # ── ALB (uncomment when adding a load balancer in front of EC2) ──────────────
# # module "alb" {
# #   source     = "./modules/alb"
# #   name       = "platform-sentinel"
#   env        = var.env
#   tags       = local.common_tags
#   vpc_id     = data.aws_vpc.default.id
#   subnet_ids = data.aws_subnets.default.ids
#   vpc_cidr   = data.aws_vpc.default.cidr_block
#
#   depends_on = [module.iam]
# }

# ── API Gateway (uncomment once ALB is active — swap backend_uri for alb dns) ─
# module "api_gateway" {
#   source                 = "./modules/api-gateway"
#   name                   = "platform-sentinel"
#   env                    = var.env
#   tags                   = local.common_tags
#   backend_uri            = "http://${module.ec2.public_ip}:8081"
#   auth_uri               = "http://${module.ec2.public_ip}:8081"
#   jwt_public_key         = var.jwt_public_key
#   throttling_rate_limit  = var.throttling_rate_limit
#   throttling_burst_limit = var.throttling_burst_limit
#
#   routes = {
#     task_failure = {
#       route_key   = "POST /events/task-failure"
#       integration = "backend"
#       protected   = true
#     }
#     incidents_list = {
#       route_key   = "GET /incidents"
#       integration = "backend"
#       protected   = true
#     }
#     incident_get = {
#       route_key   = "GET /incidents/{incident_id}"
#       integration = "backend"
#       protected   = true
#     }
#     incident_resolve = {
#       route_key   = "POST /incidents/{incident_id}/resolve"
#       integration = "backend"
#       protected   = true
#     }
#     services_list = {
#       route_key   = "GET /services"
#       integration = "backend"
#       protected   = true
#     }
#     service_incidents = {
#       route_key   = "GET /services/{service_name}/incidents"
#       integration = "backend"
#       protected   = true
#     }
#     default = {
#       route_key   = "$default"
#       integration = "backend"
#       protected   = true
#     }
#   }
#
#   depends_on = [module.ec2]
# }
