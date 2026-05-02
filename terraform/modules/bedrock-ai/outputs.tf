output "guardrail_id" {
  description = "ID of the Bedrock guardrail"
  value       = aws_bedrock_guardrail.this.guardrail_id
}

output "guardrail_arn" {
  description = "ARN of the Bedrock guardrail"
  value       = aws_bedrock_guardrail.this.guardrail_arn
}

output "model_id" {
  description = "Hardcoded Bedrock model ID this module is locked to"
  value       = local.model_id
}
