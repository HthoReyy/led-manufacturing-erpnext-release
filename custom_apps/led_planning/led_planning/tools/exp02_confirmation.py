"""Prespecified synthetic confirmation; --freeze precedes all data generation."""
import argparse
import hashlib
import json
import platform
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from statistics import mean, median

from led_planning.engine.synthetic_demand import DEFAULTS, generate
from led_planning.engine.forecasting import validate_daily, seasonal_naive, multi_resolution_forecast, calibration_error_vectors
from led_planning.engine.reconciliation import variance_weights, reconcile, ppc_wls, protection_scale
from led_planning.tools import exp01_integrated as exp01

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parents[1]/'research_data/integrated/exp02'
MASTER=Path(__file__).resolve().parents[1]/'research_data/integrated/exp01_master_snapshot.json'
CONFIG01=Path(__file__).resolve().parents[1]/'research_data/integrated/exp01_config.json'
SEEDS=[261101,261102,261103,261104,261105]
ORIGINS=['2026-07-06','2026-07-27','2026-08-17','2026-09-28']
METHODS=['seasonal_naive','wls','ppc_wls']
SCENARIOS=['S1_baseline','S2_chip_shortage']
SOURCE_FILES=['engine/synthetic_demand.py','engine/forecasting.py','engine/reconciliation.py','engine/mts.py',
              'engine/timed.py','engine/explosion.py','engine/capacity_schedule.py','tools/exp01_integrated.py',
              'tools/exp02_confirmation.py']
APP=ROOT/'custom_apps/led_planning/led_planning'


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path,obj):path.write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+'\n')


def freeze():
    if (OUT/'manifest.json').exists():raise ValueError('Manifest already exists; do not overwrite a frozen experiment')
    master=json.loads(MASTER.read_text()); old=json.loads(CONFIG01.read_text())
    origins=[date.fromisoformat(o) for o in ORIGINS]
    if any((b-a).days<14 for a,b in zip(origins,origins[1:])):raise ValueError('Evaluation windows overlap')
    if origins[-1]+timedelta(days=13)>date(2026,10,31):raise ValueError('Horizon exceeds dataset')
    if origins[0]-timedelta(days=1)-timedelta(days=84+224)<date(2024,11,1):raise ValueError('Insufficient training/calibration history')
    manifest={'experiment':'EXP-02-v1','frozen_utc':datetime.now(timezone.utc).isoformat(),
      'seeds':SEEDS,'origins':ORIGINS,'origin_convention':'first forecast day; training/calibration through prior day',
      'horizon_days':14,'methods':METHODS,'scenarios':SCENARIOS,'expected_evaluations':120,
      'generator':{'start':'2024-11-01','months':24,'settings':DEFAULTS,'seed_audit':'Exact seed-in-context search of project source, documentation, JSON and notebook found no earlier use; compressed/externally inaccessible archives not independently searchable.'},
      'forecast':'seasonal naive last week; WLS/PPC independent 28-day nodes; three calibration origins at as-of minus 84, 56, 28 days; delta=0.05; first 14 days scored; no post-origin observation in forecast',
      'planning':{'fg_stock_each':40,'sfg_stock':0,'rm_stock':10000,'s2_chip_stock':0,'critical_item':'RM-LED-CHIP-3030',
                  'review_days':7,'lead_days':7,'safety_stock':0,'lot_multiple':1,'mrp_lead_days':0,
                  'capacity_hours_per_day':8,'job_card_hours':0,'calendar':'all calendar days assumed',
                  'material_rule':'all RM available => SFG instant; any RM shortage blocks entire FG order'},
      'master':{'path':str(MASTER.relative_to(ROOT)),'sha256':digest(MASTER),'retrospective':True,
                'company':master['company'],'master_as_of':master['as_of_date'],'operations':old['operations']},
      'source_sha256':{name:digest(APP/name) for name in SOURCE_FILES},'python':platform.python_version(),
      'pairing':'20 paired seed-origin clusters, four origins nested in each of five seeds; no significance tests or confidence intervals',
      'measures':'MAE and WAPE; FG decision vector equality; fractional unrounded obligation differences before lot rounding; chip Nos; hours',
      'status':'prospectively frozen within this workspace; synthetic, not external preregistration or real-world confirmation'}
    OUT.mkdir(parents=True,exist_ok=True);dump(OUT/'manifest.json',manifest)
    (OUT/'manifest.sha256').write_text(digest(OUT/'manifest.json')+'  manifest.json\n')
    return {'manifest_sha256':digest(OUT/'manifest.json'),'frozen_utc':manifest['frozen_utc'],'expected_evaluations':120}


def check_manifest():
    path=OUT/'manifest.json';expected=(OUT/'manifest.sha256').read_text().split()[0]
    if digest(path)!=expected:raise ValueError('Frozen manifest hash mismatch')
    m=json.loads(path.read_text())
    if m['seeds']!=SEEDS or m['origins']!=ORIGINS or m['methods']!=METHODS:raise ValueError('Configuration differs')
    if digest(MASTER)!=m['master']['sha256']:raise ValueError('Master snapshot changed')
    for name,sha in m['source_sha256'].items():
        if digest(APP/'research_data/frozen_sources'/name)!=sha:raise ValueError('Frozen source changed: '+name)
    return m


