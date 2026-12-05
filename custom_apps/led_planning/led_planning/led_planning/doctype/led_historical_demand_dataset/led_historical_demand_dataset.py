from frappe.model.document import Document

from led_planning.services.feature01_access import deny, permitted


class LEDHistoricalDemandDataset(Document):
    def before_insert(self):
        if not permitted("register", self):
            deny()

    def before_validate(self):
        if self.is_new() and not permitted("register", self):
            deny()
        if not self.is_new() and not any(permitted(op, self) for op in ("cutoff", "advance")):
            deny()

    def on_trash(self):
        deny()

    def before_rename(self, *args, **kwargs):
        deny()
