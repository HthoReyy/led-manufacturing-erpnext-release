"""Authority, lifecycle, freshness and lineage of purchasing decisions.

A proposal is decision support. Nothing here creates, submits or changes a native
document, Claim, recommendation review or operational release.
"""

from contextlib import contextmanager
from contextvars import ContextVar
from decimal import Decimal
import json

import frappe
from frappe.utils import cint, get_datetime, getdate, now_datetime, nowdate

from led_planning.adapters import procurement_sources as sources
from led_planning.adapters.purchase_lineage import reconcile_purchase_request
from led_planning.engine import procurement as engine
from led_planning.engine.explosion import PlanningError
from led_planning.engine.material_planning import PURPOSE, purchase_rows
from led_planning.services import decision_guard as guard
from led_planning.services.replenishment import _hash, _lock_obligation, base_identity
from led_planning.services.stock_quantity import verify_request

DOCTYPE = "LED Procurement Proposal"
PLANNER, OFFICER, MANAGER, AUDITOR = (
    "LED Production Planner", "LED Purchasing Officer", "LED Production Manager", "LED Auditor")
ACCOUNTS = {"Accounts User", "Accounts Manager"}
NEXT = {"Draft": {"Pending Approval", "Cancelled"}, "Pending Approval": {"Draft", "Approved", "Rejected"},
        "Approved": {"Superseded", "Cancelled"}}
AFTER_DRAFT = {"state", "freshness", "checked_at", "checked_by", "approved_at", "closed_at", "history_json", "decision_json"}
INVOLVED = {"Handed over", "Alternatives saved", "Submitted", "Revised"}
MAX_ALTERNATIVES, MAX_HISTORY, MAX_ITEMS = 10, 200, 20
_intent = ContextVar("led_procurement_write_intent", default=None)


class Stale(frappe.ValidationError):
    """The requirement or a source changed; nothing was saved."""


def loads(value, default):
    return json.loads(value) if value else default


def dumps(value):
    return json.dumps(value, separators=(",", ":"), default=lambda v: engine.text(v) if isinstance(v, Decimal) else str(v))


# Records and rights ----------------------------------------------------------

@contextmanager
def _write(doc):
    token = _intent.set((doc, frappe.session.user))
    try:
        yield
    finally:
        _intent.reset(token)


def require_name(doc):
    """Load by name only. Frappe resolves a filter before any permission check, so "found" would answer a question about a hidden price."""
    if not isinstance(doc.name, str | int):
        frappe.throw("Open this record by its name.", frappe.PermissionError)


def validate_record(doc):
    if _intent.get() != (doc, frappe.session.user):
        frappe.throw("Procurement proposals change only through Procurement & Payment Planning.", frappe.PermissionError)
    if not Decimal(str(doc.required_qty or 0)) > 0 or getdate(doc.first_required_date) > getdate(doc.last_required_date):
        frappe.throw("The proposal needs a valid requirement.")
    if frappe.db.get_value("Warehouse", doc.purchase_warehouse, "company") != doc.company:
        frappe.throw("The purchase warehouse must belong to the Company.")
    if len(loads(doc.alternatives_json, [])) > MAX_ALTERNATIVES or len(loads(doc.history_json, [])) > MAX_HISTORY:
        frappe.throw("The proposal holds too many alternatives or history entries. Prepare a new proposal.")
    if doc.is_new():
        return
    before = doc.get_doc_before_save()
    if before.state != doc.state and doc.state not in NEXT.get(before.state, ()):
        frappe.throw(f"A proposal cannot change from {before.state} to {doc.state}.")
    if before.state != "Draft" and any(doc.has_value_changed(f.fieldname) for f in doc.meta.fields
            if f.fieldname not in AFTER_DRAFT and f.fieldtype not in ("Section Break", "Column Break")):
        frappe.throw("A submitted proposal cannot be edited. Prepare a new revision.")


def _save(doc):
    # Only this narrow record is written, after the action's own role, scope and state checks.
    with _write(doc):
        doc.insert(ignore_permissions=True) if doc.is_new() else doc.save(ignore_permissions=True)
    return doc


def _log(doc, action, **detail):
    history = loads(doc.history_json, [])
    history.append({"action": action, "user": frappe.session.user, "at": str(now_datetime()), "state": doc.state, **detail})
    doc.history_json = dumps(history)


def installed():
    if not frappe.db.table_exists(DOCTYPE):
        frappe.throw("Procurement planning is not installed on this site.")


def sees_prices(user=None):
    return 1 in frappe.get_meta(DOCTYPE).get_permlevel_access("read", user=user)


def has_permission(doc, ptype="read", user=None, **kwargs):
    user = user or frappe.session.user
    if ptype not in ("read", "select", "print", "report"):
        return False
    if doc.get("state") == "Draft" and not {PLANNER, OFFICER, AUDITOR}.intersection(frappe.get_roles(user)):
        return False
    return bool(not doc.get("company") or (frappe.has_permission("Company", "read", doc=doc.company, user=user)
        and frappe.has_permission("Warehouse", "read", doc=doc.purchase_warehouse, user=user)))


def query_conditions(user=None):
    # Company, warehouse and Item restrictions are applied by Frappe on the link fields.
    user = user or frappe.session.user
    if user == "Administrator" or {PLANNER, OFFICER, AUDITOR}.intersection(frappe.get_roles(user)):
        return ""
    return f"`tab{DOCTYPE}`.state != 'Draft'"


def _open(name, modified=None, *, lock=False):
    """Load a readable proposal. A missing and a forbidden record look the same."""
    installed()
    if not isinstance(name, str) or not frappe.db.exists(DOCTYPE, name):
        frappe.throw("This proposal is not available to you.", frappe.PermissionError)
    doc = frappe.get_doc(DOCTYPE, name, for_update=lock)
    if not frappe.has_permission(DOCTYPE, "read", doc=doc):
        frappe.throw("This proposal is not available to you.", frappe.PermissionError)
    if modified is not None and str(doc.modified) != str(modified):
        frappe.throw("Someone changed this proposal. Reload it before you continue.", Stale)
    return doc


def _named_lock(identity, message, seconds=15):
    try:
        _lock_obligation(_hash(identity), timeout=seconds)
    except frappe.ValidationError:
        frappe.clear_last_message()  # The technical text of the shared helper.
        frappe.throw(message)


def _lock_workflow(company, seconds=15):
    _named_lock({"purchase_workflow": company}, "Another user is changing purchasing data of this Company. Try again in a moment.", seconds)


def _lock(company, warehouse, item, seconds=15):
    _named_lock({"kind": "procurement-proposal-v1", "company": company, "warehouse": warehouse, "item": item},
                "Another user is deciding on this Item. Try again in a moment.", seconds)


def _expect(doc, *states):
    if doc.state not in states:
        frappe.throw(f"This action is not possible while the proposal is {doc.state}.")


