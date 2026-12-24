# Feature 01 data model (proposed)

**Revision:** TD01–TD05 correction, 2026-12-01. Business Approval granted; Design Approval and source implementation granted 2026-12-01. These are proposed controls, not implemented behavior. ERPNext Sales Order/Item remain the quantity source; certification and evaluation records never replace native quantities. All staged future quantities remain outside ERPNext.

## Backend enforcement and authority

DocPerm, read-only fields, permlevels and Desk buttons are defense in depth. App controllers enforce creation and mutation rules for Desk, REST v1/v2, `frappe.client`, Data Import, document copy, and whitelisted document methods. `before_insert` rejects untrusted creation; `before_validate` enforces protected content even when `flags.ignore_validate` skips `validate`; update-after-submit, cancel/discard, deletion and rename paths also receive explicit guards. These custom records remain non-submittable (`docstatus=0`); deny unsupported native submit/cancel/discard transitions. No client `flags`, `owner`, timestamps, hashes, roles, marker or JSON field can establish a trusted context.

Services use short-lived, private Python context capabilities (operation, actor, exact document/scope and expected digest), created only after authorization and cleared in `finally`. They are not document flags, request parameters, whitelisted setters, or a generic `ignore_permissions` switch. Caller create/write rights still apply. Controllers compare the proposed document with server-recomputed content or a locked persisted original; they do not merely test whether a capability exists. Generic requests cannot acquire these capabilities. The built-in Administrator account, direct database/console access, code deployment, private policy files and site keys are trusted site-operator boundaries; document hooks cannot defend against their compromise. No application endpoint may expose raw SQL, `db_insert`, `db_update`, `db_set` or `set_value` as a protected-field bypass.

### Owner authorization anchor

Registration and cutoff decisions come from a site-private, operator-installed authorization artifact, not a reference string supplied by the importer. Proposed location: `sites/<site>/private/feature01-authorizations.json`, outside public files and unavailable to document APIs. This is a small deployment policy file, not a fourth DocType or a dataset. It contains owner decision/revision/reference, site, Company, named maintainer identities, approved immutable dataset tuple (including item/UOM/warehouse scope, manifest SHA-256 and Merkle root), approved maximum cutoff, and pilot/deployment/recovery gate evidence references. No expected future vectors, order payloads or full manifest are stored there. The trusted deployment operator records the human decision; the importer role cannot install or rewrite this artifact through an API. Missing/mismatched approval denies registration, cutoff change and import. A later cutoff authorization is a new explicit owner decision, not inferred from coverage or dates.

## Dataset identity and imported-prefix evidence

### LED Historical Demand Dataset (new restricted DocType)

One record per immutable dataset version and Company. Only `historical_import.register` may create it after checking the external authorization anchor. Generic create/update/delete/import/rename are denied even to a role with general write rights. The named maintainer has narrowly scoped read and service-action rights, not unrestricted document writes.

| Field | Type and constraint | Purpose |
|---|---|---|
| `dataset_version` | Data, required, unique, immutable; v1 `SYN-SO-20270101-v1` | Dataset identity |
| `company` | Link Company, required, immutable | Must match every historical SO |
| `synthetic_customer` | Link Customer, required, immutable | Dedicated synthetic party |
| `start_date` | Date, required, immutable; v1 `2024-01-01` | First expected date |
| `end_date` | Date, required, immutable; v1 `2027-06-30` | Last expected date, not import authority |
| `seed` | Int, required, immutable; v1 `20270101` | Reproducibility |
| `generator_version` | Data, required, immutable | Source commit/schema identity |
| `scope_json` | Code/JSON, required, immutable; exactly three approved distinct Items, stock UOMs and same-Company leaf warehouses | Scope verified against owner policy and masters |
| `config_sha256` | Data, required, immutable, 64 lowercase hex | Frozen config integrity |
| `manifest_sha256` | Data, required, immutable, 64 lowercase hex | Full private staged-manifest identity |
| `manifest_merkle_root` | Data, required, immutable, 64 lowercase hex | Commits every expected date vector and planned payload |
| `registration_authorization_ref` | Data, required, immutable; must resolve in private owner policy | Registration/root approval evidence |
| `authorized_cutoff` | Date, nullable, monotonic, within dataset range | Only cutoff service may set within explicit owner-approved limit |
| `cutoff_authorization_ref` | Data, nullable iff cutoff unset; current policy decision reference | Cutoff authority, never client assertion |
| `verified_through` | Date, nullable, contiguous from start, `<= authorized_cutoff` | Only certification service may advance |
| `import_generation` | Int, required, starts 0, increases once per successful coverage extension | Coverage identity, not prefix hash |
| `certified_prefix_sha256` | Data, nullable iff no verified prefix, 64 lowercase hex | Hash chain through verified coverage |

