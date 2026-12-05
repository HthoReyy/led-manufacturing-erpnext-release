# Implementation Plan: Demand Forecast Generation & Evaluation

**Branch**: `001-demand-forecast-evaluation` | **Date**: 2026-11-30 | **Spec**: [spec.md](spec.md)
**Design approval**: Owner approved TD01–TD05 and K01 on 2026-12-01.  
**Release status**: Existing-app upgrade deployed and the authorized historical prefix imported. [T040 evidence and scope exceptions](acceptance.md) accepted by the owner on 2026-12-05.

> Use only after initial setup acceptance, explicit feature instruction, and business approval
> of the specification. A generated plan cannot approve its own design.

## Summary

The owner approved four connected Feature 01 capabilities: controlled synthetic historical Sales Order import, historical Forecast Evaluation, Generate Forecast, and Forecast Version management. Both forecasting paths must read verified ERPNext Sales Order/Item quantities, while an approved narrow MM/MTS reader exception prevents trusted Closed synthetic history from becoming an operational obligation. No ERPNext/Frappe core edit, forecast-math redesign, or change to frozen EXP-01/02/03 is planned.

**Approval and execution scope:** On 2026-12-01 the owner approved TD01–TD05, K01, source implementation and site-free pure unit tests. The later operation-specific isolated test, pilot, deployment and import approvals appear in the [validation record](quickstart.md), which also records the separate T040 decision.

**Proposed architecture:** a restricted dataset registry and one evidence record per certified day bind staged manifest hashes to actual Closed Sales Orders; an authorized importer uses one native transaction per date. A shared read/verification service supplies permission-checked daily history to existing forecast engines. A pure evaluation orchestrator produces common-pair scores; an immutable evaluation DocType retains results. A signed non-persistent preview token binds generated rows to source hashes; server-side Save rechecks and creates a Draft Version. Backend manager approval and the existing Approved-Version handoff remain authoritative. See [research.md](research.md), [data-model.md](data-model.md), [contracts/feature01-interfaces.md](contracts/feature01-interfaces.md), and [quickstart.md](quickstart.md).

## Technical Context

**Language/Version**: Existing Python/Frappe stack; verified site reports Frappe 16.56.0, ERPNext 16.54.0, led_planning 0.1.0 at HEAD `d1cd2dc953451f12b64783ba7fe051dd1c3671c6`.  
**Primary Dependencies**: Native Sales Order `insert/submit/update_status`, permission-aware Frappe reads, existing app forecast engines, existing Forecast Version/Workspace/MM/MTS adapters.  
**Storage**: Existing LED Forecast Version with nullable provenance/audit fields; new restricted LED Historical Demand Dataset, LED Historical Day Evidence, and LED Forecast Evaluation DocTypes; two approved Sales Order Custom Fields; private staged manifest outside ERPNext.  
**Testing**: Pure numerical, import-contract, permission-negative, concurrency, native integration, MM/MTS regression, end-to-end, and separately authorized isolated-site pilot; no posting test in this planning task.  
**Target Platform**: `/workspace/development/lmd-bench`, site `lmd.localhost` for later separately authorized deployment; Bench app symlink resolves to this repository's `custom_apps/led_planning`.  
**Constraints**: Three FG items/stock UOMs, dates 2024-01-01–2027-06-30, seed 20270101; native stock/accounting authority, no staged-future leak, 366-day generation maximum, approval and import gates.  
**Existing-code reuse**: `engine/synthetic_demand.py`, `forecasting.py`, `reconciliation.py`, `operational_forecast.py`; `adapters/forecast_generation.py`, `forecast.py`, `mts.py`, `material_planning.py`; Forecast Version DocType/form; `services/mts_access.py` scope pattern. New modules are limited to dataset certification, permission-aware historical read, and evaluation orchestration.  
**Transactions and recovery**: One date/order + day evidence + contiguous coverage per database transaction; registry row lock, no commit between native submit and close, exception rollback. Signed preview digest and unique preview ID make Save idempotent. Backups, pilot rollback proof, and stop-on-conflict govern deployment.  
**RBAC**: Named maintainer with System Manager and dedicated import authority plus explicit cutoff approval; Demand Planner evaluates/previews/saves Draft; Manufacturing Manager/System Manager approve with source/target rights and fallback acknowledgment; planning readers inspect/consume within current scope. Direct document/API writes receive same backend checks.  
**Research impact**: New transaction dataset is independent; frozen research sources and EXP-01/02/03 remain unchanged. Backtests are simulated historical decision dates, not proof that ERPNext physically held the data then.  
**Scale/Scope**: 1,277 calendar dates × three items = 3,831 expected item/day observations; an illustrative in-memory run had 1,277 positive-date orders and 3,012 positive lines. Actual approved manifest counts are frozen and verified during later preparation. A request is naturally bounded by the 1,277-day dataset, three items, five methods, and 28/31/90-day full periods (at most 19,065 item/method/target pairs); return summary/charts first and page daily detail. Start synchronous, measure DB/UI cost, and revise design before deferred jobs if needed.

