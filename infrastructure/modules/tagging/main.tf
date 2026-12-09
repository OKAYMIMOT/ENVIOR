variable "project_id" {
  type        = string
  description = "Canonical project identifier"
}

variable "environment" {
  type        = string
  description = "Environment type (sandbox, nonproduction, dedicated)"
}

variable "owner_team" {
  type        = string
  description = "Owning team name"
}

locals {
  common_tags = {
    Project     = var.project_id
    Environment = var.environment
    OwnerTeam   = var.owner_team
    ManagedBy   = "opentofu"
    Platform    = "universal-poc-lab"
  }
}

output "tags" {
  value = local.common_tags
}
