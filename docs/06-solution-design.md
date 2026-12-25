# 06 — Solution Design: ClauseFlow Review

> **Fictional client.** Northfield Components Inc. is fictional. This document describes the delivered build; where it
> differs from the original October plan, the change is called out in the ADRs (Section 6).

Related: [BRD](02-business-requirements.md) · [API contract](design/api-contract.md) · [Deployment runbook](08-deployment-runbook.md) · `infra/terraform/README.md`

## 1. Goals and design principles

| Principle | What it means in the design |
|---|---|
| Evidence first | Every finding carries the verbatim clause text and the page it came from, or says "Missing" |
| The AI suggests, a human decides | No contract is approved without a human decision on every finding |
| Business rules are data | The playbook (positions, weights, keywords, missing-clause handling) is versioned data, not code |
| Deterministic where it matters | Scoring, tiering and routing are plain code; only extraction and classification use an engine |
| Provider-agnostic | The review engine is chosen by configuration: rules baseline or one of several LLM providers |
| Cheap by default | No AI call when a clause can't be located; cached replies; scale to zero; free offline baseline |

## 2. Architecture overview

```mermaid
flowchart LR
    U["Users<br/>Requester · Reviewer · Counsel · Admin"] --> SPA["React web app<br/>(static files served by the API)"]
    SPA -->|"JSON over /api"| API["FastAPI backend<br/>(Docker on Azure Container Apps)"]
    API --> AUTH["Sign-in<br/>Entra ID tokens or demo personas"]
    API --> DB[("Database<br/>PostgreSQL in Azure · SQLite locally")]
    API --> FS[("File storage<br/>Azure Blob · local folder")]
    API --> PIPE["Review pipeline<br/>locate → extract → verify → classify → score"]
    PIPE --> RULES["Rules baseline<br/>(offline, no AI)"]
    PIPE --> LLM["LLM provider layer"]
    LLM --> BED["Claude on Amazon Bedrock"]
    LLM --> FDY["Claude on Microsoft Foundry"]
    LLM --> AOAI["Azure OpenAI"]
    API --> OCR["Azure AI Document Intelligence<br/>(optional OCR)"]
    API --> KV["Azure Key Vault<br/>(secrets via managed identity)"]
    DB -.-> PBI["Power BI (optional)"]
```

| Component | Responsibility | Where |
|---|---|---|
| React web app | Screens S1–S6 and the audit log; persona picker (demo) or Entra ID sign-in | `frontend/` |
| FastAPI backend | REST API, role checks, background review jobs, exports, dashboard | `backend/app/main.py`, `routers/`, `services/` |
| Parsing | Page-tagged text from PDF (pypdf), DOCX (document XML) and TXT | `backend/app/parsing.py` |
| OCR | Scanned PDFs through Azure AI Document Intelligence (prebuilt "read" model), when configured | `backend/app/ocr.py` |
| Locate step | BM25 ranking of page chunks against each clause's keywords, with a bonus for exact phrases | `backend/app/retrieval.py` |
| Verify step | Confirms the quote exists word for word; finds its page | `backend/app/verify.py` |
| Scoring | Risk score, tier, final score over effective levels | `backend/app/scoring.py` |
| Playbook | Loads `playbook/playbook_v1.yaml` into the database as v1.0; versioning | `backend/app/playbook.py` |
| Prompts | Versioned prompt files with system and user parts | `prompts/`, `backend/app/prompts.py` |
| LLM provider layer | Claude (Bedrock, Foundry) through the Anthropic SDK; Azure OpenAI over REST; reply cache; fake provider for tests | `backend/app/llm/` |
| Sign-in and roles | Demo personas (`X-Demo-User`) or Entra ID tokens (`roles` claim) | `backend/app/auth.py` |
| Audit | Append-only audit events | `backend/app/audit.py`, `backend/app/orm.py` |
| Storage | Contract files on local disk or Azure Blob Storage | `backend/app/storage.py` |
| Evaluation | CUAD harness: baseline vs LLM, extraction and classification metrics | `eval/` |

## 3. Review pipeline

### 3.1 Sequence

