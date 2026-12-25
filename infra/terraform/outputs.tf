output "app_url" {
  description = "Public URL of ClauseFlow Review. The first request after idle takes a few seconds (scale from zero)."
  value       = "https://${azurerm_container_app.main.ingress[0].fqdn}"
}

output "resource_group_name" {
  description = "Resource group that holds every resource."
  value       = azurerm_resource_group.main.name
}

output "container_app_name" {
  description = "Container App name, for `az containerapp update` and the CONTAINER_APP_NAME GitHub variable."
  value       = azurerm_container_app.main.name
}

output "acr_name" {
  description = "Container registry name, for `az acr build` and the ACR_NAME GitHub variable."
  value       = azurerm_container_registry.main.name
}

output "acr_login_server" {
  description = "Registry login server; images are <acr_login_server>/clauseflow-review:<tag>."
  value       = azurerm_container_registry.main.login_server
}

output "app_identity_client_id" {
  description = "Client ID of the app's managed identity (AZURE_CLIENT_ID inside the container)."
  value       = azurerm_user_assigned_identity.app.client_id
}

output "key_vault_name" {
  description = "Key Vault holding the app's secrets."
  value       = azurerm_key_vault.main.name
}

output "storage_account_name" {
  description = "Storage account holding uploaded contracts."
  value       = azurerm_storage_account.main.name
}

output "postgres_server_fqdn" {
  description = "PostgreSQL host name (for Power BI or psql after adding your IP to allowed_client_ips)."
  value       = azurerm_postgresql_flexible_server.main.fqdn
}

output "postgres_admin_login" {
  description = "PostgreSQL administrator user name."
  value       = var.postgres_admin_login
}

output "postgres_admin_password" {
  description = "PostgreSQL administrator password. Read with: terraform output -raw postgres_admin_password"
  value       = random_password.postgres.result
  sensitive   = true
}

output "database_url" {
  description = "Full DATABASE_URL the app uses."
  value       = local.database_url
  sensitive   = true
}

output "tenant_id" {
  description = "Entra ID tenant of the subscription."
  value       = data.azurerm_client_config.current.tenant_id
}

output "subscription_id" {
  description = "Subscription the resources were created in."
  value       = data.azurerm_client_config.current.subscription_id
}

output "entra_api_client_id" {
  description = "Client ID of the API app registration (ENTRA_API_CLIENT_ID), when enable_entra_auth is true."
  value       = try(azuread_application.api[0].client_id, null)
}

output "entra_spa_client_id" {
  description = "Client ID of the web app registration (ENTRA_SPA_CLIENT_ID), when enable_entra_auth is true."
  value       = try(azuread_application.spa[0].client_id, null)
}

output "entra_api_scope" {
  description = "Scope the web app requests (ENTRA_API_SCOPE), when enable_entra_auth is true."
  value       = var.enable_entra_auth ? local.entra_api_scope : null
}

output "github_deployer_client_id" {
  description = "Client ID GitHub Actions signs in with (AZURE_CLIENT_ID secret), when enable_github_oidc is true."
  value       = try(azuread_application.github[0].client_id, null)
}

output "github_actions_settings" {
  description = "Secrets and variables to set in the GitHub repository, when enable_github_oidc is true."
  value       = local.github_actions_settings
}
