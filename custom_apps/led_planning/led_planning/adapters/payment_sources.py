"""Set-based reads of purchasing documents for the payment projection.

A category is read only when the user may read every document in it. A restriction
that could hide a part withholds the whole category: a partial figure is never shown.
"""

from decimal import Decimal

import frappe
from frappe.permissions import get_role_permissions, get_user_permissions
from frappe.utils import getdate, nowdate

from led_planning.adapters.procurement_sources import PROPORTIONAL_TAXES, TERM_FIELDS, _decimal, payment_terms, supplier_blocks
from led_planning.engine import payment_projection as engine
from led_planning.engine.procurement import money
from led_planning.services import procurement_proposal as proposals

LIMITS = {"proposals": 500, "purchase orders": 1000, "purchase order rows": 5000, "invoices": 2000, "payments": 5000}
PAGE = 50


def _limit(kind, rows):
    if len(rows) > LIMITS[kind]:
        frappe.throw(f"More than {LIMITS[kind]:,} {kind} are in scope. Choose a supplier or a shorter period. No partial total is shown.")
    return rows


def may_read_all(doctype, user=None):
    """Unrestricted Read of a document type, apart from the Company scope."""
    user = user or frappe.session.user
    if user == "Administrator":
        return True
    rights = get_role_permissions(frappe.get_meta(doctype), user=user)
    owner_only = (rights.get("if_owner") or {}).get("read") and not rights.get("read")
    return bool(rights.get("read") and not owner_only and not set(get_user_permissions(user)) - {"Company"})


def category_rights(user=None):
    user = user or frappe.session.user
    restricted = user != "Administrator" and set(get_user_permissions(user)) - {"Company"}
    amounts = proposals.sees_prices(user) or proposals.ACCOUNTS.intersection(frappe.get_roles(user))
    return {"projected": bool(amounts and not restricted), "committed": may_read_all("Purchase Order", user),
            "payable": may_read_all("Purchase Invoice", user), "paid": may_read_all("Payment Entry", user)}


def _sql(query, values):
    return frappe.db.sql(query, values, as_dict=True)


# Payment terms ---------------------------------------------------------------

def native_schedule(terms, day, amount):
    """Apply native Payment Terms to an expected invoice date."""
    from erpnext.controllers.accounts_controller import get_payment_term_details

    result, left = [], amount
    full = sum((_decimal(t.get("invoice_portion")) for t in terms), Decimal(0)) == 100
    for index, term in enumerate(terms):
        part = left if full and index + 1 == len(terms) else money(amount * _decimal(term.get("invoice_portion")) / 100)
        left -= part
        due = None
        if term.get("due_date_based_on"):
            due = get_payment_term_details(frappe._dict(payment_term=None, **{k: v for k, v in term.items() if k != "payment_term"}),
                                           posting_date=day, grand_total=float(part)).due_date
        result.append((getdate(due) if due else None, part))
    return result


# Proposals -------------------------------------------------------------------

