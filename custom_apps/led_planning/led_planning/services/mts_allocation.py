"""Persistent assignments of *remaining* MR planning coverage to dated demand.

Caller owns the transaction. This low-level service is not a whitelisted API and
is not yet connected to MTS approvals. It does not represent physical stock.
"""
from decimal import Decimal, InvalidOperation
import json

import frappe
from led_planning.engine.explosion import PlanningError
from led_planning.services.replenishment import _hash, _lock_obligation, allocation_scope

TOL = Decimal('0.000001')


def _quantity(value):
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise PlanningError('Allocation quantity must be finite and positive') from None
    if not result.is_finite() or result <= 0 or result.as_tuple().exponent < -6:
        raise PlanningError('Allocation quantity must be positive with at most six decimal places')
    return result


def _check_revision(existing, forecast_version):
    if existing.forecast_version == forecast_version:
        return
    if not forecast_version or not existing.forecast_version:
        raise PlanningError('Allocation forecast provenance changed; review required')
    old_version = frappe.get_doc('LED Forecast Version', existing.forecast_version, for_update=True)
    new_version = frappe.get_doc('LED Forecast Version', forecast_version, for_update=True)
    if (str(new_version.forecast_origin), str(new_version.creation), new_version.name) < (
            str(old_version.forecast_origin), str(old_version.creation), old_version.name):
        raise PlanningError('A later forecast already owns this allocation; recalculate and review')


def release_demand(claim, demand_identity, demand_date, owner, forecast_version, forecast_origin):
    # The caller holds the scope lock and has revalidated the claim.
    key = _hash({'company':claim.company, 'item':claim.item_code, 'warehouse':claim.warehouse,
                 'demand':demand_identity, 'day':str(frappe.utils.getdate(demand_date)), 'claim':claim.name})
    rows = frappe.db.sql('''SELECT name, allocation_owner, forecast_version, state FROM `tabLED MTS Allocation`
        WHERE identity_key=%s FOR UPDATE''', key, as_dict=True)
    if not rows:
        return None
    row = rows[0]
    if row.allocation_owner != owner:
        raise PlanningError('Demand owner changed for an existing allocation; review required')
    _check_revision(row, forecast_version)
    allocation = frappe.get_doc('LED MTS Allocation', row.name, for_update=True)
    allocation.update({'state':'Released','forecast_version':forecast_version,'forecast_origin':forecast_origin})
    allocation.save(ignore_permissions=True)
    return allocation


