provider "azurerm" {
  # Null falls back to the ARM_SUBSCRIPTION_ID environment variable (azurerm 4.x requires one of them).
  subscription_id = var.subscription_id

  features {
    key_vault {
      # A demo should disappear completely on `terraform destroy`.
      purge_soft_delete_on_destroy    = true
      recover_soft_deleted_key_vaults = true
    }

    resource_group {
      prevent_deletion_if_contains_resources = false
    }

    cognitive_account {
      purge_soft_delete_on_destroy = true
    }
  }
}

# Used only when enable_entra_auth or enable_github_oidc is true. Signs in with the Azure CLI.
provider "azuread" {}
