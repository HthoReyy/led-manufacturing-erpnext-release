# Claude Code and Spec Kit 1.4.5

The installed CLI is `/home/frappe/.local/bin/specify`, version 1.4.5. Its built-in
Claude integration generates `.claude/skills/speckit-*/SKILL.md` and provenance in
`.specify/integrations/claude.manifest.json`. This uses the installed release's
integration mechanism, not `init`, reinitialization or an upgrade.

Executed first on an isolated source copy, then in the Feature 004 worktree:

```sh
specify integration install claude --script sh --integration-options='--no-model-invocation'
specify integration status
specify extension list
```

The nine installed Claude commands are `/speckit-specify`, `/speckit-clarify`,
`/speckit-plan`, `/speckit-checklist`, `/speckit-tasks`, `/speckit-analyze`,
`/speckit-implement`, `/speckit-converge`, `/speckit-constitution`.
All are `user-invocable: true`, `disable-model-invocation: true`; invocation is
explicit. Original `.agents/skills/speckit-*/SKILL.md` remain byte-identical.
Converge is bundled at 1.4.5; no separate extensions, extension hook file or
extension registry was installed. Preserve future approved extensions through
their official agent registration rather than copying private agent state.

The installer retained all 13 existing shared infrastructure paths. Constitution,
custom overrides, sequential feature numbering, feature pointer, specs/plans/tasks,
checklist markers and workflow registry are unchanged. `.gitignore` now exposes
only CLAUDE.md, the nine skill definitions, verifier and optional VS Code workspace;
local Claude settings/credentials remain ignored.

## Invocation and default-agent distinction

Claude Code discovers project skills from `.claude/skills/` when the Feature 004
root is opened. Invoke `/speckit-*` directly; Codex's `$speckit-*` spelling in
historical reports is a historical command spelling, not another required workflow.
This follows the [official Claude skills mechanism](https://code.claude.com/docs/en/skills).
Confirm skill discovery in a new Claude session; Claude CLI/UI was not
executed by this task, so interactive discovery is not claimed tested.

Spec Kit currently co-installs `codex` and `claude`; its **automation default stays
codex**. This does not prevent Claude skill invocation. A trial of official
`specify integration use claude` changed init/integration metadata, three shared
scripts, three base templates and their manifest to render slash invocations.
It was **not run in the project**, preserving all shared templates byte-for-byte.
If future CLI-dispatched automation is approved, explicitly target the installed
Claude integration using that command's documented integration input, or review
`specify integration use claude` on a preserved copy first. Never use force,
upgrade or reinitialize merely to change the agent. No model, account, secret,
permission-bypass setting or global agent configuration was copied.

## Mandatory project adaptations

The shared `AGENTS.md` coding-agent responsibilities apply to Claude even where
historical wording says Codex. Constitution 2.0.0 and owner instructions govern
scope and approval. Use this sequence for a separately authorized feature:

1. AS-IS/gap → explicit scope approval → Specify → Clarify.
2. **Human business approval**, then Plan → Checklist → Tasks → Analyze.
3. **Human technical/design approval**, then Implement → Converge.
4. Human acceptance and evidence review, followed only by separately authorized
   checkpoint/deployment steps.

The bundled Full SDD Cycle 1.0.2 omits project steps and places its plan gate before
tasks; it is not the complete approved project workflow. Do not start it for this
handover or to resume acceptance. Adapt manually through individual commands and
record the actual approval evidence at each gate.

`/speckit-implement` stops on unchecked custom review items. Preserve that gate;
a human can explicitly authorize continuation within approved scope, but the
agent must not mark reviewer-owned boxes or infer acceptance. Generated built-in
`checklists/requirements.md` has a separate documented lifecycle; do not reclassify
it as human acceptance. All Feature 004 artifacts and markers stay unchanged here.
Converge can append remaining implementation tasks; it cannot approve business
scope, implement code, rewrite prior tasks or mark acceptance. The current clean
Converge result already exists; no rerun is needed to prepare acceptance.

Discover active context without changing it:

```sh
SPECIFY_FEATURE_NO_PERSIST=1 bash .specify/scripts/bash/check-prerequisites.sh --json --paths-only
SPECIFY_FEATURE_NO_PERSIST=1 bash .specify/scripts/bash/resolve-template.sh plan-template --json
```

Resolve through `common.sh`; explicit `SPECIFY_FEATURE_DIRECTORY` has priority
over local `.specify/feature.json`. Keep that pointer local and preserve existing
001–004 numbering. The approved spec/plan/checklist overrides remain authoritative.
