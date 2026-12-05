# Feature Specification: Demand Forecast Generation & Evaluation

**Feature Branch**: 001-demand-forecast-evaluation  
**Created**: 2026-11-30  
**Status**: Business specification and technical design approved. Main-site upgrade, historical import and [T040 final evidence](acceptance.md) accepted by the owner on 2026-12-05.  
**Input**: Project-owner Feature 01 instructions approving D01–D05, revised D01-A–D01-G, and C01–C07 clarification decisions

## Scope and Evidence

**Business problem and decision**: Demand planners need comparable historical evidence to choose a forecasting method, a usable preview of future demand, and a reviewable Forecast Version for MM and MTS. Current generation emphasizes raw JSON; historical comparisons are not retained for Desk users; and changing the seeded generator's start date can change overlapping observations. The human selects a method, and an authorized human approves a version.

**Approved scope reference**: Feature 01 owner decisions D01–D05, including revised D01-A–D01-G; .thesis-inputs/approved-thesis-outline.md (demand input and controlled evaluation); INTEGRATED/01_INTEGRATED_OVERVIEW.bpmn and INTEGRATED/02_INTEGRATED_FORECAST_TO_MR_DRAFT.bpmn (Approved Version entering planning). This deepens an existing thesis capability.

**AS-IS evidence**: At baseline d1cd2dc953451f12b64783ba7fe051dd1c3671c6, custom_apps/led_planning/led_planning/engine/forecasting.py, reconciliation.py, and operational_forecast.py contain five methods and native 28-day reconciliation; subsequent days use recursive Weekday Mean. engine/synthetic_demand.py produces seeded synthetic observations. adapters/forecast_generation.py previews and optionally saves Draft Versions using a moving dataset start. led_planning/doctype/led_forecast_version/ stores Draft, Approved, and Superseded Versions; adapters/forecast.py, adapters/material_planning.py, and adapters/mts.py consume Approved Versions. The form provides a generation dialog and limited result presentation. tests/test_forecast.py, tests/test_reconciliation.py, and tests/test_operational_forecast.py contain numerical and cutoff checks; they were inspected, not run for this task. Prior in-memory PPC-WLS measurements were about 10 ms for one item/31 days, 32 ms for three items/90 days, and 196.2 ms for three items/three origins; these are not UI/API guarantees.

**In scope**: F01 historical evaluation, F02 forecast generation, and F03 Forecast Versions using verified synthetic historical Sales Orders and their Item rows in ERPNext; controlled generation and incremental import of an independent dataset; and the narrowly approved MM/MTS commitment-reader exception for verified Closed historical orders. Results support human choice, explain limitations, and preserve Approved-Version consumption.

**Out of scope**: New algorithms or changed 28-day reconciliation mathematics; deep learning, scheduled training, automatic method choice or approval; unrelated or real-customer sales ingestion; automatic later accuracy monitoring; MM/MTS changes beyond the approved historical-order reader exception; procurement or manufacturing execution changes; native sales-report redesign; BPMN changes during clarification; frozen research artifacts or EXP-01/02/03 changes; another app or external AI service.

