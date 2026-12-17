"""MTS policy adapter: conservative ERP snapshot and MRP handoff."""
import json
import hashlib
from datetime import date, timedelta
from decimal import Decimal, DecimalException
from functools import partial
import frappe
from led_planning.engine.explosion import PlanningError
from led_planning.engine.mts import calculate
from led_planning.engine.material_planning import DEMAND_PREFIX, allocate_request_coverage
from led_planning.engine.mts_time_phased import calculate as calculate_time_phased
from led_planning.adapters.forecast import demands_from_version
from led_planning.adapters.erpnext import snapshot as erp_snapshot
from led_planning.services.mts_access import (
    authorize_mts_request, ensure_mts_scope, mts_erpnext_scope,
    is_limited_planner, require_source_read,
)
from led_planning.services.release_normalization import excluded


def _operational_source_authorizer():
    from led_planning.services.release_control import admitted_reader
    return require_source_read if admitted_reader() else None


def _planner_projection():
    from led_planning.services.release_control import admitted_reader, planner_projection
    if admitted_reader():
        return planner_projection()
    return is_limited_planner()


def _live_claims(company, item, warehouse, demand_id, due):
    if _planner_projection():
        # The Planner path verifies all in-scope claims together with their MR.
        # Settled documents are audit evidence only, never reusable coverage.
        return [], set()
    claims = frappe.get_all('LED Replenishment Claim', filters={'company':company,'item_code':item,'warehouse':warehouse,'state':'Active'}, fields=['name','company','item_code','warehouse','state','demand_id','requirement_date','covered_qty','native_doctype','native_name','action','source_run','recommendation_index'])
    out, covered_docs = [], set()
    authorize_source = _operational_source_authorizer()
    for c in claims:
        if excluded('LED Replenishment Claim', c.name):
            continue
        if authorize_source:
            authorize_source('LED Replenishment Claim', c.name)
            if c.native_name:
                authorize_source('Material Request', c.native_name)
        if c.demand_id != demand_id or str(c.requirement_date) != due or c.action != 'Manufacture':
            from led_planning.adapters.mts_lineage import reconcile_settled_claim
            try:
                reconcile_settled_claim(c, authorize_source=authorize_source)
            except (PlanningError, frappe.DoesNotExistError) as exc:
                raise PlanningError(f'{item}: overlapping claim requires review before MTS planning ({exc})') from exc
            # Keep the original claim/identity intact. Completed receipts are
            # already in Bin; neither coverage nor expected supply is added.
            # Leave this MR outside covered_docs so the existing snapshot
            # reconciliation also retains its historical evidence trace.
            continue
        if c.native_doctype != 'Material Request' or not c.native_name:
            raise PlanningError(f'{item}: incomplete claim requires review')
        doc = frappe.get_doc('Material Request', c.native_name)
        if doc.docstatus == 2: continue
        if (doc.company != company or doc.material_request_type != 'Manufacture' or len(doc.items) != 1
            or doc.items[0].item_code != item or doc.items[0].warehouse != warehouse
            or str(doc.items[0].schedule_date) != due or Decimal(str(doc.items[0].qty)) != Decimal(str(c.covered_qty))):
            raise PlanningError(f'{item}: edited claim draft requires review')
        if doc.name in covered_docs:
            raise PlanningError(f'{item}: multiple claims refer to the same request; Needs Review')
        covered_docs.add(doc.name)
        if doc.docstatus == 1:
            from led_planning.adapters.mts_lineage import reconcile_submitted_request
            trace = reconcile_submitted_request(doc, c, authorize_source=authorize_source)
            out.append({'source':c.name,'qty':trace['unconverted_coverage'], 'kind':'submitted_request', 'lineage':trace})
        else:
            out.append({'source':c.name,'qty':str(c.covered_qty), 'kind':'draft_request'})
    return out, covered_docs


