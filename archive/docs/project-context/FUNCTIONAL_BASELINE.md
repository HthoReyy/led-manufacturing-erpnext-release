**2026-12-19 source update:** this November baseline is historical. Current
capabilities and boundaries are in [process map](PROCESS_INTEGRATION.md),
[architecture](SYSTEM_ARCHITECTURE.md) and [code navigation](CODE_NAVIGATION.md).
Feature 003 blocks new coarse LED Production Scenario calculations; its separate
Production Control capacity comparison still exists. Forecasting uses certified
native historical Sales Order quantities and the retained Feature 001 workflow;
Feature 004 adds advisory evidence and future date ranges, accepted 2026-12-19 for demonstration and research.
Do not use old function names below as the current code navigation.

# Functional Baseline

**Purpose:** Inventory current custom and native capabilities from source and recorded evidence.
**Reference Git commit:** `bb6a3e45de3dd16759a21b3ae6c3d1e559b010c9` (checkout HEAD at investigation; governance files are untracked drafts).
**Investigation date:** 2026-11-30 (UTC).

**Sources inspected:** `README.md`; `docs/MM_PP_PLANNING.md`; `docs/ROLE_PERMISSIONS.md`;
`custom_apps/led_planning/docs/P0-06-native-baseline.md`; app engines, adapters, services,
DocTypes, pages and tests listed in [Source Index](SOURCE_INDEX.md).
**Evidence limitations:** SOURCE-CONFIRMED means code path exists; it does not imply new execution
on `lmd.localhost`. Historical E2E results belong to their recorded isolated sites.

## 1. Native foundation and transaction chain

**Purpose/decision:** Establish masters and execute sales-to-finished-goods transactions.
**Actors/trigger:** Master Data Manager, Sales, Planner, Purchasing, Warehouse, Manager and
Shop Floor; triggered by master-data setup and a confirmed Sales Order.
**Input/output:** Company/Item/Warehouse/Operation/Workstation/Routing/BOM, then Sales Order,
Production Plan, Material Request, RFQ/Quotation/PO, Receipt, Work Order, Job Card and Stock Entry.
**Rules/states/exceptions:** Native submit and stock posting own document state; missing material
or incomplete operation blocks later steps; Sales Forecast does not automatically create a Plan.
**Entry/boundary:** `scripts/led_manufacturing_p01.py`, `p02.py`, `p03.py` supply bootstrap;
native ERPNext owns all operational transactions.
**Evidence/limit:** HISTORICAL TEST EVIDENCE in
`custom_apps/led_planning/docs/P0-06-native-baseline.md` and
`tests/native_baseline_e2e.py`; no new posting execution here.

## 2. Forecast version generation and management

**Purpose/decision:** Store a dated forecast version for later planning; choose an approved input.
**Actors/trigger:** At the historical baseline, the Demand Planner could generate, save and approve. Feature 01 changes approval to a separate action for a Manufacturing Manager or System Manager with applicable permissions. The Demand Planner previews and saves the Draft.
**Input/output:** Company, items, origin, coverage, method and synthetic history produce rows and
metadata in LED Forecast Version; status Draft, Approved or Superseded.
**Rules/states/exceptions:** `adapters/forecast_generation.py:generate_version` checks role,
Company/Item rights, input dates and synthetic source; reuse key prevents duplicate generation.
`led_planning/doctype/led_forecast_version/led_forecast_version.py:validate` checks daily rows
and freezes Approved/Superseded content. Invalid rows or dates are rejected.
**Entry/boundary:** Forecast Version form and `generate_version`; no native stock posting.
**Tests/limit:** `tests/test_operational_forecast.py`, `test_forecast.py`,
`test_reconciliation.py`. SOURCE-CONFIRMED; generation currently states Synthetic LED source,
not real ERP sales demand.

## 3. Forecast explorer and Forecast Material Planning (MM)

