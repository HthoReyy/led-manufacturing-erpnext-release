"""Reads BOM, prices, machines and calendars from ERPNext for the engine."""
from collections import defaultdict

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate

STANDARD_LIST = "Standard Buying"


def product_structure(bom_no):
    """Purchased materials per unit, operations in process order, and the BOM levels for the material explosion.

    Every operation lists in "after" the operations that must finish a unit before it: the previous operation of its BOM,
    or for the first one the last operations of its sub-assemblies. Sub-assemblies therefore run side by side (FR-015).
    """
    materials, operations, levels = defaultdict(float), [], {}

    def visit(name, quantity, depth, path):
        bom = frappe.get_cached_doc("BOM", name)
        if bom.item in path:
            frappe.throw(_("BOM {0} contains itself.").format(name))
        components, last = [], []
        for line in bom.items:
            per_unit = flt(line.stock_qty) / flt(bom.quantity)
            components.append({"item": line.item_code, "stock_qty": str(per_unit)})
            if line.bom_no:
                last += visit(line.bom_no, quantity * per_unit, depth + 1, (*path, bom.item))
            else:
                materials[line.item_code] += quantity * per_unit
                levels[line.item_code] = None
        levels[bom.item] = {"name": name, "output_qty": "1", "components": components}
        for step in sorted(bom.operations, key=lambda s: s.idx):
            if not flt(step.time_in_mins):
                continue
            operation = {"id": len(operations), "before": last, "depth": depth, "idx": step.idx, "operation": step.operation, "machine": step.workstation,
                         "minutes": flt(step.time_in_mins) / flt(bom.quantity) * quantity, "rate": flt(step.hour_rate)}
            operations.append(operation)
            last = [operation["id"]]
        return last

    visit(bom_no, 1.0, 0, ())
    operations.sort(key=lambda o: (-o["depth"], o["idx"], o["id"]))
    position = {o["id"]: i for i, o in enumerate(operations)}
    for operation in operations:
        operation["after"] = [position[i] for i in operation.pop("before")]
        del operation["id"]
    return dict(materials), operations, levels


def minutes_per_machine(operations):
    """Minutes of one unit on each machine."""
    result = defaultdict(float)
    for operation in operations:
        if operation["machine"]:
            result[operation["machine"]] += operation["minutes"]
    return dict(result)


def standard_rate(item):
    """Standard price of a material: the general buying price, without a supplier."""
    price = frappe.db.get_value("Item Price", {"item_code": item, "price_list": STANDARD_LIST, "supplier": ["is", "not set"]},
                                "price_list_rate", order_by="valid_from desc")
    return flt(price) or flt(frappe.db.get_value("Item", item, "valuation_rate"))


PRIOR_DELIVERIES = 10  # The entered on-time rate counts as this many deliveries (BR-012).


def on_time_estimate(entered, on_time, deliveries, prior=PRIOR_DELIVERIES):
    """On-time rate in %: the mean of a Beta prior centred on the entered rate and worth `prior` deliveries, updated by the deliveries
    measured (Bayesian learning of supplier reliability, Tomlin 2009). Without deliveries it is the entered rate."""
    return (prior * flt(entered) + 100 * on_time) / (prior + deliveries) if prior + deliveries else flt(entered)


def on_time_rates(day, days=365):
    """Share of Purchase Receipt lines of the last year that arrived by the date promised on the Purchase Order, per supplier."""
    rows = frappe.db.sql("""
        select pr.supplier, count(*) as deliveries, sum(pr.posting_date <= poi.schedule_date) as on_time
        from `tabPurchase Receipt Item` pri join `tabPurchase Receipt` pr on pr.name = pri.parent
            join `tabPurchase Order Item` poi on poi.name = pri.purchase_order_item
        where pr.docstatus = 1 and pr.is_return = 0 and pr.posting_date < %(day)s and pr.posting_date >= %(since)s
        group by pr.supplier""", {"day": day, "since": add_days(day, -days)}, as_dict=True)
    return {r.supplier: (flt(r.on_time) / r.deliveries * 100, r.deliveries) for r in rows}


