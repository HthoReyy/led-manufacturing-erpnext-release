"""Precedence, validity, Company scope and limits of native evidence, without a site."""
from datetime import date, timedelta
from decimal import Decimal as D
import unittest
from unittest.mock import MagicMock, patch

import frappe

from led_planning.adapters import payment_sources as payments, procurement_sources as sources

TODAY, LATER = date(2026, 12, 21), date(2027, 1, 16)


class Refused(Exception):
    pass


def refuse(message="", exception=None, **kwargs):
    raise Refused(str(message))


def price(**changes):
    return {"source_type": "Supplier Quotation", "source_name": "SQ-1", "source_row": "r1", "uom": "Nos", "conversion_factor": D(1), "unit_price": D(2400),
        "currency": "VND", "eligible_currency": True, "valid_to": None, "quoted_qty": D(2000), "lead_days": 9, "expected_delivery": None, "tax_rate": D("0.1"),
        "charges": D(0), "tax_status": "From quotation", **changes}


def item_price(**changes):
    return price(source_type="Item Price", source_name="IP-1", source_row=None, quoted_qty=None, tax_rate=None, packing_unit=None, **changes)


class Evidence(unittest.TestCase):
    def facts(self, options, *, rule=None, blocks=(), item=None, **call):
        base = frappe._dict(item or {"stock_uom": "Nos", "lead_time_days": 14, "min_order_qty": 0})
        with patch.object(frappe, "db", MagicMock(get_value=lambda *a, **k: base)), patch.object(sources, "supplier_blocks", lambda *a, **k: (list(blocks), [])), \
                patch.object(sources, "price_options", lambda *a, **k: list(options)), patch.object(sources, "order_rule", lambda *a, **k: rule), \
                patch.object(sources, "payment_terms", lambda *a, **k: None):
            return sources.supplier_evidence("C", "I", "S", [TODAY, LATER], **call)

    def test_quotation_comes_before_item_price_and_keeps_its_packing(self):
        facts = self.facts([price(), {**item_price(), "unit_price": D(2000), "packing_unit": 500}])
        self.assertEqual((facts["price"]["source_name"], facts["lead"]["days"], facts["packing"]["qty"]), ("SQ-1", 9, 500))

    def test_missing_lead_time_falls_back_visibly(self):
        facts = self.facts([price(lead_days=None)])
        self.assertEqual((facts["lead"]["days"], facts["lead"]["fallback"]), (14, True))
        facts = self.facts([price(lead_days=None)], item={"stock_uom": "Nos", "lead_time_days": 0, "min_order_qty": 0})
        self.assertIsNone(facts["lead"])
        self.assertIsNone(sources.receipt_date(facts, TODAY))

    def test_later_of_two_stated_delivery_dates(self):
        facts = self.facts([price(expected_delivery=date(2027, 1, 5))])
        self.assertEqual(sources.receipt_date(facts, TODAY), date(2027, 1, 5))
        self.assertEqual(sources.receipt_date(facts, date(2027, 1, 10)), date(2027, 1, 19))

    def test_several_prices_in_one_quotation_need_a_choice(self):
        facts = self.facts([price(), price(source_row="r2", unit_price=D(2300))])
        self.assertTrue(facts["needs_choice"] and facts["blocks"])
        self.assertFalse(self.facts([price(), price(source_row="r2")])["needs_choice"])

    def test_missing_and_foreign_prices_are_not_eligible(self):
        self.assertIn("No valid supplier price", self.facts([])["blocks"][0])
        self.assertIn("another currency", self.facts([price(eligible_currency=False, currency="USD")])["blocks"][0])

    def test_unconfirmed_conditions_are_named(self):
        self.assertEqual(self.facts([price()])["notices"], ["Minimum not confirmed.", "Packing not confirmed."])
        rule = frappe._dict(name="R", minimum_qty=500, packing_multiple=100, valid_upto=None)
        facts = self.facts([price()], rule=rule)
        self.assertEqual((facts["minimum"]["qty"], facts["packing"]["qty"], facts["notices"]), (500, 100, []))

    def test_quotation_validity_covers_the_last_order_date(self):
        heads = [frappe._dict(name="OLD", valid_till=LATER - timedelta(days=1), currency="VND", base_net_total=0)]
        with patch.object(frappe, "get_list", lambda *a, **k: heads):
            self.assertEqual(sources._quotation_prices("C", "I", "S", "VND", LATER, internal=False), [])

    def test_item_price_validity_window(self):
        rows = [frappe._dict(name=n, uom="Nos", price_list_rate=1, currency="VND", valid_from=a, valid_upto=b, lead_time_days=0, packing_unit=0) for n, a, b in
                (("ok", None, None), ("late", LATER, None), ("ended", None, TODAY))]
        with patch.object(frappe, "get_list", lambda *a, **k: rows), patch.object(frappe, "db", MagicMock(get_value=lambda *a, **k: "Nos")):
            self.assertEqual([p["source_name"] for p in sources._item_prices("I", "S", "VND", TODAY, LATER, internal=False)], ["ok"])

    def test_order_rule_is_selected_inside_the_company(self):
        seen = {}

        def find(doctype, **query):
            seen.update(query["filters"])
            return []
        with patch.object(frappe, "get_list", find):
            sources.order_rule("C", "S", "I", "Nos", TODAY, LATER)
        self.assertEqual((seen["company"], seen["supplier"], seen["uom"], seen["disabled"]), ("C", "S", "Nos", 0))

    def test_tax_only_from_proportional_rows(self):
        row = lambda kind, amount, **extra: frappe._dict(charge_type=kind, amount=amount, add_deduct_tax="Add", category="Total", **extra)
        self.assertEqual(sources._tax([row("On Net Total", 100)], D(1000), False)["tax_rate"], D("0.1"))
        for rows, template in (([], False), ([row("Actual", 50)], False), ([row("On Net Total", 100)], True)):
            self.assertIsNone(sources._tax(rows, D(1000), template)["tax_rate"])

    def test_changed_source_gives_fixed_reasons_without_values(self):
        saved = {"fingerprint": sources.fingerprint(self.facts([price()])), "source_type": "Supplier Quotation"}
        now = self.facts([price(unit_price=D(9999), lead_days=12)])
        with patch.object(sources, "supplier_evidence", lambda *a, **k: now), patch.object(sources, "supplier_blocks", lambda *a, **k: (["Held"], [])):
            reasons = sources.changed_sources(saved, "C", "I", "S", [TODAY])
        self.assertEqual(len(reasons), 3)
        self.assertFalse(any(text in " ".join(reasons) for text in ("9999", "2400", "12", "Held", "SQ-1")))


