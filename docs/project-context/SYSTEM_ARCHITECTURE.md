# System Architecture

**Purpose:** Map the observed code structure and boundaries without proposing a new design.
**Reference Git commit:** `bb6a3e45de3dd16759a21b3ae6c3d1e559b010c9` (checkout HEAD at investigation; untracked governance files are newer).
**Investigation date:** 2026-11-30 (UTC).

**Sources inspected:** `README.md`; `custom_apps/led_planning/led_planning/hooks.py`;
`api.py`; `engine/`, `adapters/`, `services/`, inner `led_planning/` package; site app list;
`.specify/scripts/bash/common.sh`.
**Evidence limitations:** Module presence and source inspection establish available code paths,
not current site behavior for every path. No migrations or posting tests were run.

## Runtime placement and dependency

**RUNTIME-VERIFIED BEHAVIOR:** `bench --site lmd.localhost list-apps` reported `frappe
16.56.0`, `erpnext 16.54.0`, and `led_planning 0.1.0` on 2026-11-30. Bench
`apps/led_planning` is a symlink to this repository's `custom_apps/led_planning`.
`hooks.py` declares `required_apps = ["erpnext"]`, CSS, an LED MRP Run permission hook and
query condition, and a Material Request cancellation hook.

## Observed component map

| Layer | Existing responsibility | Evidence |
|---|---|---|
| `engine/` | Pure Decimal-based BOM explosion, timed MRP, MTS/time-phased calculations, forecast/reconciliation, capacity comparison, scenario and manufacturing simulation | `engine/explosion.py:run`, `timed.py:plan`, `mts.py:calculate`, `capacity_schedule.py:compare`, `reconciliation.py:reconcile` |
| `adapters/` | Read native stock/BOM/supply/order state, authorize context, expose preview/save and execution queries | `erpnext.py:snapshot`, `bom.py:snapshot_boms`, `material_planning.py:preview/save`, `mts.py:preview/create_mrp`, `execution.py:production_control` |
| `services/` | Backend access checks, purchase coverage, claim/allocation reconciliation, draft generation and delta validation | `mrp_access.py:has_permission`, `mts_access.py:authorize_material_plan`, `replenishment.py:claim_existing_or_create`, `material_generation.py` |
| DocTypes | Persist forecast versions, MRP snapshots/reviews, claims, allocations, non-posting scenarios | inner `led_planning/doctype/*/*.json` and controllers |
| Pages and Workspace | Desk entry points for Demand & Material Planning, MTS Inventory Planning, Production Control | inner `led_planning/page/*`, `workspace/led_planning` |
| `tools/`, `tests/`, `research_data/` | Research runs, verification tools, tests, frozen inputs and results | named modules and manifests under those paths |
| `scripts/` | Existing P01/P02/P03 master data and RBAC bootstrap | `led_manufacturing_p01.py`, `p02.py`, `p03.py` |

## Data and action boundaries

**SOURCE-CONFIRMED BEHAVIOR:** `adapters/erpnext.py:snapshot` builds a planning snapshot from
Company, Warehouse, Item, BOM, stock, and supply through Frappe/ERPNext reads. Pure engines
calculate suggestions from snapshots. `LED MRP Run` stores snapshot, results and review history.
After review, `LEDMRPRun._store_recommendation_draft` creates a native Material Request **Draft**
and records a Replenishment Claim. Native ERPNext handles submission, buying, receipts, Work
Orders, Job Cards, and stock entries. `hooks.py` observes Material Request cancellation to
release planning allocations. No custom direct Bin/SLE/GL posting path was identified in the
inspected entry points; that is a scoped source finding, not a whole-repository proof.

The production-control endpoints read Work Orders, Job Cards and stock movements. Capacity and
scenario comparisons return non-posting results (`adapters/execution.py:compare_capacity`;
`engine/scenario.py:simulate`). `api.py` delegates calculation/invalidation to DocType methods.

## Spec Kit context

`.specify/init-options.json` and installed skills report v1.4.5. Templates resolve through
`.specify/scripts/bash/resolve-template.sh`, with project replacements in
`.specify/templates/overrides/`. Feature context resolves through
`SPECIFY_FEATURE_DIRECTORY` or `.specify/feature.json` in
`.specify/scripts/bash/common.sh:get_feature_paths`; a branch name alone is insufficient.