def _delivery_trace(row, warehouse, as_of_date, forecast_created, *, for_update=False):
    """Verify submitted deliveries against row-level SLE and forecast creation time."""
    lines = frappe.db.sql('''SELECT dni.name, dni.parent, dni.item_code, dni.warehouse, dni.stock_qty,
        dni.against_sales_order, dn.is_return, dn.creation, dn.posting_date, dn.posting_time
        FROM `tabDelivery Note Item` dni JOIN `tabDelivery Note` dn ON dn.name=dni.parent
        WHERE dni.so_detail=%s AND dn.docstatus=1''' + (' FOR UPDATE' if for_update else ''), row.name, as_dict=True)
    received, after_forecast, trace = Decimal(0), Decimal(0), []
    cutoff = frappe.utils.get_datetime(forecast_created) if forecast_created else None
    for line in lines:
        require_source_read('Delivery Note', line.parent)
        if (line.against_sales_order != row.parent or line.item_code != row.item_code or line.warehouse != warehouse
                or line.is_return or Decimal(str(line.stock_qty or 0)) <= 0 or str(line.posting_date) > str(as_of_date)):
            raise PlanningError(f'{line.parent}/{line.name}: delivery lineage or return requires Needs Review')
        ledger = (frappe.db.sql('''SELECT name,item_code,warehouse,actual_qty FROM `tabStock Ledger Entry`
            WHERE voucher_type='Delivery Note' AND voucher_no=%s AND voucher_detail_no=%s AND is_cancelled=0 FOR UPDATE''',
            (line.parent,line.name),as_dict=True) if for_update else
            frappe.get_all('Stock Ledger Entry', filters={'voucher_type':'Delivery Note','voucher_no':line.parent,
            'voucher_detail_no':line.name,'is_cancelled':0}, fields=['name','item_code','warehouse','actual_qty']))
        quantity = Decimal(str(line.stock_qty))
        if (len(ledger) != 1 or ledger[0].item_code != row.item_code or ledger[0].warehouse != warehouse
                or abs(Decimal(str(ledger[0].actual_qty)) + quantity) > Decimal('0.000001')):
            raise PlanningError(f'{line.parent}/{line.name}: delivery SLE mismatch; Needs Review')
        posting = frappe.utils.get_datetime(f'{line.posting_date} {line.posting_time}')
        creation = frappe.utils.get_datetime(line.creation)
        if cutoff and (posting > cutoff) != (creation > cutoff):
            raise PlanningError(f'{line.parent}: backdated delivery crosses forecast creation; Needs Review')
        received += quantity
        if cutoff and posting > cutoff: after_forecast += quantity
        trace.append({'delivery_note':line.parent,'detail':line.name,'ledger':ledger[0].name,
                      'qty':str(quantity),'after_forecast':posting > cutoff if cutoff else None})
    if abs(received - Decimal(str(row.delivered_qty or 0)) * Decimal(str(row.conversion_factor or 0))) > Decimal('0.000001'):
        raise PlanningError(f'{row.parent}/{row.name}: delivered quantity does not match SLE; Needs Review')
    return after_forecast, trace


def _sales_commitments(company, item, warehouse, as_of_date, forecast_created=None, reservations=()):
    """Import owner-linked, unreserved SO lines and proven delivery consumption."""
    from led_planning.adapters.historical_demand import review_commitments

    trusted_history = review_commitments(company, item, warehouse)
    rows = frappe.db.sql('''SELECT soi.name, soi.item_code, soi.parent, soi.qty, soi.stock_qty,
        soi.delivered_qty, soi.returned_qty, soi.conversion_factor, soi.delivery_date,
        soi.warehouse, soi.delivered_by_supplier, so.status
        FROM `tabSales Order Item` soi JOIN `tabSales Order` so ON so.name=soi.parent
        WHERE so.company=%(company)s AND so.docstatus=1 AND so.status != 'Cancelled'
        AND soi.item_code=%(item)s''', {'item':item,'company':company}, as_dict=True)
    commitments = []
    pending_reservations = {}
    for sre in reservations:
        if sre.get('item_code') != item or sre.get('warehouse') != warehouse:
            continue
        remaining = max(Decimal(0), Decimal(str(sre.get('reserved_qty') or 0)) - Decimal(str(sre.get('delivered_qty') or 0))
            - Decimal(str(sre.get('transferred_qty') or 0)) - Decimal(str(sre.get('consumed_qty') or 0)))
        if not remaining:
            continue
        if (sre.get('voucher_type') != 'Sales Order' or not sre.get('voucher_no') or not sre.get('voucher_detail_no')
                or sre.get('from_voucher_type')):
            raise PlanningError(f"{sre.get('name')}: reservation owner/lineage requires Needs Review")
        key = (sre['voucher_no'], sre['voucher_detail_no'])
        pending_reservations.setdefault(key, []).append((sre.get('name'),remaining))
    for row in rows:
        require_source_read('Sales Order', row.parent)
        if row.parent in trusted_history:
            continue
        qty = Decimal(str(row.qty or 0))
        delivered = Decimal(str(row.delivered_qty or 0))
        factor = Decimal(str(row.conversion_factor or 0))
        if not row.warehouse:
            raise PlanningError(f'{row.parent}/{row.name}: Sales Order warehouse missing; Needs Review')
        if row.warehouse != warehouse:
            continue
        if (row.status == 'On Hold' or row.delivered_by_supplier or Decimal(str(row.returned_qty or 0))
                or qty < 0 or delivered < 0 or delivered > qty or factor <= 0
                or abs(Decimal(str(row.stock_qty or 0)) - qty * factor) > Decimal('0.000001')):
            raise PlanningError(f'{row.parent}/{row.name}: Sales Order status, return or quantities require Needs Review')
        if row.status in ('Closed', 'Completed') and delivered < qty:
            raise PlanningError(f'{row.parent}/{row.name}: closed incomplete order requires Needs Review')
        delivered_after, trace = Decimal(0), []
        if delivered:
            if not forecast_created and row.delivery_date and str(row.delivery_date) > str(as_of_date):
                raise PlanningError(f'{row.parent}/{row.name}: forecast timestamp missing; Needs Review')
            delivered_after, trace = _delivery_trace(row, warehouse, as_of_date, forecast_created)
        remaining = (qty - delivered) * factor
        owned = pending_reservations.pop((row.parent, row.name), [])
        reserved = sum((amount for _,amount in owned), Decimal(0))
        if reserved > remaining:
            raise PlanningError(f'{row.parent}/{row.name}: reservation exceeds outstanding demand; Needs Review')
        forecast_consumption = remaining + delivered_after
        if remaining or (forecast_consumption and row.delivery_date and str(row.delivery_date) > str(as_of_date)):
            if not row.delivery_date:
                raise PlanningError(f'{row.parent}/{row.name}: Sales Order delivery date missing; Needs Review')
            commitment = {'source':f'Sales Order:{row.parent}:{row.name}', 'date':str(row.delivery_date),
                          'qty':str(remaining), 'reserved_qty':str(reserved) if reserved else '0'}
            if owned:
                commitment['reservations'] = [{'name':name,'qty':str(amount)} for name,amount in owned]
            if delivered:
                commitment.update({'forecast_consumption_qty':str(forecast_consumption),'deliveries':trace})
            commitments.append(commitment)
    if pending_reservations:
        raise PlanningError(f'{item}: reservation has no matching outstanding Sales Order line; Needs Review')
    return commitments


