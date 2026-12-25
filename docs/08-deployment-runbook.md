# 08 — Deployment Runbook: ClauseFlow Review

> **Fictional client.** The environments below host synthetic and CUAD contracts only. Never upload confidential
> documents to a demo environment.

Related: repository `README.md` (quick start) · `infra/terraform/README.md` (Terraform specifics) ·
[Solution design](06-solution-design.md) · [Go-live checklist](10-go-live-checklist.md)

`.env.example` in the repository root and `backend/app/config.py` are the authoritative list of settings. If anything
here disagrees with them, they win.

## 1. Environments

| Environment | Purpose | How it runs | Database | Sign-in | Default engine |
|---|---|---|---|---|---|
| Local development | Build and test | `uvicorn` for the API; Vite dev server for the UI | SQLite file `data/clauseflow.db` | Demo personas | Rules baseline |
| Docker Compose | Production-like local stack | `docker compose up --build` | PostgreSQL 16 container | Demo personas | Rules baseline (switchable) |
| Azure demo | Public demo and final UAT regression | Azure Container Apps (scales to zero) | Azure Database for PostgreSQL Flexible Server | Demo personas or Microsoft Entra ID | As configured at launch |

## 2. Configuration reference

Settings come from environment variables or a `.env` file in the repository root (`.env` is git-ignored).

| Area | Variable | Default | Notes |
|---|---|---|---|
| App | `APP_ENV` | `dev` | `dev`, `prod` or `test` |
| Database | `DATABASE_URL` | `sqlite:///…/data/clauseflow.db` | PostgreSQL: `postgresql+psycopg://user:pass@host:5432/db` (add `?sslmode=require` in Azure) |
| Database | `AUTO_MIGRATE` | `true` | Applies Alembic migrations on startup |
| Storage | `STORAGE_BACKEND` | `local` | `local` or `azure_blob` |
| Storage | `LOCAL_STORAGE_DIR` | `data/uploads` | Folder for uploaded files |
| Storage | `AZURE_STORAGE_ACCOUNT_URL`, `AZURE_STORAGE_CONTAINER` | empty, `contracts` | Used with `azure_blob`; access through managed identity |
| Engine | `LLM_PROVIDER` | `baseline` | `baseline`, `bedrock`, `foundry`, `azure_openai`, `fake` (tests) |
| Engine | `LLM_EFFORT` | `medium` | Claude effort: `low`, `medium`, `high`, `xhigh`, `max` |
| Engine | `LLM_MAX_TOKENS` | `16000` | Upper bound per model reply |
| Engine | `LLM_CACHE_ENABLED` | `true` | Reuse identical model replies from the database |
| Engine | `REVIEW_WORKERS` | `4` | Clauses reviewed in parallel |
| Amazon Bedrock | `AWS_REGION` | `us-east-1` | Region where Claude model access is enabled |
| Amazon Bedrock | `BEDROCK_MODEL_ID` | `anthropic.claude-opus-5-5` | |
| Amazon Bedrock | `BEDROCK_FALLBACK_MODEL_ID` | `anthropic.claude-opus-4-8` | Used only if the main model declines a request; empty turns it off |
| Microsoft Foundry | `FOUNDRY_RESOURCE`, `FOUNDRY_API_KEY`, `FOUNDRY_MODEL_ID`, `FOUNDRY_FALLBACK_MODEL_ID` | empty, empty, `claude-opus-5-5`, `claude-opus-4-8` | Claude on Azure |
| Azure OpenAI | `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT`, `AZURE_OPENAI_API_VERSION` | empty, empty, empty, `2024-10-21` | Deployment name from the Azure portal |
| OCR | `AZURE_DOCINTEL_ENDPOINT`, `AZURE_DOCINTEL_KEY` | empty | Optional; enables scanned PDFs |
| Sign-in | `AUTH_MODE` | `demo` | `demo` (persona header) or `entra` |
| Sign-in | `ENTRA_TENANT_ID`, `ENTRA_API_CLIENT_ID`, `ENTRA_SPA_CLIENT_ID`, `ENTRA_API_SCOPE` | empty | Required for `entra` |
| Web | `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Vite dev server origins |
| Web | `FRONTEND_DIST` | `frontend/dist` | Built UI served at `/` |
| Business rules | `MAX_UPLOAD_MB`, `MAX_PAGES`, `LOW_CONFIDENCE_THRESHOLD` | `20`, `50`, `0.6` | FR-01 and FR-13 |
| Business rules | `PLAYBOOK_PATH`, `PROMPTS_DIR` | `playbook/playbook_v1.yaml`, `prompts/` | Playbook seed and prompt files |

AWS credentials are **never** set in `.env`. Use the AWS CLI login (`aws configure` or `aws configure sso`) or shell
environment variables. Azure secrets live in Key Vault in the cloud environment.

## 3. Local development

Check the repository `README.md` for the current quick start. The usual sequence is:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt   # runtime + test tools (the Docker image uses requirements.txt)
cp .env.example .env
.venv/bin/python scripts/seed_demo.py           # optional: load the three sample contracts
.venv/bin/uvicorn app.main:app --app-dir backend --reload
```

