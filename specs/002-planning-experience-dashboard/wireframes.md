# Feature 02 consolidated Desk wireframes

These layouts describe the proposed visible experience. Labels in brackets represent existing navigation, filters or actions. Sample rows describe fields and states without asserting live values. The [metric contract](contracts/planning-dashboard.md) and [approved specification](spec.md) govern contents and authority.

## Shared Desk layout and components

Retain the native Desk shell, Sidebar, page header, document toolbar and Form/List controls. Use the available content width and keep one primary action visible when it is applicable. Put scope and the business status above results. Reserve cards for actionable values and use form sections, labels and table rows for supporting detail.

| Element | Desktop and laptop behavior |
|---|---|
| Content geometry | At 1920×1080, keep a generous table area with Sidebar visible, two dashboard result columns when room permits, and up to four filters per row. At 1366×768 with the Sidebar visible, use two or three columns for filters and stack dashboard results if labels or numeric columns would compress. Keep page scrolling vertical and confine horizontal scrolling to data tables. |
| Controls | Use native Link and MultiSelectList controls for authorized Company, Item, Warehouse and Forecast selection, with persistent labels. Standard date controls show scope and effective date distinctly. A visible change to inputs clears stale actions or prompts recalculation using existing rules. |
| Tables and charts | Lead with document/item, next decision, date, quantity with stock UOM, state and open link. Right-align quantities. Put supporting lineage in detail, with clear headings, paging and persistent headers. Charts have explicit item, method/period or granularity selectors, units and a table equivalent. Load charts independently and keep useful queue or summary content visible. |
| Status and actions | Use native theme tokens and text with color. Show Draft/Approved/Superseded, Needs Review, unavailable and native status using their actual meanings. Put a single named primary action in the Desk toolbar or action block. Preserve native focus, tab order, keyboard activation and confirmations. |
| States | Loading text and a stable result region. Authorized empty shows what was evaluated and a relevant action where allowed. Unavailable shows a generic access/scope or no-source message with no values or restricted names. Error shows a retry action for the same scope. Stale results retain their original dated label or are cleared on scope change. |
| Disclosure | Business summaries stay visible. Put methodology, source notes, assumptions and authorized trace details under a labeled expander. Private diagnostics, raw JSON, signatures, hashes, tokens and internal identifiers stay outside the business view. |

### A1. Planning Dashboard · `planning-dashboard`

```text
Planning Dashboard                                             [Refresh]
Company [Select]    Workflow [MM / MTS]    Planning warehouses [Select]
Effective range [From] [To]   Saved run [Choose]                  [Open run]
Plan snapshot as of [date] · Created [date] · Forecast [link] · Scope [warehouses]

Current work                                  Selected plan snapshot
Forecast Drafts for review [count] [Open]     Material shortage lines [count] [Open]
Approved Forecasts [count] [Open]              Uncovered purchase lines [count] [Open]
Claims requiring attention [count] [Open]
Linked requests by native status [Open]

Work requiring attention        Context [Authorized queue]
Record / reason             Due date             State                 Open
[up to five authorized rows]                                  [View full queue]

Historical demand and forecast outlook       Item [Select]  Grain [Month]
Approved forecast [Select]   Date range [From] [To]         [View outlook]
Certified through [date]     Forecast origin and coverage [dates]
[Two labeled series or separate views]    [Data table]
```

A missing run keeps other authorized current queues available. Clicking row labels or cards opens the authorized detail or existing route. Keep current native status and plan as-of distinct. Two columns stack at laptop widths when needed.

### A2. LED Planning Workspace and Sidebar · existing Workspace

```text
LED Planning Sidebar                          LED Planning Workspace
────────────────────                          ──────────────────────
Planning Dashboard                            [Planning Dashboard]
Forecasting                                   Forecasting
  Forecast Evaluation                         [Forecast Evaluation] [Generate Forecast] [Forecast Versions]
  Generate Forecast                           Planning
  Forecast Versions                           [MM Planning] [MTS Planning] [Production Control] [MRP Runs]
Planning                                      Follow-up
  MM Planning                                  [Replenishment Claims] [Material Requests]
  MTS Planning
  Production Control
  MRP Runs
Follow-up
  Replenishment Claims
  Material Requests
```

Use native shortcut blocks. Suppress entries unavailable to the actor with the existing role and route controls. Material Requests lands in native authorized scope or an authorized linked record. Keep existing routes and labels consistent in both surfaces.

### B1. Forecast Evaluation · `forecast-evaluation`

```text
Forecast Evaluation                     [Saved evaluations]  [Run evaluation]
Company [Select]  Finished items [Select]  Historical range [From] [To]
Horizon [28 / 31 / 90 days]  Methods [Select]          [Advanced parameters ▸]
Scope · Certified cutoff · Scored periods · Exclusions [Details ▸]

Method comparison | Item · Metrics · UOM · Effective method / fallback
Chart             | Item [Select] · Method [Select] · Period [Select]
                    [Forecast versus observed]  [Daily rows] [Prev] [Next]
Selected compatible Evaluation                         [Generate Forecast]
```

Keep the comparison table above the selected chart and make selection independent of page row order. Keep existing saved evaluation deep links. The handoff passes only compatible presentation choices.

### B2. Generate Forecast · `generate-forecast`

```text
Generate Forecast                                           [Preview Forecast]
Company [Select]  Finished items [Select]  Requested [From] [To]  Method [Select]
[Advanced parameters ▸]
Preview · Origin [date] · Requested [dates] · Full coverage [dates]
Optional related evaluation [Method · Horizon · Dates]
Item summary | Item · Quantity · Stock UOM · Effective method / fallback
[Item chart] [Daily rows] [Prev] [Next]      [Review and Save Draft]
```

