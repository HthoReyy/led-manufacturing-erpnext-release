"""Dedicated disposable-site AC03/04/10/11 coordinator and permission checks.

Run from Bench/sites with the implementation PYTHONPATH and -B. Operations
are ordered. A failed operation retains its own JSON, never reruns setup or
resets any site. The real Frappe outer request alone commits coverage.
"""
from contextlib import contextmanager
import fcntl
import json
from pathlib import Path
import sys
import threading
import time
from unittest.mock import patch

import frappe
import pymysql

from led_planning.services import release_control as control, release_sources as sources
from led_planning.tests.feature003_isolation import assert_isolated_site
from led_planning.tests.feature003_native import ensure_personas

SITE = "led-f003-fault17.localhost"
COMPANY = "LED Manufacturing Demo"
WH = "Finished Goods - LMD"
PLANNER = "led.f003.planner@example.invalid"
MANAGER = "led.f003.manager@example.invalid"
ROLE = "LED Production Planner"
RUN = "LED MRP Run"
CLAIM = "LED Replenishment Claim"
MR = "Material Request"
AUTH = "LED Operational Release"
TABLES = (MR, MR+" Item", CLAIM, "LED MTS Allocation", RUN, AUTH)
report = {"cases": []}


def request(actor=PLANNER, *, commit=False):
    assert sources.current() is None
    if commit:
        frappe.db.commit()
    else:
        frappe.db.rollback()
    frappe.db.close()
    frappe.connect(set_admin_as_user=False)
    frappe.set_user(actor)


@contextmanager
def independent():
    cfg = frappe.conf
    db = pymysql.connect(host=cfg.db_host, port=int(cfg.db_port or 3306),
        user=cfg.db_user or cfg.db_name, password=cfg.db_password, database=cfg.db_name)
    try:
        with db.cursor() as q:
            q.execute("SELECT DATABASE(), CONNECTION_ID()")
            name, number = q.fetchone()
            assert name == report["database"] and number != frappe.db.sql("SELECT CONNECTION_ID()")[0][0]
            yield q
    finally:
        db.close()


def snapshot():
    with independent() as q:
        rows = {}
        for kind in TABLES:
            q.execute(f"SELECT * FROM `tab{kind}` ORDER BY name")
            rows[kind] = {"count": q.rowcount, "digest": sources.digest(q.fetchall())}
        return rows


def grants():
    with independent() as q:
        q.execute("SELECT * FROM `tabCustom DocPerm` ORDER BY name")
        perms = sources.digest(q.fetchall())
        q.execute("SELECT parent,role FROM `tabHas Role` WHERE parenttype='User' ORDER BY parent,role")
        roles = sources.digest(q.fetchall())
        q.execute("SELECT * FROM `tabUser Permission` ORDER BY name")
        return dict(custom=perms, user_roles=roles, restrictions=sources.digest(q.fetchall()))


def record(name, **details):
    report["cases"].append(dict(name=name, status="pass", **details))
    print(name, flush=True)


def doc():
    return frappe.get_doc(RUN, report["run"])


def post(method="create_recommendation_draft", **params):
    from frappe.handler import execute_cmd
    from werkzeug.test import EnvironBuilder
    from werkzeug.wrappers import Request
    args = dict(recommendation_index=0, expected_release_revision=1)
    if method == "create_recommendation_draft":
        args["warehouse"] = WH
    args.update(params)
    frappe.local.request = Request(EnvironBuilder(method="POST", path="/api/method").get_environ())
    frappe.local.response = frappe._dict(docs=[])
    frappe.local.form_dict = frappe._dict(dt=RUN, dn=report["run"], method=method, args=json.dumps(args))
    execute_cmd("frappe.handler.run_doc_method")
    return frappe.response.message


def issue(rows=(0, 1)):
    with sources.candidate_profile():
        return control.issue(doc(), list(rows), WH, 1)


@contextmanager
def coordinate():
    # MariaDB named locks are server-wide across disposable databases.
    # This mutex excludes only unrelated suites, never the test's two peers.
    with open("/tmp/f003-coordinator.lock", "a") as mutex:
        fcntl.flock(mutex, fcntl.LOCK_EX)
        yield


