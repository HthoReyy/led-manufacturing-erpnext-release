"""NFR-003: two people who click "create" for the same plan at the same moment do not create an order twice.

    /workspace/development/lmd-bench/env/bin/python specs/012-theory-alignment/checks/concurrency.py

It writes to the demonstration site: it approves the draft plan, then two processes create its Work Orders and two its Purchase
Orders at the same second. Afterwards it restores the snapshot `demo`.

As in Feature 011, except that a material row covered by stock ("In stock", no order quantity) needs no Purchase Order.
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import demo_site  # noqa: E402

MANAGER = "quanly@led.example"


def ask(code):
    out = subprocess.run(demo_site.command(f"print('VALUE', {code})"), cwd=demo_site.SITES, env=demo_site.ENV, check=True, capture_output=True, text=True).stdout
    return out.split("VALUE ")[1].strip()


def main():
    plan = ask("frappe.db.get_value('LED Plan', {'docstatus': 0})")
    before = ask("[frappe.db.count('Work Order'), frappe.db.count('Purchase Order')]")
    demo_site.run(f"from led_planning import api; frappe.set_user({MANAGER!r}); api.approve({plan!r})")
    at = time.time() + 8  # every process has connected before this moment
    call = lambda method: demo_site.command(
        f"import time; from led_planning import api; frappe.set_user({MANAGER!r}); time.sleep(max(0, {at} - time.time())); "
        f"print('MADE', len(api.{method}({plan!r})))")
    workers = [subprocess.Popen(call(method), cwd=demo_site.SITES, env=demo_site.ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
               for method in ("create_work_orders", "create_work_orders", "create_purchase_orders", "create_purchase_orders")]
    made = []
    for worker in workers:
        out, err = worker.communicate()
        made.append(out.split("MADE ")[1].strip() if "MADE " in out else err.strip().splitlines()[-1])
    print("MADE BY EACH PROCESS (work, work, purchase, purchase):", made)
    check = f"""
plan = frappe.get_doc('LED Plan', {plan!r})
works = frappe.get_all('Work Order', {{'name': ['in', [l.work_order for l in plan.lots if l.work_order] or ['']]}}, pluck='name')
orders = {{m.purchase_order for m in plan.materials if m.purchase_order}}
new_works, new_orders = frappe.db.count('Work Order') - {before}[0], frappe.db.count('Purchase Order') - {before}[1]
ok = len(works) == len(plan.lots) == new_works and all(m.purchase_order for m in plan.materials if m.supplier and m.order_qty) and new_orders == len(orders)
print('ROWS IN STOCK', [m.item_code for m in plan.materials if not m.order_qty]); print('LOTS', len(plan.lots), 'WORK ORDERS LINKED', len(works), 'NEW WORK ORDERS', new_works, 'PURCHASE ORDERS LINKED', len(orders), 'NEW PURCHASE ORDERS', new_orders)
print('CONCURRENCY OK' if ok else 'CONCURRENCY FAILED')
"""
    try:
        demo_site.run(check)
    finally:
        demo_site.snapshot("restore", "demo")
        print("Restored demo")


if __name__ == "__main__":
    main()
