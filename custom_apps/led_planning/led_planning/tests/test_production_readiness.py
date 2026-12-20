"""Feature 006 acceptance cases that need no site."""
import copy
import unittest
from datetime import date

from led_planning.engine import production_readiness as engine

T = "2026-12-21"


def plus(days):
    return str(date.fromordinal(date.fromisoformat(T).toordinal() + days))


def material(item="SINK", required=10, transferred=0, consumed=0, warehouse="Stores", **extra):
    return {"row": f"r-{item}", "item": item, "warehouse": warehouse, "required": required, "transferred": transferred,
            "consumed": consumed, "returned": 0, "uom": "Nos", **extra}


def order(name, qty=10, end=5, *, start=None, materials=None, status="Not Started", produced=0, due=None, **extra):
    return {"name": name, "docstatus": 1, "status": status, "item": "FG", "qty": qty, "produced": produced,
            "planned_start": plus(end if start is None else start) if end is not None else None,
            "planned_end": plus(end) if end is not None else None, "customer_date": plus(due) if due is not None else None,
            "materials": materials or [material(required=qty)], "operations": [], "entries": [], "ledger": [],
            "finished_warehouse": "FG Store", **extra}


def snapshot(*orders, stock=10, receipts=(), **extra):
    stock = stock if isinstance(stock, dict) else {"SINK": stock}
    return {"as_of": T, "orders": list(orders), "receipts": list(receipts),
            "stock": {(item, "Stores"): {"actual": qty} if not isinstance(qty, dict) else qty for item, qty in stock.items()}, **extra}


def receipt(qty, days, item="SINK", **extra):
    return {"name": extra.pop("name", "PO-1"), "row": "p1", "item": item, "warehouse": "Stores", "qty": qty, "date": plus(days), **extra}


def move(target, name, purpose, rows):
    """A submitted Stock Entry with its matching ledger rows."""
    entry = {"name": name, "purpose": purpose, "is_return": 0, "rows": []}
    for index, (item, qty, source, to) in enumerate(rows):
        row = {"name": f"{name}-{index}", "item": item, "qty": qty, "source": source, "target": to, "is_finished_item": item == "FG"}
        entry["rows"].append(row)
        target["ledger"] += [{"voucher_no": name, "voucher_detail_no": row["name"], "warehouse": w, "actual_qty": q}
                             for w, q in ((source, -qty), (to, qty)) if w]
    target["entries"].append(entry)


def partly_made():
    """200 ordered, all material in WIP, 80 received through a native Manufacture entry."""
    running = order("C", 200, 1, status="In Process", produced=80, materials=[material(required=200, transferred=200, consumed=80)])
    move(running, "STE-1", engine.TRANSFER, [("SINK", 200, "Stores", "WIP")])
    move(running, "STE-2", engine.MAKE, [("SINK", 80, "WIP", None), ("FG", 80, None, "FG Store")])
    return running


def by_name(result):
    return {row["name"]: row for row in result}


