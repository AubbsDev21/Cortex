locals {
  name = "${var.name}-${var.env}"

  # Maps the string name used in var.routes to the actual integration ID.
  # Add new integrations here as the architecture grows.
  integration_ids = {
    backend = aws_apigatewayv2_integration.backend.id
    auth    = aws_apigatewayv2_integration.auth.id
  }
}
