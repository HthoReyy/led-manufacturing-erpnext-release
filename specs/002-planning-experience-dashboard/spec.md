# Feature Specification: LED Planning Experience & Operational Dashboard

**Feature Branch**: 002-planning-experience-dashboard  
**Created**: 2026-12-05 UTC  
**Status**: Business requirements approved by the owner on 2026-12-05 UTC  
**Input**: Owner's Feature 02 scope and delivery priorities, 2026-12-05 UTC.

## Scope and Evidence

**Business problem and decision.** Planners and managers use several views to choose a forecast, plan demand and supply, review recommendations, and follow native requests. Navigation, filters, and status labels differ across those views. A shared entry and consistent decision summaries should let each role find what needs attention, check the relevant date and source, and open the existing workflow.

**Approved scope reference.** The owner approved one cohesive UI/UX feature, the eight-KPI dictionary, and three delivery phases. The accepted Feature 01 baseline is commit 282581286ee8e913994b6432f32a03eb9273814b. [Discovery review](../../docs/project-context/ui-ux/AS_IS_REVIEW.md) · [KPI dictionary](../../docs/project-context/ui-ux/DASHBOARD_KPI_DICTIONARY.md) · [Design direction](../../docs/project-context/ui-ux/UI_UX_DESIGN_PROPOSAL.md) · [Feature 01 acceptance](../001-demand-forecast-evaluation/acceptance.md)

**AS-IS evidence.** Source inspection confirmed the Workspace links, current layouts, MTS shortcut to a disabled Draft form, differing MM/MTS selectors, and separate Claim and native request records. The main Desk was unreachable during discovery. Live layouts, click paths, persona-specific visibility, repeated navigation, and rendering performance require visual verification during implementation and UAT. [UI/UX Definition of Done](../../docs/project-context/UI_UX_REVIEW.md)

**In scope.** The three mandatory phases listed below cover the Planning Dashboard and existing LED Planning business screens. Optional enhancements sit outside release acceptance: saved personal views, expanded amendment or settlement queues, and additional chart comparisons using existing sources. Each requires separate scope approval.

**Out of scope.** New KPIs or business capabilities, wider ERP module redesign, new approval states or rights, changes to algorithms or business rules, stock or transaction automation, native core edits, site migration, and historical reimport. The independent native baseline, frozen research, EXP-01/02/03, and the approved MR Draft handoff remain governing boundaries.

**Status of claims.** Existing behavior is source-confirmed or backed by the separately recorded Feature 01 evidence. This document defines proposed acceptance behavior. It records no Feature 02 runtime results.

## Clarifications

### Session 2026-12-05

Spec Kit clarify found no material business ambiguity requiring an owner question. Zero questions were asked or answered. These defaults apply the approved scope and are included in the business approval request.

- **Run selection.** Compatibility means the selected Company, workflow, exact warehouse set and any selected date scope. A run whose scope cannot be proved is unavailable. Keep a valid explicit choice until the user changes scope or the selected run becomes unusable. An old plan can remain visible with its original date.
- **Queue semantics.** Drafts for review form the existing authorized manager's potential queue. An overdue linked Draft uses the Claim requirement date strictly before the selected site business date. Submitted and stopped requests retain their own native states.
- **Navigation and access.** The Follow-up Material Requests entry uses the existing native destination with the allowed linked scope where supported. A role with no read access gets no link or count. Count navigation to the view or action entry. Preserve inputs and confirmations in that workflow.
- **Performance evidence.** Verify bounded paging and independent summary rendering, and capture first-summary and next-page times at UAT. Technical delivery choices and any later service-level target remain for technical planning.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find work and inspect the Planning Dashboard (Priority: P1, Phase A)

**Actor and trigger.** A planner, authorized forecast approver, or permitted operations reader opens LED Planning to decide what to review next.  
**Inputs and outputs.** Use an authorized Company, and where applicable a workflow, planning warehouse set, date range, and saved run. The dashboard returns eligible queues, a dated snapshot, and links to existing records.  
**Independent test.** Compare the eight scoped readouts against authorized source records in a test dataset with overlapping runs and different native statuses.

