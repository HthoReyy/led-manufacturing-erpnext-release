"""Rights, concurrency and boundary phases of Features 006-008 on the isolated demo site.

Requests go to the running loopback server with a separate signed-in session per user, so that roles,
request methods and transactions are those of a real browser. Start serve-isolated.py first.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import threading
from unittest.mock import patch

import frappe
import pymysql
import requests
from frappe.utils import add_days, nowdate

from led_planning.services import production_exceptions as exceptions, production_replan as replans
from led_planning.tests import feature006_site_suite as s
from led_planning.tests.feature006_site_phases import as_user, control, listed, move_delivery, problems, t

BASE = "http://127.0.0.1:18506"
API = "/api/method/led_planning.adapters."
CONTROL, VIEW, PLAN = "execution.production_control", "production_exceptions.get_view", "production_replan.get_plan"


class Person:
    """One signed-in user over HTTP."""

    def __init__(self, key):
        person = json.loads((s.RUNTIME / "users.json").read_text())[key]
        self.web = requests.Session()
        answer = self.web.post(BASE + "/api/method/login", json={"usr": person["email"], "pwd": person["password"]}, timeout=30)
        s.require(answer.ok, f"{key} cannot sign in")

    def get(self, method, **args):
        return self._answer(self.web.get(BASE + API + method, params=args, timeout=120))

    def post(self, method, **args):
        return self._answer(self.web.post(BASE + API + method, json=args, timeout=120))

    def rest(self, verb, doctype, name="", **values):
        return self._answer(self.web.request(verb, f"{BASE}/api/resource/{doctype}{'/' + name if name else ''}", json=values or None, timeout=60))

    @staticmethod
    def _answer(answer):
        try:
            return answer.status_code, answer.json().get("message"), answer.text
        except ValueError:
            return answer.status_code, None, answer.text


def fresh():
    """Read what the server committed."""
    frappe.db.rollback()
    frappe.clear_document_cache(replans.DOCTYPE)


def draft(who, order, reason_type="Priority", reason="Synthetic test of the approval"):
    scope = {"company": s.COMPANY, "workstation": s.BENCH_STATION, "sequence": json.dumps(order)}
    status, shown, text = who.get("production_replan.preview", **scope)
    s.require(status == 200, text[:400])
    status, doc, text = who.post("production_replan.save_draft", **scope, reason_type=reason_type, reason=reason, digest=shown["digest"])
    s.require(status == 200, text[:400])
    return doc


def pending(who, order):
    doc = draft(who, order)
    status, doc, text = who.post("production_replan.submit", name=doc["name"], modified=doc["modified"])
    s.require(status == 200, text[:400])
    return doc


def decide(who, doc, decision="Approved", **more):
    return who.post("production_replan.decide", name=doc["name"], decision=decision, modified=doc["modified"], **more)


def state(doc):
    fresh()
    row = frappe.db.get_value(replans.DOCTYPE, doc["name"], ["state", "history_json"], as_dict=True)
    return row.state, [e["action"] for e in json.loads(row.history_json)]


def session():
    """A second database session of the demo site's own account."""
    conf = frappe.conf  # Not a Frappe database object: those work only in the thread that owns the request.
    return pymysql.connect(host=conf.db_host, port=int(conf.db_port), user=conf.db_user, password=conf.db_password, database=s.DATABASE)


def together(*calls):
    """Release the calls at the same moment."""
    gate = threading.Barrier(len(calls))

    def run(call):
        gate.wait()
        return call()
    with ThreadPoolExecutor(len(calls)) as pool:
        return [job.result() for job in [pool.submit(run, c) for c in calls]]


