"""Production control: progress from Work Orders, disruptions, responses and maintenance dates."""
from collections import defaultdict
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from led_planning.engine import capacity
from led_planning.services import masters
from led_planning.services import plan as planning

DAY = timedelta(days=1)
FINISHED = ("Completed", "Stopped", "Closed")


class Shop:
    """What is still to make, seen from today.

    Every approved open plan of the company uses the same machines, so all their open lots are simulated together.
    Delay and stock are reported for `plan` only.
    """

    def __init__(self, plan):
        self.plan, self.today = plan, getdate(nowdate())
        is_working = masters.company_calendar(plan.company)
        others = frappe.get_all("LED Plan", {"company": plan.company, "docstatus": 1, "closed": 0, "name": ["!=", plan.name]}, pluck="name")
        self.plans = [plan, *(frappe.get_doc("LED Plan", name) for name in others)]
        boms = {row.item_code: row.bom_no for p in reversed(self.plans) for row in p.items}
        self.routes = {item: [o for o in masters.product_structure(bom)[1] if o["minutes"]] for item, bom in boms.items()}
        for item, route in self.routes.items():
            if not route or any(not step["machine"] for step in route):
                frappe.throw(_("The BOM of {0} needs operations with a machine and a time.").format(item))
        self.machines = masters.machines(plan.company, {step["machine"] for route in self.routes.values() for step in route})
        names = [lot.work_order for p in self.plans for lot in p.lots if lot.work_order]
        self.orders = {o.name: o for o in frappe.get_all("Work Order", {"name": ["in", names]},
            ["name", "status", "produced_qty", "process_loss_qty", "docstatus", "actual_end_date"])} if names else {}
        self.lots, self.made = [], defaultdict(float)
        for owner in self.plans:
            for lot in owner.lots:
                order = self.orders.get(lot.work_order)
                made = min(flt(lot.qty), flt(order.produced_qty)) if order and order.docstatus == 1 else 0.0
                # A completed order is finished even when units were lost: nothing of it is made again.
                finished = bool(order and order.docstatus == 1 and order.status in FINISHED)
                if owner is plan:
                    self.made[lot.item_code] += made
                self.lots.append({"name": self.key(owner, lot), "own": owner is plan, "item": lot.item_code, "qty": 0.0 if finished else flt(lot.qty) - made,
                                  "days": _open_days(lot, made, is_working), "end_date": getdate(lot.end_date), "sale_date": getdate(lot.sale_date)})
        self.demand, self.opening = defaultdict(list), {row.item_code: flt(row.opening_stock) for row in plan.items}
        for row in plan.days:
            if getdate(plan.from_date) <= getdate(row.date) <= getdate(plan.to_date):
                self.demand[row.item_code].append((getdate(row.date), flt(row.forecast_qty)))
        self.active = frappe.get_all("LED Production Event", {"plan": ["in", [p.name for p in self.plans]], "status": "Active"},
            ["name", "plan", "kind", "workstation", "from_date", "to_date", "hours", "loss", "response", "overtime_hours", "extra_cost", "late_lots", "note"], order_by="from_date")

    @staticmethod
    def key(plan, lot):
        return f"{plan.name}/{lot.lot}"

    def assess(self, result, lots=None):
        return capacity.assess(result, lots or [lot for lot in self.lots if lot["own"]], self.demand, self.opening, self.made,
                               self.plan.final_inspection_days or 0, self.machines, flt(self.plan.overtime_premium), self.today)

    def events(self, extra=()):
        return [{"kind": e["kind"], "machine": e.get("workstation") or "", "from": getdate(e["from_date"]), "to": getdate(e["to_date"]),
                 "hours": flt(e.get("hours")), "loss": flt(e.get("loss"))} for e in (*self.active, *extra)]

    def run(self, extra=(), response="none", overtime=0.0):
        """Simulate with the accepted events and responses, plus the ones under discussion."""
        alternate, overtime_on = capacity.RESPONSES[response]
        accepted = [e for e in self.active if e.response in ("overtime", "both")]
        hours = max([flt(e.overtime_hours) for e in accepted] + ([flt(overtime)] if overtime_on else []), default=0)
        starts = [getdate(e.from_date) for e in accepted] + ([getdate(e["from_date"]) for e in extra] or [self.today] if overtime_on else [])
        alternate = alternate or any(e.response in ("alternate", "both") for e in self.active)
        result = capacity.simulate(self.lots, self.routes, self.machines, self.today, self.events(extra), alternate, hours, min(starts, default=None))
        return self.assess(result), result


