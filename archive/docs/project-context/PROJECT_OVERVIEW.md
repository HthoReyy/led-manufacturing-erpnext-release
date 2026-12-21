> **2026-12-19 handover update.** Read [Current state](CURRENT_STATE.md) for actual
> acceptance/deployment status and [Decision log](DECISION_LOG.md) for direction.
> The November metadata below remains historical. The current owner direction is
> business-focused planning, with Feature 004 accepted on 2026-12-19; Feature
> 005 Procurement Intelligence and Financial Planning and later production/replanning/
> exception/AI directions are proposals. Performance optimization is deferred.
> The approved outline exists locally in the original and Feature 003 checkouts,
> but not this Feature 004 root. Feature 004 [owner request, section 3](../../specs/004-intelligent-forecast-planning/owner-request.md)
> records two approved advisor requests: explainable model recommendations after
> Forecast Evaluation and flexible From/To forecast dates instead of month-only
> generation. This is owner-retained attribution; no separate direct advisor memo
> was found. Feature 004 addresses those requests without authorizing a new
> forecasting methodology or automatic approval.

# Project Overview

**Purpose:** Orient future technical investigation to the approved thesis and the AS-IS baseline.
**Reference Git commit:** `bb6a3e45de3dd16759a21b3ae6c3d1e559b010c9` (checkout HEAD at investigation; untracked governance files are newer).
**Investigation date:** 2026-11-30 (UTC).

**Sources inspected:** `.thesis-inputs/approved-thesis-outline.md`; `README.md`;
`docs/MM_PP_PLANNING.md`; tracked NATIVE and INTEGRATED BPMN; `AGENTS.md`.
**Evidence limitations:** The outline is local and ignored by Git. Its cited academic articles
were not independently reviewed here. Approved objectives are not evidence of implementation.

## Academic and business context

**Governance interpretation — Constitution 2.0.0, effective after recorded owner approval:** The
APPROVED REQUIREMENT labels below describe the original academic commitment. Its objectives,
exclusions and evaluation bounds remain historical reference, not a permanent product boundary.
Separately justified product features require measurable value, feasible scope and their own owner
approval. Accepted research and historical feature evidence are not relabeled by this amendment.

**APPROVED REQUIREMENT:** The thesis studies material planning and production control for a
simulated LED lighting manufacturer on ERPNext/Frappe. Its representative setting is one plant,
roughly three to five finished lamps, a three-level finished-good/subassembly/component BOM, and
components shared across products. Confirmed customer orders and future demand feed time-phased
multi-level MRP. Planning accounts for stock, known supply, procurement and production lead time,
component competition, shortage quantity/date and affected orders.

**APPROVED REQUIREMENT:** Production control covers material readiness before release, order
status, priority, progress and completed quantity, and overload at one principal operation. The
user considers additional procurement, reprioritization and lot splitting with expected effects
before deciding. Plans and document links retain history. Evaluation uses controlled synthetic
scenarios and rolling-horizon simulation; it compares unreconciled and reconciled forecast inputs
under equivalent planning rules and records both correctness and operational measures.
Forecast reconciliation is an experimental option, not required for every operational run.

**APPROVED REQUIREMENT:** Outputs include a prototype system, MRP and production-control
functions, demand/forecast input module, reproducible dataset/scenarios/tests, source code, and
thesis report. Advanced accounting, HR/payroll, maintenance, multi-plant management, machine- or
worker-level scheduling, and plant-wide global optimization are excluded.
Source: `.thesis-inputs/approved-thesis-outline.md`, sections 2–5.

## Current phase

**DOCUMENTED BEHAVIOR:** The release is a source overlay for an existing Bench, with one custom
app, `custom_apps/led_planning`; ERPNext native documents remain authoritative for transactions
and stock posting (`README.md`; `AGENTS.md`). Initial setup and AS-IS onboarding are accepted.
Every feature requires an explicit owner scope decision; no thesis objective, observed limitation
or general permission to expand authorizes its implementation. Constitution 2.0.0 replaces the
scope-authority rules of ratified version 1.0.0 after recorded owner approval
(`.specify/memory/constitution.md`, Governance). Historical investigation metadata above is retained.

See [Functional Baseline](FUNCTIONAL_BASELINE.md) for code-confirmed capabilities and
[Known Limitations](KNOWN_LIMITATIONS.md) for evidence boundaries.
