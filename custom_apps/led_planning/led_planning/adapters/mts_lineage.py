"""Conservative row-level reconciliation of an MTS-owned submitted request."""
import json
from decimal import Decimal
import frappe
from led_planning.engine.explosion import PlanningError

TOL = Decimal('0.000001')


def _q(value):
    return Decimal(str(value or 0))


def unconverted_quantity(requested, ordered, work_orders):
    requested, ordered = _q(requested), _q(ordered)
    converted = sum((_q(x['qty']) for x in work_orders), Decimal(0))
    if requested < 0 or ordered < 0 or converted > requested + TOL or abs(converted - ordered) > TOL:
        raise PlanningError('Material Request ordered quantity does not match linked Work Orders; Needs Review')
    return max(Decimal(0), requested - converted)


def reconcile_completed_request(name, company, snapshot, *, authorize_source=None, verify_approval=None):
    """Recognize a fulfilled managed manufacturing obligation, never supply.

    Reuse the same ownership and physical receipt proof as the FG lifecycle.
    Ordered=100% alone is insufficient: every linked WO must be completed and
    its manufactured receipt must match SLE. Consumed SFG is not replenished
    into planning stock by this trace; current Bin remains authoritative.
    """
    if authorize_source:
        authorize_source('Material Request', name)
    doc = frappe.get_doc('Material Request', name)
    if (doc.company != company or len(doc.items) != 1
            or doc.items[0].warehouse not in snapshot['warehouses']
            or not snapshot['boms'].get(doc.items[0].item_code)):
        raise PlanningError(f'{name}: manufacturing scope requires Needs Review')
    claims = frappe.get_all('LED Replenishment Claim', filters={
        'native_doctype':'Material Request', 'native_name':name, 'state':'Active'}, pluck='name')
    if len(claims) != 1:
        raise PlanningError(f'{name}: unmanaged or ambiguous manufacturing claim; Needs Review')
    claim = frappe.get_doc('LED Replenishment Claim', claims[0])
    if claim.action != 'Manufacture':
        raise PlanningError(f'{name}: manufacturing claim action mismatch; Needs Review')
    linked_orders = frappe.get_all('Work Order', filters={'docstatus':['<',2]},
        or_filters={'material_request':name,'material_request_item':doc.items[0].name},
        fields=['name','docstatus','material_request','material_request_item'])
    if not linked_orders or any(wo.docstatus != 1 or wo.material_request != name
            or wo.material_request_item != doc.items[0].name for wo in linked_orders):
        raise PlanningError(f'{name}: missing, draft or ambiguous Work Order linkage; Needs Review')
    trace = reconcile_submitted_request(doc, claim, authorize_source=authorize_source, verify_approval=verify_approval)
    produced = sum((_q(wo['produced']) for wo in trace['work_orders']), Decimal(0))
    if (not trace['work_orders'] or {wo['work_order'] for wo in trace['work_orders']} != {wo.name for wo in linked_orders}
            or _q(trace['requested']) <= 0 or abs(_q(trace['unconverted_coverage'])) > TOL
            or abs(produced - _q(trace['requested'])) > TOL):
        raise PlanningError(f'{name}: manufacturing obligation remains open or partially fulfilled; Needs Review')
    trace.update(claim=claim.name, item=doc.items[0].item_code, warehouse=doc.items[0].warehouse,
                 completed_qty=str(produced), additional_supply_qty='0')
    return trace


def reconcile_settled_claim(claim, *, authorize_source=None):
    """Prove an old claim is audit evidence only, never reusable demand coverage.

    No state changes. Any active allocation is conservatively unresolved, even
    if its recorded quantity is zero. Reuse physical receipt/ownership proof.
    """
    if claim.action != 'Manufacture' or claim.native_doctype != 'Material Request' or not claim.native_name:
        raise PlanningError(f'{claim.name}: historical claim scope requires Needs Review')
    if authorize_source:
        authorize_source('LED Replenishment Claim', claim.name)
        authorize_source('Material Request', claim.native_name)
    if not frappe.db.table_exists('LED MTS Allocation'):
        raise PlanningError(f'{claim.name}: allocation metadata unavailable; Needs Review')
    doc = frappe.get_doc('Material Request', claim.native_name)
    if len(doc.items) != 1:
        raise PlanningError(f'{claim.name}: ambiguous historical request; Needs Review')
    allocations = frappe.get_all('LED MTS Allocation', filters={'state':'Active'},
        or_filters={'source_claim':claim.name,'source_name':claim.native_name,
                    'source_row':doc.items[0].name}, pluck='name')
    if allocations:
        raise PlanningError(f'{claim.name}: active historical allocation requires Needs Review')
    # Include cancelled/draft linkage: it cannot be silently hidden by the
    # submitted-only query inside the existing receipt reconciliation helper.
    orders = frappe.get_all('Work Order',
        or_filters={'material_request':doc.name,'material_request_item':doc.items[0].name},
        fields=['name','docstatus','material_request','material_request_item'])
    if authorize_source:
        for order in orders:
            authorize_source('Work Order', order.name)
    if not orders or any(w.docstatus != 1 or w.material_request != doc.name or
            w.material_request_item != doc.items[0].name for w in orders):
        raise PlanningError(f'{claim.name}: ambiguous historical Work Order linkage; Needs Review')
    trace = reconcile_completed_request(doc.name, claim.company,
        {'warehouses':[claim.warehouse], 'boms':{claim.item_code:True}},
        authorize_source=authorize_source)
    if trace['claim'] != claim.name:
        raise PlanningError(f'{claim.name}: historical claim ownership mismatch; Needs Review')
    return trace


