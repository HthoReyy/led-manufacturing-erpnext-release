"""Permission-aware actual Sales Order observations and historical exceptions."""
from datetime import date
import json

import frappe

from led_planning.engine.historical_dataset import days, digest
from led_planning.engine.explosion import PlanningError
from led_planning.services.feature01_access import DATASET, EVIDENCE, check_scope, deny, require_read
from led_planning.services.historical_dataset import check_certificate, identity


def _scoped_dataset(company, items, dataset_version, lock=False):
    check_scope(company, items)
    dataset = frappe.get_doc(DATASET, dataset_version, for_update=lock)
    scope = identity(dataset)["scope"]
    if dataset.company != company or not set(items).issubset(scope):
        deny()
    warehouses = [scope[item]["warehouse"] for item in items]
    check_scope(company, items, warehouses)
    return dataset, scope, warehouses


def _effective_end(dataset, through_date, purpose):
    effective = min(str(through_date), str(dataset.verified_through or ""), str(dataset.authorized_cutoff or ""))
    return min(effective, frappe.utils.nowdate()) if purpose == "generation" else effective


def forecast_availability(company, items, through_date, dataset_version):
    """Show certification dates for authorized Company/Items before verifying individual days."""
    dataset, _, _ = _scoped_dataset(company, items, dataset_version)
    return {"coverage_start": str(dataset.start_date),
            "coverage_end": _effective_end(dataset, through_date, "generation") or None,
            "business_date": frappe.utils.nowdate()}


def read(company, items, through_date, dataset_version, purpose, lock=False):
    dataset, scope, warehouses = _scoped_dataset(company, items, dataset_version, lock)
    start = date.fromisoformat(str(dataset.start_date))
    effective = _effective_end(dataset, through_date, purpose)
    end = date.fromisoformat(effective) if effective else None
    rows, orders, prefixes = [], [], {}
    prefix = None
    for day in days(start, end) if end else ():
        key = str(day)
        name = digest([dataset_version, key])
        if not frappe.db.exists(EVIDENCE, name):
            frappe.throw("INCOMPLETE_HISTORY")
        evidence = frappe.get_doc(EVIDENCE, name)
        if evidence.dataset != dataset.name or str(evidence.demand_date) != key:
            frappe.throw("DRIFT_DETECTED")
        if evidence.sales_order:
            if not frappe.db.exists("Sales Order", evidence.sales_order):
                frappe.throw("DRIFT_DETECTED")
            check_scope(company, items, warehouses, [evidence.sales_order])
            totals = check_certificate(dataset, evidence, frappe.get_doc("Sales Order", evidence.sales_order, for_update=lock))
            orders.append(evidence.sales_order)
        else:
            totals = dict.fromkeys(scope, "0")
            if (evidence.historical_order_id or evidence.order_payload_sha256
                    or evidence.expected_day_sha256 != digest(totals) or evidence.actual_day_sha256 != digest(totals)):
                frappe.throw("DRIFT_DETECTED")
        prefix = digest([prefix, evidence.manifest_leaf_sha256, evidence.actual_day_sha256,
                         evidence.order_payload_sha256 or None])
        prefixes[key] = prefix
        rows.extend({"item_code": item, "demand_date": key, "quantity": totals[item]} for item in sorted(items))
    if effective == str(dataset.verified_through) and prefix != dataset.certified_prefix_sha256:
        frappe.throw("DRIFT_DETECTED")
    return {"coverage_start": str(start), "coverage_end": effective or None,
            "verified_through": str(dataset.verified_through) if dataset.verified_through else None,
            "authorized_cutoff": str(dataset.authorized_cutoff) if dataset.authorized_cutoff else None,
            "import_generation": dataset.import_generation, "dataset_version": dataset_version, "prefix_sha256": prefix,
            "prefixes": prefixes, "rows": rows, "manifest_sha256": dataset.manifest_sha256,
            "stock_uom_by_item": {item: scope[item]["uom"] for item in items},
            "scope": {"company": company, "items": sorted(items), "warehouses": warehouses, "orders": orders}}


def review_commitments(company, item, warehouse):
    """Validate independently of the current native order lifecycle and line filters."""
    if not frappe.db.table_exists(EVIDENCE):
        return set()  # Feature 01 schema has not been deployed.
    marker_rows = frappe.get_all("Sales Order", filters={"company": company}, or_filters=[
        ["custom_led_demand_dataset_ref", "is", "set"],
        ["custom_led_historical_order_id", "is", "set"],
    ], pluck="name")
    current_candidates = set(frappe.get_all("Sales Order Item",
        filters={"parent": ["in", marker_rows], "item_code": item, "warehouse": warehouse},
        pluck="parent")) if marker_rows else set()
    members = {}
    for entry in frappe.get_all(DATASET, fields=["name", "company", "scope_json"]):
        scope = json.loads(entry.scope_json)
        evidence = frappe.get_all(EVIDENCE, filters={"dataset": entry.name, "sales_order": ["is", "set"]},
                                  fields=["name", "sales_order"])
        for row in evidence:
            if (entry.company == company and item in scope and scope[item]["warehouse"] == warehouse
                    or row.sales_order in current_candidates):
                members[row.sales_order] = row.name
    # An unknown marker on an operational candidate can never grant an exception.
    for name in current_candidates - members.keys():
        check_scope(company, [item], [warehouse], [name])
        raise PlanningError("Historical Sales Order identity requires Needs Review.")
    trusted = set()
    for name, evidence_name in members.items():
        if not frappe.db.exists("Sales Order", name):
            raise PlanningError("Historical Sales Order missing; Needs Review.")
        order = frappe.get_doc("Sales Order", name)
        if order.company != company:
            require_read("Sales Order", name)
            raise PlanningError("Historical Sales Order scope changed; Needs Review.")
        check_scope(company, [item], [warehouse], [name])
        evidence = frappe.get_doc(EVIDENCE, evidence_name)
        try:
            check_certificate(frappe.get_doc(DATASET, evidence.dataset), evidence, order)
        except (frappe.ValidationError, ValueError, ArithmeticError) as exc:
            raise PlanningError("Historical Sales Order integrity requires Needs Review.") from exc
        trusted.add(name)
    return trusted
