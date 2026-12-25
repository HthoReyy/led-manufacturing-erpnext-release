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
            for table in ("wape", "wape_week", "wape_protection"):
                self.assertIsNotNone(self.result[table][item]["PPC-WLS"])
                self.assertIsNotNone(self.result[table][item]["Seasonal Naive"])
            for method in forecasting.METHODS:
                self.assertEqual(len(self.result["residuals"][item][method]), forecasting.CALIBRATION)
        self.assertAlmostEqual(self.result["daily"]["A"].mean(), 12.86, delta=1)

    def test_calibration_errors_do_not_see_the_validation_days(self):
        end, first = 760 - forecasting.VALIDATION, date(2024, 1, 1)
        models = forecasting.train(forecasting._until(self.history, 760 - forecasting.HELD_OUT), first)
        changed = {k: np.array(v, float) for k, v in self.history.items()}
        changed["A"][end:] += 50
        self.assertEqual(forecasting._calibrate(models, self.history, first, end)[1], forecasting._calibrate(models, changed, first, end)[1])

    def test_fourteen_day_error_is_the_wape_of_weekly_reviews(self):
        """Eleven reviews seven days apart in the 84 validation days, each judged on the total of its first 14 days."""
        series = self.history["A"]
        starts = range(760 - 84, 760 - 14 + 1, 7)
        forecast = [forecasting.seasonal_naive(series[:s], 14).sum() for s in starts]
        actual = np.array([series[s:s + 14].sum() for s in starts])
        self.assertEqual(len(starts), 11)
        self.assertAlmostEqual(self.result["wape_protection"]["A"]["Seasonal Naive"], forecasting.wape(forecast, actual))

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


class SafetyStock(unittest.TestCase):
    errors = [-5, -3, 0, 2, 4, 6, 8, 10, 12, 14, 16, 18]  # twelve calibration origins

    def test_equation_5_shrinks_the_product_quantile_toward_its_group(self):
        alone = production.safety_stock("Service level", 95, self.errors, self.errors, 10, 3)
        self.assertAlmostEqual(alone["own"], 16.9)  # type 7: 16 + 0.45 x (18 - 16)
        self.assertEqual(alone["qty"], 17)
        self.assertAlmostEqual(alone["weight"], 1 / 3)  # 12 / (12 + 24)
        pooled = production.safety_stock("Service level", 95, self.errors, self.errors + [30] * 12, 10, 3)
        self.assertAlmostEqual(pooled["group"], 30)
        self.assertEqual(pooled["qty"], 26)  # 16.9 / 3 + 30 x 2 / 3 = 25.6, rounded up
        self.assertEqual(production.safety_stock("Service level", 99, self.errors, self.errors, 10, 3)["qty"], 18)  # 16 + 0.89 x 2 = 17.78

    def test_a_forecast_that_was_too_high_needs_no_safety_stock(self):
        self.assertEqual(production.safety_stock("Service level", 95, [-10] * 12, None, 10, 3)["qty"], 0)

    def test_days_of_sales_and_the_fallback(self):
        self.assertEqual(production.safety_stock("Days of sales", 95, self.errors, None, 10.4, 3)["qty"], 31)
        fallback = production.safety_stock("Service level", 95, None, None, 10.4, 3)
        self.assertEqual((fallback["qty"], fallback["method"], fallback["fallback"]), (31, "Days of sales", True))
        with self.assertRaises(ValueError):
            production.safety_stock("Service level", 100, self.errors, None, 1, 1)

    def test_seasonal_naive_errors_use_only_the_calibration_origins(self):
        series = np.tile([7.0, 7, 7, 7, 7, 0, 0], 40)  # 280 days, 35 per week
        end = len(series) - forecasting.VALIDATION
        found = forecasting.naive_residuals({"A": series}, end)["A"]
        self.assertEqual(found, [0.0] * 12)
        changed = series.copy()
        changed[end:] += 100  # the 84 validation days do not reach the calibration errors
        self.assertEqual(forecasting.naive_residuals({"A": changed}, end)["A"], found)
        self.assertEqual(max(forecasting.calibration_origins(end)) + forecasting.HORIZON, end)
        self.assertIsNone(forecasting.naive_residuals({"A": series[:150]}, 150 - forecasting.VALIDATION))

    def test_demand_pattern(self):
        self.assertEqual(forecasting.demand_pattern([10, 11, 9, 10] * 90)["pattern"], "Smooth")
        lumpy = forecasting.demand_pattern(([0] * 6 + [5]) * 30 + ([0] * 6 + [40]) * 22)
        self.assertEqual(lumpy["pattern"], "Lumpy")
        self.assertGreater(lumpy["adi"], 1.32)
        self.assertEqual(forecasting.demand_pattern([0] * 300 + [3, 4] * 12 + [0] * 41)["pattern"], "Intermittent")
        few = forecasting.demand_pattern([0] * 346 + [3] * 19)  # 19 days with orders: too few (section 3.1 of the paper)
        self.assertEqual((few["pattern"], few["adi"]), ("Unknown", None))


