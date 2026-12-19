# Verified current state — 2026-12-19 UTC

## Accepted Feature 004 checkpoint — start here

The owner **accepted Feature 004 on 2026-12-19** within the demonstration and research
scope ([acceptance record](../../specs/004-intelligent-forecast-planning/acceptance-record.md)).

- Checkout: `/workspace/development/lmd-bench/feature004-specification`, branch
  `004-intelligent-forecast-planning`, parent `565f412e149606a9dfe158fcd3cf59d3421b4e68`.
- Feature commit: `6091604c96760331b40af8d639714b3f28a67e52`.
- Documentation commit: the next commit, which contains this file. Future work starts
  from the branch tip after it.
- Not pushed, not merged, not deployed; operational release stays disabled. `main`
  does not contain Feature 004, and the main Bench does not run it.
- Next: wait for the owner's next task. Feature 005 is not started or authorized.

The sections below record the state **at handover, before acceptance**. Their HEAD,
file counts and "uncommitted" or "open" statements are history.

This records read-only inspection before handover edits. Do not infer an accepted
release from the branch name, implementation tasks or historical passing tests.
Full initial status, per-file hashes, ignored inventory and refs are in the local
preservation package's `baseline.json`; the handover validation records the delta.

## Git and active feature

All worktrees are under `/workspace/development/lmd-bench/` and share Git history.

| Checkout | Branch | HEAD | Initial working tree |
|---|---|---|---|
| `led-manufacturing-erpnext-release` (original) | `main` | `719c1231ea8ec2c9d47fb9650f1c37d0f5e300db` | 8 modified governance/context files, 17 untracked Feature 003 artifact files; preserve all |
| `feature003-implementation` | `003-planning-integrity-execution-readiness-impl` | `565f412e149606a9dfe158fcd3cf59d3421b4e68` | Clean; accepted checkpoint |
| `feature004-specification` (handover target) | `004-intelligent-forecast-planning` | `565f412e149606a9dfe158fcd3cf59d3421b4e68` | 11 modified files, 60 untracked files; implementation/spec/evidence remain uncommitted |

The 11 modified files are 3 forecast adapters, Forecast Version form JS,
Evaluation/Generate page JS, `services/feature01_access.py`,
`services/forecast_evaluation.py`, `services/forecast_version.py`,
`tests/test_feature01_boundaries.py`, and `docs/MM_PP_PLANNING.md`.
The 60 untracked files include the recommendation engine, three focused test
files, disposable-site driver, workload tool and all Feature 004 artifacts.
See `feature004-before-handover.tar.gz.manifest.json` for the full 466-file tree
and `baseline.json` for exact tracked/untracked status. Handover edits add only
instructions, documentation, Claude integration metadata/skills, ignore exceptions
and a static verifier; they are not included in those initial counts.

Active local pointer: `.specify/feature.json` →
`specs/004-intelligent-forecast-planning`. It is intentionally ignored and archived
as local state. `SPECIFY_FEATURE_DIRECTORY` may override it; inspect both.
Spec Kit CLI and both integrations report **1.4.5**. Constitution is **2.0.0**.
Nine original Codex skills and nine official Claude skills exist. Converge is a
built-in skill, not an installed extension; `specify extension list` reports none.
The bundled Full SDD Cycle is 1.0.2. [Integration details](CLAUDE_SETUP.md).

## Runtime mapping and protected identities

Source versions inspected: Frappe **16.56.0**, ERPNext **16.54.0**, custom
`led_planning` **0.1.0**. The Bench environment and source remain present. These
are source versions, corroborated by historical site reports; no new database
installation/version query or application suite was run for this documentation task.

| Environment | Verified local identity and mapping |
|---|---|
| Main/demo | Bench `sites/lmd.localhost`, database `_6210acf5fcea76c9` |
| Original Feature 003 reviewer | Bench `sites/led-f003-test.localhost`, database `led_f003_test_20261215`; historical report retains revision 3 / LED-MRP-00020, not freshly queried |
| Feature 003 staging | Bench `sites/led-f003-stage17.localhost`, database `led_f003_stage17_20261217`; retained populated qualification clone |
| Feature 004 disposable | `verification/f004-runtime-20261218/sites/led-f004-test.localhost`, database `led_f004_test_20261217`; loopback port 18404 in historical replay |

