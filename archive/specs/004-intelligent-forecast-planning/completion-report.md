# Feature 004 implementation and verification

> Accepted by the owner on December 19, 2026; see the [acceptance record](acceptance-record.md). Statements below about open review, no commit or pending acceptance describe the time of the report.

> Corrected on December 19, 2026. The original report stated that Material Planning had run from LED-FC-00015; that run had calculated on LED-FC-00016 because of a navigation defect. The defect is fixed and the journey was rerun. See [acceptance corrections](acceptance-corrections.md) and the [original report](integration/original-evidence-20261219/completion-report.md).

Feature 004 adds per-Item model recommendations to Forecast Evaluation and future date ranges to Generate Forecast, with an explicit method decision and the existing Draft and manager approval workflow. Implementation is on branch `004-intelligent-forecast-planning` at accepted Feature 003 parent `565f412e149606a9dfe158fcd3cf59d3421b4e68`. Technical approval and authority for one disposable test site are recorded in the [owner instruction](technical-approval.md).

## Architecture and affected files

| Workflow | Actual path through the application |
|---|---|
| Evaluate | Forecast Evaluation page → `adapters.forecast_evaluation.run` → `services.forecast_evaluation.run` → existing `engine.forecast_evaluation.evaluate` → `engine.forecast_recommendation.derive_recommendation` on retained evidence. Lookup and series pages recheck source permission. |
| Generate | Generate Forecast page → `adapters.forecast_generation.preview` → `services.forecast_version.preview` → `projection_for` checks dates and exact compatibility, then calls the existing operational forecast engine. `selection_for` rederives the admissible decision from Evaluation evidence. |
| Save and approve | `services.forecast_version.save` rechecks scope and signed choice, encrypts the decision envelope, and inserts the Draft through the existing controller. A separate manager action calls `approve`. |
| Display and consume | Version form → `adapters.forecast_version.decision` → permission-scoped decision projection. Explorer, MM, MTS and MRP consume the original Approved daily-row shape. |

The [file inventory](evidence/affected-files.tsv) records the actual paths and hashes. The test layout consolidates feature-specific profile, Version and downstream checks into two new Python modules and one JavaScript suite, with the baseline tests reused by the full regression runner. No schema migration was needed. The [implementation evidence](implementation-evidence.md) describes the versioned envelope, legacy token and rollback boundaries.

## Disposable-site and browser verification

The [isolation attestation](integration/isolation.json) records an unused `led-f004-test.localhost` and `led_f004_test_20261217`, a distinct database account, a dedicated loopback Redis instance with three namespaces, and restoration of 769 tables from the checksum-verified golden backup. The Frappe application maps to the Feature 004 worktree. Scheduler, outgoing email, external integrations and operational release were disabled. [Historical record evidence](integration/legacy-preservation.json) documents the copied data and site-bound seal behavior.

On December 18 the site had a certified origin of December 1. As Demand Planner, the API replay used Evaluation `qhjnode6st` with three complete 33-day periods, 99 daily pairs and first lead 18. Weekday Mean ranked first at 11.84% WAPE, compared with Seasonal Naive at 14.87%. After explicit selection, two concurrent Saves returned the same Draft `LED-FC-00014` with one creation and one reuse. The requested December 19–January 20 range totaled 441.375 Nos over 33 days. The Version stored all 50 days of coverage. A separate Manufacturing Manager with the existing Auditor read role approved it. The manual Approved Version `LED-FC-00016` stored identical daily rows.

The actual MariaDB column reported LONGTEXT. For the recommended Version the signed provenance was 28,819 UTF-8 bytes, including the 5,560-character encrypted envelope. The manual Version used equal-length ciphertext. An Auditor could open the Version, then received the same decision response for hidden evidence and no evidence. Browser verification also found that Frappe displayed messages from rejected list candidates even after those candidates were filtered out. The fixes mute those messages only during permission-filtered discovery and preserve the explicit rejection of user-supplied incompatible evidence.

