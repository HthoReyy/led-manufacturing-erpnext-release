# Forecasting evidence and mathematical design

## Verified baseline on 2026-12-07

- LED Planning checkout `/workspace/development/lmd-bench/led-manufacturing-erpnext-release`, remote `HthoReyy/led-manufacturing-erpnext-release`, branch `002-planning-experience-dashboard`, HEAD `282581286ee8e913994b6432f32a03eb9273814b`. Active feature resolves from `.specify/feature.json`. Git reports modified and untracked Feature 02 application files and documents. The enclosing `frappe_docker` checkout is separate.
- The archived Feature 02 candidate at `/workspace/development/feature01-test-bench/sources/feature02-aQp1gb` and the checkout match all 232 app hashes. Candidate manifest SHA-256 `ece6f47a381607273b8175afb9525fe89b0c8b5418b808e5445a070e47ec2844`. The isolated Bench app link resolves to `sources/reviewed` following restoration. [Feature 02 checkpoint](../uat-release-evidence.md)
- `lmd.localhost` returned `pong` on port 18013. `bench --site lmd.localhost list-apps` reported Frappe 16.56.0, ERPNext 16.54.0 and led_planning 0.1.0. Main app and assets resolve to the Feature 01 release directory `lmd-release-candidates/feature01-55b21e15ecfe`. The LTR manifest selects `led_planning.bundle.FZOJYSDB.css`. Its HTTP response bytes matched the on-disk file. A read-only integrity replay matched 215 deployed source files, five app assets, two asset manifests and two configs to the Golden Backup, plus 65 frozen comparisons and both prior Feature 02 reviewer checklist hashes. [Feature 01 acceptance](../../001-demand-forecast-evaluation/acceptance.md)
- Ran 15 existing unit tests, zero failures or skips, with the checkout app on `PYTHONPATH`, bytecode writes disabled and no site bootstrap. Command from the checkout root: `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/custom_apps/led_planning" /workspace/development/lmd-bench/env/bin/python -m unittest -v led_planning.tests.test_operational_forecast led_planning.tests.test_reconciliation led_planning.tests.test_forecast_presentation led_planning.tests.test_material_planning`. These include tests for the existing fallback. New acceptance remains planned.

## Root cause

`engine/operational_forecast.py::generate_projection` reconciles only the first 28 days. The later-block loop calls `forecast(predicted, block_origin, 28, 'weekday_mean')` for every selected method. A broad exception branch also substitutes Weekday Mean for a failed first-block reconciliation. `engine/reconciliation.py::ppc_wls` can return its daily baseline with the PPC-WLS method tag on solver failure. `engine/forecast_evaluation.py::behavior` misses that per-Item fallback flag and the evaluator scores the mixed path in fixed-length windows. The Feature 02 chart plots all coverage even though its daily table already filters to requested dates.

## Approach A — Repeated 28-day reconciliation

Use the existing 35-node summing structure for disjoint blocks beginning at original origin + 1. Each block has one 28-day total, two 14-day totals, four weekly totals and 28 daily values.

| Method | Multi-step calculation |
|---|---|
| Seasonal Naive | Repeat the last seven verified daily quantities at matching weekdays. |
| Weekday Mean | Apply weekday means estimated once from up to the most recent 56 verified days. The old recursive weekday path preserves these means algebraically, with possible decimal last-digit differences over longer paths. |
| OLS | Make independent daily weekday and 7-, 14- and 28-day forecasts at each block origin. Coarse levels use up to eight complete aggregates at their own frequency. Apply the existing unit-weight solve and use the coherent daily path in the next block's base inputs. |
| WLS | Use the same independent base forecasts and recursive daily inputs. Apply the existing diagonal weighted solve in every block with fixed per-Item weights. |
| PPC-WLS | Use the same fixed WLS variances and constrain each block's leading review-plus-lead days. Fix the chosen length, width, original-origin weekday prefix reference and actual-only calibration scale across blocks. Use each successful path in the next block's base predictors. |

For WLS and PPC-WLS calibrate once at origins `t−84`, `t−56` and `t−28`, where `t` is the original origin. Base forecasts at each anchor use history through that anchor. Each calibration target comprises 28 verified actuals ending at or before `t`. Keep the existing longest 224-day base lookback, 308-day eligibility minimum for reconciled methods (including existing OLS eligibility) and positive variance floor. OLS needs no error weights. For PPC, fix the prefix reference `B` from original-origin weekday means and the scale from verified calibration targets. Use the existing band `[(1−δ)B, (1+δ)B]` for positive `B` or `[0, δ × scale]` for the zero-base case. Use predicted quantities solely for later base predictors.

