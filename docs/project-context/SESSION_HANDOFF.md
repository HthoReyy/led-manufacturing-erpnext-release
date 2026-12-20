# Session handoff

Short restart record for any coding agent. Update it after each milestone. It holds no credentials.
It records state; it grants no permission.

**Last update**: 2026-12-20 07:30 UTC (site date 2026-12-20), by Claude Code.

## Where

| | |
|---|---|
| Worktree | `/workspace/development/lmd-bench/feature006-008-implementation` |
| Branch / base | `006-production-execution-journey` from `b9fa3e2` (local Feature 005 checkpoint, 79 files, not pushed) |
| Feature / stage | 006, 007, 008: **accepted on 2026-12-20 for demonstration and research**; not for daily operation |
| Commit | `fc1db6cc8655ecb958335b870ec792f29c29a36f` (Features 006 to 008, 91 files, hashes in `specs/integration-006-008/commit-006-008.sha256`). This handoff is one later commit |
| Git | Local only. Not pushed, not merged. Never reset, clean or stash |
| Isolated site | `led-f006-demo.localhost`, runtime `../verification/f006-runtime-20261221`, redis 16506, web 18506 |
| Release on that site | Disabled. Keep it so |

## Approvals and open gates

- Scope and D1 to D4, then specifications, design and K1 to K7: approved 2026-12-20 (`specs/integration-006-008/owner-approval.md`, `owner-design-approval.md`).
- Native documents, stock postings and snapshot restore are allowed **only on `led-f006-demo.localhost`**.
- Acceptance and local commit: authorized 2026-12-20 (`specs/integration-006-008/acceptance-record.md`).
- **Not authorized**: push, merge, deployment, any change to another site, any later commit without a new instruction.
- **Open**: the 13 items in `reviewer-checklist.md`; the draft of BPMN 05.
- **Open and untouched**: the 32 Feature 005 design-review items and the pending BPMN (`INTEGRATED/02`, `03`, `04`). Never mark them.

## Done

- Readiness and progress, Plan Again, production problems: engines, services, endpoints, pages, two DocTypes with Read rights only.
- Tests and times: `specs/integration-006-008/evidence.md`. Report text: `report-content-vi.md`. Demo: `demo-script.md`.

## Next action

1. Manual rehearsal of script steps 4, 11 and 12 on the ERPNext forms (authorized; report differences from the API test).
2. Draft BPMN 05 after the code is frozen (24/12 12:00). Do not mix it with the pending diagrams.
3. On the demo day rebuild the opening data (`demo-script.md`, Chuẩn bị trong ngày demo).

## Rules for this site

- One phase or browser run at a time. Restore snapshot `opening-forecast` first. Do not cross 17:00 UTC.
- The first dashboard visit starts an older query of 33 to 44 s. Let it finish before a restore or a measurement.
- Passwords are in the private runtime file `users.json`. Never print or commit them.

## Feature 005

Accepted on 2026-12-20 for demonstration and research. Read `specs/005-procurement-cash-flow-planning/acceptance-record.md`, then `final-qualification.md`.
Its worktree `feature005-specification` still holds the original untracked drafts of the 006 to 008 documents; this worktree is current.
