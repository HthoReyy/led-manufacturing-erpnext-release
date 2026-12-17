# Implementation Plan: [FEATURE]

**Branch**: [BRANCH] | **Date**: [DATE] | **Spec**: [link]
**Design approval**: Pending human approval

> Use only after initial setup acceptance, explicit feature instruction, and business approval
> of the specification. A generated plan cannot approve its own design.

## Summary

[Approved requirement and proposed technical approach; distinguish observed from proposed.]

## Technical Context

**Language/Version**: Python and Frappe/ERPNext versions verified for the target environment
**Primary Dependencies**: [Existing supported interfaces]
**Storage**: [Existing DocTypes or approved changes]
**Testing**: [Relevant unit, integration, permission, regression, and end-to-end checks]
**Target Platform**: Existing Bench and site context
**Constraints**: [Native authority, precision, dates, scope, and isolated posting tests]
**Existing-code reuse**: [Relevant engines, adapters, services, controllers, and reason for any new abstraction]
**Transactions and recovery**: [Atomic boundaries, migration need, rollback or compensation, concurrency, idempotency]
**RBAC**: [Roles, source and target permissions, company and warehouse scope]
**Research impact**: [Frozen inputs/results affected, new evidence boundaries, or N/A]
**Scale/Scope**: [Owner-approved product bounds, feasible workload and applicable academic reference]
**Value and feasibility**: [Measurable approved outcome, delivery bounds and verification dependencies]

## Constitution Check

*GATE: Check before design research and after design. Record evidence; do not infer approval.*

| Principle | Evidence and design decision | Status or unresolved risk |
|---|---|---|
| I. Business value and scope | [Measurable value, feasible approved scope, process continuity, native baseline] | [Pending/Pass/Risk] |
| II. Native authority | [Native documents, adapters, no core or ledger manipulation] | [Pending/Pass/Risk] |
| III. Planning safety | [Quantities, dates, allocation, traceability, stale/retry behavior] | [Pending/Pass/Risk] |
| IV. Human approval | [Roles, source/target scope, decision owner] | [Pending/Pass/Risk] |
| V. Evidence | [Test and experiment design, limits, traceability] | [Pending/Pass/Risk] |

**Business approval evidence**: [Owner reference]
**Design approval evidence**: Pending human approval

## Project Structure

### Documentation (this feature)

```text
specs/[feature]/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
custom_apps/led_planning/led_planning/
├── engine/
├── adapters/
├── services/
├── led_planning/
│   ├── doctype/
│   ├── page/
│   └── workspace/
├── tests/
├── tools/
└── research_data/
```

**Structure Decision**: [Name actual affected paths; avoid creating a new layer without need.]

## Verification and Evidence Plan

| Requirement/Rule | Task | Test or review | Environment and safety condition |
|---|---|---|---|
| [ID] | [Planned task] | [Evidence] | [Condition] |

## Complexity Tracking

| Departure from existing architecture | Business and technical reason | Simpler option considered |
|---|---|---|
| [If any] | [Reason] | [Option] |
