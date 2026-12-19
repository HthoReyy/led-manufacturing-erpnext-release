**2026-12-19 update:** counts and supplementary execution reports below retain
their November conditions. Current Feature 004 reported results are indexed in
[Current state](CURRENT_STATE.md); this documentation task ran only static
preservation/link/symbol/checksum checks in [handover validation](HANDOVER_VALIDATION.md).
The old external frappe-bench report tree is unavailable here. Frozen research
manifests/source/results remain unchanged; checksum verification is not an
experiment rerun or a fresh effectiveness result.

# Test and Research Baseline

**Purpose:** Identify existing verification assets and the original conditions of recorded results.
**Reference Git commit:** `bb6a3e45de3dd16759a21b3ae6c3d1e559b010c9` (checkout HEAD at investigation; governance files are untracked drafts).
**Investigation date:** 2026-11-30 (UTC).

**Sources inspected:** `README.md`; `custom_apps/led_planning/led_planning/tests/`,
`tools/`, `research_data/`; `custom_apps/led_planning/docs/P0-06-native-baseline.md`;
supplementary historical reports in `/workspace/development/frappe-bench/docs/led-manufacturing/`.
**Evidence limitations:** No tests or experiments were executed for this onboarding. The
supplementary reports are outside the release checkout and may describe different commits,
sites or versions. Test-file presence is not a passing result.

## Test organization

The release contains 45 files in `led_planning/tests/` at investigation, including pure
numerical tests (`test_explosion.py`, `test_timed.py`, `test_mts_time_phased.py`,
`test_capacity_schedule.py`, `test_reconciliation.py`,
`test_ppc_numerical_validation.py`), adapter and lineage tests
(`test_erpnext_adapter.py`, `test_material_planning.py`, `test_purchase_lineage.py`,
`test_mts09_lineage.py`), permission tests (`test_execution_permissions.py`,
`test_mrp_access.py`, `test_mts_guards.py`), and E2E scripts
(`native_baseline_e2e.py`, `integrated_workflow_e2e.py`, `mts_phase2_e2e.py`).
Posting E2E scripts are not safe to run on the active site without an expressly confirmed
isolated environment. `README.md` distinguishes pure research tests from site integration tests.

## Recorded historical results

- **HISTORICAL TEST EVIDENCE:** `custom_apps/led_planning/docs/P0-06-native-baseline.md`
  reports a rollback-based native chain and integrated comparison on
  `led-e2e-test.localhost`, including stock ledger/bin checks and role denials. It is
  not a new run on `lmd.localhost`.
- **HISTORICAL TEST EVIDENCE:** Supplementary
  `/workspace/development/frappe-bench/docs/led-manufacturing/11-integrated-evaluation/
  EXP-01_Forecast_MRP_Production_Evaluation.md` reports a single-origin exploratory,
  non-posting comparison and 122/122 historical regression passes. It does not claim
  fill rate, cost or factory effectiveness.
- **HISTORICAL TEST EVIDENCE:** The matching EXP-02 report describes a fixed synthetic
  protocol of five seeds, four origins, three methods and two scenarios (120 evaluations),
  126/126 historical regression passes, and only five independent synthetic replications.
  It reports neither universal WLS/PPC superiority nor external validation.
- **HISTORICAL TEST EVIDENCE:** The EXP-03 report describes secondary stock-flow, service
  and simulated cost analysis from EXP-02 paths, 130/130 historical regression passes,
  and no validated ERPNext posting or enterprise cost effectiveness.
- A separate RESUME-10 team-reproduction report under the supplementary tree says fresh-site
  E2E reproduction was blocked by database credentials; pure checkout tests passed at its
  recorded older versions/commit. Do not transfer that status to this checkout.

## Frozen research and reproducibility

`research_data/integrated/exp01_config.json`, `exp01_results.json` and master snapshot
record EXP-01 inputs/results. `integrated/exp02/manifest.json` lists methods
`seasonal_naive`, `wls`, `ppc_wls`, seeds 261101–261105, four 2026 origins and two
scenarios; `summary.json`, replications, independent audit and SHA-256 manifest accompany it.
`integrated/exp03/manifest.json` and `summary.json` preserve secondary stock-flow
assumptions and results with hash files, raw episodes and independent audit.
`research_data/frozen_sources/` stores historical engine/tool sources for comparison to
current code. `P08-RESUME-10/holdout/` and earlier `P08-RESUME-*` folders hold synthetic
demand, forecast paths and fixed configurations. These are artifacts, not instructions to rerun.

**APPROVED REQUIREMENT:** The thesis asks for correctness plus shortage, inventory, on-time
completion, urgent-action and plan-stability measures under controlled rolling-horizon
conditions (`.thesis-inputs/approved-thesis-outline.md`, sections 3–5). Current experiment
claims must be read at their narrower historical conditions. No real-factory effectiveness
is established by synthetic results.
