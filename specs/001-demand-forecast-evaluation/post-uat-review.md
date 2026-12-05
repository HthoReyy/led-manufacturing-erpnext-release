# Feature 01 post-UAT integration review — 2026-12-02

**Disposition: Save has a strict rejection defect without demonstrated protected data mutation. Checkpoint execution awaits owner authorization and the maintenance window. T033 remains open.**
The latest checkpoint is “Final API contract review and checkpoint preflight” below. Earlier sections retain their original execution evidence.
The owner-reported browser UAT is accepted as manual evidence. It does not close missing
mandatory automated scenarios or prove the new installation/migration hooks at runtime.
No task was newly checked. T036–T040 remain unexecuted and separately gated.

## Verified environment and source identity

- Repository `/workspace/development/lmd-bench/led-manufacturing-erpnext-release`, branch
  `001-demand-forecast-evaluation`, HEAD `d1cd2dc953451f12b64783ba7fe051dd1c3671c6`.
  `.specify/feature.json` selects `specs/001-demand-forecast-evaluation`. Existing tracked
  and untracked implementation changes were preserved; no Git mutation was performed.
- Main `lmd-bench/apps/led_planning` still resolves to
  `/workspace/development/lmd-main-baseline/d1cd2dc95345-x8uxns13/custom_apps/led_planning`.
  Main configuration identifies `lmd.localhost` / `_6210acf5fcea76c9` at `lmd-mariadb:3306`.
  No main-site connection, migration, transaction write or runtime-mapping change occurred.
- Existing Test Bench `/workspace/development/feature01-test-bench`, site
  `feature01-test.localhost`; app mapping `apps/led_planning` → `sources/reviewed`.
  Live identity was exactly `('led_feature01_test', 'led_feature01_test@localhost', 1)`.
  The principal's schema privileges list only `led_feature01_test`. MariaDB and Redis use
  private Unix sockets; scheduler is paused and mail muted. `runtime/no-network.py` rejected
  AF_INET/AF_INET6 sockets through inherited seccomp rules. No service was started or recreated.
- Installed Frappe 16.56.0 / ERPNext 16.54.0 / led_planning 0.1.0. Native checkout HEADs are
  `49789a1711d4dde2be9c6888efe35651465f4b64` and
  `495380b59c8701629f25089bd3807e6ddf7f26c6`, both clean at inspection.
- Read-only preflight observed 28 SO, 1 Dataset, 1,066 Day Evidence, 8 Evaluations,
  14 Versions, 1 Claim and 1 Allocation. The Feature 01 patch log exists. Workspace and
  Sidebar currently include both Forecast Evaluation and Generate Forecast. These counts
  identify the current UAT checkpoint; they are not an import or pilot execution result.
- Private T033 authorization and T015/outbound references exist and the request suite checks
  their exact site/database values. They were not copied into repository source. Stateful
  earlier import/fault scripts require their original checkpoint; no restore or rerun occurred.

Private execution evidence directory: `/workspace/development/feature01-test-bench/evidence/post-uat-20261202/`.
`environment.json`, `initial-status.txt`, `initial-repository-sha256.json`,
`initial-integrity.json`, `frappe-status.txt`, and `erpnext-status.txt` retain this inspection.

## Deployment findings and minimal source fixes

| Finding | Actual cause and evidence | Resolution / readiness |
|---|---|---|
| Workspace shortcuts absent after earlier migration | Pre-UAT source backup has the new shortcuts but `modified=2026-11-27 15:16:42.206475`; `workspace-before-uat-20261202-074008.json` has that same timestamp and only six old shortcuts. Installed `frappe/modules/import_file.py:import_file_by_path` skips non-DocType records when source modified is no newer than the DB. Changing JSON alone did not force import. | UAT source already advances the timestamp and includes eight shortcuts. Current DB includes all eight. Keep native sync; no forced reset/overwrite hook added. A newer site-owned record is intentionally preserved and must be reviewed for drift. |
| Sidebar lacked two Feature 01 pages | Separate module `sidebar/led_planning/led_planning.json` had no entries for the two Pages. Its old timestamp also matched the persisted Sidebar; Workspace shortcuts do not populate Sidebar items. | UAT source already adds both entries and advances its timestamp. Native `frappe/model/sync.py` imports both Workspace and Sidebar, including module-rooted Sidebar. Current DB matches the required destinations. |
| Workspace type absent | Pre-UAT source and DB have no `type`. Installed Workspace schema requires the Select field, default `Workspace`. Native `import_doc` sets `ignore_mandatory`, so standard import does not prove ordinary validation readiness. | UAT source explicitly contains `type: Workspace`; current DB agrees. No additional metadata write made. |
| Six missing LED roles | `DocType.make_module_and_roles` creates roles from DocPerm, not navigation `Has Role` rows. P01 separately creates all ten LED roles; Feature 01's patch creates only the import maintainer. The six navigation-only roles had no automatic install prerequisite. | Added `tools/rbac.py:create_missing_roles`, reused by P01 `apply`, `before_install`, and `before_migrate`. It inserts only absent roles, preserves existing settings and assigns no users or permissions. Pure additive/idempotency test passes. Native lifecycle execution remains unrun. |
| Fresh install skipped Feature 01 adjuncts | Installed `installer.install_app` syncs models and calls `set_all_patches_as_completed`; patch registration alone never executes Custom Fields/indexes/cutover on first install. | Added `after_sync = led_planning.patches.feature01.execute` for the native fresh-install lifecycle. Existing migrations retain the post-model-sync patch. No patch log reset or re-execution was attempted. Fresh-install/reapplication rehearsal remains required. |
| Test asset repair | Test Bench has copied manifests and its own materialized `sites/assets/led_planning`, while Frappe/ERPNext public assets link to shared native source. Both test manifests resolve every target. Generated app dist files differ from repository build output. | Treat this as Test Bench asset assembly. No app asset bootstrap/repair hook added, and generated dist files are not included in the source manifest. Main pinned baseline manifests currently reference missing LED CSS targets; this pre-existing mapping/build issue was observed read-only and left unchanged. |
| Forecast Version duplicated sections on refresh | Preserved prior JS calls `add_section(..., "feature01-forecast-detail")`; installed `public/js/frappe/form/dashboard.js:reset` removes `.custom` sections. The app-specific class escaped native cleanup. | UAT-fixed JS uses `custom feature01-forecast-detail`, removes prior app sections, disconnects observers/destroys charts and guards asynchronous Evaluation links by record/render identity. Owner reports refresh/navigation PASS; no browser automation was run here. |

The new hook source performs no unconditional navigation overwrite, permission matrix apply,
user-role assignment, forced import or destructive reset. Existing disabled roles remain disabled;
P01's full apply still reports incompatible role settings instead of enabling them silently.
Installation/schema operations are not run by these unit tests.

## Changes made in this work package

All paths below are relative to the repository; earlier implementation/UI edits are retained.

| Path | Change |
|---|---|
| `custom_apps/led_planning/led_planning/hooks.py` | Roles-only install/migrate prerequisites and native fresh-install `after_sync` adjunct hook. |
| `custom_apps/led_planning/led_planning/tools/rbac.py` | Extract additive roles-only creation; existing P01 apply reuses it and keeps its settings checks. |
| `custom_apps/led_planning/led_planning/tests/test_feature01_boundaries.py` | Four added site-free tests: roles, complete source scope, actor-bound intent cleanup, both SO-marker assignments/replacements/clearings. |
| `custom_apps/led_planning/led_planning/tests/test_feature01_history.py` | Two added site-free tests: private owner policy and immutable identity/manifest/root matching. |
| `AGENTS.md` | Project-wide UI/UX Definition of Done reference and operative rules. |
| `docs/project-context/UI_UX_REVIEW.md` | Owner-approved UI criteria and required review evidence. |
| `.specify/templates/overrides/checklist-template.md` | Reference the UI guide when presentation is affected; preserve reviewer ownership. |
| `specs/001-demand-forecast-evaluation/quickstart.md` | Current identity, Manual UAT, results, task matrix, readiness and stop status. |
| `specs/001-demand-forecast-evaluation/tasks.md` | Current evidence/gaps and unchanged task-marker disposition. |
| `specs/001-demand-forecast-evaluation/post-uat-review.md` | This technical review and detailed coverage matrix. |

The constitution and reviewer-owned checklists were not changed. The UI guide covers minimalist
business views, three-click access with required safety steps preserved, progressive disclosure,
native controls, persistent labels, guided selection, clear actions/errors, duplicate-free rendering,
pagination and role visibility backed by backend checks. No unrelated screen was redesigned.

## Owner-reported Manual UAT (received 2026-12-02)

The project owner reports **12/12 Forecast Version UI regression**, **20/20 functional
integration**, and **7/7 security/legacy** checks PASS on the isolated site. Forecast Evaluation
and Generate Forecast UI/functionality were also accepted. This is owner-reported Manual UAT;
no independent browser collection, screenshots, console/network capture or automation is claimed.
The 39 checks overlap and do not establish 39 distinct requirement coverage claims. Actual run
timestamps and actor/screenshot records were not supplied with this report.

- UI 12: one overview; refresh and navigation without duplicates; correct item/daily row counts;
  requested versus full coverage; chart/table; pagination; authorized native fields; planner
  approval denied; valid manager approval; independent Evaluation access; legacy readability.
- Functional TC-01–TC-20, all PASS: Preview, Quantity, Invalidation, Recalculate, Save Draft,
  Preview/Version Integrity, Immutability, Manager Review, Approval, Approval Audit, MM Company,
  MM Approved Version, MM Draft Restriction, MM Execution, Forecast Consumption, BOM Explosion,
  MTS Selection, MTS Execution, Inventory Coverage, Replenishment Proposal.
- SEC-01–SEC-07, all PASS: explicit fallback acknowledgment; independently authorized Version
  read without Evaluation disclosure; unscoped Evaluation, generation and Version denial;
  native List/Search/Print/Export denial; scoped legacy Approved read without invented lineage.
- Earlier Save Draft, Preview/Version Integrity and Preview Invalidation failures passed the
  subsequent owner manual retest. Their original causes are not established. Do not confuse
  those manual failures with the independently diagnosed automated concurrent-Save snapshot
  conflict or the dashboard cleanup defect.

## Coverage and test-file reconciliation

Planned dedicated filenames were consolidated into `tests/feature01_site_suite.py` (20 named
request cases), `test_feature01_pure.py`, `test_feature01_history.py`, and
`test_feature01_boundaries.py`, plus existing forecasting/MM/MTS regressions. Migration evidence
is in guarded Test Bench `runtime/rehearse.py`, not a repository `test_feature01_migration.py`.
R02/R03 and R04 use their named guarded runtime scripts. This mapping changes no acceptance rule.

Legend: **current** = executed during this review; **historical** = retained executed evidence
inspected; **source only** = assertions inspected without new execution; **gap** = no complete
mandatory assertion/execution found. All `test_NN_...` below belong to
`led_planning.tests.feature01_site_suite.Feature01Requests` unless another module is named.

