# Tasks: Planning Integrity & Execution Readiness

**Input**: owner-approved spec.md and proposed design artifacts. **Business approval**: owner-authorization.md, 2026-12-15. **Design/implementation approval**: owner-approved 2026-12-15, implementation-authorization.md; task evidence/completion recorded as work executes. The same recorded owner authorization explicitly permits the verified isolated-site provisioning, migration, fixtures, API and native tests. Main-site writes, production enablement and Git publication remain unauthorized.

The [continuation authorization](completion-authorization.md) covers isolated completion testing. See [traceability](traceability.md) for the final evidence, including the separate competition, writer, fault and replay harnesses. The gap labels in Phase 8 record the previous convergence findings. Human approval remains outstanding.

Format: `- [ ] Tnnn [P?] [USn?] description with exact path`. [P] denotes disjoint test files after their listed prerequisites, not permission to bypass ordering or use unsafe sites. No reviewer item may be marked by automation. Tests are required by approved spec/constitution, with meaningful independent quantities/native/permission/concurrency outcomes.


## Phase 1 — Preconditions

- [X] T001 Record actual human design/implementation authorization in `specs/003-planning-integrity-execution-readiness/plan.md` before changing application files; this task is a human gate, not self-approval. Refs: F003-FR-014, F003-BR-012, F003-SC-005, F003-AC-15. Deps: human authorization.

- [X] T002 Implement the no-main/no-shared-DB/private-owner-case guard in `custom_apps/led_planning/led_planning/tests/feature003_isolation.py`; no site connection capable of writes before identity and separate authorization validation. Refs: F003-FR-014, F003-BR-012, F003-SC-005, F003-AC-09, F003-AC-12, F003-AC-15. Deps: T001.

## Phase 2 — Disabled foundational control

- [X] T003 Define pinned disabled deployment profile and reviewed table/quantity/config/role closure in `custom_apps/led_planning/led_planning/services/release_sources.py`, derived from `contracts/source-manifest.json`; fail closed on version, schema, index, hook or dependency mismatch. Refs: F003-FR-004, F003-FR-006, F003-FR-008, F003-BR-007, F003-BR-012, F003-SC-002, F003-AC-05, F003-AC-09. Deps: T001.

- [X] T004 Add site-free contract cases for complete/partial range admission, Singles special index, caps, unsupported settings and no fallback in `custom_apps/led_planning/led_planning/tests/test_release_sources.py`; these mocks do not constitute database proof. Refs: F003-FR-004, F003-FR-006, F003-FR-007, F003-BR-007, F003-BR-008, F003-SC-002, F003-AC-09, F003-AC-10. Deps: T003.

- [X] T005 Implement new service-only `custom_apps/led_planning/led_planning/led_planning/doctype/led_operational_release/led_operational_release.json` and controller per `data-model.md`: `OperationalRelease.company`, `OperationalRelease.revision`, `OperationalRelease.state`, `OperationalRelease.active_run`, `OperationalRelease.decision_digest`, `OperationalRelease.scope_json`, `OperationalRelease.issued_manifest_json`, `OperationalRelease.activated_by`, `OperationalRelease.activated_at`, `OperationalRelease.history_json`. Do not backfill active authority or alter old run JSON. Refs: F003-FR-001, F003-FR-005, F003-FR-007, F003-FR-012, F003-BR-006, F003-BR-012, F003-AC-06, F003-AC-10, F003-AC-15. Deps: T003.

- [X] T006 Implement internal write intent and scoped read/query/transition guards in `custom_apps/led_planning/led_planning/services/release_control.py`, new DocType controller/metadata and `custom_apps/led_planning/led_planning/hooks.py`; only new control read access, no changes to old native DocPerm or existing role grants. Refs: F003-FR-005, F003-FR-008, F003-FR-012, F003-BR-006, F003-BR-012, F003-AC-06, F003-AC-11, F003-AC-15. Deps: T005.

