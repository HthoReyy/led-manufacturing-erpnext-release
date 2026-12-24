# Data model — Feature 003

**Status:** approved schema; implemented isolated-state evidence and remaining acceptance are recorded in implementation-report.md. Exactly one new regular DocType, LED Operational Release. ReviewBinding/IssuedObligation are versioned JSON structures in existing review_json / new release record, not extra DocTypes.

## Canonical constrained fields

### OperationalRelease

| Field | Canonical definition / constraints |
|---|---|
| `OperationalRelease.company` | Link Company; required, unique; name is Company; immutable after first insert. |
| `OperationalRelease.revision` | Int; server-only, starts 0; increments by 1 on successful activation; 0..2147483647, exhaustion blocks. |
| `OperationalRelease.state` | Select Inactive/Active; initial Inactive; Active requires active_run and complete activation evidence. |
| `OperationalRelease.active_run` | Link LED MRP Run; null only Inactive; same Company, Calculated ERPNext, valid and supported workflow; actor can read/write scope. |
| `OperationalRelease.decision_digest` | 64 lowercase hexadecimal SHA-256 of canonical material decision; null only Inactive; server-generated, never client-supplied proof. |
| `OperationalRelease.scope_json` | Canonical JSON schema 1; mode, sorted unique Company leaf warehouses, root item/demand domain, source-profile ID; <=100 warehouses and <=3 forecast root items; reject unknown keys and incomplete domain. |
| `OperationalRelease.issued_manifest_json` | Canonical JSON schema 1 list of IssuedObligation entries; initially empty; unique obligation_key; maximum 2000 entries/revision; append/update only by atomic service for exact proved issuance; overflow blocks. |
| `OperationalRelease.activated_by` | Link User; server session actor on activation; null only Inactive. |
| `OperationalRelease.activated_at` | Datetime; server activation time; null only Inactive. |
| `OperationalRelease.history_json` | Canonical JSON schema 1 append-only activation events with previous/new revision/run, actor/time and terminal conservation proof; max 1000 events then block pending separate archival design; no historical edit. |

### ReviewBinding

| Field | Canonical definition / constraints |
|---|---|
| `ReviewBinding.release_revision` | Existing MRP review_json entry field; positive Int matching active Company revision; old entries absent are not operationally approved. |
| `ReviewBinding.decision_digest` | Existing review_json entry field; 64 lowercase hex; must equal current operational material digest at review and issuance. |
| `ReviewBinding.obligation_key` | Existing review_json entry field; 64 lowercase hex of Company/action/item/warehouse/need/release dates and stable source demand identity; recommendation index alone is insufficient. |

### IssuedObligation

| Field | Canonical definition / constraints |
|---|---|
| `IssuedObligation.obligation_key` | 64 lowercase hex; unique within operational revision; matches approved ReviewBinding; its semantic tuple independently verifies the existing Claim base identity, whose historic hash algorithm remains unchanged. |
| `IssuedObligation.recommendation_index` | Int >=0 into immutable active run result, additionally matched by full stable identity. |
| `IssuedObligation.stock_qty` | Canonical positive finite Decimal string at native representable stock precision; no float equality or negative/zero quantity. |
| `IssuedObligation.stock_uom` | Link UOM name equal current Item.stock_uom and canonical native row; no alternate-unit equivalence assumed. |
| `IssuedObligation.claim` | Link LED Replenishment Claim; exact Company/owner/action/item/warehouse/date/quantity and native target proof. |
| `IssuedObligation.material_request` | Link Material Request; exact canonical owned Draft at issuance; later lifecycle handled only by verified terminal reconciliation. |
| `IssuedObligation.material_request_item` | Data native MR child name; nonempty <=140 chars; belongs to exact parent and expected identity; one source line per generated request. |
| `IssuedObligation.batch_key` | 64 lowercase hex digest of Company/revision/reviewed selected stable obligations; retry uses existing server evidence, never client proof. |

## Ownership, invariants and transitions

LED Operational Release has read-only DocPerm for existing permitted Planner/Manager/Auditor roles and standard Manufacturing Manager/System Manager where scoped MRP read is valid. No user Create/Write/Delete/Import/Share grant. Server-only internal intent guards validate insert/save/transition; regular form/API writes cannot modify authority, evidence or JSON. Read/query hooks require Company and complete active-run/source scope; deny/suppress protected history rather than returning raw cross-scope links. Native permissions and existing restricted reuse are unchanged.

Inactive revision 0 -> Active revision 1 only through reviewer activate and complete source proof. Active n -> Active n+1 only with expected_revision n, new supported current run, fully terminal/no-unconverted prior obligations and renewed human recommendation review. Same run plus same digest/revision activation is an idempotent no-op; changed material evidence requires new calculated run/review. No public deactivate/reset shortcut. Failed transition rolls back, leaving original authority/history untouched. Prior runs and native records are never rewritten.

A material change is a change to normalized source demand, approved Forecast content/status, BOM choices/quantities, stock/UOM/precision/policies, reservation, firm supply or external request/allocation ownership. Exact changes solely introduced by this revision's recorded Draft/Claim/allocation manifest are verified as controlled coverage and normalized separately; arbitrary native edits or lifecycle changes never get ignored. Unsupported normalization blocks.

Fresh calculations/save/transfer stay what-if by default. Authority is not a new MRP Run mode or inventory allocation; no stock quantity is “reserved for run.” Do not change snapshot_json/result_json or migrate historical reviews into operational approvals. Existing JSON/native evidence without new bindings remains inspectable.

## Migration and preservation

Future native DocType sync introduces only LED Operational Release schema and read/query guards; no active rows/legacy approval backfill or operational grant is inferred. No extra field is required on native or existing custom DocTypes; bindings use guarded existing review_json. No new role. Future RBAC helper changes add only guarded read access to the new control record. New profile is disabled by default. Isolated migration/recovery and then target maintenance authorization are separate gates. This session runs neither.

Before/after isolated proof must hash old Forecast/MRP/Scenario/native records, certified history, user roles/Custom DocPerm, and frozen artifacts. Definition of new read grants must be reviewed explicitly; existing role grants are preserved, no direct Claim write or native ledger permission added.