| Task | Requirement / rule | Acceptance scenario | Actual function(s) | Execution evidence / result | Remaining gap |
|---|---|---|---|---|---|---|
| T009 | FR-033/036–039, BR-016–017 | AS-032–035/039: four rollback positions | `test_01_authorized_import_guards_rollback_and_retry` | Historical `t033-native-search-aware.log` 1/1; `t033-transaction-snapshots.jsonl` four byte-identical positive fault states from fresh connections | Full four-position run with populated search and configured importer sinks was not evidenced; original snapshots had zero search rows. |
| T009 | Same | Zero-only evidence/coverage rollback, retry | `test_17_zero_day_rollback_and_exact_retry` | Historical `t033-zero.log` 1/1; zero snapshot digest unchanged across two fault sites | Its `insert` fault is before Evidence insertion, despite the helper name `after_evidence`; coverage fault is after registry update. No current checkpoint replay. |
| T009 | Atomicity / no escaped effects | AS-035: jobs, native index, outbound effects | `runtime/r02r03-import.py` and `Feature01Requests.snapshot` | Historical `r02r03-fault-result.json`: HTTP 417, index 9→9, queue 0→0, equal `c710d115...` hashes, sinks 0 bytes. Clean commit reported once per sink. | R02/R03 injects post-submit only, with local after-commit callbacks; it is not proof of every installed Notification/Webhook configuration at every fault. |
| T009/T032 | FR-033/037 | AS-033/039: proof/policy/root/cutoff forgery | `test_01...`; `HistoricalDatasetTests.test_odd_tree_and_malformed_proof`; new `OwnerPolicyTests.test_owner_reference_requires_matching_private_policy_not_caller_assertions`, `test_owner_identity_and_manifest_root_cannot_be_replaced` | Historical invalid proof/manifest/reference rejection; current pure malformed proof, missing/malformed/revoked/mismatched policy and identity/root tests PASS | Reservation-setting negative and complete native API policy/evidence mutation matrix not independently executed. |
| T009/T032 | Locked certification / retry | AS-033: concurrent retry and cutoff | `test_01...`; `test_18_cutoff_and_exact_retry_race_preserves_certified_prefix` | Historical final fault pass and `t033-races-v2.log` 2/2 includes exact retry/cutoff race | Lost response/after-commit dispatch failure, interrupted intermediate state and changing-cutoff races beyond same-cutoff exact retry not fully covered. |
| T011 | FR-001/034–035, BR-001 | AS-026–029: actual stock-UOM, certified zero vs missing | `test_02_historical_quantities_cutoff_scope_and_zero`; `HistoryTests.test_certified_zero_is_not_inferred_from_missing_evidence` | Historical `t033-middle.log` test_02 PASS; current mocked zero/missing test PASS | Comprehensive native malformed source/zero certificate matrix not run here. |
| T011/T013 | FR-038, BR-018 | AS-036–038: revoked/drifted/deleted/moved source cannot disappear | `test_10_certified_membership_drift_is_not_silently_excluded`; `test_12_revoked_source_access_removes_retained_evaluation` | Historical `t033-middle.log` test_10/test_12 PASS; source has status/docstatus/stable-marker mutation and mocked verifier error | Missing/deleted, Company/Item/warehouse movement and both planner candidate paths are not all exercised; test_10 edits an in-memory SO, not a committed drift fixture. |
| T013 | FR-038/028, BR-018 | AS-036: trusted Closed exclusion; ordinary Closed compatibility | `test_03_mm_mts_history_and_ordinary_closed_order_regression`; `test_11_both_operational_planners_accept_approved_input` | Historical test_03 PASS; `t033-planners.log` 1/1; ordinary open included and incomplete Closed Needs Review | Expanded historical-member mutation cases through both planners remain. |
| T013/T031 | Existing native obligations and UOM | AS-038 / native baseline compatibility | `MTSAdapterGuardTests.test_unreserved_sales_lines_use_stock_units_and_row_identity` | **Current compatibility run ERROR**, `compatibility-pure.log`: unbound Frappe historical-reader dependency; 35 passed / 1 error | Stop condition. Existing mock patches `mts.frappe` only, while new shared `historical_demand` reads its own Frappe DB. Fix the harness without bypassing live source guards, then rerun. |
| T013/T031 | Claims/allocation/stock consumption | AS-021/038 | Existing `test_mts*`; `runtime/r04-lifecycle.py`, `r04-orders.py`, `r04-verify.py` | Current affected pure suite 65/65 includes prior 26 MTS cases and rolling settlement. Historical scripts show one active allocation, idempotent assign, release on native MR cancel; ordinary outstanding 3→2→0 and consumption 3→3→3 | Script scenarios were historical and not replayed. Complete changed-member planner matrix and compatibility failure remain. |
| T018 | FR-011/024/041 | AS-008–009/045: reuse, immutable result, no-valid/one-valid | `test_04_evaluation_reuse_pagination_and_denial`; `test_15_five_method_scores_complete_periods_and_exclusions` | Historical test_04 PASS; `t033-extra.log` test_15 PASS; current metrics/period tests PASS | Injected calculation/persistence failure must prove no partial Completed record; hidden-fingerprint reuse after rights change not asserted. |
| T018/T032 | Full retained-result access | AS-023: revocation, native surfaces | `test_08_native_reads_lists_and_direct_writes`; `test_09_native_privileged_user_cannot_forge_certificates_or_new_versions`; `test_12...`; `test_13_restricted_non_document_presentation`; `test_14_authorized_writer_data_import_cannot_bypass_controllers`; `test_19_rest_v2_and_selected_json_permissions` | Historical middle/presentation/extra/races logs show these named cases PASS; source reviewed | Native count/report and every all-four-DocType selected JSON/update/delete path with an otherwise authorized writer are not demonstrated by this subset. |
| T024 | FR-017/029/041 | AS-013/044/046: tamper, expiry, stale-source, concurrent/exact Save | `test_05_reviewed_save_concurrency_tamper_and_new_intent`; `ForecastBoundaryTests.test_preview_binds_actor_site_and_claims` | Historical `r01-save.log` 1/1; current signing test PASS. Expired unused token denied; committed expired retry reused; stale prefix is injected/mocked. | Changed live source rejection and retry after approval/hidden reuse not all exercised. |
| T024 | Server-only immutable Draft | AS-013/044: native creation, copy, client flags, backdating | `test_09...`; `test_14...`; `ForecastBoundaryTests.test_native_creation_requires_exact_scoped_intent`; new `SourceScopeBoundaryTests.test_service_intent_is_actor_bound_and_cleared_on_failure` | Historical duplicate-create/import denials; current exact-document/actor/cleanup tests PASS | Backdated blank-provenance/forged legacy-seal insert and every Draft calibration/provenance/status/audit mutation need explicit native/API negatives. |
| T024/T028 | FR-019, independent Evaluation | AS-017/023 | `test_06_manager_approval_and_independent_optional_access`; `test_16_optional_evaluation_exact_horizon_and_generation_without_it`; `ForecastBoundaryTests.test_native_scope_does_not_check_reference_and_api_masks_it` | Historical save-approval/extra logs PASS; current optional-reference tests PASS; owner SEC-02/UI-11 PASS | A Version does not grant Evaluation rights. Continue negative disclosure checks after any future lifecycle changes. |
| T028 | FR-022–024, BR-010/013 | AS-019: manager action, fallback, audit ownership | `test_06...`; `test_19...`; durable provenance boundary tests | Historical manager direct-status denial and server approver identity PASS; current seal/content tests PASS; owner SEC-01 and TC-09/10 PASS | Explicit all-audit-field mutation and new invalid/missing durable provenance approval/consumption matrices are incomplete. Source endpoint has no explicit supplied-audit-argument rejection; runtime extra-argument behavior needs review against the reject contract. |
| T028/T031 | FR-025–028, BR-011–012 | AS-021–024/030: legacy sealed Approved; terminal states | `test_07_approved_consumption_legacy_and_terminal_states`; `ForecastBoundaryTests.test_legacy_seal_is_bound_to_original_name_and_rows`; `rehearse.verify` | Historical save-approval PASS and T015 verify/restore/reapply evidence; current name/row seal tests PASS; owner SEC-07 PASS | Existing Approved compatibility evidenced; explicit old-Draft regeneration and forged-new legacy exemptions not fully covered live. No post-cutover legacy fixture was fabricated. |
| T031 | Same-company, coverage/stale/source checks | AS-021 | `test_07...`, `test_11...`, existing forecast/material-planning tests | Historical read snapshots; current compatibility suite has 35 passing cases and one MTS harness error | Do not count whole run as passing. Manager-approved Version can conservatively yield timestamp Needs Review; preserve this rule. |
| T032 | FR-024/033/038/041, BR-013 | AS-023/037/039: whole-source Company/Item/SO | New `SourceScopeBoundaryTests.test_scope_checks_company_selected_items_and_every_parent_order_line`; `test_12...` | Current pure checks deny Company, selected and nonselected Item, warehouse, parent SO, changed Company and restricted child fields; historical Company User Permission revocation PASS | Pure mocks do not replace native Item User Permission, mixed parent SO and DocShare/reuse integration tests. |
| T032 | Protected writes / markers | AS-037/039 | New `SourceScopeBoundaryTests.test_marker_assignment_replacement_and_clearing_require_private_intent`; `test_08...`, `test_09...` | Current both-marker set/replace/clear tests PASS; historical generic marker-set/share/rename denial PASS | Full marker changes under native submitted-order lifecycle and all four DocType write/action matrices still need execution. |
| T032 | Native read/list/search/print/export | AS-023, owner SEC-06 | `test_08...`, `test_13...`, `test_19...`, `test_20_populated_native_search_denies_unscoped_disclosure` | Historical `r02-search.log` 1/1; protected Evaluations absent in search; unscoped indexed SO hidden. Owner manual PASS | Generic print/export/report are intentionally denied until equivalent scope is proven. Existing surface subset is not a complete native API/action inventory. |
| T033 | FR-030–031, SC-002/013–014 | Bounded evaluation, page limits, common pairs | `runtime/t033-workload.py`; `test_15...`; `EvaluationTests` | Historical `t033-workload.json`: 1,277 dates/3 Items/5 methods, 27 valid periods, 11,340 detail rows, pages 200/140; 7.713s Evaluation, 0.098/0.097s pages, 0.266s 91-day Preview; current period/metric tests PASS | Host WSGI timings are not browser/target latency. Owner reports charts/pagination PASS; no automated page measurement here. |
| T033 | UI lifecycle and business handoff | AS-010–024/047 | Owner Manual UAT; current JS and native Dashboard source | Owner reports 12/12 + 20/20 + 7/7 overlapping checks PASS; three JS syntax checks PASS | No independent browser artifacts; this report does not invent them. Existing manual acceptance is retained. |
| T008/T015/T033 | Migration reproducibility | Linked schemas, roles, native fresh install, legacy | New `BootstrapBoundaryTests.test_role_prerequisite_is_additive_idempotent_and_preserves_site_settings`; existing `rehearse.verify` | Current roles-only mock PASS; historical T015 restore/reapply PASS **predates new hooks** | Native fresh-install hook and upgrade lifecycle need a separately approved rehearsal. Historical T015 cannot certify the new candidate unchanged. |

No unchecked test task is closed merely by shared-suite presence or by one overlapping Manual UAT
scenario. Full-source revocation/drift, malformed policy/proof and service-intent checks are now
stronger at pure-test level; their runtime limits remain explicit above.

## Actual commands and outcomes in this review

From repository root, with `b=/workspace/development/feature01-test-bench` and
`PYTHONDONTWRITEBYTECODE=1`, all pure suites used repository source first:

```sh
export PYTHONPATH="$PWD/custom_apps/led_planning:$b/apps/frappe:$b/apps/erpnext"
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" -m unittest \
  led_planning.tests.test_feature01_pure led_planning.tests.test_feature01_history \
  led_planning.tests.test_feature01_boundaries led_planning.tests.test_mts \
  led_planning.tests.test_mts_time_phased led_planning.tests.test_mts06_allocation_trace \
  led_planning.tests.test_mts09_closure led_planning.tests.test_mts_rolling_settlement
```

Initial result **59 passed, 0 failures/errors, 0 skipped, 0.116s** (`initial-pure.log`).
After six new tests: **65 passed, 0 failures/errors, 0 skipped, 0.109s** (`final-pure.log`).
The second run includes the first run's cases; these are not additive unique coverage totals.

The additional compatibility command was:

```sh
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" -m unittest \
  led_planning.tests.test_forecast led_planning.tests.test_reconciliation \
  led_planning.tests.test_operational_forecast led_planning.tests.test_material_planning \
  led_planning.tests.test_material_schedule led_planning.tests.test_forecast_explorer \
  led_planning.tests.test_mts_guards
```

**36 executed, 35 passed, 0 assertion failures, 1 error, 0 skipped, 0.273s**
(`compatibility-pure.log`). Root cause is the unmocked new historical-reader dependency in
`test_mts_guards.py:14`; the exception occurs before its stock-UOM/row-identity assertions.
This is a failing compatibility harness, not proof that native Sales Orders were read or
posted. It is still a mandatory regression stop. No attempted fix or subsequent tests ran.

Earlier in the same shell invocation, all app Python files were parsed with `ast.parse`
(**161 files**) and all JSON with `json.loads` (**35 files**, including both navigation files).
The invocation also ran the following checks; all three exited successfully:

```sh
node --check custom_apps/led_planning/led_planning/led_planning/page/forecast_evaluation/forecast_evaluation.js
node --check custom_apps/led_planning/led_planning/led_planning/page/generate_forecast/generate_forecast.js
node --check custom_apps/led_planning/led_planning/led_planning/doctype/led_forecast_version/led_forecast_version.js
```

Those syntax checks were already queued in the command that exposed the error. No additional
regression, request suite, browser, migration, restore, seed, native write or pilot was launched
after the error was observed. Test-used imports succeeded up to the described unbound DB call;
there was no claim that every module was independently imported.

Historical 19-case phased request-suite results and R01/R02 single-case successes are supported
by their logs, but are not a new all-green 20-case execution. `t033-middle.log` retains two earlier
failures and `t033-test01*.log` retains exploratory failures; later passing logs supersede the
specific retested cases, without deleting failures or inferring their causes for Manual UAT.

## Source integrity and manifest disposition

Before edits, 215 manifest-listed app source files matched between repository and reviewed
Test Bench except that the active manifest's five UAT-file hashes were stale; the five files
themselves matched. Four generated CSS/map dist files differ outside the reviewed source manifest.
`initial-integrity.json` records this distinction.

All **36 research files matched HEAD byte-for-byte** at inspection, including frozen sources,
manifests and retained EXP artifacts. `frozen-before.json` and `frozen-head-comparison.json`
record the complete set. No experiment/import/manifest-preparation operation wrote research data.
BPMN edits inspected were the existing owner-approved manager-approval reconciliation; this work
package made no BPMN change. Native Frappe/ERPNext source remained clean at inspection.

The stop occurred before final source synchronization and credential/artifact audit. Therefore:

- `evidence/reviewed-source.json` is **unchanged**, not a final candidate manifest.
- Its original bytes were preserved as `post-uat-20261202/reviewed-source.previous.json`.
- The repository candidate and reviewed Test Bench differ in hooks, rbac and the two new-test
  modules. `candidate-source.json` records repository hashes only; it is **not** a synchronized
  reviewed-source certificate. Candidate tests ran against repository source.
- Private test policy/tokens/approval files remain outside repository source. No credentials
  were deliberately copied. A complete final tracked/untracked credential/artifact audit and
  final source/research integrity checks remain unexecuted, so no blanket clean-source claim is made.