- [X] T007 Implement bounded whole-index writer fence, deterministic lock order, original-writer cleanup and default-off admission in `custom_apps/led_planning/led_planning/services/release_sources.py`; exact complete ranges/lock lifetime follow `contracts/source-consistency.md`. Refs: F003-FR-004, F003-FR-006, F003-FR-007, F003-BR-007, F003-BR-008, F003-SC-002, F003-AC-05, F003-AC-08, F003-AC-09, F003-AC-10. Deps: T003, T004, T006.

- [X] T008 Integrate one private nonnested proof-reader/writer context in `custom_apps/led_planning/led_planning/services/release_control.py`, `material_procurement.py`, `mts_delta.py` and `mts_access.py`: avoid old RR/cache reads, reader relocking/self-block, and current-transaction staged-state loss without widening source permissions. Refs: F003-FR-004, F003-FR-007, F003-FR-008, F003-BR-007, F003-BR-008, F003-SC-002, F003-AC-05, F003-AC-09, F003-AC-10, F003-AC-11. Deps: T007.

- [X] T009 Add isolated upgrade/default-disabled/recovery and no-old-record-backfill cases to `custom_apps/led_planning/led_planning/tests/feature003_site.py`, guarded by feature003_isolation; execute only after separate isolated migration/test authorization. Refs: F003-FR-005, F003-FR-013, F003-FR-014, F003-BR-006, F003-BR-012, F003-SC-005, F003-AC-06, F003-AC-15. Deps: T002, T005, T006.

## Phase 3 — US1 canonical Draft/Claim integrity

- [X] T010 [P] [US1] Add meaningful finite/whole/native-precision, purchase-default, false Box/Nos equivalence and post-native-validation cases in `custom_apps/led_planning/led_planning/tests/test_stock_quantity.py`. Refs: F003-FR-002, F003-FR-003, F003-BR-001, F003-BR-002, F003-SC-001, F003-AC-01, F003-AC-02. Deps: T008.

- [X] T011 [US1] Implement shared canonical verifier in `custom_apps/led_planning/led_planning/services/stock_quantity.py`, using native row precision/whole-UOM validation before and after insert; unrepresentable reviewed quantities require review, no global epsilon. Refs: F003-FR-002, F003-FR-003, F003-BR-001, F003-BR-002, F003-SC-001, F003-AC-01, F003-AC-02. Deps: T010.

- [X] T012 [US1] Route both MRP Run `_store_recommendation_draft` and `custom_apps/led_planning/led_planning/services/mts_delta.py:create_draft` through canonical Stock UOM/factor-1 insertion and native verification; use `_native_is_live` stock-unit proof in `replenishment.py`, never mutate historical native data to normalize it. Refs: F003-FR-002, F003-FR-003, F003-FR-007, F003-BR-001, F003-BR-002, F003-BR-009, F003-SC-001, F003-AC-01, F003-AC-02, F003-AC-04, F003-AC-10. Deps: T008, T011.

- [X] T013 [US1] Constrain canonical exact readable reuse/liveness in `custom_apps/led_planning/led_planning/led_planning/doctype/led_mrp_run/led_mrp_run.py` and `services/replenishment.py`; add permission/hidden-link/amendment negatives in existing `tests/test_mrp_readonly_reuse.py`; inspection creates no native/Claim/history replacement. Refs: F003-FR-003, F003-FR-006, F003-FR-008, F003-FR-012, F003-BR-002, F003-BR-008, F003-BR-009, F003-SC-001, F003-AC-01, F003-AC-03, F003-AC-04, F003-AC-11. Deps: T012.

- [X] T014 [US1] Implement and, only under separately authorized isolated API window, run actual native MR quantity/UOM/fault cases in `custom_apps/led_planning/led_planning/tests/feature003_site.py`; compare native precision and independent post-rollback document counts. Refs: F003-FR-002, F003-FR-003, F003-FR-007, F003-FR-014, F003-BR-001, F003-BR-002, F003-BR-012, F003-SC-001, F003-AC-01, F003-AC-02, F003-AC-03, F003-AC-04, F003-AC-10. Deps: T002, T009, T012, T013.

## Phase 4 — US2 current operational release