def _reconcile_planner_obligations(company, requests, snapshot):
    """Verify settled obligations in the full BOM scope without crediting supply."""
    from led_planning.adapters.mts_lineage import reconcile_completed_request
    from led_planning.adapters.purchase_lineage import reconcile_purchase_request
    from led_planning.services.mts_claim_approval import _verify_settled_approval

    purchases, manufacturing = [], []
    verified_claims, seen = set(), set()
    verify_approval = partial(_verify_settled_approval, snapshot)
    try:
        for request in sorted(requests, key=lambda row: row.name):
            if request.name in seen:
                continue
            seen.add(request.name)
            if request.docstatus != 1:
                raise PlanningError('Unsettled Material Request')
            if request.material_request_type == 'Purchase':
                trace = reconcile_purchase_request(request.name, company, snapshot, set(),
                                                   authorize_source=require_source_read,
                                                   verify_approval=verify_approval)
                if Decimal(trace['outstanding']) or trace['supplies']:
                    raise PlanningError('Unsettled purchase obligation')
                purchases.append(trace)
            elif request.material_request_type == 'Manufacture':
                trace = reconcile_completed_request(request.name, company, snapshot,
                                                    authorize_source=require_source_read,
                                                    verify_approval=verify_approval)
                manufacturing.append(trace)
            else:
                raise PlanningError('Unsupported Material Request')
            if not frappe.db.table_exists('LED MTS Allocation') or frappe.get_all(
                    'LED MTS Allocation', filters={'state': 'Active'}, pluck='name', limit=1,
                    or_filters={'source_claim': trace['claim'], 'source_name': request.name,
                                'source_row': trace['request_item']}):
                raise PlanningError('Unresolved allocation')
            verified_claims.add(trace['claim'])

        # Include orphan, stopped and out-of-link active claims that the MR
        # query cannot find. They cannot silently disappear from planning.
        active_claims = frappe.get_all('LED Replenishment Claim', filters={
            'company': company, 'warehouse': ['in', snapshot['warehouses']],
            'item_code': ['in', list(snapshot['boms'])], 'state': 'Active'}, pluck='name')
        active_claims = [name for name in active_claims if not excluded('LED Replenishment Claim', name)]
        if set(active_claims) != verified_claims | set(snapshot.get('mm_purchase_claims', [])):
            raise PlanningError('Unverified active claim')
    except frappe.PermissionError:
        raise frappe.PermissionError('MTS source document is not readable by this user.') from None
    except (PlanningError, frappe.DoesNotExistError, ValueError, DecimalException, TypeError,
            KeyError, AttributeError):
        raise frappe.ValidationError(
            'MTS could not verify settled Material Request and claim lineage. Needs Review.'
        ) from None

    snapshot['manufacturing_reconciliation'] = manufacturing
    return purchases