def read_proposals(company, supplier=None):
    """Approved proposals, and closed ones whose released quantity is still open."""
    filters = {"company": company, "approved_at": ["is", "set"], **({"supplier": supplier} if supplier else {})}
    names = _limit("proposals", frappe.get_all(proposals.DOCTYPE, filters=filters, pluck="name", limit_page_length=LIMITS["proposals"] + 1))
    named, blocked, result = frappe.has_permission(proposals.DOCTYPE, "read"), {}, []
    docs = [frappe.get_doc(proposals.DOCTYPE, name) for name in names]
    replaced = proposals.forecast_changes([doc for doc in docs if doc.state == "Approved"])
    for doc in docs:
        name = doc.name
        closed = doc.state != "Approved"
        own = proposals.linkage(doc)
        if closed and own["status"] == "None":
            continue
        part = next(a for a in proposals.loads(doc.alternatives_json, []) if a["selected"])
        price = proposals.loads(doc.pricing_json, {})[part["key"]]["price"]
        if doc.supplier not in blocked:
            blocked[doc.supplier] = bool(supplier_blocks(doc.supplier, company, internal=True)[0])
        review = ("A linked document needs review." if own["status"] == "Needs Review" else None if closed
                  else "The requirement changed." if doc.freshness != "Current" else replaced[name] if name in replaced
                  else "The supplier is no longer eligible." if blocked[doc.supplier] else None)
        unit = Decimal(price["unit_price"]) / Decimal(part["conversion_factor"])
        advance = proposals.loads(doc.decision_json, {}).get("planned_advance")
        terms = (part["evidence"].get("terms") or {}).get("rows")
        result.append({"name": name, "label": name if named else None, "document_type": proposals.DOCTYPE, "supplier": doc.supplier,
            "item": doc.item_code, "closed": closed, "verified": proposals.checked_today(doc), "checked_on": str(doc.checked_at)[:10],
            "releasable": doc.release_fit == "Releasable", "review": review, "unit_net": unit,
            "unit_gross": unit * (1 + Decimal(price["tax_rate"])) if price["tax_rate"] is not None else None,
            "order_qty": _decimal(doc.order_qty), "required_qty": _decimal(doc.required_qty), "requested_qty": own["requested"],
            "ordered_qty": own["ordered"], "advance_percent": Decimal(advance["percent"]) if advance else Decimal(0), "terms": terms,
            "deliveries": [{"order_date": getdate(x["order_date"]), "receipt_date": x["receipt_date"] and getdate(x["receipt_date"]),
                            "qty": Decimal(x["qty"])} for x in part["deliveries"]],
            "links": [{"order": o["purchase_order"], "row": o["row"], "qty": o["ordered"]} for o in own["orders"]]})
    return result


# Native documents ------------------------------------------------------------

def _tax_share(rows, net, grand, template):
    """Payable tax per net amount, or None when rows are not proportional to it."""
    if grand == net:
        return Decimal(0)
    payable = [r for r in rows if r.category != "Valuation"]
    if not net or template or any(r.charge_type not in PROPORTIONAL_TAXES for r in payable):
        return None
    return (grand - net) / net


def _scope(company, supplier, linked):
    """Order and invoice names connected to an open amount, by recorded references."""
    values = {"company": company, "supplier": supplier or ""}
    match = " AND (%(supplier)s='' OR {0}.supplier=%(supplier)s)"
    orders = {r.name for r in _sql("""SELECT DISTINCT po.name FROM `tabPurchase Order` po JOIN `tabPurchase Order Item` row ON row.parent=po.name
        LEFT JOIN (SELECT item.po_detail, SUM(item.stock_qty) AS qty FROM `tabPurchase Invoice Item` item
            JOIN `tabPurchase Invoice` pi ON pi.name=item.parent AND pi.docstatus=1 AND pi.is_return=0 AND pi.company=%(company)s
            WHERE item.po_detail IS NOT NULL GROUP BY item.po_detail) billed ON billed.po_detail=row.name
        WHERE po.company=%(company)s AND po.docstatus=1 AND po.status!='Closed' AND row.stock_qty > IFNULL(billed.qty, 0)""" + match.format("po") + " LIMIT 1001", values)}
    invoices = {r.name for r in _sql("""SELECT pi.name FROM `tabPurchase Invoice` pi WHERE pi.company=%(company)s AND pi.docstatus=1
        AND pi.outstanding_amount!=0""" + match.format("pi") + " LIMIT 2001", values)}
    if linked:
        orders |= {r.name for r in _sql("SELECT name FROM `tabPurchase Order` WHERE docstatus=1 AND company=%(company)s AND name IN %(names)s",
                                        {**values, "names": tuple(linked)})}
    _limit("purchase orders", orders)
    # Follow recorded references until no connected document is missing.
    while True:
        found = {r.name for r in _sql("""SELECT DISTINCT pi.name FROM `tabPurchase Invoice Item` item JOIN `tabPurchase Invoice` pi
            ON pi.name=item.parent WHERE pi.company=%(company)s AND pi.docstatus=1
            AND item.purchase_order IN %(names)s""", {**values, "names": tuple(orders)})} if orders else set()
        more = _limit("invoices", invoices | found)
        back = {r.name for r in _sql("""SELECT DISTINCT po.name FROM `tabPurchase Invoice Item` item JOIN `tabPurchase Order` po
            ON po.name=item.purchase_order WHERE po.company=%(company)s AND po.docstatus=1
            AND item.parent IN %(names)s""", {**values, "names": tuple(more)})} if more else set()
        if more == invoices and back <= orders:
            return orders, invoices
        invoices, orders = more, _limit("purchase orders", orders | back)


