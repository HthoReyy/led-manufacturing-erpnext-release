"""Owner-policy-bound, single-request native Sales Order certification."""
from datetime import date, timedelta
import json
from pathlib import Path
import re

import frappe
from erpnext.stock.doctype.stock_reservation_entry.stock_reservation_entry import has_reserved_stock
from frappe.utils import now_datetime

from led_planning.engine.historical_dataset import (
    END, START, VERSION, canonical, date_leaf, digest, quantity, verify_proof,
)
from led_planning.services.feature01_access import (
    DATASET, EVIDENCE, check_scope, deny, intent, maintainer, require_read,
)
from led_planning.engine.synthetic_demand import DEFAULTS

IDENTITY = ("dataset_version", "company", "synthetic_customer", "start_date", "end_date",
            "seed", "generator_version", "config_sha256")


def fail(code):
    frappe.throw(code)


def approval(operation, version, reference):
    if not maintainer() or not isinstance(reference, str):
        deny()
    try:
        policy = json.loads(Path(frappe.get_site_path("private", "feature01-authorizations.json")).read_text())
        decision = policy["decisions"][reference]
        if (decision["operation"] != operation or decision["site"] != frappe.local.site
                or decision["identity"]["dataset_version"] != version
                or frappe.session.user not in decision["maintainers"] or decision.get("revoked")
                or not all(decision.get(k) for k in ("owner", "revision", "recovery_reference"))
                or (operation == "cutoff" and not decision.get("execution_authorization"))):
            deny()
    except (OSError, ValueError, KeyError, TypeError):
        deny()
    return decision


def identity(dataset):
    return {**{key: str(dataset.get(key)) if key.endswith("_date") else dataset.get(key)
               for key in IDENTITY}, "scope": json.loads(dataset.scope_json)}


def match_policy(dataset, decision):
    if (identity(dataset) != decision["identity"]
            or dataset.manifest_sha256 != decision["manifest_sha256"]
            or dataset.manifest_merkle_root != decision["manifest_merkle_root"]):
        deny()


def authorized_dataset(version, lock=False):
    if not maintainer():
        deny()
    dataset = frappe.get_doc(DATASET, version, for_update=lock)
    require_read(DATASET, dataset.name)
    return dataset


def register(version, reference):
    decision = approval("register", version, reference)
    data = decision["identity"]
    scope = data["scope"]
    if (version != VERSION or data["start_date"] != str(START) or data["end_date"] != str(END)
            or data["seed"] != 20270101 or set(scope) != set(DEFAULTS)
            or any(not re.fullmatch(r"[0-9a-f]{64}", h) for h in
                   [data["config_sha256"], decision["manifest_sha256"], decision["manifest_merkle_root"]])):
        fail("INVALID_DATASET_IDENTITY")
    check_scope(data["company"], scope, [v["warehouse"] for v in scope.values()])
    require_read("Customer", data["synthetic_customer"])
    if frappe.db.exists(DATASET, version):
        dataset = authorized_dataset(version)
        match_policy(dataset, decision)
        return {"dataset": dataset.name, "reused": True}
    values = {**{k: data[k] for k in IDENTITY}, "scope_json": canonical(scope).decode(),
              "manifest_sha256": decision["manifest_sha256"],
              "manifest_merkle_root": decision["manifest_merkle_root"],
              "registration_authorization_ref": reference, "import_generation": 0}
    return {"dataset": insert(DATASET, values, "register").name}


def insert(doctype, values, operation, name=None):
    doc = frappe.get_doc({"doctype": doctype, **values})
    with intent(operation, doc, values):
        doc.insert(set_name=name)
    return doc


def update(doc, values, operation):
    doc.update(values)
    expected = {key: doc.get(key) for key in [field.fieldname for field in doc.meta.fields]}
    with intent(operation, doc, expected):
        doc.save()


