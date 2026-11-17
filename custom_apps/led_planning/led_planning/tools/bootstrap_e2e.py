"""Prepare a transaction-free LED E2E fixture on an empty ERPNext site.

Run with ``bench --site SITE execute led_planning.tools.bootstrap_e2e.run``.
The caller (Bench) owns the transaction: an exception rolls it back.
"""

import importlib
import json
import sys
from datetime import date
from pathlib import Path

import frappe

from led_planning.adapters.bom import snapshot_boms
from led_planning.adapters.forecast import demands_from_version
from led_planning.engine.forecasting import forecast
from led_planning.engine.synthetic_demand import generate

COMPANY = "LED Manufacturing Demo"
PRODUCTS = ("LED-DOWNLIGHT-9W", "LED-DOWNLIGHT-12W")
WAREHOUSES = ("Stores - LMD", "Semi Finished Goods - LMD", "Finished Goods - LMD", "Work In Progress - LMD", "Goods In Transit - LMD", "QC Hold - LMD")
OPERATIONAL = ("Sales Order", "Production Plan", "Material Request", "Purchase Order", "Purchase Receipt", "Work Order", "Job Card", "Stock Entry", "Stock Ledger Entry", "LED MRP Run", "LED Replenishment Claim", "LED MTS Allocation")
SEED = 20261110


def _scripts():
    root = Path(__file__).resolve().parents[4] / "scripts"
    for name in ("led_manufacturing_p01", "led_manufacturing_p02", "led_manufacturing_p03"):
        if not (root / f"{name}.py").is_file():
            frappe.throw(f"Missing E2E seed script: {root / name}.py")
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    return tuple(importlib.import_module(name) for name in ("led_manufacturing_p01", "led_manufacturing_p02", "led_manufacturing_p03"))


def _preflight(p02):
    if not frappe.local.site or not frappe.db:
        frappe.throw("Select a Bench site and connect before bootstrap")
    installed = set(frappe.get_installed_apps())
    required = {"frappe", "erpnext", "led_planning"}
    if not required <= installed:
        frappe.throw(f"Install required apps first: {', '.join(sorted(required - installed))}")
    if not frappe.is_setup_complete():
        frappe.throw("ERPNext setup wizard is incomplete; finish site setup before E2E bootstrap")
    occupied = {dt: frappe.db.count(dt) for dt in OPERATIONAL if frappe.db.count(dt)}
    if occupied:
        frappe.throw(f"E2E bootstrap requires no operational documents: {occupied}")
    for row in p02.MANIFEST["items"]:
        code = row["item_code"]
        if not frappe.db.exists("Item", code):
            continue
        item = frappe.get_doc("Item", code)
        if (item.item_name, item.stock_uom, int(item.is_stock_item), int(item.is_purchase_item), int(item.is_sales_item)) != (
            row["item_name"], row["uom"], 1, int(row["kind"] == "RM"), int(row["kind"] == "FG")
        ):
            frappe.throw(f"Existing Item conflicts with E2E manifest: {code}")
    for name in WAREHOUSES:
        if frappe.db.exists("Warehouse", name):
            wh = frappe.get_doc("Warehouse", name)
            if wh.company != COMPANY or wh.is_group:
                frappe.throw(f"Existing Warehouse conflicts with E2E fixture: {name}")
    for row in p02.MANIFEST["suppliers"]:
        name = row["supplier_name"]
        if frappe.db.exists("Supplier", name):
            supplier = frappe.get_doc("Supplier", name)
            if supplier.supplier_name != name or supplier.default_currency != "VND":
                frappe.throw(f"Existing Supplier conflicts with E2E fixture: {name}")


