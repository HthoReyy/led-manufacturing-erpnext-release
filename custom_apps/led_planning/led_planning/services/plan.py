"""Calculation of a draft LED Plan: forecast, lots, materials, suppliers and standard cost."""
import json
from collections import defaultdict
from datetime import timedelta

import frappe
import numpy as np
from frappe import _
from frappe.utils import flt, getdate, now_datetime

from led_planning.engine import costing, forecasting, production, purchasing
from led_planning.services import demand, masters


def calculate(plan):
    """Fill the draft. The caller saves it."""
    if plan.docstatus:
        frappe.throw(_("An approved plan does not change. Cancel it and make an amended plan."))
    plan.validate_dates()
    if not plan.items:
        for item in demand.sellable_items(plan.company, getdate(plan.plan_date) - timedelta(days=1)):
            plan.append("items", {"item_code": item})
    if not plan.items:
        frappe.throw(_("No product has both Sales Orders in the last year and a default BOM."))
    daily, errors = _forecast(plan)
    structures, routes = _structures(plan)
    lots = _production(plan, daily, errors, routes)
    _materials(plan, lots, structures)
    plan.calculated_on = now_datetime()


def _forecast(plan):
    start, end = getdate(plan.from_date), getdate(plan.to_date)
    items = [row.item_code for row in plan.items]
    history, first, last = demand.daily_history(plan.company, getdate(plan.plan_date) - timedelta(days=1), items)
    missing = [item for item in items if item not in history]
    if missing:
        frappe.throw(_("No Sales Order before the planning date for: {0}").format(", ".join(missing)))
    try:
        result = forecasting.run(history, first, (end - last).days, plan.forecast_method, masters.public_holidays(plan.company))
    except forecasting.ForecastError as error:
        frappe.throw(_(str(error)), title=_("Forecast"))
    plan.history_until = last
    skip, daily, errors = (start - last).days - 1, {}, {}
    for row in plan.items:
        quantities = [round(float(q), 2) for q in result["daily"][row.item_code][skip:]]
        daily[row.item_code] = [(start + timedelta(days=i), q) for i, q in enumerate(quantities)]
        for field, table in (("wape_{}", "wape"), ("wape_{}_week", "wape_week"), ("wape_{}_p", "wape_protection")):
            error = result[table][row.item_code]
            row.set(field.format("ppc"), (error["PPC-WLS"] or 0) * 100)
            row.set(field.format("naive"), (error["Seasonal Naive"] or 0) * 100)
        errors[row.item_code] = result["residuals"][row.item_code][plan.forecast_method]
        row.error_window = float(np.sqrt(np.mean(np.square(errors[row.item_code])))) if errors[row.item_code] else 0
        pattern = result["pattern"][row.item_code]
        row.demand_pattern, row.adi, row.cv2 = pattern["pattern"], pattern["adi"] or 0, pattern["cv2"] or 0
        row.fallback_blocks = result["notes"].get(row.item_code, {}).get("fallback_blocks", 0)
        row.forecast_qty = round(sum(quantities), 2)
        row.daily_average = row.forecast_qty / len(quantities)
    plan.total_forecast = sum(row.forecast_qty for row in plan.items)
    return daily, errors


def _structures(plan):
    """BOM structure, operations and frozen standard cost of every product."""
    structures, routes = {}, {}
    for row in plan.items:
        row.bom_no = frappe.db.get_value("BOM", {"item": row.item_code, "is_default": 1, "is_active": 1, "docstatus": 1, "company": plan.company})
        if not row.bom_no:
            frappe.throw(_("{0} has no active default BOM.").format(row.item_code))
        materials, operations, levels = masters.product_structure(row.bom_no)
        rates = {item: (quantity, masters.standard_rate(item)) for item, quantity in materials.items()}
        unit = costing.standard(rates.values(), [(o["minutes"], o["rate"]) for o in operations])
        row.std_material, row.std_operation, row.std_total = unit["material"], unit["operation"], unit["total"]
        row.standard_detail = json.dumps({"materials": rates, "minutes": sum(o["minutes"] for o in operations)})
        structures[row.item_code], routes[row.item_code] = levels, operations
    return structures, routes


def opening_stock(plan, item):
    """Closing stock of the approved plan just before this one and its name, else the stock on hand."""
    previous = frappe.db.sql("""
        select p.name, i.closing_stock from `tabLED Plan` p join `tabLED Plan Item` i on i.parent = p.name
        where p.docstatus = 1 and p.closed = 0 and p.company = %s and p.to_date < %s and i.item_code = %s
        order by p.to_date desc limit 1""", (plan.company, plan.from_date, item))
    if previous:
        return max(0.0, flt(previous[0][1])), previous[0][0]
    return max(0.0, flt(frappe.db.get_value("Bin", {"item_code": item, "warehouse": plan.fg_warehouse}, "actual_qty"))), "Stock on hand"