def make_forecasts(rows, first_day):
    """Train only through the day preceding first_day, including calibration."""
    first=date.fromisoformat(first_day); asof=first-timedelta(days=1)
    history=[r for r in rows if date.fromisoformat(r['demand_date'])<=asof]
    series=validate_daily(history); calibration=[asof-timedelta(days=d) for d in (84,56,28)]
    assert max(calibration)+timedelta(days=28)<=asof
    multi=multi_resolution_forecast(history,asof);errors=calibration_error_vectors(history,calibration)
    paths={method:{str(asof):[]} for method in METHODS};fallback=[]
    for item in sorted(series):
        payload=multi[item]; variances=variance_weights(errors[item])
        actual_paths=[[float(series[item][c+timedelta(days=h)]) for h in range(1,29)] for c in calibration]
        weighted=reconcile(payload['y_hat'],variances)['daily']
        constrained=ppc_wls(payload['y_hat'],variances,payload['daily_baseline'],delta=.05,
                            calibration_scale=protection_scale(actual_paths))
        if constrained['fallback']:fallback.append(item)
        predictions={'seasonal_naive':[float(q) for _,q in seasonal_naive(series[item],asof,28)],
                     'wls':weighted,'ppc_wls':constrained['daily']}
        for method in METHODS:
            for index,qty in enumerate(predictions[method],1):
                paths[method][str(asof)].append({'item_code':item,'forecast_date':str(asof+timedelta(days=index)),
                                                'forecast_qty':str(qty)})
    return asof,paths,fallback


def build_seed(seed, m):
    data=generate(start='2024-11-01',months=24,seed=seed)
    series=validate_daily(data['rows'])
    observations={(r['item_code'],r['demand_date']):Decimal(r['quantity']) for r in data['rows']}
    master=json.loads(MASTER.read_text());rates={item:row['minutes_per_unit'] for item,row in m['master']['operations'].items()}
    output={'seed':seed,'manifest_sha256':digest(OUT/'manifest.json'),
            'dataset_sha256':hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
            'dataset_configuration':data['configuration'],'origins':{}}
    for first in ORIGINS:
        asof,paths,fallback=make_forecasts(data['rows'],first)
        old=exp01.ORIGIN
        try:
            exp01.ORIGIN=str(asof)
            result=exp01.evaluate(master,paths,observations,rates)
        finally:exp01.ORIGIN=old
        output['origins'][first]={'forecast_asof':str(asof),'paths':paths,'ppc_fallback_items':fallback,'results':result}
    return output


def run_seed(seed):
    m=check_manifest()
    if seed not in SEEDS:raise ValueError('Seed not in frozen manifest')
    target=OUT/f'replication_{seed}.json'
    if target.exists():raise ValueError('Replication already exists; use --verify')
    output=build_seed(seed,m)
    dump(target,output)
    return {'seed':seed,'origin_count':len(ORIGINS),'evaluations':len(ORIGINS)*len(METHODS)*len(SCENARIOS),
            'dataset_sha256':output['dataset_sha256'],'artifact_sha256':digest(target)}


