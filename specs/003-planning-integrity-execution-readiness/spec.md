# Feature Specification: Planning Integrity & Execution Readiness

**Feature directory**: `specs/003-planning-integrity-execution-readiness`
**Git branch**: `main` (no branch hook configured; no commit authorized)
**Created**: 2026-12-15 UTC
**Status**: Business scope and technical design/implementation authorized by owner; isolated implementation acceptance is partial as of 2026-12-16. See implementation-authorization.md and implementation-report.md.
**Input**: [Owner authorization](owner-authorization.md), “Accelerated Development — Governance Approval & Feature 003”, attachment `e69bfcb7-eb10-4158-85ac-25afb0367e5d`, 2026-12-15.

## Scope and Evidence

**Business problem and decision**: A planner must be able to issue an authorized replenishment draft whose stock-unit quantity and current need can be proved, reuse an exact safe result, and recognize when current conditions require replan/review. Managers must not be shown unsupported scenario metrics as operational facts.
**Approved scope reference**: Owner authorization above adopts F003-FR-001–014, F003-BR-001–012 and the fifteen acceptance cases from the December 15 readiness report, with the twelve explicit decisions below.
**Reference context**: The original thesis remains a historical academic reference under Constitution 2.0.0. This feature corrects existing planning integrity; broader product expansion is not implied.
**Measurable value and feasible bounds**: No false stock-unit coverage, no unsupported stale issuance, no duplicated operational coverage in the supported release domain, and no unsupported scenario metrics promoted to current facts. One operational domain per Company; independent what-if runs stay available. Supported execution is bounded by demonstrable source consistency and lineage; ambiguous cases are blocked.
**AS-IS evidence**: Source commit `719c1231ea8ec2c9d47fb9650f1c37d0f5e300db`; readiness report and D1–D4 reproductions. `services/replenishment.py:_native_is_live` compares qty instead of proved stock_qty; generic MR issuance lacks uniform current-state validation; coarse scenario reuses emergency supply and counts changed capacity as lateness. Existing dedicated MM/MTS and capacity comparison safeguards are reused, not removed. Earlier 104 tests/four reproductions are historical baseline evidence, not new implementation results.
**In scope**: Canonical Stock UOM MR Draft creation and quantity proof; conservative existing-link validation; current-state and active operational scope enforcement; atomic idempotent release; safe retry/overlap/revision handling; scenario containment and legacy readability; real isolated native-chain/replan acceptance requirements.
**Out of scope**: Durable global physical stock allocation, new planning/forecast algorithms, PPC solver changes, supplier decision support, wider partial/return/amendment lifecycle support, new scenario/scheduling workbench, automatic WO actions or native posting, background/scheduled jobs, main-site provisioning/migration/seed/import, native core edits, certified history/research changes and Git publication.
**Status of claims**: Above defects and reuse candidates are verified baseline evidence. Requirements and acceptance below are approved desired behavior, not implemented behavior. The later implementation-authorization.md supersedes this design-era phase restriction for the explicitly verified isolated site; main-site writes remain unauthorized.

## Clarifications

### Session 2026-12-15

No questions asked: the owner explicitly resolved the twelve business decisions and approved F003-FR-001–014, BR001–012 and AC01–15. Coverage scan: functional scope, entities/identity/lifecycle, interactions, reliability/security, integration dependencies, failure/recovery, constraints, terminology and measurable completion are Clear. No performance SLA or broader lifecycle is inferred. Native locking feasibility, persistence schema and unsupported technical modes are Plan decisions, not new business questions.

- Canonical new MR Stock UOM/factor 1; unsupported alternate-UOM legacy records, ambiguous amendments and invalid links return Needs Review without rewrite.
- Current relevant inputs must be validated; material differences require replan/review. One active Company operational revision; unresolved obligations block unsafe transitions. Other runs are what-if.
- Exact retries retain permissions/ownership/quantity proof. Company and Claim locks are not physical reservation.
- Block new coarse scenario calculations; label and preserve legacy evidence. Keep current eligible capacity comparison and conservative lifecycle guards.
- Isolated same-dataset acceptance remains required; provisioning/migration/seed/posting need separate authorization. Design/implementation are not approved by this workflow.

