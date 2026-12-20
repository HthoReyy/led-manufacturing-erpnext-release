"""Read-only Production Control endpoints. Feature 006 rules live in engine/production_readiness.py."""
import frappe
from frappe.model import get_permitted_fields
from frappe.utils import getdate, now_datetime

from led_planning.adapters import production_sources as sources
from led_planning.engine import production_readiness as engine

MONITOR = ["System Manager", "Manufacturing Manager", "Manufacturing User", "LED Production Planner",
           "LED Production Manager", "LED Shop Floor Operator"]


def _dates(from_date, to_date):
    if from_date and to_date and getdate(from_date) > getdate(to_date):
        frappe.throw("Choose an end date on or after the start date.")


def present(order, row, visible):
    """Display-safe facts of one Work Order. Records that the user may not read lose their name."""
    materials = []
    for line in row["materials"]:
        earlier = [{"name": n if visible.reads("Work Order", n) else None, "qty": engine.text(q)} for n, q in line["held_earlier"].items()]
        materials.append({"item": line["item"], "warehouse": line["warehouse"], "uom": line["uom"],
            **{k: engine.text(line[k]) for k in ("required", "transferred", "consumed", "in_wip", "needed", "stock", "reserved", "from_stock")},
            "short_now": None if line["short_now"] is None else engine.text(line["short_now"]),
            "uncovered": None if line["uncovered"] is None else engine.text(line["uncovered"]),
            "ready_date": str(line["ready_date"]) if line["ready_date"] else None, "held_earlier": earlier,
            "incoming": [{"doctype": i["kind"], "name": i["name"] if visible.reads(i["kind"], i["name"]) else None,
                          "date": str(i["date"]), "qty": engine.text(i["qty"])} for i in line["incoming"]],
            "overdue": [{"doctype": "Purchase Order", "name": i["name"] if visible.reads("Purchase Order", i["name"]) else None,
                         "date": str(i["date"]) if i["date"] else None, "qty": engine.text(i["qty"])} for i in line["overdue"]]})
    link = lambda doctype, name: name if visible.reads(doctype, name) else None
    return {"name": order["name"], "item": order["item"], "item_name": order.get("item_name"), "uom": order.get("uom"),
        "status": order["status"], "rank": row["rank"], "started": row["started"], "material_state": row["material_state"],
        "schedule_state": row["schedule_state"], "reason": row["reason"], "can_start_now": row["can_start_now"],
        "can_make_now": engine.text(row["can_make_now"]), "qty": engine.text(order["qty"]), "produced": engine.text(order["produced"]),
        "remaining": engine.text(row["remaining"]), "planned_start": order["planned_start"] and str(order["planned_start"]),
        "planned_end": order["planned_end"] and str(order["planned_end"]), "ready_date": row["ready_date"] and str(row["ready_date"]),
        "projected_finish": row["projected_finish"] and str(row["projected_finish"]),
        "customer_date": str(order["customer_date"]) if order.get("customer_date") and visible.reads("Sales Order", order["sales_order"]) else None,
        "sales_order": link("Sales Order", order.get("sales_order")), "production_plan": link("Production Plan", order.get("plan")),
        "missing": [{"item": m["item"], "qty": engine.text(m["qty"]), "uom": m["uom"], "no_date": bool(m["uncovered"])} for m in row["missing"]],
        "materials": materials,
        "job_cards": [{"name": c["name"], "operation": c["operation"], "status": c["status"], "completed": engine.text(c["completed"]),
                       "qty": engine.text(c["qty"])} for c in order["cards"] if visible.reads("Job Card", c["name"])]}


@frappe.whitelist()
def production_control(company, from_date=None, to_date=None, status=None):
    """Readiness and progress of open Work Orders. Filters narrow the display, never the allocation."""
    frappe.only_for(MONITOR)
    sources.require_company(company)
    _dates(from_date, to_date)
    snapshot, visible = sources.snapshot(company), sources.Visible(company)
    orders = {o["name"]: o for o in snapshot["orders"]}
    rows = []
    for row in engine.evaluate(snapshot):
        order = orders[row["name"]]
        start, end = engine.day(order["planned_start"]), engine.day(order["planned_end"])
        if (status and order["status"] != status or from_date and not (end and end >= getdate(from_date))
                or to_date and not (start and start <= getdate(to_date)) or not visible.order(order)):
            continue
        rows.append(present(order, row, visible))
    count = lambda test: sum(1 for r in rows if test(r))
    replan = snapshot["replan"]
    return {"as_of_date": snapshot["as_of"], "read_at": str(now_datetime()), "work_orders": rows,
        "priority_plan": replan if visible.reads(sources.REPLAN, replan) else None,
        "summary": {"can_start": count(lambda r: r["can_start_now"]),
                    "waiting": count(lambda r: r["material_state"] == engine.AWAITING),
                    "short": count(lambda r: r["material_state"] == engine.SHORTAGE),
                    "late": count(lambda r: r["schedule_state"] in (engine.LATE, engine.AT_RISK)),
                    "review": count(lambda r: r["material_state"] == engine.REVIEW)}}