**Evidence status**: AS-IS statements describe the original baseline. The owner approved D01-A–D01-G, D02–D05, and C01–C07 on 2026-11-30. The [T040 trace](acceptance.md#acceptance-trace) connects those requirements to the approved design, implemented workflows, isolated pilot, deployed upgrade and reconciled historical import. The recorded Save response-contract and fresh-install exceptions apply to this release. ERPNext demand represents synthetic *ordered* demand. Fulfillment, realized revenue and real-customer sales are outside its scope.

## Clarifications

### Session 2026-11-30

- Q: Should historical evaluation use the proposed MAE, RMSE, WAPE, and signed Bias definitions, with pooled totals only when items share a compatible stock UOM? → A: Yes. Always show item-level metrics; aggregate compatible units from underlying forecast/actual pairs, never by averaging item percentages.
- Owner-supplied C02: Use 28-, 31-, and 90-day horizons, default 28; complete non-overlapping periods, with exclusions disclosed.
- Owner-supplied C03: Automatically use the latest valid common verified historical cutoff without future-data leakage.
- Owner-supplied C04: Disclose fallback; a valid fallback Version may be saved and approved after explicit authorized-approver acknowledgment.
- Owner-supplied C05: Historical evaluation references are optional and must be compatible.
- Owner-supplied C06: Reuse identical evaluations, prevent accidental duplicate saves, invalidate stale previews, and preserve Approved Versions.
- Owner-supplied C07: Retain manager-authorized approval; permit the limited corresponding BPMN and role-documentation updates during implementation, after the applicable approval gates.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Compare Historical Methods (Priority: P1)

**Actor and trigger**: An LED Demand Planner wants evidence before selecting a method.  
**Preconditions**: The planner may access the Company, eligible finished products, and verified historical Sales Orders with sufficient complete coverage.  
**Inputs and outputs**: Company, products, evaluation range, methods, horizon, and comparable settings yield a retained comparison with metrics, charts, item details, evaluated/excluded periods, and limitations.  
**Independent Test**: Compare all five methods across multiple origins without generating a future Version or operational document.

**Acceptance Scenarios**:

1. **AS-001**: Given one dataset version and two origins with overlapping history, when either origin is evaluated, then each shared item/date has the same observation and the result identifies dataset version, configuration, coverage, seed, and provenance.
2. **AS-002**: Given three eligible items, five methods, and three valid origins, when evaluation completes, then all methods use the same dataset, items, origins, target dates, availability rules, and comparable settings; results show method and item metrics, each item's stock UOM, and forecast-versus-observation charts.
3. **AS-003**: Given an origin inside the dataset, when only post-origin observations change, then the pre-origin training and calibration inputs, forecast quantities, and their provenance remain unchanged; changed target actuals are not treated as training inputs.
4. **AS-004**: Given a target period with a required missing observation, when methods are compared, then the whole period is identified as invalid and excluded for every method, with evaluated and excluded counts disclosed.
5. **AS-005**: Given zero total actual demand for a reported scope, when metrics are shown, then WAPE is N/A and the remaining computable metrics remain visible.
6. **AS-006**: Given a selected evaluation start and no horizon choice, when evaluation begins, then it uses consecutive complete non-overlapping 28-day targets beginning at that date, with each origin the day before its target; 31 or 90 days may be selected under the same rules.
7. **AS-007**: Given fallback or recursive extension, when comparison is shown or retrieved, then metrics score actual generated outputs on identical eligible pairs and disclose the requested and effective methods, affected items/periods, and fallback counts; fallback results are not presented as pure requested-method executions and extension beyond day 28 is not called a solver failure.
8. **AS-008**: Given a completed evaluation, when an authorized user returns later, then its inputs, periods, metrics, details, and provenance remain inspectable; no method has been chosen or approved automatically.
9. **AS-009**: Given an evaluation that completes or cannot complete, when the planner checks its outcome, then completion, exclusions, or a failure reason is visible without a partial result being presented as complete.
10. **AS-025**: Given two valid dataset versions with identical pre-origin inputs but different target actuals, when the same historical forecast is scored against each version, then forecast quantities and pre-origin provenance stay fixed while each score uses its version's target actuals; an unversioned change to retained history is reported as drift.
11. **AS-026**: Given verified Closed and submitted historical Sales Orders, unrelated orders, Drafts, Cancelled orders, and a cutoff, when observations are extracted, then only verified dataset lines from docstatus 1 orders at or before the cutoff contribute their stock_qty to the corresponding header transaction_date and item_code, with stock UOM shown.
12. **AS-027**: Given an item/date with no Sales Order line, when a complete dataset manifest certifies that item/date and the ERP import through that day, then demand is zero; without that certification it is missing and cannot silently enter a valid evaluation period.
13. **AS-028**: Given an origin or target after the permitted observation cutoff, when evaluating, then staged future data and unimported dates are unavailable; target periods without complete authorized actuals are excluded for all methods.
14. **AS-041**: Given common forecast/actual pairs, when metrics are calculated, then MAE, RMSE, WAPE, and signed Bias use the defined pairwise formulas, positive Bias means overforecasting, and item-level metrics are always present; compatible-unit pooled metrics are recomputed from all underlying pairs, not averaged item percentages.
15. **AS-042**: Given a partial final target, insufficient common pre-origin history, or missing actuals, when 28-, 31-, or 90-day periods are evaluated, then that whole period is excluded for every method with reason and count; zero valid periods yields no score and one valid period yields a warning.

### User Story 2 - Generate and Preview Future Demand (Priority: P1)

**Actor and trigger**: An LED Demand Planner needs future demand for planning.  
**Preconditions**: The planner may access the Company, eligible items, and verified historical transactions; a valid authorized cutoff exists. Historical evaluation is optional.  
**Inputs and outputs**: Company, items, Forecast From, Forecast To, and method yield a daily preview, totals, charts, complete coverage, and provenance; explicit save yields a Draft LED Forecast Version.  
**Independent Test**: Preview and save a Draft without prior evaluation; preview alone persists nothing.

**Acceptance Scenarios**:

1. **AS-010**: Given no retained evaluation, when an authorized planner previews and saves valid inputs, then a Draft Version is created without a prerequisite evaluation.
2. **AS-011**: Given valid inputs, when preview runs, then daily quantities and totals per item with stock UOM, charts, source, requested period, complete coverage, Origin, and method behavior are visible; no Version, approval, MM/MTS run, or operational document is created.
3. **AS-012**: Given Origin 2026-11-30 and requested From/To 2027-01-01/2027-01-31, when saved, then every selected item has daily coverage from 2026-12-01 through 2027-01-31 while January remains the requested viewing period.
4. **AS-013**: Given a valid preview, when explicitly saved, then the Version is Draft with the previewed quantities and provenance, and cannot be consumed as an Approved input yet.
5. **AS-014**: Given From after To, From on/before the automatically determined latest valid common Origin, incomplete required history, or To more than 366 days after Origin, when generation is requested, then a specific validation reason is shown and no Version is saved; the Origin is not silently moved backward to fit an invalid request.
6. **AS-015**: Given an OLS, WLS, or PPC-WLS request exceeding 28 days, when previewed or saved, then native reconciliation is identified only where effective in days 1–28 and later days as recursive Weekday Mean.
7. **AS-016**: Given whole-call or item-level fallback, when previewed or saved as Draft, then affected items/dates, requested versus effective behavior, and reason or outcome are visible; approval of a valid fallback Version requires explicit acknowledgment of the limitation by the authorized approver.
8. **AS-017**: Given a candidate evaluation reference, when associated with a forecast, then only compatible same-Company dataset/history, items, requested method, settings, horizon, and cutoff results ending by Origin are offered, newest compatible first; the planner may select one or continue without a reference.
9. **AS-018**: Given a future Version without observed target demand, when viewed, then measured accuracy is unavailable and any linked evaluation is labeled historical method performance.
10. **AS-029**: Given future observations staged outside ERPNext, when an operational forecast is previewed or saved, then its historical quantities come from authorized ERPNext transaction rows only; staged observations do not supply training, calibration, or target actuals.
11. **AS-043**: Given selected products with different last verified dates or an operational as-of bound, when Origin is calculated, then the latest common fully verified date no later than every applicable bound is displayed with continuous forecast coverage from Origin + 1; staged future data cannot advance it.
12. **AS-044**: Given a preview whose inputs or applicable historical observation hash changes before Save, when Save is attempted, then the stale preview is rejected and the planner must review a new preview; an unchanged Save preserves the reviewed daily quantities and provenance.

### User Story 3 - Review and Use Forecast Versions (Priority: P1)

**Actor and trigger**: An authorized approver reviews a Draft; authorized planning users inspect an Approved Version.  
**Preconditions**: A Version exists and the actor has appropriate Company, Item, document, and action permissions.  
**Inputs and outputs**: Version and optional evaluation yield readable quantities, charts, coverage, provenance, status, and an authorized approval decision.  
**Independent Test**: A manager can approve a valid Draft; a Demand Planner with general write permission cannot; Approved Versions remain usable in MM/MTS.

**Acceptance Scenarios**:

1. **AS-019**: Given a Draft and a user with only LED Demand Planner privileges, when that user attempts approval through any interface, then approval is denied and the Version remains Draft; an authorized Manufacturing Manager or System Manager with applicable access may approve, explicitly acknowledging fallback when present.
2. **AS-020**: Given a permitted Version, when opened, then product scope, requested period if recorded, Origin, complete coverage, quantities, charts, source, effective method, fallback, and related evaluation are inspectable.
3. **AS-021**: Given an Approved same-company Version with valid daily rows, when MM/MTS consumes it, then existing coverage, stale-origin, source-access, and planning checks still apply; Draft, Superseded, and wrong-company Versions are rejected.
4. **AS-022**: Given a pre-Feature-01 Version, when opened or consumed, then existing fields and status remain readable and valid under existing MM/MTS rules; absent new metadata is unavailable rather than invented.
5. **AS-023**: Given a user without required Company, Item, evaluation, Version, or action rights, when evaluating, generating, reading, or approving, then access is denied without restricted result disclosure or document change.
6. **AS-024**: Given Feature 01 evaluation or generation, when complete, then no Production Plan, Material Request, Work Order, or stock transaction is created, and frozen EXP-01/02/03 evidence is unchanged.
7. **AS-030**: Given a valid pre-Feature-01 Version, when opened or consumed after the D01 revision, then existing data and MM/MTS acceptance rules still work without invented dataset metadata.
8. **AS-045**: Given an identical compatible evaluation request, when repeated, then the existing evaluation can be reused without creating an accidental duplicate; a changed scope, dataset hash, or settings produces a distinct result.
9. **AS-046**: Given a repeated or concurrent Save request for one reviewed preview, when processed, then no accidental duplicate Version is created; an explicit new-Version action may create a distinct Draft, and no path silently overwrites an Approved Version.
10. **AS-047**: Given manager-authorized approval is implemented, when the limited approved process-document reconciliation is made during implementation, then the affected INTEGRATED BPMN and role documentation reflect manager approval rather than Demand Planner self-approval, with all other approved process steps retained.

**Controlled dataset setup and maintenance journey**: An authorized maintainer prepares the independent synthetic transaction dataset, imports only through a separately authorized cutoff, and verifies native Sales Order closure and completeness before forecasting uses it. This action is distinct from planner preview, evaluation, and Version approval. A full import requires the isolated-site safety gates below and explicit authorization for `lmd.localhost`.

**Acceptance scenarios for controlled setup and operational separation**:

1. **AS-031**: Given the frozen configuration and seed 20270101, when the dataset is prepared for 2024-01-01 through 2027-06-30, then each of the three finished products has one expected daily quantity, every positive-demand date has one stable-ID multi-item-capable Sales Order, each positive line preserves its quantity in stock UOM, and zero quantities produce no lines.
2. **AS-032**: Given an authorized cutoff before the dataset end, when import runs, then only orders dated through that cutoff are created via native Draft → Submitted → Closed operations, with docstatus 1 and reservation disabled; future observations remain outside ERPNext.
3. **AS-033**: Given an existing matching order, an interrupted import, or a changed payload under a stable identity, when the importer retries, then matching history is not duplicated or rewritten, interrupted state is reconciled or stopped with an explicit reason, and changed history is rejected and reported.
4. **AS-034**: Given a completed import batch, when reconciliation runs, then manifest coverage, positive order IDs, line quantities, zero-demand dates, and ERPNext daily totals match; an incomplete or drifting date/item is unavailable to forecasting.
5. **AS-035**: Given historical Sales Orders without stock reservation, when a small isolated-site batch is submitted and closed, then no Delivery Note, Sales Invoice, Payment Entry, purchase document, Work Order, Stock Entry, Stock Ledger Entry, or General Ledger Entry is created by the batch, and before/after stock and reservation quantities are evidenced; any unintended effect blocks full import.
6. **AS-036**: Given an ordinary incomplete Closed Sales Order and a verified imported synthetic historical Closed Sales Order, when MM/MTS reads commitments, then the ordinary order still requires Needs Review, only the verified historical order is excluded, and historical demand is not counted again as an open obligation or forecast consumption.
7. **AS-037**: Given a historical marker applied by an ordinary user, or a marked order that is reopened, incomplete, inconsistent, outside Company/dataset membership, or unverified, when MM/MTS reads it, then the marker alone grants no exception and existing review rules apply.
8. **AS-038**: Given existing operational orders, claims, allocations, forecasts, and Material Requests, when the approved historical-order exception is verified, then their existing permissions, outstanding-demand calculations, forecast consumption, recommendations, and lineage remain valid.
9. **AS-039**: Given an actor lacking historical source, Company, Item, or controlled-import rights, when extraction, import, or history inspection is attempted, then restricted quantities are not disclosed and no transaction is changed.
10. **AS-040**: Given native sales reporting after historical import, when synthetic orders appear, then they are distinguishable by dedicated Customer and verified dataset identity and are not presented as realized revenue.

### Edge Cases

- Empty, duplicate, or unsupported items/methods; dates outside dataset coverage; insufficient training/calibration history; missing, duplicate, negative, or non-finite observations; all periods excluded.
- One item with zero demand, zero actual total, fallback, recursive extension, interrupted calculation, or result-retention failure must yield a clear outcome rather than a misleading complete comparison.
- From later than Origin + 1, partial final month, days 28/29, the 366-day boundary, and an unsupported horizon.
- Changed preview inputs or applicable history before save invalidate the preview; repeated or concurrent Save, duplicate evaluation, stale reference, and legacy Versions lacking new metadata need explicit outcomes without silent overwrite.
- Missing import certification, unauthorized or forged markers, historical drift, reopened or partly imported orders, failed closure, unexpected SRE, and a cutoff before complete item/day coverage must not be treated as valid historical observations or safe commitment exceptions.
- Any Version row or status change that breaks existing MM/MTS validation must be rejected or unavailable to those processes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Evaluation and generation shall obtain historical demand by querying ERPNext Sales Order and Sales Order Item records belonging to one verified synthetic historical dataset version; the same version and authorized cutoff yield one stable observation per eligible item/date across origins and methods.
- **FR-002**: Dataset provenance shall identify version, independent seed 20270101, frozen configuration and generator provenance, 2024-01-01–2027-06-30 coverage, expected item/day quantities, stable order IDs, import coverage, and source-input hashes; label observations synthetic ordered demand, not delivered demand, realized revenue, or real-customer sales.
- **FR-003**: An authorized LED Demand Planner shall select Company, eligible finished products, evaluation range, one or more of the five existing methods, horizon, and comparable settings.
- **FR-004**: Evaluation shall support 28-, 31-, and 90-day horizons, default 28, using consecutive complete non-overlapping target periods beginning at the selected evaluation start; each origin is the prior day. Exclude partial targets or periods lacking common pre-origin history or actuals, with reasons/counts; show no score for zero valid periods and a warning for one.
- **FR-005**: Compared methods shall use identical dataset, items, origins, target dates, observation rules, and comparable settings within one evaluation.
- **FR-006**: Each origin's training, calibration, forecast quantities, and forecast provenance shall use only verified ERPNext observations available at or before that origin; target actuals may affect the score but shall not affect that forecast.
- **FR-007**: A target period with a required missing observation shall be excluded for all methods, identified with reason, and counted apart from evaluated periods.
- **FR-008**: For each item on N common forecast/actual pairs (f, a), historical evaluation shall show MAE = Σ|f−a|/N, RMSE = √(Σ(f−a)²/N), WAPE = 100×Σ|f−a|/Σa, and Bias = Σ(f−a)/N; positive Bias means overforecasting. Show pair counts and stock UOM. Pooled metrics are allowed only for compatible stock UOMs and shall be computed from underlying pairs, never averaged item percentages.
- **FR-009**: WAPE shall display N/A when total actual demand in its stated scope is zero.
- **FR-010**: Results shall show comparison tables, historical forecast-versus-observation charts, item details, evaluated/excluded periods, and fallback/extension behavior.
- **FR-011**: Authorized users shall retain and retrieve evaluation inputs, results, provenance, and exclusions; evaluation shall not automatically select or approve a method.
- **FR-012**: An authorized LED Demand Planner shall generate from Company, eligible items, Forecast From, Forecast To, and one existing method without first evaluating.
- **FR-013**: The system shall automatically determine and display the latest valid common historical Origin for all selected products, bounded by the authorized observation cutoff, verified import completeness, permitted operational as-of date, and required pre-origin history. Origin shall not be moved backward merely to make an invalid requested From date valid; staged future observations are unavailable.
- **FR-014**: Generation shall distinguish requested viewing dates from complete coverage and retain one daily row per item from Origin + 1 through To, including dates before From.
- **FR-015**: From shall be after Origin and no later than To; To shall be after Origin and at most 366 days after it.
- **FR-016**: Preview shall show daily quantities, totals, charts, source, requested and complete coverage, and method provenance; it shall create no Version, approval, planning run, or operational document.
- **FR-017**: Explicit authorized save of a current preview shall create a Draft Version with the reviewed quantities and provenance, without automatic approval; changed inputs or applicable historical data invalidate the preview and require review again.
- **FR-018**: Evaluation and Version displays shall distinguish requested/effective method by item and date, native 28-day reconciliation, intentional recursive extension, and whole-call or item fallback with affected counts. Evaluation scores actual outputs on identical eligible pairs and shall not label fallback results as pure requested-method performance.
- **FR-019**: Historical evaluation references are optional. Offer recent compatible results for the same Company, dataset version and applicable history identity, items, requested method, settings, horizon, and cutoff whose evaluated period ends by Version Origin; allow selection or proceeding without a reference.
- **FR-020**: Linked evaluation is historical method performance; a future Version shall not show measured accuracy before target observations exist.
- **FR-021**: Authorized users shall retrieve Versions and inspect daily detail, totals, charts, status, requested period if known, full coverage, source, effective method, fallback, and related evaluation.
- **FR-022**: Draft, Approved, and Superseded lifecycle and existing content protection shall remain; approval requires a separately authorized human action and, for a valid fallback-generated Version, explicit acknowledgment of its limitation by that approver.
- **FR-023**: Manufacturing Manager and System Manager, with applicable document/source access, shall be approval roles; general Version write access alone shall not permit LED Demand Planner approval. The corresponding limited INTEGRATED BPMN and role-documentation reconciliation is approved for implementation after business and design approval, preserving other process logic.
- **FR-024**: Evaluation, generation, historical extraction, inspection, save, and approval shall enforce actor, Company, Item, Sales Order source, target-document, and action access in the action itself; UI visibility or a dataset marker alone is insufficient.
- **FR-025**: LED Production Planner and LED Production Manager shall inspect applicable Versions and evaluations within authorized read scope; existing legitimate manager rights remain.
- **FR-026**: New Versions shall preserve same-company Approved-only MM/MTS use: forecast_origin, planning_horizon, compatible forecast_json daily item/date/quantity/method rows, unique nonnegative item/date quantities, continuous required coverage, explicit stale-origin policy, and source authorization.
- **FR-027**: Legacy Versions shall remain readable and consumable under existing valid rules; absent new metadata shall be unavailable, not inferred.
- **FR-028**: Evaluation, preview, and Version save shall not create operational transactions or alter frozen research evidence. Controlled dataset import is a separate authorized setup action. MM/MTS changes are limited to excluding verified imported Closed synthetic history from the existing commitment reader; all other planning rules remain.
- **FR-029**: Invalid inputs, missing data, incomplete evaluation, fallback, stale preview or reference, duplicate requests, and processing failures shall produce understandable outcomes without silently reporting success or overwriting Approved Versions.
- **FR-030**: Evaluation shall provide a visible processing outcome and, where processing is deferred, a progress state that distinguishes pending, completed, and failed work.
- **FR-031**: Preview, item-level evaluation, and Version displays shall label quantities and errors with each item's stock UOM; unlike item quantities shall not be combined into an unlabeled total.
- **FR-032**: Controlled dataset preparation shall reuse the existing seasonal, trend, spike, and intermittent generation patterns with independent frozen configuration and seed 20270101 for the three specified finished products; one stable-ID Sales Order per positive-demand date may hold multiple positive item lines, shall preserve exact daily totals, and shall omit zero-quantity lines.
- **FR-033**: Historical orders shall use a dedicated synthetic Customer and two Sales Order Custom Fields representing Demand Dataset Reference and Historical Order ID; trusted identity shall verify dataset membership and import state, and ordinary users shall not gain an MM/MTS bypass by setting a marker. Exact field names and trust mechanism are design decisions.
- **FR-034**: Extraction shall use header transaction_date, line item_code and stock_qty in stock UOM, authorized Company, selected eligible finished products, verified dataset identity, docstatus 1 including Closed, and the permitted observation cutoff; it shall exclude Draft, Cancelled, unrelated, unverified, and later observations. Staged data shall not substitute for ERPNext quantities.
- **FR-035**: An absent line shall be zero only when dataset manifest and import completeness certify that item/date; otherwise it is missing. Extraction shall detect duplicate, changed, or otherwise drifting history and retain reproducible source hashes and coverage evidence.
- **FR-036**: Controlled import shall use native Sales Order Draft → Submitted → Closed operations, ending with docstatus 1 and status Closed and stock reservation disabled; it shall not fabricate fulfillment, billing, payment, purchase, work, or stock transactions or directly change native posting/status internals through SQL.
- **FR-037**: An authorized maintainer shall import only through an explicitly authorized date; future observations shall remain outside ERPNext. Stable identities, duplicate prevention, matching-record retry, conflict and interruption handling, immutable prior history, batch completeness, daily-total reconciliation, and retained import provenance are required.
- **FR-038**: MM/MTS shall exclude from open Sales Order commitments only verified, successfully imported, complete, same-Company, dataset-member orders with docstatus 1 and status Closed; reopened, incomplete, inconsistent, forged-marked, or ordinary incomplete Closed orders shall retain existing Needs Review handling. Historical demand shall not also be consumed as an open commitment.
- **FR-039**: Before full dataset import, an isolated-site pilot shall verify native lifecycle, stock/reservation and downstream effects, Production Plan, MM/MTS, extracted totals, retries, interruptions, future-date exclusion, and ordinary-order regression after backup and recovery verification; import into `lmd.localhost` requires separate explicit authorization.
- **FR-040**: Native sales reports may include synthetic orders; the dedicated Customer and dataset identity shall make them distinguishable, and user-facing explanations shall not describe their order values as realized revenue. No native sales-report redesign is required.
- **FR-041**: Identical compatible evaluation requests may reuse an existing result; repeated or concurrent Save requests for one reviewed preview shall not create accidental duplicate Versions. An explicit new-Version action may create a distinct Draft, while Approved Versions are never silently overwritten.

### Business Rules and Process Impacts

| Rule ID | Trigger and inputs | Decision or calculation | Output and exception | Upstream/downstream impact |
|---|---|---|---|---|
| BR-001 | Verified dataset version, Company, item, date, cutoff | Extract header transaction_date and line stock_qty from eligible docstatus 1 Sales Orders, including Closed, after verifying identity and complete import coverage. | Same version fixes the item/day observation and provenance; drift or incomplete coverage is invalid; absent certified lines mean zero. | Common ERPNext source for evaluation and generation; unrelated orders and staged future data excluded. |
| BR-002 | Evaluation scope and methods | Compare equal items, origins, targets, availability, and settings. | Disclose valid and excluded periods; no unequal samples. | Human method choice, no automatic winner. |
| BR-003 | Historical origin and authorized cutoff | Training, calibration, and forecast inputs stop at origin and require verified ERPNext availability; target actuals affect scoring only. | Future-data use invalidates the period; changed target actuals may change score without changing forecast. | Reproducible leakage-safe backtest. |
| BR-004 | Evaluation start and 28/31/90-day horizon | Consecutive complete non-overlapping targets begin at selected start; each origin is the prior day and all methods share valid history and actuals. | Exclude incomplete/insufficient periods with reasons and counts; no score for zero valid periods, warning for one. | Comparable method evidence. |
| BR-005 | Common forecast/actual pairs | Compute item MAE, RMSE, WAPE, signed Bias by FR-008; pool only compatible stock UOMs from raw pairs. | Zero-total-actual WAPE is N/A; missing actuals invalidate the period; never average percentages. | Historical performance, not future measured accuracy. |
| BR-006 | Generation dates | Origin is latest common fully verified historical cutoff subject to operational as-of and required history; coverage Origin + 1 through To, requested From/To is viewing period, max 366 days. | Reject invalid From/To without silently backdating Origin; retain intervening rows. | Continuous MM/MTS input without staged future leakage. |
| BR-007 | Reconciled method and fallback | Native reconciliation at most days 1–28; later recursive Weekday Mean is intentional; score actual effective outputs on common pairs and disclose fallback counts. | Never label fallback as pure requested execution; a valid fallback Draft requires authorized-approver acknowledgment before approval. | Honest comparison and Version provenance. |
| BR-008 | Preview, save, approval | Preview is non-persistent; current-preview save creates Draft; human approval separate. | Changed inputs/history invalidate preview; duplicate Save is rejected or resolved without duplicate; no automatic downstream run. | Approved Version only enters MM/MTS. |
| BR-009 | Optional evaluation reference | Offer newest compatible same-Company dataset/history, items, method, settings, horizon, cutoff, and period end by Origin. | Planner selects one or proceeds without; incompatible/stale results are not offered. | Historical evidence differs from future accuracy. |
| BR-010 | Version lifecycle and duplicate action | Preserve states/content protection; authorized approver only; identical evaluations may be reused. | Explicit new-Version action may create a distinct Draft; repeated Save creates no accidental duplicate and Approved content is never silently overwritten. | Trustworthy planning input. |
| BR-011 | Version consumption | MM/MTS require applicable same-company Approved Version, valid rows/coverage, source rights, and stale policy. | Reject invalid Version without weakened checks. | Existing native handoff preserved. |
| BR-012 | Legacy/frozen evidence | Preserve legacy Version readability and EXP-01/02/03 sources/results; new transaction dataset is independent. | Unknown new metadata stays unavailable. | Backward compatibility and reproducibility. |
| BR-013 | Role/source scope | Check actor, Company, Item, Sales Order source, evaluation, Version, and action; controlled import needs separate maintainer authorization. | Deny without restricted-result exposure or transaction change. | No extra general ERPNext privileges or marker-based bypass. |
| BR-014 | Quantity display | Show quantities and errors with each item's stock UOM; show totals per item. | Do not present unlike units as one unlabeled total. | Planner interprets demand and accuracy correctly. |
| BR-015 | Dataset preparation | Fixed seed 20270101 and frozen configuration generate 2024-01-01–2027-06-30 expected item/day quantities; positive quantities become one Sales Order per positive date with multiple eligible lines. | Zero days have no zero-quantity lines; generated totals and stable IDs are immutable within a version. | Separate from unchanged research datasets. |
| BR-016 | Historical order lifecycle | Dedicated synthetic Customer, two identifying Custom Fields, native Draft → Submitted → Closed, docstatus 1, reservation disabled. | No fabricated fulfillment/payment or direct SQL posting/status changes; failed closure or residual reservation blocks verified coverage. | Native ERPNext owns transactions; source inspection is not runtime acceptance. |
| BR-017 | Authorized incremental cutoff | Import only orders through the approved date; compare stable identity, content, status, and hash on retry. | Skip exact matches, stop and surface conflicts/interruption, do not silently modify prior history; reconcile counts and daily totals. | Later observations remain outside ERPNext and unavailable to operational forecasts. |
| BR-018 | MM/MTS Sales Order commitment read | Exclude only trusted, complete, imported dataset-member orders for the same Company with docstatus 1 and Closed status. | Ordinary Closed incomplete orders and reopened/inconsistent/forged-marked history still require existing review; preserve consumption, reservations, claims, allocations, and recommendations. | Prevent historical demand becoming an outstanding obligation or being counted twice. |
| BR-019 | Full import gate | Confirm isolated site and recovery; pilot native lifecycle and before/after stock, SRE, documents, Production Plan, MM/MTS, totals, retry, interruption, future exclusion, and ordinary-order regression. | No production-scale import before gates pass; `lmd.localhost` import requires separate explicit authorization. | Safety evidence precedes operational data change. |
| BR-020 | Sales reports | Synthetic Sales Orders may enter native order-value reports and must remain identifiable by Customer and dataset identity. | Order value is not realized revenue; no blanket claim of native-report exclusion. | Sales reporting limitation disclosed without native report redesign. |

**Source and document lineage**: The frozen generator configuration and expected item/day manifest identify stable historical order IDs. Dedicated Customer and Sales Order dataset/ID fields link submitted and Closed headers and lines to verified import coverage and source hashes. Extraction records Company, item, transaction date, stock UOM quantity, cutoff, and version. A retained evaluation identifies origins, settings, periods, scores, exclusions, and fallback. A Forecast Version identifies dataset, cutoff, requested dates, full coverage, method behavior, and optional compatible evaluation. MM/MTS retain their existing link from Approved Version to planning run and native draft/claim; historical import is the only Feature 01 flow creating Sales Orders.

**Authorization and approval**: Demand Planner evaluates, chooses a method, previews, and saves Drafts within Company/Item/source-document scope. Controlled dataset import is separately authorized maintenance, unavailable as an unrestricted planner action. Manufacturing Manager and System Manager with applicable permissions approve; fallback approval requires their explicit limitation acknowledgment. Production Planner and Production Manager keep applicable read/consumption rights. Approved INTEGRATED BPMN and role documentation currently describe Demand Planner self-approval, conflicting with the confirmed manager rule; the owner permits the limited corresponding document updates during implementation after the approval gates. No BPMN or role document is edited during clarification.

**Native ERPNext boundary**: Controlled dataset import uses native Sales Orders but creates no fulfillment, payment, purchase, work, or stock documents. Evaluation and generation end at a custom Forecast Version and create no operational transaction. MM/MTS consume Approved Versions under existing rules except the approved verified-history commitment filter; LED MRP Run, Material Request Draft/Claim, and native procurement/manufacturing remain separate processes.

**Lifecycle and change history**: Draft may be reviewed/approved by an authorized approver. Approved and Superseded content remains protected; Superseded cannot be reapproved under current rules. New provenance and optional compatible evaluation links remain traceable. Identical compatible evaluations may be reused; a changed preview input or applicable history invalidates Save, repeated/concurrent Save cannot create accidental duplicate Versions, and an explicit new-Version action may create a distinct Draft. Silent overwrite and invented legacy metadata are disallowed.

### Key Entities *(include if feature involves data)*

- **Synthetic Historical Demand Dataset**: Independent fixed/versioned expected item/day observations for the three finished goods, with seed 20270101, frozen configuration/generator provenance, stable order IDs, hashes, coverage, and import-completeness evidence; distinct from unchanged research datasets. The staged future portion is not an operational forecast source.
- **Historical Sales Order and Sales Order Item**: ERPNext-owned transaction header and positive-quantity item lines, identified by dedicated synthetic Customer and two Custom Fields representing Demand Dataset Reference and Historical Order ID; header transaction_date is the observation date and line stock_qty is the stock-UOM observation. Verified final state is docstatus 1, status Closed; marker presence alone does not establish trusted identity.
- **Historical Forecast Evaluation**: Retained decision-support record of Company, items, dataset, range, origins, methods/settings, horizon, valid/excluded periods, metrics, inspectable series, and fallback. Storage design is open.
- **LED Forecast Version**: Existing custom demand input with Draft/Approved/Superseded state, origin, horizon, daily rows, requested/effective method, optional evaluation, and coverage. Legacy Versions may lack new metadata.
- **Company and Item**: ERPNext-owned masters for business scope and access; no new general privileges.
- **LED MRP Run and native Material Request**: Downstream planning and operational records referenced only to preserve the existing Approved-version handoff.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For each supported item/date within one dataset version, 100% of evaluations and generated forecasts use the same historical observation regardless of method or origin.
- **SC-002**: For all five methods, three products, and at least three valid periods, 100% of displayed method metrics use identical eligible item/date pairs; every excluded period is disclosed.
- **SC-003**: For valid 28-, 31-, and 90-day scenarios, users can inspect four named metrics, item details, charts, provenance, and fallback/extension labels; zero-total-actual WAPE is N/A.
- **SC-004**: When From starts after Origin + 1, each selected item has exactly one saved row for each day from Origin + 1 through To; requested dates display separately.
- **SC-005**: Preview-only and evaluation-only scenarios produce zero approved Versions, planning runs, or operational documents; explicit save creates Draft only.
- **SC-006**: All Demand Planner-only approval attempts in authorization scenarios are denied; authorized approvers can approve eligible Drafts; unauthorized reads and generation are denied.
- **SC-007**: Every valid legacy Version in compatibility scenarios remains readable, and eligible Approved Versions continue through existing MM/MTS validation without changed row semantics.
- **SC-008**: Future Versions without target observations display no measured accuracy; linked historical results are labeled historical.
- **SC-009**: For every imported item/date through the authorized cutoff, extracted ERPNext stock_qty totals match the frozen expected demand exactly; zero is returned only for certified complete item/dates, and no post-cutoff record is imported or read as history.
- **SC-010**: Repeating an unchanged import creates zero duplicate Sales Orders and changes zero previously verified observations; a conflicting identity or incomplete import prevents verified coverage until reconciled.
- **SC-011**: In the required isolated-site pilot, every historical order finishes at docstatus 1/Closed without unintended fulfillment, payment, purchase, work, stock-ledger, or general-ledger records; before/after Bin and SRE evidence is recorded, and ordinary Sales Orders and MM/MTS rules pass regression checks.
- **SC-012**: Verified historical Closed orders contribute zero open commitments or forecast consumption to MM/MTS; ordinary incomplete Closed orders still raise Needs Review, and unauthorized markers grant zero exclusions.
- **SC-013**: For every scored item and valid target period, displayed MAE, RMSE, WAPE, and Bias match FR-008 on identical underlying pairs; any compatible-unit pooled score is recomputed from those pairs and any zero-actual denominator gives WAPE N/A.
- **SC-014**: For each supported horizon, incomplete or insufficient periods are excluded consistently across methods with reasons; zero valid periods yields no score and one yields a visible warning.
- **SC-015**: An unchanged repeated evaluation may reuse its result; repeated Save creates no accidental duplicate, changed preview inputs/history require a new preview, and Approved Versions retain their original quantities and provenance.

## Assumptions and Limitations

- The transaction dataset is synthetic and limited to the three existing LED finished products. It does not establish real customer demand, delivered sales, revenue, sales accuracy, or factory performance. Prior engine timing is feasibility evidence only; no user-facing latency target is approved. Native sales reports may include its order value; the dedicated Customer and dataset identity must identify it.
- Installed ERPNext source supports native Submitted → Closed and shows that Closed orders leave native reserved-quantity and Production Plan selection. Runtime safety, stock/projection restoration, downstream document absence, and custom-planner regression are unverified until an isolated-site pilot. Current `adapters/mts.py:_sales_commitments` raises Needs Review for ordinary undelivered Closed orders; only the approved trusted-history exception may change that outcome.
- **Mandatory later-stage evidence gates**: confirm an isolated test site; backup and verify recovery; pilot a small native-api historical batch; compare before/after Bin actual/reserved/projected; inspect SRE and downstream document counts; verify Production Plan and MM/MTS; reconcile extracted daily totals; test retry, interruption, and future exclusion; verify ordinary operational orders remain unaffected; obtain explicit authorization before any import into `lmd.localhost`. No production-scale import may precede these gates. None have been executed in this clarification.
- C01–C07 were confirmed in the owner clarification. Formula/sign, compatible-unit pooling, complete evaluation periods, latest common Origin, fallback acknowledgment, optional compatible references, duplicate handling, and manager approval now have requirements and scenarios. No method is chosen automatically.
- D04 manager approval still conflicts with self-approval language in INTEGRATED/01_INTEGRATED_OVERVIEW.bpmn, INTEGRATED/02_INTEGRATED_FORECAST_TO_MR_DRAFT.bpmn, and historical role documentation. The owner permits the limited corresponding updates during implementation after the business and design gates; no BPMN or role document is changed here.
- Exact field names, trusted marker implementation, storage structure, screen layout, processing mode, concurrency mechanism, and chart presentation remain design choices. No further forecasting algorithm, unrelated data source, or automatic later accuracy monitoring is implied.

### Decision Traceability

| Approved decision | Functional requirements | Business rules | Acceptance scenarios |
|---|---|---|---|
| D01-A Identification | FR-002, FR-024, FR-033, FR-038 | BR-001, BR-013, BR-016, BR-018 | AS-026, AS-036–AS-037, AS-039–AS-040 |
| D01-B Independent dataset | FR-001–FR-002, FR-032 | BR-001, BR-012, BR-015 | AS-001, AS-027, AS-031, AS-034 |
| D01-C ERPNext extraction | FR-001, FR-006–FR-007, FR-013, FR-034–FR-035 | BR-001, BR-003, BR-017 | AS-003–AS-004, AS-025–AS-029 |
| D01-D Native lifecycle | FR-036, FR-039 | BR-016, BR-019 | AS-032, AS-035 |
| D01-E Operational separation | FR-026, FR-028, FR-038 | BR-011, BR-018 | AS-021, AS-036–AS-038 |
| D01-F Incremental import | FR-035, FR-037, FR-039 | BR-017, BR-019 | AS-027–AS-028, AS-032–AS-034 |
| D01-G Sales-report limitation | FR-002, FR-040 | BR-020 | AS-040 |
| D02 Historical evaluation | FR-003–FR-011, FR-018, FR-030–FR-031 | BR-002–BR-005, BR-007, BR-014 | AS-002–AS-008, AS-009 |
| D03 Generation and coverage | FR-012–FR-017, FR-029, FR-031 | BR-006, BR-008, BR-014 | AS-010–AS-016 |
| D04 Roles and authorization | FR-022–FR-025 | BR-010, BR-013 | AS-019, AS-023 |
| D05 Reference/transparency | FR-018–FR-021, FR-027 | BR-007, BR-009, BR-012 | AS-007, AS-016–AS-018, AS-020, AS-022 |
| C01 Metrics and pooling | FR-008–FR-009, FR-031 | BR-005, BR-014 | AS-002, AS-005, AS-041 |
| C02 Evaluation periods | FR-004, FR-007 | BR-004 | AS-004, AS-006, AS-042 |
| C03 Latest common Origin | FR-006, FR-013–FR-015 | BR-003, BR-006 | AS-003, AS-012, AS-014, AS-028, AS-043 |
| C04 Fallback and acknowledgment | FR-018, FR-022 | BR-007–BR-008 | AS-007, AS-016, AS-019 |
| C05 Optional references | FR-019–FR-020 | BR-009 | AS-017–AS-018 |
| C06 Reuse, Save, and staleness | FR-017, FR-022, FR-029, FR-041 | BR-008, BR-010 | AS-013, AS-044–AS-046 |
| C07 Manager approval and documents | FR-022–FR-023 | BR-010, BR-013 | AS-019, AS-023, AS-047 |

## Business Approval

**Owner decision**: The human project owner approved the business specification on 2026-11-30, covering D01-A–D01-G, D02–D05, and C01–C07. That decision applied to business specification and technical-design preparation.  
**Approval evidence**: The same instruction authorized `$speckit-plan`, `$speckit-checklist`, `$speckit-tasks`, and `$speckit-analyze` in sequence. Later decisions separately authorized [design and implementation](plan.md) and the [isolated pilot, deployment and official import](post-uat-review.md). The [final owner acceptance](acceptance.md#final-owner-decision-and-convergence) was recorded on 2026-12-05.