Identity freezes at registration, before the first import. A wrong root/config requires a separately approved new dataset version. Coverage, generation and prefix hash change together under the registry row lock in the same date transaction as native closure and evidence insertion. An exact retry changes none of them. Cutoff changes use a separate locked authorization operation; they cannot fabricate evidence or advance coverage. Dataset deletion, rename, Company/Customer/Item reassignment, root replacement, and decrease/reset of coverage are denied through application paths. Recovery uses a reviewed restore/new version, never certificate editing.

### LED Historical Day Evidence (new standalone restricted DocType)

One immutable record per certified date, including zero-only dates. Deterministic name is SHA-256 of canonical JSON `[dataset_version, ISO date]`; unique `(dataset,demand_date)` also applies. Only the certification service may insert after proof verification and native-state reconciliation. No client creation, mutation, rename, deletion, cancellation, import or evidence backfill on an arbitrary SO is permitted. No ordinary user gains evidence write from System Manager or importer roles alone.

| Field | Type and constraint | Purpose |
|---|---|---|
| `dataset` | Link LED Historical Demand Dataset, required, immutable | Parent identity |
| `demand_date` | Date, required, immutable, within coverage and current authorized cutoff | Certified day |
| `historical_order_id` | Data, immutable, null for zero-only day, otherwise required and unique within dataset | Stable external ID |
| `sales_order` | Link Sales Order, immutable, null for zero-only day, otherwise required and unique | Native transaction identity |
| `expected_day_sha256` | Data, required, immutable, 64 lowercase hex | Proven expected three-item vector |
| `manifest_leaf_sha256` | Data, required, immutable, 64 lowercase hex | Proven date membership |
| `actual_day_sha256` | Data, required, immutable, 64 lowercase hex; equals expected hash | Reconciled actual stock-UOM totals |
| `order_payload_sha256` | Data, immutable, null for zero-only day, otherwise required 64 lowercase hex | Actual canonical closed-order payload |
| `actual_totals_json` | Code/JSON, required, immutable; exactly three sorted finite nonnegative decimal-string totals | Imported-prefix audit only |
| `verified_at` | Datetime, required, immutable, server-assigned | Certification event |

Indexes: unique `(dataset,demand_date)`, unique non-null `sales_order`, unique non-null `(dataset,historical_order_id)`. Registry/evidence reads require maintainer authority plus Company/Item/SO scope; ordinary planners cannot read raw totals through native documents. The verifier may read evidence internally only after source authorization and returns a permitted summary or generic failure. Certification hashes are integrity checks under this write boundary, not authorization secrets.

### Small Merkle contract

