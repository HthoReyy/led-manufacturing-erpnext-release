## Current carried limitations — 2026-12-19

- **Features 006 to 008, accepted for demonstration and research only (2026-12-20):** times were measured with three open Work Orders;
  script steps 4, 11 and 12 were verified by API as the role, not by hand on the forms; demo data must be rebuilt for the demo date;
  the older "Claims requiring attention" tile takes 33 to 44 s on the loaded Feature 005 data.
- **Features 006 to 008, stock:** the allocation is an analysis. Another user can still issue the stock. Demand of a Production Plan
  without a Work Order does not compete for material.
- **Features 006 to 008, dates:** one workstation with capacity 1 and equal hours each calendar day. Other operations keep the day offset
  of the native plan. The result is a daily order of work, not an optimal machine schedule. ERPNext does not move Job Cards when a
  Work Order date changes; the page says so.
- **Features 006 to 008, problems:** there is no background scan. The closing time is the time of the check. A problem that appears and
  disappears between two checks is not recorded.
- **Features 006 to 008, chain:** no continuous link from a forecast to the finished-goods Work Orders. A changed forecast is sent to MM or MTS Planning.
- **Integrated journey 001 to 008 (2026-12-20):** one synthetic story, three open Work Orders, one user at a time; no load test. An approval or a
  release step holds source locks for 6 to 10 seconds. Browser steps were pressed by an automated driver; the owner has not operated them.
- **Journey 001 to 009 (2026-12-21):** the order that the forecast plan bought for (B) has no conclusive cost, even when it is complete: its sub-assemblies
  come from opening stock at a nominal price of 1,000 and its production store is shared. The batch with a conclusive comparison (D) has its own
  purchases and no forecast behind it. No single order shows both.
- **Built stylesheet:** the CSS bundle is not in Git. After the code arrives on a Bench, run `bench build --app led_planning`; without it the new pages work
  but lose their layout, because the asset map still names an older file.
- **Vietnamese labels:** Feature 009 is translated. Production Control and the planning pages are partly English for a Vietnamese user.
- **Release switch:** a running web server keeps the site configuration for about one minute. After the release is switched off, that server
  can still accept a release request until it notices (62 s measured). Restart the web server to stop at once.
- **Planning warehouses:** do not choose a WIP warehouse for a material plan. Material already issued to running orders would count as available.
- **MM Planning page:** it is reset when the user leaves it. Review and creation of purchase requests continue on the MRP Run form.
- **Older claims tile:** the 33 to 44 s recorded for Features 006 to 008 is now 1.4 s on the same data (`specs/integration-001-008/performance.md`).
- **Feature 003 native drivers:** `tests/feature003_native.py` records the answer of `production_control`, and `tests/feature003_replay.py` reads
  its former `summary` keys. Feature 006 changed that answer. Recorded evidence stays readable; a new Feature 003 native run would need that assertion updated.

- **Feature 005 approval and native writers:** an approval first calculates without source locks.
  It then holds all rows of the planning source tables, recalculates from committed data, saves and
  releases them (`services/decision_guard.py`). The held part took 6.7 to 9.1 seconds on 26,000 rows.
  Saving stock, orders and planning data waits during that time in **every Company**. If other users
  keep saving for more than 15 seconds, the approval is refused and can be repeated. Above 20,000 rows
  in one table or 100,000 in total, approvals are refused, as in Feature 003. Refresh, hand-over and
  submission record a check at a point in time; only an approval is protected.
- **Feature 005 evidence gaps:** no runtime record for the native minimum check over several PO rows (V3)
  or for an empty quotation lead time (V11); S9 case a only site-free; application rollback not rehearsed.
  A Planner who reads Purchase Orders can see a price there that the proposal hides.
- **Feature 005 approval time:** each requirement check runs the full accepted planning
  calculation. Measured 100 to 395 seconds on the test data, growing with the stored purchase
  documents (842,000 SQL statements in a 100-second sample). Nearly all of
  it is existing Feature 001–004 source reading. A web or proxy timeout below that can end the
  browser request while the server completes it; repeating the action is safe. The list of
  recent plans on the same page checks source access plan by plan: 36 seconds for 29 stored
  plans. Opening a plan by its link avoids it.
