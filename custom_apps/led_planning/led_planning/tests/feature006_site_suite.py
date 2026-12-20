"""Driver for the one owner-authorized isolated Features 006-008 site. Never run by unit discovery.

Every business document is created through the native ERPNext API by a user with the one
role that owns that step. Usage: python -m led_planning.tests.feature006_site_suite PHASE
"""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys

import frappe
from frappe.utils import add_days, get_datetime, now_datetime, nowdate
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

import led_planning

SITE, DATABASE = "led-f006-demo.localhost", "led_f006_demo_20261221"
BENCH = Path("/workspace/development/lmd-bench")
APP = BENCH / "feature006-008-implementation/custom_apps/led_planning"
RUNTIME = BENCH / "verification/f006-runtime-20261221"
SITES, EVIDENCE = RUNTIME / "sites", BENCH / "verification/f006-evidence-20261221"
COMPANY, OTHER = "LED Manufacturing Demo", "F005 Other Company"
STORES, WIP, FG = "Demo Stores - LMD", "Demo WIP - LMD", "Demo Finished - LMD"
BENCH_STATION, SINK = "Electrical Test Bench", "RM-ALUMINUM-HEAT-SINK"
ITEM_A, ITEM_B = "LED-DOWNLIGHT-9W", "LED-DOWNLIGHT-12W"
ROLES = {"sales": ["LED Sales Officer"], "planner": ["LED Production Planner"], "manager": ["LED Production Manager"],
         "manager2": ["LED Production Manager"], "purchasing": ["LED Purchasing Officer"], "warehouse": ["LED Warehouse Officer"],
         "shopfloor": ["LED Shop Floor Operator"], "auditor": ["LED Auditor"], "demand": ["LED Demand Planner"],
         "combined": ["LED Production Planner", "LED Production Manager"], "outsider": ["LED Production Planner"],
         "limited": ["LED Production Planner"]}
NATIVE = ("Sales Order", "Sales Order Item", "Production Plan", "Material Request", "Purchase Order", "Purchase Order Item", "Purchase Receipt",
          "Work Order", "Work Order Item", "Work Order Operation", "Job Card", "Stock Entry", "Stock Ledger Entry", "Bin",
          "Stock Reservation Entry", "GL Entry", "LED MRP Run", "LED Replenishment Claim", "LED MTS Allocation", "LED Operational Release")


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def admit():
    """Prove the exact site, database, application and untouched protected sites."""
    proof = json.loads((RUNTIME / "attestation.json").read_text())
    cfg = json.loads((SITES / SITE / "site_config.json").read_text())
    require(proof["site"] == SITE and proof["database"] == DATABASE and proof["site_absent_before"], "Missing isolation evidence")
    require(cfg["db_name"] == cfg["db_user"] == DATABASE and cfg["feature006_isolated_test"] is True
            and cfg["disable_scheduler"] == cfg["mute_emails"] == 1, "Site configuration differs from the authorization")
    require(cfg["led_release_enabled"] is False and "led_release_profile" not in cfg, "The Feature 003 release must stay disabled")
    require(Path(led_planning.__file__).resolve().is_relative_to(APP), "Wrong application source")
    require(not (BENCH / "sites" / SITE).exists(), "The test site must stay outside the shared bench")
    for name, value in proof["protected_config_sha256"].items():
        require(hashlib.sha256((BENCH / name).read_bytes()).hexdigest() == value, f"Protected configuration changed: {name}")
    return proof


def connect(user="Administrator"):
    os.chdir(SITES)
    frappe.init(SITE, sites_path=str(SITES))
    frappe.connect()
    require(frappe.db.sql("SELECT DATABASE()")[0][0] == DATABASE, "Unexpected database")
    frappe.local.request = Request(EnvironBuilder(method="POST", path="/api/method").get_environ())
    frappe.set_user(user)


def email(key):
    return f"led.f006.{key}@example.invalid"


@contextmanager
def acting(key):
    before = frappe.session.user
    frappe.set_user(email(key) if key != "Administrator" else key)
    try:
        yield
    finally:
        frappe.set_user(before)


def native_state():
    """Counts, quantities and last changes of every record that 006-008 must not touch."""
    result = {}
    for doctype in NATIVE:
        numbers = [f.fieldname for f in frappe.get_meta(doctype).fields if f.fieldtype in ("Float", "Currency", "Int")][:40]
        sums = "".join(f", SUM(IFNULL(`{n}`, 0))" for n in numbers)
        result[doctype] = [str(v) for v in frappe.db.sql(f"SELECT COUNT(*), MAX(modified){sums} FROM `tab{doctype}`")[0]]
    return result


# Native API, as the Desk calls it ---------------------------------------------

