# Source-grounded navigation for development and thesis defense

Inspected 2026-12-19 in the Feature 004 tree, then uncommitted. Every symbol below is
checked by `scripts/verify_handover.py`. These are source call paths, not fresh
runtime pass claims. Names after `:` are actual functions/classes or methods.

Path abbreviations expand to actual repository paths:

- `P/` = `custom_apps/led_planning/led_planning/`
- `D/` = `custom_apps/led_planning/led_planning/led_planning/`

Desk page entry points use `frappe.pages[route].on_page_load`; document form
handlers use `frappe.ui.form.on`. Python adapter endpoints are dotted modules
under `led_planning`, e.g. `P/adapters/forecast_evaluation.py:run` is RPC
`led_planning.adapters.forecast_evaluation.run`. Frappe exposes those through
`/api/method/…`; controller actions below use `run_doc_method` or `frappe.call`
with the existing document. Client arguments never grant backend authority.

## Screen to code to persistence

| Business capability | UI / JS entry | Endpoint → adapter/service → engine | Persistence, native boundary, important guards and tests |
|---|---|---|---|
| Certified historical demand | Restricted registry/evidence DocTypes; no ordinary Desk import wizard | `P/adapters/historical_import.py:register`, `authorize_cutoff`, `preflight`, `import_day` → `P/services/historical_dataset.py:import_day`; `P/adapters/historical_demand.py:read` → `P/engine/historical_dataset.py:verify_proof` | Dataset/day evidence bind native Closed SO/Item Stock UOM. Import uses approved private policy and native controllers; not a handover action. Guards `P/services/feature01_access.py:maintainer`, `check_scope`. Tests `P/tests/test_feature01_pure.py`, `P/tests/test_feature01_history.py`, `P/tests/test_feature01_boundaries.py`. |
| Historical evaluation | `D/page/forecast_evaluation/forecast_evaluation.js`, `run`, `loadSaved`, `prior` | `P/adapters/forecast_evaluation.py:run`, `get`, `get_series` → `P/services/forecast_evaluation.py:run`, `result_for`, `series_for` → `P/engine/forecast_evaluation.py:evaluate` | LED Forecast Evaluation result/provenance; source reader `P/adapters/historical_demand.py:read`. Guards `P/services/forecast_evaluation.py:evaluation_scope`, `settings_for`; `P/services/feature01_access.py:require_read`. Tests `P/tests/test_feature01_pure.py`, `P/tests/test_forecast_planning_contracts.py`. |
| Model recommendation | Same Evaluation page, `render` and recommendation actions | `P/services/forecast_evaluation.py:recommendation_for`, `result_for` → `P/engine/forecast_recommendation.py:derive_recommendation`, `_cohort`, `_item`, `_rank` | Read-only derivation from retained Evaluation/fingerprint; no new DocType, mutation or native posting. Exact complete common cohort, finite/nonnegative predictions, two methods/two periods and deterministic ranking. Tests `P/tests/test_forecast_recommendation.py`, `P/tests/test_forecast_planning_ui.js`. |
| Future forecast preview and Draft | `D/page/generate_forecast/generate_forecast.js`, `generate`, `save`, `invalidate`, `evaluationFit` | `P/adapters/forecast_generation.py:preview`, `save`, `history_summary`, `planning_defaults` → `P/services/forecast_version.py:preview`, `projection_for`, `selection_for`, `save` → `P/engine/operational_forecast.py:generate_projection` → `P/engine/forecasting.py:forecast`, `multi_resolution_forecast`; `P/engine/reconciliation.py:reconcile`, `ppc_wls` | LED Forecast Version; native history read only. Guards `P/services/forecast_version.py:check_operational_dates`, `compatible`, `token_claims`, `check_existing_source`; service-owned controller insert. Tests `P/tests/test_operational_forecast.py`, `P/tests/test_feature01_boundaries.py`, `P/tests/test_forecast_planning_contracts.py`, `P/tests/test_forecast_planning_ui.js`. |
| Approve / inspect Version decision | `D/doctype/led_forecast_version/led_forecast_version.js`, `frappe.ui.form.on('LED Forecast Version', …)` | `P/adapters/forecast_version.py:approve`, `decision`, `evaluation_reference` → `P/services/forecast_version.py:approve`, `visible_decision`, `decode_decision`, `evaluation_readable` | Separate manager approval of Draft; encrypted lineage in existing provenance, legacy reader retained. `D/doctype/led_forecast_version/led_forecast_version.py:LEDForecastVersion.validate`; source-aware list/form hooks. Tests `P/tests/test_feature01_boundaries.py`, `P/tests/test_feature01_boundaries.py`, `P/tests/feature004_site_suite.py`. |
| Forecast Explorer | Demand & Material Planning route `demand-forecast-explorer`; `D/page/demand_forecast_explorer/demand_forecast_explorer.js`, `loadForecast`, `renderForecast` | `D/page/demand_forecast_explorer/demand_forecast_explorer.py:report` → `P/engine/forecast_explorer.py:read_daily`, `aggregate` | Read Approved Version rows in Company/Item/date/UOM scope; latest selection goes through permission-filtered lists. No write or separate service invented. Tests `P/tests/test_forecast_explorer.py`, `P/tests/test_forecast_presentation.py`. |
| MM Material Planning | Same page's Material Planning tab, `loadMaterials`, `renderMaterials`, `documentAction` | `P/adapters/material_planning.py:preview`, `save`, `snapshot`, `calculate`, `saved_rows` → `P/adapters/erpnext.py:snapshot`; `P/services/material_procurement.py:read_purchases`, `add_purchase_supplies` → `P/engine/material_planning.py:dated_demands`, `allocate_request_coverage`, `purchase_rows` → `P/engine/timed.py:plan` | Calculated LED MRP Run snapshot/result/review JSON. Guard `P/services/mts_access.py:authorize_material_plan`, current planning date, Approved Version source, digest and request lineage. Purchase-only issuance passes release control. Tests `P/tests/test_material_planning.py`, `P/tests/test_purchase_lineage.py`, `P/tests/test_release_control.py`. |
| MTS Inventory Planning | `D/page/mts_inventory_planning/mts_inventory_planning.js`, page lifecycle; preview/transfer actions | `P/adapters/mts.py:preview`, `create_mrp`, `snapshot`, `plan_snapshot` → `P/engine/mts_time_phased.py:calculate`, `P/engine/mts.py:calculate`, `P/engine/timed.py:plan` | Forecast, stock/supply/claims/allocations → Calculated Run. Guards `P/services/mts_access.py:authorize_mts_request`, `ensure_mts_scope`; `P/adapters/mts.py:_validate_open_obligations`, `_validate_reservations`. Tests `P/tests/test_mts.py`, `P/tests/test_mts_time_phased.py`, `P/tests/test_mts_guards.py`, `P/tests/test_mts_rolling_settlement.py`. |
| Generic / saved MRP | `D/doctype/led_mrp_run/led_mrp_run.js`, form calculation/review actions | `P/api.py:calculate_mrp_run` → `D/doctype/led_mrp_run/led_mrp_run.py:LEDMRPRun.execute_planning`; ERPNext mode uses native snapshot + `P/engine/timed.py:plan`; Snapshot uses `P/engine/explosion.py:run`; Linked Plan uses `P/adapters/lineage.py:planning_snapshot` + `P/engine/linked.py:reconcile` | Persisted snapshot/result; `P/services/mrp_access.py:has_permission`, `query_conditions`; immutable Calculated fields and explicit invalidation. Generic/Linked/Snapshot do not gain operational creation. Tests `P/tests/test_timed.py`, `P/tests/test_explosion.py`, `P/tests/test_linked.py`, `P/tests/test_mrp_access.py`. |
| Operational authority / review | MRP form and MM review UI | `P/api.py:get_release_status`, `activate_operational_release` → `P/services/release_control.py:status`, `activate`; controller `LEDMRPRun.review_recommendation`, `review_material_purchases` → `P/services/release_control.py:review` | LED Operational Release plus Run review, one Company revision. `P/services/release_sources.py:profile`, `boundary`, `fence`, `fresh_reader`; `_fresh`/decision digest/terminal obligations. Tests `P/tests/test_release_control.py`, `P/tests/test_release_sources.py`, `P/tests/test_release_normalization.py`; isolated `P/tests/feature003_concurrency.py`, `P/tests/feature003_writers.py`. |
| Draft issuance and retry | MRP/Material Planning create actions | `D/doctype/led_mrp_run/led_mrp_run.py:LEDMRPRun.create_recommendation_draft`, `LEDMRPRun.create_material_purchase_requests` → `P/services/release_control.py:issue`, `_inspect` → controller `LEDMRPRun._store_recommendation_draft` → `P/services/replenishment.py:claim_existing_or_create` | Native MR Draft/child + Claim + review + manifest in one transaction. `P/services/stock_quantity.py:prepare_request`, `verify_request`; `P/services/material_generation.py:check_material_selection`, `check_mts_purchase` are existing generation validators, not an alternate release endpoint. Tests `P/tests/test_mts03_audit.py`, `P/tests/test_stock_quantity.py`, `P/tests/feature003_native.py`, `P/tests/feature003_faults.py`. |
| Native coverage and replan | MRP/MTS follow-up using native document links | `P/adapters/purchase_lineage.py:reconcile_purchase_request`; `P/adapters/mts_lineage.py:reconcile_submitted_request`, `reconcile_completed_request`, `reconcile_settled_claim`; `P/services/mts_allocation.py:assign`, `reconcile_source_allocations`, `release_cancelled_request` | Native MR→PO/PR and MR→WO/SE identity/quantity evidence; custom allocation/claim reconciliation. Native cancellation hook in `P/hooks.py`. Terminal revision checks `P/services/release_control.py:_terminal`; no automated Rolling Replanning agent. Tests `P/tests/test_purchase_lineage.py`, `P/tests/test_completed_manufacturing_replan.py`, `P/tests/test_mts09_lineage.py`. |
| Production progress / capacity | `D/page/production_control/production_control.js`, `load`, `addComparison`, `comparisonPresentation` | `P/adapters/execution.py:production_control`, `capacity_by_day`, `compare_capacity` → `P/engine/execution.py:summarize`, `reconcile_wo_movements`; `P/engine/capacity_schedule.py:compare`, `material_readiness` | Permission-scoped read of native WO/Job Card/SE/BOM/Workstation; comparison returns data and posts nothing. Native users perform actual production. Tests `P/tests/test_execution.py`, `P/tests/test_execution_permissions.py`, `P/tests/test_capacity_schedule.py`, `P/tests/test_compare_capacity.py`. |
| Planning dashboard | `D/page/planning_dashboard/planning_dashboard.js`, page lifecycle | `P/adapters/planning_dashboard.py:get_view` → `P/services/planning_dashboard.py:DashboardReader` | Role/source-scoped summaries, existing document links and paging; not an approval or transaction service. Tests `P/tests/test_planning_dashboard.py`. |
| Legacy Scenario and research | Scenario form / explicitly authorized research tools | `P/api.py:calculate_scenario` → `D/doctype/led_production_scenario/led_production_scenario.py:reject_calculation`; historical `P/engine/scenario.py:simulate`, `P/engine/rolling.py:run`, `P/engine/manufacturing_simulator.py:run_experiment` remain source/research assets | New coarse Scenario execution is rejected; preserved historical rows/results are not rewritten. Research simulation is separate from native posting and the supported capacity-comparison endpoint. Tests `P/tests/test_scenario_containment.py`, `P/tests/test_mts_simulation.py`. Frozen EXP suites must not be rerun for documentation. |

