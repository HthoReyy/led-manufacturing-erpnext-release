# Feature 01 final design consistency analysis

**Date:** 2026-12-01 (UTC).  
**Authority:** Business Approval granted; final human Design Approval and separate implementation authorization pending. TD01–TD05 authorize a focused design correction only. No reviewer-owned item is approved.  
**Workflow:** Installed `speckit-analyze` v1.4.5, `.agents/skills/speckit-analyze/SKILL.md`. The installed analysis is an agent read-only workflow, not an executable that proves application behavior. Its prerequisite resolver, cross-artifact detection passes and document checks were run after corrections; this requested deliverable records the resulting report after that read-only phase. No full planning workflow was repeated. No before/after extension hooks exist (`.specify/extensions.yml` absent).

## Specification Analysis Report

### TD01–TD05 correction dispositions

| ID | Original concern | Correction and evidence | Final disposition |
|---|---|---|---|
| TD01 | Signed-preview Save bypass through native insertion/editable JSON, missing provenance, forged legacy identity or audit fields | Service-only native creation guards; before_validate/lifecycle content checks; immutable generated Draft content; reviewed token/unique ID/durable provenance seal; explicit server-owned approval/ack fields; migration inventory and legacy seal. T016/T024–T026/T028–T032. | Resolved in proposed design. Old manual JSON/one-call Save and provenance-less legacy Draft approval are explicit compatibility restrictions for human review; old Approved consumption is preserved. |
| TD02 | Role-only evidence/root/cutoff/coverage writes could fabricate trust | Private operator-installed owner decision binds site/Company/maintainer/identity/root/cutoff; separate registration/cutoff/certification capabilities; identity immutable at registration; evidence immutable/undeletable; native marker guards plus actual-source predicate; standard-library bounded Merkle proof; future payloads stay outside site. T004–T012/T032. | Trust boundary specified at design level; no claim of implemented permissions or verified import. |
| TD03 | Source-level transaction boundary and rollback effects insufficiently established | Inspected installed Frappe 16.56.0 / ERPNext 16.54.0 source submit/close/Bin/request paths and hooks; no explicit commit in inspected native functions. Documented notification/webhook/automation and external SQLite-index effects. Four fault positions and fresh-connection DB/effect/retry assertions in integration and separate pilot. T009/T010/T033/T037. | Source support only; complete installed-site atomicity remains a mandatory authorized isolated runtime gate. |
| TD04 | Custom APIs alone miss native list/read/write/JSON/reuse and indirect disclosure | has_permission plus permission_query_conditions for four custom DocTypes; complete current Company/Item/whole-SO lineage scope; pre-count/page filtering; native CRUD/import/copy/status guards; retained JSON/chart/export/search/reuse and revocation tests; no broad Selling/source bypass. T006–T008/T012/T018/T020–T021/T024/T026/T029/T031–T032. | Backend contract specified, including native paths. Effective site permissions remain unverified and mandatory. |
| TD05 | Missing linked schema dependency, unsafe test-site assumptions and missing target deployment preparation | Evaluation schema T020 precedes Version link T016 and installation source T008; no dependency cycle. T002/T003 authorize exact disposable writes; T015 migration rehearsal; T033 write integration; T036/T037 separately approved pilot; T038 separate target migration/backup/permissions/rollback then separate full-import decision; T039 import. | Resolved at task/design level. All execution gates remain closed. |
| C01 | Evaluation was drawn inside Version approval | Diagram now branches to independent optional Evaluation and reviewed Draft Version; optional link only, no evaluation approval. | Resolved; no approved scope change. |
| C02 | Pure requested performance, fallback and extension could be confused | Common-pair headline scores use actual outputs; behavior composition/counts distinguish native/direct, recursive extension and true fallback; pure label only for qualifying pairs, never silent fallback removal. | Resolved; forecasting equations/methods unchanged. |

### Remaining findings and conditions

