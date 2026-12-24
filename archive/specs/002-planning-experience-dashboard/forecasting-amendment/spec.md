# Feature 02 amendment — Calendar-month demand forecasting

**Feature branch** `002-planning-experience-dashboard` · **Created** 2026-12-07 · **Status** Business scope approved by the owner. Technical design approved on 2026-12-07.
**Input** Owner instruction “Forecasting Simplification and Correct Method Execution”, sections 1–10.

## Scope and evidence

- Demand Planners need a usable daily forecast for a selected calendar month, including distant months. Manufacturing Managers and existing authorized approvers review and authorize a saved Draft for material and make-to-stock planning.
- Feature 01 applies the selected reconciliation only to the first 28 days and can substitute Weekday Mean on errors. Its chart in the Feature 02 candidate shows all coverage by default. The amendment changes new generation and evaluation and their presentation. It retains the accepted processes, permission boundaries and retained evidence. [Technical evidence](research.md)
- This addendum supersedes the no-forecast-math-change clause in [Feature 02 scope and FR-021](../spec.md) for this bounded change, updates the forecasting parts of AS-008–010, AS-013 and FR-010–012/015, and narrows the equivalent-result assertion in SC-005 to cases where calculation rules remain the same. AS-012 and downstream equivalence on identical Approved input still apply. [Feature 01 acceptance](../../001-demand-forecast-evaluation/acceptance.md) and [Feature 02 UAT](../uat-release-evidence.md) remain the records for their original source and test conditions.
- Scope covers the existing historical dataset, forecast methods, two forecasting pages, Forecast Version lineage and the existing MM/MTS handoff. The owner excluded historical reimport, main-site changes, changes to frozen research, native core, MRP, MTS, allocation, shortage and production-control rules, and source-control publication.

## Clarifications

### Session 2026-12-07

The approved request resolves the main policy choices. Specify and Clarify recorded the following bounded defaults without a new business question.

- A future calendar month starts after both the applicable verified historical cutoff and the site's business date. Reject a month that overlaps either boundary, or whose end falls outside the existing 366-day maximum from origin. Keep the existing scoped selection bounds of up to three Items and five methods. Each selected Item must have complete eligible daily history for its method.
- A historical period is one whole month or a range of whole months. The default simulated origin is the day before each target month. An optional lead gap applies identically to every target month in the comparison. A valid period has complete, certified actuals for all selected Items and successful forecasts for all selected methods.
- A method failure stops new preview generation. Users may choose and rerun another method. For evaluation, a failed method excludes the common period with a clear reason. Older records remain viewable with their original method mix and provenance.
- Combined quantity summaries apply only within a stock unit. Show per-Item results for mixed-unit selections. Quantity formatting for charts, summaries and tables is display-only.

## User Scenarios & Testing

### US1 — Generate and review a future month

A permitted Demand Planner selects Company, Item(s), Forecast Month and Forecasting Method. After a successful Generate Forecast, the planner reviews the selected month and can Save Draft.

1. **FC-AS01** WLS produces the expected results on the first 28 future days and uses WLS on every date of a complete 31-day month and a distant month.
2. **FC-AS02** For a 2026-12-01 cutoff, February 2027 shows 28 dates per Item and keeps continuous coverage from December 2, 2026, to February 28, 2027. OLS, PPC-WLS, Seasonal Naive and Weekday Mean also execute their selected methods in distant months. February 2028 has 29 dates and a 30-day month has 30.
3. **FC-AS03** Missing, discontinuous, insufficient or uncertified history, an invalid month and a numerical failure yield actionable messages and no savable preview. Future observations have no impact on training, calibration or predictions. Valid rows are finite, nonnegative and unique per Item and date.

### US2 — Compare methods using historical actuals

An authorized planner optionally compares Forecasting Methods for Company, Item(s) and a historical period. The planner can inspect the same target observations for every method and take relevant context to generation.

1. **FC-AS04** With identical inputs, an evaluation's saved forecast values equal generation at the same simulated origin and target dates. A distant comparison uses the same lead gap as its generation scenario. All compared methods score the same Item/date keys.
2. **FC-AS05** Full-month comparisons show MAE, RMSE, WAPE, Bias, Actual versus Forecast, eligible period count and exclusions. With no eligible months, show the reason and no comparison result. Historical records remain readable with original provenance, including previously disclosed method changes.

### US3 — Save and approve for planning

The planner saves a reviewed forecast as a Draft. A Manufacturing Manager or other existing authorized approver may approve it.

1. **FC-AS06** A valid preview saves identical values and full coverage. Tampered, stale, unauthorized and cross-scope requests follow the existing guardrails. Existing valid approve, retry, immutability and supersede behavior remains available.
2. **FC-AS07** Existing Approved records and new Approved records are usable under the current MM/MTS rules. The same Approved Version and planning inputs give the same planning result. Feature 02 routes, permission checks and navigation to forecast and planning surfaces continue to work.

