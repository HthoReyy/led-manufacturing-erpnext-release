# Feature 003 completion report

**17 December 2026 UTC · Planning Integrity & Execution Readiness · Constitution 2.0.0**

**Ready for human acceptance within the tested scope.** All 37 original implementation tasks and five convergence tasks are complete. The 15 acceptance cases passed on their supported paths or produced the required safe rejection. The 32 human checklist decisions remain open. The operational profile is disabled. No production deployment or publication occurred.

The package includes this report, native-identities.csv, changed-files.tsv, application.patch, source snapshots, the approved feature artifacts and reproducible evidence. Paths below start at evidence/ unless marked earlier/. The previous package and the original revision-3 reviewer environment remain available.

## 1. Implementation and scope

The custom app keeps one operational authority per Company. It requires a current calculated, eligible MM or MTS plan, an Approved Forecast, a Manager decision bound to material terms and a separate authorized issuer. A new Draft uses stock UOM and factor one. Creation verifies the saved native quantity and child, binds the Claim and review, and updates the revision manifest in the same transaction. Procurement and manufacturing posting remain native actions.

This continuation fixed a retry defect. A query restricted to the recorded Draft had hidden a second active Claim for the same run and recommendation. The regression first reproduced it with two live native Drafts and rolled back. The corrected lookup checks uniqueness in both directions and requires readable Item, Warehouse, Claim, MR and the exact recorded child. It rejects inconsistent bindings and manifest entries. List, form and history reads now check hidden native references. Fresh validation reloads persisted state after waiting and terminal checks require matching children and resolved allocations.

The full source list now includes certification predicates on GL Entry and Sales Invoice Item as well as authorization and workflow inputs. A narrow permission memo reuses only the same actor and Company’s validated certified-order visibility within one fenced proof. The normal permission model remains in force. Scenario controller and API calls block new coarse calculations, preserve legacy evidence and identify unsupported measures. Existing Production Control comparison remains available.

## 2. Task reconciliation

| Tasks | Evidence of completion |
|---|---|
| T001–T021, T026–T029, T031, T033–T037 | 31 previously completed tasks reassessed against current source, regression, role, migration and preservation results. T037 submits evidence for human review. |
| T022, T040 | Direct API, role changes, hidden history, source and target scope in fault17 and extra17. |
| T023–T024, T038–T039 | Independent operational races on one17, two17 and race17, actual writer/controller reads and measured conflicts. |
| T025, T041 | Real conflicts, fault injection, independent state checks, exact retries and lifecycle denials on fault17. |
| T030, T032, T042 | New final-source chain and both intermediate and final planning on extra17. |

No implementation tasks remain. The historical gap descriptions in Phase 8 explain why those tasks were added. Human sign-off, environment qualification and enablement are separate decisions.

## 3. Acceptance matrix

| AC | Outcome | Decisive evidence |
|---|---|---|
| 01 | Pass | quantity-final.json and stock quantity tests reject five boxes as five stock units, invalid conversion and unsupported legacy units. |
| 02 | Pass | Both native MR types use the reviewed stock quantity despite purchase defaults. Precision, fractional and whole-unit limits and insertion rollback were exercised. |
| 03 | Pass | fault17/summary.json and permissions.json show exact reuse, revoked visibility and rejection of missing, altered or ambiguous links. |
| 04 | Pass | Submitted, cancelled, single successor, competing successors and cycle all prevent automatic reuse or replacement. See fault17/ownership-1797503629166536466.json. |
| 05 | Pass | race17/inventory.json separates material changes from two equivalent inputs. Date guards also run in regression. |
| 06 | Pass | What-if issuance, stale activation, overlapping scope and unresolved transitions were denied. See both competition streams and extra17/partial.json. |
| 07 | Pass | one17/audit.json and two17/audit.json independently reconcile ten shared units, eligible coverage and losing plans. |
| 08 | Pass | Equal keys, larger quantities, distinct keys, MM/MTS competition, lost responses and conflict retries stayed within the authorized quantities. |
| 09 | Pass | 26 creating-route writer cases, 16 mechanism probes, two full-manifest checks and four negative admission tests. |
| 10 | Pass | Five failure points, staged row visibility, nested calls and outer rollback independently checked in fault17. |
| 11 | Pass | Direct role, whitelist, target, revocation, hidden-ledger and forged-document checks. No added native rights. |
| 12 | Pass | extra17/native.json, partial.json and final.json verify procurement, manufacturing, receipt and completed-stock lineage. Unsupported paths failed closed. |
| 13 | Pass | Nine isolated Scenario checks plus site-free controller and presentation tests. Historical evidence hashes preserved. |
| 14 | Pass | Capacity comparison, dated priority, eligible work, split, blocked and undated behavior in regression-final.log. Native Production Control totals in extra17/native.json. |
| 15 | Pass | Numerical, Forecast and allocation regressions, role verification, certified-history comparison, migration, recovery and source preservation. |

