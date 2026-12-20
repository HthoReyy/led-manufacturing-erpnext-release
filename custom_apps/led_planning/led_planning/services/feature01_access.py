"""Shared document permissions and private service write intents."""
from contextlib import contextmanager
from contextvars import ContextVar
import json
from pathlib import Path

import frappe
from frappe.model import get_permitted_fields

from led_planning.services.planning_reads import planning_reads, proven

DATASET = "LED Historical Demand Dataset"
EVIDENCE = "LED Historical Day Evidence"
EVALUATION = "LED Forecast Evaluation"
VERSION = "LED Forecast Version"
MAINTAINER = "LED Historical Import Maintainer"
PROTECTED = (DATASET, EVIDENCE, EVALUATION, VERSION)
_intent = ContextVar("feature01_intent", default=None)


def deny():
    frappe.throw("Feature 01 permission denied.", frappe.PermissionError)


@contextmanager
def intent(operation, doc, values):
    token = _intent.set((operation, doc, dict(values), frappe.session.user))
    try:
        yield
    finally:
        _intent.reset(token)


def permitted(operation, doc):
    current = _intent.get()
    return bool(current and current[:2] == (operation, doc) and current[1] is doc
                and current[3] == frappe.session.user
                and all(doc.get(k) == v for k, v in current[2].items()))


def role(*allowed):
    if not set(allowed).intersection(frappe.get_roles()):
        deny()


def require_read(doctype, name, user=None):
    from led_planning.services.release_sources import reader_memo
    memo = reader_memo("feature01_source_read")
    key = (user or frappe.session.user, doctype, name) if memo is not None else None
    if memo is not None and key in memo:
        return
    seen = proven(user)
    if seen is not None and (doctype, name) in seen:
        return
    try:
        if name and frappe.has_permission(doctype, "read", doc=name, user=user):
            if memo is not None:
                memo[key] = True
            if seen is not None:
                seen.add((doctype, name))
            return
    except frappe.DoesNotExistError:
        pass
    deny()


def check_scope(company, items, warehouses=(), orders=(), user=None):
    from led_planning.services.release_sources import order_visibility
    memo = order_visibility(company, user)
    seen = proven(user, ("order", company))
    require_read("Company", company, user)
    for name in set(items):
        require_read("Item", name, user)
    for name in set(warehouses):
        require_read("Warehouse", name, user)
    for name in set(orders):
        key = (user or frappe.session.user, name) if memo is not None else None
        if memo is not None and key in memo:
            continue
        if seen is not None and name in seen:
            continue
        require_read("Sales Order", name, user)
        order = frappe.get_doc("Sales Order", name)
        if order.company != company:
            deny()
        for line in order.items:
            require_read("Item", line.item_code, user)
            require_read("Warehouse", line.warehouse, user)
        parent_fields = get_permitted_fields("Sales Order", user=user, permission_type="read")
        child_fields = get_permitted_fields("Sales Order Item", parenttype="Sales Order",
                                            user=user, permission_type="read")
        if (not {"company", "customer", "transaction_date", "delivery_date", "status"}.issubset(parent_fields)
                or not {"stock_qty", "item_code", "warehouse", "uom", "qty", "delivery_date"}.issubset(child_fields)):
            deny()
        if user in (None, frappe.session.user):
            visible = order.copy_with_fieldlevel_read_permissions()
            if len(visible.items or []) != len(order.items) or any(
                line.get("stock_qty") != row.stock_qty for line, row in zip(visible.items or [], order.items)
            ):
                deny()
        if isinstance(memo, dict):
            memo[key] = True
        if seen is not None:
            seen.add(name)


def maintainer(user=None):
    user = user or frappe.session.user
    return user != "Administrator" and {"System Manager", MAINTAINER}.issubset(frappe.get_roles(user))