## User Scenarios & Testing

### User Story 1 — Issue or reuse the correct stock-unit draft (Priority: P1)

**Actor/trigger**: Production Planner requests a native Purchase or Manufacture MR Draft after authorized recommendation review; an authorized reader retries or inspects an existing link.
**Inputs/outputs**: Approved obligation, native Item stock unit/precision, warehouse and current coverage yield an exact native Draft/Claim link, exact readable retry, or Needs Review.
**Independent test**: A five-stock-unit Claim cannot match five boxes containing fifty stock units; new drafts use Stock UOM/factor 1 despite a different purchase default. Alternate-UOM legacy records and ambiguous links remain unchanged and blocked where unsupported.
**Acceptance**: F003-AC-01–04 and F003-AC-11. Rejected requests neither expose hidden identities nor create partial replacements.

### User Story 2 — Release only a current operational plan (Priority: P1)

**Actor/trigger**: Manager authorizes one Company operational revision; Planner issues selected reviewed recommendations or requests a successor revision.
**Inputs/outputs**: Complete current planning domain and all outstanding obligations yield activated authority, an atomic safe release/reuse, or an actionable replan/review response. Other runs remain what-if.
**Independent test**: Concurrent attempts with equal/different identities and changed stock/demand/supply cannot reuse shared coverage or bypass authority. Native source changes between validation and issuance either serialize safely or cause rejection. A revision cannot discard unresolved issued obligations.
**Acceptance**: F003-AC-05–10. Lack of a proven supported source-consistency mode makes issuance unavailable, not best-effort.

### User Story 3 — Read honest production scenario results (Priority: P1)

**Actor/trigger**: A permitted Planner/Manager opens a historic scenario or attempts a new coarse calculation.
**Inputs/outputs**: Stored legacy evidence stays readable and unchanged with historical/unsupported labeling. New coarse calculations are blocked. Existing eligible Production Control capacity comparison remains available with its original limits.
**Independent test**: Two ten-unit needs and one ten-unit addition are never presented as proved zero shortage; doubled capacity is never presented as proof of lateness from the blocked model. Original stored data and access remain intact.
**Acceptance**: F003-AC-13–14. No larger persisted schedule is introduced.

### User Story 4 — Prove the native handoff and subsequent replan (Priority: P2)

**Actor/trigger**: Authorized test operator executes the approved acceptance scenario only in a separately confirmed isolated site/window.
**Inputs/outputs**: One dataset/version through reviewed MRP, Claim/MR, native buying/manufacturing and completion yields exact child lineage, conserved quantities and a subsequent plan without duplicate supply.
**Independent test**: Native accepted receipt and completed output enter stock once; existing native operational obligations retain ownership; unsupported lifecycle states are explicit Needs Review.
**Acceptance**: F003-AC-12 and F003-AC-15. Designing this evidence is authorized now; creating fixtures or posting is not.

### Edge Cases

- Unknown/nonpositive/nonfinite conversion, wrong stock unit, precision boundary, fractional units versus whole units, native default purchase unit, mismatched Claim or duplicate children.
- Missing/deleted/edited/submitted/cancelled/amended targets; cycles or competing successors; cross-Company/item/warehouse/source links and denied access.
- Same-key and different-key retries, larger quantity, changed demand/date/warehouse subset, simultaneous MM/MTS calls, response loss, deadlock and rollback.
- BOM/version, demand, Bin, reservation, supply, allocation or request coverage changes during the decision; newly appearing rows and concurrent native writes.
- A new revision with unresolved obligations; batch-row failure; unsupported modes; already issued evidence visible without permission to create.
- Blocked new coarse scenarios, unchanged legacy records and limited/undated capacity comparisons; unavailable is not zero.

## Requirements

### Functional Requirements and Business Rules

