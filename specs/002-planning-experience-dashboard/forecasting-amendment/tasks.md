# Tasks — Calendar-month forecasting amendment

**Input** [Business specification](spec.md) and [technical plan](plan.md)
**Business approval** Owner instruction dated 2026-12-07.
**Design approval** Recorded on 2026-12-07. Source implementation and site-free testing authorized. [Implementation evidence](implementation-evidence.md) · [Isolated UAT authorization](isolated-uat.md)

## Phase 1 — Preconditions

- [x] FC-T01 Record owner technical design approval, branch/working-tree and candidate identity, and authorized isolated test environment and personas before changing code or running state-changing tests. Reuse the certified history and capture the comparison baseline. FC-FR05–07.

## Phase 2 — Generation

- [x] FC-T02 Add independent OLS/WLS/PPC numerical oracles and direct-method, leap-year, cutoff, insufficient history, leakage, valid output, failure and partial-block cases in `tests/test_operational_forecast.py` and `tests/test_reconciliation.py`. FC-FR02, cases 01–10.
- [x] FC-T03 Update `engine/operational_forecast.py` for selected-method execution across consecutive blocks. Reuse existing base models and reconciliation. Freeze actual-only calibration and validate all blocks before returning. FC-FR02.
- [x] FC-T04 Update `services/forecast_version.py` and `adapters/forecast_generation.py` for month dates, history summary, v2 signing, user-facing failures, replay and scoped optional references. Keep legacy Version readers and approval paths. FC-FR01–03, FC-FR05–06, cases 06–08 and 12–14.
- [x] FC-T05 Implement the month-first review in Generate Forecast, with Company default, native Items, PPC settings, historical availability, scoped chart/table/summaries, precise reviewed values and stale-review invalidation. Use Feature 02 patterns and update the forecast handoff context as needed. FC-FR01, FC-FR03, FC-FR07, cases 02, 06, 12 and 15.

## Phase 3 — Evaluation

- [x] FC-T06 Add common-eligibility, matched lead, date and target consistency, v1 provenance and v2 link tests in `tests/test_feature01_pure.py` and `tests/test_forecast_presentation.py`. Include partial input, solver failure, WAPE zero denominator and Bias. FC-FR04–05, cases 08–11.
- [x] FC-T07 Update `engine/forecast_evaluation.py`, `services/forecast_evaluation.py` and `adapters/forecast_evaluation.py` for calendar-month periods, lead gap, the shared v2 projection engine, common exclusions, versioned storage and legacy readers. Complete FC-T04 reference compatibility against the new evaluation fields. FC-FR02, FC-FR04–05.
- [x] FC-T08 Update Forecast Evaluation and Forecast Version presentation for historical metrics, actual-versus-forecast series, period counts, readable legacy behavior, new results and scoped audit access. FC-FR04–05, FC-FR07, cases 11, 12 and 15.

## Phase 4 — Verify and record

- [x] FC-T09 Run the focused site-free tests and existing affected regressions. Compare measured results to both independent numerical oracles and original successful first-block paths. FC-FR02, FC-FR04–06, cases 01–11.
- [x] FC-T10 Run the authorized isolated Draft/approval, legacy and v2 MM/MTS, certification, permission, retry and stale-result checks. Verify whole-month versus full internal coverage. Compare identical Approved inputs in downstream reads and keep the previously accepted records. FC-FR01–07, cases 03, 06–08 and 11–15.
- [x] FC-T11 Run the existing Feature 02 route and presentation regressions with a separate new forecast candidate, on desktop and laptop. Record long-lead PPC and multi-month timings and any acceptance limitation. FC-FR01, FC-FR03–04, FC-FR07, cases 02, 11, 12 and 15.
- [x] FC-T12 Record executed results, unexecuted checks and limitations with source and environment identity and submit for human acceptance. Update affected operational guidance/traceability as needed, preserving the existing BPMN handoff. FC-FR01–07.

## Dependencies

FC-T01 records the source approval and verification context. The owner authorized the isolated live window, and FC-T10–12 are recorded in the [live UAT and recovery report](live-uat-evidence.md). FC-T02 and FC-T06 define regression checks. FC-T03 supplies the shared forecasting behavior before FC-T04 and FC-T07 are integrated. The interfaces in FC-T04 and FC-T07 feed both Desk paths. Record new evidence following final regression runs. [Acceptance matrix](quickstart.md)