def _validate_open_obligations(company, items, warehouse, claimed_docs, planned_items=None, planning_warehouses=None, snapshot=None):
    requests = frappe.db.sql('''SELECT mri.item_code, mr.name, mr.docstatus, mr.material_request_type,
        EXISTS (SELECT 1 FROM `tabLED Replenishment Claim` claim
            WHERE claim.native_name=mr.name AND claim.native_doctype='Material Request'
            AND claim.state='Active' AND claim.demand_id LIKE %(mm_prefix)s) AS mm_purchase
        FROM `tabMaterial Request Item` mri
        JOIN `tabMaterial Request` mr ON mr.name=mri.parent
        WHERE mr.company=%(company)s AND mr.docstatus<2 AND mr.status NOT IN ('Stopped','Cancelled')
        AND mri.warehouse IN %(warehouses)s AND mri.item_code IN %(items)s ORDER BY mr.name, mri.idx''',
        {'company':company,'warehouses':tuple(planning_warehouses or [warehouse]),'items':tuple(planned_items or items),
         'mm_prefix': DEMAND_PREFIX + '%'}, as_dict=True)
    requests = [row for row in requests if not excluded('Material Request', row.name)]
    shared = [row for row in requests if getattr(row, 'mm_purchase', False) and row.material_request_type == 'Purchase'
              and row.item_code not in items]
    if snapshot is not None and shared:
        from led_planning.services.material_procurement import read_purchases, request_balances

        traces, blockers = read_purchases(company, snapshot, shared)
        if blockers:
            raise PlanningError(next(iter(blockers.values()))[0])
        names = {trace['request'] for trace in traces}
        requests = [row for row in requests if row.name not in names]
        snapshot['mm_purchase_claims'] = sorted(trace['claim'] for trace in traces)
        snapshot['mm_purchase_items'] = sorted({trace['item'] for trace in traces})
        snapshot['mm_purchase_requests'] = request_balances(traces)
        snapshot['source_documents'] = sorted(
            {('Material Request', name) for name in names}
            | {('Purchase Order', order['purchase_order']) for trace in traces for order in trace['orders']}
        )
    else:
        traces = []
    if _planner_projection():
        return traces + _reconcile_planner_obligations(company, requests, snapshot)
    purchase_traces = traces
    manufacturing_traces = []
    seen = set()
    authorize_source = _operational_source_authorizer()
    for r in requests:
        if authorize_source:
            authorize_source('Material Request', r.name)
        if r.name not in claimed_docs:
            if (snapshot is not None and r.docstatus == 1
                    and getattr(r,'material_request_type',None) == 'Manufacture'):
                if r.name not in seen:
                    from led_planning.adapters.mts_lineage import reconcile_completed_request
                    trace = reconcile_completed_request(r.name,company,snapshot,
                        authorize_source=authorize_source)
                    manufacturing_traces.append(trace);seen.add(r.name)
                continue
            if (snapshot is not None and r.docstatus == 1
                    and getattr(r,'material_request_type',None) == 'Purchase' and r.item_code not in items):
                if r.name not in seen:
                    from led_planning.adapters.purchase_lineage import reconcile_purchase_request
                    trace = reconcile_purchase_request(r.name,company,snapshot,{d['id'] for d in snapshot['demands']},
                        authorize_source=authorize_source)
                    purchase_traces.append(trace);seen.add(r.name)
                continue
            raise PlanningError(f'{r.item_code}: unmanaged or submitted Material Request {r.name} requires review')
    if snapshot is not None:
        snapshot['manufacturing_reconciliation'] = manufacturing_traces
    if snapshot is not None:
        snapshot['completed_manufacturing_requests'] = manufacturing_traces
    return purchase_traces


def _validate_reservations(rows, items, fg_warehouse):
    for row in rows:
        remaining = max(Decimal(0), Decimal(str(row.get('reserved_qty') or 0))
            - Decimal(str(row.get('delivered_qty') or 0)) - Decimal(str(row.get('transferred_qty') or 0))
            - Decimal(str(row.get('consumed_qty') or 0)))
        if not remaining:
            continue
        if row.get('from_voucher_type') == 'Work Order' or row.get('voucher_type') == 'Work Order':
            raise PlanningError('Work Order material reservation requires owner-aware reconciliation before MTS planning')
        if (row.get('item_code') in items and row.get('warehouse') == fg_warehouse
                and (row.get('voucher_type') != 'Sales Order' or row.get('from_voucher_type'))):
            raise PlanningError(f"{row.get('item_code')}: reserved FG requires owner-aware demand reconciliation")


def _single_bucket_delta_supported(entry, claims):
    """Narrow same-window delta with one proven submitted source.

    Other lifecycles retain the existing review guard until their writer has
    equivalent locked revalidation.
    """
    submitted = [c for c in claims if c.get('kind') == 'submitted_request']
    positive = [r for r in entry['forecast'] if Decimal(str(r['qty'])) > 0]
    due = date.fromisoformat(entry['as_of_date']) + timedelta(days=entry['lead_days'])
    return (len(submitted) == 1
            and len(positive) == 1 and date.fromisoformat(positive[0]['date']) >= due
            and not entry['commitments'] and not entry['receipts']
            and Decimal(entry['on_hand']) >= 0 and Decimal(entry['reserved']) == 0
            and entry['safety_stock'].get('type') == 'fixed'
            and Decimal(str(entry['safety_stock'].get('qty', 0))) == 0)


