"""Single-bucket MTS delta in the existing recommendation/draft transaction.

Supported scope: one submitted, directly-owned MR with proven completed WOs,
one positive forecast day, no reservations, Sales Orders or scheduled supply.
Other cases remain guarded by the MTS adapter. No explicit commit is performed.
"""
import json
from decimal import Decimal, ROUND_CEILING
import frappe
from led_planning.engine.explosion import PlanningError
from led_planning.adapters.mts_lineage import reconcile_submitted_request
from led_planning.services.replenishment import _hash, _lock_obligation, allocation_scope, base_identity
from led_planning.services.mts_allocation import assign, release_demand


def _q(value):
    return Decimal(str(value or 0))


def _draft_owned(claim, doc):
    if (doc.docstatus != 0 or doc.status in ('Stopped','Cancelled') or doc.amended_from
            or doc.company != claim.company or doc.material_request_type != 'Manufacture'
            or len(doc.items) != 1):
        raise PlanningError('Draft lifecycle changed; recalculate and review')
    line = doc.items[0]
    if (line.item_code != claim.item_code or line.warehouse != claim.warehouse
            or str(line.schedule_date) != str(claim.requirement_date)
            or _q(line.stock_qty) != _q(claim.covered_qty)):
        raise PlanningError('Draft no longer matches its claim; recalculate and review')
    source = frappe.get_doc('LED MRP Run', claim.source_run, for_update=True)
    try:
        i=int(claim.recommendation_index)
        if i < 0: raise ValueError('negative index')
        recommendation=json.loads(source.result_json)['recommendations'][i]
        review=json.loads(source.review_json or '{}').get(str(i),{})
        if (source.company != claim.company or source.status != 'Calculated' or source.is_invalid
                or recommendation['item'] != claim.item_code or recommendation['action'] != claim.action
                or str(recommendation['date']) != str(claim.requirement_date)
                or recommendation.get('demand_id') != claim.demand_id
                or _q(recommendation['qty']) < _q(claim.covered_qty)
                or review.get('status') != 'Approved' or review.get('draft') != doc.name):
            raise ValueError('source does not own draft')
    except (ValueError, KeyError, TypeError, IndexError):
        raise PlanningError('Draft ownership requires review') from None