def _involved(doc):
    return {e["user"] for e in loads(doc.history_json, []) if e["action"] in INVOLVED}


# Requirements ----------------------------------------------------------------

def item_rows(company, snapshot, result):
    """Outstanding purchase rows by Item with the accepted obligation identity."""
    warehouse, found = snapshot["material_planning"]["purchase_warehouse"], {}
    for row in purchase_rows(snapshot, result):
        if row["index"] is None or not Decimal(row["outstanding_qty"]):
            continue
        rec = result["recommendations"][row["index"]]
        past = row["required_date"] < snapshot["as_of_date"]
        found.setdefault(row["item"], []).append({"item": row["item"], "warehouse": warehouse, "uom": row["uom"],
            "base_key": base_identity(company, rec, warehouse), "seq": min(int(i) for i in rec["requirement_ids"]),
            "required_date": row["required_date"], "qty": row["outstanding_qty"], "release_date": row["release_date"],
            "finished_item": row["finished_item"], "demand_date": row["demand_date"], "warnings": row["warnings"], "past": past,
            "blocked": row["status"] == "Needs Review"})
    return found


def supply_context(snapshot, item):
    receipts = [s for s in snapshot["supplies"] if s["item"] == item]
    requests = [r for r in snapshot.get("purchase_requests", ()) if r["item"] == item]
    return {"available_stock": engine.text(snapshot["available_stock"].get(item) or 0),
            "confirmed_receipts": engine.text(sum((Decimal(s["qty"]) for s in receipts), Decimal(0))),
            "open_requests": engine.text(sum((Decimal(r["qty"]) for r in requests), Decimal(0)))}


def _run(name):
    if not frappe.db.exists("LED MRP Run", name):
        frappe.throw("Select a material planning run that you may read.", frappe.PermissionError)
    run = frappe.get_doc("LED MRP Run", name)
    run.check_permission("read")
    snapshot = loads(run.snapshot_json, {})
    if snapshot.get("purpose") != PURPOSE or run.is_invalid or run.status != "Calculated":
        frappe.throw("Select a valid Forecast Material Planning run.")
    return run, snapshot


def _current_plan(run):
    """The accepted calculation for today, with the session user's planning rights."""
    from led_planning.adapters import material_planning as planning

    try:
        snapshot = planning.snapshot(run.company, nowdate(), run.input_json)
        return snapshot, planning.calculate(snapshot)
    except (PlanningError, ValueError) as error:
        frappe.throw(str(error), Stale)


def _forecast_basis(docs):
    """For each proposal: is its forecast still usable, and which other Approved versions cover the same demand.

    Another version counts for the same Company, a common finished product and a common demand date.
    """
    docs = [doc for doc in docs if doc.forecast_version]
    if not docs:
        return {}
    runs = {run.name: run for run in frappe.get_all("LED MRP Run", filters={"name": ["in", {doc.source_run for doc in docs}]},
                                                    fields=["name", "creation", "input_json"])}
    versions = frappe.get_all("LED Forecast Version", filters={"company": ["in", {doc.company for doc in docs}], "status": "Approved"},
                              fields=["name", "company", "approved_at", "requested_from", "requested_to", "provenance_json"])
    approved, result = {version.name for version in versions}, {}
    for doc in docs:
        run, others = runs.get(doc.source_run), []
        usable = bool(run and doc.forecast_version in approved)
        if usable:
            rows = loads(doc.requirement_json, {}).get("rows", [])
            items, days = {row["finished_item"] for row in rows}, [row.get("demand_date") for row in rows]
            if not rows or not all(days):  # Saved before demand dates were kept: use the whole planned period.
                period = loads(run.input_json, {})["material_planning"]
                days = [period["from_date"], period["to_date"]]
            others = [version for version in versions if version.company == doc.company and version.name != doc.forecast_version
                      and version.approved_at and version.requested_from and version.requested_to
                      and str(version.requested_from) <= max(days) and min(days) <= str(version.requested_to)
                      and items.intersection(loads(version.provenance_json, {}).get("items", []))]
        result[doc.name] = (usable, others, run)
    return result


def forecast_changes(docs):
    """Proposals whose saved forecast no longer supports them, with a fixed reason.

    A version approved after the source plan was calculated makes the earlier proposal stale
    (BR-001, AC-19). This does not rank versions: the planner states the choice at hand-over.
    """
    result = {}
    for name, (usable, others, run) in _forecast_basis(docs).items():
        if not usable:
            result[name] = "The forecast behind this requirement is no longer approved."
        elif any(get_datetime(version.approved_at) > get_datetime(run.creation) for version in others):
            result[name] = "A newer approved forecast covers this period. Calculate a new material plan."
    return result


def _as_proposal(run, version, item, rows):
    return frappe._dict(name=item, company=run.company, source_run=run.name, forecast_version=version, requirement_json=dumps({"rows": rows}))


def requirements(run_name):
    run, snapshot = _run(run_name)
    rows = item_rows(run.company, snapshot, loads(run.result_json, {}))
    totals, version = {item: engine.consolidate(lines) for item, lines in sorted(rows.items())}, snapshot["forecast_version"]["name"]
    basis, found = _forecast_basis([_as_proposal(run, version, item, total["rows"]) for item, total in totals.items()]), []
    for item, total in totals.items():
        lines = rows[item]
        found.append({"item": item, "item_name": frappe.db.get_value("Item", item, "item_name"), "uom": lines[0]["uom"],
            **{key: total[key] for key in ("required_qty", "first_required_date", "last_required_date", "excluded")},
            "rows": [{k: r[k] for k in ("required_date", "qty", "release_date", "finished_item", "past", "warnings")} for r in total["rows"]],
            "finished_items": sorted({r["finished_item"] for r in total["rows"]}), **supply_context(snapshot, item),
            "other_forecasts": len(basis[item][1]),
            "proposals": _open_proposals(run.company, snapshot["material_planning"]["purchase_warehouse"], item)})
    return {"run": run.name, "company": run.company, "planning_date": str(run.as_of_date),
            "is_today": str(run.as_of_date) == nowdate(), "warehouse": snapshot["material_planning"]["purchase_warehouse"],
            "forecast_version": version, "items": found,
            "can_hand_over": PLANNER in frappe.get_roles()}


def _open_proposals(company, warehouse, item):
    return frappe.get_list(DOCTYPE, filters={"company": company, "purchase_warehouse": warehouse, "item_code": item,
        "state": ["in", ["Draft", "Pending Approval", "Approved"]]}, fields=["name", "state", "revision", "required_qty"],
        order_by="creation desc", limit_page_length=5)