def snapshot(company, as_of_date, horizon_days, inputs):
    authorize_mts_request(company, inputs)
    config = inputs.get('mts')
    if not isinstance(config, dict): raise PlanningError('MTS configuration is required')
    if config.get('commitments') or inputs.get('confirmed_demands'):
        raise PlanningError('Explicit commitments require owner-aware ERPNext reconciliation and are not accepted in MTS mode')
    name = config.get('forecast_version')
    if not name: raise PlanningError('Approved forecast version is required')
    if is_limited_planner():
        ensure_mts_scope(company, inputs.get('warehouses', []), config.get('fg_warehouse'), name)
    _, meta = demands_from_version(name, company, as_of_date, stale_policy=config.get('stale_policy'))
    doc = frappe.get_doc('LED Forecast Version', name)
    rows = [r for r in json.loads(doc.forecast_json) if r['forecast_date'] >= str(as_of_date)]
    items = sorted(set(config.get('items') or [r['item_code'] for r in rows]))
    if not items or len(items) != len(set(items)) or len(items) > 50: raise PlanningError('Choose 1–50 distinct forecast items')
    wh = config.get('fg_warehouse')
    warehouses = inputs.get('warehouses', [])
    if wh not in warehouses: raise PlanningError('FG warehouse must be in planning warehouses')
    if str(as_of_date) != frappe.utils.nowdate():
        raise PlanningError('MTS requires today as as-of date: ERPNext stock is a current snapshot')
    per_item = config.get('policies') or {}
    placeholders = [{'id':'MTS-PRECHECK:'+item, 'item':item, 'qty':'1', 'date':str(as_of_date)} for item in items]
    with mts_erpnext_scope(company, warehouses):
        base = erp_snapshot(company, as_of_date, horizon_days, {'demands':placeholders, 'warehouses':warehouses, 'bom_overrides':inputs.get('bom_overrides', {})})
    _validate_reservations(base['reservation_snapshot'], items, wh)
    if frappe.db.get_single_value('Stock Settings', 'auto_indent'):
        raise PlanningError('Disable ERPNext automatic reorder or resolve overlap before MTS planning')
    for issue in base['exceptions']:
        if issue.get('item') in base['boms'] and any(term in issue.get('reason', '') for term in ('Linked Work Order', 'has no completion date', 'has no receipt date', 'over-reserved', 'Negative')):
            raise PlanningError(f"{issue['item']}: ambiguous supply or stock requires review: {issue['reason']}")
    for item, bom in base['boms'].items():
        base['policies'][item]['action'] = 'Manufacture' if bom else 'Purchase'
        base['policies'][item]['policy_source'] = 'MTS explicit BOM-based override'
    result, demand, covered_docs = [], [], set()
    for item in items:
        if not base['boms'].get(item): raise PlanningError(f'{item}: finished good must have a submitted BOM')
        params = dict(config.get('default_policy') or {}); params.update(per_item.get(item) or {})
        lead = params.get('lead_days', 7)
        protection = int(params.get('review_days',7)) + int(lead)
        required_dates = {str(date.fromisoformat(str(as_of_date))+timedelta(days=n)) for n in range(1,protection+1)}
        actual_dates = {r['forecast_date'] for r in rows if r['item_code']==item}
        if not required_dates <= actual_dates:
            raise PlanningError(f'{item}: insufficient remaining forecast coverage for {protection}-day protection period; generate a new version')
        if isinstance(lead,bool) or not isinstance(lead,int) or lead<0: raise PlanningError('Lead days must be a nonnegative integer')
        # MTS sets the receipt date; the Item master sets manufacturing duration.
        item_lead = base['policies'][item].get('lead_days', 0)
        base['policies'][item]['lead_time_source'] = 'Item'
        due = str(date.fromisoformat(str(as_of_date)) + timedelta(days=lead))
        if lead > int(horizon_days): raise PlanningError('Lead time exceeds MRP horizon')
        identity = f'MTS:{wh}:{item}:{due}'
        claim_rows, docs = _live_claims(company,item,wh,identity,due); covered_docs |= docs
        # Other owners' active assignments cannot be silently reused by this
        # obligation. Cross-owner allocation is outside this planning scope.
        persisted = {}
        if claim_rows and frappe.db.table_exists('LED MTS Allocation'):
            active_allocations = frappe.get_all('LED MTS Allocation',
                filters={'source_claim':['in',[c['source'] for c in claim_rows]],'state':'Active'},
                fields=['source_claim','allocation_owner','allocated_qty'])
            for allocation in active_allocations:
                amount=Decimal(str(allocation.allocated_qty))
                if not amount.is_finite() or amount <= 0:
                    raise PlanningError(f'{item}: invalid active allocation quantity; Needs Review')
                totals=persisted.setdefault(allocation.source_claim,{'current':Decimal(0),'other':Decimal(0)})
                totals['current' if allocation.allocation_owner == identity else 'other'] += amount
        for c in claim_rows:
            c['source_eligible_qty']=c['qty']
            other=persisted.get(c['source'],{}).get('other',Decimal(0))
            c['qty']=str(max(Decimal(0),Decimal(c['qty'])-other))
        bins = [b for b in base['bin_snapshot'] if b['item']==item and b['warehouse']==wh]
        actual = sum((Decimal(b['actual']) for b in bins),Decimal(0)); reserved = sum((Decimal(b['sre_reserved']) for b in bins),Decimal(0))
        # Without source-level linkage to confirmed demand, reservation/forecast
        # overlap is ambiguous; do not silently double count it.
        if any(abs(Decimal(b['bin_reserved_stock']) - Decimal(b['sre_reserved'])) > Decimal('0.000001') for b in bins):
            raise PlanningError(f'{item}: Bin and SRE reservation totals disagree; Needs Review')
        receipts = [s for s in base['supplies'] if s['item']==item]
        # WO and PO rows were scoped by the base snapshot's warehouses; requiring
        # FG as the only finished-product warehouse avoids cross-location pooling.
        for s in receipts:
            if s['source'].startswith('Purchase Order:'): raise PlanningError(f'{item}: purchased FG receipt requires ownership review')
            if s['source'].startswith('Work Order:'):
                work_order = s['source'].split(':', 1)[1]
                if frappe.db.get_value('Work Order', work_order, 'fg_warehouse') != wh:
                    raise PlanningError(f'{item}: Work Order receipt belongs to a different warehouse')
        # Forecast versions created directly as approved and never modified have
        # a provable immutable cutoff. Edited/approved-later versions lack an
        # approval timestamp and cannot support future-dated delivered demand.
        cutoff = doc.creation if str(doc.creation) == str(doc.modified) else None
        commitments = _sales_commitments(company, item, wh, as_of_date, cutoff, base['reservation_snapshot'])
        overdue_receipts = [s for s in receipts if str(s['date']) < str(as_of_date)]
        receipts = [s for s in receipts if str(s['date']) >= str(as_of_date)]
        entry = {'as_of_date':str(as_of_date),'review_days':params.get('review_days',7),'lead_days':lead,
                 'forecast':[{'date':r['forecast_date'],'qty':r['forecast_qty']} for r in rows if r['item_code']==item],
                 'on_hand':str(actual),'reserved':str(reserved),'commitments':commitments, 'receipts':receipts,
                 'safety_stock':params.get('safety_stock',{'type':'fixed','qty':0}),
                 'order_multiple':params.get('order_multiple',1),'draft_claims':claim_rows}
        out=calculate(entry); out.update({'item':item,'warehouse':wh,'demand_id':identity,'input':entry,
            'production_release_date': str(date.fromisoformat(due) - timedelta(days=item_lead))})
        protection_end = date.fromisoformat(str(as_of_date)) + timedelta(days=out['protection_days'])
        timed_commitments = []
        for c in commitments:
            unreserved = Decimal(c['qty']) - Decimal(c.get('reserved_qty',0))
            if date.fromisoformat(c['date']) > protection_end:
                timed_commitments.append({'source':c['source'],'date':str(protection_end),
                    'qty':str(unreserved),'consumes_forecast':False})
            else:
                timed_commitments.append({'source':c['source'],'date':c['date'],'qty':str(unreserved),
                    'forecast_consumption_qty':str(c.get('forecast_consumption_qty',c['qty']))})
        time_input = {'as_of_date':str(as_of_date),'protection_end':str(protection_end),
            'required_receipt_date':due,'eligible_on_hand':out['eligible_on_hand'],
            'safety_stock':out['safety_stock'],'order_multiple':out['order_multiple'],
            'forecasts':[{'date':r['forecast_date'],'origin':str(doc.forecast_origin),
                'version':doc.name,'qty':r['forecast_qty']} for r in rows if r['item_code']==item],
            'commitments':timed_commitments,
            'firm_receipts':[{'source':s['source'],'date':s['date'],'qty':s['qty']} for s in receipts],
            'draft_coverage':[{'source':c['source'],'date':due,'qty':c['qty']} for c in claim_rows if c.get('kind')=='draft_request'],
            'submitted_coverage':[{'source':c['source'],'date':due,'qty':c['qty']} for c in claim_rows if c.get('kind')=='submitted_request']}
        # An explicit scenario is needed to relate economic demand across
        # forecast revisions. This trace alone does not authorize cross-window
        # allocation; the existing ownership and writer guards remain in force.
        if config.get('demand_scenario') is not None:
            time_input['daily_identity_scope'] = {'company':company, 'item':item,
                'warehouse':wh, 'scenario':config['demand_scenario']}
        out['time_phased'] = calculate_time_phased(time_input)
        # Coverage stays planning supply. Report each source's unused balance
        # separately; physical stock has already been consumed in the trace.
        used_by_source = {}
        for allocation in out['time_phased']['allocations']:
            if allocation['source_kind'] in ('draft', 'submitted'):
                used_by_source[allocation['source']] = used_by_source.get(allocation['source'], Decimal(0)) + Decimal(allocation['qty'])
        out['coverage_sources'] = []
        for c in claim_rows:
            totals=persisted.get(c['source'],{'current':Decimal(0),'other':Decimal(0)})
            source_eligible=Decimal(c['source_eligible_qty']);effective=Decimal(c['qty'])
            active=totals['current']+totals['other']
            out['coverage_sources'].append({'claim':c['source'],'kind':c['kind'],'eligible_qty':str(source_eligible),
                'effective_coverage_qty':str(effective), 'other_owner_qty':str(totals['other']),
                'allocated_to_projection':str(used_by_source.get(c['source'],Decimal(0))),
                'unallocated_planning_qty':str(max(Decimal(0),effective-used_by_source.get(c['source'],Decimal(0)))),
                'persisted_active_qty':str(active),
                'effective_persisted_qty':str(min(totals['current'],effective)),
                'persisted_over_eligible':str(max(Decimal(0),active-source_eligible))})
        ownership_conflict=any(Decimal(row['other_owner_qty']) > 0 for row in out['coverage_sources'])
        over_eligible=any(Decimal(row['persisted_over_eligible']) > 0 for row in out['coverage_sources'])
        out['allocation_reconciliation_required'] = ownership_conflict or over_eligible
        if ownership_conflict:
            out['warnings'].append('Coverage assigned to another obligation is excluded; resolve ownership before approval or draft')
        if over_eligible:
            out['warnings'].append('Active allocations exceed current source coverage; reconcile the affected MTS source before approval or draft')
        out['dated_additional_qty'] = out['time_phased']['additional_qty']
        out['overdue_receipts_requiring_review'] = overdue_receipts
        out['unverified_overdue_qty'] = str(sum((Decimal(s['qty']) for s in overdue_receipts),Decimal(0)))
        if Decimal(out['time_phased']['shortage_before_receipt']) > 0:
            out['warnings'].append('Projected shortage before proposed receipt; review earlier supply or demand')
        result.append(out)
        submitted = any(r.get('kind') == 'submitted_request' for r in claim_rows)
        out['planning_coverage'] = out['draft_claim_coverage']
        out['unrounded_incremental_qty'] = str(max(Decimal(0), Decimal(out['unrounded_obligation']) - Decimal(out['planning_coverage'])))
        out['draft_claim_coverage'] = str(sum((Decimal(r['qty']) for r in claim_rows if r.get('kind') == 'draft_request'), Decimal(0)))
        out['submitted_request_coverage'] = str(sum((Decimal(r['qty']) for r in claim_rows if r.get('kind') == 'submitted_request'), Decimal(0)))
        out['existing_request_coverage'] = str(Decimal(out['draft_claim_coverage']) + Decimal(out['submitted_request_coverage']))
        out['completed_manufacturing_qty'] = str(sum((Decimal(wo['produced']) for r in claim_rows
            if r.get('kind') == 'submitted_request' for wo in r['lineage']['work_orders']), Decimal(0)))
        out['unallocated_planning_qty'] = str(sum((Decimal(row['unallocated_planning_qty'])
            for row in out['coverage_sources']), Decimal(0)))
        aggregate_excess = max(Decimal(0), Decimal(out['planning_coverage']) - Decimal(out['unrounded_obligation']))
        dated_excess = Decimal(out['time_phased']['excess_planning_coverage_at_end'])
        out['aggregate_excess_planning_coverage'] = str(aggregate_excess)
        out['excess_planning_coverage'] = str(min(aggregate_excess, dated_excess))
        out['excess_draft_coverage'] = str(min(Decimal(out['draft_claim_coverage']), Decimal(out['excess_planning_coverage'])))
        if dated_excess < aggregate_excess:
            out['warnings'] = [w for w in out['warnings'] if 'coverage exceeds the present target' not in w]
            out['warnings'].append('Some coverage appears excess in aggregate but is needed for dated demand; review')
        if submitted:
            out['warnings'] = [w.replace('draft coverage', 'planning coverage') for w in out['warnings']]
        out['has_submitted_request_coverage'] = submitted
        timing_unsafe = Decimal(out['time_phased']['additional_qty']) > Decimal(out['new_replenishment_qty'])
        reasons = []
        if ownership_conflict:
            reasons.append('Active allocation belongs to another obligation; ownership requires review')
        if overdue_receipts:
            reasons.append('Overdue receipt excluded from supply; verify its status and date')
        delta_supported = submitted and warehouses == [wh] and _single_bucket_delta_supported(entry, claim_rows)
        out['single_bucket_delta_supported'] = delta_supported
        if submitted and Decimal(out['new_replenishment_qty']) > 0 and not delta_supported:
            reasons.append('Submitted delta lifecycle requires review outside the supported single-bucket case')
        if timing_unsafe:
            reasons.append(f"Dated supply leaves an uncovered requirement of {out['dated_additional_qty']}")
        if reasons:
            out['status'] = 'Needs Review'
            out['blocked_additional_qty'] = str(max(Decimal(out['new_replenishment_qty']),Decimal(out['dated_additional_qty'])))
            base['exceptions'].extend({'item':item, 'reason':f'{reason}; Needs Review'} for reason in reasons)
        else:
            out['status'] = 'Ready'
        # Existing submitted MR is not a draft and cannot be re-created via
        # the legacy claim service. A fully covered obligation needs no new MRP root.
        quantity = (Decimal(0) if out['status']=='Needs Review' else Decimal(out['new_replenishment_qty']) if submitted else Decimal(out['total_replenishment_obligation']))
        if quantity>0: demand.append({'id':identity,'item':item,'qty':str(quantity),'date':due,'priority':0})
    base['demands']=demand
    purchases = _validate_open_obligations(company,items,wh,covered_docs,list(base['boms']),warehouses,snapshot=base)
    verified = {s for trace in purchases for s in trace['validated_sources']}
    base['exceptions'] = [issue for issue in base['exceptions'] if issue.get('supply_source') not in verified]
    for issue in base['exceptions']:
        if 'Linked Purchase Order' in issue.get('reason',''):
            raise PlanningError(f"{issue['item']}: {issue['reason']}; Needs Review")
    existing_sources = {s['source'] for s in base['supplies']}
    for trace in purchases:
        for supply in trace['supplies']:
            if supply['source'] in existing_sources:
                raise PlanningError('Duplicate confirmed purchase supply; Needs Review')
            existing_sources.add(supply['source']);base['supplies'].append(supply)
    base['purchase_reconciliation']=purchases
    # FG stock and receipts already entered the inventory-position calculation.
    # They must not be consumed a second time when exploding the net obligation.
    for item in items: base['available_stock'][item]='0'
    base['supplies']=[s for s in base['supplies'] if s['item'] not in items]
    base['demands']=demand
    base['forecast_version']=meta
    base['mts']={'items':result,'forecast_version':meta,'fg_warehouse':wh,
        'assumptions':['FG inventory and dated receipts netted once before MRP',
          'Draft claim covers a native obligation; it is not stock or a receipt',
          'Sales Orders and direct Sales Order reservations are attributed by order item; ambiguous reservations and submitted MR lineage require review',
          'Material/capacity feasibility is not guaranteed',
          'No automatic inspection of native Item reorder rules; disable overlapping reorder rules before operation']}
    if _planner_projection():
        _publish_planner_evidence(base)
    return base