class Calendar(unittest.TestCase):
    def test_holidays_are_counted_in_half_open_ranges(self):
        count = forecasting.calendar([date(2027, 2, 5), date(2027, 2, 8), date(2027, 2, 8)])
        first = date(2027, 2, 5).toordinal()
        self.assertEqual((count(first, first + 1), count(first, first + 3), count(first + 1, first + 4)), (1, 1, 1))
        self.assertEqual(count(first - 30, first + 30), 2)

    def test_ppc_wls_learns_the_holidays(self):
        """Five closed days at uneven gaps, like Tet, after two weeks of stocking up. The calendar is known in advance."""
        first, days, horizon, start, closed, rush = date(2024, 1, 1), 800, 60, 30, set(), set()
        for gap in (53, 97, 71, 120, 64, 88, 110, 59, 76, 62, 67, 90):
            start += gap
            closed |= {first + DAY * (start + i) for i in range(5)}
            rush |= {first + DAY * (start - i) for i in range(1, 15)}
        demand = lambda d: 0.0 if d in closed else [14, 14, 14, 14, 14, 9, 4][d.weekday()] * (1.4 if d in rush else 1)
        series = np.array([demand(first + DAY * i) for i in range(days)])
        truth = np.array([demand(first + DAY * (days + i)) for i in range(horizon)])
        quiet = [i for i in range(horizon) if first + DAY * (days + i) in closed]
        history = {"A": series, "B": np.round(series * 0.6)}
        aware = forecasting.run(history, first, horizon, holidays=closed)["daily"]["A"]
        blind = forecasting.run(history, first, horizon)["daily"]["A"]
        self.assertEqual(len(quiet), 5)
        self.assertLess(aware[quiet].mean(), blind[quiet].mean() * 0.6)
        self.assertLess(forecasting.wape(aware, truth), forecasting.wape(blind, truth))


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


