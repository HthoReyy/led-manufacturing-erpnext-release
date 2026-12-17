"""Prepare a genuinely calculated what-if run for the second Company.

Only the first Company has certified Forecast inputs. The second Company
can legally use the native ERPNext what-if path, with its own non-shared
BOM. No historical or forecast record is imported, fabricated or amended.
"""
import json
import frappe
from led_planning.tests.feature003_compete import (
    SITES, connect, OTHER, FG, RM, MANAGER, PLANNER, RUN, control, sources,
)


def other_run(site):
    with connect(site):
        root = "LED-F003-SECOND-COMPANY"
        wh = frappe.db.get_value("Warehouse", dict(company=OTHER, is_group=0, disabled=0))
        assert wh
        assert not frappe.db.exists("Item", root)
        group = frappe.db.get_value("Item", FG, "item_group")
        frappe.get_doc(dict(doctype="Item", item_code=root, item_name=root,
            item_group=group, stock_uom="Nos", is_stock_item=1, is_purchase_item=0,
            is_sales_item=1, include_item_in_manufacturing=1,
            default_material_request_type="Manufacture",
            item_defaults=[dict(company=OTHER, default_warehouse=wh)])).insert()
        doc = frappe.get_doc(dict(doctype="BOM", item=root, company=OTHER,
            quantity=1, uom="Nos", currency="VND", conversion_rate=1, is_active=1, is_default=1,
            rm_cost_as_per="Price List", buying_price_list="Standard Buying",
            default_source_warehouse=wh, default_target_warehouse=wh,
            items=[dict(item_code=RM, qty=1, uom="Nos", conversion_factor=1,
                        include_item_in_manufacturing=1, source_warehouse=wh)]))
        doc.insert()
        doc.submit()
        today = frappe.utils.nowdate()
        inputs = dict(warehouses=[wh], demands=[dict(id="F003-OTHER", item=root, qty=10,
            date=str(frappe.utils.add_days(today, 10)), priority=0)])
        run = frappe.get_doc(dict(doctype=RUN, title="F003 Company B what-if", company=OTHER,
            mode="ERPNext", as_of_date=today, horizon_days=28, input_json=json.dumps(inputs)))
        run.insert()
        result = run.execute_planning()
        snap = json.loads(run.snapshot_json)
        assert not float(snap["available_stock"][RM])
        index, = [i for i, rec in enumerate(result["recommendations"]) if rec["item"] == RM]
        assert int(result["recommendations"][index]["qty"]) == 10
        frappe.db.commit()
    with connect(site, MANAGER):
        run = frappe.get_doc(RUN, run.name)
        run.review_recommendation(index, "Approved")
        frappe.db.commit()
    return dict(site=site, company=OTHER, warehouse=wh, index=index, run=run.name,
                bom=doc.name, raw_item=RM, gross=10, credited=0, qty=10)


def require_denial(job):
    assert frappe.session.user == PLANNER
    run = frappe.get_doc(RUN, job["run"])
    assert run.company == OTHER
    try:
        run.create_recommendation_draft(job["index"], job["warehouse"], 0)
    except frappe.ValidationError as exc:
        assert "what-if" in str(exc)
        return str(exc)
    raise AssertionError("What-if plan created native coverage")
