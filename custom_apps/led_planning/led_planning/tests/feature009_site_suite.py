"""Driver for the one isolated Feature 009 site. Never run by unit discovery.

It reuses the native helpers of the accepted Feature 006 suite on its own site. Every business document is
created through the native ERPNext API by a user with the one role that owns the step.
Usage: python -m led_planning.tests.feature009_site_suite [trial] PHASE
`trial` runs a phase in one database transaction that is always rolled back, so the site needs no restore.
"""
import hashlib
import json
import os
import secrets
import sys
import time
from pathlib import Path

import frappe
from frappe.utils import add_days, add_to_date, flt, get_datetime, nowdate

import led_planning
from led_planning.tests import feature006_site_phases as phases, feature006_site_suite as s

s.SITE, s.DATABASE = "led-f009-demo.localhost", "led_f009_demo_20261220"
s.APP = s.BENCH / "feature009-implementation/custom_apps/led_planning"
s.RUNTIME = s.BENCH / "verification/f009-runtime-20261220"
s.SITES, s.EVIDENCE = s.RUNTIME / "sites", s.BENCH / "verification" / os.environ.get("LED_F009_EVIDENCE", "f009-evidence-20261220")
EXTRA = {"master": ["LED Master Data Manager"], "master2": ["LED Master Data Manager", "LED Production Manager"]}
STORES, WIP, FG = "Costing Stores - LMD", "Costing WIP - LMD", "Costing Finished - LMD"
ORDER_B = "MFG-WO-2026-00003"
SPLIT = {"Labor and Utilities": {"labour": 60, "machine": 25, "overhead": 15}}
ILLUSTRATION = "Tỷ lệ minh họa cho buổi trình diễn, không có chứng từ"


def admit():
    proof = json.loads((s.RUNTIME / "attestation.json").read_text())
    cfg = json.loads((s.SITES / s.SITE / "site_config.json").read_text())
    s.require(proof["site"] == s.SITE and proof["database"] == s.DATABASE and proof["site_absent_before"], "Missing isolation evidence")
    s.require(cfg["db_name"] == cfg["db_user"] == s.DATABASE and cfg["feature009_isolated_test"] is True and cfg["disable_scheduler"] == cfg["mute_emails"] == 1,
              "Site configuration differs from the authorization")
    s.require(cfg["led_release_enabled"] is False and "led_release_profile" not in cfg, "The Feature 003 release must stay disabled")
    s.require(Path(led_planning.__file__).resolve().is_relative_to(s.APP), "Wrong application source")
    s.require(not (s.BENCH / "sites" / s.SITE).exists(), "The test site must stay outside the shared bench")
    for name, value in proof["protected_config_sha256"].items():
        s.require(hashlib.sha256((s.BENCH / name).read_bytes()).hexdigest() == value, f"Protected configuration changed: {name}")
    return proof


def facts(**values):
    path = s.RUNTIME / "demo.json"
    known = json.loads(path.read_text())
    if values:
        known.update(values)
        path.write_text(json.dumps(known, indent=1, default=str))
    return known


def ledger_state():
    """Every native record that the dashboard could touch, as counts, sums and last changes."""
    return {**s.native_state(), "BOM": [str(v) for v in frappe.db.sql("SELECT COUNT(*), MAX(modified), SUM(total_cost) FROM tabBOM")[0]],
            "Item": [str(v) for v in frappe.db.sql("SELECT COUNT(*), MAX(modified) FROM tabItem")[0]],
            "Company": [str(v) for v in frappe.db.sql("SELECT COUNT(*), MAX(modified), GROUP_CONCAT(valuation_method) FROM tabCompany")[0]]}


# Installation and masters ------------------------------------------------------

