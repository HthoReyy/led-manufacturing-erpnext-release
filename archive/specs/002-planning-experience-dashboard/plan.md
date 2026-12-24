# Implementation Plan: LED Planning Experience & Operational Dashboard

**Branch**: 002-planning-experience-dashboard | **Date**: 2026-12-05 UTC | **Spec**: [approved business requirements](spec.md)  
**Design approval**: Owner approved technical design and source implementation on 2026-12-05 UTC. Site operations retain their separate authorization.

## Summary

Deliver one cohesive Desk experience in three demonstrable phases. Put Planning Dashboard first and expose the eight approved readouts through a small read-only app adapter and service. Reuse existing results, permission checks and document routes. Apply one visual language to the existing planning screens. The [wireframes](wireframes.md) define the screen decisions, [dashboard contract](contracts/planning-dashboard.md) defines the reads, and [quickstart](quickstart.md) defines the later verification and rollout.

## Technical Context

| Area | Design |
|---|---|
| Baseline | Feature 01 commit 282581286ee8e913994b6432f32a03eb9273814b on the Feature 02 branch. Recorded release core is Frappe 16.56.0 and ERPNext 16.54.0. Filesystem checks preserved the pinned feature01-55b21e15ecfe source and asset mappings. |
| Desk and assets | Existing Frappe Desk Page, Sidebar, Workspace, native List/Form controllers and native Link/MultiSelectList/Date controls. Existing app CSS bundle and theme variables. Plain app JavaScript and Frappe Charts where the existing views already benefit from charting. |
| Read boundary | Authenticated GET adapter validates request shape. Dashboard service authorizes fixed source relationships and projects bounded, permission-scoped results. Use the already calculated snapshot and actual native status. Preserve engine, adapter, service and presentation ownership. |
| Storage and transactions | Existing DocTypes and fields only. No persistent read model, schema delta, new role grant, background worker, or external dependency. Read endpoints perform no mutations or workflow participation. |
| Safety and RBAC | Company, warehouse, item and source/target checks apply before projection and aggregation. UI visibility supplements current server permissions. Keep native ownership and MR Draft handoff, certified history, frozen data and Feature 01 exceptions intact. |
| Scale | One compatible run, one item and one Approved Version for the outlook. Bound queue candidates and output pagination, prioritize first actionable content, and instrument representative times. The existing history reader retains its verified prefix checks. |
| Verification | Site-free calculations, targeted authorized real-record and permission cases, affected regression paths, and manual browser UAT. Existing isolated Site is suitable subject to a later environment and write authorization check. Main Desk visual checks remain pending. |

## Constitution Check

The business approval gate passed before design. The post-design review checked the proposed architecture and evidence against all five principles.

| Principle | Evidence and design decision | Post-design disposition |
|---|---|---|
| I. Business depth | The approved requirements improve the existing navigation, planning decisions and native follow-up. The independent native baseline remains intact. | Aligned. Scope covers only the ten specified business surfaces and existing request links. |
| II. Native authority | Dashboard uses app-owned permission-checked read projections of native records. The integrated flow ends at MR Draft. Native actions and actual inventory remain in ERPNext. | Aligned. No writes on the new adapter, no core changes and no native posting tests in the planning pass. |
| III. Planning safety | Contract preserves exact run identity, effective date, source precision, authorized scope and separate planning/commitment/receipt states. Existing stale, duplicate and approval protections govern actions. | Aligned. Exercise overlapping runs and partial source scope before acceptance. |
| IV. Human approval | Business decision is recorded. The design gate, existing approvers, source/target checks, test authorization and deployment approval remain explicit. | Aligned. Source implementation was authorized. The reviewer checklist retains its independent ownership. |
| V. Evidence | Each requirement has a task and observable verification. Retain existing tests and frozen experiments, distinguish projected versus actual state, and record later command, conditions, actual counts and unrun checks. | Aligned. Visual and performance measurements remain unexecuted. |

