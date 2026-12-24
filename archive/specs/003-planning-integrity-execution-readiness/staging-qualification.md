# Feature 003 acceptance handoff and staging qualification

17 December 2026 UTC. Owner acceptance and authorization reference da6dfc35-1a23-4669-a91c-ca18b32ad211.

**The accepted implementation is preserved in local Git. Migration, native execution, browser/API checks, bounded contention and recovery passed on a fresh main-target copy. Staging qualification remains partial. Recommend holding main deployment and operational enablement pending the remaining target workload and service qualification.** No implementation task is reopened. All 32 reviewer-owned checklist decisions remain unchanged.

## Acceptance and local checkpoint

The owner accepted Feature 003 within the previously verified scope, including terminal-only succession, unsupported nonterminal and submitted-source delta paths, a Company-wide authority domain and broad source fencing. acceptance-record.md separates technical acceptance, requirements-quality review, staging qualification, deployment authorization and enablement. The original owner instruction is preserved verbatim.

| Checkpoint | Included work |
|---|---|
| d0028ae218a239cd165fc0bab8bc32ce6c19561b | Eight approved governance files. The temporary Constitution sync note was removed as it instructed before commit. Constitution 2.0.0 principles remain intact. |
| d806191efd40bca05e69399b951db9f87f6a9853 | Accepted application, tests, Feature 003 artifacts and owner acceptance, 77 files. |
| 45d2763 | Whitespace cleanup in two tests and the archived implementation authorization. |
| 82173f2 and abc5769 | Deployment runbook and staging driver checkpoint. |
| Final handoff commit | Updated executed drivers, preservation checks and qualification result, listed in commits.txt and manifest.json. |

Before committing, 83 pending files matched the accepted completion package. A scan compared their contents against actual private configuration secrets and private-key markers. Tracked and untracked inventories were inspected. The staged whitespace check exposed trailing Markdown spaces and two extra blank lines in previously untracked files. Cleanup preserved the original package and application identity. The final staged and baseline-to-HEAD checks passed. No site config, dump, backup, generated browser profile or credential is committed. The accepted application and 337-test regression remain unchanged.

Application SHA-256 is **240113ae0ae2dc9ceab205fd301d4ebedf9b90940be75faeb23070a48fc29213**. The working branch remains 003-planning-integrity-execution-readiness-impl. No push or merge occurred. included-files.tsv and checkpoint.patch give the complete reproducible inventory relative to 719c1231.

## Target copy and compatibility

The actual main target lmd.localhost / _6210acf5fcea76c9 was inspected using read-only sessions. It runs MariaDB 10.11.19 with REPEATABLE-READ and the three intended apps. Its 769 base tables were backed up with single-transaction, no-table-lock native dumping. A restore into the previously absent site **led-f003-stage17.localhost** and database **led_f003_stage17_20261217** matched all table row hashes. Backup and configuration stay private. The main application mapping and configuration hash remain unchanged.

Staging uses a separate Redis process on loopback port 16379, distinct cache, queue and socket namespaces, disabled scheduler and outgoing integrations, muted email and no consuming workers. Candidate execution is limited to the isolated server-side test context. The normal profile remains false. The loopback HTTP server only served this clone. Six ordinary single-role personas were added after checking baseline preservation. No extra native rights were granted.

| Attestation | SHA-256 |
|---|---|
| Application | 240113ae0ae2dc9ceab205fd301d4ebedf9b90940be75faeb23070a48fc29213 |
| Native runtime and hooks | ac016820f25afa1d77df6747053749951d31e70c7c99d3d0c7859147b873a655 |
| Migrated target schema | 2d58f35008f68b7736ac785bf7911bf2449f69565dcbc0c3fc514c7cef8ecb4c |
| Source manifest | 8ee84d65db40cf108fbba6c6279839f99dd8c12c720550f47ca8acfa8ad34be9 |