**Purpose/decision:** Inspect approved demand and decide which purchase recommendations to review.
**Actors/trigger:** Demand Planner reads; Production Planner or Manager previews; authorized
Planner saves; Manager reviews purchases.
**Input/output:** Approved Forecast Version, Company, items, dates and planning warehouses
produce period totals, demand rows, MRP requirements, Purchase Release Schedule and LED MRP Run.
**Rules/states/exceptions:** `page/demand_forecast_explorer/*.js` invokes
`engine/forecast_explorer.py` and `adapters/material_planning.py:preview/save`.
The adapter uses current Planning Date, consumes verified same-day Sales Order commitments, rounds
residual demand by stock UOM, reads stock/supply and request coverage, and checks snapshot digest
on save. Missing forecast coverage, unsafe reservations, permission failure or stale digest block.
Saved run is Calculated; MM releases Purchase recommendations only, while Manufacture rows remain
for BOM trace.
**Boundary/tests/limit:** Native Material Request Draft is created only after review by
`LEDMRPRun.create_material_purchase_requests`; ERPNext owns submission and buying.
`tests/test_material_planning.py`, `test_mrp_access.py`, `test_material_schedule.py`,
`test_purchase_lineage.py`. SOURCE-CONFIRMED; `docs/MM_PP_PLANNING.md` says separate runs do
not reserve stock across runs, so recalculate for parallel plans.

## 4. MTS Inventory Planning and time-phased replenishment

**Purpose/decision:** Decide finished-goods replenishment quantity and transfer eligible need
to MRP.
**Actors/trigger:** Production Planner previews and transfers from the MTS Desk page.
**Input/output:** Approved forecast, Company, FG and warehouses, current stock, receipts,
commitments, safety stock and lead time produce inventory decisions, replenishment schedule,
material readiness and an LED MRP Run.
**Rules/states/exceptions:** `adapters/mts.py:snapshot/preview/create_mrp` reconciles known
sales commitments and obligations, validates scope, calculates via `engine/mts.py` and
`engine/mts_time_phased.py`, and binds transfer to a snapshot digest. Unsafe unowned
reservations, ambiguous claims, stale preview or source rights block/review the action.
MTS preview is non-posting; run becomes Calculated on transfer.
**Boundary/tests/limit:** `page/mts_inventory_planning/*.js`; downstream draft handling is
through LED MRP Run, then native ERPNext. `tests/test_mts.py`,
`test_mts_time_phased.py`, `test_mts_guards.py`, `test_mts_simulation.py`.
`docs/MM_PP_PLANNING.md` says this screen's capacity is “Not assessed.”

## 5. General MRP snapshot and linked-plan lineage

**Purpose/decision:** Calculate pegged requirements and inspect native Production Plan lineage.
**Actors/trigger:** Authorized planner calls LED MRP Run calculation or Plan inspection.
**Input/output:** Explicit demands or approved forecast, selected warehouses, BOM, Item policy,
stock and supply snapshot produce requirements, shortages, Purchase/Manufacture recommendations
and source links. Modes include ERPNext, Snapshot and Linked Plan; run states Draft/Calculated.
**Rules/states/exceptions:** `engine/explosion.py:run` validates BOM cycles and uniquely
allocates item stock within its snapshot; `engine/timed.py:plan` dates supply and release.
`adapters/erpnext.py:snapshot` checks Company/Warehouse/Item/BOM/supply context;
`adapters/lineage.py:capture_plan/inspect_plan` maps native Plan lines. Invalid BOM,
missing policy, unsafe supply or inaccessible sources are reported/rejected.
**Boundary/tests/limit:** `api.py:calculate_mrp_run`, `LEDMRPRun.execute_planning`;
`tests/test_explosion.py`, `test_timed.py`, `test_erpnext_adapter.py`,
`test_linked.py`. Recommendations are planning evidence, not submitted transactions.

## 6. Recommendation review, claims, allocation and native draft

