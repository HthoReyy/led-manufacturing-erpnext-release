# Tasks: Intelligent Procurement & Cash Flow Planning

**Input**: Approved [spec.md](spec.md); proposed [plan.md](plan.md), [data-model.md](data-model.md), [contracts](contracts/procurement-planning.md), [quickstart.md](quickstart.md)
**Business approval evidence**: [business-approval.md](business-approval.md)
**Design approval**: Approved 2026-12-19 with conditions ([technical-approval.md](technical-approval.md)). It authorizes T001 to T043, and site work on one new isolated site only.
**Tests**: Required for every behavior change; written with or before the code they check.

They do not authorize deployment, work on protected sites, production permissions, commit, push or merge.

`APP` = `custom_apps/led_planning/led_planning`. [P] = independent files, can run in parallel.

## Phase 1: Preconditions

- [x] T001 Record design approval, HEAD and status; run the site-free baseline before any change and save counts. [SC-006]
- [x] T002 Re-check that every reused function in plan.md "Reuse" still exists with the same arguments. [FR-001, BR-008]
- [x] T003 Confirm which environments and grants are authorized; list what is not. [FR-022]

### Corrections required by the design approval

Documents are corrected first (T038). Each behavior is then built inside the story that owns it.

- [x] T038 Update spec, scenarios, acceptance, data model, contracts, tasks and traceability for order rule scope, quantity stages, advances, projected lines and permissions. Depends on T001. [FR-017, FR-022, BR-010, BR-014, BR-015; AC-47–AC-52]

## Phase 2: Foundation

- [x] T004 [P] Create `APP/led_planning/doctype/led_procurement_proposal/` with fields, levels, indexes and Read-only rights. [FR-011, FR-012; data-model.md LED Procurement Proposal.root_proposal, revision, company, purchase_warehouse, item_code, stock_uom, source_run, forecast_version, first_required_date, last_required_date, required_qty, requirement_digest, state, freshness, checked_at, checked_by, approved_at, closed_at, delivery_fit, open_qty, open_from, release_fit, requirement_json, supplier, order_qty, excess_qty, first_order_date, alternatives_json, history_json, currency, net_amount, gross_amount, pricing_json, decision_json]
- [x] T005 [P] Create `APP/led_planning/doctype/led_supplier_order_rule/` with validation of UOM, period overlap, evidence and fixed fields. [FR-008, BR-011; data-model.md LED Supplier Order Rule.company, supplier, item_code, uom, minimum_qty, packing_multiple, evidence_type, evidence_reference, attachment, valid_from, valid_upto, recorded_by, recorded_at, disabled]
- [x] T006 Create `APP/services/procurement_proposal.py` with service-only writes, rights and Company scope; connect both DocTypes in `APP/hooks.py`. Depends on T004, T005. [FR-016, FR-022]
- [x] T007 Extend `APP/tools/rbac.py` with a separate counted group for the approved rows. Depends on T004, T005. [FR-022]
- [x] T008 Create `APP/tests/test_procurement_proposal.py`: direct insert, save, delete, share and import refused; other Company hidden; rule validation; verifier accepts only approved rows. Depends on T006, T007. [FR-016, FR-022, BR-002; AC-35, AC-36]

## Phase 3: User Story 1 - See what to buy, how much and when (P1)

**Goal**: A planner hands over one consolidated requirement per Item.
**Independent Test**: S1 requirement is 1,930 with six source rows; no native document changes.

- [x] T009 [P] [US1] Create `APP/tests/test_procurement_engine.py` with consolidation cases: window, blocked rows, past rows, two warehouses refused, new Forecast Version, sum equals rows. [FR-001, FR-002, FR-004, BR-001; AC-01, AC-02, AC-19; SC-001]
- [x] T010 [US1] Create `APP/engine/procurement.py` with consolidation and requirement digest. Depends on T009. [FR-001, FR-002, FR-004, BR-001]
- [x] T011 [US1] Add requirement reading, hand-over and refresh to `APP/services/procurement_proposal.py`; create `APP/adapters/procurement_planning.py` with `get_requirements`, `hand_over`, `refresh_requirement`, `list_proposals`, `get_proposal`. Add integration cases to `test_procurement_proposal.py`. Depends on T006, T010. [FR-001–FR-004, FR-013, FR-022, BR-006; AC-01, AC-18, AC-34]
- [x] T012 [US1] Create page `APP/led_planning/page/procurement_payment_planning/` with view Purchase Requirements; add the button in `demand_forecast_explorer.js` and the Workspace shortcut; create `APP/tests/test_procurement_planning_ui.js`. Depends on T011. [FR-003, FR-023; AC-38]