def hand_over(run_name, items, first=None, last=None, forecast=None):
    """One Draft per Item, after a same-day recalculation with the planner's rights.

    When several Approved forecasts cover the demand of an Item, `forecast` must name the version
    of this plan: the planner chooses, the system never does.
    """
    installed()
    frappe.only_for(PLANNER)
    started = now_datetime()
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_ITEMS or len(set(map(str, items))) != len(items):
        frappe.throw(f"Select 1 to {MAX_ITEMS} Items.")
    run, saved = _run(run_name)
    warehouse = saved["material_planning"]["purchase_warehouse"]
    before, version = item_rows(run.company, saved, loads(run.result_json, {})), saved["forecast_version"]["name"]
    if forecast and forecast != version:
        frappe.throw(f"This plan uses {version}. Open a plan of the forecast that you want to use.")
    snapshot, result = _current_plan(run)
    current, created = item_rows(run.company, snapshot, result), []
    for item in sorted(items):
        if item not in before:
            frappe.throw("Select Items with an outstanding requirement in this run.")
        old = engine.consolidate(before[item], first, last)
        new = engine.consolidate(current[item], first, last) if item in current else {**old, "rows": [], "excluded": []}
        if not old["rows"]:
            frappe.throw(f"{item}: no open requirement in this window. Review the blocked rows first.")
        basis = _as_proposal(run, version, item, old["rows"])
        replaced = forecast_changes([basis])
        if replaced:
            frappe.throw(f"{item}: {replaced[item]}", Stale)
        rivals = len(_forecast_basis([basis])[item][1])
        if rivals and not forecast:
            frappe.throw(f"{item}: more than one approved forecast covers this demand. Confirm that this purchase uses {version}.")
        unit = before[item][0]["uom"]
        same = [engine.requirement_digest(run.company, warehouse, item, u, r) for u, r in
                ((unit, old["rows"]), (current[item][0]["uom"] if item in current else unit, new["rows"]))]
        if same[0] != same[1]:
            frappe.throw(f"{item}: stock, supply or demand changed since this run. Calculate a new material plan.", Stale)
        created.append(_new_draft(run, snapshot, item, unit, new, same[1], {"from": first, "to": last}, started,
                                  {"forecast_chosen": version, "other_forecasts": rivals} if rivals else {}))
    return created


def _new_draft(run, snapshot, item, unit, need, digest, window, checked, choice):
    warehouse = snapshot["material_planning"]["purchase_warehouse"]
    _lock(run.company, warehouse, item)
    existing = frappe.db.sql(f"""SELECT name FROM `tab{DOCTYPE}` WHERE company=%s AND item_code=%s AND purchase_warehouse=%s
        AND state IN ('Draft','Pending Approval') AND requirement_digest=%s ORDER BY creation LIMIT 1 FOR UPDATE""",
        (run.company, item, warehouse, digest))
    if existing:
        return {"name": existing[0][0], "item": item, "existing": True}
    doc = frappe.get_doc({"doctype": DOCTYPE, "company": run.company, "purchase_warehouse": warehouse, "item_code": item,
        "stock_uom": unit, "currency": frappe.db.get_value("Company", run.company, "default_currency"), "source_run": run.name,
        "forecast_version": snapshot["forecast_version"]["name"], "required_qty": need["required_qty"],
        "first_required_date": need["first_required_date"], "last_required_date": need["last_required_date"],
        "requirement_digest": digest, "requirement_json": dumps({"window": window, "rows": need["rows"],
            "excluded": need["excluded"], "supply": supply_context(snapshot, item)}),
        "state": "Draft", "revision": 1, "freshness": "Current", "checked_at": checked, "checked_by": frappe.session.user,
        "alternatives_json": "[]", "pricing_json": "{}", "decision_json": "{}"})
    _log(doc, "Handed over", **choice)
    return {"name": _save(doc).name, "item": item, "existing": False}


def _replay_purchase_supply(doc, run, baseline, own):
    """Apply this proposal's verified native quantities to its original full planning snapshot."""
    from led_planning.adapters import material_planning as planning

    item = doc.item_code
    base_stock = Decimal(str(baseline["available_stock"].get(item) or 0))
    baseline["available_stock"][item] = engine.text(base_stock + own["received"])
    baseline["supplies"].extend({"item": item, "date": day, "qty": engine.text(qty), "source": f"Proposal order {index}"}
                                for index, (day, qty) in enumerate(own["on_order_supply"]))
    if own["open_requests"]:
        # The accepted allocator expects the source run's demand identity on a Request.
        by_identity = {base_identity(doc.company, rec, doc.purchase_warehouse): rec["demand_id"]
                       for rec in loads(run.result_json, {})["recommendations"]
                       if rec["action"] == "Purchase" and rec["item"] == item}
        baseline["purchase_requests"].extend({"item": item, "date": row["required_date"], "qty": engine.text(row["qty"]),
            "name": row["request"], "demand_id": by_identity[row["base_key"]], "warehouse": doc.purchase_warehouse}
            for row in own["open_requests"])
    return item_rows(doc.company, baseline, planning.calculate(baseline)).get(item, [])


def requirement_changes(doc):
    """Compare live needs with the original planning inputs and verified own supply."""
    run, baseline = _run(doc.source_run)
    if run.company != doc.company:
        frappe.throw("The proposal no longer matches its planning run.", Stale)
    replaced = forecast_changes([doc])
    if replaced:
        return [{"reason": replaced[doc.name]}]
    snapshot, result = _current_plan(run)
    saved = loads(doc.requirement_json, {})
    rows = item_rows(doc.company, snapshot, result).get(doc.item_code, [])
    window = saved["window"]
    if snapshot["material_planning"]["purchase_warehouse"] != doc.purchase_warehouse or (rows and rows[0]["uom"] != doc.stock_uom):
        return [{"reason": "The purchase warehouse or Stock UOM changed."}]
    current = engine.consolidate(rows, window["from"], window["to"]) if rows else {"rows": [], "excluded": []}
    if current["excluded"]:
        return [{"required_date": r["required_date"], "current": "0", "expected": r["qty"],
                 "reason": "Blocked by the planning rules."} for r in current["excluded"]]
    own = linkage(doc)
    if own["status"] == "Needs Review":
        return [{"reason": "A linked purchase document needs review."}]
    expected_rows = saved["rows"]
    if own["requested"]:
        try:
            replayed = _replay_purchase_supply(doc, run, baseline, own)
            expected_rows = engine.consolidate(replayed, window["from"], window["to"])["rows"] if replayed else []
        except (KeyError, PlanningError):
            return [{"reason": "The proposal's own purchase documents could not be reconciled to its planning run."}]
    expected = {row["base_key"]: Decimal(row["qty"]) for row in expected_rows}
    return engine.differences(expected_rows, expected, current["rows"])


