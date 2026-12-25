"""Demonstration data for an empty site: masters, sales history, one executed quarter, one running quarter, one draft.

    bench --site SITE execute led_planning.demo.seed.run

It refuses a site that is not marked `led_demo_site` in its site_config.json, because it submits stock documents.
"""
import json
import random
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

import frappe
from frappe.utils import add_days, add_months, flt, getdate, nowdate

from led_planning.demo.synthetic_demand import generate
from led_planning.services import masters, orders
from led_planning.services import plan as planning

DATA = json.loads((Path(__file__).parent / "master_data.json").read_text())
COMPANY, ABBR = DATA["company"], DATA["abbr"]
HISTORY = {"start": "2024-01-01", "months": 48, "seed": 20270101, "tet": DATA["tet"], "holidays": DATA["holidays"]}  # Dataset SYN-SO-20270101-v2
CUSTOMER = "Dữ liệu bán hàng tổng hợp"
MATERIAL, WIP, FINISHED = (f"{name} - {ABBR}" for name in ("Stores", "Work In Progress", "Finished Goods"))
PRICE_RISE = ("RM-ALUMINUM-HEAT-SINK", "RM-ALUMINUM-HOUSING")


def run(*names):
    """All steps, or only the named ones. Every step may run again."""
    if not frappe.conf.get("led_demo_site"):
        frappe.throw("This site is not marked as a demo site.")
    frappe.flags.mute_emails = True
    steps = (company, items, suppliers, price_breaks, machines, employees, boms, sales_history, plans, purchase, produce, draft_plan)
    for step in [s for s in steps if not names or s.__name__ in names]:
        print("..", step.__name__, flush=True)
        step()
        frappe.db.commit()


def _new(doctype, existing=None, /, **values):
    if existing and frappe.db.exists(doctype, existing):
        return None
    doc = frappe.new_doc(doctype)
    doc.update(values)
    return doc.insert(ignore_permissions=True)


def company():
    today = getdate(nowdate())
    if not frappe.db.exists("Company", COMPANY):
        from frappe.desk.page.setup_wizard.setup_wizard import setup_complete
        result = setup_complete({"language": "English", "country": DATA["country"], "currency": DATA["currency"], "timezone": "Asia/Ho_Chi_Minh", "company_name": COMPANY,
            "company_abbr": ABBR, "chart_of_accounts": "Standard", "fy_start_date": f"{today.year}-01-01", "fy_end_date": f"{today.year}-12-31", "domain": "Manufacturing"})
        assert result.get("status") == "ok", result
    for year in range(2024, today.year + 3):
        if not frappe.db.exists("Fiscal Year", {"year_start_date": f"{year}-01-01"}):
            _new("Fiscal Year", year=str(year), year_start_date=f"{year}-01-01", year_end_date=f"{year}-12-31")
    known = frappe.db.exists("Holiday List", "Lịch nhà máy")
    calendar = frappe.get_doc("Holiday List", known) if known else frappe.new_doc("Holiday List")
    if not known or getdate(calendar.to_date) < getdate("2028-12-31"):  # An older demo site has a calendar until 2027.
        calendar.update({"holiday_list_name": "Lịch nhà máy", "from_date": "2024-01-01", "to_date": "2028-12-31", "weekly_off": "Sunday"})
        calendar.get_weekly_off_dates()
        taken = {str(row.holiday_date) for row in calendar.holidays}
        for day, label in DATA["holidays"].items():
            if day not in taken:
                calendar.append("holidays", {"holiday_date": day, "description": label})
        calendar.save()
    doc = frappe.get_doc("Company", COMPANY)
    doc.default_holiday_list = "Lịch nhà máy"
    doc.default_operating_cost_account = f"Expenses Included In Valuation - {ABBR}"
    doc.save()
    frappe.db.set_single_value("Manufacturing Settings", {"disable_capacity_planning": 1, "allow_production_on_holidays": 1})
    frappe.db.set_single_value("Buying Settings", "maintain_same_rate", 0)
    frappe.db.set_single_value("Stock Settings", "auto_insert_price_list_rate_if_missing", 0)


