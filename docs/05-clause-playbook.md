# 05. Clause Playbook v1.0

> Generated from `playbook/playbook_v1.yaml` by `scripts/render_playbook_doc.py`. Edit the YAML, then re-run the script.
> In the running app, Senior Counsel publishes new versions from the Playbook screen; every review records the version it used.

Northfield Components (fictional) buy-side positions for supplier agreements. Each clause has a **preferred**
position, an acceptable **fallback**, and a **red flag** that always needs Senior Counsel. The **weight** (1-5)
reflects business impact and drives the risk score (total weight: 36).

## Summary

| Code | Clause | Weight | Preferred | Fallback | Red flag | If missing |
|---|---|---|---|---|---|---|
| C1 | Limitation of liability | 5 | Mutual cap at 12 months' fees, with carve-outs for confidentiality, IP infringement, and gross negligence. | Cap at total contract value. | Northfield's liability is uncapped, or the supplier's cap is below 6 months' fees. | Flag as DM |
| C2 | Termination for convenience | 4 | Northfield may terminate on 30 days' notice. | Northfield may terminate on 60-90 days' notice. | Northfield has no termination-for-convenience right, or only the supplier does. | Flag as DM |
| C3 | Auto-renewal | 4 | No auto-renewal; renewal only by mutual written agreement. | Auto-renews for 1 year with 60 or more days' non-renewal notice. | Auto-renews for more than 1 year, or the non-renewal notice window is under 30 days. | Flag as DM |
| C4 | Governing law | 2 | Massachusetts law. | Any US state. | Non-US governing law. | Flag as DM |
| C5 | IP ownership | 5 | Deliverables created for Northfield are owned by Northfield. | Northfield receives a perpetual, royalty-free license. | Supplier owns deliverables with no license to Northfield. | Flag as DM |
| C6 | Warranty | 3 | Warranty of 24 months or more. | Warranty of 12-24 months. | Warranty under 12 months, or warranty disclaimed entirely. | Flag as DM |
| C7 | Assignment and change of control | 3 | Supplier may not assign without Northfield's consent; Northfield may assign to affiliates. | Mutual consent requirement. | Supplier may assign freely, or Northfield cannot assign at all. | Flag as DM |
| C8 | Audit rights | 3 | Northfield may audit supplier records annually on reasonable notice. | Audit limited to once per year with 30 days' notice. | No audit right. | Flag as DM |
| C9 | Insurance | 3 | Supplier carries general and product liability insurance of $5M or more. | Coverage of $2M-$5M. | No insurance obligation, or coverage under $2M. | Flag as DM |
| C10 | Liquidated damages | 4 | No liquidated damages payable by Northfield. | Liquidated damages that are capped and mutual. | Northfield pays uncapped or one-sided liquidated damages. | Compliant (absence is the preferred position) |

## Deviation levels

| Level | Meaning | Severity points |
|---|---|---|
| D0 Compliant | Matches the preferred position | 0 |
| D1 Fallback | Within the acceptable fallback range | 1 |
| D2 Non-standard | Outside the fallback, not a red flag; needs reviewer judgment | 2 |
| D3 Red flag | Matches a red-flag condition | 3 |
| DM Missing | Expected clause not found | 3 if weight >= 4, otherwise 2 |

## Risk score and tier

```
risk_score = 100 x sum(severity_i x weight_i) / sum(3 x weight_i)     (over all playbook clauses)
```

| Tier | Rule | Routing |
|---|---|---|
| Low | Score under 25 and no D3 | Contract manager queue |
| Medium | Score 25-49, or a D3 on a clause with weight 3 or less | Contract manager queue |
| High | Score 50 or more, or any D3 on a clause with weight 4 or more | Escalated to Senior Counsel |

## Clause details

### C1. Limitation of liability (weight 5)

**What it is:** A clause that caps or limits the amount either party can be liable for under the agreement (for example "aggregate liability shall not exceed the fees paid in the prior 12 months"), or that states a party's liability is unlimited.

- **Preferred:** Mutual cap at 12 months' fees, with carve-outs for confidentiality, IP infringement, and gross negligence.
- **Fallback:** Cap at total contract value.
- **Red flag:** Northfield's liability is uncapped, or the supplier's cap is below 6 months' fees.
- **If missing:** flagged as DM (Missing)
- **CUAD categories (for evaluation):** Cap On Liability, Uncapped Liability
- **Locate keywords:** `limitation of liability`, `aggregate liability`, `total liability`, `in no event`, `shall not exceed`, `cap on liability`, `unlimited liability`, `liable`, `consequential damages`

### C2. Termination for convenience (weight 4)

**What it is:** A right to end the agreement without cause (for convenience, for any reason, or without reason) by giving notice, as opposed to termination for breach.

- **Preferred:** Northfield may terminate on 30 days' notice.
- **Fallback:** Northfield may terminate on 60-90 days' notice.
- **Red flag:** Northfield has no termination-for-convenience right, or only the supplier does.
- **If missing:** flagged as DM (Missing)
- **CUAD categories (for evaluation):** Termination For Convenience
- **Locate keywords:** `termination for convenience`, `for convenience`, `without cause`, `for any reason`, `terminate this agreement`, `may terminate`

