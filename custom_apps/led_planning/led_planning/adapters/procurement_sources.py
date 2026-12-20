"""Read-only native evidence for purchasing decisions.

Readers use the session user's native rights. `internal=True` is reserved for the
approved re-check of sources that a proposal already names: its callers return a
fixed reason, never a value.
"""

from datetime import timedelta
from decimal import Decimal

import frappe
from frappe.utils import cint, getdate, nowdate

from led_planning.engine.explosion import PlanningError

PROPORTIONAL_TAXES = {"On Net Total", "On Previous Row Amount", "On Previous Row Total"}
TERM_FIELDS = ("payment_term", "invoice_portion", "due_date_based_on", "credit_days", "credit_months")


def _rows(doctype, internal, **query):
    return (frappe.get_all if internal else frappe.get_list)(doctype, **query)


def _decimal(value):
    return Decimal(str(value or 0))


def supplier_blocks(supplier, company, *, internal=False):
    """Native controls that prevent a Purchase Order, and advisory notices."""
    if not internal:
        frappe.has_permission("Supplier", ptype="read", doc=supplier, throw=True)
    doc = frappe.get_doc("Supplier", supplier)
    blocks, notices = [], []
    if doc.disabled:
        blocks.append("The supplier is disabled.")
    if doc.is_frozen:
        blocks.append("The supplier is frozen.")
    if doc.is_blocked_for("All"):
        blocks.append("The supplier is blocked for all transactions.")
    elif doc.is_blocked_for("Payments") or doc.is_blocked_for("Invoices"):
        notices.append("The supplier is blocked for payments or invoices.")
    if doc.prevent_pos:
        blocks.append("ERPNext prevents Purchase Orders for this supplier.")
    allowed = {row.company for row in doc.get("allowed_companies") or []}
    if doc.get("restrict_to_companies") and company not in allowed:
        blocks.append("The supplier is not available for this Company.")
    return blocks, notices


def conversion_factor(item, uom, stock_uom):
    if uom == stock_uom:
        return Decimal(1)
    factor = frappe.db.get_value("UOM Conversion Detail", {"parent": item, "parenttype": "Item", "uom": uom}, "conversion_factor")
    if not factor:
        raise PlanningError("The Item has no conversion from the quoted UOM to its Stock UOM.")
    return _decimal(factor)


def _quotation_prices(company, item, supplier, currency, until, *, internal, row=None):
    heads = _rows("Supplier Quotation", internal, filters={"company": company, "supplier": supplier, "docstatus": 1,
        "status": ["not in", ["Stopped", "Cancelled", "Expired"]], **({"name": row["name"]} if row else {})},
        fields=["name", "transaction_date", "valid_till", "currency", "creation", "net_total", "base_net_total"],
        order_by="transaction_date desc, creation desc", limit_page_length=50)
    result = []
    for head in heads:
        if head.valid_till and getdate(head.valid_till) < until:
            continue
        lines = frappe.get_all("Supplier Quotation Item", filters={"parent": head.name, "item_code": item,
            **({"name": row["row"]} if row else {})}, fields=["name", "qty", "uom", "conversion_factor", "base_net_rate",
            "lead_time_days", "expected_delivery_date", "item_tax_template"], order_by="idx")
        if not lines:
            continue
        taxes = frappe.get_all("Purchase Taxes and Charges", filters={"parent": head.name, "parenttype": "Supplier Quotation"},
            fields=["charge_type", "base_tax_amount_after_discount_amount as amount", "add_deduct_tax", "category"])
        for line in lines:
            result.append({"source_type": "Supplier Quotation", "source_name": head.name, "source_row": line.name,
                "uom": line.uom, "conversion_factor": _decimal(line.conversion_factor), "unit_price": _decimal(line.base_net_rate),
                "currency": head.currency, "eligible_currency": head.currency == currency, "valid_to": head.valid_till,
                "quoted_qty": _decimal(line.qty), "lead_days": cint(line.lead_time_days) or None,
                "expected_delivery": line.expected_delivery_date,
                **_tax(taxes, _decimal(head.base_net_total), bool(line.item_tax_template))})
    return result


def _tax(taxes, net, item_template):
    """Tax per net amount, only when every row is proportional to the net total."""
    rows = [t for t in taxes if t.category != "Valuation"]
    charges = sum((_decimal(t.amount) * (-1 if t.add_deduct_tax == "Deduct" else 1) for t in rows
                   if t.charge_type not in PROPORTIONAL_TAXES), Decimal(0))
    if not rows or item_template or not net:
        return {"tax_rate": None, "charges": charges, "tax_status": "Tax not determined"}
    if charges or any(t.charge_type not in PROPORTIONAL_TAXES for t in rows):
        return {"tax_rate": None, "charges": charges, "tax_status": "Fixed charges quoted; tax not determined"}
    amount = sum((_decimal(t.amount) * (-1 if t.add_deduct_tax == "Deduct" else 1) for t in rows), Decimal(0))
    return {"tax_rate": amount / net, "charges": charges, "tax_status": "From quotation"}


