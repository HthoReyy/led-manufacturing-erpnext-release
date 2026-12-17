# Feature 003 implementation and verification — 2026-12-16

> Historical milestone from 16 December. Use the [completion report](completion-report.md) for the revised application and acceptance results.

**Partial implementation acceptance; operational profile disabled.** Thirty-one of the original 37 tasks are complete. T022–T025, T030 and T032 retain incomplete native/permission/concurrency work. Reviewer-owned checklists remain unchecked. This report does not approve deployment, operational enablement or Git publication.

The work is in `/workspace/development/lmd-bench/feature003-implementation`, branch `003-planning-integrity-execution-readiness-impl`, based on `719c1231ea8ec2c9d47fb9650f1c37d0f5e300db`. The original main checkout, main site configuration and Bench app symlink were preserved. Authorization is [implementation-authorization.md](implementation-authorization.md).

**1. Implemented behavior and files.** New Purchase and Manufacture Drafts use Stock UOM and factor one. Verification checks native precision, persisted quantities after reload, exact parent/child ownership and Claim terms. Existing canonical inspection performs no replacement or review/history writes. Cancelled, submitted, changed or ambiguous targets require review.

The service-owned `LED Operational Release` DocType selects one Company run/revision. Activation, review and creating routes use current fenced sources, actual actor/source/target permissions, stable obligations and bound reviews. Exact unchanged own Draft/Claim outputs are independently verified before private normalization; successive batches and mixed existing/new selections remain bounded by the original whole-domain decision. External changes are retained. Native Draft, Claim, review and manifest writes share one outer transaction. Submitted-source delta issuance remains blocked where allocation/lifecycle conservation is unsupported; no carry-forward or physical stock reservation was added.

The profile pins custom/native source, effective hooks, schema/index/runtime and manifest identity. It defaults off. Company, purchase, item and obligation locks precede the complete table fences; acquisition shares one budget. Only an untouched preflight transaction can be reset. The proof reader is private, read-only and single-use, and native authorization caches are refreshed after fencing. Client document fields cannot substitute for persisted source scope.

Coarse Scenario calculation is blocked in controller and API. Historic input/baseline/result bytes remain intact, with unsupported-metric labels and the eligible Production Control link. MRP shows What-if/Operational/unavailable status and the reviewed receiving warehouse.

Principal source groups:

| Purpose | Changed/new paths under `custom_apps/led_planning/led_planning/` |
|---|---|
| Quantity and reuse | `services/stock_quantity.py`, `replenishment.py`, `mts_delta.py`, MRP Run controller |
| Authority and consistency | `services/release_control.py`, `release_sources.py`, `release_normalization.py`, Operational Release DocType, `api.py`, `hooks.py` |
| Scoped validation | `adapters/mts.py`, `mts_lineage.py`, `services/mts_access.py`, `mts_claim_approval.py`, `material_procurement.py`, `feature01_access.py` |
| Desk containment | MRP Run and Production Scenario controllers/JS |
| Verification | `tests/feature003_*.py`, quantity/release/Scenario tests; `tools/rbac.py` |

The planning guide, role guide and app README describe the implemented boundaries. The package contains the exact changed-file inventory and application patch. Native core and planning/research engines were not modified.

**2. Original task status.** Complete: T001–T021, T026–T029, T031, T033–T037. Incomplete: T022–T025, T030, T032. Completion records describe the supported implementation and executed evidence, not acceptance of every matrix row. Installed convergence appended five remaining verification tasks, T038–T042. The original denominator remains 37; there are now 42 task entries in total.

**3. Acceptance matrix.** “Pass” applies to the stated supported cases. Partial/unrun critical rows prevent readiness.

