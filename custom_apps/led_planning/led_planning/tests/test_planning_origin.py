"""The path from a Work Order to its planned purchase uses stored identities only."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import frappe

from led_planning.adapters import planning_origin as origin

SNAPSHOT = {"demands": [
    {"id": "D-SO", "item": "LAMP", "date": "2026-12-28", "qty": "320", "source": "Sales Order:SO-1:row-1"},
    {"id": "D-OTHER", "item": "LAMP", "date": "2026-12-28", "qty": "320", "source": "Sales Order:SO-10:row-9"},
    {"id": "D-FC", "item": "LAMP", "date": "2026-12-28", "qty": "320", "source": "Forecast:FC-1"}],
    "forecast_version": {"name": "FC-1"},
    "forecast_consumption": [{"item": "LAMP", "date": "2026-12-28", "consumed_qty": "13"}, {"item": "LAMP", "date": "2026-12-29", "consumed_qty": "0"}]}
ORDER = frappe._dict(name="WO-1", company="C", sales_order="SO-1", sales_order_item="row-1", production_plan="PP-1")
CLAIMS = [frappe._dict(name=f"CL-{n}", source_run="RUN-1", demand_id=d, item_code="SINK", covered_qty=320, requirement_date="2026-12-27", native_name=f"MR-{n}")
          for n, d in enumerate(("D-SO", "D-OTHER", "D-FC"), 1)]


def answers(doctype, **_):
    return {"LED Replenishment Claim": CLAIMS, "LED MRP Run": [frappe._dict(name="RUN-1", as_of_date="2026-12-20", snapshot_json=json.dumps(SNAPSHOT))],
            "Purchase Order Item": [frappe._dict(name="line", parent="PO-1", stock_qty=320, received_qty=200, conversion_factor=1, schedule_date="2026-12-23")],
            "Purchase Receipt Item": [frappe._dict(purchase_order_item="line", parent="PR-1", stock_qty=200)], "LED Procurement Proposal": ["PP-9"]}[doctype]


class OriginTests(unittest.TestCase):
    def ask(self, order=ORDER, hidden=(), entries=("CL-1", "CL-2", "CL-3")):
        visible = SimpleNamespace(reads=lambda doctype, name: bool(name) and doctype not in hidden)
        db = SimpleNamespace(get_value=lambda *a, **k: order)
        with (patch.object(origin.frappe, "only_for"), patch.object(origin.frappe, "db", db), patch.object(origin.frappe, "get_all", answers),
              patch.object(origin.frappe, "has_permission", return_value=True), patch.object(origin.sources, "require_company"),
              patch.object(origin.sources, "Visible", return_value=visible),
              patch.object(origin, "released", return_value={n: {"claim": n, "stock_uom": "Nos", "material_request_item": "mri"} for n in entries})):
            return origin.get_origin("WO-1")

    def test_only_the_demand_of_this_sales_order_row_is_followed(self):
        found = self.ask()
        self.assertEqual(found["state"], "Planned")
        self.assertEqual([r["material_request"] for r in found["rows"]], ["MR-1"])
        row = found["rows"][0]
        self.assertEqual((row["qty"], row["forecast_version"], row["forecast_replaced"], row["proposal"], row["run"]), ("320", "FC-1", "13", "PP-9", "RUN-1"))
        self.assertEqual(row["orders"], [{"name": "PO-1", "qty": "320", "received": "200", "date": "2026-12-23", "receipts": ["PR-1"]}])

    def test_a_similar_name_quantity_or_date_is_not_a_link(self):
        self.assertEqual(set(origin.demand_of(SNAPSHOT, "Sales Order:SO-1:row-1")), {"D-SO"})
        self.assertEqual(self.ask(order=frappe._dict(ORDER, sales_order_item="row-2"))["state"], "No released purchase")

    def test_no_sales_order_and_no_release_are_stated(self):
        self.assertEqual(self.ask(order=frappe._dict(ORDER, sales_order=None))["state"], "No customer order")
        self.assertEqual(self.ask(entries=())["state"], "No released purchase")

    def test_hidden_records_lose_their_name_or_the_whole_row(self):
        row = self.ask(hidden=("Purchase Order", "LED Forecast Version"))["rows"][0]
        self.assertEqual((row["orders"][0]["name"], row["forecast_version"]), (None, None))
        for doctype in ("LED MRP Run", "Material Request"):
            found = self.ask(hidden=(doctype,))
            self.assertEqual((found["state"], found["rows"]), ("Hidden", []))
        found = self.ask(hidden=("Sales Order",))
        self.assertEqual((found["state"], found["sales_order"], found["rows"]), ("Hidden", None, []))

    def test_an_unreadable_work_order_is_refused(self):
        with (patch.object(origin.frappe, "only_for"), patch.object(origin.frappe, "db", SimpleNamespace(get_value=lambda *a, **k: ORDER)),
              patch.object(origin.frappe, "has_permission", return_value=False),
              patch.object(origin.frappe, "throw", side_effect=lambda m, e=Exception: (_ for _ in ()).throw(e(m)))):
            with self.assertRaises(frappe.PermissionError):
                origin.get_origin("WO-1")


if __name__ == "__main__":
    unittest.main()