1. **AS-001.** Given users with different roles, when they open LED Planning, then Planning Dashboard is first and Forecasting, Planning, and Follow-up contain the destinations each may use, in the approved order. The click paths in FR-002 reach common functions within three clicks.
2. **AS-002.** Given two Companies and runs with different or partially overlapping warehouse sets, when the actor chooses a Company, workflow, and eligible warehouse scope, then the dashboard identifies exactly one valid run, shows its dates, and reconciles shortage and uncovered values to that run only.
3. **AS-003.** Given Draft, Approved, and Superseded Forecast Versions, when a permitted manager opens forecast queues, then Drafts for review and Approved availability reconcile separately. An Approved Version receives a workflow eligibility indicator only after the applicable existing checks establish coverage.
4. **AS-004.** Given certified historical days, a certified zero, unverified future history, an Approved forecast, and items with different units, when the actor selects a series and period, then historical and projected quantities reconcile separately by item and stock unit, with the cutoff, dates and unverified periods visible.
5. **AS-005.** Given repeated links to one native Material Request, a linked overdue Draft, submitted and cancelled requests, and a Claim that remains Active, when the actor refreshes Follow-up, then requests count once, show actual native status, and retain separate Claim and recommendation statuses. The attention queue follows the approved Claim rule.
6. **AS-006.** Given a restricted Company, one denied Warehouse in a pooled run, a denied Item or forecast source, or a denied linked request, when the actor opens Dashboard or a direct drill-down, then neither amounts, identity, status nor counts derived from unauthorized records are disclosed.
7. **AS-007.** Given authorized empty, missing, unavailable, loading and failed data, when a section is opened or refreshed, then its state is explicit. A verified empty result can show zero; unavailable quantities show unavailable. A native status change updates the current queue separately from the saved plan. Dashboard reads create no business documents or state changes.

### User Story 2 - Move between forecast and planning work with compatible context (Priority: P1, Phase B)

**Actor and trigger.** A Demand Planner compares methods or creates a Draft, or a Production Planner opens an Approved Version to plan materials or replenishment.  
**Inputs and outputs.** Carry permitted selections between existing destinations where the receiving workflow accepts them. The existing calculation, review, Save and Transfer actions keep their required checks.  
**Independent test.** Use source-authorized and restricted personas to follow the paths below and confirm the same management outcomes as in the current workflows.

1. **AS-008.** Given a permitted actor on MTS who needs a forecast, when they choose Generate Forecast, then the supported Generate Forecast page opens directly with compatible selections. An actor without generation rights cannot open the action by changing the route.
2. **AS-009.** Given compatible Company, items, dates and Approved Version selections, when a user moves between eligible views, then the receiving view retains applicable selections and clears incompatible or stale selections with a reason. Context cannot bypass source validation, start a new action automatically, or transfer an old preview approval.
3. **AS-010.** Given a retained evaluation with multiple methods, dates and outcomes, when the user compares it, then a chosen series controls the chart, the scored scope, exclusions and fallback are clear, and a compatible optional reference can be inspected during generation. A user may generate without an evaluation.
4. **AS-011.** Given a valid generation request, when a planner previews and then saves, then Origin, requested and full coverage, per-item quantities and method behavior are clear, and the same reviewed content is saved as a Draft through the existing signed-preview flow. Preview alone creates no Draft. A changed preview remains subject to existing validation.
5. **AS-012.** Given the same Approved Version and scoped inputs as the current workflow, when MM and MTS are used, then their results agree with existing calculations. MM shows release timing and separates request coverage from eligible supply. MTS shows replenishment decisions, receipt timing and material exceptions separately. Save and Transfer retain existing validation and approvals.

### User Story 3 - Review planning records and follow native handoff (Priority: P1, Phase C)

