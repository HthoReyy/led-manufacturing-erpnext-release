# LED Manufacturing ERPNext Constitution

## Core Principles

### I. Business Value, Scope and End-to-End Integrity

- Every proposed feature MUST identify a concrete problem and the business, integration,
  academic, or technical value it provides. Its scope MUST be feasible and bounded, with measurable
  success criteria and a proportionate verification plan. A feature specification MUST state
  actors, triggers, inputs, outputs, business rules, lifecycle states, exceptions, and effects on
  upstream and downstream processes.
- Approved business processes MUST be preserved unless a business owner explicitly approves a
  change. The project MUST retain an independently executable ERPNext native baseline for
  comparison with integrated behavior.
- Requirements and evidence MUST distinguish implemented behavior, documented requirements,
  assumptions, limitations, and proposed capabilities. Teams MUST NOT claim an unverified process
  or integration as complete.
- The original thesis outline is a reference and historical academic commitment, not a permanent
  product-development boundary. Justified capabilities beyond it MAY be proposed without a fixed
  numerical cap. Each feature and significant business-process change MUST receive explicit owner
  scope and business approval; scope expansion MUST NOT be inferred from this permission.
  Speculative features and screens without measurable value MUST NOT be added. Work MUST NOT be
  split into screens, endpoints, or tasks to evade scope or approval review.

Rationale: Product development should deliver measurable value through coherent, feasible changes
while preserving approved processes, individual owner decisions, and verifiable evidence.

### II. Native ERP Authority and Architectural Boundaries

- ERPNext native documents MUST remain authoritative for operational transactions and inventory
  posting. The custom app MUST use native business objects and supported controllers or APIs where
  appropriate; it MUST NOT modify Frappe or ERPNext core code.
- Custom code MUST NOT directly manipulate Bin, Stock Ledger Entry, General Ledger, or other native
  posting internals. Posting and document lifecycle transitions MUST run through authorized native
  document behavior.
- Planning engines, ERPNext adapters, business services, persistence, and presentation MUST have
  explicit boundaries. Implementations SHOULD reuse existing logic before adding abstractions;
  any new abstraction MUST have a documented responsibility.
- Every claimed downstream integration MUST name its handoff boundary and provide implementation
  and verification evidence. A planning recommendation or draft MUST NOT be described as a posted
  transaction or completed downstream process.

Rationale: Native document authority protects accounting and stock integrity while explicit
boundaries keep planning logic testable.

### III. Planning Correctness, Traceability and Safety

- Planning rules MUST account for each applicable factor: company and warehouse scope, stock UOM and precision,
  BOM structure and version, lead times and dates, document status, open quantities, reservations,
  and available supply. Any excluded factor MUST be identified and justified in the feature's
  acceptance criteria or limitations.
- Calculations MUST prevent double counting of demand, on-hand stock, receipts, requests, and
  allocated supply across competing operational obligations. Independent hypothetical scenarios
  MAY evaluate the same source snapshot without creating operational allocations. Calculations
  MUST distinguish planning proposals, request coverage, committed supply,
  and physical inventory in both data and user-facing decisions.
- State-changing planning flows MUST address stale snapshots, concurrent execution, duplicate
  requests, retries, and transaction consistency wherever those conditions can change the outcome.
  They MUST either reject unsafe state or reconcile it through a documented rule.
- The system MUST preserve traceable links from source inputs through recommendations and human
  decisions to generated native documents and observed execution outcomes. Recommendations MUST
  remain distinguishable from authorized operational transactions. For approved production-control
  work, traceability MUST cover shortage quantity and date, affected finished goods, production
  orders and customer orders where linked, and the history of planning changes. Material readiness,
  production priority, progress, partial completion, and the principal-operation capacity limit
  MUST be treated as business decision inputs. Proposed shortage or overload adjustments MUST show
  their expected effects before an authorized user chooses an action. These obligations describe
  future system-level acceptance scope where applicable to an approved feature; they do not
  assert that the capabilities are implemented or authorize development. Observed native execution
  outcomes MUST inform subsequent planning when they change available demand or supply.
