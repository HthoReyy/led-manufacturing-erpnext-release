# Numerical LED manufacturing scenarios

Companion to [spec.md](spec.md). Every figure is recalculated by [verify_scenarios.py](checklists/verify_scenarios.py).

**From site data** (read-only, isolated Feature 004 site, run LED-MRP-00017): 2,730 LED chips RM-LED-CHIP-3030 for 455 Downlight 12W lamps, the weekly split, the 2,400 VND price, the 9-day lead time, and the 42,000 VND aluminium housing.

**Illustrative assumptions**: calendar moved to start on 04/01/2027; stock of 300; open order PO-1; suppliers B and C; supplier names other than A; minimums and packing multiples; 10% tax; payment terms; advance; carton invoice. They are not evidence about real suppliers.

Weekly demand is treated as due on the Monday. The real run has daily rows, so the feature itself evaluates each day. Lead times are calendar days. Goods received on a date can cover a requirement on that date, as in the accepted MRP.

## Base requirement

Planning date 21/12/2026. Stock 300. PO-1: 500 chips due 11/01/2027.

| Required date | 04/01 | 11/01 | 18/01 | 25/01 | 01/02 | 08/02 | Total |
|---|---|---|---|---|---|---|---|
| Gross need | 402 | 564 | 558 | 564 | 558 | 84 | 2,730 |
| **Net requirement row** | 102 | 64 | 558 | 564 | 558 | 84 | **1,930** |

The feature starts from the net rows. It does not subtract stock or PO-1 again.

## S1 – Supplier comparison

All alternatives ordered on 21/12/2026, single delivery, before tax.

| | Supplier A | Supplier B | Supplier C |
|---|---|---|---|
| Unit price (VND) | 2,400 | **2,150** | 2,550 |
| Lead time (days) | 9 | 24 | 4 |
| Minimum / packing multiple | 500 / 500 | 5,000 / 1,000 | 200 / 200 |
| Order quantity | 2,000 | 5,000 | 2,000 |
| Excess | 70 | 3,070 | 70 |
| Receipt | 30/12/2026 | 14/01/2027 | 25/12/2026 |
| Latest order date | 26/12 | 11/12 (passed) | 31/12 |
| Shortage | None | 102 on 04–10/01; 166 on 11–13/01 | None |
| **Goods cost (VND)** | **4,800,000** | 10,750,000 | 5,100,000 |

**Recommendation: A.** B is cheapest per unit but arrives late (1,212 unit-days of shortage) and costs 5,950,000 VND more in total. C is feasible and costs 300,000 VND more than A.

A can arrive up to 5 calendar days late before a shortage begins.

**Status of the recommendation.** Five separate answers are shown:

| | Supplier A (recommended) | Supplier B | Supplier C |
|---|---|---|---|
| Supplier eligible | Yes | Yes | Yes |
| Delivers in time | Yes | **No** | Yes |
| Fits the release contract | **No** – 70 excess | No – 3,070 excess | No – 70 excess |
| Remaining shortage | 0 | 0 after 14/01 | 0 |
| Operational release now | Disabled for everyone | Disabled | Disabled |

A is commercially the best choice but advisory only. No releasable alternative exists in S1.

**S1b.** If supplier C accepts multiples of 10, C can deliver exactly 1,930 for 4,921,500 VND. A remains the recommendation, because the ranking does not change. The page also names C as the **best releasable alternative**, at 121,500 VND more.

## S2 – Split deliveries

Both alternatives buy 2,000 chips from A. The total is the same; only one is feasible.

| Alternative | 30/12 | 25/01 | Result |
|---|---|---|---|
| S2a | 1,000 | 1,000 | Feasible |
| S2b | 500 | 1,500 | **Not feasible**: 224 short on 18–24/01 |

The second S2a order must be placed by 16/01. In S2b, total quantity exceeds total need, yet the shortage before the second delivery must still be shown.

## S3 – Excess quantity

The S1 recommendation contains 70 chips of excess, worth 168,000 VND. No requirement row exists for them, so the proposal is **advisory only**.

If the planner extends the run by one week and it shows a real need of 300 chips on 15/02/2027, the net requirement becomes 2,230. The order of 2,000 then has no excess and can be represented under the release contract, subject to all its existing conditions.

It is **not fully feasible**: 230 chips are short from 15/02/2027. It becomes feasible only if verified additional supply, such as a confirmed receipt in a new run or a second delivery line, covers them. Until then the alternative is not recommended. A user may still select it with a reason, and the 230 chips and their date stay visible through approval.

## S4 – Duplicate proposals