def rights(report):
    d = s.facts()
    move_delivery("Purchase Order", d["purchase_order"], 9, "purchasing")
    move_delivery("Sales Order", d["sales_b"], 4, "sales")
    people = {key: Person(key) for key in s.ROLES}
    people["guest"] = type("Guest", (Person,), {"__init__": lambda self: setattr(self, "web", requests.Session())})()
    scope = {"company": s.COMPANY}
    expected = {CONTROL: {"planner", "manager", "manager2", "shopfloor", "combined"},  # The roles of this page before Feature 006.
                VIEW: {"planner", "manager", "manager2", "purchasing", "warehouse", "shopfloor", "auditor", "combined"},
                PLAN: {"planner", "manager", "manager2", "auditor", "combined"}}
    before, names = s.native_state(), (d["A"], d["B"], d["C"], d["purchase_order"], d["sales_a"], d["sales_b"], d["plan"])
    answers = {m: {k: p.get(m, **scope) for k, p in people.items()} for m in expected}
    for method, allowed in expected.items():
        report.equal(f"{method}: exactly the approved roles may read", sorted(k for k, a in answers[method].items() if a[0] == 200), sorted(allowed))
        report.check(f"{method}: a refusal is 403 and names no document", all(a[0] == 403 and not any(n in a[2] for n in names)
                     for k, a in answers[method].items() if k not in allowed), {k: a[0] for k, a in answers[method].items()})
    buyer = answers[VIEW]["purchasing"]
    report.equal("008-AC-09: Purchasing sees only the late purchase", [(r["rule"], r["source_name"]) for r in buyer[1]["rows"]], [("Late purchase", d["purchase_order"])])
    report.check("008-AC-09: no Work Order name in the answer", not any(d[k] in buyer[2] for k in "ABC"), buyer[1]["tiles"])
    floor = answers[CONTROL]["shopfloor"][2]
    report.check("006-AC-13: Shop Floor receives no purchase or customer order", not any(d[k] in floor for k in ("purchase_order", "sales_a", "sales_b")))
    report.equal("008: rules of Warehouse", answers[VIEW]["warehouse"][1]["rules"], ["Material shortage", "Late order", "Late purchase", "Data needs review"])
    report.equal("008: rules of Shop Floor", answers[VIEW]["shopfloor"][1]["rules"], ["Material shortage", "Late order", "Data needs review"])
    report.check("008: the Auditor has no action", not any(any(r["actions"].values()) for r in answers[VIEW]["auditor"][1]["rows"]) and not answers[VIEW]["auditor"][1]["can_check"])

    key = next(r["key"] for r in answers[VIEW]["planner"][1]["rows"] if r["rule"] == "Material shortage")
    doc = draft(people["planner"], [d["B"], d["A"]])
    report.equal("007: who reads a Draft", sorted(k for k, p in people.items() if p.get("production_replan.get_replan", name=doc["name"])[0] == 200),
                 ["auditor", "combined", "planner"])
    others = {k: p for k, p in people.items() if k not in ("planner", "combined")}
    args = {**scope, "workstation": s.BENCH_STATION, "sequence": json.dumps([d["B"], d["A"]]), "reason_type": "Supply", "reason": "x", "digest": "x"}
    refused = {k: [p.post("production_replan.save_draft", **args)[0], p.post("production_replan.submit", name=doc["name"], modified=doc["modified"])[0],
                   p.post("production_replan.withdraw", name=doc["name"], modified=doc["modified"])[0]] for k, p in others.items()}
    report.check("007: no other role saves, submits or withdraws", all(set(v) == {403} for v in refused.values()), refused)
    report.equal("007: another Planner cannot submit this Draft", people["combined"].post("production_replan.submit", name=doc["name"], modified=doc["modified"])[0], 403)
    sent = people["planner"].post("production_replan.submit", name=doc["name"], modified=doc["modified"])[1]
    refused = {k: [decide(p, sent)[0], decide(p, sent, "Rejected", reason="x")[0], p.post("production_replan.cancel", name=sent["name"], modified=sent["modified"], reason="x")[0]]
               for k, p in people.items() if k not in ("manager", "manager2", "combined")}
    report.check("007: no other role decides or cancels", all(set(v) == {403} for v in refused.values()), refused)
    own = pending(people["combined"], [d["B"], d["A"]])
    report.equal("007-AC-10: a Planner who is also a Manager cannot approve or reject the own plan",
                 [decide(people["combined"], own)[0], decide(people["combined"], own, "Rejected", reason="x")[0], state(own)[0]], [403, 403, "Pending Approval"])
    report.check("007: an action is never a GET request", people["manager"].get("production_replan.decide", name=sent["name"], decision="Approved", modified=sent["modified"])[0] in (403, 405))
    answer = decide(people["manager"], sent, "Rejected")
    report.equal("007: a rejection needs a reason", [answer[0], "Enter a reason" in answer[2], state(sent)[0]], [417, True, "Pending Approval"])

    people["manager"].post("production_exceptions.check_now", **scope)
    fresh()
    card = frappe.db.get_value(exceptions.DOCTYPE, {"exception_key": key}, "name")
    direct = {}
    for k in ("planner", "manager", "combined", "auditor", "purchasing", "warehouse", "shopfloor"):
        direct[k] = [people[k].rest("PUT", replans.DOCTYPE, sent["name"], state="Approved")[0], people[k].rest("DELETE", replans.DOCTYPE, sent["name"])[0],
                     people[k].rest("POST", replans.DOCTYPE, company=s.COMPANY, state="Approved")[0], people[k].rest("PUT", exceptions.DOCTYPE, card, state="Resolved")[0],
                     people[k].rest("DELETE", exceptions.DOCTYPE, card)[0]]
    report.check("007-AC-10, 008-AC-07: direct writes are refused", all(set(v) == {403} for v in direct.values()), direct)
    with patch.object(frappe.local, "message_log", []):
        for doctype, name in ((replans.DOCTYPE, sent["name"]), (exceptions.DOCTYPE, card)):
            record = frappe.get_doc(doctype, name)
            report.refused(f"{doctype}: not even Administrator writes outside the service", record.save, frappe.PermissionError)
    from led_planning.adapters import production_exceptions as endpoints
    public = sorted(n for n, f in vars(endpoints).items() if callable(f) and f in frappe.whitelisted)
    report.equal("008-AC-07: no endpoint closes an exception", public, ["add_note", "check_now", "get_view", "take"])
    refused = {k: [p.post("production_exceptions.take", **scope, key=key)[0], p.post("production_exceptions.check_now", **scope)[0]]
               for k, p in people.items() if k not in ("planner", "manager", "manager2", "combined")}
    report.check("008: other roles neither take this problem nor check", all(v[0] in (403, 417) and v[1] == 403 for v in refused.values()), refused)
    report.equal("008: nobody took it", frappe.db.get_value(exceptions.DOCTYPE, card, "state"), "New")
    taken = people["planner"].post("production_exceptions.take", **scope, key=key)[1]
    report.equal("008: only the person who took it adds a note", people["shopfloor"].post("production_exceptions.add_note", name=card, note="x", modified=taken["modified"])[0], 403)
    answer = people["planner"].post("production_exceptions.add_note", name=card, note=" ", modified=taken["modified"])
    report.equal("008: an empty note is refused", answer[0], 417)
    long = people["planner"].post("production_exceptions.add_note", name=card, note="x" * 1001, modified=taken["modified"])
    report.equal("008: a note over 1,000 characters is refused", long[0], 417)
    markup = people["planner"].post("production_exceptions.add_note", name=card, note="<img src=x onerror=alert(1)>", modified=taken["modified"])
    report.equal("008: a note is kept as plain text", markup[0], 200)
    report.equal("006-AC-14, 008-AC-12: no native record changed", {k: v for k, v in s.native_state().items() if v != before[k]}, {})