| ID | Category | Severity / phase | Location(s) | Finding / recommendation | Status |
|---|---|---|---|---|---|
| K01 | Compatibility / human decision | MEDIUM, Design Approval | data-model.md §Legacy boundary; plan.md §Migration; contracts §Legacy compatibility | Manual JSON creation/editing and legacy Draft approval without generation provenance conflict with enforceable reviewed Save. Review proposed regenerate-before-approval restriction; existing Approved legacy consumption and unknown metadata remain supported. | Explicitly disclosed; human review pending. |
| R01 | Atomicity / evidence | HIGH, runtime gate | research.md §TD03 installed native-source audit; quickstart.md §Mandatory four-position rollback matrix | Source cannot prove all installed hooks or external effects roll back. Run all four real-request/fresh-connection cases and inspect jobs, sinks/indexes, Bin/SRE/ledger/downstream; failure stops pilot/import and requires design revision. | Unrun; no current authorization to execute. |
| R02 | Authorization / evidence | HIGH, runtime gate | contracts §Common backend / Effective access matrix; tasks T002/T015/T032/T033/T038 | Effective Custom DocPerm, User Permissions, sharing, native list/JSON/export/search behavior and private capability boundary need site evidence before deployment/import acceptance. | Unrun; exact disposable-site and later target approvals required. |
| R03 | Deployment / recovery | MEDIUM, runtime gate | tasks T008/T015/T016/T020/T035/T038/T039 | Full linked-schema sync/patch order, blank-marker/nullable-ID uniqueness, legacy inventory/key verification, backup/restore and rollback must be rehearsed, then rechecked under separate target authorization. | Mandatory future gates, no site writes executed. |

No unaddressed CRITICAL or HIGH **cross-artifact design inconsistency** was found in the final pass. R01/R02 are explicit mandatory runtime evidence gates, not passing runtime results or permission to execute. K01 remains a human compatibility decision. No implementation readiness or Design Approval is inferred from this analysis.

## Coverage Summary Table

Explicit requirement IDs are primary keys. Coverage below is mapped from individual tasks, excluding omnibus T040. Semantic review checked that citations correspond to concrete work/tests; mere identifier coverage is not proof of implementation. All 41 FR, 15 SC, 20 BR and 47 AS identifiers have task references. SC outcome tests remain future acceptance evidence, not achieved outcomes.

