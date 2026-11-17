"""Single-origin non-posting forecast -> MTS -> MRP -> test-bench evaluation."""
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from led_planning.engine.mts import calculate as mts
from led_planning.engine.timed import plan
from led_planning.engine.capacity_schedule import compare

ROOT=Path(__file__).resolve().parents[4]
HOLDOUT=Path(__file__).resolve().parents[1]/'research_data/P08-RESUME-10/holdout'
OUT=Path(__file__).resolve().parents[1]/'research_data/integrated'
METHODS=('seasonal_naive','wls','ppc_wls')
ORIGIN='2026-09-05'; HORIZON=14


def evaluate(master, paths, observations, rates):
    origin=date.fromisoformat(ORIGIN); items=sorted(master['finished_goods'])
    expected_dates=[str(origin+timedelta(days=i)) for i in range(1,HORIZON+1)]
    results={}; boms=master['boms']
    policies={item:{'action':'Manufacture' if bom else 'Purchase','lead_days':0} for item,bom in boms.items()}
    for scenario, chip in [('S1_baseline',10000),('S2_chip_shortage',0)]:
        scenario_results=[]
        for method in METHODS:
            rows=paths[method][ORIGIN]; mapped={(r['item_code'],r['forecast_date']):Decimal(r['forecast_qty']) for r in rows}
            if len(mapped)!=len(rows) or set(k[0] for k in mapped)!=set(items): raise ValueError('Forecast item/date duplicates or mismatch')
            if any((item,day) not in mapped or (item,day) not in observations for item in items for day in expected_dates): raise ValueError('Missing forecast/actual day')
            errors=[abs(mapped[item,day]-observations[item,day]) for item in items for day in expected_dates]
            actual_total=sum((observations[item,day] for item in items for day in expected_dates),Decimal(0))
            error_total=sum(errors,Decimal(0)); decisions={}; demands=[]
            due=str(origin+timedelta(days=7))
            for item in items:
                decision=mts({'as_of_date':ORIGIN,'review_days':7,'lead_days':7,
                    'forecast':[{'date':day,'qty':str(mapped[item,day])} for day in expected_dates],
                    'on_hand':'40','reserved':'0','commitments':[],'receipts':[],
                    'safety_stock':{'type':'fixed','qty':0},'order_multiple':1,'draft_claims':[]})
                decisions[item]=decision
                if Decimal(decision['new_replenishment_qty']):
                    demands.append({'id':item,'item':item,'qty':decision['new_replenishment_qty'],'date':due,'priority':0})
            stock={item:('10000' if bom is None else '0') for item,bom in boms.items()}
            stock['RM-LED-CHIP-3030']=str(chip)
            snapshot={'as_of_date':ORIGIN,'horizon_days':28,'boms':boms,'demands':demands,'available_stock':stock,
                      'supplies':[],'policies':policies,'exceptions':[]}
            mrp=plan(snapshot) if demands else {'requirements':[],'shortages':[],'recommendations':[],'exceptions':[]}
            if mrp['exceptions']: raise ValueError('MRP has unresolved exceptions')
            gross=defaultdict(Decimal); net=defaultdict(Decimal); allocated=defaultdict(Decimal); shortages_by_fg=defaultdict(list)
            for row in mrp['requirements']:
                item=row['item'];gross[item]+=Decimal(row['gross_qty']);net[item]+=Decimal(row['net_qty']);allocated[item]+=Decimal(row['allocated_qty'])
                if boms[item] is None and Decimal(row['net_qty'])>0:shortages_by_fg[row['demand_id']].append(item)
            jobs=[];ready={}
            for demand in demands:
                item=demand['item'];qty=Decimal(demand['qty']);hours=qty*Decimal(str(rates[item]))/60
                jobs.append({'name':item,'qty':str(qty),'hours':str(hours),'due':due})
                ready[item]=None if shortages_by_fg[item] else ORIGIN
            schedule=compare(jobs,ORIGIN,8,ready_dates=ready) if jobs else None
            scenario_results.append({'method':method,'mae':float(error_total/len(errors)),
                'wape_pct':float(error_total/actual_total*100) if actual_total else None,
                'forecast_14d':{item:str(sum((mapped[item,day] for day in expected_dates),Decimal(0))) for item in items},
                'mts':decisions,'fg_replenishment':{k:v['new_replenishment_qty'] for k,v in decisions.items()},
                'requirements':mrp['requirements'],'recommendations':mrp['recommendations'],
                'gross_by_item':{k:str(v) for k,v in sorted(gross.items())},
                'net_by_item':{k:str(v) for k,v in sorted(net.items())},
                'allocated_by_item':{k:str(v) for k,v in sorted(allocated.items())},
                'rm_shortages':{k:str(v) for k,v in sorted(net.items()) if boms[k] is None and v},
                'blocked_reasons':dict(shortages_by_fg),'schedule':schedule})
        results[scenario]=scenario_results
    return results


