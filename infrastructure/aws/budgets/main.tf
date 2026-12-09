terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

variable "aws_region" {
  description = "Primary AWS region for ENVIOR landing zone"
  type        = string
  default     = "us-west-2"
}

variable "monthly_budget_limit_usd" {
  description = "Monthly AWS spend ceiling in USD"
  type        = string
  default     = "10"
}

variable "alert_email" {
  description = "Email address for AWS Budget alerts"
  type        = string
  default     = "mileslaughter14@gmail.com"
}

resource "aws_budgets_budget" "envior_monthly" {
  name         = "envior-monthly-budget"
  budget_type  = "COST"
  limit_amount = var.monthly_budget_limit_usd
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.alert_email]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.alert_email]
  }
}