def assign(claim_name, demand_identity, demand_date, required_receipt_date, owner, quantity,
           forecast_version=None, forecast_origin=None):
    """Assign one source to one stable demand identity, serialized by stock scope.

    Locking reads recheck the native source and its completed receipt lineage.
    A scope lock serializes cooperating writers; callers must roll back on any
    error before retrying. Forecast revision is provenance, not identity.
    """
    if frappe.db.db_type != 'mariadb':
        raise PlanningError('Allocation requires MariaDB locking reads')
    if not demand_identity or not owner or not demand_date or not required_receipt_date:
        raise PlanningError('Allocation needs a stable demand identity, owner and dates')
    if bool(forecast_version) != bool(forecast_origin):
        raise PlanningError('Forecast version and origin must be supplied together')
    amount = _quantity(quantity)
    demand_day = frappe.utils.getdate(demand_date)
    deadline = frappe.utils.getdate(required_receipt_date)
    scope = frappe.db.get_value('LED Replenishment Claim', claim_name,
                                ['company', 'item_code', 'warehouse'], as_dict=True)
    if not scope:
        raise PlanningError('Allocation source claim does not exist')
    _lock_obligation(allocation_scope(scope.company, scope.item_code, scope.warehouse))
    claim = frappe.get_doc('LED Replenishment Claim', claim_name, for_update=True)
    if (claim.company, claim.item_code, claim.warehouse) != (scope.company, scope.item_code, scope.warehouse):
        raise PlanningError('Claim scope changed while acquiring allocation lock; retry')
    if (claim.state != 'Active' or claim.native_doctype != 'Material Request'
            or not claim.native_name or claim.action != 'Manufacture'):
        raise PlanningError('Allocation requires an active, owned manufacturing request')
    doc = frappe.get_doc('Material Request', claim.native_name, for_update=True)
    if (doc.docstatus not in (0, 1) or doc.company != claim.company
            or doc.material_request_type != claim.action or len(doc.items) != 1):
        raise PlanningError('Allocation source request needs lifecycle review')
    line = doc.items[0]
    if (line.item_code != claim.item_code or line.warehouse != claim.warehouse
            or str(line.schedule_date) != str(claim.requirement_date)
            or abs(Decimal(str(line.stock_qty)) - Decimal(str(claim.covered_qty))) > TOL):
        raise PlanningError('Allocation source does not match its claim')
    if doc.docstatus == 1:
        from led_planning.adapters.mts_lineage import reconcile_submitted_request
        eligible = Decimal(reconcile_submitted_request(doc, claim, for_update=True)['unconverted_coverage'])
    else:
        if doc.status in ('Stopped', 'Cancelled') or doc.amended_from:
            raise PlanningError('Amended or stopped draft requires review')
        source = frappe.get_doc('LED MRP Run', claim.source_run, for_update=True)
        try:
            index = int(claim.recommendation_index)
            if index < 0:
                raise ValueError('negative index')
            rec = json.loads(source.result_json)['recommendations'][index]
            review = json.loads(source.review_json or '{}').get(str(index), {})
            if (source.company != claim.company or source.status != 'Calculated' or source.is_invalid
                    or rec['item'] != claim.item_code or rec['action'] != claim.action
                    or str(rec['date']) != str(claim.requirement_date)
                    or rec.get('demand_id') != claim.demand_id
                    or Decimal(str(rec['qty'])) < Decimal(str(claim.covered_qty))
                    or review.get('status') != 'Approved' or review.get('draft') != doc.name):
                raise ValueError('unproven source')
        except (ValueError, KeyError, IndexError, TypeError):
            raise PlanningError('Draft source recommendation ownership requires review') from None
        eligible = Decimal(str(claim.covered_qty))
    key = _hash({'company':claim.company, 'item':claim.item_code, 'warehouse':claim.warehouse,
                 'demand':demand_identity, 'day':str(demand_day), 'claim':claim.name})
    rows = frappe.db.sql('''SELECT name, identity_key, allocation_owner, allocated_qty, state, forecast_version, forecast_origin FROM `tabLED MTS Allocation`
        WHERE source_claim=%s ORDER BY name FOR UPDATE''', claim.name, as_dict=True)
    existing = next((row for row in rows if row.identity_key == key), None)
    if existing and existing.allocation_owner != owner:
        raise PlanningError('Demand owner changed for an existing allocation; review required')
    if existing:
        _check_revision(existing, forecast_version)
    used = sum((Decimal(str(row.allocated_qty)) for row in rows
                if row.state == 'Active' and row.identity_key != key), Decimal(0))
    if used + amount > eligible + TOL:
        raise PlanningError('Allocation exceeds remaining eligible source coverage; reconcile existing assignments')
    values = {'identity_key':key, 'company':claim.company, 'item_code':claim.item_code,
              'warehouse':claim.warehouse, 'demand_identity':demand_identity,
              'demand_date':demand_day, 'required_receipt_date':deadline,
              'source_claim':claim.name, 'source_doctype':'Material Request', 'source_name':doc.name,
              'source_row':line.name, 'allocation_owner':owner, 'allocated_qty':float(amount),
              'eligible_qty':float(eligible), 'timing':'On Time' if frappe.utils.getdate(line.schedule_date) <= deadline else 'Late',
              'forecast_version':forecast_version, 'forecast_origin':forecast_origin,
              'source_run':claim.source_run, 'state':'Active'}
    if existing:
        allocation = frappe.get_doc('LED MTS Allocation', existing.name, for_update=True)
        allocation.update(values)
        allocation.save(ignore_permissions=True)
    else:
        allocation = frappe.get_doc({'doctype':'LED MTS Allocation', **values})
        allocation.insert(ignore_permissions=True)
    return allocation


