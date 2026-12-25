# 13. Code Walkthrough and Study Guide

A guided tour of the codebase, written so you can explain every part of it in an interview.
Read it with the code open. Each stop names the file, what it does, and the question an interviewer
is likely to ask about it.

## 1. The 60-second version

> "A contract is uploaded. The backend extracts its text and, for each of the ten clauses in the playbook,
> finds the few most relevant passages with BM25 keyword search. The engine (Claude, or a rules baseline)
> quotes the clause. Code checks that the quote really appears word for word in the contract, which
> catches hallucinations. Then the engine compares the clause with the playbook's preferred, fallback and
> red-flag positions. A deterministic formula turns the ten results into a risk score and tier. High risk
> goes to Senior Counsel, everything else to a contract manager, and a person decides every flag.
> Everything is audited."

## 2. Request flow, end to end

```mermaid
sequenceDiagram
    participant UI as React app
    participant API as FastAPI router
    participant SVC as services/contracts.py
    participant BG as services/reviews.py (background)
    participant ENG as engine/pipeline.py
    participant DB as Database
    UI->>API: POST /api/contracts (file + metadata)
    API->>SVC: create_contract()
    SVC->>SVC: validate, parse pages (parsing.py)
    SVC->>DB: contract, version, pages, review (processing), audit
    API-->>UI: 202 Accepted (status processing)
    API->>BG: run_review(review_id) after the response
    BG->>ENG: review_pages(pages, playbook clauses, engine)
    ENG-->>BG: findings + risk score + tier
    BG->>DB: findings, tier, routing, audit events
    UI->>API: GET /api/contracts/{id} (polls every 2 s)
```

## 3. Stops on the tour (backend)

| # | File | What it does | Likely interview question |
|---|---|---|---|
| 1 | `playbook/playbook_v1.yaml` | The business rules as data: 10 clauses, weights, positions, keywords, `when_missing` | "Why is the playbook data, not code?" Legal can change policy without a deploy; every review records the version used (ADR-03). |
| 2 | `backend/app/parsing.py` | PDF (pypdf), DOCX (reads the XML directly), TXT; splits text into overlapping chunks | "Why overlap?" So a clause on a chunk boundary is not cut in half. |
| 3 | `backend/app/retrieval.py` | BM25 ranking with a phrase bonus; no keyword hit means the clause is reported missing with no AI call | "Why not a vector database?" Ten curated clause types do not need one. BM25 is free and deterministic, and the eval measures whether recall is good enough (ADR-09). |
| 4 | `backend/app/engine/llm_engine.py` + `prompts/*.txt` | Two small AI steps: extract (quote verbatim), then classify (D0-D3) | "Why two steps?" Each step can be tested and measured separately, and a failure is easy to locate (ADR-02). |
| 5 | `backend/app/llm/claude.py` | Claude via the official Anthropic SDK (Bedrock or Foundry); schema-constrained JSON; effort setting; refusal fallback | "How do you guarantee valid JSON?" Structured outputs: the model is constrained to the JSON schema in `llm/base.py`, and Pydantic validates it again. |
| 6 | `backend/app/verify.py` | The hallucination guardrail: the quote must exist in the document (whitespace and quote-style normalized) | "How do you handle hallucinations?" A fabricated quote is rejected and flagged "Needs human check", and is never classified. The page number comes from our search, not the model. |
| 7 | `backend/app/engine/baseline.py` | Rules engine: sentence scoring and regex rules per clause | "Why a baseline?" To prove the AI adds value. "Beats a keyword baseline by X F1" is a measurable claim. It also runs the app offline for free. |
| 8 | `backend/app/scoring.py` | Severity × weight formula and tier rules | "Why doesn't the AI pick the risk tier?" Scoring must be transparent, repeatable and auditable, so it's plain code (ADR-04). |
| 9 | `backend/app/engine/pipeline.py` | Orchestrates locate → extract → verify → classify → score; clauses run in parallel threads | "What if one clause fails?" The whole review fails visibly instead of showing a partial report. |
| 10 | `backend/app/policy.py` | Routing and permission rules in one place | "Where are your business rules?" Here: High → Senior Counsel; Reviewers cannot decide High or escalated contracts. |
| 11 | `backend/app/services/decisions.py` | Accept / override (reason required) / escalate; completion gate | "How do you keep a human in the loop?" Every flag needs a decision; the review cannot be completed until all are decided. |
| 12 | `backend/app/orm.py` + `backend/migrations/` | Tables, Alembic migration, append-only audit trigger, Power BI views | "How is the audit log protected?" The ORM refuses updates, and a database trigger blocks UPDATE and DELETE. |
| 13 | `backend/app/auth.py` | Demo personas, or Microsoft Entra ID tokens with app roles | "How does sign-in work in production?" The app validates the JWT signature, audience and issuer, and reads roles from the token. |
| 14 | `eval/` | CUAD harness: precision, recall and F1 per clause; classification vs hand labels | "How do you know it works?" Measured on a held-out test set that is never used for tuning, against the baseline. |

## 4. Stops on the tour (frontend, `frontend/src/`)

| File | What it does |
|---|---|
| `api/client.ts`, `api/hooks.ts` | One API client (adds sign-in headers, turns errors into readable messages) plus React Query hooks that poll while a contract is processing |
| `auth/` | Persona picker in demo mode; MSAL (Microsoft sign-in) in Entra mode, loaded only when needed |
| `pages/review/ReviewPage.tsx` | The main reviewer workspace: findings on the left, document viewer on the right |
| `lib/highlight.ts` | Finds the quoted clause in the page text despite line breaks and curly quotes, then highlights it |
| `pages/review/DecisionControls.tsx` | Accept / Override / Escalate, with "Enter a reason to override" validation |
| `lib/levels.ts` | One place for level and tier names and colors |

## 5. Design decisions to be ready for

1. **Provider-agnostic AI layer.** `LLMProvider.complete_json()` is the only thing the engine needs. Claude on
   Bedrock, Claude on Microsoft Foundry, Azure OpenAI and a fake for tests all implement it.
2. **Cost control.** Locate before calling the model, send three passages instead of the whole contract,
   cache replies by prompt hash (`llm/cache.py`), and require `--yes` before any paid evaluation run.
3. **Trust.** Evidence first: every flag shows the source text and page, and the UI highlights it in the document.
4. **Frozen AI score vs final score.** The AI's result is never edited. Reviewer overrides produce a
   separate "final" score, so you can measure AI accuracy (the dashboard's agreement rate).
5. **Missing clauses.** `when_missing: compliant` handles clauses where absence is the preferred position
   (no liquidated damages). Open decisions OD-01 and OD-02 in the BRD are real questions for Senior Counsel.

## 6. How to practise

- Run `.venv/bin/pytest -q` and read three tests: `test_api_reviews.py::test_reviewer_cannot_decide_high_risk`,
  `test_pipeline_llm.py::test_hallucinated_quote_is_rejected_and_never_classified`, and
  `test_baseline.py::test_sample_contracts`. Each one is a business rule written as code.
- Change one playbook threshold (for example the insurance minimum) in the app as Elena, upload a contract,
  and explain why the rules baseline did not change its answer but the LLM engine would.
- Add clause C11 (for example indemnification) to the playbook YAML, write a baseline rule and a test,
  and see it flow through the UI. That's the exercise that proves you can extend it.
