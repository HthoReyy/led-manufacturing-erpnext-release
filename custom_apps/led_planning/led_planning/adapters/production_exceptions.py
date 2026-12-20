"""Endpoints of the exception list. There is deliberately no endpoint that closes an exception."""
import frappe
from frappe.utils import cint

from led_planning.services import production_exceptions as service


@frappe.whitelist(methods=["GET"])
def get_view(company, rule=None, resolved=0, page=1):
    return service.get_view(company, rule or None, bool(cint(resolved)), cint(page) or 1)


@frappe.whitelist(methods=["POST"])
def check_now(company):
    return service.check_now(company)


@frappe.whitelist(methods=["POST"])
def take(company, key):
    return service.take(company, key)


@frappe.whitelist(methods=["POST"])
def add_note(name, note, modified):
    return service.add_note(name, note, modified)
