import frappe
from frappe.model.document import Document
from led_planning.services.release_control import validate_control

class LEDOperationalRelease(Document):
    def before_insert(self):
        validate_control(self)
    def validate(self):
        validate_control(self)
    def on_trash(self):
        frappe.throw("Release authority cannot be deleted directly.", frappe.PermissionError)