def api(path, **kwargs):
    from frappe.handler import execute_cmd

    require(path.startswith(("erpnext.", "frappe.")), path)
    frappe.local.response = frappe._dict(docs=[])
    frappe.local.form_dict = frappe._dict(kwargs)
    return execute_cmd(path)


def payload(doc):
    return frappe.as_json(doc if isinstance(doc, dict) else doc.as_dict())


def insert(doc):
    return api("frappe.client.insert", doc=payload(doc))


def submit(doc):
    record = api("frappe.client.submit", doc=payload(frappe.get_doc(doc.doctype, doc.name)))
    require(record.docstatus == 1, f"{doc.doctype} was not submitted")
    frappe.db.commit()
    return frappe.get_doc(doc.doctype, doc.name)


def save(doc):
    result = api("frappe.client.save", doc=payload(doc))
    frappe.db.commit()
    return frappe.get_doc(result["doctype"] if isinstance(result, dict) else doc.doctype, doc.name)


def call(doc, method, **kwargs):
    api("frappe.handler.run_doc_method", dt=doc.doctype, dn=doc.name, method=method, args=json.dumps(kwargs))
    return frappe.response.message


def at(days, time="08:00:00"):
    return f"{add_days(nowdate(), days)} {time}"


# Synthetic masters -------------------------------------------------------------

def seed():
    from led_planning.tools import rbac

    access = RUNTIME / "users.json"
    private = json.loads(access.read_text()) if access.exists() else {}
    for key, roles in ROLES.items():
        if frappe.db.exists("User", email(key)):
            continue
        private[key] = {"email": email(key), "password": secrets.token_urlsafe(18), "roles": roles}
        frappe.get_doc({"doctype": "User", "email": email(key), "first_name": "F006 " + key.title(), "enabled": 1,
            "send_welcome_email": 0, "user_type": "System User", "new_password": private[key]["password"],
            "roles": [{"role": r} for r in roles]}).insert()
    access.write_text(json.dumps(private, indent=2))
    access.chmod(0o600)
    for name in ("Demo Stores", "Demo WIP", "Demo Finished"):
        if not frappe.db.exists("Warehouse", f"{name} - LMD"):
            frappe.get_doc({"doctype": "Warehouse", "warehouse_name": name, "company": COMPANY,
                            "parent_warehouse": "All Warehouses - LMD"}).insert()
    for user, allow, value in (("outsider", "Company", OTHER), ("limited", "Warehouse", "Stores - LMD")):
        if not frappe.db.exists("User Permission", {"user": email(user), "allow": allow}):
            frappe.get_doc({"doctype": "User Permission", "user": email(user), "allow": allow, "for_value": value,
                            "apply_to_all_doctypes": 1}).insert()
    frappe.db.commit()
    return rbac.verify()


# Native business steps ---------------------------------------------------------

def stock_in(rows, warehouse=STORES):
    with acting("warehouse"):
        return submit(insert({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "purpose": "Material Receipt",
            "company": COMPANY, "to_warehouse": warehouse, "remarks": "Synthetic demo stock", "items": [{"item_code": i, "qty": q,
            "t_warehouse": warehouse, "basic_rate": frappe.db.get_value("Item", i, "standard_rate") or 1000} for i, q in rows.items()]}))


def sales_order(item, qty, days, customer):
    with acting("sales"):
        return submit(insert({"doctype": "Sales Order", "customer": customer, "company": COMPANY, "transaction_date": nowdate(),
            "delivery_date": add_days(nowdate(), days), "currency": "VND", "items": [{"item_code": item, "qty": qty, "uom": "Nos",
            "rate": 200000, "warehouse": FG, "delivery_date": add_days(nowdate(), days)}]}))


def production_plan(orders, starts):
    with acting("planner"):
        doc = frappe.new_doc("Production Plan")
        doc.update({"company": COMPANY, "get_items_from": "Sales Order", "for_warehouse": STORES, "posting_date": nowdate(),
            "sales_orders": [{"sales_order": so.name, "sales_order_date": so.transaction_date, "customer": so.customer,
                              "grand_total": so.grand_total} for so in orders]})
        api("frappe.handler.run_doc_method", docs=payload(doc), method="get_items")
        plan = frappe.response.docs[-1]
        for row, start in zip(plan.po_items, starts, strict=True):
            row.update({"planned_start_date": at(start), "include_exploded_items": 0, "warehouse": FG})
        plan.set("mr_items", api("erpnext.manufacturing.doctype.production_plan.production_plan.get_items_for_material_requests",
                                 doc=payload(plan)))
        plan = submit(insert(plan))
        call(plan, "make_material_request")
        requests = sorted(set(frappe.get_all("Material Request Item", filters={"production_plan": plan.name}, pluck="parent")))
        return plan, [submit(frappe.get_doc("Material Request", r)) for r in requests]


