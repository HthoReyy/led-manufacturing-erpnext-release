# Technical Design Checklist: LED Planning Experience & Operational Dashboard

**Purpose.** Reviewer-owned design and requirements-quality review before implementation.  
**Created.** 2026-12-05 UTC  
**Feature.** [Business requirements](../spec.md) · [Technical plan](../plan.md)  
**Review ownership.** Only the human reviewer marks an item complete. A mark records a quality judgment about the design, with approval and implementation evidence recorded separately.

## Scope and business decisions

- [ ] CHK001 Are the actors, decisions and independently demonstrable outputs of Phases A–C explicit? [Completeness, Spec AS-001–AS-016]
- [ ] CHK002 Are the eight KPI boundaries and optional exclusions traceable to the owner-approved scope? [Consistency, Spec BR-001–BR-008]
- [ ] CHK003 Are the unchanged approval, stock and native MR Draft handoff responsibilities stated wherever a workflow appears? [Consistency, Spec FR-008, FR-021]
- [ ] CHK004 Are actual Production Control evidence and hypothetical scenarios separated in both requirements and proposed layout? [Clarity, Spec FR-016, AS-015]

## Rules, safety and evidence

- [ ] CHK005 Are default, explicit, stale, ambiguous and incompatible run selections defined with exact Company, workflow, warehouse and date scope? [Clarity, Spec FR-004, BR-008]
- [ ] CHK006 Are the calculation grain, row/document identity, units, precision, effective dates and deduplication rules defined for all eight projections? [Completeness, Spec FR-005, BR-001–BR-008]
- [ ] CHK007 Are the permission intersection and field/source checks specified before totals, links and direct-list access, including partial pooled-run scope? [Coverage, Spec FR-006, SC-003]
- [ ] CHK008 Are zero, empty, missing, restricted, capped, loading and failed states unambiguous, including a failed deferred section? [Coverage, Spec FR-007, SC-004]
- [ ] CHK009 Are current native status, Claim state, planning coverage, firm supply and actual stock described with separate date and source evidence? [Consistency, Spec FR-008, BR-005–BR-007]
- [ ] CHK010 Are the validation evidence, native baseline preservation, held-back test mutations, release authority and rollback boundary specified? [Measurability, Spec FR-021, SC-005, SC-007]

## UI/UX design and navigation

- [ ] CHK011 Are hierarchy, one primary action, native controls, status, charts/tables and disclosures specified on all ten wireframes? [Completeness, Spec FR-011–FR-020]
- [ ] CHK012 Are the three-click entry paths, MTS shortcut, compatible context, fallback scope selection and existing confirmation boundaries explicit? [Clarity, Spec FR-001–FR-002, FR-009–FR-010]
- [ ] CHK013 Are desktop and laptop widths, keyboard focus, table scrolling and accessible chart detail verifiable under the project UX rules? [Measurability, Spec FR-019–FR-020, SC-006]
- [ ] CHK014 Are refresh correctness, stale response handling, bounded paging and first-actionable-summary evidence specified without claiming unrun results? [Coverage, Spec FR-020, SC-006]

## Notes

See the [project UI/UX Definition of Done](../../../docs/project-context/UI_UX_REVIEW.md), [wireframes](../wireframes.md), [dashboard contract](../contracts/planning-dashboard.md), and [verification guide](../quickstart.md). The author-maintained requirements checklist has separate ownership.
