"""T038. Real competing operational requests against fresh authorized clones.

Run as a module, from Bench sites/. Each worker starts a separate Frappe
process. Barriers pause after the clean writer and after the complete fence.
The observer must see the other SQL request waiting before the holder proceeds.
No timeout/sleep is a passing condition. All document and authority writes use
the normal controllers. The private candidate profile requires isolation.
"""
import argparse
from contextlib import contextmanager
from decimal import Decimal as D
import json
import multiprocessing
from pathlib import Path
import time
from unittest.mock import patch

import frappe

from led_planning.services import release_control as control, release_sources as sources
from led_planning.tests.feature003_isolation import assert_isolated_site

COMPANY = "LED Manufacturing Demo"
OTHER = "LED F003 Company B"
FG = "LED-DOWNLIGHT-12W"
RM = "RM-LED-PCB-ALUMINUM"
WH = "Finished Goods - LMD"
EXTRA = "Stores - LMD"
PLANNER = "led.f003.planner@example.invalid"
MANAGER = "led.f003.manager@example.invalid"
RUN = "LED MRP Run"
CLAIM = "LED Replenishment Claim"
SITES = ("led-f003-one17.localhost", "led-f003-two17.localhost")


@contextmanager
def connect(site, user="Administrator"):
    assert site in SITES and __debug__
    frappe.init(site=site, sites_path=str(Path.cwd()))
    frappe.connect()
    try:
        identity = assert_isolated_site()
        assert identity["site"] == site and frappe.conf.led_release_enabled is False
        frappe.set_user(user)
        yield identity
    finally:
        frappe.db.rollback()
        frappe.destroy()


def attestation(site):
    with connect(site) as identity:
        return {"site": site, "database": identity["database"], "profile": sources.PROFILE,
                "profile_enabled": False, "source": sources.source_digest(),
                "runtime": sources.runtime_digest(), "schema": sources.schema_digest(frappe.db),
                "manifest": sources.manifest_digest(), "business_date": frappe.utils.nowdate()}


def stock():
    rows = frappe.get_all("Stock Ledger Entry", fields=["name", "voucher_no", "voucher_detail_no",
        "item_code", "warehouse", "actual_qty", "is_cancelled", "company", "voucher_type"])
    assert len(rows) == 1
    row = rows[0]
    assert (row.item_code, row.warehouse, row.actual_qty, row.company, row.is_cancelled,
            row.voucher_type) == (RM, WH, 10, COMPANY, 0, "Stock Entry")
    se = frappe.get_doc("Stock Entry", row.voucher_no)
    assert se.docstatus == 1 and se.purpose == "Material Receipt"
    assert len(se.items) == 1 and se.items[0].name == row.voucher_detail_no
    assert frappe.db.get_value("Bin", dict(item_code=RM, warehouse=WH), "actual_qty") == 10
    assert not frappe.db.count("Stock Reservation Entry") and not frappe.db.count("LED MTS Allocation")
    return row


