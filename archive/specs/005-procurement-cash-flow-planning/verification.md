# Feature 005 recovery and verification

## Decision at the human acceptance gate

The evidence package records implementation status, operational qualification, native reconciliation and the remaining verification gaps. Human acceptance is pending.

**Tóm tắt.** Đã khôi phục worktree và giữ lại các thay đổi, chứng từ mô phỏng và báo cáo của phiên trước. Các kiểm tra độc lập xác nhận luồng đề xuất, nhiều bước mua hàng gốc và đối chiếu công nợ. Hồ sơ phát hành Feature 003 đã chạy thành công trên site cô lập trước các bản sửa cuối. Site hiện tắt phát hành. Cần tái thẩm định hồ sơ theo fingerprint mã nguồn cuối và hoàn tất các tiêu chí còn mở trước khi nghiệm thu.

## Recovered implementation

The actual checkout was `/workspace/development/lmd-bench/feature005-specification` on `005-procurement-cash-flow-planning` at `486ae41c6d47b2ecf2e16b684d536b9a1144ba43`. It pointed to the expected repository and active feature directory. There was no staged diff. Claude had left 13 modified tracked files, both calculation engines, the native adapters, proposal service, two DocTypes, page, tests and the full Feature 005 design uncommitted. The 04 BPMN existed behind the root ignore rule. The initial tracked patch, original untracked source archive, initial status and separate copy of the 04 BPMN preserve the starting state.

The last Phase A evidence recorded 19 passes. In Phase B, the earlier release profile reached genuine-profile enablement on the previous source fingerprint. A subsequent lineage check failed stale-source validation. Recorded native state confirmed that five Draft Material Requests and their Claims had already committed. Phase C had posted independent transactions and recorded three failing checks, including two that treated the invoice allocation as a discrepancy and one that assumed identical Committed amounts without payment access. The site already existed with its migrations and users. Its original transactions and reports were retained.

The installed Spec Kit 1.4.5 Implement and Converge workflows were followed from the repository skill files. The session had no direct workflow command dispatcher. The published Constitution was 2.0.0. The T1–T8 approval and corrections dated 19 December 2026 governed this recovery. The design checklist retains all 32 reviewer-owned unchecked markers and the requirements checklist retains its 16 checked markers.

## Findings and corrections

| Severity | Cause and effect | Correction and evidence |
|---|---|---|
| High | ERPNext retains the historical advance on the PO after funds move to an invoice. Comparing that value with the remaining PO allocation produced false discrepancies. Applying it without Payment Entry access overstated the deduction. | Compare historical cash to the native advance field and subtract only the current allocation from Committed. Show the affected open value under Unresolved when the viewer lacks the allocation evidence. Verified in Phase C and the full-advance case. FR-018, FR-022, BR-015, AC-27–AC-30, AC-49. |
| High | A payment with a deduction spread over several references could report the amounts before the deduction as Paid. A cross-Company link could also affect the set returned by the financial traversal. | Put the ambiguous cash and deduction in Unresolved, bind connected document selection and billed row calculation to Company and exact PO children, and enforce native identity visibility on financial references. Site-free regressions and Phase C. FR-017, FR-018, FR-021, FR-022, AC-30, AC-35, AC-45. |
| High | Draft linkage used the Claim quantity without verifying the current MR child. Receipt and invoice identities were missing from the proposal view. | Reuse the native draft identity and precision validator. Expose proven receipt links and verify invoice children against their PO and receipt references, with native read checks. Display invoiced quantity separately from the exclusive stock stages. FR-020, BR-014, AC-24, AC-26, AC-48. |
| High | The combined projection could display a subtotal when tax was undetermined. Forecast references could remain marked as verified after their saved version was retired. | Withhold combined totals for incomplete tax or unsupported native currency and exclude proposals whose saved Forecast Version is no longer approved. The broader overlapping-new-version case remains open until it has its own evidence. FR-013, FR-017, BR-010, AC-19, AC-50. |
| High | Qualification reused already issued obligations. The first continuation attempted a new plan with draft claims outstanding. After settlement, an early carton window still selected the same identities, now on submitted requests. | Completed the five exact carton requests through native ERPNext on the isolated site, using PO `PUR-ORD-2026-00014` and receipt `MAT-PRE-2026-00001`. Changed the qualification fixture to select unused obligation identities. The original failed attempts and worktree state are preserved. T030, T031. |
| High | Partial receipts can be allocated by MRP to older demand outside the proposal window. Replaying only the proposal rows falsely marked a valid proposal as changed. | Replay verified receipt, order, and residual request stages through the accepted MRP calculation on the original full snapshot. Select the proposal window after allocation. A site-free regression reproduces the earlier demand case. FR-013, BR-014, AC-48. |
| High | The standard File owner shortcut could retain access after Company access to a supplier rule was withdrawn. | Bind only private evidence to the saved rule. Scope both File permissions and download access to the rule and preserve ordinary File behavior. The native permission check passed for a maker, auditor, other Company, revoked uploader, and restored permissions. FR-008, FR-022, AC-47. |
| Medium | The saved-run route fetched the list of all allowed plans before opening the selected one. The native list permission hook inspected the entire MRP Run history. | Navigate directly to the named plan and apply its server-side permission check. The workspace picker checks a bounded set of recent Company candidates. The direct route returned normally in Chromium after the change. FR-003, FR-023, AC-38. |
| Medium | Several T038 correction references were missing from the traceability and design checklist text. The 04 BPMN was ignored. | Added BR-014, BR-015 and AC-47–AC-52 traceability, synchronized the operating guide and updated checklist references. The task owner’s marker states were preserved. Added the narrow 04 BPMN allowlist. XML validation confirmed unique IDs and preserved the existing business flows in models 02 and 03. T035, T038. |