## Task disposition and required next operation

**26/40 task markers remain checked; 14 remain unchecked. No new completion marks.**
T009/T011/T013/T018/T024/T028/T031/T032 remain partial for the exact gaps in the matrix.
T033 remains unchecked because compatibility is failing, mandatory native security/fault evidence
is incomplete, new lifecycle hooks are unrehearsed, and final synchronized source integrity is open.
Existing T015/T035 marks retain their historical rehearsal/document-preparation meaning; they
are not new-candidate runtime certification. Reviewer-owned checklists remain untouched.

First next action is owner review of the stop: authorize continuation to correct the isolated
`test_mts_guards` fixture dependency, run its stock-UOM/row-identity case plus the 36-case
compatibility command and 65-case affected suites, and close the remaining source/API matrices.
Do not change operational code to make the old mock bypass native history checks.

The additional schema operation needed for new-hook verification is **one separately approved
migration rehearsal on this existing Test Bench**, not the main site:

```sh
b=/workspace/development/feature01-test-bench
cd "$b/sites"
"$b/runtime/site-bench" --site feature01-test.localhost backup --with-files
# Only after explicit operation-specific approval and verified recovery:
"$b/runtime/site-bench" --site feature01-test.localhost migrate --skip-search-index
```

Proposed procedure: stop the existing UAT listener under an approved maintenance window; record
identity and source manifests; verify database/public/private backup hashes and authorized
recovery; preserve custom roles, unrelated permissions, Workspace/Sidebar and all legacy digests;
synchronize only reviewed candidate source; recheck Unix sockets/no-network guard; run native
migration; verify role existence/no new assignments, unchanged unrelated settings, all links/indexes,
patch/cutover idempotence, legacy Approved consumption and permitted/denied native routes.
Ordinary repeated migrate will not replay an already-logged Feature 01 patch: do not delete its
Patch Log. Fresh-install `after_sync` cannot be proved by ordinary migrate; testing that path would
need an explicitly approved restore to the existing verified pre-install checkpoint (if suitable),
followed by native install and restoration to the UAT backup. Do not create/reinitialize a Bench/site.
If no suitable checkpoint exists, report fresh-install execution unverified and request an approved
alternative. No such restore or install is authorized or executed here.

A replay of importer faults requires separate approval for the exact existing pre-fault recovery
checkpoint, backup/restore and configured local sinks; the current imported dates cannot exercise
first-insert faults. Run all four faults and zero-only cases with fresh-connection business/index/
queue/sink comparisons and clean/exact retry, then restore the UAT checkpoint as approved.
These operations are test/recovery work only. Pilot T036/T037, target deployment T038, official
import T039, final acceptance T040 and `$speckit-converge` remain prohibited in this work package.


## Regression-stop follow-up — 2026-12-02 (latest checkpoint)

**The original compatibility stop is resolved. A new request-suite fixture error triggered a
mandatory stop. T033 remains open; lifecycle rehearsal is not ready to proceed.** This section
supersedes earlier compatibility, synchronization and integrity status while retaining the old
logs. The owner authorized fixture correction and existing disposable-site tests, explicitly
excluding migration/install, restore, new site/Bench, pilot, target deployment/import and convergence.

### Root cause and exact test-only changes

Before changes the individual test reproduced **1 error in 0.031s**:
`test_mts_guards.py:20` → `mts._sales_commitments:98` →
`historical_demand.review_commitments:64` → `frappe.db.table_exists` →
`frappe.utils.local._get_current_object` → `RuntimeError: object is not bound`.

Only the fixture in
`custom_apps/led_planning/led_planning/tests/test_mts_guards.py:test_unreserved_sales_lines_use_stock_units_and_row_identity`
was corrected. Both reader modules receive the same in-memory Frappe input: deployed evidence
schema and empty marked-order/Dataset inventories. The real historical reader runs and its
inventory calls are asserted. All original 20-stock-unit row identity and delivered/returned
rejection assertions remain. There is no unconditional historical-reader success stub or site
bootstrap. The corrected individual case passed.

Four test files changed in this package, all under `custom_apps/led_planning/led_planning/tests/`:

| File | Functions changed or added |
|---|---|
| `test_mts_guards.py` | Existing `MTSAdapterGuardTests.test_unreserved_sales_lines_use_stock_units_and_row_identity` fixture correction. |
| `test_feature01_history.py` | New `HistoricalMembershipTests.test_evidence_members_survive_filters_and_invalid_members_block_shared_planners`, `test_unknown_markers_and_unreadable_members_never_grant_an_exception`, `test_import_preflight_rejects_reservation_and_autocommit_settings`. |
| `test_feature01_boundaries.py` | New `EvaluationFailureTests.test_calculation_and_persistence_errors_do_not_return_completed_results`, `test_new_provenance_and_source_revocation_gate_consumption`. |
| `feature01_site_suite.py` | New `Feature01Requests.test_21_authorized_native_mutation_matrix_preserves_protected_records`, `test_22_all_protected_native_counts_selected_json_and_link_search`, `test_23_item_revocation_blocks_retained_results_preview_and_hidden_reuse`, `test_24_backdated_blank_and_copied_legacy_creation_cannot_forge_review`, `test_25_legacy_draft_requires_regeneration_and_new_provenance_cannot_be_corrupted`, `test_26_used_preview_retry_after_approval_and_expiry_preserves_audit`, `test_27_approval_endpoint_rejects_caller_supplied_audit_arguments`. |

No production adapter/service/controller/engine/hook changed relative to package start
(`initial-repository-sha256.json`, `source-review.json`, final file delta). No approved business
process or existing expectation changed. The earlier lifecycle hooks/rbac were synchronized unchanged.

### Current task-to-test coverage matrix

| Task | Approved FR/BR and AS | Actual focused coverage | Execution evidence/result | Remaining mandatory gap |
|---|---|---|---|---|
| T009 | FR-033/036–037; BR-016–017; AS-032–035/039 | New unsafe-settings pure test; existing OwnerPolicy/Merkle checks | Current pure PASS | All-four-position active-index/sink, zero-only/dispatch/interruption and native policy/evidence negatives still require the matching authorized pre-fault checkpoint; restore prohibited here. |
| T011 | FR-001/024/034–035; AS-026–029/039 | Existing request 02; new membership/source checks; request 23 authored | Request 02 PASS; pure checks PASS | Committed native drift, Item revocation and hidden reuse remain unexecuted. |
| T013 | FR-028/038; BR-018; AS-036–038 | Corrected UOM test and new evidence-membership test using both shared planner call bindings | 36 compatibility PASS; pure actual verifier checks PASS | Request 03 ERROR on delivered ordinary order without forecast timestamp. Full planner snapshots are not demonstrated by unit call bindings. |
| T018 | FR-011/024/029/041; AS-008–009/023/045 | New calculation/persistence exception-propagation test; requests 22/23 authored | Pure PASS; native additions unexecuted | Unit failure propagation does not prove native no-partial-persistence or hidden-fingerprint reuse/count/selected JSON/search boundaries. |
| T024 | FR-017/024/041; AS-013/023/044/046 | New provenance/source check; requests 23/24/26 authored | Pure drift/revocation/invalid provenance PASS | Native forged/backdated/copy/blank/flag creation, hidden reuse and post-approval expired retry remain unexecuted; old request 05 not reached. |
| T028 | FR-022–024/027; BR-010/013; AS-019/023/030 | Requests 21 all-audit mutations, 25 legacy-Draft regeneration, 27 supplied-audit argument rejection | Authored, not executed | Complete audit/legacy/provenance/API negatives remain unverified. No production fix is inferred or authorized from source suspicion. |
| T031 | FR-026–028; BR-011–012; AS-021/030/038 | Corrected compatibility unit, new shared-reader drift checks, requests 25/26 | 36 compatibility and 70 expanded affected PASS | Live consumption request 07 not reached; current request 03 stop must be reconciled. |
| T032 | FR-024/033/038/041; AS-023/037/039 | Requests 21–24 authorized mutation, native projections, Item revocation/reuse and forged creation; existing pure scope/intent/marker/owner tests | Pure checks PASS; all new requests unexecuted | Full native matrix, submitted-marker operations, share/reuse/revocation and indirect presentation evidence still incomplete. |

The new pure membership test executes the actual certificate verifier with explicit in-memory
records and reservation/DB inputs. Evidence-linked members remain candidates even when current
marker/Item filters match nothing. Missing, moved Company/Item/warehouse, cleared marker/stable ID,
renamed, cancelled and reopened members block both shared reader bindings. This is not a committed
native drift test; no source/ledger/certificate row was edited.

### Exact executions and new stop

Evidence is under `/workspace/development/feature01-test-bench/evidence/post-uat-regression-20261202/`.
`executed-commands.txt` contains full command forms and all 18 scheduled request method names.
All test commands used the existing `runtime/no-network.py`. `run-selected.py` reuses the exact
private-token/site guard from `runtime/t033-run.py`, adding fail-fast only.

| Invocation | Executed / PASS / failures / errors / skips | Runtime | Log |
|---|---|---|---|
| Exact test before correction | 1 / 0 / 0 / 1 / 0 | 0.031s | `exact-before.log` |
| Exact test after correction | 1 / 1 / 0 / 0 / 0 | 0.000s | `exact-after.log` |
| Complete seven-module compatibility | 36 / 36 / 0 / 0 / 0 | 0.246s | `compatibility.log` |
| Required original eight-module suite | 65 / 65 / 0 / 0 / 0 | 0.113s | `affected-65.log` |
| Five new focused pure tests | 5 / 5 / 0 / 0 / 0 | 0.042s | `new-pure.log` |
| Expanded same eight modules | 70 / 70 / 0 / 0 / 0 | 0.120s | `affected-70.log` |
| Fail-fast request selection | 2 / 1 / 0 / 1 / 0 | 0.983s | `requests.log` |

The request run stopped at case 03 after case 02 passed. **Sixteen scheduled cases were not
reached; they are not skips.** New 21–26 were among them; separate new case 27 was never invoked.
All seven native additions are authored but unexecuted. Repeated pure runs overlap and are not
additive unique requirement counts. No browser automation ran.

Traceback: `Feature01Requests.test_03_mm_mts_history_and_ordinary_closed_order_regression`
→ `mts._sales_commitments:139` →
`PlanningError: SAL-ORD-2026-00028/03qu4i747o: forecast timestamp missing; Needs Review`.
Read-only diagnosis in `request-stop-diagnosis.json` confirms the fixture supplies four arguments
(Company, Item, warehouse, as-of 2026-12-01), leaving `forecast_created=None`. The additional R04
ordinary order is now docstatus 1 / To Bill, delivered 3/3, delivery date 2026-12-02. The reader
correctly requires a provable forecast cutoff for delivered future-target demand. The earlier
ordinary-open fixture is SAL-ORD-2026-00026; order 28 is another source in that selected scope.
This demonstrates a fixture/checkpoint mismatch, not justification to relax the timestamp guard.

Execution stopped immediately. No later tests, second fixture correction, or production behavior
change occurred. The two executed request cases performed reads; no document/native transaction
write occurred. Later User Permission/Version write cases were not reached. Only read-only diagnosis
and documentation/evidence reconciliation followed.

### Candidate synchronization and frozen data

Preflight reconfirmed branch/HEAD and exact mappings: main remains pinned at
`lmd-main-baseline/d1cd2dc95345-x8uxns13/custom_apps/led_planning`; test remains `sources/reviewed`.
Live identity was exactly `('led_feature01_test', 'led_feature01_test@localhost', 1)`, with that
schema alone in privileges, private Unix sockets, scheduler paused, mail muted and seccomp AF_UNIX
isolation. Matching private T033/T015 authorization references were verified (`environment.json`).

Before synchronization, the complete diff was retained in `reviewed-copy.diff`, 161 Python files
were AST parsed and 35 JSON files parsed. Exact-value scanning of repository inventory found no
configured private site password/key or T033 token values (`credential-scan.json`); this is not a
claim that every conceivable credential pattern was checked.

Six reviewed candidate files were synchronized: the four test files plus earlier `hooks.py` and
`tools/rbac.py`. All **215 candidate hashes match** repository and reviewed copy. Previous source
is preserved under `reviewed-before/`, with prior manifest bytes archived. The active
`evidence/reviewed-source.json` was **not replaced**. `candidate-source.json` and
`source-synchronization.json` describe a synchronized test candidate, not a lifecycle-rehearsed
or accepted release. No app source changed after this synchronization.

Frozen integrity: **36 established baseline files and 29 specific manifest comparisons PASS**
with zero differences (`frozen-verification.json`). Checks include both EXP-02/03 manifest.sha256
anchors, each source_sha256 entry against `frozen_sources/`, and EXP-03's EXP-02 manifest and five
replication hashes. No frozen source, dataset, manifest or EXP result was modified/regenerated.
This verifies the specific frozen chain rather than relying only on HEAD parity.

### Task state and proposed lifecycle procedure (unexecuted)

No task was newly checked: **26 checked / 14 unchecked**. T009/T011/T013/T018/T024/T028/T031/T032
remain partial as mapped above. T033 stays open; existing T015/T035 historical meanings and all
reviewer marks remain unchanged. **The feature is not ready for lifecycle rehearsal** while this
request stop and mandatory native evidence remain unresolved.

