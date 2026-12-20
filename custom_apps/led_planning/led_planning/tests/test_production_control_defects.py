"""Defects found by reading the code on 2026-12-20. Written and run before the correction."""
import unittest
from unittest.mock import patch

import frappe

from led_planning.adapters import execution
from led_planning.tests import test_compare_capacity as comparison

DAYS = ("2026-12-21", "2026-12-22", "2026-12-23")
CARDS = [frappe._dict(name=f"JC-{day}", company="C", docstatus=0, work_order=None, workstation="Bench", operation="Test",
                      expected_start_date=f"{day} 08:00:00", time_required=60, total_time_in_mins=0, status="Open") for day in DAYS]


def matches(row, filters):
    """Apply Frappe filters of either shape, as the database would."""
    parts = [(key, *(value if isinstance(value, list | tuple) else ("=", value))) for key, value in filters.items()] \
        if isinstance(filters, dict) else [tuple(part) for part in filters]
    for field, operator, value in parts:
        actual = row.get(field)
        if operator == "between":
            ok = str(value[0]) <= str(actual)[:10] <= str(value[1])
        else:
            left, right = (str(actual), str(value)) if field == "expected_start_date" else (actual, value)
            ok = {"=": left == right, "!=": left != right, ">=": left >= right, "<=": left <= right, "<": left < right}[operator]
        if not ok:
            return False
    return True


class WorkloadDateFilterTests(unittest.TestCase):
    def days(self, **dates):
        def get_all(doctype, filters=None, **kwargs):
            return [card for card in CARDS if matches(card, filters)] if doctype == "Job Card" else []
        with patch.object(frappe, "only_for"), patch.object(frappe, "has_permission", return_value=True), \
                patch.object(frappe, "get_all", side_effect=get_all):
            return [row["date"] for row in execution.capacity_by_day("C", **dates)["rows"]]

    def test_both_ends_limit_the_workload(self):
        self.assertEqual(self.days(from_date=DAYS[1], to_date=DAYS[1]), [DAYS[1]])

    def test_one_end_is_enough(self):
        self.assertEqual(self.days(from_date=DAYS[1]), list(DAYS[1:]))
        self.assertEqual(self.days(to_date=DAYS[1]), list(DAYS[:2]))
        self.assertEqual(self.days(), list(DAYS))


class OwnNeedIsNotAnotherCommitment(unittest.TestCase):
    """ERPNext derives reserved_qty_for_production from the submitted orders themselves."""

    setUp = comparison.CompareCapacityTests.setUp
    compare = comparison.CompareCapacityTests.compare

    def readiness(self, actual, reserved_for_production):
        for order in self.orders.values():
            order.docstatus, order.status = 1, "Not Started"
        self.fake.db.get_value = lambda dt, *a, **kw: {"actual_qty": actual, "reserved_stock": 0, "reserved_qty": 0,
            "reserved_qty_for_production": reserved_for_production} if dt == "Bin" else 0
        return [order["status"] for order in self.compare()["material_actual"]["orders"]]

    def test_submitted_orders_do_not_reduce_their_own_stock(self):
        self.assertEqual(self.readiness(200, 200), ["Ready", "Ready"])

    def test_need_of_other_orders_still_reduces_the_stock(self):
        self.assertEqual(self.readiness(200, 300), ["Shortage", "Ready"])


if __name__ == "__main__":
    unittest.main()
