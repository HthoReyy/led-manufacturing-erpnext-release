# LED Manufacturing ERPNext Constitution

## Core Principles

### I. The owner's question comes first

- The product answers five questions for a future sales period: how much will be sold per day and in total, what to make, what to buy
  from whom and when, what to do when production is disturbed, and what a lot costs against its standard.
- Every feature MUST name the question it helps to answer and MUST have testable acceptance criteria. Work that answers none is not built.
- The simplest solution that meets the criteria wins. Performance work and general frameworks wait until the owner asks for them.

### II. ERPNext owns the transactions

- ERPNext documents are the only operational records. The app MUST NOT change Frappe or ERPNext core, and MUST NOT write stock or
  accounting ledgers itself.
- The app creates Purchase Orders and Work Orders only as drafts and only from an approved plan. People submit them.
- `engine/` calculates from plain inputs without Frappe. `services/` reads and writes ERPNext. `api.py` serves the page.

### III. Correct and traceable numbers

- Every business rule MUST have a unit test. Totals MUST equal the sum of their parts.
- A forecast MUST use only data from before the planning date. The error of both methods is shown, also when PPC-WLS is worse.
- An approved plan does not change. A correction is a cancelled plan and an amended one.
- Limits, fallbacks and simulated data MUST be visible to the reader. Results MUST NOT be invented.

### IV. People decide

- Roles are enforced on the server. Approval is the Submit permission of the plan. Hidden buttons are not a permission.
- Scope, business rules, amendments of this document and acceptance belong to the project owner. A checklist item is ticked by its reviewer.
- Pushing, merging, deploying and changing a site other than the isolated demonstration site need an explicit instruction.

### V. Evidence

- Tests that write data run only on the isolated demonstration site.
- `evidence.md` of the feature records what was run, the result, and what was not checked.
- `archive/` is history. Its content is not edited, and its results are not presented as results of the present product.

## Constraints

Frappe v16, ERPNext v16, one custom app: `custom_apps/led_planning`. Forecast methods: PPC-WLS (main) and Seasonal Naive. Sales Orders are
history for forecasts only; selling, delivery and customer care are outside the product.

## Workflow

Specify → owner approval → Plan and Tasks → owner approval → Implement → Converge → owner acceptance. The owner may approve scope and design
in one instruction. Small fixes need a reproduction, a correction and a test.

## Governance

This document governs specifications, plans, code and reviews. An amendment records its reason and the owner's approval.
Versioning: MAJOR for removed or redefined principles, MINOR for new ones, PATCH for wording.

**Amendment 3.0.0**: Rewritten for the new product scope. Removed: the release lock of Feature 003, the separate native baseline path, and rules
for the research experiments, which moved to `archive/`. Approval: owner request "thực hiện lại toàn bộ dự án" and the three answers of 2026-12-21,
recorded in `specs/010-quarterly-production-planning/spec.md`. Version 2.0.0 remains in the Git history.

**Version**: 3.0.0 | **Ratified**: 2026-11-30 by the human project owner | **Last Amended**: 2026-12-21
