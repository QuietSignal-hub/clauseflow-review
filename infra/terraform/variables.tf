# ---------- Subscription and naming ----------

variable "subscription_id" {
  description = "Azure subscription ID. Leave null to use the ARM_SUBSCRIPTION_ID environment variable."
  type        = string
  default     = null
}

variable "location" {
  description = "Azure region for the resources."
  type        = string
  default     = "eastus"
}

variable "postgres_location" {
  description = "Region for PostgreSQL when it must differ from location (some student subscriptions restrict PostgreSQL in some regions). Empty uses location."
  type        = string
  default     = ""
}

variable "name_prefix" {
  description = "Short lowercase prefix used in every resource name."
  type        = string
  default     = "clauseflow"

  validation {
    condition     = can(regex("^[a-z][a-z0-9]*(-[a-z0-9]+)*$", var.name_prefix)) && length(var.name_prefix) <= 12
    error_message = "name_prefix must be at most 12 characters: lowercase letters, digits and single hyphens, starting with a letter."
  }
}

variable "environment" {
  description = "Environment name, for example demo, dev or prod."
  type        = string
  default     = "demo"

  validation {
    condition     = can(regex("^[a-z0-9]{1,8}$", var.environment))
    error_message = "environment must be 1-8 lowercase letters or digits."
  }
}

variable "tags" {
  description = "Extra tags added to every resource."
  type        = map(string)
  default     = {}
}

# ---------- Container App ----------

variable "container_image" {
  description = "Image for the first deployment only. CI then deploys images from ACR, and Terraform ignores image changes."
  type        = string
  default     = "mcr.microsoft.com/k8se/quickstart:latest"
}

variable "container_cpu" {
  description = "vCPU per replica. Valid Container Apps sizes: 0.25-2 in steps of 0.25."
  type        = number
  default     = 0.5

  validation {
    condition     = contains([0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2], var.container_cpu)
    error_message = "container_cpu must be one of 0.25, 0.5, 0.75, 1, 1.25, 1.5, 1.75, 2."
  }
}

variable "container_memory" {
  description = "Memory per replica. Must be twice the CPU, for example 0.5 vCPU with 1Gi."
  type        = string
  default     = "1Gi"
}

variable "log_retention_days" {
  description = "Log Analytics retention. 30 days is included in the price."
  type        = number
  default     = 30

  validation {
    condition     = var.log_retention_days >= 30 && var.log_retention_days <= 730
    error_message = "log_retention_days must be between 30 and 730."
  }
}

# ---------- Review engine ----------

variable "llm_provider" {
  description = "Review engine: baseline (rules, no AI cost), bedrock (Claude on Amazon Bedrock), foundry (Claude on Microsoft Foundry), azure_openai, or fake (tests only)."
  type        = string
  default     = "baseline"

  validation {
    condition     = contains(["baseline", "fake", "bedrock", "foundry", "azure_openai"], var.llm_provider)
    error_message = "llm_provider must be one of: baseline, fake, bedrock, foundry, azure_openai."
  }
}

variable "llm_effort" {
  description = "Claude effort level for the AI steps."
  type        = string
  default     = "medium"

  validation {
    condition     = contains(["low", "medium", "high", "xhigh", "max"], var.llm_effort)
    error_message = "llm_effort must be one of: low, medium, high, xhigh, max."
  }
}

variable "aws_region" {
  description = "AWS region where Bedrock model access is enabled (llm_provider = bedrock)."
  type        = string
  default     = "us-east-1"
}

variable "bedrock_model_id" {
  description = "Bedrock model ID (llm_provider = bedrock). Empty uses the app default."
  type        = string
  default     = "anthropic.claude-opus-5-5"
}

variable "bedrock_fallback_model_id" {
  description = "Model retried when the main model declines a request. Empty uses the app default."
  type        = string
  default     = ""
}

variable "aws_access_key_id" {
  description = "AWS access key for Bedrock calls from Azure. Use an IAM user limited to Bedrock invoke permissions. Stored in Key Vault."
  type        = string
  default     = ""
  sensitive   = true
}

variable "aws_secret_access_key" {
  description = "AWS secret key paired with aws_access_key_id. Stored in Key Vault."
  type        = string
  default     = ""
  sensitive   = true
}

variable "foundry_resource" {
  description = "Microsoft Foundry resource name (llm_provider = foundry)."
  type        = string
  default     = ""
}

variable "foundry_model_id" {
  description = "Claude model deployment name in Foundry. Empty uses the app default."
  type        = string
  default     = ""
}

variable "foundry_fallback_model_id" {
  description = "Foundry model retried when the main model declines a request. Empty uses the app default."
  type        = string
  default     = ""
}

variable "foundry_api_key" {
  description = "Microsoft Foundry API key. Stored in Key Vault."
  type        = string
  default     = ""
  sensitive   = true
}

# ---------- Optional Azure AI services ----------