The traceability document maps FR001–014, BR001–012 and SC001–005 to tasks and acceptance evidence. Unsupported lifecycle outcomes in this matrix are explicit rejection tests.

## 4. Regression and execution conditions

| Final verification | Passing | Failed / errors / skipped |
|---|---:|---:|
| Site-free runner, 48 modules including Node checks | 337 | 0 / 0 / 0 |
| Native quantity and Scenario suites | 14 + 9 | 0 / 0 / 0 |
| MariaDB mechanism, complete fence and admission probes | 16 + 2 + 4 | 0 / 0 / 0 |
| Competition readback, including 11 paired races per site | 15 + 15 | 0 / 0 / 0 |
| Native writer matrix | 26 | 0 / 0 / 0 |
| Additional persona/API and raw-ledger checks | 17 + 2 | 0 / 0 / 0 |
| Final completion replan and transition checks | 4 | 0 / 0 / 0 |

The site-free suite covered Forecast Evaluation, Generation, MM/MTS numerical behavior, purchase and completed manufacturing lineage, allocations, permissions, capacity and UI guards. It excluded the three frozen EXP test modules by design. An intentional bootstrap rollback fixture prints FAIL in the log. SITE_FREE_RESULT and exit status are authoritative. Other figures have different units and overlap. They should not be added into a single test count.

**Attempts and errors retained.** Early date-bound fixtures crossed midnight and correctly became stale. Earlier source pins and interrupted runs are diagnostic evidence only. The initial extra17 plan attempt rejected the outdated expected application hash before creating a plan. The corrected attestation preceded the full successful four-stage replay. Native RFQ rendering logged CSS parser diagnostics and the receipt path logged a deprecation warning. Document and child checks passed. Email delivery and print styling were outside these tests.

The fault suite records **57 distinct successful assertions** on the final pin. Its first final-pin run recorded 45 passes and one fixture error when ERPNext refused an identical second item. A rollback-only malformed legacy child fixture then needed its Draft status populated, after eight repeated checks and one fixture error. The corrected ownership and lifecycle rerun passed 20/20. The summary deduplicates repeated assertions and separates 1213 and 1205. No native duplicate-item validation setting changed. The earlier duplicate-owner failure on the prior source is retained in fault17/duplicate-1797482971529910762.json.

## 5. Competing releases and native writers

Both competition environments contained a native receipt of ten RM-LED-PCB-ALUMINUM units. Independent calculation from the Approved Forecast and BOM agreed with every candidate. MTS required 201 gross, the narrower warehouse candidate 206 and the shifted candidate 214. MM required 107. Each hypothetical calculation could see ten units. Only the active revision could issue.

| Site | Authorized outcome on revision 3 | Physical credit |
|---|---|---|
| one17 | MTS LED-MRP-00003 issued 191 PCB. The larger same-key subset and competing MM attempt could not increase coverage. | 10 + 191 = 201 |
| two17 | MM LED-MRP-00002 issued 80 PCB. The past-due 17 stayed unreleased. Competing MTS could not take a second credit. | 10 + 80 + 17 = 107 |

Each site finished with eight distinct selected Drafts, eight Claims, eight children and eight manifest obligations. The PCB totals above describe the shared component only. Each equal-key pair returned one native identity. Both routes exercised different keys, both issuance orders, revision competition and response loss. The role-specific requests used independent processes. An observer recorded actual server waits on the Company advisory lock or the BOM range. The host mutex excluded other test suites from that window. It did not serialize the two competing transactions inside a case.

