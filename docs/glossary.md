# Glossary

## Contract and CLM terms

| Term | Meaning |
|---|---|
| CLM | Contract lifecycle management: managing contracts from request through authoring, negotiation, approval, signature, obligations, renewal and expiry |
| Buy-side | Contracts where the company is the buyer: procurement and supplier agreements. ClauseFlow's playbook is buy-side |
| Sell-side | Contracts where the company is the seller: customer agreements |
| Supplier paper | A contract drafted by the supplier rather than from the buyer's own template |
| MSA | Master services (or supply) agreement: the umbrella terms that govern future orders or statements of work |
| SOW | Statement of work: specific deliverables, timeline and fees under an MSA |
| NDA | Non-disclosure agreement |
| Amendment | A later document that changes an existing contract |
| Clause | A provision of a contract dealing with one topic, such as liability or termination |
| Clause library | A managed set of approved clause wordings used when drafting contracts |
| Playbook | Documented preferred, fallback and unacceptable (red-flag) positions for each clause type, used to review contracts consistently |
| Preferred position | The terms the business wants |
| Fallback position | Terms that are not preferred but are acceptable without escalation |
| Red flag | Terms the business will not accept without senior approval |
| Redline | A marked-up draft showing proposed changes to contract wording |
| Negotiation point | In ClauseFlow, a plain-language ask for the supplier (not redline wording) |
| Obligation | A commitment in a contract that must be performed or tracked, such as a delivery date, report or renewal notice |
| Limitation of liability | A cap on how much a party can be made to pay under the contract |
| Indemnification | A promise by one party to cover the other's losses from specified claims |
| Termination for convenience | A right to end the contract without cause by giving notice |
| Auto-renewal (evergreen) | A contract that renews automatically unless someone gives notice in time |
| Governing law | The jurisdiction whose law applies to the contract |
| IP ownership / assignment | Who owns intellectual property created under the contract, and any transfer of those rights |
| Warranty | A promise that goods or services meet a standard for a period of time |
| Assignment / change of control | Whether a party may transfer the contract to someone else, including when the company is sold |
| Audit rights | A right to inspect the other party's books and records |
| Liquidated damages | A pre-agreed amount payable for a specific breach, such as late delivery |

## ClauseFlow terms

| Term | Meaning |
|---|---|
| Deviation level | D0 Compliant, D1 Fallback, D2 Non-standard, D3 Red flag, DM Missing |
| Severity | Points per level (0–3) used in the risk score |
| Weight | Business impact of a clause type, from 1 to 5 |
| Risk score | 0–100 score from severities and weights; calculated in code |
| Risk tier | Low, Medium or High; decides which queue a contract goes to |
| AI result vs final result | The AI's levels, score and tier are frozen; the final score and tier are recalculated from reviewer overrides |
| Effective level | The override level if a reviewer overrode the finding, otherwise the AI's level |
| `when_missing` | Per-clause playbook setting: whether an absent clause is flagged as Missing or treated as compliant |
| Needs human check | Label on a finding whose quote failed verification or whose confidence was below 0.6 |
| Escalation | Moving a contract to the senior counsel queue, automatically (High tier) or by a reviewer |
| Queue | The work list a contract sits in: contract manager or senior counsel |
| Engine | What performs extraction and classification: the rules baseline or an LLM provider |
| Rules baseline | ClauseFlow's regex-based engine: free, offline and the comparison point in the evaluation |
| Persona / demo mode | Signing in as a seeded demo user without a password; for synthetic data only |

## AI and evaluation terms

| Term | Meaning |
|---|---|
| LLM | Large language model, such as Claude |
| Hallucination | Model output that sounds right but is not supported by the source |
| Verbatim verification | Checking in code that the model's quote appears word for word in the contract |
| Structured output | A model reply constrained to a JSON schema |
| Prompt versioning | Keeping prompts in versioned files and recording the version on every review |
| RAG | Retrieval-augmented generation: giving the model relevant retrieved text (here, contract excerpts and the playbook rule) with the prompt |
| BM25 | A classic search-engine ranking formula, used here to find the passages most likely to contain each clause |
| Human-in-the-loop | A design in which people review and decide on AI output |
| CUAD | Contract Understanding Atticus Dataset: 510 commercial contracts with expert clause annotations in 41 categories, from The Atticus Project (CC BY 4.0) |
| Development split / test split | Contracts used to tune prompts and keywords vs held-out contracts used only to report results |
| Precision | Of the clauses the system extracted, the share that were correct |
| Recall | Of the clauses that were really there, the share the system found |
| F1 | A single score that balances precision and recall (their harmonic mean) |
| Micro-average | An average that pools all clauses together before computing the metric |
| Red-flag recall | Of the true red flags, the share the system labelled D3; the most important error to avoid missing |
| Confusion matrix | A table of predicted vs true labels showing which levels get mixed up |

## Delivery and platform terms

| Term | Meaning |
|---|---|
| BRD | Business requirements document |
| FR / NFR | Functional / non-functional requirement |
| MoSCoW | Prioritisation: Must, Should, Could, Won't (this release) |
| SIPOC | Suppliers, Inputs, Process, Outputs, Customers: a one-page process overview |
| RACI | Responsible, Accountable, Consulted, Informed: who does what |
| BPMN | Business Process Model and Notation: the standard notation for process diagrams |
| Traceability matrix | A table linking each requirement to its design, tests and UAT scripts |
| UAT | User acceptance testing: business users confirming the solution meets requirements |
| RAID log | Risks, assumptions, issues and dependencies |
| Cutover | The planned steps for switching to the new system at go-live |
| Hypercare | A period of extra support right after go-live |
| ADR | Architecture decision record |
| Microsoft Entra ID | Microsoft's identity service (formerly Azure Active Directory); provides sign-in and app roles |
| Managed identity | An Azure identity for an app, so it can reach other Azure services without stored passwords |
| Key Vault | Azure's service for secrets such as passwords and API keys |
| Container Apps | Azure's service for running containers; can scale to zero when idle |
| Amazon Bedrock | AWS's service for using foundation models, including Anthropic's Claude |
| Terraform | A tool that defines cloud infrastructure as code |
| CI/CD | Continuous integration and delivery: automatic tests, builds and deployments |
| OIDC (in CI/CD) | Lets GitHub Actions sign in to Azure without a stored secret |
