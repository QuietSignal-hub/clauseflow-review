# 01 — Project Charter: ClauseFlow Review

> **Fictional client.** Northfield Components Inc. is fictional. All contracts used are synthetic or come from the
> public CUAD dataset. No confidential documents are used.

| Field | Detail |
|---|---|
| Project | ClauseFlow Review: AI-assisted first-pass review of supplier contracts (first module of the ClauseFlow CLM platform) |
| Client (simulated) | Northfield Components Inc.: Legal and Procurement |
| Executive sponsor | CFO (simulated) |
| Business owner | Elena Torres, Senior Counsel (persona) |
| Functional consultant and solution builder | Jayesh |
| Charter version | 1.1: re-baselined schedule and updated to match the delivered design |
| Schedule | 4 weeks: Monday 9 November 2026 to Sunday 6 December 2026 (re-baselined from a 12 October start) |

## 1. Background

Northfield Components (fictional) is a mid-size industrial components manufacturer headquartered in Massachusetts.

| Attribute | Detail |
|---|---|
| Revenue | About $400M per year |
| Suppliers | About 900 active suppliers |
| Contract volume | About 1,200 new agreements and amendments per year (NDAs, MSAs, SOWs, supply agreements) |
| Legal team | 4 people: 1 senior counsel, 2 contract managers, 1 paralegal |
| Procurement | 15 buyers and category managers |
| Systems | SAP S/4HANA (ERP), Outlook, SharePoint; no CLM system |

The CFO has approved a CLM program for next fiscal year. Before committing to an enterprise CLM platform,
leadership wants a **proof of value**: evidence that AI-assisted review can cut review time without increasing risk.
ClauseFlow Review is that proof of value.

## 2. Problem statement

> Northfield's legal team spends most of its contract time on repetitive first-pass review of supplier paper,
> using undocumented standards. This creates a review backlog that delays procurement, produces inconsistent risk
> decisions between reviewers, and lets non-standard terms reach signature unnoticed.

| Root cause | Evidence (as described by the business) |
|---|---|
| No written playbook | Preferred and fallback positions live in senior counsel's head and old emails |
| Manual clause hunting | Reviewers read whole documents to find a handful of risk-bearing clauses |
| No triage | Low-risk and high-risk contracts sit in one shared queue for up to two weeks |
| No data | Nobody can say how long reviews take or which clauses cause the most negotiation |

## 3. Objectives (SMART)

| ID | Objective | Measure and target | Due |
|---|---|---|---|
| OBJ-1 | Document a versioned clause playbook for the 10 highest-risk clause types | Playbook v1.0 loaded in the system and signed off by Senior Counsel (simulated) | 15 Nov 2026 |
| OBJ-2 | Automate extraction of those 10 clause types | Micro-averaged extraction F1 of 0.80 or higher on the held-out CUAD test split (50 contracts) | 29 Nov 2026 |
| OBJ-3 | Flag deviations with a transparent risk score | 100% of findings show verbatim source text (or "Missing") plus the playbook rule applied | 29 Nov 2026 |
| OBJ-4 | Reduce first-pass review time | Median under 20 minutes per MSA in simulated UAT timing (baseline 60–90 minutes) | 29 Nov 2026 |
| OBJ-5 | Route contracts by risk | 100% of reviewed contracts get a Low / Medium / High tier and land in the right queue automatically | 22 Nov 2026 |

## 4. Scope

### 4.1 In scope (v1)

| Area | Included |
|---|---|
| Intake | Upload of PDF, DOCX or TXT contracts (up to 50 pages, 20 MB) with supplier, contract type, category and estimated value |
| Text extraction | Page-tagged text from digital files; OCR of scanned PDFs through Azure AI Document Intelligence when configured |
| AI review | Locate, extract (verbatim), verify, and classify 10 clause types against the playbook; deterministic risk score and tier |
| Engines | Rules baseline (offline, no AI cost) and LLM engines: Claude on Amazon Bedrock, Claude on Microsoft Foundry, Azure OpenAI |
| Workflow | Routing to contract-manager or senior-counsel queues; accept, override (with reason) or escalate each finding; complete as Approve or Negotiate |
| Evidence | Document viewer that highlights the exact clause text on the right page |
| Governance | Versioned playbook maintained by Counsel and Admin; append-only audit log of every AI output and human decision |
| Reporting | Markdown and PDF export with negotiation points; dashboard (tier mix, top deviations, review minutes, AI agreement rate) |
| Versions | Revised contract versions with a clause-by-clause comparison against the previous version |
| Quality | CUAD evaluation harness (rules baseline vs LLM), automated tests, 28 UAT scripts |
| Platform | Docker image, Azure Container Apps, PostgreSQL, Blob Storage, Key Vault, Entra ID, Terraform, GitHub Actions |

