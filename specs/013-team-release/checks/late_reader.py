"""NFR-003, the worst moment: the second person's request has already read something when the first person creates the orders.

    python specs/013-team-release/checks/late_reader.py [strict]

A database shows each request the data as it was at its first read. Before the correction of 2026-12-24 the second request therefore did
not see the new orders and created all of them again. `strict` gives the second request the rule that MariaDB has by default from 11.6
(innodb_snapshot_isolation), for a Bench with an older version. It approves the draft plan of the demonstration site and restores `demo` afterwards.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import demo_site  # noqa: E402

LATE = """
import subprocess
from led_planning.services import orders
if STRICT:
    frappe.db.sql("set session innodb_snapshot_isolation = ON")
print("MariaDB", *frappe.db.sql("select version(), @@session.innodb_snapshot_isolation")[0])
plan = frappe.db.get_value("LED Plan", {"docstatus": 0})
frappe.get_doc("LED Plan", plan).submit()
frappe.db.commit()
count = lambda: [frappe.db.count(d) for d in ("Purchase Order", "Work Order")]
before = count()  # the first read of the late request
first = "from led_planning.services import orders; print('FIRST PERSON', len(orders.create_purchase_orders(%r)), len(orders.create_work_orders(%r)), flush=True)" % (plan, plan)
subprocess.run(FIRST(first), check=True)
again = 0
for create in (orders.create_purchase_orders, orders.create_work_orders):
    try:
        made = len(create(plan))
        print("SECOND PERSON", create.__name__, made)
    except frappe.ValidationError as error:
        made = 0
        print("SECOND PERSON", create.__name__, "refused:", error)
        frappe.db.rollback()
    again += made
frappe.db.commit()
print("ORDERS BEFORE", before, "AFTER", count(), "| OK" if not again else "| WRONG: %d orders twice" % again)
import sys; sys.stdout.flush()
assert not again
"""

try:
    demo_site.run(f"FIRST = lambda code: [{str(demo_site.PYTHON)!r}, '-c', {demo_site.command('CODE')[2]!r}.replace('CODE', code)]\nSTRICT = {'strict' in sys.argv}\n{LATE}")
except subprocess.CalledProcessError:
    sys.exit("The check failed.")
finally:
    demo_site.snapshot("restore", "demo")
    print("Restored demo")