Use Python standard `hashlib`, `json`, `decimal`, `datetime`, `hmac` where needed; no blockchain package or custom cryptographic framework. Canonical UTF-8 JSON has sorted keys, fixed separators, ISO dates, normalized finite decimal strings, sorted unique item codes, and schema version. Leaf = SHA-256(`b"F01:day:v1\0"` + canonical dataset identity/date/vector/planned payload); node = SHA-256(`b"F01:node:v1\0"` + left 32 bytes + right 32 bytes). Sort leaves by date, duplicate the last node at an odd level. For v1 there are exactly 1,277 leaves, depth 11. Verify date-derived leaf index, tree size, deterministic left/right position, exact depth, 32-byte siblings and the approved root; reject oversized/extra/malformed proofs before native creation. Bind version, Company and immutable scope/config identity in each leaf. A zero-only leaf includes all three zeros and null planned order. Future proofs contain sibling hashes, never future payloads. Hashes do not authorize a caller to choose a root.

### Sales Order Custom Fields

| Field | Type and constraint | Purpose |
|---|---|---|
| `Sales Order.custom_led_demand_dataset_ref` | Link LED Historical Demand Dataset; nullable ordinary orders, read-only/raised permlevel, indexed | Trace marker; never grants trust |
| `Sales Order.custom_led_historical_order_id` | Data; nullable ordinary orders, read-only/raised permlevel, indexed; unique only if blank preflight allows | Stable order ID |

Installer preflights existing values and NULL/empty uniqueness; if ordinary blanks conflict, use normal marker index plus protected evidence uniqueness, explicit duplicate detection and locked import. Native SO app hooks reject generic marker assignment/change/clearing; the service assigns only the approved date/identity with native create/submit rights. Source rereads still detect console/privileged edits. Native reopening/cancellation is not silently concealed: invalid history produces Needs Review, not an operational exclusion. No core edit or broad selling grant is proposed.

## Canonical native payload and trusted-order predicate

Canonical payload v1 includes dataset version, stable ID, Company, Customer, header transaction/delivery dates, order type/currency/price list, `reserve_stock=0`, and every line sorted by Item Code with item_code, qty, UOM, conversion_factor, stock_qty, warehouse, rate, delivery_date, delivered_qty and billed state/amount. Prohibit unsupported extra items, project, quotation/previous-document, blanket-order, inter-company, coupon, subcontracting, drop-ship and fulfillment links in this controlled payload; preflight native defaults and fail on unexpected values. Record a planned-payload hash for proof membership and actual closed-payload hash for subsequent trust; validate approved native defaults/normalization explicitly, never ignore unexplained differences. Native names/timestamps are excluded from the business hash; evidence separately binds SO name. Price/value is synthetic commercial metadata, not revenue.

Trust requires current actor Company/Item/warehouse and **whole parent SO read access**, authorized registry and complete evidence, exact markers and stable ID, actual header/all-line hash and stock-UOM vector match, evidence within verified coverage/cutoff, `docstatus=1`, `status=Closed`, reservation off, no active SRE or linked fulfillment/ledger anomaly. History reads actual SO/Item `stock_qty`, not evidence quantities.

MM/MTS must examine evidence-linked orders plus marker-bearing candidates **before** status/item/warehouse filters could hide an invalid member. A removed marker/item, deleted/moved/cancelled/reopened order, forged marker or invalid evidence blocks the affected planning scope with Needs Review; an unauthorized source yields generic denial before names/quantities. Skip only fully trusted Closed history. Ordinary incomplete Closed orders retain current review and all other operational obligations retain current equations. No generic document write can fabricate the evidence needed for an exclusion.

## Evaluation and forecast records

### LED Forecast Evaluation (new DocType)

Optional decision support, outside the Version approval lifecycle. Only the evaluation service inserts a Completed immutable record after calculation succeeds; failures return an explicit outcome with no false Completed record. Generic create/update/delete/rename/Data Import are denied. Native lists/reads and service reuse require current record, Company, all Items and complete source lineage access. Never return a partial redaction of stored JSON as a complete evaluation.