def read_orders(names, currency, plans, *, invoices_readable):
    """Orders with the facts already visible to every reader of the order."""
    if not names:
        return [], []
    key = {"names": tuple(names)}
    heads = _sql("""SELECT name, supplier, transaction_date, status, currency, base_net_total, base_grand_total, advance_paid
        FROM `tabPurchase Order` WHERE name IN %(names)s ORDER BY name""", key)
    lines = _limit("purchase order rows", _sql("""SELECT name, parent, item_code, stock_qty, base_net_amount, item_tax_template,
        COALESCE(expected_delivery_date, schedule_date) AS receipt FROM `tabPurchase Order Item` WHERE parent IN %(names)s ORDER BY parent, idx LIMIT 5001""", key))
    billed = {r.po_detail: r.qty for r in _sql("""SELECT item.po_detail, SUM(item.stock_qty) AS qty FROM `tabPurchase Invoice Item` item
        JOIN `tabPurchase Invoice` pi ON pi.name=item.parent
        JOIN `tabPurchase Order Item` poi ON poi.name=item.po_detail AND poi.parent=item.purchase_order
        JOIN `tabPurchase Order` po ON po.name=poi.parent AND po.company=pi.company
        WHERE item.purchase_order IN %(names)s AND pi.docstatus=1 AND pi.is_return=0 GROUP BY item.po_detail""", key)}
    # A cancelled invoice also ends the planned advance.
    history = {r.name for r in _sql("""SELECT DISTINCT item.purchase_order AS name FROM `tabPurchase Invoice Item` item
        WHERE item.purchase_order IN %(names)s AND item.docstatus IN (1, 2)""", key)} if invoices_readable else None
    taxes, terms, by_order = {}, {}, {}
    for row in _sql("SELECT parent, charge_type, category FROM `tabPurchase Taxes and Charges` WHERE parenttype='Purchase Order' AND parent IN %(names)s", key):
        taxes.setdefault(row.parent, []).append(row)
    for row in _sql(f"SELECT parent, {', '.join(TERM_FIELDS)} FROM `tabPayment Schedule` WHERE parenttype='Purchase Order' AND parent IN %(names)s ORDER BY idx", key):
        terms.setdefault(row.pop("parent"), []).append(row)
    for row in lines:
        by_order.setdefault(row.parent, []).append(row)
    result, foreign, fallback = [], [], {}
    for head in heads:
        if head.currency != currency:
            foreign.append({"document_type": "Purchase Order", "document": head.name, "supplier": head.supplier, "currency": head.currency})
            continue
        rows, net = by_order.get(head.name, []), _decimal(head.base_net_total)
        share = _tax_share(taxes.get(head.name, []), net, _decimal(head.base_grand_total), any(r.item_tax_template for r in rows))
        if head.supplier not in fallback:
            fallback[head.supplier] = (payment_terms(head.supplier) or {}).get("rows") if frappe.has_permission("Supplier", "read") else None
        own = terms.get(head.name, [])
        details = []
        for row in rows:
            unit = _decimal(row.base_net_amount) / _decimal(row.stock_qty) if row.stock_qty else Decimal(0)
            details.append({"name": row.name, "item": row.item_code, "qty": _decimal(row.stock_qty), "invoiced_qty": _decimal(billed.get(row.name)),
                "unit_net": unit, "unit_gross": unit * (1 + (share or 0)), "receipt_date": row.receipt and getdate(row.receipt)})
        units = {d["name"]: d["unit_gross"] for d in details}
        linked = [p for p in plans if p["order"] == head.name]
        result.append({"name": head.name, "document_type": "Purchase Order", "supplier": head.supplier, "order_date": head.transaction_date,
            "closed": head.status == "Closed", "taxed": share is not None, "advance_paid": _decimal(head.advance_paid), "rows": details,
            "planned_advance": money(sum((p["qty"] * units.get(p["row"], Decimal(0)) * p["percent"] / 100 for p in linked), Decimal(0))),
            "has_invoice": None if history is None else head.name in history, "other_supplier": any(p["supplier"] != head.supplier for p in linked),
            "terms": own if own and all(t.due_date_based_on for t in own) else fallback[head.supplier]})
    return result, foreign


