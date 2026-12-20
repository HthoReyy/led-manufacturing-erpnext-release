# Service and API contracts

Companion to [plan.md](../plan.md) and [data-model.md](../data-model.md). Approved 2026-12-19 with corrections ([technical-approval.md](../technical-approval.md)).

## Endpoints

All in `led_planning.adapters.procurement_planning`. Reads use GET, changes use POST. The server derives identity, prices, dates, totals and permissions; none is trusted from the client.

| Endpoint | Input | Result | Roles |
|---|---|---|---|
| `find_runs` | Company | Material plans of this Company the user may read, newest first | Planner, Production Manager, Auditor, with MRP Run Read |
| `get_requirements` | Run | Consolidated Items, rows, warnings, existing proposals, number of other Approved forecasts covering the Item | Planner, Production Manager, Auditor, with MRP Run Read |
| `hand_over` | Run, Items (1–20), optional date window, confirmed Forecast Version when several cover the demand | One Draft per Item; an identical open Draft is returned, not repeated | Planner |
| `refresh_requirement` | Proposal, expected modified time | Full recalculation; Current, or Changed with differences | Planner, Production Manager |
| `list_proposals` | Company, state, Item, page | Paged list; level 1 fields only for roles that hold them | Proposal Read |
| `get_proposal` | Proposal | Requirement, alternatives, five status answers, linkage, history | Proposal Read; commercial part needs level 1 |
| `get_supplier_sources` | Proposal | Suppliers with a price for the Item, and the reference price | Purchasing Officer with native Read on each source |
| `preview_alternatives` | Proposal, alternatives | Calculated comparison with prices, lead times, minimum, packing, terms and their origin. Nothing is saved | Purchasing Officer with native Read on each source |
| `get_release_availability` | Proposal | Yes or no only | Proposal Read |
| `save_alternatives` | Proposal, alternatives, selected key, reasons, planned advance, expected modified time | Calculated Draft | Purchasing Officer |
| `submit_proposal` | Proposal, expected modified time | Pending Approval | Purchasing Officer |
| `decide` | Proposal, approve or reject, reason, proposals to replace, expected modified time | New state | Production Manager |
| `withdraw` / `cancel` | Proposal, reason, expected modified time | Draft / Cancelled | Submitter / creator for Draft; Production Manager for Approved |
| `revise` | Proposal | New Draft revision with copied alternatives, evidence read again | Purchasing Officer, Planner |
| `get_payment_projection` | Company, date range, optional supplier, page | Categories, weeks, reconciliation | By category, see permissions |

No endpoint creates, submits, changes or cancels a native document, Claim, recommendation review or release record.

## State changes

```mermaid
stateDiagram-v2
    [*] --> Draft: planner hands over
    Draft --> Pending: officer submits
    Pending --> Draft: submitter withdraws
    Pending --> Approved: manager approves
    Pending --> Rejected: manager rejects
    Draft --> Cancelled
    Approved --> Superseded: newer proposal approved
    Approved --> Cancelled: manager cancels
    Rejected --> [*]
    Superseded --> [*]
    Cancelled --> [*]
    note right of Approved: Decision only. Nothing is ordered.
```

A new revision is a new Draft record made from an Approved or Rejected proposal; the source record keeps its state, so `Rejected` is final for that record only. The approved revision stays in force until the new one is approved.

### Submission

1. Check role, Company, state and expected modified time.
2. Require `freshness` Current with `checked_at` on the current day. Otherwise refuse and ask the planner to refresh (AC-46).
3. Read every evidence source again with the officer's own permissions. Refuse if price, validity, supplier status or rule changed.
4. Recalculate quantities, feasibility, ranking and release fit. Require a reason when the selection differs from the recommendation, when it is not feasible, or when it has excess.
5. Refuse if the forecast check below reports a change.

The same submission repeated by the same user returns the saved result.

### Forecast check (AC-19)

A requirement is "Changed" when one of these holds:

- Its Forecast Version is no longer Approved.
- Another Approved version of the same Company was approved after the material plan was calculated, covers one of the same finished Items, and its period includes a demand date of the proposal.

Other Companies, other finished Items and periods that do not overlap have no effect. The system does not decide which of two Approved versions is authoritative. A material plan calculated later on the earlier version, while that version is still Approved, remains usable, but `hand_over` is refused until the planner confirms the version by name. The confirmed name and the number of other versions are kept in the history and shown to the officer and the approver. The confirmation must match the version of the plan; to use the other version, the planner calculates a plan from it. The check applies to hand-over, refresh, submission, approval, lists, the proposal view and the payment projection. It changes no native document.

### Approval

The approval has a long calculation without source locks and a short protected section. Only the protected section decides.

**Before protection**

