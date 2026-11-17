"""Frozen single-review lost-sales inventory episodes using EXP-02 paths.

No Frappe or ERP writes. Reuses MTSSimulator's existing lost-sales fulfillment
and the operational aggregate MTS policy; receipts are explicit research proxies.
"""
import argparse
import hashlib
import json
import platform
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from statistics import mean, median
from led_planning.engine.mts import calculate
from led_planning.engine.synthetic_demand import generate
from led_planning.tools.run_mts_experiment import MTSSimulator
from led_planning.tools.exp02_confirmation import check_manifest as check_exp02, SEEDS, ORIGINS, METHODS

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parents[1]/'research_data/integrated/exp03'
OLD=Path(__file__).resolve().parents[1]/'research_data/integrated/exp02'
APP=ROOT/'custom_apps/led_planning/led_planning'
FILES=['tools/exp03_stock_flow.py','tools/run_mts_experiment.py','tools/exp02_confirmation.py',
       'tools/exp01_integrated.py','engine/mts.py','engine/manufacturing_simulator.py',
       'engine/synthetic_demand.py','engine/timed.py','engine/forecasting.py','engine/reconciliation.py',
       'engine/explosion.py','engine/capacity_schedule.py']
D=Decimal


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path,obj):path.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n')


def freeze():
    check_exp02()
    if (OUT/'manifest.json').exists():raise ValueError('Manifest already exists')
    manifest={'experiment':'EXP-03-v1','frozen_utc':datetime.now(timezone.utc).isoformat(),
        'classification':'prespecified secondary analysis on already examined EXP-02 synthetic observations; no independent service confirmation',
        'seeds':SEEDS,'origins':ORIGINS,'methods':METHODS,'scenarios':['S1_baseline','S2_chip_shortage'],
        'episodes':120,'episode_scoring_days':14,'episodes_are_independent_resets':True,
        'start_convention':'each EXP-02 first forecast date; one decision made on prior as-of day',
        'review':'single as-of review only; no second review inside episode, despite policy review_days=7',
        'opening_fg_per_item':40,'safety_stock':0,'mts_review_days':7,'lead_days':7,'lot_multiple':1,
        'fulfillment':'lost sales; receipt then same-day demand, no backlog',
        'receipt_s1':'ordered FG arrives as a deterministic production proxy at as-of + 7 calendar days; materials/capacity assumed sufficient',
        'receipt_s2':'if EXP-02 MRP reports a leaf material shortage for FG, entire order blocked through episode; otherwise same proxy as S1',
        'source_of_s2_block':'EXP-02 frozen multi-level MRP result; no physical chip or production stock-flow is simulated',
        'cost_units':'synthetic arbitrary cost points, not real currency or enterprise rates',
        'holding_per_unit_end_day':'0.10','lost_sale_per_unit':'4.00','fixed_order_cost':'5.00',
        'ordering_cost_timing':'one charge on as-of decision per positive order, including orders blocked later',
        'inventory_time_average':'sum of each FG ending stock / 14 scoring days; FG share same Nos UOM',
        'capacity':'no dynamic workstation capacity in stock-flow proxy; EXP-02 feasibility remains separate',
        'terminal':'no salvage value or terminal pipeline valuation; blocked orders remain outstanding',
        'exp02_manifest_sha256':digest(OLD/'manifest.json'),
        'exp02_artifact_sha256':{str(seed):digest(OLD/f'replication_{seed}.json') for seed in SEEDS},
        'source_sha256':{name:digest(APP/name) for name in FILES},'python':platform.python_version(),
        'primary_metrics':'episode fill ratio, lost Nos, 14-day mean and terminal total FG on-hand, stockout item-days, holding, shortage, order, total proxy points',
        'statistics':'paired per seed-origin; four origins nested within five seeds; no inferential significance claims'}
    OUT.mkdir(parents=True,exist_ok=True);dump(OUT/'manifest.json',manifest)
    (OUT/'manifest.sha256').write_text(digest(OUT/'manifest.json')+'  manifest.json\n')
    return {'status':'FROZEN','manifest_sha256':digest(OUT/'manifest.json'),'frozen_utc':manifest['frozen_utc']}