The API starts on `http://127.0.0.1:8000`, applies migrations, and seeds the demo personas and playbook v1.0 on first
start. Interactive API docs are at `/docs`.

Frontend, in a second terminal:

```bash
cd frontend && npm install && npm run dev
```

Open `http://localhost:5173` (the dev server forwards `/api` to port 8000). To serve the built UI from the API instead,
run `npm run build` and open `http://127.0.0.1:8000`.

Run the tests with `.venv/bin/pytest -q` (backend) and `npm test` in `frontend/`.

## 4. Docker Compose (production-like)

```bash
docker compose up --build
```

Open `http://localhost:8000`. The stack runs PostgreSQL 16 plus the app container, with the rules baseline by default.
Stop with `docker compose down`; add `-v` to also delete the database and uploads (permanent).

To use Claude on Amazon Bedrock in Compose, start it with `LLM_PROVIDER=bedrock` and give the container AWS
credentials, either through exported `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` (and `AWS_SESSION_TOKEN`) or by
enabling the read-only `~/.aws` mount described in `docker-compose.yml`.

## 5. Switching the review engine

| Goal | Set | Check |
|---|---|---|
| Offline demo, zero cost | `LLM_PROVIDER=baseline` | Header badge "Rules baseline (no AI)" |
| Claude on Amazon Bedrock | `LLM_PROVIDER=bedrock` plus Section 6 | Badge "Claude on Amazon Bedrock (anthropic.claude-opus-5-5)" |
| Claude on Microsoft Foundry | `LLM_PROVIDER=foundry`, `FOUNDRY_RESOURCE`, `FOUNDRY_API_KEY` | Badge "Claude on Microsoft Foundry (…)" |
| Azure OpenAI | `LLM_PROVIDER=azure_openai`, endpoint, key, deployment | Badge "Azure OpenAI (deployment)" |

Restart the app after changing settings. `GET /api/config` returns the active `engine_label`, and every review records
its engine and model, so earlier reviews stay explainable after a switch.

## 6. Enabling Amazon Bedrock (Claude)

1. **Check the account.** Sign in to the AWS console with the account that holds your student credits. Some classroom
   or sandbox account types restrict Amazon Bedrock or certain regions; confirm Bedrock is available before planning
   around it.
2. **Pick one region** where Anthropic Claude models are offered (for example `us-east-1` or `us-west-2`) and use it
   for everything (`AWS_REGION`).
3. **Enable model access.** In the Amazon Bedrock console, open the model catalog or model access page and make sure your
   account can use **Claude Opus 5.5** and, for the refusal fallback, **Claude Opus 4.8**. Anthropic models can ask for
   a one-time use-case description.
4. **Create credentials** for an IAM user or IAM Identity Center user that may invoke Bedrock models. For a personal
   sandbox the AWS managed policy `AmazonBedrockFullAccess` is simplest; scope it down to the two models for anything
   longer-lived.
5. **Log in from your machine.** Install the AWS CLI (`brew install awscli`), then run `aws configure` (access key) or
   `aws configure sso`. Do not put keys in `.env` or in code.
6. **Configure the app** in `.env`:

   ```bash
   LLM_PROVIDER=bedrock
   AWS_REGION=us-east-1
   BEDROCK_MODEL_ID=anthropic.claude-opus-5-5
   BEDROCK_FALLBACK_MODEL_ID=anthropic.claude-opus-4-8
   LLM_EFFORT=medium
   ```

7. **Test.** Restart, upload `samples/sample_supplier_msa.txt`, and confirm the review's model shows the Bedrock model.
8. **Guard the cost.** Create an AWS Budgets alert (for example $10 per month) and watch Bedrock in Cost Explorer.

| Error shown on a failed review | Likely cause | Fix |
|---|---|---|
| "Authentication failed … check your credentials" | No or expired AWS credentials | Re-run `aws configure` or `aws sso login`; check `AWS_PROFILE` |
| "Access denied to … is model access enabled for this account?" | Model access not granted, or IAM policy missing | Step 3 and step 4 |
| "Model '…' not found in this region or resource" | Wrong region or model ID | Use a region that offers the model; check `BEDROCK_MODEL_ID` |
| "Rate limited by the model provider after retries" | Quota reached | Lower `REVIEW_WORKERS`; retry later; request a quota increase |
| "The model declined the request … " | Refusal on both main and fallback model | Review the document content; report as a defect |