| Requirement key | Has task? | Task IDs (excluding T040) |
|---|---|---|
| FR-001 | Yes | T011, T012, T025 |
| FR-002 | Yes | T004, T005, T006 |
| FR-003 | Yes | T019, T021 |
| FR-004 | Yes | T017, T019, T021 |
| FR-005 | Yes | T017, T019, T021 |
| FR-006 | Yes | T011, T017, T019, T021 |
| FR-007 | Yes | T017, T019, T021 |
| FR-008 | Yes | T017, T019, T021 |
| FR-009 | Yes | T017, T019, T021 |
| FR-010 | Yes | T019, T021, T022 |
| FR-011 | Yes | T018, T020, T021, T022 |
| FR-012 | Yes | T023, T025, T027 |
| FR-013 | Yes | T023, T025, T027 |
| FR-014 | Yes | T023, T025, T027 |
| FR-015 | Yes | T023, T025, T027 |
| FR-016 | Yes | T023, T025, T026, T027 |
| FR-017 | Yes | T023, T024, T026, T027 |
| FR-018 | Yes | T017, T019, T023, T026, T027 |
| FR-019 | Yes | T020, T023, T026 |
| FR-020 | Yes | T016, T028, T030 |
| FR-021 | Yes | T016, T028, T030 |
| FR-022 | Yes | T016, T028, T029 |
| FR-023 | Yes | T016, T028, T029, T034 |
| FR-024 | Yes | T002, T008, T009, T012, T018, T021, T024, T026, T028, T029, T032 |
| FR-025 | Yes | T028, T030 |
| FR-026 | Yes | T016, T028, T031 |
| FR-027 | Yes | T016, T028, T030, T031 |
| FR-028 | Yes | T003, T014, T025, T028, T031, T033 |
| FR-029 | Yes | T024, T026, T033 |
| FR-030 | Yes | T018, T021, T022, T033 |
| FR-031 | Yes | T022, T027, T033 |
| FR-032 | Yes | T004, T005, T039 |
| FR-033 | Yes | T002, T006, T007, T008, T009, T010, T015, T032, T035, T039 |
| FR-034 | Yes | T011, T012, T037, T039 |
| FR-035 | Yes | T006, T007, T011, T012, T037, T039 |
| FR-036 | Yes | T002, T009, T010, T037, T039 |
| FR-037 | Yes | T006, T007, T008, T009, T010, T037, T038, T039 |
| FR-038 | Yes | T009, T013, T014, T032, T037, T039 |
| FR-039 | Yes | T001, T003, T009, T015, T035, T036, T037, T038, T039 |
| FR-040 | Yes | T035 |
| FR-041 | Yes | T018, T021, T024, T026, T032 |
| SC-001 | Yes | T033 |
| SC-002 | Yes | T033 |
| SC-003 | Yes | T033 |
| SC-004 | Yes | T033 |
| SC-005 | Yes | T033 |
| SC-006 | Yes | T028, T033 |
| SC-007 | Yes | T028, T033 |
| SC-008 | Yes | T033 |
| SC-009 | Yes | T004, T033, T037, T039 |
| SC-010 | Yes | T033, T037, T039 |
| SC-011 | Yes | T033, T037, T039 |
| SC-012 | Yes | T013, T033, T037, T039 |
| SC-013 | Yes | T033 |
| SC-014 | Yes | T033 |
| SC-015 | Yes | T033 |
| BR-001 | Yes | T012 |
| BR-002 | Yes | T019 |
| BR-003 | Yes | T012, T019 |
| BR-004 | Yes | T019 |
| BR-005 | Yes | T019 |
| BR-006 | Yes | T023 |
| BR-007 | Yes | T019 |
| BR-008 | Yes | T026 |
| BR-009 | Yes | T026 |
| BR-010 | Yes | T029 |
| BR-011 | Yes | T031 |
| BR-012 | Yes | T003, T031 |
| BR-013 | Yes | T029 |
| BR-014 | Yes | T022, T027 |
| BR-015 | Yes | T004, T005 |
| BR-016 | Yes | T010 |
| BR-017 | Yes | T010 |
| BR-018 | Yes | T013, T014 |
| BR-019 | Yes | T003, T035, T036, T038 |
| BR-020 | Yes | T035 |
| AS-001 | Yes | T011 |
| AS-002 | Yes | T022 |
| AS-003 | Yes | T017 |
| AS-004 | Yes | T017 |
| AS-005 | Yes | T017 |
| AS-006 | Yes | T017 |
| AS-007 | Yes | T017, T022 |
| AS-008 | Yes | T018, T020, T022 |
| AS-009 | Yes | T018, T022 |
| AS-010 | Yes | T023, T027 |
| AS-011 | Yes | T023, T025, T027 |
| AS-012 | Yes | T023, T025, T027 |
| AS-013 | Yes | T023, T024, T025, T027 |
| AS-014 | Yes | T023, T025, T027 |
| AS-015 | Yes | T023, T025, T027 |
| AS-016 | Yes | T023, T027 |
| AS-017 | Yes | T023, T027 |
| AS-018 | Yes | T023, T027 |
| AS-019 | Yes | T028, T029 |
| AS-020 | Yes | T028, T030 |
| AS-021 | Yes | T028, T031 |
| AS-022 | Yes | T028, T030, T031 |
| AS-023 | Yes | T028, T029, T031, T032 |
| AS-024 | Yes | T028, T031 |
| AS-025 | Yes | T017 |
| AS-026 | Yes | T011 |
| AS-027 | Yes | T007, T011 |
| AS-028 | Yes | T011 |
| AS-029 | Yes | T011, T023 |
| AS-030 | Yes | T028, T031 |
| AS-031 | Yes | T004, T005, T037 |
| AS-032 | Yes | T009, T037, T039 |
| AS-033 | Yes | T009, T037, T039 |
| AS-034 | Yes | T007, T009, T037, T039 |
| AS-035 | Yes | T009, T015, T036, T037, T039 |
| AS-036 | Yes | T009, T013, T014, T037, T039 |
| AS-037 | Yes | T008, T009, T013, T014, T032, T037, T039 |
| AS-038 | Yes | T009, T013, T014, T037, T039 |
| AS-039 | Yes | T002, T008, T009, T032, T037, T039 |
| AS-040 | Yes | T037 |
| AS-041 | Yes | T017 |
| AS-042 | Yes | T017 |
| AS-043 | Yes | T023 |
| AS-044 | Yes | T024 |
| AS-045 | Yes | T018, T020 |
| AS-046 | Yes | T024 |
| AS-047 | Yes | T034 |