def prepare(site):
    from led_planning.tests.feature003_native import ensure_personas
    with connect(site):
        assert not frappe.db.count("Material Request") and not frappe.db.count(control.DOCTYPE)
        ensure_personas()
        if not frappe.db.exists("Stock Entry Type", "Material Receipt"):
            frappe.get_doc(dict(doctype="Stock Entry Type", name="Material Receipt",
                purpose="Material Receipt", is_standard=1)).insert()
        if not frappe.db.exists("Company", OTHER):
            frappe.get_doc(dict(doctype="Company", company_name=OTHER, abbr="FCB", country="Vietnam",
                default_currency="VND", is_group=0, enable_perpetual_inventory=1,
                create_chart_of_accounts_based_on="Standard Template", chart_of_accounts="Standard")).insert()
        frappe.db.commit()
    with connect(site, "led.f003.warehouse@example.invalid"):
        if not frappe.db.count("Stock Ledger Entry"):
            assert not frappe.db.count("Stock Entry")
            se = frappe.get_doc(dict(doctype="Stock Entry", stock_entry_type="Material Receipt",
                purpose="Material Receipt", company=COMPANY, items=[dict(item_code=RM, qty=10,
                t_warehouse=WH, basic_rate=10000, expense_account="Stock Adjustment - LMD")]))
            se.insert()
            se.submit()
            stock()
            frappe.db.commit()
    with connect(site):
        rows = frappe.get_all("LED Forecast Version", filters={"status": "Approved",
            "company": COMPANY}, pluck="name")
        assert len(rows) == 1
        forecast = rows[0]
        ledger = stock()
        other_wh = frappe.db.get_value("Warehouse", {"company": OTHER, "disabled": 0, "is_group": 0})
        assert other_wh
    with connect(site, PLANNER):
        from led_planning.adapters import material_planning
        today = frappe.utils.nowdate()
        mm = {"forecast_version": forecast, "warehouses": [WH],
              "material_planning": {"purchase_warehouse": WH, "items": [FG],
              "from_date": today, "to_date": str(frappe.utils.add_days(today, 7))}}
        try:
            material_planning.preview(OTHER, today, dict(mm, warehouses=[other_wh],
                material_planning=dict(mm["material_planning"], purchase_warehouse=other_wh)))
        except frappe.ValidationError as exc:
            assert "belong to the selected company" in str(exc)
            foreign = str(exc)
        else:
            raise AssertionError("Second Company accepted a foreign forecast")
    plans = {}
    with connect(site, PLANNER):
        preview = material_planning.preview(COMPANY, today, mm)
        name = material_planning.save(COMPANY, today, mm, preview["snapshot_digest"])["run"]
        plans["mm"] = describe(frappe.get_doc(RUN, name))
        frappe.db.commit()
    for key, scope, lead, safety in [
            ("mts", [WH, EXTRA], 14, 0), ("larger", [WH], 14, 5), ("later", [WH], 15, 0)]:
        with connect(site, PLANNER):
            inputs = dict(warehouses=scope, mts=dict(forecast_version=forecast, items=[FG],
                fg_warehouse=WH, stale_policy="drop_past_targets", default_policy=dict(
                review_days=1, lead_days=lead, order_multiple=1, safety_stock=dict(type="fixed", qty=safety))))
            run = frappe.get_doc(dict(doctype=RUN, title="F003 competing " + key, company=COMPANY,
                mode="ERPNext", as_of_date=today, horizon_days=28, input_json=json.dumps(inputs)))
            run.insert()
            run.execute_planning()
            plans[key] = describe(run)
            frappe.db.commit()
    main, larger, later = [plans[key]["shared"][0] for key in ("mts", "larger", "later")]
    assert main["key"] == larger["key"] != later["key"]
    assert D(main["qty"]) + 5 == D(larger["qty"])
    assert all(row["key"] != main["key"] for row in plans["mm"]["shared"])
    return {"site": site, "forecast": forecast, "plans": plans, "stock": ledger, "other_company": OTHER,
            "foreign_forecast_denial": foreign, "other_wh": other_wh}


def describe(run):
    from led_planning.engine.material_planning import purchase_rows
    snap, result = json.loads(run.snapshot_json), json.loads(run.result_json)
    assert run.owner == PLANNER and D(str(snap["available_stock"][RM])) == 10
    requirements = [r for r in result["requirements"] if r["item"] == RM]
    gross = sum(D(r["gross_qty"]) for r in requirements)
    credit = sum(D(a["qty"]) for r in requirements for a in r["allocations"] if a["source"] == "Opening stock")
    purchases = [dict(index=i, key=control.obligation_key(COMPANY, rec, WH), **rec)
                 for i, rec in enumerate(result["recommendations"]) if rec["action"] == "Purchase"]
    shared = [r for r in purchases if r["item"] == RM]
    assert shared and credit == 10 and sum(D(r["qty"]) for r in shared) == gross - 10
    if snap.get("material_planning"):
        actionable = {row["index"] for row in purchase_rows(snap, result) if row["actionable"]}
        purchases = [r for r in purchases if r["index"] in actionable]
        assert len([r for r in purchases if r["item"] == RM]) >= 2
    return {"name": run.name, "owner": run.owner, "scope": snap["warehouses"], "gross": gross,
            "credit": credit, "shared": shared, "eligible": purchases}