def read_invoices(names, currency):
    if not names:
        return [], []
    key = {"names": tuple(names)}
    heads = _sql("""SELECT name, supplier, currency, is_return, due_date, outstanding_amount, base_grand_total, base_rounded_total
        FROM `tabPurchase Invoice` WHERE name IN %(names)s ORDER BY name""", key)
    rows, schedules = {}, {}
    for row in _sql("""SELECT parent, purchase_order, po_detail, stock_qty, base_net_amount FROM `tabPurchase Invoice Item`
            WHERE parent IN %(names)s ORDER BY parent, idx""", key):
        rows.setdefault(row.parent, []).append({"order": row.purchase_order or None, "order_row": row.po_detail or None,
                                                "qty": _decimal(row.stock_qty), "net": _decimal(row.base_net_amount)})
    for row in _sql("""SELECT parent, due_date, payment_amount, paid_amount, discounted_amount, outstanding FROM `tabPayment Schedule`
            WHERE parenttype='Purchase Invoice' AND parent IN %(names)s ORDER BY parent, idx""", key):
        schedules.setdefault(row.parent, []).append({"due_date": row.due_date, "amount": _decimal(row.payment_amount),
            "paid": _decimal(row.paid_amount), "discount": _decimal(row.discounted_amount), "outstanding": _decimal(row.outstanding)})
    result, foreign = [], []
    for head in heads:
        if head.currency != currency:
            foreign.append({"document_type": "Purchase Invoice", "document": head.name, "supplier": head.supplier, "currency": head.currency})
            continue
        outstanding = _decimal(head.outstanding_amount)
        result.append({"name": head.name, "document_type": "Purchase Invoice", "supplier": head.supplier, "is_return": bool(head.is_return),
            "total": _decimal(head.base_rounded_total or head.base_grand_total), "outstanding": outstanding, "rows": rows.get(head.name, []),
            "schedule": schedules.get(head.name) or [{"due_date": head.due_date, "amount": outstanding, "paid": Decimal(0),
                                                      "discount": Decimal(0), "outstanding": outstanding}]})
    return result, foreign