def authorize_cutoff(version, cutoff, reference, expected_modified):
    dataset = authorized_dataset(version, lock=True)
    decision = approval("cutoff", version, reference)
    match_policy(dataset, decision)
    if (str(dataset.modified) != str(expected_modified) or not
            str(dataset.authorized_cutoff or dataset.start_date) <= cutoff <=
            min(str(dataset.end_date), decision["maximum_cutoff"])):
        fail("INVALID_CUTOFF")
    date.fromisoformat(cutoff)
    update(dataset, {"authorized_cutoff": cutoff, "cutoff_authorization_ref": reference}, "cutoff")
    return {"authorized_cutoff": cutoff}


def preflight(dataset, cutoff, reference):
    decision = approval("cutoff", dataset.dataset_version, reference)
    match_policy(dataset, decision)
    if (dataset.cutoff_authorization_ref != reference or not dataset.authorized_cutoff
            or not str(dataset.start_date) <= cutoff <= min(str(dataset.authorized_cutoff), decision["maximum_cutoff"])):
        deny()
    if (frappe.db.auto_commit_on_many_writes or
            frappe.db.get_single_value("Stock Settings", "auto_reserve_stock")):
        fail("UNSAFE_STOCK_OR_TRANSACTION_SETTINGS")
    if not all(frappe.has_permission("Sales Order", action) for action in ("create", "write", "submit", "read")):
        deny()
    scope = identity(dataset)["scope"]
    for item, spec in scope.items():
        actual = frappe.db.get_value("Item", item, ["stock_uom", "is_stock_item", "disabled"], as_dict=True)
        warehouse = frappe.db.get_value("Warehouse", spec["warehouse"], ["company", "is_group", "disabled"], as_dict=True)
        if (not actual or actual.stock_uom != spec["uom"] or not actual.is_stock_item or actual.disabled
                or not warehouse or warehouse.company != dataset.company or warehouse.is_group or warehouse.disabled):
            fail("INVALID_IMPORT_MASTERS")
    return {"verified_through": dataset.verified_through, "import_generation": dataset.import_generation}


def order_payload(order):
    return {"company": order.company, "customer": order.customer,
            "date": str(order.transaction_date), "delivery_date": str(order.delivery_date),
            "dataset": order.custom_led_demand_dataset_ref, "stable_id": order.custom_led_historical_order_id,
            "reserve_stock": int(order.reserve_stock or 0), "order_type": order.order_type,
            "currency": order.currency, "selling_price_list": order.selling_price_list,
            "items": sorted([{"item_code": r.item_code, "qty": quantity(r.qty), "stock_qty": quantity(r.stock_qty),
                              "uom": r.uom, "warehouse": r.warehouse, "rate": quantity(r.rate),
                              "delivery_date": str(r.delivery_date), "factor": quantity(r.conversion_factor),
                              "delivered": quantity(r.delivered_qty or 0), "returned": quantity(r.returned_qty or 0),
                              "billed": quantity(r.billed_amt or 0), "reserved": int(r.reserve_stock or 0)}
                             for r in order.items], key=lambda row: row["item_code"])}


def no_links(order):
    if any(order.get(k) for k in ("project", "inter_company_order_reference", "coupon_code", "is_subcontracted")):
        fail("UNSUPPORTED_ORDER_LINK")
    if any(line.get(k) for line in order.items
           for k in ("prevdoc_docname", "blanket_order", "delivered_by_supplier", "supplier", "reserve_stock")):
        fail("UNSUPPORTED_ORDER_LINK")


def actual_totals(order, scope):
    totals = {item: "0" for item in scope}
    seen = set()
    for row in order.items:
        item = row.item_code
        if (item not in scope or item in seen or row.warehouse != scope[item]["warehouse"]
                or row.uom != scope[item]["uom"] or quantity(row.conversion_factor) != "1"
                or quantity(row.qty) != quantity(row.stock_qty) or not row.stock_qty
                or row.delivered_qty or row.returned_qty or row.billed_amt):
            fail("DRIFT_DETECTED")
        seen.add(item)
        totals[item] = quantity(row.stock_qty)
    return totals


