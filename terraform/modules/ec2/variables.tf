variable "env" {
  type = string
}

variable "name" {
  type    = string
  default = "platform-sentinel"
}

variable "tags" {
  type    = map(string)
  default = {}
}

variable "ssh_cidr" {
  type        = string
  description = "CIDR allowed to SSH in — restrict to your IP (e.g. 1.2.3.4/32)"
}

variable "instance_type" {
  type    = string
  default = "t3.micro"
}

variable "instance_profile_name" {
  type        = string
  description = "IAM instance profile name from the iam module"
}

variable "ami_id" {
  type        = string
  description = "Packer-built AMI ID. Leave empty to use latest Amazon Linux 2023."
  default     = ""
}

variable "cluster_name" {
  type        = string
  description = "ECS cluster name to register this instance with via /etc/ecs/ecs.config"
}
