# Forecast approver permissions: assessment

Assessed on 2026-12-19 by reading permission metadata on `led-f004-test.localhost` and the approval source. Nothing was granted or changed.

**Owner decision, 2026-12-19:** option A is accepted for designated demonstration approvers only. No new production permission is granted. A dedicated approver role (option C) is deferred until operational requirements justify it.

## What is missing

A user holding only **Manufacturing Manager** can open the approval action but cannot complete it. Approval rechecks the certified source: `services.forecast_version.approve` reads the Version, then its source, and `services/feature01_access.py:check_scope` requires native Read on the source documents.

| DocType | Read needed by approval | Manufacturing Manager alone |
|---|---|---|
| LED Forecast Version | Yes | Present, with Write and Create |
| Company | Yes | **Missing** |
| Item | Yes | **Missing** |
| Warehouse | Yes | **Missing** |
| Sales Order | Yes | **Missing** |

These four DocTypes use Custom DocPerm on the test site. Another site can differ, so repeat this check there before granting anything.

## Options

| Option | Effect | Implication |
|---|---|---|
| A. Assign LED Auditor to each named approver | Supplies all four Reads. The role has no Write, Create, Submit, Delete, Select, Export or Report right. | Also grants Read on Customer, Supplier, Production Plan, Work Order, Workstation, Purchase Order and Purchase Receipt, plus the planning pages and workspace. An approver sees customer and purchasing data that approval does not need. |
| B. Add four Read rows to Manufacturing Manager | Supplies exactly the missing rights. | Changes every Manufacturing Manager in the system, including people who never approve forecasts. |
| C. Create a dedicated read-only approver role | Supplies exactly the missing rights to named approvers only. | Cleanest least-privilege result. Needs a new role, a permission definition, tests and owner approval of the design. |
| D. Assign LED Production Manager | Supplies the rights. | Not recommended: it adds MRP approval authority and weakens separation of duties. |

No User Permission rows exist on the test site, so nothing there limits a person to one Company. Where several Companies are used, options A to C all need User Permissions for that limit.

## Recommendation

Use option A for the demonstration and for a small number of named approvers, because it is read-only and already tested. Choose option C before wider operational use. Any production permission change still needs separate owner approval.
