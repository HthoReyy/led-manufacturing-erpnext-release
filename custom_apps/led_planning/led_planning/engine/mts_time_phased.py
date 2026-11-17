"""Non-posting daily MTS balance for explicitly owned, dated quantities.

This is a pure calculation, not a durable-claim allocator or document writer.
Callers must prove ownership and prevent concurrent allocation before using it
to create replenishment documents.
"""
from datetime import timedelta
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
from led_planning.engine.explosion import PlanningError
from led_planning.engine.mts import _date, _qty


def daily_demand_identity(scope, kind, owner, day):
    """Identify an economic daily obligation independently of forecast revision.

    The scenario must be explicitly supplied by the caller; a forecast version or
    model name alone does not prove that two forecasts describe the same demand.
    Receipt date and version are provenance, not part of this identity.
    """
    if not isinstance(scope, dict) or any(not isinstance(scope.get(k), str) or not scope[k].strip()
            for k in ('company', 'item', 'warehouse', 'scenario')):
        raise PlanningError('Daily demand identity requires company, item, warehouse and scenario')
    if kind not in ('forecast', 'confirmed') or not isinstance(owner, str) or not owner.strip():
        raise PlanningError('Daily demand identity requires a supported kind and owner')
    payload = {'company':scope['company'], 'item':scope['item'], 'warehouse':scope['warehouse'],
               'scenario':scope['scenario'], 'kind':kind, 'owner':owner,
               'date':str(_date(day, 'demand date'))}
    encoded = json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    return 'MTS-DAY-V1:' + hashlib.sha256(encoded).hexdigest()


