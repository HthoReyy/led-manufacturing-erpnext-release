# Implementation Plan: Intelligent Procurement & Cash Flow Planning

**Branch**: `005-procurement-cash-flow-planning` | **Date**: 2026-12-19 | **Spec**: [spec.md](spec.md)
**Design approval**: Approved 2026-12-19 with conditions ([technical-approval.md](technical-approval.md))

## Summary

Users turn the saved net requirements of one Forecast Material Planning run into an approved purchasing decision, then see expected payments by week. The design adds two calculation modules, three adapters, one service, two DocTypes and one page to `led_planning`. It reads native documents and writes only its own two DocTypes. Feature 003 release, MRP calculation and ERPNext remain unchanged.

## Technical Context

**Language/Version**: Python 3 and JavaScript on Frappe 16.56.0, ERPNext 16.54.0, `led_planning` 0.1.0
**Primary Dependencies**: Existing app and framework only; no new package
**Storage**: `LED Procurement Proposal` and `LED Supplier Order Rule` ([data-model.md](data-model.md))
**Testing**: Site-free Python and Node tests; isolated site for permissions, concurrency, release and accounting ([quickstart.md](quickstart.md))
**Target Platform**: Existing Bench; a new disposable site for verification
**Constraints**: Decimal quantities and money; dates as calendar days; native documents authoritative; no posting
**Existing-code reuse**: See "Reuse" below
**Transactions and recovery**: One transaction per action; approval uses a named lock and row locks; additive migration; rollback leaves two unused tables
**RBAC**: [contracts/permissions.md](contracts/permissions.md)
**Research impact**: None. EXP-01/02/03, certified demand and frozen inputs are not touched
**Scale/Scope**: One run, Company, Purchase Warehouse and currency; one Item per proposal; limits per request in the [contract](contracts/procurement-planning.md)
**Value and feasibility**: SC-001 to SC-007. Final proof of Priority 2 depends on an authorized isolated site

## Constitution Check

Checked before and after design. Result: no violation; three open risks.

| Principle | Evidence and design decision | Status |
|---|---|---|
| I. Business value and scope | Approved P1 and P2 only. Release, accounting, optimization and automated ordering excluded. Native path stays independent | Pass |
| II. Native authority | Native documents are read only. No ledger access for writing, no Custom Field, no core change | Pass |
| III. Planning safety | Requirements are reused, not recalculated differently. Freshness, locks and retries defined. Lineage only by verified references | Pass; **risk**: rounding on a new planning day (V10) |
| IV. Human approval | Planner, officer and manager are separate. Grants listed for approval; none made. Four narrow internal reads disclosed | Pass; approved with conditions, isolated site only |
| V. Evidence | Each rule has a test task. Source-only facts listed as V1 to V11 | Pass; **risk**: release profile never exercised for real (V4) at design time; exercised later, see research.md |

**Business approval evidence**: [business-approval.md](business-approval.md)
**Design approval evidence**: [technical-approval.md](technical-approval.md)

## Architecture

```mermaid
flowchart LR
    subgraph UI["Desk"]
        MM["Material planning page<br/>(one new button)"]
        PG["Procurement & Payment Planning<br/>3 views"]
    end
    subgraph F5["Feature 005"]
        AD["adapters/procurement_planning.py<br/>endpoints"]
        SV["services/procurement_proposal.py<br/>rights, lifecycle, locks, linkage"]
        SR["adapters/procurement_sources.py<br/>native reads"]
        E1["engine/procurement.py"]
        E2["engine/payment_projection.py"]
        DB[("Proposal<br/>Order Rule")]
    end
    subgraph OLD["Accepted, unchanged"]
        MP["material_planning"]
        LN["purchase_lineage"]
        RL["Feature 003 release"]
    end
    NT[("ERPNext native documents")]
    MM --> PG --> AD --> SV
    SV --> E1 & E2 & SR
    SV --> DB
    SV -- "same-day recalculation" --> MP
    SV -- "verified links" --> LN
    SR -- "read only" --> NT
    LN -- "read only" --> NT
    RL -- "separate human actions" --> NT
```

