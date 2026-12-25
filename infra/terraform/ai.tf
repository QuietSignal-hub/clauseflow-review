# Optional: OCR for scanned PDFs. The app uses it when AZURE_DOCINTEL_ENDPOINT and the key are set.
resource "azurerm_cognitive_account" "docintel" {
  count                 = var.enable_document_intelligence ? 1 : 0
  name                  = "di-${local.name}-${local.suffix}"
  location              = azurerm_resource_group.main.location
  resource_group_name   = azurerm_resource_group.main.name
  kind                  = "FormRecognizer"
  sku_name              = var.document_intelligence_sku
  custom_subdomain_name = "di-${local.name}-${local.suffix}"
  tags                  = local.tags
}

# Optional: Azure OpenAI as the review engine (llm_provider = "azure_openai").
# Your subscription must be approved for Azure OpenAI before this can be created.
resource "azurerm_cognitive_account" "openai" {
  count                 = var.enable_azure_openai ? 1 : 0
  name                  = "oai-${local.name}-${local.suffix}"
  location              = local.azure_openai_location
  resource_group_name   = azurerm_resource_group.main.name
  kind                  = "OpenAI"
  sku_name              = "S0"
  custom_subdomain_name = "oai-${local.name}-${local.suffix}"
  tags                  = local.tags
}

resource "azurerm_cognitive_deployment" "chat" {
  count                = var.enable_azure_openai ? 1 : 0
  name                 = var.azure_openai_deployment_name
  cognitive_account_id = azurerm_cognitive_account.openai[0].id

  model {
    format  = "OpenAI"
    name    = var.azure_openai_model_name
    version = var.azure_openai_model_version == "" ? null : var.azure_openai_model_version
  }

  sku {
    name     = var.azure_openai_sku
    capacity = var.azure_openai_capacity
  }
}
