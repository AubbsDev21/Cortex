module "dynamodb" {
  source     = "./modules/dynamodb"
  table_name = var.table_name
  env        = var.env
}

module "iam" {
  source    = "./modules/iam"
  table_arn = module.dynamodb.table_arn
  env       = var.env
}