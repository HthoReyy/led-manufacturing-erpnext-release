# Tasks: LED Planning Experience & Operational Dashboard

**Inputs.** [Specification](spec.md), [plan](plan.md), [research](research.md), [read model](data-model.md), [contract](contracts/planning-dashboard.md), [wireframes](wireframes.md) and [quickstart](quickstart.md).  
**Status.** 22 of 22 tasks complete. The owner-authorized main deployment and read-only verification passed for the replacement candidate. See the [final main release](final-main-release-20261207.md).  
**Path notation.** App paths below are relative to `custom_apps/led_planning/led_planning/`. Evidence paths refer to this feature directory. `[P]` indicates distinct files and parallel eligibility after listed dependencies.

## Phase 1: Setup

- [x] T001 Record the owner's design and implementation decisions, reviewed Feature 02 source and existing Feature 01 baseline in `quickstart.md`. Verify Bench/site identity, app mapping and approved fixture/write scope before any integration operations. Deps: human gates. Refs: FR-006, FR-021, SC-007.

## Phase 2: Shared presentation

- [x] T002 [P] Add `public/js/led_planning_ui.js` for reusable native scoped control setup, one-use route context, request revision, cleanup and paged result patterns. Source authorization and workflow calculations stay on current server paths. Deps: T001. Refs: FR-010, FR-019, FR-020, AS-009, AS-016, SC-006.
- [x] T003 [P] Extend `public/led_planning.bundle.css` with only app-root scoped, theme-token layout, status, table and filter styles from `wireframes.md`. Deps: T001. Refs: FR-019, FR-020, AS-016, SC-006.

## Phase 3: A — Navigation and Dashboard (US1)

**Independent demonstration.** From LED Planning, an authorized actor selects one saved run, verifies all eight readouts and opens a native link. Restricted actors receive no protected data.

- [x] T004 [P] [US1] Update `led_planning/workspace/led_planning/led_planning.json` and `led_planning/sidebar/led_planning/led_planning.json` with Dashboard first and the approved Forecasting, Planning and Follow-up groups. Preserve permitted native routes and role visibility. Deps: T001. Refs: FR-001, FR-002, AS-001, SC-001.
- [x] T005 [US1] Implement the run and scope layer in `services/planning_dashboard.py`. Use bounded internal candidates, existing per-document/source and no-share checks, matching date/workflow/warehouses, one reused run and saved shortage/outstanding projection. In [data-model.md](data-model.md), implement the canonical definitions of `DashboardScope.company`, `DashboardScope.workflow`, `DashboardScope.warehouses`, `DashboardScope.run_id`, `DashboardScope.window` and `DashboardSection.run_reference`. Deps: T001. Refs: FR-003–FR-007, BR-004, BR-005, BR-008, AS-002, AS-006, AS-007.
- [x] T006 [US1] Extend `services/planning_dashboard.py` with forecast Draft/Approved queues, deferred certified outlook, verified Claim attention, native status and relationship lookups. In [data-model.md](data-model.md), implement the canonical definitions of `DashboardScope.forecast_version`, `DashboardScope.item_code`, `DashboardScope.grain`, `DashboardScope.claim_id`, `DashboardSection.rows` and `DashboardSection.drill_down`. Enforce permissions before grouping and keep status reads separate from saved metrics. Deps: T005. Refs: FR-003, FR-005–FR-008, BR-001–BR-003, BR-006, BR-007, AS-003–AS-007.
- [x] T007 [US1] Add the authenticated GET entry in `adapters/planning_dashboard.py` with finite sections, bounds, permission-safe errors, allowlisted output and server-selected scope. In [data-model.md](data-model.md), implement the canonical definitions of `DashboardRequest.section`, `DashboardRequest.page`, `DashboardRequest.page_size`, `DashboardSection.state` and `DashboardSection.retrieved_at`. Deps: T006. Refs: FR-003–FR-008, FR-020, BR-001–BR-008, AS-006, AS-007, SC-003, SC-004.
- [x] T008 [US1] Create `led_planning/page/planning_dashboard/planning_dashboard.js`, matching Page JSON and package init. Deliver scope/run filters, dated summary, authorized work queues, deferred per-item chart and bounded detail, status and drill-down per wireframe and contract. Deps: T002, T003, T004, T007. Refs: FR-001–FR-008, FR-019, FR-020, AS-001–AS-007, SC-001–SC-004.
- [x] T009 [P] [US1] Add and run site-free KPI tests in `tests/test_planning_dashboard.py`. Use two overlapping runs, heterogeneous units, partial periods, count deduplication, current-format and ambiguous legacy coverage, and authorized empty vs unproved results. Deps: T006. Refs: FR-004, FR-005, FR-007, BR-001–BR-008, AS-002–AS-005, SC-002.
- [x] T010 [US1] Add guarded tests in `tests/planning_experience_site.py` and demonstrate Phase A using `quickstart.md`. Reconcile eight KPIs, expired scope, authorization before counting, Company and pooled Warehouse denial, denied links, native status drift, capped queries and zero dashboard writes. Record actual outcomes. Deps: T008, T009; isolated authorization. Refs: FR-003–FR-008, BR-001–BR-008, AS-001–AS-007, SC-001–SC-004.

## Phase 4: B — Forecasting and Planning (US2)

**Independent demonstration.** Compatible navigation connects the four existing Pages. The same inputs produce the existing planning outputs and retain state-changing checks.

