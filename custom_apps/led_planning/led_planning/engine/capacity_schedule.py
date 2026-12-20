"""Non-posting, single-workstation daily finite capacity comparison."""
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation


def _number(value):
    try:
        value = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError('Quantity and capacity must be finite numbers') from None
    if not value.is_finite() or value < 0:
        raise ValueError('Quantity and capacity must be nonnegative and finite')
    return value


def _due(job):
    value = job.get('due')
    return date.fromisoformat(str(value)) if value not in (None, '') else None


def _due_order(job):
    # Undated work follows dated work, then uses WO name as a stable tie-break.
    return (_due(job) or date.max, job['name'])


def compare(jobs, start_date, daily_hours, priority=None, split_order=None, split_qty=None, committed=None, ready_dates=None, sequence=None):
    start = date.fromisoformat(str(start_date)); capacity = _number(daily_hours)
    if not capacity or not jobs or len(jobs) > 100:
        raise ValueError('Positive capacity and 1–100 Work Orders are required')
    if len({j['name'] for j in jobs}) != len(jobs):
        raise ValueError('Duplicate Work Order')
    normalized = []
    for job in jobs:
        qty = _number(job['qty']); hours = _number(job['hours'])
        if not qty or not hours:
            raise ValueError('Each Work Order needs positive quantity and operation hours')
        normalized.append({**job, 'qty':qty, 'hours':hours, 'due':_due(job)})
    names = {j['name'] for j in normalized}
    if priority and priority not in names or split_order and split_order not in names:
        raise ValueError('Select a Work Order in this workload')
    commitments = {date.fromisoformat(str(k)): _number(v) for k, v in (committed or {}).items()}
    if any(v > capacity for v in commitments.values()):
        raise ValueError('Committed work already exceeds daily capacity; review required')
    order = sorted(normalized, key=_due_order)
    if priority:
        order.sort(key=lambda j:(j['name'] != priority, *_due_order(j)))
    if sequence is not None:  # An explicit order of work; without it the result is unchanged.
        if sorted(sequence) != sorted(names) or priority or split_order:
            raise ValueError('The sequence must list every Work Order once')
        order.sort(key=lambda j: list(sequence).index(j['name']))
    queue = []
    for job in order:
        part = _number(split_qty) if job['name'] == split_order else job['qty']
        if not part or part > job['qty'] or part != part.to_integral_value() or job['qty'] != job['qty'].to_integral_value():
            raise ValueError('Split quantity must be a positive whole number within the remaining quantity')
        left = job['qty']; chunks=[]
        while left:
            n=min(part,left); chunks.append((job,n,job['hours']*n/job['qty'])); left-=n
            if len(chunks) > 100: raise ValueError('Too many split batches')
        if job['name'] == split_order and len(chunks)>1:
            queue.append(chunks[0]); deferred=chunks[1:]
        else:
            queue.extend(chunks)
    if split_order:
        queue.extend(deferred if 'deferred' in locals() else [])
    blocked = []
    if ready_dates is not None:
        blocked = [j for j in order if not ready_dates.get(j['name'])]
        queue = [chunk for chunk in queue if ready_dates.get(chunk[0]['name'])]
    day=start; used={}; scheduled={}; segments=[]
    while queue:
        if ready_dates is not None:
            available = next((i for i, chunk in enumerate(queue)
                if date.fromisoformat(str(ready_dates[chunk[0]['name']])) <= day), None)
            if available is None:
                day = min(date.fromisoformat(str(ready_dates[chunk[0]['name']])) for chunk in queue)
                continue
        else:
            available = 0
        job,qty,hours = queue.pop(available)
        remaining=hours; first=None; batch_segments=[]
        for _ in range(3660):
            occupied=commitments.get(day,Decimal(0)); taken=used.get(day,Decimal(0))
            free=max(Decimal(0),capacity-occupied-taken)
            if free:
                value=min(free,remaining); first=first or day
                used[day]=taken+value; remaining-=value
                batch_segments.append({'date':str(day),'hours':float(value)})
                if not remaining: break
            day+=timedelta(days=1)
        else: raise ValueError('No capacity found within scheduling horizon')
        batch={'work_order':job['name'],'qty':float(qty),'hours':float(hours),'start':str(first),
               'completion':str(day),'segments':batch_segments}
        segments.append(batch)
        if job['name'] not in scheduled:
            scheduled[job['name']]={'name':job['name'],'qty':float(job['qty']), 'hours':float(job['hours']),
                'due':str(job['due']) if job['due'] else None,'start':str(first),'completion':str(day),'first_batch_completion':str(day)}
        scheduled[job['name']]['completion']=str(day)
    rows=[]
    for j in order:
        if j['name'] not in scheduled:
            rows.append({'name':j['name'],'qty':float(j['qty']),'hours':float(j['hours']),
                'due':str(j['due']) if j['due'] else None,'start':None,'completion':None,'first_batch_completion':None,'lateness_days':None})
            continue
        row=scheduled[j['name']]; row['lateness_days']=max(0,(date.fromisoformat(row['completion'])-j['due']).days) if j['due'] else None
        rows.append(row)
    period_days=(day-start).days+1
    hours=sum((j['hours'] for j in normalized),Decimal(0))
    scheduled_hours=sum(used.values(),Decimal(0))
    committed_hours=sum((commitments.get(start+timedelta(days=i),Decimal(0)) for i in range(period_days)),Decimal(0))
    evaluated = [r for r in rows if r['lateness_days'] is not None]
    undated = sum(j['due'] is None for j in normalized)
    # Keep dated-only metrics compatible; do not report undated work as on time.
    lateness_available = bool(evaluated) or not undated
    return {'rows':rows,'batches':segments,'daily':[{'date':str(start+timedelta(days=i)),
        'planned_hours':float(used.get(start+timedelta(days=i),0)),
        'committed_hours':float(commitments.get(start+timedelta(days=i),0)), 'available_hours':float(capacity)} for i in range(period_days)],
        'metrics':{'total_hours':float(hours),'daily_capacity':float(capacity),'initial_overload_hours':float(max(Decimal(0),hours+commitments.get(start,Decimal(0))-capacity)),
        'initial_load_pct':float((hours+commitments.get(start,Decimal(0)))/capacity*100),
        'scheduled_hours':float(scheduled_hours),
        'period_utilization_pct':float((scheduled_hours+committed_hours)/(capacity*period_days)*100),
        'delayed_orders':sum(r['lateness_days']>0 for r in evaluated) if lateness_available else None,
        'on_time_orders':sum(r['lateness_days'] == 0 for r in evaluated) if lateness_available else None,
        **({'undated_orders':undated,'lateness_evaluated_orders':len(evaluated)} if undated else {}),
        'blocked_orders':len(blocked),'blocked_hours':float(sum((j['hours'] for j in blocked),Decimal(0))),
        'total_lateness_days':sum(r['lateness_days'] for r in evaluated) if lateness_available else None}}


