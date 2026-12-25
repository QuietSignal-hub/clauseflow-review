# ClauseFlow Review — API Contract (v1)

The single source of truth for the HTTP API. The backend (`backend/app`), the React frontend (`frontend/`),
the UAT scripts, and the deployment config are all built against this document.

- Base path: `/api`. All bodies are JSON unless noted. IDs are UUID strings. Timestamps are ISO 8601 UTC strings.
- Errors: `{"detail": "human-readable message"}` (validation errors: FastAPI's `{"detail": [ ... ]}` with status 422).
- The built frontend is served by the same app at `/` (SPA fallback: any non-`/api` path returns `index.html`).
- Local ports: API `8000`; Vite dev server `5173` proxies `/api` to `http://127.0.0.1:8000`.

## 1. Authentication and roles

Roles: `Requester`, `Reviewer`, `Counsel`, `Admin`. A user may hold several roles.

| `AUTH_MODE` | How the caller is identified |
|---|---|
| `demo` (default) | Header `X-Demo-User: <email>` naming one of the seeded demo users below. Missing/unknown → `401`. |
| `entra` | Header `Authorization: Bearer <Microsoft Entra ID access token>`. App roles come from the token's `roles` claim. Users are created on first sign-in. |

Seeded demo users (AUTH_MODE=demo):

| Email | Display name | Roles | Persona |
|---|---|---|---|
| `marcus@northfield.example` | Marcus Reed | Requester | Procurement category manager |
| `priya@northfield.example` | Priya Shah | Reviewer | Contract manager |
| `elena@northfield.example` | Elena Torres | Counsel | Senior counsel, playbook owner |
| `alex@northfield.example` | Alex Kim | Admin | IT / platform admin |

Authorization rules:

| Action | Allowed roles |
|---|---|
| Upload contract / revised version | Requester, Reviewer, Admin |
| List / view contracts | everyone signed in |
| View a review, its pages, compare, export | Reviewer, Counsel, Admin |
| Decide on a finding, complete a review | Reviewer — only while the contract is **not** escalated and the AI tier is not High; Counsel — always |
| View / list playbook versions | everyone signed in |
| Publish a playbook version | Counsel, Admin |
| Audit log | Counsel, Admin |
| Dashboard | everyone signed in |

Forbidden → `403` with a `detail` that says why (for example "High-risk contracts are decided by Senior Counsel").

## 2. Enumerations

| Name | Values |
|---|---|
| Contract status | `processing`, `failed`, `in_review`, `escalated`, `approved`, `negotiate` |
| Queue | `contract_manager`, `senior_counsel` |
| Review status | `processing`, `ready`, `failed`, `completed` |
| Risk tier | `Low`, `Medium`, `High` |
| Deviation level | `D0` Compliant, `D1` Fallback, `D2` Non-standard, `D3` Red flag, `DM` Missing |
| Decision action | `accept`, `override`, `escalate` |
| Decision state | `pending`, `accepted`, `overridden`, `escalated` |
| Review outcome | `approve`, `negotiate` |
| Contract type | `MSA`, `Supply Agreement`, `SOW`, `NDA`, `Amendment`, `Other` |
| Category | `Direct materials`, `Indirect materials`, `Services`, `Logistics`, `IT & software`, `Other` |

Status flow: upload → `processing` → AI review done → `escalated` (AI tier High, queue `senior_counsel`) or `in_review`
(queue `contract_manager`) → a reviewer's `escalate` action moves it to `escalated` → completing the review sets
`approved` or `negotiate`. Uploading a revised version sets `processing` again. Any processing error sets `failed`.

## 3. Shared objects

```jsonc
// UserOut
{ "id": "uuid", "email": "priya@northfield.example", "display_name": "Priya Shah", "roles": ["Reviewer"] }

// ContractSummary
{
  "id": "uuid", "supplier_name": "Apex Precision Castings", "contract_type": "MSA",
  "estimated_value": 250000.0, "category": "Direct materials",
  "status": "in_review", "queue": "contract_manager",          // queue is null while processing/failed
  "risk_tier": "High", "risk_score": 63,                         // from the latest AI review; null until ready
  "latest_version_no": 1, "latest_review_id": "uuid",            // latest_review_id null until a review exists
  "outcome": null,                                               // "approve" | "negotiate" once completed
  "uploaded_by": UserOut, "created_at": "...", "updated_at": "..."
}

// ContractDetail = ContractSummary plus:
{
  "outcome_notes": "string or null",
  "versions": [ DocumentVersionOut ]                              // newest first
}

// DocumentVersionOut
{
  "id": "uuid", "version_no": 1, "filename": "apex-msa.pdf", "page_count": 9,
  "size_bytes": 48213, "sha256": "hex", "uploaded_at": "...", "uploaded_by": UserOut,
  "review": { "id": "uuid", "status": "ready", "risk_tier": "High", "risk_score": 63, "error": null } // or null
}

// PlaybookRule
{ "preferred": "text", "fallback": "text", "red_flag": "text" }

// DecisionOut
{
  "id": "uuid", "action": "override", "reason": "Sole-source supplier; counsel approved 6-month cap.",
  "override_level": "D1",                                        // only for override, else null
  "decided_by": UserOut, "decided_at": "..."
}

// FindingOut
{
  "id": "uuid", "clause_code": "C1", "clause_name": "Limitation of liability", "weight": 5,
  "deviation_level": "D3",                                       // the AI's level
  "severity": 3,
  "rationale": "plain-language explanation",
  "negotiation_point": "what to ask the supplier for (may be empty)",
  "source_text": "verbatim clause text or null", "page_no": 7, "confidence": 0.86,
  "verified": true,                                              // quote found word-for-word in the contract
  "needs_human_check": false,                                    // unverified quote or confidence < 0.6
  "playbook_rule": PlaybookRule,
  "decision_state": "pending",
  "effective_level": "D3",                                       // override_level if overridden, else deviation_level
  "decisions": [ DecisionOut ]                                   // oldest first
}

// ReviewOut
{
  "id": "uuid", "contract_id": "uuid", "document_version_id": "uuid", "version_no": 1,
  "supplier_name": "...", "contract_type": "MSA", "contract_status": "in_review",
  "status": "ready", "error": null,
  "risk_score": 63, "risk_tier": "High",                         // AI result, never changed afterwards
  "final_risk_score": 41, "final_risk_tier": "Medium",           // recomputed from effective levels
  "engine": "llm",                                               // "llm" | "baseline"
  "model_version": "bedrock:anthropic.claude-opus-5-5",
  "prompt_versions": ["extract_v1", "classify_v1"],
  "playbook_version": "1.0",
  "page_count": 9,
  "started_at": "...", "completed_at": "... or null",            // AI processing window
  "first_opened_at": "... or null", "decided_at": "... or null", // human review window
  "outcome": null, "outcome_notes": null, "decided_by": null,
  "has_previous_version": false,
  "permissions": { "can_decide": true, "can_complete": false, "can_export": true },
  "findings": [ FindingOut ]                                     // sorted: severity desc, then weight desc
}
```

`can_complete` is true only when the caller may decide **and** every finding is `accepted` or `overridden`.

## 4. Endpoints

### Public

| Method | Path | Response |
|---|---|---|
| GET | `/api/health` | `{"status": "ok"}` |
| GET | `/api/config` | `ConfigOut` (below) |
| GET | `/api/demo-users` | `[UserOut]` — `404` unless `AUTH_MODE=demo` |

```jsonc
// ConfigOut
{
  "app_version": "1.0.0", "auth_mode": "demo",
  "llm_provider": "baseline",                       // baseline | fake | bedrock | foundry | azure_openai
  "engine_label": "Rules baseline (no AI)",         // e.g. "Claude on Amazon Bedrock (anthropic.claude-opus-5-5)"
  "entra": null,                                     // or { "tenant_id", "client_id", "api_scope" }
  "max_upload_mb": 20, "max_pages": 50,
  "contract_types": ["MSA", "..."], "categories": ["Direct materials", "..."]
}
```

### Signed in

| Method | Path | Notes |
|---|---|---|
| GET | `/api/me` | `UserOut` |
| POST | `/api/contracts` | `multipart/form-data`: `file` (PDF, DOCX or TXT), `supplier_name` (1–200 chars), `contract_type`, `category`, `estimated_value` (number ≥ 0). → `202 ContractDetail` with status `processing`. Errors: `400` unsupported/corrupt file, `413` over size limit, `422` missing fields, over 50 pages, or no extractable text. |
| GET | `/api/contracts` | Query (all optional): `tier`, `status`, `queue`, `supplier` (case-insensitive substring). → `[ContractSummary]` newest first (max 200). |
| GET | `/api/contracts/{id}` | `ContractDetail` |
| POST | `/api/contracts/{id}/versions` | `multipart/form-data`: `file`. → `202 ContractDetail`. Same file errors as upload. |
| GET | `/api/reviews/{id}` | `ReviewOut`. The first GET by a Reviewer or Counsel sets `first_opened_at`. |
| GET | `/api/reviews/{id}/pages` | `{"pages": [{"page_no": 1, "text": "..."}]}` — extracted text used by the document viewer. |
| GET | `/api/reviews/{id}/compare` | `CompareOut` against the previous version's review; `404` if none. |
| POST | `/api/findings/{id}/decision` | Body `DecisionIn`. → `FindingOut`. |
| POST | `/api/reviews/{id}/complete` | Body `{"outcome": "approve" or "negotiate", "notes": "optional"}` → `ReviewOut`. `409` if any finding is still `pending` or `escalated`. |
| GET | `/api/reviews/{id}/export?format=md` | File download (`text/markdown`), or `format=pdf` (`application/pdf`). |
| GET | `/api/playbook` | Current `PlaybookOut`. |
| GET | `/api/playbook/versions` | `[PlaybookVersionSummary]` newest first. |
| GET | `/api/playbook/versions/{id}` | `PlaybookOut` |
| POST | `/api/playbook/versions` | Body `PublishPlaybookIn` → `201 PlaybookOut` (becomes current). `409` duplicate `version_label`; `422` duplicate clause codes or weight outside 1–5. |
| GET | `/api/audit` | Query: `entity_type`, `entity_id`, `limit` (default 100, max 500). → `[AuditEventOut]` newest first. |
| GET | `/api/dashboard` | `DashboardOut` |

```jsonc
// DecisionIn
{ "action": "accept" }
{ "action": "override", "override_level": "D1", "reason": "required, non-empty" }
{ "action": "escalate", "reason": "optional" }
// Errors: 422 "Enter a reason to override" (missing reason), 422 missing override_level,
//         403 role/tier rules, 409 review already completed, 400 Counsel trying to escalate.

// CompareOut
{
  "previous_review_id": "uuid", "previous_version_no": 1,
  "rows": [ { "clause_code": "C1", "clause_name": "...", "previous_level": "D3", "current_level": "D1",
              "change": "improved" } ]                     // improved | worsened | unchanged
}

// PlaybookClauseOut
{ "id": "uuid", "code": "C1", "name": "Limitation of liability", "weight": 5, "definition": "...",
  "keywords": ["..."], "cuad_categories": ["Cap On Liability"],
  "preferred": "...", "fallback": "...", "red_flag": "..." }

// PlaybookOut
{ "id": "uuid", "version_label": "1.0", "notes": "...", "published_at": "...",
  "published_by": UserOut or null, "is_current": true, "clauses": [PlaybookClauseOut] }

// PlaybookVersionSummary
{ "id": "uuid", "version_label": "1.0", "notes": "...", "published_at": "...",
  "published_by": UserOut or null, "is_current": true, "clause_count": 10, "review_count": 4 }

// PublishPlaybookIn
{ "version_label": "1.1", "notes": "Raised insurance minimum",
  "clauses": [ { "code", "name", "weight", "definition", "keywords", "cuad_categories",
                 "preferred", "fallback", "red_flag" } ] }

// AuditEventOut
{ "id": "uuid", "occurred_at": "...", "user": UserOut or null,   // null = system (AI pipeline)
  "entity_type": "contract | review | finding | playbook", "entity_id": "uuid",
  "event_type": "contract.uploaded", "payload": { } }

// DashboardOut
{
  "totals": { "contracts": 12, "awaiting_review": 5, "escalated": 2, "completed": 5 },
  "by_tier": [ { "tier": "Low", "count": 3 }, { "tier": "Medium", "count": 4 }, { "tier": "High", "count": 5 } ],
  "by_status": [ { "status": "in_review", "count": 3 } ],
  "top_deviations": [ { "clause_code": "C3", "clause_name": "Auto-renewal", "count": 7 } ],  // effective D2/D3/DM, top 10
  "avg_review_minutes": 14.5,          // first_opened_at → decided_at over completed reviews; null if none
  "ai_agreement_rate": 0.82,           // accepted ÷ (accepted + overridden) over latest decisions; null if none
  "reviews_by_week": [ { "week_start": "2026-11-16", "count": 4 } ]
}
```

Audit event types: `contract.uploaded`, `contract.version_uploaded`, `review.started`, `review.ai_finding`,
`review.ready`, `review.failed`, `review.opened`, `finding.decision`, `review.completed`, `playbook.published`.
The audit table is append-only.
