"""Canonical stock-unit proof around native Material Request validation.

This module neither saves a document nor rewrites existing native evidence.
Callers own action/source permissions and the operational source-consistency
transaction. Native row precision, not a project-wide tolerance, is authoritative.
"""
from collections.abc import Mapping
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
import math

import frappe

from led_planning.engine.explosion import PlanningError


_REVIEW = "Needs Review: "
_EXTERNAL_LINE_OWNERS = (
    "production_plan", "material_request_plan_item", "sales_order", "sales_order_item", "project",
)


def _get(record, field, default=None):
    if isinstance(record, Mapping):
        return record.get(field, default)
    return getattr(record, field, default)


def decimal_quantity(value, *, label="Stock quantity"):
    """Reject invalid quantities rather than native flt's invalid-to-zero coercion."""
    try:
        if isinstance(value, bool) or value is None:
            raise ValueError
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise PlanningError(_REVIEW + label + " must be a finite positive number.") from None
    if not result.is_finite() or result <= 0:
        raise PlanningError(_REVIEW + label + " must be a finite positive number.")
    return result


def representable_quantity(value, precision, *, whole=False):
    """Prove that the reviewed decimal survives native precision and Float input."""
    quantity = decimal_quantity(value)
    if type(precision) is not int or not 0 <= precision <= 15:
        raise PlanningError(_REVIEW + "Native stock quantity precision is unavailable or unsupported.")
    if whole and quantity != quantity.to_integral_value():
        raise PlanningError(_REVIEW + "The stock unit requires a whole quantity.")
    try:
        native = float(quantity)
        if not math.isfinite(native) or Decimal(str(native)) != quantity:
            raise PlanningError(_REVIEW + "The approved quantity cannot be represented by the native numeric input.")
        with localcontext() as ctx:
            ctx.prec = max(32, len(quantity.as_tuple().digits) + abs(quantity.as_tuple().exponent) + precision + 4)
            quantum = Decimal(1).scaleb(-precision)
            if quantity.quantize(quantum) != quantity:
                raise PlanningError(_REVIEW + "The approved quantity is not representable at native precision; replan and review.")
            if Decimal.from_float(native).quantize(quantum) != quantity:
                raise PlanningError(_REVIEW + "Native numeric conversion changes the reviewed quantity at its precision.")
    except (ArithmeticError, OverflowError, ValueError):
        raise PlanningError(_REVIEW + "The approved quantity cannot be represented by the native numeric input.") from None
    return quantity


def _stock_unit(item_code, expected=None):
    if not isinstance(item_code, str) or not item_code:
        raise PlanningError(_REVIEW + "An exact Item identity is required.")
    unit = frappe.db.get_value("Item", item_code, "stock_uom")
    if not isinstance(unit, str) or not unit or expected is not None and expected != unit:
        raise PlanningError(_REVIEW + "Item stock unit is missing or changed.")
    whole = frappe.db.get_value("UOM", unit, "must_be_whole_number")
    if whole not in (0, 1, False, True):
        raise PlanningError(_REVIEW + "The stock unit's quantity rule is unavailable.")
    return unit, bool(whole)


def _precision(row, field):
    resolver = getattr(row, "precision", None)
    if not callable(resolver):
        raise PlanningError(_REVIEW + "Native row precision is unavailable.")
    value = resolver(field)
    if type(value) is not int or not 0 <= value <= 15:
        raise PlanningError(_REVIEW + "Native row precision is unavailable or unsupported.")
    return value


def _single_draft(doc):
    if (_get(doc, "doctype") != "Material Request" or _get(doc, "docstatus") != 0
            or _get(doc, "amended_from") or _get(doc, "status") in ("Stopped", "Cancelled")
            or _get(doc, "material_request_type") not in ("Purchase", "Manufacture")):
        raise PlanningError(_REVIEW + "Only an unamended supported Material Request Draft is eligible.")
    rows = _get(doc, "items")
    if not isinstance(rows, (list, tuple)) or len(rows) != 1:
        raise PlanningError(_REVIEW + "Exact ownership of one Material Request item is required.")
    row = rows[0]
    if (_get(doc, "project") or any(_get(row, field) for field in _EXTERNAL_LINE_OWNERS)):
        raise PlanningError(_REVIEW + "The native request has an external demand owner.")
    return row