def _publish_planner_evidence(snapshot):
    """Bind the private proof to the digest without publishing its references."""
    purchases = snapshot.pop('purchase_reconciliation')
    manufacturing = snapshot.pop('manufacturing_reconciliation')
    snapshot.pop('mm_purchase_claims', None)
    deliveries = []
    for item in snapshot['mts']['items']:
        for commitment in item['input']['commitments']:
            deliveries.extend(commitment.pop('deliveries', ()))
    snapshot['mts']['lineage_summary'] = {
        'settled_purchase_requests': len(purchases),
        'settled_manufacturing_requests': len(manufacturing),
        'completed_manufacturing_qty': str(sum((Decimal(row['completed_qty']) for row in manufacturing),
                                               Decimal(0))),
    }
    snapshot['lineage_digest'] = _digest({'purchase': purchases, 'manufacture': manufacturing,
                                          'delivery': deliveries})


def plan_snapshot(snap):
    if not snap['demands']:
        return {'requirements':[], 'shortages':[], 'recommendations':[], 'exceptions':snap['exceptions'],
                'assumptions':['No positive MTS obligation'], 'mts':snap['mts']}
    from led_planning.engine.timed import plan
    result = plan(snap)
    result['mts'] = snap['mts']
    if snap.get('mm_purchase_requests'):
        result['purchase_coverage'] = allocate_request_coverage(result['recommendations'], snap['mm_purchase_requests'])
    return result