def install(report):
    """The normal migration of the application, on this site only."""
    from frappe.migrate import SiteMigration
    from led_planning.tools import rbac

    before = ledger_state()
    frappe.destroy()
    SiteMigration(skip_failing=False, skip_search_index=True).run(site=s.SITE)
    s.connect()
    report.check("install: the DocType and the page exist", frappe.db.exists("DocType", "LED Standard Cost Baseline") and frappe.db.exists("Page", "production-cost"))
    report.check("install: the sidebar and the workspace list the page", frappe.db.exists("Sidebar Item", {"link_to": "production-cost"}) and
                 frappe.db.exists("Workspace Shortcut", {"link_to": "production-cost"}))
    after = ledger_state()
    report.equal("install: no business record changed", [k for k in before if before[k] != after[k]], [])
    applied = rbac.apply()
    frappe.db.commit()
    report.check("install: permissions equal the approved matrix", applied["cost_rows"] == 3, applied)
    access = s.RUNTIME / "users.json"
    private = json.loads(access.read_text())
    for key, roles in EXTRA.items():
        if not frappe.db.exists("User", s.email(key)):
            private[key] = {"email": s.email(key), "password": secrets.token_urlsafe(18), "roles": roles}
            frappe.get_doc({"doctype": "User", "email": s.email(key), "first_name": "F009 " + key.title(), "enabled": 1, "send_welcome_email": 0,
                "user_type": "System User", "new_password": private[key]["password"], "roles": [{"role": r} for r in roles]}).insert()
    access.write_text(json.dumps(private, indent=2))
    access.chmod(0o600)
    for name in (STORES, WIP, FG):
        if not frappe.db.exists("Warehouse", name):
            frappe.get_doc({"doctype": "Warehouse", "warehouse_name": name.removesuffix(" - LMD"), "company": s.COMPANY, "parent_warehouse": "All Warehouses - LMD"}).insert()
    frappe.db.commit()


# Baselines ---------------------------------------------------------------------

def prepare(user, item, lot, days=0, **more):
    from led_planning.adapters import production_cost as api
    return phases.as_user(user, api.prepare_baseline, s.COMPANY, item, frappe.db.get_value("BOM", {"item": item, "is_default": 1}, "name"), lot, add_days(nowdate(), days), **more)


def decide(user, name, approve=True, modified=None):
    from led_planning.adapters import production_cost as api
    modified = modified or str(frappe.db.get_value("LED Standard Cost Baseline", name, "modified"))
    return phases.as_user(user, api.approve_baseline if approve else api.discard_baseline, name, modified)


def baselines(report):
    b12 = prepare("master", s.ITEM_B, 320, note="Định mức từ BOM, bảng giá và đơn giá giờ của ERPNext")
    b9 = prepare("master", s.ITEM_A, 50, note="Định mức từ BOM, bảng giá và đơn giá giờ của ERPNext")
    for name in (b12, b9):
        decide("manager", name)
    b9b = prepare("master", s.ITEM_A, 50, 1, split=json.dumps(SPLIT), split_source="Assumption", split_note=ILLUSTRATION,
                  overhead=json.dumps({"basis": "Per operation hour", "rate": 20000, "source": "Assumption", "note": ILLUSTRATION}),
                  note="Minh họa cách tách nhân công, máy và phân bổ chung bằng giả định")
    decide("manager", b9b)
    report.check("baselines: three versions approved by a second person", frappe.db.count("LED Standard Cost Baseline", {"state": "Approved"}) == 3)
    facts(baseline_12w=b12, baseline_9w=b9, baseline_9w_assumed=b9b)


# One finished batch from its own purchases -----------------------------------------

def buy(rows, **rates):
    """Native request, order and receipt into the store of this batch. Rates are the order prices of this synthetic scenario."""
    with s.acting("planner"):
        request = s.submit(s.insert({"doctype": "Material Request", "material_request_type": "Purchase", "company": s.COMPANY, "transaction_date": nowdate(),
            "schedule_date": nowdate(), "items": [{"item_code": i, "qty": q, "uom": "Nos", "warehouse": STORES, "schedule_date": nowdate()} for i, q in rows.items()]}))
    with s.acting("purchasing"):
        order = s.api("erpnext.stock.doctype.material_request.material_request.make_purchase_order", source_name=request.name)
        order.update({"supplier": "Saigon Industrial Materials Co., Ltd.", "schedule_date": nowdate()})
        for row in order.items:
            row.update({"schedule_date": nowdate(), "rate": rates[row.item_code], "price_list_rate": rates[row.item_code]})
        order = s.submit(s.insert(order))
    with s.acting("warehouse"):
        receipt = s.submit(s.insert(s.api("erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt", source_name=order.name)))
    return request.name, order.name, receipt.name


