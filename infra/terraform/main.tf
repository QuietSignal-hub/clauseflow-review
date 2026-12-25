data "azurerm_client_config" "current" {}

# Short random suffix for names that must be globally unique (registry, storage, vault, database).
resource "random_string" "suffix" {
  length  = 5
  upper   = false
  special = false
}

locals {
  name         = "${var.name_prefix}-${var.environment}"
  compact_name = replace("${var.name_prefix}${var.environment}", "-", "")
  suffix       = random_string.suffix.result

  acr_name              = "acr${local.compact_name}${local.suffix}"
  storage_name          = "st${substr(local.compact_name, 0, 17)}${local.suffix}"
  key_vault_name        = "kv-${substr(local.compact_name, 0, 14)}-${local.suffix}"
  postgres_name         = "psql-${local.name}-${local.suffix}"
  postgres_location     = var.postgres_location == "" ? var.location : var.postgres_location
  azure_openai_location = var.azure_openai_location == "" ? var.location : var.azure_openai_location

  tags = merge(
    {
      project     = "clauseflow-review"
      environment = var.environment
      managed_by  = "terraform"
    },
    var.tags,
  )
}

resource "azurerm_resource_group" "main" {
  name     = "rg-${local.name}"
  location = var.location
  tags     = local.tags
}

resource "azurerm_log_analytics_workspace" "main" {
  name                = "log-${local.name}"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  sku                 = "PerGB2018"
  retention_in_days   = var.log_retention_days
  tags                = local.tags
}

# The app's identity: pulls images from ACR, reads and writes blobs, reads Key Vault secrets.
resource "azurerm_user_assigned_identity" "app" {
  name                = "id-${local.name}"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  tags                = local.tags
}

# New role assignments take a minute to reach every Azure service. Without this pause the first
# apply can fail with 403 errors on Key Vault secrets or the image pull.
resource "time_sleep" "rbac_propagation" {
  create_duration = "60s"

  depends_on = [
    azurerm_role_assignment.acr_pull,
    azurerm_role_assignment.blob_contributor,
    azurerm_role_assignment.kv_app,
    azurerm_role_assignment.kv_deployer,
  ]
}
