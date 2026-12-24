# Technical Design Requirements Checklist: Intelligent Forecast Planning

**Purpose**: Reviewer-owned requirements-quality review of approved business rules and proposed design, before technical approval.
**Created**: 2026-12-17
**Feature**: [spec.md](../spec.md), [plan.md](../plan.md)
**Review Ownership**: Only the assigned human reviewer marks an item [x].
**Marker Semantics**: [x] means requirements quality assessed; it does not grant implementation approval or prove behavior. All new items remain unchecked.

## Scope and Business Decisions

- [x] CHK001 Are business approval and owner clarifications traceable to the actual attachment rather than inferred from prior artifact generation? [Completeness, spec Business Approval]
- [x] CHK002 Are approved per-Item recommendation and range goals bounded without mixed-method Versions, automatic splits or unrelated operational expansion? [Scope, FR001/006/015]
- [x] CHK003 Are observed AS-IS capabilities distinguished from proposed implementation and unexecuted verification? [Evidence, plan Summary]
- [x] CHK004 Are native/MM/MTS/MRP handoffs and requested-versus-full coverage described consistently? [Integration, plan Downstream]

## Rules, Safety, and Evidence

- [x] CHK005 Are common daily-pair eligibility, two-candidate/two-period threshold, failed-method exclusions and no cohort recovery specified precisely? [Clarity, BR001]
- [x] CHK006 Are WAPE/MAE, RMSE, signed/absolute Bias, eight-decimal ties and no accuracy-superiority claim consistently defined? [Numerical clarity, BR002]
- [x] CHK007 Is changed single-Item scope explicitly historical-only advice, with exact complete Item-set compatibility and manual/compatible-evaluation choices? [Consistency, US2/FR007/012/BR005]
- [x] CHK008 Are origin/business date, inclusive duration, bridge coverage, defaults and366 boundary unambiguous? [Boundary coverage, BR003]
- [x] CHK009 Is intentional historical explicit-date rejection documented alongside valid month-client compatibility? [Compatibility, FR009]
- [x] CHK010 Are profiles, old evaluation clients and bounded long-series access fully specified without changing forecast mathematics? [Completeness, FR011/012]
- [x] CHK011 Are semantic selection and computational scope separately bound/revalidated in preview/Save/retry, including legacy tokens and rollover? [Concurrency/lineage, contracts]
- [x] CHK012 Are immutable historical evidence/seals/approvals and unchanged consumer access requirements explicit? [Lifecycle, FR014]
- [x] CHK013 Are fixed-size encrypted selection storage and absent/inaccessible response equivalence specified against generic/native reads? [Privacy, data-model]
- [x] CHK014 Are current backend source/target/company/evaluation permissions and separate manager approval required on the affected actions? [Security, FR014/015]
- [x] CHK015 Are existing stock-UOM rounding, offsets, protection coverage, inventory/draft distinctions and Feature003 release controls explicitly preserved? [Double-counting boundary, plan Downstream]
- [x] CHK016 Are no-migration rationale, backward read strategy and server downgrade limitation stated? [Recovery, plan Technical Context]
- [x] CHK017 Are all approved acceptance cases mapped to logic/UI/verification tasks and meaningful reproducible tests? [Measurability, traceability]
- [x] CHK018 Is actual long-horizon measurement specified with conditions/metrics and no invented latency guarantee or optimization scope? [Non-functional clarity, quickstart]

## UI/UX Review

Apply [project UI/UX rules](../../../docs/project-context/UI_UX_REVIEW.md).

- [x] CHK019 Are recommendation/rationale, manual override, exact compatibility and historical advisory labels clear in existing pages? [UX clarity, business-design]
- [x] CHK020 Are labeled keyboard-accessible dates, inclusive horizon, loading/empty/error states, pagination and stale-response behavior defined? [Scenario coverage, FR016]
- [x] CHK021 Are confidential raw metadata excluded from business displays while audit lineage remains inspectable by authorized users? [Privacy/UX, FR013/014]

## Dependencies, Assumptions and Conflicts

- [x] CHK022 Are schema-free storage size bounds and policy/legacy decoding assumptions testable rather than implicit? [Dependencies, data-model]
- [x] CHK023 Are unsupported consumer horizons and insufficient historical evidence safe, explainable outcomes that do not block valid manual generation? [Exception coverage, FR005/007/015]
- [x] CHK024 Are design approval, separate isolated-site authorization, migration prohibition and operational disablement gates explicit? [Governance, plan Constitution Check]

## Notes

No material new business choice is proposed beyond the owner's approval. Proposed encryption envelope, pure policy module and additive API choices await technical approval. These24 items are requirements-quality decisions owned by the reviewer; they are not execution tasks or test results. Existing readiness/priority/capacity scenarios are outside the changed scope and retain baseline boundaries.

## Review record

On 2026-12-19 the project owner approved all 24 items, including the documented qualifications, and instructed Claude Code to mark them. See the [acceptance record](../acceptance-record.md). The notes above are unchanged from before the review.
