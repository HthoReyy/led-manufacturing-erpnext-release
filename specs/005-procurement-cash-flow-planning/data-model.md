# Data model

Companion to [plan.md](plan.md). Design approved 2026-12-19 with corrections. Two new DocTypes, no Custom Field, no change to an existing DocType.

```mermaid
erDiagram
    LED_MRP_RUN ||--o{ LED_PROCUREMENT_PROPOSAL : "source requirement"
    LED_PROCUREMENT_PROPOSAL ||--o{ LED_PROCUREMENT_PROPOSAL : "revision or replacement"
    LED_SUPPLIER_ORDER_RULE }o--o{ LED_PROCUREMENT_PROPOSAL : "copied as evidence"
    SUPPLIER_QUOTATION }o--o{ LED_PROCUREMENT_PROPOSAL : "copied as evidence"
    LED_PROCUREMENT_PROPOSAL ||..o{ LED_REPLENISHMENT_CLAIM : "derived by identity, not stored"
    LED_REPLENISHMENT_CLAIM ||--|| MATERIAL_REQUEST : "Feature 003"
    MATERIAL_REQUEST ||--o{ PURCHASE_ORDER_ITEM : "native row link"
    PURCHASE_ORDER_ITEM ||--o{ PURCHASE_INVOICE_ITEM : "native row link"
    PAYMENT_ENTRY_REFERENCE }o--|| PURCHASE_ORDER_ITEM : "advance, at PO level"
```

## LED Procurement Proposal

One record is one revision of a decision for one Item. Naming: `LED-PP-.#####`. Not submittable. All writes go through the service; roles receive Read only.

| Field | Type | Level | Constraint |
|---|---|---|---|
| `root_proposal` | Link to itself | 0 | Empty on revision 1; otherwise the first revision. Same Company, warehouse and Item |
| `revision` | Int | 0 | At least 1; unique within the root |
| `company`, `purchase_warehouse`, `item_code`, `stock_uom` | Link | 0 | Required; fixed after insert; warehouse belongs to Company |
| `source_run`, `forecast_version` | Data | 0 | Required. Plain text, so users without MRP access do not receive a working link |
| `first_required_date`, `last_required_date` | Date | 0 | Required; first not after last |
| `required_qty` | Float | 0 | Above zero; equals the sum of requirement rows |
| `requirement_digest` | Data (64) | 0, hidden | Hash of sorted rows; prevents duplicate handover |
| `state` | Select | 0 | Draft, Pending Approval, Approved, Rejected, Superseded, Cancelled. Transitions as in [contracts](contracts/procurement-planning.md) |
| `freshness` | Select | 0 | Current, Changed. Set only by an authorized recalculation |
| `checked_at`, `checked_by` | Datetime, Link User | 0 | Required with `freshness` |
| `approved_at`, `closed_at` | Datetime | 0 | `approved_at` set once. `closed_at` set when leaving Approved. They bound Claim attribution |
| `delivery_fit` | Select | 0 | Feasible, Not feasible, Not confirmed |
| `open_qty`, `open_from` | Float, Date | 0 | Largest remaining shortage and its first date; empty when none |
| `release_fit` | Select | 0 | Releasable, Advisory only |
| `requirement_json` | Long Text | 0 | 1 to 1,000 rows. Structure below |
| `supplier` | Link | 0 | Required from Pending Approval |
| `order_qty`, `excess_qty` | Float | 0 | Order above zero; excess not negative |
| `first_order_date` | Date | 0 | Earliest order date of the selected alternative |
| `alternatives_json` | Long Text | 0 | 0 to 10 alternatives, 1 to 12 delivery lines each; exactly one selected from Pending Approval. **No price, amount or ranking by cost** |
| `history_json` | Long Text | 0 | Append only; at most 200 events: action, user, time, states. No amounts or free text |
| `currency` | Link | 1 | Company currency |
| `net_amount`, `gross_amount` | Currency | 1 | Not negative. Gross empty when tax is not determined |
| `pricing_json` | Long Text | 1 | Price evidence and amounts for each alternative key |
| `decision_json` | Long Text | 1 | Recommendation, best releasable alternative, reasons, comments, planned advance |

### `requirement_json` row

| Key | Meaning |
|---|---|
| `base_key` | Accepted obligation identity: Company, Purchase action, Item, warehouse, required date, demand |
| `required_date`, `qty` | From the outstanding purchase row; quantity as decimal text in Stock UOM |
| `release_date`, `finished_item`, `warnings` | For display |
| `past` | True when the required date was before the recalculation day |

