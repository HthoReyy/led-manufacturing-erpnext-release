# Isolated site acceptance

The live suite completed nine checks with zero failed or skipped. It used `led-f004-test.localhost` and `led_f004_test_20261217` on the attested disposable runtime, from the Feature 004 worktree. The approved manager is a separate test user with existing Manufacturing Manager and LED Auditor roles. The Auditor role provides source read access. [Isolation evidence](isolation.json) · [Final results](site-results.json)

Weekday Mean won the comparable historical evaluation for `LED-DOWNLIGHT-12W` with 11.84% WAPE versus 14.87% for Seasonal Naive, across three retained common periods and 99 pairs. The Demand Planner chose it for 19 December 2026 through 20 January 2027. The reviewed range totals 441.375 across 33 requested days. The Draft holds 50 rows from the verified origin, including bridge days. Two concurrent requests returned the same `LED-FC-00014`, one creating and one reusing it. The manager approved that Draft and an equivalent manual record, `LED-FC-00016`.

The Auditor could read the approved Version while both the hidden and absent evaluations returned the same unavailable decision. Both stored ciphertexts were 5,560 characters. The reviewed provenance used 28,819 UTF-8 bytes in the existing MariaDB LONGTEXT column. The Auditor and Demand Planner negative checks denied unauthorized retry and self-approval respectively.

Explorer returned 33 daily rows. Material Planning calculated from 18 December and returned 396 rows. MTS Inventory Planning calculated one finished Item. Independent consumption of both approved Versions produced equivalent downstream quantities, dates and BOM requirements. The Production Planner saved both runs in Calculated state as `LED-MRP-00017` and `LED-MRP-00018`.

After the saved runs, native Material Request, Stock Entry, Stock Ledger Entry and GL Entry tables still contained zero rows. Hashes matched for the preserved six historical Forecast Versions, four Evaluations, 1,066 certified day records, 1,066 Sales Orders and 2,521 Sales Order Items. Release was disabled. Main and reviewer configuration hashes and the original app mapping matched the preflight attestation.

## Reproduce the live service journey

From the Feature 004 worktree, with the attested disposable runtime still provisioned and the documented roles available, run the isolated acceptance driver. It selects a future range from that site's current date.

```sh
export PYTHONPATH="$PWD/custom_apps/led_planning" PYTHONDONTWRITEBYTECODE=1
/workspace/development/lmd-bench/env/bin/python -m led_planning.tests.feature004_site_suite \
  --site led-f004-test.localhost --require-operational-disabled --report /tmp/f004-site-replay.json
```

The observed final run used `--resume-report /tmp/f004-site-manager-scoped.json --report /tmp/f004-site-final-tail.json` with the same site flags. Resume verified the fixture target, business date, approval and exact row equality before finishing the three remaining checks. The first six passing checks came from the run with `--report /tmp/f004-site-manager-scoped.json`, archived as [approved fixture evidence](site-approved-fixtures.json). The [initial attempts](site-attempts.json) record the expected denial text correction, source read assignment to the independent manager and default datetime encoding in the harness.