def request(job):
    if job["op"] == "other":
        # No second certified Forecast exists. Use the real coordinator on the
        # distinct Company, proving contention separately from mode admission.
        assert frappe.db.exists("Company", OTHER)
        denied = None
        if "generic" in job:
            from led_planning.tests.feature003_compete_other import require_denial
            denied = require_denial(job["generic"])
        with sources.boundary(OTHER) as proof:
            with sources.fresh_reader(proof):
                assert not frappe.db.exists(control.DOCTYPE, OTHER)
                assert not frappe.db.count("Material Request", {"company": OTHER})
            return {"state": "Inactive", "company": OTHER, **({"what_if_denied": denied} if denied else {})}
    run = frappe.get_doc(RUN, job["run"])
    rev = job["rev"]
    if job["op"] == "activate":
        return control.activate(run.name, rev, str(run.modified))
    row = job["index"]
    if job["mm"]:
        return run.create_material_purchase_requests([row], rev)[0]
    return run.create_recommendation_draft(row, WH, rev)


def receive(pipe, timeout=600):
    assert pipe.poll(timeout), "Worker barrier did not progress"
    return pipe.recv()


def worker(site, job, holder, pipe):
    """Synchronize actual release services without altering their lock logic."""
    result = dict(job=job, actor=job["actor"], pin=sources.source_digest())
    clean, fence = sources._clean_writer, sources.fence
    proofs = []

    def prepared(writer):
        clean(writer)
        pipe.send(("ready", writer.sql("SELECT CONNECTION_ID()")[0][0]))
        assert receive(pipe) == "start"

    def fenced(proof):
        fence(proof)
        proofs.append(proof)
        if holder:
            pipe.send(("fenced", None))
            assert receive(pipe) == "continue"

    with connect(site, job["actor"]), sources.candidate_profile(), \
            patch.object(sources, "_clean_writer", prepared), patch.object(sources, "fence", fenced):
        started = time.monotonic()
        try:
            out = request(job)
        except Exception as error:
            result.update(error=type(error).__name__, reason=str(error))
            frappe.db.rollback()
        else:
            frappe.db.commit()
            result.update(out=out)
        result.update(seconds=time.monotonic()-started)
        if proofs:
            proof, = proofs
            assert proof.cleanups_done and not proof.held and not frappe.local.led_replenishment_locks
            result["metrics"] = {k: v for k, v in proof.metrics.items() if k != "scans"}
            result["locks_released"] = True
        pipe.send(("done", result))


