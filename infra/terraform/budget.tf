# Monthly budget with alerts, so a forgotten resource can't quietly use up student credits.
# Azure requires the start date to be the first day of a month; time_static pins it at creation.

resource "time_static" "budget_start" {
  count = var.enable_budget ? 1 : 0
}

resource "azurerm_consumption_budget_resource_group" "main" {
  count             = var.enable_budget ? 1 : 0
  name              = "budget-${local.name}"
  resource_group_id = azurerm_resource_group.main.id
  amount            = var.budget_amount
  time_grain        = "Monthly"

  time_period {
    start_date = formatdate("YYYY-MM-01'T'00:00:00'Z'", time_static.budget_start[0].rfc3339)
  }

  notification {
    enabled        = true
    operator       = "GreaterThan"
    threshold      = 80
    threshold_type = "Actual"
    contact_emails = compact([var.budget_alert_email])
    contact_roles  = ["Owner"]
  }

  notification {
    enabled        = true
    operator       = "GreaterThan"
    threshold      = 100
    threshold_type = "Forecasted"
    contact_emails = compact([var.budget_alert_email])
    contact_roles  = ["Owner"]
  }
}