### C3. Auto-renewal (weight 4)

**What it is:** How the agreement renews after its initial term: automatic (evergreen) renewal, the length of each renewal term, and the notice needed to stop a renewal.

- **Preferred:** No auto-renewal; renewal only by mutual written agreement.
- **Fallback:** Auto-renews for 1 year with 60 or more days' non-renewal notice.
- **Red flag:** Auto-renews for more than 1 year, or the non-renewal notice window is under 30 days.
- **If missing:** flagged as DM (Missing)
- **CUAD categories (for evaluation):** Renewal Term, Notice Period To Terminate Renewal
- **Locate keywords:** `automatically renew`, `renew automatically`, `auto-renew`, `renewal term`, `successive`, `non-renewal`, `renewal`, `renew`, `evergreen`

### C4. Governing law (weight 2)

**What it is:** The jurisdiction whose law governs the interpretation and enforcement of the agreement.

- **Preferred:** Massachusetts law.
- **Fallback:** Any US state.
- **Red flag:** Non-US governing law.
- **If missing:** flagged as DM (Missing)
- **CUAD categories (for evaluation):** Governing Law
- **Locate keywords:** `governing law`, `governed by`, `laws of the state`, `laws of the commonwealth`, `construed in accordance`

### C5. IP ownership (weight 5)

**What it is:** Who owns intellectual property in deliverables, work product, or inventions created under the agreement, including assignments of rights and licenses back.

- **Preferred:** Deliverables created for Northfield are owned by Northfield.
- **Fallback:** Northfield receives a perpetual, royalty-free license.
- **Red flag:** Supplier owns deliverables with no license to Northfield.
- **If missing:** flagged as DM (Missing)
- **CUAD categories (for evaluation):** Ip Ownership Assignment
- **Locate keywords:** `intellectual property`, `work product`, `work made for hire`, `deliverables`, `right, title and interest`, `ownership`, `proprietary rights`, `license`

### C6. Warranty (weight 3)

**What it is:** The supplier's warranty that products or services conform and are free from defects, and how long that warranty lasts; or a disclaimer of warranties.

- **Preferred:** Warranty of 24 months or more.
- **Fallback:** Warranty of 12-24 months.
- **Red flag:** Warranty under 12 months, or warranty disclaimed entirely.
- **If missing:** flagged as DM (Missing)
- **CUAD categories (for evaluation):** Warranty Duration
- **Locate keywords:** `warranty period`, `free from defects`, `defects in material`, `warrants`, `warranty`, `as is`, `disclaims`

### C7. Assignment and change of control (weight 3)

**What it is:** Whether either party may assign or transfer the agreement (including on a change of control) and whether the other party's consent is required.

- **Preferred:** Supplier may not assign without Northfield's consent; Northfield may assign to affiliates.
- **Fallback:** Mutual consent requirement.
- **Red flag:** Supplier may assign freely, or Northfield cannot assign at all.
- **If missing:** flagged as DM (Missing)
- **CUAD categories (for evaluation):** Anti-Assignment, Change Of Control
- **Locate keywords:** `change of control`, `transfer this agreement`, `assignment`, `assign`, `delegate`

### C8. Audit rights (weight 3)

**What it is:** A right to audit, inspect, or examine the other party's books, records, or facilities to verify compliance with the agreement.

- **Preferred:** Northfield may audit supplier records annually on reasonable notice.
- **Fallback:** Audit limited to once per year with 30 days' notice.
- **Red flag:** No audit right.
- **If missing:** flagged as DM (Missing)
- **CUAD categories (for evaluation):** Audit Rights
- **Locate keywords:** `audit`, `books and records`, `records relating`, `inspect`, `examine`

### C9. Insurance (weight 3)

**What it is:** The supplier's obligation to carry insurance (general liability, product liability, and similar) and the minimum coverage amounts.

- **Preferred:** Supplier carries general and product liability insurance of $5M or more.
- **Fallback:** Coverage of $2M-$5M.
- **Red flag:** No insurance obligation, or coverage under $2M.
- **If missing:** flagged as DM (Missing)
- **CUAD categories (for evaluation):** Insurance
- **Locate keywords:** `general liability`, `product liability`, `per occurrence`, `certificate of insurance`, `insurance`, `insured`, `coverage`

### C10. Liquidated damages (weight 4)

**What it is:** A pre-agreed amount of damages (or a formula) payable on a specified breach such as late delivery or early termination, and which party pays it.

- **Preferred:** No liquidated damages payable by Northfield.
- **Fallback:** Liquidated damages that are capped and mutual.
- **Red flag:** Northfield pays uncapped or one-sided liquidated damages.
- **If missing:** treated as compliant, because absence is the preferred position
- **CUAD categories (for evaluation):** Liquidated Damages
- **Locate keywords:** `liquidated damages`, `as liquidated`, `late delivery`, `service credits`, `penalty`