```mermaid
sequenceDiagram
    actor M as Requester
    participant UI as React app
    participant API as FastAPI
    participant ST as File storage
    participant DB as Database
    participant P as Review job (background)
    participant E as Engine (LLM or rules)
    M->>UI: Upload file and metadata
    UI->>API: POST /api/contracts
    API->>API: Validate type, size and pages, then extract page text
    API->>ST: Store original file
    API->>DB: Contract, document version, pages and review (all processing)
    API-->>UI: 202 Accepted
    API->>P: Start review
    loop For each playbook clause (run in parallel workers)
        P->>P: Locate top chunks with BM25 (no keyword hit means missing, no AI call)
        P->>E: Extract the clause verbatim (JSON)
        E-->>P: found, source_text, confidence
        P->>P: Verify quote word for word and find its page
        P->>E: Classify against the playbook rule (JSON)
        E-->>P: level, rationale, negotiation point
    end
    P->>P: Score and tier (deterministic)
    P->>DB: Save findings, score, tier and audit events, then set status in_review or escalated
    UI->>API: GET /api/contracts/{id} (polling)
    API-->>UI: status and latest_review_id
```

### 3.2 Steps

| Step | What happens | Output | Guardrail |
|---|---|---|---|
| 1. Parse | Text per page from PDF, DOCX or TXT; OCR for scanned PDFs when configured | Page-tagged text, stored in `document_pages` | Upload rejected if no text, over 50 pages or over 20 MB |
| 2. Chunk | Each page split into ~3,000-character windows with 300 characters of overlap | Chunks with page numbers | Overlap keeps a clause from being cut in half |
| 3. Locate | BM25 over the clause keywords; multi-word phrases weigh double; top 3 chunks kept | Candidate excerpts | No keyword hit: the clause is missing and no AI call is made |
| 4. Extract | Engine returns the clause text verbatim, or "not found", plus a confidence | `found`, `source_text`, `confidence` | Output constrained to a JSON schema |
| 5. Verify | Quote must appear in the document (whitespace and quote style normalised); the page comes from this search | Verified quote and page, or rejection | Rejected quote: clause marked "Needs human check" |
| 6. Classify | Engine compares the clause to the preferred, fallback and red-flag positions | D0–D3, rationale, negotiation point | Output constrained to a JSON schema |
| 7. Missing handling | A clause not found follows its `when_missing` setting: `flag` gives DM, `compliant` treats absence as compliant | Level for missing clauses | Per-clause business rule (BR-02) |
| 8. Score | Formula and tier rules from BR-03 and BR-04 | AI score and tier (frozen); routing | Plain code (ADR-04) |

### 3.3 Engines and providers

Chosen with `LLM_PROVIDER`. Every review records the engine, model, prompt versions and playbook version.

| `LLM_PROVIDER` | Engine | Model (default) | Notes |
|---|---|---|---|
| `baseline` (default) | Rules: regex rules per clause | none | Free, offline, deterministic. Also the baseline in the evaluation |
| `bedrock` | Claude on Amazon Bedrock through the Anthropic SDK (Bedrock Mantle client) | `anthropic.claude-opus-5-5`; refusal fallback `anthropic.claude-opus-4-8` | AWS credentials from the standard AWS chain; model access must be enabled in the Bedrock console |
| `foundry` | Claude on Microsoft Foundry (Azure) through the Anthropic SDK | `claude-opus-5-5`; fallback `claude-opus-4-8` | Foundry resource name and key |
| `azure_openai` | Azure OpenAI chat completions over REST with strict JSON-schema output | Your deployment name | Endpoint, key and deployment from the Azure portal |
| `fake` | Saved answers keyed by clause | none | Tests only |

