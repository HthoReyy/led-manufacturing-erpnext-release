# Accelerated Development — Governance Approval & Feature 003

## Owner authorization

I approve the proposed eight-file Governance Amendment from the December 15, 2026 Governance and Feature 003 Readiness Report.

I approve upgrading the project Constitution from 1.0.0 to 2.0.0.

The original thesis outline is a reference document, not a permanent product-development boundary. There is no fixed limit on separately approved capabilities.

I also approve the business scope of Feature 003 — Planning Integrity & Execution Readiness, subject to the decisions and constraints below.

Accelerate development. Do not conduct another comprehensive AS-IS audit or produce another redundant readiness report.

## Phase 1 — Apply approved governance

Use the existing readiness report, proposed governance diff and evidence package.

Perform only a concise preflight to verify repository, HEAD, working tree, application mapping and active feature context.

Execute `$speckit-constitution` to apply the approved Constitution 2.0.0 amendment.

Synchronize the other seven approved dependent files.

Resolve approval placeholders using the actual date and reference of this owner authorization.

Preserve original ratification history, accepted specifications, approved BPMN, certified historical data and frozen research evidence.

Verify the applied changes against the approved diff.

## Phase 2 — Approved business decisions

Use the existing readiness report requirements F003-FR-001 through F003-FR-014, business rules and acceptance matrix as the approved business scope.

The following decisions are resolved:

1. New custom-generated Purchase and Manufacture Material Requests must use canonical Stock UOM and conversion factor 1, with native precision-aware verification.

2. Unsupported alternate-UOM legacy records, ambiguous amendments and invalid native links must return Needs Review. Do not rewrite historical native records.

3. Every new operational issuance must validate current relevant demand, stock, BOM, supply, reservation, allocation and request coverage.

4. Material changes require replan and renewed review. Do not silently alter an approved recommendation.

5. Use one operational release domain per Company with one active approved run/revision in the initial implementation. Other runs remain available for what-if analysis.

6. Preserve outstanding obligations during operational revision transitions. Unsupported overlap or unresolved lineage must block the affected transition or issuance.

7. Durable global cross-run physical stock allocation is excluded from Feature 003.

8. Exact authorized retries must preserve idempotency, quantity integrity, source/target permissions and native document ownership.

9. Block new unsupported coarse Production Scenario calculations. Label legacy metrics as historical and unsupported. Preserve existing stored data and authorized access.

10. Retain the currently supported Production Control capacity comparison. Defer the larger persisted finite-schedule enhancement.

11. Retain conservative Needs Review behavior for unsupported partial, return, cancellation and amendment lifecycles.

12. Include the isolated same-dataset native execution and replanning acceptance requirements. Do not provision, migrate, seed or post on any site until separately authorized.

## Phase 3 — Execute Spec Kit continuously

Create the next sequential feature using:

`$speckit-specify Planning Integrity & Execution Readiness`

Verify the actual next feature number before creating it. Expected directory:

`specs/003-planning-integrity-execution-readiness`

Then execute the installed Spec Kit commands in the following order:

- `$speckit-specify`
- `$speckit-clarify`
- `$speckit-plan`
- `$speckit-checklist`
- `$speckit-tasks`
- `$speckit-analyze`

Do not stop between commands merely to request repeated approval of business decisions explicitly resolved in this prompt.

If Clarify identifies a genuinely unresolved material business decision, stop and report only that blocker and its alternatives.

Otherwise continue automatically through Analyze.

## Technical design priorities

Reuse existing MM/MTS safeguards, replenishment services, native quantity validation, Claim ownership and lineage adapters.

Design the minimum safe changes necessary to satisfy the approved scope.

Pay particular attention to:

- Native writer races during validation and issuance.
- Lock acquisition order and transaction lifetime.
- Fresh database reads under REPEATABLE READ.
- Uncommitted batch state invisible to separate read connections.
- Atomic MR Draft, Claim and review linkage.
- Revision transition and outstanding obligation conservation.
- Permission checks on direct APIs and retries.
- Unsupported modes that must remain non-issuable.

Do not claim that a Company mutex or Claim constitutes a global stock reservation.

Where complete native source-consistency protection is infeasible, explicitly constrain the supported issuance mode and document fail-closed behavior.

Avoid unnecessary abstractions, new engines or broad architectural refactoring.

## Required deliverables

Produce the normal Spec Kit artifacts, including:

- spec.md
- plan.md
- tasks.md
- Applicable checklists
- Data model and contracts where necessary
- Traceability and analysis results

Provide one concise final report containing:

1. Applied governance changes and effective Constitution version.
2. Feature directory and active context.
3. Proposed implementation architecture.
4. New or changed DocTypes, if any.
5. Transaction, lock and native source-consistency design.
6. RBAC and migration impact.
7. Requirement-to-task-to-test traceability.
8. Analyze findings and unresolved risks.
9. Recommended implementation sequence.
10. Exact commands and actual verification results.

Do not generate another long generic audit or project overview.

## Stop condition and safety

Stop after Analyze and the consolidated technical design review.

Do not run `$speckit-implement` yet.

Do not mark reviewer-owned checklist items as approved.

No application implementation, database migration, native posting, demo seeding, core modification, certified-history changes, experiment changes, commit, push or merge is authorized in this phase.

Governance edits and normal Feature 003 specification artifacts are explicitly authorized.

The objective is to reach an implementation-ready design in this session, not to create additional intermediate review cycles.