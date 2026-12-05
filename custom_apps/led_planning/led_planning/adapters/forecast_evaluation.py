import frappe

from led_planning.services import forecast_evaluation as service
from led_planning.services.feature01_access import EVALUATION, require_read


@frappe.whitelist(methods=["POST"])
def run(company, items, evaluation_start, evaluation_end, methods, dataset_version, horizon=28, settings=None):
    return service.run(company, items, evaluation_start, evaluation_end, horizon, methods, settings, dataset_version)


@frappe.whitelist(methods=["GET"])
def list_records(start=0):
    return frappe.get_list(EVALUATION, fields=["name", "company", "range_start", "range_end", "horizon"],
                           limit_start=max(0, int(start)), limit_page_length=20)


@frappe.whitelist(methods=["GET"])
def get(name, page=None):
    require_read(EVALUATION, name)
    return service.result_for(frappe.get_doc(EVALUATION, name), page)
