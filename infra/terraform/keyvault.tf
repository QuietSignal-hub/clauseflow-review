# Secrets live in Key Vault; the Container App references them with its managed identity,
# so no secret value appears in the app's configuration.
resource "azurerm_key_vault" "main" {
  name                       = local.key_vault_name
  location                   = azurerm_resource_group.main.location
  resource_group_name        = azurerm_resource_group.main.name
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  rbac_authorization_enabled = true
  purge_protection_enabled   = false
  soft_delete_retention_days = 7
  tags                       = local.tags
}

# Lets whoever runs Terraform write the secrets below.
resource "azurerm_role_assignment" "kv_deployer" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Secrets Officer"
  principal_id         = data.azurerm_client_config.current.object_id
}

# Lets the app's identity read secrets (Container Apps resolves the references with it).
resource "azurerm_role_assignment" "kv_app" {
  scope                = azurerm_key_vault.main.id
  role_definition_name = "Key Vault Secrets User"
  principal_id         = azurerm_user_assigned_identity.app.principal_id
  principal_type       = "ServicePrincipal"
}

locals {
  # nonsensitive() only reveals whether a value was supplied, never the value itself.
  has_aws_keys    = nonsensitive(var.aws_access_key_id != "" && var.aws_secret_access_key != "")
  has_foundry_key = nonsensitive(var.foundry_api_key != "")
}

resource "azurerm_key_vault_secret" "database_url" {
  name         = "database-url"
  value        = local.database_url
  key_vault_id = azurerm_key_vault.main.id

  depends_on = [time_sleep.rbac_propagation]
}

resource "azurerm_key_vault_secret" "azure_openai_key" {
  count        = var.enable_azure_openai ? 1 : 0
  name         = "azure-openai-api-key"
  value        = azurerm_cognitive_account.openai[0].primary_access_key
  key_vault_id = azurerm_key_vault.main.id

  depends_on = [time_sleep.rbac_propagation]
}

resource "azurerm_key_vault_secret" "docintel_key" {
  count        = var.enable_document_intelligence ? 1 : 0
  name         = "docintel-key"
  value        = azurerm_cognitive_account.docintel[0].primary_access_key
  key_vault_id = azurerm_key_vault.main.id

  depends_on = [time_sleep.rbac_propagation]
}

resource "azurerm_key_vault_secret" "aws_access_key_id" {
  count        = local.has_aws_keys ? 1 : 0
  name         = "aws-access-key-id"
  value        = var.aws_access_key_id
  key_vault_id = azurerm_key_vault.main.id

  depends_on = [time_sleep.rbac_propagation]
}

resource "azurerm_key_vault_secret" "aws_secret_access_key" {
  count        = local.has_aws_keys ? 1 : 0
  name         = "aws-secret-access-key"
  value        = var.aws_secret_access_key
  key_vault_id = azurerm_key_vault.main.id

  depends_on = [time_sleep.rbac_propagation]
}

resource "azurerm_key_vault_secret" "foundry_api_key" {
  count        = local.has_foundry_key ? 1 : 0
  name         = "foundry-api-key"
  value        = var.foundry_api_key
  key_vault_id = azurerm_key_vault.main.id

  depends_on = [time_sleep.rbac_propagation]
}