def check():
    m=json.loads((OUT/'manifest.json').read_text())
    if digest(OUT/'manifest.json')!=(OUT/'manifest.sha256').read_text().split()[0]:raise ValueError('manifest hash mismatch')
    check_exp02()
    if digest(OLD/'manifest.json')!=m['exp02_manifest_sha256']:raise ValueError('EXP-02 manifest changed')
    for seed in SEEDS:
        if digest(OLD/f'replication_{seed}.json')!=m['exp02_artifact_sha256'][str(seed)]:raise ValueError('EXP-02 result changed')
    for path,sha in m['source_sha256'].items():
        if digest(APP/'research_data/frozen_sources'/path)!=sha:raise ValueError('Frozen source changed: '+path)
    return m


def trajectory(item,asof,forecasts,actual,*,initial=40,lead=7,review=7,holding='0.10',penalty='4',fixed='5',blocked=False):
    """Score one explicit path, receiving only on the due date if not blocked."""
    asof=date.fromisoformat(str(asof)); initial=D(str(initial)); forecasts=[D(str(x)) for x in forecasts]; actual=[D(str(x)) for x in actual]
    if len(forecasts)!=len(actual) or len(actual)!=review+lead:raise ValueError('Forecast and actual must cover the protection horizon')
    if initial<0 or any(v<0 or not v.is_finite() for v in forecasts+actual):raise ValueError('Nonnegative finite inputs required')
    dates=[asof+timedelta(days=i) for i in range(1,len(actual)+1)]
    decision=calculate({'as_of_date':str(asof),'review_days':review,'lead_days':lead,
        'forecast':[{'date':str(day),'qty':str(q)} for day,q in zip(dates,forecasts)],
        'on_hand':str(initial),'reserved':0,'commitments':[],'receipts':[],
        'safety_stock':{'type':'fixed','qty':0},'order_multiple':1,'draft_claims':[]})
    order=D(decision['new_replenishment_qty']);due=asof+timedelta(days=lead)
    master={'boms':{item:{'output_qty':'1','components':[]}},'items':{item:{'category':'FG'}},
            'manufacturing':{},'capacities':{},'primary_workstation':'not-used'}
    sim=MTSSimulator(master,{'opening_inventory':{item:str(initial)}},asof,'lost_sales')
    pending=order;records=[{'date':str(asof),'scored':False,'opening':str(initial),'forecast':None,
        'order_placed':str(order),'order_due':str(due) if order else None,'outstanding':str(pending),
        'receipt':'0','demand':'0','fulfilled':'0','lost':'0','ending':str(initial),
        'holding_cost':'0','shortage_cost':'0','ordering_cost':str(D(fixed) if order else D(0)),
        'receipt_status':'blocked_material' if blocked and order else 'planned' if order else 'none'}]
    for day,predicted,observed in zip(dates,forecasts,actual):
        opening=sim.on_hand[item];receipt=D(0)
        if day==due and pending and not blocked:
            receipt=pending;pending=D(0);sim.on_hand[item]+=receipt
        served,unmet=sim._fulfill(day,{item:observed});fulfilled=served[item];lost=unmet[item];ending=sim.on_hand[item]
        if ending!=opening+receipt-fulfilled or fulfilled+lost!=observed or ending<0:raise AssertionError('Flow invariant failed')
        records.append({'date':str(day),'scored':True,'opening':str(opening),'forecast':str(predicted),'order_placed':'0',
            'order_due':str(due) if order else None,'outstanding':str(pending),'receipt':str(receipt),
            'demand':str(observed),'fulfilled':str(fulfilled),'lost':str(lost),'ending':str(ending),
            'holding_cost':str(ending*D(holding)),'shortage_cost':str(lost*D(penalty)),'ordering_cost':'0',
            'receipt_status':'blocked_material' if blocked and pending else 'planned' if pending else 'received' if order else 'none'})
    scored=records[1:];total=sum((D(r['demand']) for r in scored),D(0));fulfilled=sum((D(r['fulfilled']) for r in scored),D(0));lost=sum((D(r['lost']) for r in scored),D(0))
    holding_sum=sum((D(r['holding_cost']) for r in scored),D(0));shortage_sum=sum((D(r['shortage_cost']) for r in scored),D(0));ordering=D(records[0]['ordering_cost'])
    return {'item':item,'asof':str(asof),'decision':decision,'blocked_material':bool(blocked),'daily':records,
        'metrics':{'demand':str(total),'fulfilled':str(fulfilled),'lost':str(lost),'fill_rate':str(fulfilled/total) if total else None,
            'ending_inventory':str(sim.on_hand[item]),'inventory_days':str(sum((D(r['ending']) for r in scored),D(0))),
            'stockout_item_days':sum(D(r['lost'])>0 for r in scored),'holding_cost':str(holding_sum),
            'shortage_cost':str(shortage_sum),'ordering_cost':str(ordering),'total_cost':str(holding_sum+shortage_sum+ordering),
            'order_qty':str(order),'receipt_qty':str(order-pending),'outstanding':str(pending)}}