**Actor and trigger.** An approver, production planner, manager, or other authorized reader opens a Forecast Version, run, Claim or Production Control.  
**Inputs and outputs.** Read scope, evidence dates, operational state and related records. Consequential actions continue on their existing authorized screens.  
**Independent test.** Review a fallback Draft, a calculated MRP Run, an Active Claim and a linked native request with authorized and restricted users.

1. **AS-013.** Given a new or legacy Forecast Version, when an actor opens it, then lifecycle, forecast verification, date coverage, source and applicable fallback or legacy limitations are clear. Only authorized managers can approve a Draft, and existing fallback acknowledgment remains required.
2. **AS-014.** Given a saved MRP Run and matching Claim, when an actor opens them, then run status, calculation date, review decision, Claim state and native document status are distinguishable. Drill-down reaches the authorized forecast, recommendation or native request. Native submit and downstream actions stay in ERPNext.
3. **AS-015.** Given Work Orders and an existing hypothetical comparison, when an authorized actor opens Production Control, then execution exceptions, work-in-process and scoped capacity are visible. The hypothetical comparison has its own labeled detail view. Displayed quantities retain meaningful unit scope.
4. **AS-016.** Given a supported desktop or laptop viewport, a large authorized result and repeated refresh or navigation, when users filter, paginate, leave and return, then labels and primary actions remain usable, each section renders once, and late results from an earlier scope never replace the current view.

### Edge Cases

