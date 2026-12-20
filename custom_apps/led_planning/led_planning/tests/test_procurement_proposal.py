"""Authority, lifecycle and lineage rules of purchasing proposals, without a site."""
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal as D
import json
import unittest
from unittest.mock import MagicMock, patch

import frappe

from led_planning.engine.explosion import PlanningError
from led_planning.services import procurement_proposal as service
from led_planning.tools import rbac

NOW = datetime(2026, 12, 19, 9, 0)


class Refused(Exception):
    pass


def refuse(message="", exception=None, **kwargs):
    raise Refused(str(message))


class Doc(frappe._dict):
    """A proposal record with only the methods the service uses."""

    def is_new(self):
        return False

    def update(self, values):
        super().update(values)
        return self

    def save(self, ignore_permissions=False):
        self.saves = (self.saves or 0) + 1


def event(action, user):
    return {"action": action, "user": user, "at": str(NOW), "state": ""}


def proposal(**changes):
    part = {"key": "1", "supplier": "A", "selected": True, "eligible": True, "blocks": [], "delivery_fit": "Feasible", "excess_qty": "0",
            "deliveries": [{"order_date": "2026-12-20"}], "uom": "Nos", "evidence": {"minimum": None, "packing": None}}
    values = {"name": "LED-PP-1", "company": "C", "purchase_warehouse": "W", "item_code": "I", "state": "Pending Approval", "modified": "m1",
        "freshness": "Current", "checked_at": NOW, "required_qty": 10, "supplier": "A", "first_required_date": date(2027, 1, 4),
        "last_required_date": date(2027, 2, 8), "history_json": json.dumps([event("Handed over", "planner"), event("Submitted", "officer")]),
        "alternatives_json": json.dumps([part]), "pricing_json": json.dumps({"1": {"source_type": "Supplier Quotation", "fingerprint": {"price": [1, "Nos", 1, "SQ-1", None]}}}), "decision_json": "{}"}
    return Doc({**values, **changes})


