# Feature Specification: Intelligent Procurement & Cash Flow Planning

**Feature Branch**: `005-procurement-cash-flow-planning`
**Created**: 2026-12-19
**Status**: Business specification and technical design approved 2026-12-19 ([technical-approval.md](technical-approval.md)); implementation authorized; accepted 2026-12-20 for demonstration and research ([acceptance-record.md](acceptance-record.md))
**Input**: Owner instruction "Feature 005 — Business Scope Approval, Specify and Clarify", retained in [owner-request.md](owner-request.md); approval and clarifications in [business-approval.md](business-approval.md)

## Scope and Evidence

**Business problem and decision**: The accepted MRP says which materials are short and when. It does not say how to combine the requirements into orders, which supplier can deliver in time, what the purchase will cost, or when payment falls due. This feature helps users make those decisions and records who approved them.

**Approved scope reference**: The owner approved Priorities 1 and 2 of the [discovery report](discovery-report.md) with mandatory corrections. Process sources: `INTEGRATED/02_INTEGRATED_FORECAST_TO_MR_DRAFT.bpmn`, `INTEGRATED/03_INTEGRATED_TO_NATIVE_REFERENCE_ONLY.bpmn`, `docs/MM_PP_PLANNING.md`, `docs/ROLE_PERMISSIONS.md` and the accepted Feature 003 release contract.

**Reference context**: Purchasing, supply lead time, late delivery and comparison of corrective options belong to the original thesis outline. Payment projection is an approved extension beyond it.

**Measurable value and feasible bounds**: One saved Forecast Material Planning run, one Company, its one Purchase Warehouse and Company currency. One proposal covers one Item. Value is measured by SC-001 to SC-007.

**AS-IS evidence**: [Discovery report](discovery-report.md), sections 2 and 12. Integration facts were confirmed from source, not executed: [native-integration.md](native-integration.md).

**In scope**: Requirement consolidation; supplier alternatives with minimums, packing multiples, excess, single and split deliveries; delivery feasibility; explained recommendation; cost estimate; proposal selection and approval; payment projection; read-only native feedback.

**Out of scope**: Creating or submitting native documents; release activation; changes to Feature 003, MRP calculation or native behavior; general accounting; company cash balance forecasting; automated purchasing; optimization; weighted supplier scoring; cross-run allocation; foreign-currency comparison; splitting one requirement between suppliers; price-break search.

**Status of claims**: Existing behavior was source-confirmed at design. The requirements are approved. See [verification.md](verification.md) for execution evidence and remaining limitations.

## Clarifications

### Session 2026-12-19 — resolved by the owner instruction

- Q: May an approved proposal lead to a Purchase Order outside operational release? → A: No. Proposal approval is not release authorization, and no bypass is offered.
- Q: What happens when a proposal cannot keep exact lineage? → A: It stays advisory only and the limitation is shown.
- Q: Does the feature recalculate material demand? → A: No. It consolidates existing net requirements.
- Q: How is a supplier recommended? → A: Eligibility, then delivery feasibility, then comparable total cost, then a fixed tie-break. No weighted score.
- Q: Are payment dates assumed? → A: Expected receipt date may stand for the expected invoice date, clearly labelled. Missing terms never produce a date.

### Session 2026-12-19 — owner approval of the business specification