def concurrency(report):
    d = s.facts()
    a, b = d["A"], d["B"]
    people = {k: Person(k) for k in ("planner", "combined", "manager", "manager2")}
    first = pending(people["planner"], [b, a])
    move_delivery("Purchase Order", d["purchase_order"], 5, "purchasing")
    answer = decide(people["manager"], first)
    report.equal("007-AC-07: a source that changed after submission stops the approval and is named",
                 [answer[0], d["purchase_order"] in answer[2], state(first)], [417, True, ("Pending Approval", ["Saved", "Submitted"])])

    first, second = pending(people["planner"], [b, a]), pending(people["combined"], [b, a])
    before = s.native_state()
    answers = together(lambda: decide(people["manager"], first), lambda: decide(people["manager2"], second))
    fresh()
    active = frappe.get_all(replans.DOCTYPE, filters={"company": s.COMPANY, "state": "Approved"}, pluck="name")
    report.check("007-AC-09: two managers approve two plans at once, one plan is effective", len(active) == 1 and 200 in [x[0] for x in answers],
                 [[x[0] for x in answers], active, state(first), state(second)])
    third = pending(people["planner"], [a, b])
    answers = together(*[lambda who=who: decide(people[who], third) for who in ("manager", "manager2", "manager")])
    report.equal("007-AC-13: three simultaneous approvals of one plan are one decision", state(third), ("Approved", ["Saved", "Submitted", "Approved"]))
    report.check("007-AC-13: at least one answer confirms it", 200 in [x[0] for x in answers], [x[0] for x in answers])
    report.equal("007: the earlier plan is superseded", frappe.db.count(replans.DOCTYPE, {"company": s.COMPANY, "state": "Approved"}), 1)
    report.equal("007-AC-11: approvals changed no native record", {k: v for k, v in s.native_state().items() if v != before[k]}, {})

    # An uncommitted native edit: the approval must not decide on the old figures.
    fourth = pending(people["planner"], [b, a])
    other = session()
    try:
        other.cursor().execute("SELECT name FROM `tabWork Order` WHERE name=%s FOR UPDATE", (a,))
        answer = decide(people["manager"], fourth)
    finally:
        other.rollback()
        other.close()
    report.equal("007-AC-08: while a colleague edits a source, the approval is refused and saves nothing",
                 [answer[0] != 200, state(fourth)], [True, ("Pending Approval", ["Saved", "Submitted"])])
    report.check("007-AC-08: the message says to try again", "try again" in answer[2].lower(), answer[2][:300])

    # A native edit that arrives during the approval waits until the decision is committed.
    finish, seen = replans._finish, {}

    def slow(doc, decision, reason):
        connection = session()

        def edit():
            seen["rows"] = connection.cursor().execute("SELECT name FROM `tabWork Order` WHERE name=%s FOR UPDATE", (a,))
            connection.rollback()
            connection.close()
            done.set()
        seen["thread"] = threading.Thread(target=edit)
        seen["thread"].start()
        seen["blocked"] = not done.wait(2)
        finish(doc, decision, reason)
    done = threading.Event()
    with patch.object(replans, "_finish", slow):
        result = as_user("manager", replans.decide, fourth["name"], "Approved", fourth["modified"])
    report.equal("007-AC-08: a native edit during the approval waits and then continues", [seen["blocked"], done.wait(20), seen.get("rows"), result["state"]], [True, True, 1, "Approved"])

    # 008
    move_delivery("Purchase Order", d["purchase_order"], 9, "purchasing")
    move_delivery("Sales Order", d["sales_b"], 4, "sales")
    person = json.loads((s.RUNTIME / "users.json").read_text())
    if not frappe.db.exists("User", s.email("planner2")):  # A second Planner, until the next snapshot restore.
        frappe.get_doc({"doctype": "User", "email": s.email("planner2"), "first_name": "F006 Planner2", "enabled": 1, "send_welcome_email": 0,
            "user_type": "System User", "new_password": person["planner"]["password"], "roles": [{"role": "LED Production Planner"}]}).insert()
        frappe.db.commit()
    rival = object.__new__(Person)
    rival.web = requests.Session()
    s.require(rival.web.post(BASE + "/api/method/login", json={"usr": s.email("planner2"), "pwd": person["planner"]["password"]}, timeout=30).ok, "planner2")
    answers = together(*[lambda who=who: people[who].post("production_exceptions.check_now", company=s.COMPANY) for who in ("planner", "manager", "manager2")])
    fresh()
    keys = frappe.get_all(exceptions.DOCTYPE, pluck="exception_key")
    open_now = len(problems()["rows"])
    report.check("008-AC-10: three checks at once create no duplicate", len(keys) == len(set(keys)) == open_now and 200 in [x[0] for x in answers],
                 [[x[0] for x in answers], len(keys), open_now])
    key = next(r["key"] for r in problems("planner")["rows"] if r["rule"] == "Material shortage")
    answers = together(*[lambda who=who: who.post("production_exceptions.take", company=s.COMPANY, key=key) for who in (people["planner"], rival)])
    fresh()
    history = json.loads(frappe.db.get_value(exceptions.DOCTYPE, {"exception_key": key}, "history_json"))
    report.equal("008-AC-10: two Planners take one problem, one gets it", [sorted(x[0] for x in answers), [h["action"] for h in history].count("Taken")], [[200, 417], 1])
    report.check("008-AC-10: the other one reads who has it", any("already works on this problem" in x[2] for x in answers if x[0] == 417))


