# Feature 005 final qualification

**Date**: 2026-12-20 01:21 UTC (site date 2026-12-20) · **Site**: `led-f005-test.localhost` (isolated, synthetic data) · **Status**: submitted for human acceptance, not accepted.

This report replaces the version of 2026-12-19 17:38 UTC, which is kept in the earlier evidence package. [verification.md](verification.md) stays unchanged as the first record.

| Evidence class | Meaning |
|---|---|
| **New** | Run in this stage on the final source |
| **Reused** | Run in the previous stage. The files it depends on did not change; the reason is given |

**Tóm tắt.** Đã xác minh 52/52 tiêu chí trên mã nguồn cuối. AC-52 đã được sửa: thay đổi dữ liệu nguồn trước hoặc trong lúc phê duyệt bị từ chối trước khi lưu. BR-006 giữ nguyên. Hồ sơ phát hành Feature 003 đã được thẩm định lại trên mã nguồn cuối, sau đó tắt phát hành. Số tiền khớp tuyệt đối (chênh lệch 0 VND). Phù hợp để trình diễn và nghiên cứu, **chưa** sẵn sàng vận hành hằng ngày: phê duyệt mất 174 đến 291 giây, bàn giao đến 395 giây. Quyết định nghiệm thu thuộc về chủ dự án.

## 1. Starting state of this stage

| Item | Found |
|---|---|
| Worktree, branch, HEAD | `feature005-specification`, `005-procurement-cash-flow-planning`, `486ae41c6d47b2ecf2e16b684d536b9a1144ba43` |
| Git | Nothing staged or committed. All earlier work was kept |
| Source | Fingerprint `b31f7972…`, equal to the qualified source of the previous stage |
| Site | Release disabled, 25 protected configurations unchanged, 43 obligations terminal |
| Earlier package | `feature005-final-qualification-v2-20261219T1738Z.zip`, checksum verified, not changed |

## 2. Owner decisions and what changed

| Decision ([text](owner-decision-ac52.md)) | Change |
|---|---|
| 1. No approval on changed source data. BR-006 unchanged | An approval is decided and saved while the planning sources are held. See the [correction report](ac52-correction-report.md) |
| 2. Approved forecasts may coexist; explicit choice in a conflict | The planner must confirm the forecast at hand-over when several cover the demand. The choice is kept in the history and shown to the officer and the approver |

Two display defects reported earlier were corrected with the same change: an amount could break over two lines, and the "busy" message showed an internal line.

**Feature 003, Frappe, ERPNext and frozen research were not changed.** The scope of T044 to T052 was reviewed: all nine tasks are inside the approved scope ([review](convergence-review.md)).

## 3. AC-52

| Case | Result |
|---|---|
| **The earlier defect**: 1,000 units received as the calculation starts | **Refused before saving.** Projected stays 0 VND |
| Stock receipt, Sales Order, Purchase Order, Material Request just before the sources are held | Refused, four of four |
| Native writers while the sources are held | Waited about 2.2 s and were then saved |
| Later change after a valid approval | Next check reports "Changed"; 2,574,000 VND move to "Needs review" |
| Open native transaction of 3 s and 22 s | No deadlock. The change was seen; the second approval gave up after 15 s |
| Approval killed during the calculation and while the sources are held | Nothing saved, no lock kept |
| Competing, doubled and repeated approvals | One approval, one history entry |
| Supplier, approver role or forecast changed during an approval; failure during a replacement | Refused in all three; both proposals kept their state after the failure |

| Time | Value |
|---|---|
| Complete approval | 174 to 181 s in phase `protected`; 270 to 291 s in phase `closure`, when the site held more purchase documents |
| Sources held | 6.7 s shortest, 7.0 s median, 9.1 s longest (9 measurements, 26,400 rows) |

Details, reasons and limits are in the [correction report](ac52-correction-report.md).

## 4. Release qualification on the final source

Phase `b`, 23 of 23 executed checks passed.

| Fingerprint | Value |
|---|---|
| Source | `cd0acbbffb2d44eb593aba13cb1755939cce4893a6cef895ba20d9291192ad9e` |
| Manifest | `8ee84d65db40cf108fbba6c6279839f99dd8c12c720550f47ca8acfa8ad34be9` |
| Runtime | `b34ec88093054fbf5487959eece3d2d5303b862e9a2a279851f0f1888dd56520` |
| Schema | `ff593102bc8e8402e7d17e80528b7d0276cb29e74e34231cc739611f33a2147e` |
| Profile | `bounded-source-fence-v1` |

