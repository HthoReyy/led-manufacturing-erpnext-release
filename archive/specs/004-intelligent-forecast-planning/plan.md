# Implementation Plan: Intelligent Forecast Planning

**Branch**: `004-intelligent-forecast-planning` | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)
**Design approval**: Recorded in [technical approval](technical-approval.md), attachment `829babbf-91c6-4270-8643-9aa4aaffa8db/Pasted text.txt`.

## Summary

Implement approved per-Item advisory recommendations and flexible operational dates using existing engines, retained evidence, range API and signed Version workflow. Business approval and scope clarifications are recorded in [business-approval.md](business-approval.md), actual attachment `980bb2f3-257b-4091-8320-0b06a6c3a488/Pasted text.txt`. The owner subsequently authorized implementation through Converge in technical-approval.md.

## Technical Context

**Language/Version**: Existing Bench Python3.14 executable; Frappe16.56.0, ERPNext16.54.0 source versions; installed Spec Kit1.4.5, Constitution2.0.0. No upgrades.
**Primary Dependencies**: Existing Decimal/canonical digest, Fernet/MultiFernet/HMAC and Frappe APIs; no new package.
**Storage**: Existing immutable evaluation result_json and Version provenance_json; private versioned decision envelope in evaluation_reference. No new DocType/field/index/patch.
**Testing**: Pure policy and date/profile cases, service stubs, browser/JS tests, authorized isolated integration/permission/preservation and measured workload; traceability.md maps every approved case.
**Target Platform**: Development worktree at accepted parent565f412; main app symlink remains release/custom_apps/led_planning. No site bound to this branch during planning.
**Constraints**: 1–3 Items, 1–5 selected existing methods, target coverage<=366 from origin, existing historical dataset bounds/cohort behavior and exact full Item-set compatibility. No new runtime SLA or operational authority.
**Existing-code reuse**: `engine/operational_forecast.py`, `forecasting.py`, `reconciliation.py` unchanged; evaluator computation already supports N/G; extend service input validation and presentation only. One new pure policy module is justified by isolated deterministic tests, no new service layer.
**Transactions and recovery**: Existing source dataset lock, sealed review/preview_id idempotency and approval locks retained. Separate computational/decision comparisons; randomized ciphertext created once after first-Save validation. Old versions/seals/ciphertexts remain unchanged. No database migration/backfill; rollback can redeploy old UI only, not blindly downgrade new decision decoding (research.md/data-model.md).
**RBAC**: Existing role + source/target rights for every request, no new grants/cross-request cache. Version-readable does not imply Evaluation-readable. All persisted selection lineage encrypted and decoded only through an authorized view.
**Research impact**: No frozen/source/data/certification changes; new fixtures synthetic and separate from EXP results.
**Scale/Scope**: Native daily-row semantics remain O+1..To, requested summary From..To. Consumer-specific horizons are not expanded.
**Value and feasibility**: One multi-month generation/review instead of repeated month runs; explainable choice without engine replacement. Long-range execution remains subject to actual measurement before acceptance, not a latency promise.

## Constitution Check

Pre-design and post-design review performed; status denotes design alignment, not human sign-off or executed acceptance.

| Principle | Evidence and design decision | Status or unresolved risk |
|---|---|---|
| I. Business value and scope | Approved P1–P3 + owner scope/evidence clarifications; same native process boundaries | Aligned before/after; runtime acceptance pending |
| II. Native authority | No core/native ledger edits; same forecast-to-approved-Version-to-planning boundary | Aligned before/after |
| III. Planning safety | Exact Item/profile/prefix; no future actuals, unchanged cohort, full bridge coverage; signed private decision and retries | Aligned before/after; tests required |
| IV. Human approval | Explicit business reference; backend rights and separate manager approval; unchecked reviewer checklist; owner approved the design before implementation | Aligned before/after; recorded in technical-approval.md |
| V. Evidence | AC01–20 mapped to tasks/tests, workload and preservation; old experiments untouched | Aligned before/after; checks not yet executed |

**Business approval evidence**: business-approval.md, exact owner attachment above.
**Design approval evidence**: technical-approval.md. No constitutional exception requested.