## Constrained-Field Coverage

The 48 explicitly modeled fields have exact canonical `data-model.md` Entity.field citations in implementing tasks. Identically named fields on different entities remain distinct. Read-only/nullable schema values are not treated as permission or as exemption from service validation. No missing/unresolved citation or contradictory task constraint was found.

| Field | Canonical location | Implementing task(s) | Result |
|---|---|---|---|
| `LED Historical Demand Dataset.dataset_version` | data-model.md:L23 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.company` | data-model.md:L24 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.synthetic_customer` | data-model.md:L25 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.start_date` | data-model.md:L26 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.end_date` | data-model.md:L27 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.seed` | data-model.md:L28 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.generator_version` | data-model.md:L29 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.scope_json` | data-model.md:L30 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.config_sha256` | data-model.md:L31 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.manifest_sha256` | data-model.md:L32 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.manifest_merkle_root` | data-model.md:L33 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.registration_authorization_ref` | data-model.md:L34 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.authorized_cutoff` | data-model.md:L35 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.cutoff_authorization_ref` | data-model.md:L36 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.verified_through` | data-model.md:L37 | T006, T012 | Covered / consistent |
| `LED Historical Demand Dataset.import_generation` | data-model.md:L38 | T006 | Covered / consistent |
| `LED Historical Demand Dataset.certified_prefix_sha256` | data-model.md:L39 | T006 | Covered / consistent |
| `LED Historical Day Evidence.dataset` | data-model.md:L49 | T007 | Covered / consistent |
| `LED Historical Day Evidence.demand_date` | data-model.md:L50 | T007 | Covered / consistent |
| `LED Historical Day Evidence.historical_order_id` | data-model.md:L51 | T007 | Covered / consistent |
| `LED Historical Day Evidence.sales_order` | data-model.md:L52 | T007, T012 | Covered / consistent |
| `LED Historical Day Evidence.expected_day_sha256` | data-model.md:L53 | T007 | Covered / consistent |
| `LED Historical Day Evidence.manifest_leaf_sha256` | data-model.md:L54 | T007 | Covered / consistent |
| `LED Historical Day Evidence.actual_day_sha256` | data-model.md:L55 | T007 | Covered / consistent |
| `LED Historical Day Evidence.order_payload_sha256` | data-model.md:L56 | T007, T012 | Covered / consistent |
| `LED Historical Day Evidence.actual_totals_json` | data-model.md:L57 | T007 | Covered / consistent |
| `LED Historical Day Evidence.verified_at` | data-model.md:L58 | T007 | Covered / consistent |
| `Sales Order.custom_led_demand_dataset_ref` | data-model.md:L70 | T008 | Covered / consistent |
| `Sales Order.custom_led_historical_order_id` | data-model.md:L71 | T008 | Covered / consistent |
| `LED Forecast Evaluation.company` | data-model.md:L91 | T020 | Covered / consistent |
| `LED Forecast Evaluation.dataset` | data-model.md:L92 | T020 | Covered / consistent |
| `LED Forecast Evaluation.range_start` | data-model.md:L93 | T020 | Covered / consistent |
| `LED Forecast Evaluation.range_end` | data-model.md:L93 | T020 | Covered / consistent |
| `LED Forecast Evaluation.horizon` | data-model.md:L94 | T020 | Covered / consistent |
| `LED Forecast Evaluation.methods_json` | data-model.md:L95 | T020 | Covered / consistent |
| `LED Forecast Evaluation.fingerprint` | data-model.md:L96 | T020 | Covered / consistent |
| `LED Forecast Evaluation.result_json` | data-model.md:L97 | T020 | Covered / consistent |
| `LED Forecast Version.requested_from` | data-model.md:L107 | T016 | Covered / consistent |
| `LED Forecast Version.requested_to` | data-model.md:L107 | T016 | Covered / consistent |
| `LED Forecast Version.dataset` | data-model.md:L108 | T016 | Covered / consistent |
| `LED Forecast Version.related_evaluation` | data-model.md:L109 | T016 | Covered / consistent |
| `LED Forecast Version.preview_id` | data-model.md:L110 | T016 | Covered / consistent |
| `LED Forecast Version.provenance_json` | data-model.md:L111 | T016 | Covered / consistent |
| `LED Forecast Version.legacy_seal` | data-model.md:L112 | T016 | Covered / consistent |
| `LED Forecast Version.approved_by` | data-model.md:L113 | T016 | Covered / consistent |
| `LED Forecast Version.approved_at` | data-model.md:L113 | T016 | Covered / consistent |
| `LED Forecast Version.fallback_ack_by` | data-model.md:L114 | T016 | Covered / consistent |
| `LED Forecast Version.fallback_ack_at` | data-model.md:L114 | T016 | Covered / consistent |