def calculate(inp):
    as_of = _date(inp.get('as_of_date'), 'as_of_date')
    end = _date(inp.get('protection_end'), 'protection_end')
    due = _date(inp.get('required_receipt_date'), 'required_receipt_date')
    if not as_of <= due <= end or (end-as_of).days > 366:
        raise PlanningError('Receipt date must be within a protection period of at most 366 days')
    opening = _qty(inp.get('eligible_on_hand',0), 'eligible_on_hand')
    safety = _qty(inp.get('safety_stock',0), 'safety_stock')
    multiple = _qty(inp.get('order_multiple',1), 'order_multiple')
    if multiple <= 0: raise PlanningError('Order multiple must be positive')

    # For each date use the most recent version available at the planning
    # origin. Equal-origin competing versions are ambiguous, even if values
    # happen to match; never add forecasts from two versions together.
    forecasts = {}
    for row in inp.get('forecasts',[]):
        day = _date(row.get('date'), 'forecast date')
        origin = _date(row.get('origin'), 'forecast origin')
        version = row.get('version')
        quantity = _qty(row.get('qty'), 'forecast qty')
        if not version or origin > as_of or day <= origin:
            raise PlanningError('Forecast needs a version, an available origin and a future target')
        if not as_of < day <= end: continue
        previous = forecasts.get(day)
        if previous and origin == previous['origin']:
            raise PlanningError('Competing forecast rows with the same origin require review')
        if not previous or origin > previous['origin']:
            forecasts[day] = {'origin':origin,'version':version,'qty':quantity}
    for offset in range(1,(end-as_of).days+1):
        if as_of+timedelta(days=offset) not in forecasts:
            raise PlanningError('Forecast must cover every protection-period day')

    scope = inp.get('daily_identity_scope')
    if scope is not None:
        daily_demand_identity(scope, 'forecast', 'forecast', as_of)
    demand, demand_owners, consumption, seen = {}, {}, {}, set()
    for row in inp.get('commitments',[]):
        source = row.get('source')
        if not source or source in seen: raise PlanningError('Commitments need unique owner references')
        seen.add(source)
        day = _date(row.get('date'),'commitment date')
        qty = _qty(row.get('qty'),'commitment qty')
        consumes_forecast = row.get('consumes_forecast', True)
        if not isinstance(consumes_forecast, bool): raise PlanningError('consumes_forecast must be boolean')
        consumed = _qty(row.get('forecast_consumption_qty',qty if consumes_forecast else 0),'forecast consumption')
        if consumes_forecast and consumed < qty: raise PlanningError('Forecast consumption cannot be below outstanding demand')
        if not consumes_forecast and consumed: raise PlanningError('Non-forecast demand cannot consume forecast')
        if day <= end:
            # Overdue confirmed demand is still owed as of the opening date.
            bucket = max(day,as_of)
            demand[bucket] = demand.get(bucket,Decimal(0)) + qty
            demand_owners.setdefault(bucket, []).append({'source':source,'qty':qty,'original_date':day})
            if day > as_of:
                consumption[day] = consumption.get(day,Decimal(0)) + consumed

    events, source_ids, planning_total = {}, set(), Decimal(0)
    for kind,key in [('firm','firm_receipts'),('draft','draft_coverage'),('submitted','submitted_coverage')]:
        for row in inp.get(key,[]):
            source = row.get('source')
            if not source or source in source_ids: raise PlanningError('Each receipt or coverage needs a unique source')
            source_ids.add(source)
            day = _date(row.get('date'),f'{kind} date')
            qty = _qty(row.get('qty'),f'{kind} qty')
            if day < as_of: raise PlanningError(f'Overdue {kind} requires review')
            if day <= end:
                events.setdefault(day,[]).append({'source':source,'kind':kind,'qty':qty})
                if kind != 'firm': planning_total += qty

    balance = opening
    physical_balance = opening
    lots = [{'source':'opening','kind':'physical','qty':opening}]
    # Pending demand retains its due date so coverage arriving after a shortage
    # is visible as late instead of being represented as an on-time allocation.
    pending = []
    allocations = []
    obligations = []
    priority = {'physical':0,'firm':1,'submitted':2,'draft':3}
    rows, maximum_deficit, deficit_before_due = [], Decimal(0), Decimal(0)
    for offset in range((end-as_of).days+1):
        day = as_of + timedelta(days=offset)
        receipts = sorted(events.get(day,[]),key=lambda r:(r['kind'],r['source']))
        balance += sum((r['qty'] for r in receipts),Decimal(0))
        physical_balance += sum((r['qty'] for r in receipts if r['kind'] == 'firm'),Decimal(0))
        lots.extend(dict(r) for r in receipts)
        forecast = forecasts.get(day)
        forecast_qty = forecast['qty'] if forecast else Decimal(0)
        confirmed = demand.get(day,Decimal(0))
        forecast_consumed = min(forecast_qty,consumption.get(day,Decimal(0)))
        residual = forecast_qty-forecast_consumed
        safety_due = safety if day == end else Decimal(0)
        day_demand = confirmed + residual + safety_due
        balance -= day_demand
        physical_balance -= day_demand
        for owner in sorted(demand_owners.get(day, []), key=lambda row: (row['original_date'], row['source'])):
            if owner['qty']:
                pending.append({'date':owner['original_date'], 'kind':'confirmed', 'qty':owner['qty'],
                                'owner':owner['source'], 'forecast_version':None})
        for kind, quantity in (('forecast',residual), ('safety',safety_due)):
            if quantity:
                pending.append({'date':day,'kind':kind,'qty':quantity,'owner':None,
                                'forecast_version':forecast['version'] if kind == 'forecast' and forecast else None})
        if scope is not None:
            for owner in sorted(demand_owners.get(day, []), key=lambda row: (row['original_date'], row['source'])):
                if owner['qty']:
                    obligations.append({'identity':daily_demand_identity(scope, 'confirmed', owner['source'], owner['original_date']),
                        'kind':'confirmed', 'owner':owner['source'], 'date':str(owner['original_date']),
                        'qty':str(owner['qty']), 'required_receipt_date':str(due)})
            if residual:
                obligations.append({'identity':daily_demand_identity(scope, 'forecast', 'forecast', day),
                    'kind':'forecast', 'owner':'forecast', 'date':str(day), 'qty':str(residual),
                    'forecast_version':forecast['version'], 'forecast_origin':str(forecast['origin']),
                    'forecast_consumed':str(forecast_consumed), 'required_receipt_date':str(due)})
        for lot in sorted(lots,key=lambda r:(priority[r['kind']],r['source'])):
            while lot['qty'] and pending:
                obligation = pending[0]
                used = min(lot['qty'], obligation['qty'])
                allocations.append({'source':lot['source'],'source_kind':lot['kind'],
                    'allocated_on':str(day),'demand_date':str(obligation['date']),
                    'demand_kind':obligation['kind'],'demand_owner':obligation['owner'],
                    'forecast_version':obligation['forecast_version'],
                    'qty':str(used),'late':day > obligation['date']})
                if scope is not None and obligation['kind'] in ('forecast', 'confirmed'):
                    allocations[-1]['demand_identity'] = daily_demand_identity(scope, obligation['kind'],
                        obligation['owner'] if obligation['kind'] == 'confirmed' else 'forecast', obligation['date'])
                lot['qty'] -= used
                obligation['qty'] -= used
                if not obligation['qty']:
                    pending.pop(0)
        deficit = max(Decimal(0),-balance)
        if day < due: deficit_before_due = max(deficit_before_due,deficit)
        else: maximum_deficit = max(maximum_deficit,deficit)
        rows.append({'date':str(day),'forecast_version':forecast['version'] if forecast else None,
            'forecast':str(forecast_qty),'forecast_consumed':str(forecast_consumed),
            'confirmed_outstanding':str(confirmed),'safety_requirement':str(safety_due),
            'receipts':[{'source':r['source'],'kind':r['kind'],'qty':str(r['qty'])} for r in receipts],
            # The legacy balance includes planning coverage; it is not stock.
            'projected_balance':str(balance),'physical_projected_balance':str(physical_balance),
            'uncovered_cumulative':str(deficit)})
    # The maximum cumulative deficit after the proposed receipt date is the
    # smallest receipt that makes every later bucket nonnegative. A shortage
    # before that date is separately reported and cannot be made on time.
    additional = (maximum_deficit/multiple).to_integral_value(rounding=ROUND_CEILING)*multiple
    return {'as_of_date':str(as_of),'protection_end':str(end),'required_receipt_date':str(due),
            'opening_eligible_stock':str(opening),'additional_unrounded':str(maximum_deficit),
            'additional_qty':str(additional),'shortage_before_receipt':str(deficit_before_due),
            'planning_coverage_in_period':str(planning_total),
            'daily_obligations':obligations,
            'excess_planning_coverage_at_end':str(sum((lot['qty'] for lot in lots if lot['kind'] in ('draft','submitted')),Decimal(0))),
            'allocations':allocations,
            'uncovered_obligations':[{'date':str(row['date']),'kind':row['kind'],'qty':str(row['qty']),
                                      'owner':row['owner'],'forecast_version':row['forecast_version'],
                                      **({'demand_identity':daily_demand_identity(scope, row['kind'],
                                          row['owner'] if row['kind'] == 'confirmed' else 'forecast', row['date'])}
                                         if scope is not None and row['kind'] in ('forecast','confirmed') else {})} for row in pending],
            'buckets':rows}
