variable "name" {
  type        = string
  description = "Base name — env will be appended as a suffix"
}

variable "env" {
  type        = string
  description = "Deployment environment (dev, staging, prod)"
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to all resources. Must include 'env' and 'service'."

  validation {
    condition     = contains(keys(var.tags), "env") && contains(keys(var.tags), "service")
    error_message = "Tags must include both 'env' and 'service' keys."
  }
}

# Backend service (ecs_task_watcher) — all protected routes proxy here
variable "backend_uri" {
  type        = string
  description = "Full HTTP URL of the FastAPI backend service (e.g. http://<ecs-dns>:8080)"
  default     = "http://localhost:8080"
}

# Auth service — login/refresh routes proxy here, no JWT required
variable "auth_uri" {
  type        = string
  description = "Full HTTP URL of the FastAPI auth service (e.g. http://<ecs-dns>:8081)"
  default     = "http://localhost:8081"
}

variable "jwt_public_key" {
  type        = string
  description = "RS256 public key (PEM format) from the Auth FastAPI service — used only to verify tokens, never to sign"
  default     = ""
}

variable "routes" {
  description = "Route definitions. 'integration' must be 'backend' or 'auth'. 'protected' controls whether JWT is required."
  type = map(object({
    route_key   = string
    integration = string
    protected   = bool
  }))
  default = {
    health = {
      route_key   = "GET /health"
      integration = "backend"
      protected   = false
    }
    auth_login = {
      route_key   = "POST /auth/login"
      integration = "auth"
      protected   = false
    }
    auth_refresh = {
      route_key   = "POST /auth/refresh"
      integration = "auth"
      protected   = false
    }
    default = {
      route_key   = "$default"
      integration = "backend"
      protected   = true
    }
  }
}

variable "throttling_rate_limit" {
  type        = number
  default     = 100
  description = "Steady-state requests per second allowed through the stage"
}

variable "throttling_burst_limit" {
  type        = number
  default     = 200
  description = "Max concurrent in-flight requests before throttling kicks in"
}