The schema differs from the earlier completion environment only in the absence of two synthetic mechanism-probe tables, with five columns and three index entries. schema-delta.json records the exact comparison. The target profile was checked against its own schema. It does not inherit the earlier site’s attestation. Initial fencing scanned 25,304 rows across 76 regular tables and Singles, below the 20,000 per-table and 100,000 total bounds. The largest source is DocField. Final schema, source, hooks and profile were checked again.

## Executed verification

| Family on this target copy | Result | Evidence |
|---|---|---|
| Final regression, 48 modules | 337 passed, zero failures/errors/skips | final-regression.log |
| Native quantity and legacy Scenario containment | 14 + 9 passed, zero failures/errors/skips | acceptance-native.json |
| Coordinator, permissions, rollback, retries and native ownership | 57 passed, zero failures/errors/skips, original grants restored | review-1797507271023299013.json |
| Chromium authentication | Six persona logins passed | browser.json |
| MRP browser forms | Planner and Manager loaded LED-MRP-00012 and the disabled-creation warning | planner-desk.png, manager-desk.png |
| HTTP authority status | Planner, Manager and Auditor received 200 with available false. Purchasing, Warehouse and Shop Floor received 403. | browser.json |
| Native handoff and final replan | 201 finished goods, 58 distinct SLE, zero recommendations, terminal revision 2 | native.json, partial.json, final.json |
| Additional actual writer/issuer workload | Four cases passed, one material rejection and three creating commits | workload.json |
| Two concurrent equal-key issuers | One new MAT-MR-2026-00019 and exact reuse, distinct sessions and observed server wait | competing.json |
| Populated re-migration | 60 protected tables, 7,293 rows and two role checksets preserved | migration-rehearsal.json |
| Recovery | 770 base tables and all 36,739 rows matched in a new database | recovery-replay.json |
| Original main and reviewer preservation | Baseline files, native core and retained revision-3 counts matched | preservation.json |
| Copied original business records and user assignments | 6,137 rows across 13 checksets matched main | target-row-preservation.json |

The regression excludes the three frozen EXP suites. An intentional bootstrap rollback test emits a FAIL fixture message. The final runner summary and exit status record success. Test units overlap and are not added into a single count.

Migration initially checked 51 protected tables and 6,153 rows before adding personas or posting. Its first comparator mixed Frappe float and PyMySQL Decimal values. The same-driver comparison found no differences. The later populated rehearsal took 6.119 seconds. Frappe regenerated non-User role metadata identifiers, while exact user-role rows, role semantics and business bytes matched.

Copied Approved Forecasts retained their source-site seals and correctly rejected use on the new site. A fresh Forecast was normally previewed, saved and approved as LED-FC-00011. A preliminary request beginning on the verified origin was refused. The corrected request begins after the origin. No historical version was resealed or rewritten.

The Planner’s LED-MRP-00012 produced 15 selections under Manager authority revision 1. The fault suite supplied its 15 exact Draft/Claim pairs, then the ordinary native chain submitted them. Purchasing handled 12 RFQs, quotations and POs. Warehouse posted 13 PRs, three transfers and three Manufacture entries. The Manager finalized three Work Orders and five Job Cards after Shop Floor time entry. At partial receipt, 100 physical plus 101 outstanding equaled 201 ordered. MTS and unresolved succession were rejected, the MM preview stayed read-only, and a native return was detected then rolled back. Completed quantities across three BOM levels totaled 603, leaving 201 saleable finished units. Replan LED-MRP-00029 yielded zero recommendations and Manager terminal activation reached revision 2 with 15 conservation proofs.

The later workload deliberately posted ten PCB units, then used a distinct future obligation. Its first attempt reused the completed need date with increased safety stock and was rejected by the submitted-source delta guard. It left zero extra MRs. The separate future date supported revision 4 and creating contention checks. The final clone retains revision 4 / LED-MRP-00031 with four Drafts and four manifest entries, alongside 15 submitted native MRs. Totals are 19 MRs, 19 Claims, 59 SLE and 34 GL rows. These additional test transactions are separate from the 58-movement completion chain.