class Leveling(unittest.TestCase):
    minutes = {"A": {"M": 60}, "B": {"M": 30, "N": 10}}

    def lots(self):
        return [{"name": "A1", "item": "A", "sale_date": MONDAY + DAY * 14, "days": [(MONDAY + DAY * 7, 10)]},
                {"name": "B1", "item": "B", "sale_date": MONDAY + DAY * 21, "days": [(MONDAY + DAY * 7, 4)]}]

    def capacity(self, machine, day):
        return 480 if workday(day) else 0

    def test_excess_moves_to_earlier_working_days(self):
        lots = self.lots()  # 10 x 60 + 4 x 30 = 720 minutes on a day of 480
        short, moved = production.level(lots, self.minutes, self.capacity, MONDAY, workday)
        self.assertEqual(short, {})
        load = production.machine_load(lots, self.minutes)
        self.assertTrue(all(minutes <= 480 for minutes in load["M"].values()))
        self.assertEqual(sum(q for lot in lots for _, q in lot["days"]), 14)
        self.assertEqual(moved, {"A1": 2, "B1": 4})  # The later sales week moves first, then what is still too much.
        self.assertEqual(lots[1]["start_date"], MONDAY + DAY * 5)  # Sunday is skipped.

    def test_no_free_day_leaves_a_shortage(self):
        lots = self.lots()
        short, _ = production.level(lots, self.minutes, self.capacity, MONDAY + DAY * 7, workday)
        self.assertAlmostEqual(short["M"], 240)

    def test_work_before_the_first_possible_day_is_short(self):
        lots = self.lots()  # 720 minutes on a day that is already past, although it has 480 regular minutes
        short, _ = production.level(lots, self.minutes, self.capacity, MONDAY + DAY * 8, workday)
        self.assertAlmostEqual(short["M"], 720)

    def test_a_lot_moves_at_most_the_days_its_holding_cost_allows(self):
        lots = self.lots()  # 720 minutes on a day of 300; Saturday is two days earlier and allowed, Friday is not.
        days = {"A": {"M": 2}, "B": {"M": 2, "N": 2}}
        short, moved = production.level(lots, self.minutes, lambda m, d: 300 if workday(d) else 0, MONDAY, workday, days=days)
        self.assertTrue(all(day >= MONDAY + DAY * 5 for lot in lots for day, _ in lot["days"]))
        self.assertEqual(moved, {"A1": 5, "B1": 4})
        self.assertAlmostEqual(short["M"], 120)  # 4 x 30 + 5 x 60 on Saturday, less its 300 minutes

    def test_hours_are_short_only_where_work_is_left_at_the_end(self):
        """Machine A comes first and may not move the lot; machine B may, and its move also frees A on that day."""
        lots = [{"name": "X1", "item": "X", "sale_date": MONDAY + DAY * 14, "days": [(MONDAY + DAY * 7, 10)]}]
        minutes = {"X": {"A": 60, "B": 30}}
        capacity = lambda machine, day: ({"A": 300, "B": 150}[machine] if workday(day) else 0)
        short, moved = production.level(lots, minutes, capacity, MONDAY, workday, days={"X": {"A": 1, "B": 10}})
        self.assertEqual((short, moved), ({}, {"X1": 5}))

    def test_reach_compares_overtime_with_holding(self):
        # Overtime of one unit: 60 minutes x 120 per hour x 50% = 60. Holding per day: 36,500 x 20% / 365 = 20. So three days.
        self.assertEqual(production.reach({"A": {"M": 60}}, {"A": 36500}, {"M": 120}, 50, 20), {"A": {"M": 3}})
        self.assertEqual(production.reach({"A": {"M": 60}}, {"A": 36500}, {"M": 120}, 50, 0), {"A": {"M": None}})
        self.assertEqual(production.reach({"A": {"M": 60}}, {"A": 36500}, {"M": 120}, 0, 20), {"A": {"M": 0}})

    def test_work_of_other_plans_is_kept(self):
        lots = self.lots()
        fixed = {"M": {MONDAY + DAY * 5: 480}}
        production.level(lots, self.minutes, self.capacity, MONDAY, workday, fixed)
        self.assertNotIn(MONDAY + DAY * 5, dict(lots[1]["days"]))
        self.assertEqual(lots[1]["start_date"], MONDAY + DAY * 4)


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

    def test_buying_up_to_a_price_break(self):
        offer = {"supplier": "Chips", "rate": 2400, "lead_days": 5, "on_time": 95, "minimum": 0, "pack": 500, "breaks": [(10000, 2250), (30000, 2160)]}
        best = purchasing.compare(9300, date(2027, 1, 31), [offer], date(2027, 1, 1), 90)[0]
        self.assertEqual((best["order_qty"], best["rate"], best["amount"], best["price_break"]), (10000, 2250, 22500000, 10000))
        small = purchasing.compare(4000, date(2027, 1, 31), [offer], date(2027, 1, 1), 90)[0]
        self.assertEqual((small["order_qty"], small["rate"], small["price_break"]), (4000, 2400, None))
        self.assertEqual(purchasing.rate_for(31000, 2400, offer["breaks"]), 2160)

    def test_holding_the_extra_units_can_outweigh_the_break(self):
        offer = {"supplier": "Chips", "rate": 2400, "lead_days": 5, "on_time": 95, "minimum": 0, "pack": 0, "breaks": [(10000, 2250)]}
        # 9,380 at 2,400 = 22,512,000; 10,000 at 2,250 = 22,500,000 plus 620 extra units x 2,250 x 20% x days / 365.
        week = purchasing.compare(9380, date(2027, 1, 31), [offer], date(2027, 1, 1), 90, holding=20, hold_days=7)[0]
        self.assertEqual((week["order_qty"], week["price_break"]), (10000, 10000))
        self.assertAlmostEqual(week["holding_cost"], 620 * 2250 * 0.2 * 7 / 365)
        month = purchasing.compare(9380, date(2027, 1, 31), [offer], date(2027, 1, 1), 90, holding=20, hold_days=30)[0]
        self.assertEqual((month["order_qty"], month["price_break"], month["holding_cost"]), (9380, None, 0))

    def test_safety_stock_of_materials(self):
        lots = [{"name": "1", "item": "FG", "qty": 10, "start_date": date(2027, 1, 12)}]
        low = purchasing.requirements(lots, self.boms, {"RM": 30}, 2, safety={"RM": 50})[0]
        self.assertEqual((low["gross"], low["from_stock"], low["safety"], low["net"]), (50, 0, 20, 70))
        high = purchasing.requirements(lots, self.boms, {"RM": 80}, 2, safety={"RM": 50})[0]
        self.assertEqual((high["from_stock"], high["net"]), (30, 20))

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

    def test_overtime_keeps_the_legal_limits(self):
        """Half of the regular hours a day and 40 hours a month on one machine (Labour Code 2019, article 107)."""
        lot = [{"name": "L0", "item": "A", "qty": 400, "days": [(MONDAY, 400)], "end_date": MONDAY, "sale_date": MONDAY + DAY * 60}]
        result = capacity.simulate(lot, self.routes, {"M1": self.machines["M1"]}, MONDAY, overtime=6)
        overtime = {day: max(0.0, minutes - 8 * 60) / 60 for day, minutes in result["used"]["M1"].items()}
        self.assertAlmostEqual(max(overtime.values()), 4)  # 6 asked, 4 allowed for an 8-hour day
        self.assertAlmostEqual(sum(h for d, h in overtime.items() if d.month == 1), 40)  # ten days, then regular hours only
        self.assertAlmostEqual(sum(h for d, h in overtime.items() if d.month == 2), 16)  # a new month allows overtime again
        self.assertEqual(result["finish"]["L0"], date(2027, 2, 5))

    def test_sub_assemblies_run_at_the_same_time(self):
        machines = {name: {"type": name, "hours": 8, "rate": 1, "off": set()} for name in ("Module", "Driver", "Final")}
        steps = [{"operation": "Module", "machine": "Module", "minutes": 48}, {"operation": "Driver", "machine": "Driver", "minutes": 48},
                 {"operation": "Final", "machine": "Final", "minutes": 48}]
        lot = [{"name": "L0", "item": "A", "qty": 10, "days": [(MONDAY, 10)], "end_date": MONDAY, "sale_date": MONDAY + DAY * 7}]
        parallel = [{**steps[0], "after": []}, {**steps[1], "after": []}, {**steps[2], "after": [0, 1]}]
        self.assertEqual(capacity.simulate(lot, {"A": parallel}, machines, MONDAY)["finish"]["L0"], MONDAY)
        late = [{**steps[0], "after": []}, {**steps[1], "after": []}, {**steps[2], "after": [0, 1]}]
        machines["Driver"]["hours"] = 4  # The assembly waits for the slower sub-assembly.
        self.assertEqual(capacity.simulate(lot, {"A": late}, machines, MONDAY)["finish"]["L0"], MONDAY + DAY)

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
        self.assertEqual(result["causes"], {"price": 168.0, "usage": 107.0, "loss": 0, "operation": 30, "overtime": 90})
        self.assertAlmostEqual(sum(result["causes"].values()), result["difference"])
        self.assertEqual(result["standard"], 2500)

    def test_standard(self):
        self.assertEqual(costing.standard([(2, 100)], [(30, 60)]), {"material": 200, "operation": 30, "total": 230})

    def test_lost_units_are_their_own_cause(self):
        # 98 good units, 2 lost: the materials and time of 100 units at standard, nothing else.
        result = costing.explain(98, {"X": (2, 100.0)}, {"X": (200, 100.0)}, 50, 5000, 0, lost=2)
        self.assertEqual(result["causes"], {"price": 0, "usage": 0, "loss": 500, "operation": 0, "overtime": 0})
        self.assertAlmostEqual(result["difference"], 500)
        mixed = costing.explain(98, {"X": (2, 100.0)}, {"X": (204, 110.0)}, 50, 5200, 75, lost=2)
        self.assertAlmostEqual(sum(mixed["causes"].values()), mixed["difference"])
        self.assertAlmostEqual(mixed["causes"]["usage"], 400)