- [x] T011 [P] [US2] Update `led_planning/page/forecast_evaluation/forecast_evaluation.js` for scoped comparison, explicit item/method/period chart selection, exclusions and authorized Generate handoff. Preserve saved evaluation deep links. Deps: T002, T003. Refs: FR-010, FR-011, FR-019, FR-020, AS-009, AS-010.
- [x] T012 [P] [US2] Update `led_planning/page/generate_forecast/generate_forecast.js` for Origin and coverage, readable optional evaluation choices, scoped detail, and existing preview/save semantics. If more display facts are required, use an additive permitted projection in `adapters/forecast_generation.py` without changing action contracts. Deps: T002, T003. Refs: FR-010, FR-012, FR-019, AS-009–AS-011, SC-005.
- [x] T013 [P] [US2] Update `led_planning/page/demand_forecast_explorer/demand_forecast_explorer.js` for direct Materials landing, preserved Demand tab, compatible scope, effective dates, purchase rows and read-only source context. Preserve existing Save, Review and Draft actions. Deps: T002, T003. Refs: FR-009, FR-010, FR-013, FR-019, AS-009, AS-012, SC-005.
- [x] T014 [P] [US2] Update `led_planning/page/mts_inventory_planning/mts_inventory_planning.js` for authorized native selectors, the direct Generate Forecast route, compatible MM handoff, clearer replenishment/receipt dates and independent exception states. Preserve Transfer checks. Deps: T002, T003. Refs: FR-009, FR-010, FR-014, FR-019, AS-008, AS-009, AS-012, SC-005.
- [x] T015 [US2] Record focused Phase B evidence in `quickstart.md`. Verify route depth, context resets, stale response suppression and same-input forecast/plan results with existing affected suites and specified browser paths. Exercise necessary action checks only under isolated authority. Deps: T010, T011, T012, T013, T014. Refs: FR-002, FR-009–FR-014, FR-021, AS-008–AS-012, SC-001, SC-005.

## Phase 5: C — Review and Follow-up (US3)

**Independent demonstration.** Users identify the status, evidence date and next action on each existing review surface and reach the correct authorized native link.

- [x] T016 [P] [US3] Update `led_planning/doctype/led_forecast_version/led_forecast_version.js` and the native list presentation in `led_planning/doctype/led_forecast_version/led_forecast_version_list.js` as needed for lifecycle, coverage, verification, fallback and authorized MM/MTS links. Preserve supported legacy readability and existing manager confirmation. Deps: T002, T003. Refs: FR-010, FR-015, FR-019, FR-020, AS-013, AS-016, SC-005.
- [x] T017 [P] [US3] Update `led_planning/page/production_control/production_control.js` to prioritize actual execution exceptions and scoped quantities, show capacity evidence where supported, and move the existing hypothetical comparison into distinct detail. Deps: T002, T003. Refs: FR-016, FR-019, FR-020, AS-015, AS-016.
- [x] T018 [P] [US3] Update `led_planning/doctype/led_mrp_run/led_mrp_run.js` and native list presentation in `led_planning/doctype/led_mrp_run/led_mrp_run_list.js` as needed for effective dates, scope, next action, recommendation state and actual independently authorized native status from the read contract. Preserve all review and Draft actions. Deps: T002, T003, T007. Refs: FR-008, FR-017, FR-018, FR-019, BR-007, AS-014, SC-005.
- [x] T019 [P] [US3] Add or update `led_planning/doctype/led_replenishment_claim/led_replenishment_claim.js` and `led_planning/doctype/led_replenishment_claim/led_replenishment_claim_list.js` as needed for obligation dates, quantity, authorized run/MR links and separate Claim/native states without model changes. Use the shared record-links projection. Deps: T002, T003, T007. Refs: FR-008, FR-018, FR-019, BR-006, BR-007, AS-014, SC-003.
- [x] T020 [US3] Capture Phase C visual and affected guard evidence in `quickstart.md`. Check legacy/fallback, approve denial, stale run, same current MR read on both forms, denied source links and the unchanged native handoff. Deps: T015, T016, T017, T018, T019; isolated authorization. Refs: FR-015–FR-021, AS-013–AS-016, SC-003, SC-005–SC-007.

## Phase 6: Cross-screen acceptance and release preparation

- [x] T021 Complete affected desktop/laptop UAT in `quickstart.md` using the shared [wireframes](wireframes.md). Compare navigation against click limits, three refresh/return cycles, scoped paging, stale response suppression, chart cleanup, cold/warm summary and detail timings, and accessibility. Record actual results and unexecuted evidence. Deps: T010, T015, T020. Refs: FR-002, FR-007, FR-010, FR-019, FR-020, AS-016, SC-001, SC-006, SC-007.
- [x] T022 Reconcile Feature 01 baseline integrity, candidate source/assets, metadata, rollout scope, read-only smoke and verified rollback in `quickstart.md`. Present evidence and the separate release authorization request. Deps: T021 and agreed acceptance. Refs: FR-021, SC-007.

## Dependencies and parallel execution

T001 precedes source work. T002, T003, T004 and T005 can start on separate files after T001. T005 → T006 → T007 serializes edits to the read path. T009 can proceed after T006 in its own test file. T008 integrates A; T010 follows T008 and T009. T011–T014 can proceed in parallel once T002/T003 are ready; their demonstration T015 waits for A. T016–T019 can proceed in separate files with their listed shared/adapter prerequisites; their demonstration T020 waits for B. T021 and T022 close cross-screen verification and release preparation. Each later phase can reuse earlier evidence. Deployment remains a distinct owner decision.
