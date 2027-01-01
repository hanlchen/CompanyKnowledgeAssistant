# Alerts only. The $40 limit is enforced by `rag paid`, because AWS bills arrive hours late.
resource "aws_budgets_budget" "project" {
  name              = "company-knowledge-assistant"
  budget_type       = "COST"
  limit_amount      = "40"
  limit_unit        = "USD"
  time_unit         = "CUSTOM"
  time_period_start = "2026-12-01_00:00"
  time_period_end   = "2027-06-30_00:00"

  # Count usage even while credits pay for it. Otherwise the alerts would stay silent.
  cost_types {
    include_credit = false
    include_refund = false
  }

  dynamic "notification" {
    for_each = [10, 18, 30]
    content {
      comparison_operator        = "GREATER_THAN"
      notification_type          = "ACTUAL"
      threshold                  = notification.value
      threshold_type             = "ABSOLUTE_VALUE"
      subscriber_email_addresses = [var.alert_email]
    }
  }
}