## 4. Technology stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS | Typed single-page app; the build is served as static files by the API (one container) |
| Backend | Python, FastAPI, Pydantic | Typed request and response models; interactive OpenAPI docs at `/docs` |
| Persistence | SQLAlchemy 2 with Alembic migrations; SQLite locally, PostgreSQL in Azure | Same code in both; schema changes are versioned migrations (applied on startup when `AUTO_MIGRATE=true`) |
| Parsing | pypdf; DOCX read from its XML; TXT | No system dependencies for digital files |
| OCR | Azure AI Document Intelligence REST API | Optional; only for scanned PDFs |
| Locate step | BM25 in Python | Free, explainable, no index service (ADR-09) |
| LLM access | Anthropic Python SDK (Bedrock Mantle and Foundry clients); Azure OpenAI over REST | One code path for Claude on two clouds; provider chosen by configuration |
| Exports | Markdown; PDF with fpdf2 | Pure Python |
| Sign-in | Demo personas; Microsoft Entra ID tokens validated with PyJWT | Enterprise SSO pattern with app roles |
| Hosting | Docker image on Azure Container Apps | Scales to zero when idle |
| Infrastructure as code | Terraform | Repeatable, reviewable environments |
| CI/CD | GitHub Actions; OIDC login to Azure | No long-lived cloud secrets in GitHub |
| Evaluation | Python harness over CUAD | Reproducible metrics, baseline vs LLM |

## 5. API

The full contract is in [design/api-contract.md](design/api-contract.md). Summary:

| Area | Endpoints |
|---|---|
| Public | `GET /api/health`, `GET /api/config`, `GET /api/demo-users` (demo mode only) |
| Contracts | `POST /api/contracts` (multipart, 202), `GET /api/contracts`, `GET /api/contracts/{id}`, `POST /api/contracts/{id}/versions` |
| Reviews | `GET /api/reviews/{id}`, `/pages`, `/compare`, `POST /api/reviews/{id}/complete`, `GET /api/reviews/{id}/export?format=md` or `pdf` |
| Decisions | `POST /api/findings/{id}/decision` |
| Playbook | `GET /api/playbook`, `GET` and `POST /api/playbook/versions`, `GET /api/playbook/versions/{id}` |
| Governance and reporting | `GET /api/audit`, `GET /api/dashboard`, `GET /api/me` |

## 6. Architecture decisions

| ID | Decision | Status |
|---|---|---|
| ADR-01 | Azure is the hosting platform | Kept; LLM no longer tied to Azure OpenAI (see ADR-06) |
| ADR-02 | Two LLM steps: extract, then classify | Kept |
| ADR-03 | Playbook stored in the database and versioned | Kept, updated: seeded from YAML; no Azure AI Search index (see ADR-09) |
| ADR-04 | Deterministic risk scoring in code | Kept, extended with a final score over effective levels |
| ADR-05 | A human decision on every flag | Kept, extended with a completion gate |
| ADR-06 | Provider-agnostic LLM layer; Claude through the Anthropic SDK on Bedrock first, with Azure options | New |
| ADR-07 | Rules baseline engine | New |
| ADR-08 | Verbatim-quote guardrail | New (was a pipeline step in the plan) |
| ADR-09 | BM25 locate step instead of Azure AI Search for v1 | New (replaces the AI Search plan) |
| ADR-10 | SQLite locally, PostgreSQL in Azure, Alembic migrations | New |
| ADR-11 | Demo personas locally, Entra ID in Azure | New |
| ADR-12 | Review runs as a background job after upload (202 and polling) | New |

**ADR-01 Azure as the hosting platform.** *Context:* Icertis runs on Azure and Northfield (fictional) is a Microsoft
shop. *Decision:* host on Azure Container Apps with PostgreSQL Flexible Server, Blob Storage, Key Vault, Entra ID and
Log Analytics, all in Terraform. *Change from plan:* the LLM is no longer fixed to Azure OpenAI; see ADR-06.

**ADR-02 Two-step LLM approach.** *Decision:* separate extract and classify calls, each with its own versioned prompt
(`prompts/extract_v1.txt`, `prompts/classify_v1.txt`) and JSON schema. *Consequence:* each step can be measured on its
own (extraction F1 against CUAD; classification against hand labels) and failures are easy to localise.

**ADR-03 Playbook as versioned data.** *Decision:* `playbook/playbook_v1.yaml` seeds version 1.0 on first start; later
versions are published through the API by Counsel or Admin and are never edited. Each review stores the version it used.
*Change from plan:* not indexed in Azure AI Search; the classifier receives the matching clause rule directly.

**ADR-04 Deterministic scoring.** *Decision:* the score and tier formula lives in `scoring.py`. The AI never produces a
score. *Extension:* a final score and tier are recalculated from effective levels after overrides; the AI result stays
frozen for audit.

