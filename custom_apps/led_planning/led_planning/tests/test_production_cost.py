"""Hand-calculated cases of the standard cost and of the cost explanation (Feature 009)."""
from copy import deepcopy
from decimal import Decimal as D
import unittest

from led_planning.engine import cost_standard as standard
from led_planning.engine import production_cost as cost

BOTH = "Labor and Utilities"


def op(name, minutes, rate, **more):
    return {"row": name, "operation": name, "workstation": name + " Bench", "minutes": minutes, "rate": rate, "fixed": 0, "batch": 0,
            "components": [{"name": BOTH, "rate": rate}], **more}


def leaf(item, qty, rate, uom="Nos"):
    return {"item": item, "item_name": item.title(), "qty": qty, "uom": uom, "rate": rate, "price": None, "child": None}


def bom(item, quantity, lines, operations, **more):
    return {"bom": "BOM-" + item, "item": item, "item_name": item, "uom": "Nos", "quantity": quantity, "modified": "2026-12-01", "loss_pct": 0,
            "price_rule": "Price List", "price_list": "Standard Buying", "unsupported": [], "lines": lines, "operations": operations, **more}


# MODULE: 1 pcb x 18000 + 6 chips x 2400 = 32400; 0.45 min at 48000/h = 360. Total 32760.
MODULE = bom("MODULE", 1, [leaf("PCB", 1, 18000), leaf("CHIP", 6, 2400)], [op("Mount", "0.45", 48000)])
# LAMP: module 32760 + housing 42000 + chip 2400 = 77160; 0.5 min at 60000/h = 500. Total 77660.
LAMP = bom("LAMP", 1, [{**leaf("MODULE", 1, 32760), "child": MODULE}, leaf("HOUSING", 1, 42000), leaf("CHIP", 1, 2400)], [op("Assemble", "0.5", 60000)])


class StandardTests(unittest.TestCase):
    def test_multi_level_bom_has_one_total_in_both_shapes(self):
        found = standard.build(LAMP, 100)
        self.assertEqual(found["total"], D(77660))
        one = sum(r["amount"] for r in found["direct"]) + sum(o["amount"] for o in found["operations"] if o["own"])
        every = sum(r["amount"] for r in found["exploded"]) + sum(o["amount"] for o in found["operations"])
        self.assertEqual((one, every), (D(77660), D(77660)))
        self.assertEqual({r["item"]: r["qty"] for r in found["exploded"]}, {"PCB": 1, "CHIP": 7, "HOUSING": 1})
        self.assertEqual({r["item"]: r["qty"] for r in found["direct"]}, {"MODULE": 1, "HOUSING": 1, "CHIP": 1})
        self.assertEqual((found["composition"]["material"], found["composition"]["combined"]), (D(76800), D(860)))

    def test_bom_quantity_uom_and_normal_loss(self):
        # 10 units from 5 kg at 1000 (already in stock units) with 20% loss: 8 good units, so 0.625 kg each.
        tree = bom("GLUE", 10, [leaf("RESIN", 5, 1000, "Kg")], [op("Mix", 16, 30000)], loss_pct=20)
        found = standard.build(tree, 80)
        self.assertEqual((found["direct"][0]["qty"], found["direct"][0]["uom"], found["direct"][0]["amount"]), (D("0.625"), "Kg", D(625)))
        self.assertEqual((found["operations"][0]["minutes"], found["operations"][0]["amount"]), (2, 1000))

    def test_lot_size_spreads_a_fixed_time_and_a_batch_shares_one_run(self):
        tree = bom("X", 1, [leaf("R", 1, 10)], [op("Setup", 30, 60000, fixed=1), op("Oven", 60, 60000, batch=20)])
        small, large = standard.build(tree, 10), standard.build(tree, 100)
        self.assertEqual([o["minutes"] for o in small["operations"]], [3, 3])
        self.assertEqual([o["minutes"] for o in large["operations"]], [D("0.3"), 3])

    def test_rounding_of_a_third_stays_below_a_cent(self):
        found = standard.build(bom("X", 3, [leaf("R", 1, 100)], []), 1)
        self.assertEqual(found["direct"][0]["qty"], D("0.333333333"))
        self.assertAlmostEqual(found["total"] * 3, D(100), places=6)

    def test_the_rate_is_divided_only_by_a_complete_sourced_rule(self):
        plain = standard.build(LAMP, 1)
        split = {BOTH: {"labour": 60, "machine": 25, "overhead": 15}}
        found = standard.build(LAMP, 1, split, "Assumption", "Illustration")
        self.assertEqual(found["total"], plain["total"])
        self.assertEqual([found["composition"][k] for k in ("combined", "labour", "machine", "overhead")], [0, 516, 215, 129])
        for rule, source, note in (({"labour": 60, "machine": 25}, "Assumption", "x"), (split[BOTH], None, "x"), (split[BOTH], "Document", "")):
            with self.assertRaises(standard.Unsupported):
                standard.build(LAMP, 1, {BOTH: rule}, source, note)

    def test_overhead_stays_outside_the_total(self):
        rule = {"basis": "Per operation hour", "rate": 12000, "source": "Assumption", "note": "Illustration"}
        found = standard.build(LAMP, 1, overhead=rule)
        self.assertEqual((found["total"], found["overhead"]["amount"]), (D(77660), D(100)))  # 0.5 min of the last level only
        for broken in ({**rule, "rate": 0}, {**rule, "note": ""}, {**rule, "basis": "Sales"}):
            with self.assertRaises(standard.Unsupported):
                standard.build(LAMP, 1, overhead=broken)

    def test_unsupported_bom_and_stale_prices_are_told(self):
        with self.assertRaisesRegex(standard.Unsupported, "by-products"):
            standard.build({**LAMP, "unsupported": ["it has by-products."]}, 1)
        tree = deepcopy(LAMP)
        tree["lines"][0]["rate"] = 30000
        tree["lines"][1]["price"] = {"rate": 43000}
        found = standard.build(tree, 1)
        self.assertEqual({w["code"] for w in found["warnings"]}, {"old_sub_rate", "price_changed"})
        self.assertEqual(found["total"], D(77660))
        with self.assertRaises(standard.Unsupported):
            standard.build(LAMP, 0)