def _validate_scope(run, rec, warehouse, decision):
    """Lock and re-read every input accepted by this restricted case."""
    item=rec['item']; company=run.company; entry=decision['input']; demand=decision['demand_id']
    if (warehouse != decision['warehouse'] or rec['demand_id'] != demand
            or str(rec['date']) != decision['required_receipt_date'] or str(run.as_of_date) != frappe.utils.nowdate()):
        raise PlanningError('Scope or planning date changed; recalculate and review')
    _lock_obligation(allocation_scope(company,item,warehouse))
    forecasts=frappe.get_doc('LED Forecast Version',json.loads(run.input_json)['mts']['forecast_version'],for_update=True)
    if forecasts.company != company or forecasts.status != 'Approved' or str(forecasts.forecast_origin) != str(run.as_of_date):
        raise PlanningError('Forecast is no longer approved; recalculate and review')
    current=[{'date':r['forecast_date'],'qty':r['forecast_qty']} for r in json.loads(forecasts.forecast_json) if r['item_code']==item]
    if current != entry['forecast']:
        raise PlanningError('Forecast changed; recalculate and review')
    positive=[r for r in current if _q(r['qty'])>0]
    if (len(positive)!=1 or str(positive[0]['date']) < str(rec['date'])
            or entry['commitments'] or entry['receipts'] or _q(entry['reserved'])
            or entry['safety_stock'].get('type')!='fixed' or _q(entry['safety_stock'].get('qty'))):
        raise PlanningError('Delta exceeds the supported single-bucket scope; Needs Review')
    checks=[
        ('''SELECT name FROM `tabStock Reservation Entry` WHERE item_code=%s AND warehouse=%s AND docstatus=1 AND status NOT IN ('Closed','Delivered','Cancelled') FOR UPDATE''',(item,warehouse)),
        ('''SELECT poi.name FROM `tabPurchase Order Item` poi JOIN `tabPurchase Order` po ON po.name=poi.parent WHERE poi.item_code=%s AND poi.warehouse=%s AND po.company=%s AND po.docstatus=1 AND po.status!='Cancelled' AND poi.qty>poi.received_qty FOR UPDATE''',(item,warehouse,company)),
    ]
    bins=frappe.db.sql('''SELECT actual_qty,reserved_stock FROM `tabBin`
        WHERE item_code=%s AND warehouse=%s FOR UPDATE''',(item,warehouse),as_dict=True)
    actual=sum((_q(b.actual_qty) for b in bins),Decimal(0))
    if actual != _q(entry['on_hand']) or any(_q(b.reserved_stock) for b in bins):
        raise PlanningError('FG stock or reservation changed; recalculate and review')
    for sql,params in checks:
        if frappe.db.sql(sql,params):
            raise PlanningError('Inventory, demand, reservation or firm supply changed; recalculate and review')
    # Fully delivered pre-planning demand is permitted only when each delivery
    # is verified against its native row and ledger, under locking reads.
    sales=frappe.db.sql('''SELECT soi.name,soi.parent,soi.item_code,soi.warehouse,soi.qty,soi.stock_qty,
        soi.delivered_qty,soi.returned_qty,soi.conversion_factor,soi.delivery_date,soi.delivered_by_supplier,
        so.status FROM `tabSales Order Item` soi JOIN `tabSales Order` so ON so.name=soi.parent
        WHERE soi.item_code=%s AND soi.warehouse=%s AND so.company=%s AND so.docstatus=1
        AND so.status!='Cancelled' FOR UPDATE''',(item,warehouse,company),as_dict=True)
    from led_planning.adapters.mts import _delivery_trace
    cutoff=forecasts.creation if str(forecasts.creation)==str(forecasts.modified) else None
    for row in sales:
        qty=_q(row.qty); factor=_q(row.conversion_factor)
        if (row.status=='On Hold' or row.delivered_by_supplier or _q(row.returned_qty)
                or qty<=0 or factor<=0 or _q(row.delivered_qty)!=qty
                or abs(_q(row.stock_qty)-qty*factor)>Decimal('0.000001')
                or not row.delivery_date or str(row.delivery_date)>str(run.as_of_date)):
            raise PlanningError('Outstanding or ambiguous Sales Order requires review')
        _delivery_trace(row,warehouse,run.as_of_date,cutoff,for_update=True)
    claim_names=frappe.db.sql('''SELECT name FROM `tabLED Replenishment Claim`
        WHERE company=%s AND item_code=%s AND warehouse=%s AND state='Active' ORDER BY name FOR UPDATE''',
        (company,item,warehouse),as_dict=True)
    live=[]; submitted=[]; native_names=set(); source_orders=set()
    for row in claim_names:
        claim=frappe.get_doc('LED Replenishment Claim',row.name,for_update=True)
        if (claim.action!='Manufacture' or claim.demand_id!=demand or str(claim.requirement_date)!=str(rec['date'])
                or claim.native_doctype!='Material Request' or not claim.native_name):
            raise PlanningError('Claim belongs to a different or ambiguous obligation; Needs Review')
        doc=frappe.get_doc('Material Request',claim.native_name,for_update=True)
        if doc.docstatus == 2:
            successors=frappe.db.sql('''SELECT name FROM `tabMaterial Request`
                WHERE amended_from=%s AND docstatus<2 FOR UPDATE''',doc.name,as_dict=True)
            if successors:
                raise PlanningError('Amended request requires review')
            claim.state='Cancelled'
            claim.save()
            continue
        if doc.name in native_names:
            raise PlanningError('Multiple claims refer to one native request; Needs Review')
        native_names.add(doc.name)
        if doc.docstatus==1:
            trace=reconcile_submitted_request(doc,claim,for_update=True)
            source_orders.update(row['work_order'] for row in trace['work_orders'])
            qty=_q(trace['unconverted_coverage']); submitted.append(claim)
        else:
            _draft_owned(claim,doc); qty=_q(claim.covered_qty)
        live.append((claim,doc,qty))
    if len(submitted)!=1:
        raise PlanningError('Exactly one directly owned submitted source is required')
    scope_orders=frappe.db.sql('''SELECT name FROM `tabWork Order` WHERE company=%s
        AND production_item=%s AND fg_warehouse=%s AND docstatus=1 FOR UPDATE''',
        (company,item,warehouse),as_dict=True)
    if {row.name for row in scope_orders} != source_orders:
        raise PlanningError('Unowned Work Order requires review')
    open_rows=frappe.db.sql('''SELECT DISTINCT mr.name FROM `tabMaterial Request` mr
        JOIN `tabMaterial Request Item` mri ON mri.parent=mr.name
        WHERE mr.company=%s AND mri.item_code=%s AND mri.warehouse=%s AND mr.docstatus<2
        AND mr.status NOT IN ('Stopped','Cancelled') FOR UPDATE''',(company,item,warehouse),as_dict=True)
    if {r.name for r in open_rows}!={doc.name for _,doc,_ in live}:
        raise PlanningError('Unmanaged or missing native request; Needs Review')
    return forecasts, positive[0], live


