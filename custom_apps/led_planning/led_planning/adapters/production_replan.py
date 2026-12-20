"""Endpoints of the replanning view. Every rule lives on the server."""
import frappe

from led_planning.services import production_replan as service


def _sequence(value):
    try:
        value = frappe.parse_json(value) if isinstance(value, str) and value else value
    except ValueError:
        value = False
    if value in (None, ""):
        return None
    if not isinstance(value, list) or len(value) > 100 or any(not isinstance(v, str) for v in value):
        frappe.throw("Enter a valid list of Work Orders.")
    return value


@frappe.whitelist(methods=["GET"])
def get_plan(company, workstation=None):
    return service.get_plan(company, workstation or None)


@frappe.whitelist(methods=["GET"])
def preview(company, workstation, sequence=None):
    return service.preview(company, workstation, _sequence(sequence))


@frappe.whitelist(methods=["GET"])
def get_replan(name):
    frappe.only_for([service.PLANNER, service.MANAGER, service.AUDITOR])
    return service.view(name)


@frappe.whitelist(methods=["POST"])
def save_draft(company, workstation, sequence, reason_type, reason, digest, name=None, modified=None):
    return service.save_draft(company, workstation, _sequence(sequence), reason_type, reason, digest, name or None, modified or None)


@frappe.whitelist(methods=["POST"])
def submit(name, modified):
    return service.submit(name, modified)


@frappe.whitelist(methods=["POST"])
def withdraw(name, modified):
    return service.withdraw(name, modified)


@frappe.whitelist(methods=["POST"])
def decide(name, decision, modified, reason=None):
    return service.decide(name, decision, modified, reason)


@frappe.whitelist(methods=["POST"])
def cancel(name, modified, reason):
    return service.cancel(name, modified, reason)
