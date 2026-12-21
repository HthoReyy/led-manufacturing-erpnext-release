# UI/UX review and Definition of Done

Owner-approved project-wide rules, recorded 2026-12-02. This review guide supports the
existing constitution and AGENTS.md; it grants no scope, design or acceptance approval.
Apply it to new work and affected screens. Do not redesign unrelated accepted screens.

| Review criterion | Evidence required for affected work |
|---|---|
| Minimalist, business-first interface | Identify the business decision/action served by each component. Show only the information needed for the current decision. |
| Common functions within at most three clicks from the relevant Workspace | Record the entry route and click sequence for the intended actor. Keep required approval, validation and safety confirmations even if they add steps. |
| Business information in normal views | Keep raw JSON, debug logs, hashes, signatures, tokens, internal identifiers and unnecessary technical metadata out of normal views. Retain required backend audit and reproducibility data. |
| Progressive disclosure | Place supporting information and advanced parameters behind clearly labeled details or controls. |
| Native controls and guided selection | Prefer appropriate Frappe/ERPNext controls, searchable choices and guided selection over unnecessary manual entry. |
| Persistent labels and primary actions | Labels remain visible after entry. Actions name the business outcome; validation/errors explain how to proceed. |
| Rendering and large datasets | Repeated refresh/navigation yields one copy of each component; clean up observers/charts. Paginate large datasets. |
| Role and source permissions | Check information and action visibility for permitted and restricted actors, and verify backend permission enforcement independently. |

For each review record affected screens/actors, the business purpose, route/click sequence,
expected/actual results, evidence type (source, automated execution, or owner-reported
manual UAT), and remaining gaps. A manual report is not browser automation. Report
exceptions for review; do not remove safeguards to meet a click count. Do not expose
private implementation evidence in a business screen to satisfy an audit request.

This is a Definition of Done review guide, not a second approval checklist. Existing
reviewer-owned feature checklists retain their ownership and marker semantics. UI work
is complete only when its applicable criteria and the existing project acceptance gates
are satisfied; do not mark another reviewer's checklist on their behalf.