Main Bench `apps/led_planning` still resolves to
`led-manufacturing-erpnext-release/custom_apps/led_planning`.
Feature 004 runtime `apps/led_planning` resolves to
`feature004-specification/custom_apps/led_planning`. Its Frappe/ERPNext app and
asset links resolve to the shared native sources. Main does not run Feature 004.
No symlink was changed by this task.

All 24 existing site identities (23 under main Bench plus the Feature 004 runtime)
and 25 site/common configuration hashes are inventoried outside Git. None is a
free provisioning target. Reviewer, staging and Feature 004 configs explicitly
set `led_release_enabled=false`, pause/disable scheduler and mute email. Main
has no `led_release_enabled` entry; the source requires literal true plus a full
matching profile, so absence does not enable release. Do not change any profile.
Process liveness, current database row counts and effective user rights were not
re-audited. Historical Redis for Feature 004 is loopback 16404, namespaces 0/1/2.

## Feature and verification disposition

| Feature | Disposition and primary evidence |
|---|---|
| 001 Demand Forecast Evaluation | Owner accepted existing-app upgrade and certified synthetic history through 2026-12-01; [acceptance](../../specs/001-demand-forecast-evaluation/acceptance.md). Preserve its explicit accepted exceptions. |
| 002 Planning Experience Dashboard | Accepted and released to main per [final release](../../specs/002-planning-experience-dashboard/final-main-release-20261207.md); the present main Git overlay remains as inventoried. |
| 003 Planning Integrity / Execution Readiness | Technically accepted at the checkpoint above; [acceptance record](../../specs/003-planning-integrity-execution-readiness/acceptance-record.md), [staging qualification](../../specs/003-planning-integrity-execution-readiness/staging-qualification.md). Staging partial; deployment and normal enablement restricted. |
| 004 Intelligent Forecast Planning | Business and technical design approved; 33 implementation tasks marked complete, Converge reports zero findings. **Human acceptance and local checkpoint authorization remain open.** [Completion report](../../specs/004-intelligent-forecast-planning/completion-report.md). |

Historical Feature 004 results: Python site-free regression **363 pass**, Node UI
**7 pass**, disposable-site API/database **9 pass**, each with zero failures/errors/
skips in the reported final run. Workload: **168/168 samples**. Browser Chromium
journeys are separately recorded; do not add unlike/overlapping test counts.
Feature 003 final regression: 337 passes in its own reported 48-module run.
No application regression, browser replay, experiment, migration or site operation
was rerun for this handover. [Handover validation](HANDOVER_VALIDATION.md) records
only the checks actually executed here.

## Feature 004 acceptance corrections — 2026-12-19, after the handover

On owner instruction, the Forecast Version navigation defect was corrected in
`public/js/led_planning_ui.js`, the MM page and the MTS page. INTEGRATED BPMN 01
and 02 now show the approved Feature 004 workflow. Checks run: Python site-free
**363 pass**, Node **7 + 16 pass**, Chromium navigation **14/14**. These edits are
uncommitted, so the tree no longer matches the counts in the handover inventory above.
[Correction record](../../specs/004-intelligent-forecast-planning/acceptance-corrections.md).

## Next action recorded before acceptance (closed)

Prepare Feature 004 human acceptance using `demo.md`, `acceptance.md`,
`acceptance-results.md`, `traceability.md`, `convergence.md`, integration evidence
`acceptance-corrections.md` and the accepted envelope downgrade limitation. Open:
review of the updated BPMN. Do not rerun provisioners on occupied sites.
As dates advance, historical December 19 examples may be invalid for new generation;
preserve the future-only business-date check and recompute exact lead profiles.
The owner records acceptance/checklist judgments and separately authorizes any
local commit. No commit/push/merge/deployment/enablement is authorized here.

Feature 005 Procurement Intelligence and Financial Planning is **proposed**.
Advanced Production Control, Rolling Replanning, Exception Management and an AI
Planning Agent are subsequent **proposals**, not approved implementation scope.
Performance work remains deferred by owner direction. See the [decision log](DECISION_LOG.md).
