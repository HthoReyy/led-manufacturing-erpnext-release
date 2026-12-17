# Feature 003 — Accelerated Implementation, Verification and Convergence

## 1. Owner authorization

I approve the Feature 003 technical design and authorize application implementation within the approved specification, plan, contracts and acceptance criteria.

Feature:

`specs/003-planning-integrity-execution-readiness`

Use the completed December 15, 2026 design package and its 37 implementation tasks.

Constitution 2.0.0 governs this work.

Do not perform another comprehensive audit, restart Specify/Clarify/Plan/Analyze, or generate another readiness report.

Proceed with implementation and verification in this session.

This approval is conditional on the source-consistency, transaction, permission and isolated native acceptance requirements below. Design approval does not mean those tests have already passed.

## 2. Preflight and preservation

Perform a concise preflight:

- Verify repository, actual Git HEAD, working tree, Bench, site, installed versions and application mapping.
- Verify active Spec Kit Feature 003.
- Record the existing approved governance and specification changes.
- Preserve all uncommitted authorized work.
- Create a dedicated Feature 003 implementation branch if compatible with the installed workflow and current repository state.
- Do not reset, discard, overwrite or stash unrelated owner changes without approval.
- Record this design and implementation authorization in the feature artifacts.

Do not change the approved business scope.

Do not automatically mark reviewer-owned checklist items as approved.

## 3. Implementation strategy

Execute `$speckit-implement` using the existing tasks.md and actual installed Spec Kit workflow.

Respect task dependencies, but parallelize independent work where supported and safe.

Organize the work into four streams.

### Workstream A — Canonical Quantity and Claim Integrity

Implement D1 and its associated acceptance criteria.

- Canonical Stock UOM and factor 1 for new Purchase and Manufacture MR Drafts.
- Native precision-aware verification.
- Exact native document and child-row ownership.
- Safe existing-link inspection and retry behavior.
- Conservative Needs Review for unsupported alternate-UOM and amendment cases.
- No historical native document rewrite.

Reuse existing quantity validation and lineage safeguards.

### Workstream B — Operational Release Control

Implement D2 and the approved release-control design.

- LED Operational Release DocType.
- One active operational release domain/revision per Company.
- Explicit what-if versus operational release authority.
- Current-state validation.
- Review binding and stable obligation identity.
- Whole-domain shared-material validation.
- Atomic MR Draft, Claim, allocation and review/manifest updates.
- Idempotent retries and failure recovery.
- Conservative terminal-only revision transition.
- Fail-closed unsupported issuance paths.

Reuse existing MM/MTS calculations and services.

Do not build a global physical stock allocation ledger.

### Workstream C — Production Scenario Integrity

Implement D3/D4 containment without waiting for the full release-control workstream where dependencies permit.

- Block unsupported legacy coarse calculation at the backend.
- Suppress misleading operational shortage and lateness claims.
- Preserve historical result and input bytes.
- Clearly label historical overlay metrics as unsupported.
- Retain existing eligible Production Control capacity comparison.
- Verify direct API and UI behavior.

Do not implement a new scheduling engine or persisted finite-schedule workbench.

### Workstream D — Isolated Test Infrastructure

Prepare the isolated test environment early.

Do not defer environment setup or database feasibility testing until all application code has been written.

## 4. Explicit isolated-site authorization

I authorize creation and use of one disposable Feature 003 test site, with the proposed name:

`led-f003-test.localhost`

This authorization is limited to an independently verified isolated test environment.

Before any database write:

1. Confirm that the target site and database are not lmd.localhost or any existing owner/demo/production database.
2. Confirm the target database identity, database host, installed applications and application source mapping.
3. Confirm that the proposed site name does not overwrite an existing site or unrelated data.
4. Use separate site configuration, files, database identity and Redis/runtime isolation as applicable.
5. Record the isolation evidence and recovery procedure.
6. Ensure the Feature 003 branch does not serve or migrate the existing main/demo site unintentionally.
7. Keep external notifications, email delivery, webhooks and unrelated scheduled processing disabled.

Within the verified isolated environment, I authorize:

- Installation/schema synchronization of the existing applications and Feature 003 custom schema.
- Migration and recovery verification.
- Controlled synthetic fixture creation or a verified isolated copy of the required data.
- Test personas and approved isolated permission setup.
- Native MR, RFQ, SQ, PO, PR, WO, Job Card and Stock Entry transactions required by acceptance.
- Controlled submission, cancellation or amendment strictly where required by isolated test cases.
- Independent-session concurrency, rollback, lock and performance tests.

Do not modify existing certified history to force a test result. Use a controlled copy or separately identified fixture.

If safe isolation cannot be established, continue all safe implementation and site-free tests, and report the isolated verification blocker.

Never substitute the existing lmd.localhost site for the isolated target.

Do not initialize a new Bench or reset the existing Bench.

## 5. Early source-fencing feasibility spike

The proposed full-range fencing across 44 regular tables and the special Singles index is approved as a candidate design, not as proven operational safety.

Test feasibility as soon as the isolated database environment is available, before investing heavily in complete integration.

Use actual independent MariaDB connections and deterministic synchronization barriers.

Verify:

- Empty-table range protection.
- Supremum/EOF insert protection.
- Previously absent matching source rows.
- Existing row updates and deletes.
- Singles secondary-index behavior.
- Native transaction conflicts.
- Old REPEATABLE READ writer snapshots.
- Fresh proof-reader behavior.
- Writer-local staged changes.
- Lock ordering and outer transaction callback lifetime.
- Deadlock/timeout cleanup.
- Multiple Companies and unrelated native writer contention.

