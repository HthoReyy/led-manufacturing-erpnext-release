---
description: "Project task list template for a future approved feature"
---

# Tasks: [FEATURE NAME]

**Input**: Business-approved spec.md and proposed plan.md
**Business approval evidence**: [Recorded owner decision]
**Design approval**: Pending during task generation and analysis; required before implementation
**Tests**: Behavioral changes require impact-appropriate automated tests and evidence.

> Do not generate business-feature tasks during initial project setup. This template does not
> grant permission to implement, migrate, seed, post transactions, commit, push, or merge.

## Format: [ID] [P?] [Story] Description

- Use stable IDs and link each task to an approved requirement or business rule.
- [P] means independent files and no ordering dependency.
- Use real paths in `custom_apps/led_planning`; do not invent new modules or layers.

## Phase 1: Evidence and Preconditions

- [ ] T001 Confirm approved spec, design, scope, and affected AS-IS paths.
- [ ] T002 Map requirements and business rules to tasks and planned verification.
- [ ] T003 Confirm environment before any integration or posting test.

## Phase 2: User Story 1 - [Approved Title]

**Goal**: [Approved decision or action]
**Independent Test**: [Observable criterion]

### Tests for User Story 1

- [ ] T004 [US1] Add numerical or pure-rule tests for [BR/FR] in [real path], if applicable.
- [ ] T005 [US1] Add integration, permission-negative, and regression tests for [BR/FR] in [real path], as applicable.

### Implementation for User Story 1

- [ ] T006 [US1] Make the minimal approved change in [real path] for [BR/FR].
- [ ] T007 [US1] Verify native document boundary and upstream/downstream effects for [BR/FR].

[Repeat only for approved stories. Do not retain irrelevant sample tasks.]

## Phase N: Evidence and Acceptance

- [ ] TXXX Record commands, environment, pass/fail/skip counts, and unexecuted checks.
- [ ] TXXX Update affected documentation and BPMN only under separate authorization.
- [ ] TXXX Demonstrate approved business scenarios and record remaining limitations.
- [ ] TXXX Submit evidence for human acceptance; do not mark reviewer-owned checklist items.

## Dependencies and Execution Order

- Scope and business approval precede planning and tasks.
- Task generation and analysis may occur while design approval is pending.
- Recorded design approval precedes implementation.
- Tests and verification tasks follow feature impact; the constitution does not mandate TDD.
- Posting tests require an explicitly confirmed isolated environment.
- Convergence does not replace human acceptance or evidence review.
