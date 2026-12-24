# Design Review Checklist: Intelligent Procurement & Cash Flow Planning

**Purpose**: Reviewer-owned review of requirement and design quality before the Technical Design Approval Gate
**Created**: 2026-12-19
**Feature**: [spec.md](../spec.md) · [plan.md](../plan.md)
**Review Ownership**: Only the assigned human reviewer marks an item [x].
**Marker Semantics**: [x] means the reviewer found the criterion satisfied. It does not mean that implementation is complete or that a gate is approved.

## Scope and authority

- [ ] CHK001 Is it unambiguous that proposal approval orders nothing and does not authorize release? [Spec FR-015, FR-016]
- [ ] CHK002 Are all conditions under which a proposal is advisory only listed, with no alternative ordering path? [native-integration.md §2–3]
- [ ] CHK003 Are owner-reported advisor objectives kept separate from the team's solution? [acceptance.md]
- [ ] CHK004 Are existing behavior, proposed behavior and unverified native behavior clearly distinguished? [research.md V1–V11]

## Quantity, delivery and recommendation

- [ ] CHK005 Is the order of minimum, packing and UOM conversion defined, with boundary values? [BR-002, AC-04, AC-05]
- [ ] CHK006 Is it clear what counts as one order when deliveries have different order dates? [BR-011, AC-40]
- [ ] CHK007 Is daily shortage defined so that sufficient total quantity cannot hide an early shortage? [BR-003, S2b]
- [ ] CHK008 Are the five status answers independent, including for partial orders? [FR-015, S1, S3]
- [ ] CHK009 Is the ranking complete, repeatable and free of hidden weights? [BR-004, AC-10]
- [ ] CHK010 Are missing lead time, minimum, packing and history always labelled and never guessed? [FR-008, AC-12, AC-13]
- [ ] CHK011 Is it clear when a quoted price applies to a different quantity, and who resolves several prices? [AC-41]

## Lifecycle, freshness and concurrency

- [ ] CHK012 Are all state changes, their actors and their refusals defined? [contracts/procurement-planning.md]
- [ ] CHK013 Is the same-day rule between planner, officer and manager workable in daily use? [BR-006, AC-46]
- [ ] CHK014 Is the result of two managers approving at once defined? [BR-007, AC-17, AC-52]
- [ ] CHK015 Is the effect of a source change after approval defined, including a blocked supplier? [AC-16, AC-44]
- [ ] CHK016 Is replacement after partial purchasing defined without losing or doubling quantity? [BR-013, BR-014, S10, S12, AC-48]

## Native lineage and money

- [ ] CHK017 Is every native link based on a document reference rather than similar data? [BR-008, AC-25]
- [ ] CHK018 Can each amount be in only one category at any time? [native-integration.md §4]
- [ ] CHK019 Are planned, paid and allocated advances separate? [BR-012, BR-015, S11, S13, AC-49]
- [ ] CHK020 Are invoice schedule rules complete for rows above, equal to and below the balance? [S9]
- [ ] CHK021 Are the four future-cash totals defined across freshness and release compatibility, with Paid and Unresolved outside them? [BR-010, S8, S14, AC-50]
- [ ] CHK022 Are tax, rounding and unresolved amounts shown instead of absorbed? [contracts/procurement-planning.md]

## Permissions and data protection

- [ ] CHK023 Is each grant limited to its purpose, including Company-scoped supplier rules and attachment access? [contracts/permissions.md, AC-47]
- [ ] CHK024 Are the four narrow internal reads acceptable? [contracts/permissions.md]
- [ ] CHK025 Can no total, difference, warning or error reveal an amount the user may not see? [AC-45, AC-51]
- [ ] CHK026 Is self-approval impossible for every role, including administrators? [AC-20]

## Interface

- [ ] CHK027 Does each element of the three views serve a decision of its user? [plan.md, Page design]
- [ ] CHK028 Are the entry route, main action and "nothing ordered" message defined for each role? [FR-023, FR-024]

Apply the project [UI/UX Definition of Done](../../../docs/project-context/UI_UX_REVIEW.md).

## Delivery and recovery

- [ ] CHK029 Are migration, rollback and the need to re-qualify release acceptable? [data-model.md, research.md]
- [ ] CHK030 Does the isolated site design protect existing sites and prevent accidental release? [quickstart.md]
- [ ] CHK031 Are workload sizes and limits realistic, without an unproven performance promise? [quickstart.md §4]
- [ ] CHK032 Is every requirement and rule linked to a task and a test? [traceability.md]

## Notes

- Record findings next to the item.
- Leave items unchecked until the reviewer has assessed them.
- `checklists/requirements.md` is the author's own specification check and has a separate purpose.