Measure:

- Rows scanned.
- Fence acquisition duration.
- Total lock-hold duration.
- Complete release request duration.
- Blocked native writer duration.
- Deadlocks, timeouts and retries.

The proposed 15-second acquisition limit is not a total transaction or lock-hold guarantee. Report these separately.

Inspect native controller reads that may still observe an old writer consistent-read snapshot after fencing. Do not assume that a fresh detached proof reader makes every subsequent writer read current.

Do not weaken the approved correctness requirement to make the test pass.

If the candidate source fence is unsafe, impractical or materially affects unrelated ERP operations:

- Keep affected creating paths disabled.
- Retain working independent improvements.
- Record the exact failing test, measured evidence and technical cause.
- Propose the smallest viable alternative.
- Escalate only if a material design or business-contract change is required.

Do not spend the entire implementation cycle investigating this one mechanism while leaving independent corrections unfinished.

## 6. Native consistency and permissions

All creating routes must enforce the approved authority and validation contract.

Never use:

- Permission bypass as a business solution.
- Direct Bin, Stock Ledger Entry or GL manipulation.
- Native ERPNext/Frappe core modification.
- Intermediate business commits.
- A Company mutex as a substitute for native source consistency.
- A Claim as a substitute for physical stock reservation.
- Unverified fallback paths.
- Client-provided proof flags as operational authorization.

Recheck actor permissions, Company, Warehouse, source, target and native ownership on every relevant action and retry.

The operational source profile remains disabled by default.

Temporary isolated candidate execution is allowed only inside the controlled test harness with real transaction, validation and permission behavior. It does not authorize production enablement.

## 7. Execute acceptance and regression tests

Implement and execute the approved Feature 003 acceptance matrix AC01–AC15.

Include:

- Pure and numerical tests.
- Existing regression suite.
- Canonical and alternate-UOM cases.
- Native validation and precision tests.
- Direct API and permission-negative tests.
- Independent-session concurrency tests.
- Native writer-race tests.
- Batch and transaction rollback tests.
- Lost-response and retry tests.
- Legacy Production Scenario preservation.
- Existing capacity comparison regression.
- Isolated schema migration and recovery.
- Research and certified-data preservation.

Do not change expected numerical results merely to make a regression pass.

If a historical test explicitly asserts the defective behavior being corrected, update it according to the approved requirement and add a meaningful regression case.

Record exact commands, test modules, pass/fail/error/skip counts and execution conditions.

## 8. Same-dataset native execution

Within the authorized isolated site, implement and verify the approved integrated scenario:

Approved Forecast  
→ MTS / Material Planning  
→ MRP  
→ Operational Release and Review  
→ Purchase and Manufacture MR Drafts  
→ Native Procurement  
→ Purchase Receipt  
→ SFG and FG Work Orders  
→ Job Cards and Stock Entries  
→ Production Control  
→ Replanning.

Preserve exact native parent/child document references.

Verify:

- Quantity conservation.
- No duplicate request coverage.
- No duplicate receipt or completed-production supply.
- Partial receipt and remaining outstanding quantity.
- Supported material and manufacture lineage.
- Correct BOM-level consumption.
- Role separation.
- Terminal revision transition.
- Conservative rejection of unsupported nonterminal revision transitions.

Record the Forecast, Run, Release Revision, Claim, MR, PO, PR, WO, Stock Entry and relevant SLE identities.

Read-only replanning while prior obligations remain open is allowed under the approved design. Do not silently introduce operational carry-forward or durable stock allocation.

## 9. Workflow acceleration rules

- Resolve minor technical details autonomously within the approved design.
- Use existing tasks and artifacts rather than creating redundant planning documents.
- Parallelize only disjoint work with controlled integration.
- Fix implementation defects and rerun relevant tests without requiring repeated owner approval.
- Stop only for genuine safety blockers, material scope changes or architectural decisions that exceed this authorization.
- If one workstream is blocked, continue independent authorized tasks.
- Mark implementation tasks complete only when their required work and evidence are actually complete.
- Leave reviewer-owned checklist decisions to the human reviewer.

## 10. Convergence and final deliverables

After implementation, run applicable `$speckit-converge` verification.

If acceptance is incomplete, report the actual partial state and retain incomplete tasks. Do not force a converged or complete status.

Return one consolidated implementation report with:

1. Implemented functionality and changed files.
2. Feature 003 task completion count out of 37.
3. Acceptance matrix AC01–AC15 with actual results.
4. Test commands and pass/fail/error/skip counts.
5. Source-fencing feasibility and measured contention.
6. Migration and isolated-site evidence.
7. Native document-chain and replanning evidence.
8. Permission and rollback results.
9. Research/certified-data preservation results.
10. Remaining limitations and blockers.
11. Exact instructions for reproducing the isolated demonstration.
12. Recommended next action.

Package relevant logs and evidence together.

Avoid another long generic architecture report.

## 11. Final safety boundary

Application implementation and the verified isolated test actions defined above are authorized.

The following remain unauthorized:

- Migration, fixtures or posting on the existing main/demo site.
- Production deployment or operational profile enablement.
- Changes to certified historical demand or frozen research.
- Native core modification.
- Unapproved business-process redesign.
- Commit, push or merge.

Preserve the isolated evidence environment for reviewer inspection.

The objective is verified implementation, not additional documentation cycles.