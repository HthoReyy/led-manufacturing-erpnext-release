"""Rules of the planning engine. Run: python -m unittest led_planning.tests.test_engine"""
import unittest
from datetime import date, timedelta

import numpy as np
from scipy.optimize import minimize

from led_planning.engine import capacity, costing, forecasting, production, purchasing
from led_planning.engine.reconciliation import S, ppc_wls, variance_weights

DAY = timedelta(days=1)
MONDAY = date(2027, 1, 4)


def workday(day):
    return day.weekday() < 6


class Reconciliation(unittest.TestCase):
    def setUp(self):
        random = np.random.default_rng(7)
        self.base = random.uniform(5, 15, 28)
        self.y = np.concatenate([S[:7] @ self.base * random.uniform(1.1, 1.5, 7), self.base])
        self.w = random.uniform(1, 50, 35)

    def test_nodes_are_one_two_four_and_twenty_eight(self):
        self.assertEqual(S.shape, (35, 28))
        self.assertEqual(S.sum(axis=1).tolist(), [28] + [14] * 2 + [7] * 4 + [1] * 28)

    def test_matches_an_independent_solver(self):
        for delta in (0, .025, .05, .10):
            result = ppc_wls(self.y, self.w, self.base, delta, 14)
            self.assertFalse(result["fallback"])
            cost = lambda b: float(((S @ b - self.y) ** 2 / self.w).sum())
            volume = self.base[:14].sum()
            other = minimize(cost, self.base, bounds=[(0, None)] * 28, method="SLSQP", options={"maxiter": 2000, "ftol": 1e-13}, constraints=[
                {"type": "ineq", "fun": lambda b: b[:14].sum() - (1 - delta) * volume},
                {"type": "ineq", "fun": lambda b: (1 + delta) * volume - b[:14].sum()}])
            self.assertLessEqual(cost(result["daily"]), cost(other.x) * (1 + 1e-4))
            self.assertAlmostEqual(result["protected"], (1 + delta) * volume, places=4)
            self.assertGreaterEqual(result["daily"].min(), 0)

    def test_lower_bound_and_zero_baseline(self):
        low = ppc_wls(np.concatenate([S[:7] @ self.base * .4, self.base]), self.w, self.base, .05, 14)
        self.assertEqual(low["active_bound"], "lower")
        zero = ppc_wls(self.y, self.w, np.zeros(28), .05, 14, scale=20)
        self.assertLessEqual(zero["protected"], 1 + 1e-6)

    def test_invalid_numbers_return_the_daily_path(self):
        broken = self.y.copy()
        broken[0] = np.nan
        result = ppc_wls(broken, self.w, self.base)
        self.assertTrue(result["fallback"])
        np.testing.assert_allclose(result["daily"], self.base)

    def test_variance_has_a_floor(self):
        self.assertGreater(variance_weights(np.ones((12, 35))).min(), 0)