class AllocationTests(unittest.TestCase):
    def test_ac01_one_stock_makes_one_order_ready(self):
        rows = by_name(engine.evaluate(snapshot(order("A", end=3), order("B", end=5))))
        self.assertEqual([rows["A"]["material_state"], rows["B"]["material_state"]], ["Ready", "Shortage"])
        self.assertEqual(rows["B"]["missing"], [{"item": "SINK", "qty": 10, "uom": "Nos", "uncovered": 10}])

    def test_total_taken_never_exceeds_the_stock(self):
        for stock in (0, 1, 9, 10, 15, 20, 29, 30, 31):
            orders = [order(n, end=e) for n, e in (("A", 3), ("B", 3), ("C", None))]
            rows = engine.evaluate(snapshot(*orders, stock=stock))
            taken = sum(m["from_stock"] for r in rows for m in r["materials"])
            self.assertEqual(taken, min(stock, 30))
            self.assertLessEqual(sum(r["material_state"] == "Ready" for r in rows) * 10, stock)

    def test_order_is_planned_end_then_name_and_undated_last(self):
        rows = engine.evaluate(snapshot(order("Z", end=2), order("B", end=4), order("A", end=4), order("N", end=None)))
        self.assertEqual([r["name"] for r in rows], ["Z", "A", "B", "N"])

    def test_ac06_dated_purchase_order(self):
        row = engine.evaluate(snapshot(order("A", 320, 5), stock=100, receipts=[receipt(220, 3)]))[0]
        self.assertEqual((row["material_state"], str(row["ready_date"]), row["can_make_now"]), ("Awaiting Receipt", plus(3), 100))
        self.assertFalse(row["can_start_now"])

    def test_ac07_overdue_purchase_order_is_not_supply(self):
        row = engine.evaluate(snapshot(order("A", 320, 5), stock=100, receipts=[receipt(220, -1)]))[0]
        self.assertEqual((row["material_state"], row["ready_date"]), ("Shortage", None))
        self.assertEqual(row["materials"][0]["overdue"][0]["name"], "PO-1")
        today = engine.evaluate(snapshot(order("A", 320, 5), stock=100, receipts=[receipt(220, 0)]))[0]
        self.assertEqual(today["material_state"], "Awaiting Receipt")

    def test_a_receipt_is_used_once_and_respects_its_plan(self):
        rows = by_name(engine.evaluate(snapshot(order("A", end=3), order("B", end=5), stock=0, receipts=[receipt(10, 1)])))
        self.assertEqual([rows[n]["material_state"] for n in "AB"], ["Awaiting Receipt", "Shortage"])
        rows = by_name(engine.evaluate(snapshot(order("A", end=3), order("B", end=5, plan="P2"), stock=0,
                                                receipts=[receipt(10, 1, plan="P2")])))
        self.assertEqual([rows[n]["material_state"] for n in "AB"], ["Shortage", "Awaiting Receipt"])

    def test_ac08_approved_priority_goes_first_but_after_running_orders(self):
        rows = engine.evaluate(snapshot(order("A", end=3), order("B", end=5), priority=["B", "A"]))
        self.assertEqual([(r["name"], r["material_state"]) for r in rows], [("B", "Ready"), ("A", "Shortage")])
        running = order("R", 10, 9, status="In Process")
        rows = engine.evaluate(snapshot(order("B", end=5), running, priority=["B"]))
        self.assertEqual([(r["name"], r["material_state"]) for r in rows], [("R", "Ready"), ("B", "Shortage")])

    def test_ac09_native_reservation_belongs_to_its_order(self):
        held = {"item": "SINK", "warehouse": "Stores", "voucher_type": "Work Order", "voucher_no": "B", "voucher_row": "r-SINK", "qty": 10}
        rows = by_name(engine.evaluate(snapshot(order("A", end=3), order("B", end=5), reservations=[held])))
        self.assertEqual([rows[n]["material_state"] for n in "AB"], ["Shortage", "Ready"])
        self.assertEqual(rows["B"]["materials"][0]["reserved"], 10)

    def test_ac16_reservation_stays_ahead_of_a_running_order(self):
        held = {"item": "SINK", "warehouse": "Stores", "voucher_type": "Work Order", "voucher_no": "B", "voucher_row": "r-SINK", "qty": 10}
        running = order("R", 10, 1, status="In Process")
        rows = by_name(engine.evaluate(snapshot(running, order("B", end=5), order("A", end=2), stock=18, reservations=[held])))
        self.assertEqual((rows["B"]["material_state"], rows["R"]["can_make_now"], rows["A"]["can_make_now"]), ("Ready", 8, 0))

    def test_ac17_the_earlier_order_keeps_its_share_and_names_what_is_missing(self):
        both = lambda: [material("SINK"), material("LENS")]
        rows = by_name(engine.evaluate(snapshot(order("A", end=3, materials=both()),
            order("B", end=5, materials=[material("SINK")]), stock={"SINK": 10, "LENS": 0})))
        self.assertEqual([m["item"] for m in rows["A"]["missing"]], ["LENS"])
        self.assertFalse(rows["A"]["can_start_now"])
        self.assertEqual(rows["A"]["can_make_now"], 0)
        self.assertEqual(rows["B"]["material_state"], "Shortage")
        self.assertEqual(rows["B"]["materials"][0]["held_earlier"], {"A": 10})

    def test_sales_demand_and_its_reservation_count_once(self):
        stock = {"SINK": {"actual": 20, "sales": 10, "subcontract": 0}}
        sale = {"item": "SINK", "warehouse": "Stores", "voucher_type": "Sales Order", "voucher_no": "SO", "voucher_row": "x", "qty": 10}
        for reservations in ([], [sale]):
            self.assertEqual(engine.evaluate(snapshot(order("A"), stock=stock, reservations=reservations))[0]["material_state"], "Ready")
        stock["SINK"]["subcontract"] = 1
        self.assertEqual(engine.evaluate(snapshot(order("A"), stock=stock))[0]["missing"][0]["qty"], 1)

    def test_semi_finished_order_supplies_its_parent(self):
        parent = order("P", 10, 6, materials=[material("SFG", 10)])
        child = order("S", 10, 3, materials=[material("SINK")], item="SFG", finished_warehouse="Stores")
        rows = by_name(engine.evaluate(snapshot(parent, child)))
        self.assertEqual((rows["P"]["material_state"], str(rows["P"]["ready_date"])), ("Awaiting Receipt", plus(3)))
        rows = by_name(engine.evaluate(snapshot(parent, child, stock=0, receipts=[receipt(10, 5)])))
        self.assertEqual(str(rows["P"]["ready_date"]), plus(5))
        rows = by_name(engine.evaluate(snapshot(parent, child, stock=0)))
        self.assertEqual(rows["P"]["material_state"], "Shortage")
        child["docstatus"] = 0
        self.assertEqual(by_name(engine.evaluate(snapshot(parent, child)))["P"]["material_state"], "Shortage")

    def test_fractions_and_whole_units(self):
        row = engine.evaluate(snapshot(order("A", 3, materials=[material(required="0.3")]), stock="0.25"))[0]
        self.assertEqual((row["can_make_now"], str(row["missing"][0]["qty"])), (2, "0.05"))

    def test_input_is_not_changed(self):
        data = snapshot(partly_made(), order("A"), receipts=[receipt(5, 1)])
        before = copy.deepcopy(data)
        engine.evaluate(data)
        self.assertEqual(data, before)