### Edge cases

Month lengths 28–31, cutoff or business-date overlap, authorized zero versus missing day, calculation failure, all-zero actuals, stale scope during an asynchronous request, Item disallowed in a permitted Company, 366/367 day boundary, incompatible historical comparison, and unsupported MM/MTS coverage.

## Requirements

### Functional requirements

- **FC-FR01** Generate requires Company, Item(s), Forecast Month and Forecasting Method. Use the native searchable Item control, default a valid authorized Company when unambiguous, derive dates, and summarize certified history availability. Put applicable settings and optional evaluation reference under Advanced Details.
- **FC-FR02** All five methods produce daily forecasts using the selected method throughout origin plus one through the requested month end. Reject invalid scope, inadequate verified history or method failure with a clear reason. Supported quantities are finite, nonnegative, and coherent with sums of their component dates.
- **FC-FR03** Review shows Item, method, month, total forecast quantity, average daily forecast, a readable daily chart and paged table for that calendar month, and Save Draft. Use at most two displayed decimals. Keep full precision and continuous coverage as the planning input. Restrict technical lineage to authorized audit paths.
- **FC-FR04** Evaluation accepts Company, Item(s), Historical Evaluation Period and Forecasting Methods. Show the number of valid periods, Actual versus Forecast, MAE, RMSE, WAPE and signed Bias with short explanations. Run all methods at the same simulated origins on the same common certified actual observations. Advanced Details may specify a lead gap and applicable PPC settings. Method selection and approval are deliberate human choices.
- **FC-FR05** Preserve all existing stored Evaluation and Forecast Version results, seals and algorithm provenance. New evaluations and saved Versions carry a distinct algorithm identity and preserve authorized audit evidence. Only compatible evaluations may be linked to a new result.
- **FC-FR06** Retain authorization, signed preview, Draft Save, manager approval, supersession, data certification and downstream compatibility, including existing stale-origin, protection coverage and planning validations.
- **FC-FR07** Reuse the Feature 02 visual system, request invalidation and scoped navigation. Limit the implementation to the affected forecasting paths and their focused regression coverage.

### Business rules and process impacts

| Rule | Decision | Outcome |
|---|---|---|
| FC-BR01 | Use the latest applicable verified, authorized history per existing Company, Item and site cutoff controls. | One origin for the selected scope. Missing or invalid evidence is an exception. |
| FC-BR02 | Apply the selected method to the complete required date span with inputs available at the origin. | Complete planning series with the requested calendar month visible by default. |
| FC-BR03 | Score the same eligible actual Item/date observations for every selected method at each simulated origin. | Comparable historical scores and common-period exclusions. |
| FC-BR04 | Sign reviewed quantities and scope, verify before Save and enforce existing approval rights and state transitions. | Draft → Approved → Superseded through authorized decisions. |
| FC-BR05 | Existing MM/MTS reads continue to use Approved Version daily rows and current validation. | Existing stock and native document handoffs follow their accepted rules. |

**Source and document lineage** Certified ERPNext Sales Orders and Day Evidence → demand projection → signed preview → Forecast Version → existing MM/MTS readers. Forecast Evaluation remains optional historical evidence. Approved Forecast Versions stay immutable and readable under their original valid rules.

**Authorization and native boundary** Existing role, Company, Item, Warehouse, source-document and target-document checks apply. Generation, evaluation and approval confer no new rights or native posting actions.

### Key entities

LED Historical Demand Dataset and Day Evidence, ERPNext Sales Orders and Items, LED Forecast Evaluation, and LED Forecast Version.

## Success criteria

- **FC-SC01** All five methods execute for selected dates in the focused examples. Each selected month contains its exact number of daily rows per Item, and saved coverage contains each date required by planning.
- **FC-SC02** Identical eligible inputs yield matching generation and evaluation predictions for a target month. Every included comparison scores an identical set of observations. A changed future actual can change its error once the date is scored and cannot change the prediction.
- **FC-SC03** The planner can review the result and save a Draft from the existing Feature 02 flow. Legacy and revised versions each pass applicable MM/MTS eligibility tests and unauthorized actions yield no result or state change.

## Assumptions and limitations

The amendment applies to the existing certified demand dataset and normal selection bounds. Distant months depend on a longer run of predictions and are evaluated by comparable lead time. Prior acceptance evidence speaks to the previously reviewed source.

## Business approval

The owner's 2026-12-07 instruction explicitly approves this business scope and authorizes planning after Specify and Clarify where requirements remain within it. Date defaults, evaluation lead semantics and failure handling interpret that scope as recorded above. The consolidated technical design requires explicit owner approval before implementation.