- **Overlapping approved forecasts:** Approved versions may coexist. The planner must confirm the
  version at hand-over, and it is kept in the history. The accepted Feature 004 page still offers the
  newest Approved version first when a material plan is calculated; this is unchanged, which is why
  Feature 005 asks again.
- **Closed linked Purchase Order:** the accepted planning lineage refuses a Purchase Order that
  was closed after a Feature 003 request, even when it was fully received. Its requirement rows
  stay blocked until the order is reopened with the native action.
- **Deferred Feature 003 performance:** broad complete source fencing across 76
  regular tables plus Singles can block unrelated writers and other Companies.
  Historical acquisition limits do not bound total request/lock-hold duration.
  The accepted `technical-debt.md` in Feature 004 preserves measured contention:
  up to 20.833 s lock window and 21.155 s instrumented request in its 26-writer
  matrix; deterministic paired barriers had longer overall durations. These are
  historical test conditions, not current latency guarantees or an SLA.
- **Excessive planning SQL calls:** preserve the known repeated source/permission/
  lineage reads and their query overhead; no new call count or optimization
  benchmark was established in this handover. The accepted same-proof permission
  memo is not general caching permission. Optimization is owner-deferred.
- **Deployment restrictions:** Feature 003 technical acceptance is separate from
  partial staging qualification and operational enablement. Keep creation disabled;
  production load, arbitrary hooks, multi-worker services and the complete target
  race/source-writer matrix are unqualified. No main deployment is authorized.
- **Feature 004 compatibility:** the new decoder reads old and new decision
  envelopes; an older server cannot decode new structured envelopes. Keep a
  compatible decoder/forward fix. Never rewrite/reseal Approved records for a
  downgrade. Historical site-bound seals correctly reject copied-site authority.
  **Owner accepted this limitation on 2026-12-19**, retaining the compatible decoder.
- **Forecast approver rights:** Manufacturing Manager alone lacks Read on Company,
  Item, Warehouse and Sales Order, so it cannot approve a Forecast Version. No grant
  was changed. The owner accepted adding the read-only LED Auditor role for designated
  demonstration approvers; a dedicated role is deferred. See Feature 004
  `approver-permission-assessment.md`.
- **Feature 004 method comparison:** PPC-WLS and WLS tied in the five-method
  demonstration. PPC-WLS was listed first by name order only; this is no evidence
  of superior accuracy.
- **Bounded evidence:** Feature 004's synthetic workload excludes database/browser
  throughput; browser results cover Chromium HTTP, with no realtime service and
  limited accessibility/cross-browser coverage. The owner accepted these limits
  with Feature 004 on 2026-12-19. Tests are not production proof.
- **Prior accepted exceptions:** Feature 001 Save extra-field classification,
  fresh-install verification and final Golden restore limits remain as recorded
  in its acceptance. Do not silently clear them because later tests passed.
- **Evidence gaps:** approved outline is local-only and absent in this worktree;
  older external frappe-bench/feature01-test-bench report paths are unavailable.
  Advisor requests are owner-attributed in Feature 004 `owner-request.md`; no
  separate direct advisor memo was found. Current site rows,
  effective roles and process liveness were not re-audited.
- **Process documentation differences:** integrated BPMN omits the later Feature 003
  release controls (Feature 004 steps were added on 2026-12-19); downstream native reference is not custom automation.
  Legacy November Scenario/generation descriptions below are superseded where
  marked by the current architecture/process map. Owner interpretation remains
  required for material business-process conflicts.

Primary evidence: Feature 003 `completion-report.md`, `staging-qualification.md`,
`deployment-runbook.md`; Feature 004 `technical-debt.md`, `completion-report.md`,
`implementation-evidence.md`; [decision log](DECISION_LOG.md).
These limits do not authorize fixes, performance redesign or new features.

---

The original November inventory below is retained as historical evidence; use the
current [source navigation](CODE_NAVIGATION.md) rather than old symbol references.

