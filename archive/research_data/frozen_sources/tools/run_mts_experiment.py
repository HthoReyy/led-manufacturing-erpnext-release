"""Frozen, non-posting MTS holdout using the existing LED manufacturing simulator."""
import csv, gzip, hashlib, json, math
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
from led_planning.engine.mts import calculate
from led_planning.engine.manufacturing_simulator import ManufacturingSimulator, scenario_definitions, _stringify
from led_planning.engine.forecasting import validate_daily

ROOT=Path(__file__).resolve().parents[4]/'docs/led-manufacturing'
OLD=ROOT/'08-custom-mrp/evidence'
OUT=ROOT/'09-mts-inventory-planning/evidence/experiment'
METHODS=('seasonal_naive','weekday_mean','independent_daily','ols','wls','ppc_wls')
COST={'fg_holding_per_unit_day':'0.10','sfg_holding_per_unit_day':'0.05','rm_holding_per_unit_day':'0.02',
      'purchase_order_fixed':'3','manufacturing_order_fixed':'5','lost_sale_per_unit':'4','backorder_unit_day':'0.5'}
D=Decimal


class MTSSimulator(ManufacturingSimulator):
    def __init__(self, master, scenario, start, demand_policy):
        super().__init__(master,scenario,start)
        if demand_policy not in ('lost_sales','backorder'): raise ValueError('Unsupported demand policy')
        self.demand_policy=demand_policy; self.review_log=[]; self.lost=defaultdict(D)
        self.immediate=defaultdict(D); self.stockout_item_days=0; self.holding_cost=D(0)

    def review(self, origin, predictions):
        self.current=origin
        grouped=defaultdict(list)
        for row in predictions: grouped[row['item_code']].append({'date':row['forecast_date'],'qty':row['forecast_qty']})
        for item, forecast in sorted(grouped.items()):
            pipeline=[]
            for job in self.jobs.values():
                if job['item']==item and job['parent_job'] is None and job['status']!='Completed':
                    pipeline.append({'source':job['id'],'qty':str(job['qty']),
                                     'date':str(max(origin,job['planned_completion']))})
            commitments=([{'source':'backlog:'+item,'date':str(origin),'qty':str(self.backlog[item])}]
                         if self.backlog[item] else [])
            row=calculate({'as_of_date':str(origin),'review_days':7,'lead_days':7,'forecast':forecast,
                'on_hand':str(self.on_hand[item]),'reserved':0,'commitments':commitments,'receipts':pipeline,
                'safety_stock':{'type':'fixed','qty':10},'order_multiple':5})
            qty=D(row['new_replenishment_qty'])
            if qty: self._make_job(item,qty,origin+timedelta(days=7),reason='mts')
            self.review_log.append({'origin':str(origin),'item':item,**row})

    def _fulfill(self, day, actual_by_item):
        served, unmet={},{}
        for item, value in actual_by_item.items():
            actual=D(str(value)); self.actual_demand_by_item[item]+=actual
            available=max(D(0),self.on_hand[item]); prior=self.backlog[item]
            old_served=min(available,prior); available-=old_served
            current_served=min(available,actual); served_total=old_served+current_served
            self.on_hand[item]-=served_total; self.served_by_item[item]+=served_total
            self.immediate[item]+=current_served
            shortage=actual-current_served
            if shortage>0: self.stockout_item_days+=1
            self.unmet_by_item[item]+=shortage
            if self.demand_policy=='backorder': self.backlog[item]=prior-old_served+shortage
            else: self.backlog[item]=D(0); self.lost[item]+=shortage
            served[item]=served_total; unmet[item]=self.backlog[item] if self.demand_policy=='backorder' else shortage
        self.backlog_unit_days+=sum(self.backlog.values(),D(0))
        return served,unmet

    def advance(self, day, actual):
        super().advance(day,actual)
        # on_hand excludes components already reserved for an unstarted job;
        # count these held units as inventory until they are consumed.
        cats=defaultdict(D)
        for item,q in self.on_hand.items(): cats[self._category(item)]+=q
        for job in self.jobs.values():
            for item,q in job['component_ready'].items(): cats[self._category(item)]+=q
        self.holding_cost+=(cats['FG']*D(COST['fg_holding_per_unit_day'])+
                            cats['SFG']*D(COST['sfg_holding_per_unit_day'])+cats['RM']*D(COST['rm_holding_per_unit_day']))