def work_order(item, qty, multi=0, source=STORES):
    with s.acting("manager"):
        doc = frappe.new_doc("Work Order")
        doc.update({"company": s.COMPANY, "production_item": item, "bom_no": frappe.db.get_value("BOM", {"item": item, "is_default": 1}, "name"), "qty": qty,
                    "use_multi_level_bom": multi, "source_warehouse": source, "wip_warehouse": WIP, "fg_warehouse": FG if item.startswith("LED-DOWN") else STORES,
                    "planned_start_date": f"{nowdate()} 06:00:00"})
        doc.run_method("get_items_and_operations_from_bom")
        for row in doc.required_items:
            row.source_warehouse = source
        return s.submit(s.insert(doc)).name


CLOCK = {"at": None}


def job_cards(order, qty, minutes):
    """Shop Floor records real start and end times; the Manager submits."""
    path = "erpnext.manufacturing.doctype.job_card.job_card.make_time_log"
    CLOCK["at"] = CLOCK["at"] or get_datetime(f"{nowdate()} 06:00:00")
    for name in frappe.get_all("Job Card", filters={"work_order": order, "docstatus": 0}, pluck="name", order_by="sequence_id, name"):
        card = frappe.get_doc("Job Card", name)
        if flt(card.for_quantity) != qty:
            with s.acting("manager"):
                card.for_quantity = qty
                s.save(card)
        end = add_to_date(CLOCK["at"], seconds=int(minutes[card.operation] * 60))
        with s.acting("shopfloor"):
            s.api(path, kwargs={"job_card_id": name, "start_time": str(CLOCK["at"]), "employees": []})
            s.api(path, kwargs={"job_card_id": name, "complete_time": str(end), "completed_qty": qty, "employees": []})
            frappe.db.commit()
        CLOCK["at"] = add_to_date(end, minutes=2)
        with s.acting("manager"):
            s.submit(frappe.get_doc("Job Card", name))


def stock(order, purpose, qty, **changed):
    with s.acting("warehouse"):
        doc = s.api("erpnext.manufacturing.doctype.work_order.work_order.make_stock_entry", work_order_id=order, purpose=purpose, qty=qty)
        for row in doc.get("items"):
            if row.item_code in changed.get("extra", {}):
                row.qty = flt(row.qty) + changed["extra"][row.item_code]
                row.transfer_qty = row.qty
        return s.submit(s.insert(doc)).name


def batch(report):
    """50 lamps 9W: own purchases, two sub-assembly orders, two receipts of finished goods, two damaged housings, longer assembly."""
    n = 50
    raw = {"RM-LED-PCB-ALUMINUM": n, "RM-LED-CHIP-3030": 6 * n, "RM-THERMAL-PASTE": n, "RM-DRIVER-PCB": n, "RM-DRIVER-IC-ACDC": n, "RM-WIRE-CONNECTOR": 2 * n,
           "RM-SILICONE-WIRE": 2 * n, "RM-ALUMINUM-HOUSING": n + 2, s.SINK: n, "RM-POLYCARBONATE-DIFFUSER": n, "RM-PACKAGING-CARTON": n}
    rates = {"RM-LED-PCB-ALUMINUM": 18000, "RM-LED-CHIP-3030": 2500, "RM-THERMAL-PASTE": 3000, "RM-DRIVER-PCB": 35000, "RM-DRIVER-IC-ACDC": 28000, "RM-WIRE-CONNECTOR": 3500,
             "RM-SILICONE-WIRE": 5000, "RM-ALUMINUM-HOUSING": 43500, s.SINK: 38000, "RM-POLYCARBONATE-DIFFUSER": 11500, "RM-PACKAGING-CARTON": 6000}
    request, order, receipt = buy(raw, **rates)
    module, driver = work_order("LED-MODULE-STANDARD", n), work_order("DRIVER-ASSEMBLY-STANDARD", n)
    for name, minutes in ((module, {"LED Module Assembly": 24}), (driver, {"Driver Assembly": 22.5})):
        stock(name, "Material Transfer for Manufacture", n)
        job_cards(name, n, minutes)
        stock(name, "Manufacture", n)
    lamp = work_order(s.ITEM_A, n)
    issue = stock(lamp, "Material Transfer for Manufacture", n, extra={"RM-ALUMINUM-HOUSING": 2})
    job_cards(lamp, 30, {"Final Assembly": 18, "Electrical Testing": 24, "Packaging": 7.5})
    first = stock(lamp, "Manufacture", 30)
    with s.acting("manager"):
        if not frappe.db.count("Job Card", {"work_order": lamp, "docstatus": 0}):
            s.remaining_job_cards(lamp, 20)
    job_cards(lamp, 20, {"Final Assembly": 12, "Electrical Testing": 16, "Packaging": 5})
    second = stock(lamp, "Manufacture", 20, extra={"RM-ALUMINUM-HOUSING": 2})
    done = frappe.db.get_value("Work Order", lamp, ["status", "produced_qty"], as_dict=True)
    report.equal("batch: the order is completed natively", [done.status, float(done.produced_qty)], ["Completed", 50.0])
    facts(D=lamp, D_module=module, D_driver=driver, D_request=request, D_order=order, D_receipt=receipt, D_issue=issue, D_made=[first, second], B=ORDER_B)


