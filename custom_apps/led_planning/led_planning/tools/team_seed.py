"""Explicitly disposable-site-only P01–P03 seed and non-posting demo."""
import importlib
import json
import sys
from datetime import date
from pathlib import Path
import frappe
from led_planning.adapters.bom import snapshot_boms
from led_planning.engine.forecasting import forecast
from led_planning.engine.synthetic_demand import generate

SITE = "led-r10-demo.localhost"
COMPANY = "LED Manufacturing Demo"


def _guard():
    if frappe.local.site != SITE:
        frappe.throw(f"Team seed only runs on disposable site {SITE}")


def seed():
    _guard()
    scripts = Path(__file__).resolve().parents[4] / "scripts"
    sys.path.insert(0, str(scripts))
    p01 = importlib.import_module("led_manufacturing_p01")
    p02 = importlib.import_module("led_manufacturing_p02")
    p03 = importlib.import_module("led_manufacturing_p03")
    first, second = p01.execute(), p02.execute()
    p03.preflight(allowed_site=SITE)
    p03.ensure_workstations(); p03.ensure_operations(); p03.ensure_routings()
    boms = {row["item"]: p03.ensure_bom(row) for row in p03.DATA["boms"]}
    return {"site": SITE, "company": first["company"], "items": second["items"], "boms": boms}


def create_demo():
    _guard()
    today = date.fromisoformat(frappe.utils.nowdate())
    start = today.replace(year=today.year - 1, day=1).isoformat()
    item = "LED-DOWNLIGHT-9W"
    rows = [row for row in forecast(generate(start=start, months=24, seed=20261110)["rows"], today, method="weekday_mean") if row["item_code"] == item]
    title = f"R10 team synthetic forecast {today}"
    version = frappe.db.get_value("LED Forecast Version", {"title": title, "status": "Approved"}, "name")
    if not version:
        doc = frappe.get_doc({"doctype": "LED Forecast Version", "title": title, "company": COMPANY, "forecast_origin": str(today), "planning_horizon": 28, "method": "weekday_mean", "variant": "Raw", "data_source": f"Synthetic LED seed 20261110, start {start}", "status": "Approved", "forecast_json": json.dumps(rows)})
        doc.insert(); version = doc.name
    run_title = f"R10 team forecast MRP {today}"
    existing = frappe.db.get_value("LED MRP Run", {"title": run_title, "status": "Calculated"}, "name")
    if existing:
        return {"forecast_version": version, "mrp_run": existing, "existing": True}
    bom = frappe.db.get_value("Item", item, "default_bom")
    boms = snapshot_boms([item], {item: bom}, COMPANY)
    inputs = {"warehouses": ["Stores - LMD", "Semi Finished Goods - LMD", "Finished Goods - LMD"], "forecast_version": version, "bom_overrides": {item: bom}, "policy_overrides": {key: "Manufacture" if value else "Purchase" for key, value in boms.items()}}
    doc = frappe.get_doc({"doctype": "LED MRP Run", "title": run_title, "mode": "ERPNext", "company": COMPANY, "as_of_date": str(today), "horizon_days": 28, "input_json": json.dumps(inputs)})
    doc.insert(); result = doc.execute_planning()
    return {"forecast_version": version, "mrp_run": doc.name, "requirements": len(result["requirements"]), "recommendations": len(result["recommendations"]), "exceptions": len(result["exceptions"]), "existing": False}