def inputs():
    paths=json.loads((HOLDOUT/'forecast_paths.json').read_text())
    with (HOLDOUT/'synthetic_led_daily.csv').open(newline='') as f:
        observations={(r['item_code'],r['demand_date']):Decimal(r['quantity']) for r in csv.DictReader(f)}
    return paths,observations


def run_site():
    import frappe
    from led_planning.tests.mts04_isolation import assert_write_site
    from led_planning.adapters.simulation import master_snapshot
    identity=assert_write_site(); master=master_snapshot(); rates={};ops={}
    for item in master['finished_goods']:
        bom=frappe.get_doc('BOM',master['boms'][item]['name'])
        rows=[r for r in bom.operations if r.workstation=='Electrical Test Bench']
        if len(rows)!=1 or rows[0].fixed_time or not bom.quantity: raise ValueError('Unverified test operation')
        rates[item]=str(Decimal(str(rows[0].time_in_mins))/Decimal(str(bom.quantity)))
        ops[item]={'bom':bom.name,'operation':rows[0].operation,'station':rows[0].workstation,'minutes_per_unit':rates[item]}
    station=frappe.get_doc('Workstation','Electrical Test Bench')
    if station.production_capacity!=1 or station.total_working_hours!=8:raise ValueError('Workstation capacity changed')
    paths,observations=inputs(); results=evaluate(master,paths,observations,rates)
    config={'status':'exploratory; historical holdout previously examined','origin':ORIGIN,'horizon_days':14,
        'fit_end':'2026-06-13','calibration_end':'2026-09-05','methods':METHODS,
        'master_identity':identity,'master_as_of':master['as_of_date'], 'master_caveat':'Current ERPNext BOM applied retrospectively to historical synthetic origin; not historical inventory.',
        'fg_opening_per_item':40,'sfg_opening':0,'raw_opening':10000,'critical_item':'RM-LED-CHIP-3030',
        'critical_stock_s1':10000,'critical_stock_s2':0,'review_days':7,'lead_days':7,'safety_stock':0,'lot_multiple':1,
        'mrp_lead_days':0,'capacity_hours_per_day':8,'job_card_load':0,'calendar':'all calendar days assumed',
        'production_assumptions':'SFG production instantaneous; raw shortages block entire pegged FG order; materials and capacity not reserved; no actual WO or stock postings.',
        'operations':ops,'input_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [HOLDOUT/'forecast_paths.json',HOLDOUT/'synthetic_led_daily.csv',HOLDOUT/'config.json']}}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'exp01_master_snapshot.json').write_text(json.dumps(master,indent=2,default=str)+'\n')
    (OUT/'exp01_config.json').write_text(json.dumps(config,indent=2,default=str)+'\n')
    (OUT/'exp01_results.json').write_text(json.dumps(results,indent=2,default=str)+'\n')
    return {'identity':identity,'config':config,'summary':{name:[{'method':r['method'],'mae':r['mae'],'wape_pct':r['wape_pct'],
        'fg':r['fg_replenishment'],'rm_shortages':r['rm_shortages'],'metrics':r['schedule']['metrics'] if r['schedule'] else None}
        for r in records] for name,records in results.items()}}


def reproduce():
    config=json.loads((OUT/'exp01_config.json').read_text())
    for name,digest in config['input_sha256'].items():
        if hashlib.sha256((HOLDOUT/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Input hash mismatch: '+name)
    if config['fit_end']>config['calibration_end'] or config['calibration_end']>ORIGIN:
        raise ValueError('Chronological split invalid')
    master=json.loads((OUT/'exp01_master_snapshot.json').read_text())
    paths,observations=inputs()
    rates={item:row['minutes_per_unit'] for item,row in config['operations'].items()}
    expected=json.loads((OUT/'exp01_results.json').read_text())
    current=evaluate(master,paths,observations,rates)
    if current!=expected: raise AssertionError('Results do not reproduce')
    return {'status':'PASS','methods':list(METHODS),'scenarios':list(current),'origin':ORIGIN,'input_hashes_verified':True}


if __name__ == '__main__':
    print(json.dumps(reproduce(),sort_keys=True))