## Boundaries and permissions

Feature 005 exposes the three Desk views and uses new proposal and supplier-rule DocTypes. Calculation stays in the pure engines. Source adapters read native records, and the proposal service owns writes, state transitions and approval. The accepted Material Planning snapshot and Feature 003 release workflow remain separate. Proposal approval affected no watched native document, Claim, release record, stock record or ledger row in the recorded Phase A effect check. The Phase C read-only check repeated the native effect comparison for the payment view.

Role permissions preserve the existing 120-row matrix. The Feature 005 custom DocTypes declare their approved operational and commercial field roles. The verifier separately counts the nine Feature 005 rows, including Item Price Read, Payment Terms Template Read and the isolated Accounts Manager Purchase Order Read exception. The last grant was observed to allow Read while refusing create, write, submit, cancel, delete and export. Company and warehouse restrictions, withdrawal of permissions, actor separation and field-level price protection have specific Phase A or Phase C evidence. A manager uses the proposal’s authorized evidence and retains the native scope checks. Finance can see scoped projected figures without receiving the proposal document. A stored proposal can reference its source run by the approved level-zero provenance fields. Direct source access remains permission controlled.

The proposal lock serializes competing approvals in the tested cases. The purchase workflow lock is taken for the current committed-source read, and proposed changes persist on the writer transaction. A concurrent native writer outside that workflow lock can alter sources between the read and the write. The report keeps that race and the overlapping-new-forecast case open for dedicated verification. Source approval does not replace Feature 003’s operational source fence and exact native quantity checks.

## Verification evidence

| Check | Pass | Fail | Skip or limitation |
|---|---:|---:|---|
| Recovered pre-feature site-free baseline | 363 | 0 | Three frozen experiment modules were excluded by the established runner |
| Current site-free tests | 452 | 0 | 0 test skips. All 363 baseline test names passed again. |
| Current JavaScript tests | 11 | 0 | 0 skips |
| S1–S14 reference arithmetic | 1 | 0 | All assertions in the scenario verification script |
| Recovered Phase A | 19 | 0 | Role and lifecycle evidence on pre-recovery code paths. Acceptance labels were checked against the current specification. |
| Phase C | 14 | 0 | Native payments, invoice schedules, withholding and read-only effects |
| Full advance supplement | 1 | 0 | Actual order, payment and invoice, independent of release qualification |
| Payment workload | 9 | 0 | Synthetic rows in temporary tables on the admitted MariaDB connection |