def assert_closed(order):
    no_links(order)
    if (order.docstatus != 1 or order.status != "Closed" or order.reserve_stock
            or has_reserved_stock("Sales Order", order.name)
            or frappe.db.exists("Delivery Note Item", {"against_sales_order": order.name, "docstatus": ["<", 2]})
            or frappe.db.exists("Sales Invoice Item", {"sales_order": order.name, "docstatus": ["<", 2]})
            or frappe.db.exists("Work Order", {"sales_order": order.name, "docstatus": ["<", 2]})
            or any(frappe.db.exists(doctype, {"voucher_type": "Sales Order", "voucher_no": order.name})
                   for doctype in ("Stock Ledger Entry", "GL Entry"))):
        fail("DRIFT_DETECTED")


def check_certificate(dataset, evidence, order):
    scope = identity(dataset)["scope"]
    if (order.name != evidence.sales_order or order.company != dataset.company
            or order.customer != dataset.synthetic_customer or str(order.transaction_date) != str(evidence.demand_date)
            or order.custom_led_demand_dataset_ref != dataset.name
            or order.custom_led_historical_order_id != evidence.historical_order_id
            or not dataset.verified_through or not dataset.authorized_cutoff
            or str(evidence.demand_date) > min(str(dataset.verified_through), str(dataset.authorized_cutoff))):
        fail("DRIFT_DETECTED")
    if frappe.db.count("Sales Order", {"custom_led_historical_order_id": evidence.historical_order_id}) != 1:
        fail("DRIFT_DETECTED")
    assert_closed(order)
    totals = actual_totals(order, scope)
    if (digest(totals) != evidence.expected_day_sha256 or digest(totals) != evidence.actual_day_sha256
            or digest(order_payload(order)) != evidence.order_payload_sha256):
        fail("DRIFT_DETECTED")
    return totals


def create_order(dataset, day, stable, planned, scope):
    if set(planned) != {"currency", "selling_price_list", "order_type", "items"} or planned["order_type"] != "Sales":
        fail("INVALID_DAY")
    rows = planned["items"]
    if not 1 <= len(rows) <= len(scope):
        fail("INVALID_DAY")
    for row in rows:
        item = row.get("item_code")
        if (set(row) != {"item_code", "uom", "warehouse", "rate", "delivery_date", "qty"}
                or item not in scope or row["warehouse"] != scope[item]["warehouse"]
                or row["uom"] != scope[item]["uom"] or row["delivery_date"] != day
                or quantity(row["rate"]) != quantity(scope[item]["rate"])
                or quantity(row["qty"]) == "0"):
            fail("INVALID_DAY")
    markers = {"custom_led_demand_dataset_ref": dataset.name, "custom_led_historical_order_id": stable}
    order = frappe.get_doc({"doctype": "Sales Order", "company": dataset.company,
                            "customer": dataset.synthetic_customer, "reserve_stock": 0,
                            "transaction_date": day, "delivery_date": day, **markers, **planned,
                            "items": [{**row, "conversion_factor": 1, "reserve_stock": 0} for row in rows]})
    # Native global search queues to Redis before the database commits. Keep
    # this import's provisional SO out of that queue until certification and
    # the request transaction have both committed successfully.
    previous_search = frappe.local.conf.get("disable_global_search")
    frappe.local.conf.disable_global_search = 1
    try:
        with intent("historical_order", order, markers):
            order.insert()
        order.reload()
        no_links(order)
        if order.reserve_stock:
            fail("UNSAFE_STOCK_OR_TRANSACTION_SETTINGS")
        order.check_permission("submit")
        order.submit()
        order.reload()
        order.check_permission("submit")
        order.update_status("Closed")
        order.reload()
        assert_closed(order)
    finally:
        if previous_search is None:
            frappe.local.conf.pop("disable_global_search", None)
        else:
            frappe.local.conf.disable_global_search = previous_search
    actual = order_payload(order)
    normalized = [{**r, "rate": quantity(r["rate"]), "qty": quantity(r["qty"])} for r in rows]
    projected = [{key: r[key] for key in ("item_code", "qty", "uom", "warehouse", "rate", "delivery_date")}
                 for r in actual["items"]]
    if (projected != sorted(normalized, key=lambda r: r["item_code"]) or
            any(actual[k] != planned[k] for k in ("currency", "selling_price_list", "order_type"))
            or any(str(order.get(k)) != v for k, v in {
                "company": dataset.company, "customer": dataset.synthetic_customer,
                "transaction_date": day, "delivery_date": day, **markers,
            }.items())):
        fail("DRIFT_DETECTED")
    from frappe.utils.global_search import update_global_search
    frappe.db.after_commit.add(lambda: update_global_search(order))
    return order


