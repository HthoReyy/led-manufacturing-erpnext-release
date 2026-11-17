"""Idempotent P03 manufacturing masters for led.localhost.

Run with the bench Python environment from sites/ after frappe.init/connect.
The caller commits only if execute() returns. Submitted BOM conflicts raise.
"""

import json
from collections import Counter
from pathlib import Path

import frappe


DATA = json.loads(Path(__file__).with_name("led_manufacturing_p03_manifest.json").read_text())
P02 = json.loads(Path(__file__).with_name("led_manufacturing_p02_manifest.json").read_text())
COMPANY = DATA["company"]
RAW = {row["item_code"]: row for row in P02["items"] if row["kind"] == "RM"}
SFG = {row["item_code"] for row in P02["items"] if row["kind"] == "SFG"}
FG = {row["item_code"] for row in P02["items"] if row["kind"] == "FG"}
ROUTINGS = {row["name"]: row for row in DATA["routings"]}
OPERATIONS = {row["name"]: row for row in DATA["operations"]}


def preflight(allowed_site="led.localhost"):
	# Preserve the original default and allow only the explicitly named
	# disposable team and MTS demo sites for guarded wrappers.
	if allowed_site not in ("led.localhost", "led-r10-demo.localhost", "led-mts.localhost") or frappe.local.site != allowed_site:
		frappe.throw("P03 is restricted to the explicitly selected approved site")
	company = frappe.db.get_value("Company", COMPANY, ["abbr", "default_currency"], as_dict=True)
	if not company or (company.abbr, company.default_currency) != ("LMD", "VND"):
		frappe.throw("P01 Company identity or currency does not match P03")
	if len(DATA["boms"]) != 6 or {b["item"] for b in DATA["boms"]} != FG | SFG:
		frappe.throw("P03 requires exactly the six P02 manufactured items")
	for row in P02["items"]:
		actual = frappe.db.get_value("Item", row["item_code"], ["stock_uom", "is_stock_item", "include_item_in_manufacturing", "is_purchase_item", "is_sales_item"], as_dict=True)
		if not actual or (actual.stock_uom, actual.is_stock_item, actual.include_item_in_manufacturing) != (row["uom"], 1, 1):
			frappe.throw(f"P02 Item mismatch: {row['item_code']}")
		if row["kind"] == "RM":
			if not actual.is_purchase_item or actual.is_sales_item:
				frappe.throw(f"Raw Item sourcing mismatch: {row['item_code']}")
			price = frappe.db.get_value("Item Price", {"item_code": row["item_code"], "price_list": "Standard Buying", "uom": row["uom"]}, "price_list_rate")
			if price is None or float(price) != row["price"]:
				frappe.throw(f"P02 sample price mismatch: {row['item_code']}")
	for b in DATA["boms"]:
		if b["routing"] not in ROUTINGS or not b["materials"] or b["item"] in b["materials"]:
			frappe.throw(f"Invalid BOM manifest row: {b['item']}")
		for component, qty in b["materials"].items():
			if component not in RAW and component not in SFG or not isinstance(qty, int) or qty <= 0:
				frappe.throw(f"Invalid whole-unit component {component} in {b['item']}")
			if b["item"] in SFG and component in SFG:
				frappe.throw("SFG BOM cannot consume another SFG in this three-level fixture")
	for b in DATA["boms"]:
		if b["item"] in FG and not any(x in SFG for x in b["materials"]):
			frappe.throw(f"FG lacks SFG path: {b['item']}")
	for name in ("Stores - LMD", "Work In Progress - LMD", "Semi Finished Goods - LMD", "Finished Goods - LMD"):
		if not frappe.db.exists("Warehouse", {"name": name, "company": COMPANY, "is_group": 0}):
			frappe.throw(f"P02 leaf warehouse missing: {name}")


def ensure_workstations():
	if not frappe.db.exists("Workstation Operating Component", "Labor and Utilities"):
		frappe.get_doc({"doctype": "Workstation Operating Component", "component_name": "Labor and Utilities"}).insert(ignore_permissions=True)
	for row in DATA["workstations"]:
		name = row["name"]
		if frappe.db.exists("Workstation", name):
			doc = frappe.get_doc("Workstation", name)
			if doc.production_capacity != row["capacity"] or round(doc.hour_rate) != row["hourly_cost"]:
				frappe.throw(f"Existing workstation conflicts with P03: {name}")
			continue
		frappe.get_doc({
			"doctype": "Workstation", "workstation_name": name,
			"production_capacity": row["capacity"], "status": "Production",
			"working_hours": [{"start_time": "08:00:00", "end_time": "12:00:00"}, {"start_time": "13:00:00", "end_time": "17:00:00"}],
			"workstation_costs": [{"operating_component": "Labor and Utilities", "operating_cost": row["hourly_cost"]}],
		}).insert(ignore_permissions=True)


