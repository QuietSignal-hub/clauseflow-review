resource "azurerm_container_app_environment" "main" {
  name                       = "cae-${local.name}"
  location                   = azurerm_resource_group.main.location
  resource_group_name        = azurerm_resource_group.main.name
  log_analytics_workspace_id = azurerm_log_analytics_workspace.main.id
  tags                       = local.tags
}

locals {
  # Key Vault secrets the app reads: Container Apps secret name => environment variable and vault secret ID.
  optional_app_secrets = {
    "azure-openai-api-key" = {
      enabled = var.enable_azure_openai
      env     = "AZURE_OPENAI_API_KEY"
      id      = try(azurerm_key_vault_secret.azure_openai_key[0].versionless_id, "")
    }
    "docintel-key" = {
      enabled = var.enable_document_intelligence
      env     = "AZURE_DOCINTEL_KEY"
      id      = try(azurerm_key_vault_secret.docintel_key[0].versionless_id, "")
    }
    "aws-access-key-id" = {
      enabled = local.has_aws_keys
      env     = "AWS_ACCESS_KEY_ID"
      id      = try(azurerm_key_vault_secret.aws_access_key_id[0].versionless_id, "")
    }
    "aws-secret-access-key" = {
      enabled = local.has_aws_keys
      env     = "AWS_SECRET_ACCESS_KEY"
      id      = try(azurerm_key_vault_secret.aws_secret_access_key[0].versionless_id, "")
    }
    "foundry-api-key" = {
      enabled = local.has_foundry_key
      env     = "FOUNDRY_API_KEY"
      id      = try(azurerm_key_vault_secret.foundry_api_key[0].versionless_id, "")
    }
  }

  app_secrets = merge(
    {
      "database-url" = {
        env = "DATABASE_URL"
        id  = azurerm_key_vault_secret.database_url.versionless_id
      }
    },
    { for name, secret in local.optional_app_secrets : name => { env = secret.env, id = secret.id } if secret.enabled },
  )

  # Plain (non-secret) settings. Names match backend/app/config.py.
  base_env = {
    APP_ENV                   = "prod"
    AUTO_MIGRATE              = "true"
    PORT                      = "8000"
    AUTH_MODE                 = var.enable_entra_auth ? "entra" : "demo"
    STORAGE_BACKEND           = "azure_blob"
    AZURE_STORAGE_ACCOUNT_URL = azurerm_storage_account.main.primary_blob_endpoint
    AZURE_STORAGE_CONTAINER   = azurerm_storage_container.contracts.name
    AZURE_CLIENT_ID           = azurerm_user_assigned_identity.app.client_id
    LLM_PROVIDER              = var.llm_provider
    LLM_EFFORT                = var.llm_effort
  }

  # Optional settings are left out entirely when unused, so the app's own defaults apply.
  optional_env = {
    AWS_REGION                = { enabled = var.aws_region != "", value = var.aws_region }
    BEDROCK_MODEL_ID          = { enabled = var.bedrock_model_id != "", value = var.bedrock_model_id }
    BEDROCK_FALLBACK_MODEL_ID = { enabled = var.bedrock_fallback_model_id != "", value = var.bedrock_fallback_model_id }
    FOUNDRY_RESOURCE          = { enabled = var.foundry_resource != "", value = var.foundry_resource }
    FOUNDRY_MODEL_ID          = { enabled = var.foundry_model_id != "", value = var.foundry_model_id }
    FOUNDRY_FALLBACK_MODEL_ID = { enabled = var.foundry_fallback_model_id != "", value = var.foundry_fallback_model_id }
    AZURE_OPENAI_ENDPOINT     = { enabled = var.enable_azure_openai, value = try(azurerm_cognitive_account.openai[0].endpoint, "") }
    AZURE_OPENAI_DEPLOYMENT   = { enabled = var.enable_azure_openai, value = try(azurerm_cognitive_deployment.chat[0].name, "") }
    AZURE_OPENAI_API_VERSION  = { enabled = var.enable_azure_openai, value = var.azure_openai_api_version }
    AZURE_DOCINTEL_ENDPOINT   = { enabled = var.enable_document_intelligence, value = try(azurerm_cognitive_account.docintel[0].endpoint, "") }
    ENTRA_TENANT_ID           = { enabled = var.enable_entra_auth, value = data.azurerm_client_config.current.tenant_id }
    ENTRA_API_CLIENT_ID       = { enabled = var.enable_entra_auth, value = try(azuread_application.api[0].client_id, "") }
    ENTRA_SPA_CLIENT_ID       = { enabled = var.enable_entra_auth, value = try(azuread_application.spa[0].client_id, "") }
    ENTRA_API_SCOPE           = { enabled = var.enable_entra_auth, value = local.entra_api_scope }
  }

  app_env = merge(
    local.base_env,
    { for name, setting in local.optional_env : name => setting.value if setting.enabled },
  )
}

