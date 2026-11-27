"""P02 native master-data seed for the LED Manufacturing baseline.

Run from the bench sites directory with an initialized led.localhost context.
The script creates masters only: it never creates stock, BOMs, or transactions.
"""

import json
from pathlib import Path

import frappe


MANIFEST = json.loads(Path(__file__).with_name("led_manufacturing_p02_manifest.json").read_text())
COMPANY = MANIFEST["company"]
WAREHOUSES = {
	"RM": "Stores - LMD",
	"QC-HOLD": "QC Hold - LMD",
	"WIP": "Work In Progress - LMD",
	"SFG": "Semi Finished Goods - LMD",
	"FG": "Finished Goods - LMD",
}
ITEM_GROUPS = {"FG": "LED Finished Goods", "SFG": "LED Semi-Finished Goods", "RM": "LED Raw Materials"}


def _ensure_tree(doctype, name_field, parent_field, name, parent=None, is_group=0):
	if frappe.db.exists(doctype, name):
		return frappe.get_doc(doctype, name)
	values = {"doctype": doctype, name_field: name, "is_group": is_group}
	if parent:
		values[parent_field] = parent
	return frappe.get_doc(values).insert(ignore_permissions=True)


def ensure_prerequisites():
	if not frappe.db.exists("UOM Category", "Length"):
		frappe.get_doc({"doctype": "UOM Category", "category_name": "Length"}).insert(ignore_permissions=True)
	if not frappe.db.exists("UOM", "Kilometer"):
		frappe.get_doc(
			{"doctype": "UOM", "uom_name": "Kilometer", "common_code": "KMT", "symbol": "km", "category": "Length"}
		).insert(ignore_permissions=True)

	for name, buying, selling in (("Standard Buying", 1, 0), ("Standard Selling", 0, 1)):
		if not frappe.db.exists("Price List", name):
			frappe.get_doc(
				{"doctype": "Price List", "price_list_name": name, "currency": "VND", "buying": buying, "selling": selling}
			).insert(ignore_permissions=True)

	_ensure_tree("Item Group", "item_group_name", "parent_item_group", "All Item Groups", is_group=1)
	_ensure_tree("Item Group", "item_group_name", "parent_item_group", "LED Products", "All Item Groups", 1)
	for name in ITEM_GROUPS.values():
		_ensure_tree("Item Group", "item_group_name", "parent_item_group", name, "LED Products")

	_ensure_tree("Customer Group", "customer_group_name", "parent_customer_group", "All Customer Groups", is_group=1)
	_ensure_tree("Customer Group", "customer_group_name", "parent_customer_group", "Commercial", "All Customer Groups")
	_ensure_tree("Supplier Group", "supplier_group_name", "parent_supplier_group", "All Supplier Groups", is_group=1)
	_ensure_tree("Supplier Group", "supplier_group_name", "parent_supplier_group", "LED Component Suppliers", "All Supplier Groups")
	_ensure_tree("Territory", "territory_name", "parent_territory", "All Territories", is_group=1)
	_ensure_tree("Territory", "territory_name", "parent_territory", "Vietnam", "All Territories")


def ensure_warehouses():
	root = "All Warehouses - LMD"
	for logical, warehouse_name in (("QC-HOLD", "QC Hold"), ("SFG", "Semi Finished Goods")):
		physical = WAREHOUSES[logical]
		if not frappe.db.exists("Warehouse", physical):
			frappe.get_doc(
				{
					"doctype": "Warehouse",
					"warehouse_name": warehouse_name,
					"company": COMPANY,
					"parent_warehouse": root,
					"is_group": 0,
				}
			).insert(ignore_permissions=True)

	for physical in WAREHOUSES.values():
		if not frappe.db.exists("Warehouse", {"name": physical, "company": COMPANY, "is_group": 0}):
			frappe.throw(f"Required leaf warehouse is unavailable: {physical}")

	company = frappe.get_doc("Company", COMPANY)
	company.default_wip_warehouse = WAREHOUSES["WIP"]
	company.default_fg_warehouse = WAREHOUSES["FG"]
	company.save(ignore_permissions=True)