def refresh(name, modified):
    frappe.only_for([PLANNER, MANAGER])
    checked = now_datetime()  # The result holds for the sources read from here on, not for the later write.
    doc = _open(name, modified)
    _expect(doc, "Draft", "Pending Approval", "Approved")
    changes = requirement_changes(doc)
    doc = _open(name, modified, lock=True)
    freshness = "Changed" if changes else "Current"
    if doc.freshness != freshness:
        doc.freshness = freshness
        _log(doc, "Requirement checked", result=freshness)
    doc.update({"checked_at": checked, "checked_by": frappe.session.user})
    _save(doc)
    return {"name": doc.name, "freshness": doc.freshness, "changes": changes, "modified": str(doc.modified)}


def checked_today(doc):
    return doc.freshness == "Current" and getdate(doc.checked_at) == getdate(nowdate())


# Alternatives ----------------------------------------------------------------

def _delivery_specs(spec, today):
    lines = spec.get("deliveries")
    if not isinstance(lines, list) or not 1 <= len(lines) <= engine.MAX_DELIVERIES:
        frappe.throw(f"Enter 1 to {engine.MAX_DELIVERIES} deliveries for each alternative.")
    result = []
    for line in lines:
        try:
            result.append({"order_date": getdate(line.get("order_date") or today),
                           "purchase_qty": Decimal(str(line["qty"])) if line.get("qty") not in (None, "") else None})
        except (ArithmeticError, ValueError, AttributeError):
            frappe.throw("Enter a valid order date and quantity for each delivery.")
    if len(lines) > 1 and any(line["purchase_qty"] is None for line in result):
        frappe.throw("Enter the quantity of every delivery when a purchase is split.")
    if any(line["purchase_qty"] is not None and not line["purchase_qty"] > 0 for line in result):
        frappe.throw("Every delivery needs a quantity above zero.")
    return result


def _places(uom):
    from frappe.model.meta import get_field_precision

    if frappe.db.get_value("UOM", uom, "must_be_whole_number"):
        return 0
    return get_field_precision(frappe.get_meta("Material Request Item").get_field("qty"))


def build_alternative(doc, spec, today):
    """Calculate one alternative. Returns its open part and its price part."""
    supplier, key = spec.get("supplier"), str(spec.get("key") or "")
    if not isinstance(supplier, str) or not key or len(key) > 20:
        frappe.throw("Every alternative needs a supplier.")
    need = loads(doc.requirement_json, {})
    lines = _delivery_specs(spec, today)
    choice = spec.get("price_source") or None
    if choice and (choice.get("type") not in ("Supplier Quotation", "Item Price") or not isinstance(choice.get("name"), str)):
        frappe.throw("Choose a valid price source.")
    if choice and choice["type"] == "Supplier Quotation" and not choice.get("row"):
        choice = None
    if not frappe.db.exists("Supplier", supplier):
        frappe.throw("Choose an existing supplier.")
    facts = sources.supplier_evidence(doc.company, doc.item_code, supplier, [x["order_date"] for x in lines],
        uom=spec.get("uom") or None, choice=choice)
    factor, stock_places = facts["conversion_factor"], _places(doc.stock_uom)
    minimum = facts["minimum"]["qty"] if facts["minimum"] else 0
    packing = facts["packing"]["qty"] if facts["packing"] else 0
    adjustments = None
    if lines[0]["purchase_qty"] is None:
        adjustments = engine.order_quantity(doc.required_qty, minimum=minimum, multiple=packing, item_minimum=facts["item_minimum"],
            factor=factor, purchase_places=_places(facts["uom"]), stock_places=stock_places)
        lines[0]["purchase_qty"] = adjustments["purchase_qty"]
    for line in lines:
        if line["purchase_qty"] != line["purchase_qty"].quantize(Decimal(1).scaleb(-_places(facts["uom"]))):
            frappe.throw("A delivery quantity does not fit its UOM.")
        line["qty"] = engine.to_stock(line["purchase_qty"], factor, stock_places)
        line["receipt_date"] = sources.receipt_date(facts, line["order_date"])
    problems = engine.quantity_problems(lines, minimum=minimum, multiple=packing, item_minimum=facts["item_minimum"])
    lead = facts["lead"] and facts["lead"]["days"]
    result = engine.evaluate(need["rows"], lines, today=today, lead_days=lead, problems=problems, excluded=need["excluded"])
    price, places = facts["price"], 2
    purchase_total = sum((x["purchase_qty"] for x in lines), Decimal(0))
    net = engine.money(purchase_total * price["unit_price"], places) if price else None
    gross = engine.money(net * (1 + price["tax_rate"]), places) if price and price["tax_rate"] is not None else None
    eligible = not facts["blocks"]
    history = sources.delivery_history(doc.company, supplier, doc.item_code)
    open_part = {"key": key, "supplier": supplier, "eligible": eligible, "blocks": facts["blocks"], "notices": facts["notices"],
        "needs_choice": facts["needs_choice"], "uom": facts["uom"], "conversion_factor": engine.text(factor),
        "split": spec.get("split") or len(lines) > 1 or adjustments is None, "deliveries": [{"order_date": str(x["order_date"]),
            "receipt_date": x["receipt_date"] and str(x["receipt_date"]), "qty": engine.text(x["qty"]),
            "purchase_qty": engine.text(x["purchase_qty"]), "latest_order_date": latest and str(latest)}
            for x, latest in zip(lines, result["latest_order_dates"])],
        "adjustments": adjustments and {k: engine.text(adjustments[k]) for k in ("minimum_adjustment", "packing_adjustment")},
        "delivery_fit": result["delivery_fit"], "release_fit": result["release_fit"], "release_limits": result["release_limits"],
        "reasons": result["reasons"], "shortages": [{"from": str(p["from"]), "to": str(p["to"]), "qty": engine.text(p["qty"])}
            for p in result["shortages"]], "open_qty": engine.text(result["open_qty"]), "open_from": result["open_from"] and str(result["open_from"]),
        "ordered_qty": engine.text(result["ordered_qty"]), "excess_qty": engine.text(result["excess"]), "delay_days": result["delay_days"],
        "evidence": {"lead": facts["lead"], "minimum": facts["minimum"], "packing": facts["packing"], "terms": facts["terms"],
                     "item_minimum": engine.text(facts["item_minimum"])}, "history": history}
    priced = {"price": price and {k: price[k] for k in ("source_type", "source_name", "source_row", "uom", "unit_price", "tax_rate",
            "charges", "tax_status", "valid_to", "quoted_qty", "currency")}, "net_amount": net, "gross_amount": gross,
        "different_quantity": bool(price and price["quoted_qty"] and price["quoted_qty"] != purchase_total),
        "excess_value": engine.money(result["excess"] / factor * price["unit_price"], places) if price else None,
        "fingerprint": sources.fingerprint(facts), "source_type": price and price["source_type"],
        "options": [{k: o[k] for k in ("source_type", "source_name", "source_row", "uom", "unit_price", "currency", "valid_to", "quoted_qty")}
                    for o in facts["options"]]}
    ranking = {"key": key, "supplier": supplier, "eligible": eligible, "feasible": result["feasible"], "releasable": result["releasable"],
        "net_amount": net, "gross_amount": gross, "excess": result["excess"], "blocks": facts["blocks"], "reasons": result["reasons"],
        "first_receipt": min((x["receipt_date"] for x in lines if x["receipt_date"]), default=getdate("9999-12-31"))}
    return open_part, priced, ranking