class Order:
    """Builds the native facts of one order, as the reader returns them."""

    def __init__(self, qty, status="In Process", **more):
        self.order = {"name": "WO", "qty": qty, "status": status, "produced": 0, "process_loss": 0, "disassembled": 0, "multi_level": 0, **more}
        self.entries, self.ledger, self.cards = [], [], []
        self.operations = [{"name": "o1", "item": "LAMP", "operation": "Assemble", "workstation": "Assemble Bench", "output": 0}]

    def entry(self, purpose, rows, additional=(), **more):
        name = f"SE-{len(self.entries) + 1}"
        made = []
        for place, (item, qty, value, finished, secondary) in enumerate(rows):
            detail = f"{name}-{place}"
            made.append({"detail": detail, "item": item, "item_name": item, "uom": "Nos", "is_finished": finished, "secondary": secondary, "landed": 0})
            self.ledger.append({"voucher": name, "detail": detail, "item": item, "qty": qty, "value": value})
            if purpose == cost.TRANSFER:
                self.ledger.append({"voucher": name, "detail": detail, "item": item, "qty": -qty, "value": -value})
        self.entries.append({"name": name, "purpose": purpose, "is_return": 0, "rows": made, "additional": [
            {"amount": a, "operation": o, "operating": 1, "corrective": 0} for a, o in additional], **more})
        return self

    def move(self, **items):
        return self.entry(cost.TRANSFER, [(i, q, v, 0, None) for i, (q, v) in items.items()])

    def make(self, good, value, work, **used):
        self.order["produced"] += good
        return self.entry(cost.MAKE, [*((i, -q, -v, 0, None) for i, (q, v) in used.items()), ("LAMP", good, value, 1, None)], work)

    def card(self, minutes, completed, rate=60000, docstatus=1, operation="o1", corrective=0):
        self.cards.append({"name": f"JC-{len(self.cards) + 1}", "operation_id": operation, "docstatus": docstatus, "minutes": minutes, "rate": rate,
                           "completed": completed, "corrective": corrective})
        return self

    def facts(self, **more):
        return {"order": self.order, "entries": self.entries, "ledger": self.ledger, "cards": self.cards, "operations": self.operations, "cancelled": 0, "repost": 0, **more}


