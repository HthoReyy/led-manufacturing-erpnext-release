# Read model and source ownership

Feature 02 defines transient, permission-scoped read projections. Existing DocTypes, storage, role grants and state transitions supply the source of truth. Dashboard refresh changes no record. Canonical field constraints below apply to the proposed read objects. Existing database field constraints remain inherited from their native or app DocType definitions.

## Dashboard scope

| Canonical field | Constraint |
|---|---|
| DashboardScope.company | Required, one readable Company. All related business records must match. |
| DashboardScope.workflow | MM or MTS for snapshot summaries and run discovery. Omitted for company-wide queues. Other workflows remain readable through their existing run routes. |
| DashboardScope.warehouses | Required for a snapshot or run lookup. Exact nonempty, deduplicated set of readable warehouses for the Company, matched to persisted planning scope. Any separately recorded purchase or finished-goods warehouse is independently checked and displayed. Company-wide forecast queues omit this filter. |
| DashboardScope.run_id | Optional while finding the latest or choosing a run. Required for snapshot drill-down or relationship queries based on a selected run. Must identify a readable, valid Calculated run whose workflow, Company, warehouse set and date match the selection. A stale selection is never silently replaced on drill-down. |
| DashboardScope.window | Optional ordered pair of inclusive site-local ISO dates, required for demand/outlook. The contract fixes the date field for each section. This window is distinct from the source forecast window, planning date and receipt date. |
| DashboardScope.forecast_version | One readable Approved Version required for the outlook series. Validate Company, item and published coverage. Also allowed when explicitly filtering a compatible run or forecast view. |
| DashboardScope.item_code | One readable Item required for the demand/outlook series. For linked records, verify the applicable Item scopes even when no item filter was requested. |
| DashboardScope.grain | Day, Week or Month for certified demand/outlook. Present partial week and month boundaries with the period. |
| DashboardScope.claim_id | One readable Claim for a Claim detail link lookup, mutually exclusive with run_id for record-link lookup. |
| DashboardRequest.section | One enumerated section defined by the dashboard contract. Maps to fixed source projections and role rules. |
| DashboardRequest.page | One-based integer, default 1. Only within the completed authorized result. |
| DashboardRequest.page_size | Default 25, permitted range 1–50. Summary previews use up to five queue rows. Bounds apply before returning or rendering detail. |

## Projections and provenance

| Canonical field | Constraint |
|---|---|
| DashboardSection.state | One of ready, empty, unavailable or error. Loading is a client-only state. Unavailable and error carry no numeric values, record names or row counts. Empty can carry 0 only after the authorized source and scope are evaluated completely. |
| DashboardSection.run_reference | At most one accepted run identity per snapshot. Includes effective as-of date, record creation date, an independently established saved date where available, workflow, exact planning warehouses and applicable receiving warehouse, source Version/window and horizon when known. Review updates never stand in for a saved date. |
| DashboardSection.rows | Bounded, section-specific, permission-filtered values. Count identity is specific to BR-001–BR-008. Quantities use decimal strings and verified stock UOM/precision. Missing or unknown values are null with a reason. No raw document JSON or private audit data. |
| DashboardSection.drill_down | Fixed existing Page, Form or List route and an allowlisted set of filters or a permitted document name. Redirects grant no access. Omit a denied destination or relation. |
| DashboardSection.retrieved_at | Time of the current read. Kept distinct from effective snapshot date and certified cutoff. |

## Existing sources

- **Forecast and history.** LED Forecast Version has Company, status, forecast_origin and daily forecast_json rows. Generation's protected provenance and legacy rules remain authoritative. LED Historical Demand Dataset and Day Evidence certify the date prefix. Sales Order Item stock_qty is the observation quantity under the parent transaction date. LED Forecast Evaluation remains an authorized decision-support record.
- **Plan.** LED MRP Run holds company, as_of_date, creation, status, is_invalid, input_json, snapshot_json, result_json and review_json. MM uses saved purpose and purchase coverage. MTS uses saved workflow/FG context and coverage. Requirements and recommendation indices are local to the run. Item quantity precision and stock UOM come from the matching saved policy or other verified source. The projection provides no invented allocation across a pooled warehouse set.
- **Claim and native request.** LED Replenishment Claim holds Company, warehouse, item, state, action, required date, covered_qty, source_run, recommendation index and native linkage. Each exposed link needs readable source and target plus a verified existing relationship. Read native Material Request docstatus, status, item rows and dates at request time. Review, Claim and native states are independent.
- **UI navigation context.** Destination-named, transient presentation values only. Pass compatible Company, items, window, version and warehouse values in the current Desk session. Consume once, revalidate at the target, and clear stale or unauthorized values. Save and Transfer tokens, unreviewed inputs and private audit material stay within their existing workflows.

[Technical contract](contracts/planning-dashboard.md) · [Rules and authority](spec.md#business-rules-and-process-impacts)