Chromium demonstrated an independent exact profile with five compared methods and PPC-WLS selected. PPC-WLS and WLS tied on WAPE, RMSE, MAE and Bias, and PPC-WLS was listed first by name order only. This result does not show that PPC-WLS is more accurate. The requested December 19–January 27 range had 40 days and 57 stored days. The Demand Planner saved `LED-FC-00015` as Draft and the Manager approved it. [Forecast Evaluation screenshot](integration/forecast-evaluation.png) · [Generate Forecast screenshot](integration/generate-forecast.png) · [Approved Version screenshot](integration/forecast-version-approved.png) · [Browser replay](integration/browser-guide.md).

## Verification results

| Check set | Passed | Failed | Errors | Skipped |
|---|---:|---:|---:|---:|
| Site-free application regression, 50 modules | 363 | 0 | 0 | 0 |
| Node UI execution against the actual Desk scripts | 7 | 0 | 0 | 0 |
| Node Forecast Version navigation into MM and MTS (December 19 correction) | 16 | 0 | 0 | 0 |
| Chromium navigation scenarios (December 19 correction) | 14 | 0 | 0 | 0 |
| Disposable-site API and database checks | 9 | 0 | 0 | 0 |

The first two rows were rerun after the December 19 correction with the same totals. The disposable-site API and database checks were not rerun because no server code changed.

The [application regression log](evidence/site-free-regression.log) excludes the three frozen experiment modules exactly as the baseline runner specifies. The [UI log](evidence/ui-node.log) covers the recommendation rationale, empty result, exact profile and paging, manual or recommended selection, changed Item scope, date defaults, stale response suppression and the Version decision view. [Acceptance results](acceptance-results.md) and [traceability](traceability.md) map the 20 cases to executed evidence and implementation tasks.

The [site acceptance guide](integration/site-acceptance.md) records the actual commands, fixture roles, checks and readbacks. An initial run expected a different error string after the planner was correctly denied self-approval. A later run confirmed that the bare Manufacturing Manager lacked certified source Read. The separate disposable manager used the existing LED Auditor read role. Standard datetime serialization needed a correction in the test driver. The final tail reran confidentiality, downstream calculations and preservation using the same two already-Approved Versions. [Attempt results](integration/site-attempts.json) · [Final site checks](integration/site-results.json).

Live downstream comparison found 33 Explorer rows and 396 Material Planning rows, with one MTS Item. The recommended and manual Versions gave equivalent quantities and dates. The Production Planner saved `LED-MRP-00017` for MM and `LED-MRP-00018` for MTS; both retained Calculated status. The protected comparison includes six original Forecast Versions, four Evaluations, 1,066 certified days and 2,521 historical Sales Order Items. The isolated native Material Request, Stock Ledger and GL tables stayed empty. Release remained disabled.

## Workload measurement

The [full sample results](evidence/workload.json) record 40 generation configurations and 16 evaluation configurations, each sampled three times. All 168 samples completed. The two historical windows in every evaluation were retained. Single-method evaluation controls correctly returned insufficient recommendation evidence. The measured PPC-WLS generation blocks converged in this fixture, and a separate regression test exercised a non-converged PPC solve and its exclusion.

| Configuration | Requested days | Full coverage | Output rows | Median wall time | Max wall time | Max traced memory |
|---|---:|---:|---:|---:|---:|---:|
| 3 Items, Seasonal Naive | 350 | 366 | 1,098 | 0.014 s | 0.014 s | 1.20 MB |
| 3 Items, Weekday Mean | 350 | 366 | 1,098 | 0.024 s | 0.024 s | 1.25 MB |
| 3 Items, OLS | 350 | 366 | 1,098 | 1.305 s | 1.385 s | 2.42 MB |
| 3 Items, WLS | 350 | 366 | 1,098 | 1.366 s | 1.411 s | 2.43 MB |
| 3 Items, PPC-WLS | 350 | 366 | 1,098 | 2.103 s | 2.115 s | 2.45 MB |
| 3 Items, all 5 methods, 366-day profile, 2 periods | 366 per period | 366 per period | 10,980 | 11.112 s | 11.306 s | 13.65 MB |

