# Acceptance criteria and traceability

Companion to [spec.md](spec.md). Results are recorded in [verification.md](verification.md). Figures come from [scenarios.md](scenarios.md).

## Acceptance cases

| ID | Given / when | Expected result | Covers |
|---|---|---|---|
| AC-01 | S1 requirement consolidated | 1,930 chips; six rows traceable to the run; stock and PO-1 not subtracted again | FR-001–003, BR-001 |
| AC-02 | Row blocked by planning, or required date passed | Blocked row excluded with reason; past row advisory only | FR-004 |
| AC-03 | S1 comparison | A recommended; B not feasible with 102 and 166 short; C feasible at +300,000 VND | FR-007, FR-009, BR-003, BR-004 |
| AC-04 | Minimum and packing boundaries: need 499, 500, 501 with 500/500; need 1,930 with B | 500, 500, 1,000; 5,000 with 3,070 excess | FR-006, BR-002 |
| AC-05 | Purchase UOM conversion gives a quantity outside Stock UOM precision | Refused with a clear message | BR-002 |
| AC-06 | S2a and S2b | S2a feasible; S2b shows 224 short on 18–24/01 | FR-005, FR-007, BR-003 |
| AC-07 | Receipt on the required date; then one day later | No shortage; then a one-day shortage | BR-003 |
| AC-08 | Supplier blocked, frozen or disabled; quotation expired; no supplier price; foreign currency | Alternative visible, not eligible, reason stated | BR-005 |
| AC-09 | No feasible alternative | No recommendation; every shortage shown | FR-009, BR-004 |
| AC-10 | Equal cost between two feasible alternatives | Fixed tie-break gives the same result every time | BR-004 |
| AC-11 | Tax or charges missing for one supplier, or they would reverse the order | Ranking before tax; incomplete tax labelled; warning shown | BR-004 |
| AC-12 | No lead time from quotation or price; only Item lead time | Fallback used and labelled | FR-008 |
| AC-13 | No minimum, packing or delivery history | "Not confirmed" or "Not available"; never zero or inferred from quoted quantity | FR-008, FR-010 |
| AC-14 | Officer selects C instead of A | Submission requires a reason, which the approver sees | FR-011 |
| AC-15 | S5: need falls from 1,930 to 1,730 | Submission and approval refused; both quantities shown | FR-013, BR-006 |
| AC-16 | Quotation expires or supplier is blocked between submission and approval | Approval refused | BR-006 |
| AC-17 | S4: second proposal for the same rows, also when two managers approve at once | One approved proposal; explicit replacement supersedes the earlier one | FR-014, BR-007 |
| AC-18 | The same submission or approval is repeated | Existing result returned; one history entry | FR-014 |
| AC-19 | New Forecast Version with overlapping dates | Earlier proposal stale; new approval must replace it. While several Approved versions cover the demand, hand-over requires the planner to confirm the version, which is kept in the history. Versions for other dates, Items or Companies have no effect | FR-003, BR-001, BR-007 |
| AC-20 | Person involved in the revision tries to approve, including a Manufacturing Manager or System Manager | Refused | FR-022 |
| AC-21 | Approved proposal edited | New revision; earlier approval stays until replaced | FR-012 |
| AC-22 | Release disabled, proposal approved | Page states that nothing was ordered; no bypass action | FR-015, FR-016 |
| AC-23 | S3: 70 excess; then run extended with 300 real need on 15/02 | First: feasible, advisory only. Then: release-compatible but **not feasible**, 230 short from 15/02/2027, not recommended. A second delivery line or confirmed receipt for 230 makes it feasible | FR-007, FR-015, BR-003 |
| AC-24 | S6: PO for 300 linked through MR rows | Linkage Partial; 300 committed, 155 projected; proposal not marked stale by its own documents | FR-020, BR-008 |
| AC-25 | Independent PO with the same supplier, Item and quantity | Counted in Committed; not linked | FR-021, BR-008 |
| AC-26 | Linked PO above the MR quantity, amended, closed or on hold | Linkage Needs Review; no guessed allocation | FR-020, BR-008 |
| AC-27 | S7 sequence | Every step matches the table; variance 220,000 VND including tax | FR-018 |
| AC-28 | S7 invoice with the whole advance allocated | Committed 4,620,000; Payable 5,302,000; total unchanged | FR-018 |
| AC-29 | Invoice cancelled after an advance allocation | Quantity returns to Committed; advance without a reference is Unallocated payment | FR-018 |
| AC-30 | Payment without a reference; advance above open PO value; debit note; invoice without PO | Each appears on its own line; nothing is inferred | FR-018 |
| AC-31 | S8 outlook | Weekly amounts and categories match; 30,624,000 VND including and 25,344,000 VND excluding advisory-only; Paid not added | FR-017, FR-019, BR-009, BR-010 |
| AC-32 | No payment terms; then S9 cases a to e | Without terms: full amount undetermined. S9: exactly the dated and undetermined amounts in the table; no balancing value | FR-019, BR-009 |
| AC-33 | Actual invoice date differs from the expected date | Payable uses the native due date | FR-019 |
| AC-34 | Purchasing Officer opens requirements, then tries the MRP run and Sales Order directly | Requirement fields only; direct access refused | FR-022 |
| AC-35 | User without invoice or payment permission; user restricted to another Company | Figures withheld and labelled; other Company not visible | FR-022 |
| AC-36 | Full use of the page | No change in native documents, Claims, release records, stock or ledgers | FR-016, FR-024 |
| AC-37 | Feature 001–004 and native purchasing regression | Accepted behavior unchanged | Scope |
| AC-38 | Page review against the UI/UX Definition of Done | Three views on one page, clear labels, no technical data | FR-023, FR-024 |
| AC-39 | S1 and S1b | A recommended, feasible and advisory only. S1: "no releasable alternative". S1b: C named as best releasable at +121,500 VND; ranking unchanged | FR-009, FR-015, BR-004 |
| AC-40 | Two delivery lines of 300 with minimum 500: first with one order date, then with two | One order of 600 passes; two orders of 300 fail the minimum | BR-011 |
| AC-41 | Quoted quantity differs from the order; one quotation has two prices for the Item | Price marked "quoted for a different quantity"; with two prices the officer must choose the row | FR-008, BR-005 |
| AC-42 | S10 replacement after partial purchase | 13,860,000 committed, 4,620,000 and 2,541,000 projected; total 21,021,000 | FR-018, BR-007, BR-013 |
| AC-43 | S11 planned, then actual advance | Committed 13,860,000 then 11,860,000; planned part 4,158,000 then 2,158,000 | FR-018, BR-012 |
| AC-44 | Supplier blocked after approval; linked PO from another supplier | Proposal marked Needs review, native PO unchanged; warning "Different supplier" | FR-020, BR-005, BR-008 |
| AC-45 | User who may see some categories only; planner with one proposal | No combined total, missing category labelled, no price derivable from a planner figure | FR-022, BR-010 |
| AC-46 | Submission without a planner recalculation of the same day | Refused with a request to refresh the requirement | FR-013, BR-006 |
| AC-47 | Order rules of two Companies; overlapping periods; private attachment | Only the rule of the proposal's Company is used; overlap is refused within Company, Supplier, Item and UOM only; a user of another Company can open neither rule nor attachment | FR-008, FR-022, BR-005 |
| AC-48 | S12: 1,000 requested, 1,000 ordered, 600 received | 600 received and 400 outstanding; repeated refresh gives the same result; nothing is counted as 2,600 | BR-014, FR-020 |
| AC-49 | S13: advance moves from the PO to an invoice, fully or partly; invoice then cancelled | No second planned advance; cash paid unchanged; after cancellation the advance without evidence is Unallocated payment | BR-015, FR-018 |
| AC-50 | S14: proposals in every combination of checked or pending and releasable or advisory | Seven separate lines; four totals; no amount counted twice; changed proposal excluded; no planning recalculation starts | FR-017, BR-010 |
| AC-51 | Right withdrawn during use; user with combined roles; user restricted by Company or warehouse | Each request checks current rights; combined roles show only what both rights allow; restricted totals are withheld | FR-022 |
| AC-52 | Two real sessions approve competing proposals, repeat one approval, and approve an outdated revision | Exactly one approval; the repeat returns the same result; the outdated one is refused; locks are released afterwards. A source changed at any time before the approval is saved is refused; a native change during the save waits and is found by the next check | FR-013, FR-014, BR-006, BR-007 |

