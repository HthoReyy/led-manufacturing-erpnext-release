# Implementation plan — Calendar-month forecasting amendment

**Branch** `002-planning-experience-dashboard` · **Date** 2026-12-07 · **Scope** [Business specification](spec.md)
**Design approval** Owner approved on 2026-12-07.

## Summary

Apply repeated 28-day reconciliation with calibration fixed at the original origin. Reuse the existing hierarchy, base models and solvers. Forecast Evaluation calls the same generator at simulated origins. [Method comparison and numerical example](research.md)

## Technical context

Paths below are relative to `custom_apps/led_planning/led_planning/`.

| Area | Planned change |
|---|---|
| Engine | Update `engine/operational_forecast.py` and `engine/forecast_evaluation.py`. Reuse `engine/forecasting.py` and `engine/reconciliation.py`. Keep actuals and recursive base inputs distinct. Validate per-Item and per-block results and raise typed failures. |
| Services and adapters | Update `services/forecast_version.py`, `services/forecast_evaluation.py`, `adapters/forecast_generation.py` and `adapters/forecast_evaluation.py`. Use the certified historical reader and one versioned algorithm identity. |
| Desk | Update the Generate Forecast and Forecast Evaluation Page scripts and the Forecast Version form where needed for lineage display. Reuse Feature 02 native controls, design system, pagination, route helper and protections against stale asynchronous results. Adjust forecast-specific handoff inputs as needed. |
| Storage | Reuse Forecast Version and Forecast Evaluation DocTypes, signature/schema mechanisms, permissions and result readers. Document new JSON lineage. No business schema migration is proposed. |
| Planning boundary | Verify `adapters/forecast.py`, `adapters/material_planning.py`, `adapters/mts.py` and `engine/forecast_explorer.py` through existing consumers on identical inputs. |
| Runtime | Frappe 16.56.0, ERPNext 16.54.0 and led_planning 0.1.0. Preserve the UAT candidate and use an authorized isolated site for later integration tests. |
| Bounds | Preserve three Items, five methods, 366 internal future days and the certified history bounds. At most 14 blocks per item/method/origin. Cache calibration within each calculation. Measure long-lead PPC and multi-month evaluation in isolated acceptance. |

## Design

1. Derive dates and enforce cutoff, site business date and Item scope on the server. Sign exact scope, algorithm and full output digest. Revalidate on first Save and preserve existing successful replay behavior. [Contract](contracts/forecasting.md)
2. Generate continuous daily rows using the selected method. Reconcile a full final block and retain only required coverage. [Mathematics](research.md)
3. Stage all evaluation methods per period, then score and retain only common complete observations. Preserve historical record identities and results. [Data model](data-model.md)
4. Render the requested month by default, show stock units, and retain original approvals and planning coverage. [Focused acceptance](quickstart.md)
5. Preserve the original Feature 01 release and the exact Feature 02 UAT candidate. Later implementation receives its own candidate identity, test evidence and release decision.

## Constitution check

| Principle | Before planning | Design result |
|---|---|---|
| I. Business depth | Owner explicitly approved the forecasting amendment. | Bounded forecast workflow and compatible planning handoff. |
| II. Native authority | ERPNext owns underlying demand records and transactions. | Pure calculations, scoped adapters and existing document services. |
| III. Correctness and safety | Feature 01 protects certified data, preview, Versions and handoff. | Fixed calibration, strict failures, continuous coverage and preserved state guards. |
| IV. Authorization | Owner authorized technical planning. | Existing roles and approval lifecycle. Owner approved implementation and site-free testing. |
| V. Evidence | Original UAT and research are tied to original source. | Independent numerical checks and separate revised application evidence. |

**Business approval evidence** Owner instruction of 2026-12-07, sections 1–10 and authorization to plan after Clarify.
**Design approval evidence** Owner instruction of 2026-12-07, “Implement Forecasting Amendment — Accelerated Delivery,” approves Sections 1–10 of the implementation request. Live acceptance requires the [isolated UAT authorization](isolated-uat.md).

## Project structure

The amendment sits under Feature 02. Spec Kit paths use a temporary feature-directory override. The [active Feature 02 checkpoint](../uat-release-evidence.md) retains its original context.

## Verification and evidence plan

The [tasks](tasks.md) and [acceptance matrix](quickstart.md) connect each requirement to a check and its environment. Record exact commands, source identity and input fingerprints, elapsed time, pass/fail/skip counts and unexecuted checks. Capture current-source and proposed-design evidence under their actual execution conditions.

## Complexity tracking

Approach A adds a block loop, recursive base inputs and fixed actual-only calibration. Approach B would require new aggregate targets, horizon-dependent variance estimates, and PPC semantics for partially overlapping intervals.
