# Planning integrity requirements-quality checklist

Created: 2026-12-15. Feature: [spec.md](../spec.md). Audience: human design/release reviewer. Depth: focused formal safety review. All markers belong to the reviewer; [x] would mean a requirements-quality decision, never implementation or permission to proceed.

## Scope and ownership

- [ ] CHK001 Is the operational/what-if distinction defined for every creating route and existing-link read? [Completeness/Clarity/Consistency, Spec FR001/005; contracts/release.md]
- [ ] CHK002 Are the canonical-unit and unsupported legacy/amendment policies consistent across creation and reuse requirements? [Completeness/Clarity/Consistency, Spec FR002/003, BR001/002/009; AC01–04]
- [ ] CHK003 Are all owner decisions and explicit exclusions preserved without promising durable allocation? [Completeness/Clarity/Consistency, Spec Scope; owner-authorization.md; research TD02]
## Source consistency

- [ ] CHK004 Are native direct writes and newly appearing rows covered by a specified proof rather than Claim or Company mutex claims? [Completeness/Clarity/Consistency, Spec FR004/006, BR007; source-consistency.md]
- [ ] CHK005 Are complete/empty/supremum ranges, special Singles indexing, caps and proof-disabled defaults unambiguous? [Completeness/Clarity/Consistency, research TD01; contracts/source-manifest.json]
- [ ] CHK006 Are mutable permission/configuration/precision sources and stale-cache assumptions explicitly bounded? [Completeness/Clarity/Consistency, contracts/source-consistency.md §Dependency and compatibility closure]
- [ ] CHK007 Is unknown source/hook/deployment compatibility specified to reject rather than fall back? [Completeness/Clarity/Consistency, Plan Supported / blocked modes; AC09]
## Transaction and recovery

- [ ] CHK008 Is one deterministic lock order defined across Company, named workflow, source fences and native/Claim writes? [Completeness/Clarity/Consistency, contracts/source-consistency.md §Exact proposed lock sequence]
- [ ] CHK009 Are outer transaction lifetime, abort/retry rules and writer callback ownership specified? [Completeness/Clarity/Consistency, Spec FR007, BR008; source-consistency.md]
- [ ] CHK010 Are stale RR views, nested reader self-block and uncommitted staged batch state addressed without weakening source rights? [Completeness/Clarity/Consistency, research TD03; AC08–10]
- [ ] CHK011 Are atomic Draft/Claim/review/manifest outcomes and every interruption point measurable? [Completeness/Clarity/Consistency, Spec FR007/012; AC10]
## Revision conservation

- [ ] CHK012 Is Company authority durable, service-owned and protected from warehouse/date/demand-ID bypass? [Completeness/Clarity/Consistency, Spec FR005; data-model.md OperationalRelease; AC06]
- [ ] CHK013 Are terminal successor proof and unsupported nonterminal transitions defined without losing old obligations? [Completeness/Clarity/Consistency, research TD02; source-consistency.md §Conservative liveness and revisions]
- [ ] CHK014 Is normalized own-output coverage distinguished from a material external change? [Completeness/Clarity/Consistency, research TD02; data-model.md §Ownership; FR004]
## Permission and identity

- [ ] CHK015 Are source/target rights, reviewer separation and existing-link-only read rights consistent on direct calls and retries? [Completeness/Clarity/Consistency, Spec FR008; contracts/release.md actor matrix]
- [ ] CHK016 Are new record read visibility, denial messages and foreign identity/count suppression specified? [Completeness/Clarity/Consistency, data-model.md §Ownership; contracts/release.md outcomes]
- [ ] CHK017 Are review/obligation/revision identities constrained independently of mutable recommendation indexes? [Completeness/Clarity/Consistency, data-model.md ReviewBinding/IssuedObligation; BR003]
## Scenario containment

- [ ] CHK018 Are backend containment and all known scenario consumers addressed while preserving original stored evidence? [Completeness/Clarity/Consistency, research TD06; Spec FR010/011; AC13]
- [ ] CHK019 Are the existing comparator restrictions and hypothetical-versus-native metric limits retained? [Completeness/Clarity/Consistency, Spec FR013, BR011; AC14]
## Acceptance and gates

- [ ] CHK020 Are all fourteen FRs, twelve BRs, five SCs and fifteen ACs traceable to planned work and meaningful tests? [Completeness/Clarity/Consistency, Spec Requirements/Success Criteria; acceptance.md]
- [ ] CHK021 Are separate isolated authorization, native execution, gap/race proof and enablement gates explicit? [Completeness/Clarity/Consistency, Spec FR014; quickstart.md; AC09/12]
- [ ] CHK022 Are native precision, alternate UOM, partial/return/amendment and rollback expected outcomes testable? [Completeness/Clarity/Consistency, Spec BR001/009; AC01–12]
- [ ] CHK023 Are migration/recovery and certified/research/native permission preservation conditions explicit? [Completeness/Clarity/Consistency, data-model.md §Migration; AC15]
- [ ] CHK024 Are reviewer ownership, pending design approval and stop-before-implementation unambiguous? [Completeness/Clarity/Consistency, Owner authorization; Plan approval; tasks gate]

## Notes

No reviewer item approved by automation. Requirements quality questions are distinct from executable acceptance tests. The existing UI/UX Definition of Done applies to the scoped MRP/scenario message changes. All items have source references.
