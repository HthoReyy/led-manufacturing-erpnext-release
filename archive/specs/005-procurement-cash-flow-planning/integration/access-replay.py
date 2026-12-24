"""Native Frappe access paths to procurement proposals, over HTTP, as real users.

Start serve-isolated.py first. Usage: access-replay.py --report result.json
The Feature 005 page is not involved: every request uses a standard Frappe route that any signed-in user can call.
A check passes only when the response itself shows the expected value or refusal.
"""
import argparse
import json
from pathlib import Path
import re

import requests

BASE = "http://127.0.0.1:18505"
RUNTIME = Path("/workspace/development/lmd-bench/verification/f005-runtime-20261219")
DT = "LED Procurement Proposal"
PRICED = ("net_amount", "gross_amount", "currency", "pricing_json", "decision_json")
USERS = ("planner", "officer", "manager", "auditor", "restricted", "warehouse_limited", "outsider", "accounts", "accounts_manager")
NO_ACCESS = ("restricted", "warehouse_limited", "outsider", "accounts", "accounts_manager")


class Client:
    def __init__(self, key, person):
        self.key, self.http = key, requests.Session()
        answer = self.http.post(BASE + "/api/method/login", json={"usr": person["email"], "pwd": person["password"]})
        assert answer.ok, f"Login failed for {key}"
        found = re.search(r'csrf_token\s*=\s*"([0-9a-f]+)"', self.http.get(BASE + "/app").text)
        assert found, f"No request token for {key}"
        self.http.headers.update({"X-Frappe-CSRF-Token": found.group(1), "Accept": "application/json"})

    def get(self, path, **args):
        return self.http.get(BASE + path, params=packed(args), timeout=120)

    def post(self, path, **args):
        return self.http.post(BASE + path, data=packed(args), timeout=120)


def packed(args):
    return {k: json.dumps(v) if isinstance(v, (dict, list)) else v for k, v in args.items()}


def message(answer):
    try:
        return answer.json().get("message")
    except ValueError:
        return None