def items():
    for group in ("Finished Goods", "Sub Assemblies", "Raw Material"):
        if not frappe.db.exists("Item Group", group):
            _new("Item Group", item_group_name=group, parent_item_group="All Item Groups")
    for code, name, price, _opening in DATA["products"]:
        _item(code, name, "Finished Goods", FINISHED)
        _price(code, "Standard Selling", price, selling=1)
    for code, name in DATA["assemblies"]:
        _item(code, name, "Sub Assemblies", WIP)
    policy = DATA["material_policy"]
    for code, name, price, _pack, _kind in DATA["materials"]:
        _item(code, name, "Raw Material", MATERIAL)
        safety, minimum = policy[code]
        frappe.db.set_value("Item", code, {"safety_stock": safety, "min_order_qty": minimum})
        _price(code, "Standard Buying", price, buying=1)


def _price(code, price_list, rate, supplier=None, **values):
    if not frappe.db.exists("Item Price", {"item_code": code, "price_list": price_list, "supplier": supplier or ["is", "not set"]}):
        _new("Item Price", item_code=code, price_list=price_list, price_list_rate=rate, supplier=supplier, uom="Nos", valid_from="2024-01-01", **values)


def _item(code, name, group, warehouse):
    _new("Item", code, item_code=code, item_name=name, item_group=group, stock_uom="Nos", is_stock_item=1, valuation_method="FIFO",
         item_defaults=[{"company": COMPANY, "default_warehouse": warehouse}])


def suppliers():
    if not frappe.db.exists("Price List", "Báo giá nhà cung cấp"):
        _new("Price List", price_list_name="Báo giá nhà cung cấp", currency="VND", buying=1, enabled=1)
    for name, kind, lead, on_time, factors in DATA["suppliers"]:
        _new("Supplier", name, supplier_name=name, supplier_group="Raw Material", on_time_rate=on_time)
        offered = [row for row in DATA["materials"] if row[4] == kind]
        for (code, _name, price, pack, _kind), factor in zip(offered, factors):
            _price(code, "Báo giá nhà cung cấp", round(price * factor / 50) * 50, name, buying=1, lead_time_days=lead, packing_unit=pack)


def price_breaks():
    """Lower prices for larger orders, as buying Pricing Rules of one supplier and item (BR-010).

    Of the breaks of one material the larger one has the higher priority, so that ERPNext applies the largest break a quantity reaches, as the
    plan does. Without priorities ERPNext refuses an order that reaches two breaks."""
    rank = defaultdict(int)
    for supplier, code, minimum, discount in sorted(DATA["price_breaks"]):
        rank[supplier, code] += 1
        title, priority = f"{supplier} · {code} · {minimum}", str(rank[supplier, code])
        if name := frappe.db.get_value("Pricing Rule", {"title": title}):
            frappe.db.set_value("Pricing Rule", name, {"has_priority": 1, "priority": priority})  # A site seeded before the priorities.
            continue
        _new("Pricing Rule", title=title, apply_on="Item Code", items=[{"item_code": code}], price_or_product_discount="Price", buying=1, selling=0,
             applicable_for="Supplier", supplier=supplier, company=COMPANY, currency="VND", min_qty=minimum, rate_or_discount="Discount Percentage",
             discount_percentage=discount, valid_from="2024-01-01", has_priority=1, priority=priority)


def machines():
    for operation, bench, rate in DATA["machines"]:
        if not frappe.db.exists("Workstation Type", operation):
            _new("Workstation Type", workstation_type=operation)
        for number in (1, 2):
            name = f"{bench} {number}"
            if frappe.db.exists("Workstation", name):
                continue
            doc = frappe.new_doc("Workstation")
            doc.update({"workstation_name": name, "workstation_type": operation, "production_capacity": 1, "holiday_list": "Lịch nhà máy"})
            doc.append("working_hours", {"start_time": "08:00:00", "end_time": "12:00:00", "enabled": 1})
            doc.append("working_hours", {"start_time": "13:00:00", "end_time": "17:00:00", "enabled": 1})
            doc.insert()
            # ERPNext derives the rate from cost components. The demonstration has one combined rate.
            doc.db_set("hour_rate", rate)
        if not frappe.db.exists("Operation", operation):
            _new("Operation", operation, name=operation, workstation=f"{bench} 1")