def feature006(phase):
    """Regression: the accepted 006-008 suite, unchanged, with the code of 009. It needs the `f006-masters` snapshot and `install`."""
    from led_planning.tests import feature006_site_phases_2 as more

    s.EVIDENCE, more.BASE = s.EVIDENCE / "regression-006-008", "http://127.0.0.1:18509"
    if phase == "demo":
        print(json.dumps(s.demo(), default=str))
        return frappe.db.commit()
    phases.run(phase)


def run(phase, *args):
    from led_planning.tests import feature009_site_phases as checks

    if phase == "feature006":
        return feature006(*args)
    report = phases.Report(phase)
    (globals().get(phase) or getattr(checks, phase))(report, *args)
    report.close()


def fingerprints():
    """The checksum of every table, seen by a connection of its own."""
    import pymysql

    cfg = frappe.conf
    with pymysql.connect(host=cfg.db_host or "127.0.0.1", port=int(cfg.db_port or 3306), user=cfg.db_name, password=cfg.db_password, database=cfg.db_name) as db, db.cursor() as cursor:
        cursor.execute("SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'")
        cursor.execute("CHECKSUM TABLE " + ", ".join(f"`{row[0]}`" for row in cursor.fetchall()))
        return dict(cursor.fetchall())


def trial(phase, *args):
    """Run a phase that posts documents, keep every native rule, and leave no row behind.

    A commit becomes a savepoint and a rollback returns to it, so the phase sees its own earlier steps.
    Work that Frappe queues after a commit is dropped. The final rollback removes everything.
    """
    before, commit, rollback = fingerprints(), frappe.db.commit, frappe.db.rollback
    callbacks = ("before_commit", "after_commit", "before_rollback", "after_rollback")

    def keep(**_):
        frappe.db.before_commit.run()
        [getattr(frappe.db, name).reset() for name in callbacks]
        frappe.db.savepoint("led_trial")
        frappe.db.value_cache.clear()

    def back(*, save_point=None, chain=False):
        if save_point:
            return rollback(save_point=save_point)
        frappe.db.before_rollback.run()
        rollback(save_point="led_trial")
        [getattr(frappe.db, name).reset() for name in callbacks]
        frappe.clear_cache()

    rollback()
    private = {name: (s.RUNTIME / name).read_bytes() for name in ("demo.json", "users.json")}
    frappe.db.commit, frappe.db.rollback = keep, back
    frappe.db.savepoint("led_trial")
    try:
        run(phase, *args)
    finally:
        frappe.db.commit, frappe.db.rollback = commit, rollback
        rollback()
        frappe.clear_cache()
        for name, content in private.items():
            (s.RUNTIME / name).write_bytes(content)
        after = fingerprints()
        changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
        print(json.dumps({"trial": phase, "tables": len(after), "changed_after_rollback": changed}))
        (s.EVIDENCE / f"trial-{phase}.json").write_text(json.dumps({"phase": phase, "tables": len(after), "changed_after_rollback": changed}) + "\n")
        s.require(not changed, f"Tables changed: {changed}")


def main():
    admit()
    s.connect()
    try:
        started = time.monotonic()
        (trial if sys.argv[1] == "trial" else run)(*sys.argv[2 if sys.argv[1] == "trial" else 1:])
        print(f"{time.monotonic() - started:.1f} s")
    finally:
        if getattr(frappe.local, "db", None):
            frappe.db.rollback()
        frappe.destroy()


if __name__ == "__main__":
    main()
