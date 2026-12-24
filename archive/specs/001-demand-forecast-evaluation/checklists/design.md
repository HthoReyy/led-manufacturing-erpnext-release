# Design Readiness Checklist: Demand Forecast Generation & Evaluation

**Purpose**: Reviewer-owned requirements and design-quality review before human Design Approval  
**Created**: 2026-11-30  
**Corrected**: 2026-12-01 (TD01–TD05); all reviewer-owned items remain unchecked  
**Feature**: [Approved business specification](../spec.md) and [proposed plan](../plan.md)  
**Review Ownership**: Only the assigned human reviewer marks an item `[x]`.  
**Marker Semantics**: `[x]` means the reviewer found the requirement-quality criterion satisfied; it does not mean implementation or runtime verification is complete, nor grant Design Approval.

## Functional completeness and consistency

- [ ] CHK001 Are the four approved capabilities and their handoffs bounded without adding another business capability? [Completeness, Spec §Scope and Evidence; Plan §Summary]
- [ ] CHK002 Are roles, lifecycle states and handoffs explicit, with optional Evaluation decision support separate from Version approval in diagrams and contracts? [Completeness, Plan §Architecture and data flow; Contract §Evaluation service]
- [ ] CHK003 Are unchanged D02–D05 rules consistent with revised D01 transaction sourcing and the narrow MM/MTS exception? [Consistency, Spec §Decision Traceability; Plan §Architecture and data flow]
- [ ] CHK004 Are out-of-scope native-report redesign, fulfillment, automatic model choice, and research-artifact changes excluded consistently across documents? [Consistency, Spec §Scope and Evidence; Plan §Explicit gates and limitations]

## Historical data identity and integrity

- [ ] CHK005 Are dataset version, seed, configuration, generator provenance, coverage, stable ID, and canonical hash rules specific enough to reproduce the expected item/day matrix? [Clarity, Spec §FR-002/FR-032; Data Model §Dataset identity]
- [ ] CHK006 Does trust require immutable owner-approved registry identity, protected evidence and actual whole-SO payload/state, independently of markers/Customer and generic write rights? [Security, Data Model §Backend enforcement and authority / trusted-order predicate]
- [ ] CHK007 Are zero-only dates, absent lines, incomplete imports, and unreadable sources distinguished without using the staged manifest as actual demand? [Coverage, Spec §FR-034/FR-035; Contract §Historical extraction and MM/MTS]
- [ ] CHK008 Are all identity fields frozen at registration, prior evidence undeletable/immutable, cutoff authorization distinct from coverage advancement, and legitimate prefix extension distinct from drift? [Consistency, Data Model §Dataset identity; Contract §Controlled maintenance]
- [ ] CHK009 Are staged future vectors/full manifest absent from site documents, Files, logs, queues and forecasting endpoints, with only approved identity/root/current-day proof sent? [Security, Contract §Controlled maintenance; Quickstart §Gate 1]

## Native ERPNext integration and import safety

- [ ] CHK010 Are Company, Customer, Item, UOM, warehouse, dates, currency, price list, rate, and native validation prerequisites named for historical Sales Orders? [Completeness, Plan §Architecture and data flow; Spec §FR-036]
- [ ] CHK011 Does installed-source evidence distinguish inspected no-commit paths from configurable hooks/queues/notifications/external indexes, with full-request rollback and four explicit fault positions retained as a mandatory isolated runtime gate? [Evidence, Research §TD03 audit; Contract §Date transaction; Quickstart §Rollback matrix]
- [ ] CHK012 Do reservation override, SRE close refusal, Bin projected/reserved changes, auto-commit and external effects have fresh-connection before/after rollback checks without being claimed runtime-proven? [Evidence, Research §TD03 audit; Quickstart §Rollback matrix]
- [ ] CHK013 Are stable-ID uniqueness, duplicate blanks, exact retry, forged identities, and interrupted import conflicts resolved or gated before deployment? [Coverage, Spec §FR-037; Data Model §Sales Order Custom Fields]
- [ ] CHK014 Are named maintainer, owner registration/root/cutoff anchor, isolated-test write authority, migration rehearsal, pilot, target deployment/backup/permissions/rollback and separate full-import authorization distinct gates? [Security, Tasks §Execution gates; Quickstart]

## MM/MTS compatibility and native baseline

- [ ] CHK015 Is the exception limited to successfully imported, verified same-Company Closed/docstatus-1 orders after source-read checks? [Clarity, Spec §FR-038; Plan §Architecture and data flow]
- [ ] CHK016 Are evidence-linked and marker-bearing members checked before status/item/warehouse filters, so deleted/moved/marker-cleared/cancelled/reopened/drifted history cannot silently disappear from MM/MTS? [Coverage, Data Model §trusted-order predicate; Contract §Historical extraction]
- [ ] CHK017 Are delivery-date open commitments and forecast consumption kept separate from transaction-date historical observation semantics? [Consistency, Spec §BR-018; Research §R07]
- [ ] CHK018 Are reserved/projected quantity, SRE, Production Plan, Material Requests, claims, allocations, and ordinary operational-order regressions included in acceptance evidence? [Coverage, Spec §AS-035/AS-038; Quickstart §Gate 1]
- [ ] CHK019 Is the independently executable native ERPNext baseline preserved and distinguished from custom integrated claims? [Constitution, Plan §Constitution Check]

