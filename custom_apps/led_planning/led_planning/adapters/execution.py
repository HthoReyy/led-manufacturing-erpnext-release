"""Read-only ERPNext execution snapshot used by M07 and scenario baseline."""
import frappe
from frappe.model import get_permitted_fields
from led_planning.engine.execution import summarize, reconcile_wo_movements


def _movement_map(work_order):
    movements = {}
    entries = frappe.get_all("Stock Entry", filters={"work_order": work_order, "docstatus": 1},
                             fields=["name", "work_order", "docstatus", "purpose", "posting_date"])
    for entry in entries:
        # get_all bypasses permission filters; verify every linked entry.
        frappe.has_permission("Stock Entry", ptype="read", doc=entry.name, throw=True)
        entry["items"] = frappe.get_all("Stock Entry Detail", filters={"parent": entry.name},
                                  fields=["name", "item_code", "transfer_qty", "s_warehouse", "t_warehouse", "is_finished_item"])
        for row in entry["items"]:
            for warehouse in (row.s_warehouse, row.t_warehouse):
                if warehouse:
                    frappe.has_permission("Warehouse", ptype="read", doc=warehouse, throw=True)
            if row.is_finished_item: continue
            key = row.item_code
            item = movements.setdefault(key, {"transferred": 0, "consumed": 0, "rows": []})
            if entry.purpose == "Material Transfer for Manufacture": item["transferred"] += row.transfer_qty or 0
            elif entry.purpose == "Material Consumption for Manufacture": item["consumed"] += row.transfer_qty or 0
            item["rows"].append({"stock_entry": entry.name, "purpose": entry.purpose, "date": str(entry.posting_date), "qty": str(row.transfer_qty or 0), "source": row.s_warehouse, "target": row.t_warehouse})
    ledger = frappe.get_all("Stock Ledger Entry", filters={"voucher_type": "Stock Entry", "voucher_no": ["in", [entry.name for entry in entries]], "is_cancelled": 0},
                            fields=["voucher_no", "voucher_detail_no", "item_code", "warehouse", "actual_qty", "is_cancelled"]) if entries else []
    for row in ledger:
        if row.warehouse:
            frappe.has_permission("Warehouse", ptype="read", doc=row.warehouse, throw=True)
    return movements, entries, ledger


@frappe.whitelist()
def production_control(company, from_date=None, to_date=None, status=None):
    frappe.only_for(["System Manager", "Manufacturing Manager", "Manufacturing User", "LED Production Planner", "LED Production Manager", "LED Shop Floor Operator"])
    frappe.has_permission("Company", ptype="read", doc=company, throw=True)
    filters = {"company": company, "docstatus": ["!=", 2]}
    if from_date: filters["planned_end_date"] = [">=", from_date]
    if to_date:
        # combine filters safely after initial date predicate
        filters["planned_start_date"] = ["<=", to_date]
    if status:
        filters["status"] = status
    records = []
    work_orders = frappe.get_all("Work Order", filters=filters, fields=["name", "production_item", "qty", "produced_qty", "stock_uom", "status", "production_plan", "wip_warehouse", "planned_start_date", "planned_end_date"], order_by="planned_end_date, name")
    for wo in work_orders:
        frappe.has_permission("Work Order", ptype="read", doc=wo.name, throw=True)
        if wo.wip_warehouse:
            frappe.has_permission("Warehouse", ptype="read", doc=wo.wip_warehouse, throw=True)
        moves, entries, ledger = _movement_map(wo.name)
        required = frappe.get_all("Work Order Item", filters={"parent": wo.name}, fields=["name", "item_code", "required_qty", "transferred_qty", "consumed_qty", "source_warehouse", "stock_uom"])
        cards = frappe.get_all("Job Card", filters={"work_order": wo.name, "docstatus": ["!=", 2]}, fields=["name", "operation", "workstation", "status", "for_quantity", "total_completed_qty", "expected_start_date", "time_required", "total_time_in_mins"])
        wo["required_items"] = [dict(r, entry_transferred_qty=moves.get(r.item_code, {}).get("transferred", 0), entry_consumed_qty=moves.get(r.item_code, {}).get("consumed", 0), movements=moves.get(r.item_code, {}).get("rows", [])) for r in required]
        if wo.status not in ("Completed", "Cancelled", "Closed") and (entries or any(r.transferred_qty or r.consumed_qty for r in required)):
            try:
                reconcile_wo_movements(wo, entries, ledger)
            except ValueError as exc:
                wo["needs_review_reason"] = str(exc)
        for card in cards:
            frappe.has_permission("Job Card", ptype="read", doc=card.name, throw=True)
            if card.workstation:
                frappe.has_permission("Workstation", ptype="read", doc=card.workstation, throw=True)
        wo["job_cards"] = cards
        records.append(wo)
    warehouses = sorted({r.get("source_warehouse") for wo in records for r in wo["required_items"] if r.get("source_warehouse")})
    for warehouse in warehouses:
        frappe.has_permission("Warehouse", ptype="read", doc=warehouse, throw=True)
    items = sorted({r.get("item_code") for wo in records for r in wo["required_items"]})
    bins = frappe.get_all("Bin", filters={"warehouse": ["in", warehouses], "item_code": ["in", items]}, fields=["item_code", "warehouse", "actual_qty"]) if warehouses and items else []
    # A reservation belonging to the current WO is usable by it; every other
    # active reservation is removed from the free pool.  This is intentionally
    # stricter than Bin.actual_qty and avoids presenting reserved stock as Ready.
    sres = frappe.get_all("Stock Reservation Entry", filters={"docstatus": 1, "warehouse": ["in", warehouses], "item_code": ["in", items], "status": ["not in", ["Closed", "Delivered", "Cancelled"]]}, fields=["item_code", "warehouse", "voucher_type", "voucher_no", "voucher_detail_no", "reserved_qty", "delivered_qty", "transferred_qty", "consumed_qty"]) if warehouses and items else []
    totals = {}; own = {}
    for s in sres:
        balance = max(0, (s.reserved_qty or 0) - (s.delivered_qty or 0) - (s.transferred_qty or 0) - (s.consumed_qty or 0))
        key = (s.item_code, s.warehouse); totals[key] = totals.get(key, 0) + balance
        if s.voucher_type == "Work Order": own[(s.voucher_no, s.voucher_detail_no)] = own.get((s.voucher_no, s.voucher_detail_no), 0) + balance
    actual = {(b.item_code, b.warehouse): b.actual_qty or 0 for b in bins}
    for wo in records:
        for row in wo["required_items"]:
            key = (row["item_code"], row.get("source_warehouse"))
            row["available_qty"] = max(0, actual.get(key, 0) - totals.get(key, 0) + own.get((wo.name, row.get("name")), 0))
    result = summarize({"as_of_date": frappe.utils.nowdate(), "work_orders": records, "bins": bins})
    # Display-only native values; keep the existing planning summary unchanged.
    order_fields = get_permitted_fields("Work Order", permission_type="read")
    material_fields = get_permitted_fields("Work Order Item", parenttype="Work Order", permission_type="read")
    for record, row in zip(records, result["work_orders"]):
        if "stock_uom" in order_fields:
            row["stock_uom"] = record.get("stock_uom")
        if "stock_uom" in material_fields:
            for required, material in zip(record["required_items"], row["materials"]):
                material["stock_uom"] = required.get("stock_uom")
        plan = record.get("production_plan")
        if plan and "production_plan" in order_fields:
            try:
                if frappe.has_permission("Production Plan", ptype="read", doc=plan):
                    row["readable_production_plan"] = plan
            except frappe.DoesNotExistError:
                pass
    return result


