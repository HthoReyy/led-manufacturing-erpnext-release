# Session handoff

Short restart record for any coding agent. Update it after each milestone. It holds no credentials.
It records state; it grants no permission.

**Last update**: 2026-12-20 05:45 UTC (site date 2026-12-20), by Claude Code.

## Where

| | |
|---|---|
| Worktree | `/workspace/development/lmd-bench/feature005-specification` |
| Branch / HEAD | `005-procurement-cash-flow-planning` / `486ae41c6d47b2ecf2e16b684d536b9a1144ba43` |
| Feature / stage | `specs/005-procurement-cash-flow-planning` / **accepted on 2026-12-20 for demonstration and research**; not for daily operation |
| Git | Nothing staged or committed. All Feature 005 work is uncommitted; never reset, clean or stash it |
| Isolated site | `led-f005-test.localhost`, runtime `../verification/f005-runtime-20261219`, outside the shared Bench |
| Release on that site | Disabled. Only phase `b` enables it, for a short time |

## Approvals and open gates

- Business specification and technical design: approved 2026-12-19, with conditions.
- AC-52 correction and forecast policy: authorized 2026-12-19 (`owner-decision-ac52.md`).
- **Feature 005 accepted by the owner on 2026-12-20** for demonstration and research (`specs/005-procurement-cash-flow-planning/acceptance-record.md`).
- **Features 006 to 008**: business scope and D1 to D4 approved on 2026-12-20 (`specs/integration-006-008/owner-approval.md`). Specifications and design wait for the owner.
- **Not authorized**: application code for 006 to 008, commit, new site, push, merge, deployment and production grants.
- **Open**: the 32 design-review items. The owner reviews them separately; never mark them.
- **Open**: approval of `INTEGRATED/04` and the new notes in `INTEGRATED/02` and `03`. 04 and the note in 03 were revised on 2026-12-20 on the owner's instruction and wait for review (`bpmn-checklist-review-vi.md`; renderings in `../verification/f005-bpmn-review-20261220/`).

## Done in this stage

- An approval is decided and saved while the planning sources are held: `services/decision_guard.py`, `services/procurement_proposal.py`. BR-006 is unchanged. No Feature 003 file was changed.
- The planner confirms the forecast at hand-over when several Approved versions cover the demand.
- Two display defects corrected. Scope of T044 to T052 reviewed (`convergence-review.md`).
- **Source frozen**: fingerprint `cd0acbbf…` (`frozen-fingerprint.json`). Any change of application source needs a new phase `b`. Tests, styles and documents do not count.
- Unit suites on the frozen source: Python 472, page 13, scenarios and BPMN verified.
- Phases: `protected` 11, `b` 23 (genuine profile, wrong fingerprint refused), `settle` 3, `closure` 16, `a` 20, `c` 15, `c-full-advance` 1, `attachments` 1: all passed.
- Browser: forecast choice, comparison, interrupted approval, payments and refused roles passed. Native access: 269 passed. Workloads: totals exact.
- Final readback at 01:21 UTC: fingerprints identical, release disabled, 25 protected configurations unchanged, 68 obligations terminal, no lock or session left.

## In progress

Design documents for Features 006 to 008, uncommitted: `specs/006-*`, `specs/007-*`, `specs/008-*`, `specs/integration-006-008/`. They are not part of the Feature 005 checkpoint. No application code was changed.

## Next action

Wait for the owner's decision on `specs/integration-006-008/design-review.md` (design, K1 to K7, checkpoint, branch, site). For Feature 005, read `specs/005-procurement-cash-flow-planning/acceptance-record.md` first, then `final-qualification.md`. The submitted reports and the evidence package still say "not accepted"; they are kept as submitted, and the record is current.

- Commit only after an explicit instruction.
- Phases share one site: never run two at once, and do not cross 17:00 UTC, when the site changes its date.
- `b-lifecycle` is only for a phase `b` that was interrupted. Do not queue it after a complete one.

## Known costs of the correction

- An approval takes 174 to 291 s, a hand-over up to 395 s on the test data. The time grows with the purchase documents. Not suitable for daily operation.
- Native saving in every Company waits 7 to 9 s per approval.

## Evidence

`../verification/f005-ac52-closure-20261219/` (this stage; newest `feature005-ac52-closure-*.zip` with its `.sha256`). Earlier and to be preserved: `../verification/f005-final-qualification-20261219/`, `../verification/f005-codex-evidence/`.
