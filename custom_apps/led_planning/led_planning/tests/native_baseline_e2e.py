"""ERPNext native P0-06. Run from the E2E bench. All test records roll back."""
import json
import os
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import frappe
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

SITE = "led-e2e-test.localhost"
COMPANY = "LED Manufacturing Demo"
STORES, WIP, FG, GROUP = (
    "Stores - LMD", "Work In Progress - LMD", "Finished Goods - LMD", "All Warehouses - LMD",
)
USERS = {
    "Sales Officer": "sales", "Demand Planner": "demand", "Production Planner": "planner",
    "Production Manager": "production.manager", "Purchasing Officer": "purchasing",
    "Warehouse Officer": "warehouse", "Shop Floor Operator": "shopfloor",
    "Master Data Manager": "masterdata", "Auditor": "auditor",
}
TABLES = (
    "Item", "Warehouse", "Workstation", "Operation", "BOM", "Customer", "Sales Order",
    "Sales Forecast", "Master Production Schedule", "Production Plan", "Material Request",
    "Request for Quotation", "Supplier Quotation", "Purchase Order", "Purchase Receipt",
    "Work Order", "Job Card", "Stock Entry", "Stock Ledger Entry", "Bin", "GL Entry",
    "LED Forecast Version", "LED MRP Run", "LED Replenishment Claim", "LED MTS Allocation",
)


def main():
    bench = Path.cwd()
    sites = bench / "sites"
    if bench.name != "led-release03-bench2" or not (sites / SITE / "site_config.json").is_file():
        raise RuntimeError("Run from the configured LED E2E bench")
    os.chdir(sites)
    frappe.init(site=SITE, sites_path=str(sites))
    frappe.connect()
    try:
        NativeWorkflow().run()
    finally:
        frappe.db.rollback()
        frappe.destroy()


