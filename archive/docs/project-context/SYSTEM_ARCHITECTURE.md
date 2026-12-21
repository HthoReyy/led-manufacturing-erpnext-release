# System architecture — Feature 004 working tree

Source-confirmed on 2026-12-19. [Current state](CURRENT_STATE.md) distinguishes
the accepted Feature 004 checkpoint (not deployed) from released versions. No runtime
workflow or database state was reverified by this documentation task.

## Placement, layers and dependencies

The repository is a source overlay, not a complete Bench distribution.
`custom_apps/led_planning` is the sole custom app, requiring ERPNext through
`led_planning/hooks.py:required_apps`. Frappe supplies Desk, RPC, DocTypes,
permissions and database/request transactions. ERPNext supplies native masters,
operational controllers, stock and accounting. The existing Bench Python environment
provides runtime dependencies; preserve its actual versions, not just app 0.1.0.
Main and Feature 004 app mappings are different; see the [runbook](DEVELOPMENT_RUNBOOK.md).

```mermaid
flowchart TB
    U[Planner / manager in Frappe Desk] --> UI[Workspace, Pages, DocType forms]
    UI --> RPC[Whitelisted adapters, api.py, document methods]
    RPC --> S[Services: authorization, provenance, coverage, release]
    RPC --> E[Pure planning and forecasting engines]
    S --> E
    RPC --> N[Permission-scoped native reads]
    S --> N
    N --> DB[(MariaDB: ERPNext sources and custom DocTypes)]
    S --> C[Native Material Request controller: controlled Draft only]
    C --> DB
    H[Authorized humans: native ERPNext workflow] --> O[Submit / purchase / receive / manufacture]
    O --> L[Native stock and accounting posting]
    L --> DB
```

Source root `P = custom_apps/led_planning/led_planning`:

| Layer | Responsibility and actual examples |
|---|---|
| `P/engine/` | Explicit-input numerical work: `timed.py:plan`, `explosion.py:run`, `mts_time_phased.py:calculate`, `operational_forecast.py:generate_projection`, `forecast_recommendation.py:derive_recommendation`. No Frappe writes or source permission decisions. |
| `P/adapters/` | Whitelisted endpoints and native snapshot readers: `forecast_evaluation.py`, `forecast_generation.py`, `material_planning.py`, `mts.py`, `erpnext.py`, `execution.py`. This is the observed structure; some adapters orchestrate planning directly rather than calling a new service. |
| `P/services/` | Source rights, restricted write intents, forecast lifecycle, coverage/allocation, release coordinator and fencing. Examples: `feature01_access.py`, `forecast_version.py`, `replenishment.py`, `release_control.py`, `release_sources.py`. |
| `P/led_planning/` | DocType persistence/controllers; six Desk Page directories; Workspace/sidebar. Forms call adapters, `api.py` or whitelisted document methods. |
| `P/tests/`, `tools/`, `research_data/` | Unit/service/isolated drivers, measurements and frozen research. Current code and historical source snapshots serve different purposes. |

`P/api.py` is a small entry point for run calculation/invalidation and release
status/activation; it is not a gateway through which every adapter call passes.
The actual endpoint and service chains are in [Code navigation](CODE_NAVIGATION.md).

## Persistence and flows

Nine custom DocTypes are defined under `P/led_planning/doctype/`:

| Entity | Data and authority |
|---|---|
| LED Historical Demand Dataset | Restricted registry, approved cutoff and certification prefix; no future staged demand exposed by a registry alone. |
| LED Historical Day Evidence | Per-day certification against actual native Closed Sales Orders and Stock UOM quantities; certified zero differs from missing evidence. |
| LED Forecast Evaluation | Immutable retained comparison, metrics/detail and provenance; recommendation is derived from evidence without rewriting it. |
| LED Forecast Version | Signed daily forecast, provenance and review history; Draft → explicit authorized approval, with legacy Approved/Superseded handling retained. Feature 004 stores decision envelope in existing `provenance_json`. |
| LED MRP Run | Immutable calculated input/snapshot/result, review and invalidation state; JSON fields hold recommendation/review rows. Calculated does not mean authorized for new operational creation. |
| LED Operational Release | Service-owned authority domain, one active run/revision per Company, current decision binding and issued manifest. |
| LED Replenishment Claim | Exact obligation/native Draft and child association; planning coverage, not physical stock reservation or receipt. |
| LED MTS Allocation | Demand/supply association, revision/quantity conservation and Active/Released lifecycle; native cancellation hook releases affected allocations. |
| LED Production Scenario | Historical non-posting scenario records; new coarse Scenario calculation is blocked. Production Control's separate capacity comparison remains available. |