### Approval sequence

```mermaid
sequenceDiagram
    actor PP as Planner
    actor PO as Purchasing Officer
    actor PM as Production Manager
    participant S as Proposal service
    participant M as Accepted planning
    PP->>S: Hand over requirement
    S->>M: Recalculate with planner rights
    S-->>PP: Draft
    PO->>S: Alternatives, selection, submit
    S->>S: Same-day requirement and sources valid?
    S-->>PO: Pending Approval
    PM->>S: Approve
    S->>S: Not involved; lock Company, warehouse, Item
    S->>M: Recalculate with manager rights, native users keep working
    S->>S: Hold all source rows, native saves wait for seconds
    S->>M: Recalculate from the latest committed data
    alt Changed, overlapping, invalid or sources busy
        S-->>PM: Refused, nothing saved
    else Unchanged
        S-->>PM: Approved, nothing ordered
    end
    S->>S: Commit or rollback releases all rows
    Note over PM,M: Release, MR and PO are separate later actions
```

### Integration boundary

```mermaid
flowchart LR
    R["MRP run"] --> P["Proposal"] --> A["Approved decision"]
    A -. "no automatic step" .-> F["Feature 003<br/>review and release"]
    F --> C["Claim + MR"] --> O["PO"] --> I["Receipt / Invoice"] --> Y["Payment"]
    C & O & I & Y -. "read only: quantity and amounts" .-> V["Linkage and<br/>Payment Projection"]
    A --> V
```

## Reuse

| Need | Existing code | Use |
|---|---|---|
| Net requirement and freshness | `APP/adapters/material_planning.py:snapshot`, `calculate`, `saved_rows`; `APP/services/material_generation.py:check_material_selection` as pattern | Called unchanged |
| Committed read during approval | `APP/services/material_procurement.py:current_purchase_read` | Called unchanged |
| Row identity | `APP/services/replenishment.py:base_identity` | Called unchanged |
| Lineage | `APP/adapters/purchase_lineage.py:reconcile_purchase_request` | Called with its existing callback |
| Service-only writes | `APP/services/release_control.py:write_intent`, `validate_control` | Pattern repeated; not shared, so release authority stays separate |
| Payment terms | `ERP/controllers/accounts_controller.py:get_payment_term_details` | Called unchanged |
| Page helpers | `APP/public/js/led_planning_ui.js` | Used unchanged |

## Project Structure

### Documentation

```text
specs/005-procurement-cash-flow-planning/
├── spec.md, scenarios.md, acceptance.md, native-integration.md
├── plan.md, research.md, data-model.md, quickstart.md
├── contracts/procurement-planning.md, contracts/permissions.md
├── checklists/design-review.md
├── tasks.md, traceability.md
└── technical-review.md
```

### Source Code

`APP` = `custom_apps/led_planning/led_planning`.

| Path | Change |
|---|---|
| `APP/engine/procurement.py` | New: consolidation, quantity, daily feasibility, ranking, release fit |
| `APP/engine/payment_projection.py` | New: categories, variances, dates, weeks, totals |
| `APP/adapters/procurement_sources.py` | New: supplier evidence and financial reads |
| `APP/adapters/procurement_planning.py` | New: endpoints |
| `APP/services/procurement_proposal.py` | New: rights, lifecycle, freshness, locks, linkage |
| `APP/services/decision_guard.py` | New: holds the planning sources while one approval is checked and saved |
| `APP/led_planning/doctype/led_procurement_proposal/` | New DocType |
| `APP/led_planning/doctype/led_supplier_order_rule/` | New DocType |
| `APP/led_planning/page/procurement_payment_planning/` | New page |
| `APP/led_planning/page/demand_forecast_explorer/demand_forecast_explorer.js` | One button for a saved run |
| `APP/led_planning/workspace/led_planning/led_planning.json` | One shortcut |
| `APP/hooks.py` | Permission hooks for two DocTypes |
| `APP/tools/rbac.py` | Separate group for approved Feature 005 rows |
| `APP/tests/` | Five new test files and one isolated-site suite |
| `docs/MM_PP_PLANNING.md`, `docs/ROLE_PERMISSIONS.md`, INTEGRATED BPMN 02 and 03 | Updated after design approval; BPMN needs separate owner approval |

