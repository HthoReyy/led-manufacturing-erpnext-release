"""Read-only reconciliation of direct, MRP-owned component purchasing.

Receipts are already in Bin. Only proven outstanding PO quantities are supply.
Unordered MR residuals are not firm supply and remain blocked for review.
"""
import json
from decimal import Decimal

import frappe
from led_planning.engine.explosion import PlanningError

TOL = Decimal('0.000001')


def _q(value):
    q = Decimal(str(value or 0))
    if not q.is_finite() or q < 0:
        raise PlanningError('Invalid procurement quantity; Needs Review')
    return q


def reconcile_purchase_request(name, company, snapshot, owners, *, authorize_source=None, verify_approval=None,
                               material_pool=False):
    if authorize_source:
        authorize_source('Material Request', name)
    doc = frappe.get_doc('Material Request', name)
    def fail(reason):
        raise PlanningError(f'{name}: {reason}; Needs Review')
    if (doc.docstatus != 1 or doc.company != company or doc.material_request_type != 'Purchase'
            or doc.status in ('Stopped', 'Cancelled') or doc.amended_from or len(doc.items) != 1):
        fail('unsupported Purchase Material Request lifecycle')
    line = doc.items[0]
    if (line.item_code not in snapshot['boms'] or snapshot['boms'][line.item_code] is not None
            or line.warehouse not in snapshot['warehouses']
            or any(line.get(f) for f in ('production_plan','material_request_plan_item','sales_order','sales_order_item','project'))):
        fail('component scope or external demand ownership is ambiguous')
    claims = frappe.get_all('LED Replenishment Claim', filters={'native_doctype':'Material Request',
        'native_name':name, 'state':'Active'}, fields=['name','company','action','item_code','warehouse',
        'covered_qty','source_run','recommendation_index','demand_id','requirement_date',
        'identity_key','base_key','state','native_doctype','native_name'])
    if len(claims) != 1:
        fail('unmanaged or ambiguous purchase claim')
    claim = claims[0]
    if authorize_source:
        authorize_source('LED Replenishment Claim', claim.name)
    requested = _q(line.stock_qty)
    if (requested <= 0 or claim.company != company or claim.action != 'Purchase'
            or claim.item_code != line.item_code or claim.warehouse != line.warehouse
            or abs(_q(claim.covered_qty)-requested)>TOL or str(claim.requirement_date)!=str(line.schedule_date)):
        fail('purchase claim no longer matches MR line')
    approval_digest = verify_approval(doc, claim) if verify_approval else None
    if not verify_approval:
        if authorize_source:
            authorize_source('LED MRP Run', claim.source_run)
        _check_purchase_approval(doc, claim, line, requested, fail)
    # Include malformed links by either parent MR or exact MR child reference.
    orders = frappe.get_all('Purchase Order Item',or_filters={'material_request':name,
        'material_request_item':line.name}, fields=['name','parent','item_code','warehouse','qty','stock_qty',
        'received_qty','conversion_factor','schedule_date','material_request','material_request_item',
        'sales_order','production_plan','project','delivered_by_supplier'])
    ordered = Decimal(0); received = Decimal(0); supplies=[]; traces=[]; validated_sources=[]
    for row in orders:
        po = frappe.get_doc('Purchase Order',row.parent)
        if po.docstatus==2: continue
        if authorize_source:
            authorize_source('Purchase Order', po.name)
        if po.docstatus == 0 and material_pool:
            continue
        if po.docstatus!=1:
            fail(f'{po.name}: draft PO requires review before replanning')
        if (po.company!=company or po.is_subcontracted or po.amended_from
                or po.status in ('Closed','Cancelled','On Hold') or row.material_request!=name
                or row.material_request_item!=line.name or row.item_code!=line.item_code
                or row.warehouse!=line.warehouse or row.delivered_by_supplier
                or row.sales_order or row.production_plan or row.project):
            fail(f'{po.name}/{row.name}: ambiguous Purchase Order lineage')
        factor=_q(row.conversion_factor); quantity=_q(row.stock_qty)
        if factor<=0 or abs(_q(row.qty)*factor-quantity)>TOL:
            fail('PO unit conversion mismatch')
        accepted=Decimal(0); receipt_trace=[]
        receipts=frappe.get_all('Purchase Receipt Item',or_filters={'purchase_order_item':row.name,'material_request':name,
            'material_request_item':line.name},fields=['name','parent','item_code','warehouse','qty','stock_qty',
            'conversion_factor','rejected_qty','purchase_order','purchase_order_item','material_request','material_request_item'])
        for receipt in receipts:
            pr=frappe.get_doc('Purchase Receipt',receipt.parent)
            if pr.docstatus==2: continue
            # A sibling PO can share the MR child; its receipt is checked on that PO.
            if receipt.purchase_order_item!=row.name:
                if any(o.name==receipt.purchase_order_item for o in orders): continue
                fail('receipt references an unknown PO child')
            if authorize_source:
                authorize_source('Purchase Receipt', pr.name)
            if (pr.docstatus!=1 or pr.company!=company or pr.is_return or pr.amended_from
                    or receipt.purchase_order!=po.name or receipt.material_request!=name
                    or receipt.material_request_item!=line.name or receipt.item_code!=line.item_code
                    or receipt.warehouse!=line.warehouse or _q(receipt.rejected_qty)):
                fail(f'{pr.name}/{receipt.name}: receipt/return lineage requires review')
            qty=_q(receipt.stock_qty)
            if _q(receipt.conversion_factor)<=0 or abs(_q(receipt.qty)*_q(receipt.conversion_factor)-qty)>TOL:
                fail('receipt conversion mismatch')
            ledger=frappe.get_all('Stock Ledger Entry',filters={'voucher_type':'Purchase Receipt',
                'voucher_no':pr.name,'voucher_detail_no':receipt.name,'is_cancelled':0},
                fields=['name','item_code','warehouse','actual_qty'])
            if (len(ledger)!=1 or ledger[0].item_code!=line.item_code or ledger[0].warehouse!=line.warehouse
                    or abs(_q(ledger[0].actual_qty)-qty)>TOL):
                fail(f'{pr.name}/{receipt.name}: receipt does not match Stock Ledger')
            accepted+=qty;receipt_trace.append({'receipt':pr.name,'detail':receipt.name,'ledger':ledger[0].name,'accepted':str(qty)})
        if accepted>quantity+TOL or abs(_q(row.received_qty)*factor-accepted)>TOL:
            fail(f'{po.name}: received counter differs from verified receipts')
        pending=max(Decimal(0),quantity-accepted)
        source=f'Purchase Order:{po.name}:{row.name}'
        if pending:
            if not material_pool and claim.demand_id not in owners:
                fail('outstanding PO belongs to a different planning obligation')
            if not row.schedule_date or (not material_pool and str(row.schedule_date)<snapshot['as_of_date']):
                fail('outstanding PO is overdue or undated; verify delivery date')
            supplies.append({'item':line.item_code,'qty':str(pending),'date':str(row.schedule_date),'source':source})
        validated_sources.append(source)
        traces.append({'purchase_order':po.name,'detail':row.name,'ordered':str(quantity),
                       'received':str(accepted),'outstanding':str(pending),'receipts':receipt_trace})
        ordered+=quantity;received+=accepted
    if ordered>requested+TOL or abs(_q(line.ordered_qty)-ordered)>TOL or abs(_q(line.received_qty)-received)>TOL:
        fail('MR quantities differ from verified PO/PR totals')
    if requested-ordered>TOL and not material_pool:
        fail(f'unordered request residual {requested-ordered} is not confirmed supply; complete purchasing or review')
    trace = {'request':name,'request_item':line.name,'claim':claim.name,'item':line.item_code,
        'warehouse':line.warehouse,'requested':str(requested),'received':str(received),
        'outstanding':str(ordered-received),'supplies':supplies,'validated_sources':validated_sources,'orders':traces}
    if approval_digest:
        trace['approval_digest'] = approval_digest
    if material_pool:
        trace['unconverted'] = str(max(Decimal(0), requested - ordered))
    return trace


def _check_purchase_approval(doc, claim, line, requested, fail):
    run = frappe.get_doc('LED MRP Run', claim.source_run)
    try:
        index = int(claim.recommendation_index)
        if index < 0: raise ValueError()
        rec = json.loads(run.result_json)['recommendations'][index]
        review = json.loads(run.review_json or '{}').get(str(index), {})
        if (run.company != doc.company or run.status != 'Calculated' or run.is_invalid
                or rec['item'] != line.item_code or rec['action'] != 'Purchase'
                or rec.get('demand_id') != claim.demand_id or str(rec['date']) != str(line.schedule_date)
                or _q(rec['qty']) < requested or review.get('status') != 'Approved' or review.get('draft') != doc.name):
            raise ValueError()
    except (ValueError, KeyError, IndexError, TypeError):
        fail('source MRP approval/ownership mismatch')