def setup():
    assert not frappe.db.count(AUTH) and not frappe.db.count(MR)
    ensure_personas()
    request()
    if not frappe.db.count(RUN):
        forecast, = frappe.get_all("LED Forecast Version", filters={"status": "Approved"}, pluck="name")
        inputs = {"warehouses": [WH], "mts": {"forecast_version": forecast,
            "items": ["LED-DOWNLIGHT-12W"], "fg_warehouse": WH, "stale_policy": "drop_past_targets",
            "default_policy": {"review_days": 1, "lead_days": 14, "order_multiple": 1,
                               "safety_stock": {"type": "fixed", "qty": 0}}}}
        run = frappe.get_doc({"doctype": RUN, "title": "F003 transactional acceptance",
            "mode": "ERPNext", "company": COMPANY, "as_of_date": frappe.utils.nowdate(),
            "horizon_days": 28, "input_json": json.dumps(inputs)})
        run.insert()
        result = run.execute_planning()
        assert len(result["recommendations"]) == 15
        request(MANAGER, commit=True)
    else:
        request(MANAGER)
    report["run"], = frappe.get_all(RUN, pluck="name")
    with coordinate(), sources.candidate_profile():
        activation = control.activate(report["run"], 0)
        assert activation["revision"] == 1
        request(MANAGER, commit=True)
    record("Planner calculation and manager activation", activation=activation)


def confirm():
    """Check independent committed state and re-attest current revision."""
    request(MANAGER)
    run = doc()
    assert run.owner == PLANNER and str(run.as_of_date) == frappe.utils.nowdate()
    initial = snapshot()
    assert not any(initial[k]["count"] for k in (MR, MR+" Item", CLAIM, "LED MTS Allocation"))
    assert frappe.db.count("User Permission", {"user": PLANNER}) == 0
    assert [r.role for r in frappe.get_doc("User", PLANNER).roles] == [ROLE]
    approvals = json.loads(run.review_json)
    assert len(approvals) == 15 and all(v["status"] == "Approved" and v["release_revision"] == 1
        and v["history"][-1]["user"] == MANAGER for v in approvals.values())
    with sources.candidate_profile():
        state = control.activate(run.name, 1)
    request(commit=True)
    assert state["existing"] and state["revision"] == 1 and snapshot() == initial
    record("Existing manager revision 1 revalidated under current source pin",
        activation=state, planner=run.owner, reviewed=15)


def review():
    request(MANAGER)
    run = doc()
    indexes = list(range(15))
    with sources.candidate_profile():
        control.review(run, indexes, "Approved", 1,
            lambda: [run._review_recommendation_legacy(index, "Approved") for index in indexes])
    request(commit=True)
    approvals = json.loads(doc().review_json)
    assert len(approvals) == 15 and all(v["status"] == "Approved" and v["release_revision"] == 1
        and v["history"][-1]["user"] == MANAGER for v in approvals.values())
    record("Fifteen manager approvals bound to revision 1")


def blocked(name, call, expected=frappe.PermissionError):
    baseline = snapshot()
    actor = frappe.session.user
    try:
        with sources.candidate_profile():
            call()
    except expected as ex:
        reason = type(ex).__name__
        if name == "Direct POST cannot use a stale revision":
            assert "no current operational authority" in str(ex), str(ex)
        if expected is frappe.ValidationError:
            assert not isinstance(ex, sources.ReleaseUnavailable), str(ex)
    else:
        raise AssertionError(f"Unexpected authorization: {name}")
    request()
    assert snapshot() == baseline, name
    record(name, actor=actor, error=reason, independent_snapshot_unchanged=True)


def restriction(kind, allowed, denied):
    request("Administrator")
    perm = frappe.get_doc({"doctype": "User Permission", "user": PLANNER, "allow": kind,
        "for_value": allowed, "hide_descendants": 1, "apply_to_all_doctypes": 1})
    perm.insert()
    request(commit=True)
    try:
        assert not frappe.has_permission(kind, ptype="read", doc=denied)
        blocked(f"Only {allowed} permitted, {kind} {denied} denied", post)
        if kind == MR:
            assert not frappe.has_permission(AUTH, ptype="read", doc=COMPANY)
            assert COMPANY not in frappe.get_list(AUTH, pluck="name")
            record("Hidden native link excluded from control read and list")
            from frappe.client import get
            blocked("MRP Run form with hidden Draft denied", lambda: get(RUN, report["run"]))
            assert report["run"] not in frappe.get_list(RUN, pluck="name")
            record("MRP Run list excludes hidden Draft")
            # History-only edge. Deliberately use one rolled-back fixture
            # to ensure other Draft entries cannot cause the denial.
            request("Administrator")
            reviews = json.loads(doc().review_json)
            link = next(event for row in reviews.values() for event in row["history"]
                if event.get("doctype") == MR and event.get("name") == denied)
            frappe.db.set_value(RUN, report["run"], "review_json", json.dumps({"0": {"history": [link]}}))
            frappe.set_user(PLANNER)
            assert report["run"] not in frappe.get_list(RUN, pluck="name")
            blocked("MRP Run with hidden historical reference alone denied in list and form",
                lambda: get(RUN, report["run"]))
    finally:
        request("Administrator")
        frappe.delete_doc("User Permission", perm.name)
        request(commit=True)


