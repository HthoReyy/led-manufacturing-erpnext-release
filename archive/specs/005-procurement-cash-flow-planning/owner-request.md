> Retained owner instruction, received 2026-12-19 in the Claude Code project session. The text below is
> unedited. It approves the **business scope** with mandatory corrections. It does not approve the business
> specification, technical design or implementation.

# Feature 005 — Business Scope Approval, Specify and Clarify

I approve the Feature 005 business discovery direction with the following mandatory corrections and scope decisions.

Feature name: Intelligent Procurement & Cash Flow Planning.

Accepted parent checkpoint:

`486ae41c6d47b2ecf2e16b684d536b9a1144ba43`

## 1. Approved business scope

Approve both Priority 1 and Priority 2:

- Procurement requirement consolidation.
- Supplier-specific purchasing alternatives.
- MOQ, packing multiples and excess quantity.
- Supplier-specific delivery feasibility.
- Single and split delivery alternatives.
- Explainable supplier recommendation.
- Procurement cost estimation.
- Procurement proposal selection and human approval.
- Procurement payment projection.
- Read-only native document feedback and traceability.

Payment projection is an approved extension beyond the original thesis outline.

Do not expand into general accounting, enterprise cash balance forecasting, automated purchasing, mathematical optimization or a separate purchasing system.

## 2. Decision 3 — Mandatory operational boundary correction

I do not approve creating unlinked Purchase Orders as an alternative Feature 005 execution path merely because Feature 003 operational release is disabled.

Preserve the existing accepted operational authority, release controls and native procurement lineage.

The approved direction is:

MRP → Procurement Proposal → Human Approval → Authorized Operational Release → Native Procurement Documents.

A Procurement Proposal approval is not operational release authorization.

When operational release is disabled, Feature 005 must remain usable for decision support, but must not provide a bypass for issuing procurement obligations.

Existing independent native Purchase Orders may continue to be read under the accepted planning rules. Do not change native ERPNext behavior.

For isolated end-to-end verification, propose a separately authorized Feature 003-enabled test environment if necessary.

Identify how consolidated requirements, MOQ excess and split deliveries can preserve exact recommendation, Material Request and native child-row lineage.

Do not silently increase existing Claims, weaken exact quantity checks, reinterpret native supply or redesign Feature 003.

If a safe execution contract cannot be established within the approved scope, preserve the affected capability as advisory-only and present the specific integration limitation for approval.

## 3. Procurement quantity and timing

Consolidate existing net purchase requirements rather than recomputing gross material demand.

Retain traceability to the original MRP Run, recommendation rows, required dates, Company, warehouse and Stock UOM.

Support:

- Single delivery alternatives.
- Explicit split delivery alternatives.
- MOQ and valid packing multiple adjustments.
- Excess quantity disclosure.
- Time-phased inventory feasibility.
- Late delivery exposure and remaining shortage.

A consolidated or split alternative must not hide shortages occurring before a later delivery.

Do not double-count existing inventory, scheduled receipts, purchase requirements or proposals.

Use explicit and documented lead-time and calendar semantics.

## 4. Supplier recommendation

Use a transparent, deterministic policy:

1. Verify supplier eligibility and source validity.
2. Evaluate delivery feasibility against time-phased requirements.
3. Compare total purchasing costs on an equivalent and explicitly disclosed basis.
4. Apply a deterministic tie-breaking rule.

Do not recommend an infeasible alternative merely because its unit price is lower.

If no alternative is feasible, display shortages and reasons without claiming a feasible recommendation.

Allow authorized users to choose a different eligible alternative with a recorded reason.

Supplier reliability may be displayed using existing native evidence where available. Missing history must be shown as unavailable, not as zero reliability.

Do not implement a new weighted supplier scoring engine.

Define source precedence and validity for:

- Supplier Quotation.
- Item Price.
- Supplier-specific delivery terms.
- Item lead-time fallback.
- Supplier and Item purchasing constraints.
- Packing multiples and UOM conversions.
- Payment Terms.

Do not infer MOQ from quotation quantity or assume that packing unit equals MOQ.

Missing or incomparable cost information must be disclosed and handled explicitly.

