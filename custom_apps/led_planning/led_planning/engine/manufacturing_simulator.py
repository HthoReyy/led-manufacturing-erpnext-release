"""Deterministic, non-posting LED manufacturing rolling-horizon simulator.

This module intentionally models a bounded and explainable planning policy, not
ERPNext postings or a factory-wide optimizer.  It keeps actual inventory,
future purchase receipts, component allocations, WIP and workstation minutes
in one state object so a unit cannot be allocated twice across rolling runs.
"""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_CEILING
from math import sqrt

from led_planning.engine.forecasting import forecast, reconciled_forecast, validate_daily


EPSILON = Decimal("0.0000001")


def _d(value):
    return Decimal(str(value or 0))


def _day(value):
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def _stringify(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _stringify(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_stringify(item) for item in value]
    return value


def scenario_definitions(master):
    """Prespecified, deterministic S1--S4 scenario parameters.

    Values intentionally modify only the frozen experiment state.  They do
    not read or post ERPNext transactions after the master snapshot is taken.
    """
    boms, items = master["boms"], master["items"]
    manufactured = [name for name, bom in boms.items() if bom]
    leaves = [name for name, bom in boms.items() if bom is None]
    driver = "DRIVER-ASSEMBLY-STANDARD" if "DRIVER-ASSEMBLY-STANDARD" in boms else next(iter(manufactured))
    driver_components = [line["item"] for line in (boms.get(driver) or {}).get("components", [])]
    critical = driver_components[0] if driver_components else (leaves[0] if leaves else None)
    # Covers the prespecified purchase-lead bridge in S1; it is deliberately
    # reduced only in S2/S3 so the scenarios isolate different stressors.
    moderate = {item: "600" for item in leaves}
    moderate.update({item: "50" for item in manufactured if items.get(item, {}).get("category") == "SFG"})
    moderate.update({item: "20" for item in items if items.get(item, {}).get("category") == "FG"})
    low_driver = dict(moderate)
    for item in driver_components:
        low_driver[item] = "2"
    bottleneck = master.get("bottleneck_workstation", master["primary_workstation"])
    disruption = dict(moderate)
    if critical:
        disruption[critical] = "50"
    return {
        "S1_normal": {"label": "Normal operations", "opening_inventory": moderate,
                      "capacity_multiplier": "1.0", "purchase_delay_by_item": {}},
        "S2_material_shortage": {"label": "Reduced common driver-component opening inventory", "opening_inventory": low_driver,
                                  "capacity_multiplier": "1.0", "purchase_delay_by_item": {}},
        "S3_procurement_disruption": {"label": "Five-day delay for the prespecified critical driver component", "opening_inventory": disruption,
                                       "capacity_multiplier": "1.0", "purchase_delay_by_item": ({critical: 5} if critical else {})},
        "S4_capacity_bottleneck": {"label": "Documented bottleneck-workstation capacity at 10 percent", "opening_inventory": moderate,
                                   "capacity_multiplier": "1.0", "purchase_delay_by_item": {}, "capacity_multiplier_by_workstation": {bottleneck: "0.10"}},
    }


class ManufacturingSimulator:
    """One isolated simulation state; constructed afresh for every method/run."""

    def __init__(self, master, scenario, start_date):
        self.master = master
        self.scenario = scenario
        self.current = _day(start_date)
        self.boms = master["boms"]
        self.items = master["items"]
        self.manufacturing = master["manufacturing"]
        self.capacities = master["capacities"]
        self.primary_workstation = master["primary_workstation"]
        base_inventory = scenario.get("opening_inventory", master.get("inventory", {}))
        self.on_hand = defaultdict(Decimal, {item: _d(qty) for item, qty in base_inventory.items()})
        self.forecast_reservations = defaultdict(Decimal)
        self.purchases, self.jobs, self.commits = [], {}, {}
        self.backlog = defaultdict(Decimal)
        self.capacity_reserved = defaultdict(Decimal)
        self.capacity_used = defaultdict(Decimal)
        self.next_id = 1
        self.daily_log, self.shortages = [], []
        self.urgent_actions = 0
        self.plan_changes = 0
        self.inventory_total = defaultdict(Decimal)
        self.inventory_days = 0
        self.unmet_by_item = defaultdict(Decimal)
        self.actual_demand_by_item = defaultdict(Decimal)
        self.served_by_item = defaultdict(Decimal)
        self.backlog_unit_days = Decimal(0)
        self.forecast_errors, self.protection_errors = [], []
        self.forecast_errors_by_item = defaultdict(list)
        self.protection_errors_by_item = defaultdict(list)

    def _id(self, prefix):
        value = f"{prefix}-{self.next_id:05d}"
        self.next_id += 1
        return value

    def _category(self, item):
        return self.items.get(item, {}).get("category", "RM")

    def _lead(self, item, kind):
        configured = int(self.items.get(item, {}).get("lead_time_days", 0) or 0)
        if configured > 0:
            return configured
        # An unconfigured fixture lead time cannot mean same-day physical
        # manufacture/procurement in an experiment; this is an explicit
        # deterministic assumption stored in the master snapshot.
        return 2 if kind == "purchase" else 1

    def _capacity_for(self, station, day):
        configured = _d(self.capacities.get(station, {}).get("daily_minutes", 0))
        factor = _d(self.scenario.get("capacity_multiplier", "1"))
        factor *= _d(self.scenario.get("capacity_multiplier_by_workstation", {}).get(station, "1"))
        return configured * factor

    def _reserve_capacity(self, station, minutes, earliest):
        remaining, segments, cursor = _d(minutes), [], _day(earliest)
        if remaining <= EPSILON:
            return segments
        for _ in range(730):
            capacity = self._capacity_for(station, cursor)
            free = max(Decimal(0), capacity - self.capacity_reserved[(station, cursor)])
            if free > EPSILON:
                used = min(free, remaining)
                self.capacity_reserved[(station, cursor)] += used
                segments.append((cursor, used))
                remaining -= used
                if remaining <= EPSILON:
                    return segments
            cursor += timedelta(days=1)
        raise ValueError(f"No finite capacity schedule found for {station}")

    def _purchase(self, item, qty, need_date, parent_job):
        delay = int(self.scenario.get("purchase_delay_by_item", {}).get(item, 0) or 0)
        receipt = self.current + timedelta(days=self._lead(item, "purchase") + delay)
        if receipt > need_date:
            self.urgent_actions += 1
        purchase = {"id": self._id("PO"), "item": item, "qty": _d(qty), "receipt_date": receipt,
                    "need_date": need_date, "parent_job": parent_job, "received": False,
                    "late": receipt > need_date, "source": "simulated_purchase"}
        self.purchases.append(purchase)
        return receipt

    def _ensure_component(self, item, qty, need_date, parent):
        """Reserve present stock or create exactly one future supply for a job."""
        qty = _d(qty)
        available = max(Decimal(0), self.on_hand[item])
        used = min(available, qty)
        if used:
            self.on_hand[item] -= used
            parent["component_ready"][item] += used
        remaining = qty - used
        if remaining <= EPSILON:
            return self.current
        if self.boms.get(item) is None:
            return self._purchase(item, remaining, need_date, parent["id"])
        child = self._make_job(item, remaining, need_date, parent["id"])
        return child["planned_completion"]

    def _make_job(self, item, qty, required_date, parent_job=None, reason="forecast"):
        qty, required_date = _d(qty), _day(required_date)
        bom = self.boms.get(item)
        if not bom:
            raise ValueError(f"Cannot manufacture leaf item {item}")
        config = self.manufacturing.get(item, {})
        station = config.get("workstation") or self.primary_workstation
        minutes_per_unit = _d(config.get("minutes_per_unit", "30"))
        job = {"id": self._id("JOB"), "item": item, "qty": qty, "required_date": required_date,
               "parent_job": parent_job, "reason": reason, "component_ready": defaultdict(Decimal),
               "components": {}, "started": False, "status": "Planned", "segments": [],
               "actual_start": None, "actual_completion": None, "remaining_minutes": qty * minutes_per_unit}
        self.jobs[job["id"]] = job
        material_ready = self.current
        for line in bom["components"]:
            component_qty = qty * _d(line["stock_qty"]) / _d(bom["output_qty"])
            component_qty *= Decimal(1) + _d(line.get("loss_percent", 0)) / 100
            job["components"][line["item"]] = component_qty
            ready = self._ensure_component(line["item"], component_qty, required_date, job)
            material_ready = max(material_ready, ready)
        earliest = max(self.current + timedelta(days=self._lead(item, "manufacture")), material_ready + timedelta(days=1))
        job["workstation"] = station
        job["segments"] = self._reserve_capacity(station, job["remaining_minutes"], earliest)
        job["planned_start"] = job["segments"][0][0]
        job["planned_completion"] = job["segments"][-1][0]
        if job["planned_completion"] > required_date:
            self.urgent_actions += 1
        return job

    def _plan_forecast_quantity(self, item, due, qty):
        key = (item, due)
        commit = self.commits.get(key)
        if commit is None:
            commit = {"item": item, "due": due, "planned_qty": Decimal(0), "reserved_fg": Decimal(0), "job_ids": []}
            self.commits[key] = commit
        if qty <= commit["planned_qty"] + EPSILON:
            if qty + EPSILON < commit["planned_qty"]:
                self.plan_changes += 1  # reductions are recorded, never cancelled/reused implicitly.
            return
        additional = qty - commit["planned_qty"]
        available = max(Decimal(0), self.on_hand[item])
        reserved = min(available, additional)
        if reserved:
            self.on_hand[item] -= reserved
            self.forecast_reservations[(item, due)] += reserved
            commit["reserved_fg"] += reserved
        remaining = additional - reserved
        if remaining > EPSILON:
            job = self._make_job(item, remaining, due, reason="forecast")
            commit["job_ids"].append(job["id"])
        commit["planned_qty"] += additional

    def plan(self, origin, predictions):
        self.current = _day(origin)
        for row in predictions:
            item, due, qty = row["item_code"], _day(row["forecast_date"]), _d(row["forecast_qty"])
            if qty > EPSILON:
                self._plan_forecast_quantity(item, due, qty.quantize(Decimal("1"), rounding=ROUND_CEILING))
        # Backlog is known only after demand is revealed.  Plan the uncovered
        # portion at the next weekly replan; jobs already open count once.
        for item, amount in sorted(self.backlog.items()):
            if amount <= EPSILON or self.boms.get(item) is None:
                continue
            open_backlog = sum(job["qty"] for job in self.jobs.values()
                               if job["item"] == item and job["reason"] == "backlog" and job["status"] != "Completed")
            if amount > open_backlog + EPSILON:
                self._make_job(item, amount - open_backlog, self.current, reason="backlog")

    def _receive_purchases(self, day):
        received = []
        for purchase in self.purchases:
            if not purchase["received"] and purchase["receipt_date"] <= day:
                purchase["received"] = True
                target = self.jobs.get(purchase["parent_job"])
                if target and target["status"] != "Completed":
                    target["component_ready"][purchase["item"]] += purchase["qty"]
                else:
                    self.on_hand[purchase["item"]] += purchase["qty"]
                received.append(purchase["id"])
        return received

    def _run_jobs(self, day):
        completed, blocked = [], []
        for job in sorted(self.jobs.values(), key=lambda value: value["id"]):
            if job["status"] == "Completed":
                continue
            segments = [minutes for segment_day, minutes in job["segments"] if segment_day == day]
            if not segments:
                continue
            if not job["started"]:
                missing = {item: needed - job["component_ready"].get(item, Decimal(0))
                           for item, needed in job["components"].items()
                           if job["component_ready"].get(item, Decimal(0)) + EPSILON < needed}
                if missing:
                    job["status"] = "Waiting for Material"
                    for item, quantity in missing.items():
                        self.shortages.append({"date": day, "item": item, "qty": quantity, "job": job["id"]})
                    blocked.append(job["id"])
                    continue
                job["started"] = True
                job["status"] = "In Process"
                job["actual_start"] = day
                for item, needed in job["components"].items():
                    job["component_ready"][item] -= needed  # consume once at operation start
            processed = min(sum(segments, Decimal(0)), job["remaining_minutes"])
            job["remaining_minutes"] -= processed
            self.capacity_used[(job["workstation"], day)] += processed
            if job["remaining_minutes"] <= EPSILON:
                job["status"] = "Completed"
                job["actual_completion"] = day
                parent = self.jobs.get(job["parent_job"])
                if parent and parent["status"] != "Completed":
                    parent["component_ready"][job["item"]] += job["qty"]
                else:
                    self.on_hand[job["item"]] += job["qty"]
                completed.append(job["id"])
        return completed, blocked

    def _release_forecast_reservations(self, day):
        for (item, due), quantity in list(self.forecast_reservations.items()):
            if due <= day and quantity:
                self.on_hand[item] += quantity
                self.forecast_reservations[(item, due)] = Decimal(0)

    def _fulfill(self, day, actual_by_item):
        self._release_forecast_reservations(day)
        served, unmet = {}, {}
        for item, actual in actual_by_item.items():
            actual = _d(actual)
            self.actual_demand_by_item[item] += actual
            prior_backlog = self.backlog[item]
            self.backlog[item] += actual
            quantity = min(max(Decimal(0), self.on_hand[item]), self.backlog[item])
            self.on_hand[item] -= quantity
            self.backlog[item] -= quantity
            self.served_by_item[item] += quantity
            served[item] = quantity
            unmet[item] = self.backlog[item]
            # Count new demand not served on its reveal date.  Backlog carried
            # from earlier dates belongs in backlog_unit_days, not repeatedly
            # in the finished-goods unmet-demand numerator.
            self.unmet_by_item[item] += max(Decimal(0), self.backlog[item] - prior_backlog)
        self.backlog_unit_days += sum(self.backlog.values(), Decimal(0))
        return served, unmet

    def _check_invariants(self, day):
        negative = {item: value for item, value in self.on_hand.items() if value < -EPSILON}
        if negative:
            raise AssertionError(f"negative inventory on {day}: {negative}")
        for job in self.jobs.values():
            if job["status"] == "Completed" and job["actual_completion"] < job["actual_start"]:
                raise AssertionError(f"completion before start for {job['id']}")
        for (station, capacity_day), used in self.capacity_used.items():
            if used > self._capacity_for(station, capacity_day) + EPSILON:
                raise AssertionError(f"capacity exceeded at {station} {capacity_day}")

    def advance(self, day, actual_by_item):
        self.current = _day(day)
        receipts = self._receive_purchases(day)
        completed, blocked = self._run_jobs(day)
        served, unmet = self._fulfill(day, actual_by_item)
        for item, quantity in self.on_hand.items():
            self.inventory_total[self._category(item)] += quantity
        self.inventory_days += 1
        self._check_invariants(day)
        self.daily_log.append({"date": day, "receipts": receipts, "completed_jobs": completed, "blocked_jobs": blocked,
                               "served": served, "backlog": dict(self.backlog), "inventory": dict(self.on_hand)})

    def result(self, method, scenario_name, origins):
        on_time, late = Decimal(0), Decimal(0)
        for job in self.jobs.values():
            if job["parent_job"] is None and job["status"] == "Completed":
                if job["actual_completion"] <= job["required_date"]:
                    on_time += job["qty"]
                else:
                    late += job["qty"]
        total_completed = on_time + late
        capacity_rows = []
        for (station, capacity_day), reserved in sorted(self.capacity_reserved.items(), key=lambda row: (row[0][0], row[0][1])):
            capacity = self._capacity_for(station, capacity_day)
            capacity_rows.append({"workstation": station, "date": capacity_day, "available_minutes": capacity,
                                  "reserved_minutes": reserved, "used_minutes": self.capacity_used[(station, capacity_day)]})
        forecast_abs = sum((abs(prediction - actual) for prediction, actual in self.forecast_errors), Decimal(0))
        actual_total = sum((actual for _, actual in self.forecast_errors), Decimal(0))
        mse = sum(((prediction - actual) ** 2 for prediction, actual in self.forecast_errors), Decimal(0)) / len(self.forecast_errors) if self.forecast_errors else Decimal(0)
        protection = sum(self.protection_errors, Decimal(0)) / len(self.protection_errors) if self.protection_errors else Decimal(0)
        by_item = {}
        for item, pairs in self.forecast_errors_by_item.items():
            absolute = sum((abs(prediction - actual) for prediction, actual in pairs), Decimal(0))
            total = sum((actual for _, actual in pairs), Decimal(0))
            item_mse = sum(((prediction - actual) ** 2 for prediction, actual in pairs), Decimal(0)) / len(pairs)
            protection_pairs = self.protection_errors_by_item[item]
            by_item[item] = {"observations": len(pairs), "mae": absolute / len(pairs),
                             "rmse": Decimal(str(sqrt(float(item_mse)))), "wape": absolute / total if total else Decimal(0),
                             "protection_period_mae": sum(protection_pairs, Decimal(0)) / len(protection_pairs) if protection_pairs else Decimal(0)}
        by_category = {category: total / self.inventory_days for category, total in self.inventory_total.items()} if self.inventory_days else {}
        shortage_by_item = defaultdict(Decimal)
        for row in self.shortages:
            shortage_by_item[row["item"]] += row["qty"]
        capacity_by_station = {}
        for station in sorted(self.capacities):
            # Measure the simulated operating window, including idle days;
            # future reserved segments are not observed production time.
            days = [row["date"] for row in self.daily_log]
            available = sum((self._capacity_for(station, day) for day in days), Decimal(0))
            used = sum((self.capacity_used[(station, day)] for day in days), Decimal(0))
            capacity_by_station[station] = {"available_minutes": available, "used_minutes": used,
                                             "utilization": used / available if available else Decimal(0)}
        return _stringify({"method": method, "scenario": scenario_name, "origins": [str(origin) for origin in origins],
                           "forecast_metrics": {"observations": len(self.forecast_errors),
                                                "mae": forecast_abs / len(self.forecast_errors) if self.forecast_errors else Decimal(0),
                                                "rmse": Decimal(str(sqrt(float(mse)))),
                                                "wape": forecast_abs / actual_total if actual_total else Decimal(0),
                                                "temporal_coherence_error": None,
                                                "temporal_coherence_note": "Not measured from daily-only forecast rows; hierarchy tests validate constructed aggregates separately.",
                                                "protection_period_mae": protection, "by_item": by_item},
                           "manufacturing_metrics": {"raw_material_shortage_by_item": {item: value for item, value in shortage_by_item.items() if self._category(item) == "RM"},
                                                       "subassembly_shortage_units": sum((qty for item, qty in shortage_by_item.items() if self._category(item) == "SFG"), Decimal(0)),
                                                       "finished_goods_unmet_by_item": dict(self.backlog),
                                                       "unmet_on_reveal_by_item": dict(self.unmet_by_item),
                                                       "actual_demand_by_item": dict(self.actual_demand_by_item),
                                                       "served_finished_goods_by_item": dict(self.served_by_item),
                                                       "average_inventory_by_category": by_category,
                                                       "on_time_finished_goods_completion_rate": on_time / total_completed if total_completed else Decimal(0),
                                                       "late_production_qty": late,
                                                       "backlog_unit_days": self.backlog_unit_days,
                                                       "urgent_replenishment_count": self.urgent_actions,
                                                       "production_schedule_changes": self.plan_changes,
                                                       "capacity_utilization_by_workstation": capacity_by_station},
                           "capacity": capacity_rows,
                           "material_shortages": self.shortages,
                           "purchases": self.purchases,
                           "jobs": list(self.jobs.values()), "daily_log": self.daily_log,
                           "invariants": {"nonnegative_inventory": True, "capacity_not_exceeded": True,
                                          "future_demand_not_used_for_forecast": True, "non_posting": True}})


def _daily_independent(rows, origin):
    """Independent daily benchmark: recent 28-calendar-day mean, no aggregate model."""
    series = validate_daily(rows)
    origin = _day(origin)
    output = []
    for item, history in sorted(series.items()):
        values = [history[origin - timedelta(days=offset)] for offset in range(28) if origin - timedelta(days=offset) in history]
        mean = sum(values, Decimal(0)) / len(values)
        for offset in range(1, 29):
            output.append({"item_code": item, "forecast_date": (origin + timedelta(days=offset)).isoformat(),
                           "forecast_qty": str(mean), "method": "independent_daily"})
    return output


def _predictions(rows, origin, method, delta=0.05):
    if method == "oracle":
        series = validate_daily(rows)
        origin = _day(origin)
        return [{"item_code": item, "forecast_date": (origin + timedelta(days=offset)).isoformat(), "forecast_qty": str(history[origin + timedelta(days=offset)]), "method": "oracle"}
                for item, history in sorted(series.items()) for offset in range(1, 29)]
    if method == "independent_daily":
        return _daily_independent(rows, origin)
    if method in ("ols", "wls", "ppc_wls"):
        return reconciled_forecast(rows, origin, method, delta=delta)
    return forecast(rows, origin, method=method)


def run_experiment(master, rows, origins, method, scenario_name="S1_normal", scenario=None, replanning_days=7, delta=0.05):
    """Run one method/scenario with frozen master data and chronological demand."""
    if replanning_days != 7:
        raise ValueError("This prespecified experiment uses weekly replanning (7 days)")
    origins = [_day(origin) for origin in origins]
    if not origins or origins != sorted(origins):
        raise ValueError("origins must be a nonempty chronological sequence")
    scenario = scenario or scenario_definitions(master)[scenario_name]
    series = validate_daily(rows)
    simulator = ManufacturingSimulator(master, scenario, origins[0])
    origin_set = set(origins)
    end = origins[-1] + timedelta(days=28)
    day = origins[0]
    while day < end:
        if day in origin_set:
            prediction = _predictions(rows, day, method, delta=delta)
            simulator.plan(day, prediction)
            protection = defaultdict(lambda: [Decimal(0), Decimal(0)])
            for row in prediction:
                target = _day(row["forecast_date"])
                actual = series[row["item_code"]].get(target)
                if actual is None:
                    raise ValueError(f"Missing actual for forecast scoring: {row['item_code']} {target}")
                simulator.forecast_errors.append((_d(row["forecast_qty"]), actual))
                simulator.forecast_errors_by_item[row["item_code"]].append((_d(row["forecast_qty"]), actual))
                if 1 <= (target - day).days <= 14:
                    protection[row["item_code"]][0] += _d(row["forecast_qty"])
                    protection[row["item_code"]][1] += actual
            for item, (forecast_total, actual_total) in protection.items():
                error = abs(forecast_total - actual_total)
                simulator.protection_errors.append(error)
                simulator.protection_errors_by_item[item].append(error)
        day += timedelta(days=1)
        simulator.advance(day, {item: history.get(day, Decimal(0)) for item, history in series.items()})
    result = simulator.result(method, scenario_name, origins)
    result["invariants"]["future_demand_not_used_for_forecast"] = method != "oracle"
    return result

