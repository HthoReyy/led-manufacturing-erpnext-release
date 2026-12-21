**2026-12-19 source update:** the five-DocType November inventory below is
historical. The current app defines nine DocTypes, including restricted Dataset,
Day Evidence, Evaluation and service-owned Operational Release. See
[architecture](SYSTEM_ARCHITECTURE.md) for the current data/permission model and
[code navigation](CODE_NAVIGATION.md) for hooks/services. Company-scoped release,
source fencing, exact Stock UOM/native child proof and permission-scoped encrypted
decision disclosure supplement the older role matrix. No effective-user permission
or database audit was run for this handover. A Manufacturing Manager role alone
may lack certified source Read; role names are not a complete authority proof.

# Data and Permissions

**Purpose:** Identify document ownership, relationships, and observed authorization boundaries.
**Reference Git commit:** `bb6a3e45de3dd16759a21b3ae6c3d1e559b010c9` (checkout HEAD at investigation; untracked governance files are newer).
**Investigation date:** 2026-11-30 (UTC).

**Sources inspected:** `docs/ROLE_PERMISSIONS.md`; `docs/MM_PP_PLANNING.md`;
`custom_apps/led_planning/led_planning/hooks.py`; custom DocType JSON/controllers;
`services/mrp_access.py`; `services/mts_access.py`; `adapters/erpnext.py`;
`scripts/led_manufacturing_p01.py`.
**Evidence limitations:** Role matrices describe intended bootstrap state. The current site's
effective per-user rights, User Permissions, DocShares and workflows were not re-audited here.

## Document ownership

| Owner | Entities and relationships |
|---|---|
| ERPNext native | Company, Item, UOM, Warehouse, BOM, Workstation, Operation and Routing are master data. Sales Order, Sales Forecast, Production Plan, Material Request, RFQ, Supplier Quotation, Purchase Order, Purchase Receipt, Work Order, Job Card and Stock Entry are operational documents. Native submit/cancel and ledger posting remain ERPNext responsibilities. |
| `led_planning` | LED Forecast Version stores dated rows, origin, method, variant and Draft/Approved/Superseded state (`led_forecast_version.py:validate`). LED MRP Run stores mode, Draft/Calculated state, snapshot, result, review and invalidation data (`led_mrp_run.py`). LED Replenishment Claim links recommendation obligation to native draft; LED MTS Allocation associates demand with supply and Active/Released state. LED Production Scenario stores baseline, inputs and non-posting comparison. |

No custom child-table DocType is present among the five app DocType JSON definitions inspected;
relationships such as recommendation rows and reviews are persisted in JSON fields, while native
BOM, Material Request, Work Order and Job Card use ERPNext child rows. This inventory does not
assert that the current site has no custom fields or metadata added outside the app.

**SOURCE-CONFIRMED BEHAVIOR:** `led_mrp_run.py` links forecast/run/recommendation/review
to Material Request Draft and claim. `services/replenishment.py:claim_existing_or_create`
uses an obligation identity and locking; `services/mts_allocation.py:assign` records demand
allocation; `hooks.py` releases allocation on native Material Request cancellation.
`adapters/erpnext.py:snapshot` reads native Company/Warehouse/Item/BOM/stock/supply and requires
source read access for constrained planning. P01/P02/P03 scripts define foundation/RBAC, stock and
business masters, and workstation/operation/routing/BOM respectively; their presence does not
mean they were run on the current site in this investigation.

## Roles and separation of duties

`docs/ROLE_PERMISSIONS.md`, sections 2–6, lists ten LED roles. Sales Officer owns customer and
Sales Order; Demand Planner owns forecast; Production Planner calculates and transfers plans and
may create approved Material Request Drafts; Production Manager reviews recommendations and
manages Work Order/Job Card; Purchasing Officer handles RFQ, quotation and PO; Warehouse Officer
handles receipt and Stock Entry; Shop Floor Operator records draft Job Card progress; Master Data
Manager edits masters; Auditor reads; LED System Administrator is a named project role without
separate API privilege in the documented matrix.

**SOURCE-CONFIRMED BEHAVIOR:** DocType/Page permissions alone are insufficient. `hooks.py`
registers `mrp_access.has_permission/query_conditions`. `mts_access.py` validates role,
Company, Warehouse, forecast and source read scope; `led_mrp_run.py` checks source/target
permissions before review or draft creation. `adapters/execution.py:compare_capacity` checks
roles and read permissions on Company, Workstation, Work Order, BOM, Job Card and Warehouse.
`docs/ROLE_PERMISSIONS.md` notes roles accumulate and User Permission can narrow records.

**HISTORICAL TEST EVIDENCE:** P0-06 reports Planner could not create/submit Work Order;
Purchasing Officer could not create Purchase Receipt; Shop Floor could write draft Job Card but
could not submit without Work Order write; Production Manager submitted it; business roles lacked
Cancel. Those are results on a separate isolated site, not newly checked current-site behavior.
