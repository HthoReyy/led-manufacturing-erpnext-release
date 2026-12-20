"""Acceptance driver for the one owner-authorized isolated Feature 005 site.

Never run by unit discovery. Each phase records passed, failed and not-run checks.
Usage: python -m led_planning.tests.feature005_site_suite seed|a|c|... --report FILE
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import date, timedelta
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import secrets
from threading import Barrier
import time

import frappe
import led_planning
from frappe.utils import getdate, nowdate

from led_planning.engine.explosion import PlanningError

SITE, DATABASE = "led-f005-test.localhost", "led_f005_test_20261219"
BENCH = Path("/workspace/development/lmd-bench")
APP = BENCH / "feature005-specification/custom_apps/led_planning"
RUNTIME = BENCH / "verification/f005-runtime-20261219"
SITES = RUNTIME / "sites"
COMPANY, OTHER = "LED Manufacturing Demo", "F005 Other Company"
STORES = "Stores - LMD"
CHIP, HOUSING, CARTON = "RM-LED-CHIP-3030", "RM-ALUMINUM-HOUSING", "RM-PACKAGING-CARTON"
A, B, C = "Viet LED Components Co., Ltd.", "F005 Supplier B (synthetic)", "F005 Supplier C (synthetic)"
HOUSE = "Saigon Industrial Materials Co., Ltd."
PP, PO, PM, AU = "LED Production Planner", "LED Purchasing Officer", "LED Production Manager", "LED Auditor"
USERS = {"planner": [PP], "officer": [PO], "officer2": [PO], "manager": [PM], "manager2": [PM], "auditor": [AU],
         "accounts": ["Accounts User"], "accounts_manager": ["Accounts Manager"],
         "chief_accountant": ["Accounts User", "Accounts Manager"], "warehouse": ["LED Warehouse Officer"], "combined": [PP, PO, PM],
         "officer_accounts": [PO, "Accounts User"], "combined_finance": [PM, "Accounts User", "Accounts Manager"], "restricted": [PO, PM], "warehouse_limited": [PM], "outsider": ["LED Demand Planner"]}
WATCHED = ("Material Request", "Purchase Order", "Purchase Receipt", "Purchase Invoice", "Payment Entry", "Supplier Quotation",
           "Stock Ledger Entry", "GL Entry", "Payment Ledger Entry", "Bin", "LED Replenishment Claim", "LED Operational Release", "LED MRP Run")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def admit():
    """Prove the exact site, database, application and untouched protected sites."""
    proof = json.loads((RUNTIME / "attestation.json").read_text())
    cfg = json.loads((SITES / SITE / "site_config.json").read_text())
    require(proof["site"] == SITE and proof["database"] == DATABASE and proof["site_absent_before"], "Missing isolation evidence")
    require(cfg["db_name"] == cfg["db_user"] == DATABASE and cfg["feature005_isolated_test"] is True
            and cfg["disable_scheduler"] == cfg["mute_emails"] == 1, "Site configuration differs from the authorization")
    require(Path(led_planning.__file__).resolve().is_relative_to(APP), "Wrong application source")
    require(not (BENCH / "sites" / SITE).exists(), "The test site must stay outside the shared bench")
    for name, value in proof["protected_config_sha256"].items():
        require(digest(BENCH / name) == value, f"Protected configuration changed: {name}")
    return proof


def connect(user="Administrator"):
    frappe.init(SITE, sites_path=str(SITES))
    frappe.connect()
    require(frappe.db.sql("SELECT DATABASE()")[0][0] == DATABASE, "Unexpected database")
    frappe.set_user(user)


def email(key):
    return f"led.f005.{key.replace('_', '.')}@example.invalid"


def counts():
    """Row counts and last changes of every record this feature must not touch."""
    return {d: [str(v) for v in frappe.db.sql(f"SELECT COUNT(*), MAX(modified) FROM `tab{d}`")[0]] for d in WATCHED}


# Synthetic data --------------------------------------------------------------

def make(doctype, name=None, **values):
    if name and frappe.db.exists(doctype, name):
        return frappe.get_doc(doctype, name)
    return frappe.get_doc({"doctype": doctype, **values}).insert()


def seed():
    """Labelled synthetic masters. Safe to repeat."""
    from led_planning.tools import rbac

    result = {"rbac": rbac.apply_procurement()}
    access = RUNTIME / "users.json"
    private = json.loads(access.read_text()) if access.exists() else {}
    for key, roles in USERS.items():
        user = email(key)
        if not frappe.db.exists("User", user):
            private[key] = {"email": user, "password": secrets.token_urlsafe(18), "roles": roles}
            frappe.get_doc({"doctype": "User", "email": user, "first_name": "F005 " + key.replace("_", " ").title(), "enabled": 1,
                "send_welcome_email": 0, "user_type": "System User", "new_password": private[key]["password"],
                "roles": [{"role": r} for r in roles]}).insert()
    access.write_text(json.dumps(private, indent=2))
    access.chmod(0o600)
    make("Company", OTHER, company_name=OTHER, abbr="F5O", default_currency="VND", country="Vietnam")
    for user, allow, value in (("restricted", "Company", OTHER), ("warehouse_limited", "Warehouse", "Finished Goods - LMD")):
        if not frappe.db.exists("User Permission", {"user": email(user), "allow": allow}):
            frappe.get_doc({"doctype": "User Permission", "user": email(user), "allow": allow, "for_value": value,
                            "apply_to_all_doctypes": 1}).insert()
    make("Payment Term", "F005 Net 30", payment_term_name="F005 Net 30", invoice_portion=100,
         due_date_based_on="Day(s) after invoice date", credit_days=30)
    make("Payment Terms Template", "F005 Net 30", template_name="F005 Net 30", terms=[{"payment_term": "F005 Net 30",
         "invoice_portion": 100, "due_date_based_on": "Day(s) after invoice date", "credit_days": 30}])
    for name in (B, C):
        make("Supplier", name, supplier_name=name, supplier_group="LED Component Suppliers", country="Vietnam")
    for name in (A, B, C, HOUSE):
        if frappe.db.get_value("Supplier", name, "payment_terms") != "F005 Net 30":
            doc = frappe.get_doc("Supplier", name)
            doc.payment_terms = "F005 Net 30"
            doc.save()
    # ERPNext normally stops an invoice whose rate differs from the order. The price
    # difference scenario needs the native warning level; only this test site changes.
    frappe.db.set_single_value("Buying Settings", "maintain_same_rate_action", "Warn")
    for item, supplier, rate, lead, packing in ((CHIP, B, 2150, 24, 1000), (CHIP, C, 2550, 4, 200)):
        if not frappe.db.exists("Item Price", {"item_code": item, "supplier": supplier}):
            frappe.get_doc({"doctype": "Item Price", "item_code": item, "price_list": "Standard Buying", "buying": 1,
                "supplier": supplier, "price_list_rate": rate, "lead_time_days": lead, "packing_unit": packing,
                "uom": "Nos", "currency": "VND", "note": "F005 synthetic", "valid_from": "2026-12-01"}).insert()
    frappe.db.commit()
    return result


# Driver ----------------------------------------------------------------------

class Suite:
    def __init__(self, phase, report):
        self.report, self.results = report, {"site": SITE, "database": DATABASE, "phase": phase, "date": nowdate(),
            "synthetic_data": True, "checks": {}}

    def write(self):
        rows = self.results["checks"].values()
        self.results["counts"] = {k: sum(r["status"] == k for r in rows) for k in ("passed", "failed", "not run")}
        self.report.write_text(json.dumps(self.results, indent=2, default=str, ensure_ascii=False) + "\n")

    @contextmanager
    def actor(self, key):
        frappe.set_user(email(key))
        try:
            yield
        finally:
            frappe.set_user("Administrator")

    def call(self, key, fn, *args, commit=True, **kwargs):
        """One request of one user: commit on success, roll back on refusal."""
        with self.actor(key):
            try:
                value = fn(*args, **kwargs)
                frappe.db.commit() if commit else frappe.db.rollback()
                return value
            except BaseException:
                frappe.db.rollback()
                raise

    def denied(self, key, text, fn, *args, **kwargs):
        try:
            self.call(key, fn, *args, **kwargs)
        except (frappe.ValidationError, frappe.PermissionError, PlanningError) as error:
            message = str(error) or type(error).__name__
            require(not text or text in message, f"Expected {text!r}; received {message!r}")
            return message
        raise AssertionError(f"Unexpected success; expected {text!r}")

    def check(self, name, fn, required=False):
        """Record one check. A failed required check stops the phase."""
        start = time.monotonic()
        try:
            detail, status = fn(), "passed"
        except BaseException as error:
            frappe.db.rollback()
            frappe.set_user("Administrator")
            import traceback
            detail, status = {"error": type(error).__name__, "reason": str(error)[:1500],
                              "at": traceback.format_exc().strip().splitlines()[-6:]}, "failed"
            if isinstance(error, KeyboardInterrupt):
                raise
        self.results["checks"][name] = {"status": status, "seconds": round(time.monotonic() - start, 3), "evidence": detail}
        print(status.upper(), name, "" if status == "passed" else json.dumps(detail, default=str, ensure_ascii=False), flush=True)
        self.write()
        if required and status == "failed":
            raise SystemExit(f"Stopped: {name} is needed by the following checks")
        return detail if status == "passed" else None

    def not_run(self, name, reason):
        self.results["checks"][name] = {"status": "not run", "reason": reason}
        print("NOT RUN", name, reason, flush=True)
        self.write()

    def together(self, jobs):
        """Run jobs in separate connections, released at the same moment."""
        gate = Barrier(len(jobs))

        def work(job):
            key, fn, args = job
            connect(email(key))
            try:
                gate.wait(timeout=30)
                value = fn(*args)
                frappe.db.commit()
                return {"ok": True, "value": value}
            except Exception as error:
                frappe.db.rollback()
                return {"ok": False, "error": type(error).__name__, "message": str(error)[:400]}
            finally:
                frappe.destroy()

        with ThreadPoolExecutor(len(jobs)) as pool:
            return list(pool.map(work, jobs))


def new_forecast(first=None, last="2027-02-28", items=("LED-DOWNLIGHT-12W",), method="seasonal_naive", approve=True):
    """Generate one version through the accepted service; the demand planner prepares, a manager approves."""
    from led_planning.adapters import forecast_generation

    frappe.set_user("led.f004.demand@example.invalid")
    shown = forecast_generation.preview(COMPANY, list(items), first or str(getdate(nowdate()) + timedelta(days=1)), last, method=method,
                                        optional_evaluation=None, selection_mode="manual")
    name = forecast_generation.save(shown["preview_token"])["version"]
    frappe.db.commit()
    frappe.set_user("Administrator")
    if approve:
        approve_forecast(name)
    return name


def approve_forecast(name):
    from led_planning.services import forecast_version

    frappe.set_user("led.f004.manager@example.invalid")
    forecast_version.approve(name, str(frappe.db.get_value("LED Forecast Version", name, "modified")))
    frappe.db.commit()
    frappe.set_user("Administrator")


def forecast(last="2027-01-20"):
    """The latest approved forecast of this site that covers the plan. Copied forecasts are refused by design."""
    made = frappe.get_all("LED Forecast Version", filters={"status": "Approved", "creation": [">", "2026-12-19"],
        "requested_from": ["<=", str(getdate(nowdate()) + timedelta(days=1))], "requested_to": [">=", last],
        "provenance_json": ["like", '%LED-DOWNLIGHT-12W%']}, order_by="approved_at desc", limit=1, pluck="name")
    return made[0] if made else new_forecast()


def hand_over(run, items, first=None, last=None):
    """The planner hands over and confirms the forecast of this plan, because several approved ones cover the demand."""
    from led_planning.adapters import procurement_planning as api

    version = json.loads(frappe.db.get_value("LED MRP Run", run, "input_json") or "{}").get("forecast_version")
    return api.hand_over(run, items, first, last, version)


def calculate_run(suite, first=None, last="2027-01-20", version=None):
    """A genuine material plan of the planner for today."""
    from led_planning.adapters import material_planning as planning

    inputs = json.loads(frappe.db.get_value("LED MRP Run", "LED-MRP-00017", "input_json"))
    inputs["forecast_version"] = version or forecast(last)
    first = first or str(getdate(nowdate()) + timedelta(days=1))
    inputs["material_planning"].update({"from_date": first, "to_date": last, "forecast_start": str(
        frappe.db.get_value("LED Forecast Version", inputs["forecast_version"], "forecast_origin") + timedelta(days=1))})
    shown = suite.call("planner", planning.preview, COMPANY, nowdate(), json.dumps(inputs))
    return suite.call("planner", planning.save, COMPANY, nowdate(), json.dumps(inputs), shown["snapshot_digest"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--previous-report", type=Path, help="Previous phase report used by a recovery action")
    options = parser.parse_args()
    if options.phase in ("b-lineage-resume", "b-receipt-check", "b-lifecycle") and not options.previous_report:
        parser.error(f"{options.phase} requires --previous-report")
    admit()
    connect()
    try:
        if options.phase == "seed":
            print(json.dumps(seed(), default=str))
            return
        from led_planning.tests import feature005_closure_phases as closure, feature005_site_phases as phases

        suite = Suite(options.phase, options.report)
        if options.phase == "b-lineage-resume":
            phases.resume_lineage(suite, options.previous_report)
        elif options.phase == "b-receipt-check":
            phases.verify_existing_receipt(suite, options.previous_report)
        elif options.phase == "b-lifecycle":
            phases.phase_b_lifecycle(suite, options.previous_report)
        else:
            {**phases.PHASES, **closure.PHASES}[options.phase](suite)
        totals = suite.results["counts"]
        print(json.dumps(totals))
        if totals["failed"]:
            raise SystemExit(1)
    finally:
        frappe.destroy()
        admit()


if __name__ == "__main__":
    main()