class ProgressTests(unittest.TestCase):
    def test_ac02_partial_native_output(self):
        row = engine.evaluate(snapshot(partly_made(), stock=0))[0]
        self.assertEqual((row["material_state"], row["remaining"], row["can_make_now"], row["reason"]), ("Ready", 120, 120, None))
        self.assertTrue(row["started"])

    def test_material_in_wip_belongs_to_its_order(self):
        target = order("A", 10, 5, status="In Process", materials=[material(required=10, transferred=6, consumed=0)])
        move(target, "STE-1", engine.TRANSFER, [("SINK", 6, "Stores", "WIP")])
        row = engine.evaluate(snapshot(target, stock=2))[0]
        line = row["materials"][0]
        self.assertEqual((line["in_wip"], line["needed"], line["short_now"], row["can_make_now"]), (6, 4, 2, 8))

    def test_ac10_unproven_movements_need_review_and_take_nothing(self):
        def broken(change):
            target = partly_made()
            change(target)
            rows = by_name(engine.evaluate(snapshot(target, order("A", end=9))))
            self.assertEqual((rows["C"]["material_state"], rows["A"]["material_state"]), ("Needs Review", "Ready"))
            self.assertTrue(rows["C"]["reason"])
            self.assertEqual(rows["C"]["can_make_now"], 0)
        broken(lambda o: o["materials"][0].update(consumed=79))
        broken(lambda o: o["ledger"][0].update(actual_qty=-199))
        broken(lambda o: o["ledger"].pop())
        broken(lambda o: o.update(produced=81))
        broken(lambda o: o.update(process_loss=1))
        broken(lambda o: o["materials"][0].update(returned=1))
        broken(lambda o: o["entries"][0].update(is_return=1))
        broken(lambda o: o["entries"][0].update(purpose="Disassemble"))
        broken(lambda o: o["entries"][0]["rows"][0].update(item="OTHER"))
        broken(lambda o: o["materials"].append(material()))
        broken(lambda o: o.update(status="Stopped"))

    def test_missing_warehouse_or_materials_need_review(self):
        for materials in ([material(warehouse=None)], []):
            target = order("A")
            target["materials"] = materials
            self.assertEqual(engine.evaluate(snapshot(target))[0]["material_state"], "Needs Review")