class Payments(unittest.TestCase):
    def test_order_tax_share(self):
        rows = [frappe._dict(charge_type="On Net Total", category="Total")]
        self.assertEqual(payments._tax_share(rows, D(1000), D(1100), False), D("0.1"))
        self.assertEqual(payments._tax_share([], D(1000), D(1000), False), 0)
        self.assertIsNone(payments._tax_share([frappe._dict(charge_type="Actual", category="Total")], D(1000), D(1050), False))
        self.assertIsNone(payments._tax_share(rows, D(1000), D(1100), True))

    def test_limits_refuse_instead_of_cutting(self):
        with patch.object(frappe, "throw", refuse), self.assertRaisesRegex(Refused, "No partial total"):
            payments._limit("purchase orders", range(1001))
        self.assertEqual(len(payments._limit("purchase orders", range(1000))), 1000)

    def rights(self, role_rights, restrictions, roles=(), prices=False):
        with patch.object(payments, "get_role_permissions", lambda meta, user: role_rights), patch.object(payments, "get_user_permissions", lambda user: restrictions), \
                patch.object(frappe, "get_meta", lambda dt: dt), patch.object(frappe, "get_roles", lambda user: list(roles)), \
                patch.object(payments.proposals, "sees_prices", lambda user: prices):
            return payments.category_rights("u")

    def test_category_rights_are_withheld_as_a_whole(self):
        self.assertEqual(set(self.rights({"read": 1}, {}, prices=True).values()), {True})
        self.assertEqual(self.rights({"read": 1}, {}), {"projected": False, "committed": True, "payable": True, "paid": True})
        self.assertTrue(self.rights({"read": 0}, {}, roles=["Accounts User"])["projected"])
        self.assertTrue(self.rights({"read": 1}, {"Company": ["C"]})["paid"])
        for restriction in ("Warehouse", "Supplier", "Cost Center"):
            self.assertEqual(set(self.rights({"read": 1}, {restriction: ["x"]}, prices=True).values()), {False})
        self.assertFalse(self.rights({"read": 0, "if_owner": {"read": 1}}, {})["paid"])

    def pay(self, heads, lines):
        answers = iter((heads, lines))
        with patch.object(payments, "_sql", lambda *a: next(answers)):
            return payments.read_payments("C", "VND", None, {"PI-1"}, TODAY, TODAY)

    @staticmethod
    def head(**changes):
        return frappe._dict({"name": "PE-1", "supplier": "S", "posting_date": TODAY, "payment_type": "Pay", "paid": 95, "currency": "VND", **changes})

    @staticmethod
    def line(amount, name="PI-1", kind="Purchase Invoice", advance=None):
        return frappe._dict(parent="PE-1", reference_doctype=kind, reference_name=name, allocated_amount=amount,
            advance_voucher_type=advance and "Purchase Order", advance_voucher_no=advance)

    def test_deduction_is_a_settlement_not_cash(self):
        paid, loose, other, unresolved, _ = self.pay([self.head()], [self.line(100)])
        self.assertEqual((paid[0]["amount"], other[0]["amount"], loose, unresolved), (95, 5, [], []))
        paid, _, other, unresolved, _ = self.pay([self.head()], [self.line(60), self.line(40, "PI-2")])
        self.assertEqual((paid, other, [row["amount"] for row in unresolved]), ([], [], [5, 95]))
        self.assertEqual(unresolved[1]["excluded_from"], "paid")

    def test_money_without_a_reference_is_listed(self):
        paid, loose, *_ = self.pay([self.head(paid=100)], [self.line(70, advance="PO-1")])
        self.assertEqual((paid[0]["advance_order"], loose[0]["amount"], loose[0]["reason"]), ("PO-1", 30, "No document reference"))
        paid, loose, *_ = self.pay([self.head(paid=100)], [self.line(100, "JV", "Journal Entry")])
        self.assertEqual((paid, loose[0]["amount"]), ([], 100))

    def test_refund_and_foreign_currency_are_separate(self):
        paid, _, _, unresolved, foreign = self.pay([self.head(payment_type="Receive"), self.head(name="PE-2", currency="USD")], [])
        self.assertEqual((paid, len(unresolved), foreign[0]["document"]), ([], 1, "PE-2"))

    def test_native_terms_without_a_basis_have_no_date(self):
        net = {"payment_term": "T", "invoice_portion": 50, "due_date_based_on": "Day(s) after invoice date", "credit_days": 30, "credit_months": 0}
        with patch.object(frappe, "has_permission", lambda *a, **k: True):
            rows = payments.native_schedule([net, {**net, "due_date_based_on": None}], TODAY, D("100.01"))
        self.assertEqual(rows, [(date(2027, 1, 20), D("50.01")), (None, D("50.00"))])


if __name__ == "__main__":
    unittest.main()
