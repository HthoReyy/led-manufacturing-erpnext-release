# Feature 003 verification and demonstration

Use the [completion report](completion-report.md) for the latest acceptance status. The [previous report](implementation-report.md) covers the first implementation window. All retained sites have operational creation disabled. Leave the main site and the original revision-3 reviewer site untouched.

## Read-only demonstration

1. Use the approved isolated review environment and existing role credentials. Select the implementation checkout through the process environment. Leave the shared Bench app mapping alone. The ZIP supplies equivalent evidence for offline review.
2. In the extra17 evidence, open **LED Forecast Version** LED-FC-00001. Confirm Approved, LED-DOWNLIGHT-12W, dataset SYN-SO-20270101-v1 and the Planner-owned **LED MRP Run** LED-MRP-00002. Inspect its warehouses, 28-day horizon, source snapshot, recommendations, revision and Manager approvals. The dated replay used 17 December 2026 in the site's timezone.
3. Follow one row in native-identities.csv from Claim through MR child, RFQ, Supplier Quotation, PO child and both receipt children. Compare partial.json with the received 100 and outstanding 101. Review the saved MM what-if and the refusal to replace revision 1. A return was staged and rolled back. Its transient name can recur on a later committed receipt.
4. Follow the three Manufacture rows through Work Orders, Job Cards, transfers and Manufacture Stock Entries. In Production Control compare 603 completed across three levels with 201 saleable units. Review the exact movements in native.json, net balances and terminal conservation in final.json. Run LED-MRP-00019 at revision 2 has no new recommendations. Avoid repeating any posting.
5. In one17 and two17 compare plans.json, events.jsonl and the independent audit. Inspect shared PCB stock and the recorded competing sessions. In race17 use inventory.json with each individual race result. In fault17 use summary.json to find the exact rollback, access and amendment cases.
6. The unchanged original reviewer environment retained LED-MRP-00020, revision 3, with 15 Drafts. IDs are local to each database. Its administrator-generated historical evidence is restricted. Never grant raw ledger access for the demonstration. A disabled site must refuse activation or creating release. Exact readable Draft reuse is separately authorized.
7. For Scenario containment inspect preserved historical records and warnings. A new coarse calculation must fail before save. Check eligible dated Work Order comparisons in Production Control, including undated and blocked counts.

## Reproducible commands

Use the same private Bench dependencies, MariaDB version and native source revisions identified in preservation.json. Run from the Bench sites directory. Set the paths once per shell. The evidence bundle maps evidence/ to D and earlier/ to the historical verification directory. Private backup, private case files and credentials are intentionally excluded.

```sh
B=/workspace/development/lmd-bench
D="$B/verification/f003-finish"
P="$B/env/bin/python"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$B/feature003-implementation/custom_apps/led_planning"
cd "$B/sites"
"$P" -B -m led_planning.tests.feature003_site_free
```

The site-free runner uses a write/network/site guard, runs the Node checks and excludes the three frozen EXP suites. A deliberate bootstrap rollback fixture prints a FAIL message. Check the process exit status and SITE_FREE_RESULT.

### Fresh isolated execution only

These are the executed command families and their clean-start order. Existing site and database names are occupied. Never restore on top of them. Use a separately authorized, empty isolated environment with unused allowlisted identities and Redis slots. Supply the verified pre-chain backup and original private configuration through the approved local environment. A new calendar date requires a separately verified equivalent Approved Forecast window, dated stock and expected totals. Preserve exact current-date checks and the existing historical dataset.

Provisioning verifies the main config hash, app mapping, database and site absence, namespace separation, SQL scope and backup hash before restore. It compares 772 base tables, admits only the isolated app and private owner case, disables scheduler and email, verifies grants, copies the certified rows using a read-only source and uses normal Forecast services. Do not run archived reviewer-site drivers. Each creating test uses a private server-side candidate context and native controllers. There is no public profile switch.

```sh
sh "$D/setup.sh" replay restore
sh "$D/setup17.sh" fault17 restore
for label in extra17 race17 one17 two17
do
  sh "$D/setup_final.sh" "$label" restore
done
"$P" -B "$D/check_final.py"
flock /tmp/f003-coordinator.lock "$P" -B "$D/full_manifest_probe.py"
"$P" -B "$D/mechanism.py"
flock /tmp/f003-coordinator.lock "$P" -B "$D/limits.py"

sh "$D/full.sh" fault17 setup review
sh "$D/full.sh" fault17 confirm review duplicate permissions stale deadlock timeout faults retry ownership lifecycle
"$P" -B "$D/fault17/permissions.py"
"$P" -B "$D/fault17/summary.py" 240113ae0ae2dc9ceab205fd301d4ebedf9b90940be75faeb23070a48fc29213
sh "$D/full.sh" race17 prepare plan review races
"$P" -B -m led_planning.tests.feature003_writers_inventory
for label in one17 two17
do
  sh "$D/full.sh" "$label"
  "$P" -B -m led_planning.tests.feature003_compete_audit "$D/$label" > "$D/$label/audit.json"
done
sh "$D/full.sh" extra17 plan release chain finish
"$P" -B "$D/extra17/hidden.py"
```

The original run used parallel shells with a host mutex around unrelated test suites that share MariaDB advisory names. The competing transactions inside each case run together. The fault harness re-attested a previously approved revision. On the original execution the ownership and lifecycle steps resumed after correcting fixture construction. A fresh run needs the initial setup and review only once. The replay driver stops on a pin mismatch. Its four stages verify the same app, runtime, schema and manifest. Exact code and log files are in the evidence package.

### Recovery and preservation

Only use the following migration and native backup rehearsal on the completed extra17 disposable clone, in an exclusive test window. The recovery database must be absent. The backup contains sensitive data and stays private.

```sh
"$P" -B "$D/extra17/upgrade.py" migrate
"$P" -B "$D/extra17/after.py"
"$P" -B "$D/extra17/upgrade.py" recover --database led_f003_recovery_extra17_20261217
for label in extra17 race17 one17 two17 fault17
do
  "$P" -B "$D/preserve_history.py" "$label"
done
"$P" -B "$D/preserve.py"
"$P" -B -m led_planning.tests.feature003_site_free
cd "$B/feature003-implementation"
git diff --check
SPECIFY_FEATURE_NO_PERSIST=1 .specify/scripts/bash/check-prerequisites.sh --json --require-spec --require-tasks --include-tasks
```

Preservation compares against the original private baseline records on this host. Do not replace those records with newly generated hashes. Reproduction on a different host requires its own independently recorded baseline. The profile remains disabled pending separate human review and deployment authorization.