### 4.2 Out of scope (v1)

| Capability | Planned phase |
|---|---|
| Contract request intake and template authoring | Phase 2: Core platform |
| Multi-step approval matrix by value and risk | Phase 3: Workflow and obligations |
| Obligation and renewal tracking, amendments | Phase 3 |
| SAP and Salesforce integration; legacy contract migration | Phase 5: Integration and migration |
| Automated redline generation | Backlog (negotiation points are plain-language asks, not redlines) |
| E-signature; sell-side (customer) contracts; languages other than English | Backlog |

## 5. Success metrics

| Metric | Baseline | Target | How it is measured |
|---|---|---|---|
| First-pass review time per MSA | 60–90 minutes (business estimate) | Under 20 minutes | UAT timing (UAT-23) and the dashboard's average review minutes |
| Extraction F1, 10 clause types | Not measured | 0.80 or higher | `eval/` harness on the CUAD test split: **TBD after evaluation run** |
| Red-flag recall | Unknown | 0.85 or higher | Hand-labelled deviation levels on the test split: **TBD after evaluation run** |
| Findings with evidence | Not applicable | 100% | Automated tests and UAT-10 |
| Playbook documented and versioned | No | Yes: v1.0 published | Playbook page and version history |
| Reviewer agreement with AI flags | Not applicable | Tracked, no target in v1 | Dashboard: accepted ÷ (accepted + overridden) |
| Cloud spend | Not applicable | Azure under $30 per month; LLM spend within student credits | Azure budget alert; AWS Budgets |

## 6. Milestones

| Milestone | Target date | Exit criteria |
|---|---|---|
| M1 Discovery and design | Sun 15 Nov 2026 | Charter, BRD, process maps, SIPOC/RACI and playbook v1.0 signed off (simulated); repository live |
| M2 Working build | Sun 22 Nov 2026 | Upload-to-report flow works locally for all 10 clauses; reviewer workflow, exports, audit and dashboard in place |
| M3 Evaluation and UAT | Sun 29 Nov 2026 | CUAD evaluation published (baseline vs LLM) with failure analysis; all Must UAT scripts passed |
| M4 Launch | Sun 6 Dec 2026 | Azure demo URL live; demo video, README and case study published |

## 7. Deliverables

| Type | Deliverable |
|---|---|
| Functional | This document pack: charter, BRD, process maps, SIPOC/RACI, playbook, test strategy, UAT scripts, training guide, go-live checklist, RAID log |
| Technical | Solution design, API contract, application source code, evaluation harness, Terraform, CI/CD workflows, deployment runbook |
| Showcase | Live demo, 90-second video, README with results, case study |

## 8. Assumptions and constraints

| Type | Item |
|---|---|
| Assumption | CUAD contracts are representative enough of supplier agreements for a proof of value |
| Assumption | Senior counsel sign-off is role-played by the consultant and recorded as a simulated decision |
| Assumption | Contracts are in English; Northfield is the buyer (buy-side playbook) |
| Constraint | 10–12 hours per week of build time |
| Constraint | Student cloud credits only (Azure for Students; AWS student credits for Amazon Bedrock) |
| Constraint | No access to real Northfield contracts (fictional client) |

## 9. Top risks

Full list in the [RAID log](11-raid-log.md).

| ID | Risk | Mitigation |
|---|---|---|
| R-01 | The LLM invents clause text | Verbatim guardrail rejects any quote not found word for word; the clause is marked "Needs human check" |
| R-02 | Extraction accuracy below target | Tune on the development split only; publish honest results with failure analysis |
| R-08 | Student AWS account cannot use Claude models on Bedrock | Check model access first; the rules baseline and Azure-hosted engines remain available |
| R-13 | Reviewers over-trust the AI | Evidence-first screens; every finding needs a human decision; overrides need reasons |

## 10. Governance

| Item | Approach |
|---|---|
| Decision rights | Business rules and playbook: Senior Counsel. Architecture and delivery: Consultant. Go-live: CFO |
| Cadence | Weekly demo and status note at the end of each week (simulated steering) |
| Change control | Every change request is a GitHub issue labelled `change-request`, with impact noted before acceptance |
| Quality gates | M1 sign-off before build; Must UAT scripts passed and evaluation published before launch |

## 11. Sign-off (simulated)

These approvals are role-played by the consultant for portfolio purposes and are recorded as simulated decisions.

| Role | Name (persona) | Decision | Date |
|---|---|---|---|
| Executive sponsor | CFO, Northfield Components | Approved to start | 9 Nov 2026 |
| Business owner | Elena Torres, Senior Counsel | Approved: playbook v1.0 and business rules | |
| IT / Security | Alex Kim, IT Admin | Approved: architecture and security approach | |
| Functional consultant | Jayesh | Prepared | 9 Nov 2026 |
