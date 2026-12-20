> Retained owner instruction, received 2026-12-19 in the Claude Code project session. The text below is
> unedited. It approves the **business specification** subject to its clarifications. It does not approve the
> technical design or authorize implementation.

# Feature 005 — Business Specification Approval and Technical Planning

I formally approve the Feature 005 business specification for
Intelligent Procurement & Cash Flow Planning, subject to the
mandatory clarifications below.

## 1. Owner decisions

- D1 APPROVED: MOQ and packing excess remain advisory-only.
  Preserve Feature 003 without redesigning its release contract.
- D2 APPROVED: Production Manager may view supplier prices and
  comparison information within proposals they are authorized
  to review. Do not grant unrestricted purchasing or accounting access.
- D3 APPROVED: Purchasing Officer may record supplier-specific
  MOQ with supporting evidence, applicable UOM, provenance,
  recording user, timestamp and validity where available.
- D4 APPROVED: Planned advances may be entered with explicit
  assumptions and reasons. Distinguish planned, actually paid
  and allocated advances.
- D5 APPROVED IN PRINCIPLE: Design a dedicated isolated site
  for end-to-end verification, including Feature 003 release.
  Actual provisioning, operational enablement and site writes
  require separate authorization.

## 2. Mandatory specification clarifications

Update the affected specification, scenarios, integration
boundaries, acceptance criteria and traceability before planning.

### Recommendation and execution feasibility

Distinguish independently:

- Supplier eligibility.
- Time-phased delivery feasibility.
- Compatibility with the accepted release contract.
- Current operational release availability.
- Remaining material shortage.

A recommended commercial alternative may be advisory-only.
Explain this clearly and identify a releasable alternative
when one exists without changing the approved ranking policy.

Do not imply that an approved proposal authorizes procurement.

### Scenario S3

An order of 2,000 against a requirement of 2,230 may be
representable under the release contract, subject to all
existing release conditions.

It is not fully feasible unless the remaining 230 units are
covered by verified additional supply.

Show the outstanding quantity and its required date.
Correct AC-23 and related acceptance evidence accordingly.

### Payment projection totals

Show separate and reconcilable figures for:

- Projected expenditure from release-compatible proposals.
- Projected expenditure from advisory-only proposals.
- Committed expenditure.
- Actual outstanding payable.
- Actual payment.
- Unresolved amounts and other settlements.

For S8, when no other exclusions apply, show both:

- Total including advisory-only projections: 30,624,000 VND.
- Total excluding advisory-only projections: 25,344,000 VND.

Do not count Paid amounts as future cash requirements.

Prevent duplicate coverage when proposals become linked to
native documents or when planned advances become actual payments.

### Payment schedule reconciliation

Resolve the inconsistency between AC-32 and section 5 of
native-integration.md.

Retain only independently verified schedule amounts and dates.
Place unresolved balances under Date not determined.
If no schedule portion can be safely established, classify
the full outstanding balance as undetermined.

Never invent allocations, dates or balancing values.

### Advisor feedback traceability

The owner confirms that previously reported advisor feedback
also covered purchasing quantities, what and when to purchase,
supplier-specific lead times, payable obligations and expected
payment timing.

Record this as owner-reported advisor feedback.

Do not claim that an independently verified written advisor
instruction exists.

Distinguish the advisor's business objectives from the detailed
solution proposed by the development team.

## 3. Technical planning

Continue with the installed Spec Kit process:

- Plan.
- Checklist.
- Tasks.
- Analyze.

Respect the existing Constitution 2.0.0, approved branch,
active feature and accepted Feature 004 checkpoint.

If direct skill invocation is restricted, follow the installed
workflow instructions and report the actual method used.
Do not misrepresent manual execution as skill invocation.

Reuse existing discovery evidence. Do not perform another
comprehensive AS-IS audit.

Design the minimum maintainable architecture necessary to
deliver the approved scope.

Cover:

- Actual affected files and existing reusable components.
- Procurement Proposal persistence and revision history.
- Supplier evidence and source precedence.
- Quantity, MOQ, packing and UOM calculations.
- Time-phased shortage and delivery feasibility.
- Recommendation and explanation logic.
- Proposal freshness and concurrent approval protection.
- Native document lineage and partial coverage.
- Financial reconciliation and payment-date determination.
- Server-side permissions and separation of duties.
- Page design and user actions.
- Performance considerations for large document histories.
- Data migration, compatibility and recovery requirements.
- Isolated end-to-end verification strategy.

Pay particular attention to:

- Duplicate financial coverage across proposals and native POs.
- Partial purchasing followed by proposal replacement.
- Native invoice and payment allocation semantics.
- Supplier eligibility changes after approval.
- Supplier quotation quantities and price applicability.
- Orders versus delivery lines when applying MOQ.
- The interaction between Feature 003 same-day release,
  outstanding obligations and proposal approval timing.
- Existing ERPNext Buying Settings required for consolidated POs.
- Preventing authorization leaks through aggregated financial totals.

Identify any native capability established only by source
inspection that still requires runtime verification.

## 4. Deliverables

Prepare the required technical design artifacts, including:

- plan.md.
- Data model.
- Service and API contracts.
- Architecture and integration diagrams.
- Permission matrix.
- Verification and test strategy.
- Reviewer-owned checklists.
- Dependency-ordered implementation tasks.
- Requirement-to-task-to-test traceability.
- Analyze findings and their resolution.
- Consolidated technical-review.md in Vietnamese.

Use the existing repository conventions.

Avoid unnecessary abstractions, microservices, new optimization
engines or changes to historical features.

Keep proposal approval advisory and native operational authority
unchanged.

## 5. Authorization and stopping point

I authorize specification corrections and technical planning
documentation only.

Do not begin implementation, modify application behavior,
create DocTypes in the runtime, migrate, provision sites,
grant permissions, enable operational release, create native
transactions, commit, push, merge or deploy.

Do not modify frozen research or accepted historical evidence.
Leave reviewer-owned checklist markers unchecked.

Update the shared session handoff if available.

Stop at the Technical Design Approval Gate.

Return a concise Vietnamese technical review with material
design decisions, unresolved risks, implementation workload
and the exact documents requiring my review.
