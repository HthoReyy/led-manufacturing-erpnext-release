"""Reuse of proven document reads inside one planning calculation, one read-only view or one access decision.

A material plan traces every open purchase obligation back to its saved run, and each
trace asks again whether the user may read the same forecast, run and sales orders. The
answer cannot change within one calculation: it is one user, one connection and one
REPEATABLE READ transaction that writes nothing. Only positive answers are kept, only
until the calculation ends. A refusal always raises at once and is never stored.

The release boundary (Feature 003) has its own, stricter reuse and does not use this one.
"""
from contextlib import contextmanager
from contextvars import ContextVar

import frappe

_scope = ContextVar("led_planning_reads", default=None)


def _actor():
    return getattr(getattr(frappe.local, "session", None), "user", None)


@contextmanager
def planning_reads():
    from led_planning.services.release_sources import current

    if current() is not None or _scope.get() is not None:
        yield
        return
    token = _scope.set({"user": _actor(), "db": getattr(frappe.local, "db", None), "seen": {}})
    try:
        yield
    finally:
        _scope.reset(token)


def proven(user=None, namespace="read"):
    """The positive answers of this calculation, or None when reuse is not allowed here."""
    scope = _scope.get()
    if scope is None or not scope["user"] or scope["db"] is None:
        return None
    if _actor() != scope["user"] or (user or scope["user"]) != scope["user"] or frappe.local.db is not scope["db"]:
        return None
    from led_planning.services.release_sources import current

    if current() is not None:
        return None
    return scope["seen"].setdefault(namespace, set())
