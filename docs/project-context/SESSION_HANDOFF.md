# Session handoff

Short restart record for any coding agent. Update it after each milestone. It holds no credentials.
It records state; it grants no permission.

**Last update**: 2026-12-20 UTC (site date 2026-12-21), by Claude Code.

## Where

| | |
|---|---|
| Worktree | `/workspace/development/lmd-bench/feature009-implementation` |
| Branch | `integration/001-009`, from the accepted `a7052da` of `009-production-cost-explanation` |
| Stage | Features 001 to 009 run together on one isolated site. **Waiting for the owner**: acceptance of the journey and the gates below |
| Git | Pushed. [Pull request 1](https://github.com/HthoReyy/led-manufacturing-erpnext-release/pull/1) into `main` is open and not merged. `main` is unchanged. Never reset, clean, stash or amend an accepted commit |
| Isolated site | `led-int009-demo.localhost`, runtime `../verification/int009-runtime-20261221`, redis 16510, web 18510; both are stopped, `provision.py start` starts the Redis |
| Feature 003 release | Off on every site, and must stay off |

`led-f009-demo.localhost` (accepted Feature 009 demo) and `led-f006-demo.localhost` are evidence of earlier stages and were not changed.

## Read first

`specs/integration-001-009/`: `evidence.md`, `report-vi.md`, `demo-script.md`. Then `specs/009-production-cost-explanation/acceptance-record.md` and the
[runbook](DEVELOPMENT_RUNBOOK.md).

## Approvals and open gates

- Authorized 2026-12-20: integration, tests on an isolated site, new local commits, push of the integration branch, a pull request into `main`. Merge only when every
  required gate is met.
- **Not authorized**: merge while a gate is open, deployment to `lmd.localhost` or another site in use, operational release, an amend of an accepted commit.
- **Open for the owner**: acceptance of the journeys 001 to 008 and 001 to 009; reviewer items of 003 (32), 005 (32), 006 to 008 (13) and 009 (10);
  BPMN `INTEGRATED/02`, `03`, `04` and the draft in `specs/integration-001-009/bpmn-draft/`. Never mark or approve any of them.
- The main worktree holds uncommitted governance files of the owner. Do not touch them; a later local update of `main` must deal with them first.

## Next action

1. The owner decides on the acceptance of the journey and the open gates, then on the merge.
2. After that: the review of base forecasting and OLS/WLS/PPC-WLS. Do not start it before.

## Rules for the integrated site

- One phase, browser run or restore at a time. Do not cross 17:00 UTC during one scenario. Plans for a release must be made on the same day.
- Snapshots: `created`, `masters` (migrated), `opening` (2026-12-21), `journey-api`, `demo` (final state: journey, baselines, batch D), `f006-open` (regression).
  `provision.py restore NAME` restores the database, `demo.json` and `users.json` together.
- `trial PHASE` rolls back and compares every table. `moved` and the phases of the release read through another connection, so they cannot run as a trial.

## Rules for the Feature 009 site, `led-f009-demo.localhost`

- One phase, browser run or restore at a time. Do not cross 17:00 UTC (midnight in Vietnam) during one scenario.
- A phase that posts documents can run without a restore: `python -m led_planning.tests.feature009_site_suite trial PHASE` rolls everything back and compares every table. Set `LED_F009_EVIDENCE` to a new folder first.
- Snapshots: `base` (before install), `ready` (baselines and batch D), `demo` (`ready` with Vietnamese accounts), `f006-masters` and `f006-open` (regression).
  `demo-before-regression` is the exact demo state after qualification, with its own `-demo.json` and `-users.json`; prefer it to `demo`.
  Restore the matching `demo.json` together with a snapshot. The `f006-*` snapshots need their own users; restore `ready-users.json` afterwards.
- A change of a standard file needs a new `modified` date in its JSON, or migrate skips it.
- Passwords are in the private runtime file `users.json`. Never print or commit them.