def _require_current_allocations(live, expected_owner):
    for claim,doc,eligible in live:
        rows=frappe.db.sql('''SELECT name,allocation_owner,allocated_qty FROM `tabLED MTS Allocation`
            WHERE source_claim=%s AND state='Active' FOR UPDATE''',claim.name,as_dict=True)
        if any(row.allocation_owner != expected_owner for row in rows):
            raise PlanningError(f'{claim.name}: allocation belongs to another obligation; Needs Review')
        quantities=[_q(row.allocated_qty) for row in rows]
        if any(not value.is_finite() or value <= 0 for value in quantities):
            raise PlanningError(f'{claim.name}: invalid active allocation quantity; Needs Review')
        allocated=sum(quantities,Decimal(0))
        if allocated > eligible + Decimal('0.000001'):
            raise PlanningError(f'{claim.name}: active allocation exceeds eligible coverage; reconcile before approval or draft')


def validate_approval(run,rec,warehouse,decision,created_draft=None):
    # Re-read current source before recording an approval.
    _,bucket,live=_validate_scope(run,rec,warehouse,decision)
    _require_current_allocations(live,decision['demand_id'])
    target=max(Decimal(0),_q(bucket['qty'])-_q(decision['input']['on_hand']))
    # A root draft already linked to this run is the approved recommendation
    # itself. Exclude it when validating dependent component recommendations.
    if created_draft and not any(doc.name == created_draft and doc.docstatus == 0 for _,doc,_ in live):
        raise PlanningError('The approved root draft changed; recalculate before approval')
    prior=sum((qty for _,doc,qty in live if doc.name != created_draft),Decimal(0))
    raw=max(Decimal(0),target-prior)
    multiple=_q(decision['input']['order_multiple'])
    if multiple<=0 or (raw/multiple).to_integral_value(rounding=ROUND_CEILING)*multiple != _q(rec['qty']):
        raise PlanningError('Recommendation changed; recalculate before approval')


