# Approved business processes and implementation map

Updated from source on 2026-12-19. BPMN expresses approved process intent; source
inspection establishes implementation paths; cited test reports establish their
historical execution conditions. No new business interpretation is approved here.

| MM/PP process | Custom implementation and user decision | ERPNext/native boundary and evidence |
|---|---|---|
| Forecast input | Restricted certified Sales Order history → Generate Forecast → reviewed Draft → explicit manager approval. A Version retains a single method and complete daily coverage. | Native Sales Orders/Items supply actual certified Stock UOM history; future staging stays private. Feature 001 acceptance and Feature 004 completion. |
| Forecast Evaluation | Existing page retains common historical comparisons. Feature 004 derives per-Item advice with ties/exclusions, exact lead/target profile and manual alternative. Advice is not approval. | No Sales Forecast/MPS submission or procurement. `services/forecast_evaluation.py`, `engine/forecast_recommendation.py`. |
| Material Planning (MM) | Demand & Material Planning, technical route `demand-forecast-explorer`, converts Approved daily demand, consumes confirmed commitments, allocates dated supply/coverage, saves Calculated Run and supports purchase review. | Current Company/Warehouse/Item/BOM, Bin, reservation, demand and receipt sources; releases Purchase drafts only under the release coordinator. `adapters/material_planning.py`. |
| Make-to-Stock (MTS) | MTS Inventory Planning reads Approved forecast and live supply/obligations, computes protection/reorder need and creates a digest-checked MRP run. Explicit stale-origin choice remains. | Claims/allocations track coverage without double-counting physical supply; supported Purchase/Manufacture handoff is Draft only. `adapters/mts.py`, `engine/mts_time_phased.py`. |
| Multi-level timed MRP | LED MRP Run calculates requirements/recommendations/shortages with dated BOM explosion, shared-component allocation and lineage. Generic and Linked modes remain available for their own analysis. | Native snapshot/BOM adapters read operational state; Calculated status grants no operational creation. `engine/timed.py`, `engine/explosion.py`, run controller. |
| Operational Release | Explicit activation/review binds one Company revision and exact current obligation; permission-scoped retries; controlled new Draft+Claim issuance only after fresh proof. | Feature 003 adds release/fencing to the older integrated diagrams. Disabled profile refuses creating actions. Native MR stays Draft. Feature 003 acceptance and partial staging qualification. |
| Procurement | Purchase schedule, shortage/coverage information and controlled Purchase MR Draft support the purchasing decision. | Native human flow: submit MR → RFQ/Supplier Quotation → PO → Purchase Receipt. Financial/procurement intelligence beyond current capabilities is proposed Feature 005. |
| Production Control | Read current native WO/Job Card/Stock Entry state, material readiness, progress and capacity; compare priority/split scenarios at one selected Workstation. | Custom comparison does not edit priorities, reschedule or post work. Native Manager/Shop Floor/Warehouse roles carry out WO, Job Card, transfer and Manufacture lifecycle. `adapters/execution.py`, `engine/capacity_schedule.py`. |
| Replanning | Read new actual supply/completion, reconcile purchase/manufacturing obligations and allocations, calculate a new run, then obtain new review. Authority succession requires terminal old obligations. | No automatic rolling release, unproven submitted-source delta or nonterminal carry-forward. Research rolling simulation is separate; Advanced Production Control/Rolling Replanning remain proposed. |

| Production cost (Feature 009) | Standard, recorded value, differences and missing data of one Work Order. Read only; a second person approves each standard. | Native Stock Ledger, Job Card and BOM values. Not a complete actual cost. `adapters/production_cost.py`. |

The executed journey as a draft diagram, not approved: [BPMN 05](../../specs/integration-001-009/bpmn-draft/README.md). The rows above on Procurement, Production Control and Replanning describe the state before Features 005 to 008. The executed journey of Features 001 to 009,
with its stored and inferred links, is in [integration 001 to 009](../../specs/integration-001-009/evidence.md).

Source symbols and corresponding tests are mapped in [Code navigation](CODE_NAVIGATION.md).
[MM/PP guide](../MM_PP_PLANNING.md) describes business actions; [role guidance](../ROLE_PERMISSIONS.md)
and backend predicates jointly define permitted actors.

## Approved BPMN and evidence reconciliation

| Model (actual repository path) | Meaning and current evidence limit |
|---|---|
| `NATIVE/01_NATIVE_OVERVIEW.bpmn` | Native master setup, Sales Order, Production Plan, MR, buying/receiving and manufacture overview. |
| `NATIVE/02_NATIVE_SALES_ORDER_TO_FINISHED_GOODS.bpmn` | Native detailed order-to-finished-goods chain, draft Job Card then authorized submission, stock transfer/Manufacture. |
| `NATIVE/03_NATIVE_SALES_FORECAST_LIMIT.bpmn` | Native Sales Forecast submission did not create Production Plan in the documented baseline; tested role lacked MPS Create. Do not equate it with LED Forecast Version. |
| `INTEGRATED/01_INTEGRATED_OVERVIEW.bpmn` | Approved custom Forecast/MTS/MRP, human review and native Draft/Claim handoff. |
| `INTEGRATED/02_INTEGRATED_FORECAST_TO_MR_DRAFT.bpmn` | Evaluation, per-Item recommendation, explicit manual or recommended choice, exact date range, Draft/approval, then the Draft/Claim boundary and exact reuse. Later release authority/fence is in Feature 003 contracts and code. |
| `INTEGRATED/03_INTEGRATED_TO_NATIVE_REFERENCE_ONLY.bpmn` | Native/manual continuation reference; not custom automated procurement/manufacture. |

Historical P0-06 verified the native chain separately on `led-e2e-test.localhost`
with rollback. Later Feature 003 qualification exercised a native continuation on
isolated copies, including receipt/production and terminal replanning; this is
stronger bounded evidence than the November report, not evidence of main deployment
or an automated downstream custom chain. [Staging qualification](../../specs/003-planning-integrity-execution-readiness/staging-qualification.md).

**Resolved for Feature 004 (2026-12-19, owner instruction):** INTEGRATED 01 and 02
now show evaluation, recommendation, explicit choice and exact dates. No approved
step was removed; NATIVE diagrams and INTEGRATED 03 are unchanged. The updated
diagrams await owner review with the Feature 004 acceptance packet.

**Recorded discrepancy, left unresolved:** the integrated BPMN does not encode
the later Feature 003 Company release/revision/fence requirements. The downstream reference model and older generic Draft
narratives can suggest broader automation/availability than current controlled
source supports. Use approved feature contracts plus source to describe observed
behavior, keep the diagram's original authority intact and ask the owner/academic
reviewer to reconcile business-model presentation before claiming full BPMN coverage.
No BPMN or business rule was changed by the handover itself; the later Feature 004
update above was made under a separate owner instruction.