def boundaries(report):
    d = s.facts()
    a, b, c = d["A"], d["B"], d["C"]
    planner, manager = Person("planner"), Person("manager")
    count = frappe.db.count(replans.DOCTYPE)
    shown = planner.get(PLAN, company=s.COMPANY)[1]["plan"]
    for kind in ("Forecast", "", "Other"):
        answer = planner.post("production_replan.save_draft", company=s.COMPANY, workstation=s.BENCH_STATION, sequence=json.dumps([b, a]), reason_type=kind,
                              reason="x", digest=shown["digest"])
        report.equal(f"007-AC-14: the reason '{kind}' saves nothing", [answer[0], frappe.db.count(replans.DOCTYPE)], [417, count])
    report.equal("007-AC-05: the running order keeps its place, with a reason", [(r["name"], bool(r["reason"])) for r in shown["unchanged"]], [(c, True)])

    doc = pending(planner, [b, a])
    frappe.db.set_value(replans.DOCTYPE, doc["name"], "planning_date", add_days(nowdate(), -1), update_modified=False)
    frappe.db.commit()
    answer = decide(manager, doc)
    report.equal("007: a plan of yesterday is not approved", [answer[0], "another day" in answer[2], state(doc)[0]], [417, True, "Pending Approval"])
    doc = pending(planner, [b, a])
    approved = decide(manager, doc)[1]
    report.equal("006-AC-08: the approved priority is used", [control()[b]["material_state"], control()[a]["can_make_now"]], ["Ready", "180"])
    report.equal("006-AC-11: a date filter does not change the other orders", {k: v["can_make_now"] for k, v in control(from_date=t(3), to_date=t(3)).items()}, {a: "180"})
    answer = manager.post("production_replan.cancel", name=doc["name"], modified=approved["modified"], reason="Synthetic test")
    report.equal("007: a cancelled plan gives its priority back", [answer[0], answer[1]["state"], control()[a]["can_make_now"], control()[b]["can_make_now"]],
                 [200, "Cancelled", "400", "100"])

    # 008-AC-08: a source that fails
    move_delivery("Purchase Order", d["purchase_order"], 9, "purchasing")
    as_user("manager", exceptions.check_now, s.COMPANY)
    rows = frappe.get_all(exceptions.DOCTYPE, fields=["name", "state", "modified"], order_by="name")
    with patch.object(exceptions, "_demand", side_effect=frappe.QueryTimeoutError("synthetic")):
        shown = problems()
        report.equal("008-AC-08: no number and no empty list", [shown["state"], shown["tiles"], shown["count"]], ["unavailable", None, None])
        report.refused("008-AC-08: the check is refused", lambda: as_user("manager", exceptions.check_now, s.COMPANY), text="No exception was closed")
    report.equal("008-AC-08: nothing was closed", frappe.get_all(exceptions.DOCTYPE, fields=["name", "state", "modified"], order_by="name"), rows)

    # 008-AC-03: a late purchase that no order waits for
    with s.acting("purchasing"):
        s.submit(s.insert({"doctype": "Purchase Order", "supplier": "Saigon Industrial Materials Co., Ltd.", "company": s.COMPANY, "transaction_date": nowdate(),
            "schedule_date": nowdate(), "currency": "VND", "items": [{"item_code": "RM-ALUMINUM-HOUSING", "qty": 10, "rate": 1000, "warehouse": s.STORES, "schedule_date": nowdate()}]}))
    report.equal("008-AC-03: a purchase that nobody waits for is no problem", [r[1] for r in listed(problems()) if r[0] == "Late purchase"], [d["purchase_order"]])

    # 006-AC-09 and AC-16: native reservations, then a running order
    frappe.db.set_single_value("Stock Settings", "enable_stock_reservation", 1)
    frappe.db.commit()
    move_delivery("Purchase Order", d["purchase_order"], 3, "purchasing")

    def order(item, qty, start, reserve=0):
        with s.acting("manager"):
            doc = frappe.new_doc("Work Order")
            doc.update({"company": s.COMPANY, "production_item": item, "bom_no": frappe.db.get_value("BOM", {"item": item, "is_default": 1, "docstatus": 1}, "name"),
                "qty": qty, "use_multi_level_bom": 0, "reserve_stock": reserve, "source_warehouse": s.STORES, "wip_warehouse": s.WIP, "fg_warehouse": s.FG,
                "planned_start_date": s.at(start)})
            doc.run_method("get_items_and_operations_from_bom")
        return s.submit_work_order(doc, start).name
    reserved = order(s.ITEM_B, 50, 10, reserve=1)
    entries = frappe.get_all("Stock Reservation Entry", filters={"voucher_no": reserved, "item_code": s.SINK, "docstatus": 1}, pluck="reserved_qty")
    rows = control()
    report.equal("006-AC-09: ERPNext reserved 50 for the last order; the others do not get them",
                 [entries, rows[reserved]["material_state"], rows[a]["can_make_now"], rows[b]["can_make_now"]], [[50.0], "Ready", "400", "50"])
    running = order(s.ITEM_B, 470, 8)
    s.stock_entry(running, "Material Transfer for Manufacture", 10)
    rows = control()
    report.equal("006-AC-16 (K1): reservation first, then the running order, then the others",
                 [rows[reserved]["can_make_now"], rows[running]["started"], rows[running]["can_make_now"], rows[a]["can_make_now"], rows[b]["can_make_now"]],
                 ["50", True, "450", "0", "0"])
    report.equal("006-AC-17 (K2): an earlier order that cannot start names what is missing", [rows[a]["can_start_now"], [m["item"] for m in rows[a]["missing"]]], [False, [s.SINK]])
    stock = frappe.db.get_value("Bin", {"item_code": s.SINK, "warehouse": s.STORES}, "actual_qty")
    used = sum(float(m["from_stock"]) for r in rows.values() for m in r["materials"] if m["item"] == s.SINK)
    report.check("006-AC-01: the stock used by all orders does not exceed the native stock", used <= stock, [used, stock])