STANDARD = standard.build(LAMP, 10)


def codes(result):
    return {i["code"] for i in result["issues"]}


class BatchTests(unittest.TestCase):
    def balanced(self, result):
        c = result["comparison"]
        self.assertEqual(c["standard"] + sum(c["variances"].values()) + c["unexplained"], result["recorded"]["value"])
        return c

    def complete(self):
        # 10 lamps. Module at 33000, 11 housings at 43000, 10 chips at 2400. 8 min at 60000/h = 8000.
        used = {"MODULE": (10, 330000), "HOUSING": (11, 473000), "CHIP": (10, 24000)}
        return Order(10, "Completed").move(**used).card(8, 10).make(10, 835000, [(8000, "o1")], **used)

    def test_finished_batch_is_explained_to_the_last_unit(self):
        result = cost.evaluate(self.complete().facts(), STANDARD)
        c = self.balanced(result)
        v = c["variances"]
        self.assertEqual(c["standard"], D(776600))
        self.assertEqual(v["price"], 10 * 240 + 11 * 1000)
        self.assertEqual(v["usage"], 42000)                  # one housing more, at the standard price
        self.assertEqual(v["time"], 3000)                    # 8 min instead of 5, at 60000/h
        self.assertEqual((v["rate"], v["timing"], v["not_timed"], c["unexplained"]), (0, 0, 0, 0))
        self.assertEqual((result["recorded"]["unit"], c["difference"]), (D(83500), D(58400)))
        self.assertEqual((result["process"]["value"], result["state"]), (0, cost.GAPS))

    def test_a_sub_assembly_is_one_line_and_its_material_is_not_added_again(self):
        c = cost.evaluate(self.complete().facts(), STANDARD)["comparison"]
        self.assertEqual([m["item"] for m in c["materials"]], ["MODULE", "HOUSING", "CHIP"])
        self.assertEqual([o["operation"] for o in c["operations"]], ["Assemble"])
        self.assertEqual(sum(m["used_value"] for m in c["materials"]), 827000)

    def test_an_order_with_all_levels_is_compared_with_all_levels(self):
        used = {"PCB": (10, 180000), "CHIP": (70, 168000), "HOUSING": (10, 420000)}
        order = Order(10, "Completed", multi_level=1).move(**used).card(5, 10).card("4.5", 10, 48000, operation="o2")
        order.operations.append({"name": "o2", "item": "MODULE", "operation": "Mount", "workstation": "Mount Bench", "output": 0})
        order.make(10, 776600, [(5000, "o1"), (3600, "o2")], **used)
        c = self.balanced(cost.evaluate(order.facts(), STANDARD))
        self.assertEqual((c["standard"], c["difference"], set(c["variances"].values())), (D(776600), 0, {D(0)}))

    def test_partial_receipt_does_not_carry_the_cost_of_units_in_production(self):
        # 320 planned, 100 in stock. Time was recorded for all 320. ERPNext added 100/320 of it.
        out = {"MODULE": (320, 320 * 32760), "HOUSING": (320, 320 * 42000), "CHIP": (320, 320 * 2400)}
        used = {k: (100, v / 320 * 100) for k, (_, v) in out.items()}
        order = Order(320).move(**out).card(160, 320).make(100, 7716000 + 50000, [(50000, "o1")], **used)
        result = cost.evaluate(order.facts(), STANDARD)
        c = self.balanced(result)
        self.assertEqual((result["state"], result["recorded"]["unit"], c["difference"]), (cost.INTERIM, D(77660), 0))
        self.assertEqual((result["process"]["units"], result["process"]["material_value"], result["process"]["work_value"]), (220, 220 * 77160, 110000))
        self.assertIn("open_order", codes(result))

    def test_time_that_erpnext_added_too_early_is_shown_apart(self):
        # The same 320-unit time, but the entry carries all of it.
        order = Order(320).card(160, 320).make(100, 7716000 + 160000, [(160000, "o1")], MODULE=(100, 3276000), HOUSING=(100, 4200000), CHIP=(100, 240000))
        c = self.balanced(cost.evaluate(order.facts(), STANDARD))
        self.assertEqual((c["variances"]["timing"], c["variances"]["time"], c["unexplained"]), (110000, 0, 0))

    def test_several_receipts_add_up(self):
        def part(order, good, minutes):
            used = {"MODULE": (good, good * 32760), "HOUSING": (good, good * 42000), "CHIP": (good, good * 2400)}
            return order.card(minutes, good).make(good, good * 77160 + minutes * 1000, [(minutes * 1000, "o1")], **used)
        result = cost.evaluate(part(part(Order(10, "Completed"), 6, 3), 4, 4).facts(), STANDARD)
        c = self.balanced(result)
        self.assertEqual((result["recorded"]["good"], c["variances"]["time"], c["difference"]), (10, 2000, 2000))

    def test_shared_store_value_is_not_a_price_difference(self):
        # Issued at the standard 42000, consumed at 1000 because another order's old stock was first.
        order = Order(10, "Completed").move(MODULE=(10, 327600), HOUSING=(10, 420000), CHIP=(10, 24000)).card(5, 10)
        order.make(10, 327600 + 10000 + 24000 + 5000, [(5000, "o1")], MODULE=(10, 327600), HOUSING=(10, 10000), CHIP=(10, 24000))
        result = cost.evaluate(order.facts(), STANDARD)
        v = self.balanced(result)["variances"]
        self.assertEqual((v["price"], v["shared_store"]), (0, -410000))
        self.assertIn("shared_store", codes(result))

    def test_hour_rate_change_and_unrecorded_time(self):
        used = {"MODULE": (10, 327600), "HOUSING": (10, 420000), "CHIP": (10, 24000)}
        v = self.balanced(cost.evaluate(Order(10, "Completed").card(5, 10, 72000).make(10, 777600, [(6000, "o1")], **used).facts(), STANDARD))["variances"]
        self.assertEqual((v["rate"], v["time"]), (1000, 0))
        result = cost.evaluate(Order(10, "Completed").make(10, 776600, [(5000, "o1")], **used).facts(), STANDARD)
        row = self.balanced(result)["operations"][0]
        self.assertEqual((row["timed"], row["minutes"], row["value"]), (False, None, None))  # never zero
        self.assertIn("time_missing", codes(result))

    def test_missing_data_is_never_zero(self):
        result = cost.evaluate(self.complete().facts(), None)
        self.assertIsNone(result["comparison"])
        self.assertIn("no_baseline", codes(result))
        found = cost.evaluate(self.complete().facts(), STANDARD)
        self.assertIsNone(found["comparison"]["allocation"])
        self.assertTrue({"combined_rate", "overhead_missing"} <= codes(found))
        empty = cost.evaluate(Order(10).facts(), STANDARD)
        self.assertEqual((empty["state"], empty["recorded"]["unit"], empty["comparison"]), (cost.NO_OUTPUT, None, None))

    def test_full_sources_never_claim_an_actual_cost(self):
        rule = {"basis": "Per operation hour", "rate": 12000, "source": "Document", "note": "Budget 2026"}
        std = standard.build(LAMP, 10, {BOTH: {"labour": 60, "machine": 25, "overhead": 15}}, "Document", "Payroll study", rule)
        result = cost.evaluate(self.complete().facts(), std)
        c = self.balanced(result)
        self.assertEqual(result["state"], "Recorded plus estimates")
        self.assertEqual((c["allocation"]["standard"], c["allocation"]["applied"], c["allocation"]["difference"]), (1000, 1600, 600))
        self.assertEqual([c["kinds"][k]["time"] for k in ("labour", "machine", "overhead")], [1800, 750, 450])
        self.assertEqual(c["standard"], D(776600))  # the extra overhead is not inside

    def test_an_assumption_never_makes_a_batch_look_complete(self):
        rule = {"basis": "Per good unit", "rate": 100, "source": "Assumption", "note": "Illustration"}
        for source, extra in (("Assumption", {**rule, "source": "Document"}), ("Document", rule)):
            std = standard.build(LAMP, 10, {BOTH: {"labour": 60, "machine": 25, "overhead": 15}}, source, "Note", extra)
            self.assertEqual(cost.evaluate(self.complete().facts(), std)["state"], cost.ASSUMED)

    def test_abnormal_loss_is_taken_out_of_usage(self):
        # 10 started, 1 lost, 9 good. No normal loss in the BOM.
        used = {"MODULE": (10, 327600), "HOUSING": (10, 420000), "CHIP": (10, 24000)}
        order = Order(10, "Completed", process_loss=1).card(5, 9).make(9, 776600, [(5000, "o1")], **used)
        c = self.balanced(cost.evaluate(order.facts(), STANDARD))
        self.assertEqual((c["abnormal_units"], c["variances"]["abnormal_loss"], c["variances"]["usage"]), (1, 77160, 0))

    def test_substitute_by_product_return_and_leftover(self):
        used = {"MODULE": (10, 327600), "HOUSING": (9, 378000), "CASE": (1, 50000), "CHIP": (10, 24000)}
        order = Order(10, "Completed").move(MODULE=(12, 393120), HOUSING=(9, 378000), CASE=(1, 50000), CHIP=(10, 24000)).card(5, 10)
        order.entry(cost.TRANSFER, [("MODULE", 1, 32760, 0, None)], is_return=1)
        order.make(10, 784600 - 2000, [(5000, "o1")], **used)
        order.entries[-1]["rows"].append({"detail": "scrap", "item": "SCRAP", "item_name": "SCRAP", "uom": "Kg", "is_finished": 0, "secondary": "Scrap", "landed": 0})
        order.ledger.append({"voucher": "SE-3", "detail": "scrap", "item": "SCRAP", "qty": 2, "value": 2000})
        result = cost.evaluate(order.facts(), STANDARD)
        v = self.balanced(result)["variances"]
        self.assertEqual((v["outside"], v["usage"], v["other"]), (50000, -42000, -2000))
        self.assertEqual([(m["item"], m["qty"]) for m in result["process"]["materials"]], [("MODULE", 1)])
        self.assertTrue({"outside_material", "material_left"} <= codes(result))

    def test_material_consumed_by_a_separate_entry(self):
        order = Order(10, "Completed").card(5, 10).entry(cost.USE, [("HOUSING", -10, -420000, 0, None)])
        order.make(10, 356600, [(5000, "o1")], MODULE=(10, 327600), CHIP=(10, 24000))
        result = cost.evaluate(order.facts(), STANDARD)
        c = self.balanced(result)
        self.assertEqual((c["variances"]["usage"], c["variances"]["other"], c["unexplained"]), (0, -420000, 0))
        self.assertIn("separate_use", codes(result))
        # The setting that moves this value into the finished goods: nothing is counted twice.
        carried = Order(10, "Completed").card(5, 10).entry(cost.USE, [("HOUSING", -10, -420000, 0, None)])
        carried.make(10, 776600, [(5000, "o1")], MODULE=(10, 327600), CHIP=(10, 24000))
        c = self.balanced(cost.evaluate(carried.facts(), STANDARD))
        self.assertEqual((c["difference"], c["unexplained"], c["variances"]["other"]), (0, 0, 0))

    def test_an_unexplained_amount_stays_visible(self):
        order = self.complete()
        order.ledger[-1]["value"] += 777
        result = cost.evaluate(order.facts(), STANDARD)
        self.assertEqual(self.balanced(result)["unexplained"], 777)
        self.assertEqual(result["state"], cost.GAPS)
        self.assertIn("unexplained", codes(result))

    def test_warnings_of_the_documents(self):
        order = self.complete().card(9, 0, docstatus=0).card(6, 1, corrective=1)
        self.assertTrue({"draft_time", "corrective_work", "cancelled", "repost"} <= codes(cost.evaluate(order.facts(cancelled=1, repost=2), STANDARD)))
        order.order["produced"] = 9
        self.assertIn("quantity_differs", codes(cost.evaluate(order.facts(), STANDARD)))
        order.entry(cost.UNDO, [("LAMP", -2, -167000, 1, None)])
        result = cost.evaluate(order.facts(), STANDARD)
        self.assertIsNone(result["comparison"])
        self.assertIn("disassembled", codes(result))

    def test_the_summary_and_the_reasons_use_one_basis(self):
        """Regression: a standard of all levels was read next to a recorded value of one level (36,000 in batch D)."""
        c = self.balanced(cost.evaluate(self.complete().facts(), STANDARD))
        g, v = c["groups"], c["variances"]
        self.assertEqual((g["material"]["standard"], g["material"]["recorded"]), (771600, 827000))
        self.assertEqual((g["work"]["standard"], g["work"]["recorded"]), (5000, 8000))
        self.assertEqual(g["material"]["difference"], v["price"] + v["shared_store"] + v["usage"] + v["abnormal_loss"])
        self.assertEqual(g["work"]["difference"], v["time"] + v["rate"] + v["timing"] + v["not_timed"])
        self.assertEqual(sum(x["difference"] for x in g.values()) + c["unexplained"], c["difference"])

    def test_work_inside_a_sub_assembly_is_moved_and_not_added(self):
        # The module holds 360 of work by the standard. The Work Orders that made these ten put 400 into each.
        c = cost.evaluate(self.complete().facts(inside={"MODULE": {"unit": D(400), "orders": ["WO-M"]}}), STANDARD)["comparison"]
        levels = c["levels"]
        self.assertEqual({k: (x["standard"], x["recorded"]) for k, x in levels.items()},
                         {"material": (768000, 823000), "inside": (3600, 4000), "work": (5000, 8000)})
        for side, total in (("standard", c["standard"]), ("recorded", D(835000))):
            self.assertEqual(sum(x[side] for x in levels.values()), total)
        self.assertEqual(sum(x["difference"] for x in levels.values()), c["difference"])

    def test_untraced_work_inside_a_sub_assembly_is_missing_not_zero(self):
        for inside in ({}, {"MODULE": None}):
            result = cost.evaluate(self.complete().facts(inside=inside), STANDARD)
            levels = result["comparison"]["levels"]
            self.assertEqual((levels["inside"]["standard"], levels["inside"]["recorded"], levels["material"]["recorded"]), (3600, None, None))
            self.assertIn("inside_unknown", codes(result))

    def test_an_order_without_sub_assemblies_has_no_second_view(self):
        used = {"PCB": (10, 180000), "CHIP": (70, 168000), "HOUSING": (10, 420000)}
        order = Order(10, "Completed", multi_level=1).move(**used).make(10, 768000, [], **used)
        self.assertIsNone(cost.evaluate(order.facts(), STANDARD)["comparison"]["levels"])

    def test_only_a_finished_batch_with_sound_values_is_conclusive(self):
        self.assertTrue(cost.evaluate(self.complete().facts(), STANDARD)["conclusive"])
        self.assertFalse(cost.evaluate(self.complete().facts(repost=1), STANDARD)["conclusive"])
        self.assertFalse(cost.evaluate(self.complete().facts(), None)["conclusive"])
        nominal = {"MODULE": (10, 10000), "HOUSING": (10, 10000), "CHIP": (10, 10000)}
        for status in ("In Process", "Completed"):  # nominal opening stock stays a wrong basis after the order is finished
            order = Order(20 if status == "In Process" else 10, status).move(**nominal).card(5, 10).make(10, 35000, [(5000, "o1")], **nominal)
            self.assertFalse(cost.evaluate(order.facts(), STANDARD)["conclusive"])

    def test_stock_in_a_shared_store_is_an_estimate_with_both_figures(self):
        # 320 issued at 38, 100 used at 1 because another order's stock went first.
        order = Order(320).move(HOUSING=(320, 12160)).card(160, 320).make(100, 50100, [(50000, "o1")], HOUSING=(100, 100))
        result = cost.evaluate(order.facts(others=1), STANDARD)
        self.assertEqual((result["process"]["material_value"], result["process"]["ledger_value"]), (220 * 38, 12060))
        self.assertIn("shared_process", codes(result))
        self.assertNotIn("shared_process", codes(cost.evaluate(self.complete().facts(others=1), STANDARD)))  # nothing is left
        self.assertNotIn("shared_process", codes(cost.evaluate(order.facts(others=0), STANDARD)))

    def test_products_differ_only_when_their_bom_differs(self):
        same, more = deepcopy(LAMP), deepcopy(LAMP)
        same.update(item="LAMP-12W", bom="BOM-LAMP-12W")
        more["lines"][0]["child"]["lines"][1]["qty"] = 8
        self.assertEqual(standard.build(same, 320)["total"], standard.build(LAMP, 50)["total"])
        self.assertEqual(standard.build(more, 50)["total"] - standard.build(LAMP, 50)["total"], 2 * 2400)


if __name__ == "__main__":
    unittest.main()
