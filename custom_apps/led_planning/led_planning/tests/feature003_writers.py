"""Deterministic native conflicts on a dedicated, disposable writer site.

Each actor uses an independent verified connection. Observation points only
signal events and wait. Validation and native persistence run unmodified.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from decimal import Decimal
import json
from pathlib import Path
import re
from threading import Event
from time import monotonic
from unittest.mock import patch

import frappe
from led_planning.engine.explosion import PlanningError
from led_planning.services import release_control as control, release_sources as sources
from led_planning.tests.feature003_isolation import assert_isolated_site
from led_planning.tests.feature003_native import ensure_personas

BENCH = Path(__file__).resolve().parents[5]
SITE = "led-f003-race17.localhost"
COMPANY = "LED Manufacturing Demo"
WH = "Finished Goods - LMD"
FG = "LED-DOWNLIGHT-12W"
RM = "RM-LED-PCB-ALUMINUM"
OTHER = "LED-DOWNLIGHT-9W"
PLANNER = "led.f003.planner@example.invalid"
MANAGER = "led.f003.manager@example.invalid"
OUT = BENCH / "verification/f003-finish/race17"


@contextmanager
def request(actor="Administrator"):
    frappe.init(SITE, sites_path=str(BENCH / "sites"))
    frappe.connect()
    try:
        identity = assert_isolated_site()
        assert identity["site"] == SITE and frappe.conf.led_release_enabled is False
        frappe.set_user(actor)
        yield frappe.db.sql("SELECT CONNECTION_ID()")[0][0]
    finally:
        frappe.db.rollback()
        frappe.destroy()


def submit(doc):
    doc.insert()
    doc.submit()
    return doc


def trade(kind, code, qty):
    selling = kind == "Sales Order"
    party = "Customer" if selling else "Supplier"
    name = frappe.get_all(party, filters={"disabled": 0}, order_by="name", pluck="name")[0]
    delivery = "delivery_date" if selling else "schedule_date"
    due = str(frappe.utils.add_days(frappe.utils.nowdate(), 2))
    return submit(frappe.get_doc({"doctype": kind, "company": COMPANY, party.lower(): name,
        delivery: due, "items": [{"item_code": code, "warehouse": WH, "rate": 5000,
                                  "qty": qty, delivery: due}]}))


def receipt(po, qty):
    from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
    doc = make_purchase_receipt(po)
    assert len(doc.items) == 1
    doc.items[0].qty = doc.items[0].received_qty = qty
    return submit(doc)


def prepare():
    with request():
        assert not frappe.db.exists("LED Operational Release", COMPANY)
        for doctype in ("Material Request", "Stock Ledger Entry", "Stock Reservation Entry", "Purchase Order"):
            assert not frappe.db.count(doctype), "Expected untouched baseline"
        ensure_personas()
    with request():
        forecast, = frappe.get_all("LED Forecast Version", filters={"status": "Approved"}, pluck="name")
        if not frappe.db.get_single_value("Stock Settings", "enable_stock_reservation"):
            frappe.db.set_single_value("Stock Settings", "enable_stock_reservation", 1)
        assert not frappe.db.get_single_value("Stock Settings", "auto_indent")
        if not frappe.db.exists("Stock Entry Type", "Material Receipt"):
            frappe.get_doc(dict(doctype="Stock Entry Type", name="Material Receipt",
                                purpose="Material Receipt", is_standard=1)).insert()
        received = submit(frappe.get_doc(dict(doctype="Stock Entry", stock_entry_type="Material Receipt",
            purpose="Material Receipt", company=COMPANY, items=[dict(item_code=FG, qty=10,
            t_warehouse=WH, basic_rate=10000, expense_account="Stock Adjustment - LMD")])))
        assert frappe.db.get_value("Bin", {"item_code": FG, "warehouse": WH}, "actual_qty") == 10
        # The historical copy contains the order rows but no source Series table.
        from frappe.model.naming import NamingSeries
        series = NamingSeries("SAL-ORD-.YYYY.-.#####")
        prefix = series.get_prefix()
        orders = frappe.get_all("Sales Order", filters={"name": ["like", prefix+"%"]}, pluck="name")
        greatest = max(int(name.removeprefix(prefix)) for name in orders)
        if (series.get_current_value() or 0) < greatest:
            series.update_counter(greatest)
        sales = trade("Sales Order", FG, 5)
        assert not sales.custom_led_demand_dataset_ref and not sales.custom_led_historical_order_id
        supply = trade("Purchase Order", RM, 8)
        assert not frappe.db.count("Stock Reservation Entry")
        fixture = dict(forecast=forecast, receipt=received.name, so=sales.name, soi=sales.items[0].name,
                       po=supply.name, poi=supply.items[0].name,
                       original_bom=frappe.db.get_value("Item", FG, "default_bom"))
        frappe.db.commit()
        return fixture


def prepare_plan(fixture):
    with request(PLANNER):
        assert not frappe.db.exists("LED Operational Release", COMPANY)
        inputs = {"warehouses": [WH], "mts": {
            "forecast_version": fixture["forecast"], "items": [FG], "fg_warehouse": WH,
            "stale_policy": "drop_past_targets", "default_policy": {
                "review_days": 1, "lead_days": 14, "order_multiple": 1,
                "safety_stock": {"type": "fixed", "qty": 0}}}}
        run = frappe.get_doc({"doctype": "LED MRP Run", "title": "F003 writer serialization",
            "mode": "ERPNext", "company": COMPANY, "as_of_date": frappe.utils.nowdate(),
            "horizon_days": 28, "input_json": json.dumps(inputs)})
        run.insert()
        recs = run.execute_planning()["recommendations"]
        assert len(recs) >= 15 and recs[0]["item"] == FG
        frappe.db.commit()
        return dict(run=run.name, recs=recs, snapshot=json.loads(run.snapshot_json))


def review(plan, *, renew=False):
    with request(MANAGER):
        run = frappe.get_doc("LED MRP Run", plan["run"])
        assert not frappe.db.count("Material Request")
        assert not frappe.db.count("LED Replenishment Claim")
        with sources.candidate_profile():
            activation = control.activate(run.name, 1 if renew else 0, str(run.modified))
        assert activation["revision"] == 1 and activation["existing"] is renew
        frappe.db.commit()
    with request(MANAGER):
        run = frappe.get_doc("LED MRP Run", plan["run"])
        indexes = list(range(len(plan["recs"])))
        with sources.candidate_profile():
            control.review(run, indexes, "Approved", 1,
                           lambda: [run._review_recommendation_legacy(i, "Approved") for i in indexes])
        frappe.db.commit()
        run.reload()
        approvals = json.loads(run.review_json)
        assert len(approvals) == len(indexes)
        for value in approvals.values():
            assert value["status"] == "Approved" and value["release_revision"] == 1
            assert value["history"][-1]["user"] == MANAGER
        return dict(activation=activation, approvals=sources.digest(approvals), count=len(approvals))


def change(kind, f):
    if kind == "demand":
        doc = trade("Sales Order", FG, 90)
        assert not doc.custom_led_demand_dataset_ref and not doc.custom_led_historical_order_id
    elif kind == "reservation":
        doc = submit(frappe.get_doc({"doctype": "Stock Reservation Entry", "company": COMPANY,
            "item_code": FG, "warehouse": WH, "stock_uom": "Nos", "reservation_based_on": "Qty",
            "voucher_type": "Sales Order", "voucher_no": f["so"], "voucher_detail_no": f["soi"],
            "available_qty": 10, "voucher_qty": 5, "reserved_qty": 3}))
    elif kind == "supply":
        doc = trade("Purchase Order", RM, 13)
    elif kind == "receipt":
        doc = receipt(f["po"], 3)
    elif kind == "stock":
        doc = submit(frappe.get_doc(dict(doctype="Stock Entry", stock_entry_type="Material Receipt",
            purpose="Material Receipt", company=COMPANY, items=[dict(item_code=FG, qty=2,
            t_warehouse=WH, basic_rate=10000, expense_account="Stock Adjustment - LMD")])))
    elif kind == "default_bom":
        bom = frappe.copy_doc(frappe.get_doc("BOM", f["original_bom"]))
        bom.is_default = 1
        bom.items[0].qty += 1
        doc = submit(bom)
        assert frappe.db.get_value("Item", FG, "default_bom") == doc.name
    elif kind in ("policy", "unrelated"):
        doc = frappe.get_doc("Item", RM if kind == "policy" else OTHER)
        old = int(doc.lead_time_days)
        doc.db_set("lead_time_days", old + 2)
        return {"type": doc.doctype, "name": doc.name, "old": old}
    elif kind == "permission":
        doc = frappe.get_doc({"doctype": "User Permission", "user": PLANNER, "allow": "Item",
                              "for_value": OTHER, "apply_to_all_doctypes": 1}).insert()
    elif kind == "config":
        assert not frappe.db.get_single_value("Stock Settings", "auto_indent")
        frappe.db.set_single_value("Stock Settings", "auto_indent", 1)
        return {"type": "Stock Settings", "name": "auto_indent"}
    elif kind == "uom":
        doc = frappe.get_doc("UOM", "Nos")
        assert doc.must_be_whole_number == 1
        doc.must_be_whole_number = 0
        doc.save()
    elif kind == "request":
        doc = frappe.get_doc({"doctype": "Material Request", "company": COMPANY,
            "material_request_type": "Purchase", "items": [{"item_code": RM, "warehouse": WH, "qty": 7,
                                                            "schedule_date": frappe.utils.nowdate()}]}).insert()
    elif kind == "allocation":
        from led_planning.services.mts_allocation import assign
        claim = frappe.get_doc("LED Replenishment Claim", f["claim"])
        doc = assign(claim.name, claim.demand_id, claim.requirement_date,
                     claim.requirement_date, claim.demand_id, 2)
    else:
        raise ValueError(kind)
    return {"type": doc.doctype, "name": doc.name}


def restore(kind, native, f):
    # Separate, committed native action to re-establish the business inputs.
    with request():
        if kind == "config":
            frappe.db.set_single_value("Stock Settings", "auto_indent", 0)
        else:
            doc = frappe.get_doc(native["type"], native["name"])
            if kind in ("reservation", "demand", "supply", "receipt", "stock"):
                if kind == "demand":
                    assert not doc.custom_led_demand_dataset_ref and not doc.custom_led_historical_order_id
                doc.cancel()
            elif kind == "default_bom":
                prior = frappe.get_doc("BOM", f["original_bom"])
                prior.is_default = 1
                prior.save()
                assert frappe.db.get_value("Item", FG, "default_bom") == prior.name
            elif kind in ("policy", "unrelated"):
                frappe.db.set_value("Item", doc.name, "lead_time_days", native["old"])
            elif kind == "uom":
                doc.must_be_whole_number = 1
                doc.save()
            elif kind in ("permission", "request"):
                assert doc.owner == "Administrator" and doc.docstatus == 0
                doc.delete()
            elif kind == "allocation":
                from led_planning.services.mts_allocation import release_demand
                from led_planning.services.replenishment import allocation_scope, _lock_obligation
                _lock_obligation(allocation_scope(COMPANY, FG, WH))
                claim = frappe.get_doc("LED Replenishment Claim", f["claim"], for_update=True)
                released = release_demand(claim, claim.demand_id, claim.requirement_date, claim.demand_id, None, None)
                assert released.name == doc.name and released.state == "Released"
            else:
                raise ValueError(kind)
        frappe.db.commit()


def verify_native(kind, native, f):
    with request() as reader:
        result = {"observer_session": reader}
        if kind == "config":
            assert frappe.db.get_single_value("Stock Settings", "auto_indent")
            return result
        doc = frappe.get_doc(native["type"], native["name"])
        result.update(docstatus=int(doc.docstatus))
        if kind in ("reservation", "demand", "supply", "receipt", "stock", "default_bom"):
            assert doc.docstatus == 1
        if kind == "reservation":
            assert doc.voucher_detail_no == f["soi"] and doc.reserved_qty == 3
            reserved = frappe.db.get_value("Bin", {"item_code": FG, "warehouse": WH}, "reserved_stock")
            assert reserved == 3
            result.update(reserved=reserved, voucher_row=f["soi"])
        if kind == "stock":
            child, = doc.items
            ledger, = frappe.get_all("Stock Ledger Entry", filters={"voucher_type": doc.doctype,
                "voucher_no": doc.name, "is_cancelled": 0}, fields=["name", "actual_qty", "voucher_detail_no"])
            assert ledger.voucher_detail_no == child.name and child.item_code == FG and child.t_warehouse == WH
            actual = frappe.db.get_value("Bin", {"item_code": FG, "warehouse": WH}, "actual_qty")
            assert actual == 12 and ledger.actual_qty == child.transfer_qty == 2
            result.update(actual=actual, delta=2, sle=dict(ledger))
        if kind == "receipt":
            child, = doc.items
            ledger, = frappe.get_all("Stock Ledger Entry", filters={"voucher_type": doc.doctype,
                "voucher_no": doc.name, "is_cancelled": 0}, fields=["name", "actual_qty", "voucher_detail_no"])
            assert child.purchase_order_item == f["poi"] and ledger.voucher_detail_no == child.name
            actual = frappe.db.get_value("Bin", {"item_code": RM, "warehouse": WH}, "actual_qty")
            received = frappe.db.get_value("Purchase Order Item", f["poi"], "received_qty")
            assert received == actual == ledger.actual_qty == child.stock_qty == 3
            result.update(actual=actual, received=received, outstanding=8-received, sle=dict(ledger), po_row=f["poi"])
        if kind == "default_bom":
            assert frappe.db.get_value("Item", FG, "default_bom") == doc.name != f["original_bom"]
            prior = frappe.get_doc("BOM", f["original_bom"])
            assert prior.items[0].qty + 1 == doc.items[0].qty
            result.update(old=prior.name, new=doc.name, old_qty=prior.items[0].qty, new_qty=doc.items[0].qty)
        if kind in ("policy", "unrelated"):
            assert doc.lead_time_days == native["old"] + 2
            result["lead_time_days"] = doc.lead_time_days
        if kind == "uom":
            assert doc.must_be_whole_number == 0
        if kind in ("demand", "supply", "request"):
            child, = doc.items
            assert child.qty == {"demand": 90, "supply": 13, "request": 7}[kind]
            result.update(qty=child.qty, row=child.name)
        if kind == "permission":
            assert doc.user == PLANNER and doc.for_value == OTHER
        if kind == "allocation":
            assert doc.source_claim == f["claim"] and doc.allocated_qty == 2 and doc.state == "Active"
        return result


def inspect(plan):
    with request() as observer:
        authority = frappe.get_doc(control.DOCTYPE, COMPANY)
        assert authority.active_run == plan["run"] and authority.revision == 1
        manifest = json.loads(authority.issued_manifest_json)
        run = frappe.get_doc("LED MRP Run", plan["run"])
        claims = frappe.get_all("LED Replenishment Claim", pluck="name")
        assert sorted(claims) == sorted(e["claim"] for e in manifest)
        assert len({e["recommendation_index"] for e in manifest}) == len(manifest)
        native = frappe.get_all("Material Request", pluck="name")
        assert sorted(native) == sorted(e["material_request"] for e in manifest)
        assert frappe.db.count("Material Request Item") == len(manifest)
        for entry in manifest:
            index = entry["recommendation_index"]
            rec = plan["recs"][index]
            claim = frappe.get_doc("LED Replenishment Claim", entry["claim"])
            doc = frappe.get_doc("Material Request", entry["material_request"])
            assert doc.docstatus == 0 and doc.owner in (PLANNER, "Administrator")
            assert claim.native_name == doc.name == json.loads(run.review_json)[str(index)]["draft"]
            child, = doc.items
            assert child.item_code == rec["item"] and child.name == entry["material_request_item"]
            assert child.uom == child.stock_uom and child.conversion_factor == 1
            assert child.qty == child.stock_qty == claim.covered_qty == Decimal(rec["qty"]) == Decimal(entry["stock_qty"])
        return {"session": observer, "revision": authority.revision, "manifest": manifest,
                "review": sources.digest(run.review_json), "decision": authority.decision_digest}


def conflict(kind, order, fixture, plan, evidence):
    """A worker commits after preflight, or attempts while validation holds all fences."""
    actor = PLANNER if kind == "permission" else "Administrator"
    before = inspect(plan)
    entries = before["manifest"]
    index = len(entries)
    if entries:
        fixture = dict(fixture, claim=entries[0]["claim"])
    reverse = order == "release-first"
    evidence.update(kind=kind, order=order, index=index, before=before, actor=actor)
    go = Event()
    armed = Event()
    cancel = Event()

    def worker():
        with request() as native_session:
            evidence["worker_session"] = native_session
            if reverse:
                frappe.db.sql("SET SESSION innodb_lock_wait_timeout=1")
            armed.set()
            assert go.wait(300)
            if cancel.is_set():
                return
            started = monotonic()
            try:
                native = change(kind, fixture)
                if reverse:
                    raise AssertionError("Native action escaped the fence")
                frappe.db.commit()
                evidence["native"] = native
            except Exception as exc:
                frappe.db.rollback()
                if not reverse:
                    raise
                if kind == "allocation":
                    assert "obligation is busy" in str(exc), type(exc)
                else:
                    assert type(exc).__name__ == "QueryTimeoutError" or (
                        type(exc).__name__ == "OperationalError" and exc.args[0] == 1205), type(exc)
                evidence.update(conflict=type(exc).__name__, native_rolled_back=True)
            finally:
                evidence["worker_seconds"] = monotonic()-started

    def release_worker():
        go.set()
        future.result(timeout=35)
        assert evidence["worker_session"] != evidence["issuer_session"]

    original_clean = sources._clean_writer
    original_fresh = control._fresh
    original_fence = sources.fence
    proofs = []

    observed = {"reader": set(), "writer": set()}

    @contextmanager
    def observed_sql():
        cls = type(frappe.local.db)
        sql = cls.sql

        def record(db, query, *args, **kwargs):
            proof = sources.current()
            if proof and (db is proof.writer or db is proof.reader):
                target = observed["writer" if db is proof.writer else "reader"]
                target.update(re.findall(r"(?i)(?:FROM|JOIN|INTO|UPDATE|TABLE)\s+`(tab[^`]+)`", str(query)))
            try:
                return sql(db, query, *args, **kwargs)
            except Exception:
                if proof is None and reverse and go.is_set():
                    match = re.search(r"(?i)(FROM|JOIN|INTO|UPDATE|TABLE)\s+`(tab[^`]+)`", str(query))
                    if match:
                        evidence["conflict_sql"] = {"operation": str(query).strip().split()[0],
                                                    "table": match.group(2)}
                raise

        try:
            with patch.object(cls, "sql", record):
                yield
        finally:
            evidence["sql_tables"] = {role: sorted(tables) for role, tables in observed.items()}

    def before_locks(writer):
        if not reverse:
            evidence["barrier"] = "after warm preflight before clean writer rollback"
            release_worker()
        return original_clean(writer)

    def after_validation(run, proof, **kwargs):
        fresh = original_fresh(run, proof, **kwargs)
        assert proof.writer is frappe.local.db and proof.reader_used and not proof.reader_open
        assert control.material_digest(fresh) == before["decision"]
        evidence["reader_verified"] = True
        if reverse:
            evidence["barrier"] = "after full fresh validation before Draft insertion"
            release_worker()
        return fresh

    def measure(proof):
        proofs.append(proof)
        original_fence(proof)
        assert sources.schema_digest(proof.writer) == evidence["pin"]["schema"]
        assert {row["table"] for row in proof.metrics["scans"]} == {*sources.TABLES, "tabSingles"}

    expected_success = reverse or kind in ("uom", "unrelated")
    try:
        with ThreadPoolExecutor(max_workers=1) as pool, request(actor) as issuer_session:
            future = pool.submit(worker)
            evidence["issuer_session"] = issuer_session
            try:
                if not armed.wait(10):
                    future.result()
                    raise AssertionError("worker did not arm")
                run = frappe.get_doc("LED MRP Run", plan["run"])
                assert frappe.db.get_value("UOM", "Nos", "must_be_whole_number", cache=True)
                assert not frappe.db.get_single_value("Stock Settings", "auto_indent")
                assert frappe.has_permission("Material Request", "create")
                started = monotonic()
                with sources.candidate_profile(), observed_sql(), patch.object(sources, "_clean_writer", before_locks), \
                        patch.object(control, "_fresh", after_validation), patch.object(sources, "fence", measure):
                    try:
                        doc = run.create_recommendation_draft(index, WH, 1)
                    except (frappe.PermissionError, frappe.ValidationError, PlanningError) as exc:
                        if expected_success or not proofs:
                            raise
                        if kind == "permission":
                            assert isinstance(exc, frappe.PermissionError)
                        elif kind == "config":
                            assert "automatic reorder" in str(exc)
                        elif kind == "request":
                            assert "Needs Review" in str(exc) or "unmanaged" in str(exc)
                        elif kind == "allocation":
                            assert "allocation lifecycle" in str(exc)
                        else:
                            assert "replan and renew review" in str(exc)
                        evidence.update(result="rejected", reason=str(exc), error_type=type(exc).__name__)
                        frappe.db.rollback()
                    else:
                        assert expected_success, "Stale creating issuance"
                        assert not doc.get("existing")
                        assert frappe.db.get_value("Material Request", doc["name"], "owner") == actor
                        if kind == "uom" and not reverse:
                            assert not frappe.db.get_value("UOM", "Nos", "must_be_whole_number")
                            evidence["writer_now_reads_whole"] = 0
                        frappe.db.commit()
                        evidence.update(result="committed", draft=doc["name"])
                evidence["request_seconds"] = monotonic()-started
                proof, = proofs
                assert proof.cleanups_done and not proof.held
                evidence.update(metrics=proof.metrics)
            finally:
                cancel.set()
                go.set()
            future.result()
        if reverse:
            assert evidence["native_rolled_back"]
            with request() as retry:
                native = change(kind, fixture)
                frappe.db.commit()
                evidence.update(retry_session=retry, native=native)
        evidence["native_proof"] = verify_native(kind, evidence["native"], fixture)
    finally:
        if evidence.get("native"):
            restore(kind, evidence["native"], fixture)
            evidence["native_fixture_restored"] = True
    after = inspect(plan)
    assert after["manifest"][:index] == entries
    assert after["decision"] == before["decision"]
    if expected_success:
        assert len(after["manifest"]) == index+1
        assert after["manifest"][-1]["material_request"] == evidence["draft"]
    else:
        assert after["manifest"] == entries and after["review"] == before["review"]
    evidence.update(after=after, status="pass")

KINDS = ("policy", "permission", "config", "demand", "reservation", "supply", "receipt",
         "default_bom", "request", "uom", "unrelated", "allocation", "stock")
ORDERS = ("native-first", "release-first")


@contextmanager
def bench_lock():
    # This Bench has several *different* disposable sites sharing MariaDB GET_LOCK names.
    import fcntl
    with open("/tmp/f003-coordinator.lock", "a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def attestation():
    with request():
        return {"site": SITE, "database": frappe.conf.db_name, "source": sources.source_digest(),
                "schema": sources.schema_digest(frappe.local.db), "runtime": sources.runtime_digest(),
                "manifest": sources.manifest_digest(), "enabled": frappe.conf.led_release_enabled}


def write(name, obj):
    with (OUT / (name + ".json")).open("x") as dest:
        json.dump(obj, dest, indent=2, default=str)


def load(name):
    return json.loads((OUT / (name + ".json")).read_text())


def main():
    from time import time_ns
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("prepare", "plan", "review", "renew", "precheck", "races", "summary"))
    args = parser.parse_args()
    if args.action == "prepare":
        write("fixture", prepare())
        return
    fixture = load("fixture")
    if args.action == "plan":
        write("plan", prepare_plan(fixture))
        return
    if args.action == "precheck":
        for kind in KINDS:
            if kind != "allocation":
                with request():
                    print(kind, change(kind, fixture), flush=True)
        return
    plan = load("plan")
    pin = attestation()
    # Certificate eligibility (historical_dataset.assert_closed) depends on
    # these two existence predicates, including empty ranges.
    assert {"tabGL Entry", "tabSales Invoice Item"}.issubset(sources.TABLES)
    if args.action in ("review", "renew"):
        assert not (OUT / "review-attested.json").exists()
        with bench_lock():
            approved = review(plan, renew=args.action == "renew")
        assert pin == attestation()
        write("review-attested", {**approved, "pin": pin})
        return
    assert load("review-attested")["pin"] == pin
    for kind in KINDS:
        for order in ORDERS:
            case = f"race-{kind}-{order}"
            if (OUT / (case + ".json")).exists():
                assert load(case)["pin"] == pin and load(case)["status"] == "pass"
                continue
            assert args.action == "races"
            print(case, flush=True)
            result = {"pin": pin}
            try:
                with bench_lock():
                    assert sources.source_digest() == pin["source"]
                    conflict(kind, order, fixture, plan, result)
                    assert sources.source_digest() == pin["source"]
                write(case, result)
                print(case, result["result"], result["request_seconds"], flush=True)
            except BaseException:
                write(f"failed-{time_ns()}-{case}", result)
                raise
    assert attestation() == pin
    details = []
    for kind in KINDS:
        for order in ORDERS:
            row = load(f"race-{kind}-{order}")
            assert len(row["metrics"]["scans"]) == len(sources.TABLES) + 1
            details.append({"kind": kind, "order": order, "result": row["result"],
                "acquire": row["metrics"]["aggregate_acquisition_seconds"],
                "hold": row["metrics"]["lock_hold_seconds"], "duration": row["request_seconds"],
                "writer": row["worker_seconds"], "conflict": row.get("conflict")})
    finish = inspect(plan)
    summary = {"pin": pin, "pass": len(details), "fail": 0, "errors": 0, "skips": 0, "cases": details,
               "final": finish}
    print(json.dumps(summary, indent=2))
    if not (OUT / "summary.json").exists():
        write("summary", summary)


if __name__ == "__main__":
    main()

