# Feature 003 — Complete Remaining Implementation, Acceptance and Convergence

## 1. Objective and authorization

Continue and complete Feature 003 — Planning Integrity & Execution Readiness.

I authorize the remaining implementation, defect correction, integration testing, isolated native execution and convergence within the previously approved Feature 003 scope.

Prioritize correctness, business integrity, architectural quality and comprehensive verification over artificial limits on execution time or reasoning effort.

Do not reduce acceptance criteria, weaken safety controls or introduce shortcuts merely to complete the feature faster.

## 2. Existing implementation context

Implementation worktree:

`/workspace/development/lmd-bench/feature003-implementation`

Branch:

`003-planning-integrity-execution-readiness-impl`

Feature directory:

`specs/003-planning-integrity-execution-readiness`

Existing isolated site:

`led-f003-test.localhost`

Constitution: 2.0.0.

Read the current implementation report, tasks.md, convergence findings, acceptance matrix, relevant contracts and existing test evidence.

The previous implementation report recorded:

- 31 of 37 original tasks complete.
- Five additional convergence tasks, T038–T042.
- 332 passing site-free regression tests.
- 16 passing database concurrency probes.
- Successful isolated native quantity, permission, migration and recovery checks.
- A genuine Forecast-to-Manufacturing chain producing 201 finished goods.
- 58 verified Stock Ledger Entries.
- Successful completion replanning with zero new recommendations.
- An operational source profile that remains disabled.

Reverify the actual current state rather than assuming the report is still fully current.

Preserve all existing implementation work and evidence. Do not restart the feature or repeat completed work unnecessarily.

## 3. Resume the existing implementation workflow

Continue the installed `$speckit-implement` workflow using the current task list.

Complete the outstanding original tasks T022–T025, T030 and T032, together with the convergence tasks T038–T042, wherever they remain incomplete.

Follow the actual dependencies and requirements in tasks.md.

Reuse existing implementation and test infrastructure. Parallelize genuinely independent work where appropriate.

Resolve ordinary implementation defects autonomously within the approved scope.

## 4. Complete T038 — Competing operational releases

Execute the remaining genuine concurrent operational release cases, including:

- Overlapping plans competing for the same ten units of shared stock.
- Equal-key and different-key concurrent release attempts.
- Overlapping demand identities and warehouse subsets.
- Competing MM and MTS issuance.
- Competing operational revision activation.
- Company isolation and cross-Company contention.
- Duplicate coverage prevention.
- Exact retry and lost-response behavior.

Use independent database sessions and deterministic synchronization barriers.

Verify actual native documents, Claims, release revisions and authorized quantities.

Generic database lock probes are not substitutes for actual operational release acceptance.

Prove that the same physical stock is not credited multiple times within the supported release regime.

Do not introduce or claim a global physical stock reservation ledger.

## 5. Complete T039 — Native writer races

Complete the outstanding native source-consistency matrix.

Test actual concurrent native transactions affecting relevant planning dependencies, including:

- Purchase Receipt and outstanding purchase supply.
- Bin and stock changes through native transactions.
- Stock Reservation Entry.
- Sales Order and demand changes.
- BOM and BOM version changes.
- Existing and newly inserted source rows.
- Other material dependencies required by the approved source closure.

Exercise the actual validation-to-issuance transaction boundary.

Verify that each conflicting transaction results in either a valid serialized decision or an explicit rejection/retry outcome.

No stale successful issuance is acceptable.

Inspect the existing source-fencing implementation, including:

- Actual lock coverage.
- Freshness of the original writer transaction.
- Fresh proof-reader behavior.
- Writer-local staged changes.
- Lock ordering.
- Lock lifetime.
- Timeout and rollback cleanup.
- Source profile attestation.

Retain measured fence acquisition, lock-hold, request duration and unrelated-writer contention evidence.

Do not redesign the entire fencing mechanism unless concrete evidence identifies a correctness or feasibility problem that cannot be resolved within the approved design.

Keep unsupported paths disabled.

## 6. Complete T040 — Permission and scope validation

Complete the remaining native API and persona acceptance cases.

Verify:

- Permission revocation between review and issuance.
- Permission changes between initial request and retry.
- Company, Warehouse and Item scope restrictions.
- Source and target document permissions.
- Planner self-approval rejection.
- Reviewer creation without native MR Create rejection.
- Hidden or foreign native document references.
- Exact authorized read-only reuse.
- Direct API attempts to bypass operational authority.
- Invalid, changed or ambiguous native child ownership.

Do not grant additional permissions merely to make a test pass.

Preserve role separation and the existing approved RBAC model.

## 7. Complete T041 — Transaction, failure and retry verification

Complete the remaining deterministic transaction failure and coordinator tests.

Cover the outstanding cases in the acceptance matrix, including:

- Deadlock and timeout behavior.
- Retry after transaction rollback.
- Lost-response recovery.
- Concurrent duplicate attempts.
- Failure during native document creation.
- Failure before Claim or review linkage.
- Failure during a later batch row.
- Staged-state visibility.
- Lock release after commit and rollback.
- Native cancellation and amendment ambiguity.