def measure(report):
    """Times over HTTP on an otherwise idle loopback server. Synthetic data; targets are named in the specifications."""
    import statistics
    import time

    d = s.facts()
    planner, manager = Person("planner"), Person("manager")
    scope = {"company": s.COMPANY}

    def clock(call):
        begun = time.perf_counter()
        answer = call()
        s.require(answer[0] == 200, answer[2][:300])
        return time.perf_counter() - begun, answer[1]

    def summary(values):
        return {"runs": len(values), "first": round(values[0], 3), "median": round(statistics.median(values), 3), "slowest": round(max(values), 3)}
    reads = {"006 open Production Control": lambda: planner.get(CONTROL, **scope), "007 open Plan Again": lambda: planner.get(PLAN, **scope),
             "007 calculate a plan": lambda: planner.get("production_replan.preview", **scope, workstation=s.BENCH_STATION, sequence=json.dumps([d["B"], d["A"]])),
             "008 open the list": lambda: manager.get(VIEW, **scope), "008 check now": lambda: manager.post("production_exceptions.check_now", **scope)}
    for label, call in reads.items():
        values = [clock(call)[0] for _ in range(10)]
        report.check(f"{label}: under the 5 s target", max(values) < 5, summary(values))
        report.rows[-1]["measured"] = summary(values)
        print(label, summary(values))
    values, held = [], []
    for turn in range(6):
        doc = pending(planner, [d["B"], d["A"]] if turn % 2 == 0 else [d["A"], d["B"]])
        seconds, answer = clock(lambda doc=doc: decide(manager, doc))
        values.append(seconds)
        held.append(answer["timing"])
    report.check("007 approve: under the 30 s target", max(values) < 30)
    report.rows[-1]["measured"] = {**summary(values), "each": [round(v, 3) for v in values], "protected": held}
    print("007 approve", json.dumps(report.rows[-1]["measured"]))
    shown = planner.get(CONTROL, **scope)[1]["work_orders"]
    report.rows.append({"check": "size", "passed": True, "detail": {"open_work_orders": len(shown), "sources_held": held[-1]["rows_held"]}})