def _material_readiness(result, snap):
    coverage = result.get('purchase_coverage', {})
    counts = {item['demand_id']: {'item': item['item'], 'purchase_shortages': 0, 'covered_by_requests': 0,
        'overdue_releases': 0, 'late_supplies': 0, 'evaluated': False} for item in result['mts']['items']}
    for index, rec in enumerate(result['recommendations']):
        row = counts[rec['demand_id']]
        row['evaluated'] = True
        row['overdue_releases'] += rec['release_date'] < snap['as_of_date']
        if rec['action'] == 'Purchase':
            row['purchase_shortages'] += 1
            row['covered_by_requests'] += bool(coverage.get(str(index), {}).get('requests'))
    for req in result['shortages']:
        counts[req['demand_id']]['late_supplies'] += bool(req.get('late_supply'))
    for demand in snap['demands']:
        counts[demand['id']]['evaluated'] = True
    return list(counts.values())


def _digest(snap):
    return hashlib.sha256(json.dumps(snap, sort_keys=True, separators=(',', ':'), default=str).encode()).hexdigest()


@frappe.whitelist()
def preview(company, as_of_date, horizon_days, inputs):
    frappe.has_permission('LED MRP Run', ptype='create', throw=True)
    if isinstance(inputs,str): inputs=json.loads(inputs)
    snap=snapshot(company,as_of_date,int(horizon_days),inputs)
    result=plan_snapshot(snap)
    return {'mts':result['mts'], 'snapshot_digest':_digest(snap), 'requirement_count':len(result['requirements']),
            'shortage_count':len(result['shortages']), 'recommendation_count':len(result['recommendations']),
            'exceptions':result['exceptions'], 'material_readiness': _material_readiness(result, snap)}


