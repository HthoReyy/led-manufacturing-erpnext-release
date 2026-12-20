"""Compare what Features 003-005 answer on the demo site with the Feature 005 code and with the 006-008 code.

Both run the same read requests, as the same users, on the same database. Nothing is written.
Usage: compare-reads.py --output FILE   (internal: compare-reads.py --side SOURCE FILE CACHE)
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

BENCH = Path("/workspace/development/lmd-bench")
RUNTIME = BENCH / "verification/f006-runtime-20261221"
SITE, DATABASE, COMPANY = "led-f006-demo.localhost", "led_f006_demo_20261221", "LED Manufacturing Demo"
SIDES = {"feature005": "feature005-specification", "feature006-008": "feature006-008-implementation"}
TIMES = {"retrieved_at", "read_at", "generated_at", "elapsed", "seconds", "timing", "checked_at"}


def plain(value):
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items() if k not in TIMES}
    return [plain(v) for v in value] if isinstance(value, list | tuple) else value if isinstance(value, int | float | bool | None) else str(value)


def read(source, output, only):
    import frappe
    import led_planning

    assert Path(led_planning.__file__).resolve().is_relative_to(BENCH / source), "Wrong application source"
    os.chdir(RUNTIME / "sites")
    frappe.init(SITE, sites_path=str(RUNTIME / "sites"))
    frappe.connect()
    assert frappe.db.sql("SELECT DATABASE()")[0][0] == DATABASE
    frappe.db.sql("SET SESSION TRANSACTION READ ONLY")
    frappe.db.commit()
    from led_planning.adapters import forecast_version, lineage, material_planning, mts, planning_dashboard, procurement_planning

    version = frappe.get_all("LED Forecast Version", filters={"company": COMPANY, "status": "Approved"}, pluck="name", order_by="name desc", limit=1)[0]
    runs = frappe.get_all("LED MRP Run", filters={"company": COMPANY}, fields=["name", "input_json", "horizon_days"], order_by="name desc")
    material = next(r for r in runs if "material_planning" in (r.input_json or ""))
    finished = next((r for r in runs if '"mts"' in (r.input_json or "")), None)
    proposals = frappe.get_all("LED Procurement Proposal", filters={"company": COMPANY}, pluck="name", order_by="name desc", limit=12)
    today = frappe.utils.nowdate()
    calls = {f"dashboard {n}": (planning_dashboard.get_view, (n, json.dumps({"company": COMPANY}))) for n in
             ("overview", "run_choices", "forecast_drafts", "approved_forecasts", "native_requests", "record_links")}
    calls.update({f"dashboard {n} {material.name}": (planning_dashboard.get_view, (n, json.dumps({"company": COMPANY, "workflow": "MM", "run_id": material.name})))
                  for n in ("overview", "material_shortages", "uncovered")})
    calls.update({f"proposal {n}": (procurement_planning.get_proposal, (n,)) for n in proposals})
    calls.update({f"release availability {n}": (procurement_planning.get_release_availability, (n,)) for n in proposals[:4]})
    calls.update({"runs": (procurement_planning.find_runs, (COMPANY,)), "requirements": (procurement_planning.get_requirements, (material.name,)),
        "proposals": (procurement_planning.list_proposals, (COMPANY,)), "payments": (procurement_planning.get_payment_projection, (COMPANY,)),
        "saved material plan": (material_planning.saved_rows, (material.name,)), "new material plan": (material_planning.preview, (COMPANY, today, material.input_json)),
        "forecast list": (forecast_version.list_records, (COMPANY,)), "forecast": (forecast_version.get, (version,))})
    if finished:
        calls["new MTS plan"] = (mts.preview, (COMPANY, today, finished.horizon_days, finished.input_json))
    if only:  # The same planning inputs with the forecast that belongs to this site.
        fresh = lambda text: json.dumps({**json.loads(text), "forecast_version": version})
        mtsin = json.loads(finished.input_json) if finished else None
        if mtsin:
            mtsin["mts"]["forecast_version"] = version
            calls["new MTS plan"] = (mts.preview, (COMPANY, today, finished.horizon_days, json.dumps(mtsin)))
        calls["new material plan"] = (material_planning.preview, (COMPANY, today, fresh(material.input_json)))
    plans = frappe.get_all("Production Plan", filters={"company": COMPANY}, pluck="name", order_by="name desc", limit=3)
    calls.update({f"linked plan {n}": (lineage.inspect_plan, (n,)) for n in plans})
    calls = {k: v for k, v in calls.items() if not only or k in ("new material plan", "new MTS plan", "forecast")}
    answers = {}
    for user in ("planner", "manager", "purchasing", "auditor"):
        frappe.set_user(f"led.f006.{user}@example.invalid")
        for label, (call, args) in calls.items():
            try:
                answers[f"{user}: {label}"] = plain(json.loads(frappe.as_json(call(*args))))
            except Exception as error:
                answers[f"{user}: {label}"] = {"refused": type(error).__name__, "text": str(error)[:300]}
            frappe.db.rollback()
            frappe.local.message_log = []
    Path(output).write_text(json.dumps(answers))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--only-forecast", action="store_true", help="Only the reads that need a forecast of this site")
    parser.add_argument("--side", nargs=2)
    options = parser.parse_args()
    if options.side:
        return read(*options.side, options.only_forecast)
    import redis
    port, parts, jobs = 16506, {}, {}
    for number, (side, source) in enumerate(SIDES.items(), 5):  # A cache of its own: the two versions have different hooks.
        redis.Redis(port=port, db=number).flushdb()
        parts[side] = options.output.with_suffix(f".{side}.json")
        jobs[side] = subprocess.Popen([sys.executable, "-W", "ignore", "-B", __file__, "--side", source, str(parts[side]), *(["--only-forecast"] if options.only_forecast else [])],
            env={**os.environ, "PYTHONPATH": str(BENCH / source / "custom_apps/led_planning"), "FRAPPE_REDIS_CACHE": f"redis://127.0.0.1:{port}/{number}"})
    codes = {side: job.wait() for side, job in jobs.items()}
    for number in (5, 6):
        redis.Redis(port=port, db=number).flushdb()
    assert not any(codes.values()), codes
    old, new = (json.loads(parts[side].read_text()) for side in SIDES)
    different = [k for k in old if old[k] != new.get(k)]
    errors = [k for k, v in new.items() if isinstance(v, dict) and v.get("refused") not in (None, "PermissionError")]
    result = {"requests": len(old), "same_requests": old.keys() == new.keys(), "different": different, "answered": sum(1 for v in new.values() if not (isinstance(v, dict) and "refused" in v)),
              "refused_permission": sum(1 for v in new.values() if isinstance(v, dict) and v.get("refused") == "PermissionError"), "other_errors": {k: new[k] for k in errors}}
    options.output.write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1)[:3000])
    raise SystemExit(bool(different) or not result["same_requests"])


if __name__ == "__main__":
    main()
