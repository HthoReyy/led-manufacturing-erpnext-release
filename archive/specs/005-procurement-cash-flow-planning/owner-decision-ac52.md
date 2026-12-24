# Owner decisions on AC-52 and overlapping forecasts

**Received**: 2026-12-19 17:49 UTC, after the report of the final qualification stage. The text below is the owner's instruction, unchanged.

| Decision | Where it is applied |
|---|---|
| 1. An approval must not be saved on changed source data. BR-006 is unchanged | T053; [contract](contracts/procurement-planning.md), section Approval; FR-013, AC-52 |
| 2. Approved forecasts may coexist; the planner chooses explicitly when they conflict | T054; contract, section Forecast check; FR-003, AC-19 |

This instruction is not the acceptance of Feature 005.

---

> # Feature 005 — Targeted AC-52 Closure and Final Acceptance
>
> The final qualification report is acknowledged. Feature 005 remains unaccepted pending AC-52 closure.
>
> Proceed with the following targeted correction. Preserve all previously verified functionality and evidence.
>
> ## 1. Business decisions
>
> ### Decision 1 — AC-52
>
> Option A is not accepted as the final solution.
>
> Option C is the preferred architectural direction, subject to technical feasibility and evidence.
>
> BR-006 remains unchanged. An approval must not be persisted using materially changed source data.
>
> Do not weaken BR-006 or AC-52 to accommodate the current implementation.
>
> The observed 2,574,000 VND incorrectly classified as verified expenditure demonstrates a material advisory decision integrity problem, even though Feature 003 successfully prevents invalid operational release.
>
> ### Decision 2 — Overlapping Forecast Versions
>
> Approved Forecast Versions may coexist.
>
> Approval does not automatically establish exclusive operational effectiveness.
>
> Apply the following policy:
>
> - Do not automatically select the newest Approved Forecast Version.
> - Detect overlapping forecasts within the relevant planning scope and dates.
> - Require explicit authorized user selection when a conflict affects the planning decision.
> - Preserve the selected Forecast Version and historical proposal lineage.
> - Require revalidation or revision when the selected planning basis changes.
> - Do not double-count overlapping alternative forecasts.
> - Do not automatically modify or cancel existing native purchasing obligations.
> - Preserve unrelated Item and planning scopes.
>
> Retain the existing conflict detection and explicit Planner selection behavior where it already satisfies this policy.
>
> Do not introduce a new Effective Forecast DocType or a broader forecast activation framework.
>
> ## 2. Recover and preserve the accepted implementation baseline
>
> Read the current worktree, active feature, AGENTS.md, CLAUDE.md, constitution, approved specifications, final qualification report and SESSION_HANDOFF.md.
>
> Verify the actual source fingerprint, Git status, isolated-site identity and disabled release status.
>
> Preserve the existing qualification ZIP and evidence.
>
> Do not reset, recreate, clean or overwrite the worktree.
>
> Review the traceability of T044–T052 against the previously authorized scope.
>
> ## 3. Design the smallest correct AC-52 correction
>
> Investigate an optimistic validation approach with a short protected final critical section:
>
> 1. Capture the relevant source snapshot.
> 2. Perform expensive calculation outside the final source fence.
> 3. Acquire the appropriate proven source protection.
> 4. Read the latest committed source state.
> 5. Compare it against the calculation snapshot.
> 6. Refuse approval if relevant differences exist.
> 7. Otherwise persist the approval atomically.
> 8. Commit or rollback and release all locks.
>
> Evaluate whether existing Feature 003 source-fencing components can be safely reused without weakening their invariants.
>
> Explicitly verify:
>
> - Native writer participation and actual database lock coverage.
> - Complete relevant source dependencies.
> - Fresh committed reads rather than stale transaction snapshots.
> - Deterministic lock ordering.
> - Transaction boundaries.
> - Lock ownership until commit or rollback.
> - Permission and Company scope.
> - Duplicate requests and retry behavior.
> - Deadlock and timeout handling.
>
> A named lock alone is insufficient if native ERPNext writers do not honor it.
>
> Do not hold broad source locks throughout the existing 100–180 second calculation unless separately approved.
>
> Do not claim that the final protected section takes only a few seconds without measurement.
>
> If a correct bounded solution requires a substantial Feature 003 redesign, new broad locking behavior or a material architecture change, stop at the technical design gate and report the options and trade-offs.
>
> Otherwise, proceed with the smallest correction within the approved architecture.
>
> ## 4. Targeted implementation and verification
>
> Update the relevant specification, technical plan, tasks and traceability without restarting Feature 005.
>
> Implement the approved correction.
>
> Add deterministic concurrency tests covering:
>
> - Source changes before approval begins.
> - Source changes during expensive calculation.
> - Source changes immediately before the protected final validation.
> - Native writers attempting changes during the protected critical section.
> - Changes committed after approval commits.
> - Competing approvals.
> - Repeated approval requests.
> - Interrupted approval and rollback.
> - Permission revocation.
> - Lock cleanup.
>
> Include relevant stock, demand and purchasing source changes.
>
> Reproduce the previously observed stale approval and verify that the changed source is refused before approval persistence.
>
> Verify that invalidated expenditure does not remain classified as currently verified.
>
> Confirm that legitimate changes after a successfully committed approval are handled by the approved subsequent freshness lifecycle.
>
> Verify the overlapping Forecast Version policy, including non-overlapping and unrelated planning scopes.
>
> ## 5. Regression and final-source qualification
>
> Run the affected native, numerical, permission and browser tests.
>
> Run the complete applicable Python and page regression suites.
>
> Preserve the frozen research datasets and experiments.
>
> Requalify the genuine Feature 003 operational release profile on the final application fingerprint in the previously authorized isolated environment.
>
> Verify incorrect fingerprint rejection and exact native lineage.
>
> Do not bypass open-obligation preflight or manipulate qualification fingerprints.
>
> Disable release after verification.
>
> Reuse unaffected prior evidence only where its applicability to the final source is explicitly justified.
>
> ## 6. Performance boundaries
>
> Measure the complete approval duration and the protected critical-section duration separately.
>
> Measure native writer blocking, timeout behavior and lock cleanup.
>
> Do not undertake broad performance optimization or unrelated UI redesign.
>
> The existing daily operational performance limitation remains documented.
>
> ## 7. Final deliverables
>
> Produce:
>
> - AC-52 root-cause and correction report.
> - Updated requirement-to-test traceability.
> - Actual concurrency and regression results.
> - Final-source qualification evidence.
> - Updated final-qualification.md.
> - Updated SESSION_HANDOFF.md.
> - A new evidence ZIP with inventory and SHA-256 checksums.
> - A concise Vietnamese acceptance report.
>
> Distinguish new evidence from reused evidence.
>
> Target full verification of all 52 acceptance criteria, but do not mark any criterion passed without supporting evidence.
>
> ## 8. Scope restrictions and stopping point
>
> Use only the previously authorized isolated verification environment for controlled tests.
>
> Do not modify protected sites, ERPNext core, frozen research data or production permissions.
>
> Do not automatically create operational purchasing obligations outside the authorized test scenarios.
>
> Do not commit, push, merge, deploy or begin Feature 006.
>
> Stop at the human acceptance gate.
>
> Continue independently within this scope. Request a decision only if the preferred correction requires a material architectural change or cannot satisfy the approved business contract.
