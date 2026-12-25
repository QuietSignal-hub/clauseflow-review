# ClauseFlow Review on Azure (Terraform)

This folder creates everything ClauseFlow Review needs on Azure, in one resource group:

| Resource | Purpose |
|---|---|
| Container Apps environment + Container App | Runs the app (API + web UI). Scales to zero when idle. |
| Container Registry (Basic) | Stores the app image. |
| User-assigned managed identity | The app's identity: pulls images, reads/writes blobs, reads Key Vault secrets. No passwords in config. |
| Storage account + private `contracts` container | Uploaded contract files (versioning and 7-day soft delete on). |
| PostgreSQL Flexible Server (B1ms, v16) | Contracts, reviews, decisions, audit log, playbook versions. |
| Key Vault (RBAC) | `database-url` and any AI keys. The Container App references them; values never appear in its settings. |
| Log Analytics workspace | Container logs. |
| Budget | Email alerts at 80% of the monthly budget (actual) and 100% (forecast). |
| Optional: Document Intelligence | OCR for scanned PDFs (`enable_document_intelligence`). |
| Optional: Azure OpenAI | Alternative review engine (`enable_azure_openai`). |
| Optional: Entra ID app registrations | Real sign-in with app roles (`enable_entra_auth`). |
| Optional: GitHub OIDC deployer | Lets GitHub Actions deploy without stored passwords (`enable_github_oidc`). |

The app runs the **rules baseline** by default (`llm_provider = "baseline"`): no AI calls and no AI cost.
Switch to Claude on Bedrock, Claude on Microsoft Foundry, or Azure OpenAI when you're ready (see below).

---

## 1. Prerequisites

- An Azure subscription where you are **Owner** (Azure for Students works). Owner is needed because
  Terraform creates role assignments.
- Azure CLI and Terraform 1.6 or later. On macOS:

```bash
brew install azure-cli
```

```bash
brew tap hashicorp/tap && brew install hashicorp/tap/terraform
```

Docker is **not** required: images are built in the cloud (ACR Tasks) or by GitHub Actions.

## 2. Sign in and pick the subscription

```bash
az login
```

```bash
az account set --subscription "<subscription name or ID>"
```

azurerm 4.x needs the subscription ID explicitly. Either export it, or set `subscription_id` in `terraform.tfvars`:

```bash
export ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)
```

New subscriptions sometimes need the resource providers registered once (safe to re-run):

```bash
for ns in Microsoft.App Microsoft.OperationalInsights Microsoft.ContainerRegistry Microsoft.DBforPostgreSQL Microsoft.KeyVault Microsoft.Storage Microsoft.ManagedIdentity Microsoft.CognitiveServices Microsoft.Consumption; do az provider register --namespace "$ns"; done
```

## 3. Configure and create the infrastructure

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars` (at least `budget_alert_email`), then:

```bash
terraform init
```

```bash
terraform plan -out tfplan
```

```bash
terraform apply tfplan
```

The first apply takes about 10–15 minutes; PostgreSQL is the slow part. The Container App starts with a
public placeholder image, so the URL won't serve ClauseFlow until step 4.

## 4. Build and deploy the app image

From the **repository root** (the build context is the whole repo; `.dockerignore` keeps it small):

```bash
ACR=$(terraform -chdir=infra/terraform output -raw acr_name)
az acr build --registry "$ACR" --image clauseflow-review:v1 .
```

```bash
az containerapp update \
  --name "$(terraform -chdir=infra/terraform output -raw container_app_name)" \
  --resource-group "$(terraform -chdir=infra/terraform output -raw resource_group_name)" \
  --image "$(terraform -chdir=infra/terraform output -raw acr_login_server)/clauseflow-review:v1"
