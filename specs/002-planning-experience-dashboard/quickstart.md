# Feature 02 verification and rollout guide

**Initial implementation authority, 2026-12-05 UTC.** The owner explicitly approved the ten wireframes, eight dashboard contracts, shared UI, 22 tasks and verification/rollback design, and authorized source implementation and non-mutating checks on `002-planning-experience-dashboard`. Existing Feature 01 baseline is `282581286ee8e913994b6432f32a03eb9273814b`. Both main application mappings resolve to the pinned `feature01-55b21e15ecfe` release. Feature 02 candidate mounts, metadata sync, assets, fixtures and either site listener remain outside this authority. Reverify isolated DB identity only when later authorized for UAT.

## 1. Select the authorized environment

Use a site-free repository process for unit checks. For runtime evidence, request an explicit Test Site and fixture allowance first. The known isolated environment is /workspace/development/feature01-test-bench, site feature01-test.localhost, database identity ('led_feature01_test', 'led_feature01_test@localhost', 1) for DATABASE(), CURRENT_USER(), @@skip_networking. Reverify these, private Redis/MariaDB isolation, actual app source and asset mappings, existing site state, authorized fixtures, and rollback means before testing. Do not use the main site as a test substitute. [Isolated Feature 01 evidence](../001-demand-forecast-evaluation/quickstart.md)

Use the existing guarded launcher and only the selected future suites. Example after implementation and isolated authorization:

```sh
feature_test_bench=/workspace/development/feature01-test-bench
cd "$feature_test_bench/sites"
export PYTHONPATH="$feature_test_bench/apps/led_planning:$feature_test_bench/apps/frappe:$feature_test_bench/apps/erpnext"
"$feature_test_bench/env/bin/python" "$feature_test_bench/runtime/no-network.py" \
  "$feature_test_bench/env/bin/python" -m unittest led_planning.tests.test_planning_dashboard
"$feature_test_bench/runtime/site-bench" --site feature01-test.localhost run-tests \
  --module led_planning.tests.planning_experience_site
```

Run the normal existing focused suites only as affected, such as test_feature01_boundaries, test_material_planning, test_mts_guards, test_mrp_access and test_execution_permissions. Reuse prepared fixtures with certified history. If a fixture or site operation would write business state or create native records, run it only under the separately authorized isolated test allowance. Keep negative and denied/unknown cases in the result log.

## 2. Demonstrate each phase

