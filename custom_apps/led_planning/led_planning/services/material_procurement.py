"""Reconcile purchase documents shared by the MM and PP calculations."""

import json
from contextlib import contextmanager
from decimal import Decimal

import frappe

from led_planning.adapters.purchase_lineage import _check_purchase_approval, reconcile_purchase_request
from led_planning.engine.explosion import PlanningError
from led_planning.engine.material_planning import DEMAND_PREFIX, PURPOSE
from led_planning.services.mts_access import require_source_read
from led_planning.services.replenishment import _hash, _lock_obligation, base_identity


def scoped_purchase_requests(company, snapshot):
    rows = frappe.db.sql("""
        SELECT DISTINCT mr.name, mri.item_code, mr.docstatus, mr.material_request_type,
            EXISTS (SELECT 1 FROM `tabLED Replenishment Claim` claim
                WHERE claim.native_name=mr.name AND claim.native_doctype='Material Request'
                AND claim.state='Active' AND claim.demand_id LIKE %(prefix)s) AS mm_purchase
        FROM `tabMaterial Request Item` mri JOIN `tabMaterial Request` mr ON mr.name=mri.parent
        WHERE mr.company=%(company)s AND mr.docstatus<2 AND mr.status NOT IN ('Stopped','Cancelled')
        AND mr.material_request_type='Purchase' AND mri.warehouse IN %(warehouses)s
        AND mri.item_code IN %(items)s
        ORDER BY mr.name, mri.item_code
        """, {"company": company, "warehouses": tuple(snapshot["warehouses"]),
              "items": tuple(snapshot["boms"]), "prefix": DEMAND_PREFIX + "%"}, as_dict=True)
    from led_planning.services.release_normalization import excluded
    return [row for row in rows if not excluded("Material Request", row.name)]


def _verify_mm_source(doc, claim, line, requested):
    def fail(reason):
        raise PlanningError(f"{doc.name}: {reason}; review the purchase lineage.")

    run = frappe.get_doc("LED MRP Run", claim.source_run)
    try:
        inputs = json.loads(run.input_json)
        snapshot = json.loads(run.snapshot_json)
        plan = snapshot["material_planning"]
        if (snapshot.get("purpose") != PURPOSE or not inputs.get("forecast_version")
                or plan["purchase_warehouse"] != line.warehouse
                or snapshot["forecast_version"]["name"] != inputs["forecast_version"]
                or claim.base_key != base_identity(doc.company, {
                    "action": "Purchase", "item": line.item_code, "date": str(line.schedule_date),
                    "demand_id": claim.demand_id}, line.warehouse)):
            raise ValueError
    except (TypeError, ValueError, KeyError):
        fail("Material Planning source does not match the request")
    _check_purchase_approval(doc, claim, line, requested, fail)


