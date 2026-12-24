"""Measure the payment projection with many suppliers and many proposals linked to native documents.

Run from the attested site's sites directory with the Feature 005 app on PYTHONPATH, with nothing else running.
One genuine chain (proposal, claims, requests, orders, receipts, invoices, payments) is read from the site and
copied under new names into tables that exist only on this connection. Native tables are never written.
"""
import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import re
import time
import tracemalloc
from unittest.mock import patch

import frappe
from frappe.utils import now_datetime

from led_planning.adapters.procurement_planning import get_payment_projection, list_proposals
from led_planning.services import procurement_proposal as service
from led_planning.tests.feature005_site_suite import COMPANY, SITE, admit, connect, counts, email, require

SIZES = {"small": (10, 5), "medium": (100, 20), "limit": (350, 50)}  # proposals, suppliers; 350 chains stay just below 5,000 order rows
OVER = (500, 50)  # Above the approved order-row limit: refused, never a partial total
PARENTS = {"Material Request": ("Material Request Item",), "Purchase Order": ("Purchase Order Item", "Purchase Taxes and Charges", "Payment Schedule"),
           "Purchase Receipt": ("Purchase Receipt Item",), "Purchase Invoice": ("Purchase Invoice Item", "Payment Schedule"),
           "Payment Entry": ("Payment Entry Reference",)}


def chain(name):
    """Every stored row of one genuine chain, by document type."""
    def read(doctype, where, values):
        return frappe.db.sql(f"SELECT * FROM `tab{doctype}` WHERE {where}", values, as_dict=True)

    doc = frappe.get_doc(service.DOCTYPE, name)
    found = service.linkage(doc)
    require(found["orders"] and not found["errors"], f"{name} has no clear native order")
    orders = sorted({o["purchase_order"] for o in found["orders"]})
    receipts = sorted({r["receipt"] for o in found["orders"] for r in o["receipts"]})
    invoices = frappe.db.sql_list("SELECT DISTINCT parent FROM `tabPurchase Invoice Item` WHERE docstatus=1 AND purchase_order IN %s", (orders,))
    payments = frappe.db.sql_list("""SELECT DISTINCT parent FROM `tabPayment Entry Reference` WHERE docstatus=1 AND reference_name IN %s""", (orders + invoices,))
    rows = {service.DOCTYPE: read(service.DOCTYPE, "name=%s", (name,)), "Supplier": read("Supplier", "name=%s", (doc.supplier,)),
            "LED Replenishment Claim": read("LED Replenishment Claim", "native_name IN %s", (found["requests"],)),
            "Stock Ledger Entry": read("Stock Ledger Entry", "voucher_no IN %s", (receipts or [""],)),
            "Payment Ledger Entry": read("Payment Ledger Entry", "voucher_no IN %s", (invoices + payments or [""],))}
    for parent, names in (("Material Request", found["requests"]), ("Purchase Order", orders), ("Purchase Receipt", receipts),
                          ("Purchase Invoice", invoices), ("Payment Entry", payments)):
        rows[parent] = read(parent, "name IN %s", (names or [""],))
        for child in PARENTS[parent]:
            rows.setdefault(child, []).extend(read(child, "parenttype=%s AND parent IN %s", (parent, names or [""])))
    stated = rows[service.DOCTYPE][0]
    # All copies are in force and checked now, so that every one reaches the full calculation.
    stated.update({"state": "Approved", "closed_at": None, "freshness": "Current", "checked_at": now_datetime(), "root_proposal": None, "revision": 1})
    return rows


def copies(rows, proposals, suppliers):
    """The chain under new names; one supplier serves several copies."""
    supplier = rows["Supplier"][0]["name"]
    ids = {r["name"] for kind, found in rows.items() if kind != "Supplier" for r in found}
    ids |= {r[f] for r in rows["LED Replenishment Claim"] for f in ("base_key", "identity_key")}
    pattern = re.compile("|".join(re.escape(x) for x in sorted([*map(str, ids), supplier], key=len, reverse=True)))
    result = {kind: [] for kind in rows}
    for index in range(proposals):
        owner = f"F005W-{index % suppliers}"

        def rename(found):
            return owner if found.group(0) == supplier else f"{found.group(0)}#{index}"
        for kind, found in rows.items():
            if kind == "Supplier" and index >= suppliers:
                continue
            for row in found:
                result[kind].append([pattern.sub(rename, v) if isinstance(v, str) else v for v in row.values()])
    return result


def fill(table, columns, values):
    marks, names = "(" + ", ".join(["%s"] * len(columns)) + ")", ", ".join(f"`{c}`" for c in columns)
    size = 200
    for start in range(0, len(values), size):
        batch = values[start:start + size]
        frappe.db._cursor.execute(f"INSERT INTO {table} ({names}) VALUES " + ",".join([marks] * len(batch)), [v for row in batch for v in row])


