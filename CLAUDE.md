# LED Manufacturing ERP — Claude Code entry point

Read and follow @AGENTS.md and @.specify/memory/constitution.md. AGENTS.md is the
shared, agent-independent authority: its coding-agent duties also apply to Claude.
Owner approval controls scope, business/design gates, acceptance and deployment.
This handover authorizes documentation and tool transition only.

Start with the [session handoff](docs/project-context/SESSION_HANDOFF.md) for work in
progress and the next action, then the [handover and source index](docs/project-context/HANDOVER.md)
and [current state](docs/project-context/CURRENT_STATE.md). Feature 004 was accepted on
2026-12-19 for demonstration and research and is committed locally; Feature 003 is technically accepted
with deployment/operational enablement restricted. Feature 005 was accepted on 2026-12-20 for
demonstration and research only and is not committed. Do not start Feature 006 or optimize deferred performance issues.

Before any work, verify root, branch, HEAD and status. Resolve the active feature
using `.specify/scripts/bash/common.sh:get_feature_paths`,
`SPECIFY_FEATURE_DIRECTORY` or local `.specify/feature.json`; a branch name alone
is insufficient. Use `SPECIFY_FEATURE_NO_PERSIST=1` for inspection. Expected local
feature is `specs/005-procurement-cash-flow-planning`; reverify it every session.
Read its spec, plan, tasks, approvals, contracts, completion report and acceptance
records. Do not regenerate approved artifacts to switch agents.

Architecture: pure `engine/` calculations; `adapters/` native reads/endpoints;
`services/` authorization, lineage and transactions; inner `led_planning/` Desk
pages and DocTypes. Follow [architecture](docs/project-context/SYSTEM_ARCHITECTURE.md)
and [code navigation](docs/project-context/CODE_NAVIGATION.md). ERPNext owns
operational documents, native lifecycle and stock/accounting ledgers. Enforce
backend roles, source/target rights, Company/Warehouse scope, current-state proof,
atomicity and exact retry checks; UI visibility never grants authority.

Mandatory business sources: `README.md`, `docs/MM_PP_PLANNING.md`,
`docs/ROLE_PERMISSIONS.md`, `custom_apps/led_planning/docs/P0-06-native-baseline.md`,
and the six approved BPMN files indexed in `docs/project-context/SOURCE_INDEX.md`.
Treat November context as historical where the current index says so. Classify
requirements, source-confirmed behavior, historical tests, limitations and proposals.
Record code/spec/BPMN conflicts and escalate material business interpretation.

Use the installed Spec Kit 1.4.5 Claude `/speckit-*` skills only for authorized work;
see [setup and manual adaptations](docs/project-context/CLAUDE_SETUP.md). Preserve
Constitution 2.0.0, sequential numbering, custom template overrides, approval gates
and reviewer-owned markers. Generated tasks, clean Converge or passing tests do
not approve business scope, technical design or acceptance. The bundled full-cycle
workflow omits project steps; use the constitution's staged process instead.

Follow [development runbook](docs/project-context/DEVELOPMENT_RUNBOOK.md) for
verification. Report commands, conditions, outcomes and unrun checks. Historical
results are not freshly executed results. Read-only documentation checks suffice
for this handover. Site/posting tests require an expressly authorized isolated
runtime; occupied disposable identities must never be reprovisioned.

Preserve frozen research, manifests, EXP-01/02/03, certified demand and evidence.
Do not reset, clean, stash, discard, switch branches, commit, push, merge, migrate,
restore, seed, deploy, enable release, rewrite approved records or change protected
sites without explicit authorization. Keep credentials, site configs, private
runtime files and coding-agent session logs out of Git. The source preservation
package is outside Git; see the runbook for its limits and recovery procedure.

After a new session or compaction: reread this file, shared guidance, current state
and the latest owner instruction; reverify Git/feature/runtime mapping; consult the
relevant primary sources; state the remaining gate and next authorized action.
Do not infer permission from a previous agent's unfinished plan or memory.
