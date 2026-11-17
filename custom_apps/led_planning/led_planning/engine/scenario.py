"""Non-posting deterministic overlays over a production-control baseline."""
from decimal import Decimal
from copy import deepcopy


def _q(v): return Decimal(str(v or 0))

def simulate(baseline, inputs):
    data = deepcopy(baseline); notes = []
    delay = int(inputs.get("supplier_delay_days", 0) or 0)
    capacity = Decimal(str(inputs.get("capacity_factor", 1) or 1))
    if capacity <= 0: raise ValueError("capacity_factor must be positive")
    emergency = inputs.get("emergency_supply", {}) or {}
    shortage = inputs.get("component_shortage", {}) or {}
    demand_factor = Decimal(str(inputs.get("demand_factor", 1) or 1))
    priority_change = inputs.get("priority_change", {}) or {}
    affected, late, baseline_demand, scenario_demand = [], Decimal(0), Decimal(0), Decimal(0)
    baseline_shortage, scenario_shortage = Decimal(0), Decimal(0)
    for wo in data.get("work_orders", []):
        wo["scenario_remaining_qty"] = str(_q(wo["remaining_qty"]) * demand_factor)
        baseline_demand += _q(wo["remaining_qty"]); scenario_demand += _q(wo["scenario_remaining_qty"])
        blocked = Decimal(0)
        for material in wo.get("materials", []):
            item = material["item"]
            available = max(Decimal(0), _q(material["free_qty"]) + _q(emergency.get(item, 0)) - _q(shortage.get(item, 0)))
            need = _q(material["outstanding_qty"])
            material["scenario_shortage_qty"] = str(max(Decimal(0), need - available))
            blocked += max(Decimal(0), need - available)
            baseline_shortage += _q(material.get("shortage_qty")); scenario_shortage += max(Decimal(0), need - available)
        if blocked or delay or capacity != 1:
            affected.append({"work_order": wo["name"], "material_shortage_qty": str(blocked), "supplier_delay_days": delay, "capacity_factor": str(capacity), "priority": priority_change.get(wo["name"])})
            late += _q(wo["scenario_remaining_qty"])
    notes.append("Overlay only: no Stock, Work Order, reservation or purchase document was changed.")
    baseline_metrics = {"demand_quantity": str(baseline_demand), "material_shortage": str(baseline_shortage), "material_ready_date": None, "late_production_quantity": "0", "capacity_utilization": None, "capacity_factor": "1"}
    scenario_metrics = {"demand_quantity": str(scenario_demand), "material_shortage": str(scenario_shortage), "material_ready_date": None, "late_production_quantity": str(late), "capacity_utilization": None, "capacity_factor": str(capacity)}
    comparison = [{"measurement": label, "baseline": baseline_metrics[key], "scenario": scenario_metrics[key], "difference": str(_q(scenario_metrics[key]) - _q(baseline_metrics[key])) if key not in ("material_ready_date", "capacity_utilization") else None}
                  for key, label in (("demand_quantity", "Demand quantity"), ("material_shortage", "Material shortage"), ("material_ready_date", "Material-ready date"), ("late_production_quantity", "Late production quantity"), ("capacity_utilization", "Capacity utilization"), ("capacity_factor", "Capacity factor"))]
    return {"baseline_as_of": data.get("as_of_date"), "inputs": inputs, "affected_work_orders": affected,
            "late_quantity": str(late), "inventory_impact": {"emergency_supply": emergency, "component_shortage": shortage},
            "baseline_metrics": baseline_metrics, "scenario_metrics": scenario_metrics, "comparison": comparison,
            "assumptions": notes + ["Material-ready date and capacity utilization are null when the baseline lacks an eligible dated supply or calendar schedule; this model does not fabricate them.", "Priority changes rank affected Work Orders only; they do not reschedule ERPNext documents.", "Capacity factor is a coarse relative constraint; this is not an exact finite-capacity schedule."]}
