# Operational release contract

**Approved contract.** Implemented endpoints, supported boundaries and verification are recorded in [the completion report](../completion-report.md). Existing public issuance/review endpoints retain their route names and result fields where safe; additional context is server-derived. Readable exact existing-link inspection is separate from creating issuance.

## API and actor matrix

| Action | Proposed location | Inputs | Actor / result |
|---|---|---|---|
| get_release_status | led_planning.api / services.release_control | Company | Existing scoped run reader; business state and authorized active-run link, never raw control JSON or hidden counts. |
| activate_operational_release | same service | run_name, expected_revision, expected_modified | Existing MRP reviewer role + run Write + source scope; fresh fenced proof, terminal conservation; returns Company revision and active run. No new native document. |
| review_recommendation / review_material_purchases | existing MRP Run controller | current arguments plus expected_release_revision/expected_modified for operational review | Existing reviewer; review records material digest/revision/stable identity. What-if review cannot authorize issue. |
| create_recommendation_draft / create_material_purchase_requests | existing controller | current selected index/warehouse or indexes plus expected_release_revision | Existing Planner with run Write/MR Create; activate proof guard, whole-domain/current-batch validation then canonical native Draft and atomic Claim/review/manifest. Max 50 unique indexes. |
| inspect/retry existing draft | existing readable-reuse service | run/index/warehouse | Existing allowed reader; exact authorized canonical link only. No new native/Claim/history writes. A stale/inactive run cannot create more coverage. |
| calculate_scenario / Scenario.calculate | existing API/controller | existing arguments | Always unsupported for new coarse calculation before simulate or save. No mutation, even Administrator via public API. |

Inputs never accept a client digest, proof flag, lock handle, enabled profile, source table name or forced active flag as authority. Role membership alone does not override source/target access. Guard low-level creation helpers too, including mts_delta.create_draft and generic controller storage, so an alternate route cannot bypass admission. Unsupported generic ERPNext, Snapshot and Linked Plan creating paths return review/unavailable; no automatic fallback to their old storage path.

## Atomic and retry semantics

One outer writer transaction owns authority, native MR Draft, canonical stock proof, Claim and allocation links when already supported, review JSON and manifest. A batch is all-or-nothing. No intermediate commit, partial success response, callback that commits a detached reader or native posting. Transaction-local release context is private and nonnestable. Lock helpers and source readers receive it through internal scope, not client flags.

Exact committed retry requires matching Company/revision/obligation/native child and permission proof. Return existing native link without creation. Different selection/quantity/identity after material change returns Replan Required; no automatic adjusted draft. Idempotency identity is server-derived from stable obligations and revision, not indexes or client-generated keys alone. Concurrent requests re-read committed manifest after ordered gate acquisition. On unknown commit outcome, new request inspects the exact committed evidence; never guesses absence from an earlier snapshot.

## User-facing outcomes

| Code | Meaning | State effect |
|---|---|---|
| RELEASED / EXISTING | Exact canonical authorized Draft created or proved existing | Atomic release / no new write on exact inspection |
| REPLAN_REQUIRED | Material state/approved quantity or date differs | No new business state; recalculate and renew review |
| NEEDS_REVIEW | Unsupported UOM, lifecycle, overlap or lineage | No rewrite or replacement |
| WHAT_IF_ONLY | Run/mode/revision has no operational authority | No issue |
| RELEASE_UNAVAILABLE | Disabled/unproved/schema/cap/dependency/lock-budget incompatibility | Full rollback; generic message, no source counts or foreign identities |
| RETRYABLE_CONFLICT | Timed out/deadlock/duplicate race; previous transaction aborted | New request repeats full permission/freshness proof |
| PERMISSION_DENIED | Missing existing source/target/role rights | No protected links/counts/quantities |
| SCENARIO_UNSUPPORTED | Coarse calculation disabled | Stored scenario unchanged |

Native Frappe validation errors retain authorized actionable context without raw technical tokens. Normal UI uses persistent labels for What-if / Operational release, stale/review/unavailable messages and a manager activation action on MRP Run, not a new Workspace. Technical hashes/profile IDs/JSON remain in authorized audit detail. Business success never implies submitted procurement or physical stock reservation.

## Scenario presentation

Remove/replace MRP Run's Create non-posting scenario and coarse Calculate action with limitation text and existing Production Control entry when permitted. Display legacy label before any old numeric result; do not summarize old late_quantity or material-shortage totals as current KPIs. Raw original result_json remains readable in authorized history with the warning. Block both direct public API and controller calculation. Production Control capacity comparison keeps existing permissions, quantities, due-date/undated and one-operation restrictions.