1. Check role, Company, state and expected modified time. Refuse anyone who handed over, edited or submitted this revision.
2. Take the named lock for Company, warehouse and Item (the key of the accepted replenishment lock, with its own prefix), so competing approvals wait for each other. After 15 seconds, answer "busy, try again".
3. Check supplier, price, forecast and overlapping proposals, then recalculate the requirement with the approver's own permissions. A change found here is refused at once. Nothing found here approves anything.

**Protected section** (`services/decision_guard.py:protect`)

4. End the read transaction. Take the proposal lock, the purchase workflow lock and the supplier order rule lock, always in this order.
5. Lock every row and gap of the 76 source tables of the accepted Feature 003 source list, and of the settings table, in name order. Then lock the supplier, the price source, the order rules, this proposal and the approved proposals of the Item.
   - Every row lock is requested without waiting. If another session holds one, roll back, release everything and start step 4 again. After 15 seconds, refuse: "Other users are saving stock, orders or planning data. Nothing was approved. Try again in a moment."
   - A session that waits for nothing while it holds row locks cannot form a deadlock with a native writer.
6. Read the role, Company rights, proposal state and all source permissions again from committed data.
7. Open a new read-only snapshot and repeat every check of step 3 on it. Compare identity, quantity, UOM and date of every row. Any difference refuses the approval.
8. Save the new state and supersede the replaced proposals in the same transaction. Commit or rollback ends all locks.

**Why this is enough.** Native writers do not know the named locks. They are stopped by the row and gap locks, which the database applies to every insert, update and delete in those tables. A change committed before step 5 is in the snapshot of step 7. A change that comes later waits until the approval is saved and is then a legitimate later change: the next check reports "Changed" and the amount leaves Projected.

**Limits.** The protection reads up to 20,000 rows per table and 100,000 rows in total, as Feature 003 does. Above a limit the approval is refused. Saving in the listed tables waits in every Company while the section is open; measured times are in [final-qualification.md](../final-qualification.md). No Feature 003 file is changed, the release profile is not used, and nothing in this section can release a purchase.

`checked_at` records the time of the snapshot in step 7.

Any failure leaves everything unchanged. Repeating a completed decision by the same user with the same content returns the saved result.

## Calculations

### Quantity (`engine/procurement.py`)

- Covered requirement *R* = sum of rows in the window.
- Single delivery: raise *R* to the minimum, then round up to the packing multiple, both in purchase UOM; convert to Stock UOM.
- Split delivery: the user enters quantities. Each line must be a packing multiple. All lines with the same order date form one order, which must meet the larger of the supplier minimum and the native Item minimum.
- Excess = max(0, order − *R*). Open quantity = max(0, *R* − order).

### Feasibility

Shortage on day *d* = max(0, cumulative requirement to *d* − cumulative receipts to *d*), from first to last required date. Feasible only when every day is zero. An order date before today, or an unknown lead time, gives "Not confirmed" or "Not feasible" with its reason.

### Five answers

| Answer | Rule |
|---|---|
| Supplier eligibility | BR-005 |
| Delivery feasibility | Shortage is zero every day |
| Release compatibility | No excess, no past row, quantity fits Stock UOM, and the order is not above *R* |
| Release available now | Whether the Feature 003 profile is enabled for the site: yes or no only |
| Remaining shortage | Periods, quantities and open quantity after the last delivery |

### Recommendation

Filter eligible, then feasible. Sort by net goods cost, excess, first receipt date, supplier name. The first is recommended. The first one that is also release-compatible is the best releasable alternative. If both are the same, only one label is shown.

### Evidence choice

| Situation | Result |
|---|---|
| Several valid quotations | Latest quotation date, then latest creation |
| One quotation with several prices for the Item and UOM | The officer must choose the row |
| Quoted quantity differs from order quantity | Allowed; marked "quoted for a different quantity" |
| ERPNext Pricing Rules | Not applied; the comparison states this |
| Foreign currency | Visible, not eligible |

## Native linkage

1. Take Claims whose `base_key` is in the proposal and whose creation time is within the approval period (`approved_at` to `closed_at`).
2. A Draft MR counts as released. For a submitted MR, call `reconcile_purchase_request` with `material_pool=True`. Its source input is limited to the Item, confirmed as purchased without BOM, and the purchase warehouse. No planning recalculation is needed to view linkage. The approval callback checks that the Claim belongs to the proposal period and returns no MRP content.
3. Place each unit of a requirement row in one stage (BR-014). *M* = quantity on the MR, *O* = ordered on linked PO rows, *V* = received on those rows:

   | Stage | Quantity |
   |---|---|
   | Not requested | *R* − *M* |
   | Requested, not ordered | *M* − *O* |
   | On order | *O* − *V* |
   | Received | *V* |

   Required: 0 ≤ *V* ≤ *O* ≤ *M* ≤ *R*. Anything else, or a refusal by that function, is "Needs Review". Cancelled documents contribute nothing. An amended document is "Needs Review".