def _item_prices(item, supplier, currency, first, until, *, internal, row=None):
    prices = _rows("Item Price", internal, filters={"item_code": item, "buying": 1,
        "supplier": supplier, **({"name": row["name"]} if row else {})}, fields=["name", "uom", "price_list_rate",
        "currency", "valid_from", "valid_upto", "lead_time_days", "packing_unit"],
        order_by="valid_from desc, creation desc", limit_page_length=50)
    stock_uom = frappe.db.get_value("Item", item, "stock_uom")
    return [{"source_type": "Item Price", "source_name": p.name, "source_row": None, "uom": p.uom or stock_uom,
             "conversion_factor": conversion_factor(item, p.uom or stock_uom, stock_uom), "unit_price": _decimal(p.price_list_rate),
             "currency": p.currency, "eligible_currency": p.currency == currency, "valid_to": p.valid_upto, "quoted_qty": None,
             "lead_days": cint(p.lead_time_days) or None, "expected_delivery": None, "packing_unit": cint(p.packing_unit) or None,
             "tax_rate": None, "charges": Decimal(0), "tax_status": "Tax not determined"} for p in prices
            if (not p.valid_from or getdate(p.valid_from) <= first) and (not p.valid_upto or getdate(p.valid_upto) >= until)]


def price_options(company, item, supplier, first, until, *, internal=False, choice=None):
    """Valid prices in order of precedence. `choice` pins one recorded source."""
    currency = frappe.db.get_value("Company", company, "default_currency")
    kind = choice and choice["type"]
    options = []
    if kind in (None, "Supplier Quotation"):
        options = _quotation_prices(company, item, supplier, currency, until, internal=internal, row=choice)
    if kind in (None, "Item Price"):
        options += _item_prices(item, supplier, currency, first, until, internal=internal, row=choice)
    return [o for o in options if o["unit_price"] > 0]


def general_price(item):
    """A price without supplier is shown for reference and never used."""
    rows = frappe.get_list("Item Price", filters={"item_code": item, "buying": 1, "supplier": ["is", "not set"]},
        fields=["price_list_rate", "currency", "uom"], order_by="valid_from desc", limit_page_length=1)
    return rows[0] if rows else None


def order_rule(company, supplier, item, uom, first, until, *, internal=False):
    """The single active rule of this Company covering the order dates."""
    rows = _rows("LED Supplier Order Rule", internal, filters={"company": company, "supplier": supplier, "item_code": item,
        "uom": uom, "disabled": 0, "valid_from": ["<=", first]}, fields=["name", "minimum_qty", "packing_multiple",
        "evidence_type", "evidence_reference", "valid_upto", "recorded_by"], order_by="valid_from desc")
    return next((r for r in rows if not r.valid_upto or getdate(r.valid_upto) >= until), None)


def payment_terms(supplier, *, internal=False):
    """Supplier terms as plain rows, or None when absent or not readable."""
    template = frappe.db.get_value("Supplier", supplier, "payment_terms")
    if not template or not (internal or frappe.has_permission("Payment Terms Template", "read", doc=template)):
        return None
    return {"template": template, "rows": frappe.get_all("Payment Terms Template Detail",
        filters={"parent": template}, fields=list(TERM_FIELDS), order_by="idx")}