def pair(site, first, second):
    ctx = multiprocessing.get_context("spawn")
    a, b = ctx.Pipe()
    c, d = ctx.Pipe()
    processes = [ctx.Process(target=worker, args=(site, job, holder, pipe))
                 for job, holder, pipe in [(first, True, b), (second, False, d)]]
    for p in processes:
        p.start()
    b.close()
    d.close()
    try:
        with connect(site):
            (ra, owner), (rb, waiter) = receive(a), receive(c)
            assert ra == rb == "ready", (ra, owner, rb, waiter)
            observer = frappe.db.sql("SELECT CONNECTION_ID()")[0][0]
            assert len({owner, waiter, observer}) == 3
            # Keep the global host window limited to the actual competing
            # transactions. Neither process has taken an advisory lock yet.
            with coordinator_window():
                a.send("start")
                assert receive(a)[0] == "fenced"
                denial = None
                if "other" in (first["op"], second["op"]):
                    from led_planning.tests.feature003_compete_other import require_denial
                    second_company = first if first["op"] == "other" else second
                    frappe.set_user(PLANNER)
                    denial = require_denial(second_company["generic"])
                    frappe.db.rollback()
                c.send("start")
                # Never assume the other request is waiting based on elapsed time.
                deadline = time.monotonic() + 8
                cross = "other" in [first["op"], second["op"]]
                while time.monotonic() < deadline:
                    current = next((r for r in frappe.db.sql("SHOW FULL PROCESSLIST")
                                    if r[0] == waiter), None)
                    if current and current[7] and (
                            ("FOR UPDATE" in current[7] and "tabBOM" in current[7]) if cross
                            else ("GET_LOCK" in current[7] and "led-release:" in current[7]
                                  and "user lock" in str(current[6]).lower())):
                        break
                else:
                    raise AssertionError("No observed server contention")
                a.send("continue")
                barrier = {"holder": owner, "waiting": waiter, "observer": observer,
                           "state": current[6], "wait": "BOM range" if cross else "Company advisory lock"}
                if cross:
                    barrier["denied_during_fence"] = denial
                (ra, owner), (rb, waiter) = receive(a), receive(c)
                assert ra == rb == "done"
        return {"barrier": barrier, "sessions": [owner, waiter]}
    finally:
        a.close()
        c.close()
        for p in processes:
            p.join(30)
            if p.is_alive():
                p.terminate()
                p.join()


def solo(site, job):
    with connect(site, job["actor"]), sources.candidate_profile(), coordinator_window():
        output = request(job)
        frappe.db.commit()
        return output


def inspect(site, plan, rev, indexes):
    with connect(site):
        stock()
        assert frappe.db.count(control.DOCTYPE) == 1
        release = frappe.get_doc(control.DOCTYPE, COMPANY)
        assert release.active_run == plan["name"] and release.revision == rev
        manifest = json.loads(release.issued_manifest_json)
        history = json.loads(release.history_json)
        assert len(history) == rev and history[-1]["actor"] == MANAGER
        run = frappe.get_doc(RUN, release.active_run)
        reviews = json.loads(run.review_json or "{}")
        n = len(indexes)
        assert len(manifest) == n == len({m["obligation_key"] for m in manifest})
        assert n == len({m["claim"] for m in manifest}) == len({m["material_request"] for m in manifest})
        assert n == frappe.db.count(CLAIM) == frappe.db.count("Material Request") == frappe.db.count("Material Request Item")
        assert {m["recommendation_index"] for m in manifest} == set(indexes)
        rows = {row["index"]: row for row in plan["eligible"]}
        for m in manifest:
            idx = m["recommendation_index"]
            row, review = rows[idx], reviews[str(idx)]
            claim = frappe.get_doc(CLAIM, m["claim"])
            mr = frappe.get_doc("Material Request", m["material_request"])
            child, = mr.items
            assert review["obligation_key"] == m["obligation_key"] == row["key"]
            assert review["history"][0]["user"] == MANAGER and review["status"] == "Approved"
            assert review["release_revision"] == rev and review["decision_digest"] == release.decision_digest
            assert mr.name == claim.native_name == review["draft"] and claim.state == "Active"
            assert mr.company == COMPANY == claim.company and mr.owner == PLANNER and mr.docstatus == 0
            assert claim.source_run == run.name and claim.recommendation_index == idx
            assert mr.material_request_type == claim.action == row["action"]
            assert child.item_code == row["item"] == claim.item_code
            assert child.warehouse == claim.warehouse == WH
            assert child.parent == mr.name and child.name == m["material_request_item"]
            assert child.stock_uom == child.uom == m["stock_uom"] and child.conversion_factor == 1
            assert str(child.schedule_date) == str(claim.requirement_date) == row["date"]
            assert claim.demand_id == row["demand_id"]
            assert (D(row["qty"]) == D(str(claim.covered_qty)) == D(m["stock_qty"])
                    == D(str(child.stock_qty)) == D(str(child.qty)))
        issued = sum(D(rows[i]["qty"]) for i in indexes if rows[i]["item"] == RM)
        assert issued <= D(str(plan["gross"])) - 10
        return {"active": release.active_run, "revision": rev, "history_count": len(history),
                "manifest": manifest, "shared_issued": str(issued), "shared_stock": 10, "distinct_docs": n}