def price_breaks(item, supplier, company, day, rate):
    """Lower prices for larger quantities from buying Pricing Rules of this supplier and item (BR-010): [(minimum, rate)]."""
    rules = frappe.db.sql("""
        select pr.min_qty, pr.rate_or_discount, pr.rate, pr.discount_percentage
        from `tabPricing Rule` pr join `tabPricing Rule Item Code` i on i.parent = pr.name
        where pr.disable = 0 and pr.buying = 1 and pr.apply_on = 'Item Code' and pr.price_or_product_discount = 'Price'
            and pr.applicable_for = 'Supplier' and pr.supplier = %(supplier)s and i.item_code = %(item)s and ifnull(pr.company, %(company)s) = %(company)s
            and (pr.valid_from is null or pr.valid_from <= %(day)s) and (pr.valid_upto is null or pr.valid_upto >= %(day)s) and pr.min_qty > 0""",
        {"item": item, "supplier": supplier, "company": company, "day": day}, as_dict=True)
    breaks = []
    for rule in rules:
        price = flt(rule.rate) if rule.rate_or_discount == "Rate" else rate * (1 - flt(rule.discount_percentage) / 100) if rule.rate_or_discount == "Discount Percentage" else None
        if price is not None and 0 < price < rate:
            breaks.append((flt(rule.min_qty), round(price, 2)))
    return sorted(breaks)


def supplier_offers(item, company, day, measured=None):
    """Valid supplier prices of a material in the company currency and its stock UOM, with price breaks and reliability."""
    currency = frappe.get_cached_value("Company", company, "default_currency")
    uom, minimum = frappe.get_cached_value("Item", item, ["stock_uom", "min_order_qty"])
    measured = on_time_rates(day) if measured is None else measured
    offers = {}
    for price in frappe.get_all("Item Price", {"item_code": item, "buying": 1, "supplier": ["is", "set"], "currency": currency, "uom": uom},
                                ["supplier", "price_list_rate", "lead_time_days", "packing_unit", "valid_from", "valid_upto"], order_by="valid_from desc"):
        if (price.valid_from and getdate(price.valid_from) > day) or (price.valid_upto and getdate(price.valid_upto) < day) or price.supplier in offers:
            continue
        supplier = frappe.get_cached_doc("Supplier", price.supplier)
        if supplier.disabled or supplier.on_hold:
            continue
        rate, (share, lines) = flt(price.price_list_rate), measured.get(price.supplier, (0.0, 0))
        entered, kept = flt(supplier.get("on_time_rate")), round(flt(share) * lines / 100)
        offers[price.supplier] = {"supplier": price.supplier, "supplier_name": supplier.supplier_name, "rate": rate,
            "lead_days": cint(price.lead_time_days), "pack": cint(price.packing_unit), "minimum": flt(minimum),
            "on_time": on_time_estimate(entered, kept, lines), "on_time_source": "Entered and measured" if lines else "Entered",
            "on_time_entered": entered, "on_time_kept": kept, "deliveries": lines, "breaks": price_breaks(item, price.supplier, company, day, rate)}
    return list(offers.values())


def safety_stock(items):
    """Safety stock of each material from its Item."""
    return {row.name: flt(row.safety_stock) for row in frappe.get_all("Item", {"name": ["in", list(items) or [""]]}, ["name", "safety_stock"])}


def holidays(name):
    return {getdate(d) for d in frappe.get_all("Holiday", {"parent": name, "parenttype": "Holiday List"}, pluck="holiday_date")} if name else set()


def company_calendar(company):
    closed = holidays(frappe.get_cached_value("Company", company, "default_holiday_list"))
    return lambda day: day not in closed


def public_holidays(company):
    """Holidays of the company calendar that are not weekly days off. The forecast uses them as calendar events (FR-018)."""
    name = frappe.get_cached_value("Company", company, "default_holiday_list")
    return {getdate(d) for d in frappe.get_all("Holiday", {"parent": name, "parenttype": "Holiday List", "weekly_off": 0}, pluck="holiday_date")} if name else set()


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