A second real Company calculated demand for ten with zero credit from Company A. It rejected the foreign Forecast and generic what-if issuance and contended through its own coordinator in both orders. It created no authority or MR. Only Company A has certified Forecast inputs. There is no evidence claim for two simultaneously eligible Companies or any global inventory reservation.

The writer matrix exercised both commit orders for Item policy, permission, Stock Settings, a new Sales Order, Stock Reservation Entry, PO, partial PR, new/default BOM, unmanaged MR, UOM, unrelated Item, allocation and stock movement. Native-first changes occurred after warm preflight and before resetting the untouched writer view. Eleven changes rejected issuance. Relaxing a whole-unit rule for integral quantities and changing an unrelated Item preserved the decision. Release-first writers attempted changes after fresh validation and before insertion. Twelve timed out on InnoDB and one allocation hit the advisory guard. All rolled back and retried after commit. Final readback found 15 exact Draft/Claim pairs and restored business inputs. There was no stale success. These mechanical races used Administrator except for the Planner permission race. The separate competition and posting suites exercised ordinary roles.

## 6. Permissions, transactions and retries

Planner self-approval, reviewer creation without MR Create, low-level creation without proof, revoked role, Company, Warehouse, Item, BOM, Forecast and MR access were denied. A Manager lacking Create could read an exact authorized existing link. Revoking MR, Claim, Forecast or Item Read blocked retries. History-only links were protected on form and list. An Administrator-generated post-completion snapshot contained 16 real restricted ledger references. Both the Planner read and forged-scope retry failed. That test Run was rolled back.

A real 1213 deadlock and 1205 timeout took 0.040 and 14.043 seconds respectively. The session timeout returned to 50 seconds. Each conflict released all 31 checked lock names. A fresh cross-key retry staged precisely two Drafts and outer rollback retained zero. Five injected failures covered creation after staging the Claim, persisted MR before Claim linkage, Claim before review, second-row staging with nested invocation, and the saved manifest. Independent database snapshots verified the committed state. A second creating invocation in one transaction was refused. After one outer commit, a mixed batch reused that row and added fourteen. A new request read all 15 without creating or modifying coverage.

## 7. Final-source native handoff

On led-f003-extra17.localhost the normal Forecast preview, save and approval services produced LED-FC-00001 from SYN-SO-20270101-v1, origin 2026-12-01, 61 daily rows. Administrator approved the isolated Forecast fixture. The Planner calculated LED-MRP-00002 for 17 December. Forecast demand of 200.625 rounded to 201 units. The Manager activated revision 1 and approved the exact 15 selections using the guarded review service. The Planner issued 12 Purchase and three Manufacture MR Drafts. Both roles recovered the same 15 links.

**Document guide.** native-identities.csv joins every Claim, MR and child to the RFQ, Supplier Quotation, PO, PR and their children, or to the Work Order, Job Cards and stock documents, plus every SLE. The first purchase example is MAT-MR-2026-00003 / g4uampug2v → PUR-RFQ-2026-00001 / gd7btshmqi → PUR-SQTN-2026-00001 / gd7r6k4dvm → PUR-ORD-2026-00001 / gd8bjp42al → MAT-PRE-2026-00001 and 00002 / gdag7uu7cq and i2af37becs.

The Planner submitted MRs. Purchasing submitted 12 RFQs without delivery, 12 quotations and 12 POs. Warehouse posted 13 receipts, three transfers and three Manufacture entries. The Manager submitted three direct-level Work Orders and five completed Job Cards. Shop Floor recorded time. Native permissions denied final Job Card submission to Shop Floor. The 79 checkpoints and 21 role-denial observations are in extra17/native.json.

## 8. Intermediate and final planning

At the first PCB receipt, 100 physical plus 101 outstanding equaled the 201 ordered. MM preview returned 180 rows, showed 100 on hand and excluded the linked PO from general supply. The affected item had no actionable row. MTS required review. Saving the what-if as LED-MRP-00018 did not authorize issuance. Attempted succession failed on unresolved Work Order linkage and preserved revision 1.

An overdue projection used one day beyond the due date. A native return of 100 was submitted inside a rollback-only transaction, detected as unsupported and reversed by rollback. Its temporary document name was later reused by normal numbering. A submitted-source delta was rejected on the Forecast-origin guard. This multi-bucket Forecast is outside the narrow delta scope. Positive single-bucket logic has site-free coverage. Creating against a submitted delta remains blocked without full allocation conservation.

