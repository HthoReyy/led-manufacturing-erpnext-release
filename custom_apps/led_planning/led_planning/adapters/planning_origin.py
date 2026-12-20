"""Where the material plan behind a Work Order came from. Reads only; it creates and reserves nothing.

The chain is made of stored identities, never of dates or similar quantities:
Work Order -> Sales Order row -> demand of a released MRP Run -> Claim -> Material Request row -> Purchase Order -> Receipt.
It proves what a purchase was planned for. Received stock is shared, so it does not say which order used it.
"""
import json

import frappe

from led_planning.adapters import production_sources as sources
from led_planning.engine import production_readiness as engine

ROLES = ("System Manager", "Manufacturing Manager", "LED Production Planner", "LED Production Manager")
RELEASE, CLAIM, RUN = "LED Operational Release", "LED Replenishment Claim", "LED MRP Run"


def _loads(value, default):
    return json.loads(value) if value else default


def released(company):
    """Every request row that Feature 003 released for the Company, by Claim."""
    if not frappe.db.exists(RELEASE, company):
        return {}
    domain = frappe.db.get_value(RELEASE, company, ["issued_manifest_json", "history_json"], as_dict=True)
    entries = _loads(domain.issued_manifest_json, [])
    for event in _loads(domain.history_json, []):
        entries.extend(event.get("previous_issued", []))
    return {entry["claim"]: entry for entry in entries}


def demand_of(snapshot, prefix):
    """Demand rows of one Sales Order row, and how much forecast each one replaced on its date."""
    used = {(row["item"], row["date"]): row for row in snapshot.get("forecast_consumption", ())}
    return {row["id"]: {**row, "forecast": used.get((row["item"], row["date"]))}
            for row in snapshot.get("demands", ()) if str(row.get("source", "")).startswith(prefix)}


def _orders(row):
    """Submitted Purchase Order rows and Receipts of one Material Request row."""
    lines = frappe.get_all("Purchase Order Item", filters={"material_request_item": row, "docstatus": 1},
                           fields=["name", "parent", "stock_qty", "received_qty", "conversion_factor", "schedule_date"], order_by="parent, idx")
    receipts = sources._by(frappe.get_all("Purchase Receipt Item", filters={"purchase_order_item": ["in", [x.name for x in lines]], "docstatus": 1},
                                          fields=["purchase_order_item", "parent", "stock_qty"], order_by="parent, idx"), "purchase_order_item") if lines else {}
    return [(line, receipts.get(line.name, [])) for line in lines]


@frappe.whitelist(methods=["GET"])
def get_origin(work_order):
    frappe.only_for(ROLES)
    order = frappe.db.get_value("Work Order", work_order, ["name", "company", "sales_order", "sales_order_item", "production_plan"], as_dict=True) \
        if isinstance(work_order, str) and work_order else None
    if not order or not frappe.has_permission("Work Order", "read", doc=order.name):
        frappe.throw("This Work Order is not available to you.", frappe.PermissionError)
    sources.require_company(order.company)
    visible = sources.Visible(order.company)
    show = lambda doctype, name: name if visible.reads(doctype, name) else None
    result = {"work_order": order.name, "sales_order": show("Sales Order", order.sales_order),
              "production_plan": show("Production Plan", order.production_plan), "state": "No customer order", "rows": []}
    if not order.sales_order:
        return result
    if not result["sales_order"]:
        return {**result, "state": "Hidden"}
    result["state"], entries = "No released purchase", released(order.company)
    prefix = f"Sales Order:{order.sales_order}:" + (order.sales_order_item or "")
    claims = frappe.get_all(CLAIM, filters={"name": ["in", list(entries)], "company": order.company, "action": "Purchase"},
        fields=["name", "source_run", "demand_id", "item_code", "covered_qty", "requirement_date", "native_name"], order_by="requirement_date, name") if entries else []
    # Only plans that name this Sales Order are opened; a saved plan is large.
    names = sorted({claim.source_run for claim in claims})
    runs = {run.name: run for run in frappe.get_all(RUN, filters={"name": ["in", names], "snapshot_json": ["like", f"%Sales Order:{order.sales_order}:%"]},
        fields=["name", "as_of_date", "snapshot_json"])} if names else {}
    demand = {}
    for run in runs.values():
        snapshot = _loads(run.snapshot_json, {})
        run.forecast, demand[run.name] = (snapshot.get("forecast_version") or {}).get("name"), demand_of(snapshot, prefix)
    for claim in claims:
        need = demand.get(claim.source_run, {}).get(claim.demand_id)
        if not need:
            continue
        run, entry = runs[claim.source_run], entries[claim.name]
        if not visible.reads(RUN, run.name) or not visible.reads("Material Request", claim.native_name):
            result["state"] = "Hidden"
            continue
        proposal = frappe.get_all("LED Procurement Proposal", filters={"source_run": run.name, "item_code": claim.item_code, "company": order.company,
            "state": ["in", ["Approved", "Superseded"]]}, pluck="name", order_by="approved_at desc", limit=1)
        used = need["forecast"] or {}
        result["rows"].append({"item": claim.item_code, "qty": engine.text(engine.number(claim.covered_qty)),
            "uom": entry.get("stock_uom"), "required_date": str(claim.requirement_date), "demand_date": need["date"],
            "demand_qty": need["qty"], "forecast_replaced": used.get("consumed_qty"),
            "run": run.name, "planned_on": str(run.as_of_date), "forecast_version": show("LED Forecast Version", run.forecast),
            "proposal": show("LED Procurement Proposal", proposal[0]) if proposal else None, "material_request": claim.native_name,
            "orders": [{"name": show("Purchase Order", line.parent), "qty": engine.text(engine.number(line.stock_qty)),
                        "received": engine.text(sum((engine.number(r.stock_qty) for r in receipts), engine.number(0))), "date": str(line.schedule_date),
                        "receipts": [show("Purchase Receipt", r.parent) for r in receipts]} for line, receipts in _orders(entry["material_request_item"])]})
    if result["rows"]:
        result["state"] = "Planned"
    return result