class NativeWorkflow:
    def __init__(self):
        self.passed = 0
        self.tag = "P006-" + uuid4().hex[:8].upper()
        self.now = frappe.utils.now_datetime()
        self.today = str(self.now.date())
        self.due = str(self.now.date() + timedelta(days=5))
        frappe.local.request = Request(EnvironBuilder(method="POST", path="/api/method").get_environ())

    def ok(self, text):
        self.passed += 1
        print("PASS", self.role, text, flush=True)

    def as_role(self, role):
        self.role = "LED " + role
        frappe.set_user(f"led.p0.{USERS[role]}@example.invalid")
        roles = set(frappe.get_roles()) - {"All", "Desk User", "Guest"}
        assert roles == {self.role}, (self.role, roles)

    def api(self, path, **kwargs):
        from frappe.handler import execute_cmd

        assert path.startswith(("erpnext.", "frappe.")), path
        assert frappe.override_whitelisted_method(path) == path, path
        frappe.local.response = frappe._dict(docs=[])
        frappe.local.form_dict = frappe._dict(kwargs)
        return execute_cmd(path)

    @staticmethod
    def payload(doc):
        return frappe.as_json(doc if isinstance(doc, dict) else doc.as_dict())

    def insert(self, doc):
        return self.api("frappe.client.insert", doc=self.payload(doc))

    def submit(self, doc):
        record = self.api("frappe.client.submit", doc=self.payload(doc))
        assert record.docstatus == 1
        self.ok(f"submitted {record.doctype} {record.name}")
        return self.read(record.doctype, record.name)

    def read(self, doctype, name):
        from frappe.api.v1 import read_doc

        frappe.local.form_dict = frappe._dict()
        return read_doc(doctype, name)

    def method(self, doc, name, **kwargs):
        self.api("frappe.handler.run_doc_method", dt=doc.doctype, dn=doc.name,
                 method=name, args=json.dumps(kwargs))
        return frappe.response.message

    def draft_method(self, doctype, values, name):
        doc = frappe.new_doc(doctype)
        doc.update(values)
        self.api("frappe.handler.run_doc_method", docs=self.payload(doc), method=name)
        return frappe.response.docs[-1]

    def deny(self, label, operation, error=frappe.PermissionError):
        frappe.db.savepoint("p006_negative")
        try:
            operation()
        except error:
            self.ok(label)
        else:
            raise AssertionError(label + " unexpectedly succeeded")
        finally:
            frappe.db.rollback(save_point="p006_negative")
            frappe.db.release_savepoint("p006_negative")

    @staticmethod
    def counts():
        return {dt: frappe.db.count(dt) for dt in TABLES}

    @staticmethod
    def signature():
        inventory_evidence = {
            "Bin": ["item_code", "warehouse", "actual_qty", "reserved_qty", "projected_qty"],
            "Stock Ledger Entry": ["voucher_type", "voucher_no", "item_code", "warehouse",
                                   "actual_qty", "qty_after_transaction", "is_cancelled"],
            "GL Entry": ["voucher_type", "voucher_no", "account", "debit", "credit", "is_cancelled"],
        }
        return {
            dt: frappe.get_all(dt, fields=["name", "modified", "docstatus", *inventory_evidence.get(dt, ())],
                               order_by="name")
            for dt in TABLES
        }

    def run(self):
        self.as_role("Master Data Manager")
        before, history = self.counts(), self.signature()
        try:
            with (
                patch.object(frappe.db, "commit", side_effect=AssertionError("Unexpected commit")),
                patch.object(frappe, "sendmail", side_effect=AssertionError("Unexpected external email")),
            ):
                self.audit_roles()
                bom = self.master_data()
                so = self.sales_order()
                self.sales_forecast()
                plan, mr = self.planning(bom, so)
                self.buying(mr)
                wo, jc = self.work_order(plan)
                self.production(wo, jc)
                self.audit_records(so, plan, mr, wo, jc)
                completed = self.counts()
                assert all(completed[dt] == before[dt] for dt in TABLES if dt.startswith("LED "))
        finally:
            frappe.db.rollback()
            after = self.counts()
            assert after == before, (before, after)
            assert self.signature() == history, "Pre-existing documents changed"
            self.ok(f"rollback restored {len(TABLES)} document tables and pre-existing record signatures")
        print(f"SUMMARY {self.passed} PASS, 0 FAIL")

    def audit_roles(self):
        for role in USERS:
            self.as_role(role)
            if role in {"Sales Officer", "Purchasing Officer", "Warehouse Officer"}:
                assert frappe.has_permission("Account", ptype="select")
                assert not any(frappe.has_permission("Account", ptype=flag) for flag in ("read", "export", "write"))
            if role == "Shop Floor Operator":
                assert not frappe.has_permission("Work Order", ptype="write")
            for doctype in ("Sales Order", "Sales Forecast", "BOM", "Production Plan", "Material Request",
                            "Request for Quotation", "Supplier Quotation", "Purchase Order", "Purchase Receipt",
                            "Work Order", "Job Card", "Stock Entry"):
                assert not frappe.has_permission(doctype, ptype="cancel"), (role, doctype)
            writable = frappe.has_permission("Production Plan", ptype="write")
            assert bool(writable) == (role == "Production Planner")
            if writable:
                assert frappe.has_permission("Material Request", ptype="create")
                assert frappe.has_permission("Material Request", ptype="submit")
        assert frappe.db.exists("Role", "LED System Administrator")
        assert not frappe.db.get_value("Role", "LED System Administrator", "disabled")
        assert not frappe.db.exists("Has Role", {"role": "LED System Administrator", "parenttype": "User"})
        self.ok("10 roles inventoried, 9 single-role operators, IT role unassigned")
        self.ok("native cancellation denied by all business roles and Plan writers already have MR Create/Submit")

    def master_data(self):
        self.as_role("Master Data Manager")
        self.rm, self.product = self.tag + "-DIODE", self.tag + "-LED"
        for name, group, purchase, sell, rate in (
            (self.rm, "LED Raw Materials", 1, 0, 5000), (self.product, "LED Finished Goods", 0, 1, 0),
        ):
            item = self.insert({"doctype": "Item", "item_code": name, "item_name": name, "item_group": group,
                                "stock_uom": "Nos", "is_stock_item": 1, "is_purchase_item": purchase,
                                "is_sales_item": sell, "valuation_rate": rate,
                                "default_material_request_type": "Purchase" if purchase else "Manufacture"})
            self.ok(f"created Item {item.name}")
        wh = self.insert({"doctype": "Warehouse", "warehouse_name": self.tag + " QC",
                          "company": COMPANY, "parent_warehouse": GROUP, "is_group": 0})
        station = self.insert({"doctype": "Workstation", "workstation_name": self.tag + " Bench",
                               "production_capacity": 1, "working_hours": [
                                   {"start_time": "00:00:00", "end_time": "23:59:00", "enabled": 1}]})
        operation = self.insert({"doctype": "Operation", "name": self.tag + " Assembly",
                                 "workstation": station.name})
        self.ok(f"created Warehouse {wh.name}, Workstation {station.name}, Operation {operation.name}")
        bom = self.insert({"doctype": "BOM", "item": self.product, "quantity": 1, "company": COMPANY,
                           "currency": "VND", "is_active": 1, "is_default": 1, "with_operations": 1,
                           "transfer_material_against": "Work Order", "default_source_warehouse": STORES,
                           "items": [{"item_code": self.rm, "qty": 2, "uom": "Nos", "rate": 5000,
                                      "source_warehouse": STORES}],
                           "operations": [{"operation": operation.name, "workstation": station.name,
                                           "time_in_mins": 3, "hour_rate": 1000}]})
        return self.submit(bom)

    def sales_order(self):
        self.as_role("Sales Officer")
        customer = self.insert({"doctype": "Customer", "customer_name": self.tag + " Buyer",
                                "customer_type": "Company", "customer_group": "Commercial", "territory": "Vietnam"})
        self.ok(f"created Customer {customer.name}")
        order = self.insert({"doctype": "Sales Order", "customer": customer.name, "company": COMPANY,
                             "transaction_date": self.today, "delivery_date": self.due, "currency": "VND",
                             "items": [{"item_code": self.product, "qty": 3, "uom": "Nos",
                                        "rate": 20000, "warehouse": FG, "delivery_date": self.due}]})
        self.as_role("Production Planner")
        self.deny("cannot submit Sales Order", lambda: self.submit(order))
        self.as_role("Sales Officer")
        order = self.submit(order)
        self.deny("cannot cancel Sales Order", lambda: self.api("frappe.client.cancel", doctype=order.doctype,
                                                               name=order.name))
        return order

    def sales_forecast(self):
        self.as_role("Demand Planner")
        forecast = self.insert({"doctype": "Sales Forecast", "company": COMPANY, "parent_warehouse": GROUP,
                                "from_date": self.today, "demand_number": 2, "frequency": "Weekly",
                                "selected_items": [{"item_code": self.product}],
                                "items": [{"item_code": self.product, "uom": "Nos", "delivery_date": self.due,
                                           "demand_qty": 3}]})
        baseline = frappe.db.count("Production Plan")
        forecast = self.submit(forecast)
        assert forecast.status == "Planned" and frappe.db.count("Production Plan") == baseline
        self.deny("native Forecast to MPS lacks target Create for Demand Planner",
                  lambda: self.api("erpnext.manufacturing.doctype.sales_forecast.sales_forecast.create_mps",
                                   source_name=forecast.name))
        self.ok("Sales Forecast submitted without generating a Production Plan")

    def planning(self, bom, so):
        self.as_role("Production Planner")
        plan = self.draft_method("Production Plan", {
            "company": COMPANY, "get_items_from": "Sales Order", "customer": so.customer,
            "for_warehouse": STORES, "reserve_stock": 0, "posting_date": self.today,
            "sales_orders": [{"sales_order": so.name, "sales_order_date": so.transaction_date,
                              "customer": so.customer, "grand_total": so.grand_total}],
        }, "get_items")
        assert len(plan.po_items) == 1 and plan.po_items[0].sales_order == so.name
        assert plan.po_items[0].bom_no == bom.name and plan.po_items[0].planned_qty == 3
        plan.po_items[0].planned_start_date = str(self.now.replace(microsecond=0) + timedelta(hours=1))
        rows = self.api("erpnext.manufacturing.doctype.production_plan.production_plan.get_items_for_material_requests",
                        doc=self.payload(plan))
        assert len(rows) == 1 and rows[0]["item_code"] == self.rm and rows[0]["quantity"] == 6, rows
        plan.set("mr_items", rows)
        plan = self.submit(self.insert(plan))
        self.as_role("Production Manager")
        self.deny("Plan Read alone cannot create MR", lambda: self.method(plan, "make_material_request"))
        self.as_role("Auditor")
        self.deny("Auditor cannot create Work Order from an open Plan", lambda: self.method(plan, "make_work_order"))
        self.as_role("Production Planner")
        self.deny("Planner cannot create Work Order from Plan", lambda: self.method(plan, "make_work_order"))
        from frappe.model.document import Document

        permission = Document.has_permission
        internal_mr_creates = []

        def observe(doc, permtype="read", **kwargs):
            if doc.doctype == "Material Request" and permtype == "create":
                internal_mr_creates.append(bool(doc.flags.ignore_permissions))
            return permission(doc, permtype, **kwargs)

        with patch.object(Document, "has_permission", observe):
            self.method(plan, "make_material_request")
        assert internal_mr_creates == [True]
        self.ok("observed native MR Create bypass; actor has MR Create/Submit and only Planner has Plan Write")
        mr_rows = frappe.get_all("Material Request Item", filters={"production_plan": plan.name},
                                 fields=["parent", "item_code", "sales_order", "qty", "warehouse"])
        assert len(mr_rows) == 1 and mr_rows[0].item_code == self.rm and mr_rows[0].sales_order == so.name
        mr = self.read("Material Request", mr_rows[0].parent)
        assert mr.docstatus == 0 and mr.material_request_type == "Purchase" and mr.items[0].qty == 6
        mr = self.submit(mr)
        self.deny("cannot cancel Material Request", lambda: self.api("frappe.client.cancel",
                                                                    doctype=mr.doctype, name=mr.name))
        return plan, mr

    def buying(self, mr):
        self.as_role("Purchasing Officer")
        supplier = "Viet LED Components Co., Ltd."
        rfq = self.api("erpnext.stock.doctype.material_request.material_request.make_request_for_quotation",
                       source_name=mr.name)
        rfq.update({"schedule_date": self.due, "suppliers": [{"supplier": supplier, "send_email": 0}]})
        rfq = self.submit(self.insert(rfq))
        sq = self.api("erpnext.buying.doctype.request_for_quotation.request_for_quotation.make_supplier_quotation_from_rfq",
                      source_name=rfq.name, for_supplier=supplier)
        sq.valid_till = self.due
        sq.items[0].rate = 5000
        sq = self.submit(self.insert(sq))
        assert sq.items[0].request_for_quotation == rfq.name and sq.items[0].material_request == mr.name
        po = self.api("erpnext.buying.doctype.supplier_quotation.supplier_quotation.make_purchase_order",
                      source_name=sq.name)
        assert po.items[0].supplier_quotation == sq.name and po.items[0].material_request == mr.name
        po = self.submit(self.insert(po))
        receipt_path = "erpnext.buying.doctype.purchase_order.purchase_order.make_purchase_receipt"
        self.deny("Purchasing cannot map Purchase Receipt without Create", lambda: self.api(receipt_path,
                                                                                            source_name=po.name))
        self.as_role("Warehouse Officer")
        receipt = self.submit(self.insert(self.api(receipt_path, source_name=po.name)))
        assert receipt.items[0].purchase_order == po.name and receipt.items[0].material_request == mr.name
        self.assert_ledger(receipt, {(self.rm, STORES): 6})
        assert self.stock(self.rm, STORES) == 6
        self.deny("cannot cancel Purchase Receipt", lambda: self.api("frappe.client.cancel",
                                                                     doctype=receipt.doctype, name=receipt.name))
        self.ok(f"received 6 units into {STORES}, linked MR → RFQ → SQ → PO → PR")

    def work_order(self, plan):
        self.as_role("Production Manager")
        self.method(plan, "make_work_order")
        names = self.api("frappe.client.get_list", doctype="Work Order",
                         filters={"production_plan": plan.name}, fields=["name"])
        assert len(names) == 1
        wo = self.read("Work Order", names[0]["name"])
        assert wo.production_item == self.product and wo.qty == 3 and wo.production_plan == plan.name
        assert wo.source_warehouse == STORES and wo.wip_warehouse == WIP and wo.fg_warehouse == FG
        self.as_role("Production Planner")
        self.deny("Planner cannot submit Work Order", lambda: self.submit(wo))
        self.as_role("Production Manager")
        wo = self.submit(wo)
        rows = self.api("frappe.client.get_list", doctype="Job Card", filters={"work_order": wo.name},
                        fields=["name", "docstatus", "for_quantity"])
        assert len(rows) == 1 and rows[0].docstatus == 0 and rows[0].for_quantity == 3
        self.ok(f"native Work Order Submit generated Draft Job Card {rows[0].name}")
        self.deny("Production Manager cannot cancel Work Order", lambda: self.api(
            "frappe.client.cancel", doctype="Work Order", name=wo.name))
        return wo, rows[0].name

    def production(self, wo, job_card):
        from erpnext.stock.doctype.stock_entry.stock_entry import OperationsNotCompleteError

        stock_path = "erpnext.manufacturing.doctype.work_order.work_order.make_stock_entry"
        self.as_role("Warehouse Officer")
        transfer = self.submit(self.insert(self.api(stock_path, work_order_id=wo.name,
                                                   purpose="Material Transfer for Manufacture")))
        assert self.stock(self.rm, STORES) == 0 and self.stock(self.rm, WIP) == 6
        self.deny("Manufacture is blocked before Job Card completion", lambda: self.api(
            stock_path, work_order_id=wo.name, purpose="Manufacture"), OperationsNotCompleteError)
        self.as_role("Shop Floor Operator")
        job_path = "erpnext.manufacturing.doctype.job_card.job_card.make_time_log"
        start = self.now.replace(microsecond=0) - timedelta(minutes=10)
        self.api(job_path, kwargs={"job_card_id": job_card, "start_time": str(start), "employees": []})
        self.api(job_path, kwargs={"job_card_id": job_card, "complete_time": str(start + timedelta(minutes=9)),
                                   "completed_qty": 3, "employees": []})
        jc = self.read("Job Card", job_card)
        assert jc.docstatus == 0 and len(jc.time_logs) == 1 and jc.time_logs[0].completed_qty == 3
        self.ok("recorded time and completed quantity on Draft Job Card")
        assert frappe.has_permission("Job Card", ptype="submit", doc=jc)
        self.deny("Job Card Submit requires Work Order Write, Shop Floor cannot finalize", lambda: self.submit(jc))
        self.as_role("Production Manager")
        jc = self.submit(self.read("Job Card", job_card))
        assert jc.total_completed_qty == 3 and len(jc.time_logs) == 1
        self.deny("Production Manager cannot cancel Job Card",
                  lambda: self.api("frappe.client.cancel", doctype="Job Card", name=jc.name))
        self.as_role("Shop Floor Operator")
        before = frappe.db.count("Stock Entry")
        mapped = self.api(stock_path, work_order_id=wo.name, purpose="Manufacture")
        assert mapped["work_order"] == wo.name and frappe.db.count("Stock Entry") == before
        self.deny("Shop Floor can map a Stock Entry in memory but cannot persist it", lambda: self.insert(mapped))
        self.as_role("Warehouse Officer")
        manufacture = self.submit(self.insert(self.api(stock_path, work_order_id=wo.name, purpose="Manufacture")))
        assert self.stock(self.rm, STORES) == 0 and self.stock(self.rm, WIP) == 0 and self.stock(self.product, FG) == 3
        updated = self.read("Work Order", wo.name)
        assert updated.status == "Completed" and updated.produced_qty == 3
        self.assert_ledger(transfer, {(self.rm, STORES): -6, (self.rm, WIP): 6})
        self.assert_ledger(manufacture, {(self.rm, WIP): -6, (self.product, FG): 3})
        self.deny("Warehouse Officer cannot cancel Manufacture Stock Entry", lambda: self.api(
            "frappe.client.cancel", doctype="Stock Entry", name=manufacture.name))
        self.ok("9-minute Job Card, Work Order Completed; Stores 0, WIP 0, Finished Goods +3; ledger agrees")

    @staticmethod
    def assert_ledger(entry, expected):
        # Test observer only. Posting succeeds under the normal business role.
        rows = frappe.get_all("Stock Ledger Entry", filters={"voucher_type": entry.doctype,
                     "voucher_no": entry.name, "is_cancelled": 0}, fields=["item_code", "warehouse", "actual_qty"])
        assert len(rows) == len(expected) and {(r.item_code, r.warehouse): r.actual_qty for r in rows} == expected, rows

    @staticmethod
    def stock(item, warehouse):
        return Decimal(str(frappe.db.get_value("Bin", {"item_code": item, "warehouse": warehouse}, "actual_qty") or 0))

    def audit_records(self, so, plan, mr, wo, job_card):
        self.as_role("Auditor")
        for row in (so, plan, mr, wo, frappe._dict(doctype="Job Card", name=job_card)):
            assert self.read(row.doctype, row.name).name == row.name
            assert not frappe.has_permission(row.doctype, ptype="write", doc=row.name)
        self.deny("Auditor cannot save Sales Order", lambda: self.api("frappe.client.save", doc=self.payload(so)))
        self.ok("read-only role routes across the native workflow verified")


if __name__ == "__main__":
    main()
