"""Adapter contract tests with controlled ERPNext records; no DB writes."""
import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

from led_planning.adapters import erpnext


def row(**kw):
    return SimpleNamespace(**kw)


class FakeDB:
    def exists(self, doctype, name):
        return doctype == "Company" and name == "LED"

    def get_value(self, doctype, name, fields, as_dict=False):
        if doctype == "Warehouse":
            return row(company="LED", is_group=0, disabled=0)
        return {"PO-FREE": row(company="LED", docstatus=1, status="To Receive", is_subcontracted=0),
                "PO-LINKED": row(company="LED", docstatus=1, status="To Receive", is_subcontracted=0),
                "PO-CANCEL": row(company="LED", docstatus=2, status="Cancelled", is_subcontracted=0)}[name]


def fake_records(doctype, **kwargs):
    item = lambda name, action, safety=0: row(name=name, stock_uom="Nos", default_material_request_type=action,
                                                lead_time_days=0, safety_stock=safety, min_order_qty=0)
    po = lambda name, parent, linked=None: row(name=name, parent=parent, item_code="RM", qty=10, received_qty=4,
                                               conversion_factor=2, schedule_date="2026-12-03", delivered_by_supplier=0,
                                               material_request=linked, sales_order=None, production_plan=None, project=None)
    wo = lambda name, linked=None: row(name=name, production_item="SFG", qty=8, produced_qty=3,
                                      planned_end_date="2026-12-03", production_plan=linked,
                                      sales_order=None, material_request=None, project=None)
    return {
        "Item": [item("FG", "Manufacture"), item("SFG", "Manufacture", 1), item("RM", "Purchase")],
        "Bin": [row(item_code="SFG", warehouse="WH", actual_qty=6, reserved_stock=2)],
        "Stock Reservation Entry": [row(name="SRE-1", item_code="SFG", warehouse="WH", reserved_qty=3,
                                         delivered_qty=1, transferred_qty=0, consumed_qty=0,
                                         from_voucher_type=None, from_voucher_no=None)],
        "Purchase Order Item": [po("ROW-1", "PO-FREE"), po("ROW-2", "PO-LINKED", "MR-1"), po("ROW-3", "PO-CANCEL")],
        "Work Order": [wo("WO-FREE"), wo("WO-LINKED", "PLAN-1")],
    }[doctype]


class AdapterTests(unittest.TestCase):
    def test_reserved_stock_safety_partial_receipt_and_commitments(self):
        bom = {"FG": {"output_qty": 1, "components": [{"item": "SFG", "stock_qty": 1}]},
               "SFG": {"output_qty": 1, "components": [{"item": "RM", "stock_qty": 1}]}, "RM": None}
        fake = row(db=FakeDB(), get_all=fake_records, only_for=lambda role: None,
                   utils=row(nowdate=lambda: date.today().isoformat()))
        inputs = {"warehouses": ["WH"], "demands": [{"id": "D", "item": "FG", "qty": 1, "date": "2026-12-05"}]}
        with patch.object(erpnext, "frappe", fake), patch.object(erpnext, "snapshot_boms", return_value=bom), \
             patch.object(erpnext, "authorize_erpnext_snapshot"), \
             patch.object(erpnext, "is_limited_planner", return_value=False), \
             patch.object(erpnext, "require_source_read"):
            result = erpnext.snapshot("LED", date.today().isoformat(), 90, inputs)
        self.assertEqual(result["available_stock"]["SFG"], "3")  # 6 - (3 - 1) - safety 1
        supplies = {x["source"]: x["qty"] for x in result["supplies"]}
        self.assertEqual(supplies, {"Purchase Order:PO-FREE:ROW-1": "12", "Work Order:WO-FREE": "5"})
        self.assertTrue(any("PO-LINKED" in e["reason"] for e in result["exceptions"]))
        self.assertTrue(any("WO-LINKED" in e["reason"] for e in result["exceptions"]))


if __name__ == "__main__":
    unittest.main()
