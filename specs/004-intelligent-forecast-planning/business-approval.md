# Feature 004 — Business Approval and Technical Planning

## 1. Owner business approval

I approve Feature 004 — Intelligent Forecast Planning and the proposed business decisions P1–P3 in the current specification, subject to the clarifications below.

Record this approval with its actual authorization reference.

Approved decisions:

- P1: Deterministic per-Item model recommendations using common-period evidence, the proposed WAPE/MAE ranking, supporting RMSE and absolute Bias, stable tie-breaking and insufficient-evidence rules.
- P2: Future-only operational forecast ranges, a default duration of 28 days, a maximum 366-day coverage bound from the certified origin, and compatibility with valid month-based requests.
- P3: Retain one forecasting method per Forecast Version. Divergent Item recommendations require an explicit shared manual choice or user-selected single-Item generation. Support exact-profile historical evaluation.

Do not introduce mixed-method Forecast Versions or automatic splitting.

## 2. Required specification clarifications

Resolve the apparent inconsistency between User Story 2, FR-007, FR-012 and BR-005 concerning single-Item selection from a multi-Item evaluation.

Preserve the existing complete Item-set compatibility contract.

When a Planner selects one Item from a multi-Item evaluation:

- The previously calculated per-Item recommendation may remain visible as historical advisory information.
- It must not be presented as verified compatible supporting evidence for the changed generation scope.
- Offer a compatible single-Item evaluation.
- Alternatively, allow manual generation using any supported method.
- Do not automatically attach incompatible evaluation evidence.
- Do not silently expand permission or compatibility rules.

For lead-profile incompatibility, provide a clear choice between running a compatible evaluation and continuing with manual selection.

Recommendation must remain advisory. Generation must not be blocked solely because a compatible evaluation or recommendation is unavailable.

Distinguish ranking ties from evidence of actual accuracy superiority.

Preserve the approved mathematical methodology and existing conservative common-period cohort behavior.

Explicitly document the intentional tightening of historical explicit-date generation behavior and its backward-compatibility implications.

Update the affected specification, business-design and acceptance artifacts consistently. Do not repeat the entire AS-IS audit.

## 3. Existing development context

Worktree:

`/workspace/development/lmd-bench/feature004-specification`

Branch:

`004-intelligent-forecast-planning`

Feature directory:

`specs/004-intelligent-forecast-planning`

Accepted parent checkpoint:

`565f412e149606a9dfe158fcd3cf59d3421b4e68`

Constitution 2.0.0.

Reverify the actual Git state, installed Spec Kit version and active feature context.

Preserve Feature 003 and the existing main/demo mapping.

## 4. Technical planning

Execute the installed `$speckit-plan` workflow.

Design the smallest coherent implementation that satisfies the approved business specification.

Prefer:

- Existing forecast engines and evaluation services.
- A deterministic, testable recommendation policy separated from presentation.
- Existing retained evaluation evidence.
- Existing Generate Forecast date-pair API support.
- Existing signed preview, Version creation and approval mechanisms.
- Existing Forecast Evaluation and Generate Forecast pages.
- Minimal additive metadata where necessary.
- Backward-compatible document reading and API behavior within the approved rules.

Evaluate whether recommendation metadata requires a schema change or can safely reuse existing immutable evidence structures.

Do not introduce a new DocType, service abstraction or dashboard without a demonstrated requirement.

Prepare actual affected-file inventory, data-model decisions, API contracts, lifecycle rules, UX behavior, dependency map and migration requirements.

Explain how recommendation and manual-selection lineage will be bound to signed preview and persisted Forecast Version evidence without changing historical approved records.

Verify downstream interpretation of requested dates versus full bridge coverage. Existing MM/MTS daily-row semantics and consumer horizon restrictions must remain intact.

## 5. Verification design

Define reproducible tests covering all approved acceptance cases, including:

- Different winning methods and deterministic ties.
- Zero actual demand and undefined WAPE.
- Failed and non-converged methods.
- Insufficient common periods.
- Per-Item recommendation and divergent multi-Item outcomes.
- Changed Item scope and incompatible evaluation.
- Exact lead-profile compatibility.
- One-day and long-horizon generation.
- Cross-month and leap-day ranges.
- 366-day coverage boundary and rejection beyond it.
- Business-date rollover and invalid dates.
- Existing valid month-client equivalence.
- Manual method selection without evaluation.
- Signed preview tampering, expiry and retry.
- Permission revocation and confidential evaluation references.
- Approved historical Version preservation.
- Downstream MM/MTS/MRP compatibility.

Include actual long-horizon workload measurement in the implementation verification plan.

Do not reopen the deferred Feature 003 performance improvement or invent latency guarantees.

## 6. Spec Kit continuation

Execute the following workflows continuously:

1. `$speckit-plan`
2. `$speckit-checklist`
3. `$speckit-tasks`
4. `$speckit-analyze`

Reuse the existing Feature 004 artifacts.

Ensure traceability across functional requirements, business rules, acceptance cases, implementation tasks and tests.

Separate production logic, UI, verification and migration tasks.

Address ordinary specification and planning inconsistencies autonomously within the approved business scope.

Present material new business or architecture decisions for approval rather than silently changing scope.

## 7. Deliverables

Provide a consolidated technical design review containing:

- Updated specification and recorded business approval.
- Technical architecture and affected-file map.
- Data model and API contracts.
- Recommendation policy design.
- Date-range and lead-profile implementation design.
- Forecast Version compatibility strategy.
- UX and integration behavior.
- Migration impact, if any.
- Implementation task list.
- Acceptance traceability.
- Verification plan.
- Spec Kit Analyze findings.
- Remaining material decisions, if any.

Keep documentation proportionate to the feature.

## 8. Approval gate and safety

Stop after Analyze at the technical design approval gate.

No application implementation, main-site mutation, migration, operational enablement, frozen research changes, certified-history changes, push or merge are authorized.

Do not mark reviewer-owned checklist items approved.

Do not start Procurement Intelligence or reopen Feature 003.

The objective is an implementable technical design that delivers the approved Forecast Recommendation and Flexible Forecast Date Range capabilities without unnecessary architectural expansion.