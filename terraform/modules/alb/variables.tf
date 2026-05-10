variable "name"           { type = string }
variable "env"            { type = string }
variable "tags"           { type = map(string) }
variable "vpc_id"         { type = string }
variable "subnet_ids"     { type = list(string) }
variable "vpc_cidr"       { type = string }

variable "container_port" {
  type    = number
  default = 8080
}