def employees():
    """Invented people for Start Job of the Job Cards: two for each operation. The recorded lots before the demo day name nobody."""
    for number, (name, gender, born, joined, job) in enumerate(DATA["employees"], 1):
        if not frappe.db.exists("Designation", job):
            _new("Designation", designation_name=job)
        _new("Employee", {"employee_number": f"NV{number:02}"}, employee_number=f"NV{number:02}", first_name=name, gender=gender, date_of_birth=born,
             date_of_joining=joined, designation=job, company=COMPANY, status="Active", holiday_list="Lịch nhà máy")


def boms():
    rates = {operation: (bench, rate) for operation, bench, rate in DATA["machines"]}
    for item, materials, steps in DATA["boms"]:
        if frappe.db.exists("BOM", {"item": item, "docstatus": 1}):
            continue
        bom = frappe.new_doc("BOM")
        bom.update({"item": item, "company": COMPANY, "quantity": 1, "currency": "VND", "with_operations": 1, "rm_cost_as_per": "Price List", "buying_price_list": "Standard Buying",
                    "is_active": 1, "is_default": 1})
        for code, quantity in materials.items():
            bom.append("items", {"item_code": code, "qty": quantity, "uom": "Nos", "bom_no": frappe.db.get_value("BOM", {"item": code, "docstatus": 1, "is_default": 1})})
        for operation, number, minutes in steps:
            bench, rate = rates[operation]
            bom.append("operations", {"operation": operation, "workstation": f"{bench} {number}", "workstation_type": operation, "time_in_mins": minutes, "hour_rate": rate})
        bom.insert()
        bom.submit()


def sales_history():
    """One Sales Order per day until yesterday, without the days that are already there."""
    if not frappe.db.exists("Customer", CUSTOMER):
        _new("Customer", customer_name=CUSTOMER, customer_group="Commercial", territory="Vietnam", customer_type="Company")
        frappe.db.commit()
    prices = {row[0]: row[2] for row in DATA["products"]}
    done = {str(d) for d in frappe.get_all("Sales Order", {"customer": CUSTOMER, "docstatus": 1}, pluck="transaction_date")}
    days = defaultdict(list)
    for row in generate(**HISTORY)["rows"]:
        if getdate(row["demand_date"]) < getdate(nowdate()) and row["quantity"]:
            days[row["demand_date"]].append(row)
    for day, rows in sorted(days.items()):
        if day in done:
            continue
        order = frappe.new_doc("Sales Order")
        order.update({"company": COMPANY, "customer": CUSTOMER, "transaction_date": day, "delivery_date": day, "currency": "VND", "selling_price_list": "Standard Selling",
                      "set_warehouse": FINISHED, "ignore_pricing_rule": 1})
        for row in rows:
            order.append("items", {"item_code": row["item_code"], "qty": row["quantity"], "rate": prices[row["item_code"]], "delivery_date": day, "warehouse": FINISHED})
        order.insert()
        order.submit()
        frappe.db.commit()


def _quarter(shift):
    today = getdate(nowdate())
    start = getdate(add_months(f"{today.year}-{(today.month - 1) // 3 * 3 + 1:02d}-01", 3 * shift))
    return start, getdate(add_days(add_months(start, 3), -1)), f"Quý {(start.month - 1) // 3 + 1}/{start.year}"


def _plan(shift, plan_date, opening=None):
    start, end, name = _quarter(shift)
    if found := frappe.db.get_value("LED Plan", {"plan_name": name, "docstatus": ["<", 2]}):
        return frappe.get_doc("LED Plan", found)
    plan = frappe.new_doc("LED Plan")
    plan.update({"plan_name": name, "company": COMPANY, "plan_date": plan_date, "from_date": start, "to_date": end, "forecast_method": "PPC-WLS",
                 "material_warehouse": MATERIAL, "wip_warehouse": WIP, "fg_warehouse": FINISHED})
    for item, stock in (opening or {}).items():
        plan.append("items", {"item_code": item, "opening_stock": stock, "opening_entered": 1})
    planning.calculate(plan)
    return plan.insert()