- Numerical calculations and critical business rules MUST have explicit acceptance criteria,
  including boundary and exception cases.

Rationale: Reproducible quantities and decision lineage are necessary to avoid duplicate supply
and to explain a planner's recommendation.

### IV. Authorization and Human Approval

- Backend services MUST enforce role-based authorization and separation of duties. They MUST
  validate permissions on source and target documents and the user's company and warehouse scope;
  UI visibility alone MUST NOT authorize an action. Permission bypasses MUST NOT be introduced
  merely to make a workflow succeed.
- Consequential business decisions MUST retain an identified human approver. Native operational
  documents MUST NOT be automatically submitted, cancelled, or amended without an explicitly
  approved requirement and corresponding authorization design.
- Feature requirements MUST receive business approval before planning is finalized. Designs MUST
  receive approval before implementation. Reviewer-owned checklist items MUST be marked complete
  only by their reviewer; automation MUST NOT approve them.
- Site reset, transactional demo seeding, unauthorized migration, and Git push or merge MUST NOT
  occur without explicit authorization. Tests that post inventory MUST run only in an explicitly
  confirmed isolated test environment.

Rationale: The project's planning recommendations influence purchasing and production, so
authorization and human decision points are part of business correctness.

### V. Verification and Reproducible Evidence

- Behavioral changes MUST have automated tests appropriate to their impact. Numerical rules MUST
  have unit cases; document handoffs MUST have integration cases; authorization changes MUST have
  permission-negative cases; affected existing behavior MUST have regression coverage; and
  cross-process claims MUST have end-to-end evidence.
- Every verification record MUST identify commands, pass/fail/skip counts, execution conditions,
  and checks not run. Requirements MUST be traceable to business rules, implementation tasks, and
  tests. A passing Spec Kit convergence check alone MUST NOT establish completion.
- Frozen research sources, manifests, and existing EXP-01/02/03 results MUST be preserved.
  Certified historical demand, evidence, and authorization boundaries MUST also be preserved;
  product-feature approval MUST NOT authorize their rewrite, reimport, or cutoff changes. New
  experiments MUST record versioned inputs, fixed configurations, reproducible seeds where
  applicable, and source commits. Compared methods MUST use equivalent conditions and prevent
  data leakage. Rolling-horizon evaluation MUST use only information available at each simulated
  decision period. Evaluation of forecast inputs MUST compare unreconciled and reconciled
  forecasts under equivalent planning and production-control rules and report adverse or unchanged
  results as well as improvements. Operational planning runs MAY use an approved input without
  requiring reconciliation. Existing valid experiments MUST be reviewed before any rerun is
  requested; this constitution does not mandate rerunning them.
- Reports MUST distinguish forecast accuracy from operational decision quality. Results MUST NOT
  be fabricated, and simulation alone MUST NOT be claimed as proven real-world effectiveness.
  Evaluation MUST report applicable shortage quantity and duration, inventory, on-time order
  completion, urgent interventions, and plan stability, with explicit definitions and conditions.

Rationale: Verifiable behavior and reproducible research are required for both safe ERP operation
and defensible thesis conclusions.

## Project Constraints

The existing system uses Frappe v16 and ERPNext v16. `custom_apps/led_planning` is the sole
project-specific custom app. Future work MUST identify its approved product scope and applicable
NATIVE and INTEGRATED process models. The original thesis outline MUST be consulted when academic
commitments or research claims are affected; differences from it MUST be recorded as scope context,
not treated as an automatic product veto. Changes to approved business processes and unresolved
process-authority conflicts MUST receive explicit owner approval. The native baseline MUST remain
a separate comparison path, even when the custom app is installed on the same site.

