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
| Stage | Built and verified. **Waiting at the owner's acceptance gate** |
| Git | Local commit only. Not pushed, not merged. Never reset, clean or stash |
| Isolated site | `led-f009-demo.localhost`, runtime `../verification/f009-runtime-20261220`, redis 16509, web 18509 |
| Feature 003 release on that site | Off, and must stay off |

The 006 to 008 worktree and `led-f006-demo.localhost` are evidence of the earlier stage. Feature 009 did not change them.

## Read first

`specs/009-production-cost-explanation/`: `evidence.md`, then `spec.md`, `plan.md`, `audit.md`, `report-vi.md`, `demo-script.md`.

## Approvals and open gates

- Authorized 2026-12-20: scope, planning and implementation of Feature 009 in one step, its own isolated site, a local commit.
- **Not authorized**: push, merge, deployment, any change to another site.
- **Open for the owner**: acceptance of Feature 009 and its 10 checklist items; acceptance of the integrated journey 001 to 008; its manual steps;
  the 13 items in `specs/integration-006-008/reviewer-checklist.md`; the 32 Feature 005 items; BPMN `INTEGRATED/02`, `03`, `04` and the draft in
  `specs/integration-001-008/bpmn-draft/`. Never mark or approve any of them.

## Next action

1. The owner reviews the evidence and decides on acceptance.
2. A person rehearses `demo-script.md` and records the real duration.

## Rules for this site

- One phase, browser run or restore at a time. Do not cross 17:00 UTC (midnight in Vietnam) during one scenario.
- Snapshots: `base` (before install), `ready` (baselines and batch D), `demo` (`ready` with Vietnamese accounts), `f006-masters` and `f006-open` (regression).
  Restore the matching `demo.json` together with a snapshot. The `f006-*` snapshots need their own users; restore `ready-users.json` afterwards.
- A change of a standard file needs a new `modified` date in its JSON, or migrate skips it.
- Passwords are in the private runtime file `users.json`. Never print or commit them.