def rows(answer):
    """Row names of either list format."""
    value = message(answer)
    if not answer.ok or not value:
        return []
    if isinstance(value, dict):
        at = value["keys"].index("name") if "name" in value.get("keys", []) else 0
        return [r[at] for r in value.get("values", [])]
    return [r.get("name") if isinstance(r, dict) else r for r in value]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, required=True)
    report = parser.parse_args().report
    people = json.loads((RUNTIME / "users.json").read_text())
    users = {key: Client(key, people[key]) for key in USERS}
    results = []

    def check(user, route, expected, passed, answer=None, seen=None):
        results.append({"user": user, "route": route, "expected": expected, "passed": bool(passed),
                        "http": answer.status_code if answer is not None else None, "seen": seen})

    method = "/api/method/frappe."
    reader = users["auditor"]
    listed = message(reader.get(method + "client.get_list", doctype=DT, filters=[["net_amount", ">", 0]],
        fields=["name", "state", "net_amount", "gross_amount", "modified", "company", "item_code", "purchase_warehouse"],
        order_by="modified desc", limit_page_length=500))
    assert listed, "The site has no priced proposal to protect"
    final = next(r for r in listed if r["state"] not in ("Draft", "Submitted"))
    draft = next((r for r in listed if r["state"] == "Draft"), None)
    name, before = final["name"], message(reader.get(method + "client.get", doctype=DT, name=final["name"]))
    total = len(message(reader.get(method + "client.get_list", doctype=DT, fields=["name"], limit_page_length=0)))
    figures = {str(int(float(final[f]))) for f in ("net_amount", "gross_amount")}

    def leaks(answer):
        text = re.sub(r'"[a-z_]+"\s*:\s*\[\]', "", answer.text)  # An empty list under a field name shows nothing.
        return [f for f in PRICED[:2] + PRICED[3:] if re.search(rf'"{f}"\s*:\s*(?!null|""|0\b|0\.0)', text)] + \
               [f for f in figures if re.search(rf"(?<!\d){f}(?!\d)", re.sub(r"(?<=\d)[,.](?=\d{3}(?!\d))", "", text))]

    # Positive control: without it, an empty answer would look like protection.
    for key in ("officer", "manager", "auditor"):
        answer = users[key].get(method + "client.get", doctype=DT, name=name)
        check(key, "client.get", "priced values are readable", leaks(answer), answer)

    singles = {
        "client.get": lambda u: u.get(method + "client.get", doctype=DT, name=name),
        "client.get_value all priced": lambda u: u.get(method + "client.get_value", doctype=DT, filters={"name": name}, fieldname=list(PRICED)),
        "resource": lambda u: u.get(f"/api/resource/{DT}/{name}"),
        "resource v2": lambda u: u.get(f"/api/v2/document/{DT}/{name}"),
        "form getdoc": lambda u: u.get(method + "desk.form.load.getdoc", doctype=DT, name=name),
        "printview html": lambda u: u.get(method + "www.printview.get_html_and_style", doc=DT, name=name),
        "printview page": lambda u: u.get("/printview", doctype=DT, name=name, format="Standard"),
        "print pdf": lambda u: u.get(method + "utils.print_format.download_pdf", doctype=DT, name=name),
        "link search": lambda u: u.get(method + "desk.search.search_link", doctype=DT, txt="", page_length=50),
        "link fetch": lambda u: u.get(method + "client.validate_link_and_fetch", doctype=DT, docname=name, fields_to_fetch=list(PRICED)),
    }
    lists = {
        "client.get_list *": lambda u: u.get(method + "client.get_list", doctype=DT, fields=["*"], limit_page_length=0),
        "client.get_list priced": lambda u: u.get(method + "client.get_list", doctype=DT, fields=["name", *PRICED], limit_page_length=0),
        "resource list": lambda u: u.get(f"/api/resource/{DT}", fields=["name", "net_amount"], limit_page_length=0),
        "resource v2 list": lambda u: u.get(f"/api/v2/document/{DT}", fields=["name", "net_amount"], limit=500),
        "reportview.get": lambda u: u.post(method + "desk.reportview.get", doctype=DT, fields=["`tab%s`.`name`" % DT, "`tab%s`.`net_amount`" % DT], start=0, page_length=500),
        "reportview aggregate": lambda u: u.post(method + "desk.reportview.get", doctype=DT, fields=["sum(`tab%s`.`net_amount`) as total" % DT], group_by="`tab%s`.`item_code`" % DT, start=0, page_length=500),
        "reportview dict aggregate": lambda u: u.get(method + "client.get_list", doctype=DT, fields=[{"SUM": "net_amount", "as": "total"}], limit_page_length=0),
        "reportview stats": lambda u: u.get(method + "desk.reportview.get_stats", doctype=DT, stats=["net_amount", "currency"]),
        "group by count": lambda u: u.get(method + "desk.listview.get_group_by_count", doctype=DT, current_filters=[], field="net_amount"),
        "export csv": lambda u: u.post(method + "desk.reportview.export_query", doctype=DT, file_format_type="CSV", title=DT, fields=["`tab%s`.`name`" % DT, "`tab%s`.`net_amount`" % DT], start=0, page_length=500),
    }
    for key in ("planner", *NO_ACCESS):
        user = users[key]
        for route, call in {**singles, **lists}.items():
            answer = call(user)
            found = leaks(answer)
            blind = key not in NO_ACCESS or name not in re.sub(r"[^\n]*(?:not found|No permission|do not have|not permitted|Not Permitted)[^\n]*", "", answer.text) or not answer.ok
            check(key, route, "no priced value" + ("" if key == "planner" else " and no record"),
                  not found and blind and answer.status_code < 500, answer, found or None)

    # The planner may list proposals but must not learn an amount by asking about it.
    planner = users["planner"]
    probes = {
        "client.get_list filter": lambda low, f: planner.get(method + "client.get_list", doctype=DT, fields=["name"], filters=[[f, ">" if low else "<", 0]], limit_page_length=0),
        "client.get_list or_filter": lambda low, f: planner.get(method + "client.get_list", doctype=DT, fields=["name"], or_filters=[[f, ">" if low else "<", 0]], limit_page_length=0),
        "client.get_count": lambda low, f: planner.get(method + "client.get_count", doctype=DT, filters=[[f, ">" if low else "<", 0]]),
        "client.get_value": lambda low, f: planner.get(method + "client.get_value", doctype=DT, fieldname="name", filters=[[f, ">" if low else "<", 0]]),
        "client.get by filter": lambda low, f: planner.get(method + "client.get", doctype=DT, filters=[[f, ">" if low else "<", 0]]),
        "reportview.get filter": lambda low, f: planner.post(method + "desk.reportview.get", doctype=DT, fields=["`tab%s`.`name`" % DT], filters=[[DT, f, ">" if low else "<", 0]], start=0, page_length=500),
        "reportview.get_count": lambda low, f: planner.post(method + "desk.reportview.get_count", doctype=DT, fields=[], filters=[[DT, f, ">" if low else "<", 0]]),
        "export filter": lambda low, f: planner.post(method + "desk.reportview.export_query", doctype=DT, file_format_type="CSV", title=DT, fields=["`tab%s`.`name`" % DT], filters=[[DT, f, ">" if low else "<", 0]], start=0, page_length=500),
        "link search filter": lambda low, f: planner.get(method + "desk.search.search_link", doctype=DT, txt="", page_length=500, filters=[[f, ">" if low else "<", 0]]),
        "order by": lambda low, f: planner.get(method + "client.get_list", doctype=DT, fields=["name"], order_by=f + (" asc" if low else " desc"), limit_page_length=0),
        "reportview order by": lambda low, f: planner.post(method + "desk.reportview.get", doctype=DT, fields=["`tab%s`.`name`" % DT], order_by="`tab%s`.`%s` %s" % (DT, f, "asc" if low else "desc"), start=0, page_length=500),
        "resource filter": lambda low, f: planner.get(f"/api/resource/{DT}", filters=[[f, ">" if low else "<", 0]], limit_page_length=0),
    }
    for route, call in probes.items():
        for field in ("net_amount", "gross_amount"):
            high, low = call(True, field), call(False, field)
            same = high.ok and low.ok and rows(high) == rows(low) and message(high) == message(low)
            refused = not high.ok and not low.ok and max(high.status_code, low.status_code) < 500
            check("planner", f"{route}: {field}", "refused, or the same answer to opposite questions", refused or same, high,
                  {"opposite": low.status_code, "answers": [str(message(a))[:120] for a in (high, low)] if not (refused or same) else None})

    # Nobody writes a proposal through a native route, whatever the role.
    body = {"doctype": DT, "company": final["company"], "item_code": final["item_code"], "purchase_warehouse": final["purchase_warehouse"], "state": "Approved", "revision": 1}
    writes = {
        "client.insert": lambda u: u.post(method + "client.insert", doc=body),
        "client.insert_many": lambda u: u.post(method + "client.insert_many", docs=[body]),
        "resource create": lambda u: u.http.post(f"{BASE}/api/resource/{DT}", json=body),
        "client.set_value": lambda u: u.post(method + "client.set_value", doctype=DT, name=name, fieldname="order_qty", value=1),
        "client.save": lambda u: u.post(method + "client.save", doc={**(message(u.get(method + "client.get", doctype=DT, name=name)) or {"doctype": DT, "name": name}), "order_qty": 1}),
        "client.submit": lambda u: u.post(method + "client.submit", doc={"doctype": DT, "name": name}),
        "client.cancel": lambda u: u.post(method + "client.cancel", doctype=DT, name=name),
        "resource update": lambda u: u.http.put(f"{BASE}/api/resource/{DT}/{name}", json={"order_qty": 1}),
        "client.bulk_update": lambda u: u.post(method + "client.bulk_update", docs=[{"doctype": DT, "docname": name, "order_qty": 1}]),
        "list bulk edit": lambda u: u.post(method + "desk.doctype.bulk_update.bulk_update.submit_cancel_or_update_docs", doctype=DT, docnames=[name], action="update", data={"order_qty": 1}),
        "form savedocs": lambda u: u.post(method + "desk.form.save.savedocs", doc={**(message(u.get(method + "client.get", doctype=DT, name=name)) or {"doctype": DT, "name": name}), "order_qty": 1}, action="Save"),
        "client.delete": lambda u: u.post(method + "client.delete", doctype=DT, name=name),
        "list delete": lambda u: u.post(method + "desk.reportview.delete_items", doctype=DT, items=[name]),
        "resource delete": lambda u: u.http.delete(f"{BASE}/api/resource/{DT}/{name}"),
        "rename": lambda u: u.post(method + "client.rename_doc", doctype=DT, old_name=name, new_name=name + "-X"),
        "share": lambda u: u.post(method + "share.add", doctype=DT, name=name, user=people["accounts"]["email"], read=1),
        "assign": lambda u: u.post(method + "desk.form.assign_to.add", assign_to=[people["accounts"]["email"]], doctype=DT, name=name, description="x"),
        "import create": lambda u: u.post(method + "client.insert", doc={"doctype": "Data Import", "reference_doctype": DT, "import_type": "Insert New Records"}),
        "import template": lambda u: u.get(method + "core.doctype.data_import.data_import.download_template", doctype=DT, export_fields={DT: ["name", "net_amount"]}, export_records="all", file_type="CSV"),
        "attach file": lambda u: u.post(method + "client.attach_file", filename="x.txt", filedata="x", doctype=DT, docname=name, is_private=1),
    }
    for key in ("planner", "officer", "manager", "auditor", "outsider", "accounts"):
        for route, call in writes.items():
            answer = call(users[key])
            after = message(reader.get(method + "client.get", doctype=DT, name=name))
            quiet = after == before and len(message(reader.get(method + "client.get_list", doctype=DT, fields=["name"], limit_page_length=0))) == total
            shown = [] if key in ("officer", "manager", "auditor") else leaks(answer)
            text = re.sub(r"<[^>]+>", "", " ".join(re.findall(r'\\"message\\": \\"(.*?)\\"', answer.text)))[:200]
            # Frappe reports the list bulk edit and delete per record; the unchanged record is the proof there.
            refused = not answer.ok or (route in ("list bulk edit", "list delete", "client.bulk_update") and quiet)
            check(key, "write: " + route, "refused, proposal unchanged", refused and quiet and not shown and answer.status_code < 500, answer,
                  {"reason": text or None, "unchanged": quiet, "leak": shown or None})

    if draft:
        answer = users["manager"].get(method + "client.get", doctype=DT, name=draft["name"])
        check("manager", "client.get of a Draft", "hidden until submitted", not answer.ok, answer)
        seen = rows(users["manager"].get(method + "client.get_list", doctype=DT, fields=["name"], limit_page_length=0))
        check("manager", "client.get_list", "no Draft listed", seen and draft["name"] not in seen)

    shares = message(reader.get(method + "client.get_count", doctype="ToDo", filters={"reference_type": DT, "reference_name": name}))
    failed = [r for r in results if not r["passed"]]
    report.write_text(json.dumps({"proposal": name, "draft": draft and draft["name"], "proposals": total, "todo_rows": shares,
        "passed": len(results) - len(failed), "failed": len(failed), "checks": results}, indent=1))
    print(json.dumps({"passed": len(results) - len(failed), "failed": failed}, indent=1))
    return bool(failed)


if __name__ == "__main__":
    raise SystemExit(main())