@frappe.whitelist()
def create_mrp(company, as_of_date, horizon_days, inputs, snapshot_digest):
    frappe.has_permission('LED MRP Run', ptype='create', throw=True)
    if isinstance(inputs,str): inputs=json.loads(inputs)
    current = snapshot(company, as_of_date, int(horizon_days), inputs)
    if not snapshot_digest or _digest(current) != snapshot_digest:
        frappe.throw('Inventory or planning inputs changed since preview; calculate and review again.')
    if not current['demands'] and any(x.get('status') == 'Needs Review' for x in current['mts']['items']):
        frappe.throw('No transferable recommendation: one or more items require review.')
    doc=frappe.get_doc({'doctype':'LED MRP Run','title':f'MTS inventory planning {as_of_date}',
        'mode':'ERPNext','company':company,'as_of_date':as_of_date,'horizon_days':int(horizon_days),'input_json':json.dumps(inputs)})
    doc.insert(); result=doc.execute_planning()
    if _digest(json.loads(doc.snapshot_json)) != snapshot_digest:
        frappe.throw('Inventory or planning inputs changed during transfer; calculate and review again.')
    reconciled = []
    decisions = result['mts']['items']
    if (not current['demands'] and len(decisions) == 1 and decisions[0].get('single_bucket_delta_supported')
            and decisions[0].get('status') == 'Ready'):
        from led_planning.services.mts_delta import reconcile_covered
        try:
            reconciled = reconcile_covered(doc, decisions[0])
        except PlanningError as exc:
            frappe.throw(str(exc))
    return {'run':doc.name, 'mts':result['mts'], 'recommendations':len(result['recommendations']),
            'reconciled_allocations':reconciled}