def _ensure_warehouses():
    root = "All Warehouses - LMD"
    if not frappe.db.exists("Warehouse", {"name": root, "company": COMPANY, "is_group": 1}):
        frappe.throw(f"Company did not create expected warehouse root: {root}")
    names = {"Stores - LMD": "Stores", "Finished Goods - LMD": "Finished Goods",
             "Work In Progress - LMD": "Work In Progress", "Goods In Transit - LMD": "Goods In Transit"}
    for name, label in names.items():
        if not frappe.db.exists("Warehouse", name):
            frappe.get_doc({"doctype": "Warehouse", "warehouse_name": label,
                            "company": COMPANY, "parent_warehouse": root,
                            "is_group": 0}).insert(ignore_permissions=True)


def _settings():
    company = frappe.get_doc("Company", COMPANY)
    account = "Expenses Included In Valuation - LMD"
    if not frappe.db.exists("Account", {"name": account, "company": COMPANY, "is_group": 0, "disabled": 0}):
        frappe.throw(f"Required operating cost account is missing: {account}")
    if company.default_operating_cost_account not in (None, "", account):
        frappe.throw("Company operating cost account conflicts with E2E fixture")
    if company.default_operating_cost_account != account:
        company.default_operating_cost_account = account
        company.save(ignore_permissions=True)
    settings = frappe.get_single("Stock Settings")
    if settings.allow_negative_stock:
        frappe.throw("Negative stock is enabled; disable it on the fresh site before bootstrap")
    if settings.auto_indent:
        settings.auto_indent = 0
        settings.save(ignore_permissions=True)
    return {"operating_cost_account": account, "allow_negative_stock": 0,
            "automatic_reorder": 0, "opening_stock": 0}


def _manufacturing(p03):
    # P03's public preflight is restricted to old demo site names. Validate the
    # new site here, then reuse its supported master-data document methods.
    p03.ensure_workstations()
    p03.ensure_operations()
    p03.ensure_routings()
    return {row["item"]: p03.ensure_bom(row) for row in p03.DATA["boms"]}


def _forecasts(today):
    start, daily = _prepared_forecast(today)
    versions = {}
    for item in PRODUCTS:
        rows = [row for row in daily if row["item_code"] == item]
        title = f"E2E synthetic weekday_mean {item} {today.isoformat()} seed {SEED}"
        payload = {"title": title, "company": COMPANY, "forecast_origin": today.isoformat(),
                   "planning_horizon": 28, "method": "weekday_mean", "variant": "Raw",
                   "data_source": f"Synthetic calendar demand seed {SEED}; start {start}; not real sales",
                   "status": "Approved", "forecast_json": json.dumps(rows, sort_keys=True)}
        names = frappe.get_all("LED Forecast Version", filters={"title": title}, pluck="name")
        if len(names) > 1:
            frappe.throw(f"Duplicate E2E forecast title: {title}")
        if names:
            doc = frappe.get_doc("LED Forecast Version", names[0])
            if any(str(doc.get(key) or "") != str(value) for key, value in payload.items()):
                frappe.throw(f"Existing E2E forecast conflicts: {doc.name}")
        else:
            doc = frappe.get_doc({"doctype": "LED Forecast Version", **payload}).insert(ignore_permissions=True)
        versions[item] = doc.name
    return versions


def _prepared_forecast(today):
    """Pure, repeatable fixture; history is generated, not written to ERPNext."""
    start = today.replace(year=today.year - 1, day=1).isoformat()
    history = generate(start=start, months=24, seed=SEED)["rows"]
    daily = forecast(history, today, horizon=28, method="weekday_mean")
    return start, [row for row in daily if row["item_code"] in PRODUCTS]


