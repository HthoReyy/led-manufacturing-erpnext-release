# Feature 01 checkpoint preflight

## Executed maintenance window — 2026-12-02

The owner approved checkpoint and lifecycle execution on the existing isolated site.
Case 17 and Case 01 used separate `135039` restores. The follow-up used `133817` for
the pre-Feature 01 upgrade. The initial native backup wrapper invoked retention and removed
eight old archive files. Protected copies restored all eight with matching checksums, permissions
and mtimes. The subsequent driver calls Frappe's native backup generator directly to avoid
retention, and checks every current table, site file and original queue/search payload before
each destructive stage.

The first protected run used Redis DBs 6–8 for Case 17 and 9–11 for Case 01. The scoped follow-up
used empty DBs 3–5 for Case 01 and 12–14 for upgrade. It retained all earlier lanes and evidence.
The current receipt template and execution script describe the narrowed Case 01 plus upgrade
follow-up. Case 17's passing result is in the first protected execution directory. Remaining
metadata checks ran read-only from a copy of the retained migrated database. Recovery equivalence
was verified before restarting Manual UAT. All five archives contain `led_planning`, so the
fresh-install path stayed unrun. See the [release review](post-uat-review.md#accelerated-functional-completion--2026-12-02)
for exact evidence, the role metadata finding and acceptance status.

## Original preparation and execution design

In the original preflight, the rehearsal was prepared for owner review. The Manual UAT listener had to be stopped
for the approved window before execution. The read-only preflight verified the archive, native
source, candidate, database identity and available capacity. The backup, database swap,
historical restore, stage execution and recovery paths are prepared and unexecuted.

## Verified environment

Repository branch `001-demand-forecast-evaluation`, HEAD
`d1cd2dc953451f12b64783ba7fe051dd1c3671c6`. The reviewed Test Bench app mapping resolves to
`/workspace/development/feature01-test-bench/sources/reviewed`. The existing main mapping
resolves to the pinned baseline. The verified site is `feature01-test.localhost` with
`('led_feature01_test', 'led_feature01_test@localhost', 1)`, schema-only application grants,
a dedicated MariaDB 10.11.19 data directory under `/tmp`, private MariaDB and Redis Unix sockets,
paused scheduler and muted mail. The ledger and permission inventory used a read-only
transaction. The no-network launcher admits only Unix sockets.

The current source matches all 215 candidate entries and the approved native checkouts
Frappe `49789a1711d4dde2be9c6888efe35651465f4b64` and ERPNext
`495380b59c8701629f25089bd3807e6ddf7f26c6`. Live versions are 16.56.0, 16.54.0 and led_planning
0.1.0. The checkpoint dump metadata reports Frappe 16.56.0. The selected archive contains the
Feature 01 Patch Log row, four protected DocTypes and both SO markers. Archive configuration
matches the current site configuration byte-for-byte. Current approval adapter and regression
changes require no schema changes. Source inspection found no incompatibility for the selected
archive. Seal verification against the archived two legacy versions, effective permission checks
and actual source/schema compatibility remain mandatory after each restore.

The `133817` archive predates the Feature 01 patch. It lacks the registry, evidence and Evaluation
tables and is incompatible with these cases. The operating `175218` and `180002` archives have
1,066 certified days, 27 SOs and populated search. Those archives already include the Case 01
date. The `172031` archive also contains 1,066 certified days. Their state cannot substitute for
a first-insert or zero-only checkpoint. Historical checksums matched the recorded `172031` and
`180002` hashes. The `135039` hashes below are this review's capture of the historically
restore-verified archive, for which no separate older checksum record was found.

## Archive inventory and exact stages

All files are under
`/workspace/development/feature01-test-bench/sites/feature01-test.localhost/private/backups/`.
The local timestamp encoded in each prefix is the archive identity. Exact byte sizes, filesystem
timestamps, SHA-256 values, gzip/DDL checks and tar member inventory for all five sets are in the
[checkpoint inventory](/workspace/development/feature01-test-bench/evidence/api-checkpoint-preflight-20261202/checkpoints.json).
The selected set is `20261201_135039-feature01-test_localhost` dated 2026-12-01 at 13:50:39.

| Exact selected file | SHA-256 |
|---|---|
| `20261201_135039-feature01-test_localhost-database.sql.gz` | `89d7a640358604a3707200315a16048441bc7d0f2ebfc988728cc70463d97f5f` |
| `20261201_135039-feature01-test_localhost-files.tar` | `e3784745b6dfbc83bca665f05c89acd7211171774b29c7ebafc44b7a6751d429` |
| `20261201_135039-feature01-test_localhost-private-files.tar` | `3b16ed0aceb896b667b43f561b3d06dd68210ae52219a39e31492939ddf0e9a6` |
| `20261201_135039-feature01-test_localhost-site_config_backup.json` | `6ae6ecc65deac2f621db3c815e11bd3b60aa5408ed1026d6ca792d347c642ba5` |

The selected public/private tars contain the respective empty `files` directories. They do
not carry site config, test policy, API tokens, synthetic manifest or legacy cutover manifest.
The archive config backup includes secrets and is currently mode 0644 inside private directories.
Keep copies in a mode 0700 directory with 0600 files and never log their contents. Preserve the
entire current public/private trees and exact configuration. Reuse the matching cutover evidence.
Regenerate credentials and authorization artifacts on each restored checkpoint using the authorized
T033 setup. Current-stage tokens do not authenticate against the pre-T033 checkpoint.

| Stage | Required state | Objective and retained evidence |
|---|---|---|
| Case 17 | Restore the post-T015 archive. Expect zero SO, SO Item, Dataset, Evidence, Evaluation and search entries, with two sealed legacy Versions. Run `t033-setup.py setup` and `fiscal-years`, yielding an authorized registry with unset coverage. Date `2024-01-01` is zero-only and uncertified. | Verify no native SO, item, stock or ledger insertion. Inject faults before evidence insert, after the real evidence insert and after coverage update, then prove unchanged evidence/prefix/generation after fresh connection, exactly one evidence commit and idempotent exact retry. |
| Case 01 | Restore the same base again to discard Case 17 state. Set up fresh staged policy, actors and fiscal years. Seed exactly through `2024-02-24` with `t033-setup.py seed 2024-02-24`, producing 55 zero-only certified days. Next date `2024-02-25` has an approved synthetic positive payload and is uncertified. Index one separate unsubmitted ordinary SO as sales writer to establish a nonempty search baseline. | Negative authorization/proof checks and real insert/submit/close/evidence/registry fault matrix. Verify each failed request on fresh connections. Confirm one clean committed Closed SO, one certificate, one prefix advance, one committed index record and one after-commit callback per local sink. Run exact retry and prove stable IDs/no duplicate stock or operational effects. |

The existing Case 01 faults before submit, before close, before evidence insertion and after
coverage update. Supplemental checks observe native children, Bin, SRE, SLE, GL, downstream
records, registry/evidence, queued jobs, populated native search, and local after-commit
notification/webhook sentinels. They exercise local callbacks. Live external notification and
lost after-commit delivery or interrupted CLI resume remain separate scenarios. The stage
helper writes new diagnostic files, protecting prior evidence and sentinels.

## Current state and maintenance prerequisites

After the authorized Save probe the site had 30 Forecast Versions, 8 Evaluations, 29 SOs and
29 SO Items. The 1,066 evidence rows and registry generation 1,066 cover through 2026-12-01.
There are 3 Bins, 0 SREs, 6 SLEs, 12 GL entries, 4 Delivery Notes, 2 Stock Entries, one Material
Request, no Sales Invoices or Work Orders, and one native search row. The inventory fingerprints
all 769 table definitions and row multisets, site file contents and modes, Redis queue payloads
and search queue contents. The UAT listener was PID 22390 listening on local port 18733.
No other MariaDB sessions appeared in the schema-account inventory or private socket admin
processlist. No test worker or scheduler process and no RQ worker registry entry were observed.
Redis clients attached to the running UAT context remain a reason to close the listener and
quiesce the site. Redis databases 6–11 were empty. Free space was about 383 GiB on the workspace
and 829 GiB in `/tmp`, with a 322 MiB live data directory and 6.8 MiB site tree. Reserve at least
1 GiB of workspace headroom and three data-directory copies plus 1 GiB in `/tmp`.

Before execution, confirm the named maintenance window and operator. Have the listener owner
close the test browser sessions and stop the identified listener. Recheck PID/path and socket
rather than relying on PID 22390 from this report. Keep worker/scheduler processes and any
browser entry point off until recovery passes. The orchestrator refuses active port 18733
entries, relevant test processes, database sessions, registered RQ workers, redirected sockets,
wrong data directory, unexpected schema or source, a busy lock, or occupied Redis lanes.
Filesystem backup paths must be private, stable, and accessible to the isolated site operator.

## Executable procedure for the authorized window

The executable scripts and receipt template are under
`/workspace/development/feature01-test-bench/evidence/api-checkpoint-preflight-20261202/`.
The [read-only preflight output](/workspace/development/feature01-test-bench/evidence/api-checkpoint-preflight-20261202/rehearsal-preflight.json)
pins the three procedure hashes. Give the operator the approved receipt as an absolute mode 0600
JSON path. Populate the owner decision, operator and window using the template, then set
`maintenance_confirmed` only after checking the maintenance conditions. A local receipt binds
the agreed scope and hashes and does not substitute for actual owner approval.

```sh
b=/workspace/development/feature01-test-bench
e="$b/evidence/api-checkpoint-preflight-20261202"
cd "$b/sites"
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$b/apps/led_planning:$b/apps/frappe:$b/apps/erpnext"
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$e/rehearse-checkpoints.py" --preflight
# Run only after the separate owner decision and shutdown of the Test Site listener.
"$b/env/bin/python" "$b/runtime/no-network.py" "$b/env/bin/python" "$e/rehearse-checkpoints.py" --execute --owner-receipt "$approved_receipt"
```

The execution path makes the following operations explicit:

1. Acquire the rehearsal lock and capture the full quiescent baseline and approved file hashes.
   Copy and rehash the historical archive in a private execution directory. Run the existing
   `runtime/site-bench --site feature01-test.localhost backup --with-files --ignore-backup-conf`
   with four explicit `--backup-path-*` outputs in that directory. Verify gzip completion,
   full Feature 01 dump, expected tar paths and hashes. Re-fingerprint the original state.
2. Shut down only this private MariaDB using `mariadb-admin` on its exact Unix socket. Rename the
   original data directory to the recovery path recorded in `recovery-paths.json` and make an
   offline copy at the original location. Verify files byte-for-byte and boot the copy through
   `runtime/start-services.py`. Require identical schema, table content, counts, file bytes and
   original Redis queue/search payloads before the first historical restore. This rehearses
   physical recovery on the same socket without a second Bench. The logical export is the
   additional recovery copy.
3. Preserve the exact original public/private trees via same-filesystem renames. Stage Case 17
   with Redis DBs 6/7/8 and Case 01 with 9/10/11 on the private socket. Site-level override is
   temporary. No Redis worker, scheduler, external service or global Redis flush is involved.
4. At each stage call the guarded existing-site wrapper
   `runtime/site-bench --site feature01-test.localhost restore <staged database.sql.gz> --with-public-files <staged files.tar> --with-private-files <staged private-files.tar> --db-root-username frappe --db-root-password socket-auth`.
   The last value is the existing socket-auth placeholder. The installed restore command
   internally rebuilds the named schema from the dump, so this requires explicit owner approval
   even though it runs only on the working copy. Use the exact fixture setup commands above,
   verify the identity, patch record, protected schema, hooks, sealed legacy record and actor
   rights again, then execute the named fault case. Fail on any skip, effect leaking out of
   rollback, unauthorized access, wrong target day, stage mismatch or duplicate commit.
5. Recover in `finally` on success, failed command or handled interruption. Stop the private
   staged MariaDB cleanly, retain the changed working directory as diagnostic evidence, rename
   the original cold data directory back, restore original public/private trees and root
   configuration, restart the private socket and re-fingerprint. Require equality for schema
   and per-table content, actual UAT and ordinary documents and audit rows, registry/prefix,
   original files/config and queue/search payloads. Runtime diagnostics and transient scheduling
   locks are operational metadata and are retained or recreated by the service as appropriate.
   The old pool's regular Redis cache is not compared byte-for-byte because TTLs can expire.
6. Resume the original UAT listener only after the run directory contains `recovery-verified`
   and the operator has reviewed recovery output. If the orchestrator is killed or the host
   stops before that marker, keep UAT idle. Use `recovery-paths.json` in the printed run
   directory: verify the named private socket and datadir, use the same socket-qualified
   `mariadb-admin --no-defaults --socket "$b/runtime/run/mariadb.sock" --user frappe shutdown`,
   move the staged data directory aside, and rename the untouched cold directory back to the
   recorded original path. Recover `current-public`, `current-private`, `current-site-config.source.json`
   and `current-root-files` from the same run directory. Restart with the guarded
   `runtime/start-services.py` command, run `site_inventory.py --quiescent`, and compare it to
   `current-baseline.json` using the same fields as `equal_state`. If the cold recovery copy is
   unavailable, escalate to the approved operator with the fresh checksum-verified logical
   archive. Keep the listener closed until recovery verification passes.

The read-only mode and archive checks executed. The prepared write/recovery branch remains
unrehearsed. No fresh backup or restore occurred in this package. Case 01/17 are blocked until
the single scoped authorization described above. A later lifecycle migration/installation
rehearsal remains a separate approval gate.