def ensure_parties():
	parties = {"customers": {}, "suppliers": {}}
	for row in MANIFEST["customers"]:
		name = frappe.db.get_value("Customer", {"customer_name": row["customer_name"]}, "name")
		if not name:
			name = frappe.get_doc(
				{
					"doctype": "Customer",
					"customer_name": row["customer_name"],
					"customer_type": "Company",
					"customer_group": "Commercial",
					"territory": "Vietnam",
					"default_currency": "VND",
					"default_price_list": "Standard Selling",
				}
			).insert(ignore_permissions=True).name
		parties["customers"][row["customer_name"]] = name

	for row in MANIFEST["suppliers"]:
		name = frappe.db.get_value("Supplier", {"supplier_name": row["supplier_name"]}, "name")
		if not name:
			name = frappe.get_doc(
				{
					"doctype": "Supplier",
					"supplier_name": row["supplier_name"],
					"supplier_type": "Company",
					"supplier_group": "LED Component Suppliers",
					"country": "Vietnam",
					"default_currency": "VND",
					"default_price_list": "Standard Buying",
				}
			).insert(ignore_permissions=True).name
		parties["suppliers"][row["key"]] = name
	return parties


def ensure_item(row, suppliers):
	if frappe.db.exists("Item", row["item_code"]):
		return
	is_raw = row["kind"] == "RM"
	is_fg = row["kind"] == "FG"
	item = {
		"doctype": "Item",
		"item_code": row["item_code"],
		"item_name": row["item_name"],
		"item_group": ITEM_GROUPS[row["kind"]],
		"stock_uom": row["uom"],
		"is_stock_item": 1,
		"is_purchase_item": 1 if is_raw else 0,
		"is_sales_item": 1 if is_fg else 0,
		"include_item_in_manufacturing": 1,
		"lead_time_days": row["lead_time_days"],
		"default_material_request_type": "Purchase" if is_raw else "Manufacture",
		"item_defaults": [
			{
				"company": COMPANY,
				"default_warehouse": WAREHOUSES[row["warehouse"]],
				"default_price_list": "Standard Buying" if is_raw else ("Standard Selling" if is_fg else None),
				"default_supplier": suppliers.get(row.get("supplier")),
			}
		],
	}
	if is_raw:
		item["supplier_items"] = [{"supplier": suppliers[row["supplier"]]}]
	frappe.get_doc(item).insert(ignore_permissions=True)


def ensure_prices(rows, suppliers):
	for row in rows:
		if "price" not in row:
			continue
		price_list = "Standard Buying" if row["kind"] == "RM" else "Standard Selling"
		filters = {"item_code": row["item_code"], "price_list": price_list, "uom": row["uom"]}
		if row["kind"] == "RM":
			filters["supplier"] = suppliers[row["supplier"]]
		if not frappe.db.exists("Item Price", filters):
			values = {**filters, "doctype": "Item Price", "price_list_rate": row["price"]}
			frappe.get_doc(values).insert(ignore_permissions=True)


def execute():
	if not frappe.db.exists("Company", COMPANY):
		frappe.throw("P01 Company is required before P02.")
	ensure_prerequisites()
	defaults = frappe.get_doc("Global Defaults")
	defaults.default_distance_unit = "Kilometer"
	defaults.save(ignore_permissions=True)
	ensure_warehouses()
	parties = ensure_parties()
	for row in MANIFEST["items"]:
		ensure_item(row, parties["suppliers"])
	ensure_prices(MANIFEST["items"], parties["suppliers"])
	return {"items": len(MANIFEST["items"]), "customers": len(parties["customers"]), "suppliers": len(parties["suppliers"]), "warehouses": WAREHOUSES}
