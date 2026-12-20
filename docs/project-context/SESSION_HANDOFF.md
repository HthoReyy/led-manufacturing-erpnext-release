# Session handoff

Short restart record for any coding agent. Update it after each milestone. It holds no credentials.
It records state; it grants no permission.

**Last update**: 2026-12-20 (site date 2026-12-20), by Claude Code.

## Where

| | |
|---|---|
| Worktree | `/workspace/development/lmd-bench/feature009-implementation` |
| Branch | `009-production-cost-explanation`, from `229b0f7` (Features 001 to 008) |
| Active feature | `specs/009-production-cost-explanation` |
| Stage | **Accepted 2026-12-20 for demonstration and research only** ([record](../../specs/009-production-cost-explanation/acceptance-record.md)). Not for daily operation |
| Git | Two local commits: `8d665b5` (the feature), then the accepted qualification changes, the commit that adds `acceptance-record.md`. Not pushed, not merged. Never reset, clean or stash |
| Isolated site | `led-f009-demo.localhost`, runtime `../verification/f009-runtime-20261220`, redis 16509, web 18509 |
| Feature 003 release on that site | Off, and must stay off |

The 006 to 008 worktree and `led-f006-demo.localhost` are evidence of the earlier stage. Feature 009 did not change them.

## Read first

`specs/009-production-cost-explanation/`: `acceptance-record.md`, `final-qualification.md`, then `evidence.md`, `spec.md`, `plan.md`, `audit.md`, `report-vi.md`, `demo-script.md`.

## Approvals and open gates

- Authorized 2026-12-20: scope, planning and implementation of Feature 009 in one step, its own isolated site, a local commit.
- Authorized 2026-12-20: qualification and limited corrections on the same worktree and site.
- Authorized 2026-12-20: one local commit of the accepted qualification changes.
- **Not authorized**: any further commit, an amend of `8d665b5`, push, merge, deployment, a further restore of the site (the one for the 006 to 008 regression is used), any change to another site.
- **Open for the owner**: the 10 checklist items of Feature 009, all unmarked (CHK002, 004, 006, 008 and 010 wait for a named confirmation); acceptance of the integrated journey 001 to 008; its manual steps;
  the 13 items in `specs/integration-006-008/reviewer-checklist.md`; the 32 Feature 005 items; BPMN `INTEGRATED/02`, `03`, `04` and the draft in
  `specs/integration-001-008/bpmn-draft/`. Never mark or approve any of them.

## Next action

1. The owner confirms the waiting checklist items.
2. A person rehearses `demo-script.md` and records the real duration.

## Rules for this site

- One phase, browser run or restore at a time. Do not cross 17:00 UTC (midnight in Vietnam) during one scenario.
- A phase that posts documents can run without a restore: `python -m led_planning.tests.feature009_site_suite trial PHASE` rolls everything back and compares every table. Set `LED_F009_EVIDENCE` to a new folder first.
- Snapshots: `base` (before install), `ready` (baselines and batch D), `demo` (`ready` with Vietnamese accounts), `f006-masters` and `f006-open` (regression).
  `demo-before-regression` is the exact demo state after qualification, with its own `-demo.json` and `-users.json`; prefer it to `demo`.
  Restore the matching `demo.json` together with a snapshot. The `f006-*` snapshots need their own users; restore `ready-users.json` afterwards.
- A change of a standard file needs a new `modified` date in its JSON, or migrate skips it.
- Passwords are in the private runtime file `users.json`. Never print or commit them.