The isolated runtime resolved Frappe 16.56.0, ERPNext 16.54.0 and led_planning 0.1.0. Site and database identities were `led-f005-test.localhost` and `led_f005_test_20261219`. The fixture database had its own user. Dedicated loopback Redis used port 16505. The shared site root and protected configuration checks passed admission. The test application resolved to this worktree. The evidence ZIP contains each phase report, execution output, replay commands and the final source inventory.

### Financial reconciliation

| Native evidence | Committed | Payable | Paid | Reconciliation |
|---|---:|---:|---:|---|
| 300-unit order before advance | 13,860,000 | 0 | 0 | 300 × 42,000 plus 10% VAT |
| Advance posted | 9,702,000 | 0 | 4,158,000 | Original order value conserved |
| 200-unit invoice after 2,772,000 allocation | 3,234,000 | 6,688,000 | 4,158,000 | 200,000 price variance plus 20,000 tax variance. Zero unexplained balance. |
| After payment of 3,000,000 | 3,234,000 | 3,688,000 | 7,158,000 | Future cash fell by the payment amount |
| Full allocation on separate order `PUR-ORD-2026-00019` | 4,620,000 | 5,302,000 | 4,158,000 | `ACC-PAY-2026-00023` to `ACC-PINV-2026-00022`. Zero unexplained balance. |

All amounts in the table are VND. The changed-rate case used PO `PUR-ORD-2026-00015`. After partial allocation, 1,386,000 remained on the PO and 2,772,000 was on the invoice. The separate invoice-cancellation check verified that the orphaned amount became Unallocated and did not recreate a planned advance. Other Phase C checks covered an independent invoice, open credit, deduction, unattributed schedule balance, unknown tax, close, verified and pending projections and withheld figures.

The S1 arithmetic asserts 1,930 net units over six rows. The S8 reference arithmetic checks 30,624,000 VND including advisory amounts and 25,344,000 VND excluding them. Native site scenarios used the quantities produced from that day’s fixture data. S12 tests prove the exclusive 1,000 requested, 1,000 ordered, 600 received example as 600 received and 400 outstanding. Runtime lineage status is recorded separately below.

### Performance

| Open POs / rows | Invoices | Payment references | Median time | Warm SQL statements |
|---|---:|---:|---:|---:|
| 50 / 200 | 100 | 100 | 0.072 s | 31 |
| 300 / 1,500 | 600 | 1,000 | 0.593 s | 31 |
| 1,000 / 5,000 | 2,000 | 5,000 | 5.518 s | 31 |

The first small run loaded more framework metadata and issued 36 statements. Peak Python allocations in the measured samples were 33.5 MB cold at small size, 8.0 MB at medium size and 27.5 MB at the limit. Each response reconciled the constructed balances and returned one page of detail. Persistent source counts and modification timestamps matched before and after. This measures the native payment workload with one supplier. It does not measure a site populated with hundreds of linked proposals or a large number of distinct supplier payment-term fallbacks. Proposal lineage still reads native documents per Material Request and can scale with the number of linked rows.

### Native release and purchasing

Feature 003 qualified its genuine `bounded-source-fence-v1` profile on the isolated site, rejected a mismatched source digest, activated `LED-MRP-00042` at revision 4 and issued housing requests. The candidate qualification also exercised source freshness, exact retry and a real native stock writer waiting for the fence. The first lineage assertion compared whole-number strings with different decimal formatting after the requests had committed. Recovery validated the recorded profile and reused those requests.

