# Implementation Plan: Planning Integrity & Execution Readiness

**Feature**: 003-planning-integrity-execution-readiness | **Git branch**: 003-planning-integrity-execution-readiness-impl | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)
**Business scope approval**: [Owner authorization](owner-authorization.md), 2026-12-15.
**Design approval**: Owner-approved 2026-12-15; implementation and verified isolated actions authorized by implementation-authorization.md (attachment d7e92e95-1782-4966-a988-1c81ec63a21f). Main-site writes/deployment/profile enablement/Git publication remain unauthorized.

## Summary

Correct canonical stock-unit proof and close every creating route behind a guarded Company operational authority and a bounded source-consistency proof. Keep existing engines, dedicated MM/MTS and native lineage. Block unsupported generic modes and coarse scenarios; preserve historic data and current eligible Production Control comparison. One new control DocType records authority/evidence, not allocation. No native posting or new scheduling engine.

## Technical Context

**Language/Version**: existing Python >=3.14, Frappe 16.56.0, ERPNext 16.54.0, led_planning 0.1.0 at baseline 719c1231; MariaDB/InnoDB exact runtime version and gap-lock settings are an enablement profile requirement, not assumed from package version.
**Dependencies**: existing adapters material_planning/mts/erpnext and BOM/Forecast readers; material_generation/material_procurement/mts_delta/replenishment/allocation services; native MR quantity validation and ledger lineage. No new third-party package.
**Storage**: one proposed LED Operational Release DocType (data-model.md); additional binding keys in existing guarded review_json; no native DocType change or global stock allocation table.
**Testing**: site-free unit/Node regressions, isolated API/precision/rollback/persona tests, independent-session gap/race tests and native same-dataset handoff/replan. Executed results and remaining critical cases are recorded in implementation-report.md; acceptance is partial.
**Platform**: existing Bench/site mapping. Profile defaults disabled; exact site enablement and any migration/fixture/posting are separate owner authorizations.
**Constraints**: native authority; existing full-scope source authorization and User Permission guards; canonical unit/native precision; no immutable record/research rewrite; no stock reservation claim.
**Reuse**: native TransactionBase.conversion_factor and MR validation; existing reviewed draft/Claim and purchase/completed-manufacture lineage; full-domain MM/MTS calculations unchanged. See research.md TD01–06.
**Transactions and recovery**: one outer writer, ordered named locks plus complete source range fences, one fresh read-only proof connection and writer-local staged batch. No new business row on failed proof. See source-consistency.md.
**RBAC**: same existing reviewer activation/review and Planner issuance roles; guarded read-only new control metadata; no new native posting/Claim-write/ledger permission or role grants. Private read-validation context cannot authorize public run creation or bypass source access.
**Research impact**: no algorithms/frozen sources/manifests/certification changes; preserve all historic records. Historic scope/performance/test evidence keeps its original identity.
**Scale/Scope**: one active Company domain; MM/MTS forecast roots <=3; max 100 scoped warehouses (existing bound), max 50 indexes/batch; fence admission 20k rows/table/100k total, 15s aggregate lock acquisition, max 2000 issued obligations/revision. Exceeding bounds blocks; no performance SLA.
**Value and feasibility**: measurable stock/issue/rollback/scenario targets in F003-SC-001–005; default-disabled enablement makes native proof a release gate instead of a claimed result.

## Constitution Check

| Principle | Pre-design / post-design evidence | Disposition |
|---|---|---|
| I Business value and scope | Explicit owner scope/12 decisions; bounded integrity correction, no unrelated feature | Aligned; design approval remains pending |
| II Native authority | MR Draft via native insert/validation only; no core or posting internals changed | Aligned |
| III Planning safety | Full-domain proof, source fencing, native precision, stable identity, terminal transition guard, rollback | Design aligned; actual race/closure proof required before enablement |
| IV Human approval | Separate reviewer/issuer; no new native rights; only documentation authorized now | Aligned; reviewer checklists stay unchecked |
| V Evidence | Traceability/AC01–15 and isolated proof; frozen/certified evidence preserved | Aligned; future test execution explicitly pending |

**Business approval evidence**: owner-authorization.md (original authorization copied verbatim). **Design approval evidence**: pending; Analyze is not approval.

## Architecture and affected paths

All implementation paths below are proposed, not files changed in this session. APP means custom_apps/led_planning/led_planning.

