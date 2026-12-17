"""Site-free native-row precision/ownership contracts; no site or native writes."""
from copy import deepcopy
from decimal import Decimal
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

from led_planning.engine.explosion import PlanningError
from led_planning.services import replenishment
from led_planning.services import stock_quantity as qty


def reject(message, *args, **kwargs):
    raise PlanningError(message)


def row(**changes):
    values = dict(name="MRI-1", parent="MR-1", parenttype="Material Request", parentfield="items",
                  item_code="RM", qty=5, stock_qty=5, uom="Nos", stock_uom="Nos",
                  conversion_factor=1, warehouse="Stores", schedule_date="2027-01-10",
                  precision=lambda field: 3)
    return NS(**{**values, **changes})


def request(line=None, **changes):
    values = dict(doctype="Material Request", name="MR-1", company="C", docstatus=0,
                  material_request_type="Purchase", status="Draft", amended_from=None,
                  items=[line or row()], is_new=lambda: False)
    return NS(**{**values, **changes})


class CanonicalQuantityTests(unittest.TestCase):
    def setUp(self):
        self.whole = 1
        self.db = NS(get_value=Mock(side_effect=lambda dt, name, field: "Nos" if dt == "Item" else self.whole))
        self.env = NS(db=self.db)
        p = patch.object(qty, "frappe", self.env); p.start(); self.addCleanup(p.stop)

    def test_positive_quantity_rejects_invalid_and_nonfinite_instead_of_zero(self):
        for value in (None, True, False, "", "bad", "NaN", "Infinity", "-Infinity", 0, -1):
            with self.subTest(value=value), self.assertRaises(PlanningError): qty.decimal_quantity(value)

    def test_native_precision_and_stock_whole_rule_are_independent(self):
        self.assertEqual(qty.representable_quantity("0.125", 3), Decimal("0.125"))
        with self.assertRaises(PlanningError): qty.representable_quantity("0.125", 2)
        with self.assertRaises(PlanningError): qty.representable_quantity("0.125", 3, whole=True)
        self.assertEqual(qty.representable_quantity("5.000", 0, whole=True), Decimal(5))

    def test_no_global_epsilon_accepts_unrepresentable_reviewed_quantity(self):
        self.assertEqual(qty.representable_quantity("0.000000001", 9), Decimal("0.000000001"))
        for value, precision in (("1.0000000001", 9), ("0.000000001", 8), ("1.0001", 3)):
            with self.subTest(value=value), self.assertRaises(PlanningError):
                qty.representable_quantity(value, precision)

    def test_numeric_float_roundtrip_and_extreme_exponents_fail_safely(self):
        for value in ("1000000000000000.1", "1e1000000000", "1e-1000000000"):
            with self.subTest(value=value), self.assertRaises(PlanningError):
                qty.representable_quantity(value, 15)

    def test_invalid_or_unavailable_native_precision_is_not_guessed(self):
        for precision in (None, True, -1, 16, "3"):
            with self.subTest(precision=precision), self.assertRaises(PlanningError):
                qty.representable_quantity(1, precision)

    def test_line_pins_stock_unit_and_factor_even_with_purchase_default_elsewhere(self):
        result = qty.canonical_line("RM", "5", "Stores", "2027-01-10")
        self.assertEqual((result["qty"], result["stock_qty"], result["uom"], result["stock_uom"], result["conversion_factor"]),
                         (5, 5, "Nos", "Nos", 1))

    def test_changed_item_stock_unit_or_missing_unit_rule_is_not_guessed(self):
        with self.assertRaises(PlanningError):
            qty.canonical_line("RM", 5, "Stores", "2027-01-10", stock_uom="Box")
        self.whole = None
        with self.assertRaises(PlanningError): qty.canonical_line("RM", 5, "Stores", "2027-01-10")

    def test_new_preparation_uses_both_native_field_precisions(self):
        self.whole = 0
        line = row(qty=.125, stock_qty=None, uom="Box", conversion_factor=10,
                   precision=lambda field: 3 if field == "qty" else 2)
        doc = request(line, is_new=lambda: True)
        before = deepcopy(vars(line))
        with self.assertRaises(PlanningError): qty.prepare_request(doc, ".125")
        self.assertEqual(vars(line), before)
        line.precision = lambda _: 3
        self.assertEqual(qty.prepare_request(doc, ".125"), Decimal(".125"))
        self.assertEqual((line.uom, line.stock_uom, line.conversion_factor, line.stock_qty), ("Nos", "Nos", 1, .125))

    def test_preparation_cannot_rewrite_existing_or_alter_reviewed_quantity(self):
        doc = request(); before = deepcopy(vars(doc.items[0]))
        with self.assertRaises(PlanningError): qty.prepare_request(doc, 5)
        self.assertEqual(vars(doc.items[0]), before)
        doc.is_new = lambda: True
        with self.assertRaises(PlanningError): qty.prepare_request(doc, 6)
        self.assertEqual(vars(doc.items[0]), before)

    def test_verified_native_request_returns_reviewed_decimal(self):
        self.assertEqual(qty.verify_request(request(), "5", expected_item="RM", expected_warehouse="Stores",
            expected_company="C", expected_action="Purchase", expected_date="2027-01-10", expected_child="MRI-1"), Decimal(5))

    def test_five_boxes_fifty_stock_units_cannot_cover_five_stock_units(self):
        doc = request(row(qty=5, stock_qty=50, uom="Box", conversion_factor=10))
        before = deepcopy(vars(doc.items[0]))
        with self.assertRaises(PlanningError): qty.verify_request(doc, 5)
        self.assertEqual(vars(doc.items[0]), before)

    def test_alternate_unit_is_unsupported_even_if_equivalent_stock_amount_matches(self):
        with self.assertRaises(PlanningError):
            qty.verify_request(request(row(qty=.5, stock_qty=5, uom="Box", conversion_factor=10)), 5)

    def test_native_changed_factor_stock_quantity_unit_or_quantity_rejects(self):
        for changes in ({"stock_qty": 4.999}, {"qty": 4.999}, {"conversion_factor": 2},
                        {"conversion_factor": 0}, {"stock_uom": "Box"}, {"uom": "Box"}):
            with self.subTest(changes=changes), self.assertRaises(PlanningError):
                qty.verify_request(request(row(**changes)), 5)

    def test_changed_parent_child_or_missing_child_is_not_ownership(self):
        for changes in ({"parent": "OTHER"}, {"parenttype": "Purchase Order"}, {"parentfield": "other"}, {"name": None}):
            with self.subTest(changes=changes), self.assertRaises(PlanningError):
                qty.verify_request(request(row(**changes)), 5)
        with self.assertRaises(PlanningError): qty.verify_request(request(), 5, expected_child="REPLACED-MRI")

    def test_changed_source_scope_or_need_date_rejects(self):
        for arg, value in (("expected_company", "Other"), ("expected_item", "Other"),
                           ("expected_warehouse", "Other"), ("expected_action", "Manufacture"),
                           ("expected_date", "2027-01-11")):
            with self.subTest(arg=arg), self.assertRaises(PlanningError):
                qty.verify_request(request(), 5, **{arg: value})

    def test_amended_submitted_stopped_or_ambiguous_native_request_rejects(self):
        for changes in ({"amended_from": "OLD"}, {"docstatus": 1}, {"docstatus": 2},
                        {"status": "Stopped"}, {"items": [row(), row(name="MRI-2")]}):
            with self.subTest(changes=changes), self.assertRaises(PlanningError):
                qty.verify_request(request(**changes), 5)

    def test_external_sales_or_production_owner_cannot_be_reused(self):
        for name in ("production_plan", "sales_order", "sales_order_item", "project", "material_request_plan_item"):
            with self.subTest(name=name), self.assertRaises(PlanningError):
                qty.verify_request(request(row(**{name: "EXTERNAL"})), 5)