- No valid run, incomparable warehouse sets, a calculated run flagged invalid, preview without a saved result, or an older plan with more recently edited review metadata.
- A date range with partial forecast coverage, certified zero versus missing history, mixed stock units, and a legacy Version with unknown provenance or requested dates.
- Claim without a safely verified native link, amendment or ambiguous lineage, MR status change after the selected plan date, unreadable source or native document, and revocation while a view is open.
- A user switches scope while data is loading, refresh fails, or an existing action rejects stale inputs. Retain useful authorized data only with its original scope and date clearly marked.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: LED Planning shall present Planning Dashboard first. The Workspace and Sidebar shall group **Forecasting** (Forecast Evaluation, Generate Forecast, Forecast Versions), **Planning** (MM Planning, MTS Planning, Production Control, MRP Runs), and **Follow-up** (Replenishment Claims, Material Requests). Reuse the existing routes and authorization. Material Requests opens the authorized native list or an authorized linked record.
- **FR-002**: From LED Planning, permitted actors shall reach the dashboard and each main screen in one click, an eligible listed record in two, and an authorized Material Request linked from a run in three. Count navigation to the relevant view or action entry. Keep required input, review, validation, and confirmation steps intact.
- **FR-003**: The read-only dashboard shall separate current operational queues, certified observations and saved planning snapshots. Show Company and applicable warehouse scope, source, workflow, effective dates and retrieval time where the evidence changes. Navigation shall open existing destinations without invoking a business action.
- **FR-004**: For shortage and uncovered metrics, show one explicitly identified compatible saved run at a time. Choose from permitted, valid, Calculated runs using the selected Company, workflow, exact warehouse scope and applicable date bounds. Require a scope choice when it is ambiguous. A different or unreadable scope cannot supply fallback values.
- **FR-005**: Provide the eight readouts defined by BR-001–BR-008. Each number, chart, and queue shall reconcile to its eligible rows and lead to an authorized list, view or record. Use existing quantities and precision. Preserve identities for counts, and aggregate quantities only within compatible, labeled units and meaningful business scope.
- **FR-006**: Enforce existing actor, Company, Item, Warehouse, source-record, and target-document permissions before selecting, aggregating, displaying or opening data. A partially unauthorized pooled run is unavailable. Suppress restricted identities, counts, quantities and statuses, including on direct routes and after scope changes. The dashboard grants no access or action rights.
- **FR-007**: Distinguish loading, authorized empty, unavailable and error states. Use a verified zero only when the authorized source and selected scope substantiate it. Give the actor a relevant retry or scope correction when appropriate, without identifying restricted records.
- **FR-008**: Display proposals, claims, Draft and submitted Material Requests, committed supply and received stock as separate evidence. Display actual native document status where authorized. Label dated coverage separately from the current native state.
- **FR-009**: MTS Generate Forecast shall open the supported generation page for permitted actors. MM shall allow direct entry to the materials view when launched for that purpose. MTS Company, item and warehouse picking shall use the same guided selection conventions as MM.
- **FR-010**: When navigating, carry only compatible, authorized Company, Item, date, warehouse and Forecast Version choices. Apply the receiving workflow's existing validation. Explain incompatible or stale choices and require the actor to reselect or recalculate where the existing rule requires it.
- **FR-011**: Forecast Evaluation shall lead with comparison scope, certified cutoff and decision-relevant metrics. Users shall choose the relevant item/method/period series explicitly, inspect effective method, fallback and exclusions, and access authorized saved results or continue to Generate Forecast with compatible context.
- **FR-012**: Generate Forecast shall distinguish Origin, requested dates and full usable coverage, show quantities with stock UOM and make permitted optional evaluation choices distinguishable by business facts. Preview, recalculation and Save shall retain their current state and authority rules.
- **FR-013**: MM Planning shall show effective Planning Date, display period, warehouse scope, due/overdue or Needs Review lines, eligible supply and separate request coverage. Existing calculation, recommendation review and Purchase MR Draft handoff shall remain available to their authorized roles.
- **FR-014**: MTS Planning shall separate finished-goods inventory decisions, replenishment schedule and material exceptions. Label Decision Ready as the replenishment decision state and show required receipts. Existing calculation, snapshot checks and Transfer to MRP shall retain their behavior.
- **FR-015**: Forecast Version shall surface lifecycle, verification, coverage, method/fallback, source and permitted next actions. Existing Draft, Approved and Superseded behavior, legacy protections, manager approval and acknowledgment remain in force.
- **FR-016**: Production Control shall foreground actual Work Order and material exceptions, WIP and scoped capacity. Present the existing hypothetical comparison as separate labeled detail. Use item and stock unit wherever quantities would otherwise combine unlike measures.
- **FR-017**: MRP Runs shall show workflow, effective dates, source and warehouse scope, recommendation review, scoped shortages and linked requests. Distinguish Draft or Calculated run state from recommendation and native request states.
- **FR-018**: Replenishment Claims shall show purpose, obligation date, item, warehouse, coverage quantity/unit, Claim state and authorized run or request links. Follow-up shall show linked native status independently and preserve the MR Draft handoff. Downstream documents may be viewed through authorized links where the relationship is verified.
- **FR-019**: Affected views shall present persistent labels, consistent native selection patterns, meaningful dates and units, identifiable business actions and readable validation. Keep technical diagnostics, private identifiers, signatures, hashes, tokens and raw JSON out of normal business views. Present supporting details progressively and preserve existing audit evidence and access controls.
- **FR-020**: Affected views shall paginate large results, render only one active copy of each component, preserve current selection during refresh, and keep core decisions and actions usable on desktop and laptop. Optional charts and details shall load independently of the first actionable summary. Verify observable timing and paging against representative authorized data.
- **FR-021**: Preserve all approved forecasting, MRP, MTS, allocation, production-control, approval and native transaction rules. Preserve installed native core, accepted Feature 01 behavior, BPMN process logic, existing role grants, and frozen research. Any later regression scope shall follow actual changed dependencies.

### Business Rules and Process Impacts

