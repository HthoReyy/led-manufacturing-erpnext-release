"""Load the demonstration data as if today were another day, e.g. the day of the defence.

    python specs/013-team-release/checks/other_day.py 2027-03-10 [2027-06-15 ...]

It starts from the saved sales history (`history`), moves the clock of Frappe, seeds, prints the plans and what looks wrong, and
finally restores the copy `demo`. Run it on the demo site only.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import demo_site  # noqa: E402

CODE = '''
from collections import Counter
from datetime import datetime
import frappe.utils.data as clock
real = clock.now_datetime
shift = datetime.fromisoformat("{day}T10:00:00") - real()
clock.now_datetime = lambda: real() + shift
from frappe.utils import nowdate
assert nowdate() == "{day}", nowdate()
from led_planning.demo import seed
from led_planning.services import control, cost, tracking
seed.run()
print("DAY", nowdate())
for name in frappe.get_all("LED Plan", {{"docstatus": ["<", 2]}}, pluck="name", order_by="from_date"):
    plan = frappe.get_doc("LED Plan", name)
    status = lambda doctype, rows, field: dict(Counter(frappe.db.get_value(doctype, n, "status") for n in {{r.get(field) for r in rows if r.get(field)}}))
    late = {{m.item_code for m in plan.materials if m.late_days}}
    print(plan.plan_name, "approved" if plan.docstatus else "draft", "| forecast", round(plan.total_forecast), "make", round(plan.total_production), "buy", round(plan.purchase_amount),
          "| short", plan.capacity_short, "| late materials", sorted(late), "| WO", status("Work Order", plan.lots, "work_order"), "PO", status("Purchase Order", plan.materials, "purchase_order"))
    if plan.docstatus:
        found = control.overview(plan)["summary"]
        costs = cost.lots(plan)
        print("   late lots", found["late_lots"], "missed", found["missed_lots"], "| lots above standard", sum(c["alert"] for c in costs), "of", sum(c["recorded"] for c in costs), "recorded")
        tracked = tracking.tracking(plan)
        if tracked:
            print("   until", tracked["until"], [(r["item_code"], round(r["forecast"]), round(r["actual"]), r["change"], len(r["lots"])) for r in tracked["items"]])
print("NEGATIVE STOCK", frappe.db.count("Bin", {{"actual_qty": ["<", 0]}}), "| REPOST", frappe.db.count("Repost Item Valuation", {{"status": ["in", ["Queued", "Failed"]]}}))
'''

if __name__ == "__main__":
    try:
        for day in sys.argv[1:] or ["2027-03-10"]:
            demo_site.snapshot("restore", "history")
            demo_site.run(CODE.format(day=day))
    finally:
        demo_site.snapshot("restore", "demo")
        print("The copy `demo` is back.")
