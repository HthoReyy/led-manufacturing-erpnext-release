# Forecasting amendment live UAT and recovery

**Date** 2026-12-07 UTC
**Owner authorization** One isolated window on `feature01-test.localhost` for `feature02-forecasting-b7ae6d059866`, covering backup and recovery, temporary mappings, live fixtures and browser checks.
**Candidate** 232 source files, SHA-256 `b7ae6d05986682ce61561e94eb28847b5d063c30683963ec5c6412c0d9aa6ff8`. All staged source hashes matched before cutover and again before recovery. [Source identity](/workspace/development/lmd-release-candidates/feature02-forecasting-b7ae6d059866/source-identity.json)

## Results

| Verification | Final result |
|---|---|
| Live functional scenarios 01–14 | 14 passed. First-block equivalence, calendar lengths and cutoff, multi-block OLS/WLS/PPC-WLS, both direct methods, isolation from future actuals, coherent finite output, scoped denials, and explicit method failure. The leap-year check used shifted fixture dates because February 2028 exceeds the live dataset’s 366-day horizon. |
| Forecast Evaluation | Five methods scored the same 28 certified target dates at leads 62–89. The v2 reference linked to generation, v1 and lead mismatches were rejected, and a failed method excluded the common period. The existing evaluation record was unchanged. |
| Signed review and planning | Exact forecast rows survived Draft Save, idempotent replay and manager approval. Tampered and expired previews, stale modification and Demand Planner approval were denied. MM and MTS read a sealed legacy, v1 and new v2 Approved Version on the eligible 9W scope. The existing incomplete-order guard rejected 12W planning. |
| Live browser scenario 15 | 12 checks passed across 1366×768 and 1920×1080. Verified Workspace/Sidebar, monthly chart and table, paging, rejection of a delayed stale preview, historical metrics and chart, and the Evaluation → Generate, Version → MM/MTS and MTS → Generate handoffs. The final checkpoints recorded zero unexpected HTTP or console errors. |
| Optional historical approval fixture | A retained valid v1 fallback Draft was unavailable on this site. Its live acknowledgment path was left unexercised. |

[Live functional results](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/live-results.json) · [Browser results](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/browser-verified-results.json) · [Protected-table checks](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/close-guards.json)

The initial runs used a sparse 12W history for the positive PPC case and a 12W planning record with an existing order that required review. The successful PPC and planning checks used the eligible 9W fixture. The 12W PPC solve and planning exceptions were independently verified as explicit failures. Browser retests waited for the asynchronous forecast handoff and targeted the actual portal-rendered toolbar menu. Candidate source retained the authorized identity throughout. [Initial live results](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/initial-live-results.json) · [Initial browser results](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/initial-browser-results.json)

## February 2027 WLS

| Evidence | Demand source | Forecast | Average | Scope |
|---|---|---:|---:|---|
| Live isolated Desk and signed preview | Isolated certified 12W quantities through Dec 1, 2026 | **6.67 Nos** | **0.24 Nos/day** | 28 shown, 89 saved |
| Offline replay under the staged engine | Official accepted historical prefix through Dec 1, 2026 | **371.56 Nos** | **13.27 Nos/day** | 28 target dates, 89 internal dates |

The live total was `6.671079791909614049480`. The independent WLS expectation matched all 89 live daily predictions within `9.86e-16`, inside the approved `1e-8` tolerance. The official replay total was `371.5570938826669`, also within tolerance. The histories contain different verified Sales Order quantities. [Numerical result](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/live-records.json) · [Live Forecast Evaluation screenshot](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/screens/forecast-evaluation-desktop.png) · [Live Workspace screenshot](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/screens/workspace-desktop.png)

## Recovery

The private database identity was `('led_feature01_test', 'led_feature01_test@localhost', 1)`. The isolated logical archives and the cold working copy were verified before cutover. The booted recovery copy matched all 769 original database table fingerprints.

After the window, the original physical database, site Files and config, asset tree and manifests, and `sources/reviewed` application mapping were restored. All 769 table fingerprints, grants, certification cutoff and generation, queue/search state, and Site contents matched the preflight. All four backup SHA-256 hashes reverified. The isolated MariaDB, Redis, Desk listener and Chromium debugger returned to stopped.

The LTR and RTL stylesheets were built in isolated scratch with explicit output paths, and the served bytes matched their staged hashes. Thirteen protected historical and planning tables matched the isolated baseline before recovery. No inventory or native planning transactions were posted during this window. Main still serves Feature 01. Its 215 source hashes, five asset files, two manifests and two configs, plus all 65 frozen verification entries and archived Feature 02 source, matched their baselines again after recovery. [Recovery status](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/recovery-status.json) · [Main integrity](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/main-after.json)

## Execution record

Guarded commands ran under the existing isolated Bench Python, Frappe 16.56.0 and ERPNext 16.54.0. The live module and close checks used `env/bin/python runtime/no-network.py env/bin/python` from the isolated `sites` directory. The verified asset stage ran the named-site `migrate --skip-search-index` and `clear-cache` through the Bench's isolated wrapper. Headless Chromium 151 used the guarded loopback Desk listener and actual role-scoped HTTP calls. Diagnostics and recovered state were retained in this window’s evidence directory. [Guarded migration](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/migrate.log) · [Live test command source](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/live.py) · [Browser command source](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/browser.mjs) · [Restore log](/workspace/development/feature01-test-bench/evidence/forecasting-amendment-uat-20261207.vSl01x/restore.log)

This report closes the authorized isolated UAT window. Owner acceptance and any later main deployment are separate decisions.