def read_payments(company, currency, supplier, documents, paid_from, paid_to):
    """Submitted supplier payments by recorded reference, and money without one."""
    values = {"company": company, "supplier": supplier or "", "names": tuple(documents) or ("",), "first": paid_from, "last": paid_to}
    heads = _limit("payments", _sql("""SELECT pe.name, pe.party AS supplier, pe.posting_date, pe.payment_type, pe.base_paid_amount AS paid,
        pe.paid_to_account_currency AS currency, pe.unallocated_amount FROM `tabPayment Entry` pe WHERE pe.company=%(company)s AND pe.docstatus=1
        AND pe.party_type='Supplier' AND (%(supplier)s='' OR pe.party=%(supplier)s) AND (pe.posting_date BETWEEN %(first)s AND %(last)s
            OR pe.unallocated_amount!=0 OR EXISTS (SELECT 1 FROM `tabPayment Entry Reference` ref WHERE ref.parent=pe.name
                AND (ref.reference_name IN %(names)s OR ref.advance_voucher_no IN %(names)s))) ORDER BY pe.posting_date, pe.name LIMIT 5001""", values))
    references = {}
    if heads:
        for row in _sql("""SELECT parent, reference_doctype, reference_name, allocated_amount, advance_voucher_type, advance_voucher_no
                FROM `tabPayment Entry Reference` WHERE parent IN %(names)s AND allocated_amount!=0 ORDER BY parent, idx""", {"names": tuple(h.name for h in heads)}):
            references.setdefault(row.parent, []).append(row)
    payments, deposits, settlements, unresolved, foreign = [], [], [], [], []
    for head in heads:
        if head.currency != currency:
            foreign.append({"document_type": "Payment Entry", "document": head.name, "supplier": head.supplier, "currency": head.currency})
            continue
        base = {"document": head.name, "supplier": head.supplier}
        if head.payment_type != "Pay":
            unresolved.append({**base, "amount": _decimal(head.paid), "reason": "Money received from a supplier. It is not deducted from payments."})
            continue
        lines, cash = references.get(head.name, []), _decimal(head.paid)
        allocated = sum((_decimal(r.allocated_amount) for r in lines), Decimal(0))
        # A discount or write-off on the payment is a settlement, not cash.
        noncash = max(Decimal(0), allocated - cash)
        if noncash and len(lines) > 1:
            unresolved.append({**base, "amount": noncash, "reason": "A deduction covers several documents."})
            unresolved.append({**base, "amount": cash, "reason": "Cash paid cannot be allocated to the individual documents.",
                               "excluded_from": "paid"})
            continue
        for row in lines:
            amount = _decimal(row.allocated_amount)
            if row.reference_doctype not in ("Purchase Order", "Purchase Invoice"):
                deposits.append({"entry": head.name, "date": head.posting_date, "supplier": head.supplier, "amount": amount,
                                 "reason": f"Refers to a {row.reference_doctype}"})
                continue
            if noncash and len(lines) == 1:
                amount -= noncash
                settlements.append({"invoice": row.reference_name if row.reference_doctype == "Purchase Invoice" else None,
                                    "voucher_type": "Payment Entry deduction", "voucher": head.name, "amount": noncash})
            payments.append({"entry": head.name, "date": head.posting_date, "supplier": head.supplier, "doctype": row.reference_doctype,
                "name": row.reference_name, "amount": amount,
                "advance_order": row.advance_voucher_no if row.advance_voucher_type == "Purchase Order" else None})
        if cash > allocated:
            deposits.append({"entry": head.name, "date": head.posting_date, "supplier": head.supplier, "amount": cash - allocated,
                             "reason": "No document reference"})
    return payments, deposits, settlements, unresolved, foreign


def read_settlements(invoices):
    """Changes of an invoice balance that no Payment Entry explains."""
    total = {i["name"]: i["total"] for i in invoices if not i["is_return"]}
    if not total:
        return []
    result, own = [], {}
    for row in _sql("""SELECT against_voucher_no AS invoice, voucher_type, voucher_no, SUM(amount) AS amount FROM `tabPayment Ledger Entry`
            WHERE against_voucher_type='Purchase Invoice' AND against_voucher_no IN %(names)s AND delinked=0 AND voucher_type!='Payment Entry'
            GROUP BY against_voucher_no, voucher_type, voucher_no""", {"names": tuple(total)}):
        if row.voucher_no == row.invoice:
            own[row.invoice] = _decimal(row.amount)
        elif row.amount:
            result.append({"invoice": row.invoice, "voucher_type": row.voucher_type, "voucher": row.voucher_no, "amount": -_decimal(row.amount)})
    result += [{"invoice": name, "voucher_type": "Paid or written off on the invoice", "voucher": name, "amount": total[name] - amount}
               for name, amount in own.items() if total[name] != amount]
    return result


# Projection ------------------------------------------------------------------

