# Forecasting amendment implementation evidence

**2026-12-07 UTC** · Owner approved the technical design and authorized source implementation and site-free verification.

## Identity and boundaries

- Worktree `002-planning-experience-dashboard` at `282581286ee8e913994b6432f32a03eb9273814b`. The active Feature 02 pointer still resolves from `.specify/feature.json`. The amendment uses a temporary Spec Kit directory override. Two reviewer checklists (6 requirements items and 8 design items) await human review.
- Revised source is `feature02-forecasting-b7ae6d059866`, SHA-256 `b7ae6d05986682ce61561e94eb28847b5d063c30683963ec5c6412c0d9aa6ff8`. All 232 staged source files were rehashed. Sixteen files differ from the archived Feature 02 candidate. [Manifest](/workspace/development/lmd-release-candidates/feature02-forecasting-b7ae6d059866/candidate-source.json) · [Source identity and changed paths](/workspace/development/lmd-release-candidates/feature02-forecasting-b7ae6d059866/source-identity.json)
- Read-only checks before implementation matched the archived Feature 02 app to the working tree. After implementation, the archive still matched all 232 original hashes. The main Bench's Feature 01 app still matched 215 hashes, five archived assets, two asset manifests and two configs. All 65 frozen checks and both original Feature 02 checklist hashes matched. The isolated app link still points to its initial `sources/reviewed` mapping. [Feature 02 checkpoint](../uat-release-evidence.md)

## Executed checks

| Check | Result |
|---|---|
| Affected source tests | **134 passed, 0 failed, 0 skipped**, 0.926 s under the existing Bench Python 3.14.2 without site initialization. |
| Certified February replay | All five methods returned 89 daily rows, of which 28 were in February 2027. OLS, WLS and PPC-WLS each solved four blocks. WLS matched the independent expectation within `1e-8`. |
| Browser fixtures | **4 passed, 0 failed, 0 skipped**. Real changed page scripts, Frappe Charts and fixture RPCs at 1366 and 1920 pixels. Checked month scope and figures, paging, a stale preview response, Save token wiring, evaluation metrics/series, and the Evaluation → Generate handoff. Full native Desk role and navigation checks require live UAT. |
| Compatibility | Actual preview signer, save/replay, doc controller and manager approval tests used fixture-backed persistence. Signed legacy, v1 and v2 Approved records with identical rows gave identical results through the MM and MTS adapters. The MTS protection guard rejected insufficient remaining coverage. |
| Asset and syntax | Three changed Desk scripts passed `node --check`. Python AST validation and `git diff --check` passed. The CSS compiled into scratch and the RTL transformation ran with Node writes limited to the scratch output path. No Bench link, asset manifest or database was used for those builds. |

Run from the checkout root with `PYTHONDONTWRITEBYTECODE=1` and `PYTHONPATH="$PWD/custom_apps/led_planning"`. The command was `/workspace/development/lmd-bench/env/bin/python -m unittest` with the following modules under `led_planning.tests`.

`test_operational_forecast`, `test_feature01_pure`, `test_feature01_boundaries`, `test_feature01_history`, `test_forecast`, `test_forecast_explorer`, `test_forecast_presentation`, `test_reconciliation`, `test_ppc_numerical_validation`, `test_material_planning`, `test_mts`, `test_mts_time_phased`, `test_mts_rolling_settlement`, `test_planning_dashboard`, `test_compare_capacity`, and `test_mrp_readonly_reuse`.

Browser verification used the installed `chromium-headless-shell` with a fresh scratch profile at each width, fixture-backed RPCs and the actual chart library. [Generate Forecast](/workspace/development/lmd-release-candidates/feature02-forecasting-b7ae6d059866/verification/screens/generation-1920.png) · [Forecast Evaluation](/workspace/development/lmd-release-candidates/feature02-forecasting-b7ae6d059866/verification/screens/evaluation-1920.png)

## Certified February replay

The archived manifest SHA and Merkle root matched the T039 acceptance record, and the replay used the certified 1,066-day prefix ending 2026-12-01. The WLS replay for `LED-DOWNLIGHT-12W`, in Nos, produced the following.

| Field | Actual implementation |
|---|---:|
| Full internal coverage | 89 days, Dec 2, 2026 through Feb 28, 2027 |
| Requested February rows | 28 |
| WLS total | 371.5570938826669 |
| WLS average | 13.269896210095247 |

The replay also compared unweighted and weighted first-block results, exact synthetic unequal-weight and active-PPC oracles, and continuity and method execution in later blocks. Seasonal Naive and Weekday Mean yielded distinct monthly totals of 364 and 374.5 Nos. [Independent calculation](research.md)

A three-Item, 366-day PPC-WLS run produced 1,098 rows after 42 successful solves in 1.222 s. In a five-month historical comparison with three Items, five methods and a 61-day gap, three months were scored and two excluded in 1.105 s. The existing PPC solver returned its baseline status for `LED-INDUSTRIAL-CUSTOM` in the April and May 2026 simulations. Version 2 rejected those results and excluded the entire affected period from every method. These timings cover the pure engine.

## Acceptance status and remaining work

Cases 01–11 have source-level and numerical evidence. Case 12 has fixture browser and signed coverage evidence. Cases 13–14 have fixture-backed service and consumer evidence. Case 15 has fixture browser evidence for the changed screens, paging, stale responses and Evaluation → Generate. The approval window is needed for the live parts of cases 02–03, 06–08 and 11–15, including native Desk navigation, scoped roles, actual database persistence and MM/MTS reads. These are covered by the existing FC-T10 and FC-T11. FC-T12 completes when live evidence and owner acceptance are recorded. The clipping and PPC failure limitations remain documented. [Acceptance matrix](quickstart.md) · [Consolidated isolated UAT procedure](isolated-uat.md)
