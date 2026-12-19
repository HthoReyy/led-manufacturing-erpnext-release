# Tasks: Intelligent Forecast Planning

**Input**: Business-approved spec.md and proposed plan.md.
**Business approval evidence**: Owner attachment `980bb2f3-257b-4091-8320-0b06a6c3a488/Pasted text.txt`, business-approval.md.
**Design approval**: Owner approval recorded 2026-12-17 in technical-approval.md, attachment `829babbf-91c6-4270-8643-9aa4aaffa8db/Pasted text.txt`.
**Tests**: Executed results are linked in completion-report.md and acceptance-results.md.

## Format: [ID] [P?] [Story] Description

Real repository paths; new files explicitly identified in plan.md. Canonical field constraints are cited rather than restated. [P] denotes an independent file set available after stated prerequisites, not authorization to spawn agents.

## Phase 1: Evidence and Preconditions

No implementation until technical design approval is recorded. No site writes before separate isolation authorization.

- [x] T001 Record the owner technical approval when supplied and reconfirm feature/context/source scope in `specs/004-intelligent-forecast-planning/technical-review.md`; do not grant it automatically. FR-015, SC-006.
- [x] T002 Capture immutable input/source/Version/main-map before-identities and test fixture provenance in `specs/004-intelligent-forecast-planning/implementation-evidence.md` after approval; preserve historical conditions. FR-014/FR-015, SC-006.

## Phase 2: Foundational Compatibility

Keep schema/CORE/algorithm compatibility as the foundation. This phase records a no-migration check, not a migrate operation.

- [x] T003 Add no-schema-change and protected DocType/CORE/ALGORITHM/preserved-version assertions in `custom_apps/led_planning/led_planning/tests/test_forecast_planning_contracts.py`; document the no-migration/downgrade boundary in `specs/004-intelligent-forecast-planning/implementation-evidence.md`. FR-014/FR-015, SC-006.

## Phase 3: User Story 1 — Explain a recommendation (P1)

Independent test: different fixture winners, zero-demand fallback, ties, failed/insufficient methods produce expected advisory state and common-period explanation.

- [x] T004 [P] [US1] Add winner-for-every-method, AC02 arithmetic, zero demand, signed Bias, tie precision/reordering, failed/cohort and insufficient-evidence fixtures in `custom_apps/led_planning/led_planning/tests/test_forecast_recommendation.py`. FR-001/FR-002/FR-003/FR-004, BR-001/BR-002, AC-01–07.
- [x] T005 [US1] Add old/new profile inputs, complete-window/partial-tail and authorized 90-row series-page contract fixtures in `custom_apps/led_planning/led_planning/tests/test_forecast_planning_contracts.py`. FR-007/FR-011/FR-012, BR-004, AC-09/10/14.
- [x] T006 [US1] Implement the pure deterministic policy in `custom_apps/led_planning/led_planning/engine/forecast_recommendation.py` (new), following `data-model.md` Recommendation.policy, Recommendation.items, Recommendation.digest; derive from retained common detail and provenance, never recover excluded periods. FR-001/FR-002/FR-003/FR-004, BR-001/BR-002.
- [x] T007 [US1] Integrate authorized derived summary and strict profile/series validation in `custom_apps/led_planning/led_planning/services/forecast_evaluation.py`, following `data-model.md` EvaluationProfile.period_mode, EvaluationProfile.target_days, EvaluationProfile.gap_days, EvaluationProfile.range, SeriesPage.page. Preserve existing fingerprints/cohort/math and legacy modes. FR-001/FR-002/FR-004/FR-007/FR-011/FR-012, BR-001/BR-004.
- [x] T008 [US1] Thread optional profile and page arguments through existing endpoints in `custom_apps/led_planning/led_planning/adapters/forecast_evaluation.py` per `contracts/forecast-planning.md`; keep absent-argument old clients intact. FR-011/FR-012/FR-016.
- [x] T009 [US1] Render per-Item recommendation/undefined metrics/tie and exclusion rationale and advanced profile/paged series controls in `custom_apps/led_planning/led_planning/led_planning/page/forecast_evaluation/forecast_evaluation.js`, retaining existing layout/labels/comparison. FR-001/FR-003/FR-004/FR-011/FR-016.
- [x] T010 [US1] Add recommendation rendering/profile/paging/loading/empty/tie keyboard-state checks in `custom_apps/led_planning/led_planning/tests/test_forecast_planning_ui.js` (new), with native-component browser evidence later. FR-004/FR-016, AC-19.