## 7. Azure deployment

Terraform files, variables and outputs are documented in `infra/terraform/README.md`. The overall flow:

| Step | Action | Verify |
|---|---|---|
| 1 | Install the Azure CLI and Terraform; `az login`; select the Azure for Students subscription | `az account show` |
| 2 | `terraform init`, `terraform plan`, `terraform apply` in `infra/terraform` | Outputs list the app URL, registry and resource names |
| 3 | Configure GitHub Actions for Azure with OIDC (federated credential; repository variables for subscription, tenant, client, registry, resource group and app names) | Workflow run can sign in |
| 4 | Push to `main` (or run the deploy workflow manually): the image is built in Azure Container Registry and the Container App is updated | New revision is active |
| 5 | Smoke test: `GET /api/health`, sign in, upload `samples/sample_supplier_msa.txt`, open the review | Review reaches `escalated` with findings |

Choose `AUTH_MODE` deliberately: `demo` only with synthetic data; `entra` needs app registrations and app-role
assignments. University tenants often block student app registrations; a personal Azure tenant avoids that.

## 8. Backup and restore

| Environment | Backup | Restore |
|---|---|---|
| Local | Copy `data/clauseflow.db` and `data/uploads/` while the app is stopped | Copy them back |
| Docker Compose | `docker compose exec db pg_dump -U clauseflow clauseflow > backup.sql` | `docker compose exec -T db psql -U clauseflow clauseflow < backup.sql` |
| Azure PostgreSQL | Automatic backups with point-in-time restore (retention set in Terraform) | `az postgres flexible-server restore --resource-group <rg> --name <new-server> --source-server <server> --restore-time "<UTC time>"`, then point `DATABASE_URL` at the new server |
| Azure Blob Storage | Enable soft delete for blobs | Undelete within the retention window |

**Demo data reset (permanent):** locally, stop the app and delete `data/clauseflow.db` and `data/uploads/`; on the next
start the app re-creates the schema and re-seeds the demo personas and playbook v1.0. In Compose, `docker compose down -v`.
Take a backup first if anything should be kept.

## 9. Monitoring

| What | Where |
|---|---|
| Liveness | `GET /api/health` (Container Apps probe and the Docker health check) |
| Application logs | `az containerapp logs show -n <app> -g <rg> --follow`, or Log Analytics |
| Failed reviews | Contracts with status `failed`; the review's `error` explains why |
| Business metrics | Dashboard: tier mix, top deviations, review minutes, AI agreement rate |
| Audit | Audit page or `GET /api/audit` |
| Cost | Azure budget alert; AWS Budgets and Cost Explorer for Bedrock |

## 10. Rollback

| What to roll back | How |
|---|---|
| Application release | Redeploy the previous image tag: `az containerapp update -n <app> -g <rg> --image <registry>.azurecr.io/<image>:<previous-tag>`; or reactivate the previous revision (`az containerapp revision list -n <app> -g <rg> -o table`, then `az containerapp revision activate --revision <name> -g <rg>`) |
| Database migration | Back up first, then `alembic downgrade -1` from the repository root against the target `DATABASE_URL` |
| Playbook change | Versions are never edited: publish a new version with the previous positions |
| Engine change | Set `LLM_PROVIDER` back and restart; existing reviews keep their recorded engine |

## 11. Teardown

1. `terraform destroy` in `infra/terraform` (deletes the Azure environment and its data, permanently).
2. Remove the GitHub OIDC federated credential and repository variables.
3. Deactivate or delete AWS access keys created for Bedrock; Bedrock itself has no standing cost.
4. Locally: `docker compose down -v` and delete `data/`.

## 12. Troubleshooting

| Symptom | Check |
|---|---|
| Upload rejected: "No text found" | Scanned PDF without OCR: configure `AZURE_DOCINTEL_ENDPOINT` and `AZURE_DOCINTEL_KEY`, or upload a digital file |
| Contract stuck in `processing` | Logs for the review job; LLM credentials; restart the app |
| UI loads but API calls fail locally | API running on port 8000; `CORS_ORIGINS` includes the Vite origin |
| 401 in demo mode | The persona header is missing: pick a persona in the header |
| 401 or 403 in Entra mode | App roles assigned in Entra ID; `ENTRA_API_CLIENT_ID` and `ENTRA_API_SCOPE` match the registrations |
| Slow first request in Azure | Scale-to-zero cold start; expected |
| A clause reported Missing although present | Unusual wording missed by the keyword locate step: reviewer overrides with a reason; tune keywords in the next playbook version |
