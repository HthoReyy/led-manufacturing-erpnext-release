"""Reproducible *calendar-correct* synthetic LED demand, never real history."""
from datetime import date, timedelta
from decimal import Decimal
import random


DEFAULTS = {
    "LED-DOWNLIGHT-9W": {"base": 12, "trend_per_month": 0.03, "weekly": 0.18, "monthly": 0.08, "spike": 0.00, "intermittent": 0.0},
    "LED-DOWNLIGHT-12W": {"base": 8, "trend_per_month": 0.12, "weekly": 0.13, "monthly": 0.20, "spike": 0.04, "intermittent": 0.0},
    "LED-INDUSTRIAL-CUSTOM": {"base": 4, "trend_per_month": 0.02, "weekly": 0.05, "monthly": 0.10, "spike": 0.12, "intermittent": 0.62},
}


def _add_months(day, months):
    month = day.month - 1 + months
    return date(day.year + month // 12, month % 12 + 1, day.day)


def generate(start="2024-11-01", months=24, seed=20261103, config=None):
    """One observation per item/calendar day, through full calendar months."""
    start_date = date.fromisoformat(start)
    if start_date.day != 1: raise ValueError("start must be the first calendar day of a month")
    if not isinstance(months, int) or months < 1 or months > 60: raise ValueError("months must be 1..60")
    end_exclusive = _add_months(start_date, months)
    cfg = config or DEFAULTS
    if set(cfg) != set(DEFAULTS): raise ValueError("config must contain the three LED finished goods")
    rng, rows, day = random.Random(seed), [], start_date
    while day < end_exclusive:
        month = (day.year - start_date.year) * 12 + day.month - start_date.month
        for item, p in sorted(cfg.items()):
            if rng.random() < float(p.get("intermittent", 0)): qty = Decimal(0)
            else:
                weekly = Decimal(1) + Decimal(str(p.get("weekly", 0))) * (Decimal("1") if day.weekday() < 5 else Decimal("-0.6"))
                monthly = Decimal(1) + Decimal(str(p.get("monthly", 0))) * (Decimal("1") if day.day in range(1, 8) else Decimal("-0.2"))
                level = (Decimal(str(p["base"])) + Decimal(str(p.get("trend_per_month", 0))) * month) * weekly * monthly
                if rng.random() < float(p.get("spike", 0)): level *= Decimal("2.0")
                qty = max(Decimal(0), level.quantize(Decimal("1")))
            rows.append({"item_code": item, "demand_date": day.isoformat(), "quantity": str(qty),
                         "origin": "Synthetic simulation", "version": f"SYN-{seed}", "method": "Seeded calendar seasonal generator"})
        day += timedelta(days=1)
    expected = (end_exclusive - start_date).days * len(cfg)
    assert len(rows) == expected
    return {"configuration": {"start": start_date.isoformat(), "end": (end_exclusive - timedelta(days=1)).isoformat(), "months": months, "seed": seed, "items": cfg,
                               "assumption": "Synthetic daily observations; weekday/month-start multipliers, trend, spikes and intermittency are modelling assumptions, not business observations."}, "rows": rows}