@frappe.whitelist()
def capacity_by_day(company, from_date=None, to_date=None):
    """Configured workstation hours/capacity plus scheduled Job Card work.

    Missing duration/hours stays null rather than becoming a fabricated rate.
    """
    frappe.only_for(["System Manager", "Manufacturing Manager", "Manufacturing User", "LED Production Planner", "LED Production Manager", "LED Shop Floor Operator"])
    frappe.has_permission("Company", ptype="read", doc=company, throw=True)
    filters = {"company": company, "docstatus": ["!=", 2]}
    if from_date: filters["expected_start_date"] = [">=", from_date]
    if to_date: filters["expected_start_date"] = ["<=", to_date]
    cards = frappe.get_all("Job Card", filters=filters, fields=["name", "work_order", "workstation", "operation", "expected_start_date", "time_required", "total_time_in_mins", "status"])
    for card in cards:
        frappe.has_permission("Job Card", ptype="read", doc=card.name, throw=True)
        if card.work_order:
            frappe.has_permission("Work Order", ptype="read", doc=card.work_order, throw=True)
        if card.workstation:
            frappe.has_permission("Workstation", ptype="read", doc=card.workstation, throw=True)
    # Workstation is not company-scoped in this ERPNext version; only
    # workstations reached by this company's Job Cards are displayed.
    stations = {w.name: w for w in frappe.get_all("Workstation", filters={"disabled": 0}, fields=["name", "production_capacity", "total_working_hours"])}
    groups = {}
    for card in cards:
        day = str(card.expected_start_date)[:10] if card.expected_start_date else "Unscheduled"
        key = (day, card.workstation or "Unassigned")
        row = groups.setdefault(key, {"date": day, "workstation": card.workstation or "Unassigned", "job_cards": [], "planned_hours": 0.0, "actual_hours": 0.0})
        row["job_cards"].append(card.name); row["planned_hours"] += float(card.time_required or 0) / 60; row["actual_hours"] += float(card.total_time_in_mins or 0) / 60
    result = []
    for row in groups.values():
        station = stations.get(row["workstation"])
        available = float(station.total_working_hours or 0) * float(station.production_capacity or 0) if station else 0
        row["available_hours"] = available if available else None
        row["utilization_pct"] = round(100 * row["planned_hours"] / available, 2) if available else None
        row["overload_hours"] = max(0, row["planned_hours"] - available) if available else None
        row["state"] = "Overloaded" if available and row["planned_hours"] > available else "Scheduled" if available else "Needs configured workstation hours"
        result.append(row)
    return {"rows": sorted(result, key=lambda r: (r["date"], r["workstation"])), "assumption": "Job Card time_required and total_time_in_mins are minutes, converted to hours. Missing workstation hours/capacity is not estimated."}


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
    jobs=[]
    order_units_allowed = None
    material_units_allowed = None
    for name in work_orders:
        wo=frappe.get_doc('Work Order',name)
        frappe.has_permission('Work Order', ptype='read', doc=wo, throw=True)
        if wo.company != company or wo.docstatus == 2 or wo.status not in ('Draft','Not Started') or wo.produced_qty:
            frappe.throw(f'{name}: select a draft or not-started Work Order with no completed quantity')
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
        legacy=Decimal(str(binrow.get('reserved_qty') or 0))+Decimal(str(binrow.get('reserved_qty_for_production') or 0))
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
