# Permission and separation-of-duties contract

Companion to [plan.md](../plan.md). Approved with conditions on 2026-12-19. **Grants are applied on the authorized isolated site only.** Current grants were read from `APP/tools/rbac.py:MATRIX_TEXT` and the ERPNext 16.54.0 DocType files.

## Proposed grants

| DocType | Role | Right | Why |
|---|---|---|---|
| LED Procurement Proposal, level 0 | Production Planner, Purchasing Officer, Production Manager, Auditor | Read | Requirement, dates, quantities, state |
| LED Procurement Proposal, level 1 | The same roles **except Production Planner** | Read | Prices and amounts |
| LED Supplier Order Rule, within the user's Company | Purchasing Officer | Read, Create, Write | D3 |
| LED Supplier Order Rule, within the user's Company | Production Manager, Auditor | Read | Review of evidence |
| Item Price | Purchasing Officer | Read | Supplier-specific price and lead time; not readable today |
| Payment Terms Template | Purchasing Officer | Read | Expected payment dates; not readable today |
| Purchase Order | Accounts Manager | Read | Lets one person see every payment category; see below |
| Page "Procurement & Payment Planning" | All roles above | Open | Opening the page grants no data |

Accounts User and Accounts Manager receive **no** right on proposals. The approved specification gives them Projected amounts, not requirements or supplier comparison.

No role receives Write on proposals. All changes pass through the service.

**Why Purchase Order Read for Accounts Manager.** Today no single role reads both Purchase Orders and Payment Entries. The combined total would therefore be withheld from everyone who holds one role. The alternative is to give one person two roles, which also brings the right to create Purchase Orders. One additional Read is narrower.

## Who sees what

| Figure | Planner | Purchasing Officer | Production Manager | Accounts User | Accounts Manager | LED Auditor |
|---|---|---|---|---|---|---|
| Requirement quantities and dates | Yes | Yes | Yes | No | No | Yes |
| Supplier comparison: supplier, dates, quantity | Yes | Yes | Yes | No | No | Yes |
| Supplier comparison: prices and evidence | **No** | Yes | Yes | No | No | Yes |
| Projected amounts | **No** | Yes | Yes | Yes | Yes | Yes |
| Committed (PO Read) | Yes¹ | Yes | Yes | No | Yes, if granted | Yes |
| Payable (invoice Read) | No | No | No | Yes | Yes | No |
| Paid (Payment Entry Read) | No | No | No | Yes | Yes | No |
| Combined total | No | No | No | No | Yes, if granted | No |

¹ The planner already reads Purchase Orders, including their prices. Feature 005 does not widen this, but an issued PO can show the planner a price that the proposal hides. Removing it would change an accepted role.

A user with several roles gets the union. The server checks actual rights, not role names, for native documents.

## Action rules

| Action | Required | Also refused |
|---|---|---|
| Hand over, refresh | Planner right on the run and every accepted planning source | User Permission restrictions, as in the accepted planning service |
| Prepare, submit | Purchasing Officer; Read on every source used | Proposal outside Draft |
| Approve, reject | LED Production Manager; planning rights for recalculation | Anyone who handed over, edited or submitted the revision |
| Cancel approved | LED Production Manager | – |

System Manager and Manufacturing Manager may not approve through their role alone and have no exemption from the self-approval rule.

## Narrow internal reads

Four calculations need a fact that the user may not open directly. Each returns only the result listed and is covered by tests. The owner approved them with conditions (T4): rights checked on the server, fixed output fields, Company and warehouse scope, no disclosure through errors, totals, filters or names.

| Case | Returned | Never returned |
|---|---|---|
| Manager approves: is the recorded quotation, price, rule and supplier still valid? (D2) | Valid, or a short reason | Other prices, quotations or supplier data |
| Reader of a proposal opens linkage | Released, ordered and received quantity of that proposal; invoiced quantity only with invoice Read | Document names, unless the user may read the document |
| Reader of a proposal asks whether release is available | Yes or no | Profile content or reason |
| Accounts User or Manager opens Payment Projection | For approved proposals of their Company: Item, supplier, expected date, amount, releasable or advisory only | Requirement rows, other alternatives, prices per unit, reasons |

The Purchasing Officer's requirement view is **not** such a read. The data were placed in the proposal by a planner who may read them.

## Leaks through totals

1. A missing category is labelled "Not available to your role". It is never zero, and the combined total is withheld.
2. The planner receives no amount from a proposal in any endpoint, error or warning.
3. Advance and variance lines need the rights of every document they combine. When an order has both an advance and an invoice, a user without Payment Entry Read gets no Committed amount for it (see the runtime finding in [procurement-planning.md](procurement-planning.md)). Committed is reduced by advances; a user without Payment Entry Read sees the native field "Advance Paid" on the PO, which is already visible to every PO reader.
4. The same applies to invoiced quantity: the PO already shows its billed amount to every PO reader.
5. Rights are read on every request. Withdrawing a role or adding a restriction takes effect on the next request; nothing is cached for the user.
6. If a Company or warehouse restriction removes part of a category, that category is withheld. A partial figure is not shown.
7. Errors do not name a proposal or document that the user may not read.
8. A proposal and a supplier order rule can be opened by name only. Frappe's generic `client.get` accepts a filter and resolves it before any permission check, so "found" or "not found" would reveal a hidden price step by step. Both record classes refuse a filter. Lists, counts, reports and exports already refuse a filter or sort on a field the user may not read. `integration/access-replay.py` checks these native routes over HTTP.

## RBAC verifier

`APP/tools/rbac.py` rejects any unexpected LED permission row. It is extended with the approved rows as a separate, counted group so that the accepted 120-row matrix remains recognizable. `docs/ROLE_PERMISSIONS.md` is updated in the same task.