## 5. Proposal lifecycle and duplicate prevention

Define a minimal procurement proposal lifecycle with clear selection, approval, rejection, stale-data and native linkage behavior.

Separate alternative scenarios from approved purchasing decisions.

Multiple alternatives may reference the same requirement, but the system must prevent duplicate execution or duplicate financial coverage.

Define:

- Source requirement identity.
- Proposal revision and selection semantics.
- Freshness checks at submission and approval.
- Changes after approval.
- Exact and partial native linkage.
- Duplicate and retry behavior.
- Invalidated, cancelled or amended native documents.
- Permission and Company boundaries.

Reuse Feature 003 safeguards where applicable.

A proposal is not stock, scheduled receipt, accounting liability or an operational reservation.

Do not introduce a new cross-run allocation engine.

## 6. Procurement payment projection

Preserve four distinct financial categories:

- Projected purchasing expenditure.
- Committed purchasing expenditure.
- Actual outstanding payable.
- Actual payment.

Use ERPNext native documents as the authoritative source for actual obligations and payments.

Support accurate reconciliation for the approved cases involving:

- Partial Purchase Orders.
- Partial Purchase Receipts.
- Partial Purchase Invoices.
- Advance payments and their allocations.
- Partial settlement.
- Cancelled or amended documents.
- Price and tax differences.

Do not assume that PO, Invoice and Payment totals always match.

Prevent duplicate financial coverage through explicit document linkage and allocation evidence.

Do not infer links from matching supplier, Item or approximate amount.

For projected payment dates, an expected invoice date equal to expected receipt date may be used as a clearly labelled planning assumption.

Distinguish projected dates from actual native invoice due dates.

Use native Payment Terms semantics where applicable. Do not invent payment dates for missing terms.

Separate comparable tax-inclusive amounts from tax-exclusive or incomplete estimates.

Unknown amounts, unresolved allocations and undetermined dates must remain visible as limitations.

Do not post accounting transactions or claim that projected costs represent actual liabilities.

## 7. Roles and UX

Approve the proposed single Procurement & Payment Planning page with three business-oriented views:

- Purchase Requirements.
- Supplier Comparison.
- Payment Projection.

Define clear actions for Production Planner, Purchasing Officer, Production Manager and authorized Accounts users.

Purchasing Officer access to procurement requirements must be narrowly scoped and must not implicitly grant unrestricted access to MRP or Sales Order data.

Financial information must respect native document permissions and Company scope.

Preserve separation of duties and prevent self-approval.

Do not grant new broad production permissions at this stage.

## 8. Specification workflow

Create a separate Feature 005 branch and worktree from the accepted Feature 004 checkpoint.

I authorize local branch/worktree creation and specification documentation changes only.

Verify the actual active feature and preserve all existing worktrees, accepted checkpoints and protected environments.

Use the installed Spec Kit workflows:

- `/speckit-specify`
- `/speckit-clarify`

Record the approved scope and the corrections above.

Reuse the existing business discovery report. Do not repeat the AS-IS audit unnecessarily.

Prepare:

- Business specification.
- Functional requirements.
- Business rules.
- User stories.
- Proposal lifecycle.
- Numerical LED manufacturing scenarios.
- Acceptance criteria.
- Permission requirements.
- Native integration boundaries.
- Traceability to advisor feedback and thesis objectives.

Correct the existing numerical examples where assumptions or financial reconciliation rules require clarification.

Include acceptance scenarios for time-phased split deliveries, duplicate proposals, stale source requirements, MOQ excess, missing supplier evidence, partial native linkage, advance payment allocation and actual price differences.

Keep the feature proportionate to the thesis.

If the approved operational boundary or financial reconciliation cannot be supported without material expansion, present the exact issue and options for owner decision.

## 9. Stop condition

Stop at the business specification approval gate.

Do not proceed to technical planning or implementation.

Do not modify application behavior, grant roles, change site data, migrate, enable operational release, commit, push, merge or deploy.

Demo master data expansion is approved in principle only. Actual isolated-site writes require separate authorization.

Update the shared session handoff record if available.

Return a concise Vietnamese business specification review packet, highlighting only material decisions that remain unresolved.
