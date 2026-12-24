# Design research and decisions

Companion to [plan.md](plan.md). Evidence is source inspection at `486ae41c` and ERPNext 16.54.0 unless stated otherwise. Runtime evidence for V1 to V11 is summarised per item in the table under "Established by source only" (updated 2026-12-20); V3 and V11 have none. `APP` = `custom_apps/led_planning/led_planning`.

## Decisions

| ID | Decision | Reason | Alternatives rejected |
|---|---|---|---|
| R1 | The planner hands over a requirement as a Draft proposal. The Purchasing Officer works only from proposals | The officer may not read MRP runs, forecasts or Sales Orders. The proposal carries exactly the allowed fields, so no permission bypass is needed | Reading the run on the officer's behalf (bypass); granting MRP Run Read (too broad) |
| R2 | One DocType, one record per proposal revision. Rows, alternatives and history are stored as JSON with header columns for search and totals | An approved revision must stay unchanged while a new one is prepared. The same pattern is used by `LED MRP Run` and `LED Operational Release` | Child tables (four extra DocTypes, no query that needs them); one record with embedded revisions (cannot hold two live revisions safely) |
| R3 | A second small DocType, `LED Supplier Order Rule`, for supplier minimum and recorded packing multiple | D3 requires evidence, UOM, user, time and validity. The value is reused across proposals | Custom Field on Item Price (changes a native DocType; the officer has no access); re-entry on every proposal (no validity or history) |
| R4 | Claim attribution uses the accepted obligation identity plus the approval period of the proposal | `base_identity` in `APP/services/replenishment.py` is stable across runs and already stored on every Claim. No change to Feature 003 | Writing the proposal name on the Claim or MR (changes accepted records); matching on supplier, Item and quantity (guess) |
| R5 | Lineage quantities come from the existing `reconcile_purchase_request`, with its supported `verify_approval` argument | Reuses every accepted exactness check. A failure becomes "Needs Review" | New lineage reader (duplicate rules that could drift) |
| R6 | Approval takes one database lock per Company, warehouse and Item, then recalculates inside `current_purchase_read` | Serializes competing approvals and reads committed sources. Both helpers already exist | Feature 003 source fence (blocks unrelated users; approval posts nothing); timestamp check alone (race) |
| R14 | **Replaced by R17.** Approval locked only the rows of its named evidence | It left demand, stock and purchasing documents open during the calculation (AC-52) | – |
| R17 | Approval calculates first without source locks. It then holds all source rows with the row and gap locks of the accepted Feature 003 source list, recalculates from committed data, decides, saves and commits (`services/decision_guard.py`) | The only tested way to make native writers wait is a database row lock. Short, because the calculation reuses source rights it has already checked inside one read-only snapshot. Row locks are requested without waiting, so the approval cannot deadlock a native user | Calling `release_sources.boundary()`: needs an enabled release profile, so approval would depend on release. Named lock alone: native writers ignore it. Holding rows during the long calculation: blocks users for minutes. Comparing document timestamps: misses rows added later |
| R15 | A newer Approved Forecast Version makes an overlapping proposal "Changed" only if it was approved after the material plan was calculated | Two Approved versions may overlap, and no approved rule says which one is authoritative. The planner decides by calculating a new plan, and confirms the version at hand-over while several cover the demand (owner decision 2) | Latest version always wins (invents a precedence rule); ignoring overlap (hides a change) |
| R16 | Proposals and supplier order rules load by name only | Frappe resolves a filter given to `client.get` before it checks permission, which lets a reader without level 1 find a price by trial. Refusing filters in the two record classes closes it without an override of a Frappe route | Global override of `frappe.client.get` (affects every DocType); moving prices to another DocType (redesign) |
| R7 | Payment projection is calculated on request and not stored | Native documents change constantly; a stored copy would become a second ledger | Nightly summary table; event hooks on native documents |
| R8 | Payments on orders and invoices are read from Payment Entry references. Payment Ledger rows are used only to identify other settlements | References show exact allocation and the original PO. The ledger shows what else reduced the invoice | Balance differences (cannot tell payment from debit note) |
| R9 | Decimal arithmetic in pure engine modules; money rounded to Company currency precision only for display and stored totals | Matches accepted engines; avoids drift in reconciliation | Float arithmetic |
| R10 | Freshness is the result of the last authorized recalculation, stored with user and time | Recalculation is costly and needs planning rights. Other users must not trigger it | Recalculating on every page view |
| R12 | Freshness of a proposal with its own documents is checked by replaying its verified supply on the saved full MRP snapshot before filtering the proposal window | MRP pools supply by date and priority, so a receipt may first cover earlier demand outside the proposal window. A simple sum would report false changes or hide real ones | Adding MR, PO and receipt quantities (double counting); comparing totals only (hides date changes) |
| R13 | No planned advance after the first invoice of a PO | Native cancellation can remove the link between advance and PO. Any other rule would either guess by supplier or project the advance twice | Comparing the plan with the amount still on the PO |
| R11 | Prices, amounts and reasons use field permission level 1. Dates, quantities and supplier stay at level 0 | The planner may see dates and quantities but no prices. One native mechanism covers forms, lists and API reads | Second DocType for prices; hiding only in the page (not a control) |

