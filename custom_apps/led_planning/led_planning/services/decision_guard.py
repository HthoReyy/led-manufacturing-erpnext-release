"""Short protected section in which an approval is decided (BR-006).

Native ERPNext users do not take this application's named locks. The section therefore
holds database row and gap locks on every table of the planning source manifest that
Feature 003 proved (`release_sources.TABLES`) until the caller commits or rolls back.

- It never waits for another session while it holds a row lock. On a conflict it gives
  everything back and tries again, so it cannot deadlock with a native document.
- It grants no release authority. No release profile is read, and the proof exists only
  inside the read-only connection, where `release_sources.require_creation` refuses.
"""

from contextlib import contextmanager
import time

import frappe

from led_planning.services import release_sources as sources

WAIT_SECONDS = sources.LOCK_SECONDS
PAUSE_SECONDS = 0.1


class SourcesBusy(frappe.ValidationError):
    """Other users are saving planning data; nothing was decided."""


def _hold_tables(writer):
    """Lock every row and gap of the planning sources, or fail at once. Returns the rows held."""
    isolation, version = writer.sql("SELECT @@tx_isolation, VERSION()")[0]
    tables = sorted((*sources.TABLES, "tabSingles"))
    engines = dict(writer.sql("""SELECT TABLE_NAME, ENGINE FROM information_schema.TABLES
        WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN %s""", (tables,)))
    if str(isolation).upper() != "REPEATABLE-READ" or "MariaDB" not in str(version) or any(
            engines.get(table) != "InnoDB" for table in tables):
        frappe.throw("The planning sources cannot be protected on this database. Nothing was approved.")
    total = 0
    for table in tables:
        columns, index = ("doctype, field", sources.SINGLES_INDEX) if table == "tabSingles" else ("name", "PRIMARY")
        rows = len(writer.sql(f"SELECT {columns} FROM `{table}` FORCE INDEX (`{index}`) ORDER BY {columns} "
                              f"LIMIT {sources.ROW_CAP + 1} FOR UPDATE NOWAIT"))
        total += rows
        if rows > sources.ROW_CAP or total > sources.TOTAL_CAP:
            frappe.throw("The planning sources are larger than the proven protection limit. Nothing was approved.")
    return total


def protect(company, named_locks, rows):
    """Start a new transaction that holds the sources. Returns the proof for `reading`.

    `named_locks(remaining)` takes the application's own locks. It may wait up to `remaining()`
    seconds, because no row is held yet. `rows()` locks further named records without waiting.
    """
    if sources.current() is not None or getattr(frappe.local.db, "transaction_writes", 0):
        frappe.throw("Approve a proposal in a request of its own.")
    limit = time.monotonic() + WAIT_SECONDS

    def remaining():
        return max(1, int(limit - time.monotonic()))
    while True:
        frappe.db.rollback()  # Gives back the locks and the old view of the data.
        writer = frappe.local.db
        sources._clean_writer(writer)
        try:
            named_locks(remaining)
            proof = sources.Proof(company, writer)
            proof.metrics.update(hold_started=time.monotonic(), rows_scanned=_hold_tables(writer))
            rows()
            proof.metrics["acquisition_seconds"] = time.monotonic() - proof.metrics["hold_started"]
            sources.refresh_authorization()
            return proof
        except (frappe.QueryTimeoutError, frappe.QueryDeadlockError):
            if time.monotonic() >= limit:
                frappe.db.rollback()
                frappe.throw("Other users are saving stock, orders or planning data. Nothing was approved. Try again in a moment.",
                             SourcesBusy)
        except BaseException:
            frappe.db.rollback()
            raise
        frappe.db.rollback()
        time.sleep(PAUSE_SECONDS)


@contextmanager
def reading(proof):
    """The latest committed sources, on a read-only connection, while the writer holds them."""
    with sources.fresh_reader(proof):
        token = sources._current.set(proof)
        try:
            yield
        finally:
            sources._current.reset(token)