variable "enable_azure_openai" {
  description = "Create an Azure OpenAI account and model deployment. Your subscription must be approved for Azure OpenAI first."
  type        = bool
  default     = false
}

variable "azure_openai_location" {
  description = "Region for Azure OpenAI when the model isn't offered in location. Empty uses location."
  type        = string
  default     = ""
}

variable "azure_openai_deployment_name" {
  description = "Name of the Azure OpenAI model deployment the app calls."
  type        = string
  default     = "clauseflow-chat"
}

variable "azure_openai_model_name" {
  description = "Azure OpenAI model to deploy. Check which models your region offers in the Azure AI Foundry portal."
  type        = string
  default     = "gpt-4.1-mini"
}

variable "azure_openai_model_version" {
  description = "Model version. Empty lets Azure pick the current default version."
  type        = string
  default     = ""
}

variable "azure_openai_sku" {
  description = "Deployment type, for example GlobalStandard or Standard."
  type        = string
  default     = "GlobalStandard"
}

variable "azure_openai_capacity" {
  description = "Deployment capacity in thousands of tokens per minute."
  type        = number
  default     = 10
}

variable "azure_openai_api_version" {
  description = "Azure OpenAI REST API version the app uses."
  type        = string
  default     = "2024-10-21"
}

variable "enable_document_intelligence" {
  description = "Create Azure AI Document Intelligence for OCR of scanned PDFs."
  type        = bool
  default     = false
}

variable "document_intelligence_sku" {
  description = "F0 is free (one per subscription, 500 pages a month). Use S0 if you already have an F0 account."
  type        = string
  default     = "F0"
}

# ---------- Data ----------

variable "postgres_admin_login" {
  description = "PostgreSQL administrator user name."
  type        = string
  default     = "clauseflowadmin"
}

variable "postgres_sku_name" {
  description = "PostgreSQL Flexible Server size. B_Standard_B1ms is the cheapest burstable tier."
  type        = string
  default     = "B_Standard_B1ms"
}

variable "postgres_version" {
  description = "PostgreSQL major version."
  type        = string
  default     = "16"
}

variable "postgres_storage_mb" {
  description = "PostgreSQL storage in MB (32768 = 32 GB, the smallest size)."
  type        = number
  default     = 32768
}

variable "allowed_client_ips" {
  description = "Public IPv4 addresses allowed to reach PostgreSQL directly, for example to connect Power BI Desktop from home."
  type        = list(string)
  default     = []

  validation {
    condition     = alltrue([for ip in var.allowed_client_ips : can(cidrhost("${ip}/32", 0))])
    error_message = "Each entry in allowed_client_ips must be a single IPv4 address such as 203.0.113.10."
  }
}

variable "storage_container_name" {
  description = "Blob container for uploaded contract files."
  type        = string
  default     = "contracts"
}

# ---------- Sign-in (Microsoft Entra ID) ----------

variable "enable_entra_auth" {
  description = "Create Entra ID app registrations and switch the app to AUTH_MODE=entra. Needs permission to register apps in your tenant."
  type        = bool
  default     = false
}

variable "extra_spa_redirect_uris" {
  description = "Extra sign-in redirect URIs for the web app, for local development."
  type        = list(string)
  default     = ["http://localhost:5173", "http://localhost:8000"]
}

variable "entra_role_assignments" {
  description = "App role assignments: role name => list of user or group object IDs, for example { Reviewer = [\"<object-id>\"] }."
  type        = map(list(string))
  default     = {}

  validation {
    condition     = alltrue([for role in keys(var.entra_role_assignments) : contains(["Requester", "Reviewer", "Counsel", "Admin"], role)])
    error_message = "entra_role_assignments keys must be Requester, Reviewer, Counsel or Admin."
  }
}

variable "entra_grant_admin_consent" {
  description = "Grant tenant-wide consent for the web app to call the API (needs an admin role in the tenant)."
  type        = bool
  default     = false
}

# ---------- CI/CD ----------

variable "enable_github_oidc" {
  description = "Create an Entra ID identity that GitHub Actions uses to deploy, with no stored passwords."
  type        = bool
  default     = false
}

variable "github_repository" {
  description = "GitHub repository allowed to deploy, as owner/name. Required when enable_github_oidc is true."
  type        = string
  default     = ""

  validation {
    condition     = var.github_repository == "" || can(regex("^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", var.github_repository))
    error_message = "github_repository must look like owner/repo."
  }
}

# ---------- Cost control ----------

variable "enable_budget" {
  description = "Create a monthly budget with email alerts on the resource group. Set false if your subscription offer does not support budgets."
  type        = bool
  default     = true
}

variable "budget_amount" {
  description = "Monthly budget for the resource group, in your billing currency (USD for most student accounts)."
  type        = number
  default     = 30

  validation {
    condition     = var.budget_amount > 0
    error_message = "budget_amount must be greater than 0."
  }
}

variable "budget_alert_email" {
  description = "Email for budget alerts (80% actual, 100% forecast). Subscription owners are alerted as well."
  type        = string
  default     = ""
}