## Phase 4: User Story 2 - Compare suppliers and deliveries (P1)

**Goal**: The officer sees complete, explained alternatives.
**Independent Test**: S1, S1b, S2 and S3 give the stated figures.

- [x] T013 [US2] Add quantity, order grouping, daily shortage, delay, ranking, tie, tax warning and release-fit cases to `APP/tests/test_procurement_engine.py`. Depends on T009. [FR-005–FR-007, FR-009, FR-015, BR-002–BR-005, BR-011; AC-03–AC-11, AC-23, AC-39, AC-40; SC-003, SC-004]
- [x] T014 [US2] Add these calculations and the explanation to `APP/engine/procurement.py`. Depends on T010, T013. [FR-005–FR-007, FR-009, FR-015, BR-002–BR-005, BR-011]
- [x] T015 [US2] Create `APP/adapters/procurement_sources.py` with supplier status, price, lead time, minimum, packing, terms and delivery history by precedence, using the user's native rights. Create `APP/tests/test_procurement_sources.py` with expired, missing, several and foreign-currency sources. Depends on T005. [FR-008, FR-010, BR-005; AC-08, AC-12, AC-13, AC-41]
- [x] T016 [US2] Add `get_supplier_sources` and `save_alternatives`; calculate on the server; store prices only at level 1. Add cases to `test_procurement_proposal.py`, including planned advance and planner without prices. Depends on T011, T014, T015. [FR-005, FR-008, FR-011, BR-012; AC-41, AC-45]
- [x] T017 [US2] Add view Supplier Comparison with five answers, shortages and evidence on request; extend the Node test. Depends on T012, T016. [FR-007–FR-010, FR-015, FR-023, FR-024; AC-38, AC-39]
- [x] T039 [US2] Scope LED Supplier Order Rule, its attachment and its selection by Company in the DocType, `APP/hooks.py` and `APP/adapters/procurement_sources.py`; add cases to `test_procurement_sources.py`. Depends on T005, T015. [FR-008, FR-022, BR-005; AC-47]

## Phase 5: User Story 3 - Decide and approve (P1)

**Goal**: A second person approves a current, unique decision.
**Independent Test**: S4 and S5 behave as stated; approval changes no native document.

- [x] T018 [US3] Add lifecycle cases to `test_procurement_proposal.py`: reasons, stale, same-day rule, expired source, blocked supplier, self-approval by every role, retry, competing approval, replacement, withdrawal, revision. Depends on T016. [FR-011–FR-014, FR-022, BR-006, BR-007; AC-14–AC-22, AC-46]
- [x] T019 [US3] Add submit, decide, withdraw, cancel and revise with lock, recalculation and evidence check to `APP/services/procurement_proposal.py` and endpoints. Depends on T016, T018. [FR-011–FR-014, FR-016, BR-006, BR-007]
- [x] T020 [US3] Add decision actions, differences, history and the "nothing has been ordered" message to the page; extend the Node test. Depends on T017, T019. [FR-012, FR-013, FR-015, FR-024; AC-14, AC-15, AC-22; SC-007]

## Phase 6: User Story 5 - Follow native execution (P2)

Placed before User Story 4 because Projected needs the linked quantity.

**Goal**: An approved proposal shows exactly what was released, ordered and received.
**Independent Test**: S6 shows 300 of 455 linked; an unlinked PO is not linked.

- [x] T021 [US5] Add linkage cases to `test_procurement_proposal.py`: partial, full, unlinked, amended, closed, over-ordered, other supplier, cancelled, replaced proposal, own documents added back. Depends on T018. [FR-020, FR-021, BR-001, BR-008, BR-013; AC-24–AC-26, AC-42, AC-44]
- [x] T022 [US5] Add linkage to `APP/services/procurement_proposal.py` through `reconcile_purchase_request`; show it on the page. Depends on T019, T021. [FR-020, BR-008, BR-013]
- [x] T040 [US5] Add exclusive quantity stages and the replay of own supply to `APP/engine/procurement.py`; use them for linkage and refresh; cover partial order, partial receipt, cancellation, amendment, replacement and repeated refresh. Depends on T014, T021. [FR-013, FR-020, BR-006, BR-014; AC-24, AC-48]