@contextmanager
def revoke(kind, right="read", *, cold=True):
    """Temporarily subtract one approved permission. Restore only its prior value."""
    request("Administrator")
    key, = frappe.get_all("Custom DocPerm", filters={"role": ROLE, "parent": kind, "permlevel": 0}, pluck="name")
    assert right in ("read", "create")
    assert frappe.db.get_value("Custom DocPerm", key, right) == 1
    def toggle(old, new):
        with independent() as q:
            q.execute(f"UPDATE `tabCustom DocPerm` SET `{right}`=%s WHERE name=%s AND `{right}`=%s", (new, key, old))
            assert q.rowcount == 1
            q.connection.commit()
    def refresh():
        frappe.clear_cache(doctype=kind)
        frappe.clear_cache(user=PLANNER)
        request(commit=True)
    refresh()
    assert frappe.has_permission(kind, ptype=right)
    toggle(1, 0)
    try:
        if cold:
            refresh()
            assert not frappe.has_permission(kind, ptype=right)
        yield
    finally:
        request("Administrator")
        toggle(0, 1)
        refresh()
        assert frappe.has_permission(kind, ptype=right)


def permissions():
    request()
    blocked("Planner cannot approve own operational run", lambda: post("review_recommendation", decision="Approved"))
    request(MANAGER)
    assert not frappe.has_permission(MR, ptype="create")
    blocked("Reviewer cannot issue a new MR", post)
    blocked("Low-level storage requires a private proof", lambda: doc()._store_recommendation_draft({}, "0", {}, WH),
            sources.ReleaseUnavailable)
    restriction("Warehouse", frappe.db.get_value("Warehouse", {"company": COMPANY,
        "is_group": 0, "disabled": 0, "name": ["!=", WH]}), WH)
    restriction("Item", "LED-DOWNLIGHT-9W", "LED-DOWNLIGHT-12W")
    for kind, right in (("Company", "read"), ("LED Forecast Version", "read"), (MR, "create")):
        with revoke(kind, right):
            blocked(f"Revoked {kind} {right} after review", post)
    role_revocation()


def stale():
    with revoke("BOM"):
        blocked("Revoked BOM read after review", post)
    request()
    blocked("Direct POST cannot use a stale revision", lambda: post(expected_release_revision=9), frappe.ValidationError)
    with revoke(MR, "create", cold=False):
        entered = []
        original = sources.refresh_authorization
        def observe():
            entered.append("acquired")
            original()
        assert frappe.has_permission(MR, ptype="create"), "Expected warm preflight permission"
        with patch.object(sources, "refresh_authorization", observe):
            blocked("Old RR and cached Create permission cannot authorize issuance after fencing", post)
        assert entered == ["acquired"]
    request("Administrator")


def role_revocation():
    request("Administrator")
    user = frappe.get_doc("User", PLANNER)
    assert [r.role for r in user.roles] == [ROLE]
    user.remove_roles(ROLE)
    request(commit=True)
    try:
        assert ROLE not in frappe.get_roles()
        blocked("Planner role revoked after review", post)
    finally:
        request("Administrator")
        frappe.get_doc("User", PLANNER).add_roles(ROLE)
        request(commit=True)
        assert ROLE in frappe.get_roles()