def purchase(request, days, supplier="Saigon Industrial Materials Co., Ltd."):
    with acting("purchasing"):
        order = api("erpnext.stock.doctype.material_request.material_request.make_purchase_order", source_name=request.name)
        order.update({"supplier": supplier, "schedule_date": add_days(nowdate(), days)})
        for row in order.items:
            row.update({"schedule_date": add_days(nowdate(), days), "rate": row.rate or 38000})
        return submit(insert(order))


def submit_work_order(doc, start):
    """The Manager completes the Draft and submits it. ERPNext then schedules the operations."""
    with acting("manager"):
        doc.update({"source_warehouse": STORES, "wip_warehouse": WIP, "fg_warehouse": FG, "planned_start_date": at(start)})
        for row in doc.required_items:
            row.source_warehouse = STORES
        return submit(save(doc) if doc.name else insert(doc))


def set_dates(name, start, end):
    """A native edit after submit, as the Manager does it on the form."""
    with acting("manager"):
        doc = frappe.get_doc("Work Order", name)
        doc.update({"planned_start_date": start, "planned_end_date": end})
        return save(doc)


def plan_orders(plan, starts):
    with acting("manager"):
        call(plan, "make_work_order")
        frappe.db.commit()
    found = {}
    for item, start in starts.items():
        name = frappe.db.get_value("Work Order", {"production_plan": plan.name, "production_item": item}, "name")
        found[item] = submit_work_order(frappe.get_doc("Work Order", name), start)
    return found


def stock_entry(order, purpose, qty):
    with acting("warehouse"):
        doc = api("erpnext.manufacturing.doctype.work_order.work_order.make_stock_entry", work_order_id=order, purpose=purpose, qty=qty)
        return submit(insert(doc))


def record_job_cards(order, qty, rest=False, hour=8):
    """Shop Floor records time and quantity; the Manager submits, because ERPNext then updates the Work Order."""
    path = "erpnext.manufacturing.doctype.job_card.job_card.make_time_log"
    names = frappe.get_all("Job Card", filters={"work_order": order, "docstatus": 0}, pluck="name", order_by="sequence_id, name")
    clock = get_datetime(add_days(now_datetime(), -1)).replace(hour=hour, minute=0, second=0, microsecond=0)
    for name in names:
        if rest:
            with acting("manager"):
                card = frappe.get_doc("Job Card", name)
                card.for_quantity = qty
                save(card)
        with acting("shopfloor"):
            end = frappe.utils.add_to_date(clock, minutes=30)
            api(path, kwargs={"job_card_id": name, "start_time": str(clock), "employees": []})
            api(path, kwargs={"job_card_id": name, "complete_time": str(end), "completed_qty": qty, "employees": []})
            frappe.db.commit()
            clock = frappe.utils.add_to_date(end, minutes=5)
        with acting("manager"):
            submit(frappe.get_doc("Job Card", name))


def remaining_job_cards(order, qty):
    with acting("manager"):
        doc = frappe.get_doc("Work Order", order)
        rows = [{"name": o.name, "operation": o.operation, "workstation": o.workstation, "qty": qty, "pending_qty": qty,
                 "sequence_id": o.sequence_id, "bom": o.bom, "batch_size": o.batch_size} for o in doc.operations]
        api("erpnext.manufacturing.doctype.work_order.work_order.make_job_card", work_order=order, operations=json.dumps(rows))
        frappe.db.commit()


