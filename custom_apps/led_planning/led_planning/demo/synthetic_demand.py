"""Reproducible synthetic LED demand, never real history. Dataset SYN-SO-20270101-v2.

Every assumption is explained in docs/DU_LIEU_DEMO.md. In short, the expected daily quantity of a downlight is

    level(month) x season(month) x weekday x month start x Tet x public holiday

and the ordered quantity is Poisson-Gamma (negative binomial) around it, with a few large distributor orders.
The industrial luminaire is made to order for projects: an order arrives on some working days only, and its size is log-normal.
"""
from datetime import date, timedelta

import numpy as np

VERSION = "SYN-SO-20270101-v2"
# Construction and renovation in Vietnam: quiet in the rainy summer, busy before the year end.
SEASON = (1.00, 0.90, 0.95, 1.00, 1.00, 0.95, 0.85, 0.90, 1.00, 1.10, 1.15, 1.20)
WEEKDAY = (1.10, 1.05, 1.05, 1.05, 1.10, 0.70, 0.15)  # Monday to Sunday: business customers rarely order on Sunday.
MONTH_START, MONTH_START_DAYS = 1.15, 5  # Distributors restock in the first days of a month.
# Days counted from the Lunar New Year: stocking up before it, almost nothing while offices are closed, a slow restart.
TET = ((-21, -8, 1.30), (-7, -4, 0.60), (-3, 5, 0.03), (6, 15, 0.55), (16, 25, 0.85))
HOLIDAY = 0.05

PRODUCTS = {
    # level: expected units per day in January 2024, growth: per year, shape: of the Gamma noise (smaller is noisier).
    "LED-DOWNLIGHT-9W": {"level": 13.0, "growth": 0.02, "shape": 6.0, "large": 0.02},
    "LED-DOWNLIGHT-12W": {"level": 7.0, "growth": 0.25, "shape": 5.0, "large": 0.03},
    # chance of a project order on a working day, median and spread (log) of its size, smallest and largest size.
    "LED-INDUSTRIAL-CUSTOM": {"project": 0.20, "median": 9.0, "spread": 0.90, "smallest": 3, "largest": 80, "growth": 0.05},
}


def factors(day, tet, holidays):
    """Calendar multiplier of one day, without trend and noise."""
    value = SEASON[day.month - 1] * WEEKDAY[day.weekday()]
    value *= MONTH_START if day.day <= MONTH_START_DAYS else 1.0
    new_year = min(tet.values(), key=lambda t: abs((day - t).days))
    offset = (day - new_year).days
    value *= next((f for first, last, f in TET if first <= offset <= last), 1.0)
    if day in holidays and not -3 <= offset <= 5:
        value *= HOLIDAY
    return value


def generate(start="2024-01-01", months=42, seed=20270101, tet=None, holidays=(), products=None):
    """One row per product and calendar day, from `start` for `months` months.

    tet: {year: date of the Lunar New Year}; holidays: days the factory and most offices are closed.
    """
    first = date.fromisoformat(start)
    if first.day != 1 or not 1 <= months <= 60:
        raise ValueError("start on the first day of a month, for 1 to 60 months")
    month = first.month - 1 + months
    end = date(first.year + month // 12, month % 12 + 1, 1)
    tet = {int(y): date.fromisoformat(str(d)) for y, d in (tet or {}).items()}
    if not tet or any(year not in tet for year in range(first.year, end.year + 1)):
        raise ValueError("the Lunar New Year of every year is needed")
    holidays = {date.fromisoformat(str(d)) for d in holidays}
    products = products or PRODUCTS
    random = np.random.default_rng(seed)
    rows, day = [], first
    while day < end:
        years = (day - first).days / 365.25
        calendar = factors(day, tet, holidays)
        for item, p in sorted(products.items()):
            if "project" in p:
                chance = p["project"] * calendar / WEEKDAY[day.weekday()] * (day.weekday() < 6) * (1 + p["growth"]) ** years
                size = np.exp(np.log(p["median"]) + p["spread"] * random.standard_normal())
                quantity = int(np.clip(round(size), p["smallest"], p["largest"])) if random.random() < min(1.0, chance) else 0
            else:
                level = p["level"] * (1 + p["growth"]) ** years * calendar
                level *= random.gamma(p["shape"], 1 / p["shape"]) * (2.5 if random.random() < p["large"] else 1.0)
                quantity = int(random.poisson(level))
            rows.append({"item_code": item, "demand_date": day.isoformat(), "quantity": quantity})
        day += timedelta(days=1)
    return {"version": VERSION, "seed": seed, "start": first.isoformat(), "end": (end - timedelta(days=1)).isoformat(), "rows": rows}

