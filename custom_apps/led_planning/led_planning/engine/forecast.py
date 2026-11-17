"""Offline forecast import contract and simple, explicit demand consumption rule."""
import csv
import io
import json
from datetime import date
from decimal import Decimal

from led_planning.engine.explosion import PlanningError, number


def _date(value, field):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise PlanningError(f"Invalid {field}") from None


def normalize(version, rows):
    """Validate one forecast version; overlapping periods per item are rejected."""
    if not isinstance(version, dict) or not all(isinstance(version.get(k), str) and version[k].strip() for k in ("id", "method", "variant")):
        raise PlanningError("Forecast version requires id, method and variant")
    if version["variant"] not in ("Raw", "Reconciled"):
        raise PlanningError("Forecast variant must be Raw or Reconciled")
    _date(version.get("generation_date"), "generation date")
    if not isinstance(rows, list) or not rows:
        raise PlanningError("Forecast must contain rows")
    normalized = []
    periods = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"item", "period_start", "period_end", "qty"}:
            raise PlanningError("Forecast rows must have exactly item, period_start, period_end and qty")
        if not isinstance(row.get("item"), str) or not row["item"].strip() or row["item"] != row["item"].strip():
            raise PlanningError("Forecast item is required")
        start = _date(row.get("period_start"), "period start")
        end = _date(row.get("period_end"), "period end")
        if end < start:
            raise PlanningError("Forecast period end precedes start")
        qty = number(row.get("qty"), "forecast quantity")
        for old_start, old_end in periods.setdefault(row["item"], []):
            if start <= old_end and old_start <= end:
                raise PlanningError(f"Overlapping forecast periods for {row['item']}")
        periods[row["item"]].append((start, end))
        normalized.append({"item": row["item"], "period_start": start.isoformat(),
                           "period_end": end.isoformat(), "qty": str(qty)})
    return {"version": dict(version), "rows": sorted(normalized, key=lambda r: (r["item"], r["period_start"]))}


def from_csv(version, text):
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != ["item", "period_start", "period_end", "qty"]:
        raise PlanningError("CSV header must be item,period_start,period_end,qty")
    return normalize(version, list(reader))


def from_json(text):
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        raise PlanningError("Invalid forecast JSON") from None
    if not isinstance(data, dict):
        raise PlanningError("Forecast JSON must be an object")
    return normalize(data.get("version"), data.get("rows"))


def consume_confirmed(forecast, confirmed):
    """Keep confirmed demand intact; consume forecast for same item and period.

    Excess confirmed demand never carries into another period. Forecast residual
    is dated at period end for this contract; users must explicitly accept that
    convention before using it as production planning demand.
    """
    snapshot = normalize(forecast.get("version"), forecast.get("rows"))
    if not isinstance(confirmed, list):
        raise PlanningError("Confirmed demand must be a list")
    seen = set()
    validated = []
    for row in confirmed:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"] or row["id"] in seen:
            raise PlanningError("Confirmed demand IDs must be unique and nonempty")
        seen.add(row["id"])
        if not isinstance(row.get("item"), str) or not row["item"].strip() or row["item"] != row["item"].strip():
            raise PlanningError("Confirmed demand item is required")
        validated.append((row["item"], _date(row.get("date"), "confirmed demand date"), number(row.get("qty"), "confirmed quantity", positive=True)))
    result = []
    for row in snapshot["rows"]:
        start, end = date.fromisoformat(row["period_start"]), date.fromisoformat(row["period_end"])
        actual = sum((qty for item, due, qty in validated if item == row["item"] and start <= due <= end), Decimal(0))
        forecast_qty = Decimal(row["qty"])
        used = min(forecast_qty, actual)
        result.append({**row, "confirmed_in_period": str(actual), "consumed": str(used),
                       "residual_forecast": str(forecast_qty - used), "residual_due_date": row["period_end"]})
    return {"version": snapshot["version"], "rows": result}