## Phase 4: User Story 2 — Explicit method selection (P1)

Independent test: unanimous compatible choice can be accepted; divergent or changed scope offers manual/compatible evaluation, never mixed methods or attached incompatible evidence.

- [x] T011 [US2] Add signed selection/tamper/legacy-envelope/confidentiality/exact-retry/revocation fixtures in `custom_apps/led_planning/led_planning/tests/test_forecast_planning_contracts.py` and extend `custom_apps/led_planning/led_planning/tests/test_feature01_boundaries.py` for old payloads. FR-005/FR-006/FR-007/FR-012/FR-014, BR-004/BR-005/BR-006, AC-07–09/15/16.
- [x] T012 [US2] Implement server-derived canonical choice, independent scope/selection signing/comparison, compatible first-Save/retry authorization and encrypted old/new envelope support in `custom_apps/led_planning/led_planning/services/forecast_version.py`, following `data-model.md` Selection.mode, Selection.evaluation, Selection.policy, Selection.recommendation_digest, Selection.summary, VersionDecision.evaluation_reference. Do not change historical source-consumption access rules, CORE or outer seal schema. FR-005/FR-006/FR-007/FR-012/FR-014, BR-004/BR-005/BR-006.
- [x] T013 [US2] Add optional selection_mode to preview in `custom_apps/led_planning/led_planning/adapters/forecast_generation.py`, preserving month/range/default-client contract and untrusted input validation. FR-005/FR-006/FR-007/FR-014.
- [x] T014 [US2] Implement explicit recommended/manual choice and scope/profile mismatch compatible-evaluation vs manual actions in `custom_apps/led_planning/led_planning/led_planning/page/generate_forecast/generate_forecast.js`; clear recommendation/token on changes and never auto-attach historical-only advice. FR-005/FR-006/FR-007/FR-012/FR-016, BR-004/BR-005.
- [x] T015 [US2] Implement scoped recommendation-to-generation handoff and changed single-Item historical-only advice with explicit compatible-evaluation/manual options in `custom_apps/led_planning/led_planning/led_planning/page/forecast_evaluation/forecast_evaluation.js`; retain backend authority. FR-005/FR-006/FR-007/FR-012/FR-016, BR-005.
- [x] T016 [US2] Add divergent/unanimous/manual/subset/lead-mismatch/late-response navigation checks in `custom_apps/led_planning/led_planning/tests/test_forecast_planning_ui.js`; no compatible advice must not block manual generation. FR-005/FR-006/FR-007/FR-016, AC-07/08/09/19.

## Phase 5: User Story 3 — Flexible operational dates (P1)

Independent test: one preview/save for a partial-month-spanning range; correct requested/full durations; strict business-date and366 boundaries; equal valid month quantities.

- [x] T017 [US3] Add O/B/date-default/one-day/cross-month/leap/366/367/rollover/month-equivalence tests in `custom_apps/led_planning/led_planning/tests/test_forecast_planning_contracts.py`; include historical explicit-call deliberate rejection and legacy successful retry. FR-008/FR-009/FR-010/FR-011, BR-003/BR-006, AC-10–15.
- [x] T018 [US3] Unify new preview/first-Save operational date checks and expose requested duration in `custom_apps/led_planning/led_planning/services/forecast_version.py`, following `data-model.md` ForecastRange.from_to; leave historical read/approval and successful intent retry separate from fresh-date validation. FR-008/FR-009/FR-010/FR-013/FR-014, BR-003/BR-006.
- [x] T019 [US3] Replace month-only controls/heading/context assumptions with native dates, authorized defaults/visible duration/full-coverage explanation and optional month fill in `custom_apps/led_planning/led_planning/led_planning/page/generate_forecast/generate_forecast.js`; preserve user-entered values/errors/revision guards. FR-008/FR-009/FR-010/FR-013/FR-016.
- [x] T020 [US3] Extend date UI keyboard, error/default/month-fill and business-date rollover stale-response checks in `custom_apps/led_planning/led_planning/tests/test_forecast_planning_ui.js`. FR-008/FR-009/FR-013/FR-016, AC-11/12/14/19.
- [x] T021 [P] [US3] Extend methodology/bridge/leakage/block/quantity parity regression fixtures in `custom_apps/led_planning/led_planning/tests/test_operational_forecast.py` and `custom_apps/led_planning/led_planning/tests/test_feature01_pure.py` without changing frozen expectations or algorithms. FR-002/FR-009/FR-010, BR-003/BR-004, AC-13/14.