Reuse the operational OLS/WLS solve with its small ridge and post-solve clipping. Derive every coherent aggregate by summing its daily components. When clipping binds, the result may differ from the exact optimum under a nonnegative constraint. Require PPC convergence and band feasibility. Reject nonfinite output and method failure. Three calibration samples, diagonal weights and recursive inputs limit distant-lead accuracy. The PPC band covers each modeled block's leading protection days and gives no rolling-window or service-level guarantee.

For a partial final block, solve all 28 modeled days with forecast inputs and emit only the prefix through the target end. Audit diagnostics identify full model blocks. Published date-range totals are sums over the retained dates. Coherence holds within a model block and across any published date range by summing daily quantities. Modeled dates after the visible end can influence the final block solution. Extending the request from the same origin and settings preserves the shared prefix.

The successful first block uses the same base forecasts, weights, constraints and solvers, giving equivalent daily quantities within numerical tolerance. Previous fallback now yields a failure. The revised method executes through subsequent blocks with its own versioned provenance.

## Approach B — Variable-horizon reconciliation

A horizon-specific hierarchy can produce coherent results if each aggregate has an independent target forecast and matching calibration errors at the intended lead. An incomplete week needs a target and variance at its exact length and phase. A distant month adds lead-dependent variance and PPC window choices and reduces the eligible calibration sample. Reusing the existing 35-node variances across unlike targets lacks justification. Approach A retains the existing fitted structure and produces a coherent retained slice, with lower implementation and validation cost.

The operational plan shares temporal aggregation and reconciliation primitives with the frozen research. It uses moving-average base forecasts, fixed operational PPC settings and recursive blocks. The frozen inputs, settings and results keep their original provenance. The amendment makes no claims about LightGBM, selective policy, cost/service performance or EXP-01/02/03 outcomes.

## WLS example — February 2027

The offline `SYN-SO-20270101-v1` manifest hash and Merkle root matched the T039 acceptance record. Its 1,066-day prefix through **2026-12-01** matched the three certified Item totals. [Offline manifest](/workspace/development/feature01-test-bench/evidence/t038-deployment-20261202/t039-manifest.offline.json) · [Certification evidence](/workspace/development/feature01-test-bench/evidence/t039-import-20261202/final-reconciliation.json) `LED-DOWNLIGHT-12W` has 12,129 Nos in that prefix. An independent node builder and Cholesky solve used calibration anchors **2026-09-08, 2026-10-06 and 2026-11-03**. All four blocks matched the existing WLS solver on identical inputs within `1e-8`. The first block also matched the current generated WLS quantities. An exploratory PPC calculation converged for each of the three certified Items in all four blocks using default settings. These are calculations for the design gate.

| Full model block | February dates used | February WLS subtotal (Nos) |
|---|---|---:|
| Dec 2–29, 2026 | — | — |
| Dec 30, 2026–Jan 26, 2027 | — | — |
| Jan 27–Feb 23, 2027 | Feb 1–23 | 307.31 |
| Feb 24–Mar 23, 2027 | Feb 24–28 | 64.25 |
| **Requested month** | **28 days** | **371.56** |

Feb 1, Feb 23, Feb 24 and Feb 28 respectively give 13.29, 15.00, 13.73 and 11.15 Nos. The average is **13.27 Nos/day**. Saved coverage would include **89 days**, Dec 2 through Feb 28. The current engine instead uses Weekday Mean for all February dates and gives **369.83 Nos**. Values shown here are display-rounded.

Independent synthetic oracle: with daily bases of 10 and the coarse bases 84, 168 and 336, use variances 4, 16, 32 and 64 for their respective levels. The symmetric normal equation gives **11.68 per day** within ridge tolerance and a total of **327.04**. The daily base total is 280. Raising only the last 14 daily variances from 4 to 16 gives the two half-block values 2990/257 and 3074/257 before the ridge. With the original symmetric variances, a 28-day PPC band of ±5% around 280 binds at 294, giving 10.5 per day by symmetry. A site-free Python run compared these expectations and the unweighted 11.96-per-day case with the current reconciliation primitives. All four comparisons passed within 1e-8, with zero failures or skips. [Focused acceptance](quickstart.md)