## Phase 7: User Story 4 - Plan purchasing payments (P2)

**Goal**: Expected payments by week without double counting.
**Independent Test**: S7 to S11 reconcile to 0 VND.

- [x] T023 [P] [US4] Create `APP/tests/test_payment_projection.py` with S7 to S14, unlinked invoice, debit note, cancellation, unallocated payment, excess advance, tax not determined, rounding and both totals. [FR-017–FR-019, FR-021, BR-009, BR-010, BR-012, BR-013; AC-27–AC-33, AC-42, AC-43; SC-003, SC-005]
- [x] T024 [US4] Create `APP/engine/payment_projection.py`. Depends on T023. [FR-017–FR-019, BR-009, BR-010, BR-012, BR-013]
- [x] T025 [US4] Add set-based reads of POs, invoices, schedules, payment references and settlements to `APP/adapters/procurement_sources.py`, with limits; extend `test_procurement_sources.py`. Depends on T015. [FR-018, FR-021, BR-009; AC-25, AC-30, AC-33]
- [x] T026 [US4] Add `get_payment_projection` with category rights, withheld totals and limits; add permission cases to `test_procurement_proposal.py`. Depends on T022, T024, T025. [FR-017, FR-021, FR-022, BR-010; AC-35, AC-45]
- [x] T027 [US4] Add view Payment Projection with two totals, weeks, date basis, undetermined and review groups; extend the Node test. Depends on T020, T026. [FR-017, FR-019, FR-023, FR-024; AC-31, AC-32, AC-38]
- [x] T041 [US4] Separate cash paid, current allocation and planned remainder in `APP/engine/payment_projection.py` and the source reader; cover full and partial allocation, cancellation and missing evidence. Depends on T024, T025. [FR-018, BR-012, BR-015; AC-28, AC-29, AC-43, AC-49]
- [x] T042 [US4] Separate verified, pending and advisory projections with four totals in the engine, endpoint and page. Depends on T024, T026, T027. [FR-017, BR-010; AC-31, AC-50]

## Phase 8: Isolated verification

Authorized on one new isolated site only.

- [x] T028 Create `APP/tests/feature005_site_suite.py` with site admission, labelled data, effect check and phases; run all site-free tests. Depends on T027. [FR-016; AC-36]
- [x] T029 Run phase A: S1 to S5, rights for every role, two managers at once, page review. Depends on T028. [FR-001–FR-016, FR-022–FR-024, BR-001–BR-007, BR-011; AC-01–AC-23, AC-34, AC-35, AC-38–AC-41, AC-45–AC-47, AC-50; SC-001, SC-002, SC-004, SC-006, SC-007]
- [x] T030 Run phase B1: qualify the genuine release profile on the new site, activate, issue; measure quantity change when the day moves. Stop on failure. Depends on T029. [FR-015, BR-006]
- [x] T031 Run phase B2: consolidated, split, partial and replaced purchasing. Depends on T030. [FR-020, BR-008, BR-011, BR-013, BR-014; AC-24, AC-26, AC-42, AC-44, AC-48]
- [x] T032 Run phase C: advance, partial invoice, payment, schedules, cancellation, debit note. Depends on T029. [FR-017–FR-021, BR-009, BR-010, BR-012, BR-015; AC-25, AC-27–AC-33, AC-43, AC-49; SC-003, SC-005]
- [x] T033 Measure workload at three sizes and compare query counts. Depends on T032. [FR-017, FR-021]
- [x] T043 Run confidentiality and concurrency cases with real sessions: withdrawn rights, combined roles, Company and warehouse restrictions, self-approval, competing and repeated approval, outdated revision, lock release. Depends on T029. [FR-014, FR-022, BR-007; AC-17, AC-18, AC-20, AC-45, AC-51, AC-52]
- [x] T034 Run Feature 001–004 and native purchasing regression; compare with the T001 baseline. Depends on T031, T032. [FR-016; AC-36, AC-37; SC-006]

## Phase 9: Documentation and acceptance

