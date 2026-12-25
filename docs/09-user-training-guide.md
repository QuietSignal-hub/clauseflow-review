# 09 — User Training Guide: ClauseFlow Review

> **Fictional client.** Northfield Components Inc. is fictional. In the demo, you pick a persona instead of signing in.
> Never upload confidential documents to the demo.

## 1. Before you start

| Item | What to know |
|---|---|
| Signing in | **Demo:** choose a persona (Marcus, Priya, Elena or Alex) from the picker in the header. **Production:** sign in with your Microsoft work account; IT assigns your role. |
| Your role decides what you see | Requester, Reviewer, Counsel or Admin (Section 6) |
| Engine badge | The header shows what reviewed the contract, for example "Rules baseline (no AI)" or "Claude on Amazon Bedrock". Each review also records it. |
| The golden rule | The AI suggests; you decide. Nothing is approved until a person decides every finding. |

## 2. Quick start: Requester (Marcus, procurement)

1. **Contracts → New contract** (Upload screen).
2. Choose the file: PDF, DOCX or TXT, up to 20 MB and 50 pages.
3. Fill in supplier name, contract type, category and estimated value. All are required.
4. Click **Submit**. The contract page shows **Processing** and updates by itself, usually within a minute or two.
5. Watch the status:

   | Status | Meaning |
   |---|---|
   | Processing | The system is reviewing the clauses |
   | In review | With a contract manager |
   | Escalated | With senior counsel (high risk, or escalated by a reviewer) |
   | Approved | You can proceed to signature |
   | Negotiate | Read the outcome notes; go back to the supplier |
   | Failed | The file could not be read (for example a scanned PDF); upload a readable copy |

6. When the supplier sends revised paper, open the contract and use **Upload revised version**.

You cannot open the detailed review, decide findings, publish the playbook or view the audit log.

## 3. Quick start: Reviewer (Priya, contract manager)

1. **Contracts → My queue** lists the contracts waiting for a contract manager.
2. Open a contract, then **Open review**.
3. Read the header: AI score and tier (frozen), final score and tier (updates with your decisions), engine and model,
   playbook version.
4. Work through the findings from the top; the worst come first. For each finding:
   - read the rationale and the playbook rule (preferred, fallback, red flag);
   - click the page reference to see the clause highlighted in the document;
   - decide: **Accept** (you agree), **Override** (choose the correct level and give a reason), or **Escalate** (send
     the contract to senior counsel).
5. Treat **Needs human check** as a prompt to read the document yourself: the quote could not be verified or the
   confidence was low.
6. When every finding is decided, click **Complete review** and choose **Approve** or **Negotiate**, with notes for
   procurement.
7. Use **Export** (Markdown or PDF) to send the findings and negotiation points to the requester.

You cannot decide High-risk or escalated contracts; you can still read them.

## 4. Quick start: Senior counsel (Elena)

- **My queue** shows High-risk contracts and anything a reviewer escalated.
- Decide findings and complete reviews exactly as a reviewer does; you can decide any contract.
- **Playbook:** edit positions, weights or keywords and **Publish** a new version with a note. Old versions stay
  read-only; reviews keep the version they used; new reviews use the new version.
- **Audit:** filter by contract or review to see every AI output and decision with who and when.

## 5. Quick start: Admin (Alex, IT)

- Publish playbook versions (after Senior Counsel approves the change), view the audit log and the dashboard.
- In production, assign users to app roles in Microsoft Entra ID.
- Engine, storage and sign-in settings are deployment settings; see the [deployment runbook](08-deployment-runbook.md).

## 6. What each role can do

| Action | Requester | Reviewer | Counsel | Admin |
|---|---|---|---|---|
| Upload a contract or revised version | Yes | Yes | No | Yes |
| See contracts, the playbook and the dashboard | Yes | Yes | Yes | Yes |
| Open a review, compare versions, export | No | Yes | Yes | Yes |
| Decide findings and complete reviews | No | Low and Medium, not escalated | All | No |
| Publish a playbook version | No | No | Yes | Yes |
| View the audit log | No | No | Yes | Yes |

