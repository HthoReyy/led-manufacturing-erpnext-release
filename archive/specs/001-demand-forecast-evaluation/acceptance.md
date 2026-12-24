# Feature 01 final acceptance package — T040

**2026-12-05 UTC. Accepted by the project owner.** The active feature is `001-demand-forecast-evaluation`. The owner accepted T038 deployment and T039 official import on `lmd.localhost` for **LED Manufacturing Demo**. T033, T036 and T037 passed within their authorized isolated upgrade and pilot scopes. T040 records the owner's final acceptance, bringing Spec Kit to **40/40**. Reviewer-owned checklists retain their existing marks.

## Acceptance trace

The [specification](spec.md) defines the IDs below. The [task trace](tasks.md#requirement-to-task-to-test-traceability) links them to the implementation tasks. The evidence columns describe the applicable scope of coverage, including owner-reported Manual UAT.

| Business requirement | FR | BR | AS | SC | Closing evidence |
|---|---|---|---|---|---|
| Verified history, stable observations, origin isolation and certified zero handling | FR-001–002, FR-034–035 | BR-001 | AS-001, AS-025–028 | SC-001, SC-009 | Deterministic manifest and pure history checks, native extraction and Case 31 persisted drift denial, pilot zero certificates, T039 full-prefix exact comparison and metadata-only future denial. |
| Comparable and retained evaluation with correct metrics, exclusions and processing outcomes | FR-003–011, FR-030 | BR-002–005 | AS-002–009, AS-041–042 | SC-002–003, SC-013–014 | Pure metric and period checks, bounded five-method workload and 28/31/90-day coverage, Case 32 native insert rollback and persisted retry, retained charts/details, accepted Evaluation UAT. |
| Independent generation, date rules, coverage, units and reviewable Draft Save | FR-012–017, FR-031 | BR-006, BR-008, BR-014 | AS-010–014, AS-029, AS-043–044 | SC-004–005 | Pure boundary and coverage checks, accepted Preview and Draft UAT, native Cases 05, 24, 26, 30–31 for integrity and stale Save, T039 read-only projection. Save extra-field response exception applies. |
| Effective method/extension/fallback and optional compatible historical evaluation | FR-018–020 | BR-007, BR-009 | AS-015–018 | SC-008 | Numerical/provenance coverage, exact 28/31/90 reference checks, native fallback acknowledgment and optional-reference checks, accepted UI and security UAT. |
| Review, roles, approval, effective access, validation, and duplicate safety | FR-021–025, FR-029, FR-041 | BR-010, BR-013 | AS-019–020, AS-023, AS-045–047 | SC-006, SC-015 | Manual version and role UAT, native approval contract Case 27 and focused Cases 30–34/36, reusable evaluations and concurrent/lost-response Save evidence. [Role guidance](../../docs/ROLE_PERMISSIONS.md) and the [approved process diagram](../../INTEGRATED/01_INTEGRATED_OVERVIEW.bpmn) reflect manager approval. The Save response exception remains explicit below. |
| Approved MM/MTS handoff, legacy compatibility, non-posting and frozen research | FR-026–028 | BR-011–012 | AS-021–022, AS-024, AS-030 | SC-007 | T015 and T033 upgrade and legacy seals, Case 34 and affected read-only planning guards, Manual MM/MTS UAT, T038/T039 business and stock comparisons, 65 frozen research checks. Native integration ends at Material Request Draft. |
| Pinned synthetic dataset, native historical lifecycle, cutoff and import retry | FR-032–033, FR-036–037 | BR-015–017 | AS-031–034, AS-039 | SC-010 | Pure deterministic dataset and Merkle checks, Cases 01/17/33/35/36, isolated exact replay and interruption, T039 54 reconciled batches and exact final replay. Requested later cutoff was denied without receiving future quantities. |
| Commitment exclusion and verified isolated pilot safety | FR-038–039 | BR-018–019 | AS-035–038 | SC-011–012 | T036 verified baseline and T037 native fault/effect comparisons, ordinary Closed order contrast, MM/MTS and Production Plan results, exact UAT recovery. T039 confirmed zero historical commitments and no native downstream posting. |
| Synthetic Sales Order report interpretation | FR-040 | BR-020 | AS-040 | — | T039 uses the dedicated synthetic Customer and two verified identity fields, which distinguish the orders in native data. Order value represents synthetic ordered demand. This is an identity and disclosure check, with native reports unchanged. |

## Executed evidence and disposition

| Stage | Accepted evidence and outcome |
|---|---|
| Scope and source | Owner approved the business specification on 2026-11-30, and the design and source work on 2026-12-01. The candidate manifest SHA-256 is `55b21e15ecfecd11cba13b6a7f786322dd670ab4ba44790129fed511cb1196c8`. T039 verified 215 candidate entries and 65 frozen research checks. [Plan](plan.md) · [T039 runtime and integrity evidence](/workspace/development/feature01-test-bench/evidence/t039-import-20261202/runtime-resumed.json) |
| Manual UAT | Owner reported 12/12 Forecast Version UI, 20/20 functional integration, and 7/7 security and legacy checks passing, with Forecast Evaluation and Generate Forecast accepted. The checks overlap and the report is owner evidence. [Manual UAT](post-uat-review.md#owner-reported-manual-uat-received-2026-12-02) |
| Automated/native integration and T033 | Retained 70 site-free and 36 compatibility passes, with zero failures/errors/skips in those recorded runs, plus 29 distinct prior native cases. The closure added seven focused native passes, 15 affected site-free passes and three read-only MM assertions. The earlier Case 27 contract failure passed after its targeted fix. The first Case 31 fixture attempt failed and the corrected continuation passed. Earlier fail-fast, fixture, skip and checkpoint outcomes retain their original labels. The two upgrade paths passed under the owner-approved existing-app scope. [Recorded commands and dispositions](quickstart.md#native-fixture-stabilization--2026-12-02-latest-disposition) · [T033 matrix and logs](post-uat-review.md#mandatory-coverage-reconciliation) |
| Native baseline | Historical native posting evidence and the isolated R04 checks cover ordinary-order outstanding demand, partial and delivered forecast consumption, stock/ledger traces, draft claim allocation, release, and unchanged planning rules. The custom integration boundary remains MR Draft. [Native baseline](../../custom_apps/led_planning/docs/P0-06-native-baseline.md) · [Executed guarded commands](quickstart.md#t033-backend-closure-and-manual-uat-handoff--2026-12-01) |
| T036/T037 isolated pilot | Verified backup and recovery before six certified dates. Five zeros, one two-line native Closed order, four rollback positions, dropped response and two exact replays, future denial, stock/effects comparison and planning handoff passed. The successful run recorded 11 check groups and 17 guarded requests. UAT recovery matched 769 table fingerprints before `pong`. [Pilot evidence](post-uat-review.md#t036t037-bounded-pilot--2026-12-02) |
| T038 main-site upgrade | Native migration, application assets and runtime, schema and navigation, Desk-disabled import role, existing assignments, and five read-only functional paths passed. Verified isolated rollback matched 771 SQL objects. Existing business data, stock, reservations and five legacy Approved Versions were preserved. [Deployment commands and checks](post-uat-review.md#backup-deployment-and-verification) |
| T039 official historical import | `SYN-SO-20270101-v1` is certified 2024-01-01 through 2026-12-01. All 1,066 Closed, reservation-disabled SOs, 2,521 lines, 3,198 item-day observations and 28,771 Nos matched the approved prefix across 54 batches. Native ledger and downstream checks matched the baseline, with three zero-balance Bins initialized. Exact replay reused the last order. Future payloads stayed offline. Import credentials were revoked and the temporary user disabled. Pre-import rollback rehearsal matched 774 SQL objects. [Official import evidence](post-uat-review.md#t039-official-historical-import) · [Final reconciliation](/workspace/development/led-golden-backups/feature01-20261202-181418/evidence/final-reconciliation.json) |
| Post-T039 Golden Backup | All 24 original checksums and archive readability verified, with exact private owner policy, cutover and configuration. The separately checksummed runtime supplement completes the Cloud recovery inputs. The full post-T039 restore is unexecuted. No tests, migrations, restores or site writes were performed for this closure package. [Recovery guide](recovery.md) |

## Limitations carried into acceptance

- **Save classification B, owner accepted.** For an otherwise authorized signed Save, Frappe can discard extraneous request arguments and return HTTP 200. Explicit rejection remains deferred. Server-generated rows and protected fields, signed preview integrity, access checks, and retry and duplicate controls remain in force.
- **Fresh-install verification, owner deferred.** This release establishes an existing-app upgrade path. Native fresh install and its `after_sync` sequence are unverified.
- **Historical importer performance.** T039 import and reconciliation took 4,361.903 seconds across 1,066 dates and 54 batches, with zero transport retries. The importer revalidates the certified prefix per date. This measured result applies to the authorized run.
- **Post-T039 Golden Backup restore.** A full restore of the final Golden snapshot is unexecuted. T038 and pre-T039 rollback proofs retain their original scope.
- **Synthetic data.** The independent seed-20270101 dataset represents synthetic ordered demand. It provides no evidence of real customer demand, fulfillment, revenue, or realized forecasting accuracy. Post-cutoff payloads remain offline.
- **Native integration boundary.** The approved integrated planning process ends at native Material Request Draft. ERPNext retains control of submit, purchase, manufacturing and stock execution.

## Final owner decision and convergence

The active feature pointer, specification, approved plan, task list and quickstart identify the deployed upgrade scope and certified cutoff. The two accepted exceptions apply to this release and remain outside the passing test counts.

**Explicit owner acceptance received 2026-12-05 UTC**

> I accept Feature 01 (`001-demand-forecast-evaluation`) and its T040 evidence for the existing-app upgrade on `lmd.localhost` and the certified `SYN-SO-20270101-v1` prefix through 2026-12-01, with the documented limitations.
>
> I authorize recording this acceptance, marking T040 complete, and running $speckit-converge for `specs/001-demand-forecast-evaluation`.

**Convergence result, 2026-12-05 UTC**

**Converged.** The local `$speckit-converge` workflow (Spec Kit 1.4.5) resolved `specs/001-demand-forecast-evaluation` using the active feature pointer. It reviewed the approved intents against the current source and retained execution evidence. The review covered 41 FR, 20 BR, 47 AS, 15 SC, all 40 tasks, TD01–TD05 and K01, and all five constitution principles. There were zero actionable missing, partial, contradictory, or unrequested items. The accepted limitations above retain their existing dispositions.

The convergence pass appended zero tasks. The SHA-256 of `tasks.md` after marking T040 complete remained `7d8e525158657a685df34ab4b2f04d4cd6127f1b18d749482f138a4debea9bfd` through convergence. Both reviewer checklists also matched their pre-convergence hashes. No extension hooks were registered. Read-only integrity checks matched all 215 candidate files in the repository and deployed source and all 65 frozen baseline/manifest comparisons. Feature tests and recovery rehearsals retain their earlier execution records.

## Release and Git inventory for commit approval

Feature 01 adds cutoff-controlled native Sales Order history, historical comparison of the five forecasting methods, a signed forecast preview and Draft Save, manager approval, and the existing Approved Version handoff to MM/MTS. The accepted upgrade is deployed on `lmd.localhost`. The certified prefix through 2026-12-01 contains 1,066 Closed Sales Orders, 2,521 lines and 3,198 item-day observations totaling 28,771 Nos across 54 reconciled batches.

Branch `001-demand-forecast-evaluation` remains at `d1cd2dc953451f12b64783ba7fe051dd1c3671c6`. The working tree has **20 modified and 48 untracked files**, with zero staged changes.

| Group | Modified | New |
|---|---:|---:|
| `led_planning` adapters, engine, services, Desk, schema, migration and tooling | 12 | 28 |
| Planning regression and Feature 01 tests | 1 | 4 |
| Integrated BPMN diagrams | 2 | 0 |
| Business documentation and UI/UX guidance | 3 | 1 |
| Agent guidance and Spec Kit checklist template | 2 | 0 |
| Feature 01 Spec Kit artifacts, including acceptance and recovery | 0 | 15 |

The inventory is for a separate commit approval. The Golden Backup, site-private policy and configuration, offline manifest payloads, and Test Bench execution logs reside outside the Git working tree.

## Preliminary UI/UX workstream inventory

**Source inventory.** LED Planning Workspace and Sidebar surface Forecast Evaluation, Generate Forecast, the LED Forecast Version list/form, Demand & Material Planning (MM), MTS Inventory Planning, and Production Control. LED MRP Run and LED Replenishment Claim provide planning records and lineage. Evaluation and Version show comparison and detail views, MM/MTS show planning and replenishment results, and Production Control shows work-order progress, material state and capacity by day. Native ERPNext provides the Sales Order, Production Plan, Material Request, purchasing, Work Order, Job Card and stock transaction views. The LED app ships no separate dashboard or number-card fixture. [Functional baseline](../../docs/project-context/FUNCTIONAL_BASELINE.md) · [Workspace source](../../custom_apps/led_planning/led_planning/led_planning/workspace/led_planning/led_planning.json)

| Priority | Opportunity |
|---|---|
| 1 | Put the decision first on each screen. Surface method tradeoffs, fallback and exclusions in Evaluation, approval readiness in Forecast Version, and shortage and coverage exceptions in MM/MTS. Keep detailed evidence expandable. |
| 2 | Build role-specific operational queues for forecast approvals, shortages, uncovered demand, active claims and MR Draft follow-up. Each row should open the record and identify the next authorized action. |
| 3 | Link Evaluate → Generate → Review → Plan, retaining compatible Company, items and dates. Keep evaluation optional and manager approval explicit. |
| 4 | Standardize Company/Item selection, date terminology, stock UOMs, statuses and validation across Forecast Evaluation, Generate Forecast, Forecast Version, MM and MTS. Use native controls, persistent field labels and paged detail. |
| 5 | Group Workspace and Sidebar entries by role and daily workflow. Validate that common actions are reachable within three clicks while preserving permission checks and required confirmations. |

The priorities follow the [project UI/UX Definition of Done](../../docs/project-context/UI_UX_REVIEW.md). They are preliminary source-based observations. No new feature or UI changes were made.
