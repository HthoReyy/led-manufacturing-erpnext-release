# Scope review of convergence tasks T044 to T052

**Question from the owner**: were T044 to T052 inside the scope that was already authorized?

**Method**: each task in [tasks.md](tasks.md) is compared with the requirement, rule or criterion it cites in the approved [spec.md](spec.md) and [acceptance.md](acceptance.md), and with the correction recorded in [verification.md](verification.md).

| Task | Approved basis | What it corrected | New business behavior? |
|---|---|---|---|
| T044 | FR-018, BR-015, AC-27 to AC-30 | Advance history and current allocation were mixed, which gave false differences | No. BR-015 already separates them |
| T045 | FR-021, FR-022, AC-45 | Financial reads could reach another Company; totals were shown with a missing part | No. Enforces approved rights |
| T046 | FR-020, BR-014 | A draft request was trusted without checking its current row; receipt and invoice links were missing | No |
| T047 | Constitution I and V | Document references, and the process model hidden by the ignore rule | No. Documents only |
| T048 | T030, T031, V1 to V4 | Repeats release qualification and native purchasing on unused obligations | No. Verification only |
| T049 | FR-013, BR-006, AC-19 | Tests a source change during approval and a newer overlapping forecast; adds the forecast check | No for the approval check. The forecast check added one interpretation, see below |
| T050 | FR-008, FR-022, AC-47 | The uploader of private supplier evidence kept access after losing the Company | No. Enforces approved rights. It is the only task that extends a native record type: `hooks.py` adds a permission check, a validation and a class extension for File. They act only on files attached to a supplier order rule; other files keep native behavior |
| T051 | FR-013, BR-014, AC-48 | Own purchases were replayed on the selected dates only, which gave false changes | No |
| T052 | FR-003, FR-023, AC-38 | Opening a known plan first read every stored plan | No. Navigation only |

## Result

- All nine tasks trace to approved requirements. They are convergence tasks inside Feature 005, not new features. None changes a Feature 003 file, ERPNext, Frappe or frozen research.
- **One interpretation needed the owner.** T049 accepted a plan calculated later on an earlier Approved forecast as the planner's choice, without asking. Decision 2 of 2026-12-19 confirms coexisting versions and requires an explicit choice when they conflict. T054 adds that choice.
- **One result needed the owner.** T049 showed that a change saved during an approval was not refused. Decision 1 requires a correction. T053 adds it.

Both decisions are in [owner-decision-ac52.md](owner-decision-ac52.md).
