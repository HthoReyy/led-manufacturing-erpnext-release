"""P01: native ERPNext foundation for LED Manufacturing Demo.

Run with:
    bench --site led.localhost execute scripts.led_manufacturing_p01.execute

The function deliberately creates no users, operational masters, or transactions.

Standard role mapping for later user assignment:
* Production Planner: Manufacturing User, Stock User
* Purchasing Staff: Purchase User
* Warehouse Staff: Stock User
* Production Operator: Manufacturing User
* Sales Staff: Sales User
"""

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
	doc.default_company = COMPANY
	doc.country = COUNTRY
	doc.default_currency = CURRENCY
	doc.default_distance_unit = "Nos"
	doc.save(ignore_permissions=True)
	return doc


def execute():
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
	}
