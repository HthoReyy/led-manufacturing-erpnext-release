import copy
import unittest
from decimal import Decimal

from led_planning.engine.explosion import PlanningError
from led_planning.engine.linked import reconcile


def fixture():
    return {
        "as_of_date": "2026-11-01", "horizon_days": 60,
        "warehouses": ["WH"],
        "boms": {"FG": {"name": "BOM-FG", "output_qty": 1, "components": [{"item": "SFG", "stock_qty": 1}]},
                 "SFG": {"name": "BOM-SFG", "output_qty": 1, "components": [{"item": "RM", "stock_qty": 2}]}, "RM": None},
        "item_settings": [{"name": x, "safety_stock": 0, "lead_time_days": 0} for x in ("FG", "SFG", "RM")],
        "bins": [{"item_code": "SFG", "warehouse": "WH", "actual_qty": 7}, {"item_code": "RM", "warehouse": "WH", "actual_qty": 12}],
        "active_reservations": [
            {"name": "SRE-OWN-SFG", "item_code": "SFG", "warehouse": "WH", "voucher_type": "Production Plan", "voucher_no": "PP", "voucher_detail_no": "SUB", "reserved_qty": 4},
            {"name": "SRE-OTHER", "item_code": "SFG", "warehouse": "WH", "voucher_type": "Production Plan", "voucher_no": "OTHER", "voucher_detail_no": "OTHER-SUB", "reserved_qty": 3},
            {"name": "SRE-WO", "item_code": "RM", "warehouse": "WH", "voucher_type": "Work Order", "voucher_no": "WO", "voucher_detail_no": "WO-ROW", "reserved_qty": 12, "from_voucher_type": "Production Plan", "from_voucher_no": "PP"}],
        "graph": {"plan": {"name": "PP", "docstatus": 1, "status": "In Process"},
                  "demand_rows": [{"name": "ROOT", "item_code": "FG", "planned_qty": 10, "produced_qty": 0, "bom_no": "BOM-FG", "planned_start_date": "2026-11-10"}],
                  "subassemblies": [{"name": "SUB", "production_item": "SFG", "parent_item_code": "FG", "production_plan_item": "ROOT", "type_of_manufacturing": "In House", "bom_no": "BOM-SFG"}],
                  "material_plan_rows": [{"name": "MPLAN", "item_code": "RM", "sub_assembly_item_reference": "SUB", "from_bom": "BOM-SFG"}],
                  "work_orders": [{"name": "WO", "docstatus": 1, "status": "Stock Reserved", "qty": 6, "produced_qty": 0, "skip_transfer": 0,
                                   "production_plan_item": None, "production_plan_sub_assembly_item": "SUB", "planned_start_date": "2026-11-05", "planned_end_date": "2026-11-11",
                                   "required_items": [{"name": "WO-ROW", "item_code": "RM", "required_qty": 12, "transferred_qty": 0, "consumed_qty": 0, "returned_qty": 0}]}],
                  "stock_entries": [], "material_requests": [], "material_request_rows": [], "purchase_orders": [], "purchase_order_rows": []}}