- Q: How is excess handled? → A: Advisory only; Feature 003 is not redesigned (D1).
- Q: May the Production Manager see supplier prices? → A: Yes, inside proposals they may review; no wider purchasing or accounting access (D2).
- Q: Where does a supplier minimum come from? → A: Recorded by the Purchasing Officer with evidence, UOM, provenance, user, time and validity (D3).
- Q: How are advances handled? → A: Planned advances carry an assumption and reason; planned, paid and allocated advances stay separate (D4).
- Q: Is a release-enabled test site allowed? → A: Design only; provisioning, enablement and writes need separate authorization (D5).
- Q: Is a recommendation the same as permission to buy? → A: No. Eligibility, delivery feasibility, release compatibility, release availability and remaining shortage are five separate answers.
- Q: Is an order of 2,000 against 2,230 feasible? → A: It can fit the release contract, but it is not feasible until verified supply covers the other 230.
- Q: What is the payment total? → A: Two totals, with and without advisory-only projections. Paid amounts are never future cash.
- Q: What if an invoice schedule does not match its balance? → A: Keep only verified rows; the rest, or everything, has no determined date.
- Q: What did the advisor ask for? → A: Owner-reported feedback covers what, how much and when to buy, supplier lead times, payables and payment timing.

### Session 2026-12-19 — technical design approval

- Q: Does a supplier order rule apply to every Company? → A: No. It belongs to one Company; overlap, use and attachments are checked within Company + Supplier + Item + UOM.
- Q: How are a request, its order and its receipt counted? → A: Once. Each unit is in exactly one stage (BR-014).
- Q: What happens to a planned advance when the paid advance moves to an invoice? → A: Nothing new is projected. Cash paid and current allocation are separate facts (BR-015).
- Q: Are proposals not checked today still counted? → A: Yes, in their own line "pending revalidation". Known changed proposals are excluded. Freshness and release compatibility are independent (BR-010).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See what to buy, how much and when (Priority: P1)

**Actor and trigger**: A Production Planner opens a saved material planning run.
**Inputs and outputs**: Saved net requirement rows become one consolidated requirement per Item, with its source rows.
**Independent Test**: The chip requirement in scenarios S1 totals 1,930 and lists six source rows.
**Acceptance Scenarios**:

1. **Given** a valid run, **When** the planner selects an Item and a requirement window, **Then** the total, first required date and every source row are shown, and the total equals the sum of outstanding quantities in the run.
2. **Given** stock, confirmed receipts or requests already covered part of the need, **When** rows are consolidated, **Then** that supply is displayed but not subtracted again.
3. **Given** an approved proposal already covers some of the rows, **When** the requirement is shown, **Then** the planner sees a link to that proposal.

### User Story 2 - Compare suppliers and deliveries (Priority: P1)

**Actor and trigger**: A Purchasing Officer builds alternatives for a requirement.
**Inputs and outputs**: Supplier price, lead time, minimum, packing multiple and delivery plan produce quantity, excess, receipt dates, shortage, cost and eligibility.
**Independent Test**: Scenarios S1 and S2 give the stated figures and recommend supplier A.
**Acceptance Scenarios**:

1. **Given** a cheaper supplier that delivers late, **When** alternatives are compared, **Then** it is not recommended and its shortage dates and quantities are shown.
2. **Given** a split delivery whose total is sufficient but whose first delivery is too small, **When** it is evaluated, **Then** the shortage before the second delivery is shown and the alternative is not feasible.
3. **Given** no feasible alternative, **When** the comparison opens, **Then** no recommendation is shown and each alternative states its shortage or reason.
4. **Given** a recommended alternative that contains excess, **When** it is shown, **Then** it is marked advisory only and the best releasable alternative is named, if one exists.
5. **Given** an alternative that covers only part of the need, **When** it is evaluated, **Then** the open quantity and its required date are shown and it is not feasible.
6. **Given** missing delivery history, **When** supplier evidence is shown, **Then** it reads "Not available".

### User Story 3 - Decide and approve (Priority: P1)

**Actor and trigger**: The Purchasing Officer selects an alternative and submits it; a Production Manager decides.
**Inputs and outputs**: One selected alternative, its evidence and reason become an approved or rejected proposal revision.
**Independent Test**: A different user approves a fresh proposal; no native document or release record changes.
**Acceptance Scenarios**:

1. **Given** the officer selects an eligible alternative other than the recommended one, **When** submitting, **Then** a reason is required.
2. **Given** the requirement changed since the proposal was prepared, or changes while the approval is being calculated, **When** it is submitted or approved, **Then** the action is refused before anything is saved and the differences are shown.
3. **Given** the approver created, edited or submitted the proposal, **When** approving, **Then** the action is refused.
4. **Given** operational release is disabled, **When** a proposal is approved, **Then** the page states that release is unavailable and that approval has ordered nothing.

### User Story 4 - Plan purchasing payments (Priority: P2)

**Actor and trigger**: An authorized user opens Payment Projection.
**Inputs and outputs**: Approved proposals and native purchase documents become weekly amounts in four separate categories.
**Independent Test**: Scenarios S7 and S8 reconcile exactly.
**Acceptance Scenarios**:

1. **Given** a partial PO, advance, partial invoice at a different price and partial payment, **When** the view is opened, **Then** each amount appears once and the price difference is identified.
2. **Given** missing payment terms, **When** amounts are scheduled, **Then** they appear under "Date not determined".
3. **Given** approved advisory-only proposals, **When** totals are shown, **Then** one total includes them and one excludes them, and neither contains paid amounts.
4. **Given** a user without Purchase Invoice or Payment Entry permission, **When** the view is opened, **Then** Payable and Paid figures are withheld and labelled as restricted, not shown as zero.

### User Story 5 - Follow native execution (Priority: P2)

**Actor and trigger**: An authorized user opens an approved proposal after separately authorized release and native purchasing.
**Inputs and outputs**: Verified native links become linked, received and invoiced quantities.
**Independent Test**: Scenario S6 shows 300 of 455 pieces linked.
**Acceptance Scenarios**:

1. **Given** a PO linked through its Material Request rows, **When** the proposal is opened, **Then** the linked and remaining quantities are exact.
2. **Given** an independent PO for the same supplier, Item and quantity, **When** the proposal is opened, **Then** it is not linked.
3. **Given** a linked document is cancelled, **When** the proposal is opened, **Then** its coverage is removed and the history remains.

### Edge Cases

Zero or negative lead time; unknown minimum; minimum equal to need; need already a packing multiple; UOM conversion that gives a fractional stock quantity; quotation expiring between submission and approval; supplier blocked after approval; required date already passed; receipt on the required date; new Forecast Version for the same period; two managers approving competing proposals at once; repeated submission of the same request; PO quantity above the linked request; linked PO placed with a different supplier than the one approved; supplier blocked after approval; advance larger than the open PO; invoice with no PO; debit note; invoice schedule that does not match its balance. Expected results are in [acceptance.md](acceptance.md).

## Requirements *(mandatory)*

### Functional Requirements

**Purchase requirements**

- **FR-001**: Use purchase rows with an outstanding quantity from one valid saved Forecast Material Planning run. Do not recalculate gross demand or net stock and receipts again.
- **FR-002**: Consolidate rows of one Item, Company, Purchase Warehouse and Stock UOM within a user-selected required-date window. Keep every source row with its quantity and required date.
- **FR-003**: Show first required date, latest order date per supplier, available stock, confirmed receipts, existing requests, finished goods affected and source warnings. When more than one Approved Forecast Version covers the demand of a requirement, show this and require the planner to confirm the version to use. Never select the newest version for the planner ([owner-decision-ac52.md](owner-decision-ac52.md), Decision 2).
- **FR-004**: Exclude rows blocked by the accepted planning rules and show why. Rows whose required date has passed may be analyzed but are advisory only.

**Supplier alternatives**

