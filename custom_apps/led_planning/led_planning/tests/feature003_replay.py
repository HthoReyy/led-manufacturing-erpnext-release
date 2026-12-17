"""Owner-authorized final-source chain. Run as a module from Bench/sites.

Only new disposable identities may execute this script. Never reset a site.
Each release call ends with its own outer request commit. Native transactions
retain the same separation of duties as Desk. Checkpoints are append-only.
"""
import json
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

import frappe

from led_planning.services import release_control as control, release_sources as sources
from led_planning.tests.feature003_isolation import assert_isolated_site
from led_planning.tests.feature003_native import NativeChain, q
from led_planning.tests.feature003_release_site import commit_request, replan_and_transition

COMPANY = "LED Manufacturing Demo"
WAREHOUSE = "Finished Goods - LMD"
FORECAST = "LED-FC-00001"
ITEM = "LED-DOWNLIGHT-12W"


def write(label, value):
    with (out / (label + ".json")).open("x") as f:
        json.dump(value, f, indent=2, default=str)


def load(label):
    return json.loads((out / (label + ".json")).read_text())


def pin():
    identity = assert_isolated_site()
    setup = load("setup")
    actual = {"source": sources.source_digest(), "schema": sources.schema_digest(frappe.db),
              "runtime": sources.runtime_digest(), "manifest": sources.manifest_digest()}
    assert all(actual[k] == setup[k] for k in ("schema", "runtime"))
    assert actual["manifest"] == "8ee84d65db40cf108fbba6c6279839f99dd8c12c720550f47ca8acfa8ad34be9"
    assert actual["source"] == "240113ae0ae2dc9ceab205fd301d4ebedf9b90940be75faeb23070a48fc29213"
    if (out / "attested.json").exists():
        assert load("attested")["pins"] == actual
    else:
        write("attested", {"identity": identity, "pins": actual, "profile": sources.PROFILE,
                           "enabled": frappe.conf.led_release_enabled})
    frappe.db.rollback()
    return actual


def planning_run(title, inputs):
    frappe.set_user(users["planner"])
    run = frappe.get_doc({"doctype": "LED MRP Run", "title": title, "mode": "ERPNext",
        "company": COMPANY, "as_of_date": frappe.utils.nowdate(), "horizon_days": 28,
        "input_json": inputs})
    run.insert()
    result = run.execute_planning()
    assert run.owner == users["planner"]
    return run, result


def prepare():
    assert not frappe.db.count("LED MRP Run") and not frappe.db.count(control.DOCTYPE)
    inputs = {"warehouses": [WAREHOUSE], "mts": {"forecast_version": FORECAST,
        "items": [ITEM], "fg_warehouse": WAREHOUSE, "stale_policy": "drop_past_targets",
        "default_policy": {"review_days": 1, "lead_days": 14, "order_multiple": 1,
                           "safety_stock": {"type": "fixed", "qty": 0}}}}
    run, result = planning_run("F003 final source", json.dumps(inputs))
    assert len(result["recommendations"]) == 15
    commit_request()
    write("plan", {"run": run.name, "forecast": FORECAST, "owner": run.owner,
                   "snapshot": json.loads(run.snapshot_json), "result": result})


def release(pins):
    plan = load("plan")
    name = plan["run"]
    indexes = list(range(len(plan["result"]["recommendations"])))
    boundary = sources.boundary
    proofs = []

    @contextmanager
    def observed(*args, **kwargs):
        with boundary(*args, **kwargs) as proof:
            proofs.append(proof)
            assert sources.schema_digest(proof.writer) == pins["schema"]
            yield proof

    def request(label, actor, fn):
        frappe.set_user(users[actor])
        start = time.monotonic()
        with sources.candidate_profile(), patch.object(sources, "boundary", observed):
            result = fn(frappe.get_doc("LED MRP Run", name))
        commit_request()
        proof = proofs[-1]
        assert proof.cleanups_done and not proof.held and proof.reader_used
        write(label, {"actor": users[actor], "result": result, "metrics": proof.metrics,
                      "request_seconds": time.monotonic()-start})
        print(label, flush=True)
        return result

    if not (out / "activation.json").exists():
        request("activation", "manager", lambda run: control.activate(name, 0, str(run.modified)))
    if not (out / "review.json").exists():
        # The same guarded review service and controller validation as single-row
        # approval. One Manager explicitly approves this exact selection.
        def approve(run):
            return control.review(run, indexes, "Approved", 1, lambda: [
                run._review_recommendation_legacy(i, "Approved") for i in indexes])
        request("review", "manager", approve)
    if not (out / "issuance.json").exists():
        assert not frappe.db.count("Material Request")
        request("issuance", "planner", lambda run: control.issue(run, indexes, WAREHOUSE, 1))
    outputs = load("issuance")["result"]
    assert all(not row.get("existing") for row in outputs)
    for actor in ("planner", "manager"):
        frappe.set_user(users[actor])
        run = frappe.get_doc("LED MRP Run", name)
        before = run.review_json
        retry = control.issue(run, indexes, WAREHOUSE, 1)
        assert [r["name"] for r in retry] == [r["name"] for r in outputs]
        assert all(r["existing"] for r in retry)
        assert frappe.db.count("Material Request") == frappe.db.count("LED Replenishment Claim") == 15
        assert frappe.db.get_value("LED MRP Run", name, "review_json") == before
        frappe.db.rollback()
    write("retry", {"same_native_links": len(retry), "actors": [users["planner"], users["manager"]]})