def example():
    check();target=OUT/'numerical_example.json'
    if target.exists():raise ValueError('Example already exists')
    result=trajectory('FG-EXAMPLE','2026-01-01',[4,4,4,3],[4,4,4,1],initial=5,lead=3,review=1)
    rows=result['daily'];expected=[('5','0','0','5'),('5','0','4','1'),('1','0','1','0'),('0','10','4','6'),('6','0','1','5')]
    assert [(r['opening'],r['receipt'],r['fulfilled'],r['ending']) for r in rows]==expected
    assert result['decision']['new_replenishment_qty']=='10'
    assert D(result['metrics']['lost'])==3 and D(result['metrics']['holding_cost'])==D('1.2')
    assert D(result['metrics']['shortage_cost'])==12 and D(result['metrics']['ordering_cost'])==5 and D(result['metrics']['total_cost'])==D('18.2')
    assert result==trajectory('FG-EXAMPLE','2026-01-01',[4,4,4,3],[4,4,4,1],initial=5,lead=3,review=1)
    dump(target,{'expected':{'order':10,'lost':3,'holding':'1.2','shortage':12,'ordering':5,'total':'18.2'},'observed':result,'status':'PASS'})
    return {'status':'PASS','order':10,'lost':3,'total_cost':'18.2','rows':len(rows)}


def build():
    m=check();example_file=OUT/'numerical_example.json'
    if not example_file.exists() or json.loads(example_file.read_text())['status']!='PASS':raise ValueError('Independent example must pass first')
    episodes=[]
    for seed in SEEDS:
        rep=json.loads((OLD/f'replication_{seed}.json').read_text());data=generate(seed=seed)
        datahash=hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        if datahash!=rep['dataset_sha256']:raise ValueError('Synthetic demand hash changed')
        actual={(r['item_code'],r['demand_date']):r['quantity'] for r in data['rows']}
        for origin in ORIGINS:
            case=rep['origins'][origin];asof=case['forecast_asof'];dates=[str(date.fromisoformat(origin)+timedelta(days=i)) for i in range(14)]
            for scenario in m['scenarios']:
                for method in METHODS:
                    source=next(r for r in case['results'][scenario] if r['method']==method)
                    by_item={}
                    for row in case['paths'][method][asof]:by_item.setdefault(row['item_code'],{})[row['forecast_date']]=row['forecast_qty']
                    trajectories=[]
                    for item in sorted(by_item):
                        path=trajectory(item,asof,[by_item[item][day] for day in dates],[actual[item,day] for day in dates],
                            blocked=bool(source['blocked_reasons'].get(item)))
                        if path['decision']['new_replenishment_qty']!=source['fg_replenishment'][item]:raise ValueError('MTS decision drift')
                        trajectories.append(path)
                    totals={key:sum((D(t['metrics'][key]) for t in trajectories),D(0)) for key in
                        ['demand','fulfilled','lost','ending_inventory','inventory_days','holding_cost','shortage_cost','ordering_cost','total_cost','order_qty','receipt_qty','outstanding']}
                    metrics={k:str(v) for k,v in totals.items()}
                    metrics.update({'fill_rate':str(totals['fulfilled']/totals['demand']) if totals['demand'] else None,
                        'average_inventory_total':str(totals['inventory_days']/14),
                        'stockout_item_days':sum(t['metrics']['stockout_item_days'] for t in trajectories),
                        'order_count':sum(D(t['metrics']['order_qty'])>0 for t in trajectories)})
                    episodes.append({'seed':seed,'origin':origin,'scenario':scenario,'method':method,'mae':source['mae'],
                                     'metrics':metrics,'trajectories':trajectories})
    if len(episodes)!=120:raise AssertionError('Wrong episode count')
    return episodes


