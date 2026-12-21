"""Pure periodic-review MTS decisions. No ERP reads, writes, or posting."""
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from led_planning.engine.explosion import PlanningError


def _qty(value, label, *, negative=False):
    try:
        n = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise PlanningError(f"{label} must be finite") from None
    if not n.is_finite() or (n < 0 and not negative):
        raise PlanningError(f"{label} must be finite and {'valid' if negative else 'nonnegative'}")
    return n


def _days(value, label, minimum):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise PlanningError(f"{label} must be an integer >= {minimum}")
    return value


def _date(value, label):
    try: return date.fromisoformat(str(value))
    except (ValueError, TypeError): raise PlanningError(f"{label} must be an ISO date") from None


def calculate(inp):
    """One item/warehouse decision, with uniquely identified commitments.

    Confirmed demand inside protection consumes the same dated forecast first.
    Its reserved portion must be explicitly attributed; anonymous reservations
    are unavailable stock and cannot be presumed to cover a commitment.
    Draft claims are coverage of the total obligation, not physical supply.
    """
    asof = _date(inp.get('as_of_date'), 'as_of_date')
    review = _days(inp.get('review_days'), 'review_days', 1)
    lead = _days(inp.get('lead_days'), 'lead_days', 0)
    protection = review + lead
    if protection > 366: raise PlanningError('Protection period exceeds 366 days')
    forecast = {}
    for row in inp.get('forecast', []):
        day = _date(row.get('date'), 'forecast date')
        if day in forecast: raise PlanningError('Duplicate forecast date')
        forecast[day] = _qty(row.get('qty'), 'forecast qty')
    days = [asof + timedelta(days=i) for i in range(1, protection + 1)]
    if any(day not in forecast for day in days):
        raise PlanningError('Forecast must cover every protection-period day')
    on_hand = _qty(inp.get('on_hand', 0), 'on_hand')
    reserved = _qty(inp.get('reserved', 0), 'reserved')
    if reserved > on_hand: raise PlanningError('Reserved exceeds on-hand; review stock data')
    confirmed_by_day, seen = {}, set()
    total_confirmed = attributed = Decimal(0)
    for row in inp.get('commitments', []):
        source = row.get('source')
        if not source or source in seen: raise PlanningError('Commitments need unique source IDs')
        seen.add(source)
        day = _date(row.get('date'), 'commitment date')
        qty, linked = _qty(row.get('qty'), 'commitment qty'), _qty(row.get('reserved_qty', 0), 'attributed reservation')
        consumption = _qty(row.get('forecast_consumption_qty', qty), 'forecast consumption qty')
        if consumption < qty: raise PlanningError('Forecast consumption quantity cannot be less than outstanding demand')
        if linked > qty: raise PlanningError('Attributed reservation exceeds commitment')
        total_confirmed += qty; attributed += linked
        if day in days: confirmed_by_day[day] = confirmed_by_day.get(day, Decimal(0)) + consumption
    if attributed > reserved: raise PlanningError('Attributed reservations exceed total reserved')
    gross = sum((forecast[d] for d in days), Decimal(0))
    residual = sum((max(Decimal(0), forecast[d] - confirmed_by_day.get(d, Decimal(0))) for d in days), Decimal(0))
    supply, late_supply, supply_ids = Decimal(0), Decimal(0), set()
    for row in inp.get('receipts', []):
        source = row.get('source')
        if not source or source in supply_ids: raise PlanningError('Receipts need unique source IDs')
        supply_ids.add(source)
        day = _date(row.get('date'), 'receipt date')
        qty = _qty(row.get('qty'), 'receipt qty')
        if day < asof: raise PlanningError('Overdue receipt requires review')
        supply += qty
        if day > asof + timedelta(days=protection): late_supply += qty
    policy = inp.get('safety_stock', {})
    if policy.get('type') == 'fixed': safety = _qty(policy.get('qty'), 'safety stock')
    elif policy.get('type') == 'forecast_error':
        errors = sorted(_qty(e, 'forecast error', negative=True) for e in policy.get('errors', []))
        if len(errors) < 12: raise PlanningError('Forecast-error safety stock requires at least twelve calibration errors')
        q = _qty(policy.get('quantile'), 'quantile')
        if not 0 < q < 1: raise PlanningError('Safety stock quantile must be strictly between 0 and 1')
        rank = int((q * len(errors)).to_integral_value(rounding=ROUND_CEILING))
        safety = max(Decimal(0), errors[rank - 1])
    else: raise PlanningError('Choose fixed or forecast_error safety stock')
    multiple = _qty(inp.get('order_multiple', 1), 'order multiple')
    if multiple <= 0: raise PlanningError('Order multiple must be positive')
    free = on_hand - reserved
    outstanding = total_confirmed - attributed
    position = free + supply - outstanding
    target = residual + safety
    unrounded = max(Decimal(0), target - position)
    obligation = (unrounded / multiple).to_integral_value(rounding=ROUND_CEILING) * multiple
    gross_obligation = obligation
    claims, claim_ids = Decimal(0), set()
    for row in inp.get('draft_claims', []):
        source = row.get('source')
        if not source or source in claim_ids: raise PlanningError('Draft claims need unique source IDs')
        claim_ids.add(source); claims += _qty(row.get('qty'), 'claim qty')
    remaining = max(Decimal(0), unrounded - claims)
    if remaining:
        # Existing coverage may have been created under a different multiple.
        # The incremental native order must itself respect the current lot size.
        remaining = (remaining / multiple).to_integral_value(rounding=ROUND_CEILING) * multiple
        obligation = claims + remaining
    elif claims:
        # Existing coverage can be non-multiple under the new policy. If it
        # already covers the unrounded target, do not create an extra order.
        obligation = min(claims, obligation)
    result = {'as_of_date': str(asof), 'review_days': review, 'lead_days': lead, 'protection_days': protection,
              'forecast_demand': str(gross), 'net_forecast_demand': str(residual), 'on_hand': str(on_hand),
              'confirmed_demand_consumption': str(gross - residual),
              'reserved': str(reserved), 'eligible_on_hand': str(free), 'scheduled_receipts': str(supply),
              'receipts_after_protection': str(late_supply),
              'committed_demand': str(total_confirmed), 'commitments_already_reserved': str(attributed),
              'unreserved_commitments': str(outstanding), 'inventory_position': str(position),
              'safety_stock': str(safety), 'target_stock': str(target), 'unrounded_obligation': str(unrounded),
              'gross_replenishment_requirement': str(gross_obligation),
              'total_replenishment_obligation': str(obligation), 'draft_claim_coverage': str(claims),
              'excess_draft_coverage': str(max(Decimal(0), claims - gross_obligation)),
              'new_replenishment_qty': str(remaining), 'required_receipt_date': str(asof + timedelta(days=lead)),
              'production_release_date': str(asof), 'order_multiple': str(multiple),
              'warnings': (['Outstanding supply after the protection period may arrive too late to prevent a stockout'] if late_supply else []) + (['Existing draft coverage exceeds the present target; review before cancellation'] if claims > obligation else []) + ['Forecast-error quantile is empirical, not a service guarantee',
                           'Capacity and material feasibility are not established by the inventory policy']}
    return result
