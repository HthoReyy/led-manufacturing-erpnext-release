import frappe
from frappe.model.document import Document

from led_planning.services.procurement_proposal import require_name, validate_record


class LEDProcurementProposal(Document):
    def load_from_db(self):
        require_name(self)
        return super().load_from_db()

    def before_insert(self):
        validate_record(self)

    def validate(self):
        validate_record(self)

    def before_rename(self, *args, **kwargs):
        frappe.throw("Procurement proposals cannot be renamed.", frappe.PermissionError)

    def on_trash(self):
        frappe.throw("Procurement proposals are decision evidence and cannot be deleted.", frappe.PermissionError)


def on_doctype_update():
    frappe.db.add_index("LED Procurement Proposal", ["company", "item_code", "purchase_warehouse", "state"], "proposal_scope")