- [X] T015 [P] [US2] Add authority/identity/digest/terminal-transition/unsupported-mode unit cases in `custom_apps/led_planning/led_planning/tests/test_release_control.py`; mock source changes independently and include stale revision and warehouse-subset/demand-ID bypass. Refs: F003-FR-001, F003-FR-004, F003-FR-005, F003-FR-006, F003-BR-003, F003-BR-004, F003-BR-005, F003-BR-006, F003-SC-002, F003-AC-05, F003-AC-06, F003-AC-07, F003-AC-08. Deps: T008.

- [X] T016 [US2] Implement activation/status and terminal-only successor conservation in `custom_apps/led_planning/led_planning/services/release_control.py` and scoped wrappers in `api.py`; preserve prior Claim/native identities and reject unresolved/unmanaged obligations without resetting authority. Refs: F003-FR-001, F003-FR-004, F003-FR-005, F003-FR-009, F003-FR-012, F003-BR-003, F003-BR-004, F003-BR-005, F003-BR-006, F003-BR-009, F003-SC-002, F003-AC-05, F003-AC-06, F003-AC-07, F003-AC-12. Deps: T013, T015.

- [X] T017 [US2] Implement complete active-domain material normalization and issued coverage/staged manifest in `custom_apps/led_planning/led_planning/services/release_control.py`, reusing MM/MTS/lineage services; implement `data-model.md`: `IssuedObligation.obligation_key`, `IssuedObligation.recommendation_index`, `IssuedObligation.stock_qty`, `IssuedObligation.stock_uom`, `IssuedObligation.claim`, `IssuedObligation.material_request`, `IssuedObligation.material_request_item`, `IssuedObligation.batch_key`. Unknown self-output or external lifecycle evolution requires replan/review. Refs: F003-FR-004, F003-FR-005, F003-FR-006, F003-FR-009, F003-FR-012, F003-BR-003, F003-BR-004, F003-BR-005, F003-BR-006, F003-SC-002, F003-AC-05, F003-AC-06, F003-AC-07, F003-AC-08, F003-AC-12. Deps: T008, T016.

- [X] T018 [US2] Bind existing review actions in `custom_apps/led_planning/led_planning/led_planning/doctype/led_mrp_run/led_mrp_run.py` to operational material terms per `data-model.md`: `ReviewBinding.release_revision`, `ReviewBinding.decision_digest`, `ReviewBinding.obligation_key`. New epoch/changed material proof requires renewed human review; old evidence stays readable. Refs: F003-FR-004, F003-FR-005, F003-FR-008, F003-FR-012, F003-BR-003, F003-BR-004, F003-BR-006, F003-SC-002, F003-AC-05, F003-AC-06, F003-AC-11. Deps: T016, T017.

- [X] T019 [US2] Guard all creating controller/service routes in `custom_apps/led_planning/led_planning/led_planning/doctype/led_mrp_run/led_mrp_run.py`, `services/material_generation.py`, `mts_delta.py` and `replenishment.py`; require private proof admission and reject generic/Snapshot/Linked Plan or unsupported states rather than fall through. Refs: F003-FR-001, F003-FR-004, F003-FR-005, F003-FR-006, F003-FR-008, F003-FR-013, F003-BR-003, F003-BR-004, F003-BR-006, F003-BR-007, F003-SC-002, F003-AC-05, F003-AC-06, F003-AC-07, F003-AC-08, F003-AC-11. Deps: T012, T017, T018.

- [X] T020 [US2] Implement atomic selected-batch Draft/Claim/allocation/review/manifest coordination in `custom_apps/led_planning/led_planning/services/release_control.py` and existing creators; account earlier staged rows, reject nested invocation, preserve exact committed retry and abort whole transaction on any later failure. Refs: F003-FR-006, F003-FR-007, F003-FR-012, F003-BR-005, F003-BR-007, F003-BR-008, F003-SC-002, F003-SC-003, F003-AC-07, F003-AC-08, F003-AC-10. Deps: T019.

