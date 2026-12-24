# Feature 004 consolidated technical design review

2026-12-17 UTC · Branch `004-intelligent-forecast-planning` · Worktree `/workspace/development/lmd-bench/feature004-specification` · Accepted parent `565f412e149606a9dfe158fcd3cf59d3421b4e68`.

**Planning-stage review.** Technical design subsequently approved in the [owner authorization](technical-approval.md), attachment `829babbf-91c6-4270-8643-9aa4aaffa8db/Pasted text.txt`. Owner authorization: “Feature 004 — Business Approval and Technical Planning”, attachment `980bb2f3-257b-4091-8320-0b06a6c3a488/Pasted text.txt`, preserved exactly in [business-approval.md](business-approval.md). No application implementation or runtime verification has occurred. No additional business decision remains unresolved; the proposed architecture as a whole needs owner design approval.

## Design and deliverable map

| Deliverable | Result / review location |
|---|---|
| Approved clarified specification | [spec.md](spec.md): P1–P3 approved; changed Item scope is historical advice only, compatible-evaluation/manual choice, no unavailable-advice generation gate; ties are administrative ordering; historical explicit-date tightening deliberate |
| Architecture / exact affected files | [plan.md](plan.md): existing engines unchanged, one pure policy module; existing services/adapters/pages and Version view; no new service abstraction/DocType/dashboard |
| Data model | [data-model.md](data-model.md):15 canonical JSON-field identities; no database schema changes |
| API/lifecycle | [contracts](contracts/forecast-planning.md): additive profile, page and selection_mode args; signed semantic selection; backward legacy reads/tokens/retries; authorized decision-view endpoint |
| Recommendation policy | [research.md](research.md), plan: recompute common retained pairs, versioned deterministic Decimal policy, no recovered failed cohorts, per-Item winners, disclosed ties |
| Dates/profile | Existing date-pair API reused; future-only previews/first Save; <=366 from certified origin; exact N/G historical evaluator support, no nearest-profile links |
| Version confidentiality/compatibility | Signed compact choice/policy/digest; first Save rederives summary, encrypts fixed4096-byte envelope in existing evaluation_reference. All new modes equally padded. Legacy560 payload/outer schema1/CORE/algorithm remain; no plaintext private metadata or new historical evaluation-access prerequisite |
| UX/integration | [business-design.md](business-design.md), plan: explicit manual/recommended choices, advisory-only changed scope, native dates, requested/full durations, paged detail; same MM/MTS/MRP daily semantics and release boundaries |
| Migration/rollback | No schema migration, backfill, historic re-sealing or permission change. Test old/new decode; old server downgrade after new envelope writes unsupported without retained decoder; use forward fix rather than changing approved records |
| Implementation tasks | [tasks.md](tasks.md):33 unchecked tasks; US1=7, US2=6, US3=5, US4=5;10 shared/governance/verification tasks; logic/UI/verification/no-migration responsibilities separated |
| Acceptance/test map | [traceability.md](traceability.md):20 approved acceptance cases, all FR/BR/SC covered, proposed test names and test-suite paths |
| Verification/workload | [quickstart.md](quickstart.md): actual40 generation+16 evaluation configurations,3 samples each, measured timing/CPU/memory/rows/period/failure reports. No SLA or Feature003 optimization |
| Reviewer decisions | [design-review checklist](checklists/design-review.md):24 unchecked items reserved for human reviewer; built-in spec quality remains16/16 |

## Spec Kit Analyze report

Installed workflows executed in order: Plan → Checklist → Tasks → Analyze, version1.4.5, Constitution2.0.0. Plan setup resolved the project override. Checklist and task setup resolved composed templates. Final Analyze used `check-prerequisites.sh --json --require-spec --require-tasks --include-tasks` once and read-only cross-artifact inspection. No extension hooks exist. Analyze did not modify spec/plan/tasks/data-model or other analyzed inputs; this file transcribes its output as the requested consolidated report, not remediation.

| ID | Category | Severity | Location | Summary | Action |
|---|---|---|---|---|---|
| — | All detection passes | None | spec.md / plan.md / tasks.md / data-model.md / contracts | No unresolved duplication, ambiguity, underspecification, coverage, constraint or Constitution conflict found in the proposed design | Owner technical review |

Coverage denominator is16 functional requirements+6 buildable success criteria=22. Business rules and constrained fields are checked separately, not counted again in this denominator.

