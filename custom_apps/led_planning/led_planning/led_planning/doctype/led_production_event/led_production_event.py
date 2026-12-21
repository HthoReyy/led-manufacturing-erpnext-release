import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate


class LEDProductionEvent(Document):
    def validate(self):
        if getdate(self.to_date) < getdate(self.from_date):
            frappe.throw(_("Enter the first and last day of the event."))
        if frappe.db.get_value("LED Plan", self.plan, "docstatus") != 1:
            frappe.throw(_("Approve the plan first."))
