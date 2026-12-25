# 02 — Business Requirements Document (BRD): ClauseFlow Review

> **Fictional client.** Northfield Components Inc. is fictional. Requirements are written as they would be for a real
> client engagement, with simulated stakeholder sign-off.

| Field | Detail |
|---|---|
| Version | 1.1: updated to match the delivered design |
| Business owner | Elena Torres, Senior Counsel (persona) |
| Author | Jayesh, Functional Consultant |
| Related | [Charter](01-project-charter.md) · [Process maps](03-process-maps.md) · [Playbook](05-clause-playbook.md) · [Solution design](06-solution-design.md) · [API contract](design/api-contract.md) · [UAT scripts](uat/uat-scripts.csv) |

## 1. Purpose

This BRD defines what ClauseFlow Review must do for Northfield's legal and procurement teams: the business rules, the
functional and non-functional requirements, and the acceptance criteria used in UAT. Section 7 traces every requirement
to the design element that delivers it and to the tests that prove it.

## 2. Stakeholders and personas

| Persona (demo user) | Role in the app | Goals | Pain today | Needs from ClauseFlow |
|---|---|---|---|---|
| **Marcus Reed**, Procurement Category Manager | Requester | Know within a day whether a supplier's paper is acceptable | Contracts disappear into the legal inbox for up to two weeks | Simple upload, visible status, plain-language outcome and negotiation asks |
| **Priya Shah**, Contract Manager | Reviewer | Find the liability, termination and renewal language fast and decide | Reads every contract end to end; distrusts black-box AI | Every flag backed by the exact clause text and page; fast accept or override |
| **Elena Torres**, Senior Counsel | Counsel | Spend her time only on high-risk contracts; consistent policy | Gets pulled into routine questions by email; policy is undocumented | Automatic escalation of high-risk contracts; versioned, auditable playbook |
| **Alex Kim**, IT / Platform Admin | Admin | A secure, low-cost platform that IT can support | No system to govern | Role-based access, audit trail, infrastructure as code, budget alerts |
| CFO (executive sponsor) | none (reports) | Proof of value before buying an enterprise CLM | No data on review time or risk | Dashboard of review time, risk mix and AI agreement |

## 3. Business rules