def summarize(persist=True):
    m=check_manifest();reps=[json.loads((OUT/f'replication_{seed}.json').read_text()) for seed in SEEDS]
    if any(r['manifest_sha256']!=digest(OUT/'manifest.json') for r in reps):raise ValueError('Wrong manifest')
    rows=[]
    for rep in reps:
        for origin in ORIGINS:
            obj=rep['origins'][origin]
            for scenario in SCENARIOS:
                for row in obj['results'][scenario]:
                    metrics=row['schedule']['metrics'] if row['schedule'] else {'total_hours':0,'scheduled_hours':0,'blocked_hours':0,'initial_overload_hours':0,'total_lateness_days':0,'blocked_orders':0}
                    rows.append({'seed':rep['seed'],'origin':origin,'scenario':scenario,'method':row['method'],
                        'mae':row['mae'],'wape_pct':row['wape_pct'],'fg':row['fg_replenishment'],
                        'unrounded':{k:v['unrounded_obligation'] for k,v in row['mts'].items()},
                        'chip_gross':float(row['gross_by_item'].get('RM-LED-CHIP-3030',0)),
                        'chip_shortage':float(row['rm_shortages'].get('RM-LED-CHIP-3030',0)),
                        'shortage_items':len(row['rm_shortages']),'metrics':metrics,'fallback_items':obj['ppc_fallback_items']})
    if len(rows)!=120:raise ValueError('Incorrect evaluation count')
    aggregate={}
    for scenario in SCENARIOS:
        aggregate[scenario]={}
        for method in METHODS:
            a=[r for r in rows if r['scenario']==scenario and r['method']==method]
            aggregate[scenario][method]={k:mean(float(r[k]) for r in a) for k in ('mae','wape_pct','chip_gross','chip_shortage','shortage_items')}
            for k in ('total_hours','scheduled_hours','blocked_hours','initial_overload_hours','total_lateness_days','blocked_orders'):
                aggregate[scenario][method][k]=mean(float(r['metrics'][k]) for r in a)
    pairs={}
    for scenario in SCENARIOS:
        pairs[scenario]={}
        for left,right in [('seasonal_naive','wls'),('seasonal_naive','ppc_wls'),('wls','ppc_wls')]:
            entries=[]
            for seed in SEEDS:
                for origin in ORIGINS:
                    a=next(r for r in rows if (r['seed'],r['origin'],r['scenario'],r['method'])==(seed,origin,scenario,left))
                    b=next(r for r in rows if (r['seed'],r['origin'],r['scenario'],r['method'])==(seed,origin,scenario,right))
                    fa={k:float(v) for k,v in a['fg'].items()};fb={k:float(v) for k,v in b['fg'].items()}
                    raw_diff=any(abs(float(a['unrounded'][k])-float(b['unrounded'][k]))>1e-6 for k in fa)
                    identical=all(fa[k]==fb[k] for k in fa)
                    entries.append({'seed':seed,'origin':origin,'mae_delta_right_minus_left':b['mae']-a['mae'],
                        'wape_delta_pp_right_minus_left':b['wape_pct']-a['wape_pct'],
                        'fg_total_delta_right_minus_left':sum(fb.values())-sum(fa.values()),
                        'fg_abs_item_delta':sum(abs(fb[k]-fa[k]) for k in fa),
                        'decision_identical':identical,'raw_unrounded_diff':raw_diff,
                        'chip_shortage_delta':b['chip_shortage']-a['chip_shortage'],
                        'blocked_hours_delta':b['metrics']['blocked_hours']-a['metrics']['blocked_hours']})
            deltas=[e['mae_delta_right_minus_left'] for e in entries]
            pairs[scenario][left+'_vs_'+right]={'entries':entries,'mean_mae_delta':mean(deltas),'median_mae_delta':median(deltas),
                'mean_wape_delta_pp':mean(e['wape_delta_pp_right_minus_left'] for e in entries),
                'median_wape_delta_pp':median(e['wape_delta_pp_right_minus_left'] for e in entries),
                'right_lower_mae':sum(x < -1e-9 for x in deltas),'right_higher_mae':sum(x > 1e-9 for x in deltas),
                'mae_ties':sum(abs(x)<=1e-9 for x in deltas),'decision_identical':sum(e['decision_identical'] for e in entries),
                'raw_different_but_same_rounded':sum(e['decision_identical'] and e['raw_unrounded_diff'] for e in entries),
                'mean_abs_fg_item_delta':mean(e['fg_abs_item_delta'] for e in entries),
                'mean_chip_shortage_delta':mean(e['chip_shortage_delta'] for e in entries),
                'mean_blocked_hours_delta':mean(e['blocked_hours_delta'] for e in entries),
                'seed_mean_mae_delta':{str(seed):mean(e['mae_delta_right_minus_left'] for e in entries if e['seed']==seed) for seed in SEEDS},
                'origin_mean_mae_delta':{origin:mean(e['mae_delta_right_minus_left'] for e in entries if e['origin']==origin) for origin in ORIGINS}}
    result={'manifest_sha256':digest(OUT/'manifest.json'),'evaluations':len(rows),'aggregate':aggregate,'pairs':pairs,
            'ppc_fallback_item_origin_count':sum(len(rep['origins'][o]['ppc_fallback_items']) for rep in reps for o in ORIGINS)}
    if persist:
        if (OUT/'summary.json').exists() or (OUT/'per_origin.json').exists():
            raise ValueError('Aggregate artifacts already exist; use --verify')
        dump(OUT/'per_origin.json',rows);dump(OUT/'summary.json',result)
        return result
    return result, rows


def verify():
    m=check_manifest(); saved=json.loads((OUT/'summary.json').read_text()); rows=json.loads((OUT/'per_origin.json').read_text())
    computed,computed_rows=summarize(persist=False)
    if saved!=computed or rows!=computed_rows:raise AssertionError('Aggregation differs')
    for seed in SEEDS:
        if build_seed(seed,m)!=json.loads((OUT/f'replication_{seed}.json').read_text()):
            raise AssertionError('Forecast or pipeline replay differs: '+str(seed))
    return {'status':'PASS','manifest_sha256':digest(OUT/'manifest.json'),'replications':len(SEEDS),'evaluations':120}


def main():
    parser=argparse.ArgumentParser();group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--freeze',action='store_true');group.add_argument('--seed',type=int);group.add_argument('--summarize',action='store_true');group.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    result=freeze() if args.freeze else run_seed(args.seed) if args.seed else summarize() if args.summarize else verify()
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':main()