| Phase | Procedure and expected result |
|---|---|
| A | Open LED Planning as an authorized planner/manager and restricted persona. Verify routes, scope and the eight results from [contract fixtures](contracts/planning-dashboard.md#eight-kpi-projections). Capture IDs, expected totals, complete/capped queries, empty and denied results, and native status after refresh. Confirm one-run totals and zero dashboard writes. |
| B | Open Evaluation → optional Generate, MTS → Generate, and Approved Version → MM/MTS. Switch scope mid-request and test denied/incompatible selections. Compare known fixture results and existing Preview/Draft/Transfer guard behavior. Confirm native selectors, clear coverage scope and required confirmations. |
| C | Open Version, run, Claim, native request and Production Control. Compare actual native status, saved date, fallback and role gates. Show hypothetical evidence separately from execution and reach a permitted native document. Verify a restricted route omits protected links and data. |

## 3. Record rendering and scope evidence

Use an authorized browser viewport of 1366×768 and 1920×1080 with the native Sidebar visible. Record relevant routes, entry click counts, role, Company, warehouse scope, data size and screenshot only where access permits. Use at least two pages of eligible rows, including >50 rows in a representative paged surface. Repeat refresh/navigation at least three times. Record loading, empty, unavailable and failure states, stale-response rejection, table scroll containment and the single active table/chart.

Capture cold and warm first-actionable-summary and next-page elapsed times, query counts or traces where available, the candidate ceiling branch, and the absence of a blocking history fetch on current work queues. Record commands, pass/fail/skip or unrun conditions, content that was actually observed, and links to affected regression evidence. Treat timing as measured evidence for the tested configuration. The main Desk was unreachable in discovery and remains visually unverified in this planning record.

## 4. Prepare release and rollback at the authorization gate

Identify the reviewed source hash and built bundle on the existing isolated Bench, verify exact routes/permissions and prior recovery evidence, and record affected metadata plus the prior app/asset mapping. Give the owner the target candidate, complete backup and rollback steps, readiness evidence and named operator. Separate application/asset and site metadata work from application implementation approval.

If later authorized, build the candidate app bundle with `bench build --app led_planning`, use the approved site-scoped native metadata sync, clear the authorized site's cache and restart the correct runtime. A native migration, if needed for that sync, requires explicit site authorization. Run read-only scope and link smoke checks before normal traffic. Failure triggers the approved source/assets and site metadata rollback, with recovery confirmation. No dataset reimport or frozen research action is part of release preparation.

## Implementation checkpoint and isolated UAT request

The implementation checkout is `002-planning-experience-dashboard` at accepted base `282581286ee8e913994b6432f32a03eb9273814b` with Feature 02 source changes in the working tree. At that checkpoint, the test mapping resolved `apps/led_planning` to `sources/reviewed` and `sites/assets/led_planning` is a directory. The main app and assets remain on the pinned Feature 01 release. That initial authority covered source and site-free verification.

**Proposed owner authorization.** Authorize one UAT window exclusively on `feature01-test.localhost` in `/workspace/development/feature01-test-bench`, database identity `('led_feature01_test', 'led_feature01_test@localhost', 1)`. Within that window:

1. Verify identity, source, app/asset mappings, isolated MariaDB and Redis, outbound controls, listener and current UAT state. Pause only that listener. Capture complete database/public/private Files/config backup, app link target, the real LED asset directory and both asset manifests, queue/search fingerprints and runtime controls. Check hashes and verified recovery before applying changes.
2. Stage a separate, checksummed copy of the final Feature 02 source. Temporarily map only `apps/led_planning`, the LED asset directory and manifest entries on the Test Bench to the staged candidate. Run `bench build --app led_planning` there and apply native metadata sync for the new Page and changed Workspace, Sidebar and list metadata. Use `runtime/site-bench --site feature01-test.localhost migrate --skip-search-index` if native site-scoped sync requires migration. Clear only that site's cache and restart the guarded loopback Desk. Retain the original source target and asset directory for rollback.
3. Reuse certified history and existing test records. Prepare only isolated users/scopes and the minimum Draft, plan, Claim and Material Request fixtures needed to exercise eight readouts, two overlapping runs, one denied warehouse, denied native links and a changed request status. Existing business actions are exercised only on these scoped fixtures. There is no new historical import or direct posting SQL. Compare exact observed outcomes, before/after business identity, click paths and current status reads. Run the guarded suite and the ten-screen browser walkthrough at 1366×768 and 1920×1080. Measure cold/warm first summary and next page and log evidence type.
4. Restore the original app link, asset directory and manifests, verified database and Files/config, and queue/search and runtime state before reopening the prior UAT listener. Compare the recovered data fingerprints and mappings and confirm the health response. Stop on material permission, numerical or recovery issues. This request covers only the isolated window. Main deployment remains a separate decision.

For the isolated harness, set `LED_PLANNING_UAT_CASE` to a private expectation JSON file outside Git. It contains `users` (persona to test-login name), `expected` (all eight sections with persona, scope and expected response fields, plus optional expected rows), `record_links` (persona, scope, authorized names), `denied` (persona, section, scope, expected unavailable flag and forbidden values), and `repeat` (persona, run scope and native Request). Expected values come from the preflight fixture evidence and native read fields. A skipped harness with missing expectations does not satisfy acceptance.

### Short manual UAT walkthrough

| Screen | Task to demonstrate |
|---|---|
| LED Planning Workspace and Sidebar | Open Dashboard first and check Forecasting, Planning and Follow-up. Count paths to each permitted Page, list or record. Repeat as a restricted role. |
| Planning Dashboard | Switch Company and saved run, verify current counts and dated shortage/uncovered rows against the selected run. Inspect native status and the one-Item chart. Test no run, no approvals, unavailable scope, failure and refresh. |
| Forecast Evaluation | Run or open a permitted saved evaluation. Select Item, method and period and check the chart and details against evaluated rows. Open Generate with compatible context. |
| Generate Forecast | Confirm Origin, requested and full dates, method, quantities and UOM. Try an allowed optional evaluation, change a value and check preview refresh. Save only an authorized isolated Draft. |
| MM Planning | Land in Materials with a compatible Version. Inspect scope, effective date, eligible and request-covered quantities, and release timing. Compare results to the prepared baseline and verify existing action guards. |
| MTS Planning | Search items and warehouses, open Generate Forecast directly, and check replenishment decision, scheduled receipt and material exceptions. Verify stale Transfer handling. |
| Forecast Version | Check lifecycle vs verification, coverage, legacy state and authorized Evaluation/MM/MTS links. Verify authorized manager action and restricted approval denial on isolated records. |
| Production Control | Read Work Order exceptions, WIP and planned/actual capacity. Open the hypothetical comparison separately and verify units and native links. |
| MRP Runs | Inspect effective scope, recommendation review and current native Material Request status beside saved data. Confirm a native status change leaves the saved snapshot unchanged. |
| Replenishment Claims | Inspect obligation, warehouse, unit and separate Claim/native state. Open the authorized MRP Run and Material Request. Confirm a hidden native target is unavailable. |

Record actual source, persona, viewport and data size for each run. Verify one active chart or result region after three refresh/return cycles. Keep synthetic local browser captures separate from live Desk, effective role and site timing evidence.

### Executed source and offline verification

From the Feature 02 repository root, the final guarded site-free regression command was:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/custom_apps/led_planning:$PWD/../apps/frappe:$PWD/../apps/erpnext" \
  /workspace/development/lmd-bench/env/bin/python \
  /workspace/development/feature01-test-bench/runtime/no-network.py \
  /workspace/development/lmd-bench/env/bin/python -m unittest \
  led_planning.tests.test_planning_dashboard led_planning.tests.test_forecast_presentation \
  led_planning.tests.test_feature01_boundaries led_planning.tests.test_material_planning \
  led_planning.tests.test_mts_guards led_planning.tests.test_mrp_access \
  led_planning.tests.test_execution_permissions led_planning.tests.test_compare_capacity
```

**57 passed, zero failures and zero skips**, 0.039 s in that run. This covers 16 new dashboard tests and focused forecasting, MM/MTS, permissions and Production Control tests using site-free fixtures. An earlier dashboard run showed two test-harness errors because a mapping's items method shadowed its native items field. The source now reads the child table explicitly, and later runs passed. The native field guard also validates header permission, child table visibility and child scope. Restricted request handling was verified with mocks.

```sh
node /tmp/led-feature02-dashboard-fixture/shared-test.cjs \
  custom_apps/led_planning/led_planning/public/js/led_planning_ui.js
python3 /tmp/led-feature02-dashboard-fixture/nav-test.py
```

**14 shared helper and six navigation metadata assertions passed.** The source check ran `node --check` on 13 JavaScript files, Python AST parsing on 11 Python files, and JSON parsing on six metadata files. Diff and metadata comparison passed. Native DocType changes are confined to list/filter visibility and collapsed Advanced Details. All 215 deployed Feature 01 source hashes, 65 frozen research comparisons and both checklist hashes matched.

```sh
chromium-headless-shell --no-sandbox --disable-gpu --disable-dev-shm-usage \
  --allow-file-access-from-files --virtual-time-budget=5300 --window-size=1366,768 \
  --dump-dom file:///tmp/led-feature02-dashboard-fixture/index.html
# The same command was run at --window-size=1920,1080.
```

**15 of 15 assertions passed at each viewport** against the implemented Dashboard scripts and local charts/styles, using synthetic data and mocked Desk controls. Checks included run identity, native links, two in-flight reads, zero versus missing, chart teardown, repeated page activation and width. Captures are separately labeled offline and stored outside Git. [Desktop dashboard screenshot](/workspace/development/feature02-ui-evidence/dashboard-offline-desktop.png) · [Laptop dashboard screenshot](/workspace/development/feature02-ui-evidence/dashboard-offline-laptop.png)

**Implementation checkpoint disposition.** The source and site-free phase closed 17 tasks. The later authorized live UAT completed the verification below. Design and author checklist marks retain their original values.

## Live UAT and release readiness

The owner authorized the isolated window on 2026-12-05. [Live UAT and release evidence](uat-release-evidence.md) records the invocation, reviewer and restricted roles, all ten Desk screens, actual timings and SQL counts, material repairs, exact candidate source and built assets, and verified restoration to the original Test Site. The screenshot links show live Frappe Desk. Feature 01 remains the deployment on `lmd.localhost`.

Tasks T010, T015, T020 and T021 are complete based on the live evidence. T022 remains open pending explicit owner acceptance. The [prepared request](uat-release-evidence.md#prepared-owner-acceptance-and-deployment-request) defines the separate main-site decision and exact rollout/recovery boundary. Convergence remains pending final acceptance and authorization for `$speckit-converge` against `specs/002-planning-experience-dashboard`.

## Final main release and acceptance, 2026-12-07 UTC

The owner authorized and accepted the replacement candidate, conditional on the successful main release. [Final deployment, live forecast, preservation and limitations](final-main-release-20261207.md) document the passed cutover, 10 read-only screen checks, 371.56 Nos February 2027 WLS result, 774-table continuity, 65 frozen research hashes, and verified rollback preparation. T022 is complete. The existing isolated UAT record remains historical evidence.