| Native evidence | Observed result |
|---|---|
| `LED-PP-00031`, Claims 00043–00056, MR 00011–00024 | 212 units split into 30 not requested and 182 requested. Exactly 14 submitted requests. |
| `PUR-ORD-2026-00021` | 12 native PO lines referencing 12 exact MR children. 158 units ordered, 24 requested, 30 still unrequested. Projected 2,494,800 VND and Committed 7,299,600 VND before the actual advance. Zero unexplained balance. |
| Linked advance | 2,189,880 VND planned. A payment of 1,094,940 left 1,094,940 planned. The future amount plus Paid remained 9,794,400 VND. |
| `MAT-PRE-2026-00003` | 56 units received. The actual later state held 30 not requested, 13 requested, 113 on order and 56 received. Two recalculations after the full-snapshot correction returned zero differences. |
| `ACC-PINV-2026-00023` | Four exact invoice-to-receipt and invoice-to-PO children, 56 units total. The retained invoice moved the advance and reconciled with zero unexplained balance. Combined finance could see the invoice and quantity. The planner could see neither. |
| Cancellation, amendment and split | Native cancellation returned quantity to Requested. An amended PO entered Needs Review. Two deliveries on one exact MR child retained the correct total. The test fixture used isolated Administrator authority for native cancellation after the ordinary purchasing role refused. |
| Independent and different-supplier orders | An independent 10-unit PO added 462,000 VND to Committed with identical proposal stages. A genuinely linked PO with another supplier retained quantity coverage and displayed the warning. Disabling a selected supplier excluded its approved projection while keeping the native order. |
| `LED-PP-00032` replacing `LED-PP-00031` | The accepted MRP found 86 units still required, including 56 whose receipts served earlier demand. The old approval was superseded. Its already released residual and the new requirement contributed once each. |

The source fingerprint changed after the genuine release test because of the subsequent freshness, attachment and page corrections. The final site has release disabled. The accepted terminal-obligation preflight currently refuses a new activation while the partly received housing obligations remain open. A new qualification on the final fingerprint requires those obligations to reach the accepted terminal state. The site’s real test orders, receipts and invoices remain available for review.

### Evidence limitations

The baseline and current source reports establish regression coverage through the named tests and native cases, while the following remain separately visible in the checklist.

- The final code fingerprint still requires genuine Feature 003 qualification. The protected-site settings stayed unchanged.
- An overlapping newly approved Forecast Version needs a dedicated runtime case for old-proposal freshness. A retired saved version is excluded from current projection.
- Actual approval contention, explicit replacement, idempotent retry and withdrawn permission were exercised. A native source update after the committed read and before the proposal write still needs an instrumented exercise.
- Closure, amendment, independent order, split and wrong-supplier paths passed on the isolated site. Native source-term display, every export and import surface, and workload scaling over many distinct suppliers or heavily linked proposals have less coverage than the primary cases.

### Browser and usability

Chromium recorded a one-click entry from the LED Planning Workspace, a direct saved-run request, and role-specific access. The planner saw 2,508 required chips in the daily fixture and handed that plan over to `LED-PP-00033`. The Purchasing Officer’s direct MRP Run request received HTTP 403. The comparison displayed prices and shortages in an actual browser response. This saved run still had earlier shortages, so the comparison showed no recommendation and the officer recorded a reason for an advisory selection.

The first browser routes reproduced a slow native run list. The direct saved-run route was corrected and returned in 8.3–16.3 seconds in the recorded sessions. The Workspace shortcut opened the page in one click. The server continued processing after the test harness timed out on hand-over and on approval. The hand-over returned HTTP 200 at 12:07:26 UTC and the approval returned HTTP 200 at 12:16:02 UTC. The replay reused the committed draft and approval. The manager view showed “Approved as a purchasing decision. Nothing has been ordered.” The comparison also exposed duplicative draft results, which the final editor rendering removes. Proposals with linked purchasing now show the link status in the header.

Payment Projection was checked as a combined finance/manager user, an Accounts Manager and a Purchasing Officer. The last role’s unavailable categories and combined amount were withheld. An auditor opened a view by keyboard and the test found zero visible unlabeled inputs there. The narrow 420-pixel viewport had no page-width overflow. Out-of-Company and restricted-warehouse role sessions both received HTTP 403. The final browser report has eight passed observations, and the separate Workspace entry check passed. Earlier browser reports retain the exact traces and failure screenshots.

### Movement of the planning day

With the same committed native evidence before and after, the accepted planning calculation was run for 19 December and a simulated 20 December 2026. Of 362 distinct row identities, four had a changed quantity or left the active set. Both reads were rolled back. No system clock or persisted planning date changed. The observed calculations took approximately 116 seconds each on the verified fixture; this is an operational demonstration sample. The browser approval on that fixture took several minutes, and the profiler results and app design should be reviewed on representative planning data before any operating-environment rollout.

### Final gate and preservation