def _open_days(lot, made, is_working):
    """The planned daily quantities of a lot that are not made yet."""
    rows = []
    for day, quantity in planning.lot_days(lot, is_working):
        used = min(made, quantity)
        made -= used
        if quantity > used:
            rows.append((day, quantity - used))
    return rows


def overtime_limit(machines, workstation=None):
    """The most overtime hours a day on the machines concerned: half of the shortest regular day (Labour Code 2019, article 107)."""
    hours = [machine["hours"] for name, machine in machines.items() if not workstation or name == workstation]
    return capacity.OVERTIME_SHARE * min(hours) if hours else 0.0


def _overtime(hours, machines):
    """Overtime hours a day offered by a response."""
    most = overtime_limit(machines)
    if not 0 <= flt(hours) <= most:
        frappe.throw(_("Overtime is at most {0} hours a day: half of a regular working day (Labour Code 2019, article 107).").format(f"{most:g}"))
    return flt(hours)


def _event(values, machines):
    """One checked disruption from the page."""
    event = {key: values.get(key) for key in ("kind", "workstation", "from_date", "to_date", "hours", "loss", "note")}
    if event["kind"] not in (*capacity.STOPS, "Staff shortage", "Overtime"):
        frappe.throw(_("Choose the kind of event."))
    if not event["from_date"] or not event["to_date"] or getdate(event["to_date"]) < getdate(event["from_date"]):
        frappe.throw(_("Enter the first and last day of the event."))
    if event["kind"] in capacity.STOPS and not event["workstation"]:
        frappe.throw(_("Choose the machine that stops."))
    if event["kind"] == "Staff shortage" and not 0 < flt(event["loss"]) <= 100:
        frappe.throw(_("Enter the lost capacity between 1 and 100 percent."))
    if event["kind"] == "Overtime" and not 0 < flt(event["hours"]) <= overtime_limit(machines, event["workstation"]):
        frappe.throw(_("Overtime is at most {0} hours a day: half of a regular working day (Labour Code 2019, article 107).").format(
            f"{overtime_limit(machines, event['workstation']):g}"))
    return event


def overview(plan):
    shop = Shop(plan)
    found, result = shop.run()
    by_lot = {row["lot"]: row for row in found["lots"]}
    rows = []
    for lot in plan.lots:
        order, state = shop.orders.get(lot.work_order), by_lot.get(shop.key(plan, lot))
        rows.append({"lot": lot.lot, "item_code": lot.item_code, "qty": lot.qty, "made": flt(order.produced_qty) if order and order.docstatus == 1 else 0,
            "start_date": lot.start_date, "end_date": lot.end_date, "sale_date": lot.sale_date, "work_order": lot.work_order, "order_status": order and order.status,
            "finish": state["finish"] if state else (getdate(order.actual_end_date) if order and order.actual_end_date else None), "delay": state["delay"] if state else 0,
            "late_for_sale": bool(state and state["late_for_sale"]), "done": state is None})
    return {"today": shop.today, "lots": rows, "summary": {k: v for k, v in found.items() if k != "lots"}, "events": shop.active, "load": _load(shop, result),
            "machines": [{"name": n, "type": m["type"], "hours": m["hours"]} for n, m in shop.machines.items()]}


