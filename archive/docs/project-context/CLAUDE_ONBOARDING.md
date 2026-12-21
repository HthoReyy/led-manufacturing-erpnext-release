# VS Code starting point and first Claude session

> Historical: this first-session work was done on 2026-12-19, and Feature 004 has since
> been accepted and committed. Start from [Current state](CURRENT_STATE.md).

Open `/workspace/development/lmd-bench/feature004-specification` as the primary
VS Code folder and terminal working directory. Do not start in the original main
checkout or Bench `apps/led_planning` link: both select the older main application.
The optional `led-handover.code-workspace` in this root opens the feature root
plus the accepted Feature 003 comparison folder. It sets the Bench interpreter
and disables automatic tasks; it does not start servers or change app mapping.
VS Code and Claude extension installation/authentication remain machine-local.

Read CLAUDE.md, then use this first-session prompt:

```text
Continue the LED Manufacturing ERP project from this repository, not prior chat
history. Read CLAUDE.md, AGENTS.md, Constitution 2.0.0 and docs/project-context/
HANDOVER.md, CURRENT_STATE.md, CLAUDE_SETUP.md and DEVELOPMENT_RUNBOOK.md.

First verify root, branch, HEAD, status, active feature and main/disposable app
mapping using read-only commands. Expected root is /workspace/development/
lmd-bench/feature004-specification, branch 004-intelligent-forecast-planning,
HEAD 565f412e149606a9dfe158fcd3cf59d3421b4e68. Preserve every local change.
Use no-persist feature discovery. Locate and verify the local preservation package.

Prepare Feature 004 human acceptance from its existing approved spec/plan/contracts,
33 completed tasks, completion report, 20-case acceptance trace, demo, browser/site
results, attempt dispositions, compatibility limits and reviewer checklist. Explain
which results are historical and which checks you actually run. Identify remaining
owner decisions, with source paths. Leave the 24 reviewer-owned items unchanged.
Do not regenerate the feature or rerun implementation workflows merely to onboard.

Only read-only acceptance preparation and proportionate documentation work are
requested. Before any new site write or application change, establish its specific
owner authorization. Existing disposable identities are occupied and must not be
reprovisioned. Preserve all sites, native core, research and certified demand.
Do not commit, push, merge, switch branches, reset/clean/stash/discard, deploy,
enable release, optimize deferred performance or begin Feature 005. Stop with a
concrete acceptance packet and the precise decisions the owner must make.
```

If context is compacted, repeat the state/gate checks rather than treating a
previous agent's notes or task checkmarks as authority. If a cited external path
has moved, report it as unavailable and use the repository records plus verified
source archive; do not invent its contents or silently substitute another site.