## Constitution alignment and task ordering

- Principle I: preserves business-approved methods, optional evaluations, native baseline and narrow historical exception; K01 explicitly flags the compatibility restriction for owner review.
- Principle II: native SO lifecycle remains authoritative, with no core/ledger/status manipulation; native side effects remain runtime gate R01.
- Principle III: same-source stock-UOM observations, zero-versus-missing, source/target hashes, no staged leakage, locked certification/Save and invalid-history Needs Review are explicit.
- Principle IV: Business Approval only is granted. Design, implementation, exact-site test writes, pilot, target migration and full import decisions stay separate; all 36 reviewer items and all 40 tasks remain unchecked. No broad Selling permissions/source bypass.
- Principle V: numerical, permission-negative, lifecycle/concurrency, migration, rollback, operational/native-baseline evidence are mapped; frozen research and approved spec remain unchanged. No runtime outcome is claimed.

**Constitution alignment issues:** no unresolved design-level violation found.  
**Unmapped tasks:** none.  
**Dependency graph:** 40 known task nodes, 93 edges, no cycle/self-reference/unknown dependency. Intentional forward references preserve stable IDs. Valid authoring/execution order:

```text
T001 → T002 → T003 → T004 → T005 → T006 → T007 → T020 → T016 → T008 → T009 → T010 → T011 → T012 → T013 → T014 → T017 → T018 → T019 → T021 → T023 → T024 → T025 → T026 → T028 → T029 → T032 → T015 → T022 → T027 → T030 → T031 → T033 → T034 → T035 → T036 → T037 → T038 → T039 → T040
```

The source-schema chain is T006 → T020 → T016 → T008, with T007 also required by T008. T020's schema/controller definition no longer waits for reader-dependent T018. Test authoring is distinct from execution: T015 waits for protected schemas/controllers/hooks, then T033 executes DB-writing suites on the T002/T003 approved disposable site. Prior test authorization does not authorize T036/T037 pilot, T038 target migration, or T039 full import. T038 contains ordered internal gates so deployment/permission/rollback evidence precedes the separate full-import decision.

## Metrics and verification evidence

| Check | Final result |
|---|---|
| Functional requirements / success criteria | 41 FR + 15 SC = 56/56 with task coverage |
| Supplemental business rules / acceptance scenarios | 20 BR + 47 AS = 67/67 with task coverage |
| Total requirement identifiers | 123/123 covered, excluding T040 |
| Tasks | 40/40 unchecked, IDs T001–T040 stable |
| Dependency graph | 93 edges; acyclic; known nodes only |
| Constrained-field coverage | 48/48 exact implementation citations; no task constraint mismatch found |
| Reviewer design checklist | 36/36 unchecked |
| Unresolved ambiguous/duplicate requirement meanings | 0 detected in this focused correction; approved spec unchanged |
| Unresolved design inconsistencies / critical issues | 0 / 0 detected |
| Mandatory remaining conditions | K01 human compatibility decision; R01/R02/R03 runtime/deployment evidence |
| Final document validation groups | 7 passed, 0 failed, 0 skipped |
| Feature application/runtime suites executed | 0; all unrun, not counted as passing/skipped test cases |
| Tracked application/BPMN/research changes | 0; hash comparison with pre-pass inventory passed |