def build(doc, specs, selected, today=None):
    today = getdate(today or nowdate())
    if not isinstance(specs, list) or len(specs) > MAX_ALTERNATIVES or len({str(s.get("key")) for s in specs}) != len(specs):
        frappe.throw(f"Compare at most {MAX_ALTERNATIVES} different alternatives.")
    try:
        built = [build_alternative(doc, spec, today) for spec in specs]
    except PlanningError as error:
        frappe.throw(str(error))
    ranking = engine.rank([r for _, _, r in built]) if built else {"recommended": None, "recommended_releasable": None,
        "releasable_difference": None, "reasons": {}, "warnings": [], "policy": engine.POLICY}
    for part, _, _ in built:
        part["selected"] = part["key"] == selected
    chosen = next(((a, b) for a, b, _ in built if a["selected"]), (None, None))
    return [a for a, _, _ in built], {a["key"]: b for a, b, _ in built}, ranking, chosen


def _apply(doc, alternatives, pricing, chosen):
    part, priced = chosen
    doc.alternatives_json, doc.pricing_json = dumps(alternatives), dumps(pricing)
    doc.update({"supplier": part and part["supplier"], "order_qty": part and part["ordered_qty"], "excess_qty": part and part["excess_qty"],
        "first_order_date": part and min(x["order_date"] for x in part["deliveries"]), "delivery_fit": part and part["delivery_fit"],
        "release_fit": part and part["release_fit"], "open_qty": part and part["open_qty"], "open_from": part and part["open_from"],
        "net_amount": priced and priced["net_amount"], "gross_amount": priced and priced["gross_amount"]})


def _advance(value):
    if not value or not value.get("percent"):
        return None
    try:
        percent = Decimal(str(value["percent"]))
    except ArithmeticError:
        percent = Decimal(0)
    reason = str(value.get("reason") or "").strip()[:500]
    if not 0 < percent <= 100 or not reason:
        frappe.throw("A planned advance needs a percentage from 0 to 100 and a reason.")
    return {"percent": engine.text(percent), "reason": reason}


def preview(name, specs, selected=None):
    """Calculate alternatives without saving them."""
    frappe.only_for(OFFICER)
    doc = _open(name)
    _expect(doc, "Draft")
    alternatives, pricing, ranking, _ = build(doc, specs, selected)
    return {"alternatives": alternatives, "pricing": json.loads(dumps(pricing)), "ranking": json.loads(dumps(ranking))}


def save_alternatives(name, specs, selected, modified, reason=None, planned_advance=None):
    frappe.only_for(OFFICER)
    doc = _open(name, modified, lock=True)
    _expect(doc, "Draft")
    alternatives, pricing, ranking, chosen = build(doc, specs, selected)
    if selected and not chosen[0]:
        frappe.throw("Select one of the alternatives.")
    _apply(doc, alternatives, pricing, chosen)
    doc.decision_json = dumps({"specs": specs, "selected": selected, "reason": str(reason or "").strip()[:1000],
        "planned_advance": _advance(planned_advance), "ranking": ranking})
    _log(doc, "Alternatives saved")
    return _save(doc).name


def submit(name, modified):
    frappe.only_for(OFFICER)
    doc = _open(name, lock=True)
    last = (loads(doc.history_json, []) or [{}])[-1]
    if doc.state == "Pending Approval" and last.get("action") == "Submitted" and last.get("user") == frappe.session.user:
        return doc.name  # The same submission again: content cannot change after it.
    _expect(doc, "Draft")
    if str(doc.modified) != str(modified):
        frappe.throw("Someone changed this proposal. Reload it before you continue.", Stale)
    replaced = forecast_changes([doc])
    if replaced:
        frappe.throw(replaced[doc.name], Stale)
    if not checked_today(doc):
        frappe.throw("The requirement must be checked today. Ask the Production Planner to refresh it.", Stale)
    decision = loads(doc.decision_json, {})
    if not decision.get("selected"):
        frappe.throw("Select an alternative first.")
    before = [loads(doc.alternatives_json, []), loads(doc.pricing_json, {}), decision["ranking"]["recommended"]]
    alternatives, pricing, ranking, chosen = build(doc, decision["specs"], decision["selected"])
    if json.loads(dumps([alternatives, pricing, ranking["recommended"]])) != before:
        frappe.throw("A price, supplier or date changed. Review the alternatives and save them again.", Stale)
    part = chosen[0]
    if not part["eligible"]:
        frappe.throw("The selected alternative is not eligible: " + " ".join(part["blocks"]))
    if not decision["reason"] and (ranking["recommended"] != part["key"] or part["delivery_fit"] != "Feasible" or Decimal(part["excess_qty"])):
        frappe.throw("Enter a reason: the selection differs from the recommendation, is short or contains excess.")
    doc.state = "Pending Approval"
    _log(doc, "Submitted")
    return _save(doc).name


# Decisions -------------------------------------------------------------------

def _repeated(doc, action, reason):
    """The same user's completed decision with the same content."""
    last = (loads(doc.history_json, []) or [{}])[-1]
    return (last.get("action") == action and last.get("user") == frappe.session.user
            and loads(doc.decision_json, {}).get("comment", "") == reason)


def _comment(doc, reason):
    doc.decision_json = dumps({**loads(doc.decision_json, {}), "comment": reason})


def decide(name, decision, modified, reason=None, replace=None):
    frappe.only_for(MANAGER)
    if decision not in ("Approved", "Rejected"):
        frappe.throw("Choose Approve or Reject.")
    reason, replace = str(reason or "").strip()[:1000], sorted(set(replace or []))
    doc = _open(name)
    if doc.state == decision and _repeated(doc, decision, reason):
        return {"name": doc.name, "state": doc.state, "existing": True}
    if frappe.session.user in _involved(doc):
        frappe.throw("You prepared or submitted this revision. Another manager must decide.", frappe.PermissionError)
    if decision == "Rejected" and not reason:
        frappe.throw("Enter a reason for the rejection.")
    _lock(doc.company, doc.purchase_warehouse, doc.item_code)
    doc = _claimed(name, decision, modified, reason)
    if doc is None:
        return {"name": name, "state": decision, "existing": True}
    if decision == "Rejected":
        return _finish(doc, decision, reason, [], None)
    _check_unprotected(doc, replace)
    doc, proof = _protect(doc, modified, reason)
    if doc is None:
        return {"name": name, "state": decision, "existing": True}
    try:
        # These answers decide. Nobody can change a source from here until this transaction ends.
        superseded, checked = _check_protected(doc, replace, proof)
        return _finish(doc, decision, reason, superseded, checked)
    except BaseException:
        frappe.db.rollback()  # Other users must not wait for the end of a refused request.
        raise