First reconcile case 03 with the current checkpoint under a continuation decision: identify an
actual sealed Approved Version and provable creation cutoff for the selected as-of/date scope,
pass that genuine timestamp via the fixture, retain ordinary-order/consumption assertions and
add the missing-timestamp negative explicitly. If no valid cutoff exists, retain Needs Review and
review the fixture scope; never invent/backdate a timestamp, alter the delivered order or suppress
the exception. Run case 03 individually, then the stopped selection and remaining mandatory cases,
including separate case 27. Stop and report before changing any production behavior on a genuine
defect. No such follow-up correction was attempted in this package.

After those tests and evidence pass, propose separate owner authorization for the exact existing
Test Bench/site, candidate hash manifest, maintenance window, operator, backup/restore and rollback:

1. Stop only the test listener in the approved window; keep workers/scheduler off and main mapping
   unchanged. Record identity, sources/assets, all private policy/key/cutover files, legacy digests,
   unrelated roles/assignments/permissions/navigation and indexes.
2. Take fresh database/public/private backups plus separate matching source/assets copies; record
   exact archive paths and SHA-256. Verify recovery using the approved matching archives on this
   same existing isolated site before migration. Restore is separately prohibited until authorized;
   prior historical recovery is not candidate-specific restore verification. Create no new site.
3. Recheck identity/sockets/privileges/candidate hashes, run native migrate once, verify all linked
   schemas/indexes/roles, no automatic user assignments or unmanaged metadata changes, preserved
   legacy rows/seals and permission negatives, and zero imported SOs. Do not delete Patch Log to
   force replay of an already-logged patch.
4. On failure stop serving, restore the exact approved database and both file archives, matching
   source/assets and private key/policy/cutover files. Verify hashes, identity, counts, legacy digests
   and source parity before resuming. Never repair by editing certificates/ledgers. Preserve the
   failure and recovery record. On success submit evidence for human review; do not start a pilot.

Proposed command forms only; resolve archive variables to freshly approved exact files:

```sh
b=/workspace/development/feature01-test-bench
cd "$b/sites"
"$b/runtime/site-bench" --site feature01-test.localhost backup --with-files
# Separately authorized recovery verification or rollback:
"$b/runtime/site-bench" --site feature01-test.localhost restore "$approved_db_archive" --with-public-files "$approved_public_archive" --with-private-files "$approved_private_archive" --db-root-username frappe
# Separately authorized migration after successful recovery verification:
"$b/runtime/site-bench" --site feature01-test.localhost migrate --skip-search-index
```

Use secure existing wrapper/prompt authentication for the test socket only; no credential is
included here. Ordinary migrate cannot prove fresh-install after_sync: that needs a suitable
approved ERPNext-installed/pre-led_planning checkpoint on this existing site, followed by native
`runtime/site-bench --site feature01-test.localhost install-app led_planning`, verification and
return to the fresh UAT backup. No suitable checkpoint has yet been certified for that purpose;
if unavailable, leave that gate blocked and obtain an approved alternative. Do not uninstall,
recreate or initialize a site as a substitute. **None of these lifecycle commands ran.**

No migration/install/restore, pilot T036/T037, main-site write, target deployment/import,
commit/push/merge or convergence occurred in this package.


## Native fixture stabilization — 2026-12-02 (current checkpoint)

**Case 03 is resolved and repeatable; execution stopped on a confirmed approval API contract
defect in case 27. T033 remains open and lifecycle rehearsal is not ready.** The prior checkpoint
sections remain historical evidence, not current unrun/passing claims. Current source is synchronized
as a test candidate only. No production behavior was changed.

### Confirmed cutoff, native fixture audit and corrections

The original case 03 was reproduced individually before correction: **1 ERROR, 0.683s**,
`mts._sales_commitments:139` / `forecast timestamp missing; Needs Review`. The fixture passed four
arguments and therefore no forecast cutoff, while retained R04 orders 00026 and 00028 were already
fully delivered with future targets. Their lifecycle/timestamps were preserved.

The genuine cutoff is **LED-FC-00002.creation = 2026-12-01 13:38:16.539454**, equal to modified.
It is a same-Company, sealed legacy Approved Version and predates the actual R04 Delivery Note
creation/posting times (for order 00028: 2026-12-01 18:09:40.836824 / 18:09:40.861679 and
18:09:41.011964 / 18:09:41.031336). `legacy_cutoff` validates read rights, seal, status, Company and
creation=modified every time, matching the existing rule in both planners. No current-time fallback,
backdating, source timestamp overwrite or production timestamp-guard change was used.

[fixture-preconditions.md](fixture-preconditions.md) records **all 28 cases**, users/effective rights,
Company/Item/warehouse/dataset scope, record lifecycle, cutoff/stock dependencies, side effects,
cleanup and rerun rules. Read-only inventory is in `preconditions.json`. Confirmed corrections in
`custom_apps/led_planning/led_planning/tests/feature01_site_suite.py` are:

- `test_03...`: use the genuine cutoff; retain certified-history exclusion and ordinary incomplete
  Closed Needs Review; resolve the independently identified open fixture and require exact one-unit
  outstanding demand. Native `1.00` is compared as exact Decimal(1), without changing the quantity.
- `ordinary_open_order`: validate one existing native order with `po_no=F01-T033-OPEN-REGRESSION-v1`.
  The fixture was created once as **SAL-ORD-2026-00029**, using the existing sales_writer through native
  insert/submit: one 9W unit at FG, transaction date **2026-12-02**, delivery **2026-12-03**. It has no
  historical marker, reservation header, timestamp override or delivery. It is reused only after
  exact scope/line/lifecycle validation; it is never repaired/reset by a test.
- `test_06...`: create its own preview-reviewed Draft with the compatible Evaluation before testing
  generic approval denial and explicit manager approval. The retained old “Draft” was already Approved;
  testing a no-change Approved→Approved update would not prove Draft approval protection.
- `test_11...`: copy fixture inputs; select the genuine sealed legacy Approved Version and independent
  open order; use today's **planning date** because native stock/supply is current, with explicit existing
  MTS `drop_past_targets`. Planning date is distinct from the persisted forecast cutoff. All original
  positive demand, ordinary-order and historical-exclusion assertions remain.
- `test_21...`: send a genuinely changed valid calibration JSON payload. The stored calibration was
  already `{}`, so sending `{}` was an invalid negative precondition, not an immutability defect.
- `test_08...` and `test_22...`: encode nested native GET filters as JSON, matching installed API inputs.
- `test_01...` / `test_17...`: explicitly skip only when first-import checkpoint prerequisites are absent
  or already certified. They remain blocked requirements; no restore or idempotent retry substitutes
  for first-insert rollback evidence.
- New `test_28_delivered_future_target_requires_persisted_forecast_timestamp`: require actual delivered
  future-target lines and prove the unchanged missing-timestamp Needs Review guard.

No generalized fixture framework or production mock was added. App source changes in this work
package are confined to this test file. Other changes are this review, quickstart/tasks, and the new
precondition matrix. Existing uncommitted work and all reviewer-owned marks remain preserved.

### Executions, repeatability and actual effects

Evidence: `/workspace/development/feature01-test-bench/evidence/fixture-stability-20261202/`.
`executed-commands.txt` records the full exact test command forms/selection, with repository-first
PYTHONPATH for pure tests and reviewed-source PYTHONPATH for native requests. All used the existing
no-network launcher and guarded request runner; fail-fast prevented execution after a genuine defect.

| Invocation | Executed / PASS / failures / errors / skips | Runtime | Log |
|---|---|---|---|
| Original case 03 reproduction | 1 / 0 / 0 / 1 / 0 | 0.683s | `case03-before.log` |
| Initial corrected case 03, numeric-format fixture diagnostic | 1 / 0 / 1 / 0 / 0 | 0.641s | `case03-repeat-negative.log` |
| Corrected 03, explicit 28 negative, corrected 03 again | 3 / 3 / 0 / 0 / 0 | 1.189s | `case03-repeat-negative-final.log` |
| First complete 28-case attempt, stale planning-date fixture at 11 | 11 / 9 / 0 / 1 / 1 | 9.700s | `native-full.log` |
| Corrected real MM/MTS case 11 | 1 / 1 / 0 / 0 / 0 | 0.752s | `case11-final.log` |
| Second complete attempt, unchanged-calibration payload diagnostic at 21 | 21 / 18 / 1 / 0 / 2 | 17.832s | `native-full-final.log` |
| Corrected native mutation matrix 21 | 1 / 1 / 0 / 0 / 0 | 4.008s | `case21-final.log` |
| Remaining 08, 22–27 | 7 / 6 / 1 / 0 / 0 | 7.473s | `native-remaining.log` |
| Initial relevant pure / compatibility | 70/70 PASS; 36/36 PASS; no failures/errors/skips | 0.116s / 0.249s | `pure-70.log`, `compatibility-36.log` |
| Final applicable-source pure / compatibility | 70/70 PASS; 36/36 PASS; no failures/errors/skips | 0.114s / 0.252s | `pure-70-final.log`, `compatibility-36-final.log` |

The complete native suite contains **28 distinct methods**. Across the retained phased executions,
current outcomes are **25 distinct PASS, 1 FAIL (27), 2 checkpoint-blocked skips (01/17)**. This is
**not** a single green 28-case run. All seven previously unexecuted native methods 21–27 executed:
21–26 passed, 27 failed. Case 28 was separately executed and passed before the full-suite attempts.
Diagnostic fixture failures are retained and superseded only by their specific corrected execution.
Repeated runs are not additive unique requirement claims. Expected denial tracebacks printed by
Frappe after unittest summaries do not add test errors; counts above come from unittest results.

Case 03 passed twice without reset or native reposting, with case 28 between the passes. The full
suite passed it again. Case 11 passed both real planner paths. Cases 05/06/23/26 intentionally retain
new reviewed Versions per invocation; these are explicit independent review identities, not duplicate
native posting retries. Cases 12/23 remove only their own temporary User Permission in `finally`.

Post-stop read-only evidence (`after-stop-readonly.json`) shows 29 SO, 22 Versions and 8 Evaluations;
User Permission count remains the original 1. Original SO 00025/00026/00028 lifecycle and timestamps
match preflight. The one native open-order fixture accounts for SO 28→29; 8 intentionally reviewed
Versions account for Version 14→22 across phased runs. SLE stays **6**, GL **12**, DN **4**, Stock Entry
**2**, MR **1**, SRE **0**, SI/WO **0**. FG physical stock stays 0; native open-order reserved_qty 1 and
projected_qty -1 reflect the one-unit unfulfilled order. Dataset generation remains 1,066 and
cutoff/verified-through 2026-12-01. No historical transaction date, source certificate or ledger row
was edited to satisfy a test. No external messages or worker/scheduler execution occurred.

### Confirmed production contract defect and required stop

`test_27_approval_endpoint_rejects_caller_supplied_audit_arguments` sent `approved_by=Administrator`
and `approved_at=2000-01-01 00:00:00` to the explicit approval API for an already Approved, authorized
Version. **Actual HTTP 200; required rejection.** Its `finally` check confirmed the complete record
was unchanged. There is no observed audit overwrite or privilege escalation; the failure is the
explicit reject-audit API contract, not a fixture issue.

Installed-source cause: `frappe.handler.execute_cmd` calls `frappe.call(method, **frappe.form_dict)`;
`frappe.get_newargs` removes unsupported keyword arguments. The app adapter `forecast_version.approve`
accepts only version_name/expected_modified/fallback_acknowledged, so the two supplied audit fields
are silently discarded. The service then validly returns its idempotent Approved response.
Contract `contracts/feature01-interfaces.md:69` explicitly requires **reject supplied audit values**
(FR-022/024, BR-010/013, T028/T032). Native document audit mutation negatives passed independently.

**Execution stopped here.** No subsequent test, production correction, migration or recovery ran.
Proposed minimal correction for separate review/authorization: at the app approval adapter boundary,
retain/capture supplied keyword arguments and reject the presence of any of the four server-owned
AUDIT fields, including on Approved retries, before delegating to the existing service. Preserve
role, source, write, stale-version, lock and server-audit assignment behavior. Do not change Frappe
argument filtering globally or accept caller audit values. After authorization, test all four fields
(including explicit nulls, Draft/Approved/repeated requests), then cases 06/21/26/27 and the required
regression suites. No proposed production code was applied in this package.

### Current mandatory coverage disposition