if __name__ == "__main__":
    unittest.main()


class DemoData(unittest.TestCase):
    """US5: the synthetic history has Tet, project orders, and is the same for the same seed."""

    @classmethod
    def setUpClass(cls):
        import json
        from pathlib import Path

        from led_planning.demo import synthetic_demand
        data = json.loads((Path(__file__).resolve().parents[1] / "demo/master_data.json").read_text())
        cls.make = staticmethod(lambda seed=20270101, months=18: synthetic_demand.generate("2025-01-01", months, seed, data["tet"], sorted(data["holidays"])))
        cls.found = cls.make()

    def per_day(self, prefix, days):
        rows = [r["quantity"] for r in self.found["rows"] if r["item_code"].startswith(prefix) and date.fromisoformat(r["demand_date"]) in days]
        return sum(rows) / len(days)

    def test_same_seed_same_data(self):
        self.assertEqual(self.make(), self.found)
        self.assertNotEqual(self.make(1), self.found)

    def test_a_longer_history_begins_with_the_same_days(self):
        """The demo data may be loaded until the end of 2027; the days before do not change with the length."""
        longer = self.make(months=24)["rows"]
        self.assertEqual(longer[:len(self.found["rows"])], self.found["rows"])

    def test_tet_is_quiet_and_the_weeks_before_are_busy(self):
        tet = date(2026, 2, 17)
        around = lambda first, last: {tet + DAY * i for i in range(first, last + 1)}
        normal = self.per_day("LED-DOWNLIGHT", around(-35, -22))
        self.assertGreater(self.per_day("LED-DOWNLIGHT", around(-21, -8)), normal * 1.15)
        self.assertLess(self.per_day("LED-DOWNLIGHT", around(-3, 5)), normal * 0.1)

    def test_project_orders_come_on_few_days(self):
        days = [r["quantity"] for r in self.found["rows"] if r["item_code"] == "LED-INDUSTRIAL-CUSTOM"]
        self.assertGreater(days.count(0) / len(days), 0.7)
        self.assertEqual(forecasting.demand_pattern(np.array(days, float))["pattern"], "Lumpy")