## Project Structure

Documentation: spec.md, business-design.md, plan.md, research.md, data-model.md, contracts/forecast-planning.md, quickstart.md, tasks.md, traceability.md, checklists/design-review.md, technical-review.md. Existing as-is.md reused rather than repeated.

All source paths in the inventory below are relative to `custom_apps/led_planning/led_planning/` unless stated otherwise. “New” means planned, not created.

| Affected path | Change responsibility | Dependency |
|---|---|---|
| `engine/forecast_recommendation.py` (new) | Pure versioned policy, common-evidence validation, deterministic metrics/tie/reason/digest | Existing canonical/digest and retained result format |
| `services/forecast_evaluation.py` | Authorized derivation for run/get; profile input validation; preserve fingerprint; optional series paging | Pure policy, current history service |
| `adapters/forecast_evaluation.py` | Add profile and page arguments with unchanged default signatures | Evaluation service |
| `services/forecast_version.py` | Shared operational-date check; verified selection construction, token/Save semantic comparison, legacy/new envelope decode, private decision view and retry reauth | Policy/evaluation authorization, existing compatibility and crypto |
| `adapters/forecast_generation.py` | Add optional selection_mode, retain date/month args | Version service |
| `adapters/forecast_version.py` | Authorized decision endpoint and existing redaction defense | Version service |
| `led_planning/page/forecast_evaluation/forecast_evaluation.js` | Recommendation summary/table/rationale, profile controls, bounded series and explicit advisory/manual/compatible-evaluation navigation | Additive evaluation responses |
| `led_planning/page/generate_forecast/generate_forecast.js` | Native From/To, defaults and optional month fill, range heading, explicit choice, mismatch/manual actions and revision guards | Existing range preview + new selection option |
| `led_planning/doctype/led_forecast_version/led_forecast_version.js` | Requested/full coverage durations and gated decision view | Decision endpoint; existing approval |
| `tests/test_forecast_recommendation.py` (new) | Numerical/failed/insufficient/reordering/cohort policy tests | Pure policy |
| `tests/test_forecast_planning_contracts.py` (new) | Profile/date/selection/legacy-token/crypto/retry/redaction stubs | Services/adapters |
| `tests/test_forecast_planning_ui.js` (new) | Input revisions, recommendation/manual states/date rendering/paging/route tests | Page JS |
| `tests/feature004_site_suite.py` (new) | Explicitly isolated Version approval/permission/preservation/downstream tests | Later separate isolated-site authorization |
| `tools/measure_forecast_planning.py` (new) | Deterministic site-free long-horizon measurement with JSON report | Existing engines + profile/policy |
| `tests/test_operational_forecast.py`, `test_forecast_presentation.py`, `test_feature01_boundaries.py`, `test_feature01_pure.py`, `test_forecast_explorer.py`, `test_material_planning.py`, `test_mts_time_phased.py` | Extend targeted regression cases, retain historical expectations except explicitly tightened dates | Existing test conventions |
| Repository `docs/MM_PP_PLANNING.md`, Feature004 `quickstart.md` | Document compatible/manual choices, requested-vs-full semantics and explicit-date compatibility change | Final accepted contracts |

Unchanged runtime scope: engine/forecast_evaluation.py mathematics/cohort, operational_forecast.py, forecasting.py, reconciliation.py, Version/Evaluation DocType JSON/controllers, Feature003 release/fencing services, MM/MTS/MRP production services, native core, hooks/workspaces, frozen research. Tests may confirm these without changing them. If implementation proves an additional runtime edit necessary, explain it against approved requirements before extending the inventory; material architecture changes return to owner.

## Implementation design and dependency map