**ADR-05 Human decision on every flag.** *Decision:* every finding needs accept, override (level plus reason) or a
counsel decision after escalation; completion is blocked until then. The AI never approves a contract.

**ADR-06 Provider-agnostic LLM layer, Claude first.**
*Context:* Azure OpenAI access needed approval; AWS student credits were available immediately.
*Decision:* one interface (`complete_json(system, user, schema, task)`) with providers for Claude on Amazon Bedrock and
on Microsoft Foundry (official Anthropic Python SDK) and for Azure OpenAI (REST). For Claude:
- replies are constrained to a JSON schema (structured outputs) and validated with Pydantic;
- Claude Opus 5.5 always uses adaptive thinking and does not accept a temperature setting, so consistency comes from
  schema-constrained output, the reply cache and deterministic scoring; an effort setting (`LLM_EFFORT`, default
  `medium`) trades depth for cost;
- refusals are detected from the stop reason and retried on a fallback model through the SDK's refusal-fallback
  middleware (`anthropic.claude-opus-4-8` on Bedrock); an empty fallback setting turns this off;
- authentication, permission, not-found, rate-limit and truncation errors become clear messages on the review.
*Consequences:* the same evaluation can compare providers; switching cloud is a configuration change.

**ADR-07 Rules baseline engine.** *Decision:* a regex-based engine per clause is the default engine.
*Why:* the app runs offline at zero cost for demos and development, and the evaluation needs a baseline to show how
much the LLM adds. *Consequence:* the baseline is intentionally simple; its results are labelled "Rules baseline (no AI)".

**ADR-08 Verbatim-quote guardrail.** *Decision:* the model must quote the clause exactly; `verify.py` searches the
document for the quote (ignoring whitespace and quote style) and takes the page number from that search, not from the
model. A quote that is not found is rejected and the clause is marked "Needs human check".
*Consequence:* hallucinated clause text cannot reach a reviewer as evidence.

**ADR-09 BM25 locate step instead of Azure AI Search.** *Decision:* rank page chunks with BM25 over curated keywords,
plus an exact-phrase bonus. *Why:* ten clause types with curated keywords do not need a vector index; BM25 is free and
deterministic; it also saves cost because a clause with no keyword hit skips the AI. *Trade-off:* unusual wording can be
missed and reported as Missing; the evaluation's missing-clause accuracy measures this before adding embeddings.

**ADR-10 SQLite locally, PostgreSQL in Azure.** *Decision:* SQLAlchemy models with Alembic migrations; SQLite file
`data/clauseflow.db` locally, Azure Database for PostgreSQL Flexible Server in the cloud.

**ADR-11 Demo personas locally, Entra ID in Azure.** *Decision:* `AUTH_MODE=demo` lets a caller pick a seeded persona
with the `X-Demo-User` header (for demos and tests with synthetic data only); `AUTH_MODE=entra` validates Microsoft Entra
ID access tokens and reads app roles from the `roles` claim. Role checks are enforced by the API in both modes.

**ADR-12 Background review job.** *Decision:* upload returns `202 Accepted` with status `processing`; the review runs in
a background job and the UI polls the contract. *Why:* LLM review of ten clauses can take tens of seconds.

## 7. Data model

The Alembic migration is the physical source of truth; this is the logical model (main columns only).