def release_cancelled_request(doc, method=None):
    """Release assignments sourced from a cancelled MR in the same transaction.

    Keep claim history so the existing amendment workflow can inspect it.
    """
    if doc.docstatus != 2:
        raise PlanningError('Only a cancelled request can release its allocations')
    if not (frappe.db.table_exists('LED Replenishment Claim') and frappe.db.table_exists('LED MTS Allocation')):
        return
    claims = frappe.db.sql('''SELECT name, company, item_code, warehouse FROM `tabLED Replenishment Claim`
        WHERE native_doctype='Material Request' AND native_name=%s AND state='Active'
        ORDER BY company, item_code, warehouse, name FOR UPDATE''', doc.name, as_dict=True)
    for claim in claims:
        _lock_obligation(allocation_scope(claim.company, claim.item_code, claim.warehouse))
        rows = frappe.db.sql('''SELECT name FROM `tabLED MTS Allocation`
            WHERE source_claim=%s AND state='Active' ORDER BY name FOR UPDATE''', claim.name, as_dict=True)
        for row in rows:
            allocation=frappe.get_doc('LED MTS Allocation',row.name,for_update=True)
            allocation.state='Released'
            allocation.save(ignore_permissions=True)


def reconcile_source_allocations(claim_name, *, company, item, warehouse, demand_id, requirement_date):
    """Reduce stale assignments for one proven MR source, under the scope lock.

    This internal operation never increases an allocation and does not treat
    open WO quantities as firm supply. Caller owns authorization/transaction.
    """
    if frappe.db.db_type != 'mariadb':
        raise PlanningError('Reconciliation requires MariaDB locking reads')
    _lock_obligation(allocation_scope(company,item,warehouse))
    claim=frappe.get_doc('LED Replenishment Claim',claim_name,for_update=True)
    if (claim.company!=company or claim.item_code!=item or claim.warehouse!=warehouse
            or claim.demand_id!=demand_id or str(claim.requirement_date)!=str(requirement_date)
            or claim.state!='Active' or claim.action!='Manufacture'
            or claim.native_doctype!='Material Request' or not claim.native_name):
        raise PlanningError('Source claim changed or belongs to a different obligation; Needs Review')
    doc=frappe.get_doc('Material Request',claim.native_name,for_update=True)
    from led_planning.adapters.mts_lineage import reconcile_submitted_request
    trace=reconcile_submitted_request(doc,claim,for_update=True,allow_open_for_reconciliation=True)
    eligible=Decimal(trace['unconverted_coverage'])
    rows=frappe.db.sql('''SELECT name, allocation_owner, allocated_qty, eligible_qty FROM `tabLED MTS Allocation`
        WHERE source_claim=%s AND state='Active' ORDER BY demand_date,creation,name FOR UPDATE''',claim.name,as_dict=True)
    if any(row.allocation_owner!=demand_id for row in rows):
        raise PlanningError('Allocation ownership is ambiguous; Needs Review')
    amounts=[_quantity(row.allocated_qty) for row in rows]
    before=sum(amounts,Decimal(0))
    remaining=eligible;changes=[]
    for row,old in zip(rows,amounts):
        keep=min(old,remaining);remaining-=keep
        if keep!=old or Decimal(str(row.eligible_qty or 0))!=eligible:
            allocation=frappe.get_doc('LED MTS Allocation',row.name,for_update=True)
            allocation.eligible_qty=float(eligible)
            if keep:
                allocation.allocated_qty=float(keep)
            else:
                allocation.state='Released'
            allocation.save(ignore_permissions=True)
            changes.append({'name':row.name,'before':str(old),'after':str(keep),'state':'Active' if keep else 'Released'})
    after=min(before,eligible)
    return {'claim':claim.name,'request':doc.name,'eligible_qty':str(eligible),
            'allocated_before':str(before),'effective_before':str(min(before,eligible)),
            'allocated_after':str(after),'excess_removed':str(max(Decimal(0),before-eligible)),
            'changes':changes,'work_orders':trace['work_orders']}
