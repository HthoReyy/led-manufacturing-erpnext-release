"""P01: native ERPNext foundation and approved Role permissions.

Use the target Bench's Python to run this script with --bench and --site.
The bootstrap does not create or assign users or post transactions.
"""

import argparse
import json
import os
from pathlib import Path

import frappe


COMPANY = "LED Manufacturing Demo"
ABBR = "LMD"
COUNTRY = "Vietnam"
CURRENCY = "VND"
FISCAL_YEAR = "2026"
UOMS = (
	{"uom_name": "Nos", "must_be_whole_number": 1, "common_code": "C62"},
	{"uom_name": "Kg", "must_be_whole_number": 0, "category": "Mass"},
	{"uom_name": "Hour", "must_be_whole_number": 0, "common_code": "HUR", "category": "Time"},
)


def _require(doctype, name):
	if not frappe.db.exists(doctype, name):
		frappe.throw(f"Required {doctype} is unavailable: {name}")


def ensure_uoms():
	for values in UOMS:
		if values.get("category") and not frappe.db.exists("UOM Category", values["category"]):
			frappe.get_doc(
				{"doctype": "UOM Category", "category_name": values["category"]}
			).insert(ignore_permissions=True)
		name = values["uom_name"]
		if not frappe.db.exists("UOM", name):
			frappe.get_doc({"doctype": "UOM", **values}).insert(ignore_permissions=True)


def ensure_warehouse_type():
	if not frappe.db.exists("Warehouse Type", "Transit"):
		frappe.get_doc({"doctype": "Warehouse Type", "name": "Transit"}).insert(ignore_permissions=True)


def ensure_company():
	if frappe.db.exists("Company", COMPANY):
		doc = frappe.get_doc("Company", COMPANY)
		if (doc.abbr, doc.country, doc.default_currency) != (ABBR, COUNTRY, CURRENCY):
			frappe.throw(
				f"Existing {COMPANY} does not match the approved identity "
				f"(abbr={doc.abbr}, country={doc.country}, currency={doc.default_currency})."
			)
		return doc

	return frappe.get_doc(
		{
			"doctype": "Company",
			"company_name": COMPANY,
			"abbr": ABBR,
			"country": COUNTRY,
			"default_currency": CURRENCY,
			"is_group": 0,
			"enable_perpetual_inventory": 1,
			"create_chart_of_accounts_based_on": "Standard Template",
			"chart_of_accounts": "Standard",
		}
	).insert(ignore_permissions=True)


def ensure_fiscal_year():
	if frappe.db.exists("Fiscal Year", FISCAL_YEAR):
		doc = frappe.get_doc("Fiscal Year", FISCAL_YEAR)
		if (str(doc.year_start_date), str(doc.year_end_date)) != ("2026-01-01", "2026-12-31"):
			frappe.throw(f"Existing Fiscal Year {FISCAL_YEAR} does not match the approved 2026 dates.")
	else:
		doc = frappe.get_doc(
			{
				"doctype": "Fiscal Year",
				"year": FISCAL_YEAR,
				"year_start_date": "2026-01-01",
				"year_end_date": "2026-12-31",
				"companies": [{"company": COMPANY}],
			}
		).insert(ignore_permissions=True)

	if COMPANY not in {row.company for row in doc.companies}:
		doc.append("companies", {"company": COMPANY})
		doc.save(ignore_permissions=True)
	return doc


def ensure_global_defaults():
	doc = frappe.get_doc("Global Defaults")
	values = {"default_company": COMPANY, "country": COUNTRY, "default_currency": CURRENCY}
	if not doc.default_distance_unit:
		values["default_distance_unit"] = "Kilometer" if frappe.db.exists("UOM", "Kilometer") else "Nos"
	if any(doc.get(key) != value for key, value in values.items()):
		doc.update(values)
		doc.save(ignore_permissions=True)
	return doc


def configure_permissions():
	"""Apply only the RBAC phase of P01 on an existing site."""
	from led_planning.tools.rbac import apply

	return apply()


def verify_permissions():
	"""Read-only verification of the P01 RBAC phase."""
	from led_planning.tools.rbac import verify

	return verify()


def execute(include_rbac=True):
	"""Apply P01 safely; reruns reuse the approved records."""
	_require("Country", COUNTRY)
	_require("Currency", CURRENCY)
	ensure_uoms()
	ensure_warehouse_type()
	company = ensure_company()
	ensure_fiscal_year()
	ensure_global_defaults()

	return {
		"company": company.name,
		"fiscal_year": FISCAL_YEAR,
		"uoms": [row["uom_name"] for row in UOMS],
		"default_company": frappe.db.get_default("company"),
		"default_currency": frappe.db.get_default("currency"),
		"rbac": configure_permissions() if include_rbac else None,
	}


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--bench", type=Path, default=Path.cwd())
	parser.add_argument("--site", required=True)
	modes = parser.add_mutually_exclusive_group()
	modes.add_argument("--rbac-only", action="store_true")
	modes.add_argument("--verify", action="store_true")
	modes.add_argument("--master-data-only", action="store_true")
	args = parser.parse_args()
	sites = (args.bench / "sites").resolve()
	if (Path(args.site).name != args.site or args.site in {".", ".."}
			or not (sites / "apps.txt").is_file() or not (sites / args.site / "site_config.json").is_file()):
		parser.error("Specify an existing, explicitly selected site in the target Bench")
	os.chdir(sites)
	frappe.init(args.site, sites_path=str(sites))
	try:
		frappe.connect()
		frappe.set_user("Administrator")
		if args.verify:
			result = verify_permissions()
			frappe.db.rollback()
		else:
			result = configure_permissions() if args.rbac_only else execute(include_rbac=not args.master_data_only)
			frappe.db.commit()
		print(json.dumps({"site": args.site, **result}, indent=2))
	except Exception:
		if frappe.db:
			frappe.db.rollback()
		raise
	finally:
		frappe.destroy()


if __name__ == "__main__":
	main()