class Service(unittest.TestCase):
    def setUp(self):
        self.user, self.order = "manager", []
        self.session = frappe._dict(user=self.user)
        self.db = MagicMock()
        self.db.sql.return_value = []
        for target, value in ((("throw",), refuse), (("session",), self.session), (("db",), self.db), (("only_for",), lambda roles: None)):
            patcher = patch.object(frappe, target[0], value)
            patcher.start()
            self.addCleanup(patcher.stop)
        for name, value in (("installed", lambda: None), ("now_datetime", lambda: NOW), ("nowdate", lambda: "2026-12-19"),
                            ("_lock", lambda *key: self.order.append("lock"))):
            patcher = patch.object(service, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def opened(self, *docs):
        """Serve the same record on every read and note row locks."""
        def read(name, modified=None, *, lock=False):
            doc = next(d for d in docs if d.name == name)
            if lock:
                self.order.append("row")
            if modified is not None and str(modified) != str(doc.modified):
                refuse("Someone changed this proposal.")
            return doc
        return patch.object(service, "_open", read)

    def approve(self, doc, changes=(), reasons=(), approved=(), replace=None, reason="ok", *, later_reasons=(), later_changes=None, authorized=lambda doc: None, busy=False):
        """`later_*` is what the protected check sees; the rest is what the long calculation saw."""
        answers, needs = [list(reasons), list(later_reasons)], [list(changes), list(changes if later_changes is None else later_changes)]

        def scope(entered, left):
            @contextmanager
            def reader(_):
                self.order.append(entered)
                yield
                self.order.append(left)
            return reader

        def protect(company, named_locks, rows):
            self.order.append("protect")
            if busy:
                refuse("Other users are saving")
            named_locks(lambda: 15)
            rows()
            return "proof"
        self.db.rollback.side_effect = lambda: self.order.append("rollback")
        self.db.sql.return_value = [(d.name,) for d in approved]
        with self.opened(doc, *approved), patch.object(frappe, "get_doc", lambda dt, name, for_update=False: next(d for d in approved if d.name == name)), \
                patch("led_planning.services.material_procurement.current_purchase_read", scope("long read", "closed")), \
                patch.object(service.guard, "protect", protect), patch.object(service.guard, "reading", scope("protected read", "closed")), \
                patch.object(service, "requirement_changes", lambda d: needs.pop(0)), patch.object(service, "linkage", lambda d: {"status": "None"}), \
                patch.object(service.sources, "changed_sources", lambda *a, **k: answers.pop(0)), \
                patch.object(service, "_named_lock", lambda *a: self.order.append("named")), patch.object(service, "_still_authorized", authorized):
            return service.decide(doc.name, "Approved", "m1", reason, replace)

    def test_approval_decides_on_protected_sources_and_writes_after_the_reader_closed(self):
        doc = proposal()
        with patch.object(service, "_save", lambda d: self.order.append("save") or d):
            result = self.approve(doc)
        self.assertEqual(result["state"], "Approved")
        self.assertEqual(self.order, ["lock", "row", "named", "long read", "closed", "protect", "lock", "named", "named", "row",
                                      "protected read", "closed", "save"])
        self.assertEqual(doc.approved_at, NOW)

    def test_anyone_involved_in_the_revision_cannot_decide(self):
        for action in ("Handed over", "Alternatives saved", "Submitted", "Revised"):
            doc = proposal(history_json=json.dumps([event(action, "manager")]))
            with self.subTest(action), self.assertRaisesRegex(Refused, "Another manager"):
                self.approve(doc)
            self.assertEqual(doc.state, "Pending Approval")

    def test_checking_the_requirement_is_not_preparation(self):
        doc = proposal(history_json=json.dumps([event("Submitted", "officer"), event("Requirement checked", "manager")]))
        self.assertEqual(self.approve(doc)["state"], "Approved")

    def test_changed_requirement_or_source_changes_nothing(self):
        for values, text in (({"changes": [{"required_date": "2027-01-04", "expected": "102", "current": "0"}]}, "102 expected, 0 now"),
                             ({"reasons": ["The supplier price changed."]}, "no longer valid")):
            doc = proposal()
            with self.assertRaisesRegex(Refused, text):
                self.approve(doc, **values)
            self.assertEqual((doc.state, doc.saves), ("Pending Approval", None))

    def test_source_changed_during_the_calculation_is_refused_before_the_save(self):
        """AC-52: the 175 second case. The long calculation accepted; the protected check sees the change."""
        for values, text in (({"later_changes": [{"required_date": "2027-01-04", "expected": "13", "current": "0"}]}, "13 expected, 0 now"),
                             ({"later_changes": [{"reason": "A newer approved forecast."}]}, "newer approved"),
                             ({"later_reasons": ["The supplier is no longer eligible."]}, "no longer eligible")):
            doc, self.order = proposal(), []
            with self.subTest(text), self.assertRaisesRegex(Refused, text):
                self.approve(doc, **values)
            self.assertEqual((doc.state, doc.saves), ("Pending Approval", None))
            self.assertEqual(self.order[-3:], ["protected read", "closed", "rollback"])

    def test_early_refusal_never_takes_the_protection(self):
        with self.assertRaises(Refused):
            self.approve(proposal(), changes=[{"reason": "Changed."}])
        self.assertNotIn("protect", self.order)

    def test_busy_sources_save_nothing(self):
        doc = proposal()
        with self.assertRaisesRegex(Refused, "Other users are saving"):
            self.approve(doc, busy=True)
        self.assertEqual((doc.state, doc.saves), ("Pending Approval", None))

    def test_revision_changed_while_the_locks_were_renewed_is_refused(self):
        doc = proposal()
        original = service._protect
        with patch.object(service, "_protect", lambda *a: (setattr(doc, "modified", "m2"), original(*a))[1]), \
                self.assertRaisesRegex(Refused, "Someone changed this proposal"):
            self.approve(doc)
        self.assertEqual((doc.state, doc.saves, self.order[-1]), ("Pending Approval", None, "rollback"))

    def test_role_withdrawn_during_the_recalculation_stops_the_decision(self):
        def withdrawn(doc):
            raise frappe.PermissionError
        doc = proposal()
        with self.assertRaises(frappe.PermissionError):
            self.approve(doc, authorized=withdrawn)
        self.assertEqual((doc.state, doc.saves), ("Pending Approval", None))

    def test_checked_time_is_the_time_of_the_sources_not_of_the_save(self):
        times = [NOW, datetime(2026, 12, 19, 9, 2)]  # Protected check, then the save.
        doc = proposal()
        with patch.object(service, "now_datetime", lambda: times.pop(0) if len(times) > 1 else times[0]):
            self.approve(doc)
        self.assertEqual((doc.checked_at, doc.approved_at), (NOW, datetime(2026, 12, 19, 9, 2)))

    def test_records_outside_the_proven_table_list_are_locked_by_name_without_waiting(self):
        part = {**json.loads(proposal().alternatives_json)[0], "uom": "Nos", "evidence": {"minimum": {"source": "R-1"}, "packing": {"source": "Item Price"}}}
        doc = proposal(alternatives_json=json.dumps([part]))
        self.approve(doc)
        queries = [(call.args[0].split("`")[1], call.args[1]) for call in self.db.sql.call_args_list if call.args[0].endswith("NOWAIT")]
        self.assertEqual(queries, [("tabSupplier", "A"), ("tabSupplier Quotation", "SQ-1"), ("tabLED Supplier Order Rule", "R-1"),
                                   ("tabLED Procurement Proposal", "LED-PP-1"), ("tabLED Procurement Proposal", ("C", "I", "W"))])
        self.assertTrue({"tabSupplier", "tabSupplier Quotation", "tabItem Price", "tabLED Supplier Order Rule"}.isdisjoint(service.guard.sources.TABLES))

    def test_order_date_must_not_have_passed(self):
        part = json.loads(proposal().alternatives_json)
        part[0]["deliveries"][0]["order_date"] = "2026-12-18"
        with self.assertRaisesRegex(Refused, "order date has passed"):
            self.approve(proposal(alternatives_json=json.dumps(part)))

    def test_overlap_needs_an_explicit_replacement(self):
        old = proposal(name="LED-PP-0", state="Approved")
        with self.assertRaisesRegex(Refused, "already covers this period: LED-PP-0"):
            self.approve(proposal(), approved=[old])
        with self.assertRaisesRegex(Refused, "Only overlapping"):
            self.approve(proposal(), replace=["LED-PP-7"])
        doc = proposal()
        self.assertEqual(self.approve(doc, approved=[old], replace=["LED-PP-0"])["superseded"], ["LED-PP-0"])
        self.assertEqual((old.state, old.closed_at, doc.state), ("Superseded", NOW, "Approved"))

    def test_a_later_period_does_not_overlap(self):
        later = proposal(name="LED-PP-0", state="Approved", first_required_date=date(2027, 2, 9), last_required_date=date(2027, 3, 1))
        self.assertEqual(self.approve(proposal(), approved=[later])["superseded"], [])

    def test_repeated_decision_returns_the_saved_result_only_to_its_author(self):
        doc = proposal()
        self.approve(doc)
        self.assertTrue(self.approve(doc)["existing"])
        with self.assertRaisesRegex(Refused, "while the proposal is Approved"):
            self.approve(doc, reason="another comment")
        self.session.user = "manager2"
        with self.assertRaisesRegex(Refused, "while the proposal is Approved"):
            self.approve(doc)

    def test_outdated_revision_is_refused_after_the_lock(self):
        doc = proposal(modified="m2")
        with self.assertRaisesRegex(Refused, "Someone changed"):
            self.approve(doc)

    def test_submission_needs_a_check_today_and_unchanged_sources(self):
        self.session.user = "officer"
        part = json.loads(proposal().alternatives_json)[0]
        decision = {"specs": [], "selected": "1", "reason": "", "ranking": {"recommended": "1"}}
        fresh = lambda changed=part, best="1": patch.object(service, "build", lambda *a: ([changed], {"1": {}}, {"recommended": best}, (changed, {})))
        doc = proposal(state="Draft", decision_json=json.dumps(decision), checked_at=datetime(2026, 12, 18, 9), pricing_json='{"1": {}}')
        patcher = patch.object(service, "forecast_changes", lambda docs: dict(replaced))
        patcher.start()
        self.addCleanup(patcher.stop)
        replaced = {doc.name: "A newer approved forecast."}
        with self.opened(doc), fresh(), self.assertRaisesRegex(Refused, "newer approved"):
            service.submit(doc.name, "m1")
        replaced.clear()
        with self.opened(doc), fresh(), self.assertRaisesRegex(Refused, "checked today"):
            service.submit(doc.name, "m1")
        doc.checked_at = NOW
        with self.opened(doc), fresh({**part, "excess_qty": "5"}), self.assertRaisesRegex(Refused, "Review the alternatives"):
            service.submit(doc.name, "m1")
        with self.opened(doc), fresh():
            service.submit(doc.name, "m1")
        self.assertEqual(doc.state, "Pending Approval")
        saved, doc.modified = doc.history_json, "m2"
        with self.opened(doc):
            self.assertEqual(service.submit(doc.name, "m1"), doc.name)
            self.assertEqual(doc.history_json, saved)
            self.session.user = "officer2"
            with self.assertRaisesRegex(Refused, "while the proposal is Pending Approval"):
                service.submit(doc.name, "m1")

    def test_reason_is_needed_when_selection_is_not_the_plain_recommendation(self):
        part = json.loads(proposal().alternatives_json)[0]
        for changed, best in (({**part, "excess_qty": "70"}, "1"), ({**part, "delivery_fit": "Not feasible"}, "1"), (part, "2")):
            decision = {"specs": [], "selected": "1", "reason": "", "ranking": {"recommended": best}}
            doc = proposal(state="Draft", decision_json=json.dumps(decision), alternatives_json=json.dumps([changed]), pricing_json='{"1": {}}')
            with self.opened(doc), patch.object(service, "build", lambda *a: ([changed], {"1": {}}, {"recommended": best}, (changed, {}))), \
                    patch.object(service, "forecast_changes", lambda docs: {}), \
                    self.assertRaisesRegex(Refused, "Enter a reason"):
                service.submit(doc.name, "m1")

    def test_only_the_submitter_withdraws(self):
        doc = proposal()
        with self.opened(doc), self.assertRaisesRegex(Refused, "Only the person who submitted"):
            service.withdraw(doc.name, "m1")

    def test_record_changes_only_inside_the_service(self):
        with self.assertRaisesRegex(Refused, "only through"):
            service.validate_record(proposal())

    def test_protected_records_load_by_name_only(self):
        """A filter lookup would say whether a hidden price matches before any permission check."""
        from led_planning.led_planning.doctype.led_procurement_proposal.led_procurement_proposal import LEDProcurementProposal
        from led_planning.led_planning.doctype.led_supplier_order_rule.led_supplier_order_rule import LEDSupplierOrderRule

        for controller in (LEDProcurementProposal, LEDSupplierOrderRule):
            for asked in ({"net_amount": [">", 1]}, [["net_amount", ">", 1]], {}, None):
                record = controller.__new__(controller)
                record.__dict__["name"] = asked
                with patch.object(frappe, "throw", refuse), patch.object(controller.__base__, "load_from_db") as load, \
                        self.subTest(controller=controller.__name__, asked=asked), self.assertRaisesRegex(Refused, "by its name"):
                    record.load_from_db()
                load.assert_not_called()
            record.__dict__["name"] = "LED-PP-1"
            with patch.object(controller.__base__, "load_from_db") as load:
                record.load_from_db()
            load.assert_called_once()

    def test_submitted_content_is_frozen(self):
        before, doc = proposal(), proposal(order_qty=99)
        fields = [frappe._dict(fieldname=f, fieldtype="Data") for f in ("state", "order_qty", "freshness")]
        doc.update({"meta": frappe._dict(fields=fields), "get_doc_before_save": lambda: before, "has_value_changed": lambda f: doc.get(f) != before.get(f)})
        self.db.get_value.return_value = "C"
        with service._write(doc), self.assertRaisesRegex(Refused, "cannot be edited"):
            service.validate_record(doc)
        doc.update({"order_qty": None, "state": "Draft", "freshness": "Changed"})
        with service._write(doc):
            service.validate_record(doc)
        doc.state = "Superseded"
        with service._write(doc), self.assertRaisesRegex(Refused, "cannot change from"):
            service.validate_record(doc)

    def test_read_needs_company_warehouse_and_role_for_drafts(self):
        allowed = {"Company": True, "Warehouse": True}
        with patch.object(frappe, "has_permission", lambda dt, *a, **k: allowed[dt]), patch.object(frappe, "get_roles", lambda user: roles):
            roles = [service.MANAGER]
            self.assertTrue(service.has_permission(proposal(), user="u"))
            self.assertFalse(service.has_permission(proposal(state="Draft"), user="u"))
            self.assertIn("!= 'Draft'", service.query_conditions("u"))
            self.assertFalse(any(service.has_permission(proposal(), right, "u") for right in ("write", "create", "delete", "share", "export", "import")))
            roles = [service.PLANNER]
            self.assertTrue(service.has_permission(proposal(state="Draft"), user="u"))
            for blocked in allowed:
                allowed[blocked] = False
                self.assertFalse(service.has_permission(proposal(), user="u"))
                allowed[blocked] = True

    def test_planned_advance_needs_percentage_and_reason(self):
        self.assertIsNone(service._advance({"percent": ""}))
        self.assertEqual(service._advance({"percent": "30", "reason": " Deposit "}), {"percent": "30", "reason": "Deposit"})
        for value in ({"percent": "0.0", "reason": "x"}, {"percent": "101", "reason": "x"}, {"percent": "30"}, {"percent": "x", "reason": "x"}):
            with self.subTest(value), self.assertRaises(Refused):
                service._advance(value)


class NewForecast(unittest.TestCase):
    """AC-19: which earlier proposals a newly approved Forecast Version makes stale."""

    def stale(self, *, version=None, others=(), run_at=NOW, rows=None, status="Approved"):
        base = {"name": "F1", "company": "C", "approved_at": datetime(2026, 12, 18), "requested_from": date(2026, 12, 20), "requested_to": date(2027, 2, 28),
                "provenance_json": json.dumps({"items": ["LAMP"]})}
        new = {**base, "name": "F2", "approved_at": datetime(2026, 12, 19, 12)}
        versions = [frappe._dict(base)] * (status == "Approved") + [frappe._dict({**new, **v}) for v in ([version] if version is not None else [])]
        run = frappe._dict(name="RUN", creation=run_at, input_json=json.dumps({"material_planning": {"from_date": "2026-12-20", "to_date": "2027-01-20"}}))
        doc = proposal(source_run="RUN", forecast_version="F1", requirement_json=json.dumps({"rows": rows if rows is not None else [
            {"finished_item": "LAMP", "demand_date": "2027-01-06"}, {"finished_item": "LAMP", "demand_date": "2027-01-20"}]}))
        with patch.object(frappe, "get_all", lambda doctype, **k: [run] if doctype == "LED MRP Run" else versions):
            return service.forecast_changes([doc]).get(doc.name)

    def test_only_a_later_approval_for_the_same_demand_makes_it_stale(self):
        self.assertIsNone(self.stale())
        self.assertIn("newer approved forecast", self.stale(version={}))
        self.assertIn("newer approved forecast", self.stale(version={"requested_from": date(2027, 1, 20)}))
        for unrelated in ({"requested_from": date(2027, 1, 21)}, {"requested_to": date(2027, 1, 5)}, {"company": "OTHER"},
                          {"provenance_json": json.dumps({"items": ["TUBE"]})}, {"approved_at": None}, {"approved_at": datetime(2026, 12, 19, 8)}):
            with self.subTest(unrelated):
                self.assertIsNone(self.stale(version=unrelated))

    def test_a_plan_made_after_the_new_approval_states_the_choice(self):
        self.assertIsNone(self.stale(version={}, run_at=datetime(2026, 12, 19, 13)))

    def test_rows_without_demand_dates_use_the_planned_period(self):
        rows = [{"finished_item": "LAMP"}]
        self.assertIn("newer approved", self.stale(version={"requested_to": date(2026, 12, 22)}, rows=rows))
        self.assertIsNone(self.stale(version={"requested_from": date(2027, 1, 21)}, rows=rows))

    def hand_over(self, forecast, others, *, approved_at=datetime(2026, 12, 19, 8)):
        """Hand over one Item of a plan on F1 calculated at NOW, beside other approved versions."""
        rows = [{"base_key": "k", "seq": 1, "required_date": "2027-01-04", "qty": "5", "release_date": "2026-12-26", "finished_item": "LAMP",
                 "demand_date": "2027-01-06", "warnings": [], "past": False, "blocked": False, "uom": "Nos", "item": "I", "warehouse": "W"}]
        versions = [frappe._dict(name=name, company="C", approved_at=approved_at, requested_from=date(2026, 12, 20), requested_to=date(2027, 2, 28),
                                 provenance_json=json.dumps({"items": [item]})) for name, item in (("F1", "LAMP"), *others)]
        run = frappe._dict(name="RUN", company="C", creation=NOW, input_json="{}", result_json="{}")
        snapshot, made = {"forecast_version": {"name": "F1"}, "material_planning": {"purchase_warehouse": "W"}}, []
        with patch.object(frappe, "get_all", lambda doctype, **k: [run] if doctype == "LED MRP Run" else versions), patch.object(frappe, "only_for", lambda r: None), \
                patch.object(frappe, "throw", refuse), patch.object(service, "installed", lambda: None), patch.object(service, "now_datetime", lambda: NOW), \
                patch.object(service, "_run", lambda name: (run, snapshot)), patch.object(service, "_current_plan", lambda r: (snapshot, {})), \
                patch.object(service, "item_rows", lambda *a: {"I": rows}), patch.object(service, "_new_draft", lambda *a: made.append(a[-1]) or {}):
            service.hand_over("RUN", ["I"], None, None, forecast)
        return made[0]

    def test_planner_must_choose_when_approved_forecasts_compete(self):
        rival = [("F2", "LAMP")]
        with self.assertRaisesRegex(Refused, "more than one approved forecast covers this demand. Confirm that this purchase uses F1"):
            self.hand_over(None, rival)
        with self.assertRaisesRegex(Refused, "This plan uses F1"):
            self.hand_over("F2", rival)
        self.assertEqual(self.hand_over("F1", rival), {"forecast_chosen": "F1", "other_forecasts": 1})
        with self.assertRaisesRegex(Refused, "newer approved forecast"):  # Naming the version cannot keep a stale plan alive.
            self.hand_over("F1", rival, approved_at=datetime(2026, 12, 19, 12))

    def test_no_choice_is_asked_without_a_conflict(self):
        for others in ([], [("F2", "TUBE")]):
            self.assertEqual(self.hand_over(None, others), {})

    def test_retired_version_is_reported(self):
        self.assertIn("no longer approved", self.stale(status="Superseded"))


class Linkage(unittest.TestCase):
    """S12 and the lineage exceptions of BR-008, BR-013 and BR-014."""

    def run_linkage(self, traces, *, status=1, rows=((1000, "k1"),), closed=None, claims=None, draft_error=None, **changes):
        claims = claims if claims is not None else [frappe._dict(name=f"C{i}", base_key=key, native_name=f"MR{i}", covered_qty=t.get("covered", qty),
            state="Active", creation=datetime(2026, 12, 20 + i)) for i, ((qty, key), t) in enumerate(zip(rows, traces))]
        doc = proposal(state="Approved", approved_at=NOW, closed_at=closed, required_qty=sum(q for q, _ in rows),
            requirement_json=json.dumps({"rows": [{"base_key": k, "qty": str(q), "required_date": "2027-01-04"} for q, k in rows]}), **changes)

        def reconcile(name, *args, **kwargs):
            trace = traces[int(name[2:])]
            if trace.get("error"):
                raise PlanningError(trace["error"])
            return trace

        def verify_draft(*args, **kwargs):
            if draft_error:
                raise PlanningError(draft_error)

        def find(doctype, **kwargs):
            return claims if doctype == "LED Replenishment Claim" else [trace.get("supplier", "A") for trace in traces]
        with patch.object(frappe, "db", MagicMock(get_value=lambda *a, **k: status)), patch.object(frappe, "get_all", find), \
                patch.object(frappe, "get_doc", lambda *a: object()), patch.object(service, "verify_request", verify_draft), \
                patch.object(service, "nowdate", lambda: "2026-12-21"), patch.object(service, "reconcile_purchase_request", reconcile):
            return service.linkage(doc)

    @staticmethod
    def trace(requested, ordered, received, **extra):
        return {"covered": requested, "received": str(received), "unconverted": str(requested - ordered),
            "supplies": [{"date": "2027-01-04", "qty": str(ordered - received)}] if ordered > received else [],
            "orders": [{"purchase_order": "PO", "detail": "r", "ordered": str(ordered), "received": str(received)}] if ordered else [], **extra}

    def test_s12_one_quantity_three_documents(self):
        result = self.run_linkage([self.trace(1000, 1000, 600)])
        self.assertEqual(result["rows"]["k1"], {"not_requested": 0, "requested": 0, "on_order": 400, "received": 600})
        self.assertEqual((sum(result["rows"]["k1"].values()), result["status"], result["received"]), (1000, "Full", 600))

    def test_partial_request_order_and_receipt(self):
        result = self.run_linkage([self.trace(800, 500, 200)])
        self.assertEqual(result["rows"]["k1"], {"not_requested": 200, "requested": 300, "on_order": 300, "received": 200})
        self.assertEqual((result["status"], result["open_requests"][0]["qty"]), ("Partial", 300))

    def test_draft_request_is_requested_only(self):
        result = self.run_linkage([self.trace(1000, 0, 0)], status=0)
        self.assertEqual(result["rows"]["k1"], {"not_requested": 0, "requested": 1000, "on_order": 0, "received": 0})

    def test_draft_with_changed_native_row_requires_review(self):
        self.assertEqual(self.run_linkage([self.trace(1000, 0, 0)], status=0, draft_error="changed")["status"], "Needs Review")

    def test_invoice_must_match_the_exact_order_and_receipt_children(self):
        orders = [{"row": "PO-ROW", "purchase_order": "PO", "ordered": D(100),
                   "receipts": [{"detail": "PR-ROW", "receipt": "PR"}]}]
        invoice = frappe._dict(name="PI", po_detail="PO-ROW", purchase_order="PO", pr_detail="PR-ROW",
                               purchase_receipt="PR", item_code="I", stock_qty=50)
        db = MagicMock(sql=lambda *a, **k: [invoice])
        with patch.object(frappe, "db", db), patch.object(frappe, "has_permission", lambda *a, **k: True):
            self.assertEqual(service._invoice_lineage(proposal(), orders), (["PI"], "50", False))
            invoice.purchase_receipt = "OTHER"
            self.assertEqual(service._invoice_lineage(proposal(), orders), ([], None, True))
        with patch.object(frappe, "db", db), patch.object(frappe, "has_permission", lambda *a, **k: not k.get("doc")):
            self.assertEqual(service._invoice_lineage(proposal(), orders), ([], None, False))

    def test_own_receipt_can_cover_demand_before_the_proposal_window(self):
        baseline = {"as_of_date": "2026-12-19", "horizon_days": 30, "available_stock": {"I": "0"},
            "supplies": [], "purchase_requests": [], "purchase_blockers": {}, "boms": {"I": None},
            "policies": {"I": {"action": "Purchase", "lead_days": 0, "stock_uom": "Nos", "quantity_precision": 0}},
            "material_planning": {"from_date": "2027-01-04", "due_soon_days": 7, "purchase_warehouse": "W"},
            "demands": [{"id": "older", "item": "I", "date": "2026-12-20", "qty": "30", "source": "Forecast:F1"},
                        {"id": "selected", "item": "I", "date": "2027-01-04", "qty": "17", "source": "Forecast:F1"}]}
        own = {"received": D(17), "on_order_supply": [], "open_requests": []}
        rows = service._replay_purchase_supply(proposal(), None, baseline, own)
        self.assertEqual([(row["required_date"], row["qty"]) for row in rows], [("2027-01-04", "17")])

    def test_cancelled_request_contributes_nothing(self):
        self.assertEqual(self.run_linkage([self.trace(1000, 1000, 0)], status=2)["status"], "None")

    def test_refused_lineage_needs_review(self):
        for trace in ({"error": "amended", "covered": 1000}, self.trace(1200, 1200, 0)):
            self.assertEqual(self.run_linkage([trace])["status"], "Needs Review")

    def test_claims_after_closing_belong_to_the_next_proposal(self):
        self.assertEqual(self.run_linkage([self.trace(1000, 1000, 0)], closed=datetime(2026, 12, 19, 12))["status"], "None")

    def test_other_supplier_is_marked(self):
        self.assertTrue(self.run_linkage([self.trace(1000, 1000, 0, supplier="B")])["other_supplier"])

    def test_document_names_need_read_permission(self):
        found = {"status": "Partial", "other_supplier": False, "requests": ["MR1"], "orders": [{"purchase_order": "PO1"}], "rows": {}}
        with patch.object(service, "linkage", lambda doc: found), patch.object(frappe, "has_permission", lambda dt, *a, **k: dt == "Purchase Order"):
            self.assertEqual(service.public_linkage(proposal())["documents"], [{"doctype": "Purchase Order", "name": "PO1"}])


class Grants(unittest.TestCase):
    def test_accepted_matrix_stays_and_new_group_is_separate(self):
        self.assertEqual(len(rbac.matrix()), 120)
        self.assertEqual(len(rbac.matrix(rbac.PROCUREMENT_TEXT)), 2)
        rows = rbac.procurement_rows()
        self.assertEqual(len(rows), 10)
        self.assertFalse(any(flags - {"read", "report"} for (dt, *_), flags in rows.items() if dt == "LED Procurement Proposal"))
        self.assertNotIn(("LED Procurement Proposal", rbac.ROLES["PP"], 1, 0), rows)
        self.assertEqual(rbac.PROCUREMENT_NATIVE, (("Purchase Order", "Accounts Manager"),))


if __name__ == "__main__":
    unittest.main()
