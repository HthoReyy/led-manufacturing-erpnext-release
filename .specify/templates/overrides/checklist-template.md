# [CHECKLIST TYPE] Checklist: [FEATURE NAME]

**Purpose**: Reviewer-owned requirements-quality review for an explicitly authorized feature
**Created**: [DATE]
**Feature**: [Link to approved-scope feature specification]
**Review Ownership**: Only the assigned human reviewer marks an item [x].
**Marker Semantics**: [x] means the reviewer found the requirement-quality criterion satisfied;
it does not mean implementation is complete or that a business/design gate is approved.

> Do not generate feature checklists during initial project setup.

## Scope and Business Decisions

- [ ] CHK001 Does the specification define the business problem, actor, trigger, and decision?
- [ ] CHK002 Are approved scope and explicit exclusions traceable to owner decisions?
- [ ] CHK003 Does the specification distinguish AS-IS evidence, assumptions, proposed behavior, and limitations?
- [ ] CHK004 Are upstream/downstream impacts and the native ERPNext handoff defined?

## Rules, Safety, and Evidence

- [ ] CHK005 Are quantity, UOM, precision, dates, and boundary cases specified for relevant numerical rules?
- [ ] CHK006 Do requirements define how double counting of demand, stock, shared components, supply, and requests is prevented?
- [ ] CHK007 Are relevant shortage/document lineage, lifecycle, history, stale-state, retry, and concurrency rules specified?
- [ ] CHK008 Are approved material-readiness, progress, priority, capacity, and adjustment scenarios covered when affected?
- [ ] CHK009 Are role, source/target permission, company/warehouse scope, and human approval points explicit?
- [ ] CHK010 Can acceptance outcomes and relevant operational metrics be measured objectively?
- [ ] CHK011 Are measurable value, feasible delivery bounds and any expansion beyond the academic reference justified by an explicit owner scope decision?

## UI/UX review (when presentation is affected)

Apply the project UI/UX Definition of Done in [docs/project-context/UI_UX_REVIEW.md](../../../docs/project-context/UI_UX_REVIEW.md).
Generate only the applicable feature-specific review questions; reference the guide rather
than copying its rules. Preserve required confirmations and reviewer ownership.

## Notes

- Record findings and unresolved questions inline.
- Leave items unchecked until the reviewer assesses them.
- Reviewer-owned checklist status does not advance approval gates automatically.
- `checklists/requirements.md` has a separate lifecycle under Spec Kit.
