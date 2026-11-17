import frappe


@frappe.whitelist()
def calculate_scenario(name):
    """Desk/API helper; calculation remains non-posting."""
    doc = frappe.get_doc("LED Production Scenario", name)
    doc.check_permission("write")
    return doc.calculate()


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
