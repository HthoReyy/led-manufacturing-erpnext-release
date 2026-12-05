# Native request fixture preconditions — 2026-12-02

Scope: existing `feature01-test.localhost` / `led_feature01_test`, Unix sockets, schema-only
principal, no-network launcher, scheduler paused/mail muted, matching private T033/T015 guard.
The read-only inventory and actor effective rights are retained in Test Bench
`evidence/fixture-stability-20261202/preconditions.json`. This matrix records preconditions,
not passing test results. Execution results belong in quickstart/post-uat-review.

Shared scope C is Feature 01 Synthetic Manufacturing. FG is Finished Goods - FOT; Stores is
Stores - FOT. History is SYN-SO-20270101-v1, three approved finished Items, verified/authorized
through 2026-12-01, generation 1,066. Quantities come from certified native SOs; ordinary fixtures
carry no history marker. Planner may create/read Evaluations and Versions; manager may approve/
read within source scope; manager_no_evaluation may read/write Versions but not Evaluation;
maintainer has System Manager + dedicated maintainer/native SO rights and private policy;
sales_writer has native SO create/read/write/submit; unscoped actor cannot read C/Versions.
No roles or user assignments are granted by the suite.

Cutoff K is sealed Approved legacy LED-FC-00002, creation **2026-12-01 13:38:16.539454**,
identical to modified. It precedes the R04 SO/delivery creation and posting times. Both planners
already use creation only when creation=modified. The helper validates the seal, status, Company
and read rights each time. No clock/timestamp is substituted. Legacy Draft LED-FC-00001 remains
readable but cannot receive new approval without generation provenance.

The original ordinary-open fixture SAL-ORD-2026-00026 and additional R04 order 00028 are now
fully delivered/To Bill. Preserve them and all ledger history. A separately scoped native fixture,
identified by `po_no=F01-T033-OPEN-REGRESSION-v1`, is SAL-ORD-2026-00029: one 9W unit at FG,
Submitted/unfulfilled, actual transaction date 2026-12-02, delivery 2026-12-03. It was inserted/
submitted once as sales_writer, without history markers, reservation header, timestamp overrides,
new SRE, ledger or downstream document. Reuse requires exact lifecycle/line validation; never
repair/reset it automatically. Physical stock and the existing R04 claim/allocation remain unchanged.

