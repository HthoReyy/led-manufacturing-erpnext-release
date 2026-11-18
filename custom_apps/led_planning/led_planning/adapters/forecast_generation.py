"""Explicit generation; MTS never calls this module. No scheduled hook enabled."""
import hashlib
import json
from datetime import date
import frappe
from led_planning.engine.synthetic_demand import generate
from led_planning.engine.operational_forecast import generate_projection


@frappe.whitelist()
def generate_version(company, items, origin, coverage_end, method='weekday_mean', delta=.05,
                     review_days=7, lead_days=7, reuse=True, save=False, data_source='Synthetic LED'):
    frappe.only_for(['System Manager','Manufacturing Manager','LED Demand Planner'])
    frappe.has_permission('LED Forecast Version',ptype='create',throw=True)
    frappe.has_permission('Company',doc=company,throw=True)
    if data_source != 'Synthetic LED': frappe.throw('Only explicit Synthetic LED dataset is supported here')
    origin=date.fromisoformat(str(origin))
    if origin > date.fromisoformat(frappe.utils.nowdate()): frappe.throw('Future origin is not allowed')
    if isinstance(items,str): items=json.loads(items)
    if not isinstance(items,list) or not items or len(set(items))!=len(items): frappe.throw('Choose distinct LED items')
    for item in items:
        frappe.has_permission('Item',doc=item,throw=True)
    start=origin.replace(year=origin.year-2,day=1).isoformat()
    history=[r for r in generate(start=start,months=25,seed=20261110)['rows'] if r['item_code'] in items and r['demand_date']<=str(origin)]
    if set(r['item_code'] for r in history)!=set(items): frappe.throw('Unsupported synthetic LED item')
    config={'company':company,'items':sorted(items),'origin':str(origin),'end':coverage_end,'method':method,
            'delta':float(delta),'review':int(review_days),'lead':int(lead_days),'seed':20261110,'pipeline':1}
    key=hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()
    title='Operational forecast '+key
    existing=frappe.get_all('LED Forecast Version',filters={'title':title,'company':company},pluck='name')
    if existing and frappe.utils.cint(reuse):
        doc=frappe.get_doc('LED Forecast Version',existing[0]);doc.check_permission('read')
        return {'version':doc.name,'reused':True,'rows':json.loads(doc.forecast_json),'metadata':json.loads(doc.reconciliation_json)}
    result=generate_projection(history,origin,coverage_end,method,float(delta),int(review_days),int(lead_days))
    result['metadata']['generated_at']=str(frappe.utils.now_datetime())
    if not frappe.utils.cint(save): return result
    # Serialize identical writes without changing any existing approved version.
    frappe.db.sql('SELECT name FROM `tabCompany` WHERE name=%s FOR UPDATE',company)
    existing=frappe.get_all('LED Forecast Version',filters={'title':title,'company':company},pluck='name')
    if existing: return {'version':existing[0],'reused':True,**result}
    doc=frappe.get_doc({'doctype':'LED Forecast Version','title':title,'company':company,'forecast_origin':str(origin),
        'planning_horizon':(date.fromisoformat(coverage_end)-origin).days,'method':method,
        'variant':'Raw' if method in ('weekday_mean','seasonal_naive') or result['metadata']['diagnostics'].get('fallback') else 'Reconciled',
        'data_source':'Synthetic LED seed 20261110; not ERP sales','model_config_reference':key,'status':'Draft',
        'forecast_json':json.dumps(result['rows']),'reconciliation_json':json.dumps(result['metadata']),
        'calibration_json':json.dumps(result['metadata']['calibration']),'verification_status':'Not verified'}).insert()
    return {'version':doc.name,'reused':False,**result}


@frappe.whitelist()
def planning_defaults(company):
    frappe.has_permission('Company',doc=company,throw=True)
    rows=frappe.get_list('Warehouse',filters={'company':company,'is_group':0,'disabled':0},fields=['name','warehouse_name'])
    roles=('Stores','Semi Finished Goods','Work In Progress','Finished Goods')
    return {'warehouses':[r.name for r in rows if r.warehouse_name in roles],
            'fg_warehouse':next((r.name for r in rows if r.warehouse_name=='Finished Goods'),None)}
