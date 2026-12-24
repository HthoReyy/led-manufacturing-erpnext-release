# Feature 003 controlled deployment runbook

Owner acceptance dated 17 December 2026 is recorded in acceptance-record.md. The acceptance authorizes local checkpoints and disposable staging qualification. Main deployment and normal operational enablement require a subsequent explicit owner decision.

## Checkpoint and prerequisites

Governance is d0028ae218a239cd165fc0bab8bc32ce6c19561b. The accepted implementation is d806191efd40bca05e69399b951db9f87f6a9853. Whitespace-only cleanup is 45d2763. The final handoff commit contains this runbook and staging drivers. Its SHA is recorded in the external handoff report to avoid a self-referential commit.

Application identity must remain 240113ae0ae2dc9ceab205fd301d4ebedf9b90940be75faeb23070a48fc29213. Native revisions and manifest are in the completion report. Target staging results give the applicable migrated schema identity. A different schema or hook profile needs its own qualification.

1. Obtain deployment authorization for the exact target, release commit and maintenance window. Record the independently approved operational enablement decision. Identify responsible Manager, Planner, operator and recovery owner. Keep led_release_enabled false throughout preparation.
2. Freeze target writes during the actual deployment window. Take database and private/public file backups and retain site configuration, encryption and signing keys, app mapping and asset manifests securely. Verify hashes and restore into an absent isolated database. Preserve existing site-bound Forecast seals. Restoring under a different site name requires normal generation and approval of new Forecasts for creating tests. Do not reseal copied history.
3. Record installed app versions, native commits, hooks, database engine, isolation, source row counts, original business-record hashes and exact user grants. Verify capacity beneath 20,000 rows per table and 100,000 total. Broad full-range fencing affects unrelated native writers. Use the measured staging results and qualify representative target workload before approval.
4. Deploy the reviewed commit into the target application path under change control. Verify Python import mapping, Frappe hook resolution and Desk source loading. Rebuild assets with the target Bench build command as appropriate. Verify the resulting assets in a browser. Change target web and worker mappings together, then restart only the authorized target processes. The task's loopback staging server does not authorize a change to the shared main Bench mapping.
5. Migrate the authorized target with operational creation disabled. Record the command and migration log. Verify protected native, certified and historical records, old Forecast/MRP/Scenario values, user roles and existing permissions. New control read metadata must not grant native transaction rights. Migration must not create active authority or fabricate approval. Check status and refusal of creating APIs through actual personas.
6. Calculate and verify exact source, runtime/hooks, schema and manifest digests on the deployed target. Bind the profile to its site name, bounded-source-fence-v1 and retained proof reference. Run the qualified acceptance and concurrency tests only in the authorized isolated staging harness. Normal web and worker processes must never enter the private candidate context.
7. After explicit enablement approval, configure the exact reviewed profile. Verify original Warehouse, Item, Company and source scopes. A Manager selects an eligible current-day Approved-Forecast run and activates the Company revision, then reviews the exact recommendations. The Planner issues only the reviewed selections. Public callers cannot supply a proof or bypass authority. Do not activate copied what-if records or unresolved legacy obligations.
8. Monitor aggregate lock acquisition, lock hold through outer completion, request time, native writer wait and conflict counts separately. Also monitor row admission, stale decisions, scope denials, duplicate coverage, orphan documents and revision succession. There is no approved production latency SLA. Disable creation on source/configuration/schema drift, unsupported customization, limit breach or unexplained quantity/lineage effects.

## Recovery and rollback boundaries

Disable creation first and preserve incident evidence. Finish or roll back active outer transactions before changing mappings. For unposted failed transactions, verify independent committed counts and lock cleanup. A fresh retry must repeat permissions and freshness checks.

Already committed native MRs, Claims, POs, receipts and manufacturing postings remain business obligations. Do not delete them, rewrite Claims or restore an older database over them as an application rollback shortcut. Inventory and accounting cancellation or amendment requires native lifecycle procedures and authorized business review. Unresolved obligations block a successor revision.

A database restore requires a separate recovery decision, a reconciled write cutoff and protection of every committed obligation after the backup. Test restoration in a new database first. Retain source, keys, file backup, site identity and schema compatibility with the selected backup. Verify certified history, RBAC and native balances before any resumed creation. Returning to old application code must not expose a creating path that bypasses Feature 003 protections.

## Current handoff

Use the staging report for actual checks, failed attempts, unrun cases, contention and the go/no-go recommendation. Staging technical evidence and owner acceptance do not establish production readiness.
