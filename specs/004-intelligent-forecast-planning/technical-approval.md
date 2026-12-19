# Feature 004 — Technical Design Approval and Complete Implementation

## 1. Owner technical approval

I approve the Feature 004 — Intelligent Forecast Planning technical design described in technical-review.md and its referenced planning artifacts.

Record the actual approval and authorization reference.

The approved design includes:

- Existing forecasting engines and mathematical methodology.
- A pure, deterministic, versioned recommendation policy.
- Common-period retained evidence.
- Per-Item recommendations.
- One forecasting method per Forecast Version.
- Explicit recommended or manual selection.
- Flexible future-only operational forecast date ranges.
- Exact-profile historical evaluation.
- Schema-free encrypted recommendation and selection lineage.
- Existing Forecast Version approval and downstream planning contracts.
- No new DocType, dashboard or unnecessary service abstraction.

Proceed to complete implementation, verification and convergence.

Do not repeat the AS-IS audit, specification or technical planning workflows.

## 2. Development context

Worktree:

`/workspace/development/lmd-bench/feature004-specification`

Branch:

`004-intelligent-forecast-planning`

Feature directory:

`specs/004-intelligent-forecast-planning`

Accepted parent checkpoint:

`565f412e149606a9dfe158fcd3cf59d3421b4e68`

Spec Kit 1.4.5 and Constitution 2.0.0.

Read the approved spec, plan, tasks, data model, API contracts, traceability, quickstart and technical review.

Reverify the actual Git state and active feature context.

Preserve the accepted Feature 003 checkpoint, original main checkout and existing reviewer environments.

## 3. Implementation

Execute the installed `$speckit-implement` workflow.

Complete all 33 implementation tasks according to their dependencies and approved acceptance criteria.

Reuse existing source modules and tests wherever appropriate.

Parallelize genuinely independent implementation and verification work.

Resolve ordinary defects and implementation-level inconsistencies autonomously within the approved scope.

Do not expand the feature into procurement intelligence, advanced forecasting research, AI agents or planning performance redesign.

## 4. Recommendation functionality

Implement the approved deterministic recommendation policy.

Ensure:

- Identical complete common historical targets and origins.
- Valid finite and nonnegative predictions.
- Failed or non-converged methods are excluded under the approved cohort rules.
- At least two eligible methods and two complete common periods.
- WAPE ranking on positive actual demand.
- MAE ranking when WAPE is undefined.
- RMSE, absolute Bias and stable identifier tie-breaking.
- Deterministic eight-decimal ranking precision.
- Explicit disclosure of ties, exclusions and insufficient evidence.
- No hardcoded preference for PPC-WLS.
- No pooled cross-Item winner.

Recommendations must remain advisory.

The Planner must retain the ability to choose another supported method, including an unassessed method.

## 5. Date range and exact lead profile

Implement the approved From Date and To Date behavior.

Preserve:

- Future-only operational generation.
- Inclusive requested duration.
- Maximum 366-day full coverage from certified origin.
- Complete bridge-day coverage.
- Existing 28-day reconciliation block alignment.
- Existing mathematical precision and solver behavior.
- Valid month-client compatibility.
- Exact historical lead-profile evaluation.
- Explicit rejection of incompatible supporting evidence.
- Manual generation without a compatible Evaluation.

Verify the distinction between requested forecast totals and full stored coverage.

Do not change dataset certification, origin semantics or existing MM/MTS consumer horizon restrictions.

## 6. Encrypted decision lineage and compatibility

Implement the approved schema-free lineage design using existing signed and encrypted evidence structures.

Pay particular attention to:

- Actual field capacity after encoding and encryption.
- Deterministic semantic selection and evidence digests.
- Authenticated and versioned envelope decoding.
- Signed preview binding.
- Equal padding across supported new selection modes.
- Legacy Forecast Version and evaluation-reference decoding.
- Confidentiality when Evaluation Read permission is absent.
- Tampering rejection.
- Permission revocation.
- Preview expiry.
- Business-date rollover before first Save.
- Authorized exact retries after a previously successful Save.

A legacy token must not bypass the newly approved operational date rules for a first-time creation.

Do not reinterpret or rewrite historical approved records.

Preserve existing signature, provenance, approval and quantity contracts.

Document the server downgrade limitation and a safe forward-fix or recovery procedure.

Do not claim general backward compatibility if an older server cannot decode newly persisted envelopes.

If the approved schema-free design cannot safely support actual payload size, confidentiality or legacy compatibility, report the concrete blocker and recommended resolution before making a material architecture change.

## 7. User experience

Implement the approved changes to the existing Forecast Evaluation, Generate Forecast and Forecast Version views.

Keep the UI business-oriented and consistent with the current application.

The user should be able to understand:

- Which model is recommended.
- Why it is recommended.
- Which historical evidence supports it.
- Whether the recommendation is compatible with the requested generation scope.
- How to select another method.
- How to select From Date and To Date.
- Requested duration versus full forecast coverage.
- The selected method and approval status of a saved Version.

Do not expose unnecessary technical metadata in normal business displays.

When evidence is incompatible, offer a compatible evaluation or manual selection without blocking generation solely because recommendation evidence is unavailable.

Prevent stale asynchronous responses from restoring invalid preview, recommendation or save actions.

Use existing pages and components rather than introducing new navigation.

## 8. Downstream integration