def _read_mm_request(name, company, snapshot):
    require_source_read("Material Request", name)
    doc = frappe.get_doc("Material Request", name)
    claims = frappe.get_all("LED Replenishment Claim", filters={
        "native_doctype": "Material Request", "native_name": name, "state": "Active",
    }, fields=["name", "company", "item_code", "warehouse", "action", "covered_qty", "source_run",
               "demand_id", "requirement_date", "recommendation_index", "base_key"], limit=2)
    if (len(claims) != 1 or len(doc.items) != 1 or doc.company != company or doc.docstatus not in (0, 1)
            or doc.material_request_type != "Purchase" or doc.amended_from):
        raise PlanningError(f"{name}: ambiguous Material Planning request. Review its source.")
    claim, line = claims[0], doc.items[0]
    policy = snapshot["policies"].get(line.item_code, {})
    requested = Decimal(str(line.stock_qty or 0))
    if (claim.company != company or claim.action != "Purchase" or not claim.demand_id.startswith(DEMAND_PREFIX)
            or claim.item_code != line.item_code or claim.warehouse != line.warehouse
            or str(claim.requirement_date) != str(line.schedule_date)
            or Decimal(str(claim.covered_qty)) != requested or requested <= 0
            or line.item_code not in snapshot["boms"] or snapshot["boms"][line.item_code] is not None
            or line.warehouse not in snapshot["warehouses"] or line.uom != policy.get("stock_uom")
            or line.stock_uom != line.uom or Decimal(str(line.conversion_factor or 0)) != 1
            or Decimal(str(line.qty or 0)) != requested
            or any(line.get(field) for field in ("production_plan", "sales_order", "project"))):
        raise PlanningError(f"{name}: request dates, quantities or sourcing changed. Review its source.")
    require_source_read("LED Replenishment Claim", claim.name)
    _verify_mm_source(doc, claim, line, requested)
    trace = {"request": name, "claim": claim.name, "item": line.item_code, "supplies": [],
             "validated_sources": [], "orders": [], "received": "0", "outstanding": "0",
             "unconverted": str(requested), "date": str(line.schedule_date), "warehouse": line.warehouse,
             "request_status": "Draft" if doc.docstatus == 0 else "Submitted", "demand_id": claim.demand_id}
    if doc.docstatus == 1:
        trace.update(reconcile_purchase_request(name, company, snapshot, set(),
            authorize_source=require_source_read, material_pool=True))
    return trace


def read_purchases(company, snapshot, requests, *, flag_unmanaged=False):
    traces, blockers = [], {}
    seen = set()
    issues = {}
    for row in requests:
        if row.mm_purchase:
            if row.name not in seen:
                seen.add(row.name)
                try:
                    traces.append(_read_mm_request(row.name, company, snapshot))
                except (PlanningError, frappe.DoesNotExistError) as exc:
                    issues[row.name] = str(exc)
            if row.name in issues:
                blockers.setdefault(row.item_code, []).append(issues[row.name])
        elif flag_unmanaged:
            require_source_read("Material Request", row.name)
            doc = frappe.get_doc("Material Request", row.name)
            if any(line.item_code == row.item_code and line.warehouse in snapshot["warehouses"]
                   and (not doc.docstatus or Decimal(str(line.stock_qty or 0)) > Decimal(str(line.received_qty or 0)))
                   for line in doc.items):
                blockers.setdefault(row.item_code, []).append(
                    f"Review open Purchase Material Request {row.name} before issuing more for this item.")
    return traces, blockers


def request_balances(traces):
    return [{"name": trace["request"], "item": trace["item"], "date": trace["date"],
             "qty": trace["unconverted"], "warehouse": trace["warehouse"], "status": trace["request_status"],
             "demand_id": trace["demand_id"]} for trace in traces if Decimal(trace["unconverted"]) > 0]


def add_purchase_supplies(snapshot, traces):
    verified = {source for trace in traces for source in trace["validated_sources"]}
    snapshot["exceptions"] = [issue for issue in snapshot["exceptions"] if issue.get("supply_source") not in verified]
    existing = {supply["source"] for supply in snapshot["supplies"]}
    for trace in traces:
        for supply in trace["supplies"]:
            if supply["source"] in existing:
                raise PlanningError("Duplicate confirmed purchase supply. Review its references.")
            snapshot["supplies"].append(supply)
            existing.add(supply["source"])


@contextmanager
def current_purchase_read(company):
    """Read current committed sources after obtaining the purchase workflow lock.

    The writer's MariaDB transaction may already have a repeatable-read view.
    Keep its locks and transaction open while the read-only connection checks supply.
    """
    from led_planning.services.release_sources import current
    proof = current()
    if proof and proof.reader_open:
        if proof.company != company or frappe.local.db is not proof.reader:
            raise PlanningError("Operational proof reader scope mismatch")
        yield
        return
    _lock_obligation(_hash({"purchase_workflow": company}))
    writer = frappe.local.db
    frappe.connect(set_admin_as_user=False)
    reader = frappe.local.db
    try:
        reader.begin(read_only=True)
        yield
    finally:
        frappe.local.db = writer
        reader.close()