def _production(plan, daily, errors, routes):
    """Lots of every product, then levelled to the regular hours of the machines (BR-001, BR-002, BR-008, BR-009)."""
    is_working = masters.company_calendar(plan.company)
    lots, days, made, plan.standard_cost = [], [], {}, 0
    groups = defaultdict(list)  # errors of every product with the same demand pattern, for equation (5)
    for row in plan.items:
        groups[row.demand_pattern] += errors.get(row.item_code) or []
    for row in plan.items:
        row.item_name = frappe.get_cached_value("Item", row.item_code, "item_name")
        if row.opening_entered:
            row.opening_source = "Entered"
        else:
            row.opening_stock, row.opening_source = opening_stock(plan, row.item_code)
        try:
            basis = production.safety_stock(plan.safety_method or "Days of sales", flt(plan.service_level), errors.get(row.item_code), groups[row.demand_pattern],
                                            row.daily_average, plan.safety_days or 0)
            made[row.item_code] = production.plan_lots(daily[row.item_code], flt(row.opening_stock), basis["qty"], plan.final_inspection_days or 0, is_working)
        except ValueError as error:
            frappe.throw(_(str(error)))
        if basis["method"] == "Service level":
            basis.update({"window": forecasting.PROTECTION, "pattern": row.demand_pattern,
                          "products": sum(1 for other in plan.items if other.demand_pattern == row.demand_pattern and errors.get(other.item_code))})
        row.safety_stock, row.safety_basis = basis["qty"], json.dumps(basis)
        for lot in made[row.item_code]:  # The same objects: levelling changes their days.
            week = (lot["sale_date"] - getdate(plan.from_date)).days // 7 + 1
            lot.update({"lot": f"W{week:02d}-{row.item_code}", "name": f"W{week:02d}-{row.item_code}", "item": row.item_code, "item_code": row.item_code})
            lots.append(lot)
    minutes = {item: masters.minutes_per_machine(route) for item, route in routes.items()}
    machines = masters.machines(plan.company, {machine for per in minutes.values() for machine in per})
    capacity = lambda machine, day: 0.0 if day in machines[machine]["off"] else machines[machine]["hours"] * 60
    reach = production.reach(minutes, {row.item_code: flt(row.std_total) for row in plan.items}, {name: m["rate"] for name, m in machines.items()},
                             flt(plan.overtime_premium), flt(plan.holding_rate))
    short, moved = production.level(lots, minutes, capacity, getdate(plan.plan_date) + timedelta(days=1), is_working, approved_load(plan), reach)
    plan.capacity_short = json.dumps({machine: round(value / 60, 1) for machine, value in short.items() if value > 1}) if short else None
    plan.moved_qty = sum(moved.values())
    for lot in lots:
        lot["moved_qty"] = moved.get(lot["name"], 0)
    for row in plan.items:
        demand_days = daily[row.item_code]
        stock = dict(production.projected_stock(demand_days, flt(row.opening_stock), {lot["sale_date"]: lot["qty"] for lot in made[row.item_code]}))
        output = defaultdict(int)
        for lot in made[row.item_code]:
            for day, quantity in lot["days"]:
                output[day] += quantity
        sold = dict(demand_days)
        for day in sorted({*sold, *output}):
            days.append({"item_code": row.item_code, "date": day, "forecast_qty": sold.get(day, 0), "production_qty": output.get(day, 0),
                         "projected_stock": stock.get(day, flt(row.opening_stock))})
        row.production_qty = sum(lot["qty"] for lot in made[row.item_code])
        row.closing_stock = stock[demand_days[-1][0]]
        plan.standard_cost += row.production_qty * row.std_total
    lots.sort(key=lambda lot: (lot["start_date"], lot["lot"]))
    plan.set("lots", [{**{key: lot[key] for key in ("lot", "item_code", "qty", "sale_date", "start_date", "end_date", "moved_qty")},
                       "schedule": json.dumps([[str(day), quantity] for day, quantity in lot["days"]])} for lot in lots])
    plan.set("days", days)
    plan.total_production = sum(row.production_qty for row in plan.items)
    return lots


def lot_days(lot, is_working):
    """Planned daily quantities of a saved lot: its schedule, or for a plan of Feature 010 an even spread over its working days."""
    if lot.get("schedule"):
        return [(getdate(day), quantity) for day, quantity in json.loads(lot.schedule)]
    start, end = getdate(lot.start_date), getdate(lot.end_date)
    open_days = [start + timedelta(days=i) for i in range((end - start).days + 1) if is_working(start + timedelta(days=i))] or [end]
    return list(zip(open_days, production.spread(lot.qty, len(open_days))))


def approved_load(plan):
    """Minutes per machine and day that the lots of the other approved, open plans need from the day after the planning date."""
    first, is_working = getdate(plan.plan_date) + timedelta(days=1), masters.company_calendar(plan.company)
    load, minutes = defaultdict(lambda: defaultdict(float)), {}
    for name in frappe.get_all("LED Plan", {"docstatus": 1, "closed": 0, "company": plan.company, "name": ["!=", plan.name or ""]}, pluck="name"):
        other = frappe.get_doc("LED Plan", name)
        for row in other.items:
            if row.item_code not in minutes and row.bom_no:
                minutes[row.item_code] = masters.minutes_per_machine(masters.product_structure(row.bom_no)[1])
        for lot in other.lots:
            for day, quantity in lot_days(lot, is_working):
                if day >= first:
                    for machine, per_unit in minutes.get(lot.item_code, {}).items():
                        load[machine][day] += quantity * per_unit
    return load


