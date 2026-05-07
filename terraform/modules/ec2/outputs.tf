output "public_ip" {
  value       = aws_instance.this.public_ip
  description = "Public IP — use for SSH and BASE_URL"
}

output "instance_id" {
  value = aws_instance.this.id
}

output "private_key" {
  value       = tls_private_key.this.private_key_openssh
  sensitive   = true
  description = "Run: terraform output -raw private_key > ~/.ssh/sentinel-key && chmod 600 ~/.ssh/sentinel-key"
}
