"""Preserved historical coarse overlays; new calculation is intentionally unavailable."""
import frappe
from frappe.model.document import Document


COARSE_SCENARIO_NOTICE = (
    "Historical overlay only. Shortage and lateness metrics are unsupported for operational "
    "decisions. New coarse scenario calculations are unavailable; use the supported "
    "Production Control capacity comparison."
)
EVIDENCE_FIELDS = ("baseline_json", "input_json", "result_json")


class ScenarioUnsupportedError(frappe.ValidationError):
    error_code = "SCENARIO_UNSUPPORTED"


def reject_calculation():
    """One backend outcome for both direct controller and public API entry points."""
    frappe.throw(
        frappe._(COARSE_SCENARIO_NOTICE),
        ScenarioUnsupportedError,
        title=frappe._("Scenario calculation unavailable"),
    )


class LEDProductionScenario(Document):
    def validate(self):
        # Exact strings preserve legacy spacing, precision and unknown schemas.
        # Do not parse, normalize or recalculate existing evidence during a save.
        if self.is_new():
            return
        previous = self.get_doc_before_save()
        if not previous or any(self.get(field) != previous.get(field) for field in EVIDENCE_FIELDS):
            frappe.throw(frappe._("Historical scenario inputs and results are read-only."))

    @frappe.whitelist()
    def calculate(self):
        self.check_permission("write")
        reject_calculation()
