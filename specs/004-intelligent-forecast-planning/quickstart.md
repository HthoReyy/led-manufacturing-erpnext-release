# Future implementation validation guide

The owner approved implementation and verification in [technical approval](technical-approval.md). See the completion report for executed results and [acceptance cases](acceptance.md) and [interfaces](contracts/forecast-planning.md) for expected behavior.

## Source-only unit/regression and measured workload

From `/workspace/development/lmd-bench/feature004-specification`, after implementation:

```sh
export PYTHONPATH="$PWD/custom_apps/led_planning:${PYTHONPATH:-}"
export PYTHONDONTWRITEBYTECODE=1
/workspace/development/lmd-bench/env/bin/python -m unittest led_planning.tests.test_forecast_recommendation led_planning.tests.test_forecast_planning_contracts
node custom_apps/led_planning/led_planning/tests/test_forecast_planning_ui.js
node custom_apps/led_planning/led_planning/tests/test_forecast_navigation_ui.js
/workspace/development/lmd-bench/env/bin/python -m led_planning.tests.feature003_site_free
/workspace/development/lmd-bench/env/bin/python custom_apps/led_planning/led_planning/tools/measure_forecast_planning.py --seed 20270101 --items 1,3 --methods seasonal_naive,weekday_mean,ols,wls,ppc_wls --horizons 1,28,90,366 --profile-cases 1:0,45:16,90:0,366:0 --output /tmp/feature004-workload.json
```

The measurement tool supports these arguments. It constructs deterministic synthetic daily histories (>=308 days before each simulated origin), runs each method separately and full five-method evaluation over at least two feasible windows for each profile, and includes a baseline-only configuration. Record unavailable combinations/exclusions/failures rather than manufacture periods. One and three Items × five methods × four generation horizons gives40 generation cases, plus four profile cases × two Item counts × two method configurations gives16 evaluation cases. Profile evaluation may include excluded windows, which are counted and explained. Measure uncached full evaluation+recommendation and separate generation cost; no certified data, database/network or frozen assets. Save wall/CPU seconds, peak memory (tracemalloc bytes), rows, candidate/period counts, seed/config, Python/library/platform versions, algorithm/policy IDs and Git revision. Repeat measured cases three times, retain individual samples and median/max, never claim a production SLA. High cost is evidence for owner review, not authorization to optimize Feature003 or replace the evaluator.

Pure numerical expected examples: AC02 has WAPE40/MAE2 for both methods; RMSE2 beats sqrt8. AC03 WAPE remains undefined on all-zero actuals, MAE selects. AC04 explicitly distinguishes stable ties from accuracy superiority. Generation must preserve original block/calibration invariants and fail beyond366 coverage.

## Authorized disposable-site verification

Prerequisites: separate owner-confirmed site name, database/Redis separation, disabled notifications/scheduling/operational profile, backup and exact runtime app mapping to approved implementation. Do not rebind existing main or reviewer sites. New test fixture names must be isolated; no actual posting is required to prove this feature. Historical/certified fixtures must be authorized copies, never modified main data. Record actual schema/app/source/runtime versions and business date before execution. If missing prerequisites, mark integration cases blocked, not pass.

For the provisioned, attested disposable runtime, set `F004_TEST_SITE=led-f004-test.localhost` and run from the worktree:

```sh
/workspace/development/lmd-bench/env/bin/python -m led_planning.tests.feature004_site_suite --site "$F004_TEST_SITE" --require-operational-disabled --report /tmp/feature004-integration.json
```

This runner refuses unnamed/main/reviewer sites, require an explicit allowed test-site configuration rather than matching a loose prefix, verify source pin/app map, check isolation before any Frappe init/write, and rolls back transient fixtures. approval/preservation tests may use committed disposable fixtures only under that authorization. Feature 004 uses existing fields and requires no schema migration. It must record fixture identities, actor roles, commands, pass/fail/error/skip counts and database/version conditions.

Use Planner preview/save → separate Manager approval → Production Planner Explorer/MM/MTS/MRP read/calculation. Verify one-day valid forecast can safely reject longer MTS protection; compare arbitrary range to identical full daily rows; MM selected-range defaults do not trim bridge rows. Native operational enablement and issuance remain blocked. Replay old no-selection preview/retry, old ciphertexts, Approved/Superseded/legacy Version reads, new envelope seals/tampering, per-request source/evaluation revocation and generic absent/inaccessible decision responses. Capture before/after hashes for old evaluation JSON/fingerprint and protected Version content/approval/seals.

## UI acceptance

On the authorized isolated site, capture keyboard journeys for all four stories. Include changed Item scope from multi-Item evaluation, historical advisory-only label, explicit “Run compatible evaluation” vs “Continue with manual selection”, lead mismatch, all-zero/tie/insufficient/failed results, native dates and inclusive horizon, loading/stale response suppression, paged long series, no duplicate saves and separate approval. Record screen/route/actions/outcomes and rights, with secrets and internal tokens removed. Page state/context is never authorization.

## Completion evidence

[Traceability](traceability.md) supplies test IDs for AC01–20. Record all unexecuted cases and measured limitations. Preserve Feature003/main mapping/configurations and all frozen/certified evidence. A passing numerical test cannot establish production effectiveness, new permissions or operational qualification. The completion report links each executed result, its environment and its limits.