| ID | Rule |
|---|---|
| BR-01 | **Deviation levels.** Each playbook clause gets one level: D0 Compliant (matches the preferred position, 0 points), D1 Fallback (within the acceptable fallback, 1 point), D2 Non-standard (outside fallback but not a red flag, 2 points), D3 Red flag (matches a red-flag condition, 3 points), DM Missing (expected clause not found: 3 points if the clause weight is 4 or more, otherwise 2). |
| BR-02 | **Missing clauses.** Each playbook clause has a `when_missing` setting. `flag` (default): a clause that is not found is reported as DM Missing. `compliant`: absence is the preferred position, so the clause is treated as compliant. In playbook v1.0 only C10 Liquidated damages is `compliant` (no LD clause means Northfield pays none). See open decision OD-01. |
| BR-03 | **Risk score (0–100).** `risk_score = 100 × Σ(severity × weight) ÷ Σ(3 × weight)` over every clause in the playbook version used, rounded to the nearest whole number. Computed in code, never by the AI. |
| BR-04 | **Risk tier.** High: score 50 or more, **or** any D3 on a clause with weight 4 or more. Medium: score 25–49, **or** any D3 on a clause with weight 3 or less. Low: score under 25 and no D3. |
| BR-05 | **Routing.** After the AI review, a High-tier contract gets status `escalated` and goes to the senior counsel queue. Low and Medium contracts get status `in_review` and go to the contract manager queue. |
| BR-06 | **Escalation.** A Reviewer may escalate any finding. The contract moves to `escalated` and the senior counsel queue, and the Reviewer can no longer decide on it. |
| BR-07 | **Decision rights.** Reviewers decide findings only on contracts that are not escalated and whose AI tier is not High. Counsel can decide any contract. Requesters and Admins cannot decide findings. |
| BR-08 | **Overrides.** Overriding a finding requires the corrected deviation level and a non-empty reason. |
| BR-09 | **Completion gate.** A review can be completed only when every finding is accepted or overridden (none pending or escalated). The outcome is Approve or Negotiate, with optional notes. Completion sets the contract status to `approved` or `negotiate`. |
| BR-10 | **AI result is immutable.** The AI's levels, score and tier are never changed. A *final* score and tier are recalculated from the effective levels (the override level where overridden, otherwise the AI level). |
| BR-11 | **Needs human check.** A finding is marked "Needs human check" when the AI's quote cannot be found word for word in the contract (the quote is rejected) or when extraction confidence is below 0.6. |
| BR-12 | **Role permissions.** As in the [API contract](design/api-contract.md#1-authentication-and-roles): Requesters, Reviewers and Admins upload; Reviewers, Counsel and Admins view reviews and export; Counsel and Admins publish playbook versions and view the audit log; everyone signed in sees contracts, the playbook and the dashboard. |
| BR-13 | **Upload limits.** PDF, DOCX or TXT; up to 20 MB and 50 pages. Supplier name, contract type, category and estimated value are required. |
| BR-14 | **Playbook versioning.** Publishing creates a new version and makes it current. Versions are never edited. Every review records the version it used, and earlier reviews keep theirs. Version labels are unique; weights are 1–5; clause codes are unique within a version. |
| BR-15 | **Revised versions.** A revised file creates a new document version and a new review; earlier versions and reviews are kept. The comparison labels each clause improved, worsened or unchanged by severity. |

**Worked examples of BR-03 and BR-04** (playbook v1.0 weights add up to 36, so the maximum is 108 points):

| Findings (all other clauses D0) | Points | Score | Tier | Why |
|---|---|---|---|---|
| C4 D1, C7 D1 | 2 + 3 = 5 | 5 | Low | Under 25, no D3 |
| C6 D3, C9 D2, C4 D1 | 9 + 6 + 2 = 17 | 16 | Medium | D3 on a weight-3 clause |
| C1 D3, C4 D1, C8 DM | 15 + 2 + 6 = 23 | 21 | **High** | D3 on a weight-5 clause overrides the low score |
| Every clause D2 | 72 | 67 | High | Score of 50 or more |

## 4. Functional requirements

Priority uses MoSCoW: Must, Should, Could, Won't (this release). FR-17 to FR-19 were added during design.

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| FR-01 | Users can upload a supplier contract as PDF, DOCX or TXT, up to 20 MB and 50 pages | Must | A valid file is accepted and the contract shows `processing`. Larger files, longer files and other types are rejected with a message naming the limit or the allowed types, and nothing is saved. *(TXT added so CUAD files can be reviewed directly.)* |
| FR-02 | Users enter supplier name, contract type, category and estimated value on upload | Must | Missing fields produce field-level messages and nothing is saved |
| FR-03 | The system extracts text with page numbers from digital PDFs, DOCX and TXT, and from scanned PDFs through OCR | Must | Every finding with source text shows a page number. Scanned PDFs are read through Azure AI Document Intelligence when it is configured; otherwise the upload is rejected with a clear "no text found" message |
| FR-04 | For each clause in the current playbook (10 in v1.0) the system extracts the clause or reports it missing | Must | The review lists every playbook clause exactly once |
| FR-05 | Each extracted clause includes verbatim source text, page number and a confidence score | Must | The quote matches the contract word for word (ignoring whitespace and quote style); the page comes from the system's own search |
| FR-06 | The system classifies each clause D0–D3 or DM with a plain-language rationale | Must | Every finding has a level and a rationale; findings other than D0 include a negotiation point where one applies |
| FR-07 | The system calculates the risk score and assigns a tier using BR-03 and BR-04 | Must | Scores and tiers match the worked examples in Section 3 |
| FR-08 | The review report groups findings by severity, with source text and a link to the highlighted clause | Must | Worst findings first; clicking a page reference opens the document viewer with the clause highlighted |
| FR-09 | Reviewers can accept a finding, override it (corrected level plus reason) or escalate it | Must | Overriding without a reason shows "Enter a reason to override" and saves nothing |
| FR-10 | Every AI output and reviewer decision is written to an append-only audit log with user (or System) and timestamp | Must | The audit log shows upload, AI findings, decisions and completion for a contract; events cannot be edited or deleted |
| FR-11 | Counsel and Admins create new playbook versions; each review records the playbook version used | Must | Publishing v1.1 leaves earlier reviews on v1.0; new reviews use v1.1 |
| FR-12 | Users can export a review as Markdown or PDF, including negotiation points | Should | The export includes score, tier, findings, source text, decisions and negotiation points |
| FR-13 | Findings with confidence below 0.6, or whose quote failed verification, are labelled "Needs human check" | Should | The label is visible on the finding and in the export |
| FR-14 | A dashboard shows reviews by tier, most frequent deviations, average review time and AI agreement rate | Should | Values match the reviews completed in UAT |
| FR-15 | Users can upload a revised version and compare deviations against the prior version | Could | The comparison shows each clause as improved, worsened or unchanged |
| FR-16 | The system generates suggested redline language | Won't | Not built. Negotiation points are plain-language asks, not redlines |
| FR-17 | Reviewers complete a review with outcome Approve or Negotiate and notes | Must | Blocked while any finding is pending or escalated (BR-09); the Requester sees the outcome |
| FR-18 | The system shows a final score and tier recalculated from reviewer decisions, next to the frozen AI result | Should | Overriding a D3 to D1 lowers the final score; the AI score is unchanged |
| FR-19 | Contracts are listed with filters for tier, status, queue and supplier, including a "My queue" view per role | Must | Priya's queue shows contract-manager contracts; Elena's shows escalated and High contracts |

## 5. Non-functional requirements

| ID | Category | Requirement | How it is verified |
|---|---|---|---|
| NFR-01 | Performance | A 20-page contract is processed end to end in under 90 seconds with an LLM engine (clauses run in parallel) | Timed upload of a 20-page CUAD contract |
| NFR-02 | Accuracy | Extraction micro-F1 of 0.80 or higher; red-flag recall of 0.85 or higher | `eval/` harness on the held-out test split: **TBD after evaluation run** |
| NFR-03 | Explainability | 100% of findings show source text (or "Missing"), the playbook rule applied and a rationale | API tests; UAT-10 |
| NFR-04 | Security | Microsoft Entra ID sign-in with app roles in Azure; role checks enforced by the API, not only the UI. Demo personas are for local and demo use only | API authorization tests; UAT-18, UAT-19, UAT-27 |
| NFR-05 | Data protection | TLS in transit; encryption at rest; secrets in Azure Key Vault through managed identity; no secrets in the repository | Go-live checklist |
| NFR-06 | Auditability | The audit log is append-only | API tests; UAT-27 |
| NFR-07 | Availability | Demo environment available on demand; scales to zero when idle (a short cold start is acceptable) | Go-live checklist |
| NFR-08 | Cost | Azure spend under $30 per month with a budget alert; LLM spend tracked per provider | Azure and AWS budget alerts |
| NFR-09 | Usability | A new reviewer completes a review without training in under 20 minutes | UAT-23 |
| NFR-10 | Maintainability | Backend test coverage of 70% or more enforced in CI; infrastructure defined as code; prompts versioned | CI pipeline |
| NFR-11 | Portability *(added)* | The review engine and LLM provider are switched by configuration (`LLM_PROVIDER`) with no code change | Engine switch in the runbook; `/api/config` shows the engine |
| NFR-12 | Accessibility *(added)* | Tiers and levels are shown as text labels, not colour alone; all actions work from the keyboard | Manual accessibility checks ([test strategy](07-test-strategy.md#8-accessibility-and-manual-checks)) |

## 6. User stories

**US-01 Upload a contract** (FR-01, FR-02)
As a category manager, I want to upload a supplier contract with basic details so that legal can review it without email back-and-forth.
- *Given* I am signed in as a Requester, *when* I upload a valid PDF under 20 MB with all required metadata, *then* the contract is saved and shows "Processing".
- *Given* I upload a file over 20 MB or of an unsupported type, *then* I see an error naming the limit and nothing is saved.

**US-02 See flagged clauses with evidence** (FR-04 to FR-08)
As a contract manager, I want to see each risky clause with its exact source text so that I can trust and verify the flag.
- *Given* processing is complete, *when* I open the review, *then* I see every playbook clause with a level, rationale, source text and page number.
- *Given* a clause was not found, *then* it shows "Missing" with the expected playbook position.

**US-03 Override a flag** (FR-09, FR-10)
As a contract manager, I want to override an incorrect flag with a reason so that the final decision reflects my judgment.
- *Given* I override a flag, *when* I submit without a reason, *then* I see "Enter a reason to override" and nothing is saved.
- *Given* I submit a reason and a corrected level, *then* the decision, reason, user and time appear in the finding history and the audit log.

**US-04 Escalate high-risk contracts** (FR-07, BR-05, BR-06)
As senior counsel, I want high-risk contracts routed to me automatically so that I only spend time where it matters.
- *Given* a contract has a D3 on a clause with weight 4 or more, *then* its tier is High, its status is Escalated and it appears in my queue.
- *Given* a reviewer escalates a finding, *then* the contract moves to my queue and the reviewer can no longer decide it.

**US-05 Maintain the playbook** (FR-11)
As senior counsel, I want to update playbook positions with version history so that policy changes are auditable.
- *Given* I edit a clause position and publish, *then* a new version is created and becomes current, and earlier reviews still reference the version they used.

**US-06 Complete a review** (FR-17)
As a contract manager, I want to record a final outcome so that procurement knows whether to sign or negotiate.
- *Given* every finding is accepted or overridden, *when* I complete the review as Negotiate with notes, *then* the contract status is Negotiate and the Requester sees the notes.
- *Given* a finding is still pending, *then* completion is blocked with a message saying how many findings still need a decision.

**US-07 Compare a revised version** (FR-15)
As a contract manager, I want to see what changed when the supplier sends revised paper so that I review only what moved.
- *Given* a revised version has been reviewed, *when* I open the comparison, *then* each clause shows its previous and current level and whether it improved, worsened or stayed the same.

**US-08 Show the value** (FR-14)
As the CFO, I want a dashboard of review volume, risk mix, review time and AI agreement so that I can judge the proof of value.
- *Given* reviews have been completed, *when* I open the dashboard, *then* I see the tier mix, top deviating clauses, average review minutes and AI agreement rate.

**US-09 Audit a decision** (FR-10)
As senior counsel, I want a tamper-evident history of what the AI said and what people decided so that I can defend any decision.
- *Given* a contract has been reviewed, *when* I filter the audit log by that contract, *then* I see every AI finding and human decision with who and when, and there is no way to edit or delete events.

## 7. Requirements traceability matrix

Design elements are API endpoints from the [API contract](design/api-contract.md) and modules under `backend/app/`.
Automated test areas refer to `backend/tests/`, the frontend unit tests and the `eval/` harness.

| Requirement | Design element | Automated test area | UAT |
|---|---|---|---|
| FR-01 | `POST /api/contracts`, `POST /api/contracts/{id}/versions`; `parsing.py` (file types, page count) | API: upload validation (type, size, pages) | UAT-01, 03, 04, 05 |
| FR-02 | `POST /api/contracts` form fields; Upload screen (S1) | API: required metadata (422) | UAT-01, 02 |
| FR-03 | `parsing.py` (PDF, DOCX, TXT with page numbers); `ocr.py` (Azure AI Document Intelligence, optional) | Unit: parsing and page numbering | UAT-06 |
| FR-04 | Review pipeline over the current playbook (`playbook.py`, `playbook/playbook_v1.yaml`); locate step `retrieval.py` | Unit: pipeline per clause; Eval: extraction F1, missing-clause accuracy | UAT-07, 13 |
| FR-05 | `verify.py` (verbatim match and page); `GET /api/reviews/{id}` | Unit: verification | UAT-10 |
| FR-06 | Classification step: `prompts/classify_v1.txt` with an LLM provider (`llm/`), or the rules baseline | Unit: baseline rules; Eval: classification accuracy, red-flag recall | UAT-11, 12 |
| FR-07 | `scoring.py` | Unit: scoring and tiering | UAT-07, 08, 09 |
| FR-08 | `GET /api/reviews/{id}`, `GET /api/reviews/{id}/pages`; Review (S3) and document viewer (S4) | Frontend unit: highlighting | UAT-10 |
| FR-09 | `POST /api/findings/{id}/decision` | API: decisions, validation, role and tier rules | UAT-15, 16, 17 |
| FR-10 | `audit.py`; `GET /api/audit` | API: audit events written; no update or delete | UAT-16, 27 |
| FR-11 | `GET /api/playbook`, `GET` and `POST /api/playbook/versions` | API: publish and versioning | UAT-26 |
| FR-12 | `GET /api/reviews/{id}/export?format=md` or `pdf` | API: exports | UAT-24 |
| FR-13 | `verify.py`; confidence threshold (`LOW_CONFIDENCE_THRESHOLD`) | API: guardrail with the fake provider | UAT-14 |
| FR-14 | `GET /api/dashboard`; Dashboard (S6) | API: dashboard aggregates | UAT-28 |
| FR-15 | `POST /api/contracts/{id}/versions`; `GET /api/reviews/{id}/compare` | API: version comparison | UAT-25 |
| FR-16 | Not built (Won't) | — | — |
| FR-17 | `POST /api/reviews/{id}/complete` | API: completion gate | UAT-20, 21, 22 |
| FR-18 | `final_risk_score` and `final_risk_tier` in `ReviewOut`; `scoring.py` | Unit: scoring over effective levels | UAT-16 |
| FR-19 | `GET /api/contracts?tier=&status=&queue=&supplier=`; Contract list (S2) | API: list filters | UAT-07, 08, 09 |
| BR-05, BR-06 | Contract `status` and `queue` set after review and on escalation | API: routing | UAT-08, 09, 17 |
| BR-07, BR-12 | `auth.py` (demo personas or Entra ID roles); role checks on each endpoint | API: 403 cases per role | UAT-18, 19, 26, 27 |
| NFR-01 | Parallel clause processing (`REVIEW_WORKERS`) | — (timed manually) | UAT-01 (timing recorded) |
| NFR-02 | `eval/` harness on CUAD | Eval | — |
| NFR-03 | `verify.py`; `playbook_rule` on every finding | API | UAT-10 |
| NFR-05, NFR-07, NFR-08 | `infra/terraform` (Key Vault, managed identity, scale to zero, budget) | CI: `terraform validate` | [Go-live checklist](10-go-live-checklist.md) |
| NFR-06 | `audit.py` (insert only) | API | UAT-27 |
| NFR-09 | Review screen design | — | UAT-23 |
| NFR-10 | GitHub Actions coverage gate | CI | — |
| NFR-11 | `LLM_PROVIDER` setting; `llm/` provider layer | Unit: provider selection | — |

## 8. Open decisions

| ID | Decision needed | Owner | Proposed resolution | Status |
|---|---|---|---|---|
| OD-01 | For C2 Termination for convenience, C8 Audit rights and C9 Insurance, the playbook's red flag *is* the absence of the clause ("no right", "no obligation"). Today a missing clause is DM, which does not force High routing the way a D3 on a weight-4 clause does. A supplier MSA with no termination-for-convenience right can therefore land in the contract manager queue. | Elena Torres (Senior Counsel) | Add a third `when_missing` value, `red_flag`, that scores absence as D3, and set it on C2, C8 and C9 in playbook v1.1. Until then, reviewers escalate manually. | Open: see [RAID I-01](11-raid-log.md#3-issues) |
| OD-02 | C3 Auto-renewal: a contract with no renewal clause simply expires, which matches the preferred position ("no auto-renewal"), but C3 is configured `when_missing: flag`. | Elena Torres | Set C3 to `when_missing: compliant` in v1.1 after counsel confirms no evergreen wording elsewhere | Open: [RAID I-02](11-raid-log.md#3-issues) |
| OD-03 | Should Requesters see negotiation points directly, rather than through outcome notes and exports from the Reviewer? | Elena Torres, Marcus Reed | Keep v1 behaviour (outcome and notes only); revisit in Phase 2 | Open |
| OD-04 | Retention period for contract files, extracted text and cached LLM replies in a production deployment | IT / Security | Define with the records policy before any real contract is processed; demo data is synthetic | Open |