## Two call chains to explain at the defense

**Decision support:** Evaluation JS → authorized adapter/service → certified native
history → common-period evaluator → immutable Evaluation → deterministic advice →
explicit human method → signed preview → locked/revalidated Draft Save → separate
manager approval → daily Approved Version → MM/MTS snapshot → timed MRP. Explain
why evidence must match Item scope, settings, origin/lead and target duration;
why recommendation, approval and operational release are three distinct decisions.

**Controlled native handoff:** MRP form/document method → release coordinator →
verified existing-link check or fresh Company proof → current source/authorization
comparison → exact reviewed obligation → native MR Draft + Claim + issued manifest
→ outer commit. Later native users submit, purchase, receive and manufacture.
Explain stock-UOM conservation, child identity, atomic rollback, locks through outer
completion and why a Claim is not a physical reservation.

For native code inspection, the installed sources are at Bench
`apps/erpnext/erpnext/stock/doctype/material_request/material_request.py`,
`buying/doctype/purchase_order/purchase_order.py`,
`stock/doctype/purchase_receipt/purchase_receipt.py`,
`manufacturing/doctype/work_order/work_order.py`,
`manufacturing/doctype/job_card/job_card.py`, and
`stock/doctype/stock_entry/stock_entry.py`. Frappe request/document handling lives
in `apps/frappe/frappe/handler.py` and `model/document.py`. Those external paths
exist here but are not included in this source-overlay repository or permission
to edit native core. Reverify native versions before an interoperability claim.
