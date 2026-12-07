# Focused acceptance after technical design approval

Use the checkout for site-free tests, then verify the exact source identity and authorized disposable Bench/site before Frappe or browser execution. Reuse certified fixtures. Record commands, source and dataset identity, personas, pass/fail/skip counts, durations and unexecuted checks. Existing Feature 01/02 evidence remains tied to its original source. No application acceptance tests for the revised design have run yet.

| Case | Check and expected result | Level |
|---|---|---|
| 01 | WLS first 28 days matches original successful path and independent 35-node oracle. Check unequal weights and proof of solver execution. | Pure |
| 02 | WLS through a 31-day month applies weighted reconciliation to the later dates and returns exactly 31 visible dates. Cover a complete 30-day month too. | Pure + Desk |
| 03 | With certified cutoff 2026-12-01, WLS for February 2027 uses blocks 3 and 4. For LED-DOWNLIGHT-12W expect total 371.5570938827 Nos, mean 13.2698962101, 28 displayed dates and 89 stored rows per Item. Compare with the [independent calculation](research.md). | Pure + isolated |
| 04 | OLS and PPC-WLS solve successive blocks. Compare OLS to an independent unweighted solve and PPC to an independent active-band optimum/feasibility example, including a short final block and zero-baseline branch. | Pure |
| 05 | Seasonal Naive repeats distinct last-week values and Weekday Mean repeats the verified weekday means over a distant target. Construct history where they differ and prove neither reaches the other algorithm. | Pure |
| 06 | February 2028 has 29 days with an eligible simulated cutoff within 366 days of its end. Cover same-origin horizons 366/367 and a month that overlaps the cutoff or the site business date. | Pure + isolated |
| 07 | Unavailable, discontinuous or short history yields a reason. A verified zero is eligible. Check scoped Company, Item and Warehouse denials. | Pure + isolated |
| 08 | Inject WLS numerical failure and a PPC solver fallback that keeps its method tag. Verify no preview or Draft and appropriate common-period exclusion. | Pure + isolated |
| 09 | Alter data after original origin, including intervening and scored target dates. Verify the same forecasts, calibration weights and PPC anchor. Changed target actuals affect only scoring. Verify predicted days never enter calibration. | Pure |
| 10 | Check finite nonnegative quantities, independence of base levels, coherence of all 35 modeled nodes, correct visible partial interval totals, and invariant shared prefix on extension. | Pure |
| 11 | Compare generation to evaluation at identical inputs, simulated origins and target dates. Exercise default and distant gaps, common observations, excluded periods, zero actual WAPE, signed Bias and original v1 record/series/ref rules. | Pure + isolated |
| 12 | Across 28/29/30/31-day months verify chart/table/summaries use only the selected month, and signed and saved coverage is continuous with full-precision values. Verify per-Item units, readable ticks, and stale response rejection. | Isolated + Desk |
| 13 | Signed preview, Save Draft, replay, tamper/expiry/drift and unauthorized save/approval cases. Verify authorized manager approval, existing supersession, and preserved acknowledgment for a prior fallback Draft. | Isolated |
| 14 | Exercise a sealed v1 Approved Version, a valid sealed legacy Approved Version, and a v2 Approved Version through current MM and MTS. Confirm existing Approved rows/handoffs on identical inputs, stale-origin and insufficient-protection outcomes, and no mutation of pre-existing records. | Isolated |
| 15 | Feature 02 Workspace/Sidebar links and MTS→Generate, Evaluation→Generate, Version→MM/MTS, direct restricted entry, optional reference, repeat navigation and pagination on desktop/laptop. Include negative data-scope tests and timings at representative and maximum lead. | Isolated Desk |

Suggested site-free suites: `test_operational_forecast`, `test_reconciliation`, `test_feature01_pure` (affected evaluation cases), `test_forecast_presentation` and `test_material_planning`. Use the existing isolated role fixtures and Feature 02 two-viewport workflow patterns for live checks. Execute the relevant subset with the test harness updated for the explicitly revised behavior. Main-site deployment and experimental reruns are outside this acceptance run.
