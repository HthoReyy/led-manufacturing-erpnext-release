"""Checks on the demonstration site: documents, permissions, control and cost. Every test is rolled back.

    python scripts/demo_site.py test
"""
import json
import math
import unittest
from collections import defaultdict
from datetime import timedelta
from unittest.mock import patch

import frappe
from frappe.desk.search import search_link
from frappe.utils import add_days, add_months, flt, getdate, nowdate

from led_planning import api
from led_planning.engine import purchasing
from led_planning.services import masters
from led_planning.services import plan as planning

PLANNER, MANAGER, BUYER = (f"{name}@led.example" for name in ("kehoach", "quanly", "muahang"))
APPROVED, DRAFT = {"docstatus": 1, "from_date": [">", nowdate()]}, {"docstatus": 0}


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not frappe.conf.get("led_demo_site"):
            raise unittest.SkipTest("Only for the demonstration site")

    def setUp(self):
        self.commit = patch.object(frappe.db, "commit")  # Nothing of a test may stay.
        self.commit.start()
        self.draft, self.approved = (frappe.db.get_value("LED Plan", f) for f in (DRAFT, APPROVED))
        self.running = frappe.db.get_value("LED Plan", {"docstatus": 1, "from_date": ["<=", nowdate()], "to_date": [">=", nowdate()]})

    def tearDown(self):
        self.commit.stop()
        frappe.set_user("Administrator")
        frappe.db.rollback()
        frappe.clear_cache()

    def denied(self, user, *calls):
        frappe.set_user(user)
        for call in calls:
            with self.assertRaises(frappe.PermissionError):
                call()

    # Plan

    def test_numbers_of_a_plan_agree(self):
        view = api.view(self.draft)
        for item in view["items"]:
            days = [d for d in view["days"] if d["item_code"] == item["item_code"]]
            self.assertAlmostEqual(sum(d["forecast_qty"] for d in days), item["forecast_qty"], places=1)
            self.assertEqual(sum(d["production_qty"] for d in days), item["production_qty"])
            self.assertEqual(sum(l["qty"] for l in view["lots"] if l["item_code"] == item["item_code"]), item["production_qty"])
            need = item["forecast_qty"] + item["safety_stock"] - item["opening_stock"]
            self.assertTrue(0 <= item["production_qty"] - need < 1.01)
        self.assertEqual(getdate(view["plan"]["history_until"]), getdate(add_days(view["plan"]["plan_date"], -1)))
        self.assertAlmostEqual(sum(m["amount"] for m in view["materials"]), view["plan"]["purchase_amount"], places=2)

    def test_material_need_equals_the_exploded_bom(self):
        view, need = api.view(self.draft), {}
        for lot in view["lots"]:
            bom = frappe.db.get_value("BOM", {"item": lot["item_code"], "is_default": 1})
            for row in frappe.get_all("BOM Explosion Item", {"parent": bom}, ["item_code", "stock_qty"]):
                need[row.item_code] = need.get(row.item_code, 0) + row.stock_qty * lot["qty"]
        planned = {}
        for row in view["materials"]:
            planned[row["item_code"]] = planned.get(row["item_code"], 0) + row["gross_qty"]
        self.assertEqual({k: round(v, 3) for k, v in need.items()}, {k: round(v, 3) for k, v in planned.items()})

    def test_choices_of_people_survive_a_new_calculation(self):
        frappe.set_user(PLANNER)
        view = api.view(self.draft)
        row = next(m for m in view["materials"] if m["net_qty"])
        other = next(o for o in api.supplier_options(self.draft, row["name"]) if o["supplier"] != row["supplier"])
        api.choose_supplier(self.draft, row["name"], other["supplier"])
        api.calculate(self.draft)
        found = next(m for m in api.view(self.draft)["materials"] if (m["item_code"], m["required_by"]) == (row["item_code"], row["required_by"]))
        self.assertEqual((found["supplier"], found["chosen_by_hand"]), (other["supplier"], 1))
        item = view["items"][0]
        api.set_opening_stock(self.draft, item["item_code"], item["opening_stock"] + 25)
        api.calculate(self.draft)
        after = next(i for i in api.view(self.draft)["items"] if i["item_code"] == item["item_code"])
        self.assertAlmostEqual(item["production_qty"] - after["production_qty"], 25, delta=1)

    def test_seasonal_naive_plan(self):
        start = getdate(add_months(frappe.db.get_value("LED Plan", self.draft, "from_date"), 3))
        source = frappe.get_doc("LED Plan", self.draft)
        frappe.set_user(PLANNER)
        name = api.create_plan({**{f: source.get(f) for f in ("company", "material_warehouse", "wip_warehouse", "fg_warehouse")}, "plan_name": "Test", "plan_date": nowdate(),
                                "from_date": start, "to_date": add_days(start, 29), "forecast_method": "Seasonal Naive"})
        self.assertGreater(api.view(name)["plan"]["total_forecast"], 0)

    def test_dates_are_checked(self):
        plan = frappe.get_doc("LED Plan", self.draft)
        plan.from_date = plan.plan_date
        self.assertRaises(frappe.ValidationError, plan.save)

    # Feature 011: safety stock, levelling, purchasing rules

    def test_safety_stock_follows_the_rule_of_the_plan(self):
        frappe.set_user(PLANNER)
        items = api.view(self.draft)["items"]
        for item in items:
            basis = json.loads(item["safety_basis"])
            self.assertEqual(basis["method"], "Service level")
            # Equation (5): the quantile of the product shrunk toward the quantile of its demand pattern, lambda = 12 / (12 + 24).
            self.assertEqual((basis["origins"], basis["window"], basis["pattern"]), (12, 14, item["demand_pattern"]))
            self.assertAlmostEqual(basis["weight"], 1 / 3)
            self.assertEqual(item["safety_stock"], max(0, math.ceil(round(basis["weight"] * basis["own"] + (1 - basis["weight"]) * basis["group"], 6))))
            same = sum(other["demand_pattern"] == item["demand_pattern"] for other in items)
            self.assertEqual(basis["products"], same)
            if same == 1:
                self.assertAlmostEqual(basis["group"], basis["own"])
        api.set_safety_rule(self.draft, "Days of sales", days=3)
        for item in api.view(self.draft)["items"]:
            self.assertEqual(item["safety_stock"], round(item["daily_average"] * 3))
        self.assertRaises(frappe.ValidationError, api.set_safety_rule, self.draft, "Guess")
        self.assertRaises(frappe.ValidationError, api.set_safety_rule, self.draft, "Service level", 100)

    def test_levelled_lots_fit_the_regular_hours(self):
        plan = frappe.get_doc("LED Plan", self.draft)
        self.assertFalse(json.loads(plan.capacity_short or "{}"))
        is_working = masters.company_calendar(plan.company)
        minutes = {row.item_code: masters.minutes_per_machine(masters.product_structure(row.bom_no)[1]) for row in plan.items}
        load = planning.approved_load(plan)
        for lot in plan.lots:
            days = planning.lot_days(lot, is_working)
            self.assertEqual(sum(q for _, q in days), lot.qty)
            self.assertTrue(all(is_working(day) for day, _ in days), lot.lot)
            self.assertLess(max(day for day, _ in days), getdate(lot.sale_date), lot.lot)
            for day, quantity in days:
                for machine, per_unit in minutes[lot.item_code].items():
                    load[machine][day] += quantity * per_unit
        machines = masters.machines(plan.company, set(load))
        for machine, days in load.items():
            for day, used in days.items():
                hours = 0 if day in machines[machine]["off"] else machines[machine]["hours"]
                self.assertLessEqual(used, hours * 60 + 1, (machine, day))

    def test_material_rows_keep_safety_stock_and_use_price_breaks(self):
        for name in (self.approved, self.running, self.draft):
            self.material_rules(name)
        self.assertTrue(any(row["on_time_source"] == "Entered and measured" for row in api.view(self.draft)["materials"]))
        self.assertTrue(any(row["price_break"] for row in api.view(self.running)["materials"]))

    def material_rules(self, name):
        view = api.view(name)
        for row in view["materials"]:
            self.assertAlmostEqual(row["net_qty"], row["gross_qty"] + row["safety_qty"] - row["stock_qty"], places=3, msg=row["item_code"])
            self.assertGreaterEqual(row["order_qty"], row["net_qty"])
            if row["price_break"]:
                self.assertLess(row["rate"], row["list_rate"])
            if row["supplier"]:
                self.assertIn(row["on_time_source"], ("Entered and measured", "Entered"))
        measured = masters.on_time_rates(getdate(frappe.db.get_value("LED Plan", name, "plan_date")))
        for row in view["materials"]:
            entered = flt(frappe.db.get_value("Supplier", row["supplier"], "on_time_rate")) if row["supplier"] else None
            if row["on_time_source"] == "Entered":  # no delivery was received before the plan was calculated
                self.assertAlmostEqual(row["on_time"], entered, places=1)
            elif row["on_time_source"]:
                # BR-012: the entered rate counts as ten deliveries, then every measured delivery counts once.
                rate, deliveries = measured[row["supplier"]]
                expected = (masters.PRIOR_DELIVERIES * entered + rate * deliveries) / (masters.PRIOR_DELIVERIES + deliveries)
                self.assertAlmostEqual(row["on_time"], expected, places=1, msg=row["supplier"])

    def test_lost_units_and_added_costs_are_read_from_stock_entries(self):
        rows = [row for row in api.lot_costs(self.running) if row["recorded"]]
        lost = [row for row in rows if row["lost"]]
        self.assertTrue(lost)
        for row in lost:
            entry = frappe.db.sql("select sum(process_loss_qty) from `tabStock Entry` where work_order = %s and docstatus = 1 and purpose = 'Manufacture'", row["work_order"])[0][0]
            self.assertEqual(row["lost"], flt(entry))
            self.assertGreater(row["causes"]["loss"], 0)
        added = [row for row in rows if row["causes"]["overtime"] > 0]
        self.assertTrue(added)
        for row in rows:
            self.assertAlmostEqual(sum(row["causes"].values()), row["difference"], places=2)

    # Feature 011: following a running plan

    def test_tracking_compares_orders_received_and_changes_nothing(self):
        before = frappe.db.get_value("LED Plan", self.running, "modified")
        frappe.set_user(BUYER)
        found = api.period_tracking(self.running)
        plan = frappe.get_doc("LED Plan", self.running)
        start, until = getdate(plan.from_date), getdate(found["until"])
        self.assertEqual(until, getdate(add_days(nowdate(), -1)))
        for row in found["items"]:
            sold = frappe.db.sql("""select sum(i.stock_qty) from `tabSales Order Item` i join `tabSales Order` o on o.name = i.parent
                where o.docstatus = 1 and o.company = %s and i.item_code = %s and o.transaction_date <= %s and i.delivery_date between %s and %s""",
                (plan.company, row["item_code"], until, start, until))[0][0]
            self.assertAlmostEqual(row["actual"], flt(sold), places=3, msg=row["item_code"])
            item = next(i for i in plan.items if i.item_code == row["item_code"])
            self.assertAlmostEqual(row["closing"], item.opening_stock + row["made"] + row["still"] - row["actual"] - row["rest_forecast"], places=3)
            self.assertEqual(row["change"], round(row["safety_stock"] - row["closing"]))
        self.assertIsNone(api.period_tracking(self.approved))
        self.assertEqual(before, frappe.db.get_value("LED Plan", self.running, "modified"))

    def test_changes_by_hand_are_written_with_their_reason(self):
        frappe.set_user(PLANNER)
        view = api.view(self.draft)
        row = next(m for m in view["materials"] if m["net_qty"])
        other = next(o for o in api.supplier_options(self.draft, row["name"]) if o["supplier"] != row["supplier"])
        api.choose_supplier(self.draft, row["name"], other["supplier"], "Giao nhanh hơn")
        item = view["items"][0]
        api.set_opening_stock(self.draft, item["item_code"], item["opening_stock"] + 5, "Kiểm kê ngày 31/3")
        notes = frappe.get_all("Comment", {"reference_doctype": "LED Plan", "reference_name": self.draft, "comment_type": "Info"}, ["content", "owner"])
        self.assertTrue(any("Kiểm kê ngày 31/3" in n.content and n.owner == PLANNER for n in notes))
        self.assertTrue(any("Giao nhanh hơn" in n.content for n in notes))

    def test_new_methods_keep_their_roles(self):
        self.denied(BUYER, lambda: api.set_safety_rule(self.draft, "Days of sales"))
        user = frappe.get_doc({"doctype": "User", "email": "none@led.example", "first_name": "None", "send_welcome_email": 0, "roles": [{"role": "Sales User"}]})
        user.insert(ignore_permissions=True)
        self.denied(user.name, lambda: api.period_tracking(self.running), lambda: api.set_safety_rule(self.draft, "Days of sales"))

    # Orders

    def test_approval_creates_each_draft_once(self):
        frappe.set_user(MANAGER)
        self.assertRaises(frappe.ValidationError, api.create_purchase_orders, self.draft)
        api.approve(self.draft)
        purchases, works = api.create_purchase_orders(self.draft), api.create_work_orders(self.draft)
        self.assertEqual(([], []), (api.create_purchase_orders(self.draft), api.create_work_orders(self.draft)))
        plan = frappe.get_doc("LED Plan", self.draft)
        orders = [frappe.get_doc("Purchase Order", name) for name in purchases]
        self.assertTrue(all(o.docstatus == 0 for o in orders))
        self.assertAlmostEqual(sum(o.net_total for o in orders), plan.purchase_amount, places=0)
        for row in (r for r in plan.materials if r.purchase_order):
            line = frappe.get_doc("Purchase Order Item", row.purchase_order_item)
            self.assertEqual(line.qty, row.order_qty)
            self.assertAlmostEqual(line.rate, row.rate, places=2)
            self.assertAlmostEqual(line.price_list_rate, max(row.list_rate, row.rate), places=2)
        self.assertTrue(any(r.rate < r.list_rate for r in plan.materials if r.purchase_order), "The draft should reach a price break.")
        self.assertEqual(len(works), len(plan.lots))
        for lot in plan.lots:
            order = frappe.get_doc("Work Order", lot.work_order)
            self.assertEqual((order.docstatus, order.production_item, order.qty, getdate(order.planned_start_date)), (0, lot.item_code, lot.qty, getdate(lot.start_date)))
        frappe.delete_doc("Work Order", works[0])
        self.assertEqual(len(api.create_work_orders(self.draft)), 1)

    def test_a_buyer_without_the_pricing_permission_gets_the_break_of_the_plan(self):
        """ERPNext keeps ignore_pricing_rule only for users with its permission. For the others its Pricing Rules give the plan's price (BR-010)."""
        frappe.set_user(MANAGER)
        plan = frappe.get_doc("LED Plan", self.draft)
        supplier, item, day = "Viet LED Components", "RM-LED-CHIP-3030", getdate(nowdate())
        rate = flt(frappe.db.get_value("Item Price", {"item_code": item, "supplier": supplier, "buying": 1}, "price_list_rate"))
        breaks = masters.price_breaks(item, supplier, plan.company, day, rate)
        self.assertEqual(len(breaks), 2)
        for quantity in (4000, 6000, 12000):  # No break, the first, both
            order = frappe.new_doc("Purchase Order")
            order.update({"company": plan.company, "supplier": supplier, "transaction_date": day, "schedule_date": add_days(day, 30),
                          "set_warehouse": plan.material_warehouse})
            order.append("items", {"item_code": item, "qty": quantity, "uom": "Nos", "conversion_factor": 1, "price_list_rate": rate, "rate": rate,
                                   "schedule_date": add_days(day, 30), "warehouse": plan.material_warehouse})
            order.set_missing_values()
            order.insert()
            self.assertEqual(order.ignore_pricing_rule, 0)
            self.assertAlmostEqual(order.items[0].rate, purchasing.rate_for(quantity, rate, breaks), places=2)

    def test_orders_can_be_cancelled_and_amended(self):
        for doctype, table, field in (("Purchase Order", "LED Plan Material", "purchase_order"), ("Work Order", "LED Plan Lot", "work_order")):
            name = frappe.db.get_value(table, {"parent": self.approved, field: ["in", frappe.get_all(doctype, {"docstatus": 0}, pluck="name")]}, field)
            order = frappe.get_doc(doctype, name)
            order.submit()
            order.reload()
            order.cancel()
            amended = frappe.copy_doc(order)
            amended.update({"amended_from": name, "docstatus": 0})
            amended.insert()
            self.assertFalse(frappe.db.exists(table, {field: name}))
            self.assertTrue(frappe.db.exists(table, {field: amended.name, "parent": self.approved}))

    def test_a_discarded_order_is_created_again(self):
        for doctype, rows, orders, field, create in (("Purchase Order", "materials", "purchase_orders", "purchase_order", api.create_purchase_orders),
                                                     ("Work Order", "lots", "work_orders", "work_order", api.create_work_orders)):
            view = api.view(self.approved)
            old = next(name for name, order in view[orders].items() if order["docstatus"] == 0)
            held = [i for i, row in enumerate(view[rows]) if row[field] == old]
            frappe.get_doc(doctype, old).discard()
            self.assertEqual(api.view(self.approved)[orders][old]["docstatus"], 2)  # The page offers the button for these rows.
            created = create(self.approved)
            self.assertEqual(len(created), 1)
            view = api.view(self.approved)
            self.assertEqual({view[rows][i][field] for i in held}, set(created))
            self.assertEqual(create(self.approved), [])

    def test_a_finished_lot_with_lost_units_is_complete(self):
        lots = {lot["lot"]: lot for lot in api.lot_costs(self.running)}
        orders = {row.work_order: frappe.db.get_value("Work Order", row.work_order, ["status", "qty", "produced_qty"], as_dict=True)
                  for row in frappe.get_doc("LED Plan", self.running).lots}
        short = [lot for lot in lots.values() if lot["recorded"] and orders[lot["work_order"]].produced_qty < orders[lot["work_order"]].qty]
        self.assertTrue(any(orders[lot["work_order"]].status == "Completed" for lot in short))
        for lot in short:
            self.assertEqual(lot["complete"], orders[lot["work_order"]].status == "Completed", lot["lot"])

    def test_delete_is_translated(self):
        from frappe.translate import get_all_translations
        words = get_all_translations("vi")
        self.assertEqual({words[key] for key in ("Delete", "Delete:Button in list view actions menu", "Delete:Button in web form")}, {"Xóa"})

    def test_a_planner_starts_a_job_for_an_employee(self):
        lot = next(row for row in frappe.get_doc("LED Plan", self.approved).lots if frappe.db.get_value("Work Order", row.work_order, "docstatus") == 0)
        frappe.set_user(PLANNER)
        found = search_link("Employee", "", filters={"status": "Active"})
        self.assertGreaterEqual(len(found), 10)
        frappe.get_doc("Work Order", lot.work_order).submit()
        card = frappe.get_doc("Job Card", frappe.get_all("Job Card", {"work_order": lot.work_order}, pluck="name", order_by="creation")[0])
        card.start_timer(start_time=nowdate() + " 08:00:00", employees=[{"employee": found[0]["value"]}])
        card.reload()
        self.assertEqual((card.status, card.time_logs[0].employee), ("Work In Progress", found[0]["value"]))

    def test_two_approved_plans_do_not_overlap(self):
        copy = frappe.copy_doc(frappe.get_doc("LED Plan", self.approved))
        copy.docstatus = 0
        copy.insert()
        self.assertRaises(frappe.ValidationError, copy.submit)

    def test_plan_with_submitted_orders_is_not_cancelled(self):
        self.assertRaises(frappe.ValidationError, frappe.get_doc("LED Plan", self.running).cancel)

    # Feature 015: the life of a plan and of its documents

    def draft_order(self, doctype):
        """A draft of the approved plan, with the rows that point to it."""
        table, field = {"Purchase Order": ("LED Plan Material", "purchase_order"), "Work Order": ("LED Plan Lot", "work_order")}[doctype]
        drafts = frappe.get_all(doctype, {"docstatus": 0}, pluck="name")
        name = frappe.db.get_value(table, {"parent": self.approved, field: ["in", drafts]}, field)
        return frappe.get_doc(doctype, name), frappe.get_all(table, {field: name}, pluck="name"), table, field

    def cancelled_order(self, doctype):
        order, rows, table, field = self.draft_order(doctype)
        order.submit()
        order.reload()
        order.cancel()
        return order, rows, table, field

    @staticmethod
    def amend(order):
        amended = frappe.copy_doc(order)
        amended.update({"amended_from": order.name, "docstatus": 0})
        return amended.insert()

    def test_a_closed_plan_can_only_be_viewed(self):
        frappe.set_user(MANAGER)
        stop = {"kind": "Breakdown", "workstation": "Final Assembly Bench 2", "from_date": add_days(nowdate(), 1), "to_date": add_days(nowdate(), 3)}
        event = api.apply_response(self.approved, stop, "none")
        frappe.delete_doc("Work Order", self.draft_order("Work Order")[0].name)
        plan = frappe.get_doc("LED Plan", self.approved)
        plan.closed = 1
        plan.save()
        self.assertFalse(any(api.view(self.approved)["can"].values()))
        for call in (lambda: api.create_purchase_orders(self.approved), lambda: api.create_work_orders(self.approved), lambda: api.apply_response(self.approved, stop, "none"),
                     lambda: api.cancel_event(event), lambda: frappe.delete_doc("LED Production Event", event)):
            self.assertRaises(frappe.ValidationError, call)
        self.assertTrue(api.lot_costs(self.approved) and api.production_overview(self.approved)["lots"])
        plan.reload()
        plan.closed = 0
        plan.save()
        self.assertEqual(len(api.create_work_orders(self.approved)), 1)

    def test_a_plan_is_not_opened_again_over_another_one(self):
        plan = frappe.get_doc("LED Plan", self.approved)
        plan.closed = 1
        plan.save()
        copy = frappe.copy_doc(plan)
        copy.update({"docstatus": 0, "closed": 0})
        planning.calculate(copy)
        copy.insert()
        copy.submit()
        plan.reload()
        plan.closed = 0
        self.assertRaises(frappe.ValidationError, plan.save)

    def test_one_need_never_has_two_live_orders(self):
        for doctype, create in (("Purchase Order", api.create_purchase_orders), ("Work Order", api.create_work_orders)):
            old, rows, table, field = self.cancelled_order(doctype)
            made = create(self.approved)
            self.assertEqual(len(made), 1)
            frappe.db.savepoint("amend")
            self.assertRaises(frappe.ValidationError, self.amend, old)
            frappe.db.rollback(save_point="amend")
            # Without the second order the amended one takes the rows, also after the second one was deleted.
            frappe.db.savepoint("discard")
            frappe.get_doc(doctype, made[0]).discard()
            self.assertEqual({frappe.db.get_value(table, row, field) for row in rows}, {made[0]})
            amended = self.amend(old)
            self.assertEqual({frappe.db.get_value(table, row, field) for row in rows}, {amended.name})
            self.assertEqual(create(self.approved), [])
            frappe.db.rollback(save_point="discard")
            frappe.delete_doc(doctype, made[0])
            amended = self.amend(old)
            self.assertEqual({frappe.db.get_value(table, row, field) for row in rows}, {amended.name})

    def test_an_event_changed_on_its_form_follows_the_same_rules(self):
        frappe.set_user(MANAGER)
        lots = lambda: {l.lot: (l.expected_finish, flt(l.overtime_cost)) for l in frappe.get_doc("LED Plan", self.approved).lots}
        stop = {"kind": "Breakdown", "workstation": "Final Assembly Bench 2", "from_date": add_days(nowdate(), 1), "to_date": add_days(nowdate(), 14)}
        api.cancel_event(api.apply_response(self.approved, stop, "none"))
        quiet = lots()
        event = frappe.get_doc("LED Production Event", api.apply_response(self.approved, stop, "none"))
        disturbed, late = lots(), event.late_lots
        self.assertNotEqual(quiet, disturbed)
        event.to_date = add_days(nowdate(), 1)
        event.save()
        self.assertNotEqual(lots(), disturbed)
        self.assertLess(event.late_lots, late)
        event.status = "Cancelled"
        event.save()
        self.assertEqual(lots(), quiet)
        event.status = "Active"
        event.to_date = stop["to_date"]
        event.save()
        self.assertEqual(lots(), disturbed)
        for wrong in ({"kind": "Overtime", "hours": 20}, {"kind": "Breakdown", "workstation": None}, {"response": "overtime", "overtime_hours": 9}):
            event.reload()
            event.update(wrong)
            self.assertRaises(frappe.ValidationError, event.save)
        frappe.delete_doc("LED Production Event", event.name)
        self.assertEqual(lots(), quiet)

    def test_an_outdated_draft_is_not_approved(self):
        frappe.set_user(MANAGER)
        earlier = frappe.get_doc("LED Plan", self.approved)
        earlier.closed = 1  # Its closing stock and materials no longer lead to the draft.
        earlier.save()
        self.assertRaises(frappe.ValidationError, api.approve, self.draft)
        api.calculate(self.draft)
        api.approve(self.draft)
        self.assertEqual(frappe.db.get_value("LED Plan", self.draft, "docstatus"), 1)

    def test_a_cancelled_plan_takes_its_drafts_along(self):
        frappe.set_user(MANAGER)
        api.approve(self.draft)
        made = {"Purchase Order": api.create_purchase_orders(self.draft), "Work Order": api.create_work_orders(self.draft)}
        plan = frappe.get_doc("LED Plan", self.draft)
        plan.cancel()
        for doctype, names in made.items():
            self.assertTrue(names)
            self.assertEqual(frappe.get_all(doctype, {"name": ["in", names]}), [])
        amended = frappe.copy_doc(plan, ignore_no_copy=False)  # As the Amend button copies it.
        amended.update({"amended_from": plan.name, "docstatus": 0})
        amended.insert()
        api.calculate(amended.name)
        api.approve(amended.name)
        self.assertEqual(len(api.create_purchase_orders(amended.name)), len(made["Purchase Order"]))

    def test_an_order_of_a_cancelled_plan_is_not_amended(self):
        frappe.set_user(MANAGER)
        api.approve(self.draft)
        order = frappe.get_doc("Purchase Order", api.create_purchase_orders(self.draft)[0])
        order.submit()
        order.reload()
        order.cancel()
        frappe.get_doc("LED Plan", self.draft).cancel()
        self.assertRaises(frappe.ValidationError, self.amend, order)

    def test_another_supplier_renews_the_later_deliveries(self):
        frappe.set_user(PLANNER)
        plan = frappe.get_doc("LED Plan", self.draft)
        rows = lambda item: {str(r.required_by): (r.supplier, r.net_qty, r.order_qty) for r in frappe.get_doc("LED Plan", self.draft).materials if r.item_code == item}
        row, other = next((r, o) for r in plan.materials if r.net_qty and any(m.item_code == r.item_code and m.required_by > r.required_by and m.net_qty for m in plan.materials)
                          for o in planning.supplier_options(plan, r) if o["supplier"] != r.supplier)
        before, compare = rows(row.item_code), purchasing.compare

        def large_minimum(*args, **kwargs):
            options = compare(*args, **kwargs)
            for option in options:
                if option["supplier"] == other["supplier"]:
                    option["order_qty"] += 1000
            return options

        with patch.object(purchasing, "compare", large_minimum):
            api.choose_supplier(self.draft, row.name, other["supplier"])
            after = rows(row.item_code)
            self.assertEqual(after[str(row.required_by)][0], other["supplier"])
            self.assertAlmostEqual(sum(q[1] for q in before.values()) - sum(q[1] for q in after.values()), min(1000, sum(q[1] for d, q in before.items() if d > str(row.required_by))), delta=100)
            api.calculate(self.draft)
            self.assertEqual(rows(row.item_code), after)

    def test_materials_of_earlier_plans_follow_their_orders(self):
        plan, order = frappe.get_doc("LED Plan", self.draft), self.draft_order("Purchase Order")[0]
        line = order.items[0]
        free = lambda: planning.free_materials(plan, [line.item_code])[line.item_code]
        frappe.db.set_value("Bin", {"item_code": line.item_code, "warehouse": plan.material_warehouse}, "actual_qty", 100000)  # Away from the floor of zero.
        start, quantity = free(), line.qty
        line.qty = quantity + 100
        order.save()
        self.assertAlmostEqual(free(), start + 100)
        order.submit()
        self.assertAlmostEqual(free(), start + 100)
        order.update_status("Closed")  # Nothing more will arrive.
        self.assertAlmostEqual(free(), start - quantity)
        order.reload()
        order.update_status("Submitted")
        order.reload()
        order.cancel()  # The plan still needs the material and offers to create the order again.
        self.assertAlmostEqual(free(), start)
        outside = frappe.copy_doc(order)
        outside.update({"docstatus": 0, "amended_from": None})
        outside.insert()
        self.assertAlmostEqual(free(), start)
        outside.submit()
        self.assertAlmostEqual(free(), start + quantity + 100)

    def test_a_finished_lot_with_lost_units_needs_no_material(self):
        plan, item = frappe.get_doc("LED Plan", self.draft), "RM-LED-CHIP-3030"
        frappe.db.set_value("Bin", {"item_code": item, "warehouse": plan.material_warehouse}, "actual_qty", 100000)
        after = planning.free_materials(plan, [item])[item]
        with patch.object(planning, "FINISHED", ()):
            before = planning.free_materials(plan, [item])[item]
        lost = 0
        running = frappe.get_doc("LED Plan", self.running)
        usage = {row.item_code: json.loads(row.standard_detail)["materials"].get(item, [0])[0] for row in running.items}
        for lot in running.lots:
            order = frappe.db.get_value("Work Order", lot.work_order, ["status", "qty", "produced_qty"], as_dict=True)
            lost += (order.qty - order.produced_qty) * usage[lot.item_code] if order.status == "Completed" else 0
        self.assertGreater(lost, 0)
        self.assertAlmostEqual(after - before, lost)

    def test_a_changed_order_quantity_is_followed(self):
        day = add_days(frappe.db.get_value("LED Plan", self.approved, "from_date"), 20)
        order, rows, *_ = self.draft_order("Work Order")
        lot = frappe.get_doc("LED Plan Lot", rows[0])
        item = lambda: next(r for r in api.period_tracking(self.approved)["items"] if r["item_code"] == lot.item_code)
        sold = frappe.get_doc("Sales Order", frappe.get_all("Sales Order", {"docstatus": 1}, pluck="name", order_by="transaction_date desc", limit=1)[0])
        sale = frappe.copy_doc(sold)
        sale.update({"docstatus": 0, "transaction_date": add_days(day, -1), "delivery_date": add_days(day, -1), "payment_schedule": []})
        for line in sale.items:
            line.delivery_date = add_days(day, -1)
        sale.insert()
        sale.submit()
        with patch("led_planning.services.tracking.nowdate", lambda: str(day)):
            before = item()
            order.qty += 40
            order.save()
            after = item()
        self.assertAlmostEqual(after["closing"] - before["closing"], 40)
        self.assertEqual(before["change"] - after["change"], 40)
        shown = next(l for l in api.production_overview(self.approved)["lots"] if l["lot"] == lot.lot)
        self.assertEqual(shown["qty"], order.qty)

    def test_overtime_accepted_first_is_on_the_new_orders(self):
        frappe.set_user(MANAGER)
        for name in {lot.work_order for lot in frappe.get_doc("LED Plan", self.approved).lots if frappe.db.get_value("Work Order", lot.work_order, "docstatus") == 0}:
            frappe.delete_doc("Work Order", name)
        api.apply_response(self.approved, {"kind": "Breakdown", "workstation": "Final Assembly Bench 2", "from_date": add_days(nowdate(), 1), "to_date": add_days(nowdate(), 14)}, "overtime")
        made = set(api.create_work_orders(self.approved))
        lots = [lot for lot in frappe.get_doc("LED Plan", self.approved).lots if lot.work_order in made]
        self.assertTrue(any(lot.overtime_cost for lot in lots))
        for lot in lots:
            self.assertEqual(flt(frappe.db.get_value("Work Order", lot.work_order, "additional_operating_cost")), flt(lot.overtime_cost))

    # Permissions

    def test_people_do_only_their_part(self):
        event = {"kind": "Breakdown", "workstation": "Final Assembly Bench 1", "from_date": add_days(nowdate(), 1), "to_date": add_days(nowdate(), 7)}
        row = next(m["name"] for m in api.view(self.draft)["materials"] if m["net_qty"])
        item = api.view(self.draft)["items"][0]["item_code"]
        self.denied(PLANNER, lambda: api.approve(self.draft), lambda: api.apply_response(self.approved, event, "none"))
        self.denied(BUYER, lambda: api.approve(self.draft), lambda: api.calculate(self.draft), lambda: api.set_opening_stock(self.draft, item, 1), lambda: api.create_plan({}),
                    lambda: api.choose_supplier(self.draft, row, "x"), lambda: api.apply_response(self.approved, event, "none"))
        user = frappe.get_doc({"doctype": "User", "email": "none@led.example", "first_name": "None", "send_welcome_email": 0, "roles": [{"role": "Sales User"}]})
        frappe.set_user("Administrator")
        user.insert(ignore_permissions=True)
        self.denied(user.name, *(lambda f=f: f(self.approved) for f in (api.view, api.production_overview, api.lot_costs, api.calculate, api.approve, api.create_purchase_orders, api.create_work_orders)),
                    lambda: api.supplier_options(self.approved, "x"), lambda: api.compare_responses(self.approved, event), lambda: api.maintenance_dates(self.approved, "Final Assembly Bench 1", 7), api.plans)

    def test_the_page_opens_without_a_message(self):
        for user in (PLANNER, MANAGER, BUYER):
            frappe.set_user(user)
            for name in (self.draft, self.approved, self.running):
                frappe.clear_messages()
                view = api.view(name)
                api.production_overview(name)
                api.lot_costs(name)
                self.assertEqual(frappe.get_message_log(), [], user)
                self.assertEqual(view["can"]["approve"], user == MANAGER and name == self.draft)

    def test_planner_cannot_create_purchase_orders(self):
        frappe.set_user(MANAGER)
        api.approve(self.draft)
        self.denied(PLANNER, lambda: api.create_purchase_orders(self.draft))
        self.denied(BUYER, lambda: api.create_work_orders(self.draft))

    # Production control

    def test_response_moves_draft_orders_and_removal_restores_them(self):
        frappe.set_user(MANAGER)
        event = {"kind": "Breakdown", "workstation": "Final Assembly Bench 2", "from_date": add_days(nowdate(), 1), "to_date": add_days(nowdate(), 7)}
        before = {row["lot"]: row["finish"] for row in api.production_overview(self.approved)["lots"]}
        found = api.compare_responses(self.approved, event)
        options = {o["response"]: o for o in found["options"]}
        self.assertGreater(options["none"]["late_lots"], 0)
        self.assertLessEqual(options[found["recommended"]]["missed_lots"], min(o["missed_lots"] for o in options.values()))
        self.assertEqual(before, {row["lot"]: row["finish"] for row in api.production_overview(self.approved)["lots"]}, "A comparison changes nothing")
        name = api.apply_response(self.approved, event, "both")
        after = api.production_overview(self.approved)
        self.assertEqual(after["summary"]["late_lots"], options["both"]["late_lots"])
        costs, drafts = 0, 0
        for lot in after["lots"]:
            if lot["done"]:  # A lot made early keeps the end date of its Work Order; only open lots have an expected finish.
                self.assertEqual(lot["finish"], before[lot["lot"]])
                continue
            order = frappe.get_doc("Work Order", lot["work_order"])
            finish, overtime = frappe.db.get_value("LED Plan Lot", {"parent": self.approved, "lot": lot["lot"]}, ["expected_finish", "overtime_cost"])
            self.assertEqual(finish, lot["finish"])
            if order.docstatus == 0:  # A submitted order belongs to the shop floor: its dates and costs stay, the lot keeps the overtime.
                drafts += 1
                self.assertEqual((getdate(order.planned_end_date), flt(order.additional_operating_cost)), (lot["finish"], flt(overtime)))
            costs += flt(overtime)
        self.assertGreater(drafts, 0)
        self.assertAlmostEqual(costs, options["both"]["extra_cost"], delta=len(after["lots"]))
        api.cancel_event(name)
        self.assertEqual(before, {row["lot"]: row["finish"] for row in api.production_overview(self.approved)["lots"]})

    def test_wrong_events_are_refused(self):
        day = nowdate()
        for event in ({"kind": "Party", "from_date": day, "to_date": day}, {"kind": "Breakdown", "from_date": day, "to_date": day},
                      {"kind": "Staff shortage", "loss": 0, "from_date": day, "to_date": day}, {"kind": "Overtime", "hours": 20, "from_date": day, "to_date": day},
                      {"kind": "Overtime", "hours": 2, "from_date": day, "to_date": add_days(day, -1)},
                      {"kind": "Overtime", "hours": 4.5, "workstation": "", "from_date": day, "to_date": day}):  # more than half of 8 hours
            self.assertRaises(frappe.ValidationError, api.compare_responses, self.approved, event)
        stop = {"kind": "Breakdown", "workstation": "Final Assembly Bench 2", "from_date": day, "to_date": day}
        self.assertRaises(frappe.ValidationError, api.compare_responses, self.approved, stop, 5)
        self.assertTrue(api.compare_responses(self.approved, stop, 4)["options"])

    # Cost

    def test_stock_is_valued_at_purchase_prices(self):
        """Independent of the cost report: each issue lies between the lowest and the highest price paid until then."""
        self.assertEqual(frappe.db.count("Repost Item Valuation", {"docstatus": 1, "status": ["in", ["Queued", "In Progress", "Failed"]]}), 0)
        prices = {}
        for row in frappe.get_all("Stock Ledger Entry", {"is_cancelled": 0, "item_code": ["like", "RM-%"]}, ["item_code", "actual_qty", "incoming_rate", "valuation_rate"], order_by="posting_datetime, creation"):
            paid = prices.setdefault(row.item_code, [])
            if row.actual_qty > 0:
                paid.append(row.incoming_rate)
            self.assertTrue(min(paid) - 1 <= row.valuation_rate <= max(paid) + 1, row)

    def test_dearer_aluminium_is_found_as_the_cause(self):
        rows = [row for row in api.lot_costs(self.running) if row["recorded"] and row["end_date"].month != 12 and "DOWNLIGHT" in row["lot"]]
        first, last = min(rows, key=lambda r: r["end_date"]), max(rows, key=lambda r: r["end_date"])
        self.assertLess(first["causes"]["price"], 0)
        self.assertGreater(last["causes"]["price"], 0)
        dearer = [m["item"] for m in last["materials"] if m["price"] > 0]
        self.assertEqual(sorted(dearer), ["RM-ALUMINUM-HEAT-SINK", "RM-ALUMINUM-HOUSING"])

    def test_recorded_cost_equals_the_stock_entries(self):
        rows = [row for row in api.lot_costs(self.running) if row["recorded"]]
        self.assertGreater(len(rows), 20)
        for row in rows:
            value = frappe.db.sql("""select sum(d.amount) from `tabStock Entry Detail` d join `tabStock Entry` s on s.name = d.parent
                where s.work_order = %s and s.docstatus = 1 and d.is_finished_item = 1""", row["work_order"])[0][0]
            self.assertAlmostEqual(row["actual"], flt(value), delta=max(5, value * .0005), msg=row["lot"])
            self.assertAlmostEqual(sum(row["causes"].values()), row["difference"], places=2)


if __name__ == "__main__":
    unittest.main()
