"""Read an approved immutable forecast version and convert it to MRP demand."""
import json
from datetime import date, timedelta
import frappe
from led_planning.engine.forecasting import to_mrp_demands
from led_planning.engine.explosion import PlanningError


def demands_from_version(name, company, as_of_date, confirmed=None, stale_policy=None):
    doc = frappe.get_doc("LED Forecast Version", name)
    doc.check_permission("read")
    if doc.company != company or doc.status != "Approved":
        raise PlanningError("Forecast version must be Approved and belong to the run company")
    if hasattr(doc, "legacy_seal"):
        from led_planning.services.forecast_version import check_existing_source
        check_existing_source(doc)
    if str(doc.forecast_origin) != str(as_of_date):
        if stale_policy != "drop_past_targets" or str(doc.forecast_origin) > str(as_of_date):
            raise PlanningError("Forecast origin must equal MRP as-of date; use explicit drop_past_targets only for a stale version")
    try: rows = json.loads(doc.forecast_json)
    except (TypeError, ValueError): raise PlanningError("Forecast version contains invalid JSON") from None
    to_mrp_demands(rows, doc.name, confirmed)
    origin = date.fromisoformat(str(doc.forecast_origin))
    if any(not origin < date.fromisoformat(str(r["forecast_date"])) <= origin + timedelta(days=int(doc.planning_horizon)) for r in rows):
        raise PlanningError("Forecast target must be within the version's future horizon")
    if any(str(r.get("forecast_origin")) != str(doc.forecast_origin) for r in rows):
        raise PlanningError("Forecast origin does not match version metadata")
    historical = [r for r in rows if str(r.get("forecast_date")) < str(as_of_date)]
    if historical and stale_policy != "drop_past_targets":
        raise PlanningError("Forecast has target dates before MRP as-of date; explicit stale handling is required")
    if stale_policy == "drop_past_targets": rows = [r for r in rows if str(r.get("forecast_date")) >= str(as_of_date)]
    demands = to_mrp_demands(rows, doc.name, confirmed)
    return demands, {"name": doc.name, "origin": str(doc.forecast_origin), "planning_date":str(as_of_date), "method": doc.method, "variant": doc.variant, "horizon": doc.planning_horizon, "data_source": doc.data_source, "stale_policy": stale_policy, "dropped_historical_targets": len(historical), "excluded_targets":historical, "remaining_target_count":len(rows), "coverage_start":min((r['forecast_date'] for r in rows),default=None), "coverage_end":max((r['forecast_date'] for r in rows),default=None)}