The final site admission verified 25 protected configuration fingerprints. The site release switch was false, the feature reported release unavailable and the tested proposal lock keys were free after the browser workflow. The active authority record remains as evidence for revision 4 and earlier release events. Read-only preflight returned “A previous purchase obligation remains open.” The earlier genuine profile differs from the final application fingerprint. Completion of outstanding native obligations through the accepted Feature 003 process is the dependency for a new qualification on the final source.

The accepted checkpoint and branch history were preserved. The evidence archive includes the final Git status, tracked and untracked diffs, file hashes, the recovered worktree state, source, phase reports, screenshots and reproducible test drivers. Repository checks showed no staged changes. There was no commit, push, merge or deployment. The isolated web process started for the task was stopped after browser testing. The existing database and Redis runtime were retained.

**Kiến nghị nghiệm thu.** Dùng bộ bằng chứng để duyệt luồng nghiệp vụ đã kiểm chứng. Trước khi nghiệm thu toàn bộ, hoàn tất các nghĩa vụ mua đang mở theo luồng gốc, tái thẩm định Feature 003 trên mã nguồn cuối, và chốt cách xử lý nguồn thay đổi giữa kiểm tra và lưu quyết định cùng quy tắc phiên bản forecast mới chồng kỳ.

## Task status

| Task | Recovered state | Final state | Evidence or gap |
|---|---|---|---|
| T001 | Implemented and verified | Implemented and verified | Recovered 363-test baseline, checkpoint, clean index and exact worktree status. |
| T002 | Implemented, verification pending | Implemented and verified | Reused function signatures recorded and exercised by the site and unit suites. |
| T003 | Implemented and verified | Implemented and verified | Owner approval matched the isolated site, database and grant scope. |
| T004 | Implemented, verification pending | Implemented and verified | Installed proposal schema, migration log, state and level-one price checks. |
| T005 | Implemented, verification pending | Implemented and verified | Company, validity, overlap and fixed evidence fields checked. Native private evidence followed a revoked and restored Company permission. |
| T006 | Implemented, verification pending | Implemented and verified | Guarded proposal operations and both DocType permission hooks exercised. |
| T007 | Implemented, verification pending | Implemented and verified | Preserved baseline matrix and exercised isolated native permission checks in Phase C. |
| T008 | Partially implemented | Partially implemented | Recovered Phase A covered forced edits, sharing and deletion. Native import and all export surfaces remain unproven. |
| T009 | Implemented and verified | Implemented and verified | Consolidation, window, blocked and past requirements covered by engine tests. |
| T010 | Implemented and verified | Implemented and verified | Identity, quantity, date and digest behavior verified by engine tests and Phase A. |
| T011 | Implemented and verified | Implemented and verified | Recovered Phase A exercised real plans, correct role handover, retry and changed-stock refresh. |
| T012 | Implemented, verification pending | Implemented and verified | Requirement view and saved-run entry point exercised by JavaScript tests. |
| T013 | Implemented and verified | Implemented and verified | Reference arithmetic and engine tests cover quantity, dates, ranking and release fit. |
| T014 | Implemented and verified | Implemented and verified | Engine outputs verified, including differences between feasibility and release compatibility. |
| T015 | Implemented, verification pending | Implemented and verified | Native source precedence inspected and validity/currency cases exercised by source tests. |
| T016 | Implemented and verified | Implemented and verified | Server comparison, saved selection, planned advance and withheld planner prices exercised. |
| T017 | Implemented, verification pending | Implemented and verified | Supplier comparison explanations and role-specific controls exercised in unit UI tests. |
| T018 | Partially implemented | Partially implemented | Recovered Phase A tested competing approval and invalid source. Some cases have site-free evidence only. |
| T019 | Implemented, verification pending | Partially implemented | Lifecycle and serialized approval exercised. The native source race after the committed read remains open. |
| T020 | Implemented, verification pending | Implemented and verified | Decision actions, restrictions and status messages exercised in JavaScript tests. |
| T021 | Partially implemented | Partially implemented | Linkage tests cover the exclusive stages and substitutions. Native variants have separate checks below. |
| T022 | Partially implemented | Implemented and verified | Exact purchasing path exercised in the native resume and site-free tests. Receipt and invoice view changes also have unit evidence. |
| T023 | Partially implemented | Implemented and verified | S7–S14 arithmetic and application payment tests executed. |
| T024 | Partially implemented | Implemented and verified | Engine projections, totals, advances, cancellations and reconciliation checked in Phase C. |
| T025 | Partially implemented | Implemented and verified | Payment-native reads live in payment_sources.py and were exercised by Phase C and the MariaDB workload. |
| T026 | Partially implemented | Implemented and verified | Phase C checked category and role rights, combined totals, warehouse scope and Company withholding. |
| T027 | Partially implemented | Implemented and verified | Payment UI exercised by JavaScript tests and the browser evidence when available. |
| T028 | Implemented and verified | Implemented and verified | Driver admitted only the authorized target and executed the site-free suite. |
| T029 | Partially implemented | Implemented and verified | Recovered Phase A 19/19 plus current UI evidence. Exact scenario arithmetic is separate from native fixture quantities. |
| T030 | Implemented, qualification evidence from earlier fingerprint | Partially implemented | The genuine profile activated and issued on the earlier fingerprint. Final-source requalification is blocked by nonterminal native obligations. |
| T031 | Blocked | Implemented and verified | Native cases cover a consolidated order, two split deliveries on the same exact MR child, a partial receipt and the replacement. |
| T032 | Partially implemented | Implemented and verified | Phase C passed 14 checks and the native full-advance supplement passed. |
| T033 | Not started | Partially implemented | Three payment workloads passed. Wall time and SQL were captured; comparable scale evidence for the other views remains limited. |
| T034 | Partially implemented | Implemented and verified | All 363 baseline Python tests passed again in the 452-test suite. Native procurement and accounting checks were performed on the admitted site. |
| T035 | Partially implemented | Implemented and verified | Architecture, role and planning documentation, BPMN annotations and the new process model verified. |
| T036 | Not started | Implemented and verified | This report records commands and evidence. See the UI/UX review below for demonstrable paths and gaps. |
| T037 | Not started | Partially implemented | A repeatable demo and scenario arithmetic are available. The acceptance evidence still has open checks. |
| T038 | Implemented, verification pending | Implemented and verified | Design, contracts, checklist references and traceability reconciled with T038. |
| T039 | Partially implemented | Implemented and verified | Company selection and overlap passed. Evidence follows the Company rule even after the uploader is restricted. |
| T040 | Partially implemented | Implemented and verified | Exclusive stages and replay tested site-free. Actual native results are below. |
| T041 | Implemented and verified | Implemented and verified | Native partial/full advance, payment movement and cancellation reconciled. |
| T042 | Implemented and verified | Implemented and verified | Verified, pending and advisory status and their four aggregate views passed. |
| T043 | Partially implemented | Partially implemented | Recovered real concurrent sessions, withdrawal and scope refusal checks. Latest lock-free and HTTP evidence are below. Additional source interleavings remain open. |