## Phase 6: User Story 4 — Review and consume the Version (P1)

Independent test: Draft only until authorized Manager approval, historical records unchanged, same Approved daily rows consumed by MM/MTS/MRP within their limits.

- [x] T022 [US4] Add decision endpoint redaction, absent/inaccessible equivalence, old Approved/legacy preservation and rejected self-approval fixtures in `custom_apps/led_planning/led_planning/tests/test_forecast_planning_contracts.py` and `custom_apps/led_planning/led_planning/tests/test_forecast_presentation.py`. FR-013/FR-014/FR-015, BR-006, AC-16/17.
- [x] T023 [US4] Implement the permission-gated business decision-view helper in `custom_apps/led_planning/led_planning/services/forecast_version.py` and GET decision endpoint in `custom_apps/led_planning/led_planning/adapters/forecast_version.py`, preserving generic/native redaction and no new evaluation dependency for Version consumption. FR-013/FR-014/FR-015, BR-006.
- [x] T024 [US4] Show requested/full durations and authorized decision view with generic unavailable fallback in `custom_apps/led_planning/led_planning/led_planning/doctype/led_forecast_version/led_forecast_version.js`; preserve manager approval and existing planning handoff controls. FR-013/FR-014/FR-015/FR-016.
- [x] T025 [US4] Add the explicitly isolated approval/permission/retry/historical-preservation/downstream runner `custom_apps/led_planning/led_planning/tests/feature004_site_suite.py` with exact site allowlist/source-pin/disabled-profile checks before site writes; execute only via T030 after separate authorization. FR-007/FR-014/FR-015, BR-004/BR-006, AC-15–18/20.
- [x] T026 [P] [US4] Extend bridge/selected-date/consumer-horizon/rounding/drop-past fixtures in `custom_apps/led_planning/led_planning/tests/test_forecast_explorer.py`, `custom_apps/led_planning/led_planning/tests/test_material_planning.py`, `custom_apps/led_planning/led_planning/tests/test_mts_time_phased.py` and UI handoff checks in `custom_apps/led_planning/led_planning/tests/test_forecast_planning_ui.js`; leave MM/MTS/MRP runtime unchanged. FR-010/FR-015/FR-016, AC-18/19.

## Phase 7: Verification, Documentation and Acceptance

Gather real results after implementation; no checklist or artifact generation grants acceptance.

