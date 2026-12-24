"""A running plan against the demand recorded so far (US11, BR-015). It reads Sales Orders as demand history and changes nothing."""
from collections import defaultdict
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from led_planning.engine import forecasting
from led_planning.services import demand, masters
from led_planning.services.control import FINISHED

DAY = timedelta(days=1)


def tracking(plan):
    """Demand until yesterday against the forecast, a new forecast for the rest of the period, and the stock it leaves.

    Projected closing stock = opening + made + still to make - demand until yesterday - new forecast of the remaining days.
    The suggestion is the safety stock less that closing stock: more (or less) to make in the lots that have not started.
    """
    start, end, today = getdate(plan.from_date), getdate(plan.to_date), getdate(nowdate())
    if plan.docstatus != 1 or today <= start:
        return None
    until = min(today - DAY, end)
    items = [row.item_code for row in plan.items]
    history, first, last = demand.daily_history(plan.company, until, items)
    if not last or last < start:
        return None
    rest = {}
    if until < end:
        try:
            found = forecasting.run(history, first, (end - last).days, plan.forecast_method, masters.public_holidays(plan.company), evaluate=False)["daily"]
        except forecasting.ForecastError as error:
            frappe.throw(_(str(error)), title=_("Forecast"))
        rest = {item: sum(float(q) for i, q in enumerate(path) if last + DAY * (i + 1) > until) for item, path in found.items()}
    planned = defaultdict(float)
    for row in plan.days:
        if start <= getdate(row.date) <= until:
            planned[row.item_code] += flt(row.forecast_qty)
    orders = {o.name: o for o in frappe.get_all("Work Order", {"name": ["in", [l.work_order for l in plan.lots if l.work_order] or [""]], "docstatus": 1},
                                                ["name", "produced_qty", "status"])}
    rows = []
    for row in plan.items:
        series = history.get(row.item_code, [])
        offset = (start - first).days
        actual = float(sum(series[max(0, offset):offset + (until - start).days + 1]))
        made = still = 0.0
        waiting = []
        for lot in plan.lots:
            if lot.item_code != row.item_code:
                continue
            order = orders.get(lot.work_order)
            done = flt(order.produced_qty) if order else 0.0
            made += min(flt(lot.qty), done)
            if not (order and order.status in FINISHED):
                still += max(0.0, flt(lot.qty) - done)
            if not order and getdate(lot.start_date) > today:
                waiting.append(lot.lot)
        closing = flt(row.opening_stock) + made + still - actual - rest.get(row.item_code, 0.0)
        change = flt(row.safety_stock) - closing
        rows.append({"item_code": row.item_code, "item_name": row.item_name, "forecast": planned[row.item_code], "actual": actual,
                     "deviation": (actual - planned[row.item_code]) / planned[row.item_code] * 100 if planned[row.item_code] else None,
                     "rest_forecast": rest.get(row.item_code, 0.0), "rest_planned": flt(row.forecast_qty) - planned[row.item_code],
                     "made": made, "still": still, "closing": closing, "planned_closing": flt(row.closing_stock), "safety_stock": flt(row.safety_stock),
                     "change": round(change), "lots": waiting})
    return {"until": until, "days": (until - start).days + 1, "period": (end - start).days + 1, "items": rows}