| Task | Actual requirement/scenario evidence now available | Remaining mandatory gap |
|---|---|---|
| T009 | Existing proof/policy pure tests; native protected registry/evidence mutation 21 PASS; exact certified retry/cutoff race 18 PASS | 01/17 first-import faults blocked; all-four-position active-index/sink and dispatch/interruption proof not current. |
| T011 | Native history/zero/scope 02, drift-copy 10 and Company/Item revocation 12/23 PASS | Committed deleted/moved/changed certified membership through both planner paths remains partly pure/source evidence. |
| T013 | Real corrected commitments 03 and MM/MTS 11 PASS; explicit missing-cutoff 28 PASS; retained native R04 evidence and pure drift matrix | Full native certified-member mutation matrix and checkpoint faults remain incomplete. |
| T018 | Evaluation reuse/immutability/paging/no-valid 04, five-method 15, source revocation/hidden reuse 12/23, all-four projections 22 PASS | Calculation/persistence failure no-partial native retention proof remains unit-level; complete site-surface/share combinations not all demonstrated. |
| T024 | Concurrent/exact/tampered/expired/stale-injected Save 05, Item-hidden retry 23, forged/backdated/blank/flag creation 24 and post-approval expired retry 26 PASS | Live changed-source versus mocked prefix path and full mutation combinations still need trace review; do not infer total completion from selected negatives. |
| T028 | Fresh Draft approval/independent Evaluation 06, consumption 07, mutation 21, genuine legacy-Draft/invalid provenance 25 and preserved-audit retry 26 PASS | **27 fails approved reject-audit API contract**; remaining all-field/actor/fallback combinations require verification after fix. |
| T031 | Real legacy/new Approved consumption 07, corrected MM/MTS 11, provenance/legacy negative 25 and pure compatibility PASS | Complete native scope/coverage/stale/integrity negative matrix is not wholly closed by these selections. |
| T032 | Native all-four reads/writes/share/copy/import/projections 08/09/14/19/21/22/24, populated search 20, Company/Item revocation and hidden reuse 12/23 PASS | Reject-audit failure 27 plus remaining submitted-marker/full-scope/indirect presentation combinations; checkpoint atomicity gate still open. |

No task was newly checked: **26 checked / 14 unchecked**. Reviewer-owned checklist markers are
unchanged. Existing T015/T035 retain their historical rehearsal/documentation meanings. Owner-reported
39 overlapping Manual UAT checks remain manual evidence and are not these automated counts.

### Source identity, manifest, frozen integrity and next gate

Branch/HEAD remain `001-demand-forecast-evaluation` /
`d1cd2dc953451f12b64783ba7fe051dd1c3671c6`; feature.json selects this feature. Main mapping remains
pinned to `lmd-main-baseline/d1cd2dc95345-x8uxns13/custom_apps/led_planning`. Test mapping is still
`sources/reviewed`. Live identity was exactly `('led_feature01_test', 'led_feature01_test@localhost', 1)`,
with that schema alone in privileges, private Unix sockets, matching T033/T015 authority, paused
scheduler/mail and seccomp no-network guards. Installed versions remain Frappe 16.56.0 / ERPNext
16.54.0 / led_planning 0.1.0. The main site was not connected or modified.

All **215 final candidate source hashes match** repository/reviewed copy; only the request suite changed
within app source. Prior candidate revisions and the original reviewed suite are preserved. Accepted
`reviewed-source.json` remains byte-identical; candidate-source.json is **not an accepted release
manifest**. `final-request-suite.diff` and `source-integrity.json` record review, 161 Python/35 JSON
syntax parses, no production code delta and no exact configured private key/password/token matches
in repository inventory. No app source changed after final verification or the production-defect stop.

Frozen verification against **36 established baseline hashes and 29 specific manifest comparisons**
passed with zero differences, using EXP-02/03 manifest anchors/source hashes and EXP-03's retained
EXP-02 artifacts. `frozen-verification.json` records this; no research data/manifest/EXP result was
modified, regenerated or replaced. This does not rely solely on HEAD.

**Not ready for separately authorized isolated lifecycle rehearsal.** First review/authorize the
minimal app-boundary audit-rejection correction and rerun the named mandatory tests. Separate owner
approval is also required to replay 01/17: fresh backup of this UAT state, restore the matching
post-T015/pre-T033 existing-site checkpoint (with approved matching private synthetic policy/tokens
and fixture stages), exercise all required faults/index/sink observations, then restore the fresh
UAT backup. The current request explicitly forbids that operation. Do not create another site or
force a logged migration patch to replay. Existing backup/restore/migrate/fresh-install verification
and rollback procedure above remains a **proposal only**, with candidate hashes and the current
post-test backup updated by the approved operator before any future operation.

No migration, fresh install, restore/reset/recreation, pilot T036/T037, target deployment/import,
Git commit/push/merge or convergence ran. Production defect review and missing mandatory evidence
precede requesting lifecycle execution or T033 acceptance.


## Approval API contract correction — 2026-12-02

Case 27 now passes on the isolated site. T033 stays open for the checkpoint fault tests,
remaining coverage, and lifecycle rehearsal. Earlier checkpoints above retain their original
outcomes. The project remains at 26 checked and 14 unchecked tasks.

The original Case 27 reproduced HTTP 200 on an already-Approved Version. The persisted record
was unchanged. The installed Frappe 16.56.0 `app.make_form_dict` loads a JSON object as the
effective arguments. Without a JSON body, it merges query fields and form fields, with form
values taking precedence. Desk uses `frappe.xcall` and jQuery form encoding on
`/api/method/led_planning.adapters.forecast_version.approve`. The v1 handler and v2 RPC path both
use `frappe.call`. Its `get_newargs` previously dropped the audit keys because the adapter declared
only the three legitimate parameters. The service then returned its ordinary idempotent approval
response. This violated the explicit reject-audit rule in
[the approved interface contract](contracts/feature01-interfaces.md) at line 69 and the
approval and authorization requirements FR-022/024, BR-010/013, AS-019/023, T028/T032.

The only production file changed is
`custom_apps/led_planning/led_planning/adapters/forecast_version.py`. The approval adapter now
accepts keyword arguments so Frappe preserves the four audit keys through argument filtering.
It checks key presence against the existing service AUDIT constant and raises
`APPROVAL_AUDIT_FIELDS_NOT_ALLOWED` as HTTP 417 before calling the service. This covers null,
empty, and matching values. The existing three approval parameters and internal Python call
remain compatible. The service still owns role and source checks, provenance, locking, optimistic
concurrency, fallback acknowledgment, and session/server-derived audit values.

Case 27 uses real WSGI HTTP dispatch for the original pair, each of the four audit fields,
combined fields, and value variants in JSON and form requests. It checks merged form-query
arguments, successful clean form and internal retries, and full persisted equality from a fresh
connection after each rejected request. A spy on the real service verifies the adapter rejected
the request before delegation. Case 29 uses the actual Preview and Save services and forces a
reconciliation solver error on both requests to create a genuine sealed fallback Draft.
Desk-format approval then exercises planner denial, stale timestamp rejection, missing
acknowledgment, rejection of supplied audit fields, and the successful manager acknowledgment.
Fresh reads confirm persisted equality after rejection and authenticated actor/time, matching
fallback audit, and generated content preservation after approval. This exercises Desk request
encoding and fields through Frappe, with browser interaction outside this execution.

| Run | Passed | Failures | Errors | Skipped | Seconds |
|---|---:|---:|---:|---:|---:|
| Original Case 27 before correction | 0 | 1 | 0 | 0 | 1.153 |
| First focused run after adapter correction | 0 | 0 | 1 | 0 | 0.526 |
| Final focused Cases 27 and 29 | 2 | 0 | 0 | 0 | 4.596 |
| Pure regression | 70 | 0 | 0 | 0 | 0.112 |
| Complete compatibility | 36 | 0 | 0 | 0 | 0.250 |
| Full native suite | 27 | 0 | 0 | 2 | 30.654 |

The first focused run stopped on a test fixture KeyError because REST omits unset fallback audit
fields. The test now uses the absent field's null value. The initial log remains preserved and
Case 29 was unrun in that initial attempt. The final full suite reached all 29 cases. The two
skips are Cases 01 and 17. Case 01 needs the first positive import fixture, which is certified on
this site. Case 17 needs the separately prepared zero-only first-import fixture. Exact commands,
logs and counts are in Test Bench `evidence/approval-contract-20261202/`, including
`executed-commands.txt`, `test-summary.json`, and the before/final logs.

### Current task-to-test coverage

| Task | Current evidence | Remaining requirement |
|---|---|---|
| T009 | Native Cases 18 and 21 plus pure owner-policy, proof and preflight checks | Restore-dependent Cases 01/17, all-position faults with populated search and local outbound sinks, and interrupted import/dispatch evidence. |
| T011 | Native Cases 02, 10, 12 and 23 plus pure source and drift coverage | Committed deleted, moved and changed certified membership coverage remains partial. |
| T013 | Native Cases 03, 11 and 28 plus historical R04 and shared reader pure tests | Full persisted certified-member mutation matrix remains partial. |
| T018 | Native Cases 04, 12, 15, 22 and 23 | Site-native calculation or persistence failure with no partial record and additional surface/share combinations remain open. |
| T024 | Native Cases 05, 23, 24 and 26, plus pure preview integrity | Live changed-source Save and the separately identified Save argument mismatch below remain open. |
| T028 | Native Cases 06, 07, 19, 21, 25, 26, 27 and 29 cover authorized approval, audit field rejection and fallback | Approval input defect closed. Remaining full durable-provenance and lifecycle matrix remains open. |
| T031 | Native Cases 07, 11, 25 and 28 plus pure compatibility | Complete native consumer scope, coverage and integrity negative matrix remains open. |
| T032 | Native Cases 08, 09, 12–14 and 19–29, as applicable, plus pure scope and marker coverage | Remaining submitted-marker, whole-source and indirect presentation combinations plus checkpoint atomicity evidence. |
| T033 | Full guarded suite and both pure suites above | Mandatory checkpoint and lifecycle evidence, remaining integration gaps and human acceptance. |

The related `forecast_generation.save` argument mismatch is confirmed at the installed dispatcher
boundary. A site-free call to Frappe's actual `get_newargs` with the installed Save adapter dropped
both a caller forecast row field and an audit field. The Save contract lists only its token and
new-intent arguments and T026 calls for rejecting client rows and audits. Current Save computes
generated content from its signed preview and does not receive those discarded fields. This check
establishes the filtering mismatch. The HTTP outcome and any Save change are outside this approval
correction. Historical-import actions also use narrow signatures, but their policy and proof values
come from the server or explicit validated arguments. The source review found no separate
approved requirement to reject unspecified keys there.

### Source and gates

The guarded bench resolved `feature01-test.localhost` to
`('led_feature01_test', 'led_feature01_test@localhost', 1)` with schema-only privileges, private
Unix sockets, T033/T015 fixture authorization, paused scheduler and muted mail under seccomp
no-network execution. The repo remains on `001-demand-forecast-evaluation` at
`d1cd2dc953451f12b64783ba7fe051dd1c3671c6`. The isolated mapping resolves to `sources/reviewed`.
The main mapping remains pinned to its baseline. Two reviewed files were synchronized.
All 215 candidate SHA-256 entries match repo and reviewed copy. Evidence retains the previous
source, manifests and diff, and the accepted-release manifest remains byte-identical. Validation
parsed 161 Python and 35 JSON files. Frozen verification passed 36 established baseline hashes
and 29 specific comparison checks covering the EXP-02/03 manifest, source and replication chain.

The next gate requires a separate owner decision for these same-site operations:

1. Back up the current `feature01-test.localhost` database, public files and private files using
   the guarded Test Bench wrapper and record archive checksums, candidate identity and recovery
   ownership. Safeguard the matching private site configuration, keys, policy and test credentials.
2. Restore the named post-T015 pre-T033 archive set
   `20261201_135039-feature01-test_localhost` to this existing isolated site as documented above.
   Verify the zero-order starting point and schema identity, install the authorized stage-specific
   synthetic fixture policy and zero-only payload, and run Case 17.
3. Restore that pre-import checkpoint again, or use a reviewed matching positive pre-fault
   checkpoint with an uncertified next-positive date. Prepare the authorized synthetic prefix
   for Case 01 and the isolated populated index and local outbound sinks. Run the four failure
   positions, confirm rollback from fresh connections including queues/index/sinks, then demonstrate
   one clean retry and an exact replay without duplicates. Separately record the dispatch and
   interruption scenarios still outstanding. A completed import cannot serve as first-insert proof.
4. Restore the fresh current-state archive set from step 1, verify matching configuration and
   site/source/post-test state, then present all remaining scope evidence for review. The isolated
   install/migrate lifecycle rehearsal and recovery require their own approval after T033 evidence
   reconciliation. The prior review contains the wrapper command forms and verification sequence.

The 29-case native run changed test Forecast Versions through the authorized services. Cases
01/17, restored-checkpoint fault replay, fresh install, migration, pilot, deployment and import
remain unexecuted in this package. Reviewer-owned checklist items were left intact.


## Final API contract review and checkpoint preflight — 2026-12-02

**Save finding B. Contract rejection defect without demonstrated mutation of protected data.**
`POST /api/method/led_planning.adapters.forecast_generation.save` accepts only
`preview_token` and optional `explicit_new_version` under
[the approved contract](contracts/feature01-interfaces.md) at line 65. T026 explicitly calls for
rejecting client rows/audit values and legacy classification. FR-017, FR-024, FR-041, BR-008/009 and
AS-013/044/046 constrain signed review, server ownership, rights and replay. The observed defect is
strict request rejection. The probe did not demonstrate failure of those state or authorization
controls.

Frappe normalizes the JSON body or merges form/query fields, then `frappe.get_newargs` removes
keys absent from the adapter signature. The observed JSON request supplied `forecast_json`,
`provenance_json`, `preview_id`, `status`, `optional_evaluation`, `owner`,
`approved_by`, `approved_at`, `fallback_ack_by` and `fallback_ack_at`. The installed filter
discards these keys, leaving Save to process only the token. Framework-reserved `flags` and
`ignore_permissions` are also stripped by Frappe's own unconditional filtering.
The server checks role, token signature/actor/site, locks the dataset, revalidates source rights
for exact reuse, and enforces token expiry and create permission for a new Draft. It recomputes
the preview scope and row digest under lock and derives full forecast content, provenance,
preview identity and immutable audit state on the server. A valid-token request with prohibited
keys currently succeeds. It does not simply return an ignored-request error.