| Rule ID | Source and eligible inputs | Calculation or decision | Output, scope and drill-down |
|---|---|---|---|
| BR-001 | Readable LED Forecast Versions in Draft for one Company, restricted to authorized Manufacturing/System Manager approvers with applicable record and source access. | Count distinct Draft Versions in the indicated origin or creation range, when applied. Draft is a potential review item. Existing approval decides eligibility. | **Forecast Drafts for review** → filtered Version list and Draft. Current record status. |
| BR-002 | Readable Approved Versions for one Company, with eligible items and actual covered dates where known. | Count distinct Approved Versions. If a workflow and target window are selected, indicate availability for that workflow only when its existing coverage, scope and stale-origin checks confirm it. Keep unknown legacy metadata unavailable. | **Approved Forecast availability** → Approved list and Version. Keep creation and forecast dates distinct. |
| BR-003 | Verified Sales Order Item stock quantities by order transaction date and certified dataset/day, plus daily rows from one readable Approved Version. | Roll up each authorized item in its stock UOM by selected day, week or month. Historical values stop at the certified cutoff. Projection uses actual Version coverage. Label partial periods and show overlapping dates as separate series. | **Historical Demand and Forecast Outlook** → Evaluation and Version or Demand Forecast. Identify Company, item, cutoff, Origin, period grain and units. Synthetic ordered history and projections describe demand for planning. |
| BR-004 | Eligible requirement rows in the selected valid Calculated run for the required-date window. | Count distinct shortage rows with positive net quantity after allocated eligible supply. Apply the saved MM root-demand display scope where applicable. Explain gross, allocated, net and late-supply flags in detail, by item and stock UOM. | **Material Shortage lines** → chosen run detail or MM purchase schedule. Shows a dated calculation. Do not add counts to BR-005. |
| BR-005 | Existing Purchase recommendations and request coverage for the selected run. | Count distinct purchase lines with positive outstanding quantity after assigned request coverage, using the existing MM/MTS result. Use MTS recommendation quantity only if the result establishes no assigned coverage. Keep blocked and actionable lines separate. Show finished-goods proposals separately from component shortages. | **Uncovered Requirements** → exact recommendation or MTS decision. Show required/release date, item, stock UOM and snapshot date. Incomplete coverage evidence is unavailable. |
| BR-006 | Authorized Active Claims with verified, readable linked native requests in the same Company, warehouse, item, action and obligation. | Count distinct Claims linked to Draft requests whose Claim requirement date is strictly earlier than the selected site business date. Where verified, show a stopped or cancelled native link as a separate review reason. Ambiguous links and amendments establish no verified coverage or overdue Draft count. | **Replenishment Claims requiring attention** → Claim and MR, showing obligation date and distinct Claim and request states. |
| BR-007 | Material Requests linked through authorized Claim and MRP Run evidence, restricted by native record permissions. | Count each native request once even if several references lead to it. Group by actual native request type and status, including document lifecycle. Read current status without rewriting the saved run. | **Linked Material Requests and actual statuses** → native request and independently authorized, proven downstream links. Show relevant warehouses, dates and source run. |
| BR-008 | Permitted, valid Calculated runs in one Company, workflow and exact planning warehouse scope. | For the compatible selected scope and any date bounds, default to latest effective planning date, then most recently created, with stable ordering for any ties. Preserve an explicit valid choice. Show effective and saved dates, scope, forecast source and applicable window/horizon. | **Latest planning result and effective dates** → selected MRP Run. Empty or unavailable when no compatible result is usable. |

**Source and document lineage.** Certified History and Approved Forecast → MM/MTS or existing approved demand → Calculated MRP Run → recommendation review → Claim and native MR Draft. Readable native states can be shown beside the plan with their own dates. Counts use distinct records or rows in the defined scope. Planning request coverage, committed supply and physical receipts have different sources.

**Authorization and approval.** Use the current role and source/target scope rules for all routes, selectors, rows and totals. Dashboard links take the user to existing actions. Demand Planners retain preview and Draft Save, authorized managers retain forecast approval, and existing recommendation review and draft creation roles remain in force. [Role rules](../../docs/ROLE_PERMISSIONS.md)

**Native ERPNext boundary.** Feature 02 displays authorized links and statuses for existing records. The integrated planning process hands off a Material Request Draft. ERPNext owns native submit, purchasing, manufacture, receipts and ledger posting. [Integrated planning](../../INTEGRATED/02_INTEGRATED_FORECAST_TO_MR_DRAFT.bpmn) · [Native handoff](../../INTEGRATED/03_INTEGRATED_TO_NATIVE_REFERENCE_ONLY.bpmn)