It contains no Sales Order number, customer, forecast row or raw demand identifier.

### `alternatives_json` entry

| Group | Keys |
|---|---|
| Identity | `key`, `supplier`, `selected` |
| Deliveries | `order_date`, `receipt_date`, `qty`, `purchase_qty`, `uom`, `conversion_factor` per line |
| Evidence, except price | `kind` (lead time, minimum, packing, terms), `value`, `source_type`, `source_name`, `source_row`, `valid_to`, `fallback`, `modified` |
| Result | `eligible`, `feasible`, `releasable`, `reasons`, `shortages` (from, to, quantity), `delay_days`, `excess_qty` |
| Supplier evidence | `on_time_receipts`, `late_receipts`, or `not_available` |

Evidence is a copy of what the decision was based on. Later native changes do not alter it.

### `pricing_json` entry

`key`, price evidence (`source_type`, `source_name`, `source_row`, `valid_to`, `modified`), `unit_price`, `charges`, `net_amount`, `gross_amount`, `tax_status`, `quoted_qty`.

### `decision_json`

`recommended`, `recommended_releasable`, `selection_reason`, `excess_note`, `planned_advance` (`percent` above 0 and at most 100, `reason` required), `policy` (rule version). Planned, paid and allocated advance are never stored together: only the planned one is stored here.

### Validation and integrity

- Direct insert, save, delete, rename, import or share is refused unless the service opened a private write permission for that record, as in `LED Operational Release`.
- After Draft, only `state`, `freshness`, `checked_at`, `checked_by`, `approved_at`, `closed_at`, `history_json` and the decision comment in `decision_json` may change. Any other change needs a new revision.
- At most one open Draft or Pending revision per root.
- Indexes: (`company`, `item_code`, `purchase_warehouse`, `state`), `root_proposal`.

## LED Supplier Order Rule

Naming: `LED-SOR-.#####`. The Purchasing Officer uses the native form.

| Field | Type | Constraint |
|---|---|---|
| `company` | Link | Required. The rule applies to this Company only |
| `supplier`, `item_code`, `uom` | Link | Required; UOM must convert to Stock UOM |
| `minimum_qty` | Float | Not negative; in `uom`, per order |
| `packing_multiple` | Float | Not negative; in `uom`, per delivery line. At least one of the two values is above zero |
| `evidence_type` | Select | Supplier email, Contract, Catalogue, Quotation note, Other |
| `evidence_reference` | Small Text | Required |
| `attachment` | Attach | Optional; must be a private file attached to this rule, so its access follows the rule |
| `valid_from`, `valid_upto` | Date | From is required; upto is optional and not before from |
| `recorded_by`, `recorded_at` | Link User, Datetime | Set by the server; not editable |
| `disabled` | Check | The only editable field after insert, together with `valid_upto` |

Two enabled rules for the same Company, supplier, Item and UOM may not overlap in time. Reading and writing require access to the Company; a user restricted to another Company sees neither the rule nor its attachment. A correction is a new record. An unknown value is left at zero and shown as "not confirmed".

## Calculated views (not stored)

| View | Contents |
|---|---|
| Linkage | Per requirement row, four exclusive stages: not requested, requested, on order, received (BR-014). Per proposal: None, Partial, Full, Needs Review. Invoiced quantity is shown separately when the invoice lineage is readable |
| Payment projection | Category, checked or pending, releasable or advisory, date, date basis, amount, document, tax status |
| Advance position of a PO | Planned, cash paid, now on the PO, now on invoices, still expected (BR-015) |
| Reconciliation | Price, tax, rounding and quantity variance; other settlement; unresolved items with reason |

## Migration, compatibility and recovery

- **Migration**: additive. Two tables, one page and one workspace shortcut. No backfill and no change to existing rows.
- **Compatibility**: existing runs, Claims and native documents are only read. A site without the new tables shows the feature as unavailable.
- **Rollback** (designed, **not rehearsed**: no run is recorded): restore the previous application version. The two tables remain unused and harmless. Do not delete them while proposals are needed as decision evidence.
- **Release**: a proven Feature 003 profile becomes invalid after installation and after rollback. Release stays closed until it is proven again.
- **Backup**: a verified backup is needed before migration. No restore of business data is needed for rollback.