Verify compatibility with:

- Demand Forecast Explorer.
- Forecast Material Planning.
- MTS Inventory Planning.
- LED MRP Run.
- Forecast approval.
- Existing operational release boundaries.

Equivalent forecast quantities and daily rows must produce equivalent downstream planning inputs within existing numerical tolerances.

Do not weaken Feature 003 safeguards.

Feature 004 must not create native Material Requests, post inventory transactions or enable operational release.

## 9. Authorized isolated integration testing

I authorize Feature 004 application integration testing on one separately verified disposable site only:

Site: `led-f004-test.localhost`

Database: `led_f004_test_20261217`

Use separate database credentials and isolated Redis namespaces.

Before any write, verify that both identities are unused, the main and reviewer environments are untouched, and a verified baseline backup is available.

Do not overwrite an existing site or database if either identity already exists.

The permitted scope includes:

- Provisioning the authorized disposable site.
- Installing or migrating the reviewed custom application on that site if necessary.
- Creating test personas with approved existing role definitions.
- Creating new Forecast Evaluations and Forecast Versions.
- Existing forecast approval operations.
- Read-only downstream MM/MTS calculations and isolated saved MRP test records.
- Required permission, retry, browser and integration fixtures.

Keep scheduler, outgoing email, external integrations and operational release creation disabled.

No native purchase, manufacturing, stock or accounting posting is authorized by this instruction.

Preserve certified historical evidence and existing copied Forecast records. Do not reseal copied historical Versions to make tests pass.

If safe isolation or source compatibility cannot be established, stop the affected site-backed verification and report the blocker. Continue independent site-free work where possible.

## 10. Verification

Execute the approved verification plan and all 20 acceptance cases.

Cover:

- Numerical recommendation behavior.
- Historical period comparability.
- Deterministic ties.
- All-zero demand.
- Invalid and failed methods.
- Single and multiple Items.
- Divergent recommendations.
- Exact-profile compatibility.
- Manual selection.
- Arbitrary date ranges.
- Leap dates and year boundaries.
- 366-day boundaries.
- Existing month requests.
- Bridge-row completeness.
- Legacy and new evidence formats.
- Confidentiality and permission negatives.
- Tampering, expiry and retry.
- Business-date rollover.
- Historical Version preservation.
- UI state and browser workflows.
- Downstream MM/MTS/MRP compatibility.

Run the relevant full application regression suite against final source.

Preserve frozen EXP-01/02/03 artifacts and follow existing exclusions for frozen experiment execution.

Report actual commands, passing tests, failures, errors, skips and environmental limitations.

Do not fabricate successful evidence.

## 11. Workload measurement

Execute the approved bounded long-horizon measurement matrix.

Measure:

- Forecast Generation and Evaluation duration.
- CPU and memory where supported.
- Generated daily-row counts.
- Historical period counts.
- Method failures and non-convergence.
- Behavior at maximum supported coverage.

Distinguish requested duration from full generated coverage.

Use the planned repeated measurements and disclose environmental and sample-size limitations.

Do not reopen Feature 003 performance optimization or invent production latency guarantees.

If a specific supported configuration cannot execute successfully, report it and evaluate the impact on the approved functional acceptance rather than silently reducing scope.

## 12. Convergence

After completing implementation and verification, execute the installed `$speckit-converge` workflow.

Assess all approved:

- 16 functional requirements.
- Six business rules.
- Six success criteria.
- 20 acceptance cases.
- Implementation tasks.
- Data and API contracts.
- Constitution principles.

Resolve actionable implementation findings within the approved scope.

Do not force convergence by weakening requirements, changing expected results or marking unverified tasks complete.

Leave all reviewer-owned checklist items for human review.

## 13. Final deliverables

Return a consolidated Feature 004 completion report and supporting evidence containing:

1. Implementation summary.
2. Actual affected-file inventory.
3. Updated architecture and important function call chains.
4. Task completion status.
5. Acceptance-case results.
6. Regression, permission and browser verification.
7. Legacy/new evidence compatibility results.
8. Long-horizon workload measurements.
9. Downstream MM/MTS/MRP compatibility.
10. Screenshots of Forecast Evaluation and Generate Forecast.
11. A concise demonstration guide.
12. Spec Kit convergence results.
13. Remaining limitations and unresolved issues.

Include at least one reproducible demonstration of:

Forecast Evaluation → Model Recommendation → Explicit Selection → Flexible Date Range → Preview → Draft Forecast Version → Manager Approval → Downstream Planning.

Distinguish actual implementation and executed verification from proposed or unsupported behavior.

Keep the evidence package proportionate to this feature.

## 14. Safety boundaries

Application implementation and the explicitly authorized isolated integration testing are permitted.

The following remain unauthorized:

- Main/demo-site mutation or deployment.
- Operational release enablement.
- Existing reviewer-site mutation.
- Native ERPNext/Frappe core modifications.
- Native purchase, stock, manufacturing or accounting posting.
- Certified-history or frozen research modification.
- Feature 003 redesign or performance optimization.
- Starting another feature.
- Git commit, push or merge.

Preserve all completed Feature 003 evidence and its accepted checkpoint.

Do not mark reviewer-owned checklist items approved.

The objective is a complete, user-facing and comprehensively verified Feature 004 that directly addresses the advisor's Forecast Recommendation and Flexible Forecast Date Range requests.