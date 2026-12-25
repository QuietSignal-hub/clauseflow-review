# 03 — Process Maps: First-Pass Supplier Contract Review

> **Fictional client.** Northfield Components Inc. is fictional. Process maps were built from simulated discovery
> interviews with the personas in the [BRD](02-business-requirements.md#2-stakeholders-and-personas).

The diagrams use Mermaid so they render on GitHub. Section 6 explains how to redraw them in BPMN 2.0 for a formal
process repository.

## 1. As-is: manual first-pass review

```mermaid
flowchart TD
    A["Category manager receives supplier contract"] --> B["Emails contract to the legal inbox"]
    B --> C["Contract waits in a shared queue<br/>up to 2 weeks"]
    C --> D["Contract manager reads the full document"]
    D --> E{"Terms acceptable?<br/>judged from memory"}
    E -->|Yes| F["Emails approval to procurement"]
    E -->|Unsure| G["Asks senior counsel by email"]
    G --> H{"Counsel decision"}
    H -->|Accept| F
    H -->|Push back| I["Writes negotiation notes in an email"]
    E -->|No| I
    I --> J["Procurement negotiates with the supplier"]
    J --> B
```

**Observed pain points**

| # | Pain point | Effect |
|---|---|---|
| P1 | No triage: every contract waits in one queue | Low-risk NDAs delay high-value supply agreements |
| P2 | Full-document reading for every contract | 60–90 minutes per MSA for first-pass review |
| P3 | Standards are undocumented ("judged from memory") | Different reviewers reach different decisions |
| P4 | Escalation happens by ad hoc email | Senior counsel is interrupted for routine questions |
| P5 | Decisions live in email threads | No audit trail; no way to defend a decision later |
| P6 | No data | Nobody knows review times or which clauses cause the most negotiation |

## 2. To-be: AI-assisted first-pass review

```mermaid
flowchart TD
    A["Category manager uploads contract<br/>with supplier, type, category, value"] --> B["ClauseFlow validates the file<br/>and extracts text with page numbers"]
    B --> C["For each playbook clause:<br/>locate → extract → verify → classify"]
    C --> D["Deterministic risk score and tier"]
    D --> E{"AI risk tier"}
    E -->|Low| F["Contract manager queue<br/>quick review, target under 10 min"]
    E -->|Medium| G["Contract manager queue<br/>full flag review, target under 20 min"]
    E -->|High| H["Escalated to the senior counsel queue"]
    F --> I["Accept or override each finding<br/>(reason required to override)"]
    G --> I
    I --> X{"Needs counsel?"}
    X -->|"Yes: escalate"| H
    X -->|No| J{"Outcome"}
    H --> K["Counsel accepts or overrides each finding"]
    K --> J
    J -->|Approve| L["Status: approved<br/>decision recorded in the audit log"]
    J -->|Negotiate| M["Status: negotiate<br/>negotiation points exported for procurement"]
    M --> N["Procurement negotiates with the supplier"]
    N --> O["Revised version uploaded"]
    O --> B
```

## 3. To-be swim lanes

```mermaid
flowchart LR
    subgraph CM["Category manager (Requester)"]
        A1(["Supplier paper received"]) --> A2["Upload contract and metadata"]
        A9["Receive outcome and notes"] --> A10["Negotiate with supplier"]
        A10 --> A11["Upload revised version"]
    end
    subgraph CF["ClauseFlow (system)"]
        B1["Validate file, extract page text"] --> B2["Per clause: locate, extract,<br/>verify quote, classify"]
        B2 --> B3["Score and assign tier"]
        B3 --> B4{"Tier High?"}
        B8["Record decisions in the audit log<br/>and update contract status"]
    end
    subgraph CMG["Contract manager (Reviewer)"]
        C1["Review findings with evidence"] --> C2{"Escalate?"}
        C2 -->|No| C3["Accept or override each finding"]
        C3 --> C4["Complete: Approve or Negotiate"]
    end
    subgraph SC["Senior counsel (Counsel)"]
        D1["Review escalated or High-risk contract"] --> D2["Accept or override each finding"]
        D2 --> D3["Complete: Approve or Negotiate"]
    end
    A2 --> B1
    B4 -->|"No: Low or Medium"| C1
    B4 -->|"Yes: High"| D1
    C2 -->|Yes| D1
    C4 --> B8
    D3 --> B8
    B8 --> A9
    A11 --> B1
```

Swim-lane table (same process, step by step):

| Step | Category manager | ClauseFlow | Contract manager | Senior counsel |
|---|---|---|---|---|
| 1 | Uploads contract with metadata | | | |
| 2 | | Validates file; extracts text with page numbers | | |
| 3 | | Locates, extracts, verifies and classifies each playbook clause | | |
| 4 | | Scores, assigns tier, routes: High → counsel; Low/Medium → contract manager | | |
| 5 | | | Reviews findings with evidence; accepts, overrides or escalates | Reviews High and escalated contracts |
| 6 | | | Completes: Approve or Negotiate | Completes: Approve or Negotiate |
| 7 | | Records every decision in the audit log; updates status | | |
| 8 | Sees outcome and notes; negotiates; uploads revised version (back to step 2) | | | |

## 4. Contract status model

The statuses below are the exact values the system uses (see the [API contract](design/api-contract.md#2-enumerations)).

```mermaid
stateDiagram-v2
    [*] --> processing: upload
    processing --> failed: processing error
    processing --> in_review: AI tier Low or Medium
    processing --> escalated: AI tier High
    in_review --> escalated: reviewer escalates a finding
    in_review --> approved: complete as Approve
    in_review --> negotiate: complete as Negotiate
    escalated --> approved: counsel completes as Approve
    escalated --> negotiate: counsel completes as Negotiate
    negotiate --> processing: revised version uploaded
    approved --> processing: revised version uploaded
    failed --> processing: file uploaded again as a new version
```

| Status | Queue | Who acts next |
|---|---|---|
| `processing` | none | System |
| `in_review` | Contract manager | Reviewer (Priya) |
| `escalated` | Senior counsel | Counsel (Elena) |
| `approved` | none | Requester proceeds to signature |
| `negotiate` | none | Requester negotiates, then uploads a revised version |
| `failed` | none | Requester re-uploads (for example a scanned PDF when OCR is not configured) |

## 5. Pain points vs improvements

| As-is pain point | To-be improvement | How it is measured |
|---|---|---|
| P1 No triage | Automatic tier and routing to the right queue | Tier mix on the dashboard; queue contents |
| P2 Full-document reading | Each clause extracted verbatim with a link to the highlighted text | Average review minutes (dashboard); UAT-23 timing |
| P3 Undocumented standards | Versioned playbook with preferred, fallback and red-flag positions | Playbook version history |
| P4 Ad hoc escalation by email | Rule-based escalation (High tier) plus an explicit Escalate action | Escalated contracts in the counsel queue |
| P5 No audit trail | Append-only audit log of every AI output and human decision | Audit log per contract |
| P6 No data | Dashboard of tiers, top deviating clauses, review time and AI agreement | Dashboard |
| Risky terms slip through | Red flags on weight-4 and weight-5 clauses force High tier | Red-flag recall in the evaluation (**TBD after evaluation run**) |

## 6. BPMN modelling notes

Use these notes to redraw the to-be process in BPMN 2.0 for the portfolio (`docs/process-maps/` is the suggested folder
for `.bpmn`, `.drawio` and exported PNG or SVG files).

### 6.1 Element mapping

| BPMN element | Use in this process |
|---|---|
| Pool | "Northfield Components"; a second, collapsed pool "Supplier" |
| Lanes | Category manager, ClauseFlow (system), Contract manager, Senior counsel |
| Message start event | "Supplier contract received" (message flow from the Supplier pool) |
| Service tasks (system lane) | Validate and extract text; Review clauses; Score and route |
| Sub-process with parallel multi-instance marker | "Review clause" runs once per playbook clause: locate, extract, verify, classify |
| Exclusive gateways | "AI risk tier?" (High vs Low/Medium); "Escalate?"; "Outcome?" (Approve vs Negotiate) |
| User tasks | Review findings; Decide findings; Complete review |
| Data store references | Clause playbook (versioned); Audit log |
| Data object | Contract file and extracted text |
| End events | "Contract approved"; message end "Negotiation points sent" (message flow to the Supplier pool) |
| Optional timer boundary event | Review SLA, for example 2 business days on "Review findings", escalating to counsel |

### 6.2 Camunda Modeler (free desktop app)

1. Create a new BPMN diagram.
2. Add a participant (pool) named "Northfield Components", then add the four lanes.
3. Place the start event, tasks and gateways left to right along the happy path. Use the wrench icon to set task types
   (service or user task).
4. Make "Review clause" a sub-process and set the parallel multi-instance marker.
5. Add the collapsed "Supplier" pool and draw message flows for the incoming contract and outgoing negotiation points.
6. Save as `docs/process-maps/to-be-first-pass-review.bpmn` and export an SVG for the README.

### 6.3 draw.io (diagrams.net)

1. Enable the **BPMN General** shape library (More Shapes → BPMN General).
2. Draw the same pool, lanes and elements.
3. Save the editable file (`.drawio`) and export a PNG next to it.

### 6.4 Conventions

- Tasks are verb–noun ("Review findings"); gateways are questions ("AI risk tier?").
- One happy path left to right; exceptions branch downwards.
- Lane names match the personas' job titles, not system roles, so business readers recognise themselves.
- Keep the system lane at the level of business steps. Technical details such as BM25 or prompt versions belong in the
  [solution design](06-solution-design.md).
