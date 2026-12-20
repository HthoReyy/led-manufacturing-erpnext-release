# Traceability

Companion to [spec.md](spec.md), [acceptance.md](acceptance.md) and [tasks.md](tasks.md). Derived from the citations in tasks.md. Execution results and remaining gaps are recorded in [verification.md](verification.md).

Tests are in `custom_apps/led_planning/led_planning/tests/`:

| Short name | File |
|---|---|
| engine | `test_procurement_engine.py` |
| sources | `test_procurement_sources.py` |
| proposal | `test_procurement_proposal.py` |
| guard | `test_decision_guard.py` |
| payment | `test_payment_projection.py` |
| page | `test_procurement_planning_ui.js` |
| site tasks | `feature005_site_suite.py`, run in the phases of [quickstart.md](quickstart.md) |

## Functional requirements and business rules

| ID | Implementation | Site-free tests | Site tasks |
|---|---|---|---|
| FR-001 | T010, T011 | engine, proposal | T029 |
| FR-002 | T010, T011 | engine, proposal | T029 |
| FR-003 | T011, T012, T054 | page, proposal | T029, T056 |
| FR-004 | T010, T011 | engine, proposal | T029 |
| FR-005 | T014, T016 | engine, proposal | T029 |
| FR-006 | T014 | engine | T029 |
| FR-007 | T014, T017 | engine, page | T029 |
| FR-008 | T005, T015, T016, T017, T039 | page, proposal, sources | T029 |
| FR-009 | T014, T017 | engine, page | T029 |
| FR-010 | T015, T017 | page, sources | T029 |
| FR-011 | T004, T016, T019 | proposal | T029 |
| FR-012 | T004, T019, T020 | page, proposal | T029 |
| FR-013 | T011, T019, T020, T053 | page, proposal, guard | T029, T056 |
| FR-014 | T019, T053 | proposal | T029, T043, T056 |
| FR-015 | T014, T017, T020 | engine, page | T029, T030 |
| FR-016 | T006, T019 | proposal | T028, T029, T034 |
| FR-017 | T024, T026, T027, T042 | page, payment, proposal | T032, T033 |
| FR-018 | T024, T025, T041 | payment, sources | T032 |
| FR-019 | T024, T027 | page, payment | T032 |
| FR-020 | T022, T040 | proposal | T031, T032 |
| FR-021 | T025, T026 | payment, proposal, sources | T032, T033 |
| FR-022 | T006, T007, T011, T026, T039 | proposal, sources | T029, T043 |
| FR-023 | T012, T017, T027 | page | T029 |
| FR-024 | T017, T020, T027 | page | T029 |
| BR-001 | T010, T054 | engine, proposal | T029, T056 |
| BR-002 | T014 | engine, proposal | T029 |
| BR-003 | T014 | engine | T029 |
| BR-004 | T014 | engine | T029 |
| BR-005 | T014, T015 | engine, sources | T029 |
| BR-006 | T011, T019, T053 | proposal, guard | T029, T030, T056 |
| BR-007 | T019, T053 | proposal | T029, T056 |
| BR-008 | T022 | proposal | T031 |
| BR-009 | T024, T025 | payment, sources | T032 |
| BR-010 | T024, T026 | payment, proposal | T032 |
| BR-011 | T005, T014 | engine | T029, T031 |
| BR-012 | T016, T024 | payment, proposal | T032 |
| BR-013 | T022, T024 | payment, proposal | T031 |
| BR-014 | T040 | engine, proposal | T031 |
| BR-015 | T041 | payment, sources | T032 |

## Success criteria

| ID | Site-free tests | Site tasks | Other evidence |
|---|---|---|---|
| SC-001 | engine | T029 | T037 |
| SC-002 | – | T029 | T037 |
| SC-003 | engine, payment | T032 | T037 |
| SC-004 | engine | T029 | T037 |
| SC-005 | payment | T032 | T037 |
| SC-006 | – | T029, T034 | T001, T036, T037 |
| SC-007 | page | T029 | T037 |

## Acceptance cases

| Case | Site-free tests | Site tasks |
|---|---|---|
| AC-01 | engine, proposal | T029 |
| AC-02 | engine | T029 |
| AC-03 | engine | T029 |
| AC-04 | engine | T029 |
| AC-05 | engine | T029 |
| AC-06 | engine | T029 |
| AC-07 | engine | T029 |
| AC-08 | engine, sources | T029 |
| AC-09 | engine | T029 |
| AC-10 | engine | T029 |
| AC-11 | engine | T029 |
| AC-12 | sources | T029 |
| AC-13 | sources | T029 |
| AC-14 | page, proposal | T029 |
| AC-15 | page, proposal | T029, T056 (phase `protected`) |
| AC-16 | proposal | T029, T018 (phase `closure`) |
| AC-17 | proposal | T029 |
| AC-18 | proposal | T029, T043 (phase `closure`) |
| AC-19 | engine, proposal, page | T029, T018 (phase `closure`), T056 (phase `protected`) |
| AC-20 | proposal | T029 |
| AC-21 | proposal | T029, T018 (phases `closure`, `b`) |
| AC-22 | page, proposal | T029 |
| AC-23 | engine | T029 |
| AC-24 | proposal | T031 |
| AC-25 | proposal, sources | T032 |
| AC-26 | proposal | T031 |
| AC-27 | payment | T032 |
| AC-28 | payment | T032 |
| AC-29 | payment | T032 |
| AC-30 | payment, sources | T032 |
| AC-31 | page, payment | T032 |
| AC-32 | page, payment | T032 |
| AC-33 | payment, sources | T032 |
| AC-34 | proposal | T029 |
| AC-35 | proposal | T029, T008 (`access-replay.py`) |
| AC-36 | proposal | T028, T034 |
| AC-37 | – | T034 |
| AC-38 | page | T029 |
| AC-39 | engine, page | T029 |
| AC-40 | engine | T029 |
| AC-41 | proposal, sources | T029 |
| AC-42 | payment, proposal | T031 |
| AC-43 | payment | T032 |
| AC-44 | proposal | T031 |
| AC-45 | proposal | T029 |
| AC-46 | proposal | T029 |
| AC-47 | proposal, sources | T029, T039 |
| AC-48 | engine, proposal | T031, T040 |
| AC-49 | payment, sources | T032, T041 |
| AC-50 | payment, page | T032, T042 |
| AC-51 | proposal, sources | T029, T032, T043 |
| AC-52 | proposal, guard | T029, T043, T049, T056 (phases `closure`, `protected`) |

## Design decisions and open runtime facts

| Source | Where used |
|---|---|
| R1, R10 | T011, T019 |
| R2, R3, R11 | T004, T005, T016 |
| R4, R5 | T021, T022 |
| R6, R15, R17 | T018, T019, T029, T043, T053, T054, T056 |
| R16 | T008 |
| R7, R8, R9 | T023 to T026 |
| V9, V11 | T029 |
| V4, V10 | T030 |
| V1 to V3 | T031 |
| V5 to V8 | T032 |