def main():
    global out, users
    label, action = sys.argv[1:]
    if label not in ("chain17", "extra17"):
        raise ValueError("Only the disposable end-to-end replay is admitted")
    out = Path.cwd().parent / "verification" / "f003-finish" / label
    frappe.init(f"led-f003-{label}.localhost", sites_path=".")
    frappe.connect()
    try:
        pins = pin()
        users = load("setup")["users"]
        if action == "plan":
            prepare()
        elif action == "release":
            release(pins)
        elif action == "chain":
            chain()
        elif action == "finish":
            finish()
        else:
            raise ValueError(action)
    finally:
        frappe.db.rollback()
        frappe.destroy()


def counts():
    return {doctype: frappe.db.count(doctype) for doctype in (
        "Material Request", "Material Request Item", "LED Replenishment Claim", "LED MTS Allocation",
        "Purchase Receipt", "Stock Ledger Entry", "GL Entry", "Work Order", "Stock Entry")}


def committed_state():
    writer = frappe.local.db
    frappe.connect(set_admin_as_user=False)
    reader = frappe.local.db
    try:
        reader.begin(read_only=True)
        state = frappe.get_doc(control.DOCTYPE, COMPANY)
        return {"counts": counts(), "revision": state.revision, "active": state.active_run,
                "manifest": sources.digest(state.issued_manifest_json),
                "history": sources.digest(state.history_json)}
    finally:
        reader.close()
        frappe.local.db = writer


