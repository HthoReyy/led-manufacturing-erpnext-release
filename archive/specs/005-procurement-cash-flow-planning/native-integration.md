# Native integration boundaries

Companion to [spec.md](spec.md). It answers two questions: which approved proposals can be carried into native procurement with exact lineage, and how money is counted once across native documents.

All statements marked **source** were read from code at `486ae41c6d47b2ecf2e16b684d536b9a1144ba43` (led_planning), ERPNext 16.54.0 and its accounts code. Nothing here had been executed on a site when it was written. Later runtime evidence, including what is still missing, is listed in [research.md](research.md) under "Established by source only". `APP` = `custom_apps/led_planning/led_planning`, `ERP` = the Bench `apps/erpnext/erpnext`.

## 1. Operational boundary

```text
Saved MRP run → Procurement Proposal → proposal approval          Feature 005 (decision support)
───────────────────────────────────────────────────────────────────────────────────────────────
→ release activation → recommendation review → MR Draft + Claim    Feature 003, unchanged
→ MR submit → PO → PR → PI → Payment Entry                         ERPNext native, human actions
```

- Feature 005 calls no document-creating path. Proposal approval writes no recommendation review, Claim, Material Request or Purchase Order.
- While operational release is disabled, users can still build, compare, approve and project proposals. The page states that release is unavailable and offers no alternative ordering action.
- Independent native Purchase Orders stay readable under the accepted planning rules. Feature 005 neither creates them nor recommends them as a workaround, and never links them to a proposal.

## 2. Can a proposal keep exact lineage?

Feature 003 binds one recommendation row to one Claim and one Material Request with one line. Item, warehouse, required date and quantity must match exactly (**source**: `APP/services/replenishment.py:claim_existing_or_create`, `APP/services/release_control.py:issue`).

The many-to-many part happens later, at the Purchase Order. A PO may contain many rows, each linked to its own MR row, and one MR row may be ordered by several PO rows. The only quantity limit is that the ordered total must not exceed the MR quantity (**source**: `APP/adapters/purchase_lineage.py:reconcile_purchase_request`, line 122).

| Case | Lineage | Feature 005 treatment |
|---|---|---|
| **Consolidation**: several requirement rows, one order | One MR per row; one PO with one linked row per MR | Releasable. The proposal lists each requirement row and its quantity |
| **Split delivery**: one requirement row across deliveries | One MR row ordered by two PO rows with different delivery dates | Releasable while the ordered total stays within the MR row |
| **Earlier delivery** than the required date | The MR keeps the required date; the PO row carries the delivery date | Releasable |
| **Minimum quantity met by real need** | Native checks the minimum on the Item total of the whole PO (`ERP/buying/doctype/purchase_order/purchase_order.py:validate_minimum_order_qty`) | Releasable |
| **Order below the covered requirement** | The unordered balance stays open on the last MR row | Releasable, but **not feasible** unless verified supply covers the balance. Open quantity and date are shown |
| **Excess above the requirement** | No recommendation, Claim or MR row exists for the excess. A linked PO row that includes it fails with "Needs Review" | **Advisory only** – see section 3 |
| **Required date already passed** | Native MR cannot carry the date; the accepted MM row is not actionable | Advisory only |

"Releasable" means that the accepted contract can represent the case. It says nothing about delivery in time or about the current availability of release. It is a property shown on the proposal, not an authorization. It was established from source; the isolated end-to-end run followed (phases `b` and `settle`).

### Conditions inherited from Feature 003

These limit how a proposal is carried out. Feature 005 displays them and changes none of them (**source**: `APP/services/release_control.py`).

1. The run's planning date must be the current day at activation and at each release. A proposal approved on a later day therefore needs a refreshed run.
2. Recommendation review in the active run remains a separate decision. A release batch holds at most 50 rows.
3. A changed source blocks further release until replanning. The required rows should be released before other procurement changes are made.
4. Another run can be activated only after all earlier purchase obligations are fully ordered and received. In practice this allows one procurement round at a time.
5. Any open Material Request not owned by the release blocks activation.
6. Amended, closed or on-hold POs, returns and rejected receipts make the lineage "Needs Review".
7. Operational release covers one to three finished goods per run.