@frappe.whitelist()
def capacity_by_day(company, from_date=None, to_date=None):
    """Configured workstation hours plus scheduled Job Card work, for the days that were asked for.

    Missing duration/hours stays null rather than becoming a fabricated rate.
    """
    frappe.only_for(MONITOR)
    sources.require_company(company)
    _dates(from_date, to_date)
    fields = ["name", "work_order", "operation_id", "workstation", "operation", "expected_start_date", "time_required", "total_time_in_mins", "status",
              "for_quantity"]
    filters = [["company", "=", company], ["docstatus", "<", 2]]
    period = ([["expected_start_date", ">=", str(getdate(from_date))]] if from_date else []) + (
        [["expected_start_date", "<", sources.next_day(to_date)]] if to_date else [])
    cards = {c.name: c for c in frappe.get_all("Job Card", filters=filters + period, fields=fields, limit_page_length=0)}
    # An order that has not started is loaded on the dates of its Work Order, so its card may enter or leave the period.
    waiting = {o.name: o for o in frappe.get_all("Work Order", filters=[["company", "=", company], ["docstatus", "=", 1],
        ["status", "in", ["Not Started", "Stock Reserved", "Stock Partially Reserved"]]],
        fields=["name", "docstatus", "status", "produced_qty as produced", "planned_start_date as planned_start"], limit_page_length=0)}
    steps = {}
    if waiting:
        for step in frappe.get_all("Work Order Operation", filters={"parent": ["in", list(waiting)]},
                                   fields=["parent", "name", "planned_start_time as start"], limit_page_length=0):
            steps.setdefault(step.parent, []).append(step)
        for card in frappe.get_all("Job Card", filters=[*filters, ["work_order", "in", list(waiting)]], fields=fields, limit_page_length=0):
            cards.setdefault(card.name, card)
    planned = {row.name: row for row in frappe.db.sql("""SELECT op.name, op.time_in_mins AS minutes, wo.qty FROM `tabWork Order Operation` op
        JOIN `tabWork Order` wo ON wo.name = op.parent WHERE op.name IN %s""", (sorted({c.operation_id for c in cards.values() if c.operation_id}),),
        as_dict=True)} if any(c.operation_id for c in cards.values()) else {}
    stations = {w.name: w for w in frappe.get_all("Workstation", filters={"disabled": 0}, fields=["name", "production_capacity", "total_working_hours"])}
    visible, groups = sources.Visible(company), {}
    for card in sorted(cards.values(), key=lambda c: c.name):
        day, moved = engine.day(card.expected_start_date), False
        order = waiting.get(card.work_order)
        if order:
            operations = steps.get(order.name, [])
            step = next((s for s in operations if s.name == card.operation_id), {})
            day, moved = engine.bench_day({**order, "materials": [], "operations": operations}, step, {"expected_start": card.expected_start_date})
        if (from_date and not (day and day >= getdate(from_date)) or to_date and not (day and day <= getdate(to_date))
                or not visible.reads("Job Card", card.name) or card.work_order and not visible.reads("Work Order", card.work_order)
                or card.workstation and not visible.reads("Workstation", card.workstation)):
            continue
        key = (str(day) if day else "Unscheduled", card.workstation or "Unassigned")
        row = groups.setdefault(key, {"date": key[0], "workstation": key[1], "job_cards": [], "planned_hours": 0.0, "actual_hours": 0.0})
        row["job_cards"].append({"name": card.name, "work_order": card.work_order, "operation": card.operation, "status": card.status,
                                 "card_date": str(card.expected_start_date)[:10] if moved else None})
        rate = planned.get(card.operation_id) or {}
        row["planned_hours"] += float(engine.card_minutes(rate.get("minutes"), rate.get("qty"), card.for_quantity, card.time_required)) / 60
        row["actual_hours"] += float(card.total_time_in_mins or 0) / 60
    result = []
    for row in groups.values():
        station = stations.get(row["workstation"])
        available = float(station.total_working_hours or 0) * float(station.production_capacity or 0) if station else 0
        row["planned_hours"], row["actual_hours"] = round(row["planned_hours"], 2), round(row["actual_hours"], 2)
        row["available_hours"] = available if available else None
        row["utilization_pct"] = round(100 * row["planned_hours"] / available, 2) if available else None
        row["overload_hours"] = round(max(0, row["planned_hours"] - available), 2) if available else None
        row["state"] = "Overloaded" if available and row["planned_hours"] > available else "Scheduled" if available else "Needs configured workstation hours"
        result.append(row)
    return {"rows": sorted(result, key=lambda r: (r["date"], r["workstation"])), "assumption": "Planned hours follow the Work Order operation and the Job Card quantity. Missing workstation hours or capacity is not estimated."}