class ScheduleTests(unittest.TestCase):
    def state(self, target, **extra):
        row = engine.evaluate(snapshot(target, **extra))[0]
        return row["material_state"], row["schedule_state"]

    def test_ac03_short_and_late_show_together(self):
        self.assertEqual(self.state(order("A", end=-1), stock=0), ("Shortage", "Late"))

    def test_ac04_ready_and_late(self):
        self.assertEqual(self.state(order("A", end=-1)), ("Ready", "Late"))

    def test_states_against_plan_and_customer_date(self):
        self.assertEqual(self.state(order("A", end=0)), ("Ready", "On Time"))
        self.assertEqual(self.state(order("A", end=5, due=5)), ("Ready", "On Time"))
        self.assertEqual(self.state(order("A", end=5, due=4)), ("Ready", "At Risk"))
        self.assertEqual(self.state(order("A", end=5), stock=0, receipts=[receipt(10, 5)]), ("Awaiting Receipt", "On Time"))
        self.assertEqual(self.state(order("A", end=5, start=3), stock=0, receipts=[receipt(10, 5)]), ("Awaiting Receipt", "At Risk"))
        self.assertEqual(self.state(order("A", end=5), stock=0), ("Shortage", "At Risk"))
        self.assertEqual(self.state(order("A", end=None)), ("Ready", "No Date"))
        self.assertEqual(self.state(order("A", end=None, due=3), stock=0), ("Shortage", "At Risk"))

    def test_review_is_never_called_on_time(self):
        target = order("A", end=5, status="Stopped")
        self.assertEqual(self.state(target), ("Needs Review", "Not Assessed"))
        target["planned_end"] = plus(-1)
        self.assertEqual(self.state(target), ("Needs Review", "Late"))

    def test_duration_follows_the_remaining_quantity(self):
        self.assertEqual(engine.duration(order("A", 10, 8, start=4)), 4)
        self.assertEqual(engine.duration(order("A", 10, 8, start=4, produced=5)), 2)
        self.assertEqual(engine.duration(order("A", 10, 4, start=4)), 0)

    def test_ac15_not_started_load_follows_the_work_order(self):
        steps = [{"start": plus(2) + " 08:00:00"}, {"start": plus(3) + " 08:00:00"}]
        target, card = order("A", end=8, start=6, operations=steps), {"expected_start": plus(3) + " 08:00:00"}
        moved, changed = engine.bench_day(target, steps[1], card)
        self.assertEqual((str(moved), changed), (plus(7), True))
        target["planned_start"] = plus(2)
        self.assertEqual(engine.bench_day(target, steps[1], card)[1], False)
        target.update(status="In Process", planned_start=plus(6))
        self.assertEqual(str(engine.bench_day(target, steps[1], card)[0]), plus(3))


class DemoNumbersTests(unittest.TestCase):
    """The opening position and the delivery delay of the approved demo script."""

    def test_script_positions(self):
        a, b = order("A", 400, 3, due=12), order("B", 320, 5, due=8)
        rows = by_name(engine.evaluate(snapshot(a, b, partly_made(), stock=500, receipts=[receipt(220, 3)])))
        self.assertEqual([(rows[n]["material_state"], rows[n]["can_make_now"]) for n in "ABC"],
                         [("Ready", 400), ("Awaiting Receipt", 100), ("Ready", 120)])
        self.assertEqual((rows["B"]["missing"][0]["qty"], str(rows["B"]["ready_date"]), rows["B"]["schedule_state"]), (220, plus(3), "On Time"))
        b["customer_date"] = plus(4)
        rows = by_name(engine.evaluate(snapshot(a, b, partly_made(), stock=500, receipts=[receipt(220, 9)], priority=["B", "A"])))
        self.assertEqual((rows["B"]["material_state"], rows["A"]["material_state"], rows["A"]["missing"][0]["qty"], str(rows["A"]["ready_date"])),
                         ("Ready", "Awaiting Receipt", 220, plus(9)))


if __name__ == "__main__":
    unittest.main()
