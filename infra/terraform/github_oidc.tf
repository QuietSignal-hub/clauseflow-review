# Optional identity for GitHub Actions (enable_github_oidc = true).
# GitHub presents a short-lived OIDC token; Entra ID trusts it only for pushes to main of
# var.github_repository. No client secret is created or stored anywhere.
#
# Note: the trust is for the branch subject (repo:<owner>/<repo>:ref:refs/heads/main). If you add
# a GitHub "environment" to the deploy job, add a matching credential for that environment.

resource "azuread_application" "github" {
  count        = var.enable_github_oidc ? 1 : 0
  display_name = "${local.name}-github-deployer"
  owners       = [data.azurerm_client_config.current.object_id]
}

resource "azuread_service_principal" "github" {
  count     = var.enable_github_oidc ? 1 : 0
  client_id = azuread_application.github[0].client_id
  owners    = [data.azurerm_client_config.current.object_id]
}

resource "azuread_application_federated_identity_credential" "github_main" {
  count          = var.enable_github_oidc ? 1 : 0
  application_id = azuread_application.github[0].id
  display_name   = "github-main"
  description    = "GitHub Actions on the main branch of ${var.github_repository}"
  audiences      = ["api://AzureADTokenExchange"]
  issuer         = "https://token.actions.githubusercontent.com"
  subject        = "repo:${var.github_repository}:ref:refs/heads/main"

  lifecycle {
    precondition {
      condition     = var.github_repository != ""
      error_message = "Set github_repository (owner/repo) when enable_github_oidc = true."
    }
  }
}

# Contributor on the resource group covers `az acr build` (ACR Tasks) and `az containerapp update`.
resource "azurerm_role_assignment" "github_contributor" {
  count                = var.enable_github_oidc ? 1 : 0
  scope                = azurerm_resource_group.main.id
  role_definition_name = "Contributor"
  principal_id         = azuread_service_principal.github[0].object_id
  principal_type       = "ServicePrincipal"
}

# AcrPush covers `docker push` when images are built on the GitHub runner (IMAGE_BUILDER=docker).
resource "azurerm_role_assignment" "github_acr_push" {
  count                = var.enable_github_oidc ? 1 : 0
  scope                = azurerm_container_registry.main.id
  role_definition_name = "AcrPush"
  principal_id         = azuread_service_principal.github[0].object_id
  principal_type       = "ServicePrincipal"
}

locals {
  # Exactly what to store in the GitHub repository (Settings > Secrets and variables > Actions).
  github_actions_settings = var.enable_github_oidc ? {
    secrets = {
      AZURE_CLIENT_ID       = azuread_application.github[0].client_id
      AZURE_TENANT_ID       = data.azurerm_client_config.current.tenant_id
      AZURE_SUBSCRIPTION_ID = data.azurerm_client_config.current.subscription_id
    }
    variables = {
      ACR_NAME           = azurerm_container_registry.main.name
      RESOURCE_GROUP     = azurerm_resource_group.main.name
      CONTAINER_APP_NAME = azurerm_container_app.main.name
    }
  } : null
}