No custom child DocType is defined in this nine-entity source inventory. Native
BOM/MR/WO/Job Card child tables remain native. Feature 004 adds no schema/DocType.

```mermaid
sequenceDiagram
    actor P as Demand Planner
    participant UI as Existing Desk pages
    participant A as Forecast adapters/services
    participant H as Certified native history reader
    participant E as Pure forecast/evaluation/recommendation engines
    participant DB as Custom persisted records
    actor M as Authorized Manager
    P->>UI: Evaluate historical methods
    UI->>A: forecast_evaluation.run
    A->>H: Recheck Company, Item, dataset/source Read
    H-->>A: Certified observed prefix
    A->>E: Evaluate comparable periods; derive per-Item advice
    A->>DB: Retain immutable Evaluation
    P->>UI: Choose one method, dates, manual/recommended mode
    UI->>A: forecast_generation.preview
    A->>H: Verify actual history and exact evidence compatibility
    A->>E: Generate origin-aligned daily rows
    A-->>UI: Signed actor/site/expiry-bound preview
    P->>A: Save preview intent
    A->>DB: Lock dataset; check intent and existing Version
    A->>H: Revalidate sources and selected Evaluation Read
    A->>DB: Insert one sealed Draft or return exact authorized retry
    M->>A: Explicit approve with expected modification
    A->>DB: Lock, recheck source/rights; approve Draft
```

Forecast Evaluation's advice ranks each Item separately on identical complete
common periods: WAPE when actual demand is positive, otherwise MAE; RMSE,
absolute Bias and stable method identifier break eight-decimal half-even ties.
At least two methods and two common periods are required. It never auto-approves
or chooses a universal winner. A Version uses one explicitly chosen method.

Future generation requires From/To after the site business date, inclusive request
duration and at most 366 full days after the certified origin. Stored daily rows
include bridge days from origin+1; displayed request totals exclude the bridge.
Existing 28-day reconciliation alignment and MM/MTS horizon contracts remain.
MM consumes same-day confirmed demand against forecast and reads current stock,
firm supply and request coverage. MTS calculates finished-goods protection/reorder
needs and transfers supported demand to a persisted MRP run. Both use the native
snapshot and timed multi-level MRP; neither submits native transactions.

### Procurement proposals and payment projection (Feature 005, accepted for demonstration and research)

```mermaid
flowchart LR
    R[LED MRP Run] -->|planner hands over| S[procurement_proposal service]
    Q[Item Price, quotation,<br/>order rule] -->|officer rights| S
    S --> P[(LED Procurement Proposal)]
    P -->|approved decision| H[People use the existing<br/>Feature 003 release]
    H --> N[Native MR, PO, receipt,<br/>invoice, payment]
    N -->|read only| L[Linkage and stages]
    P --> L
    P --> M[payment_projection engine]
    N -->|read only, by category right| M
```

- `engine/procurement.py` and `engine/payment_projection.py` are pure and use Decimal.
- A proposal is written only inside `services/procurement_proposal.py`. Direct insert, edit, share, import and delete are refused.
- Approval takes one lock per Company, warehouse and Item and calculates without source locks. `services/decision_guard.py` then holds the rows of the Feature 003 source tables for seconds, and the service recalculates from committed data, decides and saves. Commit or rollback releases everything. It reuses the Feature 003 table list, limits and read-only reader, changes no Feature 003 file, reads no release profile and cannot release anything.
- Each unit of a requirement is in one stage: not requested, requested, on order or received.
- The projection is calculated on request from set-based reads and is not stored. It never starts an MRP calculation. Above its limits it asks for a narrower scope.
- Installing or changing this code changes the application digest, so any Feature 003 release profile must be qualified again.

### Production readiness, replanning and problems (Features 006 to 008, accepted for demonstration and research)

1. `production_sources.snapshot(company)` reads all open Work Orders of a Company with their native movements, stock,
   reservations, receipts and the one Approved replan. `production_readiness.evaluate` gives each stock unit to one order:
   native reservation first, then running orders, approved priority, planned end, name. The result is an analysis. It reserves nothing.
2. Filters and rights narrow what is shown after the calculation, so a hidden order still keeps its material.
3. `production_replan` compares the current order of work with a proposal for orders that have not started at one workstation.
   An approval holds the native sources with `decision_guard.protect`, compares their fingerprints and commits. One plan per
   Company is effective. It changes no native document: the Manager edits the Work Order dates, and `follow_up` only reads them.
