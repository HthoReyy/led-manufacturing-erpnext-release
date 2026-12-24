# Tasks: Demand Forecast Generation & Evaluation

**Input**: Business-approved [spec.md](spec.md), approved [plan.md](plan.md), [data-model.md](data-model.md), [contracts](contracts/feature01-interfaces.md), and [quickstart.md](quickstart.md).  
**Business approval evidence**: Human owner instruction of 2026-11-30, recorded in `spec.md`.  
**Design approval**: Owner approved K01, Technical Design, source implementation and site-free pure unit tests on 2026-12-01. Database operations require separate approval.  
**Tests**: Required by approved scope and Constitution. All write-based tests, including non-posting fixture/permission/evaluation/Version tests, require an explicitly confirmed authorized disposable site. Migration rehearsal, transaction integration, separately approved pilot, target deployment/migration and separately approved full import are distinct gates.  
**Current progress, 2026-12-05**: T001–T040 checked. [Explicit owner acceptance](acceptance.md#final-owner-decision-and-convergence) is recorded.  
**Correction revision:** TD01–TD05, 2026-12-01. Task IDs T001–T040 remain stable. Deps describe source authoring unless execution is explicitly named. Forward references are intentional and the graph remains acyclic. Test authoring grants no test-execution permission. See the execution record in [quickstart.md](quickstart.md).

## Phase 1: Setup and approval preconditions

**Goal:** Establish the approved design and safe target environment before any implementation or posting.

- [x] T001 Record the human Design Approval decision and reviewed revision in `specs/001-demand-forecast-evaluation/plan.md`; block every implementation task until approved. Deps: human review; refs FR-039, Constitution IV; evidence: signed decision.  Require a separate explicit implementation authorization after the recorded human Design Approval; neither this task nor checklist state grants it.
- [x] T002 Re-audit effective roles, Custom DocPerm, User Permissions, Company/Item/Sales Order source access, masters, stock settings, and isolated-test-site identity in `specs/001-demand-forecast-evaluation/quickstart.md`. Deps: T001; refs FR-024, FR-033, FR-036, AS-039; evidence: scoped read-only audit.  Inventory effective native/custom read/write paths, full-source scope, installed SO hooks, Server Scripts, notifications, webhooks, workflow/assignment/automation/search rules, outbound sinks and auto-commit modes read-only; identify the exact disposable test site without assuming lmd.localhost is isolated.
- [x] T003 Establish implementation/test command and evidence log in `specs/001-demand-forecast-evaluation/quickstart.md`, with frozen EXP-01/02/03 hash baseline and backup/restore plan. Deps: T002; refs FR-028, FR-039, BR-012/BR-019; evidence: environment and hash record.  Record explicit owner authorization for that exact disposable site and allowed schema/fixture/native-transaction test writes, backup/files, successful isolated restore rehearsal, approved test commands and fail-closed site-identity guard. Site-free pure tests use no DB/site bootstrap; all write suites stay blocked until T015 migration rehearsal passes.

## Phase 2: Foundational historical dataset, import, extraction, and MM/MTS safety

**Goal:** Certify only successfully Closed ERPNext history and prevent it from becoming operational open demand. This phase implements the controlled dataset capability, the D01-E exception, and shared nullable Version metadata needed by later Draft Save.

- [x] T004 [P] Add pure fixed-seed/positive-day/zero-day/quantity/hash and tampered-date Merkle-proof tests in `custom_apps/led_planning/led_planning/tests/test_feature01_pure.py`. Deps: T001; refs FR-002, FR-032, BR-015, AS-031, SC-009; evidence: repeatable 2024-01-01–2027-06-30 outputs and fail-before-import proof checks.  Include canonical date-derived Merkle index/depth/tree size/zero-vector/malformed proof bounds; run only site-free pure cases under the implementation gate.
- [x] T005 Implement private manifest preparation, canonical schema/hash version, date leaves/proofs, and immutable owner-approved root in `custom_apps/led_planning/led_planning/tools/historical_demand_dataset.py`, reusing `engine/synthetic_demand.py` without changing frozen research. Deps: T004; refs FR-002, FR-032, BR-015, AS-031; evidence: T004 and manifest/root review.  Use only standard hashlib/json/decimal/datetime for canonical Merkle v1; stage no future payloads in site Files/logs/queues, and never expose generator/manifest access from forecasting APIs.
- [x] T006 Define restricted registry DocType/controller in `custom_apps/led_planning/led_planning/led_planning/doctype/led_historical_demand_dataset/led_historical_demand_dataset.json` and `custom_apps/led_planning/led_planning/led_planning/doctype/led_historical_demand_dataset/led_historical_demand_dataset.py`, citing `data-model.md` LED Historical Demand Dataset.dataset_version, LED Historical Demand Dataset.company, LED Historical Demand Dataset.scope_json, LED Historical Demand Dataset.registration_authorization_ref, LED Historical Demand Dataset.cutoff_authorization_ref, LED Historical Demand Dataset.synthetic_customer, LED Historical Demand Dataset.start_date, LED Historical Demand Dataset.end_date, LED Historical Demand Dataset.seed, LED Historical Demand Dataset.generator_version, LED Historical Demand Dataset.config_sha256, LED Historical Demand Dataset.manifest_sha256, LED Historical Demand Dataset.manifest_merkle_root, LED Historical Demand Dataset.authorized_cutoff, LED Historical Demand Dataset.verified_through, LED Historical Demand Dataset.import_generation, LED Historical Demand Dataset.certified_prefix_sha256. Deps: T001; refs FR-002, FR-033, FR-035, FR-037; evidence: schema/permission tests and migration review.  Enforce service-only registration, identity immutability from registration, separate owner-policy-bound cutoff and certificate-only coverage; deny generic create/update/delete/rename/import in controller guards and permission hooks.
- [x] T007 Define standalone date-evidence DocType/controller and scoped uniqueness/indexes in `custom_apps/led_planning/led_planning/led_planning/doctype/led_historical_day_evidence/led_historical_day_evidence.json` and `custom_apps/led_planning/led_planning/led_planning/doctype/led_historical_day_evidence/led_historical_day_evidence.py`, citing `data-model.md` LED Historical Day Evidence.dataset, LED Historical Day Evidence.demand_date, LED Historical Day Evidence.historical_order_id, LED Historical Day Evidence.sales_order, LED Historical Day Evidence.expected_day_sha256, LED Historical Day Evidence.manifest_leaf_sha256, LED Historical Day Evidence.actual_day_sha256, LED Historical Day Evidence.order_payload_sha256, LED Historical Day Evidence.actual_totals_json, LED Historical Day Evidence.verified_at. Deps: T006; refs FR-033, FR-035, FR-037, AS-027/AS-034; evidence: duplicate/zero-date tests.  Enforce certificate-service-only insertion after proof/native reconciliation, immutable and undeletable evidence, deterministic identity and current maintainer/source-scope raw reads; forbid generic REST/Data Import certification.
- [x] T008 Add idempotent app-owned migration/installation patch and preflight for two SO fields plus dedicated import role/DocPerm in `custom_apps/led_planning/led_planning/patches/feature01.py`, citing `data-model.md` Sales Order.custom_led_demand_dataset_ref and Sales Order.custom_led_historical_order_id; register migration in `custom_apps/led_planning/led_planning/patches.txt`. Deps: T006, T007, T016, T020; refs FR-024, FR-033, FR-037, AS-037/AS-039; evidence: blank-uniqueness/index collision and role-access rehearsal, no core edit.  Author complete installation ordering Dataset → Evidence/Evaluation → Version links → SO fields/indexes/role/DocPerm/permission hooks and private legacy cutover inventory/seals. Include hooks.py has_permission/permission_query_conditions for all four custom DocTypes and SO marker guards. This task authors migration, never executes it; runtime rehearsal is T015.
- [x] T009 [P] Add maintainer, forged-marker, tampered-day Merkle proof, permission-negative, rollback, duplicate, reservation-setting, and interrupted-import tests in `custom_apps/led_planning/led_planning/tests/test_historical_import.py`. Deps: T008; refs FR-024, FR-033, FR-036–039, AS-032–AS-039; evidence: invalid proof fails before SO creation and failed closure never certifies/commits Submitted-only history.  Author four fault cases: after insert/before submit, after submit/before close, after close/before evidence, and evidence insertion/during coverage advancement (including registry mutation). Assert fresh-connection full rollback of SO/children/Bin/SRE/evidence/coverage/generation/prefix/ledger/downstream plus no escaped jobs/outbound/search-index effects and clean retry. Author policy/root/cutoff forgery and evidence edit/delete/rename negatives; execute only at T033 after T015.
- [x] T010 Implement named-maintainer preflight/dry-run/import-day/status service and endpoint in `custom_apps/led_planning/led_planning/services/historical_dataset.py` and `custom_apps/led_planning/led_planning/adapters/historical_import.py`, verifying day proof against approved root before one native per-date transaction with no intermediate commit. Deps: T005, T009; refs FR-033, FR-036–037, BR-016–017; evidence: T009 plus native lifecycle trace.  Add register and authorize_cutoff operations resolving an operator-installed private owner decision artifact bound to site/Company/named maintainer/root/cutoff; reject generic references as authority. Scoped server capabilities authorize exact controller writes without permission bypass. Assert native submit rights, reservation state, no unsupported links/DDL/intermediate commit/auto-commit/queued lifecycle and propagate exceptions for full request rollback.
- [x] T011 Add permission, certified-zero/missing, stock-UOM, cutoff, drift, and prefix-hash tests in `custom_apps/led_planning/led_planning/tests/test_historical_demand.py`. Deps: T008; refs FR-001, FR-006, FR-034–035, AS-001, AS-026–AS-029; evidence: same version/overlap observations, actual ERP row totals and denied-source failures.  Author full-source permission-revocation, native list/read/JSON/aggregate, marker-cleared/evidence-linked missing/cancelled/moved/changed-item and same-version drift cases; no unauthorized error detail.
- [x] T012 Implement shared permission-aware SO/Item reader and trusted-order verifier in `custom_apps/led_planning/led_planning/adapters/historical_demand.py`, citing `data-model.md` LED Historical Day Evidence.sales_order, LED Historical Day Evidence.order_payload_sha256, LED Historical Demand Dataset.verified_through. Deps: T010–T011; refs FR-001, FR-024, FR-034–035, BR-001/BR-003; evidence: T011 and no staged-quantity substitution.  Check all required parent SO/Item/Company/warehouse scope before internal protected-evidence reads; inventory evidence-linked and marker-bearing candidates before status/item/warehouse filters, then fail on invalid or removed members rather than silently omit them.
- [x] T013 [P] Add ordinary Closed, forged/reopened/incomplete history, forecast-consumption, warehouse, claim/allocation, and native-baseline regression cases in `custom_apps/led_planning/led_planning/tests/test_mts_historical.py`. Deps: T012; refs FR-038, BR-018, AS-036–AS-038, SC-012; evidence: both MM/MTS call paths and ordinary Needs Review.  Include renamed/deleted/marker-cleared, Company/item/warehouse-changed, cancelled and reopened certified member cases so both planning paths fail review instead of skipping candidates. Cases are authored here; DB execution waits for authorized disposable site and T015/T033.
- [x] T014 Apply only the verified-history exception after source-read checking in `custom_apps/led_planning/led_planning/adapters/mts.py:_sales_commitments`; preserve `adapters/material_planning.py` and existing MTS equations. Deps: T012–T013; refs FR-028, FR-038, BR-018, AS-036–AS-038; evidence: T013 and no double count.  Check evidence-linked membership before current lifecycle/item/warehouse filters can hide invalid history; generic source denial precedes hidden identifiers, and only exact trusted Closed members get zero commitments/consumption.
- [x] T015 Rehearse complete isolated Feature 01 schema/controller/cutover migration/restore and marker uniqueness fallback in `custom_apps/led_planning/led_planning/tests/test_feature01_migration.py` and `specs/001-demand-forecast-evaluation/quickstart.md`. Deps: T002, T003, T008, T014, T020, T029, T032; refs FR-033, FR-039, AS-035; evidence: rollback and ordinary SO compatibility.  Execute only on the T002/T003 confirmed disposable authorized site with verified backup/restore and test-site guard. Rehearse all linked DocTypes (especially Version.related_evaluation → Evaluation), hooks/DocPerm/indexes, private legacy inventory/seals, before/after old Approved reads/consumption and rollback/reapply. No tests execute on an unconfirmed or target site.
- [x] T016 Define shared nullable Forecast Version metadata fields before Draft Save in `custom_apps/led_planning/led_planning/led_planning/doctype/led_forecast_version/led_forecast_version.json`, citing `data-model.md` LED Forecast Version.requested_from, LED Forecast Version.requested_to, LED Forecast Version.dataset, LED Forecast Version.related_evaluation, LED Forecast Version.preview_id, LED Forecast Version.provenance_json, LED Forecast Version.legacy_seal, LED Forecast Version.approved_by, LED Forecast Version.approved_at, LED Forecast Version.fallback_ack_by, LED Forecast Version.fallback_ack_at. Deps: T006, T020; refs FR-020–023, FR-026–027; evidence: unique preview ID, nullable migration and legacy row-key compatibility.  All new schema fields remain nullable for legacy but new inserts require service provenance. Include migration-only legacy_seal identity binding, immutable Draft generated content and server-only audits; schema source precedes installation execution.

## Phase 3: User Story 1 — Compare Historical Methods (P1)

**Goal:** Retained, permission-scoped comparisons of all five methods on identical complete historical periods.  
**Independent Test:** Three eligible items, five methods, at least three valid periods, item metrics/charts, exclusions, fallback/provenance, and zero-valid/one-valid outcomes without a future Version.

### Tests for User Story 1

- [x] T017 [P] [US1] Add pure pairwise MAE/RMSE/percent-WAPE/signed-Bias, compatible-UOM pooling, period, zero/missing, target-score-change, and fallback tests in `custom_apps/led_planning/led_planning/tests/test_feature01_pure.py`. Deps: T001; refs FR-004–009, FR-018, AS-003–AS-007, AS-025, AS-041–042; evidence: exact formulas and common-pair comparison.  Pure tests distinguish full common-pair effective/mixed scores, pure-method label eligibility, true fallback and intentional recursive extension/counts without changing mathematics or dropping fallback observations.
- [x] T018 [US1] Add API/source permission, reuse, result immutability, no-valid/one-period, and failure-outcome tests in `custom_apps/led_planning/led_planning/tests/test_forecast_evaluation_access.py`. Deps: T012, T017; refs FR-011, FR-024, FR-030, FR-041, AS-008–AS-009/AS-045; evidence: negative roles and no restricted disclosure.  Include native REST/frappe.client/Data Import create/update/delete/rename, list/count/get_value/selected result_json, print/export/report/chart, post-revocation reads/shares and hidden-fingerprint reuse; all document-writing cases run only on authorized disposable site after T015.

### Implementation for User Story 1

- [x] T019 [US1] Implement pure complete-period orchestration and common-pair metrics in `custom_apps/led_planning/led_planning/engine/forecast_evaluation.py`, reusing `engine/operational_forecast.py` and existing math. Deps: T017; refs FR-003–010, FR-018, BR-002–005/BR-007; evidence: T017.
- [x] T020 [US1] Define immutable `LED Forecast Evaluation` DocType in `custom_apps/led_planning/led_planning/led_planning/doctype/led_forecast_evaluation/led_forecast_evaluation.json` and `custom_apps/led_planning/led_planning/led_planning/doctype/led_forecast_evaluation/led_forecast_evaluation.py`, citing `data-model.md` LED Forecast Evaluation.company, LED Forecast Evaluation.dataset, LED Forecast Evaluation.range_start, LED Forecast Evaluation.range_end, LED Forecast Evaluation.horizon, LED Forecast Evaluation.methods_json, LED Forecast Evaluation.fingerprint, LED Forecast Evaluation.result_json. Deps: T006; refs FR-011, FR-019, AS-008/AS-045; evidence: unique fingerprint and permission tests.  Define schema and controller guards independently of calculation implementation so T008/T016 can depend on it without a cycle; only evaluation service can create immutable Completed records. Deny generic update/delete/rename/import and enforce full-lineage native permissions; optional decision support has no approval lifecycle.
- [x] T021 [US1] Implement bounded synchronous evaluate/list/get service and permission-scoped reuse in `custom_apps/led_planning/led_planning/services/forecast_evaluation.py` and `custom_apps/led_planning/led_planning/adapters/forecast_evaluation.py`. Deps: T018–T020; refs FR-003–011, FR-024, FR-030, FR-041; evidence: T017–T018 and source-prefix/target provenance.  Reauthorize complete retained lineage before every result/chart/page/reuse disclosure; mixed effective scores cannot be labeled pure, and fallback counts/extension spans are explicit. Use bounded preauthorized native-list candidate IDs before counts/pagination.
- [x] T022 [US1] Build Forecast Evaluation Desk Page with item metrics, compatible pooled values, charts, exclusions, fallback, progress/empty/error states in `custom_apps/led_planning/led_planning/led_planning/page/forecast_evaluation/forecast_evaluation.js` and its page metadata. Deps: T021; refs FR-010–011, FR-030–031, BR-014, AS-002/AS-007–AS-009; evidence: scoped UI acceptance and readable UOMs.

## Phase 4: User Story 2 — Generate and Preview Future Demand (P1)

**Goal:** Latest verified common Origin, non-persistent preview, and idempotent reviewed Draft save without a mandatory evaluation.  
**Independent Test:** Preview and save without evaluation; valid full coverage Origin+1–To, stale/tampered/concurrent Save denial, optional compatible reference, no operational document.

### Tests for User Story 2

- [x] T023 [P] [US2] Add latest-common-Origin, authorized cutoff/as-of, 366-day, continuous coverage, method extension/fallback, and optional-reference tests in `custom_apps/led_planning/led_planning/tests/test_feature01_boundaries.py`. Deps: T012, T021; refs FR-012–019, BR-006, AS-010–AS-018/AS-029/AS-043; evidence: no future staged leakage or silent backdating.
- [x] T024 [US2] Add signed-token tamper/expiry/stale-prefix, permission-negative, identical retry, concurrent Save, and explicit-new-Version tests in `custom_apps/led_planning/led_planning/tests/test_forecast_preview_save.py`. Deps: T023; refs FR-017, FR-024, FR-029, FR-041, AS-013/AS-044/AS-046; evidence: server-only rows and exact reviewed digest.  Add native insert/Data Import/copy/backdated-new-record/blank-provenance/forged legacy seal, client flags, Draft JSON/calibration/provenance mutation, forged audit/status and inaccessible reused Version negatives. Exercise used-preview retry after approval/expiry without content/state overwrite; unused expired token cannot insert.

### Implementation for User Story 2

- [x] T025 [US2] Replace moving synthetic history with `adapters/historical_demand.py` in `custom_apps/led_planning/led_planning/adapters/forecast_generation.py`, preserving `engine/operational_forecast.py` and the five methods. Deps: T023; refs FR-001, FR-012–016, FR-028, AS-011–AS-015; evidence: T023 and unchanged 28-day/recursive behavior.  Retire or route legacy generate_version(save=True) through reviewed preview/Save; it cannot retain a one-call insert or synthetic-history bypass. Preserve legitimate existing Approved consumption and note this explicit compatibility restriction.
- [x] T026 [US2] Implement signed non-persistent preview, compatible-evaluation selection, locked revalidation/recompute, and idempotent Draft Save in `custom_apps/led_planning/led_planning/services/forecast_version.py` and `custom_apps/led_planning/led_planning/adapters/forecast_generation.py`. Deps: T016, T024–T025; refs FR-016–019, FR-024, FR-029, FR-041, BR-008–009; evidence: T024 and no client quantity trust.  Enforce native before_insert/before_validate/update-after-submit/lifecycle guards plus private exact-content Save capability, required sealed provenance and immutable generated Draft content. Bind optional evaluation into preview; edits need re-preview. Revalidate signature/identity/current rights before reuse disclosure, durable provenance after preview expiry, and reject client rows/audits/legacy classification.
- [x] T027 [US2] Build Generate Forecast Desk Page with Company/items/From/To/method, auto Origin, requested/full coverage, UOM tables/charts, fallback and stale-preview feedback in `custom_apps/led_planning/led_planning/led_planning/page/generate_forecast/generate_forecast.js` and its page metadata. Deps: T026; refs FR-012–018, FR-031, BR-014, AS-010–AS-018; evidence: UI acceptance without raw JSON primary view.

## Phase 5: User Story 3 — Review and Use Forecast Versions (P1)

**Goal:** Reviewable legacy-compatible Versions with backend manager approval and Approved-only MM/MTS handoff.  
**Independent Test:** Demand Planner direct API approval denied, manager fallback acknowledgment audited, legacy Versions readable, and Approved daily rows unchanged for MM/MTS.

### Tests for User Story 3

- [x] T028 [P] [US3] Add direct document/API approval denial, fallback acknowledgment, Approved immutability, optional metadata, legacy and MM/MTS contract tests in `custom_apps/led_planning/led_planning/tests/test_forecast_version_feature01.py`. Deps: T016, T026; refs FR-020–028, AS-019–AS-024/AS-030, SC-006–007; evidence: negative roles and legacy row compatibility.  Include server-issued approval/fallback audits, manager direct-status-write denial, new missing/invalid durable provenance approval/consumption denial, sealed legacy Approved consumption, legacy Draft regeneration conflict and no timestamp/missing-field legacy exemption. Build legacy scenarios from an authorized pre-cutover fixture/restore inventory, never a post-cutover bypass for tests.

### Implementation for User Story 3

- [x] T029 [US3] Enforce manager-only Draft→Approved, source rights, explicit fallback acknowledgment, audit, and new-field immutability in `custom_apps/led_planning/led_planning/led_planning/doctype/led_forecast_version/led_forecast_version.py` and `custom_apps/led_planning/led_planning/services/forecast_version.py`. Deps: T016, T028; refs FR-022–024, BR-010/BR-013, AS-019/AS-023; evidence: T028 direct API negatives.  Explicit approval action alone creates manager/time audit under lock and valid durable provenance; native generic audit/status changes fail even for managers. Preserve guarded Approved→Superseded, reject unsupported docstatus transitions/deletion/rename, and check current source scope on every native read/write.
- [x] T030 [US3] Improve Version list/form daily charts, source/evaluation links, fallback/approval audit and legacy unavailable states in `custom_apps/led_planning/led_planning/led_planning/doctype/led_forecast_version/led_forecast_version.js` and `custom_apps/led_planning/led_planning/led_planning/workspace/led_planning/led_planning.json`. Deps: T029; refs FR-020–021, FR-025/FR-027, AS-020/AS-022; evidence: role-scoped UI review.
- [x] T031 [US3] Revalidate `adapters/forecast.py:demands_from_version` and both `adapters/material_planning.py`/`adapters/mts.py` consumers against new and legacy Approved Versions in `custom_apps/led_planning/led_planning/tests/test_forecast_consumption_feature01.py`; change adapters only if an approved contract defect is found. Deps: T016, T029–T030; refs FR-026–028, BR-011–012, AS-021–AS-024/AS-030; evidence: same-company, coverage, stale, source, claim/allocation regressions.  New-record provenance and source-trust failure blocks consumption; sealed legacy Approved records retain existing row/stale/coverage semantics without invented source lineage. Any adapter change is limited to those approved integrity/authorization checks, not equations.

## Phase 6: Cross-cutting integration and documentation

- [x] T032 Add cross-feature permission and concurrency negatives for evaluation, generation, import, source read, forged marker, and direct approval in `custom_apps/led_planning/led_planning/tests/test_feature01_security.py`. Deps: T014, T021, T026, T029; refs FR-024, FR-033, FR-038, FR-041, AS-023/AS-037/AS-039; evidence: backend denial without disclosure.  Cover all four DocTypes native list/read/selected JSON/create/update/delete/rename/import, source revocation/share/reuse, charts/indirect JSON, Company/Item/whole-SO scope, client flags, forged owner/root/cutoff/evidence, every SO-marker mutation and private-capability leakage. Register/test permission_query_conditions plus has_permission; deny generic report/export/search paths until equivalent scope is proven. Author suites now; execute at T033 only.
- [x] T033 Run site-free pure suites, then explicitly authorized disposable-site document/permission and native transaction integration suites; measure bounded 1,277-day/three-item/five-method DB, persistence, and paged-UI workload, recording command/environment/pass/fail/skip and unrun checks in `specs/001-demand-forecast-evaluation/quickstart.md`. Deps: T015–T032; refs FR-028–031, SC-001–015; evidence: reproducible report, no invented end-to-end latency or EXP-01/02/03 mutation.  Separate site-free pure command results from all DB-writing suites. T015 plus T002/T003 written site/operation authorization, restored baseline and identity guard are mandatory before fixture/permission/Evaluation/Version or native-SO transaction tests. Run the four rollback positions via real request completion/fresh connection, inventory callbacks/outbound/search effects, and stop on any atomicity failure. This integration evidence does not grant the separately authorized pilot or target deployment/import.
- [x] T034 Reconcile manager approval in `INTEGRATED/01_INTEGRATED_OVERVIEW.bpmn`, `INTEGRATED/02_INTEGRATED_FORECAST_TO_MR_DRAFT.bpmn`, `docs/ROLE_PERMISSIONS.md`, `docs/MM_PP_PLANNING.md`, and relevant `docs/project-context/` files, preserving other approved logic. Deps: T029 and separate Implementation Approval; refs FR-023, AS-047, C07; evidence: BPMN/role-document review.
- [x] T035 Review migration order, existing-site rollback, DocType/Custom Field indexes, evaluation/Version access, UI navigation, and report labeling in `specs/001-demand-forecast-evaluation/quickstart.md`. Deps: T002, T003, T008, T016, T020, T030, T034; refs FR-033, FR-039–040, BR-019–020; evidence: deployment checklist and synthetic-not-revenue presentation.  Prepare target-specific deployment checklist: all linked schemas/controller hooks, private owner policy, legacy inventory, exact release/Company/site, permission-negative read verification, database/files backup, verified restore and responsible rollback operator. No target migration is performed here.

## Phase 7: Separately authorized pilot and import gates

- [x] T036 Obtain explicit owner pilot authorization, confirm isolated site and verified restore, and record baseline snapshots in `specs/001-demand-forecast-evaluation/quickstart.md`. Deps: T033–T035; refs FR-039, BR-019, AS-035; evidence: approval/site/backup record; **blocks T037**.  This is a separate tiny-pilot authorization after integration evidence; prior disposable-site test authorization does not imply pilot authorization.
- [x] T037 Execute the tiny isolated-site multi-item/zero/future and failed-close pilot through `custom_apps/led_planning/led_planning/tools/historical_demand_dataset.py`, recording SO/Bin/SRE/SLE/GL/downstream/Production Plan/MM/MTS before-after and retry/interruption evidence in `specs/001-demand-forecast-evaluation/quickstart.md`. Deps: T036; refs FR-034–039, AS-031–AS-040, SC-009–012; evidence: pass or stop-full-import report.  Recheck all four fault positions and no escaped side effects on the separately approved pilot site; record stock/downstream/native-candidate/MM/MTS results. Failure blocks target deployment/full import and requires review, never silent certificate repair.
- [x] T038 Prepare and execute separately authorized target deployment/migration, verify permissions/recovery, then request separate full-import authorization in `specs/001-demand-forecast-evaluation/quickstart.md`. Deps: T035, T037 pass plus explicit target deployment authorization, then separate full-import decision; refs FR-037/FR-039, BR-019; evidence: recorded owner decision; **blocks T039**.  Execute sequential internal gates: (1) obtain explicit owner deployment/migration authorization for exact lmd.localhost release/Company, prepare database/files backup, verified recovery, maintenance isolation and rollback owner; (2) only then migrate target schema/controller/permission changes, verify all links/indexes, effective Company/Item/SO/native/custom rights and legacy Approved compatibility without importing transactions; (3) submit successful target checks plus isolated pilot/evidence/root/cutoff for a separate owner full historical import decision. Any missing approval/failed check blocks T039; no write-based target smoke test is implied.
- [x] T039 Only after explicit `lmd.localhost` import authorization, run bounded cutoff import/resume via `custom_apps/led_planning/led_planning/tools/historical_demand_dataset.py` and reconcile each batch in `specs/001-demand-forecast-evaluation/quickstart.md`. Deps: T038 successful target deployment/permission checks and explicit full-import approval; refs FR-032–039, AS-032–AS-039, SC-009–012; evidence: no duplicate/drift/future exposure, exact totals and stock effects.  Requires successful target backup/migration/permission/rollback preparation and a separate explicit full historical dataset import decision from T038; cutoff/root/site/Company must match private owner policy. Implementation, disposable-site tests or pilot approval cannot substitute.
- [x] T040 Present final FR/BR/AS/SC trace, commands/pass/fail/skip, operational and native-baseline outcomes, limitations, and human acceptance request in `specs/001-demand-forecast-evaluation/quickstart.md`. Deps: T033, T037, and T039 if authorized; refs FR-001–041, BR-001–020, AS-001–047, SC-001–015; evidence: [acceptance package and explicit owner decision](acceptance.md#final-owner-decision-and-convergence), 2026-12-05 UTC.  Distinguish design review, implemented/tested, deployed, piloted and imported outcomes. If deployment/import remains unauthorized, report it unrun and retain that gate; do not claim full-import acceptance.

## Dependencies and execution order

`T001` records human Design Approval **and separate implementation authorization**. T002/T003 define current permissions, exact disposable site, operation-specific write authorization, backup/verified restore, test-site guard and evidence. Neither authoring tests nor a `bench run-tests` command grants permission to write.

**Corrected schema source order (intentional forward dependencies):** T006 Dataset → T007 Evidence and T020 Evaluation → T016 Version links → T008 installation patch/roles/permission hooks. T020 does not depend on T018 or historical-reader implementation. T016 does not depend on T008. This removes the Evaluation-link migration gap without a cycle. T009/T011 and later tests are **authored** against contracts; they do not have to execute/pass before implementation exists. T010/T012/T014 complete history and MM/MTS controls; T019/T021, T025/T026 and T029 complete evaluation, Save and approval. Generation remains usable with zero Evaluation records, though its optional Link schema exists.

**Execution gates:** site-free pure tests may run after implementation authorization; T015 complete migration/legacy-seal rehearsal executes only after T002/T003 authorization and the schemas/controllers/hooks (through T032) are ready. T033 runs write integration only after T015 passes on that same confirmed authorized disposable site. Its authorization explicitly includes native transaction/fault tests; non-posting fixture/permission/Version tests also require this site. T035 prepares target deployment/rollback. T033 completes isolated end-to-end evidence from Quickstart §Isolated end-to-end evidence before requesting pilot/target progression. T036 separately authorizes the isolated tiny pilot; T037 executes it. T038 first obtains target deployment authorization, backs up/prepares rollback, migrates lmd.localhost, verifies effective permissions/links/legacy compatibility, and only then obtains the distinct full-import decision. T039 requires both successful target deployment and explicit full-import approval. T040 reports unrun gates honestly. Runtime and site-operation tasks remain gated.

| Stage | Tasks | Authority and required evidence |
|---|---|---|
| Design and implementation | T001 | Human decisions, no automatic approval |
| Site-free pure verification | T004/T017 and pure cases, results T033 | Implementation authorization; no site/DB bootstrap or writes |
| Disposable migration rehearsal | T002/T003 → T015 | Confirmed named disposable site; explicit schema/fixture/write scope; database/files backup and successful restore; all linked DocTypes and guards |
| Write integration, including native transactions | Authored T009/T011/T013/T018/T024/T028/T031/T032; executed T033 | T015 pass plus exact test-site/native-transaction authorization and identity guard; all four rollback faults and source/permission negatives |
| Separately authorized tiny pilot | T036 → T037 | New owner pilot decision and isolated recovery baseline; failed pilot stops target progression |
| Target deployment/migration | T035 → T038 first stages | Separate explicit lmd.localhost deployment decision; fresh backup/verified restore/rollback, migrate, effective permission/link/legacy checks; no target transaction tests assumed |
| Full historical dataset import | T038 final decision → T039 | Separate owner site/Company/root/cutoff import approval after successful pilot/deployment/evidence review |

**Parallel authoring examples:** After T001, T004 pure generator tests and T006 schema/controller definition can be authored independently. T007 and T020 use separate directories after T006. T017 pure metric tests can be authored before source readers because they use explicit in-memory inputs. Do not parallelize site mutations, approval gates or operations sharing one test site's schema/state. `[P]` marks source work only, not permission to run tests.

**Incremental delivery:** Source work establishes certified history and unchanged operational planning, independent evaluation decision support, reviewed generation/Save and manager-governed Versions. Rehearsal and integration follow the fully linked protected schema; pilot, target deployment and full import retain separate owner decisions. No generation record is required for an Evaluation, and no Evaluation record is required for a Version.

## Requirement-to-task-to-test traceability

| Requirement family | Implementing task(s) | Test/evidence task(s) |
|---|---|---|
| Dataset identity/import/extraction FR-001–002, FR-032–037; BR-001, BR-015–017; AS-026–034 | T005–T008, T010, T012 | T004, T009, T011, T015, T037, T039 |
| MM/MTS separation FR-038–040, BR-018–020, AS-035–040 | T014, T035 | T013, T032, T037 |
| Evaluation FR-003–011, FR-018, FR-030–031, FR-041; BR-002–005/BR-007/BR-014; AS-001–009/AS-025/AS-041–042 | T019–T022 | T017–T018, T033, T040 |
| Generation FR-012–019, FR-029/FR-031/FR-041; BR-006/BR-008–009; AS-010–018/AS-029/AS-043–046 | T025–T027 | T023–T024, T033, T040 |
| Version/authorization FR-020–028; BR-010–013; AS-019–024/AS-030/AS-047 | T016, T029–T030, T034 | T028, T031–T033, T040 |
| Success criteria SC-001–015 | T005–T035 | T004, T009, T011, T013, T017–T018, T023–T024, T028, T031–T033, T037, T040 |


## Source Implementation Review status — 2026-12-01

T001 records the owner approval. T004–T008, T010, T012, T014, T016–T017, T019–T023, T025–T027 and T029–T030 are complete at source or site-free test level. T008 records the patch source. T015 records its future execution.

- T002–T003 and T015 require a confirmed, authorized disposable site. The site-free command and recovery prerequisites are recorded in quickstart.md.
- T009/T011/T024/T028/T031/T032 have partial site-free coverage. Dedicated live permission, lifecycle, concurrent request, rollback and MM/MTS cases remain open. T013/T018 remain open.
- T033 has a passing site-free portion. The write integration and workload evidence remain open.
- T034 completed under the owner’s explicit SI03 authorization. XML, references and unchanged sequence flows were checked.
- T035–T040 remain open. Source Implementation Review precedes authorization for disposable-site migration and test writes. Pilot, target deployment and full import retain their separate decisions.

### Focused SI follow-up — 2026-12-01

- SI01/SI02 source and contract corrections are complete. Exact-horizon and optional-reference access pure tests pass.
- T002 read-only Bench/site inventory is complete. T003 has a proposed disposable identity, isolation, backup/restore and commands. Both remain open until that site exists, identity and fixture permissions are verified, and the owner grants exact write scope.
- T009/T011/T013/T018/T024/T028/T031/T032 now have a guarded 13-case request suite in `led_planning/tests/feature01_site_suite.py`. Its fixture manifest and the runtime evidence remain open. See quickstart.md for coverage and remaining cases.
- T033 pure portion has 33 passing tests. T015 and T033 site execution remain blocked at the owner authorization gate. T034 is checked. T035–T040 are unchanged.

### Completed isolated Test Bench rehearsal — 2026-12-01

- T002/T003 passed for the authorized T015 scope. The main Bench uses the pinned baseline. The reusable Test Bench uses its own localhost MariaDB/Redis Unix sockets and schema-only account. The runbook records permissions, backup and restore evidence, exact commands and the main mapping rollback.
- T015 passed migration, restore and reapplication against two genuine pre-cutover Versions. The final cutover inventory matches the first and Approved conversion still returns 84 daily rows.
- T033 remains open and separately gated. Its site request suite did not run. Final site-free regressions passed 33/33. Pilot, target deployment and import remain outside this authorization.

## T033 R01–R05 checkpoint — 2026-12-01

- R01 concurrent Save: source correction and same-Version retry regression passed; visible unauthorized records still deny.
- R02 populated native search: authorized positive/unscoped negative passed; populated-index import rollback unrun.
- R03 local outbound sinks: commit/rollback callbacks passed; importer-triggered sinks unrun.
- R04 native receipt and partial/full delivery: ledger and stock effects observed; both planners conservatively returned Needs Review after delivery. Site claim/allocation fixtures unrun; 26 site-free regressions passed.
- R05 browser: manual UAT checklist recorded in quickstart; actual browser run pending.
- T033 remains unchecked. T035 remains checked. T036 and T037 remain blocked.

## T033 backend closure / R05 handoff — 2026-12-01

- R02 passed: actual importer post-submit rollback against nine active native search rows left fresh-connection database/index/Redis queue snapshots identical. The one escaped pre-commit queue defect was corrected in the certified import path and retested; clean commit indexed the order once.
- R03 passed: the actual importer produced zero local notification/webhook events on rollback and exactly one of each on commit, under socket-only outbound isolation.
- R04 passed: one real MTS run created an approved native MR and claim, allocation assign was idempotent, native MR cancellation released the allocation, and the next Preview counted no cancelled coverage. Ordinary open/partial/full SO and native receipt/delivery ledger checks passed; forecast consumption was 3→3→3 against outstanding 3→2→0 without duplicate allocation. Both MM and MTS consumed the unchanged Approved legacy Version. The conservative manager-approved timestamp guard remains intact.
- Affected site-free regressions: 59 passed, 0 failed, 0 skipped. Backend evidence commands and records are in quickstart.md and the Test Bench `evidence/` directory.
- R05 remains pending: owner-run actual browser Desk acceptance. A loopback-only, site-guarded listener and executable manual checklist are prepared in quickstart.md. No listener/browser test was executed. **T033 stays unchecked; T035 stays checked; T036 pilot gate stays closed.**


## Post-UAT integration review checkpoint — 2026-12-02

Owner-reported Manual UAT now records 12/12 Version UI, 20/20 functional and 7/7
security/legacy PASS, plus Evaluation/Generate UI acceptance. These overlapping checks
are manual reports and supersede the prior pending-browser status; no automation is claimed.

No task is newly checked: **26 checked / 14 unchecked**. Consolidated test functions,
execution evidence and remaining requirements are mapped in quickstart.md and
[post-uat-review.md](post-uat-review.md). Planned dedicated test filenames were consolidated,
not waived. T009/T011/T013/T018/T024/T028/T031/T032 remain partial for their explicit gaps.

The current affected site-free regression passes 65/65 after six policy/scope/role tests.
Additional compatibility verification executes 36 cases with 35 PASS and one ERROR in
`test_mts_guards.MTSAdapterGuardTests.test_unreserved_sales_lines_use_stock_units_and_row_identity`:
the old MTS mock does not isolate the new shared historical reader's Frappe DB dependency.
This triggered the owner's mandatory stop. No test fix, further regression or site write
was attempted after observing the error.

T008 now includes source-only roles prerequisites (`before_install`/`before_migrate`) and
fresh-install adjunct execution (`after_sync`) through the existing patch. T015 remains a
historical completed rehearsal, not proof of the revised hooks. T035 remains completed
readiness documentation, not deployment approval. Revised lifecycle rehearsal, full mandatory
security/rollback evidence, regression repair and final source synchronization/audit remain.
The active reviewed-source manifest is unchanged and archived; the candidate inventory is
not a final synchronized manifest. **T033 is not eligible for acceptance.** T036–T040 and
reviewer-owned checklist marks remain untouched; no pilot, target migration/import or
convergence was executed. See the review for the exact proposed authorized next procedure.


## Regression-stop follow-up — 2026-12-02

The exact MTS unit error was reproduced and its fixture corrected, retaining the real historical
reader and all business assertions. Current compatibility is 36/36 PASS; the required affected
suite is 65/65 PASS and expanded suite 70/70 PASS after five focused pure additions.

Seven mandatory native cases were authored in the existing request suite. The guarded 18-case
selection stopped at request 02 PASS / request 03 ERROR: the retained delivered R04 ordinary order
requires a forecast cutoff absent from that old fixture. Sixteen scheduled cases, including new
21–26, were not reached; separate case 27 was not invoked. No second fix or production guard change
followed. Current matrix, exact commands and evidence are in quickstart.md / post-uat-review.md.

No task is newly checked: **26 checked / 14 unchecked**. T009/T011/T013/T018/T024/T028/T031/T032
remain partial; T033 remains open for this new fixture stop, unexecuted native coverage and
prohibited lifecycle rehearsal. Existing T015/T035 meanings and reviewer-owned marks are retained.
Six candidate files are synchronized with 215 matching source hashes; the active reviewed-source
manifest remains unchanged and candidate status is not acceptance. Frozen data matches 36 baseline
hashes plus 29 specific manifest checks. No migration/install/restore/pilot/main-site write/target
operation, commit/push/merge or convergence occurred. Lifecycle rehearsal is not ready to proceed.


## Native fixture stabilization — 2026-12-02

Case 03 now uses the genuine persisted sealed-legacy creation cutoff and independently identified
native open SO; positive → missing-cutoff negative → positive repeat passed without reset. A full
28-case precondition matrix classifies users/scope/lifecycle/chronology/stock/effects/retry and
restored-checkpoint requirements in fixture-preconditions.md. Fresh per-test Draft, current stock
planning date and valid changed JSON/filter inputs correct confirmed fixture assumptions only.
Production logic remains unchanged; existing native transaction dates/history are preserved.

Final pure 70/70 and compatibility 36/36 PASS. Across phased native executions, 25 distinct cases
PASS, case 27 FAILS, and cases 01/17 skip for prohibited checkpoint restore. All seven previously
unexecuted native cases ran: 21–26 PASS; 27 found a genuine approved API-contract mismatch:
caller-supplied audit arguments are discarded by Frappe dispatch and return HTTP 200 instead of
required rejection. The protected record remained unchanged. Execution stopped without a production
fix. Detailed per-command counts/runtimes, diagnostics and updated mandatory matrix are in
post-uat-review.md/quickstart.md; this is not a single all-green suite.

No task newly checked: **26 checked / 14 unchecked**. T009/T011/T013/T018/T024/T028/T031/T032 remain
partial; T028/T032 now have a confirmed failing reject-audit contract probe. T033 remains open and
the candidate is not ready for lifecycle rehearsal. Existing T015/T035 historical meanings and
reviewer marks are unchanged. All 215 candidate source hashes match; accepted manifest is unchanged.
Frozen baseline 36 + specific manifest checks 29 PASS. No migration/install/restore/pilot/target
operation, main mapping change, commit/push/merge or convergence ran.

## Accelerated functional completion — 2026-12-02

Case 01 and 17 checkpoint evidence now includes successful rollback, exact retry and scoped
native effects. The migration command and navigation/application synchronization passed. Native
role creation set the import-maintainer's Desk flag to 1. That discrepancy and the unavailable
native fresh-install checkpoint leave lifecycle acceptance open. The historical T015 result
stands. The owner-approved Manual UAT remains accepted. Save classification B is deferred
pending documented acceptance of the contract exception.

Progress remains **26 checked / 14 unchecked**. T009, T011, T013, T018, T024, T028, T031 and
T032 retain their named outstanding requirements. T033 awaits resolution or an explicit owner
exception for mandatory gaps. T036 and T037 are gated. See the
[acceptance matrix and conditional authorization request](post-uat-review.md#t033-acceptance-and-remaining-decisions).

## Accelerated T033 closure — 2026-12-02

T009, T011, T013, T018, T024, T028, T031, T032 and T033 are complete under the current
upgrade-release scope. The focused native checks live in the existing guarded
`led_planning.tests.feature01_site_suite` and complement valid prior site-free, Manual UAT
and native evidence. The [closure coverage matrix](post-uat-review.md#mandatory-coverage-reconciliation)
maps each task to its closing evidence.

Two owner-approved exceptions apply to this release. Save may discard prohibited extra
arguments under the classification-B response exception. Existing-app upgrade is the
deployment scope, so native fresh-install verification was deferred and stays unverified.
Neither exception is counted as a passing test.

**35 checked / 5 unchecked.** T036–T040 retain their distinct approval and execution gates.
The [prepared bounded pilot request](post-uat-review.md#prepared-t036t037-pilot-authorization)
awaits authorization. Reviewer-owned checklists retain their prior status.

## T036/T037 bounded pilot — 2026-12-02

T036 and T037 are complete for the owner-approved isolated scope. The verified backup,
four native faults, five certified zero days, one two-line Closed pilot SO, cutoff denial,
retry/duplicate checks, planning comparisons and exact UAT recovery are linked in the
[pilot disposition](post-uat-review.md#t036t037-bounded-pilot--2026-12-02). The accepted Save
response and deferred fresh-install exceptions carry forward.

**37 checked / 3 unchecked.** T038 awaits the
[prepared main-site deployment authorization](post-uat-review.md#prepared-t038-main-site-deployment-authorization).
T039 and T040 remain open.

## T038 main-site deployment — 2026-12-02

T038 deployment, target integrity checks, verified recovery and the separate owner request
are complete. The exact candidate is live on `lmd.localhost`. Existing business and stock
records, role assignments and legacy Approved compatibility passed. The accepted Save
response-contract and fresh-install exceptions carry forward. Historical import was not executed.

**38 checked / 2 unchecked.** T039 is gated by the
[prepared official import authorization](post-uat-review.md#prepared-t039-official-historical-import-authorization).
T040 remains open.

## T039 official import

T039 passed under the owner-approved cutoff and exact pinned manifest. All 54 batches,
expected totals, read-only coverage/forecast checks, native demand exclusion, permanent
business integrity and credential revocation are recorded in the
[official import evidence](post-uat-review.md#t039-official-historical-import).

**T039 checkpoint: 39 checked / 1 unchecked.** The final decision is recorded below.

## T040 final acceptance — 2026-12-05

The owner accepted the existing-app upgrade and certified dataset prefix through 2026-12-01 with the documented limitations. The [accepted trace and decision](acceptance.md#final-owner-decision-and-convergence) close T040. **40 of 40 tasks checked.**