One native prerequisite also applies: a consolidated PO repeats the same Item on several rows, which requires the Buying Settings option "Allow Item to be added multiple times in a transaction". If it is off, the buyer needs separate POs. The setting was not read on any site.

## 3. Limitation for owner decision: excess quantity

A supplier minimum or packing multiple can force an order above the real requirement. There is no exact contract for that excess today.

| Option | Effect | Assessment |
|---|---|---|
| **A. Advisory only (recommended, used in the spec)** | Excess is calculated, priced and approved as information. A proposal with excess is not releasable | No change to accepted safeguards |
| B. Separate manual MR for the excess | Feature 003 treats it as unmanaged and blocks later activation and replanning of that Item | Rejected: breaks the release cycle |
| C. Add an "excess" Claim type | Exact lineage for excess | Redesigns Feature 003; needs its own scope and approval |
| D. Order the excess on an unlinked PO row | Technically readable as independent supply | Not offered: an obligation outside release control |

Under option A the user still has three legitimate ways to reach a releasable proposal:

- extend the MRP run so that later **real** demand absorbs the quantity (scenario S3);
- obtain the supplier's written agreement to the exact quantity;
- choose another eligible supplier.

## 4. Financial categories

All amounts are in Company currency. Each amount comes from a named document row.

| Category | Definition | Source |
|---|---|---|
| **Projected** | Approved, current proposal quantity not yet covered by a verified PO row × proposal price. A Material Request alone does not move it. Split into **releasable** and **advisory only** | Proposal |
| **Committed** | For each submitted PO row: quantity not yet invoiced × PO price, less advance still allocated to that PO | Purchase Order, linked invoice rows, Payment Entry references |
| **Actual outstanding payable** | Outstanding amount of submitted Purchase Invoices | Purchase Invoice |
| **Actual payment** | Amounts of submitted Payment Entries allocated to those POs or invoices | Payment Entry references |

### How double counting is prevented

| Transition | Evidence required | Never used as evidence |
|---|---|---|
| Projected → Committed | Requirement identity → Claim → MR row → PO row | Same supplier, Item, date or similar amount |
| Committed → Payable | Invoice row referencing the PO row | Invoice total compared with PO total |
| Advance on PO → advance on invoice | Payment Entry reference moved by native allocation, which records the original PO (`ERP/accounts/utils.py:update_reference_in_payment_entry`) | A percentage of the invoice |
| Payable → Paid | Payment Entry reference to the invoice | Difference between two balances |

A Payment Entry amount is counted once as paid, whether it currently refers to the PO or to the invoice.

### Reconciliation rule