MFG-WO-2026-00001 and 00002 each completed 201 semi-finished units. MFG-WO-2026-00003 consumed both lots and completed 201 LED-DOWNLIGHT-12W. All direct component quantities matched their BOM levels. Each Job Card recorded 201 for its operation. Production Control showed 603 planned and completed across three levels and zero remaining. The 58 distinct ledger movements reconciled to 201 finished units in Finished Goods - LMD and zero net elsewhere. There were 32 native GL rows.

Planner replan LED-MRP-00019 counted 201 eligible on hand once, produced zero recommendations and changed no native document counts. Manager activation reached revision 2, archived 15 prior obligations with 15 conservation proofs and cleared current issuance. final.json is the terminal result following the native.json handoff checkpoint.

## 9. Source fencing and contention

The original writer discards only an untouched preflight snapshot, acquires the Company and ordered obligation locks, then locks complete indexed ranges on 76 regular tables and the special Singles index. The proof uses one fresh read-only reader. The original writer sees staged rows and retains locks through outer commit or rollback. In race17, all 44 observed reader tables fell within the manifest. The 94 observed writer tables included 17 ancillary dependencies for pricing, naming, defaults, inactive automation and other native metadata. See inventory.json for classifications and limits. Quoted SQL traces on these paths cannot qualify arbitrary hooks.

| Measured seconds, 26 writer cases | Minimum | Median | Maximum |
|---|---:|---:|---:|
| Range acquisition | 0.025 | 0.029 | 0.042 |
| Aggregate acquisition | 0.027 | 0.031 | 0.046 |
| Lock window including acquisition | 0.270 | 6.386 | 20.833 |
| Instrumented request | 0.457 | 6.654 | 21.155 |

The scans covered 25,081–25,206 rows. An unrelated Item writer timed out after 1.023 seconds during the deliberate barrier. The allocation guard waited 15.001 seconds. The independent release pairs reached 7.388 seconds aggregate acquisition, 15.008 seconds lock window and 100.930 seconds instrumented duration including inter-suite and barrier waits. The final 15-row creation on extra17 scanned 25,068 rows, acquired ranges in 0.032 seconds, held the lock window for 6.152 seconds and took 13.992 seconds overall. The 15-second acquisition budget leaves request and hold duration uncapped by that budget. Admission also limits each table to 20,000 rows, the total to 100,000 and each batch to 50 selections. limits.json records negative injections lowering caps on an isolated session only. These are controlled measurements and give no production latency guarantee.

## 10. Isolation, migration and recovery

Each final test site uses the pattern led-f003-ROLE.localhost and database led_f003_ROLE_20261217 for extra17, one17, two17, race17 and fault17. The supplementary mechanism site uses led-f003-replay.localhost / led_f003_replay_20261216. Provisioning refused existing targets, verified separate Redis namespaces and disabled scheduling, notifications and operational enablement. Each new restore matched the pre-chain backup across 772 tables and 24,488 rows. Setup files can predate hardening. Final execution pins in attested.json, the race inventories, competition audits and fault reports identify the tested code.

After posting, a populated extra17 migration took 5.956 seconds. It checked 60 protected tables with 7,251 rows plus two role comparisons. Frappe regenerated non-User Has Role metadata identities. Exact User assignments, all semantic role mappings, business rows and Custom DocPerm remained unchanged. Post-upgrade pins, counts, revision 2 and the role matrix matched. Native backup restored to previously absent led_f003_recovery_extra17_20261217 with 772 base-table hashes and all 30,807 rows equal. See migration-rehearsal.json, post-upgrade.json and recovery-replay.json under extra17. Retained databases and private backups were left intact.

The original reviewer database was queried read-only. LED-MRP-00020 still holds revision 3 with 15 current manifest entries, 15 Drafts, 30 total MRs, 30 Claims and all retained comparison counts unchanged. No migration or posting occurred on main or the reviewer site during completion.

## 11. Preservation

