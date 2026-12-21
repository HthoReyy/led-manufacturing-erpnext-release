> **Current entry point (2026-12-19): [Coding-agent handover](HANDOVER.md).**
> Read [Current state](CURRENT_STATE.md), [Architecture](SYSTEM_ARCHITECTURE.md),
> [Code navigation](CODE_NAVIGATION.md) and [Claude setup](CLAUDE_SETUP.md) for
> Features 001–004. The original November investigation below is historical.
> `.thesis-inputs/` is absent in Feature 004; the approved outline is available
> locally in the original and Feature 003 checkouts (see the runbook). The older
> supplementary `/workspace/development/frappe-bench/` report tree is unavailable
> here; do not mistake its citations for current local files. Existing feature
> approvals and execution evidence live under `specs/001-*` through `specs/004-*`.
> Advisor-request attribution is retained in Feature 004 `owner-request.md`, section 3;
> business/design decisions are in its `business-approval.md` and `technical-approval.md`.

# Project Context Source Index

**Purpose:** Load the smallest relevant AS-IS context and then inspect its primary evidence.
**Reference Git commit:** `bb6a3e45de3dd16759a21b3ae6c3d1e559b010c9` (checkout HEAD at investigation; governance files are untracked drafts).
**Investigation date:** 2026-11-30 (UTC).

**Sources inspected:** all Project Context documents; approved outline; `README.md`;
planning/role/native-baseline docs; six tracked BPMN files; app source/test/research trees;
installed Spec Kit scripts and skills.
**Evidence limitations:** This is navigation, not a substitute for current code inspection.
The approved outline is local/ignored; supplementary historical reports are outside this repo.

## Start of a future task

1. Verify Git root, branch, HEAD and working tree; confirm Bench/site/app mapping if relevant.
2. Read `AGENTS.md` and `.specify/memory/constitution.md`. The constitution's scope-authority amendment is
   version 2.0.0 after recorded owner approval; original ratification remains 2026-11-30. Read the owner instruction and stop at any missing authorization gate.
3. Open the relevant Project Context document below, then its cited primary files. Do not
   assume a Git branch supplies Spec Kit feature context: use `SPECIFY_FEATURE_DIRECTORY`
   or `.specify/feature.json` through `.specify/scripts/bash/common.sh:get_feature_paths`;
   use no-persist mode for read-only path inspection.
4. Separate APPROVED REQUIREMENT, DOCUMENTED BEHAVIOR, SOURCE-CONFIRMED BEHAVIOR,
   RUNTIME-VERIFIED BEHAVIOR, HISTORICAL TEST EVIDENCE, UNVERIFIED and OBSERVED LIMITATION.
   Escalate source/process disagreement instead of silently choosing one.

## Task-oriented navigation

| Need | Context document | Primary repository sources |
|---|---|---|
| Original academic commitments, reference scope and exclusions | [Project Overview](PROJECT_OVERVIEW.md) | `.thesis-inputs/approved-thesis-outline.md` (local, ignored); `README.md` |
| Modules, entry points and boundaries | [System Architecture](SYSTEM_ARCHITECTURE.md) | `custom_apps/led_planning/led_planning/hooks.py`, `api.py`, `engine/`, `adapters/`, `services/`, inner `led_planning/` |
| Implemented capabilities and business decisions | [Functional Baseline](FUNCTIONAL_BASELINE.md) | app DocType controllers, Page JS, `adapters/material_planning.py`, `mts.py`, `execution.py`, `tests/` |
| Native and integrated flows | [Process Integration](PROCESS_INTEGRATION.md) | `NATIVE/*.bpmn`, `INTEGRATED/*.bpmn`, `custom_apps/led_planning/docs/P0-06-native-baseline.md`, `docs/MM_PP_PLANNING.md` |
| Documents, ownership and access | [Data and Permissions](DATA_AND_PERMISSIONS.md) | `docs/ROLE_PERMISSIONS.md`, DocType JSON, `services/mrp_access.py`, `mts_access.py`, `scripts/led_manufacturing_p01.py` |
| Tests, manifests and historical conditions | [Test and Research Baseline](TEST_AND_RESEARCH_BASELINE.md) | `custom_apps/led_planning/led_planning/tests/`, `tools/`, `research_data/integrated/`, `research_data/frozen_sources/` |
| Uncertainty and documented constraints | [Known Limitations](KNOWN_LIMITATIONS.md) | relevant source and reports cited within |

## Other authoritative paths

The original outline and local `.thesis-inputs/PROJECT_SETUP_REVIEW.md` retain historical academic
and setup evidence. The latter includes superseded governance text and is not current policy.
Use the current constitution plus explicit owner scope decisions for future product features;
accepted Feature 01/02 specifications govern their own historical releases.

- Approved NATIVE: `NATIVE/01_NATIVE_OVERVIEW.bpmn`,
  `NATIVE/02_NATIVE_SALES_ORDER_TO_FINISHED_GOODS.bpmn`,
  `NATIVE/03_NATIVE_SALES_FORECAST_LIMIT.bpmn`.
- Approved INTEGRATED: `INTEGRATED/01_INTEGRATED_OVERVIEW.bpmn`,
  `INTEGRATED/02_INTEGRATED_FORECAST_TO_MR_DRAFT.bpmn`,
  `INTEGRATED/03_INTEGRATED_TO_NATIVE_REFERENCE_ONLY.bpmn`.
- Proposed with Feature 005, not yet separately approved (the feature was accepted on 2026-12-20):
  `INTEGRATED/04_INTEGRATED_PROCUREMENT_PAYMENT_PLANNING.bpmn`, and one note each in 02 and 03.
- Existing business docs: `README.md`, `docs/MM_PP_PLANNING.md`,
  `docs/ROLE_PERMISSIONS.md`, `custom_apps/led_planning/docs/P0-06-native-baseline.md`.
- Existing master bootstrap: `scripts/led_manufacturing_p01.py`, `p02.py`, `p03.py`
  (full actual names in the file list).
- Spec Kit v1.4.5: `.agents/skills/speckit-*/SKILL.md`,
  `.specify/scripts/bash/resolve-template.sh`,
  `.specify/scripts/bash/common.sh`, and project overrides in
  `.specify/templates/overrides/`. The checklist override passed resolver and static checks
  during setup; it has not been exercised in an actual feature workflow.
- Supplementary historical reports in `/workspace/development/frappe-bench/docs/led-manufacturing/`
  are outside this release checkout and may refer to another commit/site. Cite their absolute
  location and original conditions if used; do not treat them as current runtime verification.