def summarize(episodes):
    aggregate={};pairs={}
    for scenario in ('S1_baseline','S2_chip_shortage'):
        aggregate[scenario]={};pairs[scenario]={}
        for method in METHODS:
            rows=[r for r in episodes if r['scenario']==scenario and r['method']==method]
            values={k:mean(float(r['metrics'][k]) for r in rows) for k in ('fill_rate','lost','average_inventory_total','ending_inventory','holding_cost','shortage_cost','ordering_cost','total_cost','stockout_item_days','order_qty','receipt_qty','outstanding')}
            values['mae']=mean(r['mae'] for r in rows)
            values['per_seed']={str(s):{k:mean(float(r['metrics'][k]) for r in rows if r['seed']==s) for k in ('fill_rate','lost','total_cost')} for s in SEEDS}
            aggregate[scenario][method]=values
        for left,right in [('seasonal_naive','wls'),('seasonal_naive','ppc_wls'),('wls','ppc_wls')]:
            entries=[]
            for seed in SEEDS:
                for origin in ORIGINS:
                    a=next(r for r in episodes if (r['seed'],r['origin'],r['scenario'],r['method'])==(seed,origin,scenario,left))
                    b=next(r for r in episodes if (r['seed'],r['origin'],r['scenario'],r['method'])==(seed,origin,scenario,right))
                    entries.append({'seed':seed,'origin':origin,**{k:float(b['metrics'][k])-float(a['metrics'][k]) for k in ('fill_rate','lost','total_cost','average_inventory_total')}})
            pairs[scenario][left+'_vs_'+right]={'entries':entries,'mean_delta':{k:mean(e[k] for e in entries) for k in ('fill_rate','lost','total_cost','average_inventory_total')},
                'median_delta':{k:median(e[k] for e in entries) for k in ('fill_rate','lost','total_cost','average_inventory_total')},
                'per_seed_mean_total_cost_delta':{str(s):mean(e['total_cost'] for e in entries if e['seed']==s) for s in SEEDS},
                'cost_improved':sum(e['total_cost']<-1e-9 for e in entries),'cost_worsened':sum(e['total_cost']>1e-9 for e in entries),'cost_equal':sum(abs(e['total_cost'])<=1e-9 for e in entries)}
    return {'episodes':len(episodes),'aggregate':aggregate,'pairs':pairs,'manifest_sha256':digest(OUT/'manifest.json')}


def run():
    check()
    if (OUT/'raw_episodes.json').exists() or (OUT/'summary.json').exists():raise ValueError('Output exists; use --verify')
    episodes=build();summary=summarize(episodes);dump(OUT/'raw_episodes.json',episodes);dump(OUT/'summary.json',summary)
    return {'status':'PASS','episodes':len(episodes),'raw_sha256':digest(OUT/'raw_episodes.json')}


def verify():
    check();episodes=build()
    if episodes!=json.loads((OUT/'raw_episodes.json').read_text()) or summarize(episodes)!=json.loads((OUT/'summary.json').read_text()):raise AssertionError('Replay mismatch')
    return {'status':'PASS','episodes':len(episodes),'manifest_sha256':digest(OUT/'manifest.json'),'raw_sha256':digest(OUT/'raw_episodes.json')}


def main():
    p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--freeze',action='store_true');g.add_argument('--example',action='store_true');g.add_argument('--run',action='store_true');g.add_argument('--verify',action='store_true')
    a=p.parse_args();result=freeze() if a.freeze else example() if a.example else run() if a.run else verify();print(json.dumps(result,sort_keys=True))


if __name__=='__main__':main()
