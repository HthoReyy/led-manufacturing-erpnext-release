"""Endpoints of Procurement & Payment Planning. Every rule lives on the server."""

import frappe
import frappe.share

from led_planning.adapters import procurement_sources as sources
from led_planning.services import procurement_proposal as service
from led_planning.services.planning_reads import planning_reads


def _parsed(value, kind, label):
    try:
        value = frappe.parse_json(value) if isinstance(value, str) and value else value
    except ValueError:
        value = False
    if value in (None, ""):
        return None
    if not isinstance(value, kind):
        frappe.throw(f"Enter valid {label}.")
    return value


def _specs(value):
    value = _parsed(value, list, "alternatives") or []
    if any(not isinstance(row, dict) for row in value):
        frappe.throw("Enter valid alternatives.")
    return value


@frappe.whitelist(methods=["GET"])
@planning_reads()
def get_requirements(run):
    return service.requirements(run)


@frappe.whitelist(methods=["GET"])
@planning_reads()
def find_runs(company):
    """Recent valid material plans that the planner may read."""
    frappe.has_permission("LED MRP Run", "read", throw=True)
    frappe.has_permission("Company", "read", doc=company, throw=True)
    # Scope the candidate query before checking the same document permissions
    # as the saved-run route. The native list evaluates every stored snapshot.
    if frappe.session.user != "Administrator" and frappe.share.get_shared("LED MRP Run", frappe.session.user):
        frappe.throw("Shared MRP runs require administrative review.", frappe.PermissionError)
    candidates = frappe.get_all("LED MRP Run", filters={"company": company, "status": "Calculated", "is_invalid": 0,
        "title": ["like", service.PURPOSE + "%"]}, fields=["name", "title", "as_of_date"], order_by="creation desc", limit_page_length=20)
    allowed = []
    for candidate in candidates:
        try:
            readable = frappe.has_permission("LED MRP Run", "read", doc=candidate.name)
        except frappe.PermissionError:
            readable = False
        if readable:
            allowed.append(candidate)
            if len(allowed) == 10:
                break
    return allowed


@frappe.whitelist(methods=["POST"])
def hand_over(run, items, first=None, last=None, forecast=None):
    return service.hand_over(run, _parsed(items, list, "Items"), first or None, last or None, forecast or None)


@frappe.whitelist(methods=["POST"])
def refresh_requirement(proposal, modified):
    return service.refresh(proposal, modified)


@frappe.whitelist(methods=["GET"])
def list_proposals(company, state=None, item=None, page=1, size=20):
    return service.list_proposals(company, state, item, page, size)


@frappe.whitelist(methods=["GET"])
def get_proposal(proposal):
    return service.view(proposal)


@frappe.whitelist(methods=["GET"])
def get_release_availability(proposal):
    service._open(proposal)
    return {"available": service.release_available()}


@frappe.whitelist(methods=["GET"])
def get_supplier_sources(proposal):
    """Suppliers with a price for the Item, for guided selection."""
    frappe.only_for(service.OFFICER)
    doc = service._open(proposal)
    names = set(frappe.get_list("Item Price", filters={"item_code": doc.item_code, "buying": 1, "supplier": ["is", "set"]}, pluck="supplier"))
    quotations = frappe.get_list("Supplier Quotation", filters={"company": doc.company, "docstatus": 1}, fields=["name", "supplier"], limit_page_length=500)
    if quotations:
        quoted = set(frappe.get_all("Supplier Quotation Item", filters={"item_code": doc.item_code,
            "parent": ["in", [q.name for q in quotations]]}, pluck="parent"))
        names |= {q.supplier for q in quotations if q.name in quoted}
    return {"suppliers": sorted(names), "reference_price": sources.general_price(doc.item_code)}


@frappe.whitelist(methods=["POST"])
def preview_alternatives(proposal, alternatives, selected=None):
    return service.preview(proposal, _specs(alternatives), selected)


@frappe.whitelist(methods=["POST"])
def save_alternatives(proposal, alternatives, modified, selected=None, reason=None, planned_advance=None):
    return service.save_alternatives(proposal, _specs(alternatives), selected or None, modified, reason,
                                     _parsed(planned_advance, dict, "advance details"))


@frappe.whitelist(methods=["POST"])
def submit_proposal(proposal, modified):
    return service.submit(proposal, modified)


@frappe.whitelist(methods=["POST"])
def decide(proposal, decision, modified, reason=None, replace=None):
    return service.decide(proposal, decision, modified, reason, _parsed(replace, list, "proposals"))


@frappe.whitelist(methods=["POST"])
def withdraw(proposal, modified):
    return service.withdraw(proposal, modified)


@frappe.whitelist(methods=["POST"])
def cancel(proposal, modified, reason):
    return service.cancel(proposal, modified, reason)


@frappe.whitelist(methods=["POST"])
def revise(proposal):
    return service.revise(proposal)


@frappe.whitelist(methods=["GET"])
def get_payment_projection(company, to_date=None, paid_from=None, supplier=None, bucket=None, page=1):
    """Expected purchasing payments. Reads only; no planning run is started."""
    from led_planning.adapters.payment_sources import projection

    return projection(company, to_date or None, paid_from or None, supplier or None, bucket or None, page)