def plans():
    """The current quarter, planned six months ago, and the next quarter, planned at the start of this one."""
    price_breaks()  # A site seeded before the price breaks existed gets them before its first plan.
    first = _plan(0, _quarter(-1)[0], {row[0]: row[3] for row in DATA["products"]})
    if first.docstatus == 0:
        first.submit()
    second = _plan(1, _quarter(0)[0])
    if second.docstatus == 0:
        second.submit()


def _approved():
    return [frappe.get_doc("LED Plan", {"plan_name": _quarter(shift)[2], "docstatus": 1}) for shift in (0, 1)]


def purchase():
    """Orders placed until today are submitted. From the second month of the running quarter aluminium is 18% dearer."""
    today, rise = getdate(nowdate()), getdate(add_months(_quarter(0)[0], 1))
    for plan in _approved():
        for name in orders.create_purchase_orders(plan.name):
            order = frappe.get_doc("Purchase Order", name)
            if getdate(order.transaction_date) > today:
                continue
            for line in order.items:
                if line.item_code in PRICE_RISE and getdate(line.schedule_date) >= rise and getdate(plan.from_date) <= today:
                    line.price_list_rate = round(line.price_list_rate * 1.18)  # The list price rises; a price break keeps its discount.
                    line.rate = flt(line.price_list_rate * (1 - flt(line.discount_percentage) / 100), 2)
                    line.discount_amount = line.price_list_rate - line.rate
            order.save()
            order.submit()


def _delay(order, item, supplier):
    """Days a delivery of one material arrives after the promised date: the supplier keeps its entered on-time rate on average."""
    chance = random.Random(f"{order}-{item}-{supplier}")
    on_time = flt(frappe.get_cached_value("Supplier", supplier, "on_time_rate")) / 100
    return 0 if chance.random() < on_time else min(10, 1 + int(chance.expovariate(1 / 3)))


_RECEIVED = defaultdict(int)  # receipts per day, over every call


def _receive(until, needed=None):
    """Receive the ordered lines that arrive until this day: on the promised date plus the delay of the supplier.

    A line promised by `needed` (the start of a lot that is made now) and still missing arrives on `until`: the lot waited for it,
    and the delivery counts as late. Other late lines stay open. Receipts are posted in the order of their dates."""
    from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
    due = frappe.db.sql("""select i.schedule_date, i.parent, i.name, o.supplier, i.item_code from `tabPurchase Order Item` i join `tabPurchase Order` o on o.name = i.parent
        where i.docstatus = 1 and i.received_qty < i.qty and i.schedule_date <= %s order by i.schedule_date, i.parent""", until)
    receipts = defaultdict(list)
    until = getdate(until)
    for day, name, line, supplier, item in due:
        arrival = getdate(day) + timedelta(days=_delay(name, item, supplier))
        if arrival > until and needed and getdate(day) <= getdate(needed):
            arrival = until
        if arrival <= until:
            receipts[(arrival, name)].append(line)
    minute = _RECEIVED
    for (day, name), lines in sorted(receipts.items()):
        receipt = frappe.get_doc(make_purchase_receipt(name))
        receipt.items = [row for row in receipt.items if row.purchase_order_item in lines]
        # Two receipts at the same moment would make ERPNext value the stock again: each one has its own minute.
        receipt.update({"set_posting_time": 1, "posting_date": day, "posting_time": f"07:{minute[day]:02d}:00"})
        minute[day] += 1
        receipt.insert()
        receipt.submit()


class Clock:
    """Working time of one machine, so that recorded times never overlap."""

    def __init__(self):
        self.free = {}

    def book(self, machine, start, minutes):
        at = max(self.free.get(machine, start), start)
        while minutes > 0:
            close = at.replace(hour=20, minute=0)
            part = min(minutes, (close - at).total_seconds() / 60)
            if part > 0:
                yield at, at + timedelta(minutes=part)
                minutes -= part
                at += timedelta(minutes=part)
            if at >= close:
                at = (at + timedelta(days=1)).replace(hour=8, minute=0)
        self.free[machine] = at