class LinkedTests(unittest.TestCase):
    def test_owner_handoff_competing_reservation_and_late_wo(self):
        data = fixture()
        before = copy.deepcopy(data)
        result = reconcile(data)
        rows = {r["item"]: r for r in result["requirements"]}
        self.assertEqual(result["summary"]["remaining_qty"], "10")
        self.assertEqual(Decimal(rows["SFG"]["allocated_qty"]), 4)
        self.assertEqual(Decimal(rows["SFG"]["net_qty"]), 6)
        self.assertEqual(Decimal(rows["RM"]["gross_qty"]), 12)
        self.assertEqual(Decimal(rows["RM"]["net_qty"]), 0)
        self.assertEqual(rows["RM"]["allocations"][0]["source"], "Stock Reservation Entry:SRE-WO")
        self.assertEqual([r["action"] for r in result["recommendations"]], ["Manufacture", "Review late Work Order"])
        self.assertEqual(data, before)

    def test_completed_plan_no_new_requirements(self):
        d = fixture()
        d["graph"]["plan"]["status"] = "Completed"
        d["graph"]["demand_rows"][0]["produced_qty"] = 10
        d["graph"]["work_orders"] = [{"name": "FG-WO", "docstatus": 1, "status": "Completed", "qty": 10, "produced_qty": 10, "production_plan_item": "ROOT"}]
        result = reconcile(d)
        self.assertEqual(result["summary"]["remaining_qty"], "0")
        self.assertEqual(result["recommendations"], [])

    def test_partially_completed_finished_goods_not_counted_twice(self):
        d = fixture()
        d["graph"]["demand_rows"][0]["produced_qty"] = 4
        wo = d["graph"]["work_orders"][0]
        wo["qty"] = 2
        wo["required_items"][0]["required_qty"] = 4
        d["active_reservations"][-1]["reserved_qty"] = 4
        d["bins"][1]["actual_qty"] = 4
        d["graph"]["work_orders"].append({"name": "FG-DONE", "docstatus": 1, "status": "Completed", "qty": 4,
                                           "produced_qty": 4, "production_plan_item": "ROOT"})
        result = reconcile(d)
        self.assertEqual(Decimal(result["summary"]["remaining_qty"]), 6)
        self.assertEqual(Decimal(next(r for r in result["requirements"] if r["item"] == "SFG")["net_qty"]), 2)
        self.assertEqual(Decimal(next(r for r in result["requirements"] if r["item"] == "RM")["gross_qty"]), 4)

    def test_on_time_linked_wo_covers_subassembly_but_keeps_material_obligation(self):
        d = fixture()
        d["graph"]["work_orders"][0]["planned_end_date"] = "2026-11-09"
        result = reconcile(d)
        rows = {r["item"]: r for r in result["requirements"]}
        self.assertEqual(Decimal(rows["SFG"]["net_qty"]), 0)
        self.assertEqual(Decimal(rows["RM"]["gross_qty"]), 12)
        self.assertFalse(any(r["item"] == "SFG" for r in result["recommendations"]))

    def test_active_subassembly_wip_reduces_own_material_obligation(self):
        d = fixture()
        d["active_reservations"] = [r for r in d["active_reservations"] if r["name"] != "SRE-WO"]
        d["bins"][1]["actual_qty"] = 0
        row = d["graph"]["work_orders"][0]["required_items"][0]
        row["transferred_qty"], row["consumed_qty"] = 6, 4
        row["source_warehouse"] = "WH"
        d["graph"]["work_orders"][0]["wip_warehouse"] = "WIP"
        d["graph"]["stock_entries"] = [
            {"name": "STE-T", "work_order": "WO", "docstatus": 1, "purpose": "Material Transfer for Manufacture", "items": [{"name": "T-ROW", "item_code": "RM", "transfer_qty": 6, "s_warehouse": "WH", "t_warehouse": "WIP"}]},
            {"name": "STE-C", "work_order": "WO", "docstatus": 1, "purpose": "Material Consumption for Manufacture", "items": [{"name": "C-ROW", "item_code": "RM", "transfer_qty": 4, "s_warehouse": "WIP", "t_warehouse": None}]},
        ]
        d["graph"]["stock_ledger_entries"] = [
            {"voucher_no": "STE-T", "voucher_detail_no": "T-ROW", "item_code": "RM", "warehouse": "WH", "actual_qty": -6},
            {"voucher_no": "STE-T", "voucher_detail_no": "T-ROW", "item_code": "RM", "warehouse": "WIP", "actual_qty": 6},
            {"voucher_no": "STE-C", "voucher_detail_no": "C-ROW", "item_code": "RM", "warehouse": "WIP", "actual_qty": -4},
        ]
        result = reconcile(d)
        rm = next(r for r in result["requirements"] if r["item"] == "RM")
        self.assertEqual(Decimal(rm["gross_qty"]), 6)
        self.assertEqual(Decimal(rm["net_qty"]), 6)
        self.assertEqual(rm["execution"]["wip_or_consumed_coverage"], "6")
        ledger = d["graph"].pop("stock_ledger_entries")
        with self.assertRaisesRegex(PlanningError, "Needs Review.*missing"):
            reconcile(d)
        d["graph"]["stock_ledger_entries"] = ledger
        d["graph"]["stock_ledger_entries"][0]["actual_qty"] = -5
        with self.assertRaisesRegex(PlanningError, "Needs Review.*Ledger"):
            reconcile(d)

    def test_return_and_partial_output_remain_explicit_review_cases(self):
        d = fixture()
        d["graph"]["work_orders"][0]["required_items"][0]["returned_qty"] = 1
        with self.assertRaisesRegex(PlanningError, "reversal reconciliation"):
            reconcile(d)
        d = fixture()
        d["graph"]["work_orders"][0]["produced_qty"] = 1
        with self.assertRaisesRegex(PlanningError, "finished-goods Stock Entry"):
            reconcile(d)

    def test_inconsistent_claims_and_ambiguous_link_rejected(self):
        d = fixture()
        d["bins"][0]["actual_qty"] = 6
        with self.assertRaisesRegex(PlanningError, "exceed physical"):
            reconcile(d)
        d = fixture()
        d["graph"]["work_orders"][0]["production_plan_sub_assembly_item"] = "UNKNOWN"
        with self.assertRaisesRegex(PlanningError, "unique plan subassembly"):
            reconcile(d)
        d = fixture()
        d["active_reservations"].append(copy.deepcopy(d["active_reservations"][0]))
        with self.assertRaisesRegex(PlanningError, "Duplicate Stock Reservation"):
            reconcile(d)

    def test_work_order_owned_stock_wrong_warehouse_is_not_reused(self):
        d = fixture()
        d["graph"]["work_orders"][0]["required_items"][0]["source_warehouse"] = "OTHER-WH"
        result = reconcile(d)
        rm = next(r for r in result["requirements"] if r["item"] == "RM")
        self.assertEqual(Decimal(rm["allocated_qty"]), 0)
        self.assertEqual(Decimal(rm["net_qty"]), 12)
        self.assertTrue(any("SRE-WO" in e["reason"] for e in result["exceptions"]))

    def test_partial_purchase_receipt_owned_only_and_cancelled_supply(self):
        d = fixture()
        d["active_reservations"] = [r for r in d["active_reservations"] if r["name"] != "SRE-WO"]
        d["bins"][1]["actual_qty"] = 0
        d["graph"]["material_requests"] = [{"name": "MR", "docstatus": 1, "status": "Ordered"}]
        d["graph"]["material_request_rows"] = [{"name": "MR-ROW", "parent": "MR", "item_code": "RM", "material_request_plan_item": "MPLAN"}]
        d["graph"]["purchase_orders"] = [{"name": "PO", "docstatus": 1, "status": "To Receive"}]
        d["graph"]["purchase_order_rows"] = [{"name": "PO-ROW", "parent": "PO", "item_code": "RM", "qty": 10, "received_qty": 4, "conversion_factor": 1, "warehouse": "WH", "schedule_date": "2026-11-04", "material_request_item": "MR-ROW"}]
        rm = next(r for r in reconcile(d)["requirements"] if r["item"] == "RM")
        self.assertEqual(Decimal(rm["allocated_qty"]), 6)
        self.assertEqual(Decimal(rm["net_qty"]), 6)
        d["graph"]["purchase_orders"][0]["docstatus"] = 2
        rm = next(r for r in reconcile(d)["requirements"] if r["item"] == "RM")
        self.assertEqual(Decimal(rm["net_qty"]), 12)

    def test_late_committed_purchase_is_reviewed_not_reordered(self):
        d = fixture()
        d["active_reservations"] = [r for r in d["active_reservations"] if r["name"] != "SRE-WO"]
        d["bins"][1]["actual_qty"] = 0
        d["graph"]["material_requests"] = [{"name": "MR", "docstatus": 1, "status": "Ordered"}]
        d["graph"]["material_request_rows"] = [{"name": "MR-ROW", "parent": "MR", "item_code": "RM", "material_request_plan_item": "MPLAN"}]
        d["graph"]["purchase_orders"] = [{"name": "PO", "docstatus": 1, "status": "To Receive"}]
        d["graph"]["purchase_order_rows"] = [{"name": "PO-ROW", "parent": "PO", "item_code": "RM", "qty": 8, "received_qty": 0, "conversion_factor": 1, "warehouse": "WH", "schedule_date": "2026-11-09", "material_request_item": "MR-ROW"}]
        recs = [r for r in reconcile(d)["recommendations"] if r["item"] == "RM"]
        self.assertEqual([(r["action"], Decimal(r["qty"])) for r in recs], [("Review late Purchase Order", 8), ("Purchase", 4)])

    def test_ambiguous_direct_plan_purchase_fails_closed(self):
        d = fixture()
        d["graph"]["purchase_orders"] = [{"name": "PO", "docstatus": 1, "status": "To Receive"}]
        d["graph"]["purchase_order_rows"] = [{"name": "PO-ROW", "parent": "PO", "item_code": "RM", "qty": 4, "received_qty": 0,
                                                 "conversion_factor": 1, "warehouse": "WH", "schedule_date": "2026-11-04",
                                                 "material_request_item": None, "production_plan": "PP"}]
        with self.assertRaisesRegex(PlanningError, "no supported open Material Request lineage"):
            reconcile(d)


if __name__ == "__main__":
    unittest.main()
