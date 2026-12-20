import frappe
from frappe.model.document import Document

from led_planning.services.cost_baseline import validate_record
from led_planning.services.procurement_proposal import require_name


class LEDStandardCostBaseline(Document):
    def load_from_db(self):
        require_name(self)
        return super().load_from_db()

    def before_insert(self):
        validate_record(self)

    def validate(self):
        validate_record(self)

    def before_rename(self, *args, **kwargs):
        frappe.throw("A cost baseline cannot be renamed.", frappe.PermissionError)

    def on_trash(self):
        frappe.throw("A cost baseline is evidence and cannot be deleted.", frappe.PermissionError)