**Lifecycle and change history.** Saved snapshots retain their effective dates when native records change. Existing draft, approval, retry, stale-result, and authorization checks govern workflow actions. A refreshed dashboard is a new read. It must not amend snapshots, change native or custom status, or reconcile Claims through a write.

### Key Entities *(include if feature involves data)*

- **Existing forecast records** include LED Historical Demand Dataset and Day Evidence, native Sales Orders and their items, LED Forecast Evaluation, and LED Forecast Version.
- **Existing planning records** include LED MRP Run, its effective scope, requirements, recommendations and review decisions, LED Replenishment Claim and applicable allocation evidence.
- **Existing execution records** include native Material Request and permitted linked purchasing, manufacturing and stock documents. Production Control reads Work Orders, Job Cards and their existing authorized execution and capacity evidence.
- **Dashboard scope** is the selected, permitted Company, workflow, exact warehouse set, date window, and one compatible run or explicit Approved Version where applicable. A selection changes the view without changing records.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every common entry in FR-002 meets its one-, two- or three-click budget for a permitted persona in an authorized Desk.
- **SC-002**: All eight readouts match source-derived expected values in a controlled UAT scenario with at least two overlapping runs and repeat links to one native request. Quantity comparisons use existing source precision. No row from a second run contributes to BR-004 or BR-005.
- **SC-003**: Across denied Company, Warehouse, Item, source-record and target-record scenarios, zero restricted quantities, statuses or identities appear in lists, counts, charts, errors or navigated views.
- **SC-004**: In test scenarios with a certified zero, an empty queue, unavailable data, a failed read, an invalid or older run, and a changed native request, each shows the defined state and effective date. The dashboard changes zero business records.
- **SC-005**: Authorized MM, MTS and forecast workflows on the same inputs preserve existing results, status transitions and confirmations. A representative forecast review and request follow-up reach the same approved business outcome with the redesigned navigation.
- **SC-006**: On representative desktop and laptop viewports, a result spanning at least two pages shows one visible set of summary, controls and chart after three refresh/return cycles. On a scope change during loading, every displayed result belongs to the current scope. The first actionable summary is available independently of deferred chart/details, and opening or paging a result does not render all rows. Record first-summary and next-page elapsed times on the approved UAT environment with scope and data size.
- **SC-007**: UAT exercises each delivery phase and all affected screens. Record observed routes, primary actions, readable labels, units, authorized links and desktop/laptop behavior against the project UI/UX Definition of Done.

## Assumptions and Limitations

- **Mandatory Phase A** delivers navigation, Workspace and Sidebar, the central dashboard and authorized operational queues. **Phase B** improves MM, MTS, Forecast Evaluation and Generate Forecast, with compatible context between existing routes. **Phase C** improves Forecast Version, Production Control, MRP Runs, Replenishment Claims, and shared presentation across phases.
- Site business date provides a default for current queue comparisons. The existing permitted Company preference is usable when valid. Workflow and warehouse scope become explicit if no unique compatible selection is available. These are specification defaults for owner review.
- Role-based behavior is tested with permitted and restricted personas on an authorized environment. Device sizes, representative data fixtures and observed response times are verified during planning and UAT. There is no fixed latency SLA at this gate.
- Live Desk visual, responsive, role visibility and navigation tests remain pending implementation and UAT. Source inspection provides the present baseline. Retain accepted Feature 01 evidence and rerun only tests for actual affected dependencies.
- The three discovery files are local workspace references under the existing Git ignore policy. This specification contains the complete required behavior and eight KPI rules for downstream use.

## Business Approval

**Owner decision**: Approved on 2026-12-05 UTC. Technical planning is authorized and technical design approval remains pending.  
**Approval evidence**: The owner approved this specification, including the eight KPI definitions, permission and snapshot boundaries, and mandatory Phases A–C, in the Feature 02 Business Approval and Technical Planning instruction.

> I approve the Feature 02 business requirements in `specs/002-planning-experience-dashboard/spec.md`, including the eight KPI definitions, permission and snapshot boundaries, and mandatory Phases A–C. I authorize proceeding to technical planning under Spec Kit.