def demo():
    """The opening position of the approved demo script, from native documents only."""
    require(not frappe.db.count("Work Order", {"company": COMPANY}), "Demo orders exist. Restore the snapshot first.")
    # 200 + 400 + 320 finished units and spare parts; heat sinks are the one shared shortage.
    parts = {"LED-MODULE-STANDARD", "DRIVER-ASSEMBLY-STANDARD", "RM-ALUMINUM-HOUSING", "RM-POLYCARBONATE-DIFFUSER",
             "RM-SILICONE-WIRE", "RM-PACKAGING-CARTON"}
    stock_in({**dict.fromkeys(sorted(parts), 2000), SINK: 700})
    with acting("manager"):
        bom = frappe.db.get_value("BOM", {"item": ITEM_A, "is_default": 1, "docstatus": 1}, "name")
        c = frappe.new_doc("Work Order")
        c.update({"company": COMPANY, "production_item": ITEM_A, "bom_no": bom, "qty": 200, "use_multi_level_bom": 0,
                  "source_warehouse": STORES, "wip_warehouse": WIP, "fg_warehouse": FG, "planned_start_date": at(-1)})
        c.run_method("get_items_and_operations_from_bom")
    c = submit_work_order(c, -1)
    stock_entry(c.name, "Material Transfer for Manufacture", 200)
    record_job_cards(c.name, 80, rest=True)
    stock_entry(c.name, "Manufacture", 80)
    remaining_job_cards(c.name, 120)
    set_dates(c.name, at(-1), at(1, "17:00:00"))
    customers = frappe.get_all("Customer", filters={"name": ["not like", "%F00%"]}, pluck="name", order_by="creation", limit=2)
    so_a, so_b = sales_order(ITEM_A, 400, 12, customers[0]), sales_order(ITEM_B, 320, 8, customers[1])
    plan, requests = production_plan([so_a, so_b], [3, 5])
    require(len(requests) == 1, f"Expected one purchase request, found {len(requests)}")
    po = purchase(requests[0], 3)
    orders = plan_orders(plan, {ITEM_A: 3, ITEM_B: 5})
    set_dates(orders[ITEM_A].name, at(3), at(3, "18:00:00"))
    set_dates(orders[ITEM_B].name, at(5), at(5, "17:00:00"))
    facts = {"date": nowdate(), "A": orders[ITEM_A].name, "B": orders[ITEM_B].name, "C": c.name, "sales_a": so_a.name, "sales_b": so_b.name,
             "plan": plan.name, "request": requests[0].name, "purchase_order": po.name, "purchase_qty": [(r.item_code, r.qty) for r in po.items]}
    (RUNTIME / "demo.json").write_text(json.dumps(facts, indent=1))
    return facts


def forecast():
    """One Approved forecast of this site, through the accepted Feature 004 service. A copied version is refused by design."""
    from led_planning.adapters import forecast_generation, forecast_version

    with acting("demand"):
        shown = forecast_generation.preview(COMPANY, [ITEM_B], add_days(nowdate(), 1), "2027-02-28", method="seasonal_naive",
                                            optional_evaluation=None, selection_mode="manual")
        name = forecast_generation.save(shown["preview_token"])["version"]
        frappe.db.commit()
    if not frappe.db.exists("User", email("forecast-approver")):  # The two roles of the Feature 004 approver.
        frappe.get_doc({"doctype": "User", "email": email("forecast-approver"), "first_name": "F006 Forecast Approver", "enabled": 1,
            "send_welcome_email": 0, "user_type": "System User", "roles": [{"role": "Manufacturing Manager"}, {"role": "LED Auditor"}]}).insert()
        frappe.db.commit()
    with acting("forecast-approver"):
        forecast_version.approve(name, str(frappe.db.get_value("LED Forecast Version", name, "modified")))
        frappe.db.commit()
        require(forecast_version.get(name), "The new forecast does not open")
    result = {**facts(), "forecast": name, "saved_proposal": frappe.get_all("LED Procurement Proposal",
              filters={"company": COMPANY, "state": "Approved"}, pluck="name", order_by="name desc", limit=1)[0]}
    (RUNTIME / "demo.json").write_text(json.dumps(result, indent=1))
    return result


def step(name):
    """One native step of the demo script, between two browser steps. Each runs as the user who owns the document."""
    from led_planning.tests import feature006_site_phases as phases

    d = facts()
    if name == "delay":  # Script step 4: the supplier is late and the second customer needs an earlier date.
        phases.move_delivery("Purchase Order", d["purchase_order"], 9, "purchasing")
        phases.move_delivery("Sales Order", d["sales_b"], 4, "sales")
    elif name == "produce":  # Script step 11
        stock_entry(d["B"], "Material Transfer for Manufacture", 320)
        record_job_cards(d["B"], 320, hour=11)
        stock_entry(d["B"], "Manufacture", 100)
    elif name == "receive":  # Script step 12
        with acting("warehouse"):
            submit(insert(api("erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt", source_name=d["purchase_order"])))
    elif name == "other-problems":
        from led_planning.tests.feature006_site_phases_2 import seed_rules
        seed_rules()
    elif name == "stock":
        return frappe.db.get_value("Bin", {"item_code": SINK, "warehouse": STORES}, ["actual_qty", "reserved_stock"], as_dict=True)
    elif name != "state":
        raise ValueError(name)
    frappe.db.commit()
    return native_state()


def facts():
    return json.loads((RUNTIME / "demo.json").read_text())


def main():
    admit()
    connect()
    phase = sys.argv[1]
    try:
        if phase in ("seed", "demo", "forecast"):
            print(json.dumps(globals()[phase](), indent=1, default=str))
        elif phase == "step":
            print(json.dumps(step(sys.argv[2])))
        else:
            from led_planning.tests import feature006_site_phases as phases
            phases.run(phase, *sys.argv[2:])
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__ == "__main__":
    main()