def run_one(master,series,paths,method,scenario_name,policy):
    scenario=scenario_definitions(master)[scenario_name]
    origins=sorted(date.fromisoformat(x) for x in paths[method])
    sim=MTSSimulator(master,scenario,origins[0],policy); origins_set=set(origins)
    end=origins[-1]+timedelta(days=7); current=origins[0]
    while current<end:
        if current in origins_set:
            pred=paths[method][str(current)]; sim.review(current,pred)
            for row in pred:
                target=date.fromisoformat(row['forecast_date']); item=row['item_code']
                actual=series[item][target]; value=D(row['forecast_qty'])
                sim.forecast_errors.append((value,actual)); sim.forecast_errors_by_item[item].append((value,actual))
        current+=timedelta(days=1)
        sim.advance(current,{item:values[current] for item,values in series.items()})
    out=sim.result(method,scenario_name,origins)
    total=sum(sim.actual_demand_by_item.values(),D(0)); immediate=sum(sim.immediate.values(),D(0))
    lost=sum(sim.lost.values(),D(0)); back=sum(sim.backlog.values(),D(0))
    fixed=D(len(sim.purchases))*D(COST['purchase_order_fixed'])+D(len(sim.jobs))*D(COST['manufacturing_order_fixed'])
    penalty=lost*D(COST['lost_sale_per_unit']) if policy=='lost_sales' else sim.backlog_unit_days*D(COST['backorder_unit_day'])
    root_jobs=[j for j in sim.jobs.values() if j['parent_job'] is None]
    fg_days=sum((sum((D(str(v)) for k,v in row['inventory'].items() if sim._category(k)=='FG'),D(0)) for row in sim.daily_log),D(0))
    capacity=out['manufacturing_metrics']['capacity_utilization_by_workstation']
    available=sum((D(x['available_minutes']) for x in capacity.values()),D(0))
    used=sum((D(x['used_minutes']) for x in capacity.values()),D(0))
    metrics={'scenario':scenario_name,'policy':policy,'method':method,'mae':out['forecast_metrics']['mae'],
       'wape':out['forecast_metrics']['wape'],'fill_rate_immediate':str(immediate/total if total else D(0)),
       'stockout_qty':str(sum(sim.unmet_by_item.values(),D(0))),'stockout_item_days':sim.stockout_item_days,
       'lost_sales':str(lost),'ending_backlog':str(back),'backlog_unit_days':str(sim.backlog_unit_days),
       'avg_fg_inventory':str(fg_days/len(sim.daily_log)), 'holding_cost':str(sim.holding_cost),
       'fixed_order_cost':str(fixed),'shortage_cost':str(penalty),'total_cost_proxy':str(sim.holding_cost+fixed+penalty),
       'fg_replenishment_count':len(root_jobs),'fg_replenishment_qty':str(sum((j['qty'] for j in root_jobs),D(0))),
       'purchases':len(sim.purchases),'manufacturing_jobs':len(sim.jobs),'root_jobs_late_or_open':sum(j['status']!='Completed' or j['actual_completion']>j['required_date'] for j in root_jobs),
       'capacity_utilization':str(used/available if available else D(0)), 'days':len(sim.daily_log)}
    return metrics,{'metrics':metrics,'review_log':sim.review_log,'simulation':out}


def main(output=OUT):
    output.mkdir(parents=True,exist_ok=True)
    master=json.loads((OLD/'P08-RESUME-08/master_snapshot.json').read_text())
    paths=json.loads((OLD/'P08-RESUME-10/holdout/forecast_paths.json').read_text())
    with (OLD/'P08-RESUME-10/holdout/synthetic_led_daily.csv').open() as f: rows=list(csv.DictReader(f))
    series=validate_daily(rows)
    outputs=[run_one(master,series,paths,m,s,p) for s in ('S1_normal','S4_capacity_bottleneck') for p in ('lost_sales','backorder') for m in METHODS]
    metrics=[a for a,b in outputs]
    with (output/'metrics.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(metrics[0])); writer.writeheader(); writer.writerows(metrics)
    raw=json.dumps(_stringify([b for a,b in outputs]),sort_keys=True,separators=(',',':')).encode()
    with (output/'raw.json.gz').open('wb') as f:
        with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0) as z: z.write(raw)
    config={'methods':METHODS,'scenarios':['S1_normal','S4_capacity_bottleneck'],'demand_policies':['lost_sales','backorder'],
       'review_days':7,'lead_days':7,'fixed_safety_stock':10,'order_multiple':5,'cost_units':'synthetic arbitrary units',
       'costs':COST,'score_start':'2026-09-06','score_end':'2026-10-10','days':35,'seed':20261110,
       'forecast_source':'P08-RESUME-10/holdout, frozen fit through 2026-06-13 and calibration through 2026-09-05',
       'limitations':['35-day window; no tail cost or terminal pipeline valuation','planned FG completion is not guaranteed',
         'existing simulator cannot automatically reschedule all blocked production','fixed costs are per simulated purchase and manufacturing job',
         'cost proxy excludes production variable costs, capital in WIP and actual prices']}
    (output/'config.json').write_text(json.dumps(config,indent=2)+'\n')
    manifest={'raw_sha256':hashlib.sha256(raw).hexdigest(),'metrics_sha256':hashlib.sha256((output/'metrics.csv').read_bytes()).hexdigest(),
              'trajectories':len(outputs),'non_posting':True}
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps(manifest))

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=OUT)
    main(parser.parse_args().output)
