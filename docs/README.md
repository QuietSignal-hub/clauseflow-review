# ClauseFlow Review — Project Documentation

> **Fictional client.** Northfield Components Inc. is a fictional company created for this portfolio project.
> All contracts are synthetic or come from the public CUAD dataset (The Atticus Project, CC BY 4.0).

This folder is the functional-consultant document pack for **ClauseFlow Review**, an AI-assisted first-pass
review tool. It checks supplier contracts against a versioned clause playbook, scores the risk, and routes each
contract to the right reviewer. A human decides every flag.

## Documents

| # | Document | What it covers |
|---|---|---|
| 01 | [Project charter](01-project-charter.md) | Why the project exists, objectives, scope, milestones, simulated sign-off |
| 02 | [Business requirements (BRD)](02-business-requirements.md) | Personas, business rules, FR/NFR, user stories, requirements traceability matrix |
| 03 | [Process maps](03-process-maps.md) | As-is and to-be processes, swim lanes, contract status model, BPMN modelling notes |
| 04 | [SIPOC, RACI and stakeholders](04-sipoc-raci-stakeholders.md) | SIPOC, RACI, stakeholder map, communication plan |
| 05 | [Clause playbook](05-clause-playbook.md) | The 10 clause positions and weights (generated from `playbook/playbook_v1.yaml`) |
| 06 | [Solution design](06-solution-design.md) | Architecture, review pipeline, ADRs, data model, security, cost controls |
| 07 | [Test strategy](07-test-strategy.md) | Test levels, evaluation protocol, UAT approach, defect severity |
| — | [UAT scripts](uat/uat-scripts.csv) and [defect log](uat/defect-log.csv) | 28 executable UAT scripts and the defect log template |
| 08 | [Deployment runbook](08-deployment-runbook.md) | Environments, configuration, Amazon Bedrock setup, backup, rollback, teardown |
| 09 | [User training guide](09-user-training-guide.md) | Role-based quick starts, screen walkthrough, how to read results, FAQ |
| 10 | [Go-live checklist](10-go-live-checklist.md) | Readiness checklist, cutover plan, hypercare plan, go/no-go criteria |
| 11 | [RAID log](11-raid-log.md) | Risks, assumptions, issues, dependencies |
| 12 | [Portfolio and visibility](12-portfolio-and-visibility.md) | Demo script, LinkedIn drafts, case study outline, resume bullets, interview prep |
| 13 | [Code walkthrough](13-code-walkthrough.md) | Guided tour of the code with the interview question each part answers |
| — | [Glossary](glossary.md) | CLM and project terms |
| — | [API contract](design/api-contract.md) | Endpoints, roles, statuses, JSON shapes (the build's source of truth) |

## Suggested reading paths

**Hiring manager — 5 minutes**

| Step | Read | Time |
|---|---|---|
| 1 | [Charter](01-project-charter.md) §2–3: problem and objectives | 1 min |
| 2 | [Process maps](03-process-maps.md) §3: to-be swim lane | 1 min |
| 3 | [BRD](02-business-requirements.md) §3 business rules and §7 traceability matrix | 2 min |
| 4 | [Portfolio](12-portfolio-and-visibility.md) §3: case study outline and results | 1 min |

**Reviewer of the build — 30 to 45 minutes**

1. [Solution design](06-solution-design.md): architecture, pipeline, ADRs, data model.
2. [API contract](design/api-contract.md).
3. [BRD traceability matrix](02-business-requirements.md#7-requirements-traceability-matrix): follow three or four requirements into the code and tests.
4. [Test strategy](07-test-strategy.md) and the [UAT scripts](uat/uat-scripts.csv).
5. [Deployment runbook](08-deployment-runbook.md) and [go-live checklist](10-go-live-checklist.md).

## Conventions

| Prefix | Meaning |
|---|---|
| FR / NFR | Functional / non-functional requirement |
| BR | Business rule |
| US | User story |
| UAT | User acceptance test script |
| R / A / I / D | RAID log risk / assumption / issue / dependency |
| ADR | Architecture decision record |
| OD | Open decision |

- Status words match the API: `processing`, `in_review`, `escalated`, `approved`, `negotiate`, `failed`.
- Deviation levels: **D0** Compliant, **D1** Fallback, **D2** Non-standard, **D3** Red flag, **DM** Missing.
- Numbers that have not been measured yet are shown as **TBD after evaluation run** or **TBD after UAT**.
  Nothing in this pack is a measured result unless it says so.
- Where the delivered build differs from the original October plan, the documents describe the build and say what changed.
