output "api_id" {
  value = aws_apigatewayv2_api.this.id
}

output "invoke_url" {
  description = "Base URL — set this as BASE_URL in the CLI"
  value       = aws_apigatewayv2_stage.default.invoke_url
}