def named_maintainer(dataset, user):
    try:
        policy = json.loads(Path(frappe.get_site_path("private", "feature01-authorizations.json")).read_text())
        for ref in (dataset.registration_authorization_ref, dataset.cutoff_authorization_ref):
            decision = policy["decisions"].get(ref)
            if (decision and not decision.get("revoked") and decision["site"] == frappe.local.site
                    and decision["identity"]["dataset_version"] == dataset.dataset_version
                    and decision["identity"]["company"] == dataset.company and user in decision["maintainers"]):
                return True
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return False


def scope_for(doc, user=None):
    if doc.doctype == EVALUATION:
        return json.loads(doc.result_json)["scope"]
    if doc.doctype == VERSION:
        # Earlier source revisions stored a plaintext Link. Fail closed for
        # such rows rather than expose that legacy representation natively.
        if doc.related_evaluation:
            deny()
        if doc.provenance_json:
            provenance = json.loads(doc.provenance_json)
            if provenance.get("evaluation"):
                deny()
            return provenance["scope"]
        from led_planning.services.forecast_version import valid_legacy
        if not valid_legacy(doc):
            deny()
        return {"company": doc.company, "items": [r["item_code"] for r in json.loads(doc.forecast_json)]}
    dataset = doc if doc.doctype == DATASET else frappe.get_doc(DATASET, doc.dataset)
    if not named_maintainer(dataset, user):
        deny()
    scope = json.loads(dataset.scope_json)
    if doc.doctype == EVIDENCE:
        orders = [doc.sales_order] if doc.sales_order else []
    else:
        orders = frappe.get_all(EVIDENCE, filters={"dataset": dataset.name, "sales_order": ["is", "set"]},
                                pluck="sales_order")
    return {"company": dataset.company, "items": list(scope), "orders": orders,
            "warehouses": [v["warehouse"] for v in scope.values()]}


def has_permission(doc, user=None, permission_type=None, ptype=None):
    user = user or frappe.session.user
    action = permission_type or ptype or "read"
    if action in {"share", "delete", "export", "report", "print", "email", "submit", "cancel", "amend"}:
        return False
    if doc.doctype in (DATASET, EVIDENCE) and not maintainer(user):
        return False
    if doc.is_new() and action in {"create", "write", "read"}:
        return True  # Native permission plus controller guard on insertion.
    try:
        scope = scope_for(doc, user)
        with planning_reads():  # A thousand orders share a few items and warehouses.
            check_scope(user=user, **scope)
    except (frappe.PermissionError, frappe.DoesNotExistError, ValueError, KeyError, TypeError):
        return False
    return True  # Native DocPerm/User Permission must still pass.


def query_condition(doctype, user=None):
    user = user or frappe.session.user
    allowed = []
    for name in frappe.get_all(doctype, pluck="name"):
        doc = frappe.get_doc(doctype, name)
        if frappe.has_permission(doctype, "read", doc=doc, user=user, ignore_share_permissions=True):
            allowed.append(frappe.db.escape(name))
    return f"`tab{doctype}`.`name` in ({','.join(allowed)})" if allowed else "1=0"


def dataset_query(user=None):
    return query_condition(DATASET, user)


def evidence_query(user=None):
    return query_condition(EVIDENCE, user)


def evaluation_query(user=None):
    return query_condition(EVALUATION, user)


def version_query(user=None):
    # Version pickers probe inaccessible records while collecting allowed IDs.
    # Suppress messages about those records, without changing the predicate.
    previous = frappe.flags.mute_messages
    frappe.flags.mute_messages = True
    try:
        return query_condition(VERSION, user)
    finally:
        frappe.flags.mute_messages = previous


def prohibit_document_transition(doc, method=None):
    deny()


def prohibit_share(doc, method=None):
    if doc.share_doctype in PROTECTED:
        deny()


def marker_guard(doc, method=None):
    fields = ("custom_led_demand_dataset_ref", "custom_led_historical_order_id")
    previous = doc.get_doc_before_save()
    if any((doc.get(key) or None) != (previous.get(key) or None if previous else None) for key in fields):
        if not permitted("historical_order", doc):
            deny()
