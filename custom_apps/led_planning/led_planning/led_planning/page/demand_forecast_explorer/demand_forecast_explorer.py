"""Desk API for a single approved, permission-checked forecast version."""
import json

import frappe

from led_planning.engine.forecast_explorer import aggregate, iso_date, read_daily


@frappe.whitelist(methods=["GET", "POST"])
def report(company, version=None, items=None, from_date=None, to_date=None, granularity="Monthly"):
    if not isinstance(company, str) or not company:
        frappe.throw("Select a company.")
    frappe.get_doc("Company", company).check_permission("read")
    if not version:
        latest = frappe.get_list("LED Forecast Version", filters={"company": company, "status": "Approved"},
                                 pluck="name", order_by="creation desc, name desc", limit_page_length=1)
        if not latest:
            return {"version": None}
        version = latest[0]
    if not isinstance(version, str):
        frappe.throw("Select an approved forecast version.")
    doc = frappe.get_doc("LED Forecast Version", version)
    doc.check_permission("read")
    if doc.company != company or doc.status != "Approved":
        frappe.throw("Select an approved forecast version belonging to the selected company.")
    try:
        daily = read_daily(doc.forecast_json, doc.forecast_origin, doc.planning_horizon)
    except ValueError as exc:
        frappe.throw(str(exc))
    visible = frappe.get_list("Item", filters={"name": ["in", list(daily)]},
                              fields=["item_code", "item_name", "stock_uom"],
                              order_by="item_code asc", limit_page_length=0)
    if not visible:
        frappe.throw("No readable forecast items in this version.", frappe.PermissionError)
    by_code = {item.item_code: item for item in visible}
    coverage_start = min(min(daily[code]) for code in by_code)
    coverage_end = max(max(daily[code]) for code in by_code)
    try:
        if isinstance(items, str):
            items = json.loads(items)
        if items is not None and (not isinstance(items, list) or any(
            not isinstance(code, str) or code not in by_code for code in items
        )):
            raise ValueError("Select items available in this forecast version.")
        selected = [by_code[code] for code in dict.fromkeys(items)] if items else visible
        start = coverage_start if from_date is None else iso_date(from_date)
        end = coverage_end if to_date is None else iso_date(to_date)
        if start < coverage_start or end > coverage_end:
            raise ValueError("Select dates inside this version's forecast coverage.")
        result = aggregate(daily, selected, start, end, granularity)
    except json.JSONDecodeError:
        frappe.throw("Select items from the forecast item list.")
    except ValueError as exc:
        frappe.throw(str(exc))
    return {
        **result, "version": doc.name, "status": doc.status, "method": doc.method,
        "origin": str(doc.forecast_origin), "coverage_start": coverage_start.isoformat(),
        "coverage_end": coverage_end.isoformat(), "items": visible, "from_date": start.isoformat(),
        "to_date": end.isoformat(), "granularity": granularity,
    }
