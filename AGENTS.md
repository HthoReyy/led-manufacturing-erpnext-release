# LED Manufacturing ERPNext agent guidance

## Authority and current phase

The human project owner controls business scope, process changes, feature selection, design
approval, constitution amendments, and acceptance. The project owner and ChatGPT jointly conduct
business analysis and functional design; ChatGPT also acts as academic and independent reviewer.
Codex investigates the repository, implements only explicitly approved technical work, and
verifies behavior. Codex must report factual evidence and must not turn an observed limitation
into a product decision.

**INITIAL SETUP ACCEPTED — FEATURE WORK REQUIRES EXPLICIT OWNER AUTHORIZATION.** Initial governance setup and AS-IS
onboarding are complete. Codex is ready to receive future authorized tasks. Codex MUST NOT
independently initiate a feature, backlog, TO-BE process, application change, or Spec Kit feature
workflow. Every future development task requires explicit authorization and the applicable human
approval gates. The original thesis outline is a reference and historical academic commitment,
not a permanent product boundary or feature authorization. Justified business, integration,
academic, or technical expansion requires its own feasible scope, measurable value and explicit
owner approval. There is no fixed numerical cap on separately approved capabilities.

## Verified workspace mapping (2026-11-30)

- Repository: `/workspace/development/lmd-bench/led-manufacturing-erpnext-release`.
- Bench: `/workspace/development/lmd-bench`; site: `lmd.localhost`.
- Bench app symlink `apps/led_planning` resolves to repository `custom_apps/led_planning`.
- Site `bench --site lmd.localhost list-apps` reported Frappe 16.56.0, ERPNext 16.54.0,
  and led_planning 0.1.0 on this investigation date. Reverify before environment-sensitive work.
- Adoption branch and reference HEAD at investigation: `chore/spec-kit-adoption`,
  `bb6a3e45de3dd16759a21b3ae6c3d1e559b010c9`. Do not assume they remain current.
- Installed Spec Kit skills and init options report v1.4.5. Resolve active templates through
  `.specify/scripts/bash/resolve-template.sh`; project overrides live under
  `.specify/templates/overrides/`.

## Session initialization and context loading

Work in progress: read [`docs/project-context/SESSION_HANDOFF.md`](docs/project-context/SESSION_HANDOFF.md)
first when resuming or taking over from another agent, and update it after each milestone. It
records state and the next action; it does not grant permission.

1. Confirm repository root, branch, HEAD, working tree, Bench, site, and installed app versions
   for the task. Preserve existing local changes.
2. Read `.specify/memory/constitution.md`, this file, and
   `docs/project-context/SOURCE_INDEX.md`. Load only the Project Context sections and primary
   sources relevant to the task. Read `.thesis-inputs/approved-thesis-outline.md` when approved
   academic scope matters; keep it local and ignored.
3. Resolve feature context through the installed mechanism: `SPECIFY_FEATURE_DIRECTORY` or
   `.specify/feature.json` via `.specify/scripts/bash/common.sh`. A Git branch name alone is
   not a feature identifier. Use read-only `--no-persist` or
   `SPECIFY_FEATURE_NO_PERSIST=1` when only inspecting paths.
4. Classify claims as approved requirement, documented behavior, source-confirmed behavior,
   runtime-verified behavior, historical test evidence, unverified, or observed limitation.
   Load current code and tests before asserting implementation.
5. If source code, approved BPMN, or business documentation disagree, record the sources and
   consequence and escalate the business-process interpretation to the owner and ChatGPT. Record
   differences from the original thesis as scope context; obtain owner approval for affected
   academic commitments or process changes without treating the outline as a product veto.

## Architecture and authority

ERPNext native documents own operational transactions and stock/ledger posting. The custom app
provides planning and decision support. Pure `engine/` modules calculate from explicit inputs;
`adapters/` read and validate ERPNext state and expose integration endpoints; `services/` own
business authorization, coverage, allocation, lineage, and draft-generation rules; the inner
`led_planning/doctype/`, `page/`, and `workspace/` directories contain persistence and Desk
entry points; `tests/`, `tools/`, and `research_data/` hold verification and research assets.
These are observed directory responsibilities, not permission to refactor layers. Read
`docs/project-context/SYSTEM_ARCHITECTURE.md` for evidence and limits.

Required business sources include `README.md`, `docs/MM_PP_PLANNING.md`,
`docs/ROLE_PERMISSIONS.md`, `custom_apps/led_planning/docs/P0-06-native-baseline.md`,
and the tracked NATIVE and INTEGRATED BPMN files. Code and test evidence determine whether a
documented step is implemented. Do not claim a custom downstream flow beyond verified native
handoff.

## Safety, evidence, and completion

Do not reset or migrate a site, seed transactional data, run posting tests or experiments, change
research artifacts, commit, push, or merge without explicit authorization. Posting tests require
an explicitly confirmed isolated environment. Respect backend permissions and company/warehouse
scope. A generated checklist cannot grant human approval; task generation may precede design
approval, while implementation cannot.

Preserve frozen research sources, manifests, EXP-01/02/03 results, and certified historical demand
and its evidence/authorization boundaries. Historical reports retain
their original commit, site, dataset, and execution conditions; source inspection alone does not
make them current runtime results. Record commands, environment, pass/fail/skip counts, unrun
checks, changed files, effects, and limitations. Provide source paths and symbols for key claims.
Report completion only for the task actually authorized.

## UI/UX Definition of Done

The owner-approved project-wide UI/UX rules and review evidence are maintained in
[`docs/project-context/UI_UX_REVIEW.md`](docs/project-context/UI_UX_REVIEW.md). Apply that Definition of Done to future
UI work: minimalist, business-first views; common functions within three clicks of
the relevant Workspace; progressive disclosure; native controls and persistent labels;
clear actions/errors; paged large datasets; no duplicate rendering; and role visibility
with backend enforcement. Required approval, validation and safety confirmations remain.
Keep raw JSON, debug output, hashes, signatures, tokens, internal identifiers and
unnecessary technical metadata out of normal business views while retaining backend
audit/reproducibility evidence. Every component needs a business purpose. This guidance
does not authorize redesign of unrelated screens or amend the constitution.