AC-24 to AC-33, AC-42 to AC-44, AC-48 and AC-49 need native purchase or accounting documents for their final evidence. AC-24, AC-26, AC-42, AC-44 and AC-48 also need operational release enabled on an isolated site.

## Traceability to thesis objectives

Source: approved thesis outline, sections 2 to 4.

| Thesis objective | Contribution of Feature 005 | Relation |
|---|---|---|
| Time-phased material planning with stock, known supply and lead time | Uses the net requirements by date and adds supplier-specific timing | In original scope |
| Detect and trace shortages; review corrective options such as additional purchasing | Compares purchasing options and shows remaining shortage | In original scope |
| Late delivery scenarios | Delay tolerance and shortage by date | In original scope |
| User sees the effect before deciding; history is kept | Explained comparison, approval and revisions | In original scope |
| Correct results from business rules | Reproducible scenarios and AC-01 to AC-52 | In original scope |
| – | Purchasing cost and payment projection | **Approved extension** |
| Advanced accounting | Not included; native documents stay authoritative | Outside original scope |

## Traceability to advisor feedback

**Evidence class: owner-reported.** On 2026-12-19 the owner confirmed that earlier advisor feedback also covered purchasing and payment ([business-approval.md](business-approval.md), section 2). No independently verified written instruction from the advisor is on record, and none is claimed.

| Advisor's business objective (owner-reported) | Solution proposed by the development team |
|---|---|
| What to purchase and in what quantity | Consolidated requirement, minimum and packing calculation, visible excess |
| When to purchase | Latest order date per supplier, delivery lines, daily shortage check |
| Supplier-specific lead times | Source precedence and delivery feasibility per supplier |
| Payable obligations | Committed and Payable read from native documents |
| Expected payment timing | Weekly projection from native terms and labelled assumptions |

The objectives in the left column are the advisor's, as reported. The ranking rule, proposal lifecycle, approval steps, five status answers and payment categories are the team's design, approved by the owner. The two earlier requests, model recommendation and flexible dates, were delivered by Feature 004.