def create_draft(run, rec, key, reviews, warehouse, decision):
    from led_planning.services.release_sources import require_creation
    require_creation()
    forecasts, bucket, live=_validate_scope(run,rec,warehouse,decision)
    _require_current_allocations(live,decision['demand_id'])
    target=max(Decimal(0),_q(bucket['qty'])-_q(decision['input']['on_hand'])); multiple=_q(decision['input']['order_multiple'])
    if multiple<=0: raise PlanningError('Invalid order multiple')
    total=sum((qty for _,_,qty in live),Decimal(0))
    raw=max(Decimal(0),target-total)
    additional=(raw/multiple).to_integral_value(rounding=ROUND_CEILING)*multiple
    approved=_q(rec['qty']); review=reviews[key]
    original_claim_ids={r['source'] for r in decision['input']['draft_claims']}
    draft=None; chosen=None
    if additional==0:
        candidates=[(c,d,q) for c,d,q in live if d.docstatus==0 and
                    (d.name==review.get('draft') or c.name not in original_claim_ids) and q>=approved]
        if not candidates:
            raise PlanningError('Approved delta is already covered; replan before creating a draft')
        chosen,draft,_=candidates[0]
    else:
        if additional!=approved or review.get('draft'):
            raise PlanningError('Approved delta changed; recalculate and review')
        base=base_identity(run.company,rec,warehouse)
        prior=frappe.db.sql('''SELECT name FROM `tabLED Replenishment Claim`
            WHERE company=%s AND item_code=%s AND warehouse=%s FOR UPDATE''',
            (run.company,rec['item'],warehouse),as_dict=True)
        generation=len(prior)
        claim=frappe.get_doc({'doctype':'LED Replenishment Claim','identity_key':_hash({'kind':'mts-delta-v1','base':base,'generation':generation,'qty':str(additional)}),
            'base_key':base,'company':run.company,'action':'Manufacture','item_code':rec['item'],
            'warehouse':warehouse,'requirement_date':rec['date'],'demand_id':rec['demand_id'],
            'covered_qty':float(additional),'source_run':run.name,'recommendation_index':int(key),'state':'Active'})
        claim.insert()
        from led_planning.services.stock_quantity import canonical_line, prepare_request, verify_request
        line = canonical_line(rec['item'], additional, warehouse, rec['date'])
        draft=frappe.get_doc({'doctype':'Material Request','__islocal':1,'company':run.company,'material_request_type':'Manufacture',
            'schedule_date':rec['date'],'items':[line]})
        prepare_request(draft, additional)
        draft.insert()
        draft.reload()
        verify_request(draft, additional, expected_item=rec['item'], expected_warehouse=warehouse,
                       expected_date=rec['date'], expected_company=run.company, expected_action='Manufacture')
        claim.native_doctype='Material Request'; claim.native_name=draft.name; claim.save()
        chosen=claim; live.append((claim,draft,additional))
    from led_planning.services.stock_quantity import verify_request
    verify_request(draft, chosen.covered_qty, expected_item=rec['item'], expected_warehouse=warehouse,
                   expected_date=rec['date'], expected_company=run.company, expected_action='Manufacture')
    review['draft']=draft.name
    review.setdefault('history',[]).append({'decision':'Existing delta reused' if additional==0 else 'Delta draft created',
        'user':frappe.session.user,'at':frappe.utils.now(),'doctype':'Material Request','name':draft.name})
    reviews[key]=review; run.review_json=frappe.as_json(reviews,indent=2); run._save_internal()
    allocations=_persist_coverage(rec, warehouse, forecasts, bucket, live, target)
    return {'doctype':'Material Request','name':draft.name,'existing':additional==0,
            'additional_qty':float(additional),'raw_delta':str(raw),'claim':chosen.name,'allocations':allocations}


def _persist_coverage(rec, warehouse, forecasts, bucket, live, target):
    """Assign only outstanding demand; leave lot surplus as planning coverage."""
    remaining=target; allocations=[]
    live.sort(key=lambda x:(0 if x[1].docstatus==1 else 1,x[0].name))
    demand_id=f"FORECAST:{warehouse}:{rec['item']}:{bucket['date']}"
    for claim,doc,qty in live:
        portion=min(qty,remaining)
        if portion>0:
            row=assign(claim.name,demand_id,bucket['date'],rec['date'],rec['demand_id'],str(portion),
                       forecasts.name,str(forecasts.forecast_origin))
            allocations.append({'name':row.name,'claim':claim.name,'qty':str(portion)})
            remaining-=portion
        else:
            release_demand(claim,demand_id,bucket['date'],rec['demand_id'],
                           forecasts.name,str(forecasts.forecast_origin))
    if remaining:
        raise PlanningError('Allocation no longer covers the obligation; retry')
    return allocations


def reconcile_covered(run, decision):
    """Persist a fully covered single-bucket revision during normal MRP transfer."""
    rec={'item':decision['item'],'demand_id':decision['demand_id'],'date':decision['required_receipt_date']}
    forecasts,bucket,live=_validate_scope(run,rec,decision['warehouse'],decision)
    target=max(Decimal(0),_q(bucket['qty'])-_q(decision['input']['on_hand']))
    if sum((qty for _,_,qty in live),Decimal(0)) < target:
        raise PlanningError('Coverage changed during transfer; recalculate and review')
    return _persist_coverage(rec,decision['warehouse'],forecasts,bucket,live,target)