1. Proposal P1 (supplier A) is approved for the six requirement rows.
2. Proposal P2 (supplier C) for the same rows can be prepared and compared.
3. Approving P2 is refused with a link to P1.
4. The manager may approve P2 as a replacement. P1 becomes Superseded in the same action.

Only one of the two is ever counted in Projected expenditure.

## S5 – Stale requirement

A proposal for 1,930 chips is waiting for approval. A stock count raises stock from 300 to 500. The fresh requirement is 1,730. Approval is refused, the old and new quantities are shown, and a new revision is required.

## S6 – Partial native linkage

Aluminium housing: 455 pieces, exact quantity, no excess. Price 42,000 VND plus 10% tax = 46,200 VND.

Release has been authorized separately and the Material Requests exist. The buyer submits a PO for 300 pieces, linked to its MR rows.

| | Quantity | Amount incl. tax (VND) |
|---|---|---|
| Committed (PO) | 300 | 13,860,000 |
| Still projected | 155 | 7,161,000 |
| **Proposal** | **455** | **21,021,000** |

If the same PO had no MR link, the proposal would show no linkage. The PO would appear as an independent commitment, and the next freshness check would find the changed requirement.

## S7 – Advance, partial invoice, price difference, partial payment

Continues S6. All amounts include tax.

| Step | Native evidence | Projected | Committed | Payable | Paid | Total |
|---|---|---|---|---|---|---|
| Proposal approved | – | 21,021,000 | 0 | 0 | 0 | 21,021,000 |
| PO for 300 | PO rows linked to MR rows | 7,161,000 | 13,860,000 | 0 | 0 | 21,021,000 |
| Advance 4,158,000 | Payment Entry refers to PO | 7,161,000 | 9,702,000 | 0 | 4,158,000 | 21,021,000 |
| Receipt of 200 | Purchase Receipt | 7,161,000 | 9,702,000 | 0 | 4,158,000 | 21,021,000 |
| Invoice 200 at **43,000** | Invoice 9,460,000; advance allocated 2,772,000 | 7,161,000 | 3,234,000 | 6,688,000 | 4,158,000 | **21,241,000** |
| Payment 3,000,000 | Payment Entry refers to invoice | 7,161,000 | 3,234,000 | 3,688,000 | 7,158,000 | 21,241,000 |

- The total rises by 220,000 VND: 1,000 VND × 200 pieces plus 10% tax. It is shown as price variance 200,000 and its tax 20,000.
- Committed after the invoice = 100 pieces × 46,200 less 1,386,000 of advance still on the PO.
- The 2,772,000 allocation is read from the invoice. If the accountant had allocated the whole advance, Committed would be 4,620,000 and Payable 5,302,000. The total would not change.

## S8 – Weekly payment outlook

Includes tax. Housing: planned advance 30% entered on the proposal, remainder 30 days after invoice. Chips from A and PO-1: 30 days after invoice. Expected invoice date = expected receipt date.

| Week from | Item | Date basis | Category | Amount (VND) |
|---|---|---|---|---|
| 28/12 | Housing advance (30/12) | Planning assumption | Projected | 6,306,300 |
| 04/01 | Carton invoice (08/01) | Actual due date | Payable | 3,003,000 |
| 25/01 | Chips, supplier A (29/01) | Projected date | Projected, advisory only | 5,280,000 |
| 01/02 | Housing balance (03/02) | Projected date | Projected | 14,714,700 |
| 08/02 | Chips, PO-1 (10/02) | Projected date | Committed | 1,320,000 |
| | **Total including advisory-only** | | | **30,624,000** |
| | **Total excluding advisory-only** | | | **25,344,000** |

| Category | Amount (VND) | Future cash? |
|---|---|---|
| Projected, release-compatible (housing) | 21,021,000 | Yes |
| Projected, advisory only (chips from A) | 5,280,000 | Yes, shown separately |
| Committed (PO-1) | 1,320,000 | Yes |
| Outstanding payable (carton) | 3,003,000 | Yes |
| Actual payment | 0 in this example | **No** – already spent |
| Unresolved and other settlements | 0 in this example | Listed, never added |

The week of 01/02 needs the most cash. This is expected purchasing payment, not a forecast of the company's bank balance.

## S9 – Invoice schedule does not match its balance

An invoice of 10,000,000 VND has two terms of 5,000,000, due 05/02 and 07/03. Outstanding is 8,000,000.