| AC | Actual outcome |
|---|---|
| 01 | Pass: native 5 Box ×10 =50 cannot satisfy a 5-Nos proof; invalid conversions/UOMs rejected. |
| 02 | Pass: canonical Purchase/Manufacture, differing purchase default, real fractional Kg and native precision boundary; persisted quantities checked. |
| 03 | Partial: exact retry, no-Create readable reuse, hidden source, stale revision, edited quantity/replaced child and no replacement verified; full native ambiguity matrix remains. |
| 04 | Partial: controlled native cancellation rejects replacement; unit lifecycle/amendment negatives pass; complete native amendment variants remain. |
| 05 | Partial: full material digest, controlled-output normalization and current fences verified; independent native changes across every source category remain. |
| 06 | Partial: what-if denial, revision selection, terminal transition and unresolved-successor rejection verified; competing scopes/Companies remain. |
| 07 | Unrun: actual overlapping releases competing for ten shared units. Generic lock probes are not a substitute. |
| 08 | Partial: incremental/mixed batches, exact lost-response retries and rollback verified; full equal/different-key, MM/MTS and competing-release matrix remains. |
| 09 | Partial: 16 independent database probes, native UOM conflict and complete fences pass; actual release-versus-PR/Bin/SRE/demand/BOM races remain. |
| 10 | Pass for supported batches: four injected failure points leave no orphan native/Claim/review/manifest state, verified independently after rollback. |
| 11 | Partial: 19 native/API checks and 15 native-chain role negatives pass; full role-revocation and Company/Warehouse/Item restriction matrix remains. |
| 12 | Partial: genuine Forecast-to-stock chain and completion replan pass; partial-receipt replanning, remaining lifecycle variants and full final-source replay remain. |
| 13 | Pass: coarse controller/API blocked; nine native cases preserve exact historic bytes; UI containment regressions pass. |
| 14 | Pass for unchanged regression scope: capacity/shared-material/order/due/undated/compare tests pass; actual Production Control reads completed native orders. No new scheduling claim. |
| 15 | Partial overall: regression, preservation, migration and recovery checks pass; critical unexecuted acceptance rows still block readiness. |

**4. Commands and counts.** Run from `/workspace/development/lmd-bench/sites` with:

```sh
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=/workspace/development/lmd-bench/feature003-implementation/custom_apps/led_planning
PY=/workspace/development/lmd-bench/env/bin/python
$PY -B -m led_planning.tests.feature003_site_free
$PY -B -m led_planning.tests.feature003_site
$PY -B -m led_planning.tests.feature003_permissions_site
$PY -B -m led_planning.tests.feature003_scenario_site
$PY -B -m led_planning.tests.feature003_concurrency
```

| Evidence | Pass | Fail/error/skip | Conditions |
|---|---:|---|---|
| `full-site-free.log` | 332 | 0/0/0 | 48 modules; site/network/write audit guard, Node UI checks. EXP-01/02/03 suites excluded, not rerun. |
| `site-results.json` | 14 | 0/0/0 | Real native quantity/UOM/precision/authority cases, rolled back. |
| `permissions-site.json` | 19 | 0/0/0 | Real personas, native saved edits/cancellation, whitelist GET/POST dispatch, exact legacy reuse fixture rolled back. |
| `scenario-site-results.json` | 9 | 0/0/0 | Native controller/API/save/read preservation; 33 focused site-free checks also passed and are included in regressions. |
| `fence-probe.json` | 16 | 0/0/0 | Independent MariaDB connections/barriers, old RR counterexample, ranges, Singles, native conflict, deadlock and callbacks. |
| `full-manifest-probe.json` | 2 | 0/0/0 | Complete manifest, fresh reader, original writer and outer commit/rollback cleanup. |
| `release-site.json` | 17 observations | 0/0/0 | 15 created Draft/Claim outputs plus activation and exact committed retry checks. |
| `fault-site.json` | 6 | 0/0/0 | Four injected failures, incremental normalization, mixed/exact retry. |
| `replan-site.json`; `nonterminal-site.json` | 4; 1 | 0/0/0 | Actual Planner completion replan, separate manager terminal activation; unresolved successor unchanged. |

The bootstrap rollback unit test intentionally prints a fixture `FAIL` record; the authoritative runner summary is 332 passed and exits nonzero on test failure. Earlier failed attempts are retained in logs, including missing isolated native setup, a real deadlock, source permission denial and the initial metadata-ID migration comparison.

**5. Source fence and contention.** The old RR counterexample is real: a detached reader sees committed value 1 while the original writer still reads 0. Resetting only an untouched preflight view before fencing corrects that writer view. Empty/EOF/absent rows, update/delete and Singles cases block until conflict/timeout and succeed after release. The manifest contains 44 regular name tables plus the special Singles index.

The original 15-output issuance scanned approximately 23,767 rows: fence acquisition 0.017 seconds, lock hold 5.388 seconds and complete issuance request 5.395 seconds. A later populated-site proof scanned approximately 24,060 rows. Final ordered proof acquired 29 derived keys and completed idempotent activation in 4.665 seconds; that timing is not another new-MR issuance measurement. Induced unrelated/native writers waited approximately one second before timeout. Full-range locks also contend across Companies. The acquisition budget is not a total hold-time guarantee. Deployment performance and the full native race matrix remain unproved.

**6. Environment, migration and recovery.** Only `led-f003-test.localhost` / `led_f003_test_20261215` was written. Frappe 16.56.0, ERPNext 16.54.0 and led_planning 0.1.0 use the implementation worktree through the test process path. Redis databases 13/14/15, disabled scheduler/notifications/email and a private owner case isolate it from main. The normal operational profile remains false.

