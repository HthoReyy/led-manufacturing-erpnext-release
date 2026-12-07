# Feature 02 release preflight — 2026-12-07 UTC

## Decision

The owner accepted the completed isolated UAT subject to the targeted checks and authorized deployment of only `feature02-forecasting-b7ae6d059866` under those conditions. The exact reviewed 232-file source manifest matched the checkout and isolated UAT record before testing. Its SHA-256 is `b7ae6d05986682ce61561e94eb28847b5d063c30683963ec5c6412c0d9aa6ff8`. It retained the original Feature 02 UI and all sixteen amendment changes. The Dashboard budget test identified a material release gap. The deploy, backup window, migration, restart and new-version main smoke remain pending separate authorization for the replacement. [Reviewed manifest](/workspace/development/lmd-release-candidates/feature02-forecasting-b7ae6d059866/candidate-source.json)

The workspace is on branch `002-planning-experience-dashboard` at `282581286ee8e913994b6432f32a03eb9273814b`. The active feature is `specs/002-planning-experience-dashboard` as resolved by installed Spec Kit using `.specify/feature.json`. Original Feature 01 acceptance, archived Feature 02 UAT, amendment UAT and reviewer checklist markers were retained. [Original Feature 02 UAT](uat-release-evidence.md) · [Amendment UAT](forecasting-amendment/live-uat-evidence.md)

## Numerical and UAT disposition

On the sparse isolated certified 12W prefix, the first PPC block at 2026-12-01 hit the existing projected-gradient solver's 4,000-iteration limit at tolerance `1e-8`. The first 14 days had a feasible band of 5.225–5.775 Nos. The path at the cap satisfied the lower bound. With a diagnostic cap raised in memory, the same input reached the configured tolerance at iteration 8,832, with 5.225 Nos in the protected prefix. This identifies a numerical convergence limit on admissible input. The accepted design keeps the original solver and requires explicit failure without returning the internal baseline. No solver, forecasting, or history change was required.

Acceptance scenarios 01–14 map to the fourteen final functional results. Scenario 15 maps to the six Desk flows at both widths, giving twelve browser checkpoints. The v1 fallback acknowledgment test stays unexecuted because the isolated site had no retained eligible v1 fallback Draft. The archived official WLS replay was 371.5570938826669 Nos and 13.269896210095247 Nos/day, with 28 requested and 89 continuous days, within the approved `1e-8` tolerance. The revised application has not been run on main. [Acceptance trace](/workspace/development/lmd-bench/verification/feature02-release-preflight-20261207.dpp45I/acceptance-trace.json) · [Numerical UAT results](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/live-records.json)

## Dashboard budget correction

The [approved contract](contracts/planning-dashboard.md#authorization-and-bounded-reads) allows 200 candidate identities shared across source and linked-record lookups, plus one exhaustion probe. The reviewed candidate opened a linked Forecast Version as identity 201 after admitting 200 run candidates. The Dashboard selects at most two concurrent section requests, so this gap was in the server-side candidate budget.

The replacement admits targeted protected records before expansion, charges explicit MRP run authorization dependencies to the same request budget, and defers the single lookahead until the budget is exhausted. The ordinary MRP authorization path uses its original permissions with no Dashboard admission check. The linked dependency check fails closed with no partial count. The focused Dashboard and MRP access suites passed **26 tests**, including three new boundary checks.

**Replacement** `feature02-forecasting-df62db25b2d3` · 232 hashed files · SHA-256 `df62db25b2d304cd927558191c4e37c51d19cfe2b7232ae5611bd96b8fe7ec58`. The three file differences from the reviewed candidate are Dashboard accounting, the request-local MRP scope accounting seam, and the regression tests. [Replacement manifest](/workspace/development/lmd-release-candidates/feature02-forecasting-df62db25b2d3/candidate-source.json) · [Diff inventory](/workspace/development/lmd-release-candidates/feature02-forecasting-df62db25b2d3/source-identity.json)

## Main and completion

Main still maps to Feature 01 on `/workspace/development/lmd-bench`, with the current `Procfile.runtime` and listener on 18013. A read-only main-site check confirmed Company `LED Manufacturing Demo`, certified `SYN-SO-20270101-v1` through 2026-12-01, **1,066** historical Sales Orders, **2,521** lines, **3,198** item-day observations and **28,771** Nos. The 215 deployed source hashes, five app assets, both asset manifests, both configs and all 65 frozen checks matched baseline. [Main read-only baseline](/workspace/development/lmd-bench/verification/feature02-release-preflight-20261207.dpp45I/main-readonly-baseline.json) · [Integrity result](/workspace/development/lmd-bench/verification/feature02-release-preflight-20261207.dpp45I/integrity.json)

The active Feature 02 has 21 of 22 tasks complete. T022 awaits the authorized replacement rollout and actual main-site smoke. The amendment has 12 completed tasks. Spec Kit convergence prerequisites resolved the active Feature 02 artifacts. Final convergence awaits completion of the release gate. No reviewer checklist item was changed. [Tasks](tasks.md)

[Main Desk](http://lmd.localhost:18013/desk). The active launcher is equivalent to:

```sh
cd /workspace/development/lmd-bench
/home/frappe/.local/bin/honcho start -f Procfile.runtime
```

[Git inventory and commit proposal](release-git-inventory-20261207.md)
