"""Native Feature 003 acceptance checks, restricted to the owner-authorized site.

The related persona, ownership, failure and API cases live in
feature003_faults and feature003_permissions_site. The native replay driver
is feature003_replay. Each uses a separate, explicitly admitted fixture.
Every case in this module rolls back; this module never provisions a site or enables a profile.
"""
import json
import time
from decimal import Decimal

import frappe

from led_planning.engine.explosion import PlanningError
from led_planning.services import release_sources
from led_planning.services.stock_quantity import canonical_line, prepare_request, verify_request
from led_planning.tests.feature003_isolation import assert_isolated_site


def migrate_guarded():
    from led_planning.tests.feature003_environment_site import migrate_guarded as migrate
    return migrate()


def recover_guarded(database):
    from led_planning.tests.feature003_environment_site import recover_guarded as recover
    return recover(database)


def run():
    identity = assert_isolated_site()
    frappe.set_user("Administrator")
    company = "LED Manufacturing Demo"
    warehouse = frappe.db.get_value("Warehouse", {"company": company, "is_group": 0, "disabled": 0}, "name")
    items = frappe.get_all("Item", filters={"is_stock_item": 1, "disabled": 0}, fields=["name", "stock_uom", "is_purchase_item"])
    item = next(row for row in items if row.is_purchase_item and row.stock_uom == "Nos")
    fg = frappe.db.get_value("BOM", {"docstatus": 1, "is_active": 1}, "item")
    cases = []
    started = time.monotonic()
    counts = lambda: {kind: frappe.db.count(kind) for kind in (
        "Material Request", "Material Request Item", "LED Replenishment Claim",
        "Stock Entry", "Stock Ledger Entry", "GL Entry", "LED Operational Release")}
    before = counts()
    frappe.db.rollback()

    def check(name, call, error=None):
        try:
            if error:
                try:
                    call()
                except error:
                    pass
                else:
                    raise AssertionError("Expected rejection: " + name)
            else:
                call()
            cases.append({"name": name, "result": "pass"})
        finally:
            frappe.db.rollback()
            frappe.set_user("Administrator")
        assert counts() == before, name + " left persisted changes after rollback"
        frappe.db.rollback()

    def request(action="Purchase", code=None, quantity="10"):
        line = canonical_line(code or item.name, quantity, warehouse, frappe.utils.nowdate())
        doc = frappe.get_doc({"doctype": "Material Request", "__islocal": 1, "company": company,
            "material_request_type": action, "schedule_date": frappe.utils.nowdate(), "items": [line]})
        prepare_request(doc, quantity)
        return doc

    def native(action):
        doc = request(action, fg if action == "Manufacture" else None)
        doc.insert()
        doc.reload()
        verify_request(doc, "10", expected_company=company, expected_action=action,
            expected_item=doc.items[0].item_code, expected_warehouse=warehouse,
            expected_date=frappe.utils.nowdate(), expected_child=doc.items[0].name)
        assert doc.items[0].uom == doc.items[0].stock_uom == "Nos"
        assert Decimal(str(doc.items[0].stock_qty)) == Decimal("10")
        assert Decimal(str(doc.items[0].conversion_factor)) == 1
        assert doc.items[0].parent == doc.name

    check("native Purchase canonical 10 Nos factor one", lambda: native("Purchase"))
    check("native Manufacture canonical 10 Nos factor one", lambda: native("Manufacture"))

    def box_default():
        if not frappe.db.exists("UOM", "Box"):
            frappe.get_doc({"doctype": "UOM", "uom_name": "Box", "must_be_whole_number": 1}).insert()
        doc = frappe.get_doc("Item", item.name)
        if not any(row.uom == "Box" for row in doc.uoms):
            doc.append("uoms", {"uom": "Box", "conversion_factor": 10})
        doc.purchase_uom = "Box"
        doc.save()

    def purchase_default():
        box_default()
        native("Purchase")
    check("native purchase Box default cannot inflate canonical request", purchase_default)

    def alternate():
        box_default()
        doc = frappe.get_doc({"doctype": "Material Request", "company": company,
            "material_request_type": "Purchase", "schedule_date": frappe.utils.nowdate(),
            "items": [{"item_code": item.name, "qty": 5, "uom": "Box", "stock_uom": "Nos",
                "conversion_factor": 10, "warehouse": warehouse, "schedule_date": frappe.utils.nowdate()}]})
        doc.insert()
        assert doc.items[0].qty == 5 and doc.items[0].stock_qty == 50
        verify_request(doc, "5")
    check("false Box versus Nos equivalence rejected", alternate, PlanningError)

    check("whole stock UOM rejects fractional quantity before insert",
          lambda: request(quantity="10.5"), PlanningError)
    def fractional_doc(quantity):
        assert frappe.db.get_value("UOM", "Kg", "must_be_whole_number") == 0
        code = "F003-NATIVE-DECIMAL"
        frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": code,
            "item_group": frappe.db.get_value("Item", item.name, "item_group"),
            "stock_uom": "Kg", "is_stock_item": 1, "is_purchase_item": 1}).insert()
        return frappe.get_doc({"doctype": "Material Request", "__islocal": 1, "company": company,
            "material_request_type": "Purchase", "schedule_date": frappe.utils.nowdate(),
            "items": [canonical_line(code, quantity, warehouse, frappe.utils.nowdate())]})

    def fractional_native():
        doc = fractional_doc("1.125")
        prepare_request(doc, "1.125"); doc.insert(); doc.reload(); verify_request(doc, "1.125")
        assert Decimal(str(doc.items[0].stock_qty)) == Decimal("1.125")
    check("non-whole Kg passes actual native fractional quantity and Stock UOM proof", fractional_native)

    def precision_boundary():
        doc = fractional_doc("1")
        precision = min(doc.items[0].precision("qty"), doc.items[0].precision("stock_qty"))
        reviewed = Decimal("1") + Decimal(1).scaleb(-precision-1)
        doc.items[0].qty = float(reviewed)
        prepare_request(doc, reviewed)
    check("non-whole UOM cannot silently round a quantity beyond native precision",
          precision_boundary, PlanningError)

    def changed(field, value):
        doc = request()
        doc.insert()
        doc.items[0].set(field, value)
        verify_request(doc, "10", expected_child=doc.items[0].name)
    check("post-native stock inflation aborts quantity proof", lambda: changed("stock_qty", 100), PlanningError)
    check("post-native reparented child aborts ownership proof", lambda: changed("parent", "FOREIGN-MR"), PlanningError)

    def bad_child():
        doc = request()
        doc.insert()
        verify_request(doc, "10", expected_child="FOREIGN-CHILD")
    check("exact recorded native child required", bad_child, PlanningError)
    check("operational profile remains disabled", release_sources.profile, release_sources.ReleaseUnavailable)
    check("direct low-level creating admission denied", release_sources.require_creation, release_sources.ReleaseUnavailable)

    def authority_write():
        frappe.get_doc({"doctype": "LED Operational Release", "company": company,
                        "state": "Inactive", "revision": 0}).insert()
    check("Administrator cannot forge service-owned authority via native insert", authority_write, frappe.PermissionError)

    def guest():
        frappe.set_user("Guest")
        request().insert()
    check("Guest retains native Material Request Create denial", guest, frappe.PermissionError)
    return {"site": identity["site"], "database": identity["database"],
        "pass": len(cases), "fail": 0, "error": 0, "skip": 0, "cases": cases,
        "before_counts": before, "after_counts": counts(), "seconds": time.monotonic()-started,
        "scope": "native MR validation, canonical UOM, exact child, disabled profile, rollback and direct authority denial"}


if __name__ == "__main__":
    frappe.init(site="led-f003-test.localhost", sites_path=".")
    frappe.connect()
    try:
        print(json.dumps(run(), indent=2))
    finally:
        frappe.db.rollback()
        frappe.destroy()