class Forecast(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        random = np.random.default_rng(3)
        weekly = np.tile([14, 14, 14, 14, 14, 10, 10], 120)[:760]
        cls.history = {"A": weekly + random.integers(-1, 2, 760), "B": random.poisson(4, 760) * (random.random(760) < .4)}
        cls.result = forecasting.run(cls.history, date(2024, 1, 1), 60)

    def test_horizon_sign_and_errors(self):
        for item in "AB":
            self.assertEqual(len(self.result["daily"][item]), 60)
            self.assertGreaterEqual(min(self.result["daily"][item]), 0)
            self.assertEqual(self.result["notes"][item]["fallback_blocks"], 0)
            self.assertIsNotNone(self.result["wape"][item]["PPC-WLS"])
        self.assertAlmostEqual(self.result["daily"]["A"].mean(), 12.86, delta=1)

    def test_same_input_gives_same_result(self):
        again = forecasting.run(self.history, date(2024, 1, 1), 60)
        np.testing.assert_array_equal(again["daily"]["A"], self.result["daily"]["A"])

    def test_training_does_not_see_later_days(self):
        changed = {k: np.array(v, float) for k, v in self.history.items()}
        end = 760 - forecasting.HELD_OUT
        changed["A"][end:] += 50
        for before, after in zip(forecasting.train(forecasting._until(self.history, end), date(2024, 1, 1)).values(),
                                 forecasting.train(forecasting._until(changed, end), date(2024, 1, 1)).values()):
            self.assertEqual(before.model_to_string(), after.model_to_string())

    def test_seasonal_naive_repeats_the_last_week(self):
        result = forecasting.run({"A": [1, 2, 3, 4, 5, 6, 7]}, date(2024, 1, 1), 9, "Seasonal Naive")
        self.assertEqual(result["daily"]["A"].tolist(), [1, 2, 3, 4, 5, 6, 7, 1, 2])

    def test_short_history_and_other_methods_are_refused(self):
        with self.assertRaisesRegex(forecasting.ForecastError, "Use Seasonal Naive"):
            forecasting.run({"A": [1] * 100}, date(2024, 1, 1), 28)
        with self.assertRaises(forecasting.ForecastError):
            forecasting.run({"A": [1] * 700}, date(2024, 1, 1), 28, "WLS")


class Production(unittest.TestCase):
    def test_total_is_demand_plus_safety_minus_opening(self):
        demand = [(MONDAY + DAY * i, 1000 / 91) for i in range(91)]
        lots = production.plan_lots(demand, 100, 40, 2, workday)
        self.assertEqual(sum(l["qty"] for l in lots), 940)
        for lot in lots:
            self.assertEqual(sum(q for _, q in lot["days"]), lot["qty"])
            self.assertLess(lot["end_date"] + DAY * 2, lot["sale_date"])
            self.assertTrue(all(workday(day) for day, _ in lot["days"]))
        stock = production.projected_stock(demand, 100, {l["sale_date"]: l["qty"] for l in lots})
        self.assertGreaterEqual(min(q for _, q in stock), 39.9)
        self.assertAlmostEqual(stock[-1][1], 40, delta=1)

    def test_enough_stock_needs_no_lot(self):
        self.assertEqual(production.plan_lots([(MONDAY, 5)], 100, 0, 0, workday), [])

    def test_holiday_week_moves_the_lot_earlier(self):
        closed = lambda day: workday(day) and not date(2026, 12, 20) <= day <= date(2027, 1, 3)
        lot = production.plan_lots([(MONDAY, 5)], 0, 0, 0, closed)[0]
        self.assertEqual((lot["start_date"], lot["end_date"]), (date(2026, 12, 15), date(2026, 12, 19)))

    def test_lots_before_holidays_start_earlier_and_never_share_a_day(self):
        closed = lambda day: workday(day) and not date(2027, 2, 5) <= day <= date(2027, 2, 10)
        lots = production.plan_lots([(MONDAY + DAY * i, 20) for i in range(70)], 0, 0, 2, closed)
        for lot, following in zip(lots, lots[1:]):
            self.assertLess(lot["end_date"], following["start_date"])
        self.assertTrue(all(len(lot["days"]) >= production.MIN_DAYS for lot in lots))


class Purchasing(unittest.TestCase):
    boms = {"FG": {"name": "B1", "output_qty": "1", "components": [{"item": "SFG", "stock_qty": "1"}, {"item": "RM", "stock_qty": "2"}]},
            "SFG": {"name": "B2", "output_qty": "1", "components": [{"item": "RM", "stock_qty": "3"}]}, "RM": None}

    def test_levels_stock_and_month_are_combined(self):
        lots = [{"name": "1", "item": "FG", "qty": 10, "start_date": date(2027, 1, 12)}, {"name": "2", "item": "FG", "qty": 10, "start_date": date(2027, 1, 19)},
                {"name": "3", "item": "FG", "qty": 4, "start_date": date(2027, 2, 9)}]
        rows = purchasing.requirements(lots, self.boms, {"RM": 30, "FG": 99}, 2)
        self.assertEqual([(r["required_by"], r["gross"], r["net"]) for r in rows], [(date(2027, 1, 10), 100, 70), (date(2027, 2, 7), 20, 20)])

    def offers(self, **changes):
        cheap = {"supplier": "Cheap", "rate": 10, "lead_days": 20, "on_time": 96, "minimum": 0, "pack": 0}
        fast = {"supplier": "Fast", "rate": 12, "lead_days": 5, "on_time": 98, "minimum": 0, "pack": 0}
        return [{**cheap, **changes}, fast]

    def test_cheapest_supplier_in_time_wins(self):
        today, need = date(2027, 1, 1), date(2027, 1, 31)
        self.assertEqual(purchasing.compare(100, need, self.offers(), today, 90)[0]["supplier"], "Cheap")
        self.assertEqual(purchasing.compare(100, date(2027, 1, 10), self.offers(), today, 90)[0]["supplier"], "Fast")
        self.assertEqual(purchasing.compare(100, need, self.offers(on_time=60), today, 90)[0]["supplier"], "Fast")
        self.assertEqual(purchasing.compare(100, need, self.offers(minimum=1000), today, 90)[0]["supplier"], "Fast")

    def test_nobody_in_time_takes_the_earliest(self):
        best = purchasing.compare(100, date(2027, 1, 3), self.offers(), date(2027, 1, 1), 90)[0]
        self.assertEqual((best["supplier"], best["late_days"], best["reason"]), ("Fast", 3, "Late"))

    def test_minimum_and_pack(self):
        self.assertEqual(purchasing.order_quantity(101, 0, 50), 150)
        self.assertEqual(purchasing.order_quantity(10, 40, 25), 50)


class Capacity(unittest.TestCase):
    machines = {"M1": {"type": "T", "hours": 8, "rate": 60, "off": set()}, "M2": {"type": "T", "hours": 8, "rate": 60, "off": set()}}
    routes = {"A": [{"operation": "Cut", "machine": "M1", "minutes": 48}]}

    def lots(self, count=3):
        rows = []
        for i in range(count):
            first = MONDAY + DAY * 7 * i
            rows.append({"name": f"L{i}", "item": "A", "qty": 40, "days": [(first + DAY * d, 8) for d in range(5)], "end_date": first + DAY * 4, "sale_date": first + DAY * 7})
        return rows

    def outcome(self, events=(), alternate=False, overtime=0):
        result = capacity.simulate(self.lots(), self.routes, self.machines, MONDAY, events, alternate, overtime)
        return capacity.assess(result, self.lots(), {}, {}, {}, 1, self.machines, 50, MONDAY)

    def stop(self, days):
        return [{"kind": "Breakdown", "machine": "M1", "from": MONDAY, "to": MONDAY + DAY * (days - 1)}]

    def test_plan_without_events_is_on_time(self):
        self.assertEqual(self.outcome()["late_lots"], 0)

    def test_breakdown_delays_and_the_other_machine_saves(self):
        self.assertGreater(self.outcome(self.stop(7))["max_delay"], 0)
        self.assertEqual(self.outcome(self.stop(7), alternate=True)["late_lots"], 0)

    def test_overtime_is_used_only_when_needed_and_costs_the_premium(self):
        self.assertEqual(self.outcome(overtime=2)["overtime_hours"], 0)
        plain, extra = self.outcome(self.stop(7)), self.outcome(self.stop(7), overtime=2)
        self.assertLess(extra["total_delay"], plain["total_delay"])
        self.assertAlmostEqual(extra["extra_cost"], extra["overtime_hours"] * 30)

    def test_next_step_waits_for_the_previous_step(self):
        machines = {**self.machines, "P": {"type": "Pack", "hours": 1, "rate": 1, "off": set()}}
        routes = {"A": [*self.routes["A"], {"operation": "Pack", "machine": "P", "minutes": 15}]}
        result = capacity.simulate(self.lots(1), routes, machines, MONDAY)
        self.assertEqual(result["finish"]["L0"], MONDAY + DAY * 9)  # 4 a day for 40 units.

    def test_staff_shortage_reduces_hours(self):
        event = [{"kind": "Staff shortage", "machine": "", "from": MONDAY, "to": MONDAY + DAY * 30, "loss": 50}]
        self.assertEqual([r["delay"] for r in self.outcome(event)["lots"]], [3, 4, 5])  # 5 a day instead of 10, so each lot pushes the next.

    def test_days_without_stock(self):
        demand = {"A": [(MONDAY + DAY * (7 + i), 40 / 7) for i in range(21)]}
        for events, days in (([], 0), (self.stop(14), 5)):
            result = capacity.simulate(self.lots(), self.routes, self.machines, MONDAY, events)
            found = capacity.assess(result, self.lots(), demand, {"A": 1}, {}, 1, self.machines, 50, MONDAY)["shortages"]
            self.assertEqual(bool(found), bool(days))
            if days:
                self.assertEqual((found[0]["item"], found[0]["from"]), ("A", MONDAY + DAY * 7))

    def test_recommendation_prefers_no_delay_then_cost(self):
        row = lambda missed, delay, cost: {"missed_lots": missed, "total_delay": delay, "extra_cost": cost}
        self.assertEqual(capacity.recommend({"none": row(0, 0, 0), "alternate": row(0, 0, 0), "overtime": row(0, 0, 5), "both": row(0, 0, 0)}), "none")
        self.assertEqual(capacity.recommend({"none": row(1, 9, 0), "alternate": row(0, 3, 0), "overtime": row(0, 0, 50), "both": row(0, 0, 20)}), "both")


class Costing(unittest.TestCase):
    def test_causes_add_up(self):
        result = costing.explain(10, {"X": (2, 100.0)}, {"X": (21, 108.0), "Y": (1, 7.0)}, 50, 530, 90)
        self.assertEqual(result["causes"], {"price": 168.0, "usage": 107.0, "operation": 30, "overtime": 90})
        self.assertAlmostEqual(sum(result["causes"].values()), result["difference"])
        self.assertEqual(result["standard"], 2500)

    def test_standard(self):
        self.assertEqual(costing.standard([(2, 100)], [(30, 60)]), {"material": 200, "operation": 30, "total": 230})


if __name__ == "__main__":
    unittest.main()