preservation.json verifies 333 original baseline files, 36 protected research files and 49 earlier feature/BPMN files, main configuration and Bench mapping. All five final sites matched the certified main rows under read-only comparisons, including 1,066 Closed orders, 2,521 order items and 1,066 daily evidence records. The certified prefix remained e30aec5f8f2bbc3d7f620dae6ba5193eb0e3bf34e22e73220037a02cfab8ed9d. No experiment was regenerated. Forecast accuracy claims are outside this operational verification.

## 12. Source identity and changed files

Worktree /workspace/development/lmd-bench/feature003-implementation on branch 003-planning-integrity-execution-readiness-impl. The uncommitted working tree is based on 719c1231ea8ec2c9d47fb9650f1c37d0f5e300db. The application identity hashes runtime Python, JS and JSON under the custom package, excluding tests and research. changed-files.tsv records per-file hashes, tracked or new state, and separates the eight inherited governance files from application and feature work. The patch covers tracked application and operating guides. New files are included separately. The archive manifest also hashes tests and evidence.

| Identity | SHA-256 or revision |
|---|---|
| Application | 240113ae0ae2dc9ceab205fd301d4ebedf9b90940be75faeb23070a48fc29213 |
| Native runtime and hooks | ac016820f25afa1d77df6747053749951d31e70c7c99d3d0c7859147b873a655 |
| Schema | 504ae409ada48698ea625a9b79833a053978a663f19e4a5d4ef9173bc1a0e4ba |
| bounded-source-fence-v1 manifest | 8ee84d65db40cf108fbba6c6279839f99dd8c12c720550f47ca8acfa8ad34be9 |
| Frappe 16.56.0, clean | 49789a1711d4dde2be9c6888efe35651465f4b64 |
| ERPNext 16.54.0, clean | 495380b59c8701629f25089bd3807e6ddf7f26c6 |

## 13. Spec Kit convergence

The installed implementation workflow closed the eleven remaining tasks. The subsequent convergence workflow assessed the current implementation against four stories, six edge-case groups, 14 functional requirements, 12 rules, five success criteria, 15 acceptance cases, seven plan invariants, all 42 tasks and five Constitution principles. No missing, partial, contradictory or unrequested findings remained in the approved scope. Critical, high, medium and low findings were all zero. No phase was appended. The task file hash remained unchanged during convergence. No extension hooks were present.

The seven design checks covered disabled admission, service-only authority, ordered writer and reader lifetime, terminal activation, material equivalence, atomic native coverage, and legacy containment. The constitutional checks covered scope, native authority, planning safety, human authorization and reproducibility. Eight requirement decisions and 24 integrity decisions are reserved for human review.

## 14. Limitations and deployment recommendation

Keep creation disabled. Approved support is bounded to the tested, current-day, complete-scope Forecast paths. Unsupported UOM, unresolved allocation or amendment, coarse Scenario calculation, generic what-if creation, changes outside the reviewed profile and nonterminal succession remain blocked. A broad source lock can delay unrelated work, even across Companies. The private candidate profile is test-only. No production configuration or production traffic was tested.

1. Have the business reviewer inspect both checklists, failed-attempt record, traceability, actual native lineage and contention results. Resolve concerns before a separate deployment decision.
2. On an authorized staging copy of the intended target, secure and restore-test backups, disable creation, verify native revisions, hooks, schema, settings, permissions and row counts, then rehearse migration. Compare protected business data, historic evidence and role mappings.
3. Rerun the acceptance matrix on that exact target profile, including concurrent writers under representative load. Verify unrelated-write impact, timeout cleanup and controller reads. If the site exceeds the caps or has unqualified dependencies, keep creation unavailable.
4. Only with separate authorization, deploy under a maintenance window and bind the reviewed site, profile, four digests and proof reference. Confirm status and scope before any controlled Manager activation. Monitor hold duration, conflict rate, retry behavior and native document counts. Disable creation on drift, investigate committed obligations before retries and use the rehearsed recovery procedure under change control. Never erase posted documents to rerun acceptance.

## 15. Reproduction and handoff

Use quickstart.md for exact shell commands, isolated prerequisites, role sequence and a read-only demonstration. Start with the current evidence directories named above. Earlier dates, alternate labels and failed logs are retained for diagnosis. The archive excludes private credentials, configuration files and backups. Public source references to historical drivers do not permit rerunning them on populated sites. No commit, merge, push or external publication was performed.