The longest measured CPU sample was 11.306 seconds. The fixture uses one synthetic demand seed and Python allocation tracing on this host. These samples measure computation with tracing overhead, and exclude database authorization and browser rendering. They establish bounds exercised by this matrix rather than a production latency guarantee.

## Preservation

Both protected checkouts, the original app mapping and main configuration hashes matched their recorded baseline. Feature 003’s preparation and release controls, source certification and frozen experiment files remain protected. The [preservation record](evidence/preservation.json) reports the repository and configuration checks. The isolated integration report records the database comparisons separately.



## Task completion and implementation choices

All 33 implementation tasks are complete. The verification fixtures were consolidated into feature-specific modules while the existing full numerical/consumer suites were reused. The actual file inventory records those paths. Two fixes discovered in live Chromium suppress rejected-record messages during compatibility discovery and Forecast Version picker filtering. The permission predicates and explicit user error paths retain their existing behavior. The latter required a focused change to feature01_access.version_query and a regression test, beyond the initial affected-file list.

The first December 19 Chromium replay was reported as Material Planning from LED-FC-00015, but had calculated on LED-FC-00016. After the navigation correction, the journey was rerun and calculated on LED-FC-00015, confirmed from the calculation request and the screen. It created no native transaction. See the [browser result](integration/browser-material-planning.json), [Material Planning screenshot](integration/material-planning.png) and [all navigation scenarios](integration/browser-navigation-after.json). [Keyboard verification](integration/browser-keyboard.json) records a date edit clearing the prior Save action and rejection of a historical From Date.

## Limitations and review

Historical seals remain bound to their original site. The copied records passed original-site signature recomputation and byte-preservation checks, and the test site correctly rejects their original site authority. New records exercise normal read, approval and consumption on the disposable site.

The new server reads the legacy and new encrypted payloads. A pre-feature server cannot interpret the new structured envelope. Keep a compatible decoder during a recovery or apply a forward fix as described in implementation-evidence.md. The owner accepted this limitation on December 19, 2026. Approved historical records were preserved.

Manufacturing Manager alone cannot approve a Forecast Version because it lacks Read on Company, Item, Warehouse and Sales Order. The [permission assessment](approver-permission-assessment.md) sets out the options; no permission was changed.

The numerical and service cases use controlled fixtures. The browser checks use Chromium on the attested disposable runtime. Real-time socket delivery was unavailable on that development server, while HTTP and page calculations completed. The isolated runtime initially needed its existing CSS bundle staged at the manifest path. Screenshots use that unchanged stylesheet. Production traffic, other browsers, accessibility assistive technologies and enterprise qualification were outside these checks.

The original Feature 003 checkout, main checkout state, main/demo mapping and site configurations match the baseline preservation record. No commit, push, merge, main deployment or operational enablement occurred. The 24 reviewer-owned checklist items remain open for human review.


## Convergence and evidence index

The [Spec Kit Converge result](convergence.md) records zero remaining findings. All 33 implementation task markers are complete. Human acceptance and the reviewer checklist remain with the owner. The [completion validation](evidence/completion-validation.json) checks the artifact inventory, executed outcomes and protected workspace.

[Implementation and commands](implementation-evidence.md) · [20 acceptance results](acceptance-results.md) · [Demonstration](demo.md) · [Live site acceptance](integration/site-acceptance.md) · [Browser replay](integration/browser-guide.md) · [Workload samples](evidence/workload.json).

Execution was interrupted by automatic approval-review usage limits. Work resumed after each reset and kept previously completed evidence. Browser startup on December 19 initially used the wrong working directory and failed to log in. Restarting the disposable worker from its attested sites directory resolved it, and the completed Material Planning replay is retained. The final Python/Node suites passed after the production fixes. The Material Planning claim in the original version of this report was an exception: its replay did not check the Version on screen. It has since been corrected.
