# Coding-agent handover and learning index

Verified 2026-12-19 UTC in the Feature 004 worktree. This is a repository-based
handover, not a release. All work remains local.

**Update, 2026-12-19:** the owner accepted Feature 004 and it is committed locally.
Start from [Current state](CURRENT_STATE.md); the next-action paragraph at the end
of this file records the state at handover.

| Need | Read |
|---|---|
| Start safely; authority and boundaries | [CLAUDE.md](../../CLAUDE.md), [AGENTS.md](../../AGENTS.md), [Constitution 2.0.0](../../.specify/memory/constitution.md) |
| Actual branches, checkpoints, acceptance and deployment | [Current state](CURRENT_STATE.md) |
| Business objectives, thesis reference and direction | [Project overview](PROJECT_OVERVIEW.md) |
| Layers, data, dependencies, permission and transaction boundaries | [System architecture](SYSTEM_ARCHITECTURE.md) |
| Approved MM/PP process mapped to implemented capabilities | [Business process map](PROCESS_INTEGRATION.md) |
| Thesis defense: trace a screen through actual source and tests | [Code navigation](CODE_NAVIGATION.md) |
| Approved choices, trade-offs and pending decisions | [Decision log](DECISION_LOG.md) |
| Runtime, safe verification, snapshot and recovery | [Development runbook](DEVELOPMENT_RUNBOOK.md) |
| Claude skills and Spec Kit adaptation | [Claude setup](CLAUDE_SETUP.md) |
| Known debt and evidence limits | [Known limitations](KNOWN_LIMITATIONS.md) |
| First Claude session and acceptance-preparation prompt | [Onboarding](CLAUDE_ONBOARDING.md) |
| Primary-source catalog and historical context | [Source index](SOURCE_INDEX.md) |

The documents reuse the existing `docs/project-context/` structure. Do not maintain
a second retrospective specification. Feature specifications and original evidence
remain authoritative for their own approved scope and execution conditions.

For a thesis walkthrough: read overview → process map → architecture → code
navigation; trace Evaluation → recommendation → Generate → Draft → approval → MM/MTS.
Then explain the separate native procurement/production chain and why neither a
recommendation nor a planning claim posts or reserves physical stock.

Evidence labels: **verified current state** means read-only inspection on the date
above; **source-confirmed** means inspected implementation; **historical test** means
the cited execution report, not a new run; **approved requirement** means an owner
record; **proposed** means no implementation authority. Missing evidence stays
unverified. Discrepancies are recorded in the process map and limitations.

Next action: prepare Feature 004 acceptance from the existing 20-case trace,
demo, screenshots, failed-attempt dispositions and compatibility limitations. The
owner must decide acceptance and separately authorize a local checkpoint. The
24 human review items remain open. Stop before Feature 005, deployment or release.
