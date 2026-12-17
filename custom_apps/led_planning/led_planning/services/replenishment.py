"""Durable, database-backed ownership of a native replenishment draft."""
import hashlib
import json
from decimal import Decimal

import frappe


def _hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def base_identity(company, rec, warehouse):
    # demand id is the stable pegging root.  Requirement IDs are deliberately
    # excluded because they are local to a calculated run.
    return _hash({"company": company, "action": rec["action"], "item": rec["item"], "warehouse": warehouse,
                  "date": rec["date"], "demand": rec.get("demand_id", "")})


def allocation_scope(company, item, warehouse):
    """Stable lock identity shared by every obligation for this stock scope."""
    return _hash({"kind":"allocation-scope-v1", "company":company, "item":item, "warehouse":warehouse})


def _native_is_live(claim, *, expected_child=None):
    """Prove a canonical owned Draft without rewriting historical links.

    A deleted/cancelled/amended/submitted target is not silently replaced.
    Existing execution lineage has a separate, conservative read contract.
    """
    from led_planning.engine.explosion import PlanningError
    from led_planning.services.stock_quantity import verify_request

    if not claim.native_name or claim.native_doctype != "Material Request":
        frappe.throw("Native replenishment link is missing or unsupported; Needs Review.")
    status = frappe.db.get_value("Material Request", claim.native_name, "docstatus", for_update=True)
    if status is None:
        frappe.throw("Native replenishment link is missing; Needs Review.")
    if status != 0:
        frappe.throw("Submitted or cancelled Material Request is not a draft; replan and review its execution lineage.")
    frappe.has_permission("Material Request", ptype="read", doc=claim.native_name, throw=True)
    doc = frappe.get_doc("Material Request", claim.native_name, for_update=True)
    try:
        verify_request(doc, claim.covered_qty,
                       expected_item=claim.item_code, expected_warehouse=claim.warehouse,
                       expected_date=claim.requirement_date, expected_company=claim.company,
                       expected_action=claim.action, expected_child=expected_child)
        if getattr(claim, "base_key", None) != base_identity(claim.company,
                {"action": claim.action, "item": claim.item_code,
                 "date": str(claim.requirement_date), "demand_id": claim.demand_id}, claim.warehouse):
            raise PlanningError("Needs Review: Claim obligation identity is inconsistent.")
    except PlanningError as exc:
        frappe.throw(str(exc))
    return True


def _lock_obligation(base, *, timeout=15):
    """Serialize all quantities for an obligation through commit or rollback.

    The per-delta unique index alone cannot serialize concurrent requests for
    different quantities. MariaDB named locks also protect the initially empty
    claim set. A locking read below avoids an older REPEATABLE READ snapshot.
    """
    if frappe.db.db_type != "mariadb":
        frappe.throw("Replenishment draft creation requires MariaDB obligation locking.")
    name = "led:" + base[:60]
    held = getattr(frappe.local, "led_replenishment_locks", None)
    if held is None:
        held = frappe.local.led_replenishment_locks = set()
    if name in held:
        return
    if frappe.db.sql("SELECT GET_LOCK(%s, %s)", (name, timeout))[0][0] != 1:
        frappe.throw("Replenishment obligation is busy; retry the transaction.")
    held.add(name)
    database = frappe.db

    def release():
        try:
            database.sql("SELECT RELEASE_LOCK(%s)", (name,))
        finally:
            held.discard(name)

    database.after_commit.add(release)
    database.after_rollback.add(release)


def claim_existing_or_create(run, rec, index, warehouse, *, max_additional=None):
    """Atomically reuse live coverage or reserve an additional obligation.

    A smaller/equal rerun reuses live coverage. A larger rerun creates only the
    delta, represented by a deterministic second identity. Unique DB keys make
    simultaneous calls converge after retrying the duplicate-key winner.
    """
    from led_planning.services.release_sources import require_creation
    require_creation()
    # Server-owned Claim can be inserted only through an authorized MRP draft flow.
    run.check_permission("write")
    frappe.only_for(["Manufacturing Manager", "System Manager", "LED Production Manager", "LED Production Planner"])
    frappe.has_permission("Material Request", ptype="create", throw=True)
    frappe.has_permission("Company", ptype="read", doc=run.company, throw=True)
    frappe.has_permission("Warehouse", ptype="read", doc=warehouse, throw=True)
    frappe.has_permission("Item", ptype="read", doc=rec["item"], throw=True)
    base = base_identity(run.company, rec, warehouse)
    required = Decimal(str(rec["qty"]))
    # Serialize claims from different dates and owners for the same stock
    # scope. This lock alone does not make cross-window netting safe; callers
    # must still re-read and allocate current coverage under the lock.
    _lock_obligation(allocation_scope(run.company, rec['item'], warehouse))
    _lock_obligation(base)
    claims = frappe.db.sql("SELECT name FROM `tabLED Replenishment Claim` WHERE base_key=%s ORDER BY creation, name FOR UPDATE", base, as_dict=True)
    prior_review = json.loads(run.review_json or "{}").get(str(index), {})
    if not claims and prior_review.get("draft"):
        frappe.throw("Existing draft has no durable replenishment claim; review required.")
    live, covered = [], Decimal(0)
    for row in claims:
        claim = frappe.get_doc("LED Replenishment Claim", row.name, for_update=True)
        if claim.state == "Active" and _native_is_live(claim):
            live.append(claim); covered += Decimal(str(claim.covered_qty))
        elif claim.state == "Active":
            claim.db_set("state", "Cancelled")
    if covered >= required and live:
        chosen = next((claim for claim in live if Decimal(str(claim.covered_qty)) >= required), live[0])
        return chosen, Decimal(0), True, live
    additional = required - covered
    if max_additional is not None:
        additional = min(additional, max_additional)
    if additional <= 0:
        frappe.throw("Existing coverage leaves no additional quantity for this recommendation.")
    # A cancelled/deleted draft retains its historical unique identity. A new
    # generation avoids colliding with that retired claim after coverage drops.
    identity = _hash({"base": base, "covered_before": str(covered), "additional": str(additional), "generation": len(claims)})
    try:
        claim = frappe.get_doc({"doctype": "LED Replenishment Claim", "identity_key": identity, "base_key": base,
                                "company": run.company, "action": rec["action"], "item_code": rec["item"], "warehouse": warehouse,
                                "requirement_date": rec["date"], "demand_id": rec.get("demand_id", ""), "covered_qty": float(additional),
                                "source_run": run.name, "recommendation_index": int(index), "state": "Active"})
        # Claim has read-only DocPerm; only this vetted internal workflow creates it.
        claim.insert(ignore_permissions=True)
        return claim, additional, False, live
    except frappe.DuplicateEntryError:
        # A writer that bypassed the obligation lock won the identity. The
        # entire request must roll back before a fresh retry can see it.
        frappe.throw("Concurrent replenishment conflict; roll back and retry the transaction.")
