"""One journey from an approved forecast to production follow-up, on the isolated demo site only.

Every document is created through its own service or native ERPNext API, by a user with the one role that owns the
step. The Feature 003 release is first qualified on this site, then enabled with its genuine site-bound profile, and
switched off again at the end. Usage: python -m led_planning.tests.integrated_journey_site PHASE
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import timedelta
from decimal import Decimal as D
import json
import sys
from threading import Event
import time
from unittest.mock import patch

import frappe
from frappe.modules.import_file import import_file_by_path
from frappe.utils import add_days, getdate, nowdate

from led_planning import api as release_api
from led_planning.adapters import forecast_generation, forecast_version, material_planning, procurement_planning as proposals
from led_planning.services import procurement_proposal, release_control, release_sources
from led_planning.tests import feature006_site_phases as phases, feature006_site_suite as s
from led_planning.tools import rbac

EVIDENCE = s.BENCH / "verification/f008-integrated-20261220"
OWNER = "Integrated demonstration of Features 001-008, 2026-12-20"
SUPPLIER, RIVAL = "Saigon Industrial Materials Co., Ltd.", "Demo Metal Works (synthetic)"
PARTS = ("LED-MODULE-STANDARD", "DRIVER-ASSEMBLY-STANDARD", "RM-ALUMINUM-HOUSING", "RM-POLYCARBONATE-DIFFUSER",
         "RM-SILICONE-WIRE", "RM-PACKAGING-CARTON")
VAT = {"charge_type": "On Net Total", "account_head": "VAT - LMD", "description": "VAT 10%", "rate": 10, "category": "Total", "add_deduct_tax": "Add"}
FIRST_DELIVERY = 500
DEMO = s.RUNTIME / "demo.json"


class Meter:
    """Where the time of one request goes: SQL reads, named-lock waits, locked rows, file proofs, and the time locks are held."""

    def __enter__(self):
        from frappe.database.database import Database
        from led_planning.services import decision_guard

        self.sql = self.waits = self.locking = self.proofs = self.held = 0.0
        self.queries, self.rows, self.patches, self.depth = 0, 0, [], 0
        execute, release, hold = Database.execute_query, release_sources.Proof.release, decision_guard._hold_tables
        fence = release_sources.fence

        def query(db, text, values=None):
            begin = time.monotonic()
            try:
                return execute(db, text, values)
            finally:
                seconds, self.queries = time.monotonic() - begin, self.queries + 1
                if "GET_LOCK" in str(text):
                    self.waits += seconds
                elif "FOR UPDATE" in str(text):
                    self.locking += seconds
                else:
                    self.sql += seconds

        def released(proof):
            if not proof.cleanups_done:
                self.held = max(self.held, time.monotonic() - proof.metrics["hold_started"])
            return release(proof)

        def guarded(writer):
            self.began = time.monotonic()
            self.rows = hold(writer)
            # The approval ends its protected section with the commit of the request.
            writer.after_commit.add(lambda: setattr(self, "held", max(self.held, time.monotonic() - self.began)))
            return self.rows

        def fenced(proof):
            fence(proof)
            self.rows = proof.metrics["rows_scanned"]

        def proven(call):
            def inner(*args):
                begin, self.depth = time.monotonic(), self.depth + 1
                try:
                    return call(*args)
                finally:
                    self.depth -= 1
                    if not self.depth:
                        self.proofs += time.monotonic() - begin
            return inner
        self.patches = [patch.object(Database, "execute_query", query), patch.object(release_sources.Proof, "release", released),
                        patch.object(decision_guard, "_hold_tables", guarded), patch.object(release_sources, "fence", fenced),
                        *(patch.object(release_sources, name, proven(getattr(release_sources, name))) for name in ("source_digest", "runtime_digest"))]
        for item in self.patches:
            item.start()
        self.start = time.monotonic()
        return self

    def __exit__(self, *_):
        self.total = time.monotonic() - self.start
        for item in self.patches:
            item.stop()

    def figures(self):
        other = self.total - self.sql - self.waits - self.locking - self.proofs
        return {"total": round(self.total, 2), "sql_read": round(self.sql, 2), "queries": self.queries, "calculation_and_python": round(other, 2),
                "named_lock_wait": round(self.waits, 3), "row_locking": round(self.locking, 2), "file_proof": round(self.proofs, 2),
                "locks_held": round(self.held, 2), "rows_locked": self.rows}


class Report(phases.Report):
    def timed(self, label, call, *args, **kwargs):
        with Meter() as meter:
            result = call(*args, **kwargs)
        figures = meter.figures()
        self.rows.append({"check": f"time: {label}", "passed": True, "seconds": figures})
        print(f"TIME {figures['total']:>7} s  {label}  {json.dumps(figures)}", flush=True)
        return result

    def close(self):
        EVIDENCE.mkdir(exist_ok=True)
        with patch.object(s, "EVIDENCE", EVIDENCE):
            super().close()


def remember(**values):
    known = json.loads(DEMO.read_text()) if DEMO.exists() else {}
    DEMO.write_text(json.dumps({**known, **values}, indent=1, default=str))


# Requests and site configuration -------------------------------------------------

def reconnect():
    if getattr(frappe.local, "db", None):
        frappe.db.rollback()
    frappe.destroy()
    s.connect()


def request(key, call, *args, **kwargs):
    """One web request: its own connection, committed on success."""
    reconnect()
    frappe.set_user(s.email(key))
    try:
        result = call(*args, **kwargs)
        frappe.db.commit()
        return result
    except BaseException:
        frappe.db.rollback()
        raise
    finally:
        reconnect()


def refused(key, text, call, *args):
    try:
        request(key, call, *args)
    except Exception as error:
        message = str(error) or type(error).__name__
        s.require(text in message, f"Expected {text!r}; received {type(error).__name__}: {message}")
        return message[:200]
    raise AssertionError("Unexpected success")


def configure(**changes):
    """Change only the private configuration of this isolated site."""
    path = s.SITES / s.SITE / "site_config.json"
    config = json.loads(path.read_text())
    s.require(config["db_name"] == s.DATABASE and config["feature006_isolated_test"] is True, "Wrong site configuration")
    for key, value in changes.items():
        config.pop(key, None) if value is None else config.update({key: value})
    path.write_text(json.dumps(config, indent=2) + "\n")
    path.chmod(0o600)
    reconnect()


def release_off():
    """Back to the protected state: disabled, without a stored profile or test authorization."""
    configure(led_release_enabled=False, led_release_profile=None, feature003_owner_authorization=None, feature003_isolated_test=None)
    (s.SITES / s.SITE / "private/feature003-authorization.json").unlink(missing_ok=True)
    s.require(not procurement_proposal.release_available(), "The release is still available")
    s.admit()


def digests(proof):
    result = {"site": s.SITE, "profile": release_sources.PROFILE, "manifest_digest": release_sources.manifest_digest(),
              "source_digest": release_sources.source_digest(), "runtime_digest": release_sources.runtime_digest(),
              "schema_digest": release_sources.schema_digest(frappe.db), "proof_reference": proof}
    frappe.db.rollback()
    return result


# Opening position ----------------------------------------------------------------

def install_records():
    """The two DocTypes of 007 and 008; the masters snapshot is older than they are."""
    for name in ("led_production_replan", "led_production_exception"):
        import_file_by_path(str(s.APP / "led_planning/led_planning/doctype" / name / f"{name}.json"), force=True)
    frappe.db.commit()
    frappe.clear_cache()
    rbac.verify()


def new_forecast():
    with s.acting("demand"):
        shown = forecast_generation.preview(s.COMPANY, [s.ITEM_A, s.ITEM_B], add_days(nowdate(), 1), add_days(nowdate(), 60),
                                            method="seasonal_naive", optional_evaluation=None, selection_mode="manual")
        name = forecast_generation.save(shown["preview_token"])["version"]
        frappe.db.commit()
    user = s.email("forecast-approver")
    if not frappe.db.exists("User", user):  # The two roles of the Feature 004 approver.
        frappe.get_doc({"doctype": "User", "email": user, "first_name": "F006 Forecast Approver", "enabled": 1, "send_welcome_email": 0,
                        "user_type": "System User", "roles": [{"role": "Manufacturing Manager"}, {"role": "LED Auditor"}]}).insert()
        frappe.db.commit()
    with s.acting("forecast-approver"):
        forecast_version.approve(name, str(frappe.db.get_value("LED Forecast Version", name, "modified")))
        frappe.db.commit()
    return name


def forecast_total(name, item, last):
    rows = json.loads(frappe.db.get_value("LED Forecast Version", name, "forecast_json"))
    return sum(D(r["forecast_qty"]) for r in rows if r["item_code"] == item and nowdate() <= r["forecast_date"] <= add_days(nowdate(), last))


def quotation(supplier, qty, rate, lead):
    with s.acting("purchasing"):
        doc = s.insert({"doctype": "Supplier Quotation", "supplier": supplier, "company": s.COMPANY, "transaction_date": nowdate(),
            "valid_till": add_days(nowdate(), 30), "currency": "VND", "conversion_rate": 1, "taxes": [VAT], "items": [{"item_code": s.SINK,
            "qty": qty, "rate": rate, "uom": "Nos", "stock_uom": "Nos", "conversion_factor": 1, "warehouse": s.STORES, "lead_time_days": lead}]})
        return s.submit(doc).name


def base():
    """Masters snapshot -> approved forecast, running order C, the customer orders and two quotations. Nothing is bought yet."""
    s.require(not frappe.db.count("Work Order", {"company": s.COMPANY}), "Orders exist. Restore the masters snapshot first.")
    install_records()
    version = new_forecast()
    # Finished stock and the running order C cover the forecast before each customer order, so the plan starts at these orders.
    # A small order for tomorrow takes the 80 units that C has finished; it consumes the forecast of that day.
    through = lambda item, last: forecast_total(version, item, last)  # noqa: E731  The plan counts today as well.
    opening = {s.ITEM_A: through(s.ITEM_A, 0) + 80 + through(s.ITEM_A, 11) - through(s.ITEM_A, 1) - 200, s.ITEM_B: through(s.ITEM_B, 7)}
    later = int(through(s.ITEM_B, 12) - through(s.ITEM_B, 8))
    s.require(min(opening.values()) >= 0 and later > 0, f"Unexpected forecast: {opening} {later}")
    s.stock_in({**dict.fromkeys(PARTS, 2000), s.SINK: 200})
    s.stock_in({item: int(qty) for item, qty in opening.items() if qty}, s.FG)
    with s.acting("manager"):
        c = frappe.new_doc("Work Order")
        c.update({"company": s.COMPANY, "production_item": s.ITEM_A, "qty": 200, "use_multi_level_bom": 0, "source_warehouse": s.STORES,
                  "bom_no": frappe.db.get_value("BOM", {"item": s.ITEM_A, "is_default": 1, "docstatus": 1}, "name"),
                  "wip_warehouse": s.WIP, "fg_warehouse": s.FG, "planned_start_date": s.at(-1)})
        c.run_method("get_items_and_operations_from_bom")
    c = s.submit_work_order(c, -1)
    s.stock_entry(c.name, "Material Transfer for Manufacture", 200)
    s.record_job_cards(c.name, 80, rest=True)
    s.stock_entry(c.name, "Manufacture", 80)
    s.remaining_job_cards(c.name, 120)
    s.set_dates(c.name, s.at(-1), s.at(1, "17:00:00"))
    customers = frappe.get_all("Customer", filters={"name": ["not like", "%F00%"]}, pluck="name", order_by="creation", limit=2)
    s.sales_order(s.ITEM_A, 80, 1, customers[0])
    so_a, so_b = s.sales_order(s.ITEM_A, 400, 12, customers[0]), s.sales_order(s.ITEM_B, 320, 8, customers[1])
    if not frappe.db.exists("Supplier", RIVAL):
        frappe.get_doc({"doctype": "Supplier", "supplier_name": RIVAL, "supplier_group": "LED Component Suppliers", "country": "Vietnam",
                        "payment_terms": frappe.db.get_value("Supplier", SUPPLIER, "payment_terms")}).insert()
    need = 720 + later
    quotes = [quotation(SUPPLIER, need, 38000, 3), quotation(RIVAL, need, 36500, 12)]
    DEMO.unlink(missing_ok=True)
    remember(date=nowdate(), forecast=version, C=c.name, sales_a=so_a.name, sales_b=so_b.name, need=need, later=later, quotations=quotes)
    return s.facts()


# The purchasing half --------------------------------------------------------------

def plan_inputs(version):
    """The main store stays in scope: earlier released purchases arrived there, and Feature 003 must prove them settled.

    The WIP warehouse stays out: its material already belongs to running orders, whose output the plan counts."""
    return json.dumps({"forecast_version": version, "warehouses": [s.FG, s.STORES, "Stores - LMD"], "material_planning": {"items": [s.ITEM_A, s.ITEM_B],
        "from_date": add_days(nowdate(), 1), "to_date": add_days(nowdate(), 12), "purchase_warehouse": s.STORES, "due_soon_days": 7}})


def calculate(report, version):
    shown = report.timed("material plan: calculate", request, "planner", material_planning.preview, s.COMPANY, nowdate(), plan_inputs(version))
    run = report.timed("material plan: save", request, "planner", material_planning.save, s.COMPANY, nowdate(), plan_inputs(version), shown["snapshot_digest"])["run"]
    rows = [r for r in shown["rows"] if D(r["outstanding_qty"])]
    return run, rows


def modified(name):
    return str(frappe.db.get_value("LED Procurement Proposal", name, "modified"))


def approve_purchase(report, run, version):
    name = report.timed("proposal: hand over", request, "planner", proposals.hand_over, run, [s.SINK], None, None, version)[0]["name"]
    specs = [{"key": "1", "supplier": SUPPLIER, "deliveries": [{"order_date": nowdate()}]}, {"key": "2", "supplier": RIVAL, "deliveries": [{"order_date": nowdate()}]}]
    report.timed("proposal: compare and save", request, "purchasing", proposals.save_alternatives, name, json.dumps(specs), modified(name), "1", "On time for both orders")
    report.timed("proposal: submit", request, "purchasing", proposals.submit_proposal, name, modified(name))
    report.refused("005: the Planner cannot approve a purchase", lambda: phases.as_user("planner", proposals.decide, name, "Approved", modified(name)), frappe.PermissionError)
    result = report.timed("proposal: approve", request, "manager", proposals.decide, name, "Approved", modified(name), "Agreed")
    report.equal("005: proposal approved", result["state"], "Approved")
    return name


def review(run, rows, revision, decision="Approved"):
    return frappe.get_doc("LED MRP Run", run).review_material_purchases(rows, decision, revision)


def issue(run, rows, revision):
    return [r["name"] for r in frappe.get_doc("LED MRP Run", run).create_material_purchase_requests(rows, revision)]


def revision_now():
    return int(frappe.db.get_value("LED Operational Release", s.COMPANY, "revision") or 0)


def order_all(requests, days=3):
    """One native Purchase Order from the released requests."""
    from erpnext.stock.doctype.material_request.material_request import make_purchase_order
    doc = None
    for name in requests:
        doc = make_purchase_order(name, target_doc=doc)
    doc.update({"supplier": SUPPLIER, "transaction_date": nowdate(), "schedule_date": add_days(nowdate(), days), "taxes": []})
    for row in doc.items:
        row.update({"rate": 38000, "price_list_rate": 38000, "schedule_date": add_days(nowdate(), days)})
    doc.append("taxes", VAT)
    doc.set_missing_values()
    doc.calculate_taxes_and_totals()
    return s.submit(s.insert(doc)).name


def receive(order, total=None):
    """A native Purchase Receipt, complete or for the first `total` units."""
    doc = s.api("erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt", source_name=order)
    if total:
        kept = []
        for row in doc.items:
            take = min(D(str(row.qty)), D(total))
            if take > 0:
                row.update({"qty": float(take), "received_qty": float(take), "stock_qty": float(take)})
                kept.append(row)
            total = D(total) - max(take, D(0))
        doc.items = kept
    return s.submit(s.insert(doc)).name


def submit_request(name):
    return s.submit(frappe.get_doc("Material Request", name)).name


def ledger(item=s.SINK, warehouse=s.STORES):
    rows = frappe.get_all("Stock Ledger Entry", filters={"item_code": item, "warehouse": warehouse, "is_cancelled": 0},
        fields=["voucher_type", "voucher_no", "actual_qty", "qty_after_transaction"], order_by="posting_datetime, creation")
    return [[r.voucher_type, r.voucher_no, float(r.actual_qty), float(r.qty_after_transaction)] for r in rows]


def on_hand(item=s.SINK, warehouse=s.STORES):
    return float(frappe.db.get_value("Bin", {"item_code": item, "warehouse": warehouse}, "actual_qty") or 0)


def counts():
    return {k: frappe.db.count(k) for k in ("Material Request", "Material Request Item", "LED Replenishment Claim", "Purchase Order", "Purchase Receipt",
                                            "Work Order", "Stock Entry", "Stock Ledger Entry")}


def buy(report, boundary=lambda call: call):
    """Forecast -> material plan -> approved proposal -> release -> requests -> order -> first receipt."""
    d = s.facts()
    start = counts()
    run, rows = calculate(report, d["forecast"])
    report.equal("001-004: the plan needs only heat sinks, for both customer orders and the later forecast",
                 [sorted({r["item"] for r in rows}), sum(int(D(r["outstanding_qty"])) for r in rows)], [[s.SINK], d["need"]])
    indexes = [r["index"] for r in rows]
    proposal = approve_purchase(report, run, d["forecast"])
    report.equal("005: an approval creates no native document", counts(), start)
    remember(run=run, proposal=proposal, indexes=indexes)
    report.refused("003: the Planner cannot activate a release", lambda: request("planner", boundary(release_api.activate_operational_release), run, revision_now()),
                   frappe.PermissionError)
    active = report.timed("release: activate", request, "manager", boundary(release_api.activate_operational_release), run, revision_now())
    report.check("003: not approved rows are refused", refused("planner", "Renew manager review", boundary(issue), run, indexes, active["revision"]))
    report.timed("release: review", request, "manager", boundary(review), run, indexes, active["revision"])
    report.equal("003: nothing is created before the release", counts(), start)
    made = report.timed("release: create requests", request, "planner", boundary(issue), run, indexes, active["revision"])
    report.equal("003: one request and one Claim for each row", [len(set(made)), counts()["LED Replenishment Claim"] - start["LED Replenishment Claim"]],
                 [len(indexes)] * 2)
    again = report.timed("release: the same request again", request, "planner", issue, run, indexes, active["revision"])
    report.equal("003: a retry returns the same documents", [again, counts()["Material Request"]], [made, start["Material Request"] + len(made)])
    remember(requests=made, revision=active["revision"])
    for name in made:
        request("planner", submit_request, name)
    order = request("purchasing", order_all, made)
    lines = frappe.get_all("Purchase Order Item", filters={"parent": order}, fields=["qty", "material_request"], order_by="idx")
    report.equal("native: every order row names its request", [sorted(r.material_request for r in lines), sum(int(r.qty) for r in lines)], [sorted(made), d["need"]])
    report.equal("ledger: no heat sink in stock before the receipt", on_hand(), 0.0)
    receipt = request("warehouse", receive, order, FIRST_DELIVERY)
    report.equal("native: partial receipt of 500", [on_hand(), ledger()[-1][0], frappe.db.get_value("Purchase Order", order, "status")],
                 [500.0, "Purchase Receipt", "To Receive and Bill"])
    remember(purchase_order=order, first_receipt=receipt)
    return s.facts()


def produce_orders(report):
    """The native Production Plan of the same two Sales Orders. It makes no own purchase request."""
    d = s.facts()
    before = frappe.db.count("Material Request")
    with s.acting("planner"):
        doc = frappe.new_doc("Production Plan")
        orders = [frappe.get_doc("Sales Order", d[k]) for k in ("sales_a", "sales_b")]
        doc.update({"company": s.COMPANY, "get_items_from": "Sales Order", "for_warehouse": s.STORES, "posting_date": nowdate(),
            "sales_orders": [{"sales_order": o.name, "sales_order_date": o.transaction_date, "customer": o.customer, "grand_total": o.grand_total} for o in orders]})
        s.api("frappe.handler.run_doc_method", docs=s.payload(doc), method="get_items")
        plan = frappe.response.docs[-1]
        for row, begin in zip(plan.po_items, (3, 5), strict=True):
            row.update({"planned_start_date": s.at(begin), "include_exploded_items": 0, "warehouse": s.FG})
        plan = s.submit(s.insert(plan))
    orders = s.plan_orders(plan, {s.ITEM_A: 3, s.ITEM_B: 5})
    s.set_dates(orders[s.ITEM_A].name, s.at(3), s.at(3, "18:00:00"))
    s.set_dates(orders[s.ITEM_B].name, s.at(5), s.at(5, "17:00:00"))
    remember(plan=plan.name, A=orders[s.ITEM_A].name, B=orders[s.ITEM_B].name)
    report.equal("native: the Work Orders name the planned Sales Orders", [frappe.db.get_value("Work Order", orders[i].name, "sales_order") for i in (s.ITEM_A, s.ITEM_B)],
                 [d["sales_a"], d["sales_b"]])
    report.equal("native: the Production Plan bought nothing twice", frappe.db.count("Material Request"), before)


def reconcile(report):
    """Identities and quantities of the finished journey, read from the native tables."""
    d = s.facts()
    requested = {r.parent: r for r in frappe.get_all("Material Request Item", filters={"parent": ["in", d["requests"]]}, fields=["parent", "stock_qty", "ordered_qty", "received_qty"])}
    total = lambda field: int(sum(r[field] for r in requested.values()))  # noqa: E731
    report.equal("reconcile: requested = ordered = received", [total("stock_qty"), total("ordered_qty"), total("received_qty")], [d["need"]] * 3)
    receipts = frappe.get_all("Purchase Receipt Item", filters={"purchase_order": d["purchase_order"], "docstatus": 1}, fields=["parent", "qty"])
    used = frappe.db.sql("""SELECT SUM(d.qty) FROM `tabStock Entry Detail` d JOIN `tabStock Entry` e ON e.name=d.parent
        WHERE e.work_order=%s AND e.docstatus=1 AND e.purpose='Material Transfer for Manufacture' AND d.item_code=%s""", (d["B"], s.SINK))[0][0]
    report.equal("reconcile: order B took its 320 heat sinks from this stock", int(used), 320)
    report.equal("reconcile: Bin = ledger = receipts - use", [on_hand(), ledger()[-1][3], float(sum(r.qty for r in receipts) - used)], [float(d["need"] - 320)] * 3)
    opening = [r for r in ledger() if r[3] == 0][-1]
    report.check("reconcile: the stock was empty before the first receipt of this order", ledger()[ledger().index(opening) + 1][1] == d["first_receipt"], ledger()[-5:])
    report.equal("reconcile: B finished 100 of 320", float(frappe.db.get_value("Work Order", d["B"], "produced_qty")), 100.0)
    report.rows.append({"check": "documents", "passed": True, "detail": {**d, "receipts": sorted({r.parent for r in receipts}), "ledger": ledger()}})


def pickup():
    """Find what a person made by hand so far in this story, so that the browser driver can continue on the same documents.

    Reads only. Every name follows from stored links: active release -> Claims -> requests -> order -> receipt, and
    Sales Orders -> Production Plan -> Work Orders.
    """
    d = {k: v for k, v in s.facts().items() if k in ("date", "forecast", "C", "sales_a", "sales_b", "need", "later", "quotations")}
    first = lambda doctype, filters, field="name": next(iter(frappe.get_all(doctype, filters=filters, pluck=field, order_by="creation", limit=1)), None)  # noqa: E731
    domain = frappe.db.get_value("LED Operational Release", s.COMPANY, ["active_run", "revision"], as_dict=True) or frappe._dict()
    claims = frappe.get_all("LED Replenishment Claim", filters={"source_run": domain.active_run or "", "company": s.COMPANY, "action": "Purchase"}, pluck="native_name")
    if claims and str(frappe.db.get_value("LED MRP Run", domain.active_run, "as_of_date")) == d["date"]:
        reviews = json.loads(frappe.db.get_value("LED MRP Run", domain.active_run, "review_json") or "{}")
        d.update(run=domain.active_run, revision=int(domain.revision), requests=sorted(claims), indexes=sorted(int(k) for k in reviews),
                 proposal=first("LED Procurement Proposal", {"source_run": domain.active_run, "state": "Approved"}))
        d["purchase_order"] = first("Purchase Order Item", {"material_request": ["in", claims], "docstatus": 1}, "parent")
        d["first_receipt"] = d["purchase_order"] and first("Purchase Receipt Item", {"purchase_order": d["purchase_order"], "docstatus": 1}, "parent")
    for key, order in (("A", d["sales_a"]), ("B", d["sales_b"])):
        d["plan"] = first("Production Plan Sales Order", {"sales_order": order, "docstatus": 1}, "parent")
        d[key] = first("Work Order", {"sales_order": order, "docstatus": 1})
    d = {k: v for k, v in d.items() if v}
    DEMO.write_text(json.dumps(d, indent=1))
    return d


# Release qualification ------------------------------------------------------------

@contextmanager
def candidate():
    """The accepted Feature 003 test admission of exactly this site. It never enables the release."""
    from led_planning.tests import feature003_isolation as guard

    config = json.loads((s.SITES / s.SITE / "site_config.json").read_text())
    case = s.SITES / s.SITE / "private/feature003-authorization.json"
    case.write_text(json.dumps({"site": s.SITE, "owner_reference": OWNER, "database": config["db_name"], "db_host": config["db_host"],
        "database_absent_before": True, "site_absent_before": True, "application_source": str(s.APP),
        **{k: config[k] for k in ("redis_cache", "redis_queue", "redis_socketio")}}))
    case.chmod(0o600)
    configure(led_release_enabled=False, led_release_profile=None, feature003_owner_authorization=OWNER, feature003_isolated_test=True)
    proofs, original = [], release_sources.boundary

    @contextmanager
    def observed(*args, **kwargs):
        with original(*args, **kwargs) as proof:
            proofs.append(proof)
            yield proof

    def wrap(call):
        def run(*args, **kwargs):
            with release_sources.candidate_profile(), patch.object(release_sources, "boundary", observed):
                return call(*args, **kwargs)
        return run
    with patch.dict(guard.REPLAYS, {s.SITE: s.DATABASE}), patch.object(guard, "REPLAY_OWNER", OWNER):
        try:
            yield wrap, proofs, original
        finally:
            release_off()


def stock_note(qty, post=True):
    with s.acting("warehouse"):
        return s.submit(s.insert({"doctype": "Stock Entry", "stock_entry_type": "Material Receipt", "purpose": "Material Receipt", "company": s.COMPANY,
            "to_warehouse": s.STORES, "remarks": "Release qualification", "items": [{"item_code": s.SINK, "qty": qty, "t_warehouse": s.STORES, "basic_rate": 38000}]})).name


def undo(name):
    """Remove a qualification fixture. No business role may cancel a Stock Entry, so the administrator does."""
    with s.acting("Administrator"):
        frappe.get_doc("Stock Entry", name).cancel()
        frappe.db.commit()


def certify(report):
    """Feature 003 on this site and this source: refusals, races and retries, before the release may be enabled."""
    with candidate() as (wrap, proofs, original):
        d = s.facts()
        run, rows = calculate(report, d["forecast"])
        indexes, start, revision = [r["index"] for r in rows], counts(), revision_now()
        activate = release_api.activate_operational_release
        report.check("003: the disabled release refuses everyone", refused("manager", "Operational release is unavailable", activate, run, revision))
        report.refused("003: the Planner cannot activate", lambda: request("planner", wrap(activate), run, revision), frappe.PermissionError)
        report.refused("003: a user limited to one warehouse cannot activate", lambda: request("limited", wrap(activate), run, revision), frappe.PermissionError)
        report.check("003: an old revision is refused", refused("manager", "revision changed", wrap(activate), run, revision + 5))
        result = report.timed("release: activate", request, "manager", wrap(activate), run, revision)
        report.equal("003: activated once", [result["active_run"], result["revision"], request("manager", wrap(activate), run, revision + 1)["existing"]], [run, revision + 1, True])
        revision += 1

        def clean():
            proof = proofs[-1]
            report.check("003: locks are given back and the read-only reader was used", proof.cleanups_done and not proof.held and proof.reader_used,
                         {k: proof.metrics.get(k) for k in ("rows_scanned", "fence_acquisition_seconds", "lock_hold_seconds", "release_body_seconds")})
        clean()
        report.check("003: a row without review is refused", refused("planner", "Renew manager review", wrap(issue), run, indexes[:1], revision))
        report.refused("003: the Planner cannot review", lambda: request("planner", wrap(review), run, indexes, revision), frappe.PermissionError)
        report.timed("release: review", request, "manager", wrap(review), run, indexes, revision)
        changed = stock_note(5)
        report.check("003: changed stock between review and release is refused", refused("planner", "changed", wrap(issue), run, indexes[:1], revision))
        undo(changed)
        report.equal("003: refusals created nothing", {k: v for k, v in counts().items() if not k.startswith("Stock")}, {k: v for k, v in start.items() if not k.startswith("Stock")})
        made = report.timed("release: create two requests", request, "planner", wrap(issue), run, indexes[:2], revision)
        clean()
        report.equal("003: an exact retry creates nothing", [request("planner", issue, run, indexes[:2], revision), counts()["Material Request"]], [made, start["Material Request"] + 2])

        real, calls = release_control.sources.canonical, []

        def broken(value):  # The last write of the release fails after the native draft exists.
            if calls and isinstance(value, list) and value and "claim" in value[0]:
                raise RuntimeError("stopped before the end")
            return real(value)
        calls.append(1)
        with patch.object(release_control.sources, "canonical", broken):
            report.check("003: a failure at the last write leaves nothing behind", refused("planner", "stopped before the end", wrap(issue), run, indexes[2:3], revision)
                         and counts()["Material Request"] == start["Material Request"] + 2)

        inside, finished, waited = Event(), [], []

        @contextmanager
        def slow(*args, **kwargs):
            with original(*args, **kwargs) as proof:
                inside.set()
                time.sleep(3)
                yield proof
            finished.append("release")

        def writer():
            s.connect()
            try:
                inside.wait(60)
                begin = time.monotonic()
                name = stock_note(1)
                finished.append("writer")
                waited.append((name, round(time.monotonic() - begin, 2)))
            finally:
                frappe.destroy()

        def slowly():
            with patch.object(release_sources, "boundary", slow), release_sources.candidate_profile():
                return issue(run, indexes[2:3], revision)
        with ThreadPoolExecutor(1) as pool:
            job = pool.submit(writer)
            request("planner", slowly)
            job.result(90)
        report.check("003: a stock posting waits until the release is committed", finished[0] == "release" and waited[0][1] > 1, {"order": finished, "waited": waited})
        undo(waited[0][0])
        rest = request("planner", wrap(issue), run, indexes, revision)
        report.equal("003: the rest is released once", [len(set(rest)), counts()["LED Replenishment Claim"] - start["LED Replenishment Claim"]], [len(indexes)] * 2)
        report.check("003: an open obligation blocks the next plan", refused("manager", "", wrap(activate), calculate(report, d["forecast"])[0], revision))
    report.check("003: the release is off again", not procurement_proposal.release_available())
    (EVIDENCE / "certified-digests.json").write_text(json.dumps(digests("phase-certify.json"), indent=1))


def enable(report):
    """Enable the genuine profile, only for the exact source, schema and runtime that `certify` proved."""
    proven = json.loads((EVIDENCE / "phase-certify.json").read_text())
    s.require(proven["failed"] == 0, "The qualification failed; the release stays off")
    profile = json.loads((EVIDENCE / "certified-digests.json").read_text())
    now = digests(profile["proof_reference"])
    s.require(now == profile, f"The source or schema differs from the qualified one: {[k for k in now if now[k] != profile[k]]}")
    for key in ("source_digest", "runtime_digest", "manifest_digest"):
        configure(led_release_enabled=True, led_release_profile={**profile, key: "0" * 64})
        report.check(f"003: a wrong {key} keeps the release off", not procurement_proposal.release_available())
    configure(led_release_enabled=True, led_release_profile={**profile, "site": "another.site"})
    report.check("003: a profile of another site keeps the release off", not procurement_proposal.release_available())
    configure(led_release_enabled=True, led_release_profile=profile)
    report.check("003: the qualified profile enables it", procurement_proposal.release_available())


def disable(report):
    report.check("003: the release is off", not procurement_proposal.release_available())


def journey(report):
    """The whole journey through the services and native API. The release is on only for its own steps."""
    try:
        enable(report)
        buy(report)
    finally:
        release_off()
    report.check("003: the release is off after the requests exist", not procurement_proposal.release_available())
    produce_orders(report)
    phases.journey(report)
    reconcile(report)


def main():
    phase = sys.argv[1]
    if phase == "disable":  # `admit` refuses a site whose release is on, so this phase switches it off first.
        release_off()
    s.admit()
    s.connect()
    EVIDENCE.mkdir(exist_ok=True)
    try:
        if phase in ("base", "pickup"):
            print(json.dumps(globals()[phase](), indent=1, default=str))
            return
        report = Report(phase)
        try:
            globals()[phase](report)
        except Exception as error:
            import traceback
            frappe.db.rollback()
            report.check("the phase ran to its end", False, traceback.format_exc()[-2000:])
            print(type(error).__name__)
        report.close()
    finally:
        if getattr(frappe.local, "db", None):
            frappe.db.rollback()
        frappe.destroy()


if __name__ == "__main__":
    main()