@frappe.whitelist()
def compare_capacity(company, workstation, start_date, work_orders, priority=None, split_order=None, split_qty=None, hypothetical_date=None):
    """Read-only comparison for selected WO operations on one bottleneck."""
    import json
    from decimal import Decimal
    from led_planning.engine.capacity_schedule import compare, material_readiness
    frappe.only_for(['System Manager', 'Manufacturing Manager', 'Manufacturing User', 'LED Production Planner', 'LED Production Manager'])
    frappe.has_permission('Company', ptype='read', doc=company, throw=True)
    if isinstance(work_orders, str): work_orders = json.loads(work_orders)
    if not isinstance(work_orders, list) or not 1 <= len(work_orders) <= 100 or len(set(work_orders)) != len(work_orders):
        frappe.throw('Select 1–100 distinct Work Orders')
    station = frappe.get_doc('Workstation', workstation)
    frappe.has_permission('Workstation', ptype='read', doc=station, throw=True)
    if station.disabled or not station.total_working_hours or station.production_capacity != 1:
        frappe.throw('This single-machine simulation requires configured hours and workstation capacity 1')
    if station.holiday_list:
        frappe.throw('Configured holiday calendar is not yet supported by this daily simulation')
    working_slots=[r for r in station.working_hours if r.enabled]
    if working_slots and abs(sum(Decimal(str(r.hours or 0)) for r in working_slots)
            - Decimal(str(station.total_working_hours))) > Decimal('0.000001'):
        frappe.throw('Workstation working-hour rows disagree with configured daily hours')
    capacity = Decimal(str(station.total_working_hours)) * Decimal(str(station.production_capacity))
    jobs=[]; documents=[]
    order_units_allowed = None
    material_units_allowed = None
    for name in work_orders:
        wo=frappe.get_doc('Work Order',name)
        frappe.has_permission('Work Order', ptype='read', doc=wo, throw=True)
        if wo.company != company or wo.docstatus == 2 or wo.status not in ('Draft','Not Started') or wo.produced_qty:
            frappe.throw(f'{name}: select a draft or not-started Work Order with no completed quantity')
        documents.append(wo)
        operations=[o for o in wo.operations if o.workstation == workstation]
        if wo.bom_no:
            frappe.has_permission('BOM', ptype='read', doc=wo.bom_no, throw=True)
        bom_operations = frappe.get_all('BOM Operation', filters={'parent':wo.bom_no,'workstation':workstation},
            fields=['operation','fixed_time'])
        if (len(operations) != 1 or len(bom_operations) != 1 or bom_operations[0].fixed_time
                or bom_operations[0].operation != operations[0].operation
                or not operations[0].time_in_mins):
            frappe.throw(f'{name}: one quantity-scaled operation is required at the selected workstation')
        if name == split_order and frappe.db.get_value('Operation', operations[0].operation, 'create_job_card_based_on_batch_size'):
            frappe.throw(f'{name}: mandatory native operation batch constraints need separate review')
        materials=[]
        for row in wo.required_items:
            if row.source_warehouse:
                frappe.has_permission("Warehouse", ptype="read", doc=row.source_warehouse, throw=True)
            material = {'item':row.item_code,'warehouse':row.source_warehouse,'required':str(row.required_qty),
                'needs_review':bool(row.transferred_qty or row.consumed_qty or not row.source_warehouse
                    or str(start_date) < frappe.utils.nowdate())}
            if getattr(row, "stock_uom", None):
                if material_units_allowed is None:
                    material_units_allowed = "stock_uom" in get_permitted_fields(
                        "Work Order Item", parenttype="Work Order", permission_type="read")
                if material_units_allowed:
                    material["stock_uom"] = row.stock_uom
            materials.append(material)
        job = {'name':wo.name,'item':wo.production_item,'operation':operations[0].operation,'materials':materials,
            'bom':wo.bom_no,'qty':wo.qty,'hours':str(Decimal(str(operations[0].time_in_mins))/60),
            'due':str(wo.planned_end_date)[:10] if wo.planned_end_date else None}
        if getattr(wo, "stock_uom", None):
            if order_units_allowed is None:
                order_units_allowed = "stock_uom" in get_permitted_fields("Work Order", permission_type="read")
            if order_units_allowed:
                job["stock_uom"] = wo.stock_uom
        jobs.append(job)
    cards=frappe.get_all('Job Card', filters={'workstation':workstation,'docstatus':['!=',2],
        'status':['not in',['Completed','Cancelled']]},
        fields=['name','company','work_order','expected_start_date','time_required','total_time_in_mins'])
    cards = [card for card in cards if card.work_order not in work_orders]
    if any(card.company != company for card in cards):
        frappe.throw('The workstation has open Job Cards from another company; shared capacity requires review')
    for card in cards:
        frappe.has_permission("Job Card", ptype="read", doc=card.name, throw=True)
        if card.work_order:
            frappe.has_permission("Work Order", ptype="read", doc=card.work_order, throw=True)
    committed={}; unscheduled=[]; overdue=[]
    for card in cards:
        if not card.time_required or card.time_required < 0:
            frappe.throw('Open Job Card has no valid expected duration; capacity needs review')
        if not card.expected_start_date:
            unscheduled.append(card.name); continue
        day=str(card.expected_start_date)[:10]
        if day < str(start_date):
            overdue.append(card.name)
            day=str(start_date)
        # Recorded elapsed time is not necessarily completed production. Keep
        # full planned time as a conservative upper bound when progress exists.
        committed[day]=committed.get(day,Decimal(0))+Decimal(str(card.time_required or 0))/60
    if unscheduled:
        frappe.throw('Unscheduled Job Cards need review before comparing capacity: '+', '.join(unscheduled))
    keys={(m['item'],m['warehouse']) for job in jobs for m in job['materials'] if m['warehouse']}
    stocks={}; stock_sources=[]; future_receipts=[]
    for item, warehouse in sorted(keys):
        frappe.has_permission('Warehouse', ptype='read', doc=warehouse, throw=True)
        binrow=frappe.db.get_value('Bin',{'item_code':item,'warehouse':warehouse},
            ['actual_qty','reserved_stock','reserved_qty','reserved_qty_for_production'],as_dict=True) or {}
        reservations=frappe.get_all('Stock Reservation Entry', filters={'item_code':item,'warehouse':warehouse,'docstatus':1,
            'status':['not in',['Closed','Delivered','Cancelled']]}, fields=['reserved_qty','delivered_qty','transferred_qty','consumed_qty'])
        sre=sum((max(Decimal(0),Decimal(str(r.reserved_qty or 0))-Decimal(str(r.delivered_qty or 0))
            -Decimal(str(r.transferred_qty or 0))-Decimal(str(r.consumed_qty or 0))) for r in reservations),Decimal(0))
        actual=Decimal(str(binrow.get('actual_qty') or 0))
        held=max(sre,Decimal(str(binrow.get('reserved_stock') or 0)))
        # ERPNext counts the compared submitted orders in reserved_qty_for_production; their own need is not another commitment.
        own=sum((Decimal(str(r.required_qty or 0)) for wo in documents if wo.docstatus==1 for r in wo.required_items
            if (r.item_code,r.source_warehouse)==(item,warehouse)),Decimal(0))
        legacy=Decimal(str(binrow.get('reserved_qty') or 0))+max(Decimal(0),Decimal(str(binrow.get('reserved_qty_for_production') or 0))-own)
        free=max(Decimal(0),actual-held-legacy);stocks[(item,warehouse)]=free
        po_rows=frappe.db.sql('''SELECT poi.parent,poi.name,poi.schedule_date,poi.qty,poi.received_qty
            FROM `tabPurchase Order Item` poi JOIN `tabPurchase Order` po ON po.name=poi.parent
            WHERE po.company=%s AND po.docstatus=1 AND po.status NOT IN ('Closed','Cancelled')
            AND poi.item_code=%s AND poi.warehouse=%s AND poi.qty>poi.received_qty''',
            (company,item,warehouse),as_dict=True)
        if po_rows:
            future_receipts.extend({'item':item,'warehouse':warehouse,'purchase_order':p.parent,
                'row':p.name,'date':str(p.schedule_date) if p.schedule_date else None} for p in po_rows)
            for job in jobs:
                for material in job['materials']:
                    if (material['item'],material['warehouse'])==(item,warehouse):
                        material['needs_review']=True
                        material['review_reason']='Open Purchase Order requires receipt ownership and timing review'
        stock_sources.append({'item':item,'warehouse':warehouse,'actual':str(actual),'reservation':str(held),
            'legacy_commitments':str(legacy),'eligible':str(free)})
    try:
        baseline=compare(jobs,start_date,capacity,committed=committed)
        adjusted=compare(jobs,start_date,capacity,priority=priority or None,committed=committed)
        split=compare(jobs,start_date,capacity,split_order=split_order or None,split_qty=split_qty,committed=committed)
        actual_material=material_readiness(jobs,stocks,start_date)
        material_schedule=compare(jobs,start_date,capacity,committed=committed,ready_dates=actual_material['ready_dates'])
        hypothetical=material_readiness(jobs,stocks,start_date,hypothetical_date=hypothetical_date or None)
        hypothetical_schedule=compare(jobs,start_date,capacity,committed=committed,ready_dates=hypothetical['ready_dates'])
        priority_material=material_readiness(jobs,stocks,start_date,priority=priority or None,hypothetical_date=hypothetical_date or None)
        priority_schedule=compare(jobs,start_date,capacity,priority=priority or None,committed=committed,ready_dates=priority_material['ready_dates'])
        split_schedule=compare(jobs,start_date,capacity,split_order=split_order or None,split_qty=split_qty,
            committed=committed,ready_dates=hypothetical['ready_dates'])
    except ValueError as exc:
        frappe.throw(str(exc))
    visible_receipts = []
    if future_receipts and {"item_code", "schedule_date"}.issubset(
        get_permitted_fields("Purchase Order Item", parenttype="Purchase Order", permission_type="read")
    ):
        readable_orders = {
            name for name in {row["purchase_order"] for row in future_receipts}
            if frappe.has_permission("Purchase Order", ptype="read", doc=name)
        }
        visible_receipts = [row for row in future_receipts if row["purchase_order"] in readable_orders]
    return {'workstation':workstation,'capacity_hours':float(capacity),'start_date':str(start_date),
        'visible_future_receipts': visible_receipts,
        'jobs':jobs,'baseline':baseline,'priority':adjusted,'split':split,'overdue_job_cards':overdue,
        'job_card_load':[{'name':c.name,'work_order':c.work_order,'planned_minutes':c.time_required,
            'actual_minutes':c.total_time_in_mins,'reserved_minutes':c.time_required} for c in cards],
        'working_hours':[{'start':str(r.start_time),'end':str(r.end_time),'hours':r.hours} for r in working_slots],
        'holiday_list':station.holiday_list,'stock_sources':stock_sources,'future_receipts_requiring_review':future_receipts,
        'material_actual':actual_material,'material_schedule':material_schedule,'hypothetical_material':hypothetical,
        'hypothetical_schedule':hypothetical_schedule,'material_priority':priority_material,
        'material_priority_schedule':priority_schedule,'material_split_schedule':split_schedule,
        'assumptions':['Non-posting proposal; dates are workstation-operation completion, not finished goods.',
            'Undated Work Orders are scheduled after dated work by Work Order ID unless priority is selected; due date and lateness are N/A. Aggregate lateness covers only scheduled orders with a due date.',
            'Every calendar day has configured hours; holidays, shift changes and downstream operations are excluded.',
            'Capacity-only baseline assumes materials available. Material scenarios allocate current stock conservatively across selected WOs.',
            'Optional top-up is hypothetical, dedicated to selected WOs after other commitments, and is not a purchase order or actual receipt.',
            'Open purchase orders are shown for review, not counted as firm supply; upstream operation completion is assumed and must be checked.',
            'Other open Job Card minutes are reserved on their expected start day; overdue cards are conservatively loaded on the start date and unscheduled cards block simulation.',
            'Recorded Job Card time is displayed separately; planned time is retained as a conservative upper bound, not inferred remaining work.',
            'Other Work Orders without Job Cards are outside this selected workload; include them before making a dispatch decision.',
            'Split batches assume linear processing, whole units and no setup penalty; no material or capacity is created.']}