| Case | Native schedule rows | Dated | Date not determined |
|---|---|---|---|
| a | 2,000,000 was paid against the first term: rows show 3,000,000 and 5,000,000 | 3,000,000 on 05/02; 5,000,000 on 07/03 | 0 |
| b | The payment names no term: rows still show 5,000,000 and 5,000,000 | None | 8,000,000 |
| c | Rows are valid but total only 7,500,000 (3,000,000 and 4,500,000) | 3,000,000 on 05/02; 4,500,000 on 07/03 | 500,000 |
| d | All rows share one due date | 8,000,000 on that date | 0 |
| e | One row of 5,000,000 has no date | 3,000,000 on 05/02 | 5,000,000 |

In case b the payment may have settled either term, so neither date is safe.

## S10 – Replacement after partial purchase

Housing proposal P1 covers 455 pieces. Material Requests exist for 400, and a PO for 300. The current run still requires 55. Proposal P2 for those 55 is approved and supersedes P1.

| Part | Quantity | Category | Amount incl. tax (VND) |
|---|---|---|---|
| Ordered under P1 | 300 | Committed | 13,860,000 |
| Released under P1, not yet ordered | 100 | Projected, kept from P1 | 4,620,000 |
| P2 | 55 | Projected | 2,541,000 |
| **Total** | **455** | | **21,021,000** |

Without the middle line, 100 pieces would disappear: P1 is superseded, and P2 does not cover them because the existing request already does.

## S11 – Planned advance becomes an actual advance

PO for 300 pieces, 13,860,000 VND, planned advance 30%.

| Step | Planned advance still expected | Rest by payment terms | Committed | Paid |
|---|---|---|---|---|
| PO submitted | 4,158,000 | 9,702,000 | 13,860,000 | 0 |
| 2,000,000 actually paid | 2,158,000 | 9,702,000 | 11,860,000 | 2,000,000 |

The planned advance only says **when** part of the commitment is expected. It is never added to it.

## S12 – One quantity, three documents

Requirement 1,000 chips. One Material Request for 1,000, one linked PO for 1,000, one receipt of 600.

| Stage | Calculation | Quantity |
|---|---|---|
| Not requested | 1,000 − 1,000 | 0 |
| Requested, not ordered | 1,000 − 1,000 | 0 |
| On order, not received | 1,000 − 600 | 400 |
| Received | 600 | 600 |
| **Requirement** | | **1,000** |

Adding the three documents (2,600) has no business meaning and is never done.

## S13 – Advance moves to an invoice

Housing PO of S7: 13,860,000 VND, planned advance 4,158,000 (30%).

| Step | Cash paid for the PO | Now on the PO | Now on invoices | Planned advance still expected |
|---|---|---|---|---|
| Advance paid | 4,158,000 | 4,158,000 | 0 | 0 |
| Invoice for 200, allocation 2,772,000 | 4,158,000 | 1,386,000 | 2,772,000 | **0** |
| Invoice cancelled, native link removed | 1,386,000 proven | 1,386,000 | 0 | **0**; 2,772,000 is Unallocated payment |

Comparing the plan with only the 1,386,000 still on the PO would wrongly project another 2,772,000. After the cancellation the PO already has an invoice history, so no advance is expected again. The returned quantity is Committed and dated by its payment terms.

## S14 – Verified, pending and advisory amounts

As S8, but the housing proposal was last checked yesterday and the chip proposal today.

| Line | Amount (VND) |
|---|---|
| Projected, currently verified and releasable | 0 |
| Projected, pending revalidation and releasable (housing) | 21,021,000 |
| Projected, advisory only, verified today (chips) | 5,280,000 |
| Committed | 1,320,000 |
| Outstanding payable | 3,003,000 |

| Total | Amount (VND) |
|---|---|
| Everything | 30,624,000 |
| Without pending revalidation | 9,603,000 |
| Without advisory only | 25,344,000 |
| Without both | 4,323,000 |

A proposal that is both pending and advisory appears in one cell only. It is removed once when both groups are excluded.

## Corrections to the discovery report

| Earlier statement | Correction |
|---|---|
| The four categories always equal the original value | True only without price, tax or quantity differences (S7) |
| Advance allocated in proportion to the invoice | Read from the native allocation |
| 30% advance treated as a payment term | Entered as a planning assumption; native terms cannot express it |
| Amounts before tax | Payment figures include tax; comparison stays before tax |
| 70 excess chips could be ordered after confirmation | Advisory only (S3) |
| Order of 2,000 against 2,230 described only as releasable | Also not fully feasible: 230 short from 15/02/2027 (S3) |
| One payment total | Totals with and without advisory-only amounts (S8) |
| PO created from a proposal without a Material Request | Removed |
