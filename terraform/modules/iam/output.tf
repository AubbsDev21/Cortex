output "dynamodb_policy_arn" {
  value = aws_iam_policy.dynamodb.arn
}

output "bedrock_role_arn" {
  value = aws_iam_role.bedrock_invoke.arn
}

output "bedrock_role_name" {
  value = aws_iam_role.bedrock_invoke.name
}

output "ecs_task_role_arn" {
  value = aws_iam_role.ecs_task.arn
}

output "ecs_task_role_name" {
  value = aws_iam_role.ecs_task.name
}

output "ecs_execution_role_arn" {
  value = aws_iam_role.ecs_execution.arn
}

output "ec2_instance_profile_name" {
  value = aws_iam_instance_profile.ec2.name
}
