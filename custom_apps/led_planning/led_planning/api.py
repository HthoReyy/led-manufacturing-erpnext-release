"""Methods of the LED Planner page. Each one checks the permission on the plan before it reads or writes."""
from datetime import timedelta

import frappe
import frappe.permissions
from frappe import _
from frappe.utils import add_days, add_months, flt, getdate, nowdate

from led_planning.engine import production
from led_planning.services import control, cost, demand, orders, tracking
from led_planning.services import plan as planning


def _plan(name, permission="read"):
    plan = frappe.get_doc("LED Plan", name)
    plan.check_permission(permission)
    return plan


@frappe.whitelist()
def plans():
    return frappe.get_list("LED Plan", {"docstatus": ["<", 2]}, ["name", "plan_name", "from_date", "to_date", "docstatus", "closed"], order_by="from_date desc", limit=50)


@frappe.whitelist()
def new_plan_defaults(company=None):
    """The quarter that leaves a full quarter to buy and make, and the warehouses of the last plan."""
    company = company or frappe.defaults.get_user_default("Company") or frappe.db.get_single_value("Global Defaults", "default_company")
    today = getdate(nowdate())
    quarter = getdate(f"{today.year}-{(today.month - 1) // 3 * 3 + 1:02d}-01")
    # On the first days of a quarter the next one still leaves three months; later the one after it does.
    start = getdate(add_months(quarter, 3 if (today - quarter).days < 15 else 6))
    last = frappe.get_all("LED Plan", {"company": company, "docstatus": ["<", 2]}, ["to_date", "material_warehouse", "wip_warehouse", "fg_warehouse"], order_by="to_date desc", limit=1)
    last = last[0] if last else {}
    planned = last.pop("to_date", None)
    if planned and planned >= start:  # That quarter already has a plan.
        start = getdate(add_days(planned, 1))
    return {"company": company, "plan_date": today, "from_date": start, "to_date": add_days(add_months(start, 3), -1),
            "plan_name": _("Q{0} {1}").format((start.month - 1) // 3 + 1, start.year), "forecast_method": "PPC-WLS", **last}


@frappe.whitelist(methods=["POST"])
def create_plan(values):
    values = frappe.parse_json(values)
    allowed = ("plan_name", "company", "plan_date", "from_date", "to_date", "forecast_method", "material_warehouse", "wip_warehouse", "fg_warehouse")
    plan = frappe.new_doc("LED Plan")
    plan.update({key: values.get(key) for key in allowed})
    plan.check_permission("create")
    planning.calculate(plan)
    plan.insert()
    return plan.name


@frappe.whitelist(methods=["POST"])
def calculate(name):
    plan = _plan(name, "write")
    planning.calculate(plan)
    plan.save()


def _note(plan, text, reason):
    """A change by hand, with its reason, in the timeline of the plan (FR-021)."""
    plan.add_comment("Info", text + (f" {_('Reason')}: {reason}" if reason else ""))


@frappe.whitelist(methods=["POST"])
def set_opening_stock(name, item_code, quantity=None, reason=None):
    """A stock entered by a person. An empty value returns to the calculated one."""
    plan = _plan(name, "write")
    row = next((r for r in plan.items if r.item_code == item_code), None) or frappe.throw(_("This product is not in the plan."))
    before = flt(row.opening_stock)
    row.opening_entered = int(quantity not in (None, ""))
    if row.opening_entered:
        row.opening_stock = max(0.0, flt(quantity))
    planning.calculate(plan)
    plan.save()
    _note(plan, _("Opening stock of {0}: {1} → {2}.").format(row.item_code, before, flt(row.opening_stock)) if row.opening_entered
          else _("Opening stock of {0} is calculated again: {1}.").format(row.item_code, flt(row.opening_stock)), reason)


@frappe.whitelist(methods=["POST"])
def set_safety_rule(name, method, service_level=95, days=3):
    """The safety stock rule of the whole plan, then a new calculation."""
    plan = _plan(name, "write")
    if method not in production.SAFETY_METHODS:
        frappe.throw(_("Choose a safety stock method."))
    plan.update({"safety_method": method, "service_level": flt(service_level), "safety_days": max(0, int(flt(days)))})
    planning.calculate(plan)
    plan.save()


@frappe.whitelist(methods=["POST"])
def approve(name):
    plan = _plan(name, "submit")
    plan.submit()


@frappe.whitelist()
def view(name):
    """Everything the first three steps show."""
    plan = _plan(name)
    items = [row.item_code for row in plan.items]
    pick = lambda rows, fields: [{f: row.get(f) for f in fields} for row in rows]
    documents = lambda doctype, field, rows: {d.name: d for d in frappe.get_all(doctype, {"name": ["in", list({r.get(field) for r in rows if r.get(field)}) or [""]]}, ["name", "docstatus", "status"])}
    return {
        "plan": {f: plan.get(f) for f in ("name", "plan_name", "company", "docstatus", "closed", "plan_date", "from_date", "to_date", "forecast_method", "history_until", "total_forecast",
            "total_production", "purchase_amount", "standard_cost", "calculated_on", "purchase_cycle", "final_inspection_days", "incoming_inspection_days", "safety_days", "min_on_time",
            "safety_method", "service_level", "moved_qty", "capacity_short", "holding_rate", "overtime_premium")},
        "currency": frappe.get_cached_value("Company", plan.company, "default_currency"),
        "items": pick(plan.items, ("item_code", "item_name", "opening_stock", "opening_entered", "opening_source", "safety_stock", "forecast_qty", "daily_average", "production_qty", "closing_stock",
            "wape_ppc", "wape_naive", "wape_ppc_week", "wape_naive_week", "wape_ppc_p", "wape_naive_p", "error_window", "demand_pattern", "adi", "cv2", "safety_basis", "fallback_blocks",
            "std_material", "std_operation", "std_total")),
        "days": pick(plan.days, ("item_code", "date", "forecast_qty", "production_qty", "projected_stock")),
        "lots": pick(plan.lots, ("lot", "item_code", "qty", "sale_date", "start_date", "end_date", "expected_finish", "work_order", "moved_qty")),
        "materials": pick(plan.materials, ("name", "item_code", "item_name", "uom", "required_by", "gross_qty", "stock_qty", "net_qty", "safety_qty", "supplier", "chosen_by_hand", "order_qty", "rate", "amount",
            "standard_rate", "list_rate", "price_break", "on_time", "on_time_source", "order_date", "receipt_date", "late_days", "reason", "purchase_order")),
        "purchase_orders": documents("Purchase Order", "purchase_order", plan.materials), "work_orders": documents("Work Order", "work_order", plan.lots),
        "history": demand.recent(plan.company, items, getdate(plan.plan_date) - timedelta(days=1), 90) if items else [],
        "can": {"write": plan.docstatus == 0 and _may("LED Plan", "write", plan), "approve": plan.docstatus == 0 and _may("LED Plan", "submit", plan),
            "purchase": plan.docstatus == 1 and _may("Purchase Order", "create"), "produce": plan.docstatus == 1 and _may("Work Order", "create"),
            "control": plan.docstatus == 1 and _may("LED Production Event", "create")},
    }


@frappe.whitelist()
def supplier_options(name, row):
    plan = _plan(name)
    line = next((r for r in plan.materials if r.name == row), None) or frappe.throw(_("Refresh the page. The plan was calculated again."))
    return planning.supplier_options(plan, line)


@frappe.whitelist(methods=["POST"])
def choose_supplier(name, row, supplier, reason=None):
    """The choice stays when the plan is calculated again."""
    plan = _plan(name, "write")
    line = next((r for r in plan.materials if r.name == row), None) or frappe.throw(_("Refresh the page. The plan was calculated again."))
    before = line.supplier
    planning.assign_supplier(plan, line, supplier)
    plan.purchase_amount = sum(flt(r.amount) for r in plan.materials)
    plan.save()
    _note(plan, _("Supplier of {0} needed by {1}: {2} → {3}.").format(line.item_code, line.required_by, before or "–", line.supplier or "–"), reason)


@frappe.whitelist(methods=["POST"])
def create_purchase_orders(name):
    return orders.create_purchase_orders(name)


@frappe.whitelist(methods=["POST"])
def create_work_orders(name, until=None):
    return orders.create_work_orders(name, until)


def _may(doctype, permission, doc=None):
    """Asks without a message on the screen."""
    return bool(frappe.permissions.has_permission(doctype, permission, doc, print_logs=False))


def _planned(name, approved=False):
    """A calculated plan. A draft may be simulated, only an approved plan is changed by a response."""
    plan = _plan(name)
    if not plan.calculated_on:
        frappe.throw(_("Calculate the plan first."))
    if approved and plan.docstatus != 1:
        frappe.throw(_("Approve the plan first."))
    return plan


@frappe.whitelist()
def production_overview(name):
    return control.overview(_planned(name))


@frappe.whitelist()
def compare_responses(name, event, overtime=2):
    return control.compare(_planned(name), frappe.parse_json(event), flt(overtime))


@frappe.whitelist(methods=["POST"])
def apply_response(name, event, response, overtime=2):
    return control.apply(_planned(name, True), frappe.parse_json(event), response, flt(overtime))


@frappe.whitelist(methods=["POST"])
def cancel_event(event):
    control.cancel_event(event)


@frappe.whitelist()
def maintenance_dates(name, workstation, days):
    return control.maintenance_dates(_planned(name), workstation, days)


@frappe.whitelist()
def lot_costs(name):
    return cost.lots(_plan(name))


@frappe.whitelist()
def period_tracking(name):
    """Demand of a running plan so far against its forecast, with a new forecast of the rest (US11)."""
    return tracking.tracking(_plan(name))
