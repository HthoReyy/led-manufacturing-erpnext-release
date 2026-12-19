import json

import frappe

from led_planning.services import forecast_version as service
from led_planning.services.feature01_access import VERSION, require_read


@frappe.whitelist(methods=["POST"])
def approve(version_name, expected_modified, fallback_acknowledged=False, **request_args):
    # Frappe drops undeclared request keys unless the endpoint accepts **kwargs.
    if any(field in request_args for field in service.AUDIT):
        frappe.throw("APPROVAL_AUDIT_FIELDS_NOT_ALLOWED", frappe.ValidationError)
    return service.approve(version_name, expected_modified, fallback_acknowledged)


@frappe.whitelist(methods=["GET"])
def list_records(company=None, start=0):
    return frappe.get_list(VERSION, filters={"company": company} if company else {},
                           fields=["name", "title", "company", "status", "forecast_origin"],
                           limit_start=max(0, int(start)), limit_page_length=20)


@frappe.whitelist(methods=["GET"])
def get(name):
    require_read(VERSION, name)
    doc = frappe.get_doc(VERSION, name)
    visible = doc.copy_with_fieldlevel_read_permissions()
    result = visible.as_dict()
    result.pop("legacy_seal", None)
    result.pop("related_evaluation", None)
    if result.get("provenance_json"):
        provenance = json.loads(result["provenance_json"])
        provenance.pop("evaluation_reference", None)
        provenance.pop("seal", None)
        result["provenance_json"] = json.dumps(provenance)
    evaluation = service.visible_evaluation(doc)
    if evaluation:
        result["related_evaluation"] = evaluation
    return result


@frappe.whitelist(methods=["GET"])
def evaluation_reference(name):
    require_read(VERSION, name)
    return service.visible_evaluation(frappe.get_doc(VERSION, name))



@frappe.whitelist(methods=["GET"])
def decision(name):
    require_read(VERSION, name)
    return service.visible_decision(frappe.get_doc(VERSION, name))