def _validate(p02, p03, versions, today, before):
    checks = {}
    checks["company"] = frappe.db.exists("Company", COMPANY)
    checks["items"] = all(frappe.db.exists("Item", row["item_code"]) for row in p02.MANIFEST["items"])
    checks["warehouses"] = all(frappe.db.exists("Warehouse", name) for name in WAREHOUSES)
    checks["suppliers"] = all(frappe.db.exists("Supplier", row["supplier_name"]) for row in p02.MANIFEST["suppliers"])
    checks["purchase_prices"] = all(
        frappe.db.exists("Item Price", {"item_code": row["item_code"],
                                        "price_list": "Standard Buying", "uom": row["uom"]})
        for row in p02.MANIFEST["items"] if row["kind"] == "RM")
    checks["operations"] = all(frappe.db.exists("Operation", row["name"]) for row in p03.DATA["operations"])
    checks["workstations"] = all(frappe.db.exists("Workstation", row["name"]) for row in p03.DATA["workstations"])
    checks["boms"] = all(bool(frappe.db.get_value("BOM", {"item": row["item"], "docstatus": 1, "is_active": 1, "is_default": 1}, "name")) for row in p03.DATA["boms"])
    checks["shared_bom"] = bool(snapshot_boms(PRODUCTS, company=COMPANY))
    boms = snapshot_boms(PRODUCTS, company=COMPANY)
    checks["shared_components"] = all(
        any(line["item"] == shared for line in boms[item]["components"])
        for item in PRODUCTS for shared in ("LED-MODULE-STANDARD", "DRIVER-ASSEMBLY-STANDARD"))
    checks["forecasts"] = all(len(demands_from_version(name, COMPANY, today.isoformat())[0]) == 28 for name in versions.values())
    from led_planning.adapters.mts import snapshot as mts_snapshot, plan_snapshot
    mts_details = {}
    for item, version in versions.items():
        inputs = {"warehouses": list(WAREHOUSES),
                  "mts": {"fg_warehouse": "Finished Goods - LMD", "forecast_version": version,
                          "items": [item], "default_policy": {"review_days": 7, "lead_days": 0,
                          "safety_stock": {"type": "fixed", "qty": 0}, "order_multiple": 1}}}
        result = plan_snapshot(mts_snapshot(COMPANY, today.isoformat(), 28, inputs))
        decisions = result["mts"]["items"]
        mts_details[item] = len(decisions) == 1 and decisions[0]["status"] == "Ready" and float(decisions[0]["new_replenishment_qty"]) > 0
    checks["mts_non_posting"] = all(mts_details.values())
    checks["operational_unchanged"] = all(frappe.db.count(dt) == qty for dt, qty in before.items())
    checks["zero_opening_stock"] = frappe.db.count("Stock Ledger Entry") == 0 and frappe.db.count("Bin") == 0
    checks["reorder_disabled"] = not frappe.db.get_single_value("Stock Settings", "auto_indent")
    if not all(checks.values()):
        frappe.throw(f"E2E bootstrap validation failed: {checks}")
    return checks


def _run():
    p01, p02, p03 = _scripts()
    _preflight(p02)
    # Bench execute has no Desk session; the MTS read adapter requires this role.
    frappe.set_user("Administrator")
    before = {dt: frappe.db.count(dt) for dt in OPERATIONAL}
    p01.execute()
    _ensure_warehouses()
    p02.execute()
    settings = _settings()
    boms = _manufacturing(p03)
    today = date.fromisoformat(frappe.utils.nowdate())
    versions = _forecasts(today)
    checks = _validate(p02, p03, versions, today, before)
    report = {"status": "PASS", "site": frappe.local.site, "company": COMPANY,
              "items": len(p02.MANIFEST["items"]), "boms": boms, "forecast_versions": versions,
              "forecast_origin": today.isoformat(), "forecast_horizon_days": 28,
              "settings": settings, "checks": checks,
              "mts_preview_policy": {"review_days": 7, "lead_days": 0, "safety_stock": 0, "order_multiple": 1},
              "next_page": "MTS Inventory Planning"}
    print(json.dumps(report, indent=2, sort_keys=True))
    return report


def run():
    """Seed an empty, app-ready site. No E2E transaction or stock posting."""
    try:
        return _run()
    except Exception as exc:
        # Bench execute retries a method as an expression after an exception.
        # Return a failure object after rollback so it cannot run the seed twice.
        frappe.db.rollback()
        report = {"status": "FAIL", "site": getattr(frappe.local, "site", None),
                  "error": str(exc), "rolled_back": True}
        print(json.dumps(report, sort_keys=True))
        return report
