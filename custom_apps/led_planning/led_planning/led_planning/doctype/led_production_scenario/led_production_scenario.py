import json
import frappe
from frappe.model.document import Document
from led_planning.adapters.execution import production_control
from led_planning.engine.scenario import simulate


class LEDProductionScenario(Document):
    @frappe.whitelist()
    def calculate(self):
        self.check_permission("write")
        if self.is_new() or self.status != "Draft": frappe.throw("Save a draft scenario before calculating.")
        try:
            baseline = production_control(self.company, self.from_date, self.to_date)
            result = simulate(baseline, json.loads(self.input_json))
            if self.baseline_mrp_run:
                run = frappe.get_doc("LED MRP Run", self.baseline_mrp_run)
                run.check_permission("read")
                if run.company != self.company or run.status != "Calculated":
                    frappe.throw("Baseline MRP Run must be calculated for this company.")
                mrp = json.loads(run.result_json)
                result["mrp_baseline"] = {"run": run.name, "shortage_count": len(mrp.get("shortages", [])),
                                          "recommendation_count": len(mrp.get("recommendations", [])),
                                          "immutable_snapshot": True}
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            frappe.throw(f"Invalid non-posting scenario: {exc}")
        self.baseline_json = frappe.as_json(baseline, indent=2)
        self.result_json = frappe.as_json(result, indent=2)
        self.status = "Calculated"
        self.save()
        return result