## Constitution Check

*GATE: Check before design research and after design. Record evidence; do not infer approval.*

| Principle | Evidence and design decision | Status or unresolved risk |
|---|---|---|
| I. Business depth | Owner-approved D01-A–G, D02–D05, C01–C07 cover four connected capabilities. Native ERPNext baseline remains independently executable; only verified-history MM/MTS reader exception is planned. | Pass at design level; native/integrated runtime comparison pending. |
| II. Native authority | Native SO insert/submit/close; no core, Bin, SLE, GL, delivered/billed SQL manipulation. Forecasts and evaluations remain non-posting. | Pass in proposal; actual atomicity/side effects require pilot. |
| III. Planning safety | Exact stock-UOM totals, certified zero vs missing, separate origin/target hashes, Company/Warehouse/permission scope, no double count, fail-closed marker verification, locks/retry/drift controls. | Pass in design; import and MM/MTS regression unverified. |
| IV. Human approval | Business Approval recorded; backend manager approval and fallback acknowledgment designed. Design, implementation, pilot, and import gates remain separate. | Pass in governance; Design Approval pending. |
| V. Evidence | ID-linked numerical, integration, permission, regression, recovery, and end-to-end plan in quickstart/tasks; frozen research untouched. | Pass in design; zero feature runtime tests executed. |

**Business approval evidence**: Owner's 2026-11-30 Feature 01 technical-design instruction explicitly approved the final Business Specification (D01-A–G, D02–D05, C01–C07); recorded in `spec.md` Business Approval.
**Design approval evidence**: On 2026-12-01 the owner approved K01, the corrected Technical Design, source implementation and site-free pure unit tests. Database operations received separate approvals later, recorded in the [validation guide](quickstart.md).

