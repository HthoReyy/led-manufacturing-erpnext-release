"""Read-only extraction of the LED lab fixture for non-posting experiments."""
import frappe

from led_planning.adapters.bom import snapshot_boms
from led_planning.engine.explosion import PlanningError


LED_FINISHED_GOODS = ["LED-DOWNLIGHT-9W", "LED-DOWNLIGHT-12W", "LED-INDUSTRIAL-CUSTOM"]
DEFAULT_WAREHOUSES = ["Stores - LMD", "Semi Finished Goods - LMD", "Finished Goods - LMD"]


def _number(value, fallback):
    value = float(value or 0)
    return value if value > 0 else fallback


def master_snapshot(company="LED Manufacturing Demo", warehouses=None):
    """Return a JSON-safe frozen master-data/input snapshot; never mutates ERPNext."""
    frappe.only_for("System Manager")
    warehouses = list(warehouses or DEFAULT_WAREHOUSES)
    if not frappe.db.exists("Company", company):
        raise PlanningError(f"Company does not exist: {company}")
    boms = snapshot_boms(LED_FINISHED_GOODS, company=company)
    all_items = sorted(boms)
    records = frappe.get_all("Item", filters={"name": ["in", all_items]},
                             fields=["name", "stock_uom", "lead_time_days", "default_material_request_type"])
    if len(records) != len(all_items):
        raise PlanningError("A BOM item is missing from Item master")
    submitted_boms = {payload["name"]: frappe.get_doc("BOM", payload["name"])
                      for payload in boms.values() if payload}
    stations = frappe.get_all("Workstation", filters={"disabled": 0},
                              fields=["name", "total_working_hours", "production_capacity"], order_by="name")
    if not stations:
        raise PlanningError("No enabled workstation is available for simulation")
    preferred = next((station for station in stations if station.name == "Electrical Test Bench"), stations[0])
    capacities = {}
    for station in stations:
        raw_minutes = float(station.total_working_hours or 0) * float(station.production_capacity or 0) * 60
        capacities[station.name] = {"daily_minutes": str(raw_minutes if raw_minutes > 0 else 480),
                                    "source": "Workstation configured hours × production capacity" if raw_minutes > 0 else "Experiment fallback: 480 minutes because workstation capacity is unconfigured"}
    manufactured = {item for item, payload in boms.items() if payload}
    items = {}
    for row in records:
        items[row.name] = {"stock_uom": row.stock_uom, "lead_time_days": int(row.lead_time_days or 0),
                           "policy": row.default_material_request_type,
                           "category": "FG" if row.name in LED_FINISHED_GOODS else "SFG" if row.name in manufactured else "RM"}
    manufacturing = {}
    for item, payload in boms.items():
        if not payload:
            continue
        bom = submitted_boms[payload["name"]]
        operation = next((row for row in (bom.get("operations") or []) if row.get("workstation")), None)
        station = operation.get("workstation") if operation else preferred.name
        time = float(operation.get("time_in_mins") or 0) if operation else 0
        manufacturing[item] = {"workstation": station, "minutes_per_unit": str(time / float(bom.quantity) if time > 0 and bom.quantity else (30 if items[item]["category"] == "FG" else 15)),
                               "source": "BOM operation time_in_mins" if time > 0 else "Experiment fallback by category because BOM operation time is absent"}
    bins = frappe.get_all("Bin", filters={"warehouse": ["in", warehouses], "item_code": ["in", all_items]},
                          fields=["item_code", "warehouse", "actual_qty", "reserved_stock"])
    inventory = {item: 0.0 for item in all_items}
    inventory_detail = []
    for row in bins:
        inventory[row.item_code] += float(row.actual_qty or 0)
        inventory_detail.append({"item": row.item_code, "warehouse": row.warehouse,
                                 "actual_qty": str(row.actual_qty or 0), "bin_reserved_stock": str(row.reserved_stock or 0)})
    operation_stations = {value["workstation"] for value in manufacturing.values()}
    bottleneck = "Electrical Test Bench" if "Electrical Test Bench" in operation_stations else next(iter(sorted(operation_stations)))
    return {"version": "P08-R08-LAB-MASTER-20261103", "company": company, "as_of_date": frappe.utils.nowdate(),
            "warehouses": warehouses, "finished_goods": LED_FINISHED_GOODS, "boms": boms, "items": items,
            "inventory": {item: str(quantity) for item, quantity in inventory.items()}, "inventory_detail": inventory_detail,
            "capacities": capacities, "primary_workstation": preferred.name, "bottleneck_workstation": bottleneck, "manufacturing": manufacturing,
            "assumptions": {"stock": "Bin.actual_qty frozen at extraction; rolling scenarios provide explicit opening inventory so all methods share the same state.",
                            "lead_time": "Item lead_time_days is retained; zero/unconfigured lead uses simulator fallback of 2 purchase days or 1 manufacturing day.",
                            "operations": "BOM operation time/workstation is used when configured; otherwise category fallback is recorded per item."}}