- [X] T021 [US2] Add scoped MRP Run manager activation and What-if/Operational/stale/review/unavailable labels to `custom_apps/led_planning/led_planning/led_planning/doctype/led_mrp_run/led_mrp_run.js`; native persistent controls, no technical hashes/proof or protected run disclosure in normal view. Refs: F003-FR-001, F003-FR-004, F003-FR-005, F003-FR-008, F003-FR-012, F003-BR-003, F003-BR-006, F003-SC-002, F003-AC-05, F003-AC-06, F003-AC-11. Deps: T018, T020.

- [X] T022 [US2] Add real direct-route, role revocation, missing native Create, denied Company/one Warehouse/item/source, read-only retry and hidden-history API cases to `custom_apps/led_planning/led_planning/tests/feature003_site.py`; run only under isolated authorization. Refs: F003-FR-001, F003-FR-003, F003-FR-005, F003-FR-008, F003-FR-012, F003-BR-006, F003-BR-008, F003-BR-009, F003-SC-002, F003-AC-03, F003-AC-04, F003-AC-06, F003-AC-11. Deps: T002, T020, T021.

- [X] T023 [US2] Build deterministic barrier/independent-session harness in `custom_apps/led_planning/led_planning/tests/feature003_concurrency.py` for both native/custom commit orders, empty/new rows, Singles, different Companies and callback lifetime; require isolation guard, no timing-sleep proof. Refs: F003-FR-004, F003-FR-006, F003-FR-007, F003-FR-014, F003-BR-007, F003-BR-008, F003-BR-012, F003-SC-002, F003-AC-06, F003-AC-07, F003-AC-08, F003-AC-09, F003-AC-10. Deps: T002, T007, T020.

- [X] T024 [US2] After separate isolated native-write authorization, run full range/gap/new-demand/SRE-direct/BOM/config/permission/receipt-Bin/native-writer and competing MM/MTS release proof through `custom_apps/led_planning/led_planning/tests/feature003_concurrency.py`; failure leaves exact deployment profile disabled. Refs: F003-FR-004, F003-FR-006, F003-FR-007, F003-FR-008, F003-FR-014, F003-BR-005, F003-BR-006, F003-BR-007, F003-BR-008, F003-BR-012, F003-SC-002, F003-AC-05, F003-AC-06, F003-AC-07, F003-AC-08, F003-AC-09. Deps: T022, T023.

- [X] T025 [US2] Implement and run isolated old-RR-view, staged-batch/nesting, fault-after-native/Claim/review/manifest, deadlock/timeout and lost-response cases in `custom_apps/led_planning/led_planning/tests/feature003_site.py` and concurrency harness, only within its approved window. Refs: F003-FR-006, F003-FR-007, F003-FR-012, F003-FR-014, F003-BR-007, F003-BR-008, F003-BR-012, F003-SC-003, F003-AC-03, F003-AC-08, F003-AC-09, F003-AC-10. Deps: T020, T023.

## Phase 5 — US3 scenario containment

- [X] T026 [P] [US3] Define containment instead of proxy-correctness assertions in `custom_apps/led_planning/led_planning/tests/test_execution.py` and isolated API tests: blocked calculation before simulate/save, historical warning, unchanged result bytes and retained comparator behavior. Refs: F003-FR-010, F003-FR-011, F003-FR-013, F003-BR-010, F003-BR-011, F003-SC-004, F003-AC-13, F003-AC-14. Deps: T008.

- [X] T027 [US3] Block public API calculate_scenario and Scenario.calculate before engine/save in `custom_apps/led_planning/led_planning/api.py` and `led_planning/doctype/led_production_scenario/led_production_scenario.py`; no stored result migration, no engine/frozen-source edit. Refs: F003-FR-010, F003-FR-011, F003-BR-010, F003-SC-004, F003-AC-13. Deps: T026.

- [X] T028 [US3] Replace unsupported coarse actions/KPI statements with historical warning and existing permission-scoped Production Control link in `custom_apps/led_planning/led_planning/led_planning/doctype/led_production_scenario/led_production_scenario.js` and MRP Run JS; keep original authorized evidence and comparator limits. Refs: F003-FR-010, F003-FR-011, F003-FR-013, F003-BR-010, F003-BR-011, F003-SC-004, F003-AC-13, F003-AC-14. Deps: T021, T027.

## Phase 6 — US4 isolated native proof

