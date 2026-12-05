import json
import frappe
from frappe.model.document import Document
from datetime import date, timedelta
from led_planning.engine.explosion import PlanningError
from led_planning.engine.forecasting import to_mrp_demands


from led_planning.services.feature01_access import deny, permitted, role
from led_planning.services.forecast_version import (
    AUDIT, core_digest, field_value, seal_draft, valid_legacy, verified_provenance,
)


class LEDForecastVersion(Document):
    def before_insert(self):
        if not permitted("save_forecast", self):
            deny()

    def before_validate(self):
        previous = self.get_doc_before_save()
        if self.is_new():
            if (not permitted("save_forecast", self) or self.status != "Draft" or self.legacy_seal
                    or any(self.get(key) for key in AUDIT) or not self.preview_id or not self.dataset):
                deny()
            seal_draft(self)
            verified_provenance(self)
            return
        if not frappe.has_permission(self.doctype, "write", doc=previous, ignore_share_permissions=True):
            deny()
        if (not previous or core_digest(self) != core_digest(previous)
                or self.provenance_json != previous.provenance_json or self.legacy_seal != previous.legacy_seal):
            deny()
        if not previous.provenance_json and not valid_legacy(previous):
            deny()
        if previous.provenance_json:
            verified_provenance(previous)
        if permitted("approve_forecast", self):
            if previous.status != "Draft" or self.status != "Approved":
                deny()
            return
        if any(field_value(self, key) != field_value(previous, key) for key in AUDIT):
            deny()
        if self.status != previous.status:
            role("Manufacturing Manager", "System Manager")
            if (previous.status, self.status) != ("Approved", "Superseded"):
                deny()

    def on_trash(self):
        deny()

    def before_rename(self, *args, **kwargs):
        deny()

    def validate(self):
        previous = self.get_doc_before_save()
        if previous and previous.status in ("Approved", "Superseded"):
            protected = ("company", "planning_horizon", "method", "variant", "data_source", "model_config_reference", "reconciliation_json", "calibration_json", "verification_status", "forecast_json")
            # Date fields in a Desk/API payload use ISO text, while the saved
            # document can contain a Python date for the same calendar day.
            if (str(self.forecast_origin) != str(previous.forecast_origin)
                    or any(self.get(field) != previous.get(field) for field in protected)):
                frappe.throw("Approved or superseded forecast content is immutable; create a new version.")
            if self.status not in (("Approved", "Superseded") if previous.status == "Approved" else ("Superseded",)):
                frappe.throw("A superseded forecast cannot be reapproved; create a new version.")
        try:
            rows = json.loads(self.forecast_json)
        except (TypeError, ValueError):
            frappe.throw("Forecast JSON must be a JSON array.")
        if not isinstance(rows, list) or not rows:
            frappe.throw("Forecast version needs daily forecast rows.")
        try:
            to_mrp_demands(rows, self.name or "validation")
            origin = date.fromisoformat(str(self.forecast_origin))
            horizon = int(self.planning_horizon)
            if horizon <= 0: raise ValueError("Forecast horizon must be positive")
        except (PlanningError, TypeError, ValueError) as exc:
            frappe.throw(f"Invalid forecast version: {exc}")
        for row in rows:
            if not isinstance(row, dict) or not {"item_code", "forecast_origin", "forecast_date", "forecast_qty", "method", "horizon"}.issubset(row):
                frappe.throw("Forecast rows need item_code, origin, date, quantity, method and horizon.")
            if not frappe.db.exists("Item", row["item_code"]): frappe.throw(f"Unknown forecast Item {row['item_code']}")
            if str(row["forecast_origin"]) != str(origin) or not origin < date.fromisoformat(row["forecast_date"]) <= origin + timedelta(days=horizon):
                frappe.throw("Forecast rows must use the version origin and target dates within its future horizon.")