def main():
    if not __debug__:
        raise RuntimeError("Test assertions must be enabled")
    steps = sys.argv[1:]
    assert steps
    frappe.init(SITE, sites_path=".")
    frappe.connect()
    try:
        identity = assert_isolated_site()
        assert identity["site"] == SITE and frappe.conf.led_release_enabled is False
        out = Path("../verification/f003-finish/fault17") / (steps[0] + "-" + str(time.time_ns()) + ".json")
        report.update(site=SITE, database=identity["database"], steps=steps,
            profile_enabled=False, source=sources.source_digest(), schema=sources.schema_digest(frappe.db),
            runtime=sources.runtime_digest(), manifest=sources.manifest_digest())
        if "setup" not in steps:
            report["run"] = frappe.db.get_value(AUTH, COMPANY, "active_run")
            assert report["run"]
        report.update(initial=snapshot(), initial_grants=grants())
        try:
            for step in steps:
                assert step in ("setup", "confirm", "review", "permissions", "stale", "deadlock", "timeout", "faults", "batch", "retry", "duplicate", "ownership", "lifecycle")
                started = time.monotonic()
                if step in {"confirm", "review", "stale", "deadlock", "timeout", "faults", "batch", "duplicate"}:
                    with coordinate():
                        globals()[step]()
                else:
                    globals()[step]()
                report.setdefault("step_seconds_including_suite_mutex", {})[step] = time.monotonic() - started
            report.update(counts={"pass": len(report["cases"]), "fail": 0, "error": 0, "skip": 0})
        except BaseException as ex:
            report.update(error=type(ex).__name__, failed_step=step, counts={"pass": len(report["cases"]),
                "fail": int(isinstance(ex, AssertionError)), "error": int(not isinstance(ex, AssertionError)), "skip": 0})
            raise
        finally:
            frappe.db.rollback()
            report.update(final=snapshot(), final_grants=grants(), final_source=sources.source_digest())
            out.write_text(json.dumps(report, default=str, indent=2))
            print(out, flush=True)
            if "setup" not in steps:
                assert report["initial_grants"] == report["final_grants"]
    finally:
        frappe.db.rollback()
        frappe.destroy()


def lockset():
    from hashlib import sha256
    from led_planning.services.replenishment import _hash
    keys = [_hash({"purchase_workflow": COMPANY}), *control._lock_keys(doc())]
    return ["led-release:" + sha256(COMPANY.encode()).hexdigest()[:48], *["led:"+k[:60] for k in keys]]


def check_locks(names, owner=None):
    with independent() as q:
        for name in names:
            q.execute("SELECT IS_USED_LOCK(%s)", name)
            assert q.fetchone()[0] == owner, (name, owner)
    if not owner:
        assert sources.current() is None and not getattr(frappe.local, "led_replenishment_locks", None)
        assert not getattr(frappe.local, "led_release_used_transaction", False)


def conflict(cycle):
    """Observe real InnoDB timeout/deadlock within the issuing coordinator."""
    request("Administrator")
    baseline = snapshot()
    locks = lockset()
    writer = frappe.local.db
    sql = writer.sql
    writer_id, old_wait = sql("SELECT CONNECTION_ID(),@@innodb_lock_wait_timeout")[0]
    sync = threading.Barrier(2, timeout=25)
    peer = {}
    hit = []
    def observed(query, *args, **kwargs):
        if "FROM `tabCompany` FORCE INDEX" in str(query):
            check_locks(locks, writer_id)
            hit.append(True)
            sync.wait()  # writer now holds tabBOM, counterpart owns tabCompany
        return sql(query, *args, **kwargs)

    with independent() as q:
        q.execute("SELECT CONNECTION_ID()")
        peer["session"] = q.fetchone()[0]
        if cycle:
            # Ensure the release worker is the cheap deadlock victim.
            q.execute("SELECT name FROM `tabDocField` FOR UPDATE")
            peer["other_rows_held"] = len(q.fetchall())
        q.execute("SELECT name FROM `tabCompany` WHERE name=%s FOR UPDATE", COMPANY)
        assert q.fetchone()
        def contend():
            try:
                sync.wait()
                if cycle:
                    q.execute("SELECT name FROM `tabBOM` ORDER BY name LIMIT 1 FOR UPDATE")
                    assert q.fetchone()
                peer["ok"] = True
            except Exception as ex:
                peer["error"] = type(ex).__name__
        worker = threading.Thread(target=contend)
        worker.start()
        started = time.monotonic()
        try:
            with patch.object(writer, "sql", observed):
                issue()
        except (frappe.QueryDeadlockError if cycle else frappe.QueryTimeoutError) as error:
            code = error.__cause__.args[0]
            assert code == (1213 if cycle else 1205)
        else:
            raise AssertionError("Conflict missing")
        finally:
            worker.join(25)
            assert not worker.is_alive() and peer.get("ok") and hit == [True], peer
    elapsed = time.monotonic() - started
    assert frappe.local.db is writer
    assert sql("SELECT @@innodb_lock_wait_timeout")[0][0] == old_wait
    check_locks(locks)
    assert snapshot() == baseline
    record("Real coordinator conflict and complete rollback", code=code, writer=writer_id,
           peer=peer, lock_count=len(locks), duration=elapsed, restored_wait=old_wait)
    request("Administrator")
    retried = issue()
    assert len(retried) == 2 and len({row["name"] for row in retried}) == 2
    check_locks(locks, frappe.db.sql("SELECT CONNECTION_ID()")[0][0])
    assert snapshot() == baseline, "uncommitted cross-key retry escaped"
    frappe.db.rollback()
    check_locks(locks)
    assert snapshot() == baseline
    record("Same cross-key retry issued exactly two Drafts, outer rollback retained zero",
        conflict=code, locks_released=len(locks), names=[row["name"] for row in retried])