def reconcile_submitted_request(doc, claim, *, for_update=False, allow_open_for_reconciliation=False,
                                authorize_source=None, verify_approval=None):
    """Prove complete direct MR-item -> WO -> Stock Entry Detail -> SLE lineage.

    Open/partial WO is accepted only for conservative allocation reduction,
    never as firm supply. Production Plan, amendment and return remain guarded.
    MR residual is planning coverage only; finished receipts are already in Bin.
    """
    if for_update:
        # A locking read observes committed native state even if the caller's
        # REPEATABLE READ transaction already has a consistent-read snapshot.
        claim = frappe.get_doc('LED Replenishment Claim', claim.name, for_update=True)
        doc = frappe.get_doc('Material Request', doc.name, for_update=True)
    if (doc.docstatus != 1 or claim.state != 'Active' or claim.native_doctype != 'Material Request'
            or claim.native_name != doc.name or doc.company != claim.company
            or doc.material_request_type != 'Manufacture' or len(doc.items) != 1):
        raise PlanningError(f'{doc.name}: claim or request lifecycle requires Needs Review')
    if doc.status in ('Stopped', 'Cancelled') or getattr(doc, 'amended_from', None):
        raise PlanningError(f'{doc.name}: stopped or amended request requires Needs Review')
    line = doc.items[0]
    if (line.item_code != claim.item_code or line.warehouse != claim.warehouse
            or str(line.schedule_date) != str(claim.requirement_date)):
        raise PlanningError(f'{doc.name}/{line.name}: claim scope requires Needs Review')
    if any(line.get(field) for field in ('production_plan','material_request_plan_item','sales_order','sales_order_item')):
        raise PlanningError(f'{doc.name}/{line.name}: linked demand or Production Plan requires Needs Review')
    if authorize_source:
        authorize_source('LED Replenishment Claim', claim.name)
    approval_digest = verify_approval(doc, claim) if verify_approval else None
    if not verify_approval:
        if authorize_source:
            authorize_source('LED MRP Run', claim.source_run)
        _check_manufacture_approval(doc, claim, line, for_update=for_update)
    if abs(_q(line.stock_qty) - _q(claim.covered_qty)) > TOL or _q(line.received_qty):
        raise PlanningError(f'{doc.name}: stock quantity or receipt counters require Needs Review')
    orders = (frappe.db.sql('''SELECT name, company, production_item, fg_warehouse, qty, produced_qty,
                status, material_request_item, production_plan, sales_order, project, amended_from
        FROM `tabWork Order` WHERE material_request=%s AND docstatus=1 FOR UPDATE''', doc.name, as_dict=True)
        if for_update else frappe.get_all('Work Order', filters={'material_request':doc.name, 'docstatus':1},
        fields=['name','company','production_item','fg_warehouse','qty','produced_qty','status',
                'material_request_item','production_plan','sales_order','project','amended_from']))
    traces = []
    for wo in orders:
        if authorize_source:
            authorize_source('Work Order', wo.name)
        if (wo.company != doc.company or wo.production_item != line.item_code or wo.fg_warehouse != line.warehouse
                or wo.material_request_item != line.name or wo.production_plan or wo.sales_order or wo.project or wo.amended_from):
            raise PlanningError(f'{wo.name}: ambiguous Work Order ownership; Needs Review')
        planned, produced = _q(wo.qty), _q(wo.produced_qty)
        completed = wo.status == 'Completed'
        valid_open = (allow_open_for_reconciliation and wo.status in
                      ('Submitted','Not Started','In Process','Stock Reserved','Stock Partially Reserved'))
        if (planned <= 0 or produced < 0 or produced > planned + TOL
                or (completed and abs(planned-produced) > TOL)
                or (valid_open and produced >= planned - TOL)
                or not (completed or valid_open)):
            raise PlanningError(f'{wo.name}: open or partial Work Order lineage requires Needs Review')
        receipts = (frappe.db.sql('''SELECT name, purpose, is_return FROM `tabStock Entry`
            WHERE work_order=%s AND docstatus=1 FOR UPDATE''', wo.name, as_dict=True)
            if for_update else frappe.get_all('Stock Entry', filters={'work_order':wo.name, 'docstatus':1},
                                  fields=['name','purpose','is_return']))
        receipt_total = Decimal(0)
        receipt_trace = []
        for entry in receipts:
            if authorize_source:
                authorize_source('Stock Entry', entry.name)
                if frappe.db.get_value('Stock Entry', entry.name, 'company') != doc.company:
                    raise PlanningError('Stock Entry belongs to another company; Needs Review')
            if entry.is_return:
                raise PlanningError(f'{entry.name}: return lineage requires Needs Review')
            if entry.purpose != 'Manufacture':
                if entry.purpose not in ('Material Transfer for Manufacture', 'Material Consumption for Manufacture'):
                    raise PlanningError(f'{entry.name}: unsupported Work Order movement; Needs Review')
                continue
            rows = (frappe.db.sql('''SELECT name, item_code, transfer_qty, s_warehouse, t_warehouse
                FROM `tabStock Entry Detail` WHERE parent=%s AND is_finished_item=1 FOR UPDATE''', entry.name, as_dict=True)
                if for_update else frappe.get_all('Stock Entry Detail', filters={'parent':entry.name,'is_finished_item':1},
                                  fields=['name','item_code','transfer_qty','s_warehouse','t_warehouse']))
            if len(rows) != 1:
                raise PlanningError(f'{entry.name}: finished receipt rows require Needs Review')
            row = rows[0]
            if row.item_code != line.item_code or row.s_warehouse or row.t_warehouse != line.warehouse or _q(row.transfer_qty) <= 0:
                raise PlanningError(f'{entry.name}/{row.name}: finished receipt mismatch; Needs Review')
            ledger = (frappe.db.sql('''SELECT name, item_code, warehouse, actual_qty FROM `tabStock Ledger Entry`
                WHERE voucher_type='Stock Entry' AND voucher_no=%s AND voucher_detail_no=%s AND is_cancelled=0 FOR UPDATE''',
                (entry.name, row.name), as_dict=True)
                if for_update else frappe.get_all('Stock Ledger Entry', filters={'voucher_type':'Stock Entry','voucher_no':entry.name,
                'voucher_detail_no':row.name,'is_cancelled':0}, fields=['name','item_code','warehouse','actual_qty']))
            if (len(ledger) != 1 or ledger[0].item_code != line.item_code or ledger[0].warehouse != line.warehouse
                    or abs(_q(ledger[0].actual_qty)-_q(row.transfer_qty)) > TOL):
                raise PlanningError(f'{entry.name}/{row.name}: Stock Ledger Entry mismatch; Needs Review')
            receipt_total += _q(row.transfer_qty)
            receipt_trace.append({'stock_entry':entry.name,'detail':row.name,'ledger':ledger[0].name,'qty':str(_q(row.transfer_qty))})
        if abs(receipt_total-produced) > TOL:
            raise PlanningError(f'{wo.name}: produced quantity does not match receipts; Needs Review')
        traces.append({'work_order':wo.name,'planned':str(planned),'produced':str(produced),
                       'status':wo.status,'outstanding':str(planned-produced),'receipts':receipt_trace})
    remaining = unconverted_quantity(line.stock_qty, line.ordered_qty, orders)
    trace = {'request':doc.name,'request_item':line.name,'requested':str(_q(line.stock_qty)),
            'converted':str(_q(line.ordered_qty)),'unconverted_coverage':str(remaining),'work_orders':traces}
    if approval_digest:
        trace['approval_digest'] = approval_digest
    return trace


def _check_manufacture_approval(doc, claim, line, *, for_update):
    try:
        source = frappe.get_doc('LED MRP Run', claim.source_run, for_update=for_update)
        index = int(claim.recommendation_index)
        if index < 0: raise ValueError('negative recommendation index')
        recommendation = json.loads(source.result_json)['recommendations'][index]
        review = json.loads(source.review_json or '{}').get(str(index), {})
        if (source.company != doc.company or source.status != 'Calculated' or source.is_invalid
                or recommendation['item'] != line.item_code or recommendation['action'] != 'Manufacture'
                or str(recommendation['date']) != str(line.schedule_date)
                or recommendation.get('demand_id') != claim.demand_id
                or _q(recommendation['qty']) < _q(claim.covered_qty)
                or review.get('status') != 'Approved' or review.get('draft') != doc.name):
            raise ValueError('source recommendation does not own this request')
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, frappe.DoesNotExistError):
        raise PlanningError(f'{doc.name}: source MRP approval/ownership requires Needs Review') from None