**Business approval evidence.** The owner explicitly approved the 21 business requirements, eight KPI definitions, permissions and snapshot boundaries, and mandatory Phases A–C on 2026-12-05 UTC. [Recorded decision](spec.md#business-approval)  
**Design approval evidence.** The owner approved this design and authorized source implementation. See the [implementation authority](quickstart.md).

## Project Structure

### Documentation (this feature)

- [Research](research.md), [read model](data-model.md), [dashboard contract](contracts/planning-dashboard.md), [screen wireframes](wireframes.md) and [validation guide](quickstart.md).
- Reviewer design checklist and dependency-ordered task list follow this design.

### Source Code (repository root)

| Planned owner | Exact source area beneath custom_apps/led_planning/led_planning |
|---|---|
| Dashboard adapter and authorization/projection | New adapters/planning_dashboard.py and services/planning_dashboard.py. Keep parsing/dispatch in the adapter and fixed reads, permission checks and projections in the service. Reuse existing read seams in [research](research.md). |
| Shared Desk presentation | New public/js/led_planning_ui.js for genuinely shared selection, transient navigation context, paging and request lifecycle. Extend public/led_planning.bundle.css using existing app root and native theme variables. |
| Phase A navigation and dashboard | led_planning/workspace/led_planning/led_planning.json, led_planning/sidebar/led_planning/led_planning.json and new led_planning/page/planning_dashboard/ Page metadata and script. |
| Phase B existing Pages | led_planning/page/forecast_evaluation/, generate_forecast/, demand_forecast_explorer/ and mts_inventory_planning/. The existing MM technical route is retained. |
| Phase C review surfaces | led_planning/doctype/led_forecast_version/, led_mrp_run/ and led_replenishment_claim/ client scripts and existing safe list metadata if required. led_planning/page/production_control/ retains its execution and scenario endpoints. |
| Targeted verification | tests/test_planning_dashboard.py, tests/planning_experience_site.py, relevant existing permission and business guards, and the visual procedure in quickstart.md. |

### Shared UI approach

Load the small shared script only on affected Desk surfaces. Prefer existing native controls and the current scrollable tables, pagers and chart lifecycle. Add a shared helper only when two or more affected views use the same behavior. Keep workflow decisions, numerical calculations and authorization out of client helpers. A page builds its controls once, obtains a new result for the active scope on show/refresh, invalidates in-flight results on change or hide, and tears down charts/listeners before mounting a replacement. Native Form refresh uses the same one-active-instance behavior.

Use the existing bundle and keep styles below LED Planning page or form roots. Prefer current spacing, text, border, alert and surface tokens. Keep business context in memory, destination-scoped and single-use. Preserve deep links and canonical route names. Native link support uses allowlisted existing route families and rechecks access at the destination. [Wireframes and cross-page paths](wireframes.md)

### Mandatory delivery phases

| Phase | Independent outcome |
|---|---|
| A — Navigation and Dashboard (US1) | From the Workspace, a permitted actor can see authorized queues, select one compatible run, compare its exact numbers and open a native request with current status. A restricted actor receives no protected facts. |
| B — Forecasting and Planning (US2) | An actor can use Evaluation, Generate Forecast, MM and MTS with consistent selectors and compatible context. Outputs and state-changing guard behavior match existing flows. |
| C — Review and Follow-up (US3) | An actor can read Forecast Version, Production Control, MRP Runs and Claims, identify relevant scope and states, and reach authorized native follow-up. The same visuals and controls work across all phases. |

Optional enhancements remain outside the release. Once shared prerequisites exist, screen work can proceed independently in separate files. Phase demonstrations retain their order and use the same controlled release identity.

## Verification and Evidence Plan

| Coverage | Planned evidence | Environment and condition |
|---|---|---|
| BR-001–BR-008, AS-001–AS-007, SC-001–SC-004 | Unit reconciliation and guarded request integration for all eight projections, actual MR status, one run, distinct IDs, permissions, empty states and bounded work. | Site-free numerical checks plus separately authorized isolated Site and candidate-based scoped fixtures. |
| AS-008–AS-012, SC-005 | Click paths, direct MTS → Generate, approved Version selection, preserved Preview/Save and MM/MTS parity, scope reset and stale action negative. | Browser and targeted suites using reused accepted fixtures. A guarded test write requires later explicit site authorization. |
| AS-013–AS-016, SC-006–SC-007 | Roles, approval/fallback, Current vs snapshot, Chart teardown, paging, timing, keyboard and contextual navigation at 1366×768 and 1920×1080. | Reachable authorized Desk, permission personas and representative data as recorded in quickstart. |
| FR-021 and deployment | Compare native/engine/research paths to accepted baseline, validate metadata and asset package, record scoped rollback and independent test evidence. | Planning is read-only. Use a reviewed isolated candidate and a separately authorized release operation after acceptance. |

### Deployment and recovery

Stage the accepted candidate and built LED Planning assets alongside the prior release, record exact mappings/hashes and the tested rollback procedure, and verify recovery before authorization to deploy. Native metadata sync is needed for changed Desk Page, Workspace and Sidebar records; use the existing authorized Bench app-sync procedure. There is no new business schema or data patch. Native Bench migration, if the approved metadata procedure requires it, is an explicit later site operation. Build assets, clear cache, restart the correct listener and verify Page routes, bundle and read-only negative gates after rollout. Preserve the prior code/assets and verified site backup. If verification fails, reselect the verified prior app/assets and restore the affected site metadata under the approved rollback procedure before reopening. Historical orders and research inputs are not part of this rollout.

## Complexity Tracking

| Addition | Reason | Limit |
|---|---|---|
| One read adapter and projection service | Cross-record permission and exact scoped results cannot be expressed by generic dashboard counters. | Read-only and authenticated, fixed projections and explicit candidate bounds. No data stores or app-wide query rewrites. |
| Small shared Desk script and scoped bundle additions | Repeated selector, stale-result and navigation behavior needs consistency across existing views. | Reuse native controls and existing styles. No framework, new app, or global style overrides. |

## Implementation and remaining verification

The owner approved the technical design and source implementation. Source, guarded site-free suites and a synthetic offline dashboard browser fixture were verified. The contract bounds dashboard candidate work and preserves unavailable states. Observe actual list-hook cost, certified-prefix read cost, Desk layout, route depth, role access and timing during authorized isolated UAT. [Evidence and authorization](quickstart.md#implementation-checkpoint-and-isolated-uat-request)