Populated re-migration preserved 60 protected tables/7,296 rows, exact User-role rows and all role-assignment semantics; it took 5.51 seconds. Native migration regenerated non-User metadata role-row IDs, recorded separately. Recovery restored a native private backup into previously absent `led_f003_recovery_20261216`, matching all 772 tables/24,488 rows. No second site or existing database was overwritten. Private dumps, credentials and configurations are excluded from the public package.

**7. Native chain and replan.** Certified unchanged `SYN-SO-20270101-v1` supplied a normally previewed/saved/approved Forecast `LED-FC-00001` for LED-DOWNLIGHT-12W. `LED-MRP-00002`, revision 1, produced 12 Purchase and three Manufacture requests. Ordinary separate native personas executed 12 RFQs/SQs/POs, 13 PRs, three completed WOs, five Job Cards and six Stock Entries. The first receipt split 201 units into 100 and 101. Fifty-eight SLE rows were checked against exact native children. Direct BOM levels produced 201 units of each SFG and 201 finished goods without exploding SFG consumption twice.

Examples: purchase MR `MAT-MR-2026-00003` / child `vm44aq8o24` → PO `PUR-ORD-2026-00001` / child `0p0if6cvdl` → PRs `MAT-PRE-2026-00001` and `00002`. WOs `MFG-WO-2026-00001`–`00003` link the three Manufacture MR children; Stock Entries `MAT-STE-2026-00001`–`00006` and Job Cards are enumerated in `native-chain.json`. `release-site.json` records every Claim/MR/child; the package identity CSV joins the native chain.

The real Planner replan `LED-MRP-00018` yielded zero new recommendations, counted completed stock once and created no native coverage. Separate manager activation reached revision 2 with 15 terminal conservation proofs. A second genuine Forecast `LED-FC-00019` / run `LED-MRP-00020`, revision 3, supplied rollback/incremental tests; its 15 requests remain Draft for inspection. A successor attempt left revision 3 and its manifest unchanged.

**8. Permissions and rollback.** Existing 120 matrix rows and three pre-existing Forecast Evaluation grants were preserved; three new LED-role control read grants were added, separately verified. Standard System Manager and Manufacturing Manager also have the new DocType’s declared read-only access. Planner self-approval and reviewer creation without native Create are denied. An exact canonical legacy Draft is readable by the reviewer lacking Create without new writes. Source scope is reloaded from the database before retry authorization. A second native handoff from the Admin-created revision-3 run was correctly blocked because that run contains historical ledger references the Planner cannot read. No role or source permission was widened to bypass it.

**9. Preservation.** All 333 original baseline files, 36 research files and 49 historical specs/BPMN files match the recorded baseline. Native core checkouts are clean. All six certified-copy tables match original source hashes/counts and isolated exact server values, including 1,066 closed Sales Orders and 2,521 items; the certified prefix is unchanged. Main configuration hash and app mapping are unchanged. See `preservation.json` and `certified-preservation-final.json` for precise scopes and limitations.

**10. Remaining work.** The six incomplete original tasks cover actual competing-release/source-write races, full native permission revocation/scope cases, deterministic coordinator fault/retry coverage and remaining native lifecycle/replanning variants. The complete native creating chain predates late lock-budget/cache/persisted-scope/storage hardening; full final-source replay remains required. Source consistency is not certified for production by mechanism probes alone. Submitted-source delta remains unavailable where it cannot meet terminal-only conservation. Reviewer acceptance and production enablement are not granted.

**11. Reproduction and review.** Preserve the current revision-3 environment. The safe regression/rollback commands above are repeatable. `feature003_environment_site` exposes explicit guarded `migrate` and `recover --database UNIQUE_NAME` actions; recovery refuses an existing database. Original provisioning, certified-copy, normal Forecast and native driver scripts are packaged with their exact conditions. The original creating driver deliberately refuses to replay revision 1 against current revision 3. A complete creating replay needs a separately preserved clean isolated baseline; it must not reset this reviewer environment or main. [quickstart.md](quickstart.md) lists the ordered replay and current inspection instructions.

**12. Next action.** Complete the remaining native concurrency/permission/lifecycle cases under the existing isolated authorization, rerun the full chain against the final source attestation, then repeat convergence. Keep creating paths disabled until that evidence and a separate owner deployment/enablement decision exist.

Convergence outcome: `tasks_appended`. Checked 14 functional requirements, 12 business rules, five success criteria, 15 acceptance cases, 37 original tasks, seven plan invariants and five constitution principles. Five actionable findings remain: two critical and three high; one missing and four partial. T038–T042 are appended without rewriting existing tasks. No unrequested implementation or constitutional breach is claimed as accepted. No commit, push, merge, main migration or profile enablement was performed.