```mermaid
erDiagram
    USERS ||--o{ CONTRACTS : uploads
    CONTRACTS ||--|{ DOCUMENT_VERSIONS : has
    DOCUMENT_VERSIONS ||--|{ DOCUMENT_PAGES : contains
    DOCUMENT_VERSIONS ||--o{ REVIEWS : produces
    PLAYBOOK_VERSIONS ||--|{ PLAYBOOK_CLAUSES : contains
    PLAYBOOK_VERSIONS ||--o{ REVIEWS : "applied in"
    REVIEWS ||--|{ CLAUSE_FINDINGS : contains
    PLAYBOOK_CLAUSES ||--o{ CLAUSE_FINDINGS : "evaluated against"
    CLAUSE_FINDINGS ||--o{ REVIEWER_DECISIONS : receives
    USERS ||--o{ REVIEWER_DECISIONS : makes
    USERS ||--o{ AUDIT_EVENTS : triggers

    USERS {
        uuid id PK
        string email UK
        string display_name
        string role "comma-separated roles"
        string external_id "Entra object id"
    }
    PLAYBOOK_VERSIONS {
        uuid id PK
        string version_label UK
        text notes
        uuid published_by FK
        timestamp published_at
        bool is_current
    }
    PLAYBOOK_CLAUSES {
        uuid id PK
        uuid playbook_version_id FK
        string clause_code
        string clause_name
        int weight
        text definition
        json keywords
        json cuad_categories
        text preferred_position
        text fallback_position
        text red_flag
        string when_missing
    }
    CONTRACTS {
        uuid id PK
        uuid uploaded_by FK
        string supplier_name
        string contract_type
        decimal estimated_value
        string category
        string status
        string queue
        string risk_tier
        int risk_score
        string outcome
        text outcome_notes
    }
    DOCUMENT_VERSIONS {
        uuid id PK
        uuid contract_id FK
        int version_no
        string filename
        string blob_path
        string sha256
        int size_bytes
        int page_count
        uuid uploaded_by FK
    }
    DOCUMENT_PAGES {
        uuid id PK
        uuid document_version_id FK
        int page_no
        text text
    }
    REVIEWS {
        uuid id PK
        uuid document_version_id FK
        uuid playbook_version_id FK
        string status
        int risk_score
        string risk_tier
        string engine
        string model_version
        string prompt_versions
        timestamp started_at
        timestamp completed_at
        timestamp first_opened_at
        timestamp decided_at
        uuid decided_by FK
        string outcome
    }
    CLAUSE_FINDINGS {
        uuid id PK
        uuid review_id FK
        uuid playbook_clause_id FK
        string clause_code
        int weight
        string deviation_level
        int severity
        text rationale
        text negotiation_point
        text source_text
        int page_no
        float confidence
        bool verified
        bool needs_human_check
    }
    REVIEWER_DECISIONS {
        uuid id PK
        uuid clause_finding_id FK
        uuid decided_by FK
        string action
        text reason
        string override_level
        timestamp decided_at
    }
    AUDIT_EVENTS {
        uuid id PK
        uuid user_id FK "null = system"
        string entity_type
        uuid entity_id
        string event_type
        json payload
        timestamp occurred_at
    }
    LLM_CACHE {
        string key PK "hash of model, prompts, schema"
        string model
        json response
        timestamp created_at
    }
```

| Design note | Why |
|---|---|
| `reviews` stores `playbook_version_id`, `engine`, `model_version` and `prompt_versions` | Any past result can be explained exactly as it was produced |
| `clause_findings` copies clause code, name and weight at review time | Reports do not change when a later playbook version changes a weight |
| `reviewer_decisions` keeps every decision; the latest one is the current state | Full history of who changed their mind and why |
| `audit_events` is insert-only: the ORM raises an error on update or delete | Tamper-evident audit trail (FR-10, NFR-06) |
| `document_pages` stores extracted text per page | The document viewer and re-runs never need to re-parse or re-OCR the file |
| `llm_cache` key is a hash of model, prompts and schema | Re-running the same contract under the same playbook, prompts and model costs nothing |
| `users.role` holds comma-separated roles; `external_id` holds the Entra object ID | One user can hold several app roles |

## 8. Security and compliance design