def ensure_operations():
	for row in DATA["operations"]:
		name = row["name"]
		if frappe.db.exists("Operation", name):
			if frappe.db.get_value("Operation", name, "workstation") != row["workstation"]:
				frappe.throw(f"Existing operation conflicts with P03: {name}")
			continue
		frappe.get_doc({"doctype": "Operation", "name": name, "workstation": row["workstation"], "description": name}).insert(ignore_permissions=True)


def steps(routing):
	return [(name, OPERATIONS[name]["workstation"], minutes, idx) for idx, (name, minutes) in enumerate(ROUTINGS[routing]["steps"], 1)]


def ensure_routings():
	for row in DATA["routings"]:
		name = row["name"]
		if frappe.db.exists("Routing", name):
			doc = frappe.get_doc("Routing", name)
			actual = [(x.operation, x.workstation, x.time_in_mins, x.sequence_id) for x in doc.operations]
			if actual != steps(name):
				frappe.throw(f"Existing routing conflicts with P03: {name}")
			continue
		frappe.get_doc({"doctype": "Routing", "routing_name": name, "operations": [
			{"operation": op, "workstation": OPERATIONS[op]["workstation"], "time_in_mins": minutes, "sequence_id": idx, "batch_size": 1}
			for idx, (op, minutes) in enumerate(row["steps"], 1)
		]}).insert(ignore_permissions=True)


def existing_bom(item):
	return frappe.get_all("BOM", filters={"item": item, "docstatus": ["<", 2]}, fields=["name", "docstatus", "is_default"])


def ensure_bom(row):
	item = row["item"]
	previous = existing_bom(item)
	if previous:
		if len(previous) != 1 or previous[0].docstatus != 1 or not previous[0].is_default:
			frappe.throw(f"Existing BOM state conflicts with P03: {item}")
		doc = frappe.get_doc("BOM", previous[0].name)
		actual_materials = {x.item_code: x.qty for x in doc.items}
		actual_steps = [(x.operation, x.workstation, x.time_in_mins, x.sequence_id) for x in doc.operations]
		if actual_materials != row["materials"] or doc.routing != row["routing"] or actual_steps != steps(row["routing"]):
			frappe.throw(f"Submitted BOM differs from P03 manifest: {item}")
		return doc.name

	items = []
	for component, qty in row["materials"].items():
		child_bom = frappe.db.get_value("Item", component, "default_bom") if component in SFG else None
		if component in SFG and not child_bom:
			frappe.throw(f"Child SFG BOM is not submitted: {component}")
		items.append({"item_code": component, "qty": qty, "uom": "Nos", "conversion_factor": 1,
			"bom_no": child_bom, "include_item_in_manufacturing": 1, "source_warehouse": "Semi Finished Goods - LMD" if child_bom else "Stores - LMD"})
	doc = frappe.get_doc({"doctype": "BOM", "item": item, "company": COMPANY, "quantity": 1,
		"uom": "Nos", "currency": "VND", "conversion_rate": 1,
		"is_active": 1, "is_default": 1, "with_operations": 1,
		"routing": row["routing"], "transfer_material_against": "Work Order",
		"rm_cost_as_per": "Price List", "buying_price_list": "Standard Buying",
		"default_source_warehouse": "Stores - LMD",
		"default_target_warehouse": "Semi Finished Goods - LMD" if item in SFG else "Finished Goods - LMD",
		"items": items})
	doc.insert(ignore_permissions=True)
	if not doc.operations or {x.item_code: x.qty for x in doc.items} != row["materials"]:
		frappe.throw(f"BOM pre-submit validation failed: {item}")
	if [(x.operation, x.workstation, x.time_in_mins, x.sequence_id) for x in doc.operations] != steps(row["routing"]):
		frappe.throw(f"BOM routing pre-submit validation failed: {item}")
	if any(x.bom_no and frappe.db.get_value("BOM", x.bom_no, "docstatus") != 1 for x in doc.items):
		frappe.throw(f"BOM child validation failed: {item}")
	if doc.raw_material_cost <= 0 or doc.operating_cost <= 0:
		frappe.throw(f"BOM costing pre-submit validation failed: {item}")
	doc.submit()
	return doc.name


def execute():
	preflight()
	ensure_workstations()
	ensure_operations()
	ensure_routings()
	return {row["item"]: ensure_bom(row) for row in DATA["boms"]}