**Post-design gate check:** The original review identified controls for all five principles. Site-specific Sales Order transactions, stock behavior, role permissions and protected import were reserved for runtime verification. The [acceptance trace](acceptance.md#acceptance-trace) records the resulting evidence and its scope.

## Project Structure

### Documentation (this feature)

```text
specs/[feature]/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
custom_apps/led_planning/led_planning/
├── engine/
├── adapters/
├── services/
├── led_planning/
│   ├── doctype/
│   ├── page/
│   └── workspace/
├── tests/
├── tools/
└── research_data/
```

**Structure Decision**: Keep the existing app and layer boundaries. Proposed additions: `engine/forecast_evaluation.py` (pure period/pair metrics), `adapters/historical_demand.py` (permission-aware ERP reads), `services/historical_dataset.py` (trusted registry/import), `services/forecast_evaluation.py` (authorization/retention), `services/forecast_version.py` (preview/save/approval guard), `tools/historical_demand_dataset.py` (private maintenance client), three app DocType definitions in `led_planning/doctype/`, and two Desk Pages in `led_planning/page/`. Modify existing `adapters/forecast_generation.py`, `adapters/mts.py`, `led_forecast_version` controller/form, and Workspace. No new app, external service, or ERPNext core change.

## Architecture and data flow

```mermaid
flowchart LR
  M[Private staged manifest<br/>future stays outside ERPNext] --> I[Authorized import service]
  I --> SO[ERPNext Sales Order + Item<br/>native Draft → Submitted → Closed]
  I --> R[Restricted dataset/day evidence<br/>certified imported prefix]
  SO --> H[Permission-aware historical reader]
  R --> H
  H --> E[Pure evaluation orchestrator]
  E --> ER[Optional immutable Evaluation<br/>decision support; no approval]
  H --> G[Forecast engine + signed preview]
  G --> V[Server-revalidated Draft Version]
  ER -. optional compatible reference .-> V
  V --> A[Explicit manager approval]
  A --> P[Existing MM/MTS planners]
  R --> X[Trusted-history verifier]
  SO --> X
  X --> P
```

**Historical extraction:** The reader first obtains permission-filtered SO candidates and rechecks parent SO read rights plus Company/Item access. It matches each SO to restricted day evidence and actual full-header/line hash. It then aggregates **actual** `Sales Order Item.stock_qty` by parent `transaction_date`/Item, inserting zero only for a certified zero item/date. Incomplete/forged/drifted/unreadable history is an error, not a zero. Evaluation target hash is distinct from each origin's pre-origin prefix hash; later certified append does not invalidate unchanged older prefixes. Only complete Closed/docstatus-1 imported orders qualify, even though native `docstatus=1` also includes intermediate Submitted state. Simulated historical dates do not imply the orders existed at those physical times.

**Native transaction boundary:** A named maintainer references an existing owner decision in an operator-installed private authorization artifact; caller references cannot approve a root or cutoff. Service-only registration freezes every identity field before import, a separate cutoff action checks the owner decision, and certification alone advances evidence/coverage. Preflight masters (Company, Customer, three stock Items, `Nos`, leaf FG Warehouse, VND/currency/rates, Standard Selling/Item Prices, historical transaction/delivery dates), settings, rights, duplicates, full-manifest hash/Merkle root, and backup/pilot gates. Each date request carries a canonical day payload plus Merkle proof; verify membership against the immutable owner-approved root before native creation, without storing future quantities on site. Then lock registry, compare exact existing state, insert via native Document, assert header reservation stayed off after validation, submit and close via native controller, re-read status/lines/Bin/SRE, write date evidence, advance contiguous coverage, then let one request commit. Any exception rolls back; never catch-and-commit a Submitted order. No direct SQL posting/status changes. Pilot failed-closure rollback, hooks, and non-DB side effects before full import. `Stock Settings.auto_reserve_stock` may override a new order's header flag, so abort before submit if on; no global setting change is planned. A certified exact retry is read-only; a Draft/Submitted/changed/duplicate record stops for review. Future dates are not sent to the site.

**Evaluation and generation:** A bounded synchronous evaluation loops complete 28/31/90-day targets and invokes `generate_projection` per origin/method using only certified pre-origin rows. It excludes an entire period for all methods if any common training/calibration/target input is missing, scores effective outputs on common pairs, and records requested/effective method and fallback counts. No valid period yields no score; one yields warning. Generation computes latest common verified Origin (bounded by owner cutoff and operational as-of), rejects invalid From/To without backdating, and retains rows Origin+1 through To. A server-signed expiring preview token plus deterministic row digest bind review to Save; generated content is immutable from Draft insertion and generic document creation is rejected; Save rechecks source rights/hash, recomputes, compares, and inserts one Draft under lock. Optional compatible evaluation is checked by Company/dataset/prefix/settings/horizon/cutoff. Existing MM/MTS consume only Approved Version rows with unchanged keys/coverage/stale policy.

## Authorization and UI

| Actor | Historical read / evaluation | Preview / Draft save | Version approval | Dataset import |
|---|---|---|---|---|
| LED Demand Planner | Authorized Company/Item/SO read and evaluation create/read | Yes, with Version create and source rights | Denied by backend including direct document/API writes | Denied |
| Manufacturing Manager / System Manager | Permitted read/evaluation review | Within own source/target rights | Yes for valid Draft; explicit fallback acknowledgment; audit recorded | Only named maintainer with additional import role and owner cutoff approval |
| LED Production Planner / Manager | Permitted evaluation/Version read and existing Approved input | No new Draft entitlement | No new approval entitlement | Denied |
| LED Historical Import Maintainer + System Manager | Maintenance evidence within approved Company/site | No implied planner entitlement | No implied forecast approval entitlement | Preflight/import/status only with explicit cutoff and gates |

Current P01/role docs describe Sales Order read for Demand Planner, but effective site Custom DocPerm, User Permissions, shares, and new DocType rights must be audited before implementation. No broad Sales Order selling privilege is added merely to make extraction pass. For aggregate reads, a denied/unreadable source fails the request; the current MM/MTS restricted-planner User Permission guard is preserved. Dataset/evidence writes are importer-only server contexts. The history/MM/MTS verifier may read protected evidence internally **only after** authorizing the actor's SO/Company/Item source scope, and returns only a yes/error or permitted summary, never hidden registry rows; this narrow internal read is not a substitute for source permission. Field read-only/permlevel is defense in depth, never the trust predicate. Evaluation list/get and reused Version names are filtered by record/source rights.

**Desk destinations:** Forecast Evaluation (Company/items/date range/methods/default 28, comparable settings, Run and prior results; per-item and compatible pooled metrics, charts, exclusion/fallback/empty/error states); Generate Forecast (Company/items/From/To/method, automatic Origin, Preview, optional evaluation, Save Draft; requested versus complete coverage, charts/table/UOM and stale-preview feedback); Forecast Versions (existing list/form with filters, daily detail, source/provenance, optional evaluation, requested/effective method, fallback, status, manager approval/acknowledgment, audit and legacy unavailable fields). Workspace links connect them. Audit JSON is secondary, not the primary UI. Preview and evaluation do not post operational documents.

## Migration, rollback, and compatibility

Source authoring and migration execution are separate. Define Dataset first, then Day Evidence and Evaluation, then Version's nullable links (including `related_evaluation` → LED Forecast Evaluation); only then finalize the installation patch. T020 is schema/controller work independent of evaluation calculation, so it can precede T008 and T016 without a cycle. T008 **authors** installation/preflight; it does not migrate a site. Frappe schema sync and patch ordering must be verified in the disposable-site rehearsal; a Link field being nullable does not remove its linked-DocType dependency.

T002/T003 establish the exact disposable site, owner authorization for schema/fixture/transaction writes, backups/files, successful restore rehearsal and test command isolation. T015 executes migration/legacy-cutover rehearsal only there, after all linked schemas and enforcement hooks exist. Record the private legacy inventory and seals under maintenance isolation, preserve old rows/status/unknown metadata, test unique nullable preview IDs and blank SO marker fallback, and restore/reapply the full migration. All fixture/DocPerm/evaluation/Version writes and native transaction integration tests are gated, even if called non-posting. No broad `bench run-tests` command is presumed read-only.

After implementation evidence T033/T035 and the separately authorized isolated tiny pilot T036/T037 pass, T038 prepares and records **target deployment/migration authorization separately from full dataset import authorization**. Before target migration record exact site/Company/release, database/files backup, verified restore and rollback ownership, maintenance isolation, schema/controller/hook compatibility and legacy inventory. Only then may T038 execute authorized migration into `lmd.localhost` (not through T039 import), verify effective native/custom permissions, denied generic writes, Company/Item/SO scopes, indexes/links, legacy reads/Approved consumption and zero transactional import during migration. A failed migration/permission check blocks import and invokes the prepared restore/revert procedure; never direct ledger/status fixes. The target authorization artifact must reflect approved site/Company/root/cutoff and recovery evidence. Target smoke checks that create transactions need separate explicit permission and cannot be inferred from permission verification.

T038 then submits pilot, deployment/permission and recovery evidence for a separate owner full-import decision on site/Company/cutoff/root. T039 is blocked until this decision and every preceding gate pass. Runtime tests, pilot and import cannot be authorized by design approval alone. During later authorized implementation only, T034 reconciles the two approved INTEGRATED BPMN files and role/process docs to manager approval; no BPMN change is made in this correction pass.

**Compatibility restriction submitted for review:** Existing Approved legacy Versions retain current row/coverage/stale semantics. The cutover inventories existing names/digests and issues server legacy seals; new/backdated/copied records cannot become legacy. Manual JSON Draft creation/editing, one-call legacy `generate_version(save=True)` and approval of an old Draft with missing provenance cannot coexist with enforced reviewed Save. Route new creation through preview/Save, require regeneration for those Drafts, and preserve existing Approved consumption and unavailable legacy metadata. This is a stated behavior conflict for human review, not an assumed approval.


## Verification and Evidence Plan

| Requirement/Rule | Task | Test or review | Environment and safety condition |
|---|---|---|---|
| FR-001–002, FR-032–037; BR-001, BR-015–017; AS-026–034; SC-009–010 | Dataset, importer, registry, trusted extraction slices | Deterministic/zero/stock-UOM/hash/cutoff/idempotency/rollback/permission tests and exact ERP totals | Site-free pure tests first; all document writes only confirmed authorized disposable site after T015; pilot separate |
| FR-038–040; BR-018–020; AS-035–040; SC-011–012 | Narrow MM/MTS exception and native pilot slice | Ordinary Closed Needs Review, forged/reopened fail-closed, no double count, SRE/Bin/Production Plan/downstream before-after | Isolated site and explicit pilot authorization; full import separately gated |
| FR-003–011, FR-018, FR-030–031; BR-002–005, BR-007, BR-014; AS-001–009, AS-025, AS-041–042; SC-001–003, SC-013–014 | Pure evaluation, source orchestration, retention, UI | Five methods, pairwise formulas, 28/31/90 full periods, leakage, fallback, no-valid/one-period, read rights | Pure tests non-posting; source integration on isolated site |
| FR-012–021, FR-029, FR-041; BR-006, BR-008–009; AS-010–018, AS-043–046; SC-004–005, SC-008, SC-015 | Origin, signed preview, Draft save, optional reference, presentation | Preview/Save exact digest, stale/tampered/concurrent negative cases, continuous 366-day coverage and legacy rows | No operational posting from preview/evaluation/save; their persistent tests still require authorized disposable site |
| FR-022–028; BR-010–013; AS-019–024, AS-030, AS-047; SC-006–007 | Backend approval/authorization, legacy/MM/MTS integration and BPMN/doc reconciliation | Direct API approval denial, fallback acknowledgment, Company/Item/SO rights, approved immutability, legacy regression | BPMN/docs changed only during authorized implementation; approval remains human |

## Complexity Tracking

| Departure from existing architecture | Business and technical reason | Simpler option considered |
|---|---|---|
| Three small new app DocTypes | Trustworthy imported-prefix/zero-day certification and retained evaluations require durable independent records. | Markers/Customer alone are forgeable; only existing Version JSON cannot certify import or retain independent evaluations. |
| One permission-aware history adapter and bounded maintenance service | Both forecast paths need the same actual SO quantity source and fail-closed identity checks; import must coordinate native lifecycle atomically. | Duplicate SO queries in each UI/engine or direct SQL status changes are unsafe. |
| Signed preview token and unique Version preview ID | Preserve non-persistent preview and reviewed-row consistency under stale history/retry/concurrency. | Persistent Preview DocType violates non-persistent rule; client rows are untrusted. |
| Two Desk Pages plus existing Version form/list | Provide distinct evaluation and generation decisions without raw JSON as the main interface. | A single expanded modal cannot present multi-origin metrics and full daily coverage clearly. |

## Explicit gates and limitations

1. **Business Specification:** approved by human owner and recorded in `spec.md`.
2. **Technical Design:** approved by the owner on 2026-12-01. Subsequent site operations each required separate authorization.
3. **Implementation:** separately authorized after design review. Site-free pure tests differ from migration rehearsal and write integration. T002/T003 must confirm exact disposable site/write authorization/restore; T015 rehearses complete migration before write integration T033. Record commands/pass/fail/skip and unrun checks.
4. **Pilot:** separate owner approval plus confirmed isolated site, backup/restore proof, small native batch, failed-close rollback, before/after stock/SRE/ledger/downstream counts, Production Plan/MM/MTS regression. Failure blocks full import.
5. **Target deployment/migration:** T038 requires explicit owner target deployment authorization, exact release/site, backup/verified recovery, maintenance isolation and rollback preparation; migrate, then verify effective permissions/links/legacy behavior before requesting full import. No target transaction test is implied.
6. **Full import into `lmd.localhost`:** explicit owner authorization of site, Company, cutoff, implementation, test and pilot evidence. Design or implementation approval alone is insufficient.

No end-to-end latency or throughput claim is made from engine-only historical timing. Site-specific Custom DocPerm, stock settings, fiscal/pricing validation, migration ordering, and full native transaction side effects need runtime evidence. Synthetic order value may appear in native reports and is not real revenue. Feature 01 measures historical **forecast accuracy**, not operational shortage, service, inventory, or plan-stability outcomes; the Constitution's broader forecast-input operational comparison remains a separate project-level evidence obligation and is not claimed satisfied here. Frozen research evidence remains unchanged.

## TD01–TD04 enforcement decisions

- Controllers, not just custom endpoints, enforce service-only creation of all new Versions/Evaluations/registry/evidence, protected content, server audits, deletion/rename and SO markers. `before_validate` precedes Frappe ignore-validate; private capabilities are not client document flags. Register `has_permission`/`permission_query_conditions` for all four custom DocTypes in `hooks.py`; native detail/list/count/JSON/export/chart/reuse must enforce current complete source scope before disclosure. Sensitive JSON has no unguarded global-search/email/report path. No broad Selling permission or source bypass.
- Owner-approved root/config/site/maintainer/cutoff comes from a private operator-installed decision artifact. Registry identity freezes at registration; only separate cutoff and certificate operations change their own fields. Evidence is append-only and undeletable through application interfaces. Merkle v1 uses standard Python SHA-256/canonical JSON, exact date index and bounded depth; site receives no future payloads.
- Save recomputes signed review content; all generated Draft content is immutable, new creation never qualifies as legacy by missing fields, and durable provenance seal verification gates approval/consumption. Approval/ack audit uses current session and server time through the explicit manager action. Legacy migration inventory/identity seals prevent new masquerading records.
- MM/MTS checks evidence-linked members and marker candidates before filters could hide a removed marker, changed Item/Company, reopen/cancel/delete or other invalid member. Invalid history raises Needs Review; source denial is generic. Only fully trusted Closed members are excluded.
- Evaluation remains optional decision support outside approval. Headline scores use common eligible pairs and emitted outputs; behavior composition separates pure requested execution, true fallback and intentional recursive extension. Mixed scores cannot be labeled pure or improved by silently dropping fallback pairs. No mathematics changes.
- TD03 installed-source anchors and unresolved non-DB effects are in `research.md`; all four fault positions and fresh-connection rollback assertions are in `quickstart.md`. Source support is not runtime atomicity proof.
