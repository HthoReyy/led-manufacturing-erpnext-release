"""Read-only independent checks over actual race evidence and remaining fixture state."""
from statistics import median
import json
from led_planning.tests.feature003_writers import (
    KINDS, ORDERS, OUT, FG, RM, WH, PLANNER, attestation, inspect, load, request, write,
)
from led_planning.services import release_sources as sources
import frappe

# Native document loads and defaults observed outside planning, stock-unit,
# authority and role predicates. None can replace the canonical persisted proof.
ANCILLARY = {
    "tabAccounting Dimension": "No rows on the candidate site",
    "tabAssignment Rule": "No rows on the candidate site",
    "tabAutomation Flow": "No rows on the candidate site",
    "tabDocument Naming Rule": "No rows on the candidate site",
    "tabItem Price": "Rate lookup",
    "tabLetter Head": "Presentation default",
    "tabMilestone Tracker": "No rows on the candidate site",
    "tabNotification": "Messaging disabled in the harness",
    "tabPrice List": "Rate lookup",
    "tabPrice List Country": "Price list applicability for rate lookup",
    "tabCost Center": "Accounting default, separate from stock quantity and obligation",
    "tabRepost Allowed Types": "Accounting repost settings, no posting in Draft creation",
    "tabPurchase Invoice": "Last purchase rate fallback",
    "tabPurchase Invoice Item": "Last purchase rate fallback",
    "tabSeries": "Native document naming",
    "tabUser Email": "Loaded User child outside role predicates",
    "tabUser Social Login": "Loaded User child outside role predicates",
}


def measure(values):
    return {"min": min(values), "median": median(values), "max": max(values)}


def certify():
    """Compare like-for-like PyMySQL values on this isolated site only."""
    import hashlib
    import pymysql
    original = load("certified-copy")
    conf = frappe.conf
    source = pymysql.connect(host=conf.db_host, port=int(conf.db_port or 3306),
        user=conf.db_user or conf.db_name, password=conf.db_password, database=conf.db_name,
        cursorclass=pymysql.cursors.DictCursor)

    def digest(rows):
        data = json.dumps(sorted(rows, key=lambda r: r["name"]), sort_keys=True,
                          separators=(",", ":"), default=str)
        return {"rows": len(rows), "sha256": hashlib.sha256(data.encode()).hexdigest()}

    with source, source.cursor() as cursor:
        cursor.execute("SET SESSION TRANSACTION READ ONLY")
        source.begin()
        cursor.execute("SELECT DATABASE() db")
        assert cursor.fetchone()["db"] == original["target_database"] == conf.db_name

        def records(table, condition, params):
            cursor.execute("SELECT * FROM `" + table + "` WHERE " + condition, params)
            return cursor.fetchall()

        dataset = original["dataset"]
        ds, = records("tabLED Historical Demand Dataset", "name=%s", (dataset,))
        result = {"tabLED Historical Demand Dataset": digest([ds]),
            "tabLED Historical Day Evidence": digest(records("tabLED Historical Day Evidence",
                "dataset=%s", (dataset,))),
            "tabCustomer": digest(records("tabCustomer", "name=%s", (ds["synthetic_customer"],)))}
        orders = records("tabSales Order", "custom_led_demand_dataset_ref=%s", (dataset,))
        result["tabSales Order"] = digest(orders)
        for table in ("tabSales Order Item", "tabPayment Schedule"):
            result[table] = digest(records(table, "parenttype='Sales Order' AND parent IN %s",
                                           ([r["name"] for r in orders],)))
        source.rollback()
    assert result == original["table_counts_hashes"], result
    return result


