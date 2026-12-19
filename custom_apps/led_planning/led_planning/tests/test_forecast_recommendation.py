"""Feature 004 recommendation rules across retained Evaluation responses."""
from copy import deepcopy
from datetime import date, timedelta
from decimal import Decimal
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from led_planning.engine import forecast_evaluation as engine, operational_forecast
from led_planning.engine.forecast_recommendation import POLICY, derive_recommendation
from led_planning.engine.historical_dataset import START, days, digest
from led_planning.engine.operational_forecast import ForecastFailure, METHODS, RECONCILED
from led_planning.services import forecast_evaluation as service

WEEKDAY = "weekday_mean"
SEASONAL = "seasonal_naive"
DEFAULT_METHODS = (WEEKDAY, SEASONAL)


def reject(message, *_):
    raise ValueError(message)


class RetainedEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.records = {}
        self.readable = True
        self.first = START + timedelta(days=330)
        self.history_items = ["A", "B"]
        self.target = {"A": (10, 0), "B": (8, 2)}
        self.projections = {}
        self.failure = None
        self.daily = {}
        self.end = self.first + timedelta(days=4)
        self.now = "2026-12-18"
        env = SimpleNamespace(
            _=str, throw=reject, utils=SimpleNamespace(nowdate=lambda: self.now),
            parse_json=lambda v: json.loads(v) if isinstance(v, str) else v,
            has_permission=lambda *a: True,
            db=SimpleNamespace(get_value=self.existing),
            get_doc=lambda doctype, name: self.records[name],
        )
        for context in (
            patch.object(service, "frappe", env),
            patch.object(service, "role"),
            patch.object(service, "require_read", self.require_read),
            patch.object(service, "insert", self.insert),
            patch.object(service.historical_demand, "read", self.read_history),
        ):
            context.start()
            self.addCleanup(context.stop)

    def require_read(self, doctype, name):
        self.assertEqual(doctype, service.EVALUATION)
        if not self.readable:
            raise PermissionError(name)

    def existing(self, doctype, where):
        self.assertEqual(doctype, service.EVALUATION)
        return next((doc.name for doc in self.records.values() if doc.fingerprint == where["fingerprint"]), None)

    def insert(self, doctype, values, action):
        self.assertEqual((doctype, action), (service.EVALUATION, "evaluate"))
        doc = SimpleNamespace(name=f"E{len(self.records) + 1}", **values)
        self.records[doc.name] = doc
        return doc

    def actual(self, item, day):
        paired_day = (day - self.first).days % 2
        return self.target[item][paired_day]

    def read_history(self, company, items, end, dataset, purpose, *, lock):
        self.assertEqual((company, dataset, purpose, lock), ("C", "D", "evaluation", True))
        return {
            "rows": [{"item_code": item, "demand_date": str(day), "quantity": str(self.actual(item, day))}
                     for item in items for day in days(START, end) if (item, day) not in self.daily],
            "coverage_end": str(end), "manifest_sha256": "manifest", "prefix_sha256": "on-date-prefix",
            "scope": {"company": company, "items": items},
            "stock_uom_by_item": {item: "Nos" if item == "A" else "Box" for item in items},
        }

    def project(self, past, origin, end, method, **settings):
        if self.failure == (origin, method):
            raise ForecastFailure("METHOD_FAILED", item="B", block_origin=str(origin))
        self.assertTrue(all(row["demand_date"] <= str(origin) for row in past))
        rows = []
        for due in days(origin + timedelta(days=1), end):
            for item in sorted({r["item_code"] for r in past}):
                idx = (due - self.first).days % 2
                quantity = self.projections.get((item, method), self.target[item])[idx]
                rows.append({"item_code": item, "forecast_origin": str(origin), "forecast_date": str(due),
                             "forecast_qty": str(quantity), "method": method,
                             "horizon": (end - origin).days,
                             "projection_kind": "reconciled" if method in RECONCILED else "direct"})
        return {"rows": rows}

    def evaluate(self, methods=DEFAULT_METHODS, *, items=("A",), target_days=2, gap=0, end=None, real_engine=False):
        end = self.end if end is None else end
        args = ("C", list(items), str(self.first), str(end), None, list(methods), None, "D")
        kwargs = dict(period_mode="profile", target_days=target_days, gap_days=gap)
        if real_engine:
            return service.run(*args, **kwargs)
        with patch.object(engine, "generate_projection", self.project):
            return service.run(*args, **kwargs)

    def fetch(self, result):
        return result["recommendation"]["items"]["A"]

    def test_each_supported_method_wins_and_reordering_reuses_original_evidence(self):
        for method in sorted(METHODS):
            with self.subTest(method=method):
                self.records.clear()
                self.projections = {("A", candidate): (11, 2) for candidate in METHODS}
                self.projections["A", method] = (10, 0)
                result = self.evaluate(sorted(METHODS))
                self.assertEqual(self.fetch(result)["winner"], method)
                self.assertEqual(self.fetch(result)["common_periods"], 2)
                self.assertEqual(self.fetch(result)["pairs"], 4)
                self.assertEqual(result["recommendation"]["policy"], POLICY)
                self.assertEqual(result["excluded_periods"][0]["reason"], "PARTIAL_TARGET")
                doc = self.records[result["name"]]
                original = (doc.fingerprint, doc.result_json)
                reordered = self.evaluate(sorted(METHODS, reverse=True))
                self.assertTrue(reordered["reused"])
                self.assertEqual(reordered["recommendation"], result["recommendation"])
                self.assertEqual(service.recommendation_for(doc), result["recommendation"])
                self.assertEqual((doc.fingerprint, doc.result_json), original)

    def test_common_pair_metrics_ac02_and_rmse_tie(self):
        self.projections = {("A", WEEKDAY): (8, 2), ("A", SEASONAL): (10, 4)}
        choice = self.fetch(self.evaluate())
        self.assertEqual((choice["winner"], choice["metric"], choice["tie_break"]), (WEEKDAY, "wape", "rmse"))
        self.assertEqual({k: Decimal(v) for k, v in choice["scores"][WEEKDAY].items()},
                         {"wape": 40, "mae": 2, "rmse": 2, "bias": 0})
        competitor = choice["scores"][SEASONAL]
        self.assertEqual([Decimal(competitor[k]) for k in ("wape", "mae", "bias")], [40, 2, 2])
        self.assertAlmostEqual(float(competitor["rmse"]), 8**0.5)

    def test_zero_actual_uses_mae_and_all_zero_tie_is_lexical(self):
        self.target["A"] = (0, 0)
        self.projections["A", SEASONAL] = (2, 0)
        choice = self.fetch(self.evaluate())
        self.assertEqual((choice["winner"], choice["metric"], Decimal(choice["score"])), (WEEKDAY, "mae", 0))
        self.assertTrue(all(scores["wape"] is None for scores in choice["scores"].values()))
        self.records.clear()
        self.projections.clear()
        choice = self.fetch(self.evaluate())
        self.assertEqual((choice["winner"], choice["tie_break"]), (SEASONAL, "method_id"))

    def test_absolute_signed_bias_and_half_even_ranking(self):
        self.target["A"] = (10, 10)
        self.projections = {("A", WEEKDAY): (9, 11), ("A", SEASONAL): (11, 11)}
        choice = self.fetch(self.evaluate())
        self.assertEqual((choice["winner"], choice["tie_break"]), (WEEKDAY, "absolute_bias"))
        self.records.clear()
        self.projections["A", WEEKDAY] = (9, 9)
        choice = self.fetch(self.evaluate())
        self.assertEqual((choice["winner"], choice["tie_break"]), (SEASONAL, "method_id"))
        self.assertEqual(Decimal(choice["scores"][WEEKDAY]["bias"]), -1)
        self.assertEqual(Decimal(choice["scores"][SEASONAL]["bias"]), 1)
        self.records.clear()
        self.target["A"] = (100, 100)
        self.projections = {("A", WEEKDAY): ("101.00000000", "101.00000000"),
                            ("A", SEASONAL): ("101.000000005", "101.000000005")}
        choice = self.fetch(self.evaluate())
        self.assertEqual((choice["winner"], choice["tie_break"]), (SEASONAL, "method_id"))
        self.records.clear()
        self.projections["A", SEASONAL] = ("101.0000000051", "101.0000000051")
        choice = self.fetch(self.evaluate())
        self.assertEqual((choice["winner"], choice["tie_break"]), (WEEKDAY, None))

    def test_failed_period_excluded_for_all_without_recovering_healthy_pairs(self):
        failed = self.first + timedelta(days=1)
        self.failure = (failed, "ppc_wls")
        self.projections["A", WEEKDAY] = (11, 2)
        result = self.evaluate([WEEKDAY, SEASONAL, "ppc_wls"], end=self.first + timedelta(days=5), items=("A", "B"))
        self.assertEqual(result["valid_period_count"], 2)
        self.assertEqual(result["excluded_periods"][0]["origin"], str(failed))
        for choice in result["recommendation"]["items"].values():
            self.assertEqual(choice["pairs"], 4)
            self.assertEqual(choice["excluded_methods"], {"ppc_wls": "METHOD_FAILED"})
            self.assertNotIn("ppc_wls", choice["scores"])
        self.records.clear()
        choice = self.fetch(self.evaluate([WEEKDAY, "ppc_wls"]))
        self.assertEqual((choice["status"], choice["winner"]), ("insufficient_evidence", None))
        self.assertEqual(choice["reason"], "INSUFFICIENT_COMMON_PERIODS")

    def test_nonconverged_ppc_is_excluded_by_the_operational_evaluator(self):
        solver = operational_forecast.ppc_wls
        invocations = 0

        def fail_one_block(*args, **kwargs):
            nonlocal invocations
            invocations += 1
            result = solver(*args, **kwargs)
            if invocations == 2:
                return {**result, "fallback": False, "solver_status": "iteration_limit"}
            return result

        with patch.object(operational_forecast, "ppc_wls", fail_one_block):
            result = self.evaluate([WEEKDAY, SEASONAL, "ppc_wls"],
                                   end=self.first + timedelta(days=5), real_engine=True)
        self.assertEqual(invocations, 3)
        self.assertEqual(result["valid_period_count"], 2)
        self.assertEqual([(p["method"], p["reason"]) for p in result["excluded_periods"]],
                         [("ppc_wls", "METHOD_FAILED")])
        self.assertEqual(self.fetch(result)["excluded_methods"], {"ppc_wls": "METHOD_FAILED"})
        self.assertEqual(self.fetch(result)["pairs"], 4)

    def test_invalid_retained_predictions_excluded_and_missing_targets_refused(self):
        result = self.evaluate([WEEKDAY, SEASONAL, "ppc_wls"])
        doc = self.records[result["name"]]
        saved = json.loads(doc.result_json)
        for change in ({"forecast_qty": "Infinity"}, {"forecast_qty": "-1"},
                       {"method": "wls"}, {"phase": "fallback"}):
            with self.subTest(change=change):
                record = deepcopy(saved)
                next(r for r in record["detail"] if r["requested_method"] == "ppc_wls").update(change)
                choice = derive_recommendation(record, doc.fingerprint)["items"]["A"]
                self.assertEqual(choice["excluded_methods"], {"ppc_wls": "METHOD_FAILED"})
                self.assertEqual(choice["pairs"], 4)
        record = deepcopy(saved)
        record["detail"].pop()
        self.assertEqual(derive_recommendation(record, doc.fingerprint)["items"]["A"]["status"], "unavailable")
        record = deepcopy(saved)
        record["detail"][0]["actual"] = "999"
        self.assertEqual(derive_recommendation(record, doc.fingerprint)["items"]["A"]["status"], "unavailable")
        self.assertEqual(derive_recommendation(saved, "not-verified")["items"]["A"]["status"], "unavailable")

    def test_insufficient_fixtures_and_no_stored_evaluation_on_empty(self):
        self.assertEqual(self.fetch(self.evaluate([WEEKDAY]))["reason"], "INSUFFICIENT_ELIGIBLE_METHODS")
        self.assertEqual(self.fetch(self.evaluate(end=self.first+timedelta(days=1)))["reason"],
                         "INSUFFICIENT_COMMON_PERIODS")
        self.first = START + timedelta(days=7)
        self.end = self.first + timedelta(days=3)
        before = len(self.records)
        result = self.evaluate([WEEKDAY, "ols"], real_engine=True)
        self.assertEqual((result["status"], self.fetch(result)["reason"]), ("NO_VALID_PERIOD", "NO_VALID_PERIOD"))
        self.assertEqual(len(self.records), before)
        self.assertTrue(all(p["reason"] == "INSUFFICIENT_HISTORY" for p in result["excluded_periods"]))
        self.daily["A", self.first] = None
        result = self.evaluate(end=self.first+timedelta(days=1))
        self.assertEqual(result["excluded_periods"][0]["reason"], "UNVERIFIED_TARGET")

    def test_divergent_and_unanimous_item_results_without_pooled_winner(self):
        self.projections = {("A", WEEKDAY): (10, 0), ("A", SEASONAL): (9, 1),
                            ("B", WEEKDAY): (8, 3), ("B", SEASONAL): (8, 2)}
        result = self.evaluate(items=("B", "A"))
        choices = result["recommendation"]["items"]
        self.assertEqual({item: choice["winner"] for item, choice in choices.items()}, {"A": WEEKDAY, "B": SEASONAL})
        self.assertEqual(set(result["recommendation"]), {"policy", "digest", "items"})
        self.assertEqual(result["compatible_uom_metrics"], {method: {} for method in DEFAULT_METHODS})
        self.records.clear()
        self.projections["B", SEASONAL] = (8, 4)
        choices = self.evaluate(items=("B", "A"))["recommendation"]["items"]
        self.assertEqual({choice["winner"] for choice in choices.values()}, {WEEKDAY})

    def test_exact_profile_lead_tail_and_old_fixed_fingerprint_reuse(self):
        result = self.evaluate(target_days=45, gap=16, end=self.first+timedelta(days=92), real_engine=True)
        self.assertEqual(result["provenance"]["lead_profiles"], [[17, 45]])
        self.assertEqual(result["provenance"]["horizon"], 61)
        self.assertEqual([period["origin"] for period in result["periods"]],
                         [str(self.first-timedelta(days=17)), str(self.first+timedelta(days=28))])
        self.assertEqual((self.fetch(result)["common_periods"], self.fetch(result)["pairs"]), (2, 90))
        self.assertEqual([p["reason"] for p in result["excluded_periods"]], ["PARTIAL_TARGET"])
        profile = self.evaluate(target_days=28, end=self.first+timedelta(days=55), real_engine=True)
        args = ("C", ["A"], str(self.first), str(self.first+timedelta(days=55)),
                28, list(DEFAULT_METHODS), None, "D")
        old = service.run(*args)
        self.assertEqual(old["name"], profile["name"])
        self.assertTrue(old["reused"])

    def test_profile_scope_bounds_auth_paging_and_historical_modes(self):
        params = (str(self.first), str(self.first+timedelta(days=40)), None, None, None)
        scope = service.evaluation_scope(*params, "365", period_mode="profile", target_days="1")
        self.assertEqual(scope[2:], (1, 365))
        for length, gap in ((2, 365), (0, 0), (True, 0), ("02", 0), (2, "01"), (2, 1.0),
                            (2, service.UNSPECIFIED_GAP)):
            with self.subTest(length=length, gap=gap), self.assertRaisesRegex(ValueError, "INVALID_SCOPE"):
                service.evaluation_scope(*params, gap, period_mode="profile", target_days=length)
        for params in (
            ("20261217", "2026-12-18", None, None, None),
            ("2026-12-17", "2026-12-19", None, None, None),
            ("2026-12-17", "2026-12-18", 31, None, None),
            ("2026-12-17", "2026-12-18", None, "2026-12", None),
        ):
            with self.assertRaisesRegex(ValueError, "INVALID_SCOPE"):
                service.evaluation_scope(*params, 0, period_mode="profile", target_days=2)
        self.assertEqual(service.evaluation_scope(None, None, None, "2026-11", None, 14),
                         (date(2026, 11, 1), date(2026, 11, 30), None, 14))
        for n in (28, 31, 90):
            self.assertEqual(service.evaluation_scope("2026-01-01", "2026-09-20", n, None, None, 0)[2:], (n, 0))
        result = self.evaluate(target_days=366, end=self.first+timedelta(days=365), real_engine=True)
        origin = result["periods"][0]["origin"]
        args = (result["name"], "A", WEEKDAY, origin)
        with self.assertRaisesRegex(ValueError, "INVALID_SCOPE"):
            service.series_for(*args)
        chunks = [service.series_for(*args, page=str(i)) for i in range(5)]
        self.assertEqual([len(chunk["rows"]) for chunk in chunks], [90, 90, 90, 90, 6])
        self.assertEqual([chunk["has_more"] for chunk in chunks], [True, True, True, True, False])
        self.assertTrue(all(chunk["total"] == 366 for chunk in chunks))
        self.assertEqual([r["forecast_date"] for page in chunks for r in page["rows"]],
                         [str(day) for day in days(self.first, self.first+timedelta(days=365))])
        for bad in (-1, 5, True, "01", "2.0"):
            with self.assertRaisesRegex(ValueError, "INVALID_SCOPE"):
                service.series_for(*args, page=bad)
        self.readable = False
        with self.assertRaises(PermissionError):
            service.series_for(*args, page=0)
        with self.assertRaises(PermissionError):
            service.recommendation_for(self.records[result["name"]])

    def test_mixed_month_cohort_preserves_distinct_lead_profiles(self):
        self.first = date(2025, 1, 1)
        with patch.object(engine, "generate_projection", self.project):
            result = service.run("C", ["A"], None, None, None, list(DEFAULT_METHODS), None, "D",
                                 start_month="2025-01", end_month="2025-02", gap_days=16)
        self.assertEqual(result["provenance"]["lead_profiles"], [[17, 28], [17, 31]])
        self.assertEqual(self.fetch(result)["pairs"], 59)
        self.assertEqual(self.fetch(result)["status"], "recommended")
        doc = self.records[result["name"]]
        record = json.loads(doc.result_json)
        record["summary"]["provenance"]["period_mode"] = "fixed"
        new_fingerprint = digest(record["summary"]["provenance"])
        self.assertEqual(derive_recommendation(record, new_fingerprint)["items"]["A"]["status"], "unavailable")


if __name__ == "__main__":
    unittest.main()