Future cash is Projected + Committed + Payable. Four totals apply the independent freshness and release-compatibility filters described in [the payment contract](contracts/procurement-planning.md#projected-lines-and-totals). Paid, Unresolved and other settlements are separate figures.

The categories do **not** always add up to the original proposal value. They satisfy:

```text
Projected + Committed + Payable + Paid + Other settlement
  = Original proposal value + Price variance + Tax variance + Quantity variance
```

- **Price variance** = (invoice price − PO price) × invoiced quantity, plus (PO price − proposal price) × ordered quantity.
- **Tax variance** = actual tax less expected tax for the same quantity, shown separately from price.
- **Quantity variance** = value of ordered quantity closed without invoicing, as a negative amount.
- **Other settlement** = invoice balance reduced by a debit note, Journal Entry or write-off. It is never labelled as payment.

Anything left over is shown as **Unresolved** with the document that caused it. It is never spread across the categories.

### Cases

| Case | Treatment |
|---|---|
| Partial PO | Ordered part is Committed; the rest stays Projected |
| Proposal replaced after a partial purchase | Ordered part stays Committed. Quantity requested but not ordered stays Projected at the earlier price. The new proposal covers only rows still required |
| Linked PO from another supplier | Committed at its own price; quantity counts as covered; warning "Different supplier" |
| Excess after all requirement rows are ordered | Leaves Projected; kept as information on the proposal |
| Partial receipt | Changes stock and expected invoice date only; shown as "received, not invoiced" inside Committed |
| Partial invoice | Invoiced quantity leaves Committed at PO price; the invoice amount enters Payable |
| Planned advance | Dates part of the Projected or Committed amount; adds nothing |
| Actual advance | Paid when submitted; reduces the Committed amount of the referenced PO, and its planned part first |
| Advance allocated to an invoice | Uses the amount recorded on the allocation, whatever its proportion |
| Payment with no document reference | "Unallocated payment" for the supplier; deducted from nothing |
| Advance above the uninvoiced PO value | Committed stops at zero; the remainder is Unresolved |
| Cancelled invoice | Its quantity returns to Committed. Native unlinking may leave the advance with no PO reference (`ERP/accounts/utils.py:remove_ref_doc_link_from_pe`); it then becomes Unallocated payment |
| Cancelled or amended PO | Cancelled PO contributes nothing. An amended PO is Committed, but its proposal link becomes Needs Review |
| Closed PO | Uninvoiced part leaves Committed and appears as quantity variance |
| Invoice row without a PO row reference | Payable is counted; no PO is reduced; flagged as unlinked |
| Invoice without any PO | Shown on its own line, "Invoices without a purchase order" |
| Foreign currency | Shown separately; excluded from totals |

**Limits on tax.** Payables and payments are tax-inclusive. Projected and Committed amounts are tax-inclusive only when the quotation or PO states its taxes and they can be attributed to the open quantity. Otherwise the amount is labelled "tax not determined" and the combined tax-inclusive totals are withheld.

## 5. Payment dates

| Category | Date used | Label |
|---|---|---|
| Payable | Due date and outstanding amount of each native invoice schedule row | Actual due date |
| Committed and Projected | Native Payment Terms applied to the expected invoice date | Projected date |
| Planned advance | Order date | Planning assumption |

- **Expected invoice date** = expected receipt date. This is a visible planning assumption. A PO row uses its confirmed expected delivery date, or else its required-by date.
- The native PO payment schedule is not used for projection because it starts from the PO date, before any invoice exists (`ERP/controllers/accounts_controller.py:set_payment_schedule`).
- Terms come from the PO when it has them, otherwise from the Supplier. The native Supplier Quotation has no terms field.
- **Advances cannot be read from native terms.** Terms count days from an invoice date or the end of its month; none of them means "payable on order". A planned advance percentage must therefore be entered on the proposal with its reason.
- With no terms, the amount goes to "Date not determined".

**Invoice schedule.** Native payments change a schedule row only when the payment names that term (`ERP/accounts/doctype/payment_entry/payment_entry.py:update_payment_schedule`). Rows can therefore stay too high. The rules are applied in this order (scenario S9):

| Condition | Dated | Date not determined |
|---|---|---|
| All rows have the same due date | Full outstanding balance on that date | Nothing |
| Rows total **more** than the outstanding balance | Nothing: an unattributed settlement may belong to any row | Full outstanding balance |
| Rows total the balance or less | Each row that has a date and whose amount less paid and discount equals its outstanding | Balance not covered by those rows |

No amount is moved between rows to make them fit.

Other rules:

- Amounts past due stay visible as "Overdue" and are not moved to the current week.

## 6. Isolated end-to-end verification

The releasable cases in section 2 need a test site with operational release enabled. The existing Feature 004 disposable site has release disabled and lacks the Feature 003 release record, so it cannot be used as it is.

**Approved in principle (D5), design only:** a new disposable site with its own database, the Feature 003 profile enabled only there, and labelled demonstration data. The design is in [quickstart.md](quickstart.md). Provisioning, enablement and writes were authorized separately on 2026-12-19 ([technical-approval.md](technical-approval.md)) and carried out on the isolated site only.