# Known Limitations and Evidence Gaps

**Purpose:** Preserve observed constraints and unresolved evidence without proposing solutions.
**Reference Git commit:** `bb6a3e45de3dd16759a21b3ae6c3d1e559b010c9` (checkout HEAD at investigation; governance files are untracked drafts).
**Investigation date:** 2026-11-30 (UTC).

**Sources inspected:** approved thesis outline; `README.md`; `docs/MM_PP_PLANNING.md`;
`docs/ROLE_PERMISSIONS.md`; P0-06 native baseline; source in `adapters/`, `engine/`,
`services/`; research manifests; supplementary historical reports.
**Evidence limitations:** This document records source and prior-report observations, not new
runtime diagnosis. No feature decision follows from an entry.

| Classification | Observation and evidence |
|---|---|
| OBSERVED LIMITATION | `README.md` says the release is for research/demo and is not verified production-ready. Synthetic simulation is not proof of enterprise effectiveness. |
| OBSERVED LIMITATION | `docs/MM_PP_PLANNING.md` says individual MRP runs allocate stock only within a run; they do not reserve stock across independent runs. Current stock/coverage must be re-evaluated before parallel releases. |
| OBSERVED LIMITATION | The MTS page labels capacity “Not assessed” (`docs/MM_PP_PLANNING.md`). Production Control has a separate read-only single-workstation comparison with eligibility restrictions (`adapters/execution.py:compare_capacity`). |
| OBSERVED LIMITATION | `engine/scenario.py:simulate` uses coarse capacity factors; it does not reschedule Work Orders, post stock or guarantee material-ready dates. |
| OBSERVED LIMITATION | `adapters/forecast_generation.py:generate_version` permits the explicit Synthetic LED dataset. This is not observed real-sales forecasting. |
| DOCUMENTED BEHAVIOR | Native Sales Forecast submission did not create Production Plan; tested Demand Planner lacked MPS Create (`NATIVE/03_NATIVE_SALES_FORECAST_LIMIT.bpmn`; P0-06). |
| DOCUMENTED BEHAVIOR | P0-06 found Shop Floor could record a draft Job Card but could not submit it without related Work Order write; Manager submitted it. No separate Manager approval workflow for Production Plan was present on that test site. |
| SOURCE DISCREPANCY | `INTEGRATED/03_INTEGRATED_TO_NATIVE_REFERENCE_ONLY.bpmn` models steps after Material Request Draft. `INTEGRATED/02_INTEGRATED_FORECAST_TO_MR_DRAFT.bpmn` and P0-06 state the verified custom handoff ends at Draft/Claim; native downstream was tested on separate data. The reference diagram must not be read as end-to-end custom automation evidence. |
| SOURCE DISCREPANCY | `bench --site lmd.localhost list-apps` displays `led_planning 0.1.0 main`, while the repository checkout is on `chore/spec-kit-adoption`. The Bench app symlink resolves to this checkout; the branch label was not treated as evidence of a different source tree. |
| UNVERIFIED | Current `lmd.localhost` effective per-user rights, production transaction state, and E2E behavior were not tested here. `bench list-apps` establishes installation, not workflow correctness. |
| UNVERIFIED | The outline cites five papers, but full texts were not found in the release repository. Their details beyond the outline's bibliography were not independently checked. |
| HISTORICAL TEST EVIDENCE | Supplementary EXP-01 is exploratory; EXP-02 uses five synthetic independent seeds; EXP-03 is secondary to EXP-02. Their reports explicitly limit generalization. |
| HISTORICAL TEST EVIDENCE | Supplementary RESUME-10 fresh-site reproduction was blocked in its environment. Its older version and commit conditions cannot be assumed current. |

The approved outline and the source baseline differ in **scope versus implementation**: the
outline specifies eventual production-control and evaluation objectives; source confirms narrower
current endpoints and historical tests. This is an evidence distinction, not an authorization
to design or implement missing functionality. Business interpretation of any process conflict
belongs to the project owner and ChatGPT.