- **FR-005**: Create one or more alternatives per requirement. Each has one supplier and one or more delivery lines with order date, receipt date and quantity.
- **FR-006**: Calculate order quantity under BR-002 and show requirement, minimum adjustment, packing adjustment and excess separately, in quantity and value.
- **FR-007**: Test each alternative on every day from the first to the last required date under BR-003. Show the first shortage, every shortage period, the largest shortage and the delay tolerance.
- **FR-008**: Show the source, validity and date of every price, lead time, minimum, packing multiple and payment term, including when a fallback was used.
- **FR-009**: Recommend under BR-004 and explain the result in business terms, including why each other alternative was not chosen. If the recommendation is advisory only, also name the best alternative under the same ranking that is feasible and releasable, or state that none exists.
- **FR-010**: Show existing native delivery evidence for the supplier when the user may read it. It does not affect the recommendation.

**Proposal and approval**

- **FR-011**: Save a proposal with its requirement rows, all alternatives, the selected alternative, recommendation, reasons, evidence used, revision and decision history.
- **FR-012**: Apply the lifecycle below. Approval belongs to one revision only.
- **FR-013**: Check freshness under BR-006 at submission and approval. An approval compares the latest committed sources while they cannot change, and saves the decision before they can change again ([owner-decision-ac52.md](owner-decision-ac52.md), Decision 1).
- **FR-014**: Prevent duplicate approval under BR-007, including simultaneous requests. Repeating the same request returns the existing result.
- **FR-015**: Show five independent answers for each alternative and proposal: supplier eligibility, delivery feasibility, release compatibility (**Releasable** or **Advisory only**, under [native-integration.md](native-integration.md) section 2), current release availability, and remaining shortage with its dates. None of them implies another, and none authorizes procurement.
- **FR-016**: Create, submit, amend or cancel no native document, recommendation review, Claim or release record.

**Payment projection and native feedback**

- **FR-017**: Show separate, reconcilable figures for Projected (currently verified), Projected (pending revalidation), Projected (advisory only), Committed, Payable, Paid, and Unresolved with other settlements. Opening the view never starts a planning recalculation. Show future amounts by week under BR-010, with drill-down to the proposal or native document.
- **FR-018**: Calculate categories, variances and unresolved amounts under [native-integration.md](native-integration.md) section 4, using document references only.
- **FR-019**: Determine dates under BR-009. Distinguish actual due dates, projected dates and planning assumptions.
- **FR-020**: Show native linkage as None, Partial, Full or Needs Review, calculated from verified references each time.
- **FR-021**: Include all submitted purchase documents of the Company that the user may read. Independent POs and their invoices count in Committed, Payable and Paid but are not linked to a proposal.

**Access and presentation**

- **FR-022**: Enforce role, Company, warehouse and native document permissions on the server for every read and action.
- **FR-023**: Provide one page, "Procurement & Payment Planning", with the views Purchase Requirements, Supplier Comparison and Payment Projection, following the project UI/UX Definition of Done.
- **FR-024**: Label projected figures as planning values. Never describe them as liabilities, postings or ordered stock.

### Business Rules and Process Impacts