def supplier_evidence(company, item, supplier, order_dates, *, uom=None, choice=None, internal=False):
    """Every supplier fact with its origin. Missing facts stay missing."""
    first, until = min(order_dates), max(order_dates)
    blocks, notices = supplier_blocks(supplier, company, internal=internal)
    options = price_options(company, item, supplier, first, until, internal=internal, choice=choice)
    usable = [o for o in options if o["eligible_currency"] and (not uom or o["uom"] == uom)]
    price, ask = usable[0] if usable else None, False
    if usable and not choice:
        same = [o for o in usable if o["source_name"] == price["source_name"] and o["uom"] == price["uom"]]
        ask = len({o["unit_price"] for o in same}) > 1
    if ask:
        blocks.append("The quotation has several prices for this Item. Choose the quotation row.")
    elif not price:
        blocks.append("No valid supplier price in the Company currency." if not options
                      else "The valid price is in another currency or UOM.")
    base = frappe.db.get_value("Item", item, ["stock_uom", "lead_time_days", "min_order_qty"], as_dict=True)
    purchase_uom = price["uom"] if price else base.stock_uom
    rule = order_rule(company, supplier, item, purchase_uom, first, until, internal=internal)
    facts = {"price": price, "uom": purchase_uom, "conversion_factor": price["conversion_factor"] if price else Decimal(1),
             "item_minimum": _decimal(base.min_order_qty), "blocks": blocks, "notices": notices, "needs_choice": ask,
             "options": options, "terms": payment_terms(supplier, internal=internal)}
    facts["lead"] = next(({"days": days, "source": source, "fallback": fallback} for days, source, fallback in (
        (price and price["lead_days"], price and price["source_type"], False),
        (next((o["lead_days"] for o in options if o["source_type"] == "Item Price" and o["lead_days"]), None), "Item Price", False),
        (cint(base.lead_time_days) or None, "Item lead time, not supplier-specific", True)) if days), None)
    if price and price["expected_delivery"] and not price["lead_days"]:
        facts["lead"] = {"days": None, "date": price["expected_delivery"], "source": "Supplier Quotation", "fallback": False}
    minimum = _decimal(rule.minimum_qty) if rule else Decimal(0)
    facts["minimum"] = {"qty": minimum, "source": rule.name, "valid_to": rule.valid_upto} if minimum else None
    unit = price and price.get("packing_unit") or next((o["packing_unit"] for o in options if o.get("packing_unit")
                                                        and o["uom"] == purchase_uom), None)
    recorded = _decimal(rule.packing_multiple) if rule else Decimal(0)
    facts["packing"] = ({"qty": Decimal(unit), "source": "Item Price"} if unit else
                        {"qty": recorded, "source": rule.name, "valid_to": rule.valid_upto} if recorded else None)
    if not facts["minimum"]:
        notices.append("Minimum not confirmed.")
    if not facts["packing"]:
        notices.append("Packing not confirmed.")
    return facts


def receipt_date(facts, order_date):
    """Expected receipt, the later date when a quotation states two."""
    lead, quoted = facts["lead"], facts["price"] and facts["price"]["expected_delivery"]
    by_lead = order_date + timedelta(days=lead["days"]) if lead and lead["days"] else None
    by_quote = getdate(quoted) if quoted and getdate(quoted) >= order_date else None
    known = [d for d in (by_lead, by_quote) if d]
    return max(known) if known else None


def fingerprint(facts):
    """Values a decision depends on. Compared, never returned to a user."""
    price = facts["price"]
    return {"price": price and [str(price["unit_price"].normalize()), price["uom"], str(price["conversion_factor"].normalize()),
                price["source_name"], price["source_row"], price["tax_rate"] is not None and str(round(price["tax_rate"], 9))],
            "lead": facts["lead"] and [facts["lead"]["days"], str(facts["lead"].get("date") or "")],
            "minimum": str(facts["minimum"]["qty"].normalize()) if facts["minimum"] else None,
            "packing": str(facts["packing"]["qty"].normalize()) if facts["packing"] else None}


def changed_sources(saved, company, item, supplier, order_dates, *, internal=False):
    """Fixed reasons when recorded evidence no longer holds. No source values."""
    price = saved["fingerprint"]["price"]
    choice = price and {"type": saved["source_type"], "name": price[3], "row": price[4]}
    try:
        facts = supplier_evidence(company, item, supplier, order_dates, uom=price and price[1], choice=choice, internal=internal)
    except (PlanningError, frappe.DoesNotExistError):
        return ["A recorded source no longer exists."]
    current, reasons = fingerprint(facts), []
    if supplier_blocks(supplier, company, internal=internal)[0]:
        reasons.append("The supplier is no longer eligible.")
    for key, reason in (("price", "The supplier price changed or is no longer valid."),
                        ("lead", "The supplier lead time changed."), ("minimum", "The supplier minimum changed."),
                        ("packing", "The packing condition changed.")):
        if current[key] != saved["fingerprint"][key]:
            reasons.append(reason)
    return reasons


def delivery_history(company, supplier, item):
    """Completed native deliveries of the last year; information only."""
    if not (frappe.has_permission("Purchase Receipt", "read") and frappe.has_permission("Purchase Order", "read")):
        return None
    receipts = frappe.get_list("Purchase Receipt", filters={"company": company, "supplier": supplier, "docstatus": 1,
        "is_return": 0, "posting_date": [">=", getdate(nowdate()) - timedelta(days=365)]}, pluck="name", limit_page_length=500)
    if not receipts:
        return None
    rows = frappe.db.sql("""SELECT pr.posting_date AS received, poi.schedule_date AS due
        FROM `tabPurchase Receipt Item` pri JOIN `tabPurchase Receipt` pr ON pr.name=pri.parent
        JOIN `tabPurchase Order Item` poi ON poi.name=pri.purchase_order_item
        WHERE pri.parent IN %s AND pri.item_code=%s""", (tuple(receipts), item), as_dict=True)
    if not rows:
        return None
    late = sum(r.received > r.due for r in rows)
    return {"on_time_receipts": len(rows) - late, "late_receipts": late}