def _claimed(name, decision, modified, reason):
    """Lock the submitted revision, or return None when this user already completed the same decision."""
    doc = _open(name, lock=True)
    if doc.state == decision and _repeated(doc, decision, reason):
        return None
    _expect(doc, "Pending Approval")
    if str(doc.modified) != str(modified):
        frappe.throw("Someone changed this proposal. Reload it before you continue.", Stale)
    return doc


def _finish(doc, decision, reason, superseded, checked):
    now = now_datetime()
    for other in superseded:
        other.update({"state": "Superseded", "closed_at": now})
        _log(other, "Superseded")
        _save(other)
    doc.state = decision
    if decision == "Approved":
        doc.update({"approved_at": now, "freshness": "Current", "checked_at": checked, "checked_by": frappe.session.user})
    _comment(doc, reason)
    _log(doc, decision)
    _save(doc)
    return {"name": doc.name, "state": doc.state, "existing": False, "superseded": [d.name for d in superseded]}


def _selected(doc):
    return next(a for a in loads(doc.alternatives_json, []) if a["selected"])


def _approved_rows(doc, wait=""):
    return [row[0] for row in frappe.db.sql(f"""SELECT name FROM `tab{DOCTYPE}` WHERE company=%s AND item_code=%s AND purchase_warehouse=%s
        AND state='Approved' ORDER BY name FOR UPDATE {wait}""", (doc.company, doc.item_code, doc.purchase_warehouse))]


def _protect(doc, modified, reason):
    """Hold every source of this decision in a new transaction, then claim the proposal again.

    Feature 003 proved the table list for the same planning snapshot. The supplier, its price and
    its order rules are not part of that list and are locked by name.
    """
    part = _selected(doc)
    saved = loads(doc.pricing_json, {})[part["key"]]
    rules = {fact["source"] for fact in (part["evidence"]["minimum"], part["evidence"]["packing"]) if fact and fact["source"] != "Item Price"}
    named = [("Supplier", doc.supplier), (saved["source_type"], saved["fingerprint"]["price"][3]),
             *(("LED Supplier Order Rule", name) for name in sorted(rules)), (DOCTYPE, doc.name)]

    def locks(remaining):
        _lock(doc.company, doc.purchase_warehouse, doc.item_code, remaining())
        _lock_workflow(doc.company, remaining())
        _named_lock({"kind": "supplier-order-rule-v1", "company": doc.company, "supplier": doc.supplier, "item_code": doc.item_code,
                     "uom": part["uom"]}, "Another user is changing the conditions of this supplier. Try again in a moment.", remaining())

    def rows():
        for doctype, name in named:
            frappe.db.sql(f"SELECT name FROM `tab{doctype}` WHERE name=%s FOR UPDATE NOWAIT", name)
        _approved_rows(doc, "NOWAIT")
    proof = guard.protect(doc.company, locks, rows)
    try:
        return _claimed(doc.name, "Approved", modified, reason), proof
    except BaseException:
        frappe.db.rollback()
        raise


def _still_authorized(doc):
    """The approver's role and scope as committed now, not as at the start of the request."""
    user = frappe.session.user
    if user != "Administrator" and not (frappe.db.get_value("User", user, "enabled") and frappe.db.exists(
            "Has Role", {"parent": user, "parenttype": "User", "role": MANAGER})):
        raise frappe.PermissionError
    frappe.local.role_permissions = {}
    if not frappe.has_permission(DOCTYPE, "read", doc=doc):
        raise frappe.PermissionError


def _check_unprotected(doc, replace):
    """The long calculation. A refusal here stops no other user; an acceptance is only provisional."""
    from led_planning.services.material_procurement import current_purchase_read

    approved = _approved_rows(doc)
    _lock_workflow(doc.company)
    with current_purchase_read(doc.company):
        found = _conditions(doc, approved)
    _judge(doc, replace, *found)


def _check_protected(doc, replace, proof):
    """The same conditions on the sources held by this transaction.

    Returns the proposals to supersede and the time of the check.
    """
    checked, approved = now_datetime(), _approved_rows(doc)
    with guard.reading(proof):
        _still_authorized(doc)
        found = _conditions(doc, approved)
    return [frappe.get_doc(DOCTYPE, name, for_update=True) for name in _judge(doc, replace, *found)], checked


def _conditions(doc, approved):
    """What the open read-only connection shows: invalid evidence, requirement differences and overlapping proposals."""
    part = _selected(doc)
    # Evidence first, because it is quick and names what changed.
    reasons = sources.changed_sources(loads(doc.pricing_json, {})[part["key"]], doc.company, doc.item_code, doc.supplier,
                                      [getdate(x["order_date"]) for x in part["deliveries"]], internal=True)
    if reasons:
        return reasons, [], []
    changes = requirement_changes(doc)
    proposals = [] if changes else [frappe.get_doc(DOCTYPE, name) for name in approved]
    return [], changes, [p.name for p in proposals if p.first_required_date <= doc.last_required_date
                         and doc.first_required_date <= p.last_required_date and linkage(p)["status"] != "Full"]


def _judge(doc, replace, reasons, changes, overlapping):
    if reasons:
        frappe.throw("A source is no longer valid. " + " ".join(reasons), Stale)
    if changes:
        frappe.throw("The requirement changed since submission: " + _describe(changes), Stale)
    if min(getdate(x["order_date"]) for x in _selected(doc)["deliveries"]) < getdate(nowdate()):
        frappe.throw("An order date has passed. Ask Purchasing for a new revision.", Stale)
    if set(replace) - set(overlapping):
        frappe.throw("Only overlapping approved proposals can be replaced.")
    missing = sorted(set(overlapping) - set(replace))
    if missing:
        frappe.throw("An approved proposal already covers this period: " + ", ".join(missing)
                     + ". Select it for replacement or reject this one.")
    return overlapping


def _describe(changes):
    shown = [c.get("reason") or f"{c['required_date']}: {c['expected']} expected, {c['current']} now" for c in changes[:5]]
    return "; ".join(shown).rstrip(".") + (f"; {len(changes) - 5} more" if len(changes) > 5 else "") + "."


def withdraw(name, modified):
    frappe.only_for(OFFICER)
    doc = _open(name, modified, lock=True)
    _expect(doc, "Pending Approval")
    if next(e["user"] for e in reversed(loads(doc.history_json, [])) if e["action"] == "Submitted") != frappe.session.user:
        frappe.throw("Only the person who submitted the proposal can withdraw it.", frappe.PermissionError)
    doc.state = "Draft"
    _log(doc, "Withdrawn")
    return _save(doc).name


