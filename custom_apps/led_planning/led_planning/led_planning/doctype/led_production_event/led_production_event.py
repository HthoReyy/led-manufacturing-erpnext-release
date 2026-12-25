import frappe
from frappe.model.document import Document

from led_planning.services import control


class LEDProductionEvent(Document):
    """The page and the form follow the same rules: every change is checked and moves the expected finish of the open lots."""

    def validate(self):
        plan = frappe.get_doc("LED Plan", self.plan)
        plan.check_running()
        if self.status == "Active":
            control.settle(self, plan)

    def on_update(self):
        control.refresh(frappe.get_doc("LED Plan", self.plan))

    def on_trash(self):
        if frappe.db.get_value("LED Plan", self.plan, "docstatus") == 1:
            frappe.get_doc("LED Plan", self.plan).check_running()

    def after_delete(self):
        if frappe.db.get_value("LED Plan", self.plan, "docstatus") == 1:
            control.refresh(frappe.get_doc("LED Plan", self.plan))
