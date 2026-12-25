# 11 — RAID Log: ClauseFlow Review

> **Fictional client.** Owners are personas or the consultant. Status as of 21 November 2026.

Scales: Likelihood and Impact are Low (L), Medium (M) or High (H).

## 1. Risks

| ID | Risk | L | I | Mitigation | Owner | Status |
|---|---|---|---|---|---|---|
| R-01 | The LLM invents clause text | M | H | Verbatim guardrail: quotes not found word for word are rejected and marked "Needs human check"; page number comes from the system's own search | Consultant | Mitigated by design |
| R-02 | Extraction accuracy below the 0.80 F1 target | M | M | Tune keywords and prompts on the development split only; publish honest results with failure analysis | Consultant | Open: **TBD after evaluation run** |
| R-03 | Hand-labelling ~500 deviation levels takes longer than planned | M | M | Reduce the test set to 30 contracts if needed and document the change | Consultant | Open |
| R-04 | Cloud costs exceed student credits | L | M | Budget alerts; scale to zero; reply cache; rules baseline for demos; small database tier | Consultant | Mitigated |
| R-05 | Scope creep into workflow features (approvals, obligations) | H | M | Strict v1 scope; ideas go to the backlog as GitHub issues | Consultant | Open |
| R-06 | The React UI takes longer than planned | M | L | Keep screens to S1–S6 plus audit; reuse components | Consultant | Open |
| R-07 | Azure OpenAI access approval delays | L | H | Provider-agnostic layer: Claude on Bedrock first; Foundry and Azure OpenAI as options; rules baseline offline | Consultant | Mitigated |
| R-08 | The student AWS account cannot use Claude models on Bedrock (service, region or model restrictions) | M | H | Check model access before the evaluation week; fall back to Claude on Foundry, Azure OpenAI or the rules baseline | Jayesh | Open |
| R-09 | Model availability or IDs differ by region or change over time | L | M | Model IDs are settings; every review records its model | Consultant | Mitigated |
| R-10 | Someone uploads a confidential document to the public demo | M | H | Upload warning; synthetic data policy; demo data reset; Entra ID mode for anything beyond a demo | Consultant | Open |
| R-11 | Demo persona mode lets anyone act as any role | H | M | Acceptable only with synthetic data; documented; `AUTH_MODE=entra` for real use | Alex Kim (IT) | Accepted |
| R-12 | Classification varies between runs (Claude Opus 5.5 does not take a temperature setting) | M | M | Schema-constrained output; reply cache; deterministic scoring; measure stability by repeating part of the evaluation | Consultant | Open |
| R-13 | Reviewers over-trust the AI (automation bias) | M | H | Evidence-first screens; a decision on every finding; reasons for overrides; agreement rate monitored | Elena Torres | Open |
| R-14 | Local Python 3.15 vs container Python 3.12 behave differently | L | L | CI and the Docker image run 3.12; dependencies pinned | Consultant | Mitigated |

## 2. Assumptions

| ID | Assumption | Impact if wrong |
|---|---|---|
| A-01 | CUAD contracts are representative enough of supplier agreements for a proof of value | Evaluation results may not transfer to Northfield's real paper |
| A-02 | Senior counsel sign-off is role-played by the consultant and recorded as a simulated decision | Real business owner may choose different positions or weights |
| A-03 | Contracts are in English | Non-English contracts would need a different approach |
| A-04 | Northfield is the buyer in every contract reviewed (buy-side playbook) | Sell-side contracts would be misjudged |
| A-05 | A single US jurisdiction frame applies (governing law rule: Massachusetts preferred, any US state acceptable) | International entities would need jurisdiction-specific positions |
| A-06 | The synthetic samples reflect common supplier paper patterns | UAT may miss real-world edge cases |

## 3. Issues

| ID | Issue | Impact | Proposed resolution | Owner | Status |
|---|---|---|---|---|---|
| I-01 | For C2 Termination for convenience, C8 Audit rights and C9 Insurance the playbook's red flag **is** the clause's absence ("no right", "no obligation"), but a missing clause is scored DM. DM does not force High routing the way a D3 does, so a supplier MSA with no termination-for-convenience right (a weight-4 red flag) can land in the contract manager queue. C5 IP ownership may behave similarly: with no assignment clause the supplier may keep ownership by default (counsel to confirm). | Under-escalation of risky contracts | Add a `when_missing: red_flag` option that scores absence as D3, and set it on C2, C8 and C9 (and possibly C5) in playbook v1.1. Interim: reviewers escalate manually. | Elena Torres (decision), Consultant (change) | Open: decision needed (OD-01) |
| I-02 | C3 Auto-renewal: a contract with no renewal clause simply ends at term, which matches the preferred position ("no auto-renewal"), but C3 is `when_missing: flag`, so it is reported Missing and adds severity. (C10 Liquidated damages already uses `when_missing: compliant`.) | Inflated scores and unnecessary "Missing" flags | Set C3 to `when_missing: compliant` in v1.1 after counsel confirms there is no evergreen wording elsewhere | Elena Torres | Open (OD-02) |
| I-03 | AWS credentials and Bedrock model access are not yet configured on the development machine, so the Claude engine has not been run end to end against Bedrock | LLM evaluation and LLM-based UAT blocked | Follow [runbook §6](08-deployment-runbook.md#6-enabling-amazon-bedrock-claude) | Jayesh | Open |
| I-04 | The original timeline (start 12 October) slipped | Launch date moved | Re-baselined: 9 November to 6 December 2026 | Consultant | Closed |

## 4. Dependencies

| ID | Dependency | Needed for | Owner | Status |
|---|---|---|---|---|
| D-01 | Amazon Bedrock access to Claude Opus 5.5 (and Claude Opus 4.8 for the refusal fallback) in the chosen region | LLM engine, evaluation, LLM-based UAT | Jayesh | Open |
| D-02 | Azure for Students subscription | Azure deployment | Jayesh | Open |
| D-03 | An Entra ID tenant that allows app registrations (university tenants often do not; a personal tenant works) | `AUTH_MODE=entra` | Jayesh | Open |
| D-04 | CUAD v1 dataset from The Atticus Project (CC BY 4.0) | Evaluation | Consultant | Open |
| D-05 | GitHub repository with Actions and OIDC federation to Azure | CI/CD | Jayesh | Open |
| D-06 | Toolchain: Python 3.11 or later, Node.js 22, Docker (optional locally), Terraform, Azure CLI | Build and deploy | Jayesh | Partly done (Python and Node.js 22 installed) |
| D-07 | Optional: Azure AI Document Intelligence (free tier) | OCR of scanned PDFs (FR-03) | Jayesh | Optional |