| Rule ID | Trigger and inputs | Decision or calculation | Output and exception | Upstream/downstream impact |
|---|---|---|---|---|
| BR-001 | Requirement row | Identity = Company, warehouse, Item, required date and demand reference, as used by the accepted planning process. Row numbers are not an identity | Same row recognized across runs; a new Forecast Version creates new identities | MRP unchanged |
| BR-002 | Net requirement, minimum, packing multiple | Raise to the minimum per order, then round up to the packing multiple per delivery line. Calculate in the purchase UOM and convert to Stock UOM | Excess = order − covered requirement. A conversion that does not fit Stock UOM precision is refused | Excess is advisory only |
| BR-003 | Delivery lines, requirement rows | Shortage on a day = cumulative requirement − cumulative receipts, not below zero. Receipt on the required date counts | Feasible only if every day is zero. Delay tolerance = days all receipts can slip without shortage | No stock or supply is created |
| BR-004 | Alternatives | 1. Keep eligible (BR-005). 2. Keep feasible. 3. Lowest goods cost before tax for the full ordered quantity, excess included. 4. Tie: less excess, then earlier first receipt, then supplier identifier | Tax-inclusive cost and quoted charges are shown beside it. A warning appears if they would change the order | Advice only |
| BR-005 | Supplier and source | Eligible only if the supplier is enabled, not frozen, not blocked for all transactions, not prevented from POs, and has a valid price in Company currency | Payment-only block is a warning. Ineligible alternatives remain visible with the reason | Native supplier controls respected |
| BR-006 | Submission, approval | Recalculate the current requirement with the accepted planning rules for the current day. At approval, the approver's own full recalculation decides. At submission, the planner's recalculation of the same day is used, because the Purchasing Officer may not read the planning sources. Row identities, quantities, UOM and dates must match; price, validity and supplier status must still hold | Any difference refuses the action and lists changes | New run or revision |
| BR-007 | Approval | One approved, open proposal at most per Company, warehouse, Item and overlapping required-date range. Open = not yet fully linked to POs | Refuse, or approve as an explicit replacement that supersedes the earlier one | Prevents double projection; not an allocation engine |
| BR-008 | Native documents | Link only by requirement identity → Claim → MR row → PO row → receipt and invoice rows | Broken or ambiguous chain = Needs Review, shown outside the totals | Feature 003 lineage reused |
| BR-009 | Payment terms, receipt | Native terms applied to expected invoice date = expected receipt date. Invoices use their own verified schedule rows ([section 5](native-integration.md)) | No terms, or no safe schedule row = Date not determined | No posting |
| BR-010 | Amounts by category | Future cash = Projected + Committed + Payable. Projected is divided by two independent tests: checked today or pending revalidation, and releasable or advisory only. Totals are shown with and without each of the two groups | An amount that is both pending and advisory is counted once. Known changed proposals, Paid, Unresolved and other settlements are listed separately and never added | Native balances unchanged |
| BR-011 | Minimum and deliveries | An order = lines of one alternative with the same supplier and order date. The minimum applies to the order; the packing multiple applies to each delivery line | Lines ordered on different dates must each meet the minimum | Matches the native check on a whole PO |
| BR-012 | Planned advance, actual advance | The planned advance dates part of an amount and never adds to it. Actual advance reduces the planned part first | Planned, paid and allocated advances are shown separately | Native allocation read only |
| BR-013 | Replacement after partial purchase | The new proposal covers only rows still required. Quantity already requested but not ordered under the earlier proposal stays Projected at its earlier price | Shown as "Released, not ordered" | No quantity lost or doubled |
| BR-014 | Requirement row with its own MR, PO and receipts | Each unit is in exactly one stage: not requested = required − requested; requested = requested − ordered; on order = ordered − received; received | The four stages add up to the requirement. Document quantities are never added together. An impossible order of quantities = Needs Review | MRP calculation unchanged |
| BR-015 | Advance and its allocation | Cash paid for a PO = amounts now allocated to it plus amounts moved from it to invoices, as recorded on the Payment Entry. Only the amount **now** allocated to the PO reduces Committed | Planned advance remaining = planned − cash paid, and zero once the PO has any invoice, also a cancelled one. An advance without a recorded document stays Unallocated payment | Native allocation read only |

### Source precedence

A higher source is used only when it is valid and readable. A value of zero for lead time is treated as "not provided".

| Value | 1st | 2nd | 3rd | If none |
|---|---|---|---|---|
| Price | Submitted Supplier Quotation within validity for that supplier, Item and UOM; latest date if several | Supplier-specific Item Price valid on the order date | – | Not eligible. A general price without a supplier is shown for reference only |
| Lead time | Quotation row lead time, or its expected delivery date if not before the order date | Supplier-specific Item Price lead time | Item lead time, labelled "not supplier-specific" | Feasibility cannot be confirmed; not recommended |
| Minimum quantity | Supplier minimum recorded for the Company by the Purchasing Officer with its reference | Item minimum from ERPNext | – | "Minimum not confirmed" warning; no minimum applied |
| Packing multiple | Supplier-specific Item Price packing unit | Multiple recorded by the Purchasing Officer with its reference | – | "Packing not confirmed" warning; Stock UOM precision only |
| Payment terms | Purchase Order | Supplier | – | Date not determined |
| UOM conversion | Quotation or PO row | Item conversion | – | Not comparable |