- [x] T035 Update `docs/MM_PP_PLANNING.md` and `docs/ROLE_PERMISSIONS.md`; update INTEGRATED BPMN 02 and 03 and the architecture and code navigation documents. Depends on T034. [FR-015, FR-022]
- [x] T036 Record commands, counts, conditions, checks not run and limitations; complete UI/UX review evidence. Depends on T034. [FR-023; AC-38; SC-006]
- [x] T037 Demonstrate S1 to S14 and submit evidence for human acceptance. Leave reviewer-owned markers unchecked. Depends on T035, T036. [SC-001–SC-007]

## Dependencies and order

```mermaid
flowchart LR
    G{{Design approval}} --> P1[T001–T003] --> P2[T004–T008]
    P2 --> U1[US1<br/>T009–T012] --> U2[US2<br/>T013–T017] --> U3[US3<br/>T018–T020]
    U3 --> U5[US5<br/>T021–T022] --> U4[US4<br/>T023–T027]
    U4 --> S{{Site authorization}} --> V[T028–T034] --> D[T035–T037]
```

- **Priority 1 can be delivered alone** after T020, with phase A as its site check.
- Parallel work: T004 with T005; T009 and T023 with any task that edits other files; T015 with T010 to T014. Other tasks share files and run in order.
- If release cannot be qualified (T030), Priority 1 and phase C remain valid. AC-24, AC-26, AC-42, AC-44 and AC-48 then stay **not proven** and are reported as such.

## Phase 10: Convergence

- [x] T044 Reconcile historical advance, current allocation and incomplete or unattributed payment evidence per FR-018, BR-015 and AC-27–AC-30 (contradicts).
- [x] T045 Restrict connected financial reads by Company and withhold unsupported identities and combined totals per FR-021, FR-022 and AC-45 (partial).
- [x] T046 Verify draft MR identity and expose exact, permission-checked receipt and invoice links per FR-020 and BR-014 (partial). Native coverage status is recorded in verification.md.
- [x] T047 Reconcile T038 references and preserve the Feature 005 BPMN in the working tree per Constitution I and V (partial).
- [x] T048 Complete release qualification and native execution on fresh fixture obligations per T030–T031 and V1–V4 (partial).
- [x] T049 Demonstrate the effect of a concurrent native source change after proposal validation, and verify the effect of a newly approved, overlapping Forecast Version on older proposals per FR-013, BR-006 and AC-19 (partial).
- [x] T050 Resolve the native File owner-access exception for Company-scoped supplier evidence and verify attachment checks with an uploader who loses Company access per FR-008, FR-022 and AC-47 (contradicts).
- [x] T051 Replay own purchase supply on the complete saved MRP snapshot before filtering the selected window per FR-013, BR-014 and AC-48 (contradicts).
- [x] T052 Open an explicitly selected material plan without enumerating stored runs and bound the plan picker per FR-003, FR-023 and AC-38 (partial).

T049 demonstrated that a source change saved during an approval was not refused. Phase 11 corrects this. The scope of T044 to T052 is reviewed in [convergence-review.md](convergence-review.md).

## Phase 11: AC-52 correction

Authorized by [owner-decision-ac52.md](owner-decision-ac52.md) on 2026-12-19.

- [x] T053 Decide and save an approval while the planning sources are held: `APP/services/decision_guard.py`, `APP/services/procurement_proposal.py`, `APP/tests/test_decision_guard.py`, `APP/tests/test_procurement_proposal.py`. Depends on T049. [FR-013, FR-014, BR-006, BR-007; AC-15, AC-52]
- [x] T054 Require and record the planner's explicit choice when several Approved forecasts cover the demand, in the service, endpoint and page. Depends on T049. [FR-003, BR-001; AC-19]
- [x] T055 Correct the two display defects found earlier: an amount split over two lines, and an internal line above the "busy" message. Depends on T053. [FR-023; AC-38]
- [x] T056 Test source changes before, during and after an approval with real native writers, open transactions, interruption, competing and repeated approvals; measure the protected section and the waiting time (phase `protected`). Depends on T053, T054. [FR-013, FR-014, BR-006, BR-007; AC-19, AC-52]
- [x] T057 Qualify the genuine Feature 003 profile on the corrected source and repeat the native, permission and browser checks. Depends on T056. [FR-015, FR-016, FR-022; AC-36, AC-37]
- [x] T058 Update the reports, the handoff and the evidence package; stop at the human acceptance gate. Depends on T057. [SC-006]
