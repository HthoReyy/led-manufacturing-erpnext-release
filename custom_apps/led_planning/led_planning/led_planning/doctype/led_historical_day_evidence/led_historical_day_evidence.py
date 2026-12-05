from frappe.model.document import Document

from led_planning.services.feature01_access import deny, permitted


class LEDHistoricalDayEvidence(Document):
    def before_insert(self):
        if not permitted("certify", self):
            deny()

    def before_validate(self):
        if self.is_new() and not permitted("certify", self):
            deny()
        if not self.is_new():
            deny()

    def on_trash(self):
        deny()

    def before_rename(self, *args, **kwargs):
        deny()