def measure(rows, proposals, suppliers, over=False):
    data, native = copies(rows, proposals, suppliers), frappe.db.sql
    tables = {f"`tab{kind}`": f"`f005_linked_{i}`" for i, kind in enumerate(rows)}
    sent = Counter()

    def routed(query, *args, **kwargs):
        statement = str(query)
        for original, temporary in tables.items():
            statement = statement.replace(original, temporary)
        sent[statement.split(None, 1)[0].upper()] += 1
        return native(statement, *args, **kwargs)

    def run(call, traced=False):
        sent.clear()
        if traced:
            tracemalloc.start()
        started = time.perf_counter()
        try:
            value = call()
            return value, round(time.perf_counter() - started, 3), dict(sent), tracemalloc.get_traced_memory()[1] if traced else None
        finally:
            if traced:
                tracemalloc.stop()

    try:
        for original, temporary in tables.items():
            frappe.db._cursor.execute(f"CREATE TEMPORARY TABLE {temporary} LIKE {original}")
            kind = original[4:-1]
            if data[kind]:
                fill(temporary, list(rows[kind][0]), data[kind])
        with patch.object(frappe.db, "sql", routed):
            if over:
                started = time.perf_counter()
                try:
                    get_payment_projection(COMPANY)
                except frappe.ValidationError as error:
                    return {"proposals": proposals, "suppliers": suppliers, "refused": str(error), "seconds": round(time.perf_counter() - started, 3)}
                raise AssertionError("A scope above the limit returned figures")
            timed = [run(lambda: get_payment_projection(COMPANY)) for _ in range(2)]
            one = run(lambda: get_payment_projection(COMPANY, supplier="F005W-0"))
            page = run(lambda: list_proposals(COMPANY, size=50))
            _, _, _, peak = run(lambda: get_payment_projection(COMPANY), traced=True)
        shown = timed[0][0]
        return {"proposals": proposals, "suppliers": suppliers, "rows": {k: len(v) for k, v in data.items()},
                "seconds": [t[1] for t in timed], "sql": timed[0][2], "peak_python_bytes": peak,
                "one_supplier": {"seconds": one[1], "sql": one[2], "entries": one[0]["entry_count"]},
                "list_page": {"seconds": page[1], "sql": page[2], "total": page[0]["total"]},
                "response_bytes": len(frappe.as_json(shown)), "entry_count": shown["entry_count"], "complete": shown["complete"],
                "lines": shown["lines"], "totals": shown["totals"], "paid": shown["paid"],
                "review": len(shown["review"]), "unresolved": len(shown["unresolved"])}
    finally:
        for temporary in tables.values():
            frappe.db._cursor.execute(f"DROP TEMPORARY TABLE IF EXISTS {temporary}")
        frappe.db.rollback()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposal", required=True, help="A proposal with native orders, read only")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--sizes", nargs="*", default=list(SIZES))
    args = parser.parse_args()
    admit()
    connect()
    report = {"site": SITE, "template": args.proposal, "workloads": {}}
    try:
        require(not frappe.conf.led_release_enabled, "Disable release before measurement")
        initial, rows = counts(), chain(args.proposal)
        frappe.set_user(email("combined_finance"))
        single = report["single"] = measure(rows, 1, 1)
        for size in args.sizes:
            found = report["workloads"][size] = measure(rows, *SIZES[size])
            args.report.write_text(json.dumps(report, indent=2) + "\n")
            print(size, {k: found[k] for k in ("proposals", "seconds", "sql", "peak_python_bytes", "one_supplier", "list_page", "review")}, flush=True)
            for key in ("lines", "totals"):
                for name, value in single[key].items():
                    require((value is None) == (found[key][name] is None) and (value is None or Decimal(found[key][name]) == Decimal(value) * found["proposals"]),
                            f"{size}: {key}.{name} is {found[key][name]}, expected {value} x {found['proposals']}")
            require(Decimal(found["paid"]) == Decimal(single["paid"]) * found["proposals"] and found["complete"] == single["complete"], f"{size}: paid")
        report["over_limit"] = measure(rows, *OVER, over=True)
        require("No partial total is shown" in report["over_limit"]["refused"], "Unexpected refusal")
        print("over limit", report["over_limit"], flush=True)
        frappe.set_user("Administrator")
        require(counts() == initial, "A persistent source changed during measurement")
        report["persistent_sources_unchanged"] = report["totals_complete"] = True
        args.report.write_text(json.dumps(report, indent=2) + "\n")
    finally:
        frappe.db.rollback()
        frappe.destroy()


if __name__ == "__main__":
    main()