def _load(shop, result):
    """Used share of regular hours per machine and week, for the next twelve weeks of work."""
    first = min((d for days in result["used"].values() for d in days), default=None)
    if not first:
        return {"weeks": [], "machines": []}
    first -= DAY * first.weekday()
    weeks = [first + DAY * 7 * i for i in range(12)]
    rows = []
    for name in shop.machines:
        used, hours = result["used"].get(name, {}), result["available"].get(name, {})
        cells = []
        for week in weeks:
            days = [week + DAY * i for i in range(7)]
            open_minutes = sum(hours.get(d, 0) for d in days)
            cells.append(round(sum(used.get(d, 0) for d in days) / open_minutes * 100) if open_minutes else None)
        rows.append({"machine": name, "cells": cells})
    return {"weeks": weeks, "machines": rows}


def compare(plan, values, overtime):
    """The four responses to one event, side by side, with a recommendation."""
    shop = Shop(plan)
    event, overtime = _event(values, shop.machines), _overtime(overtime, shop.machines)
    outcomes = {response: shop.run([event], response, overtime)[0] for response in capacity.RESPONSES}
    before = shop.run()[0]
    keep = ("late_lots", "missed_lots", "max_delay", "total_delay", "overtime_hours", "extra_cost", "shortages")
    return {"recommended": capacity.recommend(outcomes), "before": {k: before[k] for k in keep},
            "options": [{"response": r, **{k: o[k] for k in keep}, "lots": [{**row, "lot": row["lot"].split("/")[-1]} for row in o["lots"] if row["delay"] != 0]} for r, o in outcomes.items()]}


def apply(plan, values, response, overtime):
    """Record the event with the chosen response and move the expected finish of the open lots."""
    if response not in capacity.RESPONSES:
        frappe.throw(_("Choose a response."))
    shop = Shop(plan)
    event, overtime = _event(values, shop.machines), _overtime(overtime, shop.machines)
    found = shop.run([event], response, overtime)[0]
    doc = frappe.new_doc("LED Production Event")
    doc.update({**event, "plan": plan.name, "response": response, "overtime_hours": flt(overtime) if capacity.RESPONSES[response][1] else 0,
                "late_lots": found["late_lots"], "extra_cost": found["extra_cost"]})
    doc.insert()
    refresh(plan)
    return doc.name


def cancel_event(name):
    doc = frappe.get_doc("LED Production Event", name)
    doc.status = "Cancelled"
    doc.save()
    refresh(frappe.get_doc("LED Plan", doc.plan))


def refresh(plan):
    """Write the expected finish of open lots, and the dates and overtime cost of their draft Work Orders."""
    shop = Shop(plan)
    rows = {row["lot"]: row for row in shop.assess(shop.run()[1], shop.lots)["lots"]}
    for owner in shop.plans:
        for lot in owner.lots:
            row = rows.get(shop.key(owner, lot))
            if not row:
                continue
            lot.db_set({"expected_finish": row["finish"], "overtime_cost": round(row["overtime_cost"])}, update_modified=False)
            if lot.work_order and row["finish"] and frappe.db.get_value("Work Order", lot.work_order, "docstatus") == 0:
                order = frappe.get_doc("Work Order", lot.work_order)
                order.planned_end_date = f"{row['finish']} 17:00:00"
                order.additional_operating_cost = round(row["overtime_cost"])
                order.save()


def maintenance_dates(plan, workstation, days, weeks=8):
    """The first days on which a stop of this length disturbs the plan least."""
    shop, days = Shop(plan), int(days or 0)
    if workstation not in shop.machines or not 1 <= days <= 60:
        frappe.throw(_("Choose a machine of this plan and 1 to 60 days."))
    choices = []
    for offset in range(1, weeks * 7 + 1):
        start = shop.today + DAY * offset
        if start in shop.machines[workstation]["off"]:
            continue
        event = {"kind": "Maintenance", "workstation": workstation, "from_date": start, "to_date": start + DAY * (days - 1)}
        found = shop.run([event])[0]
        choices.append({"from_date": start, "to_date": event["to_date"], **{k: found[k] for k in ("late_lots", "missed_lots", "total_delay", "max_delay")}})
    return sorted(choices, key=lambda c: (c["missed_lots"], c["total_delay"], c["from_date"]))[:5]