def import_day(version, day, manifest_hash, reference, payload, proof):
    dataset = authorized_dataset(version, lock=True)
    preflight(dataset, day, reference)
    day_date = date.fromisoformat(day)
    data = identity(dataset)
    scope = data["scope"]
    if (not isinstance(payload, dict) or set(payload) != {"date", "totals", "order"}
            or len(canonical(payload)) > 8192 or payload["date"] != day
            or set(payload["totals"]) != set(scope) or manifest_hash != dataset.manifest_sha256):
        fail("INVALID_DAY")
    totals = {item: quantity(value) for item, value in payload["totals"].items()}
    positive = any(v != "0" for v in totals.values())
    leaf = date_leaf(data, payload)
    if (totals != payload["totals"] or positive != bool(payload["order"]) or not verify_proof(
            leaf, (day_date - START).days, (END - START).days + 1, proof, dataset.manifest_merkle_root)):
        fail("INVALID_PROOF")
    name = digest([version, day])
    stable = f"{version}:{day}"
    if frappe.db.exists(EVIDENCE, name):
        evidence = frappe.get_doc(EVIDENCE, name)
        if (evidence.manifest_leaf_sha256 != leaf.hex() or evidence.expected_day_sha256 != digest(totals)
                or not dataset.verified_through or day > str(dataset.verified_through)):
            fail("DUPLICATE_CONFLICT")
        if positive:
            require_read("Sales Order", evidence.sales_order)
            check_certificate(dataset, evidence, frappe.get_doc("Sales Order", evidence.sales_order, for_update=True))
        elif evidence.sales_order or evidence.historical_order_id or evidence.actual_day_sha256 != digest(totals):
            fail("DUPLICATE_CONFLICT")
        return {**preflight(dataset, day, reference), "state": "certified", "reused": True,
                "order_name": evidence.sales_order, "day_hash": evidence.actual_day_sha256}
    next_day = date.fromisoformat(str(dataset.verified_through)) + timedelta(days=1) if dataset.verified_through else START
    if (day_date != next_day or frappe.db.exists("Sales Order", {"custom_led_historical_order_id": stable})
            or frappe.db.exists("Sales Order", {"custom_led_demand_dataset_ref": version, "transaction_date": day})):
        fail("DUPLICATE_CONFLICT")
    if dataset.verified_through:
        from led_planning.adapters.historical_demand import read
        read(dataset.company, list(scope), dataset.verified_through, version, "certification", lock=True)
    order = create_order(dataset, day, stable, payload["order"], scope) if positive else None
    if order:
        require_read("Sales Order", order.name)
        if actual_totals(order, scope) != totals:
            fail("DRIFT_DETECTED")
    checksum = digest(totals)
    values = {"dataset": version, "demand_date": day, "expected_day_sha256": checksum,
              "actual_day_sha256": checksum, "actual_totals_json": canonical(totals).decode(),
              "manifest_leaf_sha256": leaf.hex(), "verified_at": now_datetime(),
              "sales_order": order.name if order else None, "historical_order_id": stable if order else None,
              "order_payload_sha256": digest(order_payload(order)) if order else None}
    insert(EVIDENCE, values, "certify", name)
    generation = dataset.import_generation + 1
    update(dataset, {"verified_through": day, "import_generation": generation,
                     "certified_prefix_sha256": digest([dataset.certified_prefix_sha256 or None,
                                                        leaf.hex(), checksum, values["order_payload_sha256"]])}, "advance")
    return {"state": "certified", "verified_through": day, "import_generation": generation,
            "order_name": values["sales_order"], "day_hash": checksum}