def free_materials(plan, items):
    """Stock on hand, plus what earlier plans will still receive, less what their open lots still need."""
    free = {item: flt(quantity) for item, quantity in frappe.get_all("Bin", {"warehouse": plan.material_warehouse, "item_code": ["in", items]},
                                                                      ["item_code", "actual_qty"], as_list=True)}
    for name in frappe.get_all("LED Plan", {"docstatus": 1, "closed": 0, "company": plan.company, "name": ["!=", plan.name or ""],
                                            "to_date": ["<", plan.from_date]}, pluck="name"):
        other = frappe.get_doc("LED Plan", name)
        for row in other.materials:
            received = flt(frappe.db.get_value("Purchase Order Item", row.purchase_order_item, "received_qty")) if row.purchase_order_item else 0
            free[row.item_code] = free.get(row.item_code, 0) + max(0, flt(row.order_qty) - received)
        usage = {row.item_code: json.loads(row.standard_detail or "{}").get("materials", {}) for row in other.items}
        for lot in other.lots:
            made = flt(frappe.db.get_value("Work Order", lot.work_order, "produced_qty")) if lot.work_order else 0
            for item, (quantity, _rate) in usage[lot.item_code].items():
                free[item] = free.get(item, 0) - max(0, flt(lot.qty) - made) * quantity
    return {item: max(0.0, free.get(item, 0)) for item in items}


def _materials(plan, lots, structures):
    chosen = {(row.item_code, str(row.required_by)): row.supplier for row in plan.materials if row.chosen_by_hand}
    boms = {}
    for levels in structures.values():
        boms.update(levels)
    bought = [item for item, bom in boms.items() if bom is None]
    needs = purchasing.requirements([{"name": lot["lot"], "item": lot["item_code"], "qty": lot["qty"], "start_date": lot["start_date"]} for lot in lots],
                                    boms, free_materials(plan, bought), plan.incoming_inspection_days or 0, plan.purchase_cycle, masters.safety_stock(bought))
    measured = masters.on_time_rates(getdate(plan.plan_date))
    plan.set("materials", [])
    surplus = defaultdict(float)
    for index, need in enumerate(needs):
        item = need["item"]
        quantity = max(0.0, need["net"] - surplus[item])
        surplus[item] -= need["net"] - quantity
        name, uom = frappe.get_cached_value("Item", item, ["item_name", "stock_uom"])
        row = plan.append("materials", {"item_code": item, "item_name": name, "uom": uom, "required_by": need["required_by"], "gross_qty": need["gross"],
            "stock_qty": max(0.0, need["gross"] + need["safety"] - quantity), "net_qty": quantity, "safety_qty": need["safety"], "standard_rate": masters.standard_rate(item)})
        if quantity:
            assign_supplier(plan, row, chosen.get((item, str(need["required_by"]))), measured, hold_days(plan, needs, index))
            surplus[item] += max(0.0, flt(row.order_qty) - quantity)
        else:
            row.reason = "In stock"
    plan.purchase_amount = sum(flt(row.amount) for row in plan.materials)


def hold_days(plan, needs, index):
    """Days the extra units of a price break wait: until the next need of the material in the plan, else until the end of the plan."""
    need = needs[index]
    later = next((other["required_by"] for other in needs[index + 1:] if other["item"] == need["item"]), getdate(plan.to_date))
    return max(0, (getdate(later) - getdate(need["required_by"])).days)


def supplier_options(plan, row, measured=None, days=None):
    """Every supplier with a price that is valid on the planning date, the best first."""
    today = getdate(plan.plan_date)
    offers = masters.supplier_offers(row.item_code, plan.company, today, measured)
    if days is None:
        later = [m.required_by for m in plan.materials if m.item_code == row.item_code and getdate(m.required_by) > getdate(row.required_by)]
        days = max(0, (getdate(min(later) if later else plan.to_date) - getdate(row.required_by)).days)
    return purchasing.compare(flt(row.net_qty), getdate(row.required_by), offers, today, flt(plan.min_on_time), flt(plan.holding_rate), days)


def assign_supplier(plan, row, supplier=None, measured=None, days=None):
    """The recommended supplier, or the one a person chose as long as it still offers the material."""
    options = supplier_options(plan, row, measured, days)
    choice = next((o for o in options if o["supplier"] == supplier), None)
    row.chosen_by_hand = int(bool(choice))
    choice = choice or (options[0] if options else None)
    if not choice:
        row.update({"supplier": None, "order_qty": 0, "rate": 0, "amount": 0, "order_date": None, "receipt_date": None, "late_days": 0, "reason": "No supplier",
                    "list_rate": 0, "price_break": 0, "on_time": 0, "on_time_source": None})
        return
    row.update({key: choice[key] for key in ("supplier", "order_qty", "rate", "amount", "order_date", "receipt_date", "late_days", "reason", "list_rate", "on_time", "on_time_source")})
    row.price_break = choice["price_break"] or 0