## 7. Screen by screen

| Screen | Where | What you see | What you can do |
|---|---|---|---|
| S1 Upload | `/contracts/new` | File picker and metadata form; limits; a reminder not to upload confidential files in the demo | Submit a new contract |
| S2 Contract list | `/contracts` | Supplier, type, value, status, tier, queue, upload date | Filter by tier, status, queue, supplier; switch to My queue |
| Contract detail | `/contracts/:id` | Metadata, status, outcome and notes, versions with their reviews | Open the review (by role); upload a revised version |
| S3 Review report | `/reviews/:id` | AI and final score and tier; findings grouped by severity with rationale, rule, source text, page and confidence | Accept, override, escalate; complete; export; compare versions |
| S4 Document viewer | Beside the review | The contract text page by page, with the selected clause highlighted | Jump between findings and pages |
| S5 Playbook | `/playbook` | Current clauses, weights and positions; version history | Counsel and Admin: edit and publish |
| S6 Dashboard | `/dashboard` | Totals, tier mix, top deviating clauses, average review minutes, AI agreement rate, reviews per week | Read only |
| Audit log | `/audit` | Events newest first with user (or System), time and details | Counsel and Admin: filter by contract or review |

## 8. Reading the results

**Deviation levels**

| Level | Label | Meaning | What to do |
|---|---|---|---|
| D0 | Compliant | Matches Northfield's preferred position | Usually accept |
| D1 | Fallback | Not preferred, but within the acceptable fallback | Accept, or note a nice-to-have ask |
| D2 | Non-standard | Outside the fallback but not a red flag | Use judgment; often negotiate |
| D3 | Red flag | Matches a red-flag condition | Negotiate or escalate; on weight-4 and weight-5 clauses it makes the contract High risk |
| DM | Missing | The clause was not found | Check the document; if truly absent, ask the supplier to add it |

Some clauses are fine when absent. For example, no liquidated-damages clause means Northfield pays none, so C10 is
treated as compliant when missing.

**Risk tiers**

| Tier | Rule | Who reviews |
|---|---|---|
| Low | Score under 25 and no red flags | Contract manager, quick review |
| Medium | Score 25–49, or a red flag on a lower-weight clause | Contract manager, full review |
| High | Score 50 or more, or a red flag on a weight-4 or weight-5 clause | Senior counsel |

**Other labels**

| Label | Meaning |
|---|---|
| Needs human check | The AI's quote could not be found word for word, or its confidence was below 0.6. Read the document before deciding. |
| Confidence | How sure the engine was that it found the right clause (0 to 1). It is not the probability that the classification is right. |
| AI score and tier vs final score and tier | The AI result never changes. The final result is recalculated from your overrides. |
| Improved, worsened, unchanged | In a version comparison, whether a clause's severity went down, up or stayed the same. |

## 9. FAQ

| Question | Answer |
|---|---|
| Can the AI approve a contract? | No. Every finding needs a human decision, and only a person can complete a review. |
| Why is a clause "Missing" when I can see it in the document? | The keyword search did not find its wording. Override with the correct level and a reason, and tell Senior Counsel so keywords can be improved in the next playbook version. |
| Why can't I click Accept? | You are a Reviewer and the contract is High risk or escalated, or you are signed in as a Requester or Admin. |
| What does Escalate do? | It moves the whole contract to senior counsel. You can still read it but no longer decide it. |
| Why is the final score different from the AI score? | Your overrides changed the effective levels. The AI score stays as it was for the audit trail. |
| Can I edit the playbook in place? | No. Publishing creates a new version. Earlier reviews keep the version they used. |
| Which engine reviewed this contract? | It is shown on the review and recorded in the audit log. |
| Why was my upload rejected? | The file is over 20 MB or 50 pages, not PDF/DOCX/TXT, has no readable text (a scanned PDF without OCR), or a required field is empty. |
| Can I upload a real contract to the demo? | No. The demo is for synthetic and public CUAD contracts only. |
| Who can see what I decided? | Senior counsel and admins, in the audit log, with your name, time and reason. |
