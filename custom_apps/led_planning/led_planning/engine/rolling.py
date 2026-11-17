"""In-memory rolling-horizon inventory experiment; never posts ERPNext data."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from led_planning.engine.forecasting import validate_daily, forecast, reconciled_forecast


def _d(v): return Decimal(str(v or 0))


def run(rows, origins, method="seasonal_naive", horizon=28, lead_days=7, initial_inventory=100, oracle=False):
    series = validate_daily(rows); inventory = {item: Decimal(str(initial_inventory)) for item in series}
    receipts, shortages, inventory_sum, periods, forecast_abs_error = defaultdict(Decimal), Decimal(0), Decimal(0), 0, Decimal(0)
    for origin_value in origins:
        origin = date.fromisoformat(origin_value) if isinstance(origin_value, str) else origin_value
        pred = (reconciled_forecast(rows, origin, method) if method in ("ols", "wls", "ppc_wls") else forecast(rows, origin, horizon, method)) if not oracle else [
            {"item_code": item, "forecast_date": (origin + timedelta(days=h)).isoformat(), "forecast_qty": str(values.get(origin + timedelta(days=h), 0))}
            for item, values in series.items() for h in range(1, horizon + 1)]
        scheduled = defaultdict(Decimal)
        for p in pred:
            item, due, q = p["item_code"], date.fromisoformat(p["forecast_date"]), _d(p["forecast_qty"])
            # A forecast farther than lead time can be ordered to arrive at
            # its need date; only the near-term portion waits for lead time.
            receipt_date = due if (due - origin).days > lead_days else origin + timedelta(days=lead_days)
            scheduled[(item, receipt_date)] += q
            actual = series[item].get(due)
            if actual is not None: forecast_abs_error += abs(q - actual)
        for h in range(1, horizon + 1):
            day = origin + timedelta(days=h)
            for item, values in series.items():
                inventory[item] += receipts[(item, day)] + scheduled[(item, day)]
                actual = values.get(day, Decimal(0)); served = min(inventory[item], actual)
                shortages += actual - served; inventory[item] -= served; inventory_sum += inventory[item]; periods += 1
    return {"method": "oracle" if oracle else method, "origins": len(origins), "horizon": horizon, "lead_days": lead_days,
            "forecast_absolute_error": str(forecast_abs_error), "material_shortage_qty": str(shortages),
            "average_projected_inventory": str(inventory_sum / periods) if periods else "0", "late_requirements": 0 if not shortages else 1,
            "urgent_replenishment_actions": 0 if not shortages else 1,
            "limitations": "Finished-goods, in-memory demand experiment only; not ERPNext postings, BOM explosion, or finite-capacity scheduling."}
