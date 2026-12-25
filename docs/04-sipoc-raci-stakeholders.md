# 04 — SIPOC, RACI, Stakeholder Map and Communication Plan

> **Fictional client.** Northfield Components Inc. and its people are fictional personas used for a simulated engagement.

## 1. SIPOC: first-pass supplier contract review (to-be)

| Suppliers | Inputs | Process | Outputs | Customers |
|---|---|---|---|---|
| External suppliers | Supplier contract file (PDF, DOCX or TXT) | 1. Upload and validate the contract | Review report with verbatim evidence and page links | Contract managers |
| Procurement (requesters) | Contract metadata: supplier, type, category, estimated value | 2. Extract text with page numbers | Risk score and tier (AI and final) | Senior counsel |
| Legal (playbook owner) | Clause playbook version: positions, weights, keywords | 3. Locate, extract and verify each clause | Reviewer decisions and append-only audit trail | Procurement |
| IT / Platform | Identity and roles; hosting; secrets | 4. Classify each clause against the playbook | Outcome (Approve or Negotiate) and negotiation points; Markdown/PDF export | CFO and leadership |
| AI providers (Amazon Bedrock, Microsoft Azure) or the rules baseline | Review engine (LLM or rules) | 5. Score, tier and route | Dashboard metrics: tier mix, top deviations, review minutes, AI agreement | Suppliers (indirectly, through negotiation) |
| The Atticus Project (CUAD) | Labelled contracts for evaluation | 6. Human review and decision | Evaluation results (precision, recall, F1) | Auditors and compliance |
| | | 7. Complete and export | | |

## 2. RACI

R = Responsible, A = Accountable, C = Consulted, I = Informed.

| Activity | Consultant | Senior counsel | Contract mgr | Procurement | IT / Security | CFO |
|---|---|---|---|---|---|---|
| Requirements and BRD | R | A | C | C | C | I |
| Clause playbook definition (v1.0) | R | A | C | C | I | I |
| Playbook maintenance (new versions, business as usual) | C | A/R | C | I | I | I |
| Solution architecture | A/R | I | I | I | C | I |
| Build and configuration | A/R | I | I | I | C | I |
| Model evaluation (CUAD) | A/R | C | C | I | I | I |
| UAT execution | R | A | R | C | I | I |
| Defect triage during UAT | A/R | C | C | I | C | I |
| Security review | C | I | I | I | A/R | I |
| End-user training | R | A | C | C | I | I |
| Go-live decision | C | R | C | C | C | A |
| Hypercare support | A/R | C | C | C | C | I |

## 3. Stakeholder map

| Stakeholder | Interest | Influence | Starting position (simulated) | Engagement approach |
|---|---|---|---|---|
| CFO (sponsor) | High: proof of value before CLM spend | High | Supportive, wants numbers | Manage closely: milestone demos, dashboard, honest evaluation results |
| Elena Torres, Senior Counsel | High: risk policy and workload | High | Cautious about AI | Manage closely: she owns the playbook and every business rule; involve her in every decision on scoring |
| Priya Shah, Contract Managers | High: daily users | Medium | Skeptical of "black-box" AI | Keep closely involved: evidence-first design, UAT participants, feedback on overrides |
| Marcus Reed, Procurement | High: faster turnaround | Medium | Enthusiastic | Keep informed: simple upload, visible status, training guide |
| Alex Kim, IT / Security | Medium: supportability and data protection | High | Neutral, concerned about data leaving the tenant | Keep satisfied: security design review, Key Vault, managed identity, provider data terms |
| Suppliers | Low: indirect | Low | Unaware | Monitor: negotiation points stay professional and plain-language |

## 4. Communication plan

| Communication | Audience | Purpose | Frequency | Channel | Owner |
|---|---|---|---|---|---|
| Kick-off and charter walkthrough | All stakeholders | Align on problem, scope and roles | Once (week 1) | Meeting plus charter | Consultant |
| Playbook workshop | Senior counsel, contract managers, procurement | Agree preferred, fallback and red-flag positions | Week 1, then per playbook change | Workshop | Consultant (facilitator), Senior counsel (decider) |
| Weekly status note | Sponsor, Senior counsel, IT | Progress, risks, decisions needed | Weekly | Email or Teams post | Consultant |
| End-of-week demo | Sponsor and users | Show working software; collect feedback | Weekly | Live demo | Consultant |
| UAT briefing | UAT testers (personas) | Scripts, environment, defect process | Before UAT | Meeting plus [UAT scripts](uat/uat-scripts.csv) | Consultant |
| Defect triage | Consultant, Senior counsel, IT | Prioritise and assign defects | Daily during UAT | Defect log | Consultant |
| Go/no-go meeting | CFO, Senior counsel, IT | Launch decision against criteria | Once | Meeting plus [go-live checklist](10-go-live-checklist.md) | Consultant |
| Training sessions | Requesters, Reviewers, Counsel | Role-based how-to | Before go-live | Live session plus [training guide](09-user-training-guide.md) | Consultant |
| Hypercare check-in | Users, IT | Issues, questions, metrics | Daily for 2 weeks after go-live | Teams channel | Consultant |
| Results and case study | Leadership; public portfolio audience | Share outcomes and lessons learned | After launch | Report, LinkedIn, GitHub | Consultant |