A real guarded WSGI request returned **403** to the unscoped caller, **200** for the planner's
invalid request with a valid token, and **200** for the unchanged exact replay. One authorized test
Draft, `LED-FC-00033`, was retained by the first successful request. This is the expected Save
side effect and would be absent had the invalid request been rejected. Fresh connections verified
every generated row matched the signed preview and the output digest matched, client identity,
provenance and status did not take effect, audit fields stayed empty, and exact replay left the
complete persisted fingerprint unchanged. Counts moved 29→30 only for Forecast Versions from
the monitored set. SO, SLE, GL, Material Request and Work Order counts held steady.
[Probe output](/workspace/development/feature01-test-bench/evidence/api-checkpoint-preflight-20261202/save-probe.log)

Proposed minimal follow-up for separate review. At the Save adapter, keep both legitimate
parameters, retain normalized request fields through `**kwargs` and reject fields outside the
contract before delegation. Handle Frappe's own routing metadata separately. Determine whether
the rejection scope includes framework-stripped `flags` and `ignore_permissions`; if required,
inspect the normalized request mapping only for this HTTP adapter, because `**kwargs` alone
cannot see them. Keep direct internal calls independent of ambient request context. Retest JSON
and Desk-style form/query inputs for individual and combined row, provenance, preview, reference,
legacy, status and audit keys including null/empty/equal values. Assert HTTP rejection and no
Draft or replay mutation with a fresh DB connection. Run normal Save, explicit new intent,
approved replay, tamper/stale/source-scope and unauthorized regressions. The production adapter
was left untouched in this review package.

The [checkpoint runbook](checkpoint-preflight.md) identifies the exact selected archives,
SHA-256, source/schema compatibility, current database and file manifests, listener activity,
capacity, recovery commands and fail-closed executable. Case 17 requires the empty positive-free
stage and first zero-only date. Case 01 requires a separate restore and controlled prefix ending
2024-02-24 before the positive 2024-02-25 request. The confirmed all-zero prefix requires one
ordinary unsubmitted search fixture for populated-index fault checks. Current UAT data is protected
by a full logical backup, verified cold copy, preserved files and isolated Redis namespaces in
the proposed procedure. Its write branch is unexecuted.

### Acceptance assessment

| Task | Blocked solely by 01/17 within this requirement | Additional open work |
|---|---|---|
| T009 | First-insert positive fault positions, zero-only evidence/prefix rollback, no escaped scoped effects and clean/exact retry on those stages | Full interrupted client/after-commit dispatch behavior and complete installed-side-effect evidence remain separate. |
| T011 | None | Committed deleted, moved and changed certified-member coverage remains partial. |
| T013 | None | Full persisted certified-member mutation matrix through both planners remains partial. |
| T018 | None | Site-native calculation/persistence failure with no partial record and remaining share/surface coverage. |
| T024 | None | Fix and retest Save rejection separately. Exercise live changed-source Save and remaining mutation combinations. |
| T028 | None | Case 27 is fixed. Complete the remaining durable-provenance, lifecycle and approval mutation combinations. |
| T031 | None | Full consumer scope, coverage, stale and integrity negative matrix remains partial. |
| T032 | The isolated importer first-insert failure/atomicity slice requires 01/17 | Submitted-marker/native disclosure, whole-SO scope and indirect surface combinations remain partial. |
| T033 | Checkpoint fault tests within this gate | Remaining integration and lifecycle rehearsal, and acceptance. |

No additional task has full completion evidence. Progress stays **26 checked / 14 unchecked**.
Accepted manifest bytes match the prior evidence. Candidate SHA-256 entries match all 215 files.
Frozen verification passed all 36 baseline hashes and 29 manifest comparisons. Case 01/17 and
lifecycle execution were held. The previous 27 native passes, two skips, 70 pure passes and 36
compatibility passes retain their original execution dates. This turn reran only the focused
Save probe and read-only preflight. Run artifacts and command records are in
`/workspace/development/feature01-test-bench/evidence/api-checkpoint-preflight-20261202/`.

The single requested owner decision is authorization for the existing isolated Test Site
maintenance window, fresh full backup and verified cold recovery copy, the two named post-T015
restores and narrowly scoped synthetic fixture setup, Cases 17 and 01 with local sinks, and
recovery to the exact current site state even if an intermediate stage fails. Migration,
installation rehearsal, pilot, deployment, and any Save production correction are outside that
decision.

## Accelerated functional completion — 2026-12-02

The owner authorized this maintenance window for `feature01-test.localhost` only. The Bench
remained `/workspace/development/feature01-test-bench` and the live database identity was
`('led_feature01_test', 'led_feature01_test@localhost', 1)`. The candidate is on
`001-demand-forecast-evaluation` at `d1cd2dc953451f12b64783ba7fe051dd1c3671c6`.
Owner Manual UAT remains accepted. The previously reported 12, 20 and 7 checks overlap.

### Checkpoint and lifecycle evidence

| Check | Result |
|---|---|
| Case 17, restored `135039`, zero day 2024-01-01 | PASS. Three evidence/coverage fault positions, including a fault after real zero-evidence insertion, matched the original state from fresh connections. Clean retry certified one zero day without an SO, and exact replay preserved the generation and local sinks. |
| Case 01, restored `135039`, positive day 2024-02-25 | PASS including stock follow-up. The baseline had a 55-day certified zero prefix and nine real search rows. After all four request faults, native documents, stock, prefix, queue, search and local sinks matched that baseline. The clean retry and exact replay left one submitted/Closed SO with reservation disabled, one certificate, one generation advance, one native search entry and one invocation per local sink. The new native Bin had all quantity and value fields at zero. Existing Bins and native stock, ledger, payment, purchase and downstream records matched the baseline. |
| Native upgrade from `133817` | The migration command succeeded and ran the Feature 01 patch. Read-only checks on the retained migrated copy verified all protected tables, both marker fields, evidence uniqueness indexes, Workspace, Sidebar, both Pages, and Installed Application versions. Both legacy seals and original values matched. The legacy Approved Version still returned 84 daily rows. Native document counts, existing role settings, user assignments and Custom DocPerm rows matched the upgrade baseline. |
| New maintainer role | **Release gate open.** Native model sync created `LED Historical Import Maintainer` from DocPerm with `desk_access=1` before the post-model patch. Its conditional role creation uses `desk_access=0` only if the role is absent. All ten LED navigation roles and the maintainer role existed after sync. User assignments and Custom DocPerm rows matched the baseline. For a future role-only assignee the metadata can enable Desk access. Import authorization still requires System Manager, a named maintainer, approved private policy and native rights. |
| Native fresh install | Unrun. All five verified existing archives already contain `led_planning`. The ordinary upgrade cannot exercise native install's `after_sync` path. |
| Exact recovery | PASS. Private socket identity/grants, 769 table fingerprints, site file bytes/modes, runtime control files, queue/search payloads and business totals matched before reopening. Recovered totals include 29 SOs, 29 lines, 30 Versions, 8 Evaluations and 1,066 evidence rows. Verified-through and cutoff were 2026-12-01 with generation 1,066. Loopback listener resumed and HTTP ping returned `pong`. |

The first backup command ran Frappe retention, which removed eight historical archive files.
They were restored from protected copies with original SHA-256, mode and mtime. The whole site
matched preflight before continuing. Subsequent backups used the native backup generator with
explicit destinations and relative tar roots, bypassing the retention sweep. The initial Case 01
test passed its suite assertions and stopped on the harness's exact Bin row-count assumption.
The targeted rerun checked that any newly initialized Bin belonged to the imported line and
ended with zero stock, obligations and valuation. Two read-only verification attempts hit harness
errors before the final retained-copy check. No application source, data rules or permission
settings were changed.

**Counts.** Three named native unit-test executions passed across two distinct cases. The first
Case 01 stock follow-up stopped and the corrected follow-up passed. Prior results remain 27 native
passes, two historical skips now covered by separate checkpoint runs, 70 site-free passes and 36
compatibility passes. All 29 distinct native cases have passing evidence across the recorded runs.
The migration command and its metadata verification are separate from the request-test counts.
The listener ping was the only post-recovery smoke check. The application candidate bytes match
the earlier runs, so the full suite and accepted Manual UAT were not repeated.

Evidence:
[Case 17](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-nmpc8nfo/17-case.log),
[Case 01](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-76l2jqfb/01-case.log),
[Case 01 stock](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-76l2jqfb/01-clean-stock.json),
[upgrade verification](/workspace/development/feature01-test-bench/evidence/upgrade-readonly-rjvitki4/upgrade-after.json),
[UAT recovery](/workspace/development/feature01-test-bench/evidence/accelerated-functional-20261202/uat-recovery-and-resume.json),
[candidate manifest](/workspace/development/feature01-test-bench/evidence/accelerated-functional-20261202/candidate-source.json).
The 215 verified source hashes and accepted manifest match their previous bytes. All 36 frozen
baseline checks and 29 research manifest comparisons passed.
[Source verification](/workspace/development/feature01-test-bench/evidence/accelerated-functional-20261202/source-and-frozen-verification.json).

### T033 acceptance and remaining decisions

The existing business evidence covers Evaluation, signed preview and Save, manager approval,
legacy and new Approved consumption by MM/MTS, and the bounded workload. Cases 01 and 17 add
the missing first-insert and zero-only checkpoint evidence. Installed external integrations and
an injected post-commit dispatch/lost-response failure remain outside the verified local effects.
No automated browser replay was needed for the accepted Manual UAT.

| Tasks | Mandatory evidence still open |
|---|---|
| T009 | Injected response loss or post-commit dispatch failure followed by an exact retry. The separate pilot must revisit deployed hook and downstream effects. |
| T011, T013 | Committed missing, moved and changed certified members through extraction and both planners, plus the remaining operational claim/allocation combinations. |
| T018 | Native Evaluation failure with no partial record and remaining share/indirect disclosure cases. |
| T024 | Owner decision on Save's explicit-rejection exception, plus live changed-source Save and remaining mutations. |
| T028, T031 | Remaining durable-provenance, scope/staleness and approval/consumption negatives. Approval Case 27 and sealed legacy checks passed. |
| T032 | Remaining submitted marker, whole-SO scope, indirect disclosure and private-capability combinations. |
| T033 | Resolve the maintainer's unintended Desk metadata, record the fresh-install limitation and close or explicitly except the named mandatory evidence gaps. |

**Deferred non-blocking defect.** The owner directed deferral of Save classification B conditional
on documented acceptance of the contract exception. Scoped requests bearing a valid preview
can return HTTP 200 after Frappe discards prohibited arguments. The signed output and server-owned
fields remained intact, unscoped Save returned 403, and exact retry preserved the full record.
This exception is limited to the response contract. Explicit acceptance of that exception is
still pending. Minor UI and refactoring work remain outside this package.

**Decision requested.** Authorize a focused role-bootstrap correction and another upgrade
verification on the existing isolated Test Site, including backup and exact recovery. Confirm
whether to accept the Save classification-B contract exception. For each remaining mandatory
coverage gap above, retain the named verification gate or explicitly accept an exception. The
same applies to native fresh-install `after_sync` evidence if no suitable existing checkpoint
becomes available. Authorization gaps carry no passing result. T033 remains open, with 26 of
40 Spec Kit tasks checked.

**Conditional T036 request after T033 acceptance.** Authorize one T037 pilot on
`feature01-test.localhost`, with the same isolated Bench and database identity, using the
accepted candidate and a separately recorded pilot window, operator, verified recovery point,
named maintainer and private authorization binding the exact synthetic manifest hash, Merkle
root and cutoff for `Feature 01 Synthetic Manufacturing`. Allow one multi-item positive day,
one zero-only day, a metadata-only request beyond cutoff, four injected native faults,
interrupted and exact retries, stock and downstream checks, both planner checks and verified
recovery. Record the exact three dates and the backup hashes before T037 execution. Hold progression on any failure. Target migration on `lmd.localhost`
and official import remain separate decisions. No pilot was run.

## Accelerated T033 closure — 2026-12-02

The owner authorized the isolated upgrade, recovery and focused integration checks on
`feature01-test.localhost` at `/workspace/development/feature01-test-bench`. The database identity was
`('led_feature01_test', 'led_feature01_test@localhost', 1)`. Branch
`001-demand-forecast-evaluation` remained at `d1cd2dc953451f12b64783ba7fe051dd1c3671c6`.
Frappe 16.56.0 and ERPNext 16.54.0 matched the reviewed native revisions. Previously accepted
Manual UAT, the bounded workload and prior valid regression evidence carry forward.

### Owner-approved release exceptions

- **Save response contract.** The owner accepts classification B for this release. Frappe can
  discard extraneous caller fields and return HTTP 200 for an otherwise authorized signed Save.
  The signed preview, exact server-generated rows, server-owned audit fields, current access
  checks and exact retry requirements still apply. Explicit rejection remains a known limitation.
- **Native fresh install.** The owner deferred the unexecuted fresh-install check for this
  existing-app upgrade release. The successful upgrade evidence establishes compatibility
  for the rehearsed upgrade paths. Native install and its `after_sync` sequence remain unverified.