```

Open the app (the first request after idle takes 10–30 seconds while a replica starts):

```bash
open "$(terraform -chdir=infra/terraform output -raw app_url)"
```

> **If `az acr build` fails with `TasksOperationsNotAllowed`:** some free-credit subscriptions block ACR Tasks.
> Use the GitHub Actions workflow instead (step 5) with the repository variable `IMAGE_BUILDER=docker`,
> which builds the image on the GitHub runner and pushes it to your registry.

From now on, Terraform ignores the image: CI deploys new images, and `terraform apply` won't roll them back.

## 5. Continuous deployment from GitHub (optional, recommended)

1. In `terraform.tfvars` set `enable_github_oidc = true` and `github_repository = "<owner>/<repo>"`, then
   `terraform apply`. This creates an Entra ID app that trusts GitHub's OIDC tokens for pushes to `main` only.
2. Store the values in GitHub. `terraform output github_actions_settings` prints them; with the GitHub CLI
   (run inside your clone, or add `--repo <owner>/<repo>`):

```bash
cd infra/terraform
gh secret set AZURE_CLIENT_ID --body "$(terraform output -raw github_deployer_client_id)"
gh secret set AZURE_TENANT_ID --body "$(terraform output -raw tenant_id)"
gh secret set AZURE_SUBSCRIPTION_ID --body "$(terraform output -raw subscription_id)"
gh variable set ACR_NAME --body "$(terraform output -raw acr_name)"
gh variable set RESOURCE_GROUP --body "$(terraform output -raw resource_group_name)"
gh variable set CONTAINER_APP_NAME --body "$(terraform output -raw container_app_name)"
```

3. Optional: `gh variable set IMAGE_BUILDER --body docker` to build on the GitHub runner instead of ACR Tasks.

Every push to `main` then runs `.github/workflows/deploy.yml`: tests (the CI workflow), image build tagged
with the commit SHA, `az containerapp update`, and a smoke test of `/api/health`. You can also run it by hand
from the Actions tab (**Deploy to Azure → Run workflow**).

## 6. Switching the review engine

Set `llm_provider` in `terraform.tfvars` and run `terraform apply`. Secrets go to Key Vault, never into
plain settings.

| `llm_provider` | Also set | Notes |
|---|---|---|
| `baseline` (default) | nothing | Rules engine. No AI, no cost. |
| `bedrock` | `aws_access_key_id`, `aws_secret_access_key`, optionally `aws_region`, `bedrock_model_id` | Claude on Amazon Bedrock. Enable model access in the Bedrock console first. Use an IAM user that can only invoke Bedrock models. |
| `foundry` | `foundry_resource`, `foundry_api_key`, optionally `foundry_model_id` | Claude on Microsoft Foundry (billed through Azure Marketplace; student credits may not cover it). |
| `azure_openai` | `enable_azure_openai = true`, optionally `azure_openai_model_name` | Requires approved Azure OpenAI access. Pick a model your region offers. |

Terraform refuses to apply an engine whose required settings are missing (preconditions in `containerapp.tf`).
`llm_effort` (low … max) sets how hard Claude thinks; `medium` is the default.

## 7. Real sign-in with Microsoft Entra ID (optional)

The app uses **demo users** (`AUTH_MODE=demo`) by default. To use Entra ID:

1. Set `enable_entra_auth = true` and assign roles, for example
   `entra_role_assignments = { Reviewer = ["<user object ID>"], Counsel = ["<user object ID>"] }`
   (find object IDs with `az ad user show --id you@yourtenant.com --query id -o tsv`).
2. `terraform apply`. This creates an API app (scope `access_as_user`, roles Requester/Reviewer/Counsel/Admin)
   and a web app with redirect URIs for the Container App URL and `localhost`, then sets
   `AUTH_MODE=entra`, `ENTRA_TENANT_ID`, `ENTRA_API_CLIENT_ID`, `ENTRA_SPA_CLIENT_ID` and `ENTRA_API_SCOPE`.
3. If users see a consent prompt they can't accept, an admin can set `entra_grant_admin_consent = true`.

University tenants often don't let students register applications. If `terraform apply` fails with
`Authorization_RequestDenied`, keep `enable_entra_auth = false`; demo sign-in still works.

## 8. Costs

Approximate list prices for a lightly used demo in East US. Check the
[Azure pricing calculator](https://azure.microsoft.com/pricing/calculator/) and Cost Management for real numbers.

| Resource | Rough monthly cost |
|---|---|
| Container Apps (consumption, scale to zero) | Usually $0: a monthly free grant of vCPU-seconds, GiB-seconds and requests covers a demo |
| Container Registry Basic | About $5 |
| PostgreSQL Flexible Server B1ms + 32 GB | About $15–20; free accounts and Azure for Students may get B1ms hours free for 12 months |
| Key Vault, Storage, Log Analytics | Cents at demo volume |
| Document Intelligence F0 | Free (500 pages a month) |
| Azure OpenAI / Bedrock / Foundry | Per token, only when that engine is selected |

Ways to spend less:

- Stop the database when you're not demoing (billing for compute stops; Azure restarts it automatically after 7 days):

```bash
az postgres flexible-server stop --resource-group "$(terraform output -raw resource_group_name)" --name "$(terraform output -raw postgres_server_fqdn | cut -d. -f1)"
```

- Keep `llm_provider = "baseline"` except when you need AI results.
- The budget alert (`budget_amount`, default 30) emails you at 80% actual and 100% forecast spend.

## 9. Tear everything down

```bash
terraform destroy
```

Key Vault and Cognitive Services accounts are purged on destroy (see `providers.tf`), so the names can be
reused right away.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `403` / `Forbidden` on Key Vault secrets during the first apply | Role assignments were still propagating. Run `terraform apply` again. |
| PostgreSQL: `LocationIsOfferRestricted` or no capacity | Set `postgres_location` to another region (for example `eastus2`, `centralus`, `westus3`). |
| Budget creation fails on your subscription offer | Set `enable_budget = false`. |
| Document Intelligence: F0 already exists | Set `document_intelligence_sku = "S0"`, or delete the other F0 account. |
| `az acr build` → `TasksOperationsNotAllowed` | Deploy through GitHub Actions with `IMAGE_BUILDER=docker`. |
| App returns 502/504 or keeps restarting | `az containerapp logs show -n <app> -g <rg> --follow`. A stopped PostgreSQL server makes startup migrations fail. |
| Changed `container_image` but nothing happened | Intentional: Terraform ignores the image after creation. Use `az containerapp update --image ...` or CI. |

## Security notes

- Terraform state contains the database password. It stays local by default and is git-ignored; for a team,
  use the `azurerm` backend sketched in `versions.tf`.
- PostgreSQL allows connections from Azure services (`0.0.0.0` rule) plus any `allowed_client_ips`. Private
  networking (VNet integration) would remove that rule but adds cost; note it as a production hardening step.
- The app connects as the PostgreSQL administrator to keep the demo simple. In production, create a
  least-privilege database role for the app.
- Contract uploads use the managed identity (no storage keys in the app). Disabling shared-key access on the
  storage account is a further hardening step.