@contextmanager
def coordinator_window():
    # Same MariaDB host, advisory names shared between disposable sites.
    import fcntl
    with open("/tmp/f003-coordinator.lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def run_cases(site, fixture, stream):
    plans = fixture["plans"]
    winner = "mts" if site == SITES[0] else "mm"
    rival = "mm" if winner == "mts" else "mts"
    plan = plans[winner]
    rows = sorted(plan["eligible"], key=lambda row: row["item"] != RM)
    selected = [row["index"] for row in rows[:7]]
    assert len(selected) == 7 and len(rows) >= 8
    other_row = next(row["index"] for row in plans[rival]["eligible"] if row["item"] == RM)
    larger = plans["larger"]["shared"][0]["index"]
    later = plans["later"]["shared"][0]["index"]
    previous = [json.loads(line) for line in stream.read_text().splitlines()] if stream.exists() else []
    complete = {case["case"] for case in previous if case.get("result") == "pass"}
    original = attestation(site)

    def record(entry):
        with stream.open("a") as out:
            out.write(json.dumps(entry, default=str) + "\n")
        print(entry["case"], entry.get("result", ""), flush=True)

    record({"case": "attestation", **original})

    def task(key, op, revision, idx=None):
        return {"actor": PLANNER if op == "issue" else MANAGER, "op": op, "rev": revision,
                "run": plans[key]["name"], "index": idx, "mm": key == "mm"}

    def approve(key, revision, indexes):
        label = "manager review " + key
        if label in complete:
            return
        with coordinator_window(), connect(site, MANAGER), sources.candidate_profile():
            run = frappe.get_doc(RUN, plans[key]["name"])
            if key == "mm":
                run.review_material_purchases(indexes, "Approved", revision)
            else:
                control.review(run, indexes, "Approved", revision,
                    lambda: [run._review_recommendation_legacy(idx, "Approved") for idx in indexes])
            frappe.db.commit()
            record({"case": label, "result": "pass", "run": run.name, "indexes": indexes,
                    "actor": MANAGER, "revision": revision})

    expected = set()

    def race(label, first, second, outcomes, active=winner, revision=3):
        for job, expected_outcome in zip((first, second), outcomes, strict=True):
            if expected_outcome == "created":
                expected.add(job["index"])
        if label in complete:
            return
        event = pair(site, first, second)
        event["case"] = label
        record({**event, "result": "observed"})
        for result, outcome in zip(event["sessions"], outcomes, strict=True):
            assert result["pin"] == original["source"] and result["locks_released"]
            if outcome == "denied":
                assert "out" not in result and result["error"] in ("ValidationError", "PlanningError")
                assert any(word in result["reason"].lower() for word in (
                    "operational revision changed", "no current operational authority", "needs review",
                    "replan", "requires review", "require review")), result
            elif outcome == "activated":
                assert result["out"]["active_run"] == plans[active]["name"]
                assert result["out"]["revision"] == revision
            elif outcome == "inactive":
                assert result["out"]["state"] == "Inactive" and result["out"]["company"] == OTHER
                if "generic" in result["job"]:
                    assert "what-if" in result["out"]["what_if_denied"]
            else:
                assert result["out"]["existing"] is (outcome == "reused")
        check = inspect(site, plans[active], revision, expected)
        if "reused" in outcomes:
            assert len({row["out"]["name"] for row in event["sessions"]}) == 1
        record({"case": label, "result": "pass", "committed": check})

    # Every losing candidate was separately approved while that run was
    # authoritative. The contention cannot be decided merely by missing review.
    race("larger activation vs later", task("larger", "activate", 0), task("later", "activate", 0),
         ["activated", "denied"], "larger", 1)
    race("activation retry vs stale revision", task("larger", "activate", 1), task("later", "activate", 0),
         ["activated", "denied"], "larger", 1)
    if winner == "mts":
        larger_match = next(row for row in plans["larger"]["eligible"] if row["key"] == rows[4]["key"])
        assert D(larger_match["qty"]) > D(rows[4]["qty"])
        larger = larger_match["index"]
    approve("larger", 1, [larger])
    race("rival activation vs winner", task(rival, "activate", 1), task(winner, "activate", 1),
         ["activated", "denied"], rival, 2)
    approve(rival, 2, [other_row])
    race("winner activation vs rival", task(winner, "activate", 2), task(rival, "activate", 2),
         ["activated", "denied"])
    approve(winner, 3, selected + [rows[7]["index"]])

    def issue(index):
        return task(winner, "issue", 3, selected[index])

    race("same stock overlapping models", task(rival, "issue", 2, other_row), issue(0),
             ["denied", "created"])
    race("equal key equal quantity", issue(1), issue(1), ["created", "reused"])
    race("different keys same plan", issue(2), issue(3), ["created", "created"])
    race("current vs competing subset", issue(4), task("larger", "issue", 1, larger), ["created", "denied"])
    from led_planning.tests.feature003_compete_other import other_run
    path = stream.with_name("other.json")
    if not path.exists():
        path.write_text(json.dumps(other_run(site)))
    other = dict(op="other", actor=PLANNER, generic=json.loads(path.read_text()))
    assert other["generic"]["site"] == site
    race("Company A then B", issue(5), other, ["created", "inactive"])
    race("Company B then A", other, issue(6), ["inactive", "created"])
    # Persisted winner always takes its real retry route. A different run
    # presenting the current revision cannot reuse or enlarge its coverage.
    label = "exact lost responses and stale keys"
    if label not in complete:
        prior = inspect(site, plan, 3, expected)
        # A lost-response retry is a new request on a new connection.
        # Existing-only inspection uses native row locks without the candidate profile.
        with connect(site, PLANNER):
            run = frappe.get_doc(RUN, plan["name"])
            if winner == "mm":
                outputs = run.create_material_purchase_requests(selected, 3)
            else:
                outputs = control.issue(run, selected, WH, 3)
            assert not frappe.db.transaction_writes
            frappe.db.commit()
            assert all(o["existing"] for o in outputs)
            assert {o["name"] for o in outputs} == {m["material_request"] for m in prior["manifest"]}
        rejected = []
        for key, row in [("later", later), ("larger", larger), (rival, other_row)]:
            try:
                solo(site, task(key, "issue", 3, row))
            except Exception as exc:
                assert type(exc).__name__ in ("ValidationError", "PlanningError")
                rejected.append({"run": plans[key]["name"], "reason": str(exc)})
            else:
                raise AssertionError("Competing coverage admitted")
        assert inspect(site, plan, 3, expected) == prior
        record({"case": label, "result": "pass", "rejected": rejected, "reused": outputs})
    # Reverse the interleaving with fresh rows and the same competing
    # reviewed plan. Both eligible and obsolete candidate go first.
    extra = rows[7]["index"]
    race("opposite issuance order", task(winner, "issue", 3, extra),
         task(rival, "issue", 2, other_row), ["created", "denied"])
    assert original == attestation(site)
    record({"case": "finished", "pin": original, "winner": winner})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", choices=SITES)
    parser.add_argument("plans", type=Path)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    if not args.plans.exists():
        args.plans.write_text(json.dumps(prepare(args.site), default=str, indent=2))
    run_cases(args.site, json.loads(args.plans.read_text()), args.log)
