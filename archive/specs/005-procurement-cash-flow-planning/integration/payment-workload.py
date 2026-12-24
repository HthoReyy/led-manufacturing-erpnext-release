"""Run the Feature 005 payment endpoint against synthetic MariaDB workloads.

Run from the attested site's sites directory with the Feature 005 app on PYTHONPATH.
Test tables exist only on the connection. The native source tables are left intact.
"""
import argparse
from collections import Counter
from datetime import timedelta
import json
from pathlib import Path
import time
import tracemalloc
from unittest.mock import patch

import frappe
from frappe.utils import getdate, nowdate

from led_planning.adapters.procurement_planning import get_payment_projection
from led_planning.tests.feature005_site_suite import COMPANY, HOUSING, HOUSE, SITE, admit, connect, counts, email, require

TABLES = {
    "Purchase Order": ("name", "company", "supplier", "docstatus", "status", "transaction_date", "currency", "base_net_total", "base_grand_total", "advance_paid"),
    "Purchase Order Item": ("name", "parent", "idx", "docstatus", "item_code", "stock_qty", "base_net_amount", "schedule_date"),
    "Purchase Invoice": ("name", "company", "supplier", "docstatus", "currency", "is_return", "due_date", "outstanding_amount", "base_grand_total"),
    "Purchase Invoice Item": ("name", "parent", "idx", "docstatus", "purchase_order", "po_detail", "stock_qty", "base_net_amount"),
    "Payment Entry": ("name", "company", "party_type", "party", "docstatus", "posting_date", "payment_type", "base_paid_amount", "paid_to_account_currency", "unallocated_amount"),
    "Payment Entry Reference": ("name", "parent", "idx", "docstatus", "reference_doctype", "reference_name", "allocated_amount"),
    "Purchase Taxes and Charges": (),
    "Payment Schedule": (),
    "Payment Ledger Entry": (),
}
SIZES = {
    "small": (50, 200, 100, 100),
    "medium": (300, 1500, 600, 1000),
    "limit": (1000, 5000, 2000, 5000),
}


def fixtures(scale):
    orders, rows, invoices, references = scale
    today = getdate(nowdate())
    due = today + timedelta(days=30)
    return {
        "Purchase Order": [(f"PO-{i}", COMPANY, HOUSE, 1, "To Receive and Bill", today, "VND",
                            rows // orders * 1000, rows // orders * 1000, 0) for i in range(orders)],
        "Purchase Order Item": [(f"PO-I-{i}", f"PO-{i % orders}", i // orders + 1, 1, HOUSING, 1, 1000, due) for i in range(rows)],
        "Purchase Invoice": [(f"PI-{i}", COMPANY, HOUSE, 1, "VND", 0, due,
                              1000 - 10 * (references // invoices + (i < references % invoices)), 1000) for i in range(invoices)],
        "Purchase Invoice Item": [(f"PI-I-{i}", f"PI-{i}", 1, 1, None, None, 1, 1000) for i in range(invoices)],
        "Payment Entry": [(f"PE-{i}", COMPANY, "Supplier", HOUSE, 1, today, "Pay", 10, "VND", 0) for i in range(references)],
        "Payment Entry Reference": [(f"PE-R-{i}", f"PE-{i}", 1, 1, "Purchase Invoice", f"PI-{i % invoices}", 10) for i in range(references)],
    }


def measure(scale):
    values = fixtures(scale)
    native_sql = frappe.db.sql
    replacements = {f"`tab{doctype}`": f"`f005_workload_{index}`" for index, doctype in enumerate(TABLES)}
    for doctype, fields in TABLES.items():
        original = f"`tab{doctype}`"
        temporary = replacements[original]
        # MariaDB temporary-table DDL does not commit. Frappe's general DDL
        # guard rejects it after an insert, so keep fixture DDL on the local cursor.
        frappe.db._cursor.execute(f"CREATE TEMPORARY TABLE {temporary} LIKE {original}")
        if fields:
            columns = ", ".join(f"`{field}`" for field in fields)
            placeholders = ", ".join(["%s"] * len(fields))
            for start in range(0, len(values[doctype]), 250):
                batch = values[doctype][start:start + 250]
                native_sql(f"INSERT INTO {temporary} ({columns}) VALUES " + ",".join([f"({placeholders})"] * len(batch)),
                           tuple(value for row in batch for value in row))

    samples = []
    try:
        for traced in (False, False, False, True):  # Memory tracing slows Python, so it has its own run.
            statements = Counter()

            def count_sql(query, *args, **kwargs):
                statement = str(query)
                for original, temporary in replacements.items():
                    statement = statement.replace(original, temporary)
                statements[statement.split(None, 1)[0].upper()] += 1
                return native_sql(statement, *args, **kwargs)

            if traced:
                tracemalloc.start()
            started = time.perf_counter()
            try:
                with patch.object(frappe.db, "sql", count_sql):
                    result = get_payment_projection(COMPANY, supplier=HOUSE)
                elapsed = time.perf_counter() - started
                peak = tracemalloc.get_traced_memory()[1] if traced else None
            finally:
                if traced:
                    tracemalloc.stop()

            orders, rows, invoices, references = scale
            require(all(result["rights"].values()), "The benchmark must exercise all payment categories")
            expected = {"committed": str(rows * 1000), "payable": str(invoices * 1000 - references * 10)}
            require(all(result["lines"][key] == value for key, value in expected.items()), f"Benchmark figures diverged: {result['lines']}")
            require(result["paid"] == str(references * 10) and not result["unresolved"], "Benchmark movements did not reconcile")
            samples.append({"memory_traced": traced, "seconds": round(elapsed, 3), "peak_python_bytes": peak, "sql_statements": dict(statements),
                            "displayed_entries": len(result["entries"]), "entry_count": result["entry_count"], "totals": expected})
    finally:
        for table in replacements.values():
            frappe.db._cursor.execute(f"DROP TEMPORARY TABLE IF EXISTS {table}")
        frappe.db.rollback()
    return samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    admit()
    connect()
    report = {"site": SITE, "workloads": {}}
    try:
        require(not frappe.conf.led_release_enabled, "Disable release before measurement")
        initial = counts()
        for name, size in SIZES.items():
            frappe.set_user(email("chief_accountant"))
            report["workloads"][name] = {"sizes": size, "samples": measure(size)}
            args.report.write_text(json.dumps(report, indent=2) + "\n")
        frappe.set_user("Administrator")
        require(counts() == initial, "A persistent source changed during measurement")
        report["persistent_sources_unchanged"] = True
        args.report.write_text(json.dumps(report, indent=2) + "\n")
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__ == "__main__":
    main()