| Concern | Control | Where |
|---|---|---|
| Identity | Microsoft Entra ID sign-in (SPA with MSAL; API validates token signature, issuer and audience); app roles Requester, Reviewer, Counsel, Admin | `auth.py`, Entra app registrations (Terraform) |
| Authorization | Role and tier rules enforced by the API on every endpoint, not only hidden in the UI | API; tests for each 403 case |
| Demo mode | Persona header with no password: allowed only for local use and a public demo holding synthetic data; never for real contracts | `AUTH_MODE=demo` |
| Secrets | Database URL and API keys in Azure Key Vault, read by the Container App through a managed identity; `.env` is git-ignored; `.env.example` holds placeholders only | Terraform, `.gitignore` |
| CI/CD credentials | GitHub Actions signs in to Azure with OIDC federation, so no long-lived cloud secret is stored in GitHub | `.github/workflows` |
| Encryption | HTTPS-only ingress; PostgreSQL with TLS (`sslmode=require`); Azure-managed encryption at rest for Blob Storage and PostgreSQL | Terraform |
| Audit | Append-only audit events for uploads, AI outputs, decisions, completions and playbook changes. Recommended for production: deny UPDATE and DELETE on `audit_events` to the app's database role | `audit.py`, `orm.py` |
| Data sent to an LLM | Only the top-ranked excerpts per clause (up to 3 chunks of about 3,000 characters) and the rule text, never the whole file in one request. Amazon Bedrock states that prompts and outputs are not used to train models or shared with model providers; Azure services keep data within Microsoft's service boundary. Confirm current provider terms before processing confidential documents | `retrieval.py`, provider settings |
| Cached replies | Cached LLM replies contain quoted contract text, so they inherit the same storage, encryption and retention rules as contract data | `llm_cache` |
| Data policy for the demo | Only CUAD and synthetic contracts; the upload screen warns against confidential documents | UI, [go-live checklist](10-go-live-checklist.md) |
| Responsible AI | Evidence for every flag; confidence and "Needs human check" labels; human decision on every finding; published evaluation with failure analysis; known limitations documented | Throughout |

## 9. Cost controls

| Lever | Effect |
|---|---|
| Missing-clause shortcut | No keyword hit means no AI call for that clause |
| Excerpts only | Only top-ranked chunks are sent, not the full contract |
| Reply cache | Identical prompt, schema and model is served from the database: re-runs and evaluation re-runs are free |
| Effort setting | `LLM_EFFORT` (default `medium`) controls how much the model thinks |
| Rules baseline | $0 engine for demos and development |
| Scale to zero | Container App minimum replicas 0 |
| Small database tier | Burstable PostgreSQL; stop it when not in use |
| Budget alerts | Azure Cost Management budget (about $30 per month); AWS Budgets for Bedrock |
| Evaluation subsets | 30 development and 50 test contracts instead of all 510 CUAD contracts |

## 10. Deployment architecture (Azure)

```mermaid
flowchart LR
    Dev["Developer: push to main"] --> GHA["GitHub Actions<br/>test, build, deploy (OIDC)"]
    GHA --> ACR["Azure Container Registry"]
    ACR --> CA["Container App<br/>min 0 replicas"]
    User["Browser"] -->|HTTPS| CA
    User -.->|"sign-in (entra mode)"| ENTRA["Microsoft Entra ID"]
    CA --> PG[("PostgreSQL Flexible Server")]
    CA --> BLOB[("Blob Storage: contracts")]
    CA -->|managed identity| KV["Key Vault"]
    CA --> LA["Log Analytics"]
    CA -.->|optional| AZAI["Azure OpenAI · Foundry · Document Intelligence"]
    CA -.->|"optional (AWS)"| BR["Amazon Bedrock"]
```

Terraform specifics, variables and outputs are documented in `infra/terraform/README.md`; operating procedures are in
the [deployment runbook](08-deployment-runbook.md).

## 11. Known limitations (v1)

| Limitation | Impact | Mitigation or next step |
|---|---|---|
| English only | Non-English contracts are not reviewed reliably | Out of scope for v1 |
| Scanned PDFs need Azure AI Document Intelligence | Without it, scanned files are rejected | Configure OCR (free tier available) |
| DOCX page numbers come from page breaks saved in the file | May differ from the printed layout | Upload PDF when page numbers matter |
| BM25 can miss unusual wording | Clause reported Missing although present | Reviewer overrides with a reason; tune keywords; measure missing-clause accuracy |
| Missing-clause semantics (OD-01, OD-02) | Absence that is itself a red flag does not force High tier | Playbook v1.1 decision with Senior Counsel |
| Rules baseline is deliberately simple | Lower accuracy than the LLM | Used for demos and as the evaluation baseline |
| No redlines, obligations, approvals matrix or ERP integration | Not a full CLM | Phases 2–5 roadmap |
| Demo persona mode has no password | Anyone can act as any persona | Synthetic data only; Entra ID for real use |