- [x] T027 Implement the deterministic site-free workload tool `custom_apps/led_planning/led_planning/tools/measure_forecast_planning.py` with the exact quickstart CLI/matrix, three samples, seed/environment/commit/policy identifiers, wall/CPU/peak-memory and row/period/failure reports to `/tmp/feature004-workload.json`. FR-010/FR-011/FR-015, SC-002/SC-005/SC-006.
- [x] T028 Run the actual1/3-Item,1/5-method generation/profile evaluation workload via `custom_apps/led_planning/led_planning/tools/measure_forecast_planning.py`, retain all samples/medians/max and failures in `specs/004-intelligent-forecast-planning/implementation-evidence.md`; do not invent SLA or optimize Feature003. FR-010/FR-011/FR-015, SC-002/SC-005/SC-006.
- [x] T029 Run requested site-free/Node regressions via `custom_apps/led_planning/led_planning/tests/feature003_site_free.py` and quickstart commands; record exact pass/fail/error/skip counts including numerical/permission/UI stubs in `specs/004-intelligent-forecast-planning/implementation-evidence.md`. FR-001/FR-002/FR-003/FR-004/FR-005/FR-006/FR-007/FR-008/FR-009/FR-010/FR-011/FR-012/FR-013/FR-014/FR-015/FR-016, SC-001/SC-002/SC-005/SC-006.
- [x] T030 After separate explicit site authorization, run `custom_apps/led_planning/led_planning/tests/feature004_site_suite.py` and the four browser journeys from `specs/004-intelligent-forecast-planning/quickstart.md`; capture separate actor/date/source conditions and AC outcomes in `specs/004-intelligent-forecast-planning/implementation-evidence.md`. No posting/migration/enablement authorized by this task. FR-005/FR-006/FR-007/FR-013/FR-014/FR-015/FR-016, SC-003/SC-004/SC-005/SC-006.
- [x] T031 Update repository `docs/MM_PP_PLANNING.md` and `specs/004-intelligent-forecast-planning/quickstart.md` with actual range/manual/evaluation behavior, deliberate historical-date compatibility tightening and preserved native boundaries. No BPMN topology change is proposed. FR-005/FR-007/FR-009/FR-010/FR-015/FR-016.
- [x] T032 Recheck protected source/evidence/config/mapping and old evaluation/Version identities and reconcile all AC01–20 results in `specs/004-intelligent-forecast-planning/implementation-evidence.md` and `traceability.md`; leave pending isolated/UI checks explicit. FR-014/FR-015, SC-006.
- [x] T033 Submit actual implementation/verification limitations for human acceptance in `specs/004-intelligent-forecast-planning/technical-review.md`; preserve reviewer checklist markers and all production enablement gates. FR-015, SC-006.

## Dependencies and Execution Order

T001 → T002 → T003. US1: T004/T005 → T006 → T007 → T008 → T009 → T010. US2: T011 → T012 → T013 → T014/T015 → T016; depends on US1 policy/service. US3: T017 → T018 → T019 → T020, T021 after T003; service/UI files shared with US2 are serialized. US4: T022 → T023 → T024 → T025; T026 after service/UI stabilization. T027 → T028 after US1/US3; T029 after all runtime edits; T030 after separate site authorization; T031/T032 follow executed verification; T033 closes evidence handoff, not owner acceptance.

## Parallel opportunities and story increments

US1: T004 can prepare pure fixtures while T005 prepares a distinct contract-test file. US2: T014 and T015 affect different Page files after the contract settles; T016 waits for both. US3: T021 can run beside T019/T020 because it uses different files after T003. US4: T026 can follow stabilized Page/tests while T025 prepares a distinct isolated runner; do not run site writes without authorization. File-sharing tasks in the same suite are serialized.

Smallest demonstration increment: US1 recommendation/explanation on retained evaluations. Both approved business capabilities still require all four stories and cross-cutting verification; do not label US1 alone the accepted feature. No new release, migration or operational creation is authorized by task generation.


## Implementation completion evidence

All 33 implementation tasks were completed within the approved scope. The [completion report](completion-report.md) and [acceptance results](acceptance-results.md) record commands, outcomes and limits. The reviewer-owned design checklist retains all 24 open markers.

T005, T021, T022 and T026 reuse existing numerical/consumer suites and consolidate new scenarios into test_forecast_recommendation.py and test_forecast_planning_contracts.py. Their assertions cover exact profiles, block alignment, bridge rows, historical reads and downstream parity without duplicating each fixture in every originally named test module. The source inventory records those actual paths. T027/T028 retain the three-sample matrix in evidence/workload.json. T030 combines live API, database and Chromium evidence, with the browser scenarios recorded individually. T032 verifies protected worktrees/configurations and isolated historical rows. T033 submits the result for human acceptance without claiming that acceptance.

Browser review found two message-handling defects affecting compatible-record discovery and Version pickers. The in-scope fixes suppress messages for filtered candidates while preserving explicit validation and existing permission predicates. The additional feature01_access.py change and its regression test are included in the source inventory.