class ClaimNativeLivenessTests(unittest.TestCase):
    def setUp(self):
        self.doc = request()
        self.claim = NS(native_name="MR-1", native_doctype="Material Request", company="C", action="Purchase",
                        item_code="RM", warehouse="Stores", requirement_date="2027-01-10", demand_id="D", covered_qty=5,
                        db_set=Mock())
        self.claim.base_key = replenishment.base_identity("C", {"action": "Purchase", "item": "RM", "date": "2027-01-10", "demand_id": "D"}, "Stores")
        def get_value(dt, name, field, **kwargs):
            return 0 if dt == "Material Request" else "Nos" if dt == "Item" else 1
        self.env = NS(db=NS(get_value=Mock(side_effect=get_value), sql=Mock()),
                      get_doc=Mock(side_effect=lambda *a, **k: self.doc),
                      has_permission=Mock(return_value=True), throw=reject)
        for module in (qty, replenishment):
            p = patch.object(module, "frappe", self.env);p.start();self.addCleanup(p.stop)

    def test_exact_owned_canonical_link_is_live_and_never_rewrites_claim(self):
        self.assertTrue(replenishment._native_is_live(self.claim, expected_child="MRI-1"))
        self.claim.db_set.assert_not_called()
        self.env.has_permission.assert_called_once_with("Material Request", ptype="read", doc="MR-1", throw=True)

    def test_invalid_unit_mismatch_is_rejected_in_actual_liveness_path(self):
        self.doc.items = [row(uom="Box", conversion_factor=10, stock_qty=50)]
        with self.assertRaises(PlanningError): replenishment._native_is_live(self.claim)
        self.claim.db_set.assert_not_called()

    def test_cancelled_missing_or_submitted_link_does_not_follow_or_replace(self):
        for state in (None, 1, 2):
            self.env.db.get_value.return_value = state
            self.env.db.get_value.side_effect = None
            with self.subTest(state=state), self.assertRaises(PlanningError):
                replenishment._native_is_live(self.claim)
        self.env.db.sql.assert_not_called()
        self.claim.db_set.assert_not_called()

    def test_base_identity_and_child_replacement_require_review(self):
        self.claim.base_key = "forged"
        with self.assertRaises(PlanningError): replenishment._native_is_live(self.claim)
        self.claim.db_set.assert_not_called()

    def test_denied_native_read_does_not_return_a_link(self):
        self.env.has_permission.side_effect = PermissionError("denied")
        with self.assertRaises(PermissionError): replenishment._native_is_live(self.claim)
        self.env.get_doc.assert_not_called()


if __name__ == "__main__":
    unittest.main()
