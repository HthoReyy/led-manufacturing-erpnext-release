"""Explicit operational forecasts; native reconciliation stays at 28 days.

Extensions recursively forecast from predicted history, never future actuals.
PPC is a fixed-delta limited mode, not selective research-policy replication.
"""
from datetime import date, timedelta
import hashlib
import json
import math
from led_planning.engine.forecasting import forecast, multi_resolution_forecast, calibration_error_vectors, validate_daily
from led_planning.engine.reconciliation import variance_weights, ppc_wls, reconcile, protection_scale


def generate_projection(history, origin, coverage_end, method='weekday_mean', delta=0.05, review_days=7, lead_days=7):
    origin = date.fromisoformat(str(origin)); end = date.fromisoformat(str(coverage_end))
    if not 1 <= (end-origin).days <= 366:
        raise ValueError('Coverage must be 1–366 future days')
    if method not in ('weekday_mean', 'seasonal_naive', 'ols', 'wls', 'ppc_wls'):
        raise ValueError('Unsupported forecast method')
    if delta not in (0, .025, .05, .10) or not 1 <= review_days+lead_days <= 28:
        raise ValueError('Invalid PPC width or protection period (1–28 days)')
    past = [dict(r) for r in history if date.fromisoformat(r['demand_date']) <= origin]
    series = validate_daily(past)
    if not series or any(max(s) != origin for s in series.values()):
        raise ValueError('Daily history must end at forecast origin for every item')
    if any(not math.isfinite(float(q)) or q < 0 for s in series.values() for q in s.values()):
        raise ValueError('History must be finite and nonnegative')
    digest = hashlib.sha256(json.dumps(past,sort_keys=True).encode()).hexdigest()
    native = forecast(past, origin, 28, 'seasonal_naive' if method=='seasonal_naive' else 'weekday_mean')
    diagnostics = {}; calibration = {}
    if method in ('ols','wls','ppc_wls'):
        origins = [origin-timedelta(days=n) for n in (84,56,28)]
        try:
            if any(min(s) > origins[0]-timedelta(days=223) for s in series.values()):
                raise ValueError('Insufficient history for 224-day native-block calibration')
            errors = calibration_error_vectors(past,origins)
            multi = multi_resolution_forecast(past,origin)
            for item,payload in multi.items():
                weights=variance_weights(errors[item]); base=payload['daily_baseline']
                actual=[[float(series[item][c+timedelta(days=h)]) for h in range(1,29)] for c in origins]
                result=(ppc_wls(payload['y_hat'],weights,base,delta,review_days,lead_days,
                               protection_scale(actual,review_days+lead_days)) if method=='ppc_wls'
                        else reconcile(payload['y_hat'], None if method=='ols' else weights))
                diagnostics[item]=result
                calibration[item]={'origins':list(map(str,origins)), 'variances':weights}
                for row,value in zip([r for r in native if r['item_code']==item],result['daily']):
                    row['forecast_qty']=str(value); row['method']=method
        except (ValueError,ArithmeticError,KeyError) as exc:
            native = forecast(past,origin,28,'weekday_mean')
            diagnostics={'fallback':True,'reason':str(exc),'effective_method':'weekday_mean'}
    output=[]; predicted=list(past); block_origin=origin; block=native
    while block_origin < end:
        for row in block:
            if date.fromisoformat(row['forecast_date']) > end: continue
            copy=dict(row); copy.update(forecast_origin=str(origin),horizon=(end-origin).days,
                projection_kind='native_28_day' if block_origin==origin else 'recursive_weekday_mean',
                block_origin=str(block_origin))
            output.append(copy)
            predicted.append({'item_code':row['item_code'],'demand_date':row['forecast_date'],'quantity':row['forecast_qty']})
        block_origin += timedelta(days=28)
        if block_origin < end: block=forecast(predicted,block_origin,28,'weekday_mean')
    return {'rows':output,'metadata':{'input_hash':digest,'cutoff':str(origin),'coverage_end':str(end),
        'requested_method':method,'native_horizon':28,'extension':'recursive weekday_mean from predictions only',
        'research_scope':'fixed-delta native-block limited mode; no selective validation policy or cost/service calibration',
        'delta':delta,'review_days':review_days,'lead_days':lead_days,'diagnostics':diagnostics,'calibration':calibration}}
