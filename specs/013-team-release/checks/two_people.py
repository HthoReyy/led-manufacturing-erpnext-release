"""NFR-003 as people meet it: a manager and a buyer press the same button at the same moment, in the browser's way (HTTP, signed in).

    python specs/013-team-release/checks/two_people.py [URL] [PASSWORD]

It approves the draft plan and creates its orders. Restore the demo data afterwards: `demo_site.py restore demo`.
Without PASSWORD it reads users.json of the demo site on this Bench.
"""
import json
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

URL = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:18511"
PASSWORDS = None if len(sys.argv) > 2 else json.loads((Path(__file__).resolve().parents[4] / "verification/plan010-runtime/users.json").read_text())
PEOPLE = {"Purchase Order": ("quanly@led.example", "muahang@led.example", "create_purchase_orders"), "Work Order": ("quanly@led.example", "kehoach@led.example", "create_work_orders")}


def sign_in(user):
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
    opener.addheaders = [("Accept", "application/json")]
    opener.open(f"{URL}/api/method/login", urllib.parse.urlencode({"usr": user, "pwd": sys.argv[2] if PASSWORDS is None else PASSWORDS[user]}).encode(), timeout=30).read()
    page = opener.open(f"{URL}/app", timeout=30).read().decode()
    token = page.split('csrf_token = "')[1].split('"')[0]

    def call(method, **values):
        request = urllib.request.Request(f"{URL}/api/method/led_planning.api.{method}", urllib.parse.urlencode(values).encode(), {"X-Frappe-CSRF-Token": token})
        try:
            return 200, json.loads(opener.open(request, timeout=60).read()).get("message")
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read() or b"{}").get("exception", "")[:160]
    return call


people = {user: sign_in(user) for pair in PEOPLE.values() for user in pair[:2]}
manager = people["quanly@led.example"]
plan = next(row for row in manager("plans")[1] if row["docstatus"] == 0)["name"]
print(plan, "approve", manager("approve", name=plan))
start, results = threading.Barrier(4), []


def press(doctype, user, method, call):
    start.wait(timeout=30)
    results.append((doctype, user, *call(method, name=plan)))


# Everybody signs in first, one after the other: Frappe may refuse two sign-ins of one person at the same moment.
threads = [threading.Thread(target=press, args=(doctype, user, method, sign_in(user))) for doctype, (*pair, method) in PEOPLE.items() for user in pair]
[thread.start() for thread in threads]
[thread.join() for thread in threads]
view = manager("view", name=plan)[1]
wanted = {"Purchase Order": {(m["supplier"], m["order_date"]) for m in view["materials"] if m["order_qty"]}, "Work Order": {lot["lot"] for lot in view["lots"]}}
linked = {"Purchase Order": view["purchase_orders"], "Work Order": view["work_orders"]}
failed = False
for doctype in PEOPLE:
    rows = [row for row in results if row[0] == doctype]
    made = [name for row in rows if row[2] == 200 for name in row[3]]
    right = len(made) == len(set(made)) == len(wanted[doctype]) == len(linked[doctype])
    failed |= not right
    print("OK" if right else "WRONG", doctype, "wanted", len(wanted[doctype]), "linked", len(linked[doctype]), "|",
          "; ".join(f"{user.split('@')[0]}: {status} {len(value) if isinstance(value, list) else value}" for _doctype, user, status, value in rows))
sys.exit(failed)