Commands/evidence for this pass:

1. `git rev-parse --show-toplevel`, `git rev-parse --abbrev-ref HEAD`, `git rev-parse HEAD`, `git status --short --branch`, `git status --porcelain=v1 --untracked-files=all`: repository/branch/status verified below.
2. From Bench, `bench --site lmd.localhost list-apps`: read-only installed versions Frappe 16.56.0, ERPNext 16.54.0, led_planning 0.1.0. An initial `env/bin/bench` lookup failed because that executable path is absent; the installed command succeeded. No migration/posting/test runner was called.
3. `SPECIFY_FEATURE_NO_PERSIST=1 .specify/scripts/bash/check-prerequisites.sh --json --require-spec --require-tasks --include-tasks`: exit 0; active Feature 01 directory and research/data-model/contracts/quickstart/tasks resolved without feature-state mutation.
4. Read-only `rg`/`sed` source review: native paths/symbols and conditional side effects recorded in research.md. Site-configured scripts/rules and actual rollback remain unverified, not inferred absent.
5. `python3 /tmp/check_feature01_design.py`: requirement and exact field citation mapping, task graph/order, reviewer-state and tracked-source hash checks passed; temporary report `/tmp/feature01-design-validation.json`. No dataset generation, fixtures or app import.
6. Final seven named document-check groups in `/tmp/feature01-design-checks.json`: all passed. The initial hygiene probe matched explanatory "NEEDS CLARIFICATION" prose in unchanged requirements.md; corrected the detector for actual unresolved placeholders, with no edit to that checklist. No remaining actual placeholder/unbalanced fence found.
7. `git diff --check`: exit 0 for tracked differences; feature files are already untracked, so their contents were checked directly by the document validator and compared with temporary pre-edit copies. An empty tracked diff is not evidence that no design file changed.

## Exact files changed by this pass

All paths are repository-relative, under specs/001-demand-forecast-evaluation:

- data-model.md
- contracts/feature01-interfaces.md
- checklists/design.md
- plan.md
- research.md
- quickstart.md
- tasks.md
- analysis.md (this requested report)

The approved spec.md and checklists/requirements.md are byte-identical to their pre-pass copies. Tracked app source, BPMN and frozen research are byte-identical to the pre-pass inventory. Helpers and before-copies are temporary files under /tmp, not application implementation or persistent datasets. No commit, push, merge, migration, transaction or full manifest generation occurred.

## Final Git status

Repository: `/workspace/development/lmd-bench/led-manufacturing-erpnext-release`  
Branch: `001-demand-forecast-evaluation`  
HEAD: `d1cd2dc953451f12b64783ba7fe051dd1c3671c6`

The feature tree was already untracked at the start. All ten feature files remain untracked; eight were edited in this pass and two preserved. No tracked modifications/staged changes.

```text
## 001-demand-forecast-evaluation
?? specs/
?? specs/001-demand-forecast-evaluation/analysis.md
?? specs/001-demand-forecast-evaluation/checklists/design.md
?? specs/001-demand-forecast-evaluation/checklists/requirements.md
?? specs/001-demand-forecast-evaluation/contracts/feature01-interfaces.md
?? specs/001-demand-forecast-evaluation/data-model.md
?? specs/001-demand-forecast-evaluation/plan.md
?? specs/001-demand-forecast-evaluation/quickstart.md
?? specs/001-demand-forecast-evaluation/research.md
?? specs/001-demand-forecast-evaluation/spec.md
?? specs/001-demand-forecast-evaluation/tasks.md
```

## Next action and stop point

Submit the corrected full data-model.md, contracts/feature01-interfaces.md and checklists/design.md with plan/tasks/research/quickstart and this report for **final human Design Approval**, including explicit review of K01. No additional speculative remediation or repeat planning workflow is proposed. Implementation, disposable-site writes, pilot, target migration and full import remain unauthorized until their own recorded gates. Stop here; a successful consistency analysis cannot approve the design.