### Upgrade and recovery results

The bootstrap provisions the import-maintainer role with `desk_access=0` before native model
sync and corrects a pre-existing role with `desk_access=1`. The native upgrade of the current
working copy changed the flag from 1 to 0, with identical user assignments, user types, remaining
role fields, effective grants on the guarded documents, Custom DocPerm rows and business data.
The pre-Feature 01 `133817` upgrade created the role with `desk_access=0`, applied the
Feature 01 patch, preserved unrelated role state and assignments, and passed schema, navigation,
installed app metadata, both legacy seals and the 84-row Approved legacy conversion checks.
[Current working-copy role result](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-ls4cm098/closure-role-after.json).
[Legacy upgrade result](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-ls4cm098/upgrade-after.json).

Material Planning now invokes the existing Approved Version provenance and current-source guard
before using its daily rows. MTS already uses that guard. The change leaves planning equations
and coverage rules intact. The affected read-only check accepted a valid new Approved Version
and denied wrong-Company and out-of-coverage inputs.
[Material Planning result](/workspace/development/feature01-test-bench/evidence/t033-closure-20261202/mm-readonly-regression.log).

The protected logical archives and boot-verified cold copy preceded upgrade and fixture writes.
Recovery matched 769 live table fingerprints, database identity and grants, site files, dataset
generation and cutoff, queue and search payloads, and runtime control files across both
attempts. The recovered UAT state retains 29 Sales Orders, 30 Forecast Versions, 8 Evaluations,
and 1,066 evidence rows. The original UAT database was reinstated from backup, including its
original role row. The corrected role state is demonstrated in the two working-copy upgrades.
The guarded loopback listener resumed and returned `pong`.
[Recovery and resume](/workspace/development/feature01-test-bench/evidence/t033-closure-20261202/uat-recovery-and-resume.json).

### Mandatory coverage reconciliation

| Tasks | Closing evidence |
|---|---|
| T009 | Prior Cases 01 and 17 prove four positive rollback positions, zero-day rollback, and no escaped scoped effects. The earlier pure test covers unsafe reservation/autocommit settings and policy checks. Case 35 failed a real first positive import response in an after-commit callback. Two exact retries resolved one Closed SO, one certificate, one generation advance and one native search entry. |
| T011, T013 | Case 31 committed each isolated member change and verified denial from a fresh connection. Rename, deletion, marker removal, reopen, cancel, Company, Item, warehouse and quantity changes stop extraction and both planners. The same quantity drift blocked Save before creating a Version. Case 36 exercised a denied second line in the same parent SO. Prior native R04 evidence covers ordinary orders, delivered consumption, claim and allocation release. |
| T018 | Case 32 failed after actual native Evaluation insert, then verified unchanged persistent rows, no after-commit dispatch and no operational effects. One fresh retry persisted one immutable result, and reuse and paged delivery matched it. Unscoped result and share attempts failed. Prior Cases 04, 12, 13, 15, 21–23 and the workload cover access, reuse, charts and native surfaces. |
| T024 | Case 30 discarded the completed Save response. Both retries returned the only committed Draft with identical server rows and persisted document. Case 31 denied changed-source Save. Prior Cases 05, 21, 23, 24 and 26 cover tamper, expiry, concurrency, protected mutations, hidden reuse and approved-state replay. Explicit rejection of discarded Save extras is the separately accepted release exception. |
| T028, T031 | Case 34 denied missing and invalid persisted provenance at approval and at the three consumption entry points. Valid new Approved Material Planning, wrong Company and coverage bounds passed the affected recheck. Prior Cases 06, 07, 11, 25, 27 and 29 cover approval audit, fallback, source scope, legacy and terminal behavior. |
| T032 | Case 33 denied adding either historical marker or clearing certified markers on native submitted Sales Orders, and denied dispatch to the private insert helper. Business and effect snapshots matched. Case 36 denied whole-parent extraction before disclosing the restricted line or persisted order identity. Prior Cases 08, 09, 12–14 and 19–27 cover protected records, native list, report, search, sharing and API denials. |
| T033 | The combined passing request, workload, site-free, Manual UAT, repeated upgrade and exact recovery evidence meets the approved upgrade-release scope with the two recorded exceptions. |

**Executed counts.** Seven focused native cases passed across Cases 30–36. The first attempt
passed Case 30 and reported one fixture failure in Case 31 because the replacement Item was
already on the row. The corrected fixture selected a different Item. The continuation passed
Cases 31–34 and 36, then the guarded checkpoint run passed Case 35. Fifteen affected site-free
tests and three read-only Material Planning assertions passed. Existing 29 distinct native, 70
pure and 36 compatibility passes keep their original provenance and were not counted as current
executions. The only known release exceptions are listed separately above. Production-specific
integration side effects still belong to the separately authorized pilot and target gates.
[Initial native attempt](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-_rt70azc/closure-tests.log).
[Focused continuation](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-ls4cm098/closure-tests.log).
[Importer interruption](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-ls4cm098/import-retry.log).
[Affected site-free tests](/workspace/development/feature01-test-bench/evidence/t033-closure-20261202/affected-pure.log).

The updated candidate matches all 215 repository and reviewed Test Bench file hashes.
Candidate SHA-256 is `55b21e15ecfecd11cba13b6a7f786322dd670ab4ba44790129fed511cb1196c8`.
The previously accepted manifest remains preserved. All 36 frozen baseline hashes and 29
research manifest comparisons passed. The main Bench application mapping still resolves
to the pinned baseline. No application equation, research file or reviewer checkbox changed.
[Candidate manifest](/workspace/development/feature01-test-bench/evidence/t033-closure-20261202/candidate-source.json).
[Source and frozen-data verification](/workspace/development/feature01-test-bench/evidence/t033-closure-20261202/source-and-frozen-verification.json).

**Disposition.** T033 is complete under the owner-approved release scope. Spec Kit has
**35 of 40 tasks checked**. T036, T037, T038, T039 and T040 remain open. No material integration
or recovery blocker remains. Pilot authorization is the next gate.

### Prepared T036/T037 pilot authorization

Authorize one isolated pilot on `feature01-test.localhost` only, using the Bench, database identity
and candidate SHA-256 above. Before writes, record the maintenance window and rollback operator,
pause UAT, verify a fresh database/public/private backup and recoverability, then restore the
verified `20261201_135039-feature01-test_localhost` checkpoint on the isolated working copy.
Recheck the candidate and effective role configuration. Use the designated synthetic maintainer
`t033-maintainer@fixture.invalid` with site-private registration and cutoff policy for
`Feature 01 Synthetic Manufacturing`, dataset `SYN-SO-20270101-v1`.

The fixed offline pilot inputs certify five prerequisite zero dates **2024-01-01 through
2024-01-05**, followed by one **two-line positive order on 2024-01-06**. The cutoff is
**2024-01-06**, with **2024-01-07** used only for a metadata-only denial. The authorized maximum
is one committed synthetic SO and six evidence rows. One contiguous prefix includes the zero
dates required to reach the deterministic multi-item day. Proposed manifest SHA-256 is
`b1f64af649cdf6a919e29399572779240c6b850d4bc0afa636eac1fdad424d39` and the Merkle root is
`96c5bba60295df8f425aa341be22d883034a0af0c18da384c8e49fddc5e13952`.
[Exact offline pilot proposal](/workspace/development/feature01-test-bench/evidence/t033-closure-20261202/pilot-proposal.json).

Authorize the four native fault/retry positions, post-commit interruption, exact replay,
native stock/ledger/downstream and MM/MTS comparisons, and verified recovery to the UAT
baseline. Stop on any discrepancy and record the outcome before progression. This request
awaits owner authorization. Target deployment and the official import retain separate gates.

## T036/T037 bounded pilot — 2026-12-02

The owner approved the pinned T036/T037 request for `feature01-test.localhost` only.
The Bench was `/workspace/development/feature01-test-bench` and the connection identified
`('led_feature01_test', 'led_feature01_test@localhost', 1)`. The candidate, checkpoint,
manifest SHA-256 and Merkle root matched the prepared request. Operator Codex recorded the
maintenance window, quiesced UAT, archived the current database/config/public/private files
and boot-verified the cold recovery copy before using the pinned `135039` checkpoint.
The isolated working copy ran the candidate migration and verified the maintainer role's
Desk Access was disabled before import.
[Owner receipt](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-hs72pinq/owner-receipt.json).
[Backup checksums](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-hs72pinq/current-backup-checksums.json).
[Verified T036 baseline](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-hs72pinq/t036-verified-baseline.json).

| Approved check | Result |
|---|---|
| January 1–5, 2024 | Five zero certificates, zero native Sales Orders, zero stock and downstream effects. The existing import tool issued each request through the guarded Frappe WSGI transport. |
| January 6, 2024 | Exactly one reservation-disabled native SO, `SAL-ORD-2026-00001`, docstatus 1 and Closed. Its lines were 12 Nos of `LED-DOWNLIGHT-9W` and 4 Nos of `LED-INDUSTRIAL-CUSTOM`. All 18 item-date extractions matched the approved vectors across six certified dates. |
| January 7, 2024 | A preflight with dates and authorization metadata only was denied. No day payload reached the site and no certificate or state change followed. |
| Four native faults | After insert, after submit, after close and after evidence/coverage mutation, fresh connections matched the full pre-import transaction and effect fingerprints. No provisional native order, stock, outbound, queue or index effect survived. |
| Interruption and duplicate prevention | The injected callback dropped the response after the positive commit. Two exact replay requests returned the same order at generation 6. Tool resume sent no further day import. There was one native SO audit row and one search entry. |
| Stock, reservation, ledger and downstream | Existing stock values and reservation records matched. Native ERPNext initialized two zero-valued Bins. SRE/SLE/GL, payment, delivery, purchase, work, stock entry and planning downstream records were unchanged. Each local callback sink ran once for the committed import. |
| MM/MTS and native Production Plan | The sealed legacy Approved Version `LED-FC-00002` yielded 84 MM demand rows and 3 MTS demand rows before and after the import. The certified order contributed no commitments or forecast consumption and was absent from native Production Plan candidates. A separate read-only comparison confirmed the ordinary incomplete Closed order still required review. |

The successful run passed 11 recorded check groups and made 17 guarded adapter requests.
Two preparation attempts recovered before any day import. The archived synthetic Items had
Purchase defaults despite submitted manufacturing BOMs, and the temporary planner initially
had the manager role where MTS requires the planner role. The continuation aligned only the
three staged synthetic Item defaults with their BOMs and used the existing verified planner
role profile. The single successful pilot stayed within the six-certificate and one-order
limit. There were no application source changes.
[Pilot result](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-hs72pinq/pilot-result.json).
[Request trace](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-hs72pinq/pilot-request-trace.json).
[Rollback and effects fingerprints](/workspace/development/feature01-test-bench/evidence/checkpoint-execution-hs72pinq/pilot-fingerprints.jsonl).
[Ordinary Closed comparison](/workspace/development/feature01-test-bench/evidence/t037-pilot-20261202/ordinary-closed-contrast.json).

The original UAT state matched 769 database table fingerprints, files, database identity,
grants, queue/search data and runtime controls before the isolated listener resumed.
The post-recovery HTTP smoke check returned `pong`. All 215 candidate source hashes,
36 frozen baseline hashes and 29 frozen manifest comparisons matched. The accepted Save
classification-B response exception and unverified native fresh-install exception remain
in force for this upgrade release. Main app and asset mappings still point to the pinned
baseline.
[UAT recovery](/workspace/development/feature01-test-bench/evidence/t037-pilot-20261202/uat-recovery-and-resume.json).
[Source and frozen research verification](/workspace/development/feature01-test-bench/evidence/t037-pilot-20261202/source-and-frozen-verification.json).

**Disposition.** T036 and T037 are complete. T033 continues to satisfy the approved release
scope. **37 of 40 Spec Kit tasks are checked.** T038, T039 and T040 remain open.

### Prepared T038 main-site deployment authorization

Authorize one deployment and existing-app upgrade on **`lmd.localhost` only**, from
`/workspace/development/lmd-bench`, for **LED Manufacturing Demo**, with expected target
MariaDB routing `lmd-mariadb:3306/_6210acf5fcea76c9`. The main Company comes from the most
recent existing target archive and must match a read-only live preflight before execution.
Authorize Codex as operator and rollback operator for one confirmed UTC maintenance window.
Pin the candidate manifest SHA-256
`55b21e15ecfecd11cba13b6a7f786322dd670ab4ba44790129fed511cb1196c8`,
215 entries, Frappe commit `49789a1711d4dde2be9c6888efe35651465f4b64` and ERPNext commit
`495380b59c8701629f25089bd3807e6ddf7f26c6`.

1. Confirm live site/database/Company, candidate parity, expected installed apps, restore-capable
   database operator, available capacity and active Bench process ownership. Inventory schema,
   legacy rows, roles/source scope, stock and operational counts, routes, asset manifests and
   private control files. Quiesce only the target Bench web, scheduler, worker and Socket.IO
   processes for the confirmed window. Port 18013 had no listener at preparation.