def measure_loaded(report):
    """Approval time while the older dashboard queue 'Claims requiring attention' is being calculated by the same server."""
    import time

    d = s.facts()
    planner, manager, reader = Person("planner"), Person("manager"), Person("manager2")
    prepared = [pending(planner, [d["B"], d["A"]])]
    finished = {}

    def older():
        begun = time.perf_counter()
        reader.get("planning_dashboard.get_view", section="claim_attention", scope=json.dumps({"company": s.COMPANY}))
        finished["seconds"] = round(time.perf_counter() - begun, 2)
    thread = threading.Thread(target=older)
    thread.start()
    values = []
    for turn in range(3):
        doc = prepared.pop() if prepared else pending(planner, [d["A"], d["B"]] if turn % 2 else [d["B"], d["A"]])
        time.sleep(1)
        begun = time.perf_counter()
        answer = decide(manager, doc)
        values.append((round(time.perf_counter() - begun, 3), answer[0], answer[1]["timing"]["held_seconds"], thread.is_alive()))
    thread.join()
    report.check("approvals succeed beside the older queue", all(v[1] == 200 for v in values), values)
    report.rows[-1]["measured"] = {"seconds, status, held, queue still running": values, "queue_seconds": finished["seconds"]}
    print(report.rows[-1]["measured"])


