# Feature 004 — Intelligent Forecast Planning

## 1. Owner decision and development direction

Feature 003 is technically accepted.

Defer further Planning Performance Improvement, Source Fencing optimization and enterprise production qualification.

Record the measured performance limitations as technical debt. Preserve the accepted implementation, qualification evidence and operational safety controls.

Prioritize business-facing decision-support functionality.

The next feature is Intelligent Forecast Planning.

## 2. Source baseline

Use the accepted Feature 003 checkpoint:

`565f412e149606a9dfe158fcd3cf59d3421b4e68`

Current implementation worktree:

`/workspace/development/lmd-bench/feature003-implementation`

Reverify the actual Git state and active feature context.

Prepare a separate Feature 004 development branch/worktree based on the accepted checkpoint, preserving the clean Feature 003 branch.

Do not modify the existing main/demo application mapping.

## 3. Business objectives

Address two approved advisor requests:

A. Forecast Evaluation should automatically recommend an appropriate forecasting model for the user to consider after evaluating available models.

B. Generate Forecast should allow flexible From Date and To Date selection instead of requiring month-by-month generation.

Integrate these capabilities into the existing Forecast Evaluation, Forecast Generation and Forecast Version workflows.

Do not rebuild the existing forecasting engines unnecessarily.

## 4. Targeted AS-IS analysis

Inspect only the directly relevant source, existing specifications, contracts, UI, data models and tests.

Pay particular attention to:

- `engine/forecast_evaluation.py`
- `engine/operational_forecast.py`
- `engine/forecasting.py`
- `engine/reconciliation.py`
- `services/forecast_evaluation.py`
- `services/forecast_version.py`
- `adapters/forecast_evaluation.py`
- `adapters/forecast_generation.py`
- Forecast Evaluation Page
- Generate Forecast Page
- LED Forecast Evaluation DocType
- LED Forecast Version DocType

Verify the actual paths and call chains.

Identify existing date-range API support, month-based UI restrictions, historical-origin behavior, operational business-date behavior and compatibility requirements.

Reuse existing functionality where appropriate.

## 5. Forecast model recommendation

Design an explainable, deterministic model recommendation capability.

Evaluate:

- Recommendation granularity per Item and forecast scope.
- Comparison over common eligible historical periods.
- WAPE as a candidate primary selection metric.
- MAE fallback when WAPE is undefined under comparable conditions.
- RMSE and signed Bias as supporting indicators.
- Tie-breaking rules.
- Invalid, failed or non-converged model exclusion.
- Evaluation horizon compatibility.
- Historical dataset compatibility.
- Algorithm and configuration compatibility.
- Insufficient evidence handling.
- Recommendation explanation and traceability.

These metric rules are proposed design directions and must be justified in the specification.

Do not hardcode PPC-WLS or any other method as the winner.

Avoid comparing incompatible evaluation periods or introducing future-data leakage.

Preserve the user's ability to select a different method.

Do not automatically approve a Forecast Version or change an approved historical version.

Examine how per-item recommendations interact with the existing one-method-per-Forecast-Version contract. Do not silently introduce mixed-method versions.

## 6. Flexible forecast date range

Design From Date and To Date selection for operational forecasting.

Evaluate:

- Default dates and supported horizon.
- Valid date ordering and inclusive duration.
- Historical origin and business-date restrictions.
- Continuous daily forecast coverage.
- Existing 28-day reconciliation block behavior.
- Forecast Evaluation compatibility.
- Preview, save and approval.
- Existing month-based client and API compatibility.
- Date range visibility in Forecast Version records.
- Downstream MM/MTS consumption.

Preserve the existing mathematical methodology unless a separate approved requirement justifies a change.

Do not rewrite frozen experiments or historical forecast evidence.

## 7. User experience

Propose practical UX for:

- Recommended Model indication.
- Recommendation rationale.
- Metric comparison.
- Selecting the recommended model.
- Manual model selection.
- Navigating from evaluation to generation.
- From Date and To Date controls.
- Forecast horizon visibility.
- Validation messages and unsupported cases.

Reuse existing pages, controls and components where possible.

Focus on supporting user decisions rather than adding unnecessary dashboards or navigation items.

## 8. Integration and verification

Ensure the generated Forecast Version remains compatible with:

- Demand Forecast Explorer.
- Material Planning.
- MTS Planning.
- MRP.
- Forecast approval.
- Existing operational release boundaries.

Define numerical, UI, integration, permission and regression acceptance cases.

Include evaluation failures, all-zero demand, ties, incompatible horizons, multiple Items, invalid ranges, historical origins, long horizons and existing month clients where applicable.

Do not introduce cross-request authorization caching or weaken Feature 003 protections.

## 9. Spec Kit workflow

Use the installed Spec Kit version and Constitution 2.0.0.

Verify feature-directory availability and establish Feature 004 correctly.

Perform the targeted AS-IS analysis and business impact assessment.

Then execute `$speckit-specify` and `$speckit-clarify` for Intelligent Forecast Planning.

Prepare:

- AS-IS and TO-BE business behavior.
- User stories.
- Functional requirements.
- Business rules.
- Acceptance criteria.
- UI proposals.
- Integration impacts.
- Design alternatives and trade-offs.
- Existing capabilities to reuse.
- Explicit limitations and open decisions.

Resolve ordinary implementation-independent details using evidence and clearly recorded assumptions.

Present material business decisions for owner approval.

Stop at the specification and business-design approval gate before technical planning or application implementation.

## 10. Safety boundaries

Do not:

- Reopen or redesign Feature 003.
- Start Planning Performance Improvement.
- Modify application behavior before scope approval.
- Mutate main or existing reviewer sites.
- Enable operational creation.
- Modify native ERPNext/Frappe core.
- Change certified historical data or frozen research.
- Push or merge.
- Start Procurement Intelligence or other unrelated features.

The objective is a focused, source-grounded and implementable specification for the next business-facing feature.