- The Item minimum always applies as a floor, because ERPNext refuses a PO below it.
- Quoted quantity is never read as a minimum. If the order quantity differs from the quoted quantity, the price is marked "quoted for a different quantity".
- Packing unit is never read as a minimum.
- If a quotation provides both lead time and expected delivery date and they disagree, the later receipt date is used and the difference is shown.
- Lead times and payment terms are calendar periods, consistent with the accepted MRP. Holidays and receiving hours are not considered.

### Source and document lineage

Forecast Version or Sales Order demand → MRP run → requirement row → proposal revision and selected alternative → approval → *(separately authorized)* recommendation review → Claim → Material Request row → Purchase Order row → Purchase Receipt and Purchase Invoice rows → Payment Entry reference.

### Authorization and approval

| Action | Production Planner | Purchasing Officer | Production Manager | Accounts User / Manager | LED Auditor |
|---|---|---|---|---|---|
| View purchase requirements | Yes | Purchase view only¹ | Yes | No | Yes |
| Hand over a requirement as a draft proposal | Yes | No | No | No | No |
| Add alternatives, select, submit | No | Yes | No | No | No |
| View supplier comparison | Dates and quantities, no prices² | Yes | Proposal evidence³ | No | Yes |
| Approve, reject or replace | No | No | Yes, unless involved in the revision | No | No |
| Cancel own draft | Yes | Yes | – | No | No |
| View Projected amounts | No² | Yes | Yes | Yes | Yes |
| View Committed amounts | With PO permission | With PO permission | With PO permission | With PO permission | With PO permission |
| View Payable and Paid | Native permission | Native permission | Native permission | Native permission | Native permission |

¹ Item, quantity, dates, warehouse, finished good and warnings only. Not the MRP run, forecast, Sales Order, customer or quantities of other Items.
² The role has no native access to quotations or supplier prices. A total for one proposal would reveal the price, so it is withheld.
³ Prices recorded in the proposal under review, without access to the native quotations (D2).

- This table describes what the feature needs. It grants nothing now. Role changes require approval at the design gate.
- System Manager and Manufacturing Manager receive no exemption from the self-approval rule.
- A combined total appears only when the user may see every category in it. A missing category is never shown as zero.
- A user with a Company or warehouse restriction sees only that scope. If a total cannot be calculated completely within it, the total is withheld.

### Native ERPNext boundary

Feature 005 ends at the approved proposal and read-only feedback. Feature 003 controls release; ERPNext controls RFQ, quotation, MR, PO, receipt, invoice and payment. RFQs and quotations are created by the buyer in ERPNext.

### Proposal lifecycle

| State | Meaning | Allowed next states |
|---|---|---|
| Draft | Alternatives can be edited | Pending Approval, Cancelled |
| Pending Approval | Submitted revision, locked | Approved, Rejected, Draft (withdrawn by submitter) |
| Approved | Purchasing decision; nothing ordered | Superseded, Cancelled |
| Rejected | Refused with a reason | Draft as a new revision |
| Superseded | Replaced by another approved proposal or revision | – |
| Cancelled | Withdrawn with a reason | – |