4. A PO from a supplier other than the approved one counts as covered, with the warning "Different supplier".
5. When an approved proposal is refreshed, its own documents must explain the whole difference. The check replays verified native quantities on the full saved MRP snapshot, then filters to the proposal window. Received quantity adds to opening stock, on-order quantity uses the PO delivery date and an unconverted request keeps its original demand identity. The accepted MRP may allocate a receipt to earlier demand outside the proposal window. Every outstanding row in the window must agree with the fresh plan. Each unit is used in one stage only. Any other difference means "changed".

| Proposal state | Projected quantity |
|---|---|
| Approved and current | Order quantity − ordered quantity. After all requirement rows are ordered, remaining excess is dropped |
| Approved but changed, or supplier no longer eligible | None; its amount is listed under "Needs review" |
| Superseded or Cancelled | Released quantity not yet ordered, at the earlier price, labelled "Released, not ordered" |
| Draft, Pending, Rejected | None |

Freshness is the result of the last authorized check. A proposal not checked today is in the separate line "pending revalidation" with its last check date. The planner or manager can refresh it. Viewing the page never starts a recalculation.

## Payment projection (`engine/payment_projection.py`)

Inputs are plain rows; the module does not access the database.

### Amounts

| Amount | Formula |
|---|---|
| PO row gross price | Net amount per unit × (1 + tax share), only if every tax row is a percentage of net total and no Item tax template applies; otherwise "tax not determined" |
| Committed for a PO | Sum of max(0, ordered − invoiced quantity) × gross price − advance **now** allocated to that PO. Not below zero |
| Cash paid for a PO | Payment Entry amounts now referring to the PO + amounts on invoices whose reference names this PO as the original advance |
| Payable | Native outstanding amount of the invoice |
| Paid | Payment Entry reference amounts to those POs and invoices, with payment date in the selected period |
| Other settlement | Ledger amounts against the invoice from documents other than Payment Entry, by document |

A Payment Entry with deductions and one reference counts the cash part as Paid and the deduction as other settlement. With several references, the deduction is Unresolved.

### Checks that produce "Unresolved"

| Check | Compared values |
|---|---|
| Advance on PO | Payment Entry references on the PO **plus** amounts on invoices that name this PO as the original advance, against native "Advance Paid" |
| Invoice | Invoice total against outstanding, payments and other settlements |
| Advance above open value | Advance remaining after Committed reaches zero |
| Invoice row | Missing or inconsistent PO row reference |
| Returns | Debit note linked to a PO row; quantity is not put back automatically |
| PO with an advance and an invoice, read without Payment Entry access | The PO is left out of Committed and listed with its open value. The line is marked incomplete |

**Runtime finding (V5).** ERPNext 16.54.0 keeps the whole cash advance in the PO field "Advance Paid" after a part moves to an invoice. It is reduced only when the invoice is cancelled and the link is removed. Without Payment Entry access, the order’s gross open value is shown under Unresolved and excluded from Committed.

### Dates

1. Invoice: schedule rules in [native-integration.md](../native-integration.md) section 5.
2. PO: remaining planned advance on the PO date, then the rest by terms from the expected receipt date of each row.
3. Proposal: planned advance on the order date, then the rest by terms for each delivery line.
4. Remaining planned advance on a PO = max(0, planned percentage × PO value linked to that proposal − **cash paid for that PO**), never above the open commitment. It is zero once the PO has any submitted or cancelled invoice (BR-015). The amount stays in Committed and is dated by terms.
5. Native term calculation is reused through `get_payment_term_details`. If the result has no date, the amount is undetermined.

### Projected lines and totals

Every projected amount carries two independent labels: *verified today* or *pending revalidation*, and *releasable* or *advisory only*. The view shows three lines: verified and releasable; pending and releasable; advisory only, with its verified and pending part. Four totals follow: everything, without pending, without advisory, without both. A total is withheld when any category in it is not readable or not complete.

Released quantity of a closed proposal is proven by its Material Request. It is shown as verified.

### Scope limits

One request handles at most 1,000 open POs, 5,000 open PO rows and 2,000 open invoices. Above a limit, the page asks for a supplier or a shorter period. It never shows a partial total.

## Errors

| Message type | When | Effect |
|---|---|---|
| Requirement changed | Freshness failure | Nothing saved; differences shown |
| Source no longer valid | Price, rule or supplier changed | Nothing saved |
| Already decided | A competing proposal was approved | Link to it, if readable |
| Busy | Lock not obtained | Retry is safe |
| Not permitted | Role, Company or source right missing | No names, counts or amounts |
| Scope too large | Limit exceeded | Narrower filter requested |
| Feature unavailable | Tables not installed | No calculation |