def deadlock():
    conflict(True)


def timeout():
    conflict(False)


def faults():
    from led_planning.services import stock_quantity
    from frappe.model.document import Document
    request("Administrator")
    baseline = snapshot()
    assert baseline[MR]["count"] == baseline[CLAIM]["count"] == 0
    names = lockset()

    class Injected(Exception):
        pass

    def fail_at(event, kind, name, replacement):
        request("Administrator")
        started = time.monotonic()
        try:
            with patch.object(kind, name, replacement):
                issue()
        except Injected as ex:
            assert str(ex) == event
        else:
            raise AssertionError(event)
        check_locks(names)
        assert snapshot() == baseline
        record(event, rollback_verified=True, lock_count=len(names), seconds=time.monotonic()-started)

    insert = Document.insert
    def fail_insert(d, *args, **kwargs):
        if d.doctype == MR:
            assert frappe.db.count(CLAIM) == 1
            raise Injected("native creation after Claim insert")
        return insert(d, *args, **kwargs)
    fail_at("native creation after Claim insert", Document, "insert", fail_insert)

    verify = stock_quantity.verify_request
    def after_native(d, *args, **kwargs):
        verify(d, *args, **kwargs)
        assert frappe.db.exists(MR, d.name) and frappe.db.count(CLAIM) == 1
        assert not frappe.db.get_value(CLAIM, {}, "native_name")
        raise Injected("persisted MR before Claim linkage")
    fail_at("persisted MR before Claim linkage", stock_quantity, "verify_request", after_native)

    run_class = type(doc())
    def before_review(d):
        assert frappe.db.get_value(CLAIM, {}, "native_name") and frappe.db.count(MR) == 1
        raise Injected("Claim linkage before saved review")
    fail_at("Claim linkage before saved review", run_class, "_save_internal", before_review)

    store = run_class._store_recommendation_draft
    def later_row(d, *args, **kwargs):
        proof = sources.current()
        if proof.stage:
            assert len(proof.stage) == 1 and proof.writer is frappe.local.db and proof.reader_used
            entry, = proof.stage
            assert frappe.db.get_value(CLAIM, entry["claim"], "native_name") == entry["material_request"]
            assert json.loads(doc().review_json)["0"]["draft"] == entry["material_request"]
            assert snapshot() == baseline
            try:
                issue([2])
            except sources.ReleaseUnavailable as ex:
                assert "Nested" in str(ex)
            else:
                raise AssertionError("Nested release accepted")
            raise Injected("second row sees staged first row, nested release refused")
        return store(d, *args, **kwargs)
    fail_at("second row sees staged first row, nested release refused", run_class, "_store_recommendation_draft", later_row)

    save = control._save
    def after_manifest(d):
        save(d)
        assert len(json.loads(frappe.db.get_value(AUTH, COMPANY, "issued_manifest_json"))) == 2
        assert snapshot() == baseline
        raise Injected("failure after saved manifest")
    fail_at("failure after saved manifest", control, "_save", after_manifest)

    request()
    first = issue([0])
    assert not first[0]["existing"] and snapshot() == baseline
    try:
        issue([1])
    except sources.ReleaseUnavailable as ex:
        assert "fresh request" in str(ex)
    else:
        raise AssertionError("Second creating invocation in one transaction accepted")
    check_locks(names, frappe.db.sql("SELECT CONNECTION_ID()")[0][0])
    assert frappe.db.count(MR) == 1 and snapshot() == baseline
    frappe.db.commit()
    check_locks(names)
    committed = snapshot()
    assert committed[MR]["count"] == committed[CLAIM]["count"] == 1
    record("First committed row survives rejected second invocation, locks released", lock_count=len(names))
    batch()


