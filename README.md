# ClauseFlow Review

**AI-assisted first-pass review of supplier contracts against a documented clause playbook.**

Upload a supplier contract. ClauseFlow finds ten high-risk clause types, quotes each one word for word,
proves every quote really exists in the document, compares each clause with the buyer's playbook, and
scores the risk. High-risk contracts go to Senior Counsel; everything else goes to a contract manager.
**The AI suggests; a person decides every flag**, and every step is written to an audit log.

**Built by [Jayesh Patil](https://jayesh-patil.com/)**, Associate Functional Consultant (AFC) ·
[LinkedIn](https://www.linkedin.com/in/jayeshp-242e/) · [GitHub](https://github.com/QuietSignal-hub)

> **Portfolio project.** Built as a simulated contract lifecycle management (CLM) implementation for
> **Northfield Components Inc.**, a fictional mid-size manufacturer. All people and companies are fictional.
> Contracts are synthetic or from the public CUAD dataset (CC BY 4.0).

**Jump to:** [Walkthrough](#2-end-to-end-walkthrough) · [How it works](#3-how-it-works) ·
[Quick start](#5-getting-started-local) · [Claude on Bedrock](#7-using-claude) · [Deploy](#11-deployment) ·
[Docs pack](#13-documentation-pack) · [Author](#18-author)

---

## Contents

1. [Overview](#1-overview)
2. [End-to-end walkthrough](#2-end-to-end-walkthrough)
3. [How it works](#3-how-it-works)
4. [Architecture](#4-architecture)
5. [Getting started (local)](#5-getting-started-local)
6. [Configuration](#6-configuration)
7. [Using Claude](#7-using-claude)
8. [API](#8-api)
9. [Testing](#9-testing)
10. [Evaluating accuracy on CUAD](#10-evaluating-accuracy-on-cuad)
11. [Deployment](#11-deployment)
12. [Project structure](#12-project-structure)
13. [Documentation pack](#13-documentation-pack)
14. [Extending the project](#14-extending-the-project)
15. [Status, limitations and roadmap](#15-status-limitations-and-roadmap)
16. [Troubleshooting](#16-troubleshooting)
17. [Credits and license](#17-credits-and-license)
18. [Author](#18-author)

---

## 1. Overview

### The business problem

Northfield's four-person legal team reviews every inbound supplier agreement by hand, against preferred
positions that live in senior counsel's head. A first-pass review of a supplier MSA takes 60–90 minutes,
contracts wait up to two weeks in a shared queue, and risky terms (uncapped liability, silent auto-renewals)
slip through. Nobody can say how long reviews take or which clauses cause the most negotiation.

### The solution

| As-is | With ClauseFlow Review |
|---|---|
| Reviewers read the whole contract to find a handful of risky clauses | Ten clause types are located, quoted and classified automatically; the reviewer works from evidence |
| Standards are tribal knowledge | A written, **versioned clause playbook**; every review records the version it used |
| Low- and high-risk contracts share one queue | A deterministic **risk score and tier**; High risk goes straight to Senior Counsel |
| Inconsistent decisions, no audit trail | Accept, override (with a mandatory reason) or escalate each flag; an **append-only audit log** |
| No data | A **dashboard**: tier mix, most frequent deviations, review time, AI agreement rate |

### At a glance

| | |
|---|---|
| Clause types reviewed | 10 (liability cap, termination for convenience, auto-renewal, governing law, IP ownership, warranty, assignment, audit rights, insurance, liquidated damages) |
| Review engines | **Claude Opus 5.5** on Amazon Bedrock (or Claude on Microsoft Foundry, or Azure OpenAI), and an offline **rules baseline** |
| File formats | PDF, Word (.docx), text; optional OCR for scanned PDFs |
| Roles | Requester, Reviewer (contract manager), Senior Counsel, Admin |
| Tests | 158 backend tests (about 93% coverage) and 48 frontend tests |

### What this project demonstrates

| Functional consulting | Engineering |
|---|---|
| Discovery: problem statement, personas, SIPOC, RACI | Python / FastAPI backend with a typed API and database migrations |
| As-is and to-be process maps with swim lanes | React + TypeScript web app |
| Business requirements (BRD) with a traceability matrix | AI pipeline: retrieval, structured outputs, hallucination guardrail, provider-agnostic design |
| A clause playbook with preferred, fallback and red-flag positions | Automated tests, coverage gate, CI/CD with GitHub Actions |
| UAT scripts, training guide, go-live checklist, RAID log | Azure infrastructure as code (Terraform), Docker |
| Metrics: review time, AI agreement rate, measured accuracy | Evaluation harness on 510 expert-annotated contracts |

---

## 2. End-to-end walkthrough

This is the full business process, using the bundled sample contracts and demo personas. Follow it after
the [quick start](#5-getting-started-local).

```mermaid
flowchart LR
    A[Marcus uploads<br/>supplier contract] --> B[AI review<br/>10 clauses]
    B --> C{Risk tier}
    C -->|Low or Medium| D[Priya<br/>contract manager]
    C -->|High| E[Elena<br/>senior counsel]
    D -->|escalate| E
    D --> F[Approve or Negotiate]
    E --> F
    F --> G[Export report<br/>negotiation points]
    G --> H[Supplier sends<br/>revised version]
    H --> B
```

| Step | Persona | What to do | What you'll see |
|---|---|---|---|
| 1 | **Marcus Reed**, Requester | **Upload contract**: `samples/sample_supplier_msa.txt`, supplier "Apex Precision Castings", MSA, Direct materials, $480,000. | Status *Processing*, then within seconds **High risk, 82**, status *Escalated*, queue *Senior counsel*. |
| 2 | Marcus | Upload `samples/globex_services_agreement.txt` (Globex Logistics Services, MSA, Logistics). | **Medium risk, 38**, queue *Contract manager*. |
| 3 | **Priya Shah**, Reviewer | Tick **My queue**, open Globex, **Open review**. | Ten findings grouped by severity: one *Non-standard* (a 9-month liability cap) and nine *Fallback*. Each shows the rationale, a negotiation point, the quoted clause, and a confidence score. |
| 4 | Priya | Click **Page 2** on the liability finding. | The document viewer jumps to page 2 and highlights the exact clause the AI quoted. |
| 5 | Priya | **Override…** without a reason, then with one; **Accept** the others; **Complete review** as *Negotiate* with notes. | "Enter a reason to override" until a reason is given. The AI score stays frozen; a separate **Final** score shows the effect of her decisions. |
| 6 | Priya | Open the Apex review. | Read-only: "High-risk contracts are decided by Senior Counsel." |
| 7 | **Elena Torres**, Senior Counsel | Open Apex, decide each flag, complete as *Negotiate*, **Export PDF**. | A PDF report with the risk summary, every finding with its source text, and a numbered list of negotiation points. |
| 8 | Marcus | On the Apex contract page, **Upload revised version** (try `samples/northfield_friendly_supply_agreement.txt`). | Version 2 gets a fresh review (**Low, 0**). The review's **Compare with previous version** tab shows each clause as improved, worsened or unchanged. |
| 9 | Elena | **Playbook → Edit and publish new version**: raise the insurance minimum, publish as v1.1. | New reviews use v1.1; earlier reviews still show v1.0. |
| 10 | Elena or **Alex Kim**, Admin | Open **Dashboard** and **Audit log**. | Tier mix, top deviating clauses, average review minutes, AI agreement rate; every AI output and human decision, newest first. |

---

## 3. How it works

### The review pipeline

```mermaid
flowchart LR
    A[Upload<br/>PDF, DOCX, TXT] --> B[Extract text<br/>with page numbers]
    B --> C[Locate<br/>BM25 keyword search]
    C -->|no match| M[Missing]
    C --> D[Extract<br/>quote the clause]
    D --> E{Quote found<br/>word for word?}
    E -->|no| H[Rejected<br/>needs human check]
    E -->|yes| F[Classify<br/>against playbook]
    F --> G[Score and tier<br/>in code]
    M --> G
    H --> G
    G --> R[Route to a<br/>reviewer queue]
```

For each of the ten playbook clauses (in parallel):

| Step | What happens | Where |
|---|---|---|
| 1. Locate | BM25 ranking over the playbook keywords picks the 3 most relevant passages. If nothing matches, the clause is reported missing **without any AI call**. | `backend/app/retrieval.py` |
| 2. Extract | The engine quotes the clause verbatim (Claude with a JSON schema, or the rules baseline). | `backend/app/engine/` |
| 3. Verify | Code checks that the quote appears word for word in the contract. A made-up quote is rejected and flagged *Needs human check*, and is never classified. The page number comes from this search, not from the model. | `backend/app/verify.py` |
| 4. Classify | The clause is compared with the playbook's preferred, fallback and red-flag positions. | `prompts/classify_v1.txt`, `engine/baseline.py` |
| 5. Score | A fixed formula turns the ten results into a 0–100 score and a tier. No AI is involved. | `backend/app/scoring.py` |

### Deviation levels

| Level | Meaning | Severity points |
|---|---|---|
| **D0** Compliant | Matches the preferred position | 0 |
| **D1** Fallback | Within the acceptable fallback range | 1 |
| **D2** Non-standard | Outside the fallback, not a red flag; needs reviewer judgment | 2 |
| **D3** Red flag | Matches a red-flag condition | 3 |
| **DM** Missing | Expected clause not found | 3 if the clause's weight is 4 or 5, otherwise 2 |

### Risk score, tier and routing

```
risk_score = 100 × Σ(severity × weight) / Σ(3 × weight)      over all playbook clauses
```

| Tier | Rule | Goes to |
|---|---|---|
| Low | Score under 25 and no red flag | Contract manager queue |
| Medium | Score 25–49, or a red flag on a clause of weight 3 or less | Contract manager queue |
| High | Score 50 or more, or a red flag on a clause of weight 4 or 5 | **Senior Counsel** (contract marked *Escalated*) |

A reviewer's **Escalate** action also hands the contract to Senior Counsel. Reviewers cannot decide High-risk
or escalated contracts; Senior Counsel can decide anything. A review can only be completed once every flag is
accepted or overridden.

### Built-in safeguards

- **Evidence first:** every flag cites the contract text and page, highlighted in the document viewer.
- **Hallucination guardrail:** quotes that are not in the document are rejected (step 3).
- **Human in the loop:** nothing is approved automatically; the AI's score is never edited, and reviewer
  overrides produce a separate final score.
- **Explainable results:** each review stores the engine, model, prompt versions and playbook version used.
- **Append-only audit log:** the application refuses to edit audit rows, and a database trigger blocks UPDATE and DELETE.
- **Missing-clause rules:** for some clauses absence is good. No liquidated-damages clause means Northfield pays
  none, so the playbook marks it `when_missing: compliant`.

### The clause playbook (v1.0)

| Code | Clause | Weight | Preferred | Red flag |
|---|---|---|---|---|
| C1 | Limitation of liability | 5 | Mutual cap at 12 months' fees, with carve-outs | Northfield uncapped, or supplier cap under 6 months' fees |
| C2 | Termination for convenience | 4 | Northfield may terminate on 30 days' notice | No such right for Northfield, or only the supplier has it |
| C3 | Auto-renewal | 4 | No auto-renewal | Renews for more than 1 year, or notice window under 30 days |
| C4 | Governing law | 2 | Massachusetts | Non-US law |
| C5 | IP ownership | 5 | Northfield owns deliverables | Supplier owns them with no license to Northfield |
| C6 | Warranty | 3 | 24 months or more | Under 12 months, or disclaimed |
| C7 | Assignment and change of control | 3 | Supplier needs consent; Northfield may assign to affiliates | Supplier may assign freely, or Northfield never can |
| C8 | Audit rights | 3 | Annual audit on reasonable notice | No audit right |
| C9 | Insurance | 3 | $5M or more | Under $2M, or none |
| C10 | Liquidated damages | 4 | None payable by Northfield | Uncapped or one-sided against Northfield |

Fallback positions and full definitions: [docs/05-clause-playbook.md](docs/05-clause-playbook.md), generated
from [`playbook/playbook_v1.yaml`](playbook/playbook_v1.yaml).

---

## 4. Architecture

```mermaid
flowchart LR
    U[Browser<br/>React app] --> API[FastAPI backend]
    API --> DB[(SQLite locally<br/>PostgreSQL in Azure)]
    API --> FS[(Local files<br/>Azure Blob Storage)]
    API --> ENG{Review engine}
    ENG --> RB[Rules baseline]
    ENG --> CL[Claude via Anthropic SDK<br/>Bedrock or Foundry]
    ENG --> AO[Azure OpenAI]
    API -.-> OCR[Document Intelligence<br/>optional OCR]
    DB --> PBI[Power BI<br/>SQL views]
```

One FastAPI app serves both the API (`/api/...`) and the built React app (`/`). Reviews run as background
jobs, so an upload returns immediately and the browser polls until the review is ready.

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, TanStack Query, React Router, MSAL (Entra sign-in) |
| Backend | Python 3.11+, FastAPI, Pydantic, SQLAlchemy 2, Alembic |
| AI | Anthropic SDK (Claude on Bedrock or Foundry, structured outputs, refusal fallback), Azure OpenAI REST API, BM25 retrieval, reply cache |
| Documents | pypdf, built-in DOCX reader, fpdf2 for PDF reports, Azure AI Document Intelligence for OCR |
| Data | SQLite (local), Azure Database for PostgreSQL, Azure Blob Storage |
| Cloud | Azure Container Apps (scales to zero), Key Vault, managed identity, Entra ID, Log Analytics, budget alert |
| Delivery | Docker, Terraform, GitHub Actions (CI with a 70% coverage gate, OIDC deploy) |

**Data model:** `users`, `contracts`, `document_versions`, `document_pages`, `reviews`, `clause_findings`,
`reviewer_decisions`, `playbook_versions`, `playbook_clauses`, `audit_events`, `llm_cache`, plus three
reporting views for Power BI (`v_review_summary`, `v_clause_findings`, `v_reviewer_decisions`).

**Who can do what:**

| Action | Requester | Reviewer | Senior Counsel | Admin |
|---|:-:|:-:|:-:|:-:|
| Upload a contract or revised version | ✓ | ✓ | | ✓ |
| See contracts and the dashboard | ✓ | ✓ | ✓ | ✓ |
| Open reviews, view the document, export reports | | ✓ | ✓ | ✓ |
| Decide flags and complete reviews | | Low/Medium, not escalated | ✓ | |
| Publish a playbook version | | | ✓ | ✓ |
| Read the audit log | | | ✓ | ✓ |

Design decisions are recorded as ADRs in [docs/06-solution-design.md](docs/06-solution-design.md).

---

## 5. Getting started (local)

Runs fully offline with the rules baseline, SQLite and demo sign-in. No cloud account needed.

**Prerequisites:** Python 3.11 or newer and Node.js 22.
On macOS: `brew install node@22`, then add `/opt/homebrew/opt/node@22/bin` to your `PATH`.

```bash
git clone https://github.com/QuietSignal-hub/clauseflow-review.git
cd clauseflow-review
```

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
cp .env.example .env
```

```bash
.venv/bin/python scripts/seed_demo.py
```

```bash
cd frontend && npm install && npm run build && cd ..
```

```bash
.venv/bin/uvicorn app.main:app --app-dir backend --reload
```

Open **http://127.0.0.1:8000** and choose a persona. The interactive API docs are at **http://127.0.0.1:8000/docs**
(click **Authorize** and enter a persona email in `X-Demo-User`).

The app creates its database and applies migrations on first start. `seed_demo.py` is optional: it loads the
three sample contracts so the lists and dashboard have data.

### Demo personas

| Persona | Role | Use it to |
|---|---|---|
| Marcus Reed (`marcus@northfield.example`) | Requester | Upload contracts and revised versions |
| Priya Shah (`priya@northfield.example`) | Reviewer | Decide flags on Low and Medium contracts |
| Elena Torres (`elena@northfield.example`) | Senior Counsel | Decide escalated and High contracts, publish the playbook, read the audit log |
| Alex Kim (`alex@northfield.example`) | Admin | Publish the playbook, read the audit log |

### Sample contracts

Text originals are in `samples/`; PDF and Word copies are in `samples/pdf/` and `samples/docx/`
(regenerate them with `scripts/make_sample_files.py`).

| File | Result with the rules baseline |
|---|---|
| `sample_supplier_msa.txt` | **High, 82**: 3-month liability cap, 2-year auto-renewal with 15-day notice, 6-month warranty, $1M insurance, free assignment by the supplier, no termination-for-convenience or audit right |
| `globex_services_agreement.txt` | **Medium, 38**: fallback positions throughout, plus a non-standard 9-month liability cap |
| `northfield_friendly_supply_agreement.txt` | **Low, 0**: Northfield's own paper; every clause compliant |

### Frontend development with hot reload

Keep the backend running, then in a second terminal:

```bash
cd frontend && npm run dev
```

Open **http://localhost:5173**. The Vite dev server forwards `/api` to port 8000.

### Start over with a clean database

```bash
rm -rf data/
```

This deletes the local SQLite database and uploaded files. They are recreated on the next start.

---

## 6. Configuration

All settings are environment variables, or lines in `.env` (copy [`.env.example`](.env.example)).
Every setting has a safe default.

| Setting | Default | Purpose |
|---|---|---|
| `LLM_PROVIDER` | `baseline` | Review engine: `baseline` (rules, no AI), `bedrock`, `foundry`, `azure_openai`, or `fake` (tests) |
| `LLM_EFFORT` | `medium` | How hard Claude thinks: `low`, `medium`, `high`, `xhigh`, `max` |
| `LLM_CACHE_ENABLED` | `true` | Reuse stored replies for identical prompts, so re-runs are free |
| `AWS_REGION`, `BEDROCK_MODEL_ID` | `us-east-1`, `anthropic.claude-opus-5-5` | Claude on Amazon Bedrock |
| `BEDROCK_FALLBACK_MODEL_ID` | `anthropic.claude-opus-4-8` | Model to retry on if a request is declined; empty turns this off |
| `FOUNDRY_RESOURCE`, `FOUNDRY_API_KEY`, `FOUNDRY_MODEL_ID` | empty, empty, `claude-opus-5-5` | Claude on Microsoft Foundry |
| `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT` | empty | Azure OpenAI |
| `AZURE_DOCINTEL_ENDPOINT`, `AZURE_DOCINTEL_KEY` | empty | OCR for scanned PDFs (off when empty) |
| `DATABASE_URL` | SQLite file `data/clauseflow.db` | For example `postgresql+psycopg://user:pass@host:5432/clauseflow` |
| `AUTO_MIGRATE` | `true` | Apply database migrations on startup |
| `STORAGE_BACKEND` | `local` | `local` folder or `azure_blob` (with `AZURE_STORAGE_ACCOUNT_URL`) |
| `AUTH_MODE` | `demo` | `demo` personas, or `entra` (with `ENTRA_TENANT_ID`, `ENTRA_API_CLIENT_ID`, `ENTRA_SPA_CLIENT_ID`, `ENTRA_API_SCOPE`) |
| `MAX_UPLOAD_MB`, `MAX_PAGES` | `20`, `50` | Upload limits |
| `REVIEW_WORKERS` | `4` | Clauses reviewed in parallel |

Never put cloud passwords or keys for AWS in `.env`. Use the AWS CLI profile or environment variables locally,
and Key Vault in Azure. The full reference is in [docs/08-deployment-runbook.md](docs/08-deployment-runbook.md).

---

## 7. Using Claude

### Claude on Amazon Bedrock

1. In the AWS console, open **Amazon Bedrock** in your region and make sure your account has access to the
   Anthropic Claude models (Model access).
2. Give this machine AWS credentials with the AWS CLI: `aws configure` (access keys) or `aws configure sso`.
3. In `.env`, set:
   ```
   LLM_PROVIDER=bedrock
   AWS_REGION=us-east-1
   ```
   The default model is `anthropic.claude-opus-5-5`; set `BEDROCK_MODEL_ID` to use another.
4. Restart the server and upload a sample contract. The badge in the header shows the engine in use. If the
   review fails, its error message says why (for example, missing credentials or no model access).

### How the Claude calls are made

- Through the official **Anthropic SDK** (`AnthropicBedrockMantle` for Bedrock, `AnthropicFoundry` for Azure).
- **Structured outputs:** every reply must match a JSON schema (`backend/app/llm/base.py`), and Pydantic
  validates it again, so there is no fragile text parsing.
- **Two small calls per clause** (extract, then classify), each with a versioned prompt from `prompts/`.
- Only the 3 most relevant passages are sent, never the whole contract. Clauses with no keyword match cost nothing.
- **Effort** is configurable (`LLM_EFFORT`). If a request is declined, the SDK's refusal-fallback middleware
  retries it on `BEDROCK_FALLBACK_MODEL_ID`.
- **Caching:** replies are stored by a hash of the model, prompt and schema, so reviewing the same contract
  again costs nothing.

### Claude on Microsoft Foundry, or Azure OpenAI

Set `LLM_PROVIDER=foundry` with `FOUNDRY_RESOURCE` and `FOUNDRY_API_KEY`, or `LLM_PROVIDER=azure_openai` with the
`AZURE_OPENAI_*` settings. The review engine code is identical; only the provider changes.

---

## 8. API

Interactive documentation: **`/docs`**. The full contract, with every JSON shape, is in
[docs/design/api-contract.md](docs/design/api-contract.md).

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health`, `/api/config`, `/api/demo-users` | Health check, public configuration, demo personas |
| GET | `/api/me` | The signed-in user |
| POST | `/api/contracts` | Upload a contract (multipart: file + metadata). Returns `202` while the review runs |
| GET | `/api/contracts`, `/api/contracts/{id}` | List (filters: tier, status, queue, supplier) and detail with versions |
| POST | `/api/contracts/{id}/versions` | Upload a revised version |
| GET | `/api/reviews/{id}` | Review report with findings, decisions and permissions |
| GET | `/api/reviews/{id}/pages`, `/api/reviews/{id}/compare` | Document text for the viewer; comparison with the previous version |
| POST | `/api/findings/{id}/decision` | Accept, override (level + reason) or escalate a flag |
| POST | `/api/reviews/{id}/complete` | Approve or Negotiate, with notes |
| GET | `/api/reviews/{id}/export?format=md` or `pdf` | Download the review report |
| GET, POST | `/api/playbook`, `/api/playbook/versions`, `/api/playbook/versions/{id}` | Current playbook, version history, publish a new version |
| GET | `/api/audit`, `/api/dashboard` | Audit trail and dashboard metrics |

---

## 9. Testing

```bash
.venv/bin/pytest -q --cov=backend/app
```

```bash
cd frontend && npm run typecheck && npm test
```

| Suite | What it covers |
|---|---|
| `backend/tests/test_baseline.py` | Every clause rule, number and money parsing, the three sample contracts end to end, PDF/DOCX copies |
| `test_pipeline_llm.py`, `test_llm_providers.py` | The AI path with a fake provider: guardrail, low confidence, schema errors, caching; request shape for Claude and Azure OpenAI |
| `test_api_contracts.py`, `test_api_reviews.py` | Upload validation, routing, permissions, decisions, escalation, completion, exports, version comparison |
| `test_api_playbook.py`, `test_api_insights.py` | Playbook versioning, audit trail, append-only protection, dashboard metrics |
| `test_auth_entra.py`, `test_migrations.py` | Entra ID token validation with locally signed tokens; migrations match the models; audit trigger and views |
| `test_eval.py` | The CUAD evaluation harness on a small fixture |
| `frontend/src/**/*.test.ts(x)` | Highlighting, level mapping, override validation, error parsing, and a smoke test of every screen |

GitHub Actions runs the same checks on every push (`.github/workflows/ci.yml`), and fails if backend coverage
drops below 70%.

---

## 10. Evaluating accuracy on CUAD

[CUAD](https://www.atticusprojectai.org/cuad) (The Atticus Project, CC BY 4.0) contains 510 commercial contracts
with expert clause annotations. The harness in [`eval/`](eval/README.md) measures how well each engine finds
the ten playbook clauses.

```bash
.venv/bin/python -m eval.download_cuad
```

```bash
.venv/bin/python -m eval.run_extraction --cuad eval/data/CUADv1.json --engine baseline --split dev
```

```bash
LLM_PROVIDER=bedrock .venv/bin/python -m eval.run_extraction --cuad eval/data/CUADv1.json --engine llm --split dev --limit 5 --yes
```

- A fixed split of supply, services and distribution contracts: 30 for development and 50 held out for testing.
- Per clause: precision, recall, F1, and missing-clause accuracy. A quote counts as correct when it covers at
  least half of an annotated span and at least half of it falls inside the annotations.
- AI runs print a call estimate and stop unless you pass `--yes`; replies are cached, so re-runs are free.
- Classification is scored against your own hand labels (`eval.make_labeling_sheet`, then `eval.run_classification`),
  reporting accuracy, a confusion matrix, and **red-flag recall**.

| Engine | Extraction F1 (test split) | Red-flag recall |
|---|---|---|
| Rules baseline | TBD after evaluation run | TBD |
| Claude Opus 5.5 on Bedrock | TBD after evaluation run | TBD |

---

## 11. Deployment

### Docker

```bash
docker build -t clauseflow-review .
docker run -p 8000:8000 clauseflow-review
```

The image builds the React app, then runs FastAPI as a non-root user (SQLite and rules baseline unless you
pass other settings).

### Docker Compose (app + PostgreSQL)

```bash
docker compose up --build
```

Open http://localhost:8000. Set `LLM_PROVIDER` in your shell or `.env` to use Claude.

### Azure (Terraform)

[`infra/terraform`](infra/terraform/README.md) creates the whole environment in one resource group:

| Resource | Purpose |
|---|---|
| Container Apps | Runs the app; scales to zero when idle |
| Container Registry | Stores the app image |
| PostgreSQL Flexible Server | Contracts, reviews, decisions, audit log |
| Blob Storage | Uploaded contract files |
| Key Vault + managed identity | Secrets and access without passwords in configuration |
| Budget alert | Emails at 80% and 100% of a monthly budget (default $30) |
| Optional | Entra ID app registrations, Document Intelligence (OCR), Azure OpenAI, GitHub deploy identity |

Short version of the first deploy (full steps and cost notes in the Terraform README):

```bash
az login
cd infra/terraform && cp terraform.tfvars.example terraform.tfvars
terraform init && terraform apply
az acr build --registry "$(terraform output -raw acr_name)" --image clauseflow-review:v1 ../..
```

Then point the Container App at the image with `az containerapp update` (exact command in the Terraform README).

### CI/CD

| Workflow | Runs when | What it does |
|---|---|---|
| `ci.yml` | Every push and pull request | Backend tests with coverage gate, frontend typecheck/tests/build, `terraform fmt` and `validate` |
| `deploy.yml` | Push to `main`, or manually | Runs CI, builds the image tagged with the commit, updates the Container App, smoke-tests `/api/health`. Uses GitHub OIDC, so no cloud passwords are stored in GitHub |

---

## 12. Project structure

```
backend/
  app/
    main.py              FastAPI app; serves the API and the built web app
    config.py            All settings (environment variables / .env)
    routers/             HTTP endpoints: contracts, reviews, playbook, insights, system
    services/            Business logic: upload, background review, decisions, compare, exports, dashboard
    engine/              Review pipeline, rules baseline, LLM engine
    llm/                 Model providers: Claude (Bedrock, Foundry), Azure OpenAI, fake, cache
    parsing.py           PDF / DOCX / TXT text extraction and chunking
    retrieval.py         BM25 locate step
    verify.py            Verbatim-quote guardrail
    scoring.py           Risk score and tier
    policy.py            Routing and permission rules
    auth.py              Demo personas and Entra ID tokens
    orm.py, schemas.py   Database tables and API shapes
  migrations/            Alembic migration (tables, audit trigger, reporting views)
  tests/                 Backend tests
frontend/                React app (pages, review workspace, document viewer, API client, tests)
playbook/                Clause playbook v1.0 (YAML)
prompts/                 Versioned prompts (extract_v1, classify_v1)
samples/                 Synthetic contracts (TXT, PDF, DOCX) and fake-provider answers
eval/                    CUAD evaluation harness
docs/                    Functional consulting document pack
infra/terraform/         Azure infrastructure as code
docker/, Dockerfile, docker-compose.yml
.github/workflows/       CI and deployment
scripts/                 seed_demo.py, make_sample_files.py, render_playbook_doc.py
```

---

## 13. Documentation pack

The [`docs/`](docs/README.md) folder holds the functional consultant's deliverables, written as for a real client.

| Document | Contents |
|---|---|
| [01 Project charter](docs/01-project-charter.md) | Problem, SMART objectives, scope, milestones, simulated sign-off |
| [02 Business requirements](docs/02-business-requirements.md) | Personas, business rules, FR/NFR, user stories, traceability matrix, open decisions |
| [03 Process maps](docs/03-process-maps.md) | As-is and to-be processes, swim lanes, BPMN notes |
| [04 SIPOC, RACI, stakeholders](docs/04-sipoc-raci-stakeholders.md) | SIPOC, RACI, stakeholder map, communication plan |
| [05 Clause playbook](docs/05-clause-playbook.md) | All ten clause positions (generated from the YAML) |
| [06 Solution design](docs/06-solution-design.md) | Architecture, ADRs, data model, security, cost controls |
| [07 Test strategy](docs/07-test-strategy.md) + [UAT scripts](docs/uat/uat-scripts.csv) | Test levels, 28 UAT scripts, defect log |
| [08 Deployment runbook](docs/08-deployment-runbook.md) | Environments, settings, Bedrock setup, backup, rollback |
| [09 User training guide](docs/09-user-training-guide.md) | Role-based quick starts and FAQ |
| [10 Go-live checklist](docs/10-go-live-checklist.md) | Readiness, cutover, hypercare, go/no-go |
| [11 RAID log](docs/11-raid-log.md) | Risks, assumptions, issues, dependencies |
| [12 Portfolio and visibility](docs/12-portfolio-and-visibility.md) | Demo script, case-study outline, resume bullets |
| [13 Code walkthrough](docs/13-code-walkthrough.md) | Guided tour of the code |

---

## 14. Extending the project

**Add a clause (for example C11, indemnification):**

1. Add a block to [`playbook/playbook_v1.yaml`](playbook/playbook_v1.yaml) (code, name, weight, definition,
   keywords, preferred, fallback, red flag, CUAD categories).
2. The YAML seeds only an empty database. On an existing one, either publish the new clause from the Playbook
   screen as Senior Counsel, or reset with `rm -rf data/`.
3. Optionally add a rule for it in `RULES` in `backend/app/engine/baseline.py`; without one, the baseline marks it
   D2 "needs reviewer judgment". The Claude engine works from the playbook text alone.
4. Add tests in `backend/tests/test_baseline.py`, then run `.venv/bin/python scripts/render_playbook_doc.py`
   to update the playbook document.

**Change a prompt:** add `prompts/extract_v2.txt` (or `classify_v2.txt`) and bump the version in
`backend/app/engine/llm_engine.py`. Reviews record the prompt version, so old and new results stay comparable.
Tune on the dev split; report on the test split.

**Add a model provider:** implement `complete_json(system, user, *, schema, task)` in `backend/app/llm/`,
register it in `build_provider`, and add its name to `LLMProviderName` in `config.py`.

---

## 15. Status, limitations and roadmap

### What has been verified

| Area | Status |
|---|---|
| Backend, rules engine, API, permissions, audit, exports, migrations | Automated tests pass |
| Web app | Unit tests pass; the full reviewer flow was run in a browser against the real API |
| Claude on Bedrock or Foundry, Azure OpenAI | Built and tested with stubs; not yet run against the live services |
| OCR, Blob Storage, Entra ID sign-in | Built; Entra tokens tested with locally signed tokens; not yet run against Azure |
| GitHub Actions CI | All three jobs pass when run locally the same way (backend on Python 3.12, frontend, Terraform) |
| Terraform | `terraform fmt`, `init` and `validate` pass; not yet applied to Azure |
| Docker | Dockerfile and Compose file written; image not yet built |
| CUAD evaluation | Harness tested on a fixture; full runs pending |

### Known limitations

- The rules baseline encodes playbook v1.0 thresholds. If Counsel changes a threshold, only the Claude engine adapts.
- Party detection in the baseline relies on common role words (Buyer, Customer, Supplier, Vendor).
- Open decisions for the business owner (see the BRD): whether a missing clause whose absence is itself the red
  flag (termination for convenience, audit rights, insurance) should force High risk, and how to treat a contract
  with no renewal clause.
- Requesters see outcomes and notes, but not the detailed review.

### Roadmap

| Phase | Scope |
|---|---|
| **Done: AI clause review (this MVP)** | Upload, AI review, routing, decisions, playbook versioning, audit, dashboard, evaluation |
| Core platform | Contract request intake, templates and clause library |
| Workflow and obligations | Approval matrix by contract value, obligation and renewal tracking |
| Integration and migration | SAP S/4HANA and Salesforce integration, legacy contract migration |
| Later | Suggested redlines, e-signature, sell-side contracts |

---

## 16. Troubleshooting

| Symptom | Fix |
|---|---|
| `http://127.0.0.1:8000` shows a small JSON message instead of the app | The web app isn't built yet: `cd frontend && npm run build` |
| `npm: command not found` | Install Node.js 22 and add it to your `PATH` (macOS: `/opt/homebrew/opt/node@22/bin`) |
| Upload says "No text found in the file" | It's a scanned PDF. Configure OCR (`AZURE_DOCINTEL_*`) or upload a text-based PDF or Word file |
| Review status *Failed* with "Authentication failed" or "Access denied" | Check AWS credentials (`aws sts get-caller-identity`), Bedrock model access, `AWS_REGION` and `BEDROCK_MODEL_ID` |
| Edits to `playbook_v1.yaml` don't show up | The YAML only seeds an empty database. Publish a new version from the Playbook screen, or `rm -rf data/` |
| `401 Choose a demo user` in `/docs` | Click **Authorize** and enter a persona email in `X-Demo-User` |
| Port 8000 is busy | Add `--port 8001` to the uvicorn command |

---

## 17. Credits and license

- **CUAD**: The Atticus Project, Contract Understanding Atticus Dataset, CC BY 4.0. Downloaded locally for
  evaluation; not redistributed in this repository.
- Northfield Components, its staff, its suppliers and all sample contracts are fictional.
- Developed with AI-assisted tooling (Claude Code).
- **License:** [MIT](LICENSE), © 2026 Jayesh Patil. The CUAD dataset keeps its own CC BY 4.0 license and is not part of this repository.

---

## 18. Author

**Jayesh Patil**, Associate Functional Consultant (AFC)

| | |
|---|---|
| Portfolio | [jayesh-patil.com](https://jayesh-patil.com/) |
| LinkedIn | [linkedin.com/in/jayeshp-242e](https://www.linkedin.com/in/jayeshp-242e/) |
| GitHub | [QuietSignal-hub](https://github.com/QuietSignal-hub) |

Questions, feedback, or interested in a live walkthrough of ClauseFlow Review? Connect with me on LinkedIn.