def partial(receipt):
    from erpnext.stock.doctype.purchase_receipt.purchase_receipt import make_purchase_return
    from led_planning.adapters import material_planning as mm, mts
    from led_planning.adapters.purchase_lineage import reconcile_purchase_request
    from led_planning.engine.explosion import PlanningError
    from led_planning.services import mts_delta
    from led_planning.services.mts_access import require_source_read

    baseline = committed_state()
    assert baseline["counts"]["Purchase Receipt"] == 1 and baseline["revision"] == 1
    assert baseline["counts"]["Material Request"] == baseline["counts"]["LED Replenishment Claim"] == 15
    frappe.set_user(users["planner"])
    run = frappe.get_doc("LED MRP Run", baseline["active"])
    snap = json.loads(run.snapshot_json)
    d = snap["mts"]["items"][0]
    line, = receipt.items
    item = line.item_code

    def reconcile(snapshot=snap):
        return reconcile_purchase_request(line.material_request, COMPANY, snapshot, {d["demand_id"]},
                                          authorize_source=require_source_read)
    trace = reconcile()
    assert trace["request_item"] == line.material_request_item and trace["item"] == item
    order, = trace["orders"]
    assert order["detail"] == line.purchase_order_item and order["purchase_order"] == line.purchase_order
    assert order["receipts"][0]["detail"] == line.name and order["receipts"][0]["receipt"] == receipt.name
    stock = q(frappe.db.get_value("Bin", {"warehouse": WAREHOUSE, "item_code": item}, "actual_qty"))
    supply, = trace["supplies"]
    total = q(frappe.db.get_value("Material Request Item", line.material_request_item, "stock_qty"))
    assert stock == q(trace["received"]) == q(line.stock_qty) == total // 2
    assert q(supply["qty"]) == q(trace["outstanding"]) == total - stock > 0
    assert q(trace["requested"]) == q(order["ordered"]) == stock + q(supply["qty"]) == total
    report = {"baseline": baseline, "lineage": trace, "physical": str(stock), "scheduled": supply,
              "actor": frappe.session.user, "asserted_total": str(total)}
    try:
        reconcile(dict(snap, as_of_date=str(frappe.utils.add_days(supply["date"], 1))))
    except PlanningError as exc:
        assert "overdue" in str(exc)
        report["overdue_projection"] = str(exc)
    else:
        raise AssertionError("Overdue purchase supply accepted")
    try:
        mts.preview(COMPANY, str(run.as_of_date), run.horizon_days, run.input_json)
    except frappe.ValidationError as exc:
        assert "Needs Review" in str(exc)
        report["mts_blocked"] = str(exc)
    else:
        raise AssertionError("Planner accepted unsettled manufacture and purchase obligations")
    today = frappe.utils.nowdate()
    args = {"warehouses": [WAREHOUSE], "forecast_version": FORECAST, "material_planning": {
        "purchase_warehouse": WAREHOUSE, "items": [ITEM], "from_date": today,
        "to_date": str(frappe.utils.add_days(today, 14))}}
    preview = mm.preview(COMPANY, today, args)
    current = mm.snapshot(COMPANY, today, args)
    assert q(current["available_stock"][item]) == stock
    assert item in current["purchase_blockers"]
    assert not [row for row in current["supplies"] if row["item"] == item]
    assert not [row for row in preview["rows"] if row["item"] == item and row["actionable"]]
    report["mm_what_if"] = {"stock": current["available_stock"][item],
        "warnings": current["purchase_blockers"][item], "rows": len(preview["rows"]),
        "summary": preview["summary"], "input": args}
    assert not frappe.db.transaction_writes
    frappe.db.rollback()
    assert committed_state() == baseline
    root = json.loads(run.result_json)["recommendations"][0]
    assert root["item"] == ITEM and not d.get("single_bucket_delta_supported")
    assert frappe.db.get_value("Material Request", json.loads(run.review_json)["0"]["draft"], "docstatus") == 1
    try:
        mts_delta.validate_approval(run, root, WAREHOUSE, d)
    except PlanningError as exc:
        assert "Forecast" in str(exc) or "single-bucket" in str(exc)
        report["submitted_delta_blocked"] = str(exc)
    else:
        raise AssertionError("Multiple forecast buckets admitted")
    frappe.db.rollback()
    assert committed_state() == baseline
    frappe.set_user(users["warehouse"])
    returned = make_purchase_return(receipt.name)
    returned.insert()
    returned.submit()
    assert returned.is_return and returned.return_against == receipt.name
    assert q(returned.items[0].stock_qty) == -stock
    assert frappe.db.count("Stock Ledger Entry", {"voucher_no": returned.name}) == 1
    frappe.set_user(users["planner"])
    try:
        reconcile()
    except PlanningError as exc:
        assert "return" in str(exc).lower() or "receipt" in str(exc).lower()
        report["return_rollback"] = {"actor": users["warehouse"], "return": returned.name,
            "original": receipt.name, "reason": str(exc), "staged_stock_qty": returned.items[0].stock_qty}
    else:
        raise AssertionError("Purchase return treated as eligible supply")
    frappe.db.rollback()
    assert committed_state() == baseline and not frappe.db.exists("Purchase Receipt", returned.name)
    assert q(frappe.db.get_value("Bin", {"warehouse": WAREHOUSE, "item_code": item}, "actual_qty")) == stock
    scenario = mm.save(COMPANY, today, args, preview["snapshot_digest"])["run"]
    commit_request()
    frappe.set_user(users["manager"])
    import fcntl
    with open("/tmp/f003-coordinator.lock", "a") as mutex:
        fcntl.flock(mutex, fcntl.LOCK_EX)
        try:
            with sources.candidate_profile():
                control.activate(scenario, 1)
        except (PlanningError, frappe.ValidationError) as exc:
            assert "Work Order linkage" in str(exc) or "remains open" in str(exc), str(exc)
            report["blocked_transition"] = {"run": scenario, "actor": frappe.session.user, "reason": str(exc)}
        else:
            raise AssertionError("Nonterminal successor accepted")
        finally:
            frappe.db.rollback()
    assert committed_state() == baseline
    report["after"] = committed_state()
    write("partial", report)


class Replay(NativeChain):
    def after_partial_receipt(self, receipt):
        partial(receipt)