| Requirement | Has task? | Task IDs |
|---|---|---|
| FR-001 | Yes | T004, T006, T007, T009, T029 |
| FR-002 | Yes | T004, T006, T007, T021, T029 |
| FR-003 | Yes | T004, T006, T009, T029 |
| FR-004 | Yes | T004, T006, T007, T009, T010, T029 |
| FR-005 | Yes | T011, T012, T013, T014, T015, T016, T029, T030, T031 |
| FR-006 | Yes | T011, T012, T013, T014, T015, T016, T029, T030 |
| FR-007 | Yes | T005, T007, T011, T012, T013, T014, T015, T016, T025, T029, T030, T031 |
| FR-008 | Yes | T017, T018, T019, T020, T029 |
| FR-009 | Yes | T017, T018, T019, T020, T021, T029, T031 |
| FR-010 | Yes | T017, T018, T019, T021, T026, T027, T028, T029, T031 |
| FR-011 | Yes | T005, T007, T008, T009, T017, T027, T028, T029 |
| FR-012 | Yes | T005, T007, T008, T011, T012, T014, T015, T029 |
| FR-013 | Yes | T018, T019, T020, T022, T023, T024, T029, T030 |
| FR-014 | Yes | T002, T003, T011, T012, T013, T018, T022, T023, T024, T025, T029, T030, T032 |
| FR-015 | Yes | T001, T002, T003, T022, T023, T024, T025, T026, T027, T028, T029, T030, T031, T032, T033 |
| FR-016 | Yes | T008, T009, T010, T014, T015, T016, T019, T020, T024, T026, T029, T030, T031 |
| SC-001 | Yes | T029 |
| SC-002 | Yes | T027, T028, T029 |
| SC-003 | Yes | T030 |
| SC-004 | Yes | T030 |
| SC-005 | Yes | T027, T028, T029, T030 |
| SC-006 | Yes | T001, T002, T003, T027, T028, T029, T030, T032, T033 |

Constrained-field coverage:

| Canonical field(s) in data-model.md | Implementing task | Consistency |
|---|---|---|
| Recommendation.policy, Recommendation.items, Recommendation.digest | T006 | Covered; policy implementation cites all three |
| EvaluationProfile.period_mode, EvaluationProfile.target_days, EvaluationProfile.gap_days, EvaluationProfile.range, SeriesPage.page | T007 | Covered; existing modes retained |
| ForecastRange.from_to | T018 | Covered; fresh vs already-successful retry separated |
| Selection.mode, Selection.evaluation, Selection.policy, Selection.recommendation_digest, Selection.summary, VersionDecision.evaluation_reference | T012 | Covered; no contradictory task constraints |

Constitution alignment issues: none identified at design level. Unmapped tasks: none; governance/evidence tasks map to FR015/SC006. No unresolved field aliases or task-order contradictions found. Requirements coverage22/22=100%; business-rule coverage6/6; field coverage15/15; acceptance-case coverage20/20. Tasks33, ambiguity0, duplication0, critical0, high0, medium0, low0. These are design-review findings, not application correctness, production qualification or human approval.

## Verification actually performed in this planning turn

Source/Git/context checks, installed workflow/template setup and document/preservation validation only. `python specs/004-intelligent-forecast-planning/checklists/validate-documents.py` passed32 checks with0 failures; [planning-validation.json](planning-validation.json) records outcomes. It confirms parent/context, Feature003/main identities and original dirty-state preservation, unchanged map/configurations, no application changes, all task/field references, current business authorization and pending technical gate. The validator was adapted from specification stage; an initial field check incorrectly counted the `Entity.field` table header as a constraint. Excluding that header corrected the verifier, not product artifacts. Historical21-check specification-stage results remain in validation.json/verification.md.

Main remains on its original branch with pre-existing governance/doc changes; accepted Feature003 remains clean at its exact pin. No core/frozen/certified/source-evidence writes, site queries/writes, migrations, operational enablement, commits, pushes or merges. Installed DB app versions were not queried; source Frappe16.56.0/ERPNext16.54.0 and Bench Python3.14 executable were inspected. Full AS-IS audit was reused rather than repeated.

Not executed: application unit/JS/browser/integration/permission/consumer tests, long-horizon benchmarks and production qualification. Planned integration writes require separate exact-site authorization and isolation; implementation is also still prohibited pending design approval. Deferred Feature003 measured debt stays in technical-debt.md unchanged.

## Owner gate and next action

Approve or request revisions to this technical design, including schema-free encrypted choice lineage, pure recommendation policy and additive exact-profile/range contracts. No material new business decision is awaiting clarification. Only after technical approval may implementation proceed; separate isolated-site permission is still needed for write integration tests. Do not mark reviewer-owned checklist items approved automatically.

Stop required by the owner's section8 and Constitution workflow step6: “work MUST stop at this gate until approval is recorded.” No implementation command is run or implicitly authorized here.

## Analyzed input identities

- `spec.md`: `24d4712042a7e1a58e30d7787ad0e070504031a1636cdaf8b0344fdcaf4a51b2`
- `plan.md`: `14182f827b45a4552cf181702cd7360ce09c837a1e53282830b278fdc0157bc0`
- `tasks.md`: `660dedf8864b242ba113d78c19424631040407144b45ebba4aaba3a008a535f5`
- `data-model.md`: `806da13b7584e7a802a45b43ea08f0bd5d82f871507a2cdaba13b3e9efa13197`
- `traceability.md`: `6bf6abeb0a57d63703fc753814df9a94352c6c6cd69d2fdb8d142f25a5a89481`
- `contracts/forecast-planning.md`: `307c0700172430123e0f6281d933cdd463fcacacb69f4fac19b3db96de5b1faf`
- `research.md`: `430f7b25fffa80b25d3314cefedf1bc74c919e9db2074deeb7ac246caf707548`
- `quickstart.md`: `249ad7ec9c370b0ef8c05b961a432b07bd63b2e4ead44c769310309571c1b048`

## Implementation handoff

The approved design is implemented and verified. See [completion-report.md](completion-report.md), [acceptance-results.md](acceptance-results.md) and [technical-approval.md](technical-approval.md). The 33 tasks are complete, and the human acceptance decision remains with the owner.
