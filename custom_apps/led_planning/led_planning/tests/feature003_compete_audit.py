"""Independent readback of T038. Does not replay issuance or adjust expectations."""
from datetime import date, timedelta
from decimal import Decimal, ROUND_CEILING
import json
from pathlib import Path
import sys

import frappe
from led_planning.tests.feature003_compete import (
    COMPANY, FG, MANAGER, OTHER, PLANNER, RM, RUN, SITES, WH, attestation, connect, inspect, stock,
)


def forecast_totals(doc, business_date):
    daily = {date.fromisoformat(r["forecast_date"]): Decimal(r["forecast_qty"])
             for r in json.loads(doc.forecast_json) if r["item_code"] == FG}
    origin = date.fromisoformat(business_date)

    def total(start, end):
        qty = sum(daily[origin+timedelta(days=offset)] for offset in range(start, end+1))
        return int(qty.to_integral_value(rounding=ROUND_CEILING))

    # One finished unit requires one PCB through one standard module.
    return {"mts": total(1, 15), "larger": total(1, 15)+5, "later": total(1, 16), "mm": total(0, 7)}


def reconcile_fixture(fixture, site, business_date):
    plans = fixture["plans"]
    with connect(site):
        doc = frappe.get_doc("LED Forecast Version", fixture["forecast"])
        assert doc.status == "Approved" and doc.company == COMPANY and doc.dataset == "SYN-SO-20270101-v1"
        assert not frappe.db.count("Sales Order", {"docstatus": 1, "status": ["not in", ["Closed", "Cancelled"]]})
        assert not any(frappe.db.count(kind) for kind in ["Purchase Order", "Work Order"])
        for item, child in [(FG, "LED-MODULE-STANDARD"), ("LED-MODULE-STANDARD", RM)]:
            bom = frappe.get_doc("BOM", frappe.db.get_value("Item", item, "default_bom"))
            assert bom.docstatus == 1 and bom.company == COMPANY and bom.is_active
            assert bom.quantity == 1 and [r.stock_qty for r in bom.items if r.item_code == child] == [1]
        stock_id = stock()
        assert stock_id == fixture["stock"]
        qty = int(stock_id.actual_qty)
        demand = forecast_totals(doc, business_date)
        for key, case in plans.items():
            assert case["owner"] == PLANNER and key in demand
            assert Decimal(case["gross"]) == demand[key] and Decimal(case["credit"]) == qty
            assert sum(Decimal(row["qty"]) for row in case["shared"]) + qty == demand[key]
            assert WH in case["scope"]
        assert set(plans["larger"]["scope"]) < set(plans["mts"]["scope"])
        assert plans["larger"]["shared"][0]["key"] == plans["mts"]["shared"][0]["key"]
        assert plans["later"]["shared"][0]["key"] != plans["mts"]["shared"][0]["key"]
        return {"dataset": doc.dataset, "forecast": doc.name, "independent_pcb_gross": demand,
                "physical_opening": stock_id, "foreign_forecast_denial": fixture["foreign_forecast_denial"]}


def audit(folder):
    events = [json.loads(line) for line in (folder/"events.jsonl").read_text().splitlines()]
    fixture = json.loads((folder/"plans.json").read_text())
    proof = events[0]
    site = proof["site"]
    assert site in SITES
    original = {k: v for k, v in proof.items() if k != "case"}
    assert attestation(site) == original and not proof["profile_enabled"]
    result = {"profile": original, **reconcile_fixture(fixture, site, proof["business_date"])}
    winner = "mts" if site == SITES[0] else "mm"
    assert events[-1] == {"case": "finished", "pin": original, "winner": winner}
    plan = fixture["plans"][winner]
    rows = {r["index"]: r for r in plan["eligible"]}
    expected = sorted(rows, key=lambda idx: rows[idx]["item"] != RM)[:8]
    status = inspect(site, plan, 3, expected)
    shared = sum(Decimal(row["qty"]) for row in plan["eligible"] if row["item"] == RM)
    assert shared == Decimal(status["shared_issued"])
    unissued = Decimal(plan["gross"]) - 10 - shared
    assert unissued >= 0
    ineligible = [r for r in plan["shared"] if r["index"] not in rows]
    assert all(row["date"] < proof["business_date"] for row in ineligible)
    assert sum(Decimal(r["qty"]) for r in ineligible) == unissued
    assert unissued == 0 if winner == "mts" else unissued > 0
    cases = [e for e in events if e.get("result") == "pass"]
    races = [e for e in events if "sessions" in e]
    assert len(set(c["case"] for c in cases)) == len(cases) == 15
    assert len(races) == 11
    assert {event["case"] for event in races} == {case["case"] for case in cases if "committed" in case}
    metrics, contested = [], []
    for event in races:
        barrier = event["barrier"]
        assert len({barrier[k] for k in ("holder", "waiting", "observer")}) == 3
        if barrier["wait"] == "Company advisory lock":
            assert barrier["state"] == "User lock"
        else:
            assert "what-if" in barrier["denied_during_fence"]
        for session in event["sessions"]:
            assert session["pin"] == proof["source"] and session["locks_released"]
            assert session["actor"] == (MANAGER if session["job"]["op"] == "activate" else PLANNER)
            metrics.append(dict(**session["metrics"], instrumented_request_seconds=session["seconds"]))
        contested.append({"case": event["case"], "barrier": barrier,
            "outcomes": [s.get("out") or s["reason"] for s in event["sessions"]]})
    assert cases[-1]["committed"] == status
    other = json.loads((folder/"other.json").read_text())
    assert other["company"] == OTHER and other["gross"] == other["qty"] == 10 and not other["credited"]
    with connect(site):
        assert not frappe.db.count("Material Request", {"company": OTHER})
        assert not frappe.db.exists("LED Operational Release", OTHER)
        for alt, details in fixture["plans"].items():
            run = frappe.get_doc(RUN, details["name"])
            review = json.loads(run.review_json or "{}")
            linked = {int(idx) for idx, r in review.items() if r.get("draft")}
            assert linked == (set(expected) if alt == winner else set())
    result.update(winner=winner, committed=status, second_company=other,
        eligible_pcb_qty=str(shared), past_due_unreleased_pcb=str(unissued),
        competing_attempts=contested, tests=[c["case"] for c in cases],
        timings={key: {"min": min(row[key] for row in metrics), "max": max(row[key] for row in metrics)}
                 for key in ("fence_acquisition_seconds", "named_lock_acquisition_seconds",
                             "aggregate_acquisition_seconds", "lock_hold_seconds",
                             "instrumented_request_seconds", "rows_scanned")},
        timing_note="Instrumented requests include barrier and test-window waits. The coordinator starts its hold timer before advisory acquisition.",
        limits="Only Company A has a certified Forecast. Company B receives zero A stock credit, rejects the foreign forecast and the real what-if issue, and contends on the source fence. There are no simultaneous successful releases in two Companies.",
        **{"pass": len(cases), "fail": 0, "error": 0, "skip": 0})
    return result


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), default=str, indent=2))
