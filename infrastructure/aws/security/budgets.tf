variable "monthly_budget_limit_usd" {
  type        = string
  description = "Monthly AWS budget ceiling in USD"
  default     = "100"
}

variable "alert_email" {
  type        = string
  description = "Email address for AWS Budgets alerts"
  default     = "ops@example.com"
}

resource "aws_budgets_budget" "monthly_platform" {
  name         = "universal-poc-lab-monthly"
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
}
