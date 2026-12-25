# 12 — Portfolio and Visibility Kit

> **Fictional client.** Always say in public posts that Northfield Components is fictional and that the contracts are
> synthetic or from the public CUAD dataset. Never publish a number you have not measured: replace every `[placeholder]`
> with a measured value, or leave the sentence out.

## 1. 90-second demo video script

| Time | Screen | Action | Voice-over (suggested) |
|---|---|---|---|
| 0:00–0:08 | Title card, then the contract list | — | "Supplier contracts at a mid-size manufacturer wait up to two weeks for legal. ClauseFlow Review does the first pass in minutes, and a human still makes every call." |
| 0:08–0:20 | Playbook (S5) | Scroll the 10 clauses; open the version history | "It starts with the playbook: for each clause, the preferred position, the fallback and the red flag, owned and versioned by senior counsel." |
| 0:20–0:35 | Upload (S1) as Marcus | Upload `sample_supplier_msa.txt`; status moves from Processing to Escalated | "Procurement uploads supplier paper. Every clause is located, quoted word for word, checked against the playbook and scored. This one is High risk, so it goes straight to counsel." |
| 0:35–0:55 | Review (S3) and viewer (S4) as Elena | Open the C1 red flag; click the page link; the clause is highlighted | "Every flag shows the exact clause and page. If the AI quotes text that isn't in the contract, the quote is rejected and marked for a human check." |
| 0:55–1:10 | Review | Override one finding with a reason; final tier updates; complete as Negotiate; export PDF | "Counsel decides. Overrides need a reason, the AI score stays frozen for the audit trail, and the negotiation points export for procurement." |
| 1:10–1:22 | Dashboard (S6), then the README results table | Show tier mix, review minutes, agreement rate; then the evaluation table | "Leadership sees review time and risk mix. On a held-out CUAD test set, extraction F1 is [X], against [Y] for a rules baseline." |
| 1:22–1:30 | Closing card with links | — | "The AI suggests; people decide. Repo, case study and live demo are linked below." |

Recording tips: record at 1080p, hide personal bookmarks and tabs, use the persona picker rather than real accounts,
and add captions (most LinkedIn video is watched muted).

## 2. LinkedIn post drafts (build in public)

**Week 1: the playbook comes before the AI**

> I'm building ClauseFlow Review, an AI-assisted first-pass reviewer for supplier contracts, as a portfolio project
> for contract lifecycle management (CLM) consulting.
>
> Before writing any AI code, I wrote the playbook. For a fictional manufacturer, I defined 10 clause types a buy-side
> legal team cares about (limitation of liability, termination for convenience, auto-renewal, IP ownership and more),
> each with a preferred position, an acceptable fallback, a red flag, and a weight from 1 to 5.
>
> Why first? An AI reviewer is only as good as the rules it applies. Turning what's in senior counsel's head into rules
> a system can apply consistently is the functional consultant's real job.
>
> This week: problem statement, personas, SIPOC, RACI, as-is and to-be process maps, and playbook v1.0.
> Next week: how I stop an AI from inventing contract clauses.
>
> #CLM #ContractManagement #BusinessAnalysis #FunctionalConsulting

**Week 2: how I stop an LLM from inventing contract clauses**

> In contract review, a made-up clause is worse than no answer.
>
> Three guardrails in ClauseFlow Review:
> 1. The model must quote the clause word for word. Code then searches the contract for that exact text and takes the
>    page number from its own search, not from the model. No match means the quote is rejected and a human checks it.
> 2. The model never scores the contract. Scoring and routing are plain code anyone can audit.
> 3. If keyword search finds nothing for a clause, the AI isn't called at all. That's cheaper, and it's one less chance
>    to guess.
>
> The output is also constrained to a JSON schema, so there's no "parse whatever the model said".
> Next week: the reviewer workflow in a 30-second clip.
>
> #GenerativeAI #ResponsibleAI #LegalTech #CLM

**Week 3: the AI suggests, people decide (plus a requirements lesson)**

> [30-second clip: upload, High-risk escalation, highlighted clause, override with reason]
>
> High-risk contracts route straight to senior counsel. Every finding needs a human decision, overrides need a
> reason, and the original AI result stays frozen for the audit trail.
>
> The most useful finding this week wasn't in the code; it was in the requirements. "Missing clause" doesn't mean the
> same thing for every clause. No liquidated-damages clause is good news for the buyer. No termination-for-convenience
> right *is* the red flag. A single rule for "missing" got both wrong, so each clause now says what its absence means,
> and the open cases are logged as a decision for the business owner.
>
> #CLM #BusinessAnalysis #HumanInTheLoop

