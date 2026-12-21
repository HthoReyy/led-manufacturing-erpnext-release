from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def after_install():
    """The delivery reliability of a supplier. ERPNext has no plain field for it."""
    create_custom_fields({"Supplier": [{"fieldname": "on_time_rate", "fieldtype": "Percent", "label": "On-time Delivery", "insert_after": "supplier_group",
        "description": "Share of past deliveries that arrived on time. LED Plan compares suppliers with it."}]}, update=True)
