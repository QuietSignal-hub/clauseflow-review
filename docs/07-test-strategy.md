# 07 — Test Strategy: ClauseFlow Review

> **Fictional client.** Northfield Components Inc. is fictional. UAT testers role-play the personas
> (Marcus, Priya, Elena, Alex) using the demo persona picker.

Related: [BRD and traceability matrix](02-business-requirements.md#7-requirements-traceability-matrix) ·
[UAT scripts](uat/uat-scripts.csv) · [Defect log](uat/defect-log.csv)

## 1. Objectives

1. Prove every Must requirement works as the business expects (UAT).
2. Prove the business rules (scoring, tiering, routing, decision rights) are implemented exactly (automated tests).
3. Measure AI quality honestly on held-out data, against a rules baseline (evaluation).
4. Catch regressions on every change (CI).

## 2. Test levels

| Level | Scope | Tooling | Where | Exit criterion |
|---|---|---|---|---|
| Unit | Parsing and page numbering, chunking, BM25 locate, verbatim verification, scoring and tiering, missing-clause handling, rules baseline, prompt rendering, provider selection | pytest | `backend/tests/` | All pass; backend line coverage of 70% or more |
| API integration | Every endpoint in the [API contract](design/api-contract.md): upload validation, roles and 403 cases, routing, decisions, completion gate, playbook versioning, audit, exports, dashboard; LLM path with the fake provider | pytest with FastAPI's test client and a temporary SQLite database | `backend/tests/` | All pass |
| Frontend unit | Components and helpers: level and tier badges, highlight of source text in the viewer, decision form validation | Vitest, Testing Library | `frontend/src/` | All pass |
| Evaluation | Extraction and classification quality on CUAD, rules baseline vs LLM | `eval/` harness | `eval/` | Results published; targets in NFR-02 assessed |
| UAT | Business scenarios by persona | Manual scripts | [uat-scripts.csv](uat/uat-scripts.csv) | All Must scripts pass; no open S1 or S2 defects |
| Accessibility and manual | Keyboard use, labels, contrast, zoom | Manual checklist (Section 8) | This document | Checklist complete |
| Deployment smoke test | Azure environment after each release | Manual, plus the health probe | Runbook | `/api/health` OK; sign-in; one sample review end to end |

Browser end-to-end automation (Playwright) from the original plan is deferred: UAT and the deployment smoke test cover
the browser path in v1.

## 3. Test environments and data

| Environment | Used for | Engine | Data |
|---|---|---|---|
| Local (SQLite) | Unit, API, development checks | Rules baseline, fake provider | Synthetic samples in `samples/` |
| CI (GitHub Actions) | Unit, API, frontend tests, Terraform validation | Fake provider, rules baseline | Test fixtures only; no cloud calls |
| Local or Docker Compose with an LLM engine | Evaluation runs, UAT | Claude on Amazon Bedrock (or another configured provider) | CUAD subsets; synthetic samples |
| Azure demo | Deployment smoke test, final UAT regression | As configured for launch | Synthetic samples only |

Sample contracts for UAT:

| File | Intended risk | Purpose |
|---|---|---|
| `samples/sample_supplier_msa.txt` | High | Red flags (C1 liability cap of 3 months' fees), fallback (C4 Delaware law), missing clause (C8 audit rights) |
| `samples/northfield_friendly_supply_agreement.txt` | Low | Mostly compliant Northfield-friendly paper |
| `samples/globex_services_agreement.txt` | Medium | Non-standard positions needing reviewer judgment |

Record the engine and model shown in the app header for every UAT run: results depend on the engine.

## 4. Entry and exit criteria

| Level | Entry | Exit |
|---|---|---|
| Unit and API | Code compiles; feature branch | All tests pass in CI; coverage 70% or more |
| Evaluation | CUAD downloaded; dev and test splits frozen; prompts at a tagged version | Metrics, confusion matrix and failure analysis published; test split never used for tuning |
| UAT | Build passes CI; sample contracts loaded; testers briefed; engine configured and recorded | All Must scripts pass; Should scripts pass or are deferred with sign-off; no open S1 or S2 |
| Go-live | UAT exit met; evaluation published | [Go-live checklist](10-go-live-checklist.md) complete |

## 5. Evaluation protocol

| Item | Definition |
|---|---|
| Dataset | CUAD v1 (The Atticus Project, CC BY 4.0): 510 commercial contracts with expert clause annotations |
| Subset | Supply, services, distribution and similar commercial agreements |
| Split | Fixed and reproducible: 30 development contracts (prompt and keyword tuning) and 50 test contracts (reported metrics only, never used for tuning) |
| Label mapping | Each playbook clause maps to one or more CUAD categories (for example C1 to "Cap On Liability" and "Uncapped Liability"); gold spans are the union of those categories |
| Extraction match rule | A prediction is correct if it covers at least 50% of an annotated span's tokens **and** at least 50% of its own tokens fall inside annotated spans for that clause's categories (stops "quote the whole page" from scoring well) |
| Extraction metrics | Per clause and micro-averaged precision, recall and F1; missing-clause accuracy (correct "not found" calls on contracts with no annotation) |
| Classification labels | CUAD has no playbook levels, so deviation levels are hand-labelled for the test contracts (about 500 labels) |
| Classification metrics | Accuracy, confusion matrix, and **red-flag recall** (share of true D3s the engine calls D3): the costliest error is a missed red flag |
| Engines compared | Rules baseline vs the configured LLM (for example Claude on Amazon Bedrock); optional effort-level comparison |
| Re-run rule | Any change to prompts, keywords or the model requires a new evaluation run, recorded with prompt and model versions |
| Reporting | Results table in the README and the case study, with known failure cases and likely causes. Until then: **TBD after evaluation run** |

## 6. UAT approach

| Step | Detail |
|---|---|
| Participants | Testers play Marcus (Requester), Priya (Reviewer), Elena (Counsel) and Alex (Admin) through the persona picker |
| Preparation | Brief testers; load the three sample contracts; confirm the engine; reset demo data if needed |
| Dry run | Consultant runs all scripts once to confirm expected results match the sample contracts and engine; adjust expected results only with Senior Counsel's agreement |
| Execution | Run scripts in order (later scripts depend on earlier ones, as stated in Preconditions); record Status (Pass, Fail, Blocked), tester, date and defect ID in the CSV |
| Defects | Logged in [defect-log.csv](uat/defect-log.csv) with severity; triaged daily |
| Retest | Fixed defects are retested; the related scripts are re-run |
| Sign-off | Senior Counsel (business owner, simulated) signs off when exit criteria are met |

## 7. Defect management

| Severity | Definition | Example | Fix before launch? |
|---|---|---|---|
| S1 Critical | Wrong outcome with no visible warning, or a security issue | A red flag shown as compliant with no "Needs human check" label; a Requester can decide findings | Yes |
| S2 High | Core function broken; workaround exists | PDF export fails but the report is viewable on screen | Yes |
| S3 Medium | Non-core function broken or confusing | Dashboard chart shows the wrong label | If time allows |
| S4 Low | Cosmetic | Misaligned button | Backlog |

Defect workflow: New → Triaged → In progress → Fixed → Retest → Closed (or Rejected / Deferred with a reason).

## 8. Accessibility and manual checks

- [ ] Every action (upload, accept, override, escalate, complete, export) works with the keyboard alone.
- [ ] Focus is visible on every interactive element.
- [ ] Tiers and deviation levels show a text label, not only a colour (NFR-12).
- [ ] Text contrast meets WCAG AA for badges and body text.
- [ ] Form fields have labels; errors are announced next to the field.
- [ ] Page works at 200% zoom and on a narrow (phone-width) screen without horizontal scrolling of the main content.
- [ ] The document viewer highlight is visible without colour (for example an outline as well as a background).

## 9. Non-functional tests

| Requirement | Test |
|---|---|
| NFR-01 Performance | Upload a 20-page CUAD contract with the LLM engine; record time from upload to `in_review` or `escalated` (target under 90 seconds) |
| NFR-04 Security | API tests for every role and endpoint combination; confirm demo mode is off where real data could appear |
| NFR-05 Data protection | Secret scanning on the repository; confirm Key Vault references in the Container App; HTTPS only |
| NFR-08 Cost | Budget alerts exist; cache hit on a re-run of the same contract (no new LLM calls) |
| NFR-10 Maintainability | CI coverage gate at 70% |

## 10. Reporting

At the end of UAT, publish a short test summary: scripts run, passed, failed and blocked; defects by severity and
status; engine and model used; evaluation headline metrics (or "TBD after evaluation run"); open risks; recommendation
for go-live.