- [X] T029 [US4] Prepare the additive same-dataset/native BOM-level consumption and quantity conservation manifest in `specs/003-planning-integrity-execution-readiness/quickstart.md` and proposed `custom_apps/led_planning/led_planning/tests/feature003_native.py`; fixture writes only after separate owner/site/window authorization. Refs: F003-FR-009, F003-FR-013, F003-FR-014, F003-BR-005, F003-BR-009, F003-BR-012, F003-SC-005, F003-AC-12, F003-AC-15. Deps: T002, T020.

- [X] T030 [US4] Implement guarded Forecast/MRP/review/Claim/MR-to-PO/PR and Manufacture-MR-to-WO/Job-Card/stock lineage/replan cases in `custom_apps/led_planning/led_planning/tests/feature003_native.py`, reusing existing purchase/completed/rolling fixtures; exact native child and ledger evidence, conservative partial/return outcomes. Refs: F003-FR-009, F003-FR-013, F003-FR-014, F003-BR-005, F003-BR-009, F003-BR-012, F003-SC-005, F003-AC-12, F003-AC-15. Deps: T029.

- [X] T031 [US4] After explicit isolated migration/recovery/fixture authorization, execute schema/default-disabled and restoration rehearsal using `custom_apps/led_planning/led_planning/tests/feature003_site.py`; retain protected old-record/role/certification/research before/after hashes in feature evidence. Refs: F003-FR-005, F003-FR-013, F003-FR-014, F003-BR-006, F003-BR-012, F003-SC-005, F003-AC-15. Deps: T002, T009, T030.

- [X] T032 [US4] After separately authorized native posting window, execute `custom_apps/led_planning/led_planning/tests/feature003_native.py` for AC12, including receipt/completion replan and blocked unresolved successor; record actual counts, source/site/profile/dataset IDs in feature quickstart evidence. Refs: F003-FR-009, F003-FR-013, F003-FR-014, F003-BR-005, F003-BR-009, F003-BR-012, F003-SC-005, F003-AC-12, F003-AC-15. Deps: T014, T024, T025, T031.

## Phase 7 — Regression and human acceptance

- [X] T033 Run impact-appropriate unchanged-input Forecast/MM/MTS/reuse/capacity/Node and permission regressions from `custom_apps/led_planning/led_planning/tests/` with safety-verified environment; no frozen experiment reruns or mirroring tests. Refs: F003-FR-002, F003-FR-003, F003-FR-004, F003-FR-008, F003-FR-010, F003-FR-011, F003-FR-013, F003-BR-001, F003-BR-002, F003-BR-010, F003-BR-011, F003-BR-012, F003-SC-004, F003-AC-01, F003-AC-02, F003-AC-03, F003-AC-05, F003-AC-11, F003-AC-13, F003-AC-14, F003-AC-15. Deps: T022, T025, T028.

- [X] T034 Document operational authority, failure/mode/quantity/scenario boundaries and new control read rights in `docs/MM_PP_PLANNING.md`, `docs/ROLE_PERMISSIONS.md` and app README; preserve accepted BPMN/native handoff and old 120-row matrix history. Refs: F003-FR-001, F003-FR-003, F003-FR-005, F003-FR-008, F003-FR-010, F003-FR-011, F003-FR-012, F003-FR-013, F003-BR-006, F003-BR-009, F003-BR-010, F003-BR-012, F003-AC-06, F003-AC-11, F003-AC-13, F003-AC-14, F003-AC-15. Deps: T028.

- [X] T035 Compare source, existing native/Forecast/MRP/Scenario/certified/frozen and old role/Custom DocPerm evidence via `specs/003-planning-integrity-execution-readiness/quickstart.md`; no old-record rewrite or implied permission grant. Refs: F003-FR-011, F003-FR-013, F003-FR-014, F003-BR-010, F003-BR-012, F003-SC-004, F003-SC-005, F003-AC-13, F003-AC-15. Deps: T031, T032, T033.