def canonical_line(item_code, stock_qty, warehouse, schedule_date, *, stock_uom=None):
    """Build a new row; prepare_request must check its actual native precision."""
    unit, whole = _stock_unit(item_code, stock_uom)
    quantity = decimal_quantity(stock_qty)
    # Precision is not guessed here: it belongs to the constructed native row.
    if whole and quantity != quantity.to_integral_value():
        raise PlanningError(_REVIEW + "The stock unit requires a whole quantity.")
    try:
        native = float(quantity)
        if not math.isfinite(native) or Decimal(str(native)) != quantity:
            raise ValueError
        date.fromisoformat(str(schedule_date))
    except (ArithmeticError, OverflowError, TypeError, ValueError):
        raise PlanningError(_REVIEW + "The quantity or requirement date cannot be represented safely.") from None
    if not isinstance(warehouse, str) or not warehouse:
        raise PlanningError(_REVIEW + "An exact Warehouse identity is required.")
    return {"item_code": item_code, "qty": native, "stock_qty": native,
            "uom": unit, "stock_uom": unit, "conversion_factor": 1,
            "warehouse": warehouse, "schedule_date": str(schedule_date)}


def prepare_request(doc, expected_qty, *, stock_uom=None):
    """Set canonical units only on a newly constructed, unsaved native Draft."""
    is_new = getattr(doc, "is_new", None)
    if not callable(is_new) or not is_new():
        raise PlanningError(_REVIEW + "Existing native records cannot be normalized by quantity preparation.")
    row = _single_draft(doc)
    unit, whole = _stock_unit(_get(row, "item_code"), stock_uom)
    quantity = representable_quantity(expected_qty, _precision(row, "qty"), whole=whole)
    representable_quantity(quantity, _precision(row, "stock_qty"), whole=whole)
    # A mismatching construction is rejected rather than silently changing its decision.
    if decimal_quantity(_get(row, "qty")) != quantity:
        raise PlanningError(_REVIEW + "Draft quantity differs from the reviewed stock quantity.")
    for key, value in {"qty": float(quantity), "stock_qty": float(quantity), "uom": unit,
                       "stock_uom": unit, "conversion_factor": 1}.items():
        if isinstance(row, Mapping):
            row[key] = value
        else:
            setattr(row, key, value)
    return quantity


def verify_request(doc, expected_qty, *, stock_uom=None, expected_item=None,
                   expected_warehouse=None, expected_date=None, expected_company=None,
                   expected_action=None, expected_child=None):
    """Read-only post-native proof, including exact parent/child ownership."""
    row = _single_draft(doc)
    unit, whole = _stock_unit(_get(row, "item_code"), stock_uom)
    quantity = representable_quantity(expected_qty, _precision(row, "qty"), whole=whole)
    representable_quantity(quantity, _precision(row, "stock_qty"), whole=whole)
    factor = decimal_quantity(_get(row, "conversion_factor"), label="Conversion factor")
    if (_get(row, "uom") != unit or _get(row, "stock_uom") != unit or factor != 1
            or decimal_quantity(_get(row, "qty")) != quantity
            or decimal_quantity(_get(row, "stock_qty")) != quantity):
        raise PlanningError(_REVIEW + "Native stock quantity or canonical unit differs from the reviewed obligation.")
    for actual, expected in (
        (_get(doc, "company"), expected_company),
        (_get(doc, "material_request_type"), expected_action),
        (_get(row, "item_code"), expected_item),
        (_get(row, "warehouse"), expected_warehouse),
    ):
        if expected is not None and actual != expected:
            raise PlanningError(_REVIEW + "The native request no longer owns the exact approved obligation.")
    if expected_date is not None and str(_get(row, "schedule_date")) != str(expected_date):
        raise PlanningError(_REVIEW + "The native requirement date changed.")
    name, child = _get(doc, "name"), _get(row, "name")
    if (not isinstance(name, str) or not name or not isinstance(child, str) or not 1 <= len(child) <= 140
            or _get(row, "parent") != name or _get(row, "parenttype") != "Material Request"
            or _get(row, "parentfield") != "items" or expected_child is not None and child != expected_child):
        raise PlanningError(_REVIEW + "The native Material Request child ownership is ambiguous.")
    return quantity