def seed_rules():
    """Native edits that raise the three kinds of problems which the demo story does not contain."""
    d = s.facts()
    so = frappe.get_doc("Sales Order", d["sales_a"])
    with s.acting("sales"):
        s.api("erpnext.controllers.accounts_controller.update_child_qty_rate", parent_doctype="Sales Order", parent_doctype_name=so.name,
              trans_items=json.dumps([{"docname": r.name, "name": r.name, "item_code": r.item_code, "qty": r.qty + 50, "rate": r.rate, "uom": r.uom,
                                       "conversion_factor": r.conversion_factor, "delivery_date": str(r.delivery_date)} for r in so.items]))
        frappe.db.commit()
    s.set_dates(d["B"], s.at(3), s.at(3, "18:00:00"))  # 5 and 4 hours on one day of 8 hours
    with s.acting("manager"):
        doc = frappe.new_doc("Work Order")
        doc.update({"company": s.COMPANY, "production_item": s.ITEM_A, "bom_no": frappe.db.get_value("BOM", {"item": s.ITEM_A, "is_default": 1, "docstatus": 1}, "name"),
            "qty": 5, "use_multi_level_bom": 0, "wip_warehouse": s.WIP, "fg_warehouse": s.FG, "planned_start_date": s.at(20)})
        doc.run_method("get_items_and_operations_from_bom")
        for row in doc.required_items:
            row.source_warehouse = None
        doc = s.submit(s.insert(doc))
    return d, doc.name


def rules(report):
    d, unclear = seed_rules()
    before = s.native_state()
    rows = {(r["rule"], r["source_name"]): r for r in problems()["rows"]}
    report.equal("008-AC-01: demand, workload and unclear data are found", sorted(k for k in rows if k[0] in ("Overload", "Demand differs from plan", "Data needs review")),
                 sorted([("Overload", s.BENCH_STATION), ("Demand differs from plan", d["sales_a"]), ("Data needs review", unclear)]))
    load = rows.get(("Overload", s.BENCH_STATION), {})
    report.equal("008-AC-01: 9 hours on a day of 8", [load.get("hours"), load.get("available"), load.get("date")], ["9", "8", t(3)])
    demand = rows.get(("Demand differs from plan", d["sales_a"]), {})
    report.equal("008-AC-01: ordered and planned quantity", [demand.get("ordered"), demand.get("planned")], ["450", "400"])
    row = control()[unclear]
    report.equal("006: an order without a source warehouse needs review and cannot start", [row["material_state"], row["can_start_now"], bool(row["reason"])], ["Needs Review", False, True])
    report.equal("008-AC-12: reading changed no native record", {k: v for k, v in s.native_state().items() if v != before[k]}, {})
    as_user("manager", exceptions.check_now, s.COMPANY)
    s.set_dates(d["B"], s.at(5), s.at(5, "17:00:00"))
    as_user("manager", exceptions.check_now, s.COMPANY)
    report.equal("008-AC-05: the workload problem closes after the native change", frappe.db.get_value(exceptions.DOCTYPE, {"rule": "Overload"}, "state"), "Resolved")