def batch():
    request()
    names = lockset()
    committed = snapshot()
    assert committed[MR]["count"] == committed[CLAIM]["count"] == 1
    entries = json.loads(frappe.db.get_value(AUTH, COMPANY, "issued_manifest_json"))
    entry, = entries
    assert entry["recommendation_index"] == 0
    rows = issue(range(15))
    assert rows[0]["existing"] and rows[0]["name"] == entry["material_request"]
    assert not any(row["existing"] for row in rows[1:])
    assert snapshot() == committed
    frappe.db.commit()
    check_locks(names)
    after = snapshot()
    for kind in (MR, MR+" Item", CLAIM):
        assert after[kind]["count"] == 15
    record("Committed mixed batch reuses first and creates fourteen distinct rows", lock_count=len(names))


def manifest():
    entries = json.loads(frappe.db.get_value(AUTH, COMPANY, "issued_manifest_json"))
    assert len(entries) == 15
    for field in ("material_request", "material_request_item", "claim", "obligation_key", "recommendation_index"):
        assert len(set(e[field] for e in entries)) == 15
    return sorted(entries, key=lambda e: e["recommendation_index"])


def retry():
    request()
    initial = snapshot()
    entries = manifest()
    assert not control.status(COMPANY)["available"]
    rows = control.issue(doc(), list(reversed(range(15))), WH, 1)
    assert all(row["existing"] for row in rows)
    assert [row["name"] for row in rows] == [e["material_request"] for e in entries]
    request(MANAGER, commit=True)
    assert not frappe.has_permission(MR, ptype="create")
    row = post()
    assert row["existing"] and row["name"] == entries[0]["material_request"]
    request(commit=True)
    assert snapshot() == initial
    record("Lost response, exact Planner retry and reviewer POST without MR Create", entries=entries)
    blocked("Mismatched retry revision", lambda: post(expected_release_revision=2), frappe.ValidationError)
    restriction(MR, entries[1]["material_request"], entries[0]["material_request"])
    for kind in (MR, "LED Forecast Version", CLAIM, "Item"):
        with revoke(kind):
            blocked(f"Revoked {kind} Read between issuance and exact POST retry", post)


def duplicate():
    """One run/index with two valid native Drafts and two active Claims."""
    request("Administrator")
    entries = json.loads(frappe.db.get_value(AUTH, COMPANY, "issued_manifest_json"))
    if not entries:
        issue([0])
        entries = json.loads(frappe.db.get_value(AUTH, COMPANY, "issued_manifest_json"))
    original, = [row for row in entries if row["recommendation_index"] == 0]
    native = frappe.get_doc(MR, original["material_request"])
    claim = frappe.get_doc(CLAIM, original["claim"])
    other_mr = frappe.copy_doc(native)
    other_mr.insert()
    other_mr.reload()
    assert other_mr.name != native.name and other_mr.items[0].name != native.items[0].name
    other = frappe.copy_doc(claim)
    other.identity_key = sources.digest({"fault": "second native owner"})
    other.native_name = other_mr.name
    other.insert()
    other.reload()
    assert claim.name != other.name and claim.base_key == other.base_key
    assert claim.source_run == other.source_run and claim.recommendation_index == other.recommendation_index
    assert frappe.db.count(CLAIM, {"source_run": report["run"], "recommendation_index": 0, "state": "Active"}) == 2
    from led_planning.services.replenishment import _native_is_live
    assert _native_is_live(other) and _native_is_live(claim)
    report["duplicate_fixture"] = {"run": claim.source_run, "index": claim.recommendation_index,
        "claims": [claim.name, other.name], "native": [native.name, other_mr.name],
        "staged_only": True, "active": 2, "same_base": True, "both_native_live": True}
    def call():
        result = post()
        report["duplicate_fixture"]["unexpected_response"] = result
    blocked("Two active Claims and distinct canonical MRs for a single run/index", call,
            frappe.ValidationError)