**Week 4: results and case study**

> ClauseFlow Review is live: [demo link] · case study: [link] · code: [repo link]
>
> On a held-out test set of [N] public CUAD contracts:
> • clause extraction F1: [X] (rules baseline: [Y])
> • red-flag recall: [Z]
> In UAT, a first-pass review took [M] minutes against a 60–90 minute baseline estimate.
>
> What I'd do at a real client: run discovery workshops with actual reviewers, measure real review times first, pilot
> one category, and plan training and change management from day one.
>
> #CLM #AI #Azure #FunctionalConsulting

## 3. Case study outline

| Section | Content |
|---|---|
| Problem | Fictional Northfield Components: 1,200 agreements a year, a 4-person legal team, up to two weeks in the queue, undocumented standards, no data |
| Approach | Discovery artifacts (personas, SIPOC, RACI, process maps), playbook-first design, BRD with business rules and traceability, test strategy and UAT |
| Solution | Pipeline (locate → extract → verify → classify → score), guardrails, routing and decision rights, audit trail, exports, dashboard; architecture on Azure; provider-agnostic AI (Claude on Bedrock first) |
| Results | Table below, plus what failed and why (failure analysis) |
| Lessons learned | Missing-clause semantics (BRD OD-01, OD-02); honest evaluation against a baseline; designing for reviewer trust |
| What's next | Phase 2–5 roadmap: intake and templates, approvals and obligations, ERP integration and migration |

| Result | Value |
|---|---|
| Extraction F1, 10 clauses (LLM vs rules baseline) | **TBD after evaluation run** |
| Red-flag recall (LLM vs rules baseline) | **TBD after evaluation run** |
| Missing-clause accuracy | **TBD after evaluation run** |
| First-pass review time in UAT | **TBD after UAT** (baseline estimate 60–90 minutes) |
| Reviewer agreement with AI flags | **TBD after UAT** |
| Approximate LLM cost per contract | **TBD after evaluation run** |

## 4. Resume bullets

**ClauseFlow Review: AI-Assisted Contract Review (CLM proof of value)** | Python, FastAPI, React, PostgreSQL, Claude (Amazon Bedrock), Azure, Terraform

Functional emphasis (for Icertis Associate Functional Consultant roles):
- Led a simulated end-to-end CLM proof of value for a manufacturing legal team (fictional client): ran persona-based
  discovery and authored the BRD (19 functional and 12 non-functional requirements with a traceability matrix), SIPOC,
  RACI and to-be process maps, and a versioned 10-clause buy-side playbook with weighted risk tiers.
- Designed rules-based routing and decision rights (high-risk contracts auto-escalate to senior counsel; overrides
  require a reason) with an append-only audit trail; wrote a test strategy, 28 UAT scripts, a training guide and a
  go-live and hypercare plan.
- Measured AI clause extraction against a rules baseline on a held-out CUAD test set: F1 [X] vs [Y]; red-flag recall
  [Z]. Simulated first-pass review time fell from an estimated 60–90 minutes to [M] minutes in UAT.

Technical emphasis (for cloud and AI roles):
- Built a provider-agnostic LLM review pipeline (Anthropic SDK: Claude on Amazon Bedrock and Microsoft Foundry; Azure
  OpenAI) with schema-constrained JSON output, BM25 retrieval, a verbatim-quote guardrail, reply caching and
  deterministic risk scoring.
- Delivered a FastAPI and React/TypeScript app on Azure Container Apps with PostgreSQL, Blob Storage, Key Vault and
  Entra ID roles, provisioned with Terraform and deployed by GitHub Actions over OIDC, with a 70% test-coverage gate.

Replace every bracketed value with a measured result before using these bullets.

## 5. Interview talking points

| Topic | Talking point |
|---|---|
| Requirements | "The playbook came first. Turning senior counsel's judgment into preferred, fallback and red-flag positions with weights is the same work as configuring clause libraries and rules in a CLM platform." |
| Business rules | "Scoring, tiering and routing are deterministic code the business can audit; the AI only extracts and classifies." |
| AI risk | "Verbatim quote verification, page numbers from our own search, schema-constrained output, confidence labels, and a human decision on every finding." |
| Architecture | "Provider-agnostic: rules baseline, Claude on Bedrock or Foundry, or Azure OpenAI, chosen by configuration. Every review records engine, model, prompt and playbook versions." |
| Metrics | "Held-out test set, per-clause precision and recall, and red-flag recall as the metric that matters most to the business, compared with a rules baseline." |
| Delivery | "Traceability from each requirement to the code, the automated tests and the UAT scripts; defect severity model; go-live checklist and hypercare." |
| At a real client | "Discovery workshops with actual reviewers, a measured baseline, a pilot in one category, change management and training from day one." |
| How it extends | "This is one module of a CLM lifecycle: next come intake and templates, approvals and obligations, then ERP integration and migration." |

