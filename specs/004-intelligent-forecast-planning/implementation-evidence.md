# Feature 004 implementation and verification record

Owner approval was received in attachment `829babbf-91c6-4270-8643-9aa4aaffa8db/Pasted text.txt` and is retained as [technical approval](technical-approval.md). Scope is the Feature 004 worktree at accepted Feature 003 parent `565f412e149606a9dfe158fcd3cf59d3421b4e68`. Original Git, app mapping and configuration hashes are in [workspace-baseline.json](workspace-baseline.json).

The recommendation policy derives from immutable retained Evaluation detail and provenance. It verifies fingerprint, cohort, common dates/origins and actual totals before ranking. Historical calendar/fixed inputs retain their existing service path. The added explicit profile mode uses the existing evaluator with the selected target duration and lead gap. The forecasting and reconciliation engines remain at the accepted source revision.

New previews check future dates against the site business date and certification origin. Save repeats this check before first insertion. The signed decision claim is independent of the projection claim and binds server-derived policy and digest. An exact successful retry verifies the saved semantic selection, approval-independent source rights, and selected Evaluation Read rights. Existing Version consumption checks the forecast and its sources independently of Evaluation Read.

## Storage and recovery

The existing `provenance_json` is a Frappe Code field, mapped to MariaDB LONGTEXT. The new payload is a 4,096-byte canonical, zero-padded, authenticated Fernet envelope. Both new selection modes produce a 5,560-character ciphertext. Site-free tests exercise maximum Unicode Item and evaluation reference lengths, malformed envelopes and tampering. The 8,192-character preview token limit is enforced before returning a token. The stored summary is bound by the digest and is reconstructed on first Save. No schema, field, index, backfill or CORE change is required.

The new server decodes legacy 560-byte encrypted reference payloads and preserves the outer site-bound seal format. Legacy in-flight tokens follow the current operational date check on their first Save. The older server lacks the new envelope decoder. Keep a compatible decoder on any server that may read new Versions. For a recovery, restore the reviewed decoder and forward-fix the failing deployment, then verify both formats before reopening traffic. A pre-feature backup restore belongs in a separately authorized recovery environment, with reconciliation of any later authorized records. Never rewrite or reseal a historical Approved Version to simulate a successful downgrade. The owner accepted this compatibility limitation and recovery strategy on December 19, 2026.

## Verification commands

Run from the Feature 004 worktree, with `PYTHONPATH=$PWD/custom_apps/led_planning` and `PYTHONDONTWRITEBYTECODE=1`.

- `/workspace/development/lmd-bench/env/bin/python -m led_planning.tests.feature003_site_free`
- `node custom_apps/led_planning/led_planning/tests/test_forecast_planning_ui.js`
- `node custom_apps/led_planning/led_planning/tests/test_forecast_navigation_ui.js` (Forecast Version hand-off into MM and MTS; see [acceptance corrections](acceptance-corrections.md))
- `/workspace/development/lmd-bench/env/bin/python custom_apps/led_planning/led_planning/tools/measure_forecast_planning.py --seed 20270101 --items 1,3 --methods seasonal_naive,weekday_mean,ols,wls,ppc_wls --horizons 1,28,90,366 --profile-cases 1:0,45:16,90:0,366:0 --output specs/004-intelligent-forecast-planning/evidence/workload.json`
- `git diff --check` and the recorded hash/status comparisons for both protected worktrees.

The site-free runner excludes execution of EXP-01, EXP-02 and EXP-03. Its deliberate bootstrap rollback fixture logs a status of FAIL during a passing test. The aggregate SITE_FREE_RESULT reports the suite outcome. The workload uses a fixed synthetic fixture and Python allocation tracing, which adds overhead and does not measure database or browser throughput. See the completion report for actual results and the isolated commands used.
