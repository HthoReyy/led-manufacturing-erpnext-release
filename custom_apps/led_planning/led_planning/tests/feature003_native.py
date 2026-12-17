"""Explicit native execution of an already released isolated Feature 003 batch.

No fixture, forecast, release authority or stock is fabricated here. ``execute``
consumes committed release evidence supplied by the integration driver. Each
successful checkpoint is a native request transaction and remains for review.
There are no automatic retries after an uncertain native commit.
"""
from datetime import timedelta
from decimal import Decimal
import json

import frappe

from led_planning.tests.feature003_isolation import assert_isolated_site


def q(value):
    return Decimal(str(value or 0))


def equal(actual, expected, label):
    if abs(q(actual)-q(expected)) > Decimal("0.000001"):
        raise AssertionError(f"{label}: {actual} != {expected}")


def ensure_personas():
    """Add only specifically named test users, without widening existing roles."""
    assert_isolated_site()
    if frappe.session.user != "Administrator":
        raise frappe.PermissionError("Isolated persona setup requires Administrator")
    company = frappe.get_doc("Company", "LED Manufacturing Demo")
    operating_account = "Expenses Included In Valuation - LMD"
    if company.default_operating_cost_account not in (None, "", operating_account):
        raise AssertionError("Existing Company operating account conflicts with isolated fixture")
    if not company.default_operating_cost_account:
        if not frappe.db.exists("Account", {"name": operating_account, "company": company.name,
                                            "is_group": 0, "disabled": 0}):
            raise AssertionError("Native operating cost account is missing")
        company.default_operating_cost_account = operating_account
        company.save()
    # These two standard setup-wizard master fixtures are needed by the native
    # mapper on sites installed without running the interactive setup wizard.
    for purpose in ("Material Transfer for Manufacture", "Manufacture"):
        if not frappe.db.exists("Stock Entry Type", purpose):
            frappe.get_doc({"doctype": "Stock Entry Type", "name": purpose,
                "purpose": purpose, "is_standard": 1}).insert()
        elif frappe.db.get_value("Stock Entry Type", purpose, "purpose") != purpose:
            raise AssertionError("Existing native Stock Entry Type conflicts with fixture")
    names = {"planner": "Production Planner", "manager": "Production Manager",
        "purchasing": "Purchasing Officer", "warehouse": "Warehouse Officer",
        "shopfloor": "Shop Floor Operator", "auditor": "Auditor"}
    result = {}
    for key, label in names.items():
        email = f"led.f003.{key}@example.invalid"
        role = "LED " + label
        if not frappe.db.exists("Role", role):
            raise AssertionError("Apply the approved isolated RBAC fixture first")
        if not frappe.db.exists("User", email):
            frappe.get_doc({"doctype": "User", "email": email, "first_name": "Feature 003 " + label,
                "enabled": 1, "send_welcome_email": 0, "user_type": "System User",
                "roles": [{"role": role}]}).insert()
        actual = set(frappe.get_roles(email)) - {"All", "Guest", "Desk User"}
        if actual != {role} or not frappe.db.get_value("User", email, "enabled"):
            raise AssertionError("Existing persona differs; refusing to alter its roles")
        result[key] = email
    frappe.db.commit()  # Authorized additive fixture, outside release transaction.
    return result


