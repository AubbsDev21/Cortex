locals {
  common_tags = {
    env     = var.env
    service = "platform-sentinel"
    user    = "terraform"
  }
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
}

# module "vpc" {
#   source = "./modules/vpc"
#   name   = "platform-sentinel"
#   env    = var.env
#   tags   = local.common_tags
# }

# module "alb" {
#   source     = "./modules/alb"
#   name       = "platform-sentinel"
#   env        = var.env
#   tags       = local.common_tags
#   vpc_id     = module.vpc.vpc_id
#   subnet_ids = module.vpc.subnet_ids
#   vpc_cidr   = "10.0.0.0/16"

#   depends_on = [module.vpc]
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
#   subnet_ids           = module.vpc.subnet_ids
#   security_group_ids   = module.vpc.security_group_ids
#   target_group_arn     = module.alb.target_group_arn

#   depends_on = [module.iam, module.vpc, module.alb]
# }

# module "eventbridge" {
#   source = "./modules/eventbridge"
#   name   = "platform-sentinel"
#   env    = var.env
#   tags   = local.common_tags

#   depends_on = [module.iam]
# }

module "sns" {
  source      = "./modules/sns"
  name        = "platform-sentinel-alerts"
  env         = var.env
  tags        = local.common_tags
  alarm_email = var.alarm_email

  depends_on = [module.iam]
}

module "dynamodb" {
  source      = "./modules/dynamodb-table"
  table_name  = var.table_name
  region      = var.region
  env         = var.env
  aws_profile = var.aws_profile
}

module "ec2" {
  source                = "./modules/ec2"
  name                  = "platform-sentinel"
  env                   = var.env
  tags                  = local.common_tags
  ssh_cidr              = var.ec2_ssh_cidr
  instance_profile_name = module.iam.ec2_instance_profile_name
  ami_id                = var.ec2_ami_id

  depends_on = [module.iam]
}

# module "api_gateway" {
#   source                 = "./modules/api-gateway"
#   name                   = "platform-sentinel"
#   env                    = var.env
#   tags                   = local.common_tags
#   backend_uri            = "http://${module.alb.dns_name}"
#   auth_uri               = "http://${module.alb.dns_name}"
#   jwt_public_key         = var.jwt_public_key
#   throttling_rate_limit  = var.throttling_rate_limit
#   throttling_burst_limit = var.throttling_burst_limit

#   routes = {
#     #    CLI trigger command and /test/post use these directly) ───────────
#     task_failure = {
#       route_key   = "POST /events/task-failure"
#       integration = "backend"
#       protected   = true
#     }

#     # ── Incidents ────────────────────────────────────────────────────────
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

#     # ── Services ─────────────────────────────────────────────────────────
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
#     # ── Catch-all (protected — rejects anything not explicitly listed) ───
#     default = {
#       route_key   = "$default"
#       integration = "backend"
#       protected   = true
#     }
#   }

#   depends_on = [module.alb]
# }

# module "bedrock" {
#   source                    = "./modules/bedrock-ai"
#   env                       = var.env
#   tags                      = local.common_tags
#   allowed_bedrock_role_name = var.allowed_bedrock_role_name
#   bedrock_role_arn          = module.iam.bedrock_role_arn
#   alarm_sns_topic_arn       = module.sns.topic_arn
#   aws_profile               = var.aws_profile

#   depends_on = [module.iam, module.sns]
# }
