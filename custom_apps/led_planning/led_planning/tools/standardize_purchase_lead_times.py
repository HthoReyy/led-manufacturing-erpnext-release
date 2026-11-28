"""Apply P02 raw-material lead times to an existing LED site.

Run ``bench --site lmd.localhost execute led_planning.tools.standardize_purchase_lead_times.run --kwargs "{'apply': True}"``.
Bench commits a successful execute call and rolls back an exception.
"""

import frappe

from led_planning.tools.bootstrap_e2e import _scripts


def run(apply=False):
    if frappe.local.site != "lmd.localhost":
        frappe.throw("Select lmd.localhost")
    _, p02, _ = _scripts()
    if not frappe.db.exists("Company", p02.COMPANY):
        frappe.throw("LED Manufacturing Demo company is required")
    specs = p02.MANIFEST["items"]
    raw = {row["item_code"]: row["lead_time_days"] for row in specs if row["kind"] == "RM"}
    manufactured = {row["item_code"]: row["lead_time_days"] for row in specs if row["kind"] != "RM"}
    if len(specs) != 18 or len(raw) != 12 or len(manufactured) != 6 or frappe.db.count("Item") != 18:
        frappe.throw("Unexpected Item population or P02 manifest")
    before = {}
    for code in sorted(raw | manufactured):
        item = frappe.get_doc("Item", code, for_update=True)
        before[code] = int(item.lead_time_days or 0)
        expected_type = "Purchase" if code in raw else "Manufacture"
        if item.default_material_request_type != expected_type:
            frappe.throw(f"Unexpected material request type: {code}")
        if code in manufactured and before[code] != manufactured[code]:
            frappe.throw(f"Manufacturing lead time diverged: {code}")
        if code in raw and before[code] not in (raw[code], {9: 21, 7: 14, 5: 14, 3: 14}.get(raw[code])):
            # Packaging carton is the sole 7 -> 3 exception.
            if not (code == "RM-PACKAGING-CARTON" and before[code] == 7):
                frappe.throw(f"Unexpected existing purchase lead time: {code}")
    if apply:
        for code, days in raw.items():
            if before[code] != days:
                frappe.db.set_value("Item", code, "lead_time_days", days, update_modified=False)
        for code, days in raw.items():
            if int(frappe.db.get_value("Item", code, "lead_time_days")) != days:
                frappe.throw(f"Lead-time update failed: {code}")
    return {"applied": bool(apply), "before": before, "target": raw}
