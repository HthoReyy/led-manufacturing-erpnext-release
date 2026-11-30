# Process Integration

**Purpose:** Distinguish approved process models, source-confirmed handoffs, and historical tests.
**Reference Git commit:** `bb6a3e45de3dd16759a21b3ae6c3d1e559b010c9` (checkout HEAD at investigation; untracked governance files are newer).
**Investigation date:** 2026-11-30 (UTC).

**Sources inspected:** all six tracked files under `NATIVE/` and `INTEGRATED/`;
`custom_apps/led_planning/docs/P0-06-native-baseline.md`; `docs/MM_PP_PLANNING.md`;
`adapters/material_planning.py`; `adapters/mts.py`; `led_planning/doctype/led_mrp_run/led_mrp_run.py`.
**Evidence limitations:** BPMN describes a process; it is not execution evidence. P0-06 records
historical tests on `led-e2e-test.localhost`, not a new run on `lmd.localhost`.

## Native path

**DOCUMENTED BEHAVIOR:** `NATIVE/01_NATIVE_OVERVIEW.bpmn` and
`NATIVE/02_NATIVE_SALES_ORDER_TO_FINISHED_GOODS.bpmn` model Item/BOM setup, confirmed Sales
Order, submitted Production Plan and Material Request, optional RFQ and Supplier Quotation,
Purchase Order, Purchase Receipt, Work Order, Stores-to-WIP Stock Entry, draft then submitted Job
Card, and Manufacture Stock Entry. `NATIVE/03_NATIVE_SALES_FORECAST_LIMIT.bpmn` models native
Sales Forecast submission without automatic Production Plan; the tested role cannot create MPS.

**HISTORICAL TEST EVIDENCE:** `custom_apps/led_planning/docs/P0-06-native-baseline.md`,
“Results and lanes,” reports this chain passed on a separate E2E site with rollback. It reports
Stores +6 on receipt, Stores −6/WIP +6 on transfer, WIP −6/FG +3 on Manufacture, and permission
denials for selected roles. The test used the custom app installed but did not invoke custom
business APIs in its native chain.

## Integrated planning path

**DOCUMENTED BEHAVIOR:** `INTEGRATED/01_INTEGRATED_OVERVIEW.bpmn` and
`INTEGRATED/02_INTEGRATED_FORECAST_TO_MR_DRAFT.bpmn` model approved LED Forecast Version,
MTS preview, transfer into LED MRP Run, human recommendation review, and creation/reuse of a
Material Request Draft with Replenishment Claim. The detailed model explicitly ends at the draft
and claim. `INTEGRATED/03_INTEGRATED_TO_NATIVE_REFERENCE_ONLY.bpmn` is a reference to subsequent
native/manual execution, not evidence that the custom flow executes those steps.

**SOURCE-CONFIRMED BEHAVIOR:** `adapters/mts.py:preview/create_mrp` and
`adapters/material_planning.py:preview/save` create planning output and runs. The latter accepts
Approved Forecast Version, consumes same-day Sales Order commitments, uses an ERPNext snapshot,
and saves a digest-checked run; its purchase path releases Purchase recommendations only.
`LEDMRPRun.review_recommendation/review_material_purchases` records human decisions;
`create_recommendation_draft/create_material_purchase_requests` creates/reuses native drafts
with coverage checks. `docs/MM_PP_PLANNING.md` describes this MM/MTS coordination.

## Integration boundary and discrepancies

Custom planning ends at an approved recommendation, native Material Request Draft and claim.
Submitting the request, buying, receiving, transferring material, and manufacturing are native or
manual activities. Native completion may be read later by adapters, but this does not mean custom
automation controls those transactions.

The integrated reference BPMN depicts a Manufacture branch after the draft. P0-06 records the
verified integrated boundary only through Draft/Claim and the native downstream chain on separate
data. Treat the reference continuation as modeled, not integrated E2E proof. The native forecast
branch is separate from the custom Approved Forecast Version input; do not equate them.