| Field | Type and constraint | Purpose |
|---|---|---|
| `company` | Link Company, required, immutable | Scope |
| `dataset` | Link LED Historical Demand Dataset, required, immutable | Source version |
| `range_start` / `range_end` | Date, required, immutable, start `<=` end and within dataset date bounds. Retain the requested dates even when some targets are uncertified | Target range |
| `horizon` | Int, required, immutable, enum 28/31/90 | Non-overlapping target length |
| `methods_json` | Code/JSON, required, immutable, sorted unique nonempty subset of five methods | Comparable settings/methods |
| `fingerprint` | Data, required, immutable, unique 64 lowercase hex SHA-256 | Reuse key |
| `result_json` | Code/JSON, required, immutable, versioned and size bounded | Scope/items/UOMs/settings, full source lineage, periods/pairs/metrics/charts, behavior and provenance |

Fingerprint covers Company, dataset, items/methods/settings, range/horizon, each origin's certified prefix hash, target hashes, algorithm/config and schema version. Append-only imports do not change an old prefix. Different authorized dataset versions may change target score without changing pre-origin forecast quantities; same-version drift fails. Result behavior partitions requested/effective method by item/origin/date into direct/native reconciliation, intentional recursive extension and fallback (with reason and affected counts). Headline scores use all actual outputs on common eligible pairs; fallback is never labeled pure requested-method performance. See the interface contract for pure-method labels. No approval fields or mandatory Version is added to Evaluations.

### LED Forecast Version (existing DocType, nullable new fields)

Preserve origin/horizon, legacy fields, `forecast_json` keys (`item_code`, `forecast_origin`, `forecast_date`, `forecast_qty`, `method`, `horizon`), Approved-only consumption, coverage and stale rules. New nullable schema does not imply permission to omit provenance on a new insert.

| Field | Type and constraint | Purpose |
|---|---|---|
| `requested_from` / `requested_to` | Date, nullable legacy; new `origin < from <= to <= origin + 366d` | Requested view versus full coverage |
| `dataset` | Link LED Historical Demand Dataset, nullable legacy, required new | Historical source |
| `related_evaluation` | Reserved nullable Link LED Forecast Evaluation. New rows leave it empty. | Earlier plaintext-link shape is fail-closed |
| `preview_id` | Data, nullable legacy; required new, unique when non-null, immutable | Idempotent Save identity |
| `provenance_json` | Code/JSON, nullable legacy; required new, immutable, versioned schema and server HMAC seal, including a fixed-size encrypted optional Evaluation slot | Input/output digest, prefix/lineage, scope/cutoff, method/config/behavior, preview identity |
| `legacy_seal` | Data, nullable new; only cutover migration may set, 64 lowercase hex HMAC | Authenticates an existing pre-cutover record and frozen original content |
| `approved_by` / `approved_at` | Link User / Datetime, null until approval, server-only write-once pair | Current actor and server time |
| `fallback_ack_by` / `fallback_ack_at` | Link User / Datetime, null unless true fallback approval, server-only write-once pair | Explicit approver acknowledgment audit |

**Creation:** Every post-cutover insert requires the private Save capability, a valid signed reviewed preview, source revalidation and deterministic recomputation. Start Draft with approval/ack fields null, required provenance and full daily rows Origin+1 through To. Reject REST/Desk/Data Import/copied documents even if they supply plausible rows, provenance, old creation dates, blank dataset or a copied legacy seal. `preview_id` uniqueness plus lock handles concurrent retries; authorize before exposing a reused name. Preview HMAC expires after 15 minutes; the persisted provenance seal uses a distinct domain and binds name, preview ID, immutable core fields/row digest, lineage and provenance. It remains verifiable after preview expiry; approval does not reuse an expired token.