resource "azurerm_container_app" "main" {
  name                         = "ca-${local.name}"
  container_app_environment_id = azurerm_container_app_environment.main.id
  resource_group_name          = azurerm_resource_group.main.name
  revision_mode                = "Single"
  tags                         = local.tags

  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.app.id]
  }

  registry {
    server   = azurerm_container_registry.main.login_server
    identity = azurerm_user_assigned_identity.app.id
  }

  dynamic "secret" {
    for_each = local.app_secrets

    content {
      name                = secret.key
      key_vault_secret_id = secret.value.id
      identity            = azurerm_user_assigned_identity.app.id
    }
  }

  ingress {
    external_enabled = true
    target_port      = 8000

    traffic_weight {
      latest_revision = true
      percentage      = 100
    }
  }

  template {
    # Scale to zero when idle (cost), and never above one replica: the app applies
    # database migrations on startup, which must not run twice at the same time.
    min_replicas = 0
    max_replicas = 1

    container {
      name   = "clauseflow"
      image  = var.container_image
      cpu    = var.container_cpu
      memory = var.container_memory

      dynamic "env" {
        for_each = local.app_secrets
        iterator = secret_env

        content {
          name        = secret_env.value.env
          secret_name = secret_env.key
        }
      }

      dynamic "env" {
        for_each = local.app_env
        iterator = plain_env

        content {
          name  = plain_env.key
          value = plain_env.value
        }
      }

      # Startup allows about 50 seconds for a cold start plus migrations.
      startup_probe {
        transport               = "HTTP"
        port                    = 8000
        path                    = "/api/health"
        interval_seconds        = 5
        timeout                 = 3
        failure_count_threshold = 10
      }

      readiness_probe {
        transport               = "HTTP"
        port                    = 8000
        path                    = "/api/health"
        interval_seconds        = 10
        timeout                 = 3
        failure_count_threshold = 3
      }

      liveness_probe {
        transport               = "HTTP"
        port                    = 8000
        path                    = "/api/health"
        interval_seconds        = 30
        timeout                 = 5
        failure_count_threshold = 3
      }
    }
  }

  lifecycle {
    # CI deploys new images with `az containerapp update`; don't roll them back on the next apply.
    ignore_changes = [template[0].container[0].image]

    precondition {
      condition     = var.llm_provider != "azure_openai" || var.enable_azure_openai
      error_message = "llm_provider = \"azure_openai\" needs enable_azure_openai = true."
    }

    precondition {
      condition     = var.llm_provider != "bedrock" || local.has_aws_keys
      error_message = "llm_provider = \"bedrock\" needs aws_access_key_id and aws_secret_access_key (Azure has no AWS identity to fall back on)."
    }

    precondition {
      condition     = var.llm_provider != "foundry" || (var.foundry_resource != "" && local.has_foundry_key)
      error_message = "llm_provider = \"foundry\" needs foundry_resource and foundry_api_key."
    }
  }

  depends_on = [
    time_sleep.rbac_propagation,
    azurerm_postgresql_flexible_server_database.app,
    azurerm_postgresql_flexible_server_firewall_rule.azure_services,
  ]
}
