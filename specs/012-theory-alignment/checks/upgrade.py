"""NFR-002: a site with Feature 011 data upgrades to 012 without changing approved numbers.

`run` executes inside the sites folder, so give absolute paths:

    python scripts/demo_site.py restore before012
    python scripts/demo_site.py run "exec(open('/ABS/specs/012-theory-alignment/checks/upgrade.py').read()); before('/ABS/numbers.json')"
    python scripts/demo_site.py migrate
    python scripts/demo_site.py run "exec(open('/ABS/specs/012-theory-alignment/checks/upgrade.py').read()); after('/ABS/numbers.json')"
    python scripts/demo_site.py restore demo
"""
import json

import frappe

FIELDS = ("docstatus", "total_forecast", "total_production", "purchase_amount", "standard_cost")
ITEM = ("item_code", "forecast_qty", "safety_stock", "opening_stock", "production_qty", "closing_stock", "std_total")


def numbers():
    result = {}
    for name in frappe.get_all("LED Plan", pluck="name", order_by="name"):
        plan = frappe.get_doc("LED Plan", name)
        result[name] = {"plan": {f: plan.get(f) for f in FIELDS}, "items": [{f: row.get(f) for f in ITEM} for row in plan.items],
                        "lots": [[lot.lot, lot.qty, str(lot.start_date), str(lot.end_date), lot.work_order] for lot in plan.lots],
                        "materials": [[m.item_code, str(m.required_by), m.order_qty, m.amount, m.supplier] for m in plan.materials], "days": len(plan.days)}
    return result


def before(path):
    print("HOLDING COLUMN", frappe.db.has_column("LED Plan", "holding_rate"))
    with open(path, "w") as out:
        json.dump(numbers(), out, indent=1, default=str)
    print("SAVED", len(numbers()), "plans")


def after(path):
    from led_planning import api
    saved, now = json.load(open(path)), json.loads(json.dumps(numbers(), default=str))
    changed = [name for name in saved if saved[name] != now.get(name)]
    print("PLANS", len(saved), "CHANGED", changed)
    print("SAFETY RULE", frappe.get_all("LED Plan", ["name", "safety_method", "service_level"]))
    holding = frappe.get_all("LED Plan", ["name", "holding_rate"])
    print("HOLDING RATE", holding)
    assert all(row.holding_rate == 20 for row in holding)
    for name in saved:
        for user in ("kehoach@led.example", "quanly@led.example", "muahang@led.example"):
            frappe.set_user(user)
            frappe.clear_messages()
            api.view(name)
            api.production_overview(name)
            costs = api.lot_costs(name)
            assert frappe.get_message_log() == [], (name, user)
            assert all(abs(sum(row["causes"].values()) - row["difference"]) < 1 for row in costs), name
        frappe.set_user("Administrator")
        print("OPENS", name, "as three users; lot causes add up for", len(costs), "lots")
    draft = frappe.db.get_value("LED Plan", {"docstatus": 0})
    frappe.set_user("kehoach@led.example")
    api.calculate(draft)
    print("DRAFT CALCULATED AGAIN", draft, frappe.db.get_value("LED Plan", draft, ["total_production", "safety_method"]))
    frappe.db.rollback()
    assert not changed
    print("UPGRADE OK")
