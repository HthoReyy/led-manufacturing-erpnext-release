"""Authenticated, read-only Desk adapter for the planning dashboard."""
import logging

import frappe
from frappe import _

from led_planning.services.planning_dashboard import (
    DashboardReader, MAX_PAGE_SIZE, SECTIONS, UNAVAILABLE, Scope, Unavailable,
)
from led_planning.services.planning_reads import planning_reads


def _page_number(value, maximum):
    if isinstance(value, bool) or not isinstance(value, (int, str)) or not str(value).isdecimal():
        raise ValueError()
    number = int(value)
    if not 1 <= number <= maximum:
        raise ValueError()
    return number


@frappe.whitelist(methods=["GET"])
def get_view(section, scope, page=1, page_size=25):
    if frappe.session.user == "Guest":
        frappe.throw(_("Sign in to view planning information."), frappe.PermissionError)
    meta = {"retrieved_at": frappe.utils.now_datetime().isoformat()}
    try:
        if not isinstance(section, str) or section not in SECTIONS:
            raise ValueError()
        filters = Scope.parse(scope)
        page_number = _page_number(page, 1000)
        page_limit = _page_number(page_size, MAX_PAGE_SIZE)
    except (ValueError, TypeError):
        return {**meta, "state": "error", "count": None, "rows": [],
                "message": _("Select valid dashboard filters and try again.")}
    # Native permission and missing-document helpers can enqueue messages
    # containing candidate record names. The dashboard returns only its own
    # scoped state and message, including when a candidate disappears.
    previous_mute = frappe.flags.mute_messages
    frappe.flags.mute_messages = True
    try:
        with planning_reads():
            result = DashboardReader(filters, page_number, page_limit).view(section)
        return {**meta, "scope": filters.public(result.get("run_reference")), **result}
    except Unavailable as exc:
        return {**meta, "state": "unavailable", "count": None, "rows": [], "message": _(str(exc) or UNAVAILABLE)}
    except (frappe.ValidationError, frappe.PermissionError, frappe.DoesNotExistError,
            ValueError, TypeError, AttributeError, KeyError, ArithmeticError):
        return {**meta, "state": "unavailable", "count": None, "rows": [], "message": _(UNAVAILABLE)}
    except Exception:
        logging.getLogger(__name__).exception("Planning dashboard read failed")
        return {**meta, "state": "error", "count": None, "rows": [],
                "message": _("The dashboard could not load. Try again.")}
    finally:
        frappe.flags.mute_messages = previous_mute