def main():
    pin = attestation()
    assert not pin["enabled"] and pin == load("review-attested")["pin"]
    fixture = load("fixture")
    plan = load("plan")
    manifest = {*sources.TABLES, "tabSingles"}
    reader, writer = set(), set()
    rows, queries, statements = [], [], []
    last = None
    for kind in KINDS:
        for order in ORDERS:
            row = load(f"race-{kind}-{order}")
            rows.append(row)
            assert row["pin"] == pin and row["status"] == "pass"
            assert row["kind"] == kind and row["order"] == order
            assert row["actor"] == (PLANNER if kind == "permission" else "Administrator")
            assert row["native_fixture_restored"]
            sessions = [row["issuer_session"], row["worker_session"], row["before"]["session"],
                        row["after"]["session"], row["native_proof"]["observer_session"]]
            if order == "release-first":
                sessions.append(row["retry_session"])
                assert row["native_rolled_back"] and row["result"] == "committed"
                assert row["reader_verified"] and row["conflict"]
                statements.append(dict(kind=kind, conflict=row["conflict"],
                    operation=row.get("conflict_sql"), writer_seconds=row["worker_seconds"]))
            elif kind in ("unrelated", "uom"):
                assert row["result"] == "committed" and row["reader_verified"]
            else:
                assert row["result"] == "rejected" and row["before"]["review"] == row["after"]["review"]
            assert len(set(sessions)) == len(sessions)
            if last:
                for field in ("revision", "manifest", "review", "decision"):
                    assert row["before"][field] == last[field]
            last = row["after"]
            reader.update(row["sql_tables"]["reader"])
            writer.update(row["sql_tables"]["writer"])
            assert [scan["table"] for scan in row["metrics"]["scans"]] == sorted(manifest)
            assert row["metrics"]["rows_scanned"] <= sources.TOTAL_CAP
            assert max(scan["rows"] for scan in row["metrics"]["scans"]) <= sources.ROW_CAP
            assert row["metrics"]["aggregate_acquisition_seconds"] < sources.LOCK_SECONDS
            queries.append(row["metrics"]["rows_scanned"])
    assert not reader - manifest, reader - manifest
    assert not writer - manifest - ANCILLARY.keys(), writer - manifest - ANCILLARY.keys()
    assert {"tabGL Entry", "tabSales Invoice Item", "tabStock Reservation Entry", "tabSales Order",
            "tabBOM", "tabBOM Item", "tabItem", "tabBin", "tabPurchase Order Item"} <= reader
    assert len(rows) == 26 and len(last["manifest"]) == 15
    final = inspect(plan)
    for field in ("revision", "manifest", "review", "decision"):
        assert final[field] == last[field]
    with request() as observer:
        frappe.db.rollback()
        frappe.db.begin(read_only=True)
        certified = certify()
        settings = {name: frappe.db.count(name) for name in (
            "Automation Flow", "Server Script", "Assignment Rule", "Milestone Tracker",
            "Document Naming Rule", "Workflow", "Accounting Dimension", "Company Restriction")}
        assert not any(settings.values())
        assert frappe.db.count("Sales Order", {"custom_led_demand_dataset_ref": ["is", "set"]}) == 1066
        assert not frappe.db.count("Stock Reservation Entry", {"docstatus": 1})
        assert not frappe.db.count("LED MTS Allocation", {"state": "Active"})
        assert not frappe.db.count("User Permission", {"user": PLANNER})
        assert frappe.db.get_value("Item", FG, "default_bom") == fixture["original_bom"]
        assert frappe.db.get_value("UOM", "Nos", "must_be_whole_number") == 1
        assert not frappe.db.get_single_value("Stock Settings", "auto_indent")
        assert frappe.db.get_value("Bin", {"item_code": FG, "warehouse": WH}, "actual_qty") == 10
        assert not frappe.db.get_value("Bin", {"item_code": RM, "warehouse": WH}, "actual_qty")
        po = frappe.get_doc("Purchase Order", fixture["po"])
        assert po.docstatus == 1 and po.items[0].qty - po.items[0].received_qty == 8
        stored = frappe.get_doc("LED MRP Run", plan["run"])
        assert sources.digest(stored.review_json) == final["review"]
        assert len(json.loads(stored.review_json)) == 15
    results = dict(pin=pin, cases=len(rows), issuer_and_native_observer_sessions_distinct=True,
        manifest_continuity=True, exact_drafts=len(final["manifest"]), final_observer=observer,
        all_draft_claim_child_stock_units_exact=True, all_source_fixture_invariants_restored=True,
        session_counts="Each case checks distinct issue, native writer, initial, final, source observation and any retry",
        native_first_rejections=sum(row["result"] == "rejected" for row in rows),
        native_first_equivalent=["unrelated Item", "relaxed whole-unit rule on integral quantities"],
        release_first=statements, scans=len(manifest), scanned_rows=measure(queries),
        fence_seconds=measure([r["metrics"]["fence_acquisition_seconds"] for r in rows]),
        acquisition_seconds=measure([r["metrics"]["aggregate_acquisition_seconds"] for r in rows]),
        hold_seconds=measure([r["metrics"]["lock_hold_seconds"] for r in rows]),
        request_seconds=measure([r["request_seconds"] for r in rows]),
        reader_tables=sorted(reader), writer_tables=sorted(writer),
        reader_outside_manifest=sorted(reader-manifest),
        writer_ancillary={key: ANCILLARY[key] for key in sorted(writer-manifest)},
        config_rows=settings, certified=certified,
        limits="Quoted Frappe SQL table names observed on exercised paths only. Hold times include deterministic timeout barriers. No production SLA or arbitrary hooks tested.")
    print(json.dumps(results, indent=2))
    if not (OUT/"inventory.json").exists():
        write("inventory", results)


if __name__ == "__main__":
    main()