**Mutation and approval:** Generated quantities, Company/items, origin/horizon/dates, methods, dataset, related evaluation and all provenance/calibration/reconciliation content are immutable from Draft insertion. A Version read or its operational approval and consumption does not require Evaluation rights. Preview and Save require read permission when an Evaluation is selected. Only exact complete horizons of 28, 31 or 90 days are eligible. Its name is resolved from sealed encrypted provenance only by the permission-checked custom API. Re-preview/save creates a new Version. Ordinary metadata edits (e.g. title) retain native write and scope checks and cannot change sealed content. Only the approval service, after locking and comparing `expected_modified`, may transition Draft→Approved; it validates the durable seal, row schema/coverage, complete source trust and current approver rights. Missing/invalid provenance on a new Version blocks approval and consumption. Manufacturing Manager or System Manager role alone is insufficient without record/Company/Item/SO rights. The action accepts explicit fallback acknowledgment, then assigns audit fields from session/time; direct status/audit edits are rejected even for managers. Intentional recursive extension alone does not require fallback acknowledgment. Preserve Approved→Superseded under existing manager/write authority and immutable content; no reapproval of Superseded. Delete/rename of sealed Versions is denied to preserve identity/retry lineage.

**Legacy boundary and compatibility conflict:** An authorized cutover migration inventories existing names/core digests before enabling the guard, records a private reviewed cutover manifest, and stamps `legacy_seal = HMAC(site, cutover ID, name, original core digest)` only on that inventory. Existing Company, rows, origin, horizon, states and absent metadata stay unchanged. The inventory excludes concurrent inserts by maintenance isolation. Date, owner or missing fields alone never means legacy; new creation is always guarded and cannot set the seal. Reads and eligible existing Approved consumption retain old row/stale/coverage semantics and current Company/Item/record access; no nonexistent historical SO lineage is invented for legacy. Do not re-date or silently backfill approval audits. A legacy Draft remains readable but cannot receive new approval without valid generation provenance: regenerate via reviewed Save. Current manual JSON Draft creation/editing, one-call `generate_version(save=True)` and legacy-Draft direct approval conflict with the signed-preview guarantee; retire/route them through preview→Save and expose the required new workflow. This deliberate compatibility restriction needs human Design Approval; preserving it as a bypass is unacceptable. Existing Approved legacy consumption remains supported.

## Access and retention

Proposed `hooks.py` registers `has_permission` and `permission_query_conditions` for Evaluation, Version, Dataset and Day Evidence, plus SO marker guards. Native `get_list`/reportview/count/link search must filter permitted IDs before count, pagination or selected JSON fields. Compute authorized candidates from bounded stored lineage with the same source checks as detail, then constrain the SQL query; do not filter a returned page afterward. Empty/unsupported scope fails closed. `has_permission` protects direct reads/export/print/report and current rights after permission revocation or sharing. Disable generic export/report/chart/search indexing of sensitive JSON unless the same predicate is proven; do not put those fields in global search or email attachments. Shares do not override source scope. Cached responses/reuse are user/scoped and reauthorized on every read. No broad Selling permission or source `ignore_permissions` is granted.

Dataset/evidence readers are named maintainers within source scope; ordinary planner APIs get only authorized coverage summaries. New Version/evaluation access checks all source orders used for training/calibration/target scoring, including unselected lines in a shared parent, as well as every Item. Deny the entire record if complete scope cannot be established. Legacy JSON access validates actual row Items and Company without invented dataset provenance. Frozen EXP-01/02/03 and existing records are preserved.

## State and transaction boundaries

```text
Private manifest → owner-approved registration/root → separately authorized cutoff
Authorized date request: proof → native insert → submit → close → actual reconcile → evidence → contiguous coverage → request commit
Any failure before commit: whole request rollback; no certificate or committed Submitted intermediate
Invalid historical member: extraction fails / MM/MTS Needs Review; no silent exclusion
Evaluation request → immutable Completed Evaluation OR explicit failure (no Version approval)
Signed preview → revalidated Save → immutable-content Draft Version → explicit manager approval → optional Superseded
```

Native source review supports this request boundary but cannot establish installed-site atomicity: configurable hooks, external indexes, notifications and jobs require mandatory rollback/side-effect tests in a confirmed authorized isolated site. No runtime gate is satisfied by this design document.