Verify committed database state independently after each relevant failure.

No orphan Draft, Claim, release manifest or unauthorized review state may remain.

Do not introduce intermediate business commits.

Unsupported lifecycle states must remain explicitly blocked or Needs Review.

## 8. Complete T042 — Final-source native E2E replay

The previous successful native chain predates some final implementation hardening. Execute a complete replay against the final application source and source profile attestation.

Preserve the existing revision-3 reviewer environment and its evidence.

I authorize preparing a separate, verified disposable replay environment or restoring an appropriate isolated baseline using a previously absent database identity if necessary.

Before any write, verify isolation from the existing main/demo site and existing reviewer data.

Do not overwrite an existing database or reset the current reviewer environment.

Execute the complete supported chain:

Approved Forecast
→ MTS Planning
→ MRP
→ Operational Release
→ Recommendation Review
→ Purchase and Manufacture Material Requests
→ RFQ and Supplier Quotation
→ Purchase Order
→ Partial Purchase Receipt
→ Intermediate Replanning
→ Remaining Purchase Receipt
→ SFG Manufacturing
→ FG Manufacturing
→ Work Orders
→ Job Cards
→ Stock Entries
→ Production Control
→ Final Replanning
→ Terminal Operational Revision Transition.

Verify:

- Quantity conservation at each BOM level.
- Exact native parent/child references.
- Correct partial-receipt and outstanding PO quantities.
- No double counting of physical stock and scheduled receipts.
- No duplicate request coverage.
- No double counting of SFG consumption or completed output.
- Correct final stock and Stock Ledger Entries.
- Role-correct native execution.
- Correct read-only replanning while obligations remain open.
- Supported terminal revision transition.
- Rejection of unresolved nonterminal transitions.
- Preservation of all previous evidence.

The replay must use the final implemented source, not an earlier partially hardened version.

If an acceptance case is intentionally unsupported under the approved contract, demonstrate the expected safe rejection rather than treating the case as skipped success.

## 9. Full regression and system verification

After completing the remaining implementation and isolated acceptance cases, execute the relevant full regression suite.

Verify that:

- Existing MM/MTS numerical results remain unchanged for equivalent inputs.
- Forecast Evaluation and Forecast Generation continue to operate correctly.
- Existing planning, allocation and purchase lineage contracts remain intact.
- Native Production Control and eligible capacity comparison remain available.
- Legacy scenario containment preserves historical records.
- Existing role permissions remain intact.
- Native ERPNext/Frappe core remains unchanged.
- Certified historical demand remains unchanged.
- Frozen research sources and EXP-01/02/03 artifacts remain unchanged.
- Migration and recovery requirements remain satisfied for the final schema.

Record actual commands, test counts, failures, errors, skips and execution conditions.

Do not fabricate passing evidence or modify expected results without an approved requirement.

## 10. Convergence

Run the installed `$speckit-converge` workflow after implementation and verification.

Evaluate all approved functional requirements, business rules, success criteria, acceptance cases, architectural invariants and Constitution principles.

Reconcile the original 37 tasks with the additional convergence tasks.

Mark tasks complete only when their implementation and required evidence are complete.

Address actionable critical and high findings within the approved scope and repeat verification as necessary.

Do not force convergence if unresolved safety or correctness problems remain.

Do not mark reviewer-owned checklist items approved on behalf of the human reviewer.

## 11. Final deliverables

Provide a consolidated Feature 003 completion report and evidence package containing:

1. Final implementation status.
2. Actual task completion and remaining tasks, if any.
3. AC01–AC15 acceptance matrix with evidence.
4. Final regression results.
5. Actual competing-release and native writer-race results.
6. Permission, transaction, rollback and retry evidence.
7. Final-source native E2E document identities.
8. Partial and final replanning results.
9. Source-fencing performance and contention measurements.
10. Migration, recovery and isolation verification.
11. Research and historical data preservation.
12. Changed-file inventory and final source identity.
13. Final Spec Kit convergence outcome.
14. Remaining limitations and recommended deployment procedure.
15. Exact steps for reproducing and demonstrating the implemented functionality.

Distinguish implemented functionality, verified behavior, unsupported behavior and unresolved findings.

## 12. Safety boundaries

The approved Feature 003 scope and Constitution 2.0.0 remain authoritative.

Application implementation and verified isolated-site testing are authorized.

The following remain unauthorized:

- Main/demo-site migration or data mutation.
- Production deployment or operational profile enablement outside the authorized isolated test harness.
- Native ERPNext/Frappe core modifications.
- Direct Bin, SLE or GL manipulation.
- Unapproved business-process changes.
- Certified historical data or frozen research modification.
- Commit, push or merge.
- Starting unrelated features.

If a genuine blocker requires a material architecture or business-scope decision, present the evidence and recommended resolution. Continue other independent authorized work where safe.

The objective is a technically sound, comprehensively verified Feature 003 ready for human acceptance and a subsequent controlled deployment decision.