def material_readiness(jobs, stocks, start_date, *, priority=None, hypothetical_date=None):
    """Allocate shared stock once; optional synthetic top-up is explicitly hypothetical.

    Only whole-WO material kits are allocated; blocked jobs consume nothing.
    Stocks and requirements are keyed by (item, warehouse); no MR is a receipt.
    """
    start=date.fromisoformat(str(start_date))
    arrival=date.fromisoformat(str(hypothetical_date)) if hypothetical_date else None
    if arrival and arrival < start:
        raise ValueError('Hypothetical availability must not precede planning start')
    ordered=sorted(jobs,key=_due_order)
    if priority:
        ordered.sort(key=lambda j:(j['name'] != priority,*_due_order(j)))
    available={key:_number(value) for key,value in stocks.items()}
    total={}
    for job in ordered:
        for row in job['materials']:
            key=(row['item'],row['warehouse'])
            total[key]=total.get(key,Decimal(0))+_number(row['required'])
    additions={key:max(Decimal(0),value-available.get(key,Decimal(0))) for key,value in total.items()} if arrival else {}
    future=dict(additions); results=[]; dates={}
    for job in ordered:
        if any(not row['warehouse'] or row.get('needs_review') for row in job['materials']) or not job['materials']:
            results.append({'work_order':job['name'],'status':'Needs Review','available_date':None,'materials':[]})
            dates[job['name']]=None; continue
        requirements={}
        for row in job['materials']:
            key=(row['item'],row['warehouse'])
            requirements[key]=requirements.get(key,Decimal(0))+_number(row['required'])
        can_now=all(available.get(k,Decimal(0))>=v for k,v in requirements.items())
        can_future=bool(arrival) and all(available.get(k,Decimal(0))+future.get(k,Decimal(0))>=v for k,v in requirements.items())
        status='Ready' if can_now else 'Awaiting Receipt' if can_future else 'Shortage'
        details=[]
        for key,required in sorted(requirements.items()):
            free=available.get(key,Decimal(0)); planned=future.get(key,Decimal(0)) if can_future and not can_now else Decimal(0)
            details.append({'item':key[0],'warehouse':key[1],'required':str(required),
                'eligible_now':str(min(required,free)),'shortage_now':str(max(Decimal(0),required-free)),
                'hypothetical_available':str(min(max(Decimal(0),required-free),planned)),
                'source':'Current free Bin' + (' + hypothetical scenario supply' if planned else '')})
        if can_now or can_future:
            for key,required in requirements.items():
                take=min(required,available.get(key,Decimal(0)));available[key]=available.get(key,Decimal(0))-take
                if required>take: future[key]-=required-take
        date_available=str(start if can_now else arrival) if can_now or can_future else None
        dates[job['name']]=date_available
        results.append({'work_order':job['name'],'status':status,'available_date':date_available,'materials':details})
    return {'orders':results,'ready_dates':dates,'hypothetical_date':str(arrival) if arrival else None,
            'hypothetical_additions':[{'item':k[0],'warehouse':k[1],'qty':str(v)} for k,v in sorted(additions.items()) if v]}