- **Alternatives are scenarios.** Only the selected alternative of an approved proposal counts as a purchasing decision and enters Projected expenditure.
- **Stale** is a warning calculated from current sources, not a state. A stale approved proposal leaves the Projected total and appears as "Needs review" with its amount. Quantity already carried into its own verified Material Requests, orders or receipts is added back before comparing, so normal execution does not make a proposal stale.
- **Change after approval**: any change to quantity, supplier, price, dates, deliveries or payment assumption creates a new revision. The approved revision remains valid until the new one is approved.
- **Refreshing to a newer run**: if every requirement row is unchanged, the selection can be carried into a new revision. It still needs approval.
- **With native links**: cancelling or superseding a proposal never changes native documents. The linked part stays Committed, Payable or Paid; only the unlinked part leaves Projected. A replacement proposal may cover only requirements still open in the current run.
- **Full linkage**: the proposal stays Approved and shows "Full"; nothing remains Projected.
- **Invalidated, cancelled or amended native documents**: coverage follows [native-integration.md](native-integration.md) section 4 and is recalculated each time.

### Key Entities

- **Purchase Requirement** (read-only view): consolidated rows from one saved run.
- **Procurement Proposal** (new): one Item, its requirement rows, alternatives, selected alternative, revision, state and history. It is not stock, a receipt, a liability or a reservation.
- **Supplier Alternative** (part of a proposal): one supplier, delivery lines, quantities, cost, evidence and result.
- **Payment Projection** (calculated view): proposal and native amounts by category and week.
- **Native documents** (ERPNext): quotation, MR, PO, receipt, invoice and Payment Entry; read only.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For every Item in the demonstration run, the consolidated quantity equals the sum of its outstanding source rows, with zero difference.
- **SC-002**: The 34 daily chip rows of the demonstration run can be decided as one proposal with one or two deliveries.
- **SC-003**: All figures in scenarios S1 to S11 are reproduced exactly.
- **SC-004**: No late or ineligible alternative is recommended in any acceptance case, and every comparison states its reason.
- **SC-005**: In every financial case, the categories, variances and unresolved amounts reconcile to 0 VND, and no document amount is counted twice.
- **SC-006**: Using the feature creates or changes no native document, Claim, release record, stock entry or ledger entry.
- **SC-007**: A planner, buyer and manager can complete the S1 decision from requirement to approval, and the manager can state the supplier, cost, excess and delivery risk from the proposal alone.

These outcomes show correctness in a simulated company. They do not prove savings in a real factory.

## Assumptions and Limitations

- Demonstration data has one supplier per material and no quotations, terms, minimums, purchases or invoices. Testing needs labelled data on an isolated site, under separate authorization.
- The Forecast Material Planning run is the only source in this version. MTS purchase rows are outside it.
- Excess is advisory only, and Feature 003 conditions limit release. See [native-integration.md](native-integration.md) sections 2 and 3.
- Supplier lead times are deterministic. Late delivery is examined through delay tolerance, not probability.
- Requirements depend on the saved Forecast Version; a new version makes earlier proposals stale.
- Freight and other charges in a quotation are shown but not ranked, because quotations may state them differently.
- Proposed BPMN: new `INTEGRATED/04` and one note each in `INTEGRATED/02` and `03`. They wait for the owner's approval.

## Business Approval

**Owner decision**: Business specification approved on 2026-12-19, subject to clarifications now included above
**Approval evidence**: [business-approval.md](business-approval.md)
**Technical design**: approved with conditions on 2026-12-19, [technical-approval.md](technical-approval.md)
**Not approved**: deployment, protected sites, production permissions, commit, push and merge

| # | Decision | Approved position |
|---|---|---|
| D1 | Excess from minimums and packing multiples | Advisory only; Feature 003 unchanged |
| D2 | Prices visible to the approving Production Manager | Only those recorded in the proposal; no native quotation access |
| D3 | Supplier minimum, which ERPNext does not store per supplier | Recorded per Company by the Purchasing Officer with evidence, UOM, provenance, user, time and validity |
| D4 | Planned advance, which native payment terms cannot express | Entered on the proposal as a planning assumption with a reason |
| D5 | Release-enabled isolated test site for end-to-end verification | Approved in principle; design only |