**STAR story 1: the missing-clause rule**
- *Situation:* the original scoring rule treated every missing clause as a deviation.
- *Task:* validate the business rules against realistic contracts before UAT.
- *Action:* found that absence means opposite things for different clauses: no liquidated-damages clause is the
  buyer's preferred position, while no termination-for-convenience right is itself the red flag. Added a per-clause
  `when_missing` setting (C10 is now treated as compliant when absent) and logged the remaining cases as a decision
  for the business owner (OD-01, OD-02).
- *Result:* fewer false "Missing" flags and a documented decision path. [Add the measured effect if you re-run the
  evaluation after the change.]

**STAR story 2: the hallucination guardrail**
- *Situation:* LLMs can return confident quotes that aren't in the document.
- *Task:* make sure reviewers never see invented clause text as evidence.
- *Action:* required verbatim quotes, verified them against the extracted text in code, took page numbers from that
  search, and labelled rejected quotes "Needs human check".
- *Result:* [number] quotes rejected in the evaluation run; every finding shown to a reviewer is traceable to the source.

**Be ready to explain how you built it.** If you used AI coding assistants, say so plainly and focus on the decisions
you made and can defend: the playbook, the business rules, the guardrails, the evaluation design and the trade-offs.

## 6. How this maps to the Icertis Associate Functional Consultant role

Expectations below are from Icertis job postings for Associate Functional Consultant and Functional Consultant roles.

| Role expectation | Evidence in this project |
|---|---|
| Requirements gathering and documentation (BRDs, functional design documents) | [BRD](02-business-requirements.md) with personas, business rules, user stories and a traceability matrix; [solution design](06-solution-design.md) |
| Process analysis | [Process maps](03-process-maps.md): as-is, to-be, swim lanes, status model, BPMN notes; [SIPOC](04-sipoc-raci-stakeholders.md) |
| System configuration (contract types, attributes, clauses, rules, roles) | The playbook as configuration (clauses, positions, weights, keywords, missing-clause rule); contract types and categories; role matrix; routing rules |
| Solution design | ADRs, data model and [API contract](design/api-contract.md) |
| Data mapping | CUAD category to playbook clause mapping; logical data model; ERP integration mapping planned for Phase 5 |
| Reporting | Dashboard KPIs (tier mix, top deviations, review minutes, AI agreement); optional Power BI over PostgreSQL |
| Testing | [Test strategy](07-test-strategy.md), [28 UAT scripts](uat/uat-scripts.csv), [defect log](uat/defect-log.csv), severity model |
| Deployment activities | [Runbook](08-deployment-runbook.md), [go-live checklist](10-go-live-checklist.md), cutover and hypercare plan |
| Working with Engineering, QA and Support | Traceability from requirement to code and tests; defect triage; [RAID log](11-raid-log.md) |
| Client communication | Stakeholder map and communication plan; [training guide](09-user-training-guide.md); demo |

Vocabulary to use in interviews: contract types, attributes, templates, clause library, rules, obligations,
amendments, buy-side vs sell-side, ERP and CRM integration, UAT, hypercare.

## 7. Visibility plan

| When | Channel | Content | Goal |
|---|---|---|---|
| End of week 1 (15 Nov 2026) | LinkedIn | Post 1: playbook, process maps | Show consulting thinking |
| End of week 2 (22 Nov 2026) | LinkedIn | Post 2: anti-hallucination design | Show technical judgment |
| End of week 3 (29 Nov 2026) | LinkedIn | Post 3: 30-second clip and the requirements lesson | Visual hook |
| Launch (6 Dec 2026) | LinkedIn and GitHub | Post 4: case study, results, demo video, repo link | Main portfolio piece |
| Weeks 5–6 | GDG Cloud Boston meetup or a Northeastern event | 5–10 minute demo talk | Live visibility and networking |
| Ongoing | Direct outreach | Short note to Icertis consultants and recruiters with the case study link | Conversations and referrals |

Pin the project at the top of the LinkedIn Featured section and the GitHub profile, and link it from the resume.
