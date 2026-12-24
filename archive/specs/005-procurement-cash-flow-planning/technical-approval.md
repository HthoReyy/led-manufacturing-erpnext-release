# Technical design approval – owner instruction, 2026-12-19

Retained verbatim. This is the recorded design approval for T1 to T8 and the authorization for implementation and one new isolated test site.

---

# Feature 005 — Technical Design Approval and Complete Implementation

## 1. Owner authorization

I approve the Feature 005 technical design, including T1–T8,
subject to the mandatory corrections and clarifications below.

I authorize:

- Technical documentation corrections.
- Implementation of Priority 1 and Priority 2.
- Creation of the two approved custom DocTypes.
- Application changes within led_planning.
- Relevant automated and browser testing.
- Creation of one new, verified isolated test environment.
- Migration, test role assignments, synthetic master data,
  operational release qualification and controlled native
  transactions exclusively within that isolated environment.
- Implementation verification and Converge.

This authorization does not include main/demo deployment,
changes to protected sites, production permissions, commits,
pushes or merges.

Preserve the accepted Feature 004 parent checkpoint:

486ae41c6d47b2ecf2e16b684d536b9a1144ba43

Verify the actual Feature 005 worktree, branch, active feature,
Git status and application mapping before implementation.

## 2. Technical decisions

T1 APPROVED:
Retain planner handover, same-day freshness requirements for
submission and full recalculation at approval.

T2 APPROVED:
Use the two proposed DocTypes and the documented separation
between operational fields and protected commercial evidence.

T3 APPROVED WITH CONDITIONS:
Implement the proposed narrow permission design.

Accounts Manager may receive Purchase Order Read in the
isolated test environment only.

Verify actual document visibility, Company restrictions,
direct native access and the impact of combined roles.

Do not add unrelated purchasing authority or apply grants
to protected environments.

T4 APPROVED WITH CONDITIONS:
Authorize the four documented narrow internal calculations.

Enforce server-side authorization, exact output allowlists,
Company and warehouse scope, and protection against disclosure
through errors, totals, filters and document identifiers.

Do not introduce generic permission bypasses.

T5 APPROVED:
Calculate payment projections on demand using bounded,
set-based reads.

Never present incomplete financial totals as complete.

T6 APPROVED WITH MODIFICATION:
Preserve proposals that have not been refreshed today,
but distinguish them from currently verified proposals.

Show separately:

- Currently verified projected expenditure.
- Projected expenditure pending revalidation.
- Advisory-only projected expenditure.
- Committed expenditure.
- Actual outstanding payable.
- Actual payments.
- Unresolved amounts.

Keep freshness and release compatibility as independent
dimensions. Prevent double counting between categories.

Show totals with and without pending revalidation and
advisory-only projections where authorized.

Known stale proposals remain excluded from current totals.

Opening the payment page must not trigger a full MRP
recalculation.

T7 APPROVED:
Requalify the Feature 003 release profile only in the
authorized isolated environment.

Preserve its accepted source integrity, release controls,
quantity verification and native lineage.

If qualification fails, do not weaken or bypass safeguards.
Continue independent implementation and verification work,
then report the precise blocker.

T8 APPROVED:
Implement Priority 1 first, then Priority 2 without another
owner approval between them.

## 3. Mandatory design corrections

Update the affected design artifacts, requirements,
acceptance cases, checklist references and tasks before
implementing the corresponding behavior.

### Supplier Order Rule

Add Company scope to LED Supplier Order Rule.

Validate overlapping active validity periods within:

Company + Supplier + Item + UOM.

Enforce Company scope on reads, writes, evidence access,
attachments and supplier rule selection.

### Requirement freshness and native coverage

Define exact non-overlapping ownership of quantities across
Material Requests, Purchase Orders and Purchase Receipts.

Do not sum successive document stages as independent supply.

For a 1,000-unit MR, a linked 1,000-unit PO and a
600-unit receipt, recognize 600 received and 400 outstanding
without treating the three document quantities as 2,600.

Test partial ordering, partial receiving, cancellation,
amendment, proposal replacement and repeated refresh.

Preserve the accepted MRP calculation semantics.

### Advance reconciliation

Distinguish historical cash paid from the amount currently
allocated to a Purchase Order or Purchase Invoice.

Moving an advance allocation from a PO to an invoice must
not generate a second projected advance.

Test full and partial advance allocation, subsequent
invoice cancellation, outstanding advances and missing
allocation evidence.

Do not infer financial relationships from supplier,
amount or approximate dates.

### Permissions and concurrency

Verify that aggregate results cannot reveal unauthorized
financial facts.

Test revoked permissions, combined roles, restricted Company
and warehouse access, self-approval, competing approvals,
stale revisions and repeated requests.

Ensure named locks and transaction boundaries are verified
under actual concurrent execution.

Avoid expanding lock scope beyond demonstrated requirements.

## 4. Implementation workflow

Use the installed Spec Kit Implement and Converge workflows
where invocable.

If direct invocation is restricted, follow their installed
instructions and accurately describe the execution method.

Reuse the approved design and existing source evidence.
Do not restart discovery or regenerate unrelated artifacts.

Execute all approved tasks T001–T037 and newly required
correction tasks.

Preserve the established architecture:

- Pure engine calculations.
- Native source adapters.
- Services for authorization, lifecycle and transactions.
- Frappe Pages and DocTypes for presentation and persistence.

Do not modify ERPNext or Frappe core.

Do not create a parallel accounting system or purchasing
execution path.

Proposal approval must create no native procurement document,
Claim, release record, stock movement or accounting entry.

## 5. Verification

Execute proportionate verification for every changed behavior:

- Numerical unit tests.
- JavaScript and UI tests.
- Service integration tests.
- Permission and confidentiality tests.
- Concurrent approval and retry tests.
- Feature 001–004 regression tests.
- All approved acceptance scenarios.
- Synthetic workload measurements.
- Browser demonstration.
- Isolated native procurement and payment reconciliation.

Verify all source-only assumptions listed in research.md
V1–V11 where runtime verification is authorized and feasible.

Use native APIs and controllers for authorized test
transactions.

Verify actual document identities, quantities, dates,
amounts, statuses and relevant stock/accounting effects.

Browser evidence must capture the actual displayed result
and calculation request rather than merely recording the
intended input.

Preserve original unsuccessful attempts and document their
disposition.

Do not report an unexecuted test as passed.

## 6. Execution efficiency and continuity

Prioritize implementation and meaningful verification.

Avoid repeated comprehensive repository audits, redundant
test executions, unrelated performance work and excessive
documentation.

Reuse valid evidence when the corresponding behavior
has not changed.

Maintain SESSION_HANDOFF.md if present, or the existing
equivalent handoff mechanism, after meaningful milestones.

Record completed tasks, remaining tasks, changed files,
test results, incomplete commands and the exact next action.

If usage limits interrupt the session, the next coding
agent must be able to resume without restarting the feature.

## 7. Deliverables

Provide:

- Completed implementation and task status.
- Updated technical and business documentation.
- Updated affected BPMN diagrams.
- Architecture and source-code navigation updates.
- Acceptance and requirement traceability.
- Test commands and pass/fail/skip counts.
- Native document reconciliation evidence.
- Screenshots and a reproducible demonstration guide.
- Workload measurements and remaining limitations.
- Convergence findings and dispositions.
- Preservation verification.
- A concise Vietnamese completion report.

Do not mark reviewer-owned checklist items.

Do not perform human acceptance, commit, push, merge,
deploy or enable operational release on protected sites.

Stop at the human acceptance gate.

Respond in Vietnamese.