## Authorization and transaction security

- [ ] CHK020 Do native Desk/REST/frappe.client/Data Import/copy/list/count/get_value/read/JSON/print/export/report/chart/link-search paths enforce Evaluation/Version and raw dataset/evidence Company/Item/whole-source scope? [Security, Contract §Common backend / Effective access matrix]
- [ ] CHK021 Does an explicit manager action validate durable provenance/source rights and set server-owned approver/fallback audits, rejecting generic status/audit edits even for managers? [Security, Data Model §Mutation and approval; Contract §Preview, Save and Version lifecycle]
- [ ] CHK022 Are current complete source permissions required for retained JSON/charts/reused records and after shares/revocation, without broad Selling rights, partial redaction or unrestricted aggregate authorization? [Security, Contract §Evaluation service / Effective access matrix]
- [ ] CHK023 Can only owner-policy-bound registration/cutoff/certification capabilities write their exact fields, with before_insert/before_validate/lifecycle guards independent of client flags, role-only writes or read-only form metadata? [Security, Data Model §Backend enforcement; Contract §Controlled maintenance]
- [ ] CHK024 Do native new-Version creation, editable Draft JSON/provenance, Data Import/copy/backdating and forged legacy seals fail outside reviewed Save, while expiry/idempotent retries/concurrency/new intent and optional-reference binding are precise? [Integrity, Data Model §Creation / Legacy boundary; Contract §Preview, Save]

## Forecast correctness, provenance and UX

- [ ] CHK025 Are 28/31/90-day complete non-overlapping periods, common origins/pairs, exclusions, no-score, and one-period warning specified consistently? [Measurability, Spec §FR-004/FR-007; Contract §Evaluation service and retained results]
- [ ] CHK026 Are MAE, RMSE, percent WAPE, signed Bias, compatible-UOM pooling, and zero-actual N/A defined from underlying pairs? [Measurability, Spec §FR-008/FR-009]
- [ ] CHK027 Are pre-origin leakage checks distinct from target-actual scoring and from later-import prefix extension? [Consistency, Spec §AS-003/AS-025; Contract §Historical extraction and MM/MTS]
- [ ] CHK028 Does evaluation score emitted outputs on common pairs, reserve pure requested-method labels for eligible behavior, disclose fallback counts and distinguish intentional recursive extension without changing mathematics? [Completeness, Spec FR-018/AS-007; Contract §Evaluation service]
- [ ] CHK029 Are automatic latest common Origin, requested-versus-full coverage, 366-day bound, optional compatible evaluation, and stale-preview rejection documented for the planner journey? [Clarity, Spec §FR-013–FR-019; Contract §Preview, Save and Version lifecycle]
- [ ] CHK030 Are item-level UOM-labeled tables/charts, processing/error/empty states, retained evaluation access, and legacy unavailable metadata specified without making raw JSON the main interface? [UX, Spec §FR-010/FR-021/FR-030/FR-031; Contract §Errors, UI and execution gates]

## Acceptance evidence, migration and recovery

- [ ] CHK031 Are site-free pure tests distinct from every DB-writing fixture/permission/document/native-transaction integration test, with no execution before exact disposable-site authorization and complete migration rehearsal? [Traceability, Tasks T002/T003/T015/T033; Quickstart §Gate 0]
- [ ] CHK032 Does the separately approved tiny pilot cover four rollback positions, fresh-connection state, no escaped jobs/notifications/index effects, Bin/SRE/ledger/downstream/native-candidate/MM/MTS evidence and failed-pilot stop? [Coverage, Quickstart §Gate 1 / Rollback matrix]
- [ ] CHK033 Do dependencies include all linked DocTypes (especially Version.related_evaluation), private pre-cutover inventory/seals, ordinary blank uniqueness and target backup/restore/migration/permission/rollback preparation before import? [Recovery, Tasks T008/T015/T016/T020/T035/T038/T039; Plan §Migration]
- [ ] CHK034 Are frozen EXP-01/02/03 evidence, synthetic-versus-real-sales labeling, and native sales-report limitations carried into validation and user-facing explanations? [Consistency, Spec §FR-002/FR-040; Plan §Explicit gates and limitations]
- [ ] CHK035 Are Business Approval granted and human Design/implementation decisions still pending, with manual JSON/new creation and provenance-less legacy-Draft approval restrictions explicitly submitted as compatibility conflicts while old Approved consumption remains supported? [Governance, Data Model §Legacy boundary; Plan §Compatibility restriction]
- [ ] CHK036 Is each date proof bound to the immutable owner-approved root with standard-library canonical SHA-256, domain tags, fixed tree/date index/depth and strict proof bounds, without storing future quantities or accepting caller root authority? [Integrity, Data Model §Small Merkle contract; Contract §Controlled maintenance]

## Notes

- Reviewer should record findings and unresolved questions inline without marking items complete merely because design documents exist.
- This checklist tests requirements/design writing. Runtime tests, import, and business acceptance have separate evidence and approval gates.
- `checklists/requirements.md` is the earlier built-in spec-quality checklist with a different marker lifecycle; its 16/16 author assessment is not reviewer approval.

- TD01–TD05 corrections are proposals for review; no reviewer item, Design Approval or runtime gate has been granted by the author.