Before Preview, show authorized coverage guidance when available. Preserve Preview, editing and Save behavior. The Save action appears with a valid reviewed preview and uses the existing confirmation. A successful Save opens the Draft Version.

### B3. Demand & Material Planning · `demand-forecast-explorer`

```text
Demand & Material Planning             [Demand Forecast] [Material Planning]
Company [Select] · Approved Version [Select] · Finished items [Select]
Demand window [From] [To] · Planning date [Read only] · Warehouses [Select]
Purchase warehouse [Select] · Due soon [days]           [Calculate Material Plan]
Snapshot as of [date] · Scope · Overdue [count] · Needs Review [count]

Purchase release schedule   [Date / status filter]   [Release chart ▸]
Item · Gross / eligible supply · Request coverage · Outstanding + UOM · Release · Status
[Row details ▸]   [Prev] [Next]   [Save Material Plan / View MRP Run]
Selected recommendations                    [Review] [Create Draft Request]
```

Demand tab retains its existing granularity, chart, totals and export. Direct Materials entry keeps compatible scope. Material results keep physical supply, request coverage and native states separate. Actions follow existing role, calculation and recommendation checks.

### B4. MTS Inventory Planning · `mts-inventory-planning`

```text
MTS Inventory Planning                   [Generate Forecast] [Calculate MTS]
Company [Select] · Approved Version [Select] · Planning date [Date]
FG warehouse [Select] · Planning warehouses [Select] · Finished items [Select]
Replenishment policy [Review / Lead]                 [Advanced parameters ▸]
Forecast Origin · Coverage · Protection period

Inventory decisions   | Item · New Qty + UOM · Expected receipt · Decision state
Replenishment schedule| Item · Release · Expected receipt · Dated qty + UOM
Material exceptions   | Item · Shortages · Request coverage · Late or overdue
[Authorized source details ▸]                [Transfer to MRP] [Open MRP Run]
```

Reuse MM's native scoped choices. Open Generate Forecast directly where permitted. Label Decision Ready as the replenishment decision and Capacity as Not assessed on this view. Preserve the existing transfer validation and resulting run link.

### C1. Forecast Versions · native List and Form

```text
Forecast Versions         Company [Select]  Lifecycle [Select]  [Generate Forecast]
Title / record · Company · Origin · Coverage if known · Lifecycle · Verification

Forecast Version                             [Open Evaluation] [Approve, if allowed]
Lifecycle · Verification · Origin · Requested dates · Full coverage · Source
Fallback acknowledgment when required [Existing confirmation]
Item · Quantity + UOM · Effective method             [Item chart] [Paged detail]
[Methodology, provenance and legacy details ▸]        [MM Planning] [MTS Planning]
```

Derive legacy and current coverage through authorized source reads. Avoid visual cues implying verification status equals approval. Allow planning links only when compatible with the existing workflow.

### C2. Production Control · `production-control`

```text
Production Control                                                  [Refresh]
Company [Select] · Window [From] [To] · Work Order state [Select]
Active · Ready · Waiting · WIP               [Capacity comparison ▸]
Work Order exceptions | Order · Item · Readiness / WIP · Due · Next record
Daily capacity        | Date · Workstation · Planned h · Actual h · Available h
[Work Orders] [Job Cards] [Workstations]      [Paged permitted results]
```

Show existing execution signals; quantity details retain item/UOM. Put the existing hypothetical comparison under a labeled control, separate from operational facts and with existing eligible scenario limits.

### C3. MRP Runs · native List and Form

```text
MRP Runs      Company [Select]  Effective dates [Range]  Run status [Select]
Run · Workflow · Company · As of · Run status · Source when available

MRP Run                                                 [Open source forecast / plan]
Workflow · Effective date · Creation / saved date · Scope · Calculation state
Planning exceptions [count]              [Requirements and shortage details ▸]
Recommendations   | Item · Required / release dates · Outstanding + UOM · Review
Linked requests   | Source line · Native status at [time] · [Open request]
[Existing authorized review and draft actions]                  [Advanced details ▸]
```

Keep calculated results distinct from review and current native status. The authorized source and native links support the existing handoff. Invalid or older results show the existing caution or recalculation entry.

### C4. Replenishment Claims · native List and Form

```text
Replenishment Claims   Company [Select]  Warehouse [Select]  Claim state [Select]
Claim · Item · Warehouse · Obligation date · State · [Open]

Replenishment Claim                               [Open run] [Open Material Request]
Claim state · Obligation type · Item · Warehouse · Required date · Qty + UOM
Native request type and actual status as read at [time]
[Proven authorized related records]                       [Lineage / audit ▸]
```

Keep the Claim readable with an unavailable native link state when the target cannot be accessed. Keep source and target status separate. Open native Material Request for existing ERPNext actions.

## Route and context handoff

- Workspace → Dashboard, each business Page or each record List is one click. A row opens its record in two clicks from Workspace. An eligible linked request from MRP Run is reachable in three. Approval, preview, transfer and draft generation retain their mandatory validation and confirmations.
- Evaluation → Generate carries compatible Company, selected items/settings and an authorized optional evaluation reference. Generate → Version uses the existing saved Draft transition. Approved Version → MM or MTS prefills compatible Company, Version, items and dates. MTS → MM preserves compatible presentation values and revalidates warehouse scope; MTS → Generate opens the existing generation Page. Scope and freshness are rechecked at every destination.
- Dashboard → run/forecast/claim/native request uses the same existing DocType and Page routes. Use app-local one-use context for business filters, rather than passing signed previews, review state, restrictions or document contents. Links with no applicable scope fall back to a permitted native entry with its normal selection step.

[Shared UI approach and safety gates](plan.md) · [UI/UX Definition of Done](../../docs/project-context/UI_UX_REVIEW.md)