1. Pure policy derives eligible candidates only from complete already-retained common daily pairs, validates Item/date/method/phase/finite values and period provenance, removes explicitly failed candidates, never rescues rejected periods. At least2 candidates/2 common periods. Compute Decimal pooled daily metrics; primary WAPE if denominator>0 else MAE; half-even8-decimal comparison keys, RMSE then absolute Bias then stable method ID; include signed Bias and disclosed tie stage. Persist policy semantics in code under immutable ID. Corrupt/incomplete old evidence gives unavailable recommendation, not generation denial.
2. Existing evaluation service adds recommendation on authorized summary reads; profile mode passes validated N/G through current evaluate without mathematical change. Store existing compatible fixed-mode provenance to permit same-evidence deduplication. Optional 90-row pages solve current >90 series cap; detail remains bounded.
3. Existing Version service keeps `compatible` exact full-scope logic. Build canonical Selection from server evidence only; signed review carries the compact Selection claim (mode/evaluation/policy/digest) separately from computational review; full summary is digest-bound and rederived on first Save. Manual/default no-evaluation uses existing method/date pipeline. Explicit recommended mode must have applicable unanimous recommendation. Persist Selection only in encrypted fixed-size evaluation_reference, including manual/no-evaluation; old plaintext-name ciphertext still decoded. No plaintext mode/policy/digest leaks through native JSON.
4. First Save reauthorizes/recomputes computation and selection before encryption; compare semantically, retain original signed scope/intent. Retry checks original saved scope, decrypted decision claim (not stored-only summary) and current source/evaluation rights, reuses identity, never random-cipher equality. Missing legacy Selection handled as legacy-unrecorded only, cannot gain recommended claim. See contracts for rollover/expiry and legacy paths.
5. UI uses additive contract and explicit choice. Changed single Item from multi-Item keeps advice historical-only with rights; a compatible single-Item evaluation is offered, or manual choice of any method. No absent advice/link blocks otherwise-valid manual generation. Dates/defaulting use authorized origin and business date from history summary, but backend authoritative. Context helper and revisions retain race protection; API suggestion cannot grant permission.

## Downstream interpretation and lifecycle

Stored rows cover O+1..To; requested_from/to are presentation/planning defaults, not row-trimming authorization. Explorer aggregates selected full coverage, partial periods retain statuses. `adapters/material_planning.py:snapshot` checks selected complete daily coverage, origin<=planning date, and last−planning date<=3660; the ERPNext snapshot and downstream engine bounds stay unchanged (the inspected snapshot adds no new366-day forecast bound). MM cumulative rounding, sales-order offsets and dated BOM demands remain. `adapters/mts.py:snapshot` requires today as planning date and complete planning-date+1..protection_end forecast, lead<=MRP horizon; `engine/mts_time_phased.py` restricts protection to366. One-day forecasts may be valid generation but fail a longer protection request safely. `adapters/forecast.py:demands_from_version` retains explicit drop_past_targets and future-origin rejection. No consumer assumes requested_from equals first stored row. MRP native release remains governed by Feature003 profile/active review/Claim controls and stays disabled.

No lifecycle transition added. New Draft sealed, manager approves explicitly, historical Draft/Approved/Superseded/legacy documents remain untouched. No migration. Upgrade requires backward-read verification on isolated fixtures; reverting server to old decoder after new-format writes is unsupported—use retained decoder or forward fix. Do not mutate records to downgrade them.

## Verification and Evidence Plan

Traceability.md maps FR001–016, BR001–006, SC001–006 and AC01–20 to distinct logic/UI/verification tasks and proposed test cases. Quickstart.md gives runnable later commands and isolation gates. Include actual 1/3 Item ×1/5 method ×1/28/90/366-day generation and representative profile evaluation measurements; report wall time, CPU/peak memory, rows/periods, exclusions and failures with commit/date/environment/settings. Do not change Feature003 debt or set latency targets.

## Complexity Tracking

| Departure from existing architecture | Business and technical reason | Simpler option considered |
|---|---|---|
| One pure policy module | Shared authoritative ranking independent of JS and service I/O | JS-only ranking breaks traceable authority |
| Versioned encrypted decision payload in existing private field | Binds rationale/choice to signed Version without disclosure or migration | Plaintext metadata leaks hidden evaluation selection |
| Profile arguments and optional series pagination | Exact-profile evidence for arbitrary ranges, maintain existing clients | Nearest match is misleading; replacing API breaks clients |

No new DocType/service abstraction/dashboard, background job or performance optimization proposed.