2. Take a fresh native logical backup with explicit private destinations for database, public
   Files, private Files and exact site config. Use the native retention-free backup generator
   pattern verified on the Test Site. Capture hashes, source/asset mappings, built assets and
   manifests, private key/cutover files and restart state. Authorize controlled transfer of the
   fresh target backup to the same existing isolated Test Bench for recovery verification only.
   Save and verify the current UAT recovery point first. Restore into the isolated test schema
   with its own database routing, private sockets and no workers or outbound services. Verify
   restored target DB/Files and representative legacy and operational records, then restore
   and verify the original UAT state. Hold target writes if archive or recovery verification
   fails or if a restore-capable operator is unavailable.
3. Stage the reviewed bytes as an immutable release under
   `/workspace/development/lmd-release-candidates/feature01-55b21e15ecfe/custom_apps/led_planning`.
   Verify all 215 entries and make the Bench app link resolve to that release. Map
   `sites/assets/led_planning` to its `led_planning/public`. Verify the main Python editable
   finder resolves through the app symlink. Run `bench --site lmd.localhost migrate` and
   `bench build --app led_planning` from the main Bench during the window. Verify generated
   assets, manifests and resolved app and asset paths. Keep the captured baseline link targets
   under `/workspace/development/lmd-main-baseline/d1cd2dc95345-x8uxns13` for rollback.
4. Under maintenance, start or restart the verified target Bench runtime using its existing
   process control. For the inactive Procfile runtime observed at preparation, use
   `bench start` with the existing web port 18013 and monitor its web, worker, scheduler and
   Socket.IO processes. Verify target-host HTTP health and asset delivery, Desk Workspace and
   Sidebar, Evaluation and Generate Forecast routes, protected DocTypes and indexes, maintainer
   Desk Access, effective permission denials and legacy Approved MM/MTS reads. Use read-only
   smoke checks and confirm legacy digests and stock/operational baselines. Confirm zero
   historical imports as part of deployment before lifting maintenance.
5. On a failed migration, asset build, permission, smoke or consistency gate, stop target
   services, restore the verified predeployment database, files, private controls, source and
   asset mappings, and verify the baseline before resuming the prior runtime. Record recovery
   and stop deployment progression.

This request includes deployment and verification only. Authorizing historical registration,
cutoff, pilot reuse or the official import requires the separately recorded dataset decision.
T038 execution and T039 remain gated by owner authorization.

## T038 main-site deployment — 2026-12-02

The owner approved the existing-app upgrade on `lmd.localhost`, Bench `/workspace/development/lmd-bench`,
Company **LED Manufacturing Demo**. Live database identity was
`(_6210acf5fcea76c9, _6210acf5fcea76c9@%)` on `lmd-mariadb:3306`. The deployed release is
`/workspace/development/lmd-release-candidates/feature01-55b21e15ecfe/custom_apps/led_planning`. The app and asset links resolve to that release.
All 215 entries match candidate SHA-256
`55b21e15ecfecd11cba13b6a7f786322dd670ab4ba44790129fed511cb1196c8`.
Frappe remained 16.56.0 at `49789a1711d4dde2be9c6888efe35651465f4b64`,
ERPNext 16.54.0 at `495380b59c8701629f25089bd3807e6ddf7f26c6`, and led_planning 0.1.0.
[Deployment result](/workspace/development/feature01-test-bench/evidence/t038-deployment-20261202/deployment-result.json).
[Pinned manifest](/workspace/development/feature01-test-bench/evidence/t037-pilot-20261202/candidate-source.json).

### Backup, deployment and verification

- The retention-free native backup captured database, public/private Files and site config.
  The isolated restore matched 766 tables, five MariaDB sequences, business rows and File
  trees. Native restore disabled the isolated scheduler and refreshed that setting’s timestamp.
  The isolated migration and native in-place rollback then restored all 771 SQL object
  fingerprints exactly. The Test Site recovered its 769 original UAT fingerprints and
  resumed. Original target config, assets, paths and backup files are retained.
  [Backup checksums](/workspace/development/feature01-test-bench/evidence/t038-deployment-20261202/backup-checksums.json).
  [Exact isolated rollback proof](/workspace/development/feature01-test-bench/evidence/t038-deployment-20261202/isolated-rollback-proof.json).
- Native `bench --site lmd.localhost migrate`, `bench build --app led_planning` and
  `bench --site lmd.localhost clear-cache` succeeded. The first site encryption key was
  created for Feature 01 seals after confirming the target had no existing key or encrypted
  authentication rows. Its config file is mode 0600. The Bench runtime uses the existing
  process definitions with debugging disabled for the web process. Web, worker, scheduler
  and Socket.IO are running. The site left maintenance after HTTP and protected-route checks.
  [Runtime verification](/workspace/development/feature01-test-bench/evidence/t038-deployment-20261202/post-start-verification.json).
- Schema, patch, unique indexes, Workspace, Sidebar and both Pages passed. The import role
  has Desk Access disabled. Existing role assignments and Custom DocPerm rows match.
  Effective Demand Planner role permissions were evaluated without provisioning users.
  This target has only Administrator and Guest. The existing Administrator could read the
  sanitized legacy record and was denied importer authority. Guest could not read the
  protected Forecast Version API or bypass Desk login.
- Read-only smoke passed for the five requested paths. Evaluation has an empty result list.
  Generate Forecast with valid filters stopped for missing certified history. The five
  existing Approved Forecast Versions retained their original business fields and valid
  legacy seals. Legacy conversion returned 270 rows, MM returned 15 demand rows and MTS
  returned one. No historical Dataset, evidence, Evaluation or synthetic Sales Order was
  created. Reservations, stock, ledgers and native business records matched.
  [Pre-start backend smoke](/workspace/development/feature01-test-bench/evidence/t038-deployment-20261202/target-smoke.json).
  [Post-start business checks](/workspace/development/feature01-test-bench/evidence/t038-deployment-20261202/post-runtime-business-check.json).
- The first runtime start refreshed `Company.modified` through ERPNext’s scheduled
  Company history job. The runtime was halted briefly to compare the record against the
  verified archive. All Company values and other business records matched. The final
  verifier accounted for that one metadata field and reran HTTP and asset checks using
  canonical `/desk` routes. Preliminary harness corrections to source resolution,
  isolated scheduler metadata, sequence inventory, Administrator permissions and legacy
  Item coverage occurred before the main cutover. No main database rollback was needed.
  [Post-start disposition](/workspace/development/feature01-test-bench/evidence/t038-deployment-20261202/post-start-integrity-disposition.json).

Use **[lmd.localhost Desk](http://lmd.localhost:18013/desk)**. All 36 frozen baseline
hashes and 29 research manifest checks match. Native core commits and tracked source are
unchanged. The Save response-contract and fresh-install exceptions remain in force.
[Source and frozen verification](/workspace/development/feature01-test-bench/evidence/t038-deployment-20261202/source-and-frozen-verification.json).

**Disposition.** T038 deployment and verification passed. **38 of 40 tasks are checked.**
The separate T039 import decision and T040 acceptance remain open.

### Prepared T039 official historical import authorization

Authorize official registration, cutoff and bounded native import **only on
`lmd.localhost` for LED Manufacturing Demo**, using the deployed candidate and the
following exact offline proposal. No import authorization is implied by T038.

| Property | Requested value |
|---|---|
| Dataset version and seed | `SYN-SO-20270101-v1`, `20270101` |
| Complete manifest range | 2024-01-01 through 2027-06-30 |
| Requested authorized cutoff | **2026-12-01** |
| Manifest SHA-256 | `f4d89e0bf1080f48b31a4ef352cb53d6da20e056a41ca81c843083247d7de63c` |
| Merkle root | `03ceab60396f95dcbfd4b6ed9629101af3baab998db86da25f740f52ca721bc4` |
| Bound | 20 dates per batch, at most 1,066 certified dates and 1,066 orders with 2,521 lines through cutoff |
| Synthetic masters | `Feature 01 Synthetic Customer`, `Finished Goods - LMD`, the three approved Items in Nos, VND Standard Selling |

Use the fixed approved generator patterns and exact price/warehouse configuration in the
[offline proposal](/workspace/development/feature01-test-bench/evidence/t038-deployment-20261202/t039-proposal.json). The owner must name the non-Administrator
maintainer and authorize the limited master prerequisites. The target has no synthetic
Customer, no 2024/2025 Fiscal Years and no named import maintainer. Verify or authorize
the missing masters, dated prices and scope before registration. Bind the approved site,
Company, named maintainer, proposal, fresh recovery reference and maximum cutoff in the
site-private policy only after approval. Take and verify a fresh target recovery point,
then reconcile stock, reserves, ledgers, downstream records, exact retries and per-date
certification after each batch. Stop on any mismatch. Keep all post-cutoff quantities and
the full manifest off ERPNext. No owner policy or operational import was created during T038.

## T039 official historical import

The owner authorized one official import on `lmd.localhost` for **LED Manufacturing Demo**.
The approved maintainer was `feature01-import-maintainer@lmd.localhost`. The scope was
`SYN-SO-20270101-v1`, seed `20270101`, manifest dates 2024-01-01 through 2027-06-30,
and authorized cutoff **2026-12-01**. The pinned manifest digest
`f4d89e0bf1080f48b31a4ef352cb53d6da20e056a41ca81c843083247d7de63c` and Merkle root
`03ceab60396f95dcbfd4b6ed9629101af3baab998db86da25f740f52ca721bc4` matched the owner authorization.
[Owner decision](/workspace/development/feature01-test-bench/evidence/t039-import-20261202/owner-receipt.json).

The main runtime stopped for maintenance. A fresh complete database and Files backup passed
isolated native restore and exact same-schema replay across **774 SQL objects**.
The isolated UAT database, files and original queue/search fingerprints were restored before
reopening its listener. Only the approved Customer, Fiscal Years 2024/2025 and temporary
non-Administrator maintainer were provisioned. The three role definitions and prior user
assignments remained in place. Import credentials stayed in memory and native encrypted storage.
[Backup checksums](/workspace/development/feature01-test-bench/evidence/t039-import-20261202/backup-checksums.json).
[Exact recovery proof](/workspace/development/feature01-test-bench/evidence/t039-import-20261202/isolated-rollback-proof.json).

| Metric | Expected | Actual |
|---|---:|---:|
| Certified dates | 1,066 | 1,066 |
| Closed Sales Orders with reservation off | 1,066 | 1,066 |
| Sales Order lines | 2,521 | 2,521 |
| Item-date observations | 3,198 | 3,198 |
| LED-DOWNLIGHT-9W, Nos | 14,725 | 14,725 |
| LED-DOWNLIGHT-12W, Nos | 12,129 | 12,129 |
| LED-INDUSTRIAL-CUSTOM, Nos | 1,917 | 1,917 |
| Combined demand, Nos | 28,771 | 28,771 |

The native run reconciled **54 batches**, 20 dates per full batch and six dates
in the final batch. The measured import and batch reconciliation time was
**4,361.903 seconds**, with **0 transport retries**.
A deliberate exact replay of December 1 returned the existing committed order and unchanged
generation 1,066. The certified prefix covers every date from **2024-01-01 through 2026-12-01**.
[Per-batch reconciliation](/workspace/development/feature01-test-bench/evidence/t039-import-20261202/batch-reconciliation.jsonl).
[Final reconciliation](/workspace/development/feature01-test-bench/evidence/t039-import-20261202/final-reconciliation.json).

Stock quantities, reservations, the stock/general ledgers, existing forecast records,
existing Customer/Fiscal Year records, Item Prices and native downstream documents matched the
pre-import baseline. ERPNext initialized **3 zero-balance Bins**.
The order idempotency and uniqueness checks passed. MM/MTS excluded the certified orders from
operational commitments and native Production Plan returned zero candidates. A read-only
weekday-mean forecast source check used the certified December 1 origin and produced
84 projection rows. No Forecast Version or operational document was saved by verification.

The higher-cutoff request was denied using metadata only. The reader requested the full range
and returned just the 3,198 certified historical observations. Post-cutoff quantities stayed
offline. The temporary API key and secret were removed, active sessions cleared and the
maintainer disabled with audit identity retained. Main runtime and isolated UAT both returned
`pong` after normal operation resumed. All 215 candidate file hashes and 65 frozen research
checks matched. [Credential status](/workspace/development/feature01-test-bench/evidence/t039-import-20261202/credential-status.jsonl).
[Runtime resume](/workspace/development/feature01-test-bench/evidence/t039-import-20261202/runtime-resumed.json).

### T040 acceptance readiness

The integration chain carries forward the accepted Manual UAT, the separately approved pilot,
the applied upgrade and recovery checks, and the reconciled official import. This run closes the
T039 evidence for FR-032–040, BR-015–020, AS-031–040 and SC-009–012. The Save response-contract
exception and unverified fresh-install compatibility remain as owner-approved limitations.
Synthetic quantities are ordered demand for planning. This run recorded no fulfillment,
realized revenue, payment, accounting posting or stock movements.

At T039 close, **39 of 40 tasks were checked**. The final owner decision is recorded below.

### Final owner acceptance — 2026-12-05

The owner explicitly accepted [T040 and the documented limitations](acceptance.md#final-owner-decision-and-convergence) for the existing-app upgrade and the historical prefix through 2026-12-01. The [Golden Demo recovery guide](recovery.md) records all 24 original checksum matches, archive readability, the bundled owner policy and legacy cutover, and the separately checksummed runtime supplement. Post-T039 full restore verification remains unexecuted. T040 is complete and the authorized convergence review appended zero tasks. Reviewer-owned checklist marks were preserved.