## Fence and workload measurements

The initial complete fence acquired ranges in 0.033 seconds and released after 0.223 seconds. Three successful workload issuances scanned 25,603–25,609 rows.

| Measurement | Observed workload range in seconds |
|---|---:|
| Range acquisition, successful issue samples | 0.025–0.032 |
| Aggregate acquisition, successful issue samples | 0.027–0.033 |
| Lock window through outer commit | 5.808–6.905 |
| Complete instrumented request, all four cases | 13.654–14.985 |
| Native material writer timeout | 1.024 |
| Unrelated Item writer timeout | 1.027 |
| Native-first writer commit | 0.009–0.075 |

The material native-first change committed before proof and issuance rejected without creating a Draft. Both release-first writers rolled back on timeout, then committed a fresh retry after issuance. An unrelated native-first Item change preserved the decision and allowed issuance. Business fixture values were restored by native Item saves. The rejected sample has request and worker timing. It did not capture a complete proof-metrics object.

The equal-key pair used sessions 1396 and 1397, with observer 1395 recording an actual User lock wait. Both returned MAT-MR-2026-00019, once as new and once as existing. Its aggregate acquisition was 0.029–0.115 seconds, lock window 5.971–15.042 seconds and instrumented requests 15.282–23.114 seconds, including deterministic barrier time. Locks were released on outer completion.

These are bounded local workloads on the copied data. They establish no production throughput or latency SLA. The broad fence also blocks an unrelated Item. The acquisition budget does not bound overall request or lock-hold time.

## Acceptance coverage and remaining qualification

The December 17 completion package remains the owner-accepted full AC01–AC15 evidence. This target replay repeated AC01–04 and AC10–15 through quantity, permissions, lifecycle, native execution and regression tests. It also exercised selected AC05–09 creating, source-change and duplicate-transaction cases against the target profile.

The complete 22 paired competition cases and 26 native-writer matrix were **not repeated in full on this target copy**. The target replay adds four native-writer cases and one equal-key pair. The full MM-versus-MTS, alternate scope, cross-Company and all source-category orderings retain their earlier source-pinned completion evidence. Therefore staging AC05–09 remain partial for the full deployment qualification matrix. This does not revoke owner acceptance or introduce new implementation work.

The HTTP test used a loopback Werkzeug server, existing shared native assets and committed DocType source. Socket.io requests received 404 because no realtime service was launched. Reverse proxy, multi-worker deployment, queue consumers, target asset rebuild and sustained peak workload were not qualified. Browser authentication, form rendering and HTTP authorization passed within those conditions.

Recovery restored into previously absent led_f003_recovery_stage17_20261217 and verified all hashes. A real disaster recovery also needs protected files, keys, service mapping and an agreed write cutoff. Those remain explicit runbook prerequisites. No main recovery or migration was executed.

## Recommended decision and reproduction

**No-go for main deployment or normal operational enablement at this checkpoint.** Submit the accepted source, migration evidence and runbook for human staging review. Finish the remaining target competition/source-writer matrix and representative deployed-service workload before a later controlled deployment decision. No production-ready claim is made.

Use deployment-runbook.md for backup, mapping/assets, disabled migration, permission and data comparison, site-bound attestation, controlled activation, monitoring and handling of committed native obligations. Original accepted obligations must be conserved through any rollback.

The executed staging drivers are committed under scripts/feature003_staging. Each requires the private baseline and absent identities recorded here. They refuse existing provisioning targets. Do not rerun creating drivers on the retained populated clone. The application was imported through the implementation path without changing the main Bench symlink. Read the scripts, README.md and attempts.md before reproduction in a separately authorized clean environment. checkpoint.patch reconstructs the full local change from 719c1231. manifest.json and SHA256SUMS verify the public archive.

No push, merge, main-site mutation, native core edit, certified/research change, public enablement or external publication occurred.
