# 10 — Go-Live Checklist: ClauseFlow Review

> **Fictional client.** For this portfolio project, "go-live" means launching the public Azure demo with synthetic and
> CUAD contracts. The same checklist applies to a real client launch, with stricter data controls.

Target launch: **Sunday 6 December 2026** (milestone M4 in the [charter](01-project-charter.md#6-milestones)).

## 1. Readiness checklist

### Business readiness

- [ ] Playbook v1.0 reviewed and signed off by Senior Counsel (simulated)
- [ ] Business rules confirmed: scoring, tiering, routing, decision rights, completion gate ([BRD §3](02-business-requirements.md#3-business-rules))
- [ ] Open decisions OD-01 and OD-02 (missing-clause handling) decided, or accepted as known limitations
- [ ] All Must UAT scripts passed; Should scripts passed or deferred with sign-off
- [ ] Baseline recorded for success metrics (review time estimate 60–90 minutes)
- [ ] [Training guide](09-user-training-guide.md) published; demo walkthrough recorded

### Data readiness

- [ ] Only synthetic and CUAD contracts in the environment; upload screen warns against confidential documents
- [ ] Sample contracts present (`samples/`) and reviewed end to end
- [ ] Database migrated and seeded (demo personas, playbook v1.0)
- [ ] Evaluation results (rules baseline vs LLM) published with failure analysis
- [ ] Demo data reset procedure tested ([runbook §8](08-deployment-runbook.md#8-backup-and-restore))

### Technical readiness

- [ ] CI green: backend tests with coverage of 70% or more, frontend tests and build, Terraform validation
- [ ] `terraform apply` succeeded; outputs recorded
- [ ] Container App healthy (`GET /api/health`); cold start after scale-to-zero acceptable
- [ ] Engine configured and verified (`GET /api/config` engine label); model IDs and region recorded
- [ ] Performance check passed: 20-page contract under 90 seconds (NFR-01)
- [ ] Rollback rehearsed (previous image or revision)
- [ ] PostgreSQL backup retention confirmed

### Security readiness

- [ ] No secrets in the repository; secret scanning enabled; `.env` never committed
- [ ] Secrets in Key Vault; Container App reads them through its managed identity
- [ ] GitHub Actions signs in to Azure with OIDC (no stored cloud passwords)
- [ ] `AUTH_MODE` decided: `demo` only with synthetic data, or `entra` with app roles assigned
- [ ] Role matrix tested (UAT-18, UAT-19, UAT-26, UAT-27)
- [ ] HTTPS only; PostgreSQL requires TLS
- [ ] App database role cannot UPDATE or DELETE `audit_events` (production hardening)
- [ ] LLM provider data terms reviewed and recorded
- [ ] Budget alerts active: Azure (about $30 per month) and AWS Budgets for Bedrock

### Support readiness

- [ ] [Runbook](08-deployment-runbook.md) reviewed, including troubleshooting
- [ ] Defect log owner and daily triage time agreed for hypercare
- [ ] Monitoring in place: logs, health probe, budget alerts
- [ ] Known limitations documented ([solution design §11](06-solution-design.md#11-known-limitations-v1) and README)

## 2. Cutover plan

| When | Activity | Owner | Verification |
|---|---|---|---|
| T−5 days | Freeze scope; only defect fixes after this point | Consultant | Change log |
| T−3 days | Final UAT regression on the release build; test summary written | Consultant, testers | Test summary |
| T−2 days | `terraform apply` for the launch configuration; secrets in Key Vault | Consultant | Terraform outputs |
| T−1 day | Deploy the release image; reset demo data; seed; smoke test (health, sign-in, sample review) | Consultant | Smoke test record |
| T−1 day | Publish README results table, demo video and case study drafts | Consultant | Links work |
| T0 | Go/no-go meeting (simulated) against Section 4 | CFO (A), Senior counsel, IT | Decision recorded |
| T0 | Share the demo link; post the launch update | Consultant | Link reachable |
| T+1 day | First hypercare check | Consultant | Hypercare log |

## 3. Hypercare plan (2 weeks)

| Cadence | Activity |
|---|---|
| Daily | Check `/api/health`, logs and failed reviews; triage new defects; check spend against budgets |
| Twice weekly | Review dashboard metrics: review minutes, AI agreement rate, top deviating clauses |
| Weekly | Status note to stakeholders; decide fixes for the next release |
| On any prompt, keyword or model change | Re-run the evaluation and publish the new numbers before deploying |

**Hypercare exit criteria:** no open S1 or S2 defects for 5 consecutive business days; spend within budget; playbook
maintenance handed to Senior Counsel and platform support to IT (business as usual).

## 4. Go/no-go criteria

| Criterion | Threshold | Evidence |
|---|---|---|
| UAT | All Must scripts pass | [uat-scripts.csv](uat/uat-scripts.csv) |
| Defects | No open S1 or S2 | [defect-log.csv](uat/defect-log.csv) |
| AI quality | Evaluation published; red-flag recall reported (target 0.85 or higher) | README results table: **TBD after evaluation run** |
| Security | Security readiness section complete | This checklist |
| Cost | Budget alerts active; projected spend within credits | Azure and AWS consoles |
| Recoverability | Rollback rehearsed; backups confirmed | Runbook record |
| Business sign-off | Senior Counsel approves (simulated) | Sign-off table below |

| Role | Decision | Date |
|---|---|---|
| CFO (accountable) | | |
| Senior Counsel | | |
| IT / Security | | |
| Consultant | | |