| Case | Required actor / scope | Lifecycle, timestamp, stock and source precondition | Effects / dependency / rerun rule |
|---|---|---|---|
| 01 import rollback | Maintainer; C/three Items/FG; planner denial | Unimported next-positive date, matching proof/private cutoff and isolated sinks | Ordered native insert-submit-close faults and retry. **Blocked at current certified date**; explicit skip records required separately approved pre-fault restore. No rerun posting on current site. |
| 02 historical quantities | Planner / unscoped; C/three Items | Fixed certified prefix/digest, actual stock-UOM/zero evidence | Read-only; independently repeatable at unchanged coverage. |
| 03 historical/MM/MTS reader | Manager; C/9W/FG plus 12W Closed scope | K cutoff, certified Closed SO 00025, independently open SO 00029; retained delivered orders stay intact | Read-only; preserve exclusion, exact open qty=1 and ordinary incomplete Closed Needs Review. Repeat without reset. |
| 04 Evaluation reuse | Planner/unscoped; C/three Items | Valid five-method range/settings/fingerprint and no-valid fixture | May retain first Evaluation, then reuse; update/delete negatives. Rerunnable. |
| 05 Preview/Save | Planner/unscoped; C/three Items | Current prefix, new signed preview identity; create rights | Concurrent Save yields one durable row; each run may add separate intentional Drafts. No operational posting. |
| 06 approval/isolation | Planner and manager_no_evaluation | **Fresh reviewed Draft per invocation**, selected readable compatible Evaluation; direct status negative must change Draft | Own preview/Save→manager approval ordered within test. Reused old Approved reference is not a valid Draft negative. No shared Draft dependency. |
| 07 consumption | Manager_no_evaluation; C | Genuine Approved new 00006 and legacy K; genuine legacy Draft 00001 denied | Read-only; preserve stale/coverage/daily row contract and independent Evaluation rights. |
| 08 native boundaries | Unscoped all four types; sales_writer on ordinary SO | Existing protected refs and submitted ordinary order | Denied read/list/value/create/update/delete/marker calls only; records unchanged. |
| 09 privileged forgery | Maintainer for registry/evidence; planner for Evaluation/Version | Readable existing refs and service-only mutation controls | Copy/create/rename/share denial; no new trusted record. |
| 10 drift | Manager; certified SO 00025 | Valid stored certificate and actual source rights | In-memory altered copies/mock verifier failure only; no native status/marker writes. Repeatable. |
| 11 full planners | Manager; C/9W, FG/Stores, valid BOM | K replaces later-modified Version only in test input; current planning date for current stock; explicit MTS drop_past_targets; open SO 00029; actual stock/claims/reservations as inventoried | Read-only MM/MTS snapshots. Original positive demand/open-order/exclusion assertions retained. Repeatable. |
| 12 Company revocation | Planner; retained Evaluation, existing other Company | Positive read first; no leftover restriction on actor | Temporary native User Permission commit then finally delete. Serialized; cleanup required even on failure. |
| 13 print/export/chart/import | Unscoped, installed valid route fixtures | Explicit local surface arguments | Denied/declared empty response; no outbound communication. |
| 14 Data Import | Maintainer; all four protected types | Effective native import disabled | Insert attempts denied; Data Import count unchanged. |
| 15 five methods | Planner; C/three Items/five methods | Fixed complete periods, exclusions and one-valid range | May retain/reuse immutable Evaluations. No operation docs. |
| 16 optional reference | Planner; fixed three-Item source | Origin 2026-12-01; exact compatible horizons 28/31/90, 91-day no-reference | Preview and idempotent Evaluation retention; no approval/operation docs. |
| 17 zero rollback | Maintainer; zero-only initial day | Empty pre-import SO baseline and zero-day proof | **Blocked**: private zero fixture absent/current prefix already imported. Explicit skip; restore is prohibited. |
| 18 cutoff/retry race | Maintainer; current registry | Exact certified retry payload; same authorized cutoff and modified snapshot | Same-cutoff metadata action may update modified; prefix/generation/counts must remain. No new native SO. Rerunnable. |
| 19 REST v2/JSON | Unscoped and manager_no_evaluation | Existing Evaluation denied independently; Approved Version readable | Native selected JSON/read/audit update negatives; no Draft-stage dependency. |
| 20 populated search | Administrator positive / unscoped negative | One populated native Sales Order index row; Evaluation not indexed | Read-only search; no index rebuild/queue drain required. |
| 21 mutation matrix | Maintainer/planner/manager_no_evaluation by type | Readable original refs; each changed value differs; Version is Approved | Denied protected updates/set_value/delete/docstatus; complete before/after snapshot equality. Serialized. |
| 22 projection matrix | Unscoped; all four types | Existing names and valid projection/count/link-search endpoints | Must deny or return empty/zero; no writes. |
| 23 Item revocation | Planner; C/three Items | Valid positive Evaluation/preview/saved Version; existing other Item | Creates owned Draft, temporary Item permission, tests hidden reuse; finally removes only its own permission. Serialized; persistent Draft intentional. |
| 24 creation forgery | Planner; readable Version | Sealed source copy, new/backdated/blank/forged/flagged payloads | All creation attempts denied; snapshots unchanged. No timestamp or source record update. |
| 25 legacy/provenance | Manager_no_evaluation | Genuine pre-cutover Draft 00001; existing new Approved ref | Corrupt new document only in memory; old Draft approval denied and unchanged. No fabricated legacy fixture. |
| 26 retry after approval | Planner + manager_no_evaluation | Own new signed preview and reviewed Draft | Ordered Save→approve→expired exact retry; same rows/audit/status. Each run adds one intentional Approved fixture. |
| 27 supplied audits | Manager_no_evaluation; existing Approved ref | Genuine Approved Version readable by the actor. REST can omit unset fallback audit fields. | JSON and form audit field rejection before service invocation. Fresh persisted equality after each rejection. Clean form and direct internal retries preserve state. Repeatable. |
| 28 missing cutoff | Manager; C/9W/FG | Actual delivered future-target native lines; no cutoff argument | Read-only explicit `forecast timestamp missing; Needs Review` negative. Repeatable. |
| 29 fallback Draft approval | Planner and manager_no_evaluation; C/three Items | Real Preview and Save with a deterministic injected reconciliation error, sealed Draft with actual fallback rows, and current persisted modified value | Desk form approval tests reject caller audits, planner approval, stale timestamp and absent acknowledgment. The manager success retains one new Approved fixture per run. Fresh reads verify state and audit effects. |

Independent read/denial cases may rerun while their declared scope is unchanged. Cases 05/06/23/26
intentionally retain new reviewed documents; they are not a database-reset test. Cases 12/23 require
serial temporary-permission cleanup. Cases 01/17 are ordered checkpoint scenarios and cannot be
made current by silent idempotent import; their skips remain acceptance blockers. No generalized
fixture framework, native history edits, global cleanup, restore or permission bypass was added.


The [checkpoint preflight](checkpoint-preflight.md) further resolves the stage-specific archive
and fixture requirements for 01 and 17. The Case 01 pre-fault prefix through 2024-02-24 covers
55 zero-only days. The stage needs an independently authorized, ordinary unsubmitted SO for a
populated native search index before fault injection. The current UAT site and the later
populated-index archives cannot substitute for either first-insert stage.