The approved outline covers time-phased multi-level MRP; shared-component allocation; shortage
lineage; production material readiness, priority, progress, and partial completion; one principal
operation's capacity; evaluation of additional procurement, reprioritization, and lot splitting;
planning history; and controlled rolling-horizon and forecast-input experiments. These remain
historical academic commitments, not requirements imposed on every product feature, claims of
current implementation, or authorization to start feature design. Advanced accounting, human
resources, payroll, equipment maintenance, multi-plant management, detailed machine or worker
scheduling, and plant-wide global optimization were excluded from that academic scope. Its
controlled evaluation context is one simulated facility, roughly three to five finished products,
and a three-level BOM. Those exclusions and evaluation bounds MUST NOT be presented as permanent
product limits or silently expanded research claims. A product feature outside them requires its
own justified scope, feasible implementation bounds, measurable acceptance, and owner approval.

Operational commands, local site names, deployment steps, and developer setup instructions belong
in project operations guidance rather than this constitution.

## Development Workflow and Definition of Done

Initial project setup is accepted. The following workflow applies to future business changes only
after the human project owner gives an explicit subsequent instruction. Accepted setup alone MUST
NOT advance into business analysis, functional design, or implementation.

Substantial changes MUST follow this sequence:

1. AS-IS Audit and Gap Analysis: document current behavior, evidence, and process gaps.
2. Scope Approval: obtain explicit approval for the proposed business scope.
3. Specify, then Clarify: produce testable requirements and resolve material ambiguity.
4. Business Approval Gate: obtain human approval of feature requirements; work MUST stop at this
   gate until approval is recorded.
5. Plan, Checklist, Tasks, then Analyze: develop the design, leave reviewer-owned checklist
   decisions to reviewers, map work and tests, and check cross-artifact consistency.
6. Design Approval Gate: obtain human approval of architecture and implementation approach; work
   MUST stop at this gate until approval is recorded.
7. Implement, then Converge: build and reconcile implementation with approved artifacts.
8. Acceptance and Evidence Review: obtain human review of the business scenarios and evidence.

Automation MUST NOT infer or grant either approval gate from successful artifact generation or
elapsed time. Small bug fixes MAY use a proportionate sequence of reproduction, root-cause
analysis, minimal correction, regression testing, and evidence recording when they do not change
approved scope or process; a fix that does change either MUST return to the full workflow.

A change is Done only when approved requirements and the implementation plan agree; business
behavior and architectural boundaries are correct; authorization and data safety are verified;
appropriate tests have run with recorded evidence; upstream and downstream effects are checked;
affected documentation and BPMN are updated; a representative business scenario is demonstrable;
and remaining limitations are explicit. Unexecuted checks or pending approvals MUST be reported,
and completion MUST NOT be claimed while a required gate remains open.

## Governance

This constitution governs project specifications, plans, tasks, implementation, experiments, and
acceptance reviews. Each substantial change review MUST check compliance with all five principles
and record exceptions, evidence gaps, and any proposed remediation. A conflict with this
constitution MUST be escalated for human amendment approval; convenience is not an exception.

An amendment MUST document the proposed text, rationale, affected artifacts, migration or
reconciliation steps, and approval by the project's authorized human reviewers. Amendments MUST
not silently rewrite approved business scope or retroactively relabel experimental evidence.
After approval, update dependent guidance and review affected open features for compliance.

The owner-approved scope-authority amendment to version 2.0.0 supersedes the thesis-first product
priority and the two-capability limit. It does not retroactively change accepted Feature 01/02
contracts, approved BPMN, research conditions, or their acceptance evidence. Record its owner
approval reference before applying it.

**Scope-authority amendment approval**: Owner authorization "Accelerated Development — Governance Approval & Feature 003", 2026-12-15; attachment e69bfcb7-eb10-4158-85ac-25afb0367e5d

Versioning follows semantic versioning: MAJOR for incompatible governance changes or removed or
redefined principles; MINOR for new principles or materially expanded obligations; PATCH for
clarifications without changed obligations. Version 1.0.0 was ratified by the human project owner
on 2026-11-30.

**Version**: 2.0.0 | **Ratified**: 2026-11-30 by the human project owner | **Last Amended**: 2026-12-15