**Structure Decision**: Existing layers are used. No new layer, background job, cache, scheduler event or native document hook is added.

## Page design

| View | Shows | Main action |
|---|---|---|
| Purchase Requirements | Item, net need, first required date, stock, confirmed receipts, warnings, current proposal. Source rows on request | Planner: "Hand over to Purchasing" |
| Supplier Comparison | Requirement summary; alternatives side by side; five status answers; explanation in one or two sentences. Evidence, shortage periods and history on request | Officer: "Submit for approval". Manager: "Approve" or "Reject" |
| Payment Projection | Seven separate lines, four future-cash totals, weekly table, categories, "Date not determined", "Needs review". Documents on request | Open the proposal or native document |

- The page opens from the Workspace, or from a saved run with the run in the address. This avoids loading a long run list.
- After approval the page states: "Decision recorded. Nothing has been ordered."
- If release is unavailable, the page says so and offers no ordering action.
- Lists are paged. Tables have text labels in addition to color. Amounts show currency and tax status.
- The [UI/UX Definition of Done](../../docs/project-context/UI_UX_REVIEW.md) applies.

## Performance

- Native rows are read in sets. The number of database queries must not grow with the number of orders, invoices or payments. A site test counts queries at two data sizes.
- Open documents are read in full within the stated limits. Paid amounts are limited to the selected period and to documents in view.
- The existing indexes on PO, invoice and payment references are sufficient by design. No native index is added. Payment Entry has no index on posting date, so the read starts from references.
- Freshness recalculation costs about as much as one material planning run. It runs only on hand-over, refresh and approval.
- Lineage is checked per Material Request. Cost grows with the number of linked requests and is measured.
- Results are measured at three data sizes. No performance promise is made before measurement.

## Migration, compatibility and recovery

See [data-model.md](data-model.md). Three points matter to the owner:

1. Migration adds two empty tables and changes no existing row.
2. **Feature 003 release must be qualified again** after installation, because its profile fixes the application files and schema. Until then release stays closed.
3. Rollback restores the previous code. Proposals stay in the database as unused evidence.

## Verification and Evidence Plan

Full mapping: [traceability.md](traceability.md).

| Area | Tasks | Evidence | Environment |
|---|---|---|---|
| Quantity, feasibility, ranking | T009, T013 | Exact scenario figures, boundaries | Site-free |
| Lifecycle, retry, separation of duties | T008, T018 | Positive and negative cases | Site-free, then T029 |
| Linkage | T021 | Full, partial, broken chains | Site-free, then T031 |
| Payment projection | T023 | S7 to S14, four totals | Site-free, then T032 |
| Real release path | T030 | Profile qualified and used | Authorized isolated site only |
| Existing behavior | T034 | Feature 001–004 regression | Site-free and isolated site |

## Complexity Tracking

| Departure | Reason | Simpler option considered |
|---|---|---|
| Two new DocTypes | Decisions need their own history; supplier minimum has no native field | Storing in the MRP run: the officer may not read it, and runs are immutable |
| JSON content inside a proposal | Evidence copy of one decision, never queried by row | Child tables: more schema without a query that needs it |
| Named lock plus recalculation at approval | Two managers may approve competing proposals at once | Timestamp check: does not protect two different records |
| Second recalculation while the source rows are held | Native users do not take the named lock, so a change could be saved during the long calculation (AC-52) | Named lock or second unprotected read: both leave a gap; holding rows during the whole calculation: blocks all users for minutes |
| Four narrow internal reads | Avoid giving wide native access to managers and accountants | Granting Read on quotations, Claims and MRs |
