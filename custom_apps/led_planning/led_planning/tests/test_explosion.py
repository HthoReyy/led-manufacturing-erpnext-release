import copy
import unittest
from decimal import Decimal

from led_planning.engine.explosion import PlanningError, run


def fixture():
    def bom(*items):
        return {"output_qty": 1, "components": [{"item": item, "stock_qty": qty} for item, qty in items]}
    fg = (("LED-MODULE-STANDARD", 1), ("DRIVER-ASSEMBLY-STANDARD", 1),
          ("RM-ALUMINUM-HOUSING", 1), ("RM-ALUMINUM-HEAT-SINK", 1),
          ("RM-POLYCARBONATE-DIFFUSER", 1), ("RM-SILICONE-WIRE", 1), ("RM-PACKAGING-CARTON", 1))
    boms = {"LED-DOWNLIGHT-9W": bom(*fg), "LED-DOWNLIGHT-12W": bom(*fg),
            "LED-INDUSTRIAL-CUSTOM": bom(("LED-MODULE-INDUSTRIAL", 1), ("DRIVER-ASSEMBLY-STANDARD", 1),
                                          ("RM-ALUMINUM-HOUSING", 1), ("RM-ALUMINUM-HEAT-SINK", 2),
                                          ("RM-POLYCARBONATE-DIFFUSER", 1), ("RM-SILICONE-WIRE", 2), ("RM-PACKAGING-CARTON", 1)),
            "LED-MODULE-STANDARD": bom(("RM-LED-PCB-ALUMINUM", 1), ("RM-LED-CHIP-3030", 6), ("RM-THERMAL-PASTE", 1)),
            "LED-MODULE-INDUSTRIAL": bom(("RM-LED-PCB-ALUMINUM", 1), ("RM-LED-CHIP-5050", 6), ("RM-THERMAL-PASTE", 1)),
            "DRIVER-ASSEMBLY-STANDARD": bom(("RM-DRIVER-PCB", 1), ("RM-DRIVER-IC-ACDC", 1), ("RM-WIRE-CONNECTOR", 2), ("RM-SILICONE-WIRE", 1))}
    for item in ("RM-ALUMINUM-HOUSING", "RM-ALUMINUM-HEAT-SINK", "RM-POLYCARBONATE-DIFFUSER", "RM-SILICONE-WIRE", "RM-PACKAGING-CARTON", "RM-LED-PCB-ALUMINUM", "RM-LED-CHIP-3030", "RM-THERMAL-PASTE", "RM-LED-CHIP-5050", "RM-DRIVER-PCB", "RM-DRIVER-IC-ACDC", "RM-WIRE-CONNECTOR"):
        boms[item] = None
    return {"boms": boms, "available_stock": {"DRIVER-ASSEMBLY-STANDARD": 6, "LED-MODULE-STANDARD": 4},
            "demands": [{"id": "9W", "item": "LED-DOWNLIGHT-9W", "qty": 10, "date": "2026-11-10", "priority": 1},
                        {"id": "12W", "item": "LED-DOWNLIGHT-12W", "qty": 5, "date": "2026-11-10", "priority": 2}]}


def total(result, item, field):
    return sum((Decimal(r[field]) for r in result["requirements"] if r["item"] == item), Decimal(0))


class ExplosionTests(unittest.TestCase):
    def test_led_shared_stock_and_raw_material(self):
        r = run(fixture())
        self.assertEqual(total(r, "DRIVER-ASSEMBLY-STANDARD", "gross_qty"), 15)
        self.assertEqual(total(r, "DRIVER-ASSEMBLY-STANDARD", "stock_allocated"), 6)
        self.assertEqual(total(r, "DRIVER-ASSEMBLY-STANDARD", "net_qty"), 9)
        self.assertEqual(total(r, "LED-MODULE-STANDARD", "net_qty"), 11)
        self.assertEqual(total(r, "RM-DRIVER-PCB", "gross_qty"), 9)
        self.assertEqual(total(r, "RM-LED-CHIP-3030", "gross_qty"), 66)

    def test_industrial_module_and_shared_driver(self):
        data = fixture()
        data["demands"].append({"id": "IND", "item": "LED-INDUSTRIAL-CUSTOM", "qty": 3, "date": "2026-11-11", "priority": 3})
        r = run(data)
        self.assertEqual(total(r, "LED-MODULE-INDUSTRIAL", "net_qty"), 3)
        self.assertEqual(total(r, "RM-LED-CHIP-5050", "gross_qty"), 18)
        self.assertEqual(total(r, "DRIVER-ASSEMBLY-STANDARD", "net_qty"), 12)

    def test_priority_and_order_independent(self):
        data = fixture()
        before = run(data)
        data["demands"].reverse()
        self.assertEqual(before, run(data))
        drivers = [r for r in before["requirements"] if r["item"] == "DRIVER-ASSEMBLY-STANDARD"]
        self.assertEqual([(r["demand_id"], Decimal(r["stock_allocated"])) for r in drivers], [("9W", 6), ("12W", 0)])

    def test_scaled_output_and_loss(self):
        data = {"demands": [{"id": "A", "item": "A", "qty": 3, "date": "2026-11-10"}],
                "available_stock": {}, "boms": {"A": {"output_qty": 2, "components": [{"item": "B", "stock_qty": 4, "loss_percent": 10}]}, "B": None}}
        self.assertEqual(total(run(data), "B", "net_qty"), Decimal("6.6"))

    def test_invalid_and_cycle_even_if_stock_covers_demand(self):
        data = fixture()
        data["boms"]["RM-DRIVER-PCB"] = {"output_qty": 1, "components": [{"item": "DRIVER-ASSEMBLY-STANDARD", "stock_qty": 1}]}
        data["available_stock"]["LED-DOWNLIGHT-9W"] = 10
        with self.assertRaisesRegex(PlanningError, "cycle"):
            run(data)
        data = fixture()
        del data["boms"]["RM-DRIVER-PCB"]
        with self.assertRaisesRegex(PlanningError, "not declared"):
            run(data)
        data = fixture()
        data["demands"][0]["qty"] = "NaN"
        with self.assertRaises(PlanningError):
            run(data)

    def test_pegging_and_input_not_mutated(self):
        data = fixture()
        original = copy.deepcopy(data)
        rows = run(data)["requirements"]
        by_id = {r["id"]: r for r in rows}
        pcb = next(r for r in rows if r["item"] == "RM-DRIVER-PCB")
        driver = by_id[pcb["parent_id"]]
        self.assertEqual(driver["item"], "DRIVER-ASSEMBLY-STANDARD")
        self.assertEqual(by_id[driver["parent_id"]]["item"], "LED-DOWNLIGHT-9W")
        self.assertEqual(data, original)


if __name__ == "__main__":
    unittest.main()
