"""Fail-closed read boundaries for MRP snapshots containing warehouse scope."""
from contextvars import ContextVar
import json

import frappe
import frappe.share
from frappe.core.doctype.user_permission.user_permission import get_user_permissions
from led_planning.engine.material_planning import PURPOSE
from led_planning.services.planning_reads import planning_reads, proven


_LINEAGE_DOCUMENTS = {
    "claim": "LED Replenishment Claim",
    "request": "Material Request",
    "purchase_order": "Purchase Order",
    "receipt": "Purchase Receipt",
    "work_order": "Work Order",
    "stock_entry": "Stock Entry",
    "delivery_note": "Delivery Note",
    "ledger": "Stock Ledger Entry",
}


# Only Dashboard reads install an admission check. Normal MRP authorization
# keeps using the same scope, reference checks and Frappe permissions.
scope_reference_admission = ContextVar("mrp_scope_reference_admission", default=None)


def _scope_reference_readable(doctype, name, user):
    admit = scope_reference_admission.get()
    if admit is not None:
        admit(doctype, (name,))
    seen = proven(user)
    if seen is not None and (doctype, name) in seen:
        return True
    readable = frappe.has_permission(doctype, ptype="read", doc=name, user=user)
    if readable and seen is not None:
        seen.add((doctype, name))
    return readable


def _legacy_mts_evidence_allowed(*payloads, user):
    """Guard old raw evidence on both the form and list/REST read paths."""
    references = set()

    def collect(value, in_trace=False):
        if isinstance(value, list):
            for row in value:
                collect(row, in_trace)
        elif isinstance(value, dict):
            for key, child in value.items():
                if in_trace and key in _LINEAGE_DOCUMENTS and child:
                    if not isinstance(child, str):
                        raise ValueError("Invalid lineage reference")
                    references.add((_LINEAGE_DOCUMENTS[key], child))
                collect(child, in_trace or key in {
                    "purchase_reconciliation", "manufacturing_reconciliation",
                    "completed_manufacturing_requests", "lineage", "deliveries",
                })

    for payload in payloads:
        if "mts" in payload:
            collect(payload)
    return all(_scope_reference_readable(doctype, name, user)
               for doctype, name in sorted(references))


def _parse_object(value):
    if not value:
        return {}
    obj = json.loads(value) if isinstance(value, str) else value
    if not isinstance(obj, dict):
        raise ValueError("Invalid planning scope")
    return obj


def _scope_allowed(doc, user):
    if user == "Administrator":
        return True
    try:
        inputs = _parse_object(doc.get("input_json"))
        snapshot = _parse_object(doc.get("snapshot_json"))
        company = doc.get("company")
        if company and not frappe.has_permission("Company", ptype="read", doc=company, user=user):
            return False
        if snapshot.get("company") and snapshot["company"] != company:
            return False
        warehouses = []
        for obj in (inputs, snapshot):
            if "warehouses" in obj:
                values = obj["warehouses"]
                if not isinstance(values, list) or any(not isinstance(w, str) or not w for w in values):
                    return False
                warehouses.extend(values)
            mts = obj.get("mts") or {}
            if not isinstance(mts, dict):
                return False
            if mts.get("fg_warehouse"):
                warehouses.append(mts["fg_warehouse"])
            for entry in mts.get("items", []):
                if isinstance(entry, dict) and entry.get("warehouse"):
                    warehouses.append(entry["warehouse"])
            for field in ("bin_snapshot", "reservation_snapshot"):
                for entry in obj.get(field, []):
                    if not isinstance(entry, dict) or not entry.get("warehouse"):
                        return False
                    warehouses.append(entry["warehouse"])
        if any(not isinstance(w, str) or not w for w in warehouses):
            return False
        if doc.get("mode") != "ERPNext" and get_user_permissions(user).get("Warehouse"):
            # Linked Plan and arbitrary Snapshot JSON have additional lineage
            # shapes whose warehouse ownership cannot yet be proven here.
            return False
        if doc.get("mode") in ("ERPNext", "Linked Plan") and (not company or not warehouses):
            return False
        if not company and get_user_permissions(user).get("Company"):
            return False
        if not warehouses and get_user_permissions(user).get("Warehouse"):
            return False
        for warehouse in set(warehouses):
            if not frappe.has_permission("Warehouse", ptype="read", doc=warehouse, user=user):
                return False
            wh_company = frappe.db.get_value("Warehouse", warehouse, "company")
            if company and wh_company != company:
                return False
        # A review can retain a native link in its history independently of
        # the current draft. Apply the same restriction to list and form reads.
        requests = set()
        for review in _parse_object(doc.get("review_json")).values():
            if not isinstance(review, dict):
                return False
            if review.get("draft"):
                requests.add(review["draft"])
            for event in review.get("history", ()):
                if event.get("doctype") == "Material Request":
                    requests.add(event.get("name"))
        if any(not isinstance(name, str) or not name or not _scope_reference_readable(
                "Material Request", name, user) for name in requests):
            return False
        forecasts = [inputs.get("forecast_version"), (inputs.get("mts") or {}).get("forecast_version")]
        version = snapshot.get("forecast_version")
        if isinstance(version, dict):
            forecasts.append(version.get("name"))
        elif version:
            forecasts.append(version)
        for forecast in filter(None, forecasts):
            if not isinstance(forecast, str) or not _scope_reference_readable("LED Forecast Version", forecast, user):
                return False
        if snapshot.get("purpose") == PURPOSE or snapshot.get("source_documents"):
            if snapshot.get("purpose") == PURPOSE and any(get_user_permissions(user).values()):
                return False
            allowed = {"Item", "BOM", "Material Request", "LED Replenishment Claim",
                       "Purchase Order", "Purchase Receipt", "Work Order", "Sales Order",
                       "Delivery Note", "Production Plan", "Stock Entry"}
            for doctype, name in snapshot["source_documents"]:
                if doctype not in allowed or not _scope_reference_readable(doctype, name, user):
                    return False
        if "mts" in snapshot or inputs.get("mts"):
            if not _legacy_mts_evidence_allowed(snapshot, _parse_object(doc.get("result_json")), user=user):
                return False
        return True
    except (ValueError, TypeError, AttributeError, KeyError, frappe.DoesNotExistError, frappe.PermissionError):
        return False


def has_permission(doc, ptype=None, user=None, debug=False):
    with planning_reads():  # One decision names the same forecast, orders and items many times.
        allowed = _scope_allowed(doc, user or frappe.session.user)
    if not allowed:
        # Raising also prevents Frappe's DocShare fallback from overriding denial.
        raise frappe.PermissionError("MRP run contains an unauthorized or ambiguous planning scope")
    return True


def query_conditions(user=None, doctype=None):
    user = user or frappe.session.user
    if user == "Administrator":
        return ""
    # Frappe ORs shared records after query conditions; fail closed rather than
    # letting an existing direct/everyone share bypass this scope boundary.
    if frappe.share.get_shared("LED MRP Run", user):
        raise frappe.PermissionError("Shared MRP runs require administrative review")
    rows = frappe.db.sql("""SELECT name, company, mode, input_json, snapshot_json, result_json, review_json
        FROM `tabLED MRP Run`""", as_dict=True)
    with planning_reads():
        allowed = [row.name for row in rows if _scope_allowed(row, user)]
    if not allowed:
        return "1=0"
    return "`tabLED MRP Run`.`name` IN (" + ",".join(frappe.db.escape(n) for n in allowed) + ")"
