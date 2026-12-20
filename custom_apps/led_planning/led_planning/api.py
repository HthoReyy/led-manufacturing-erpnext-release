import frappe


@frappe.whitelist()
def calculate_scenario(name):
    """Retain target authorization while rejecting the unsupported coarse model."""
    from led_planning.led_planning.doctype.led_production_scenario.led_production_scenario import (
        reject_calculation,
    )

    doc = frappe.get_doc("LED Production Scenario", name)
    doc.check_permission("write")
    reject_calculation()


@frappe.whitelist()
def calculate_mrp_run(name):
    """Desk/API helper for a saved draft; calculation does not post ERPNext documents."""
    doc = frappe.get_doc("LED MRP Run", name)
    doc.check_permission("write")
    return doc.execute_planning()


@frappe.whitelist()
def invalidate_mrp_run(name, reason):
    doc = frappe.get_doc("LED MRP Run", name)
    return doc.mark_invalid(reason)


@frappe.whitelist(methods=["GET"])
def get_release_status(company):
    from led_planning.services.planning_reads import planning_reads
    from led_planning.services.release_control import status
    with planning_reads():
        return status(company)


@frappe.whitelist(methods=["POST"])
def activate_operational_release(run_name, expected_revision, expected_modified=None):
    from led_planning.services.release_control import activate
    return activate(run_name, expected_revision, expected_modified)