**Purpose/decision:** Approve/reject a recommendation and issue/reuse its native draft without
duplicate operational coverage.
**Actors/trigger:** Production Manager reviews; authorized Planner requests draft creation.
**Input/output:** Calculated LED MRP Run and selected recommendation produce review history,
Replenishment Claim/MTS Allocation as applicable, and Material Request Draft.
**Rules/states/exceptions:** `LEDMRPRun.review_recommendation` and
`review_material_purchases` record Pending/Approved/Rejected decisions. Draft methods require
Approved and recheck source/target permissions, company, warehouse, UOM, claim ownership and
current coverage. `services/replenishment.py`, `material_generation.py`, `mts_delta.py`
and `mts_allocation.py` handle idempotent claims and allocation lifecycle; cancellation hook
releases allocation. Invalid, stale, ambiguous or already-covered obligations require review.
**Boundary/tests/limit:** `led_mrp_run.py:create_recommendation_draft/
create_material_purchase_requests`; `tests/test_execution_permissions.py`,
`test_mts06_allocation_trace.py`, `test_mts09_lineage.py`,
`tests/integrated_workflow_e2e.py`. Native Material Request remains Draft; ERPNext handles
submit and execution. P0-06 reports integrated E2E only through this handoff on separate data.

## 7. Production Control and one-workstation comparison

**Purpose/decision:** Inspect Work Order progress, material state and capacity; compare a
read-only priority or lot-split option.
**Actors/trigger:** Planner/Manager loads Production Control and selects WOs for comparison.
**Input/output:** Company/date/status, Work Orders, Job Cards, stock movements, workstation and
hypothetical priority/split yield status rows, capacity-by-day and comparison output.
**Rules/states/exceptions:** `adapters/execution.py:production_control/capacity_by_day/
compare_capacity` validates read permissions and scope. Compare accepts only Draft/Not Started
WOs without completed quantity, exactly one quantity-scaled operation at selected workstation,
and configured capacity 1; missing calendars, ambiguous jobs or material movement require review.
`engine/execution.py:summarize` reconciles movements; `engine/capacity_schedule.py` models
readiness and schedule. It does not write priority or split into native WOs.
**Boundary/tests/limit:** `page/production_control/*.js`; `tests/test_execution.py`,
`test_execution_permissions.py`, `test_capacity_schedule.py`,
`test_compare_capacity.py`. SOURCE-CONFIRMED; hypothetical comparison is not execution.

## 8. Non-posting production scenario

**Purpose/decision:** Compare a saved production-control baseline with a hypothetical change.
**Actors/trigger:** Authorized Planner/Manager saves a Draft LED Production Scenario and
invokes `calculate`.
**Input/output:** Company, dates, optional baseline MRP Run and scenario input JSON produce
baseline/result JSON and affected-WO metrics; status Draft to Calculated.
**Rules/states/exceptions:** `led_planning/doctype/led_production_scenario/
led_production_scenario.py:calculate` requires write access and a saved Draft, reads Production
Control, optionally validates a Calculated same-company MRP Run, and calls
`engine/scenario.py:simulate`. Invalid JSON, wrong scope or state is rejected. Capacity factor
is coarse; priority changes rank but do not reschedule ERPNext; unavailable ready date/capacity
utilization remains null.
**Boundary/tests/limit:** `tests/test_manufacturing_simulator.py`,
`test_execution.py`. No stock, Work Order, reservation or purchase document is changed.

## 9. Forecast and manufacturing research comparison

**Purpose/decision:** Examine how forecast inputs change MTS/MRP/production metrics in controlled
synthetic studies.
**Actors/trigger:** Research tools are invoked explicitly; no scheduled hook was found for
forecast generation.
**Input/output:** Synthetic demand, frozen master/config, methods and seeds yield forecast
paths, MRP/schedule metrics and EXP artifacts. `engine/forecasting.py`,
`reconciliation.py`, `rolling.py`, `manufacturing_simulator.py`, `tools/exp01_integrated.py`,
`exp02_confirmation.py`, `exp03_stock_flow.py` are the key source paths.
**Rules/states/exceptions:** Time-origin cutoffs and equal-condition comparisons are recorded in
manifests. Forecast accuracy and operational metrics are distinct; simulations are non-posting.
**Boundary/tests/limit:** `tests/test_exp01_integrated.py`,
`test_exp02_confirmation.py`, `test_exp03_stock_flow.py`,
`test_ppc_numerical_validation.py`. HISTORICAL TEST EVIDENCE exists in manifests/reports;
these experiments were not rerun and do not prove factory effectiveness.
