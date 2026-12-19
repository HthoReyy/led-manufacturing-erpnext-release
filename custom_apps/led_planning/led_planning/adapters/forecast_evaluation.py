import frappe

from led_planning.engine.historical_dataset import VERSION
from led_planning.services import forecast_evaluation as service
from led_planning.services.feature01_access import EVALUATION, require_read


@frappe.whitelist(methods=["POST"])
def run(company, items, evaluation_start=None, evaluation_end=None, methods=None, dataset_version=VERSION,
        horizon=None, settings=None, start_month=None, end_month=None, gap_days=service.UNSPECIFIED_GAP,
        period_mode=None, target_days=None):
    return service.run(company, items, evaluation_start, evaluation_end, horizon, methods, settings, dataset_version,
                       start_month=start_month, end_month=end_month, gap_days=gap_days,
                       period_mode=period_mode, target_days=target_days)


@frappe.whitelist(methods=["GET"])
def list_records(start=0):
    return frappe.get_list(EVALUATION, fields=["name", "company", "range_start", "range_end", "horizon"],
                           limit_start=max(0, int(start)), limit_page_length=20)


@frappe.whitelist(methods=["GET"])
def get(name, page=None):
    require_read(EVALUATION, name)
    return service.result_for(frappe.get_doc(EVALUATION, name), page)


@frappe.whitelist(methods=["GET"])
def get_series(name, item_code, method, origin, page=None):
    """Read one authorized, bounded series from a retained evaluation."""
    return service.series_for(name, item_code, method, origin, page=page)