def produce():
    """Receive materials and finish lots day by day, start the lots of today, and leave the rest as drafts.

    Stock documents are entered in the order of their dates: a backdated one would need ERPNext to value the stock again.
    """
    from erpnext.manufacturing.doctype.work_order.work_order import make_stock_entry
    today, clock = getdate(nowdate()), Clock()
    current, following = _approved()
    orders.create_work_orders(current.name)
    orders.create_work_orders(following.name)
    current.reload()
    following.reload()
    # Lots of the next quarter that levelling moved before today have started too, as they would in the factory. Both plans share one
    # order of dates, since a lot of the next quarter may be made before a lot of this one.
    lots = sorted([*current.lots, *following.lots], key=lambda row: (min(getdate(row.end_date), today), getdate(row.start_date), row.parent, row.idx))
    for index, lot in enumerate(lots):
        start, end = getdate(lot.start_date), getdate(lot.end_date)
        if start >= today or frappe.db.get_value("Work Order", lot.work_order, "docstatus") != 0:
            continue
        share = 1.0 if end < today else (today - start).days / ((end - start).days + 1)
        started = int(lot.qty * share)
        # About one lot in six loses 1.5 to 3% of its units at the electrical test (FR-019).
        lost = max(1, round(started * (0.015 + 0.005 * (index % 4)))) if index % 6 == 1 and started >= 20 else 0
        made = started - lost
        order = frappe.get_doc("Work Order", lot.work_order)
        if index % 7 == 3:
            order.additional_operating_cost = 450000 + 50000 * (index % 3)
        order.submit()
        if not started:
            continue
        slower = 1 + ((index * 7) % 11 - 4) / 100
        for name in frappe.get_all("Job Card", {"work_order": order.name, "docstatus": 0}, pluck="name", order_by="creation"):
            card = frappe.get_doc("Job Card", name)
            card.for_quantity = started
            good = made if card.operation in ("Electrical Testing", "Packaging") else started
            logs = list(clock.book(card.workstation, datetime.combine(start, datetime.min.time()).replace(hour=8), flt(card.time_required) * share * slower))
            card.time_logs = []
            for number, (begin, finish) in enumerate(logs):
                card.append("time_logs", {"from_time": begin, "to_time": finish, "completed_qty": good if number == len(logs) - 1 else 0})
            card.save()
            card.submit()
        _receive(end if end < today else today - timedelta(days=1), start)
        entry = frappe.get_doc(make_stock_entry(order.name, "Manufacture", started))
        at = datetime.combine(min(end, today), datetime.min.time()).replace(hour=6 if end >= today else 20) + timedelta(minutes=index)  # One minute apart keeps the order.
        entry.update({"set_posting_time": 1, "posting_date": min(end, today), "posting_time": at.strftime("%H:%M:%S")})
        if index % 11 == 5:  # Overtime decided after the order was submitted, recorded by a person on the entry.
            entry.append("additional_costs", {"expense_account": f"Expenses Included In Valuation - {ABBR}", "description": "Tăng ca sau khi gửi lệnh", "amount": 320000})
        if index % 5 == 2:
            for row in entry.items:
                if row.item_code == "RM-LED-CHIP-3030":
                    row.qty = row.transfer_qty = round(row.qty * 1.04)
        entry.insert()
        entry.submit()
        frappe.db.commit()
    _receive(today)


def draft_plan():
    """The quarter after next, planned today and left as a draft for the presentation."""
    _plan(2, getdate(nowdate()))


def users(passwords):
    """Three people of the demonstration. `passwords` maps an address to a password."""
    roles = {"kehoach": ("Nhân viên Kế hoạch", ["LED Production Planner", "Manufacturing User", "Stock User"]),
             "quanly": ("Quản lý Sản xuất", ["LED Production Manager", "LED Production Planner", "Manufacturing Manager", "Manufacturing User", "Stock User", "Purchase User"]),
             "muahang": ("Nhân viên Mua hàng", ["Purchase User", "Purchase Manager", "Stock User"])}
    for address, password in passwords.items():
        name, wanted = roles[address.split("@")[0]]
        user = frappe.get_doc("User", address) if frappe.db.exists("User", address) else frappe.new_doc("User")
        user.update({"email": address, "first_name": name, "send_welcome_email": 0, "language": "vi", "user_type": "System User", "new_password": password})
        user.set("roles", [{"role": role} for role in wanted])
        user.save(ignore_permissions=True)
    frappe.db.commit()