- New `APP/services/release_control.py`: Company authority activation, private nonnestable proof scope, complete-domain decision/coverage normalization, review binding, staged manifest and atomic issue coordination. One responsibility: release business authority.
- New `APP/services/release_sources.py`: pinned dependency manifest and bounded writer-side PRIMARY range fencing/fresh-reader lifetime. One responsibility: consistent source admission; no calculation engine.
- New `APP/services/stock_quantity.py`: canonical Item/native precision verification used by both storage/delta paths and existing-link checks. One responsibility: stock-unit proof; reuse native validation.
- New `APP/led_planning/doctype/led_operational_release/` JSON/controller and scoped read access functions in release_control; no new Page/Workspace.
- Existing MRP Run controller/JS: expose activation/status, bind reviews and route all creating/reuse entrypoints through control. Generic modes rejected for new issue; existing records still read.
- Existing replenishment/material_generation/material_procurement/mts_delta/mts_access/mrp_access: use ordered writer locks, outer proof reader and shared canonical verifier. Remove nested-reader/self-block and run-first lock inversion. Preserve old calculations and source access guards.
- Existing `APP/api.py`, Scenario controller/JS and MRP Run scenario action: backend containment plus historical warning; no engine/scenario/frozen rewrite or new schedule persistence.
- Existing `APP/hooks.py`, `tools/rbac.py`, `patches.txt` only where necessary for new control schema/read guards and staged future migration. No migration executes now; no permission widening to old types.

## Design phases and invariants

1. Quantity proof and non-creating containment tests can be prepared first, but no creating path is enabled until source/authority guard passes.
2. Add service-only control schema and guards, pinned source profile disabled. No existing run/review becomes active automatically.
3. Integrate all paths under Company gate -> writer named locks -> canonical full source fences -> one fresh reader. Whole active run is validated before selected-row creation; own staged output is accounted once. All callbacks release the original writer after outer commit/rollback.
4. Activation selects a fresh supported current-day run. New epoch invalidates old operational review eligibility; manager reviews active revision/material terms. Successors require proved terminal prior obligations, otherwise remain blocked. Existing source run/Claim IDs stay unchanged.
5. Review/issuance compares normalized current material decision with active digest; only exact expected own canonical Draft evolution is separate coverage. Any external change or unproved identity needs replan/review. Existing output quantities/BOM/etc are not silently adjusted.
6. Native MR insertion, exact stock verification, Claim/allocations, review history and issued manifest are one transaction. A failed later row rolls back earlier rows and metadata. Exact readable retries do not write a replacement/history event.
7. Coarse Scenario calculation returns unsupported before simulation/save; preserve stored evidence and current comparator.

## Supported / blocked modes

Creating eligible only for dedicated MM purpose-marked forecast material plans and currently supported MTS snapshots, current-day/Approved Forecast and all original guards intact, exact deployment profile and proved source closure. Restricted MTS delta must also pass its narrow supported conditions. Snapshot, Linked Plan, standalone generic ERPNext explicit demand, unsupported lifecycle/UOM/partial overlap, unresolved revision transitions, dynamic unreviewed hooks/customizations/configuration/schema and unproved database mode remain non-issuable. Read-only what-if and exact canonical prior-link inspection remain permission-scoped.

## Migration, compatibility and release

Proposed custom schema sync adds only the new regular DocType; reviewer bindings live in existing JSON. Migration must never create active rows or backfill false approvals. New control read grants are additive and guarded, without changes to old native permissions. Future isolated upgrade verifies old native/Forecast/MRP/Scenario/certified/research/role bytes and recovery. Enablement requires actual isolated range/insert/native-race proof bound to site/version/schema; default disabled until separately authorized deployment. Full source fence is intentionally broader than Company and may block unrelated native transactions; no production performance claim. If proof fails, keep mode unavailable, do not substitute an unsafe mutex-only implementation.

## Verification and Evidence Plan

Canonical [acceptance.md](acceptance.md), [traceability.md](traceability.md) and [quickstart.md](quickstart.md) map each FR/BR/SC/AC to tasks and test evidence. Implementation task completion is evidence-based in tasks.md; reviewer-owned checklists remain unchecked. Source/profile/race tests are blocking for enablement; native E2E requires separately authorized isolated identity. Application tests are not executed merely to validate documentation.

## Complexity Tracking

| Addition/tradeoff | Reason | Simpler option rejected |
|---|---|---|
| One authority DocType | Durable active revision and cross-request issued evidence; not stock allocation | Client flag / Claim key cannot select one operational plan |
| Full PRIMARY-range fence | Native direct writes and absent rows bypass hooks/existing-row locks | Company mutex/doc_events-only proof unsafe |
| Separate proof reader + staged manifest | Old RR snapshot and uncommitted batch invisibility | Per-row detached rereads miss current request's own output |
| Strict modes/terminal successor only | Smallest defensible initial scope | Pretend arbitrary partial overlap is globally allocated |

## Recommended implementation sequence

After explicit design/implementation approval: foundational disabled control and proof tests -> US1 quantity and guarded entrypoints -> US2 whole-domain activation/review/issue and real race proof -> US3 scenario containment in parallel where files do not overlap -> US4 isolated upgrade/native execution/replan -> preservation/reviewer acceptance and separately authorized deployment/enablement. The follow-on owner authorization permits implementation and verified isolated-site writes. Main-site writes, deployment/profile enablement and Git publication remain unauthorized.