| Step | Result |
|---|---|
| Activation while release is disabled | Refused |
| Candidate activation, review and issue behind the complete source lock | Passed. 26,550 rows, lock held 7.1 to 7.3 s |
| Issue without a renewed review; activation by a planner | Refused |
| Exact retry of an issue | Same requests returned |
| Stock changed before issue | Refused, then accepted after the stock was restored |
| Native stock posting during an issue | Waited 9.9 s, then completed |
| **Genuine profile with a wrong source fingerprint** | **Refused** |
| **Genuine profile with the real fingerprints** | **Accepted** on this site only |
| Genuine activation and release | `LED-MRP-00109`, revision 11; 13 Material Requests for `LED-PP-00069` |
| End of phase | Release disabled, confirmed by a separate readback |

**Attempts.** The first run also accepted the genuine profile, then stopped at native purchasing (12 passed, 1 failed). 364 housings received in earlier runs covered the demand, so the plan left only 4 rows to buy. The test now uses that stock with a native Stock Entry first. Only a test file changed. The failed report is kept (`phase-b-attempt1.json`). The first run of phase `a` met the same cause: two checks found no housing left to buy. It was stopped, the setup corrected in the same way, and the phase repeated in full (`phase-a-attempt1.log`).

**Settlement.** Every issued request was completed with native orders and receipts. The preflight reports 68 terminal obligations, so a later qualification is not blocked. No status was forced and no ledger was written directly.

## 5. Financial and lineage reconciliation

Housing, 42,000 VND plus 10% tax (46,200 VND). Phase `b`, native documents, VND:

| Step | Not requested / requested / on order / received | Projected | Committed | Payable | Paid | Total |
|---|---|---:|---:|---:|---:|---:|
| 13 requests released | 30 / 165 / 0 / 0 | 9,009,000 | 0 | 0 | 0 | 9,009,000 |
| `PUR-ORD-2026-00043` for 11 requests | 30 / 24 / 141 / 0 | 2,494,800 | 6,514,200 | 0 | 0 | 9,009,000 |
| Half of the planned advance paid | 30 / 24 / 141 / 0 | 2,494,800 | 5,537,070 | 0 | 977,130 | 9,009,000 |
| 50 received | 30 / 24 / 91 / 50 | 2,494,800 | 5,537,070 | 0 | 977,130 | 9,009,000 |
| `ACC-PINV-2026-00032` with the advance moved to it | 30 / 24 / 91 / 50 | 2,494,800 | 4,204,200 | 1,332,870 | 977,130 | 9,009,000 |

The stages always add up to 195. Unexplained balance: 0 VND.

| Case | Result |
|---|---|
| Order of one unit above a request | Refused by ERPNext; no stage changed |
| Replacement after the partial purchase | `LED-PP-00071` replaces `LED-PP-00069`. New need 80 = 30 never requested + 50 whose received units served earlier demand. Projected 4,804,800 = (24 released but not ordered + 80) × 46,200 |
| Linked order cancelled, then amended | 11 units returned from "on order" to "requested". The amended order gave "Needs Review" |
| Independent order of 10 | Committed, never linked |

## 6. Regression

| Check | Result | Class |
|---|---|---|
| Python, no site | 472 run, 472 passed, 0 skipped (462 before this stage) | New |
| Page tests | 13 run, 13 passed (12 before) | New |
| Scenario arithmetic S1–S14 | All figures verified | New |
| Phase `protected` | 11 passed | New |
| Phase `b` | 23 passed; the moved planning day could not run without clock simulation | New |
| Phase `settle` | 3 passed | New |
| Phase `closure` | 16 passed | New |
| Phase `a` | 20 passed | New |
| Phase `c`, `c-full-advance`, `attachments` | 15, 1 and 1 passed | New |
| Native access over HTTP | 269 requests as nine users, 269 passed | New |
| Browser: Workspace entry, journey with forecast choice, interrupted approval, payments and refused roles | All passed, see the notes below | New |
| Payment and linked workloads | Passed, totals exact; 500 linked proposals refused above the 5,000-row limit, no partial total | New |
| Moved planning day: 4 of 362 rows changed | The planning calculation did not change | Reused |
| Frozen experiments EXP-01, 02, 03 | Not run, by rule. Files unchanged | – |

**Browser notes.** Chromium, real sign-in for each role.

| Step | Result |
|---|---|
| Forecast choice | 6 other Approved versions covered the demand. Hand-over stayed disabled until the planner confirmed `LED-FC-00102` |
| Officer | Compared suppliers, saved a choice with a reason, submitted `LED-PP-00087`. Opening the native MRP run was refused (403) |
| Page reloaded and approval clicked again while one was running | The page still showed Pending Approval. The second approval was refused after 15 s with one plain message. The first finished once |
| Payments for three finance roles, 420-pixel width, keyboard, two restricted users | Passed; both restricted users refused (403) |
| The two earlier display defects | Not seen again: amounts stay on one line, and no internal text stands above the message |

The browser script stopped three times before it passed. Each cause was in the script: it opened the page before the ERPNext home screen had finished, counted column headings as amounts, and read a message while it was fading in. A fourth one, reading the page before its first request, was found and corrected in a check between the runs. The reports and screenshots of these attempts are kept. One stop also ended the web server during an approval: the proposal stayed Pending Approval and no lock remained.

