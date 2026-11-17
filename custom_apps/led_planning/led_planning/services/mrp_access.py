"""Fail-closed read boundaries for MRP snapshots containing warehouse scope."""
import json

import frappe
import frappe.share
from frappe.core.doctype.user_permission.user_permission import get_user_permissions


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
        forecasts = [inputs.get("forecast_version"), (inputs.get("mts") or {}).get("forecast_version")]
        version = snapshot.get("forecast_version")
        if isinstance(version, dict):
            forecasts.append(version.get("name"))
        elif version:
            forecasts.append(version)
        for forecast in filter(None, forecasts):
            if not isinstance(forecast, str) or not frappe.has_permission("LED Forecast Version", ptype="read", doc=forecast, user=user):
                return False
        return True
    except (ValueError, TypeError, AttributeError, KeyError, frappe.DoesNotExistError):
        return False


def has_permission(doc, ptype=None, user=None, debug=False):
    if not _scope_allowed(doc, user or frappe.session.user):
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
    rows = frappe.db.sql("""SELECT name, company, mode, input_json, snapshot_json
        FROM `tabLED MRP Run`""", as_dict=True)
    allowed = [row.name for row in rows if _scope_allowed(row, user)]
    if not allowed:
        return "1=0"
    return "`tabLED MRP Run`.`name` IN (" + ",".join(frappe.db.escape(n) for n in allowed) + ")"