def projection(company, to_date=None, paid_from=None, supplier=None, bucket=None, page=1):
    """Expected payments of one Company by category, week and document."""
    proposals.installed()
    frappe.has_permission("Company", "read", doc=company, throw=True)
    rights, today = category_rights(), getdate(nowdate())
    if not any(rights.values()):
        frappe.throw("You may not read any purchasing payment category.", frappe.PermissionError)
    last = getdate(to_date) if to_date else frappe.utils.add_days(today, 90)
    since = getdate(paid_from) if paid_from else frappe.utils.add_days(today, -30)
    if last < today or (last - today).days > 366 or since > today or (today - since).days > 366:
        frappe.throw("Choose an end date within the next 12 months and a paid period within the last 12 months.")
    if supplier is not None and not isinstance(supplier, str):
        frappe.throw("Choose one supplier.")
    currency = frappe.db.get_value("Company", company, "default_currency")
    plans = read_proposals(company, supplier) if rights["projected"] else None
    links = [{**link, "supplier": p["supplier"], "percent": p["advance_percent"]} for p in plans or () for link in p["links"]]
    orders = invoices = payments = None
    deposits, settlements, unresolved, foreign = [], [], [], []
    if rights["committed"] or rights["payable"]:
        order_names, invoice_names = _scope(company, supplier, {link["order"] for link in links} if rights["committed"] else ())
        if rights["committed"]:
            orders, other = read_orders(order_names, currency, links, invoices_readable=rights["payable"])
            foreign += other
        if rights["payable"]:
            invoices, other = read_invoices(invoice_names, currency)
            foreign += other
    if rights["paid"]:
        documents = {o["name"] for o in orders or ()} | {i["name"] for i in invoices or ()}
        payments, deposits, settlements, unresolved, other = read_payments(company, currency, supplier, documents, since, today)
        foreign += other
        if invoices is not None:
            settlements += read_settlements(invoices)
    result = engine.project(today=today, last=last, proposals=plans, orders=orders, invoices=invoices, payments=payments,
        settlements=settlements, deposits=deposits, schedule=native_schedule, paid_from=since, paid_to=today)
    result["unresolved"] += unresolved
    result["incomplete_paid"] = any(row.get("excluded_from") == "paid" for row in unresolved)
    if any(row["document_type"] in ("Purchase Order", "Purchase Invoice") for row in foreign):
        result["complete"] = False
        result["totals"] = dict.fromkeys(result["totals"])
    return _public(result, plans, rights, company, currency, last, since, foreign, bucket, page)


def _public(result, plans, rights, company, currency, last, since, foreign, bucket, page):
    """Fixed output fields. A proposal is named only for users who may read it."""
    labels = {p["name"]: p["label"] for p in plans or ()}
    for row in (*result["entries"], *result["review"]):
        if row["document"] in labels:
            row["document"] = labels[row["document"]]
            if "reason" in row and not row["document"]:
                row["reason"] = "Needs review by Purchasing."
    for group in result["reconciliation"] or ():
        group["proposals"] = [labels[name] for name in group["proposals"] if labels[name]]
    for payment in result["payments"]:
        category = {"Purchase Order": "committed", "Purchase Invoice": "payable"}[payment["doctype"]]
        if not rights[category]:
            payment["name"] = None
        if not rights["committed"]:
            payment["advance_order"] = None
    for settlement in result["other_settlements"] or ():
        kind = settlement["voucher_type"]
        if kind not in ("Paid or written off on the invoice", "Payment Entry deduction") and not frappe.has_permission(
                kind, "read", doc=settlement["voucher"]):
            settlement["voucher"] = None
    entries = sorted((e for e in result["entries"] if not bucket or e["bucket"] == bucket),
                     key=lambda e: (e["date"] or getdate("9999-12-31"), e["category"], e["supplier"], str(e["document"])))
    page = max(frappe.utils.cint(page), 1)
    return {"company": company, "currency": currency, "to_date": str(last), "paid_from": str(since), "rights": rights,
        **engine.plain({key: result[key] for key in ("lines", "totals", "weeks", "before_tax", "undetermined", "complete", "incomplete_committed", "incomplete_paid", "paid", "payments",
            "unallocated", "other_settlements", "review", "unresolved", "advances", "reconciliation")}),
        "foreign_currency": foreign, "entries": engine.plain(entries[(page - 1) * PAGE:page * PAGE]), "entry_count": len(entries),
        "page": page, "page_size": PAGE}
