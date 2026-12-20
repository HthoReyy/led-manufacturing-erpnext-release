# Session handoff

Short restart record for any coding agent. Update it after each milestone. It holds no credentials.
It records state; it grants no permission.

**Last update**: 2026-12-20 (site date 2026-12-20), by Claude Code.

## Where

| | |
|---|---|
| Worktree | `/workspace/development/lmd-bench/feature006-008-implementation` |
| Branch | `006-production-execution-journey`. Accepted: `fc1db6c` (Features 006 to 008) on `b9fa3e2` (Feature 005) |
| Integrated commit | `bad4af09168042d3b688cef63e45ddcdbecb052a` (91 files, hashes in `specs/integration-001-008/commit-001-008.sha256`). This handoff is one later commit |
| Stage | Features 006 to 008 accepted for demonstration and research. **Integrated journey 001 to 008 built and verified, waiting at the owner's acceptance gate** |
| Git | Local only. Not pushed, not merged. Never reset, clean or stash |
| Isolated site | `led-f006-demo.localhost`, runtime `../verification/f006-runtime-20261221`, redis 16506, web 18506 |
| Release on that site | Off. `enable` works only for the exact source that `certify` proved; always run `disable` afterwards |

## Read first

`specs/integration-001-008/evidence.md`, then `lineage.md`, `performance.md`, `demo-script.md` and `uat-006-008.md` in the same folder.

## Approvals and open gates

- Authorized 2026-12-20: the integrated demonstration on this site, the Feature 003 release **on this site only**, measured optimization, and a local checkpoint commit.
- **Not authorized**: push, merge, deployment, any change to another site.
- **Open for the owner**: acceptance of the integrated journey; operating steps 4, 11 and 12 by hand; the 13 items in
  `specs/integration-006-008/reviewer-checklist.md`; the 32 Feature 005 design-review items; BPMN `INTEGRATED/02`, `03`, `04`
  and the separate draft in `specs/integration-001-008/bpmn-draft/`. Never mark or approve any of them.

## Next action

1. The owner reviews the evidence and decides on acceptance.
2. A person rehearses `demo-script.md` and records the real duration. The 12 to 15 minutes are an estimate.
3. On the demo day rebuild the opening data with the commands in `demo-script.md`. Dates are relative to that day.

## Rules for this site

- One phase, browser run or restore at a time. Do not cross 17:00 UTC (midnight in Vietnam).
- A changed product file needs a new `certify`. Tests and documents do not.
- A running web server keeps the release switch for about one minute. Restart it to stop at once.
- Snapshots of one day are not valid on another day. Restore the matching `demo.json` together with a snapshot.
- Passwords are in the private runtime file `users.json`. Never print or commit them.