## Acceptance status

| Criterion | Verification status | Evidence or gap |
|---|---|---|
| AC-01 | Verified | S1 reference arithmetic and native Phase A consolidation. |
| AC-02 | Verified | Consolidation engine blocked and elapsed-date boundaries. |
| AC-03 | Verified | S1 arithmetic, application comparison and dynamic native supplier results. |
| AC-04 | Verified | MOQ and multiple boundaries in the engine and S1. |
| AC-05 | Verified | UOM and native stock precision refusal cases in site-free tests. |
| AC-06 | Verified | S2a/S2b reference arithmetic and split comparison in the engine and Phase A. |
| AC-07 | Verified | Required date and one-day-late receipt boundary in the engine. |
| AC-08 | Verified | Supplier and quotation validity, missing price and foreign currency regressions. |
| AC-09 | Verified | Engine case with no feasible choice and explicit shortage. |
| AC-10 | Verified | Fixed ranking tie-break in the comparison engine. |
| AC-11 | Verified | Comparable pre-tax ranking and incomplete-tax warning cases. |
| AC-12 | Verified | Source selection and Item lead-time fallback test. |
| AC-13 | Verified | Missing supplier evidence tested without inferred values. |
| AC-14 | Verified | Selection-reason unit checks and recovered officer submission path. |
| AC-15 | Verified | S5 reference arithmetic, real blocked approval after stock change, and differences reproduced. |
| AC-16 | Partial | Expiry/blocked eligibility covered site-free. Phase A invalidated a live price rather than expiring a native quotation during approval. |
| AC-17 | Verified | Recovered live overlap race accepted exactly one approval and exercised explicit replacement. |
| AC-18 | Verified | Hand-over and approval retry verified live. Submission retry covered by service behavior and tests. |
| AC-19 | Partial | Version identity changes and overlap handling are implemented. Automatic stale behavior for a separate newly approved overlapping version is unproven. |
| AC-20 | Verified | Combined-role self-approval refused in a real session. Service unit cases cover all preparation events. |
| AC-21 | Partial | Immutable submitted content verified. Complete native revision and replacement sequence remains incomplete. |
| AC-22 | Verified | Release-disabled effect check and explicit approval message. |
| AC-23 | Verified | S3 arithmetic and engine evidence confirm feasibility and release compatibility are independent. |
| AC-24 | Verified | S6 exact numbers checked site-free. Native consolidated PO and refresh are tracked separately. |
| AC-25 | Verified | Independent POs passed financial checks; the native same-supplier lineage check is tracked separately. |
| AC-26 | Verified | Native order cancellation and amendment verified. Over-ordering is rejected by the numerical stage check and closed documents are covered by native and source evidence. |
| AC-27 | Verified | Phase C partial invoice and payment reconciled, including 220,000 VND variance. |
| AC-28 | Verified | Full advance supplement verified 4,620,000 committed and 5,302,000 payable. |
| AC-29 | Verified | Native cancellation restored PO quantity and left unlinked advance cash under Unallocated. |
| AC-30 | Verified | Native debit note, unreferenced invoice, payment and deduction tests plus above-open amount unit case. |
| AC-31 | Verified | Exact S8 reference figures plus Phase C dynamic outlook and four total checks. |
| AC-32 | Verified | All S9 schedule rules exercised site-free. Native payment without term attribution reproduced. |
| AC-33 | Verified | Native schedule dates and the actual due-date calculation in Phase C and unit tests. |
| AC-34 | Verified | Officer could read proposal requirement data while direct MRP access was refused. See browser HTTP results. |
| AC-35 | Verified | Company and warehouse refusal, category withholding and native raw-list prices exercised. |
| AC-36 | Verified | Recovered Phase A effect check and current Phase C read-only effect check. |
| AC-37 | Verified | Every baseline site-free test passed again. Native regression evidence stays scoped to the isolated cases. |
| AC-38 | Verified | Three views and requirements verified by JS; see browser workflow and UI/UX findings. |
| AC-39 | Verified | S1/S1b arithmetic and deterministic specific release-compatible recommendation tests. |
| AC-40 | Verified | Minimum checked by grouped order date in engine tests. |
| AC-41 | Verified | Quoted-quantity warning and quote-line disambiguation tests. |
| AC-42 | Verified | S10 reference amounts passed. Native partial replacement is tracked separately. |
| AC-43 | Verified | S11 figures passed site-free. Native plan-to-paid transition is tracked separately. |
| AC-44 | Verified | Native wrong-supplier coverage, supplier disablement and continued native order visibility verified. |
| AC-45 | Verified | Category withholding, planner price protection and combined sums verified. |
| AC-46 | Verified | Same-day submission enforced in service tests and revalidation distinguished in site projection. |
| AC-47 | Verified | Company overlap and selection passed. Native private evidence follows the Company's access, including revocation for its uploader. |
| AC-48 | Verified | 1,000/1,000/600 stage arithmetic, actual release request readback and native receipt checks where available. |
| AC-49 | Verified | Native partial/full advance allocation and cancellation produced no second advance. |
| AC-50 | Verified | Phase C freshness and advisory categories, four totals, and no MRP regeneration. |
| AC-51 | Verified | Recovered live revocation and combined roles plus scoped Phase C rights. |
| AC-52 | Partial | Actual simultaneous approvals and retry covered; full outdated-approval and immediate lock cleanup across all interleavings remain open. |

