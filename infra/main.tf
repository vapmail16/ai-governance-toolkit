# Governed inference container (Chapter 8). Requires the kreuzwerker/docker provider.
terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

variable "model_id"    {
  type    = string
  default = "credit_default_classifier"
}
variable "risk_tier"   {
  type    = string
  default = "high"
}
variable "owner"       {
  type    = string
  default = "risk.analytics@bank.example"
}
variable "environment" { type = string }

locals {
  high_risk         = var.risk_tier == "high" || var.risk_tier == "critical"
  requires_approval = local.high_risk && var.environment == "production"
  governance_tags = {
    "governance.model_id"   = var.model_id
    "governance.risk_tier"  = var.risk_tier
    "governance.owner"      = var.owner
    "governance.managed_by" = "terraform"
  }
}

resource "docker_image" "inference" {
  name         = "credit-model:governed"
  keep_locally = true
}

resource "docker_container" "inference" {
  name  = "${var.model_id}-${var.environment}"
  image = docker_image.inference.image_id
  dynamic "labels" {
    for_each = local.governance_tags
    content {
      label = labels.key
      value = labels.value
    }
  }
  ports {
    internal = 8080
    external = 8080
  }
}

output "requires_approval" {
  value = local.requires_approval
}
