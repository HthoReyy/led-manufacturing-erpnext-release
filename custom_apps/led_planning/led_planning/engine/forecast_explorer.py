"""Read-only views of daily forecast rows, expressed in each item's stock UOM."""
import calendar
import json
from datetime import date, timedelta
from decimal import Decimal, localcontext

from led_planning.engine.explosion import number


def iso_date(value):
    try:
        day = date.fromisoformat(str(value))
        if day.isoformat() == str(value):
            return day
    except ValueError:
        pass
    raise ValueError("Enter dates in YYYY-MM-DD format.")


def read_daily(raw, origin, horizon):
    try:
        rows = json.loads(raw, parse_float=Decimal)
    except (TypeError, ValueError):
        raise ValueError("Forecast Data must contain a valid JSON array.") from None
    if not isinstance(rows, list) or not rows:
        raise ValueError("Forecast Data must contain daily item rows.")
    start = iso_date(origin)
    daily = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("item_code"), str) or not row["item_code"]:
            raise ValueError("Each forecast row needs an item code.")
        day = iso_date(row.get("forecast_date"))
        if row.get("forecast_origin") != start.isoformat() or not 0 < (day - start).days <= horizon:
            raise ValueError("Forecast row dates must match the version origin and horizon.")
        observations = daily.setdefault(row["item_code"], {})
        if day in observations:
            raise ValueError("Forecast Data contains a duplicate item and date.")
        observations[day] = number(row.get("forecast_qty"), "Forecast quantity")
    return daily


def period_bounds(day, granularity):
    if granularity == "Daily":
        return day, day, day.isoformat()
    if granularity == "Weekly":
        start = day - timedelta(days=day.weekday())
        year, week, _ = day.isocalendar()
        return start, start + timedelta(days=6), f"{year}-W{week:02d}"
    if granularity == "Monthly":
        last = calendar.monthrange(day.year, day.month)[1]
        return day.replace(day=1), day.replace(day=last), day.strftime("%Y-%m")
    raise ValueError("Select Daily, Weekly or Monthly granularity.")


def aggregate(daily, items, start, end, granularity):
    if start > end:
        raise ValueError("From Date must be on or before To Date.")
    rows, summaries, distinct_days = [], [], set()
    periods = []
    cursor = start
    while cursor <= end:
        first, last, label = period_bounds(cursor, granularity)
        periods.append((first, last, label))
        cursor = last + timedelta(days=1)

    with localcontext() as context:
        context.prec = 50
        for item in items:
            name = item["item_code"]
            sums, counts = {}, {}
            for day, quantity in daily[name].items():
                if start <= day <= end:
                    first, _, _ = period_bounds(day, granularity)
                    sums[first] = sums.get(first, Decimal(0)) + quantity
                    counts[first] = counts.get(first, 0) + 1
                    distinct_days.add(day)
            peak = max(sums, key=lambda first: (sums[first], -first.toordinal()), default=None)
            for first, last, label in periods:
                count = counts.get(first, 0)
                status = "Complete" if count == (last - first).days + 1 else ("Partial" if count else "Missing")
                rows.append({
                    **item, "period_start": first.isoformat(), "period_end": last.isoformat(),
                    "period": label, "covered_days": count, "coverage_status": status,
                    "forecast_qty": str(sums[first]) if count else None,
                })
            total = sum(sums.values(), Decimal(0))
            days = sum(counts.values())
            summaries.append({
                **item, "covered_days": days, "total": str(total) if days else None,
                "average": str(total / days) if days else None,
                "peak_period": period_bounds(peak, granularity)[2] if peak else None,
                "peak_qty": str(sums[peak]) if peak else None,
            })
    return {"rows": rows, "summaries": summaries, "forecast_days": len(distinct_days)}
