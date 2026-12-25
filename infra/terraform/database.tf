# Only URL-safe special characters, so the password can sit inside DATABASE_URL unchanged.
resource "random_password" "postgres" {
  length           = 24
  special          = true
  override_special = "-_"
  min_lower        = 2
  min_upper        = 2
  min_numeric      = 2
  min_special      = 1
}

resource "azurerm_postgresql_flexible_server" "main" {
  name                         = local.postgres_name
  resource_group_name          = azurerm_resource_group.main.name
  location                     = local.postgres_location
  version                      = var.postgres_version
  sku_name                     = var.postgres_sku_name
  storage_mb                   = var.postgres_storage_mb
  administrator_login          = var.postgres_admin_login
  administrator_password       = random_password.postgres.result
  backup_retention_days        = 7
  geo_redundant_backup_enabled = false
  tags                         = local.tags

  lifecycle {
    # Azure picks an availability zone at creation; don't try to change it afterwards.
    ignore_changes = [zone]
  }
}

resource "azurerm_postgresql_flexible_server_database" "app" {
  name      = "clauseflow"
  server_id = azurerm_postgresql_flexible_server.main.id
  charset   = "UTF8"
  collation = "en_US.utf8"
}

# 0.0.0.0 is Azure's special rule for "allow Azure services", which includes Container Apps.
# Private networking would remove this, but adds a virtual network and a monthly cost.
resource "azurerm_postgresql_flexible_server_firewall_rule" "azure_services" {
  name             = "AllowAzureServices"
  server_id        = azurerm_postgresql_flexible_server.main.id
  start_ip_address = "0.0.0.0"
  end_ip_address   = "0.0.0.0"
}

resource "azurerm_postgresql_flexible_server_firewall_rule" "clients" {
  for_each         = toset(var.allowed_client_ips)
  name             = "client-${replace(each.value, ".", "-")}"
  server_id        = azurerm_postgresql_flexible_server.main.id
  start_ip_address = each.value
  end_ip_address   = each.value
}

locals {
  # Format SQLAlchemy expects for the psycopg 3 driver. TLS is required by the server.
  database_url = format(
    "postgresql+psycopg://%s:%s@%s:5432/%s?sslmode=require",
    var.postgres_admin_login,
    urlencode(random_password.postgres.result),
    azurerm_postgresql_flexible_server.main.fqdn,
    azurerm_postgresql_flexible_server_database.app.name,
  )
}