class NativeChain:
    def __init__(self, forecast, run, revision, users, supplier, checkpoint=None):
        self.identity = assert_isolated_site()
        self.users = users
        self.supplier = supplier
        self.checkpoint = checkpoint
        self.evidence = {"site": self.identity["site"], "database": self.identity["database"],
            "forecast": forecast, "run": run, "revision": int(revision), "checkpoints": [],
            "purchase": [], "manufacture": [], "permissions": []}
        self.as_role("planner", "LED Production Planner")
        source = frappe.get_doc("LED MRP Run", run)
        source.check_permission("read")
        inputs = json.loads(source.input_json)
        actual_forecast = inputs.get("forecast_version") or inputs.get("mts", {}).get("forecast_version")
        if actual_forecast != forecast:
            raise AssertionError("Forecast is not the exact source of this run")
        approved = frappe.get_doc("LED Forecast Version", forecast)
        approved.check_permission("read")
        if approved.status != "Approved" or approved.company != source.company:
            raise AssertionError("Exact Approved source Forecast required")
        self.company = source.company
        authority = frappe.get_doc("LED Operational Release", self.company)
        authority.check_permission("read")
        if authority.active_run != run or int(authority.revision) != int(revision):
            raise AssertionError("Expected active Company release revision is required")
        self.manifest = json.loads(authority.issued_manifest_json)
        if not self.manifest:
            raise AssertionError("A committed, nonempty issuance manifest is required")
        self.requests = []
        self.warehouses = {}
        for entry in self.manifest:
            mr = frappe.get_doc("Material Request", entry["material_request"])
            mr.check_permission("read")
            claim = frappe.get_doc("LED Replenishment Claim", entry["claim"])
            claim.check_permission("read")
            if (mr.docstatus not in (0, 1) or mr.company != self.company or len(mr.items) != 1
                    or mr.items[0].name != entry["material_request_item"]
                    or claim.native_name != mr.name or claim.source_run != run
                    or claim.company != self.company or claim.state != "Active"):
                raise AssertionError("Exact newly issued MR/child/Claim ownership required")
            equal(mr.items[0].stock_qty, entry["stock_qty"], "manifest stock quantity")
            equal(claim.covered_qty, entry["stock_qty"], "Claim stock quantity")
            self.requests.append(mr.name)
            prior = self.warehouses.setdefault(mr.items[0].item_code, mr.items[0].warehouse)
            if prior != mr.items[0].warehouse:
                raise AssertionError("Harness requires one receiving warehouse per Item")
        self.evidence["issued_manifest"] = self.manifest
        frappe.db.rollback()

    def as_role(self, key, role):
        user = self.users[key]
        frappe.set_user(user)
        if user == "Administrator" or not frappe.db.get_value("User", user, "enabled"):
            raise AssertionError("Enabled non-Administrator persona required")
        actual = set(frappe.get_roles()) - {"All", "Guest", "Desk User"}
        if actual != {role}:
            raise AssertionError(f"Persona must have exactly {role}: {actual}")

    def committed(self, label, doc):
        # Native request boundaries, never inside the operational release service.
        name, kind = doc.name, doc.doctype
        frappe.db.commit()
        self.evidence["checkpoints"].append({"label": label, "doctype": kind, "name": name,
            "actor": frappe.session.user})
        if self.checkpoint:
            self.checkpoint(self.evidence)
        return frappe.get_doc(kind, name)

    def insert_submit(self, doc, label):
        if isinstance(doc, dict):
            doc = frappe.get_doc(doc)
        if doc.doctype == "Stock Entry" and not doc.stock_entry_type:
            # Desk's purpose selection normally fills this mandatory Link.
            if not frappe.db.exists("Stock Entry Type", doc.purpose):
                raise AssertionError("Native Stock Entry Type fixture is missing")
            doc.stock_entry_type = doc.purpose
        doc.insert()
        doc.submit()
        return self.committed(label, doc)

    def deny(self, label, call):
        frappe.db.savepoint("f003_native_negative")
        try:
            try:
                call()
            except frappe.PermissionError:
                self.evidence["permissions"].append({"name": label, "result": "pass"})
            else:
                raise AssertionError("Expected permission denial: " + label)
        finally:
            frappe.db.rollback(save_point="f003_native_negative")
            frappe.db.release_savepoint("f003_native_negative")

    def ledger(self, doc):
        rows = frappe.get_all("Stock Ledger Entry", filters={"voucher_type": doc.doctype,
            "voucher_no": doc.name, "is_cancelled": 0}, fields=["name", "voucher_detail_no",
            "item_code", "warehouse", "actual_qty"], order_by="name")
        expected = {}
        for item in doc.items:
            quantity = q(item.stock_qty if doc.doctype == "Purchase Receipt" else item.transfer_qty)
            movements = [(item.warehouse, quantity)] if doc.doctype == "Purchase Receipt" else [
                (item.s_warehouse, -quantity), (item.t_warehouse, quantity)]
            for warehouse, amount in movements:
                if warehouse:
                    key = (item.name, item.item_code, warehouse)
                    expected[key] = expected.get(key, Decimal(0)) + amount
        actual = {}
        for row in rows:
            key = (row.voucher_detail_no, row.item_code, row.warehouse)
            if key in actual:
                raise AssertionError("Duplicate native SLE for exact voucher child")
            actual[key] = q(row.actual_qty)
        if actual.keys() != expected.keys():
            raise AssertionError("Native SLE child ownership differs from posted rows")
        for key, amount in expected.items():
            equal(actual[key], amount, "native SLE movement")
        return [dict(row) for row in rows]

    def submit_requests(self):
        self.as_role("manager", "LED Production Manager")
        first = frappe.get_doc("Material Request", self.requests[0])
        if first.docstatus == 0:
            self.deny("Production Manager cannot submit Material Request", first.submit)
        self.as_role("planner", "LED Production Planner")
        for name in self.requests:
            doc = frappe.get_doc("Material Request", name)
            if doc.docstatus == 1:
                continue
            doc.submit()
            self.committed("native MR submitted", doc)

    def existing_child_parent(self, childtype, filters):
        names = set(frappe.get_all(childtype, filters=filters, pluck="parent"))
        if len(names) > 1:
            raise AssertionError("Ambiguous native checkpoints; refusing duplicate creation")
        if not names:
            return None
        parenttype = frappe.get_meta(childtype).get("istable") and childtype.removesuffix(" Item")
        doc = frappe.get_doc(parenttype, names.pop())
        doc.check_permission("read")
        if doc.docstatus != 1:
            raise AssertionError("Native checkpoint is not submitted; inspect before resuming")
        return doc

    def purchase(self, name, *, partial=False):
        from erpnext.stock.doctype.material_request.material_request import make_request_for_quotation
        from erpnext.buying.doctype.request_for_quotation.request_for_quotation import make_supplier_quotation_from_rfq
        from erpnext.buying.doctype.supplier_quotation.supplier_quotation import make_purchase_order
        from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
        self.as_role("purchasing", "LED Purchasing Officer")
        mr = frappe.get_doc("Material Request", name)
        rfq = self.existing_child_parent("Request for Quotation Item", {"material_request_item": mr.items[0].name})
        if rfq is None:
            rfq = make_request_for_quotation(name)
            rfq.update({"schedule_date": mr.items[0].schedule_date,
                        "suppliers": [{"supplier": self.supplier, "send_email": 0}]})
            rfq = self.insert_submit(rfq, "RFQ submitted without delivery")
        sq = self.existing_child_parent("Supplier Quotation Item", {"material_request_item": mr.items[0].name})
        if sq is None:
            sq = make_supplier_quotation_from_rfq(rfq.name, for_supplier=self.supplier)
            sq.valid_till = mr.items[0].schedule_date
            for item in sq.items:
                item.rate = 5000
                assert item.material_request == name and item.material_request_item == mr.items[0].name
            sq = self.insert_submit(sq, "Supplier Quotation submitted")
        po = self.existing_child_parent("Purchase Order Item", {"material_request_item": mr.items[0].name})
        if po is None:
            po = self.insert_submit(make_purchase_order(sq.name), "Purchase Order submitted")
        self.deny("Purchasing cannot create Purchase Receipt", lambda: make_purchase_receipt(po.name))
        self.as_role("warehouse", "LED Warehouse Officer")
        previous = frappe.get_all("Purchase Receipt Item", filters={"purchase_order_item": po.items[0].name,
            "docstatus": 1}, fields=["parent"])
        if previous:
            receipts = []
            for row in previous:
                old = frappe.get_doc("Purchase Receipt", row.parent)
                old.check_permission("read")
                receipts.append({"name": old.name, "items": [r.name for r in old.items], "ledger": self.ledger(old)})
            total = q(mr.items[0].stock_qty)
            remaining = total-q(frappe.get_doc("Purchase Order", po.name).items[0].received_qty)
            if remaining > 0:
                receipt = self.insert_submit(make_purchase_receipt(po.name), "Remaining Purchase Receipt submitted")
                receipts.append({"name": receipt.name, "items": [r.name for r in receipt.items], "ledger": self.ledger(receipt)})
            equal(frappe.get_doc("Purchase Order", po.name).items[0].received_qty, total, "resumed total receipt")
            result = {"material_request": name, "material_request_item": mr.items[0].name, "rfq": rfq.name,
                "supplier_quotation": sq.name, "purchase_order": po.name, "purchase_order_item": po.items[0].name,
                "stock_qty": str(total), "partial": len(receipts) > 1, "receipts": receipts}
            self.evidence["purchase"].append(result)
            return result
        receipt = make_purchase_receipt(po.name)
        total = q(mr.items[0].stock_qty)
        if partial:
            # Quantity is in canonical Stock UOM. Whole-unit Requests need >=2.
            whole = frappe.db.get_value("UOM", mr.items[0].stock_uom, "must_be_whole_number")
            amount = total // 2 if whole else total / 2
            if amount <= 0 or amount >= total:
                raise AssertionError("Select a request with a representable partial receipt")
            receipt.items[0].qty = float(amount)
        receipt = self.insert_submit(receipt, "Purchase Receipt submitted")
        receipts = [{"name": receipt.name, "items": [r.name for r in receipt.items], "ledger": self.ledger(receipt)}]
        for row in receipt.items:
            assert row.material_request == name and row.material_request_item == mr.items[0].name
            assert row.purchase_order == po.name
        if partial:
            remaining = frappe.get_doc("Purchase Order", po.name)
            received = q(remaining.items[0].received_qty)
            if not 0 < received < total:
                raise AssertionError("Partial receipt was not conserved on exact PO child")
            balance = total-received
            self.after_partial_receipt(receipt)
            self.as_role("warehouse", "LED Warehouse Officer")
            second = make_purchase_receipt(po.name)
            equal(second.items[0].stock_qty, balance, "remaining PO stock quantity")
            second = self.insert_submit(second, "Remaining Purchase Receipt submitted")
            receipts.append({"name": second.name, "items": [r.name for r in second.items], "ledger": self.ledger(second)})
        completed = frappe.get_doc("Purchase Order", po.name)
        equal(completed.items[0].received_qty, total, "total purchase receipt quantity")
        result = {"material_request": name, "material_request_item": mr.items[0].name,
            "rfq": rfq.name, "supplier_quotation": sq.name, "purchase_order": po.name,
            "purchase_order_item": po.items[0].name, "stock_qty": str(total), "partial": partial, "receipts": receipts}
        self.evidence["purchase"].append(result)
        return result

    def after_partial_receipt(self, receipt):
        """A replay may inspect the committed partial receipt before continuing."""

    def manufacture(self, name):
        from erpnext.manufacturing.doctype.work_order.work_order import make_work_order, make_stock_entry
        from erpnext.manufacturing.doctype.job_card.job_card import make_time_log
        self.as_role("manager", "LED Production Manager")
        mr = frappe.get_doc("Material Request", name)
        line = mr.items[0]
        bom_name = frappe.db.get_value("BOM", {"item": line.item_code, "is_default": 1,
            "is_active": 1, "docstatus": 1}, "name")
        if not bom_name:
            raise AssertionError("Submitted default BOM required")
        previous = frappe.get_all("Work Order", filters={"material_request": name,
            "material_request_item": line.name}, pluck="name")
        if len(previous) > 1:
            raise AssertionError("Ambiguous native Work Order checkpoint")
        wo = frappe.get_doc("Work Order", previous[0]) if previous else make_work_order(bom_name, line.item_code, qty=line.stock_qty,
                            company=self.company, use_multi_level_bom=False)
        if not previous:
            wo.update({"material_request": name, "material_request_item": line.name,
            "fg_warehouse": line.warehouse, "wip_warehouse": "Work In Progress - LMD",
            "planned_start_date": str(frappe.utils.now_datetime()), "expected_delivery_date": line.schedule_date})
            wo.source_warehouse = self.warehouses.get(wo.required_items[0].item_code) if wo.required_items else None
            for item in wo.required_items:
                item.source_warehouse = self.warehouses[item.item_code]
        else:
            wo.check_permission("read")
            if wo.docstatus != 1 or wo.bom_no != bom_name or wo.use_multi_level_bom:
                raise AssertionError("Existing Work Order checkpoint requires review")
            equal(wo.qty, line.stock_qty, "existing Work Order request quantity")
        bom = frappe.get_doc("BOM", bom_name)
        direct = {item.item_code: q(item.stock_qty)/q(bom.quantity)*q(wo.qty) for item in bom.items}
        if set(direct) != {item.item_code for item in wo.required_items}:
            raise AssertionError("Work Order must consume direct BOM components, preserving SFG level")
        for item in wo.required_items:
            equal(item.required_qty, direct[item.item_code], "direct BOM component requirement")
        if not previous:
            wo.insert()
            self.as_role("planner", "LED Production Planner")
            self.deny("Production Planner cannot submit Work Order", wo.submit)
            self.as_role("manager", "LED Production Manager")
            wo = frappe.get_doc("Work Order", wo.name)
            wo.submit()
            wo = self.committed("Direct-level Work Order submitted", wo)
        cards = frappe.get_all("Job Card", filters={"work_order": wo.name, "docstatus": ["<", 2]},
                               pluck="name", order_by="sequence_id, operation_id, name")
        self.as_role("warehouse", "LED Warehouse Officer")
        transfers = frappe.get_all("Stock Entry", filters={"work_order": wo.name,
            "purpose": "Material Transfer for Manufacture", "docstatus": 1}, pluck="name")
        if len(transfers)>1:
            raise AssertionError("Unexpected multiple transfer checkpoints")
        transfer = frappe.get_doc("Stock Entry", transfers[0]) if transfers else self.insert_submit(
            make_stock_entry(wo.name, "Material Transfer for Manufacture"), "Material Transfer for Manufacture submitted")
        transfer_ledger = self.ledger(transfer)
        for card in cards:
            if frappe.db.get_value("Job Card", card, "docstatus") == 1:
                continue
            self.as_role("shopfloor", "LED Shop Floor Operator")
            started = frappe.utils.now_datetime().replace(microsecond=0) - timedelta(minutes=10)
            make_time_log({"job_card_id": card, "start_time": str(started), "employees": []})
            make_time_log({"job_card_id": card, "complete_time": str(started+timedelta(minutes=9)),
                           "completed_qty": float(wo.qty), "employees": []})
            jc = frappe.get_doc("Job Card", card)
            self.deny("Shop Floor cannot finalize Job Card without Work Order Write", jc.submit)
            self.as_role("manager", "LED Production Manager")
            jc = frappe.get_doc("Job Card", card)
            jc.submit()
            self.committed("Completed Job Card submitted", jc)
        self.as_role("warehouse", "LED Warehouse Officer")
        finished = frappe.get_all("Stock Entry", filters={"work_order": wo.name,
            "purpose": "Manufacture", "docstatus": 1}, pluck="name")
        if len(finished)>1:
            raise AssertionError("Unexpected multiple Manufacture checkpoints")
        made = frappe.get_doc("Stock Entry", finished[0]) if finished else self.insert_submit(
            make_stock_entry(wo.name, "Manufacture"), "Manufacture Stock Entry submitted")
        made_ledger = self.ledger(made)
        updated = frappe.get_doc("Work Order", wo.name)
        assert updated.status == "Completed" and updated.material_request_item == line.name
        equal(updated.produced_qty, line.stock_qty, "manufactured quantity")
        result = {"material_request": name, "material_request_item": line.name, "work_order": wo.name,
            "bom": bom_name, "use_multi_level_bom": 0, "job_cards": cards,
            "transfer": transfer.name, "manufacture": made.name,
            "direct_components": {k: str(v) for k, v in direct.items()},
            "stock_qty": str(line.stock_qty), "transfer_ledger": transfer_ledger, "manufacture_ledger": made_ledger}
        self.evidence["manufacture"].append(result)
        return result

    def execute(self):
        self.submit_requests()
        purchases, manufacture = [], []
        for name in self.requests:
            doc = frappe.get_doc("Material Request", name)
            (purchases if doc.material_request_type == "Purchase" else manufacture).append(name)
        partial_done = False
        for name in purchases:
            qty = q(frappe.get_doc("Material Request", name).items[0].stock_qty)
            partial = not partial_done and qty >= 2
            self.purchase(name, partial=partial)
            partial_done |= partial
        if not partial_done:
            raise AssertionError("No partial receipt acceptance was executed")
        # Topologically order requests using direct BOM edges. No FG may consume
        # phantom SFG stock or explode all levels a second time.
        pending = {frappe.get_doc("Material Request", n).items[0].item_code: n for n in manufacture}
        if len(pending) != len(manufacture):
            raise AssertionError("Harness requires one manufacturing Request per Item; refusing to drop any obligation")
        while pending:
            ready = []
            for item, name in pending.items():
                bom = frappe.db.get_value("BOM", {"item": item, "is_default": 1, "docstatus": 1}, "name")
                components = set(frappe.get_all("BOM Item", filters={"parent": bom}, pluck="item_code"))
                if not components.intersection(pending):
                    ready.append(item)
            if not ready:
                raise AssertionError("Cyclic or unresolved released manufacturing BOM graph")
            for item in sorted(ready):
                self.manufacture(pending.pop(item))
        self.as_role("manager", "LED Production Manager")
        from led_planning.adapters.execution import production_control
        control = production_control(self.company)
        self.evidence["production_control"] = control
        self.evidence["status"] = "native chain completed; driver must execute replanning and terminal transition acceptance"
        if self.checkpoint:
            self.checkpoint(self.evidence)
        return self.evidence


def execute(forecast, run, revision, users, supplier="Viet LED Components Co., Ltd.", checkpoint=None):
    """Run only after driver authorization of the exact committed release IDs.

    ``users`` maps planner/manager/purchasing/warehouse/shopfloor to separately
    provisioned isolated personas. ``checkpoint`` can persist public evidence;
    it receives document identities/quantities, never credentials or site config.
    """
    try:
        return NativeChain(forecast, run, revision, users, supplier, checkpoint).execute()
    except BaseException:
        frappe.db.rollback()
        raise
