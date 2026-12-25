# Optional Microsoft Entra ID sign-in (enable_entra_auth = true).
#
#   API app  - exposes the scope access_as_user and the app roles the backend checks.
#              Access tokens are v2, so their audience is the API app's client ID (ENTRA_API_CLIENT_ID).
#   Web app  - the React single-page app; users sign in with MSAL and request the API scope.
#
# Assign users to roles with entra_role_assignments, or in the portal under
# Enterprise applications > <name>-api > Users and groups.

locals {
  entra_app_roles = {
    Requester = "Uploads supplier contracts for review."
    Reviewer  = "Reviews AI findings on standard-risk contracts."
    Counsel   = "Decides high-risk contracts and owns the clause playbook."
    Admin     = "Administers the platform and publishes playbook versions."
  }

  entra_api_scope = try("api://${azuread_application.api[0].client_id}/access_as_user", "")

  entra_role_pairs = flatten([
    for role, principals in var.entra_role_assignments : [
      for principal in principals : {
        key       = "${role}:${principal}"
        role      = role
        principal = principal
      }
    ]
  ])

  # Register each redirect URI with and without a trailing slash; Entra matches them exactly.
  spa_redirect_bases = concat(
    ["https://${azurerm_container_app.main.ingress[0].fqdn}"],
    var.extra_spa_redirect_uris,
  )
  spa_redirect_uris = distinct(flatten([
    for uri in local.spa_redirect_bases : [trimsuffix(uri, "/"), "${trimsuffix(uri, "/")}/"]
  ]))
}

resource "random_uuid" "entra_scope" {
  count = var.enable_entra_auth ? 1 : 0
}

resource "random_uuid" "entra_role" {
  for_each = { for role, description in local.entra_app_roles : role => description if var.enable_entra_auth }
}

resource "azuread_application" "api" {
  count            = var.enable_entra_auth ? 1 : 0
  display_name     = "${local.name}-api"
  sign_in_audience = "AzureADMyOrg"
  owners           = [data.azurerm_client_config.current.object_id]

  api {
    requested_access_token_version = 2

    oauth2_permission_scope {
      id                         = random_uuid.entra_scope[0].result
      value                      = "access_as_user"
      type                       = "User"
      enabled                    = true
      admin_consent_display_name = "Access ClauseFlow Review"
      admin_consent_description  = "Allows the ClauseFlow Review web app to call its API on behalf of the signed-in user."
      user_consent_display_name  = "Access ClauseFlow Review"
      user_consent_description   = "Allows ClauseFlow Review to call its API on your behalf."
    }
  }

  dynamic "app_role" {
    for_each = local.entra_app_roles

    content {
      id                   = random_uuid.entra_role[app_role.key].result
      value                = app_role.key
      display_name         = app_role.key
      description          = app_role.value
      allowed_member_types = ["User"]
      enabled              = true
    }
  }

  lifecycle {
    # The identifier URI is managed by azuread_application_identifier_uri.api (it needs the client ID).
    ignore_changes = [identifier_uris]
  }
}

resource "azuread_application_identifier_uri" "api" {
  count          = var.enable_entra_auth ? 1 : 0
  application_id = azuread_application.api[0].id
  identifier_uri = "api://${azuread_application.api[0].client_id}"
}

resource "azuread_service_principal" "api" {
  count                        = var.enable_entra_auth ? 1 : 0
  client_id                    = azuread_application.api[0].client_id
  app_role_assignment_required = false
  owners                       = [data.azurerm_client_config.current.object_id]
}

resource "azuread_application" "spa" {
  count            = var.enable_entra_auth ? 1 : 0
  display_name     = "${local.name}-web"
  sign_in_audience = "AzureADMyOrg"
  owners           = [data.azurerm_client_config.current.object_id]

  required_resource_access {
    resource_app_id = azuread_application.api[0].client_id

    resource_access {
      id   = random_uuid.entra_scope[0].result
      type = "Scope"
    }
  }

  lifecycle {
    # Redirect URIs are managed by azuread_application_redirect_uris.spa, because they
    # depend on the Container App URL, which depends on this app's client ID.
    ignore_changes = [single_page_application]
  }
}

resource "azuread_application_redirect_uris" "spa" {
  count          = var.enable_entra_auth ? 1 : 0
  application_id = azuread_application.spa[0].id
  type           = "SPA"
  redirect_uris  = local.spa_redirect_uris
}

resource "azuread_service_principal" "spa" {
  count     = var.enable_entra_auth ? 1 : 0
  client_id = azuread_application.spa[0].client_id
  owners    = [data.azurerm_client_config.current.object_id]
}

resource "azuread_app_role_assignment" "users" {
  for_each            = { for pair in local.entra_role_pairs : pair.key => pair if var.enable_entra_auth }
  app_role_id         = azuread_service_principal.api[0].app_role_ids[each.value.role]
  principal_object_id = each.value.principal
  resource_object_id  = azuread_service_principal.api[0].object_id
}

# Optional tenant-wide consent so users aren't asked to consent on first sign-in.
resource "azuread_service_principal_delegated_permission_grant" "spa_to_api" {
  count                                = var.enable_entra_auth && var.entra_grant_admin_consent ? 1 : 0
  service_principal_object_id          = azuread_service_principal.spa[0].object_id
  resource_service_principal_object_id = azuread_service_principal.api[0].object_id
  claim_values                         = ["access_as_user"]
}