## Findings that shape the design

1. **Installing Feature 005 invalidates any proven release profile.** The profile pins application files, hooks and the database schema (`APP/services/release_sources.py:source_digest`, `runtime_digest`, `schema_digest`). Release then refuses to run until the profile is proven again. This is safe, but release must be re-qualified with Feature 005 installed. No Feature 003 file is changed.
2. **The real enabled profile had not been exercised at design time** (it was on 2026-12-19 and 20, phase `b`). All earlier issuing tests ran through a test-only candidate profile with `led_release_enabled` false. The end-to-end test must use the real path.
3. **Moving the planning day can change quantities.** Forecast rounding is cumulative from the current day (`APP/adapters/material_planning.py:snapshot`, variable `start`). A requirement recalculated tomorrow may differ by small amounts without any business change. The proposal is then reported as changed and needs a new revision. The design accepts this strict result; how often it happens must be measured.
4. **A proposal need not be approved on the release day.** Requirement identity does not include the run. A proposal approved earlier still matches a new same-day run if identities and quantities are unchanged.
5. **One procurement round at a time.** Activation of a new run requires all earlier obligations to be fully received (`APP/services/release_control.py:_terminal`). Proposals for other Items approved meanwhile stay decision support.
6. **Payment Term rows may share a term name.** The native update writes to every row with the same term. Such rows fail the arithmetic check in the schedule rules and become undetermined.
7. **Combined orders need a native setting.** `ERP/buying/utils.py` refuses repeated Items unless Buying Settings allows them. The page reads and reports the setting; it does not change it.

## Established by source only: needs runtime verification

| ID | Assumption | Verified by | Bằng chứng chạy thật (2026-12-20) |
|---|---|---|---|
| V1 | One PO can hold several rows linked to different MRs of the same Item and pass lineage checks | T031 | Có. Một PO 12 dòng trỏ tới 12 dòng MR cùng vật tư (verification.md); phase `b` cuối đặt PO cho 11 yêu cầu |
| V2 | One MR row can be ordered by two PO rows with different delivery dates | T031 | Có, từ giai đoạn trước: hai đợt giao trên một dòng MR (verification.md) |
| V3 | Native minimum check accepts the total of several rows on one PO | T031 | **Chưa có bằng chứng chạy thật.** Chỉ có test engine (AC-40) |
| V4 | The real release profile can activate and issue on a newly installed site | T030 | Có. Phase `b` trên mã nguồn cuối |
| V5 | Advance allocation on an invoice moves the Payment Entry reference and keeps the original PO | T032 | Có. Phát hiện khi chạy (contracts, "Runtime finding") |
| V6 | State of the advance after cancelling the invoice, with default Accounts Settings | T032 | Có. Hủy hóa đơn, tạm ứng thành Unallocated (phase `c`, AC-29) |
| V7 | Schedule rows after payment with and without a payment term (S9 a and b) | T032 | **Một phần.** Chạy thật trường hợp thanh toán không gắn kỳ hạn (S9 b); trường hợp có gắn (S9 a) chỉ có test không cần site |
| V8 | PO and invoice tax can be attributed to rows when all taxes are percentages of net total | T032 | Có. Thuế 10% trên PO và hóa đơn; trường hợp không xác định được bị loại khỏi tổng (phase `c`) |
| V9 | Field permission level 1 hides commercial fields in form, list, report and API reads | T029 | Có. Phase `a` và 269 lần truy cập trực tiếp |
| V10 | Frequency of changed quantities when only the planning day moves | T030 | Đo ở giai đoạn trước bằng ngày mô phỏng (4/362 dòng đổi). **Không chạy lại trên mã nguồn cuối** |
| V11 | Quotation lead time left empty is stored as zero | T029 | **Chưa có bằng chứng chạy thật** |