4. `production_exceptions` derives seven kinds of problems from the same snapshot. A record holds the person, notes and history.
   Only `check_now` closes a record, and only after every source was read.

### Integrated journey 001 to 008 (built 2026-12-20, awaiting owner acceptance)

1. The chain is joined at the Sales Order. The demand rows of a saved material plan name the Sales Order row, and the native Work Order
   names the same Sales Order. `adapters/planning_origin.py` follows these stored identities backwards and only reads.
   There is no direct link from a forecast to a Work Order, and stock is pooled.
2. `services/planning_reads.py` reuses a positive read answer inside one calculation, one read-only view or one access decision, for one user and
   one connection. A refusal is never kept. It is inert inside the Feature 003 release boundary, which keeps its own reuse.
3. `public/js/production_plan.js` lets a user who may create Work Orders but not write the Production Plan run ERPNext's own
   `make_work_order` on the stored plan. No right was added.

### Production cost explanation (Feature 009, accepted for demonstration and research)

1. `adapters/cost_sources.py` reads the native Work Order, Stock Entries, Stock Ledger, Job Cards, BOM and buying prices of one order.
   `engine/cost_standard.py` and `engine/production_cost.py` calculate with Decimal. `adapters/production_cost.py` answers with GET only.
2. `LED Standard Cost Baseline` is the only stored record: one person prepares it, another approves it, then it cannot be edited.
3. The recorded value is the value in the Stock Ledger. The page explains it and never changes it. Missing sources are named, not shown as zero.

### One journey 001 to 009 (2026-12-21, isolated site, awaiting owner acceptance)

```mermaid
flowchart LR
    F[Forecast Version] --> M[LED MRP Run]
    SO[Sales Order] --> M
    M --> P[Purchase proposal 005] -. decision only .-> R[Release 003]
    M --> R --> MR[Material Request] --> PO[Purchase Order] --> PR[Purchase Receipt] --> ST[(Shared stock)]
    SO --> PP[Production Plan] --> WO[Work Order] --> JC[Job Card, Stock Entry] --> SL[(Stock Ledger)]
    ST --> JC
    WO --> X[006 readiness, 007 replan, 008 problems]
    JC --> C[009 cost explanation]
    SL --> C
```

Stored links are solid. The purchase side and the production side meet at the **Sales Order** and at **shared stock**. No stored field names a
forecast, a plan or a receipt on a Work Order. Evidence: [integration 001 to 009](../../specs/integration-001-009/evidence.md).

## Permission and transaction boundaries

`hooks.py` registers source-aware list/form hooks for dataset/evidence/evaluation/
Version, MRP Run and Operational Release, plus protected lifecycle and sharing
checks. `feature01_access.py` checks roles and actual source scope; its private
service intents authorize exact writes, not arbitrary client fields. `mrp_access.py`
and `mts_access.py` enforce Company/Warehouse/native-source scope. Role grants
accumulate; a Manager role alone does not imply certified history Read. Feature
004 decision disclosure separately checks Evaluation Read; consuming a valid
Version checks the Version and source rights independently of Evaluation Read.

Forecast Save locks the dataset before the Version, rechecks signed intent,
current history, selection and first-save business date, then inserts a Draft.
An exact successful retry validates the saved semantic decision and current
rights. Approval is a separate locked manager operation. These writes participate
in Frappe's request transaction; preview is not a persisted authorization grant.

For operational creation, `release_control.issue` first permits only fully verified,
readable existing Draft reuse; new creation requires the matching profile, active
Company revision and current reviewed obligation. `release_sources.boundary`
requires a clean writer, Company/obligation locks, complete indexed ranges over
76 regular tables plus Singles, fresh authorization and one fresh reader. Draft,
Claim, review and issued manifest are staged atomically; any failure rolls back.
Locks survive until the outer commit/rollback. A 15-second acquisition budget is
not a lock-hold/request deadline. See [known debt](KNOWN_LIMITATIONS.md).

Native Draft quantity validation uses Stock UOM, conversion factor 1, exact child
binding and representable native precision. Supported batches contain 1–50
selections. Revision succession requires terminal reconciled prior obligations;
submitted-source delta/carry-forward paths are explicitly restricted. Generic
ERPNext/Snapshot/Linked Plan modes do not gain a bypass creation route.

ERPNext alone owns submit/cancel, PO/receipt/Work Order/Job Card/Stock Entry and
Bin/SLE/GL posting. The research simulator and Production Control comparison
are decision support, not a native scheduler, production release or factory proof.
