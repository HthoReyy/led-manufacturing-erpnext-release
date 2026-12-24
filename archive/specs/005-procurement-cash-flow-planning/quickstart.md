# Verification guide and isolated site design

Companion to [plan.md](plan.md). See [verification.md](verification.md) for the authorized execution, counts and remaining checks.

## 1. Site-free checks

From the repository root, with the Bench Python:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/custom_apps/led_planning" \
  ../env/bin/python -B -m led_planning.tests.feature003_site_free
node custom_apps/led_planning/led_planning/tests/test_procurement_planning_ui.js
python3 specs/005-procurement-cash-flow-planning/checklists/verify_scenarios.py
```

The first command already collects every `test_*.py`, including the new files, and excludes the three frozen experiments. Record pass, fail and skip counts.

## 2. Isolated site design

| Item | Design |
|---|---|
| Identity | One new site name and database, used by no earlier feature. Existing test sites are not reused or changed |
| Separation | Own database user, own Redis prefix, scheduler off, email off, own web port |
| Admission | The suite writes only if the site name, database and a private authorization record all match. Same principle as `APP/tests/feature003_isolation.py`, which stays unchanged |
| Code | The Feature 005 worktree at a recorded commit |
| Release | Off by default. Enabled only on this site, for phase B, through the genuine Feature 003 profile |
| Data | Created through native documents; every document labelled as simulated |
| Users | One per role: planner, purchasing officer, production manager, second manager, accountant, accounts manager, auditor, and one restricted to another Company |
| End | Export evidence, switch release off, stop only the processes started for the test. Deleting the site needs authorization |

### Simulated data

| Data | Purpose |
|---|---|
| Downlight 12W with BOM and the Feature 004 forecast | Chip and housing requirements |
| Stock 300 and open PO of 500 | S1 base requirement |
| Suppliers A, B, C with quotations and order rules | S1, S1b, S2, S3 |
| 30-day terms, 10% tax, carton invoice | S7, S8, S11 |
| Two-part terms, four invoices | S9 |

Dates in the scenarios are fixed (December 2026 to March 2027). The suite shifts them relative to the run date and compares quantities, intervals and amounts. It never changes the system clock.

## 3. Phases

Run from the existing isolated runtime's `sites` directory. Use an absolute report path outside the site. The admission check verifies the site configuration, source mapping and exact database before the driver connects.

```bash
cd /workspace/development/lmd-bench/verification/f005-runtime-20261219/sites
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=/workspace/development/lmd-bench/feature005-specification/custom_apps/led_planning
/workspace/development/lmd-bench/env/bin/python -B -m led_planning.tests.feature005_site_suite a --report /tmp/f005-a.json
```

The same command accepts `b`, `c`, `c-full-advance`, `attachments`, `closure`, `protected`, `settle` and `demo`. `closure` runs the native cases for AC-16, AC-19, AC-21 and AC-52 with release disabled (about 50 minutes). `protected` tests the protected approval with release disabled: competing forecasts, source changes before and during an approval, waiting native writers, open transactions, killed and repeated approvals, and measured times (about 25 minutes). `b-lifecycle` continues a passed `b` with replacement, cancellation and an independent order; pass `--previous-report`. `settle` completes outstanding Feature 003 obligations with native orders and receipts; run it before and after `b`. Phases change the same site: run one at a time, and do not let a phase cross the site's midnight (17:00 UTC). The `seed` action provisions synthetic site fixtures and prints its result to standard output. Inspect existing fixtures before using it on a recovered site. Assess each phase using its JSON checks and exit status. Use separate files for each attempt.


| Phase | Release | Cases | Proves |
|---|---|---|---|
| A (T029) | Off | AC-01 to AC-23, AC-34, AC-35, AC-38 to AC-41, AC-45, AC-46 | Requirement to approval, rights, concurrency, no native change |
| B1 (T030) | On | V4, V10 | Genuine profile can be qualified, activated and used after Feature 005 is installed |
| B2 (T031) | On | AC-24 to AC-26, AC-42, AC-44, V1 to V3 | Consolidated and split orders keep exact lineage |
| C (T032) | Off again | AC-27 to AC-33, AC-43, V5 to V8 | Money is counted once through advance, invoice, payment and cancellation |

**Stop rule for B1.** If the genuine profile cannot be qualified, stop phase B and report. Do not use the earlier test-only profile as proof, and do not change Feature 003.

**Effect check.** Before and after each Feature 005 action, compare counts and modification times of native documents, Claims, release records, Stock Ledger and General Ledger. Difference must be zero (AC-36).

## 4. Workload (T033)

| Size | Open POs / rows | Open invoices | Payment references |
|---|---|---|---|
| Small | 50 / 200 | 100 | 100 |
| Medium | 300 / 1,500 | 600 | 1,000 |
| Limit | 1,000 / 5,000 | 2,000 | 5,000 |

Record for each view: time (three runs), peak memory and number of queries. Query count must be equal at small and medium size. Nothing else runs during measurement. Results are reported, not judged against a promised time. From the same isolated runtime, run `integration/payment-workload.py --report /tmp/f005-workload.json` with the Bench Python. It exercises the payment endpoint against synthetic rows in temporary MariaDB tables and checks that persistent source counts remain unchanged.

`integration/linked-workload.py --proposal <name> --report FILE` does the same for many suppliers and linked proposals: it copies one genuine chain (proposal, claims, requests, orders, receipts, invoice, payment) up to 350 times and compares every total with the single chain. A linked proposal reads its native documents one by one, so its query count grows with the number of linked requests.

With `serve-isolated.py` running, `integration/access-replay.py --report FILE` tries the standard Frappe routes (read, list, filter, report, export, print, share, import, write, delete) as each role.

Also record for the demonstration run: time of hand-over, submission and approval, and how often quantities change when only the planning day moves (V10).

## 5. Record of evidence

For each check: command, commit, site, conditions, pass/fail/skip, and what was not run. A site-free pass is never reported as a native integration result.