def cancel(name, modified, reason):
    doc = _open(name, modified)
    _expect(doc, "Draft", "Approved")
    reason = str(reason or "").strip()[:1000]
    if not reason:
        frappe.throw("Enter a reason.")
    if doc.state == "Approved":
        frappe.only_for(MANAGER)
        _lock(doc.company, doc.purchase_warehouse, doc.item_code)
    else:
        frappe.only_for([PLANNER, OFFICER])
        if frappe.session.user not in _involved(doc):
            frappe.throw("Only a person who prepared this draft can cancel it.", frappe.PermissionError)
    doc = _open(name, modified, lock=True)
    if doc.state == "Approved":
        doc.closed_at = now_datetime()
    doc.state = "Cancelled"
    _comment(doc, reason)
    _log(doc, "Cancelled")
    return _save(doc).name


def revise(name):
    """A new Draft revision. The approved one stays in force until it is replaced."""
    frappe.only_for([OFFICER, PLANNER])
    source = _open(name)
    _expect(source, "Approved", "Rejected")
    _lock(source.company, source.purchase_warehouse, source.item_code)
    root = source.root_proposal or source.name
    family = frappe.db.sql(f"""SELECT name, revision, state FROM `tab{DOCTYPE}` WHERE name=%s OR root_proposal=%s
        FOR UPDATE""", (root, root), as_dict=True)
    working = next((r.name for r in family if r.state in ("Draft", "Pending Approval")), None)
    if working:
        return {"name": working, "existing": True}
    doc = frappe.copy_doc(source)
    decision = loads(source.decision_json, {})
    decision.pop("comment", None)
    doc.update({"root_proposal": root, "revision": max(r.revision for r in family) + 1, "state": "Draft", "approved_at": None,
        "closed_at": None, "history_json": None, "decision_json": dumps(decision), "freshness": source.freshness,
        "checked_at": source.checked_at, "checked_by": source.checked_by})
    _log(doc, "Revised", source=source.name)
    return {"name": _save(doc).name, "existing": False}


# Native lineage --------------------------------------------------------------

def linkage(doc):
    """Exclusive quantity stages from requirement identity, Claim, MR and PO rows.

    Internal calculation for a readable proposal. Document names stay out of the
    public result unless the user may read the document (see `public_linkage`).
    """
    need = loads(doc.requirement_json, {})["rows"]
    result = {"rows": {}, "errors": 0, "received": Decimal(0), "on_order_supply": [], "open_requests": [], "orders": [],
              "requested": Decimal(0), "ordered": Decimal(0), "requests": []}
    claims = {}
    if doc.approved_at:
        for claim in frappe.get_all("LED Replenishment Claim", filters={"company": doc.company, "item_code": doc.item_code,
                "warehouse": doc.purchase_warehouse, "action": "Purchase", "native_doctype": "Material Request",
                "base_key": ["in", [r["base_key"] for r in need]], "creation": [">=", doc.approved_at]},
                fields=["name", "base_key", "native_name", "covered_qty", "state", "creation"], order_by="creation"):
            if not doc.closed_at or get_datetime(claim.creation) < get_datetime(doc.closed_at):
                claims.setdefault(claim.base_key, []).append(claim)
    snapshot = {"boms": {doc.item_code: None}, "warehouses": [doc.purchase_warehouse], "as_of_date": nowdate()}
    for row in need:
        asked = bought = got = Decimal(0)
        failed = False
        for claim in claims.get(row["base_key"], ()):
            status = frappe.db.get_value("Material Request", claim.native_name, "docstatus") if claim.native_name else None
            if status == 2:
                continue
            result["requests"].append(claim.native_name)
            covered = Decimal(str(claim.covered_qty))
            try:
                if status is None or claim.state != "Active":
                    raise PlanningError("Missing request")
                trace = reconcile_purchase_request(claim.native_name, doc.company, snapshot, set(), material_pool=True,
                    verify_approval=lambda _doc, _claim, name=claim.name: _claim.name == name and "proposal" or None) if status else None
                if status == 0:
                    verify_request(frappe.get_doc("Material Request", claim.native_name), covered, stock_uom=doc.stock_uom,
                                   expected_item=doc.item_code, expected_warehouse=doc.purchase_warehouse,
                                   expected_date=row["required_date"], expected_company=doc.company, expected_action="Purchase")
            except (PlanningError, frappe.DoesNotExistError):
                failed = True
                continue
            asked += covered
            if not trace:
                result["open_requests"].append({"base_key": row["base_key"], "required_date": row["required_date"], "qty": covered, "request": claim.native_name})
                continue
            unconverted = Decimal(trace["unconverted"])
            bought += covered - unconverted
            got += Decimal(trace["received"])
            if unconverted:
                result["open_requests"].append({"base_key": row["base_key"], "required_date": row["required_date"], "qty": unconverted, "request": claim.native_name})
            result["on_order_supply"] += [(s["date"], s["qty"]) for s in trace["supplies"]]
            result["orders"] += [{"purchase_order": o["purchase_order"], "row": o["detail"], "ordered": Decimal(o["ordered"]),
                                  "received": Decimal(o["received"]), "receipts": o.get("receipts", [])} for o in trace["orders"]]
        try:
            stages = None if failed else engine.quantity_stages(row["qty"], asked, bought, got)
        except PlanningError:
            stages = None
        if stages is None:
            result["errors"] += 1
            continue
        result["rows"][row["base_key"]] = stages
        result["requested"] += asked
        result["ordered"] += bought
        result["received"] += got
    need_total = Decimal(str(doc.required_qty))
    result["status"] = ("Needs Review" if result["errors"] else "None" if not result["requested"]
                        else "Full" if result["ordered"] >= need_total else "Partial")
    suppliers = set(frappe.get_all("Purchase Order", filters={"name": ["in", {o["purchase_order"] for o in result["orders"]}]},
                                   pluck="supplier")) if result["orders"] else set()
    result["other_supplier"] = bool(suppliers - {doc.supplier})
    return result