| Requirement ID | Proposed requirement and measurable outcome |
|---|---|
| F003-FR-001 | Planner/Manager can inspect what-if results with their original scope/date; every operational release requires an explicitly selected authorized active scope/revision. A what-if run cannot issue through any endpoint. |
| F003-FR-002 | Newly generated Purchase and Manufacture MR drafts represent exactly the reviewed stock-unit quantity, using stock UOM/factor 1; native defaults cannot inflate/deflate it. |
| F003-FR-003 | Before existing-link reuse, prove Company/action/item/warehouse/need date/demand ownership, native lifecycle and stock-unit quantity/conversion. Unsupported alternate-UOM legacy records, ambiguous amendments and invalid native links produce Needs Review with no document rewrite. |
| F003-FR-004 | Before each new issuance, validate applicable current demand, stock, reservations, firm supply, BOM/version, policies/UOM, allocations and request coverage. Stale/materially changed state requires replan and renewed review, not silent issuance. |
| F003-FR-005 | Only one approved operational run/revision is active per initial Company release domain; promotion/revision preserves all outstanding obligations or is rejected. Multiple what-if snapshots remain permitted. |
| F003-FR-006 | Repeated, concurrent, larger/different-key and lost-response attempts cannot produce coverage above the freshly authorized obligation within the supported release domain; exact authorized retries return the same proved result. |
| F003-FR-007 | Claim/coverage, native Draft, review history and release-revision association succeed atomically or leave no new partial result. Timeout/deadlock retries restart authorization and freshness validation. |
| F003-FR-008 | Role separation and Company/Warehouse/Item/source/target permissions are checked server-side on first call and retry. A readable existing draft can be reused only under the existing permitted reuse contract; lack of Create never permits a new MR. |
| F003-FR-009 | Supported native MR→PO→PR and Manufacture MR→WO→stock lineage informs later planning without counting requests as receipts, accepted receipts twice, or completed output as artificial supply. Unsupported execution remains Needs Review. |
| F003-FR-010 | Block all new calculations using the unsupported coarse Production Scenario model; normal business presentation labels preserved legacy metrics historical/unsupported and links to the currently eligible capacity comparison where applicable. |
| F003-FR-011 | Legacy scenario data remains unchanged and readable under existing permissions; old proxy metrics are clearly historical and never promoted to current validated KPIs. |
| F003-FR-012 | Every allow/reject/reuse outcome records or references the source run/revision, stable obligation identity, human review, native child link and reason, without exposing restricted source identities. Failed uncommitted attempts do not create business records solely to log failure. |
| F003-FR-013 | Existing MM/MTS numerical outputs remain equivalent for unchanged inputs; their supported safeguards and Forecast Approved-only rules remain. No automatic native posting is introduced. |
| F003-FR-014 | Acceptance evidence identifies source/site/dataset/roles, actual commands and counts, and demonstrates the supported same-dataset handoff/replan in an explicitly authorized isolated environment. No unexecuted check is marked passed. |

| Business rule ID | Proposed business rule |
|---|---|
| F003-BR-001 | Coverage quantities are finite positive stock-UOM amounts at the Item's supported precision. `stock_qty = qty × conversion_factor` must hold within defined native precision; factors must be finite/positive and item/UOM identities valid. No fixed global epsilon replaces a precision decision. |
| F003-BR-002 | New custom-generated drafts are canonical stock-UOM/factor 1. Existing alternate-UOM or amendment data is never normalized by rewriting native records; unsupported conversions/lifecycles fail closed. |
| F003-BR-003 | Approval belongs to a specific obligation/revision and material decision: Company, warehouse, item/action, quantity, need/release dates, demand/BOM and relevant source proof. Index alone is not an obligation identity. |
| F003-BR-004 | Planning Date reflects current site business date for current-stock release. Historical what-if dates remain inspectable. “same date” is necessary where applicable but insufficient to prove freshness. |
| F003-BR-005 | Draft MR is request coverage; submitted/verified outstanding PO is dated committed supply; accepted stock is in Bin; native-owned reserved/WIP stock is not free. One physical quantity cannot supply multiple open obligations. |
| F003-BR-006 | Company-wide initial release authority is server-owned. Changing run/date/forecast/demand IDs or choosing a different overlapping warehouse subset cannot evade the active-scope and unresolved-obligation checks. |
| F003-BR-007 | Lock/transaction boundaries cover all relevant participating custom issuance paths; native races require a proved consistent-input boundary; otherwise creating issuance stays blocked. Claim or named locks must not be described as physical reservation. |
| F003-BR-008 | Exact retries may return committed readable evidence; a stale or changed retry cannot silently create a replacement, grant permissions, alter prior approval or recover inside an invalid transaction. |
| F003-BR-009 | Cancellation/amendment/submission remain native actions under existing permissions. Cycles, competing successors, foreign Company/items, multi-line ownership ambiguity, missing links and unsupported states require review. |
| F003-BR-010 | Scenario unknown/unsupported measures are unavailable, not zero/on-time. Legacy data is preserved; hypothetical capacity/supply is not execution evidence or inventory. |
| F003-BR-011 | Any permitted dated comparison reports only its modeled operation and eligible workload; undated or blocked orders are disclosed rather than counted as proven on-time finished goods. |
| F003-BR-012 | General product expansion and Feature 003 scope approval do not authorize certified data/research changes, permission widening, migrations, posting tests, deployment or publication. |