def ownership():
    """Rollback-only corruption fixtures without amending real release history."""
    request("Administrator")
    entries = manifest()
    first = entries[0]
    name = first["material_request"]
    claim_name = first["claim"]
    for case in ("missing claim", "foreign claim", "multiple claims", "extra owner",
                 "substituted claim", "missing bound manifest", "foreign child", "missing child",
                 "duplicate child", "changed date", "changed quantity", "changed stock unit",
                 "changed conversion", "changed Company", "changed item"):
        request("Administrator")
        claim = frappe.get_doc(CLAIM, claim_name)
        child = first["material_request_item"]
        if case == "missing claim":
            claim.db_set("state", "Cancelled")
        elif case == "foreign claim":
            claim.db_set("recommendation_index", 1)
        elif case in ("multiple claims", "extra owner", "substituted claim"):
            other = frappe.copy_doc(claim)
            other.identity_key = sources.digest({"fault": case})
            if case == "extra owner":
                other.recommendation_index = 1
            if case == "substituted claim":
                claim.db_set("state", "Superseded")
            other.insert()
            assert other.name != claim_name
        elif case == "missing bound manifest":
            frappe.db.set_value(AUTH, COMPANY, "issued_manifest_json", json.dumps(entries[1:]))
        elif case == "foreign child":
            changed = [dict(first, material_request_item=entries[1]["material_request_item"]), *entries[1:]]
            frappe.db.set_value(AUTH, COMPANY, "issued_manifest_json", json.dumps(changed))
        elif case == "missing child":
            frappe.db.delete(MR+" Item", {"name": child})
            assert not frappe.db.exists(MR+" Item", child)
        elif case == "changed Company":
            frappe.db.set_value(MR, name, "company", "Foreign disposable Company")
        elif case in ("changed conversion", "changed stock unit", "changed item"):
            field, value = {"changed conversion": ("conversion_factor", 10),
                "changed stock unit": ("stock_uom", "Box"), "changed item": ("item_code", "LED-DOWNLIGHT-9W")}[case]
            frappe.db.set_value(MR+" Item", child, field, value)
        else:
            native = frappe.get_doc(MR, name)
            item = native.items[0]
            if case == "duplicate child":
                # Native validation refuses a second identical line. Exercise
                # the separate legacy corruption guard in a rollback-only
                # fixture, preserving native validation and site settings.
                duplicate_line = frappe.copy_doc(item)
                duplicate_line.parent = native.name
                duplicate_line.parenttype, duplicate_line.parentfield = MR, "items"
                duplicate_line.idx = 2
                duplicate_line.docstatus = native.docstatus
                duplicate_line.db_insert()
                assert duplicate_line.name != child
            elif case == "changed date":
                native.schedule_date = item.schedule_date = frappe.utils.add_days(item.schedule_date, 1)
            else:
                item.qty += 1
            if case != "duplicate child":
                native.save()
            native.reload()
            if case == "duplicate child":
                assert len(native.items) == 2 and all(row.item_code == item.item_code for row in native.items)
            elif case == "changed date":
                assert str(native.items[0].schedule_date) != str(claim.requirement_date)
            else:
                assert native.items[0].qty != claim.covered_qty
        blocked(case, post, frappe.ValidationError)


def lifecycle():
    request("Administrator")
    entry = manifest()[0]
    name = entry["material_request"]
    for case in ("submitted", "cancelled", "one successor", "multiple successors", "cycle"):
        request("Administrator")
        native = frappe.get_doc(MR, name)
        native.submit()
        if case != "submitted":
            native.cancel()
            assert native.docstatus == 2
        if case in ("one successor", "multiple successors", "cycle"):
            amendment = frappe.copy_doc(native)
            amendment.amended_from = name
            amendment.insert()
            assert amendment.name != name and amendment.amended_from == name
            if case == "multiple successors":
                # Corrupt lifecycle metadata only in this rolled-back fixture.
                second = frappe.copy_doc(native)
                second.amended_from = None
                second.insert()
                second.db_set("amended_from", name)
                assert frappe.db.count(MR, {"amended_from": name}) == 2
            if case == "cycle":
                native.db_set("amended_from", amendment.name)
                assert frappe.db.get_value(MR, name, "amended_from") == amendment.name
        blocked(case + " cannot cause automatic replacement or reuse", post, frappe.ValidationError)


if __name__ == "__main__":
    main()