def chain():
    assert load("retry")["same_native_links"] == 15

    def checkpoint(data):
        with (out / "checkpoints.jsonl").open("a") as f:
            f.write(json.dumps({"at": str(frappe.utils.now_datetime()),
                                "checkpoint": data["checkpoints"][-1]}, default=str) + "\n")
    flow = Replay(FORECAST, load("plan")["run"], 1, users, "Viet LED Components Co., Ltd.", checkpoint)
    if frappe.db.count("Purchase Receipt") == 1 and not (out / "partial.json").exists():
        partial(frappe.get_doc("Purchase Receipt", frappe.get_all("Purchase Receipt", pluck="name")[0]))
    results = flow.execute()
    assert q(load("partial")["asserted_total"]) > 0
    write("native", results)


def finish():
    data = load("native")
    before = committed_state()
    assert len(data["purchase"]) == 12 and len(data["manufacture"]) == 3
    assert before["counts"]["Purchase Receipt"] == 13
    assert before["counts"]["Stock Entry"] == 6 and before["counts"]["Work Order"] == 3
    assert frappe.db.count("Job Card", {"docstatus": 1}) == 5
    ledger = []
    links = []
    for row in data["purchase"]:
        rfq, = frappe.get_doc("Request for Quotation", row["rfq"]).items
        quote, = frappe.get_doc("Supplier Quotation", row["supplier_quotation"]).items
        po, = frappe.get_doc("Purchase Order", row["purchase_order"]).items
        assert po.name == row["purchase_order_item"]
        for child in (rfq, quote, po):
            assert child.material_request == row["material_request"]
            assert child.material_request_item == row["material_request_item"]
        links.append({"mr": row["material_request"], "mr_child": row["material_request_item"],
                      "rfq_child": rfq.name, "quotation_child": quote.name, "po_child": po.name})
        received = q(0)
        for receipt in row["receipts"]:
            ledger.extend(receipt["ledger"])
            doc = frappe.get_doc("Purchase Receipt", receipt["name"])
            item, = doc.items
            assert item.purchase_order_item == row["purchase_order_item"]
            assert item.material_request_item == row["material_request_item"]
            assert item.purchase_order == row["purchase_order"] and item.material_request == row["material_request"]
            move, = receipt["ledger"]
            assert move["voucher_detail_no"] == item.name
            received += q(move["actual_qty"])
        assert received == q(row["stock_qty"]) == q(po.received_qty)
    for row in data["manufacture"]:
        ledger.extend(row["transfer_ledger"] + row["manufacture_ledger"])
        consumption = {r["item_code"]: -q(r["actual_qty"]) for r in row["manufacture_ledger"]
                       if q(r["actual_qty"]) < 0}
        assert consumption == {k: q(v) for k, v in row["direct_components"].items()}
        assert sum(q(r["actual_qty"]) for r in row["manufacture_ledger"] if q(r["actual_qty"]) > 0) == 201
        for card in row["job_cards"]:
            jc = frappe.get_doc("Job Card", card)
            assert jc.work_order == row["work_order"] and jc.docstatus == 1 and q(jc.total_completed_qty) == 201
    assert len(ledger) == len({r["name"] for r in ledger}) == before["counts"]["Stock Ledger Entry"] == 58
    net = {}
    for row in ledger:
        key = (row["item_code"], row["warehouse"])
        net[key] = net.get(key, 0) + q(row["actual_qty"])
    bins = frappe.get_all("Bin", fields=["item_code", "warehouse", "actual_qty"])
    assert all(q(b.actual_qty) == net.get((b.item_code, b.warehouse), 0) for b in bins)
    assert {key: amount for key, amount in net.items() if amount} == {(ITEM, WAREHOUSE): 201}
    assert sum(q(b.actual_qty) for b in bins) == 201
    summary = data["production_control"]["summary"]
    assert q(summary["planned_qty"]) == q(summary["completed_qty"]) == 603 and not q(summary["remaining_qty"])
    assert before["revision"] == 1
    existing = frappe.get_all("LED MRP Run", filters={"title": "F003 native completion replan"}, pluck="name")
    assert len(existing) <= 1
    transition = replan_and_transition(data["run"], existing[0] if existing else None)
    assert q(transition["decision"]["eligible_on_hand"]) == 201 and transition["recommendations"] == 0
    assert transition["activation"]["revision"] == 2
    assert before["counts"] == committed_state()["counts"]
    assert load("attested")["pins"] == pin()
    write("final", {"transition": transition, "balances": bins, "before": before, "purchase_children": links,
                    "after": committed_state(), "verified_ledger": len(ledger), "summary": summary})


if __name__ == "__main__":
    main()