def _invoice_lineage(doc, orders):
    """Invoice quantity is independent of the exclusive stock stages."""
    if not orders or not frappe.has_permission("Purchase Invoice", "read"):
        return [], None, False
    by_row = {order["row"]: order for order in orders}
    receipts = {receipt["detail"]: (order, receipt["receipt"])
                for order in orders for receipt in order["receipts"]}
    rows = frappe.db.sql("""SELECT pi.name, pi.amended_from, pi.is_return, item.po_detail, item.purchase_order,
                                   item.pr_detail, item.purchase_receipt, item.item_code, item.stock_qty
        FROM `tabPurchase Invoice Item` item JOIN `tabPurchase Invoice` pi ON pi.name=item.parent
        WHERE pi.company=%s AND pi.docstatus=1 AND (item.po_detail IN %s OR item.pr_detail IN %s)
        ORDER BY pi.name, item.idx LIMIT 1001""", (doc.company, tuple(by_row), tuple(receipts) or ("",)), as_dict=True)
    if len(rows) > 1000:
        return [], None, True
    names = sorted({row.name for row in rows})
    if any(not frappe.has_permission("Purchase Invoice", "read", doc=name) for name in names):
        return [], None, False
    quantities = {}
    for row in rows:
        order, receipt = by_row.get(row.po_detail), receipts.get(row.pr_detail)
        if (not order or row.purchase_order != order["purchase_order"] or row.item_code != doc.item_code
                or row.amended_from or row.is_return or ((row.purchase_receipt or row.pr_detail)
                and (not receipt or receipt != (order, row.purchase_receipt)))):
            return [], None, True
        quantity = Decimal(str(row.stock_qty or 0))
        if not quantity.is_finite() or quantity <= 0:
            return [], None, True
        quantities[row.po_detail] = quantities.get(row.po_detail, Decimal(0)) + quantity
        if quantities[row.po_detail] > order["ordered"]:
            return [], None, True
    return names, engine.text(sum(quantities.values(), Decimal(0))), False


def public_linkage(doc):
    found = linkage(doc)
    totals = {key: sum((r[key] for r in found["rows"].values()), Decimal(0))
              for key in ("not_requested", "requested", "on_order", "received")}
    invoices, invoiced, invoice_review = _invoice_lineage(doc, found["orders"])
    receipts = sorted({receipt["receipt"] for order in found["orders"] for receipt in order.get("receipts", [])})
    kinds = (("Material Request", found["requests"]),
             ("Purchase Order", sorted({o["purchase_order"] for o in found["orders"]})),
             ("Purchase Receipt", receipts))
    documents = [{"doctype": kind, "name": name} for kind, names in kinds for name in names
                 if name and frappe.has_permission(kind, "read", doc=name)]
    documents.extend({"doctype": "Purchase Invoice", "name": name} for name in invoices)
    return {"status": found["status"], "other_supplier": found["other_supplier"], "documents": documents[:100],
            "invoiced": invoiced, "invoice_review": invoice_review, **{k: engine.text(v) for k, v in totals.items()}}


def release_available():
    """Whether release is enabled for the site. Yes or no only."""
    from led_planning.services import release_sources

    try:
        release_sources.profile()
        return True
    except Exception:
        return False


# Views -----------------------------------------------------------------------

LIST_FIELDS = ["name", "item_code", "state", "revision", "required_qty", "stock_uom", "first_required_date", "supplier", "order_qty",
               "first_order_date", "delivery_fit", "release_fit", "freshness", "checked_at", "modified"]
FORECAST_FIELDS = ["name", "company", "source_run", "forecast_version", "requirement_json"]
OPEN = ("Draft", "Pending Approval", "Approved")


def list_proposals(company, state=None, item=None, page=1, size=20):
    installed()
    frappe.has_permission(DOCTYPE, "read", throw=True)
    frappe.has_permission("Company", "read", doc=company, throw=True)
    filters = {"company": company, **({"state": state} if state else {}), **({"item_code": item} if item else {})}
    size, page = min(max(cint(size), 1), 50), max(cint(page), 1)
    fields = LIST_FIELDS + (["gross_amount", "net_amount", "currency"] if sees_prices() else [])
    rows = frappe.get_list(DOCTYPE, filters=filters, fields=fields, order_by="creation desc",
                           limit_start=(page - 1) * size, limit_page_length=size)
    total = frappe.get_list(DOCTYPE, filters=filters, fields=[{"COUNT": "name", "as": "total"}])[0].total
    open_rows = [row.name for row in rows if row.state in OPEN]
    replaced = forecast_changes(frappe.get_all(DOCTYPE, filters={"name": ["in", open_rows]}, fields=FORECAST_FIELDS)) if open_rows else {}
    for row in rows:
        row["freshness"] = "Changed" if row.name in replaced else row.freshness
        row["checked_today"] = checked_today(row)
    return {"rows": rows, "total": total, "page": page, "size": size}


def view(name):
    """Allow-listed proposal content. Price evidence only with level 1 access."""
    doc, roles, user = _open(name), set(frappe.get_roles()), frappe.session.user
    need, prices = loads(doc.requirement_json, {}), sees_prices()
    involved = user in _involved(doc)
    result = {field: doc.get(field) for field in (*LIST_FIELDS, "company", "purchase_warehouse", "last_required_date", "root_proposal",
        "excess_qty", "open_qty", "open_from", "checked_by", "approved_at", "closed_at", "source_run", "forecast_version")}
    replaced = forecast_changes([doc]).get(doc.name) if doc.state in OPEN else None
    result.update({"modified": str(doc.modified), "checked_today": checked_today(doc) and not replaced, "sees_prices": prices,
        "freshness": "Changed" if replaced else doc.freshness, "freshness_reason": replaced,
        "requirement": {"rows": [{k: r[k] for k in ("required_date", "qty", "finished_item", "past", "warnings")} for r in need["rows"]],
                        "excluded": need["excluded"], "supply": need["supply"]},
        "alternatives": loads(doc.alternatives_json, []), "history": loads(doc.history_json, []), "linkage": public_linkage(doc),
        "actions": {"refresh": bool(roles & {PLANNER, MANAGER}) and doc.state in ("Draft", "Pending Approval", "Approved"),
            "edit": OFFICER in roles and doc.state == "Draft", "submit": OFFICER in roles and doc.state == "Draft",
            "withdraw": OFFICER in roles and doc.state == "Pending Approval",
            "decide": MANAGER in roles and doc.state == "Pending Approval" and not involved,
            "decide_blocked": MANAGER in roles and doc.state == "Pending Approval" and involved,
            "cancel": (doc.state == "Approved" and MANAGER in roles) or (doc.state == "Draft" and involved and bool(roles & {PLANNER, OFFICER})),
            "revise": bool(roles & {PLANNER, OFFICER}) and doc.state in ("Approved", "Rejected")}})
    if result["actions"]["decide"]:
        result["overlapping"] = [p.name for p in frappe.get_list(DOCTYPE, filters={"company": doc.company, "state": "Approved",
            "item_code": doc.item_code, "purchase_warehouse": doc.purchase_warehouse, "first_required_date": ["<=", doc.last_required_date],
            "last_required_date": [">=", doc.first_required_date]}, fields=["name"])]
    if prices:
        decision = loads(doc.decision_json, {})
        public = {key: {k: v for k, v in value.items() if k not in ("fingerprint",)} for key, value in loads(doc.pricing_json, {}).items()}
        result.update({"currency": doc.currency, "net_amount": doc.net_amount, "gross_amount": doc.gross_amount, "pricing": public,
            "decision": {k: decision.get(k) for k in ("selected", "reason", "planned_advance", "ranking", "comment")}})
        if result["actions"]["edit"]:
            result["specs"] = decision.get("specs") or []
    return result