## 7. Performance

| Action | Time |
|---|---|
| Hand-over, requirement check or approval | 174 to 291 s in the phases. In the browser: approval 280 s, hand-over **395 s** (176 s each in the previous stage). The time grows with the purchase documents stored on the site |
| Protected part of an approval | 6.7 to 9.1 s. Native saving in every Company waits during this time |
| Payment projection, 1,000 orders, 2,000 invoices, 5,000 payments | 2.9 s, 33 SQL statements, totals exact |
| 350 linked proposals, 4,900 requests | 21.5 s, totals exact |
| List of recent plans (reused, 29 plans) | 36 s; opening a plan by link avoids it |

| Use | Assessment |
|---|---|
| Demonstration and research | Ready |
| Daily operation | **Not ready.** An approval takes minutes, longer than common web and proxy timeouts. Other approvals of the same Company wait up to 15 s and must then be repeated |

## 8. Tasks and criteria

**Tasks**: T001 to T052 were complete before this stage. T053 to T058 were added for this stage and are done: 58 of 58. T058 covers the report and the package only. **Acceptance itself is the owner's.**

| Criteria | Status | Main evidence on the final source |
|---|---|---|
| AC-01 to AC-13, AC-23, AC-39 to AC-41 | **Verified** | Engine, source and scenario tests; phase `a` |
| AC-14, AC-15, AC-17, AC-18, AC-20, AC-22, AC-46 | **Verified** | Phases `a`, `closure`, `protected` |
| AC-16, AC-21 | **Verified** | Phases `closure`, `b` |
| AC-19 | **Verified** | `closure` for version cases, `protected` for the explicit choice |
| AC-24 to AC-26, AC-42 to AC-44, AC-48 | **Verified** | Phase `b`, `settle` |
| AC-27 to AC-33, AC-49, AC-50 | **Verified** | Phases `c`, `c-full-advance`, `b`; payment tests |
| AC-34, AC-35, AC-45, AC-47, AC-51 | **Verified** | Phases `a`, `c`, `attachments`; native access |
| AC-36, AC-37 | **Verified** | Effect checks in every phase; 363 earlier tests |
| AC-38 | **Verified**, the two earlier display defects are corrected | Page tests, browser and screenshots |
| **AC-52** | **Verified** (was open) | Phases `protected`, `closure` |

**Count: 52 of 52 verified.** This is a result of tests on the isolated site, not an acceptance.

Every criterion is mapped to tasks and tests in [traceability.md](traceability.md).

## 9. Limits of this evidence

- Synthetic data on one isolated site. This is not proof of production behavior.
- Each approval makes native saving wait for 7 to 9 seconds in every Company. The time grows with the data.
- If other users keep saving for more than 15 seconds, an approval is refused and must be repeated.
- Above 20,000 rows in one source table or 100,000 in total, approvals are refused.
- Hand-over, refresh and submission record a check at a point in time. Only an approval is protected.
- The accepted Feature 004 page still offers the newest Approved forecast first when a material plan is calculated. Feature 005 asks for the choice at hand-over.
- A linked order closed in ERPNext, even after full receipt, makes planning refuse its rows until it is reopened. This is accepted Feature 003 behavior.
- Browser evidence covers Chromium only. No proxy stood in front of the site.
- The design-review checklist belongs to the reviewer and stays unmarked: 32 items open.

## 10. Site safety

Read back at 01:21 UTC, after the last test (`final-site-readback.json`):

| Check | Result |
|---|---|
| Source, manifest, runtime and schema fingerprints | Identical to the frozen values in section 4 |
| Release on the isolated site | Disabled and not available |
| Protected configurations of other sites | 25 of 25 unchanged |
| Release authority | `LED-MRP-00109`, revision 11, from phase `b` |
| Obligations issued by Feature 003 | 68, all terminal |
| Planning locks | 50 names checked, none held |
| Other database sessions of the site | None |
| Git | Branch `005-procurement-cash-flow-planning`, HEAD `486ae41c…`, nothing staged or committed |
| Reviewer markers | Unchanged: 32 open in the design review |
| Earlier evidence packages | Not changed |

The web server and browsers started for the tests are stopped. The isolated Redis on port 16505 was already there and stays.

## 11. Recommendation

**Accept for demonstration and research. Do not enable for daily operation.**

1. The owner decides on acceptance. No criterion is open, and no exception to BR-006 is needed.
2. Please note the cost of the correction before accepting: native saving in every Company waits 7 to 9 seconds per approval.
3. Before operational use: a shorter requirement calculation. It is now slower than in the previous report, because the site holds more purchase documents.
4. Commit, push, merge, deployment and Feature 006 need separate authorization.
