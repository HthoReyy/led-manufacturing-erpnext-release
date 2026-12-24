# Spec Kit analysis — Forecasting amendment

**Date** 2026-12-07 · **Disposition** Ready for the consolidated technical design decision. Application implementation and revised acceptance are pending.

## Governance and scope

Use a controlled Feature 02 amendment. The constitution permits an explicit owner change to approved business behavior and requires design approval for substantial changes. This amendment covers only forecasting paths touched by Features 01 and 02, with the same actors, native handoff and role boundaries. Its specification explicitly identifies the prior clauses it supersedes. The existing Feature 01 acceptance, feature pointer and Feature 02 UAT checkpoint retain their original scope and source identity.

Specify and Clarify used the installed Spec Kit 1.4.5 workflow and project template overrides. The owner instruction records business approval for the resulting bounded scope. Plan, Checklist, Tasks and Analyze used an explicit directory override with no pointer persistence. Human checklist items remain open.

## Requirements coverage

| Requirement | Design | Tasks | Acceptance |
|---|---|---|---|
| FC-FR01 Simple authorized input and history availability | Contract, Generate Forecast | FC-T04–05, 10–11 | 06, 07, 12, 15 |
| FC-FR02 Faithful methods and full coverage | Research, Approaches A/B | FC-T02–04, 07, 09–10 | 01–10, 12 |
| FC-FR03 Requested-month review and precision | Contract and data model | FC-T04–05, 10–11 | 02, 03, 12, 15 |
| FC-FR04 Common historical comparison | Contract, Forecast Evaluation | FC-T06–09, 11 | 08–11, 15 |
| FC-FR05 Versioned lineage and retained results | Data model | FC-T04, 06–08, 10 | 11, 13–14 |
| FC-FR06 Lifecycle, permissions and planning input | Data model and plan | FC-T04, 09–10 | 07–08, 12–14 |
| FC-FR07 Feature 02 UI and release boundaries | Plan and contract | FC-T05, 08, 10–12 | 12, 14–15 |

FC-BR01–05 trace in order to FC-FR01/02, FC-FR02/03, FC-FR04/05, FC-FR05/06 and FC-FR06. FC-AS01–07 map to cases 01–03, 03–06, 07–10, 09/11, 11, 12–13 and 14–15 respectively. The downstream equivalence test uses identical Approved inputs. Revised forecasts can legitimately change the quantities passed into that same planning calculation.

## Risks and design choices

| Finding | Disposition |
|---|---|
| Current PPC fallback metadata can preserve a PPC method string even when returning the baseline. | Require the success flag, numerical validity and band feasibility. Fail the preview and exclude an affected evaluation period across all methods. |
| Repeated reconciliation estimates weights from a small actual-only sample and propagates predictions. OLS/WLS clipping can change the optimum. | Preserve successful 28-day results. Test weighting and active constraint behavior independently and report the distant-lead and clipping limitations. |
| A full last solve includes unshown dates and protects the modeled block prefix. | Document solver scope and compute visible subtotals from the retained date slice. Cover full-vs-partial prefix invariance and separate MM/MTS eligibility checks. |
| The old chart uses full coverage while planning requires it. | Retain continuous forecast rows and review the exact calendar subset by default. |
| Multi-period PPC runtime and new integration/browser results are unmeasured. | Time the maximum-lead and representative multi-month cases during isolated acceptance. Report outcomes with their fixtures and versions. |

Design verification is based on current-source checks and the independent February calculation. Site writes, revised application verification and release await their applicable approvals. [Evidence](research.md) · [Review checklist](checklists/design.md)
