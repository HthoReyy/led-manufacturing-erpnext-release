"""Reads BOM, prices, machines and calendars from ERPNext for the engine."""
from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate

STANDARD_LIST = "Standard Buying"


def product_structure(bom_no):
    """Purchased materials per unit, operations in process order, and the BOM levels for the material explosion."""
    materials, operations, levels = defaultdict(float), [], {}

    def visit(name, quantity, depth, path):
        bom = frappe.get_cached_doc("BOM", name)
        if bom.item in path:
            frappe.throw(_("BOM {0} contains itself.").format(name))
        components = []
        for line in bom.items:
            per_unit = flt(line.stock_qty) / flt(bom.quantity)
            components.append({"item": line.item_code, "stock_qty": str(per_unit)})
            if line.bom_no:
                visit(line.bom_no, quantity * per_unit, depth + 1, (*path, bom.item))
            else:
                materials[line.item_code] += quantity * per_unit
                levels[line.item_code] = None
        levels[bom.item] = {"name": name, "output_qty": "1", "components": components}
        for step in bom.operations:
            operations.append({"depth": depth, "idx": step.idx, "operation": step.operation, "machine": step.workstation,
                               "minutes": flt(step.time_in_mins) / flt(bom.quantity) * quantity, "rate": flt(step.hour_rate)})

    visit(bom_no, 1.0, 0, ())
    operations.sort(key=lambda o: (-o["depth"], o["idx"]))
    return dict(materials), operations, levels


def standard_rate(item):
    """Standard price of a material: the general buying price, without a supplier."""
    price = frappe.db.get_value("Item Price", {"item_code": item, "price_list": STANDARD_LIST, "supplier": ["is", "not set"]},
                                "price_list_rate", order_by="valid_from desc")
    return flt(price) or flt(frappe.db.get_value("Item", item, "valuation_rate"))


def supplier_offers(item, company, day):
    """Valid supplier prices of a material in the company currency and its stock UOM."""
    currency = frappe.get_cached_value("Company", company, "default_currency")
    uom, minimum = frappe.get_cached_value("Item", item, ["stock_uom", "min_order_qty"])
    offers = {}
    for price in frappe.get_all("Item Price", {"item_code": item, "buying": 1, "supplier": ["is", "set"], "currency": currency, "uom": uom},
                                ["supplier", "price_list_rate", "lead_time_days", "packing_unit", "valid_from", "valid_upto"], order_by="valid_from desc"):
        if (price.valid_from and getdate(price.valid_from) > day) or (price.valid_upto and getdate(price.valid_upto) < day) or price.supplier in offers:
            continue
        supplier = frappe.get_cached_doc("Supplier", price.supplier)
        if supplier.disabled or supplier.on_hold:
            continue
        offers[price.supplier] = {"supplier": price.supplier, "supplier_name": supplier.supplier_name, "rate": flt(price.price_list_rate),
            "lead_days": cint(price.lead_time_days), "pack": cint(price.packing_unit), "minimum": flt(minimum), "on_time": flt(supplier.get("on_time_rate"))}
    return list(offers.values())


def holidays(name):
    return {getdate(d) for d in frappe.get_all("Holiday", {"parent": name, "parenttype": "Holiday List"}, pluck="holiday_date")} if name else set()


def company_calendar(company):
    closed = holidays(frappe.get_cached_value("Company", company, "default_holiday_list"))
    return lambda day: day not in closed


def machines(company, used):
    """Machines of the plan and every machine that can replace them (same Workstation Type)."""
    default = frappe.get_cached_value("Company", company, "default_holiday_list")
    types = {frappe.get_cached_value("Workstation", name, "workstation_type") for name in used}
    names = set(used) | set(frappe.get_all("Workstation", {"workstation_type": ["in", [t for t in types if t]], "disabled": 0}, pluck="name"))
    result = {}
    for name in sorted(names):
        doc = frappe.get_cached_doc("Workstation", name)
        result[name] = {"type": doc.workstation_type or name, "hours": flt(doc.total_working_hours or 8) * (cint(doc.production_capacity) or 1),
                        "rate": flt(doc.hour_rate), "off": holidays(doc.holiday_list or default)}
    return result
