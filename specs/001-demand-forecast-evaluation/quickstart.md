# Feature 01 validation and deployment guide

**Current status, 2026-12-05:** The owner accepted the existing-app upgrade, official historical import and [T040 package](#t040-final-acceptance-package). The runbook preserves the original validation and approval gates and their evidence. `lmd.localhost` is the deployed target site.

## Gate 0 — design, implementation and site classification

T001 records the actual human Design Approval and implementation authorization separately. T002/T003 then record release commit, Bench/site/app versions, named operator/tester, exact site identity, Company/Items/UOM/warehouses, effective permissions and operation-specific owner authorization. Every test invocation must fail closed if its site is not the recorded confirmed disposable site. Never rely on site name, pytest label, automatic rollback or `frappe.in_test` as proof of isolation.

| Verification class | Allowed effects and required authority |
|---|---|
| Source review / document consistency | Read-only source/docs, no site mutations; permitted in this design correction |
| Site-free pure tests | Explicit in-memory inputs only; no DB, site bootstrap, fixtures or persistent manifest; run after implementation authorization |
| Non-posting document/permission tests | May write DocPerm/users/Evaluations/Versions/fixtures; require exact disposable-site confirmation and explicit write authorization |
| Migration rehearsal | Schema, indexes, roles, hooks and legacy inventory/seals; T015 requires explicit disposable-site migration authority, database/files backup and successful restore rehearsal |
| Native transaction integration | Creates/submits/closes native SOs and tests failures; T033 requires T015 pass, explicit native-transaction test authority on the same disposable site and isolated outbound sinks |
| Tiny isolated pilot | Separately authorized T036/T037 after integration evidence; prior test-site authority is insufficient |
| lmd.localhost deployment/migration | Separately authorized target release/site/Company maintenance operation in T038, before any full import |
| Full historical dataset import | Separate owner site/Company/root/cutoff decision after successful pilot and target deployment checks; T039 only |

A command such as `bench --site <site> run-tests --module <module>` can write even if the module is called non-posting. Do not run it on an unconfirmed/unauthorized site. Pure site-free commands must be established from implemented test code, not guessed here. Record every exact command, environment, pass/fail/skip, state impact and unrun check. Design acceptance is not runtime acceptance.

## Disposable-site migration rehearsal — T015

After implementation/source tasks and all schema/permission guards are ready, confirm T002/T003 written site/operation authorization, database/files backup, verified isolated restore, maintenance isolation and responsible rollback operator. Inventory native SO hooks, Server Scripts, Workflow/assignment rules, Notifications, Webhooks, automations, external search index configuration and outbound integrations read-only; isolate sinks without sending real mail/webhooks. Reject auto_commit_on_many_writes, unsupported linked defaults or unverified external effects.

Rehearse Dataset → Day Evidence/Evaluation → Forecast Version links (especially `related_evaluation`) → Custom Fields/indexes/roles/DocPerm. Confirm Frappe sync/patch ordering on that site; nullable Link does not waive the target DocType dependency. Inventory existing Version names/core digests under isolation and stamp migration-only legacy seals from a private reviewed cutover manifest. Confirm ordinary new/backdated/copied Versions cannot be included or write seals. Rehearse uniqueness on nullable preview IDs, ordinary blank SO markers, collisions and fallback protected-evidence indexes. Restore and reapply; validate legacy Approved reads/consumption, unchanged existing rows/states and unknown new metadata display. T015 pass is required before DB-writing integration execution T033; authoring tests beforehand is permitted.

## Pure calculation and method contract verification

Use deterministic small in-memory fixtures for seed/config/canonicalization and all three item/day vectors; do not generate a persistent full dataset in this design pass. Verify positive-only SO payload grouping, zero-only leaf, canonical stock-UOM decimals and domain separation. For Merkle v1 verify exact tree size/date index/11-sibling depth, deterministic position, altered date/vector/order/hash and malformed/oversized proof rejection before native creation. Root registration must come from approved private owner policy, never client choice.

Preserve the five methods, native days 1–28 and intentional recursive extension; test common complete 28/31/90-day periods, pre-origin leakage prevention, cross-version target-only score changes, item metrics, WAPE N/A and compatible-UOM pooling. Headline scores include all emitted outputs on common eligible pairs; true fallback and recursive extension are explicitly composed and cannot be labeled pure requested-method execution. No pure-only unequal-subset headline comparison or automatic winner. Test latest common Origin, From/To and 366-day boundaries without backdating.

## Authorized write integration and security — T033

Only on the T015-rehearsed exact authorized disposable site, execute fixture/permission/document/API and native transaction suites. Confirm no `ignore_permissions` source bypass or broad Selling grants. Test all four custom DocTypes through native REST v1/v2, `frappe.client`, Data Import, copy, direct status/audit JSON writes and any whitelisted document method. Registry identity, owner root, cutoff and evidence/coverage writes require their own service capability and private owner decision. Generic evidence edit/delete/rename/cancel or marker writes must fail. Malformed/missing policy, copied reference or role alone cannot authorize registration/import.

Exercise native list/read/count/get_value/link search and selected JSON fields, direct print/export/report/chart, stored Evaluation results, mixed Item parent SOs, Company/Item/User Permission restrictions, DocShares and post-calculation permission revocation. Deny entire records/requests rather than disclose restricted history through aggregate/chart/error/reuse names. Reauthorize reused Evaluation and Version records and every daily-detail page. Disable sensitive search/export/report paths unless equivalent scope is proved.

Test reviewed Save, client flags, forged/backdated/blank-provenance new creation, copied legacy seals, mutable Draft forecast/calibration/provenance JSON, tampered/expired/stale preview, changed optional reference, duplicate/concurrent Save, explicit new-Version identity, hidden reused names and replay after approval. Generated content stays immutable; a retry never replaces current state. Unused expired tokens cannot create; exact committed retry after expiry is read-only and must still validate signed identity, digest and current rights. Approval validates durable provenance after preview expiry, current source trust and manager/target rights. Server assigns approver/ack identity/time; supplied audit fields or direct status changes fail even for managers. Recursive extension alone is not fallback acknowledgment. Eligible old Approved consumption remains; old Drafts without provenance require regeneration and stay readable.

### Mandatory four-position native rollback matrix

Snapshot SO/child rows, registry/evidence, Bin actual/reserved/projected, SRE, SLE/GL and downstream documents plus callback/job/notification/outbound/index state. Run each fault as a real service request; observe final rollback from a **fresh independent connection after request completion**, not only an in-test transaction. Do not enqueue lifecycle transitions or use a separate close request.

| Fault | Required result |
|---|---|
| After native insert, before submission | No persisted SO/children, evidence or coverage change; no escaped side effect |
| After submission, before closure | Entire insertion/submission and reserved/projected changes roll back; no committed Submitted intermediate |
| After closure, before certification | Closed order and all previous effects roll back; no order without certificate |
| After evidence insert, during coverage advancement, including after registry assignments | SO/evidence/verified_through/generation/prefix hash all roll back together; no partial coverage |

For each fault compare every captured table/effect with baseline, confirm locks/context cleanup, then retry cleanly once and verify exact idempotent second retry (no duplicates/no generation bump). Include zero-only date faults at evidence/coverage positions and concurrency between date imports/cutoff changes. Use observation of queues/outbound test sinks/external indexes; do not send real messages. Native `frappe.in_test` notification behavior differs from HTTP, so passing a rollback-based unit harness alone does not satisfy this matrix. Audit auto-commit/DDL/unexpected hooks and lost-response/after-commit dispatch failure: a committed exact retry must resolve, never create a second order. If source or runtime cannot establish atomicity/no escaped effects, stop pilot/full import and return for design revision.

For MM/MTS verify evidence-linked/marker-bearing membership before current docstatus/item/warehouse filters. Reopen/cancel/delete/move/change Item/clear marker or forge history: extraction fails and planning yields Needs Review (or generic source denial), never silently omits the invalid member. Ordinary incomplete Closed orders retain review. Verified Closed history contributes no open commitments/forecast consumption; preserve reservations/claims/allocations and planning equations.

## Isolated end-to-end evidence — T033 (before pilot)

On the authorized isolated site compare five methods/three Items/at least three valid periods; test no-valid/one-valid and exclusions. Generate without an Evaluation; preview/save Draft; optionally select compatible historical evidence; manager reviews/acknowledges fallback and approves; MM/MTS consumes unchanged daily contract. Evaluation remains outside approval. Verify daily charts/tables/UOMs, requested/full coverage, fallback/extension/provenance and unavailable future accuracy. Evaluation/preview/Save must create no operational documents. Preserve frozen EXP-01/02/03 hashes, ordinary operational obligations and native baseline. Report command/environment/pass/fail/skip and outcomes against FR/BR/AS/SC, including adverse/unchanged results.

## Gate 1 — separately authorized isolated tiny pilot (T036/T037)

Only after integration T033 and readiness T035 pass, record a new explicit pilot approval, confirmed isolated site, backup/verified recovery and fresh baseline. A tiny batch includes multi-item positive date, zero-only date and later staged date beyond authorized cutoff. Reject that future date **before it is sent with quantities**; future payloads are not submitted/logged at the site to test denial. Use metadata-only out-of-cutoff attempts or non-sensitive fixtures for rejection tests. Keep all real future vectors outside ERPNext.

Record SO names/Company/Customer/markers/docstatus/status/reservation, all line stock-UOM totals/dates/hashes; Bin actual/reserved/projected and SRE; SLE/GL; Delivery Note/Invoice/Payment/purchase/Production Plan/Work Order/Stock Entry; custom MR/claims/allocations; native Production Plan candidate selection; both MM/MTS outcomes and ordinary Closed review. Recheck the four fault positions with no escaped effects, exact retry, interruption/resume, authorization denial and future inaccessibility. Reconcile actual ERP totals and certified zeros against approved manifest. Any failure blocks target progression/full import; do not edit evidence or ledger internals to repair a failed pilot.

## Gate 2 — target deployment/migration before import (T038 first stages)

Obtain **explicit target deployment/migration authorization** for exact release, lmd.localhost and Company; test/pilot authorization is not target authority. Before migration take target database/files backup, verify recovery on an authorized disposable environment, assign rollback operator/criteria and maintenance isolation, preflight all links/indexes/permissions and existing-data/cutover compatibility. Protect private authorization/cutover artifacts and key verification history; do not expose them in public Files.

Only then execute authorized target migration. Verify schema sync/patch completion for all linked DocTypes, effective DocPerm/User Permission/source scope, all native/custom read-denial paths, generic protected-write denial, SO markers and indexes, old Approved consumption and unavailable legacy metadata. Use read-only checks or explicitly authorized reversible metadata checks; no target transaction creation tests are implied. Confirm migration imported zero historical orders. A failed verification blocks full import and uses the prepared restore/release rollback; no direct ledger/status mutation. Record actual permission and rollback evidence, not a checklist-only assertion.

## Gate 3 — separately authorized full historical dataset import (T038 decision/T039)

After successful pilot and target deployment review, obtain a separate explicit owner full-import decision identifying site, Company, dataset version, manifest hash/root, named maintainer, cutoff and evidence/recovery references. Install/match private owner policy through trusted operator deployment; planner/importer references cannot self-approve it. Registration and explicit cutoff authorization precede import, and coverage advances only through certified date requests. Target backup/permission/rollback readiness must remain valid and current.

Import only bounded dates at/before cutoff, stop on conflict, reconcile each item/date/hash/zero/order count and Bin/SRE/operational effects. Never send full manifest or future vectors to ERPNext. Interrupt/resume only from exact certified prefix; no silent overwrite/delete/repair. Record commands, passes/failures/skips, recovery and unresolved limitations. If target deployment or full import is not authorized, report it unrun and stop at that gate; Design Approval alone grants neither.

## Source Implementation Review evidence — 2026-12-01

Owner approval covered K01, the corrected design, source implementation and site-free pure unit tests. The installed Spec Kit implement prerequisites resolved this feature. The reviewer checklist retains all 36 original unchecked items. The requirements checklist retains 16 checked items.

Source under review includes certified dataset/evidence controllers, the post-model-sync migration patch and legacy cutover inventory, private owner policy checks, bounded manifest tooling, Sales Order source reads and the shared MM/MTS history check, Evaluation retention and Desk page, signed Forecast Version preview/Save and manager approval. The evaluation stores the full requested interval inside dataset bounds and reports incomplete, unverified and insufficient-history target exclusions. Mixed effective outputs retain fallback and recursive extension information.

Site-free command from repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=custom_apps/led_planning:../apps/frappe:../apps/erpnext \
  /workspace/development/lmd-bench/env/bin/python -m unittest \
  led_planning.tests.test_feature01_pure led_planning.tests.test_feature01_boundaries \
  led_planning.tests.test_feature01_history led_planning.tests.test_forecast \
  led_planning.tests.test_reconciliation led_planning.tests.test_operational_forecast
```

Final result: **31 passed, 0 failed, 0 skipped**. Earlier runs exposed an exact float assertion and a mocked exception that omitted its message. Both assertions were corrected. The existing forecasting mathematics received no edits. Source modules imported with no site initialized, modified/new Python and JSON parsed, the three updated JavaScript files passed `node --check`, and `git diff --check` passed for tracked files. The Merkle test prepared deterministic inputs in memory.

Runtime work unrun: real permission/DocShare/list/export checks, migrations, site fixtures, transaction rollback, concurrent writes, browser flow, workload measurements, pilot, target deployment and historical imports. Mocked native submit/close failures only establish exception propagation in the service. T033 retains all four real request and fresh-connection fault checks. At review, focus on effective Custom DocPerm after sync, native filter permission behavior, the load of validating the certified prefix and per-source permissions, and compatibility with configured hooks and external indexes.

Implementation decisions for review:

- Native Version reads deny the whole record if the viewer cannot read its linked Evaluation. Its sealed provenance and native Link field otherwise disclose the reference through direct document reads.
- For compatible historical evidence, generation maps forecast horizons up to 28 days to Evaluation horizon 28, up to 31 to 31, and longer to 90. The Evaluation's verified interval must end by Origin and its historical prefix must match.
- The installation patch uses normal marker indexes, native read-only metadata and controller enforcement, with unique protected evidence. It does not add a raised marker permlevel or grant selling permissions. Confirm nullable index behavior and dependent DocType ordering in the rehearsal.
- Automatic approval review blocked the T034 BPMN and process/role documentation reconciliation based on the earlier preservation instruction. The historical documents still describe the previous forecast approval workflow.

Stop at Source Implementation Review. Before the next stage, record authorization for a named disposable site and its migration and write test scope as T002/T003 require. Leave T015 and all later site gates open until that evidence exists.

## SI01–SI03 review and T002/T003 preparation — 2026-12-01

This section supersedes the earlier provisional optional-reference and T034 decisions. A reserved native Link stays empty on new Versions. A fixed-size encrypted slot in sealed provenance conceals the Evaluation identity and whether one was selected. Native Version read, manager approval and MM/MTS consumption use their own source rights. The custom API omits the slot and reveals a link only after current Evaluation authorization. Earlier plaintext-linked rows fail closed. The read-only inventory found no Feature 01 DocTypes on the current site. An exact 28-, 31- or 90-day span from Origin + 1 through To is required for an optional Evaluation. Every other valid horizon remains available with no reference.

The owner explicitly authorized C07 in the two INTEGRATED BPMN files and the directly affected role, process and context documentation. The detailed diagram assigns the existing approval task to the Manufacturing Manager / System Manager lane. XML, IDs, references and unchanged sequence-flow attributes passed static validation.

### Reusable isolated Test Bench and completed T015 — 2026-12-01

The owner approved activating the pinned main Bench baseline and separately authorized T002/T003/T015 on one reusable Test Bench. T033 was authorized later; its measured results and open checks are recorded below.

| Property | Main Bench | Reusable Test Bench |
|---|---|---|
| Bench and site | `/workspace/development/lmd-bench`, `lmd.localhost` | `/workspace/development/feature01-test-bench`, `feature01-test.localhost` |
| Database | `lmd-mariadb:3306/_6210acf5fcea76c9` | MariaDB 10.11.19, `localhost` over `runtime/run/mariadb.sock`, `led_feature01_test`, account `led_feature01_test@localhost` |
| App runtime | Baseline led_planning at `d1cd2dc953451f12b64783ba7fe051dd1c3671c6` | Reused the existing Frappe 16.56.0, ERPNext 16.54.0 and Python 3.14.2. Separate baseline and reviewed led_planning 0.1.0 copies |
| Isolation | Existing DB and Redis, no configuration changes | Private MariaDB and Redis 7.0.15 Unix sockets, private site key and paths, stopped scheduler and no workers or web server. CLI blocks all non-Unix socket creation |

The existing MariaDB account can access only its target schema and has no global provisioning grants. No provisioner credential was available for that service. The original dedicated hostname did not resolve. The Test Bench instead uses user-local MariaDB and Redis binaries extracted from Debian packages. It does not share database files, Redis, test configuration or credentials with the main Bench. MariaDB reported `@@skip_networking=1` and `@@lower_case_table_names=0`. Redis uses its own socket with TCP port disabled and separate cache/queue databases. The test account has grants solely on `led_feature01_test` and no global privileges beyond USAGE. The launcher verifies the outbound socket filter before running app code. Test Bench, socket and backup parents are 0700, and site config is 0600. The key and passwords are local to the test site.

#### Main baseline activation and rollback

Archived the pinned app with `git archive d1cd2dc953451f12b64783ba7fe051dd1c3671c6 custom_apps/led_planning`. Staged it outside the feature checkout under `/workspace/development/lmd-main-baseline/d1cd2dc95345-x8uxns13`. Recorded both original symlink targets in `mapping.json` and prepared `rollback.sh` before changing links. The first tentative swap was rolled back after Python still resolved the old checkout. The editable finder embedded an absolute checkout path. Backed up that finder as `editable_finder.before.py`, updated its led_planning package and namespace paths to resolve through the Bench app symlink, and atomically activated the two links. No checked-out source changes, common configuration edits, package reinstall or service reload were needed. No main web listener or affected local process was found.

The activated baseline imported with no `PYTHONPATH` override. Both links resolved to the pinned archive and the original whitelisted generation, MM and MTS functions loaded. Using a target connection with `START TRANSACTION READ ONLY` and a final rollback, read Approved `LED-FC-00005`, obtained one legacy preview row with `save=False`, converted 270 Approved daily rows, and ran MM and MTS backend snapshots that returned two and one demand records respectively. These were backend checks. A live browser flow was not exercised. The target still has five Forecast Versions and zero Feature 01 patch rows.

#### T015 exact execution and outcomes

All site actions were fixed to `feature01-test.localhost`. Site provisioning used the following reusable paths and commands. `runtime/no-network.py` applies the socket filter before executing each CLI process. `runtime/create-site.py` provisions only the test account and site. It invokes `new-site feature01-test.localhost --db-type mariadb --db-name led_feature01_test --db-user led_feature01_test --db-host localhost --db-socket <test socket> --no-setup-db --install-app erpnext --install-app led_planning` after creating the dedicated database and account. Passwords are passed privately.

```sh
b=/workspace/development/feature01-test-bench
cd "$b/sites"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$b/apps/led_planning:$b/apps/frappe:$b/apps/erpnext"
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/create-site.py"
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/rehearse.py" seed
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/rehearse.py" baseline
"$b/runtime/site-bench" --site feature01-test.localhost backup --with-files
# Select sources/reviewed via the Test Bench app symlink before migration.
"$b/runtime/site-bench" --site feature01-test.localhost migrate --skip-search-index
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/rehearse.py" permissions
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/rehearse.py" migrated
# Select sources/baseline in the Test Bench before restore.
back="$b/sites/feature01-test.localhost/private/backups"
tag=20261201_133817-feature01-test_localhost
"$b/runtime/site-bench" --site feature01-test.localhost restore "$back/$tag-database.sql.gz" --with-public-files "$back/$tag-files.tar" --with-private-files "$back/$tag-private-files.tar" --db-root-username frappe --db-root-password socket-auth
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/rehearse.py" restored
# Archive the first cutover inventory outside the site and select sources/reviewed again.
"$b/runtime/site-bench" --site feature01-test.localhost migrate --skip-search-index
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/rehearse.py" permissions
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/rehearse.py" migrated
```

A mounted-volume case-handling issue interrupted the first clean install. Rebuilt the private DB service with its data on a case-sensitive `/tmp` filesystem and retained the first-attempt evidence. The original controller then created genuine synthetic Draft `LED-FC-00001` and Approved `LED-FC-00002`, with 84 daily rows per Version. Created Company, fiscal data, warehouses, customer, items, prices and BOMs in the disposable site. No Sales Orders were needed. `baseline-fixtures.json` retains fixture states and row digests. Baseline DB and public/private file backup archives passed integrity checks. The file archives contained no business attachments. The private key-bearing config backup remains in the test backup directory.

The first Feature 01 migration found that the Frappe patch parser requires both sections. Added an empty `[pre_model_sync]` section to the app's `patches.txt` and left the Feature 01 patch in `[post_model_sync]`. Successful migration verified the three new DocTypes, both SO markers, the nullable unique preview ID, three unique evidence indexes and seal length/validity for both legacy Versions. Verified ordinary blank marker handling, denied access for a fixture reader without Company rights, and read-only access and legacy conversion for a separate reader with Company/Item scope. The original fixture reader denial was expected after inspecting its Company rights. Restore returned the old schema, removed the patch log entry, and reproduced both baseline rows with the same 84-row Approved conversion. Reapplication passed the same checks and reproduced a byte-identical private legacy cutover inventory. The final test site has one Feature 01 patch entry and zero Sales Orders.

Evidence is under `/workspace/development/feature01-test-bench/evidence`, including `verify-first.log`, `verify-restore.log`, `verify-reapply.log` and `baseline-backup.sha256`. The reusable services can be checked or started with `/workspace/development/feature01-test-bench/env/bin/python /workspace/development/feature01-test-bench/runtime/start-services.py`. MariaDB needs its case-sensitive runtime data directory. If that temporary directory is lost on environment reset, recreate it and recover from the durable test-only backups before using this site.

T015 passed. Final site-free regression result was **33 passed, 0 failed, 0 skipped**. No T033 requests, pilot, deployment or official import ran. T033 requires new owner authorization and fixture readiness on this exact socket-backed Test Bench.

### Test source and execution status

Authored 13 request/integration cases in `led_planning/tests/feature01_site_suite.py`, spanning T009/T011/T013/T018/T024/T028/T031/T032. The suite covers actual WSGI request rollback at four fault positions, fresh-connection table/queue/effect checks, import and Save concurrency and retry, evidence and source reads, Evaluations and permission denial, independent Version approval and both planning snapshots, and native document controls. No integration cases were executed. The fixture manifest and expected planning fields still need the approved site's measured baseline. The suite includes a source-revocation case and a required fixture matrix for installed Data Import, print, export and chart routes. The concrete route fixture values, authorized-writer Data Import checks, interrupted batch/cutoff races and configured integration observations remain open. The task boxes for those mixed test tasks stay open. Final site-free result is **33 passed, 0 failed, 0 skipped** using the command above in Source Implementation Review evidence. The SI follow-up and earlier T015 preflights did not write either site. The completed rehearsal above wrote only the disposable site.

### T033 authorized disposable-site evidence — 2026-12-01

The owner authorized T033 and synthetic fixture writes only on `/workspace/development/feature01-test-bench`, `feature01-test.localhost`, `led_feature01_test`. The preflight confirmed the reviewed 215-file source manifest, exact `localhost` MariaDB socket and restricted schema-only account, private Redis socket, site key/config permissions, `@@skip_networking=1`, scheduler/mail muted, checksum-verified T015 recovery archives, and main Bench app/asset links still targeting the pinned `d1cd2dc953451f12b64783ba7fe051dd1c3671c6` baseline. The Test Bench launcher denied AF_INET/AF_INET6. No target transaction was written.

The actual site commands used the following fixed context; full stdout and failure traces are in `/workspace/development/feature01-test-bench/evidence/t033-*.log`. The private policy, tokens, manifest and test approval remain under the disposable site's `private/` directory with mode 0600. They are synthetic test artifacts, not the official historical dataset.

```sh
b=/workspace/development/feature01-test-bench
cd "$b/sites"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$b/apps/led_planning:$b/apps/frappe:$b/apps/erpnext"
"$b/runtime/site-bench" --site feature01-test.localhost backup --with-files
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-setup.py" setup
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-setup.py" fiscal-years
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-prepare-suite.py"
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-setup.py" seed 2024-02-24
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-run.py" led_planning.tests.feature01_site_suite.Feature01Requests.test_01_authorized_import_guards_rollback_and_retry
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-setup.py" seed 2024-05-02
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-setup.py" seed 2024-06-15
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-setup.py" seed 2025-04-01
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-setup.py" extend-cutoff
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-setup.py" seed 2026-12-01
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-finalize.py"
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-run.py" --middle
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-workload.py"
```

The 19 request cases were executed in phases because first-import fault cases require an unimported date. After fixture corrections, each case passed at least once: **19 passed, 0 failed, 0 skipped**; site-free regressions **33 passed, 0 failed, 0 skipped**. Initial diagnostic runs failed on missing synthetic 2024/2025 Fiscal Years, a concurrent first insert returning `DUPLICATE_CONFLICT` followed by a clean exact retry, a concurrent Save returning generic 403 followed by the same Version on retry, and a test that demanded fallback acknowledgment for a direct weekday forecast. The missing Fiscal Years and Item BOM/replenishment policy were test-master defects; the assertions were corrected to require one durable result, denial without disclosure, and exact retry. No production forecasting equation changed. No final result counts include those failed exploratory runs; their logs are retained.

The strengthened fault matrix stored eight before/after snapshots in `evidence/t033-transaction-snapshots.jsonl`: four positive native positions and two zero-only evidence/coverage positions all had byte-identical business/search/queue/effect digests after request completion and fresh connection. The positive baseline digest began `cbf3432e1657651f`, the zero baseline `0546b9206c86f58f`; actual `__global_search` rows stayed 0, private queue stayed at 12 pre-existing `User.create_contact` jobs, and isolated outbound sink hashes stayed unchanged. This is actual table/queue observation; the earlier `--skip-search-index` migration flag alone is not atomicity evidence. A populated active search index and configured external integration sinks remain unverified. Clean positive retry created one Closed SO/evidence row and advanced generation once; concurrent conflict/retry made no duplicate. Clean zero retry created one evidence row and no SO. The same-cutoff/import race kept verified prefix, generation and SO/evidence counts unchanged. Six seed invocations across the original run and restored checkpoint resumed the certified prefix without reimporting prior dates.

The bounded WSGI workload requested **1,277 dates × 3 Items × 5 methods**. It scored 27 complete verified 28-day periods and disclosed 11 insufficient-history, 7 unverified-target and 1 partial-target exclusions. Evaluation took **7.713 s** and returned 11,340 detail rows; first and last 200-row pages took **0.098 s** and **0.097 s**; a 91-day Preview took **0.266 s** for 273 rows. Peak process RSS was 167,652 KiB. These are this disposable host's measured request times, not target or browser latency. Five-method item/UOM pair counts, one-valid/no-valid outcomes, exact optional 28/31/90 references, 91-day no-reference generation, permission revocation, native REST v1/v2 and selected JSON, Data Import denial even for a named writer, manager approval with Evaluation denied, and real MM/MTS snapshots passed. Source-level Desk navigation and synthetic-not-revenue labels were reviewed; no browser binary was available in the isolated runtime and no loopback listener was opened.

After the workload a checksum-verified site backup `20261201_172031-feature01-test_localhost` was taken. A site-specific restore of the post-T015, pre-T033 `20261201_135039-feature01-test_localhost` archive reproduced zero SO, zero Dataset and two sealed legacy Versions. The zero/native fault matrix was rerun there. Restoring the full T033 backup recovered **27 SO, 1,066 evidence rows, 5 Evaluations, 8 Versions**, cutoff/verified-through 2026-12-01, generation 1,066, and Approved `LED-FC-00006`; private policy/token/cutover artifacts were copied from verified mode-0600 recovery copies. Final native effects were 26 Closed synthetic SO plus one ordinary open SO, zero SRE/SLE/GL/downstream documents, zero claims/allocations, and a 5-unit ordinary open-order Bin reservation. Certified Closed history was excluded from MM/MTS open commitments. No target operation occurred.

The two site-specific recovery commands used the same `b` and `cd "$b/sites"` context above; both backup sets passed SHA-256 checks. The second restore completed before the final identity/count verification.

```sh
back="$b/sites/feature01-test.localhost/private/backups"
"$b/runtime/site-bench" --site feature01-test.localhost restore "$back/20261201_135039-feature01-test_localhost-database.sql.gz" --with-public-files "$back/20261201_135039-feature01-test_localhost-files.tar" --with-private-files "$back/20261201_135039-feature01-test_localhost-private-files.tar" --db-root-username frappe --db-root-password socket-auth
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/t033-run.py" led_planning.tests.feature01_site_suite.Feature01Requests.test_17_zero_day_rollback_and_exact_retry
"$b/runtime/site-bench" --site feature01-test.localhost restore "$back/20261201_172031-feature01-test_localhost-database.sql.gz" --with-public-files "$back/20261201_172031-feature01-test_localhost-files.tar" --with-private-files "$back/20261201_172031-feature01-test_localhost-private-files.tar" --db-root-username frappe --db-root-password socket-auth
```

T033 remains **open**. Browser Desk interaction, a populated active search index, configured outbound integrations, and claim/allocation or delivered-order lifecycle cases lack end-to-end evidence. The private queue contains 12 isolated fixture-created contact jobs; no worker or scheduler ran. A concurrent first Save may return a generic 403 from a stale permission snapshot, but a fresh exact retry returns the one committed Version. This safe retry behavior was observed; the first-response compatibility limit remains for review. T036 pilot approval is not requested until T033 acceptance is complete.

### T035 target readiness documentation — prepared, execution gated

The source-reviewed migration order is Dataset → Day Evidence/Evaluation → Version links → Sales Order Custom Fields/indexes/roles/DocPerm/hooks and private legacy cutover seals. T015 proved this order, nullable preview uniqueness, three unique evidence indexes, legacy Approved conversion, restore and reapplication on the isolated site. The source-reviewed workspace has Forecast Evaluation and Generate Forecast shortcuts, and Version detail routes only to an authorized Evaluation. The three new Desk views now label synthetic demand as planning evidence, not revenue or actual customer sales. Browser rendering remains pending.

Before any target deployment, the named operator and rollback owner must record a separate owner decision for **`lmd.localhost` / `_6210acf5fcea76c9`**, exact reviewed release/source hashes, Company and master scope. Preserve the main Bench's pinned baseline until that decision; schedule only the approved source mapping/process reload under maintenance. Inventory Version rows and source/schema parity, Company/Item/warehouse/SO rights, current native MM/MTS snapshots, private policy/root/cutoff and legacy cutover manifest. Take target database plus public/private-file backup with explicit `bench --site lmd.localhost backup --with-files`, verify archive hashes and restore that backup to an authorized isolated recovery site before any target migration. Identify the rollback operator, service stop/reload commands, backup tag and criteria before cutover; never infer rollback authority from this document. After a separately authorized migration, verify all linked DocTypes, patch log, SO fields/indexes, role/DocPerm/hooks, legacy seals and original row digests, native and custom negative reads including JSON/export/chart/share, independent Version versus Evaluation access, and Approved MM/MTS read compatibility. Pilot, target migration and official import remain separately gated.

### T033 focused follow-up R01–R05 — 2026-12-01

Preflight reconfirmed `feature01-test.localhost` / `led_feature01_test`, private Unix sockets, 215 reviewed source hashes and the main Bench's pinned baseline. R01 root cause was MariaDB REPEATABLE READ: a waiting Save locked the winner's committed Version, while its older permission snapshot could not see that row and returned generic 403. `forecast_version.save` now emits `RETRYABLE_CONFLICT` only for this invisible-row case; visible unauthorized records retain denial. The concurrent regression passed. A measured pair returned HTTP 200 and HTTP 417 `RETRYABLE_CONFLICT`; fresh exact retry returned the one permitted `LED-FC-00011` with `reused=true` and no overwrite.

R02 used Frappe's native `update_global_search`/`sync_global_search` to index an existing synthetic Closed Sales Order and enabled only Sales Order in isolated Global Search Settings. The active `__global_search` contained one row. Administrator received one `Synthetic` hit; the unscoped user received zero. Protected Evaluation rows remained absent. `test_20_populated_native_search_denies_unscoped_disclosure` passed. Rollback of a new native import with this populated index remains unrun; the prior six fault snapshots had an empty index.

R03 used local notification and webhook file sinks under `runtime/no-network.py`. Rollback wrote zero files; commit wrote one record to each. This verifies Frappe callback behavior, not importer-triggered integrations. No external communication was sent.

R04 submitted a synthetic native five-unit Material Receipt (one SLE), then two native Delivery Notes for two and three units against an ordinary five-unit Sales Order (one SLE each). The order progressed from open to partial delivery to fully delivered/`To Bill`; final finished-goods actual stock was zero. MM and MTS then conservatively returned `forecast timestamp missing; Needs Review`, because manager approval changed the Version modification timestamp. The existing rule was preserved. Earlier open-order MM/MTS and incomplete Closed-order checks passed. No site claim/allocation fixture exists; relevant site-free planning regressions passed 26/26. Recovery backup: `20261201_175218-feature01-test_localhost`.

R05 browser evidence remains pending. Playwright Python is installed but no local browser binary was found; no Desk listener was opened. Manual UAT on this exact disposable site: (1) scoped planner opens Workspace → Forecast Evaluation, runs five methods with a partial period, and checks requested range, exclusions, per-Item/UOM scores, chart and pages; (2) planner previews 28 days with/without optional Evaluation and checks Origin, full coverage, UOM, chart and Draft Save; (3) authorized manager opens the Version, checks synthetic notice, daily rows and approval, then confirms an Evaluation-restricted manager sees no link/name/JSON; (4) unscoped user checks the three Desk routes and native list/search/print/export denial. Record URL, actor, screenshots, console/network errors and expected/actual for each step.

Commands: guarded `t033-run.py` executed `test_05_reviewed_save_concurrency_tamper_and_new_intent` and `test_20_populated_native_search_denies_unscoped_disclosure`; guarded `runtime/r03-callbacks.py` tested local sinks; site-free `python -m unittest led_planning.tests.test_mts led_planning.tests.test_mts_time_phased led_planning.tests.test_mts06_allocation_trace led_planning.tests.test_mts09_closure` ran 26 cases. Logs: `evidence/r01-save.log`, `r02-search.log`, `r04-pure.log`; local sinks: `r03-notification.sink`, `r03-webhook.sink`. T033 stays open for populated-index rollback, importer-triggered outbound effects, site claim/allocation fixtures and browser UAT. T035 stays complete; T036/T037 remain gated.

### T033 backend closure and manual UAT handoff — 2026-12-01

The preceding R02/R03/R04 open items are superseded by these site-specific results. The source-reviewed Test Bench still resolves `apps/led_planning` to `sources/reviewed`; the main Bench still resolves to pinned baseline `d1cd2dc953451f12b64783ba7fe051dd1c3671c6`. Every backend command below used `feature01-test.localhost` / `led_feature01_test`, the private MariaDB and Redis Unix sockets, `@@skip_networking=1`, and `runtime/no-network.py`. No main-site write occurred.

- **R02/R03, actual Historical Importer:** with nine populated active `__global_search` rows, `runtime/r02r03-import.py` injected a native post-submit fault. Fresh-connection before/after database and Redis queue snapshots both hashed `c710d1150ca74de6fc920681e4d27177b616f4021ac67abce52792cf3fc43548`; index 9→9, search queue 0→0, local notification/webhook sinks 0→0 bytes. HTTP 417 identified the injected fault. A clean retry returned HTTP 200 and one certified native order, `SAL-ORD-2026-00002`; both configured importer-triggered local sinks wrote exactly one `committed\n` event. Native `sync_global_search()` drained one committed queue entry and indexed that order once. No external communication occurred. The fault exposed Frappe's pre-commit global-search queue write. `services/historical_dataset.py` now suppresses native search queuing only during certified SO creation and enqueues the native index update in `after_commit`; the reviewed source copy and manifest match. Fault evidence: `evidence/r02r03-fault-result.json`, `r02r03-notification.sink`, `r02r03-webhook.sink`. The exact pre-R02/R03 recovery archive `20261201_180002-feature01-test_localhost` was SHA-256 checked and restored afterward with its site-private files.
- **R04, native lifecycle:** guarded `runtime/r04-lifecycle.py` used Approved legacy Version `LED-FC-00002` and the existing industrial Item. MTS Preview proposed 105 Manufacture units; the authorized MRP run `LED-MRP-00012` approved its recommendation and created claim `LED-CLM-00013` plus native draft `MAT-MR-2026-00001` for 105. The allocation service created `LED-ALC-00014`; an identical assign reused that row (one active allocation). Native MR submit/cancel released it. A following Preview returned Ready, no live draft claims and 105 uncovered units; FG stock stayed zero. `runtime/r04-orders.py` created one ordinary three-unit SO `SAL-ORD-2026-00028`, one native three-unit Material Receipt and two Delivery Notes for 1 then 2. Open outstanding demand was 3, partial outstanding demand 2 with total forecast consumption 3, and fully delivered outstanding demand 0 with consumption 3 and two ledger traces. Bin actual stock went 3→2→0, with matching SLE; the full state was `To Bill`. The legacy Version's unchanged creation timestamp provided a provable cutoff. `runtime/r04-verify.py` found 84 MM demands and a Ready MTS snapshot: the 9W order's three units appeared once as delivered forecast consumption, with no outstanding quantity; the cancelled industrial request supplied no live coverage. The separate manager-approved Version still yields conservative Needs Review when its approval timestamp cannot be proven. No planning mathematics or native lifecycle rule was changed.
- **Affected regressions:** site-free `unittest` for `test_feature01_pure`, `test_feature01_history`, `test_feature01_boundaries`, `test_mts`, `test_mts_time_phased`, `test_mts06_allocation_trace`, `test_mts09_closure`, and `test_mts_rolling_settlement` passed **59/59, 0 failed, 0 skipped** under the no-network launcher. Log: `evidence/r02r04-pure.log`. The guarded importer fault/commit, native lifecycle, ordinary-order sequence and final read-only verification all passed. No browser test was executed.

Exact backend command form: `r02r03-import.py` ran on the prepared active-index pre-fault checkpoint; the R04 scripts ran after restoring the SHA-256-verified `20261201_180002-feature01-test_localhost` checkpoint. Do not run this sequence again on the current site without resetting it to the matching authorized checkpoint; the successful scripts create synthetic records.

```sh
b=/workspace/development/feature01-test-bench
cd "$b/sites"
export PYTHONPATH="$b/apps/led_planning:$b/apps/frappe:$b/apps/erpnext"
for script in r02r03-import.py r04-lifecycle.py r04-orders.py r04-verify.py; do
  "$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$b/runtime/$script"
done
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" -m unittest \
  led_planning.tests.test_feature01_pure led_planning.tests.test_feature01_history \
  led_planning.tests.test_feature01_boundaries led_planning.tests.test_mts \
  led_planning.tests.test_mts_time_phased led_planning.tests.test_mts06_allocation_trace \
  led_planning.tests.test_mts09_closure led_planning.tests.test_mts_rolling_settlement
```

**R05 manual UAT, owner action pending.** The prepared `runtime/manual-uat-listener.py` checks the exact site/database/source, binds only `127.0.0.1:18733`, rejects Python outbound TCP connects, uses private Unix sockets, and disables debugger/reloader. It has been syntax checked but has **not** been started or browser tested. From the Test Bench host, run:

```sh
b=/workspace/development/feature01-test-bench
cd "$b/sites"
PYTHONPATH="$b/apps/led_planning:$b/apps/frappe:$b/apps/erpnext" "$b/env/bin/python" "$b/runtime/manual-uat-listener.py"
```

Open `http://127.0.0.1:18733/app` in a browser on that host; if remote, use a local-only SSH tunnel to port 18733. Do not expose the listener on another interface or use a proxy. Use the existing test-only users `t033-planner@fixture.invalid`, `t033-manager@fixture.invalid`, `t033-manager-no-evaluation@fixture.invalid`, and `t033-unscoped@fixture.invalid`. An authorized site administrator must set short-lived passwords through this site's User form before browser login; do not put passwords or API tokens in the checklist. Keep workers/scheduler disabled. Stop the listener with Ctrl-C after recording evidence.

Manual checklist (record actor, URL, expected/actual, screenshot, console/network errors and time for each):

1. Planner: Workspace → Forecast Evaluation; run all five methods over a range with a partial period. Confirm requested dates, complete verified scored periods, disclosed exclusions, Item/UOM scores, chart and pagination.
2. Planner: Generate Forecast; Preview exactly 28 days with and without optional Evaluation. Confirm Origin, daily rows, chart, synthetic-demand label and full horizon; Save once and repeat the same Save to confirm one immutable Draft.
3. Manager: Forecast Versions; open the saved Draft, inspect provenance/daily rows, approve through the authorized manager action and verify MM/MTS consumption. Evaluation-restricted manager: open that Version and confirm no Evaluation name, link, JSON or route disclosure while Version remains readable.
4. Unscoped user: verify no access to Evaluation, generation and Version Desk routes or native list/search/print/export. Record any unexpected response without sharing protected content.

T033 remains **unchecked solely for owner-run browser acceptance**. T035 is complete. Do not request T036 pilot authorization until manual UAT evidence is reviewed.


## Post-UAT integration review — 2026-12-02 (current disposition)

**T033 remains unchecked and is not eligible for acceptance.** The owner has now reported the
manual browser acceptance results below, superseding the preceding “R05 owner action pending”
status. A broader site-free compatibility run found one error and triggered the requested stop.
The new lifecycle hooks are source-reviewed but have not been rehearsed on a site.

Current branch/HEAD are `001-demand-forecast-evaluation` /
`d1cd2dc953451f12b64783ba7fe051dd1c3671c6`; `.specify/feature.json` selects this feature.
Main app mapping still points to the pinned `lmd-main-baseline/d1cd2dc95345-x8uxns13` copy.
The existing Test Bench mapping is `apps/led_planning` → `sources/reviewed`.
Live socket-only read-only verification returned exactly
`('led_feature01_test', 'led_feature01_test@localhost', 1)`, with privileges on that schema only,
private Redis, scheduler paused and mail muted. Versions: Frappe 16.56.0, ERPNext 16.54.0,
led_planning 0.1.0. No main-site operation or runtime-mapping change occurred.

Owner-reported **Manual UAT**: Forecast Version UI **12/12 PASS**, functional TC-01–TC-20
**20/20 PASS**, security/legacy SEC-01–SEC-07 **7/7 PASS**. Forecast Evaluation and Generate
Forecast UI/functionality were also accepted. These 39 overlapping checks are not 39 unique
requirement claims, automated test results or independently collected browser evidence.
Save Draft, Preview/Version Integrity and Preview Invalidation passed the subsequent manual
retest; their original causes were not established. No browser automation ran in this review.

Current automated evidence in `/workspace/development/feature01-test-bench/evidence/post-uat-20261202/`:

| Execution | Actual result | Evidence |
|---|---|---|
| Initial eight relevant pure modules, repository source, existing no-network launcher | 59 passed / 0 failed / 0 skipped, 0.116s | `initial-pure.log` |
| Same eight modules with six added policy/scope/role tests | 65 passed / 0 failed / 0 skipped, 0.109s | `final-pure.log` |
| Seven additional forecast/material-planning/MTS-guard compatibility modules | 36 executed: 35 passed, 0 assertion failures, **1 error**, 0 skipped, 0.273s | `compatibility-pure.log` |
| App syntax | 161 Python AST parses, 35 JSON parses; three JS `node --check` successes | Exact invocation/outcomes in the review |

The compatibility error is
`MTSAdapterGuardTests.test_unreserved_sales_lines_use_stock_units_and_row_identity`:
the old unit fixture patches `mts.frappe`, while `_sales_commitments` now calls the shared
historical reader using its own unbound Frappe DB. It errors before the UOM/row assertions.
Execution stopped without changing the test or bypassing live source guards.

| Task | Actual suite / evidence | Disposition and remaining gap |
|---|---|---|
| T009 | `feature01_site_suite` 01/17/18; pure Merkle and new `OwnerPolicyTests`; historical R02/R03 scripts | Open: all-four-position populated-index/configured-sink evidence and full reservation/interruption/policy/API negatives incomplete. |
| T011 | Request 02/10/12; `test_feature01_history`; new complete-source scope test | Open: native full-source revocation and deleted/moved/changed-member matrix incomplete. |
| T013 | Request 03/10/11; historical R04 lifecycle/orders; existing MTS regressions | Open: current MTS guard harness error and both-planner mutation matrix. |
| T018 | Request 04/08/09/12–15/19 | Open: calculation/persistence failure and hidden-fingerprint reuse, full native surface matrix. |
| T024 | Request 05/09/14/16; preview/intent pure tests | Open: backdated/blank/forged provenance and complete Draft mutation/reuse-after-approval/hidden retry matrix. |
| T028 | Request 06/07/19; durable/legacy seals; owner Manual UAT | Open: full audit/provenance/new-versus-legacy native mutation negatives. |
| T031 | Request 07/11; historical R04 and current compatibility/pure regressions | Open: compatibility error and full consumer scope/integrity negative matrix. |
| T032 | Request 08–10/12–14/18–20; new owner/scope/marker/intent pure checks | Open: pure mocks do not replace all-four-DocType native/API, Item/whole-parent SO scope and revocation/reuse evidence. |
| T033 | Current pure results, historical workload, owner Manual UAT and source review | Open: regression error, mandatory coverage gaps, unrehearsed new hooks and unsynchronized final source. |

Detailed Task → FR/BR → AS → actual function → execution evidence → result → gap matrix,
exact commands, root causes, full Manual UAT record, source changes and proposed recovery/migration
procedure are in [post-uat-review.md](post-uat-review.md).

Deployment/navigation readiness: stale source `modified` timestamps caused native sync to skip
Workspace/Sidebar; Sidebar also needed explicit Page entries. UAT source contains the corrected
timestamps, required Workspace type and navigation entries, and current Test Site has them.
Six navigation-only roles were not created by DocType sync; the roles-only P01 helper now runs
before install/migrate. Native fresh installs skip patch execution, so `after_sync` now calls the
existing Feature 01 adjunct patch. No unconditional metadata overwrite, user assignment or
permission matrix apply was added. The earlier dashboard cleanup fix is preserved. Test Bench
asset manifests resolve all targets; their prior assembly repair is an infrastructure issue.
Main pinned baseline has missing LED CSS build targets, observed read-only and left unchanged.

Frozen research: all 36 files matched HEAD at inspection (`frozen-before.json`,
`frozen-head-comparison.json`); no research/EXP operation ran. The five UAT source files matched
the reviewed copy, but the old manifest had stale hashes. The old active manifest was preserved
and **not updated**, because the failing regression stopped final source review/synchronization.
`post-uat-20261202/candidate-source.json` is a repository-only inventory, not a final reviewed
manifest; four changed app files are not synchronized. Final credential/artifact audit and final
integrity/syntax recheck after any next fix remain required.

Task markers stay **26 checked / 14 unchecked** with no new completions. Existing T015 is
historical rehearsal evidence and T035 is deployment-document preparation; neither certifies
these new hooks. All reviewer-owned checklist markers are unchanged.

Next action: review the mandatory regression stop, authorize continuation to repair the isolated
unit harness and rerun the named suites, then close the detailed mandatory evidence gaps.
The proposed additional native operation is a separately approved backup/recovery-backed
`runtime/site-bench --site feature01-test.localhost migrate --skip-search-index` on the existing
Test Bench. Fresh-install-hook verification additionally needs an approved suitable checkpoint
restore/native install; ordinary migrate does not prove it. Exact procedure is in the review.
No migration, restore, site initialization or new native transaction was attempted here.

Authority remains distinct: current source/site-free review and previous synthetic integration
authority are **not** T036 pilot approval, T037 pilot execution, T038 target deployment/migration,
T039 official import or T040 final acceptance. All those gates remain closed; no convergence ran.


## Regression-stop follow-up — 2026-12-02 (latest checkpoint)

The original unit error was reproduced individually and fixed only in its MTS fixture, supplying
explicit historical-source inputs to the real reader. All original assertions remain; no production
adapter/service/controller/engine/hook changed. Exact paths/functions, current task-to-test matrix,
commands and the proposed lifecycle procedure are in the latest section of
[post-uat-review.md](post-uat-review.md).

| Current execution | Actual result | Runtime |
|---|---|---|
| Exact unit before / after correction | 1 ERROR / 1 PASS, no skips | 0.031s / 0.000s |
| Complete compatibility suite | 36 PASS, 0 failures/errors/skips | 0.246s |
| Required original affected suite | 65 PASS, 0 failures/errors/skips | 0.113s |
| Five new pure methods | 5 PASS, 0 failures/errors/skips | 0.042s |
| Expanded affected suite | 70 PASS, 0 failures/errors/skips | 0.120s |
| Fail-fast request selection | 2 executed: 1 PASS / 1 ERROR, 0 failures/skips; 16 scheduled cases not reached | 0.983s |

Evidence: `/workspace/development/feature01-test-bench/evidence/post-uat-regression-20261202/`:
`exact-before.log`, `exact-after.log`, `compatibility.log`, `affected-65.log`, `new-pure.log`,
`affected-70.log`, `requests.log`, and full `executed-commands.txt`. Repeated runs overlap.

**New mandatory stop:** request 02 historical quantities/scope/zero PASS; request 03 raised
`forecast timestamp missing; Needs Review` for `SAL-ORD-2026-00028/03qu4i747o`. Its fixture passes
only Company/Item/warehouse/as-of 2026-12-01. The retained R04 ordinary order is now fully delivered
(3/3, To Bill) with delivery date 2026-12-02, requiring a provable forecast cutoff. The guard is
preserved. No second fixture correction or subsequent tests ran; only read-only diagnosis and
reporting followed. Neither executed request case wrote documents/native transactions.

Five added pure methods cover evidence-linked source drift and forged/unreadable markers,
unsafe import settings, evaluation failures and provenance/source revocation. Seven new native
cases 21–27 cover protected mutations; all-four-DocType counts/JSON/search; Item revocation/hidden
reuse; backdated/copied/blank/flagged insert; genuine legacy-Draft regeneration; expired retry after
approval; and supplied audit rejection. **All seven new native cases remain unexecuted.** Sixteen
scheduled cases were not reached, not counted as skips. Restore-dependent fault matrices remain
blocked by the explicit no-restore/no-migration instruction.

Preflight reconfirmed branch/HEAD, exact isolated DB/schema-only account and main/test mappings,
private Unix sockets, T033/T015 guards, paused scheduler, muted mail and no-network launcher.
After full diff/isolation review, six files were synchronized (four test files and earlier
hooks/rbac); all **215 candidate hashes match** repository/reviewed source. Prior source/manifests
are preserved and active `reviewed-source.json` remains unchanged. `candidate-source.json` is a
synchronized test candidate, not a lifecycle-accepted release. Syntax: 161 Python/35 JSON files
parsed; exact private-key/password/token scan found no matches in repository inventory.

Frozen integrity: **36 established baseline files + 29 specific manifest/source/artifact checks
PASS**, zero differences (`frozen-verification.json`), including EXP-02/03 frozen-source anchors
and retained replication chains. No frozen data/manifest/EXP result was changed or regenerated.

Task markers stay **26 checked / 14 unchecked**; no task/reviewer mark newly checked.
T009/T011/T013/T018/T024/T028/T031/T032 remain partial per the latest review matrix.
**T033 stays open; the feature is not ready for separately authorized lifecycle rehearsal.**
First reconcile request 03 using a genuine persisted cutoff and explicit missing-cutoff negative,
then rerun stopped/native mandatory cases. Do not fabricate timestamps or alter operational data.
The review gives exact proposed backup, approved restore, migrate, verification and rollback steps.
None was executed. Pilot, target deployment/import, Git mutations and convergence remain unrun.


## Native fixture stabilization — 2026-12-02 (latest disposition)

**Case 03 is fixed and repeatable. A genuine API contract failure at case 27 stopped execution.**
T033 remains open; lifecycle rehearsal is not ready. See the latest section of
[post-uat-review.md](post-uat-review.md) and the full
[28-case fixture-precondition matrix](fixture-preconditions.md).

Case 03 now uses sealed Approved legacy LED-FC-00002's genuine unchanged creation cutoff,
**2026-12-01 13:38:16.539454**, before the R04 deliveries. Its positive scenario passed twice without
reset; explicit case 28 proves the missing-timestamp Needs Review guard still rejects. The retained
R04 orders/timestamps were untouched. Native independently tagged SO 00029 provides one actual open
9W unit (current native transaction date 2026-12-02, delivery 2026-12-03), created/submitted once as
the existing sales_writer. Case 06 creates its own reviewed Draft; case 11 uses today's legitimate
stock planning date with that persisted forecast cutoff and existing MTS stale policy. Corrected
payloads compare exact Decimal quantity, genuinely change calibration JSON and JSON-encode GET filters.
All app changes are confined to `tests/feature01_site_suite.py`; production logic is unchanged.

| Current execution | Result | Runtime |
|---|---|---|
| Corrected 03 → missing-cutoff 28 → 03 repeat | 3 PASS, 0 failures/errors/skips | 1.189s |
| Both actual MM/MTS paths, case 11 | 1 PASS, 0 failures/errors/skips | 0.752s |
| Corrected native mutation matrix 21 | 1 PASS, 0 failures/errors/skips | 4.008s |
| Remaining 08, 22–27 | 7 executed: 6 PASS, 1 FAIL (27), 0 errors/skips | 7.473s |
| Final relevant pure suite | 70 PASS, 0 failures/errors/skips | 0.114s |
| Final compatibility suite | 36 PASS, 0 failures/errors/skips | 0.252s |

Two complete-suite attempts retained diagnostic fixture failures before correction: 11 executed
(9 PASS, 1 ERROR, 1 skip), then 21 executed (18 PASS, 1 FAIL, 2 skips). These are not discarded.
Across phased applicable executions, **25 distinct native cases PASS, 1 FAIL (27), 2 blocked skips
(01/17)**; there was no single green 28-case execution. All seven previously unexecuted native
cases ran: 21–26 PASS, 27 FAIL. Skipped first-import faults require restored checkpoints prohibited
by this request. Repeated runs overlap; Manual UAT stays separately owner-reported evidence.

Actual failure: approval POST containing caller `approved_by`/`approved_at` returned HTTP 200.
Installed Frappe filters unsupported kwargs before the adapter, then service returns its valid
already-Approved retry. The complete record stayed unchanged, but contract line 69 explicitly
requires rejection. This is not a fixture exemption or observed audit overwrite. Execution stopped;
no production fix or further test ran. Proposed correction for review: capture incoming audit
fields at the app adapter boundary, reject all four server-owned AUDIT keys before service
approval/retry, preserve all roles/source/locking/audit behavior, and rerun the contract matrix.

Evidence: `/workspace/development/feature01-test-bench/evidence/fixture-stability-20261202/`, including
`preconditions.json`, `open-order-fixture.json`, `case03-repeat-negative-final.log`, `case11-final.log`,
`case21-final.log`, `native-full*.log`, `native-remaining.log`, `pure-70-final.log`,
`compatibility-36-final.log`, `executed-commands.txt`, and `after-stop-readonly.json`.
Post-test native effects remain SLE 6 / GL 12 / DN 4 / Stock Entry 2 / MR 1 / SRE 0; original
SO lifecycle/timestamps match preflight. Permission count returned to 1. Final SO 29, Version 22,
Evaluation 8 reflect the independently open order plus intentionally reviewed test Versions.

All 215 candidate hashes match; prior source/manifests are preserved and accepted manifest is
unchanged. No production delta; 161 Python/35 JSON parse and exact private-secret scan passed.
Frozen integrity: 36 baseline and 29 specific manifest/source/artifact checks PASS, zero differences.
No frozen data or research result was changed. Branch/HEAD and main/test mappings remain verified.

No new task/reviewer marks: **26 checked / 14 unchecked**. The updated mandatory matrix is in the
review. Remaining gates include reject-audit production correction, incomplete native combinations,
restored-checkpoint fault proof, then separately authorized lifecycle rehearsal/recovery. Existing
proposed backup/restore/migrate/rollback instructions remain unexecuted. No main-site change,
migration/install/restore, pilot, target deployment/import, Git commit/push/merge or convergence ran.


## Approval request validation — 2026-12-02

Case 27 originally returned HTTP 200 because installed Frappe removed unrecognized audit
arguments before the adapter. The approval adapter now retains those request keys and returns
HTTP 417 before calling approval logic. Fresh database reads confirm rejected requests preserve
state, audit and generated rows. Case 29 verified Desk form encoding, valid fallback manager
approval, planner denial, stale timestamp rejection and the fallback acknowledgment requirement.
Ordinary manager approval, immutable native records and post-approval retry also passed.

Final execution on the verified isolated bench recorded 27 native passes, zero failures/errors
and two checkpoint skips (01/17) in 30.654s. Focused approval cases passed 2/2 in 4.596s.
Pure regressions passed 70/70 in 0.112s and compatibility passed 36/36 in 0.250s. The full
[review and coverage matrix](post-uat-review.md) records the initial fixture error, exact
checkpoint operations, the separate Save filtering mismatch and remaining acceptance work.
The [fixture matrix](fixture-preconditions.md) covers the 29 native cases. Exact commands and
logs are under `/workspace/development/feature01-test-bench/evidence/approval-contract-20261202/`.

The synchronized candidate matches 215 hashes. Prior source and manifests are retained, and the
accepted manifest is byte-identical. Frozen verification passed 36 baseline and 29 manifest
comparisons. Progress remains 26 checked and 14 unchecked. T033 remains open. Separate owner
authorization is needed for backup and restored-checkpoint fault replay before lifecycle
rehearsal and recovery can be considered.


## Final API contract review and checkpoint preflight — 2026-12-02

The guarded Save HTTP probe confirmed classification **B**. Frappe's signature filtering dropped
prohibited fields and returned HTTP 200 for a valid-token request that should have been rejected.
The one resulting Draft matched the signed server-generated preview. HTTP 403 denied the unscoped
actor. Exact replay preserved the complete record. See the [current review](post-uat-review.md)
for affected fields, proof, proposed adapter correction and outstanding coverage.

[Checkpoint preflight](checkpoint-preflight.md) identifies the exact post-T015 archive, both
fixture stages, schema and checksum evidence, live listener and capacity, the executable gated
procedure, and verified recovery criteria. The current site is still serving Manual UAT and
Cases 01/17 remain blocked. The procedure's read-only path ran. Its backup, restore, fault and
recovery path awaits one owner authorization for the isolated operation. T033 stays open with
26 tasks checked and 14 unchecked. Candidate and accepted manifests retain their prior state.

## Accelerated functional completion — 2026-12-02

Cases 17 and 01 passed on separately restored `135039` checkpoints. The original isolated UAT
state matched all 769 database table fingerprints and the site, queue and search inventories
before the loopback listener resumed. HTTP ping passed. Existing Manual UAT remains accepted.
The `133817` upgrade ran the Feature 01 patch and synchronized Workspace, Sidebar, Pages and
installed app versions. Legacy conversions, existing role settings and user assignments matched
the baseline. The newly created import-maintainer role has `desk_access=1` from native model sync.
That discrepancy holds lifecycle acceptance. A native fresh install remains unrun because all
verified archives already include the app.

Three native test executions passed across the two checkpoint cases. Existing passes remain
27 native, 70 site-free and 36 compatibility. The restored listener smoke check was the only
post-recovery runtime rerun. No app source changed. See the
[acceptance matrix and conditional pilot request](post-uat-review.md#t033-acceptance-and-remaining-decisions)
for remaining mandatory evidence and the pending Save contract exception. T033 remains open and
T036 remains gated.

## Accelerated T033 closure — 2026-12-02

The isolated current-schema upgrade corrected the import-maintainer Desk flag to 0. The
pre-Feature 01 upgrade created the role with flag 0 and verified navigation, schema metadata
and both legacy seals. User assignments and protected document grants matched the baseline.
The original UAT state was recovered across all 769 table fingerprints before resuming the
loopback listener. HTTP ping passed.

The protected driver under the closure evidence directory executed the current-copy migration,
Cases 30–34 and 36, the pre-Feature 01 migration, Case 35 from its positive checkpoint, and
verified recovery. Both migrations used `runtime/site-bench --site feature01-test.localhost
migrate --skip-search-index`. Seven focused request cases, 15 affected site-free tests and
three read-only Material Planning checks passed. The initial Case 31 fixture failure and later
pass remain recorded separately. Previous Manual UAT and workload results carry forward.

The owner accepted the Save classification-B response limitation and deferred unrun
fresh-install verification for this upgrade release. Other signed-preview and authorization
requirements remain in force. **T033 is complete under the approved release scope.
35 of 40 tasks are checked.** The [review and coverage matrix](post-uat-review.md#accelerated-t033-closure--2026-12-02)
records the evidence. The [bounded T036/T037 request](post-uat-review.md#prepared-t036t037-pilot-authorization)
requires a separate pilot authorization before execution.

## Bounded pilot passed — 2026-12-02

T036 recorded the named owner authorization, pinned inputs, full backup, boot-verified cold
copy and isolated checkpoint baseline. T037 certified five zero dates and the single
two-line January 6 synthetic order, denied January 7 preflight without sending a day
payload, and passed four native rollback positions, post-commit interruption, two exact
retries and tool resume. The native Created/Closed lifecycle left two zero-valued Bins and
no stock, ledger, reservation or downstream changes. The certified order was excluded
from operational MM, MTS and Production Plan. UAT recovery matched all 769 original table
fingerprints before restart and the HTTP smoke check passed.

Two preparation attempts recovered before any day import. Only the synthetic Item planning
defaults and the temporary planner role profile were corrected on the working copy.
The [pilot evidence and T038 request](post-uat-review.md#t036t037-bounded-pilot--2026-12-02)
record actual results, candidate and frozen parity, the preserved release exceptions, and
the separately authorized target backup/recovery, mapping, migration, asset build, runtime
and smoke scope. **37 of 40 tasks are checked.** T038 awaits explicit deployment approval.

## Main-site deployment passed — 2026-12-02

The approved existing-app upgrade is live on
[lmd.localhost Desk](http://lmd.localhost:18013/desk). The exact 215-file candidate passed
migration, asset build and cache clear and the Bench runtime passed guarded HTTP checks.
The native database/config/Files backup passed isolated restore and exact same-schema replay
across 766 tables and five sequences. Test Site UAT recovered before main cutover. The
five Approved legacy Versions, native business/stock records, effective roles and existing
assignments were verified. Evaluation lists no results and Generate Forecast reports missing
certified history before the separate official import.

The only post-start business-table fingerprint difference was the native scheduler’s
`Company.modified` refresh, with unchanged Company values. The protected HTTP
checks passed again in read-only maintenance mode before normal operation resumed.
The Save response-contract and fresh-install exceptions carry forward.
**38 of 40 tasks are checked.** T039 requires separate authorization for the exact Company,
cutoff, manifest and prerequisites. T040 remains open.
[Deployment evidence and exact T039 request](post-uat-review.md#t038-main-site-deployment--2026-12-02).

## T039 official import passed

The pinned official prefix on `lmd.localhost` certified 1,066 dates and 1,066 native Closed
Sales Orders containing 2,521 lines. All 3,198 item-date observations and 28,771 Nos matched
the authorized manifest. Fifty-four bounded batches reconciled. The exact replay reused the
last order at generation 1,066. Cutoff was 2026-12-01 and future payloads stayed offline.
Stock, ledgers, ordinary business and legacy forecasts matched. The temporary account was
disabled after credential and session revocation. The main runtime resumed and both sites
returned `pong`. **39 of 40 tasks are checked.** See the
[T039 evidence and T040 readiness](post-uat-review.md#t039-official-historical-import).

## T040 final acceptance package

The [FR/BR/AS/SC trace, command and outcome index, and explicit owner decision](acceptance.md) reconcile implementation, Manual UAT, isolated T033 coverage, T036/T037 pilot, T038 deployment and T039 import. The [Golden Demo recovery guide](recovery.md) records all 24 original checksum passes, verified private policy/configuration and the separate runtime supplement. The full post-T039 restore is unexecuted. The owner accepted T040 on 2026-12-05 UTC. **40/40 tasks are checked.** [Spec Kit convergence](acceptance.md#final-owner-decision-and-convergence) found zero actionable gaps and appended zero tasks.