- [X] T036 Complete requirement/task/test/AC outcomes in `specs/003-planning-integrity-execution-readiness/traceability.md` and consolidated evidence with exact commands/counts/unrun checks; no critical skipped race/native case is passed or enabled by checklist generation. Refs: F003-FR-012, F003-FR-013, F003-FR-014, F003-BR-007, F003-BR-012, F003-SC-005, F003-AC-09, F003-AC-12, F003-AC-15. Deps: T032, T033, T034, T035.

- [X] T037 Submit `specs/003-planning-integrity-execution-readiness/checklists/integrity.md` and implementation evidence for human acceptance; retain unapproved markers and disabled profile until separate deployment/enablement authorization. No automatic commit/push/merge. Refs: F003-FR-014, F003-BR-012, F003-SC-005, F003-AC-09, F003-AC-12, F003-AC-15. Deps: T036.

## Dependencies and implementation strategy

T001 is a human design/implementation gate, not completed by generating this file. T002 implements future safety guard; it does not authorize a site. T003–T009 establish disabled control/fences. US1 (T010–T014) proves canonical quantity/reuse; US2 (T015–T025) proves operational release and actual source consistency. US3 (T026–T028) can start after the foundation alongside quantity/control work, but its MRP JS edits wait for T021. US4 (T029–T032) cannot execute native/migration fixtures until explicit site/window approval; final production readiness is gated on real proof.

**Independent story evidence:** US1 AC01–04/11; US2 AC05–11; US3 AC13–14; US4 AC12/15. Story unit tests can be developed independently at their prerequisite points; creating endpoints stay disabled until integrated US1+US2 proof passes. A partial MVP may contain scenario containment and canonical proof, but it cannot advertise operational release readiness without source fences/authority/concurrency evidence.

**Parallel examples:** after T008, T010 (`tests/test_stock_quantity.py`), T015 (`tests/test_release_control.py`) and T026 (`tests/test_execution.py`) can be owned separately. T012/T013/T018/T019 share MRP/replenishment files and are sequential. T022/T025/T031 share site harness and must not be edited concurrently. Native test execution must never overlap an unrelated fixture/migration window.

**Escalation/stop:** unavailable proof, unknown source dependency or failing race test leaves mode disabled. Preserve approved business scope; report new material design conflicts instead of adding a stock-allocation engine or broad native hooks. Permission, migration, native test and deployment gates are independent of feature/checklist state.

## Phase 8: Convergence

- [X] T038 CRITICAL Build and execute deterministic independent-session competing operational releases for the approved ten-unit shared-stock case, equal/different obligations and quantities, overlapping scopes, different Companies and MM-versus-MTS; prove bounded native coverage, both commit orders and exact retries per F003-FR-004/006, F003-SC-002, F003-AC-07/08 and T023/T024 (missing).

- [X] T039 CRITICAL Execute actual creating-route races against native demand/reservation/BOM/default/UOM/config/permission and PR/Bin/SLE changes, including previously absent matching rows, original-writer controller reads and both commit orders; bind the complete result and contention measurements to the final runtime/source/schema profile per F003-FR-004/007, F003-AC-05/09 and T024 (partial).

- [X] T040 Complete native API/persona revocation and denied Company/one Warehouse/Item/source/target cases, including cache state before and after fencing, hidden native histories and unchanged old permission grants; retain the proved no-Create read-only reuse and persisted-scope protections per F003-FR-008/013, F003-AC-03/04/11 and T022 (partial).

- [X] T041 Complete deterministic coordinator deadlock/timeout, nested/staged invocation and cross-key retry cases with independent post-rollback counts and full named-lock/callback cleanup; rerun the existing four fault points and incremental/mixed batches after the final lock, cache, scope and persisted-storage guards per F003-FR-006/007/012, F003-AC-08/10 and T025 (partial).

- [X] T042 Complete same-dataset partial-receipt replanning and supported/blocked return/amendment/submitted-delta cases, preserving terminal-only conservation; replay the complete creating/native chain on the final source attestation with correctly scoped Planner-generated input, exact child/SLE conservation and ordinary native roles, while retaining the genuine hidden-ledger source denial per F003-FR-009/013/014, F003-SC-005, F003-AC-12/15, plan: supported/blocked modes and T030/T032 (partial).