### Source and document lineage

Source run/revision and stable obligation → identified human review → exact Claim and native MR child → verified native PO/PR or WO/stock children → current replan. A recommendation index alone is not identity. New drafts are not submitted transactions and do not physically reserve stock.

### Authorization and approval

Existing Planner issuance, Manager review and source/target Company/Item/Warehouse/document permissions remain. Selecting operational authority requires the same existing MRP reviewer role plus run write/scope access; no new role grant. Exact existing-draft reads do not grant Create. System Manager retains existing administration, without permission bypass for operational release. Business scope approval does not authorize implementation, migration, test-site writes or posting.

### Native ERPNext boundary

The custom creating handoff remains a native MR Draft plus Claim. Native ERPNext owns submission, procurement, receipts, WO/Job Card and stock/ledger posting. Read-only planning and hypothetical capacity comparison do not acquire operational allocation authority.

### Lifecycle and change history

What-if remains non-issuable. One active operational revision per Company is selected by an authorized reviewer. A successor requires explicit activation/review and verified conservation of prior issued obligations; unsupported transitions fail. A stale/rejected release produces no new business documents; approved evidence is not silently mutated. Existing issued documents and legacy research remain intact.

### Key Entities

- Existing LED MRP Run, review and recommendation evidence.
- Existing LED Replenishment Claim, LED MTS Allocation and native MR/PO/PR/WO/Stock Entry links.
- Operational release authority: one Company, one active run/revision and immutable transition evidence; authority metadata, not a stock allocation ledger.
- Existing LED Production Scenario as preserved historical evidence; eligible current Production Control comparison remains separate.

## Success Criteria

- **F003-SC-001**: Every accepted new draft equals its reviewed stock quantity; zero false coverage in all approved UOM/boundary/legacy cases.
- **F003-SC-002**: Every creating entry route rejects what-if, stale, unproved and unauthorized decisions; zero excess or duplicate coverage across the supported retry/concurrency matrix.
- **F003-SC-003**: Every failed release leaves zero new orphan Drafts/Claims/review associations; exact retries identify the same permitted existing result.
- **F003-SC-004**: Zero unsupported coarse calculations complete; historical records remain unchanged/readable and zero unsupported metrics appear as current operational facts. Existing eligible comparison results remain equivalent.
- **F003-SC-005**: Every in-scope acceptance case has requirement/task/test traceability; supported same-dataset native execution and replan have actual isolated evidence before operational readiness is claimed.

## Assumptions and Limitations

- The existing sole custom app, pinned native interfaces, MariaDB transaction model and role separation remain. Technical feasibility choices belong to Plan, with fail-closed modes where proof is infeasible.
- No new latency SLA; existing bounded batch/compare limits are retained. Source-consistency protection may reduce initial creating modes rather than weaken correctness.
- No operational authority is inferred for existing runs/Claims on upgrade. Activation reconciles live obligations or rejects; no automatic historical rewrite.
- Original F003 acceptance IDs and requirements remain canonical; see [acceptance matrix](acceptance.md).

## Business Approval

**Owner decision**: Approved business scope and twelve decisions, 2026-12-15, [owner authorization](owner-authorization.md). Automatically continue through Analyze; stop before implementation. No new material business choice is invented. Design approval remains pending until the consolidated design is reviewed.
