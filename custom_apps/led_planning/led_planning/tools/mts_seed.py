"""Seed the established LED fixture on the explicitly isolated MTS site only."""
import importlib
import sys
from pathlib import Path
import frappe

SITE = 'led-mts.localhost'


def seed():
    if frappe.local.site != SITE: frappe.throw('MTS fixture is restricted to led-mts.localhost')
    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'scripts'))
    p01 = importlib.import_module('led_manufacturing_p01')
    p02 = importlib.import_module('led_manufacturing_p02')
    p03 = importlib.import_module('led_manufacturing_p03')
    first, second = p01.execute(), p02.execute()
    p03.preflight(allowed_site=SITE)
    p03.ensure_workstations(); p03.ensure_operations(); p03.ensure_routings()
    boms = {row['item']: p03.ensure_bom(row) for row in p03.DATA['boms']}
    return {'site': SITE, 'company': first['company'], 'item_count': second['items'], 'boms': boms, 'warehouses': second['warehouses']}


def create_forecast():
    """Create one approved synthetic 28-day forecast for each of the three FG."""
    if frappe.local.site != SITE: frappe.throw('MTS fixture is restricted to led-mts.localhost')
    import json
    from datetime import date
    from led_planning.engine.synthetic_demand import generate
    from led_planning.engine.forecasting import forecast
    today = date.fromisoformat(frappe.utils.nowdate())
    start = today.replace(year=today.year - 1, day=1).isoformat()
    data = generate(start=start, months=24, seed=20261110)
    rows = forecast(data['rows'], today, method='weekday_mean')
    title = f'MTS synthetic weekday forecast {today}'
    existing = frappe.db.get_value('LED Forecast Version', {'title':title, 'status':'Approved'}, 'name')
    if existing: return {'forecast_version':existing, 'existing':True}
    doc = frappe.get_doc({'doctype':'LED Forecast Version', 'title':title, 'company':'LED Manufacturing Demo',
                          'forecast_origin':str(today), 'planning_horizon':28, 'method':'weekday_mean',
                          'variant':'Raw', 'data_source':f'Synthetic LED seed 20261110, start {start}',
                          'status':'Approved', 'forecast_json':json.dumps(rows)})
    doc.insert()
    return {'forecast_version':doc.name, 'rows':len(rows), 'items':sorted({r['item_code'] for r in rows})}


def finish_setup():
    """Complete the standard Frappe/ERPNext wizard on the isolated fixture site."""
    if frappe.local.site != SITE: frappe.throw('MTS setup is restricted to led-mts.localhost')
    from frappe.desk.page.setup_wizard.setup_wizard import setup_complete
    args={'language':'English','country':'Vietnam','currency':'VND','timezone':'Asia/Ho_Chi_Minh',
          'company_name':'LED Manufacturing Demo','company_abbr':'LMD','fy_start_date':'2026-01-01',
          'fy_end_date':'2026-12-31','chart_of_accounts':'Standard','domain':'Manufacturing',
          'setup_demo':0,'enable_telemetry':0}
    result=setup_complete(args)
    frappe.clear_cache()
    return {'result':result,'setup_complete':frappe.is_setup_complete()}


def disable_native_reorder():
    """Prevent overlapping automatic Item reorder during the MTS demo."""
    if frappe.local.site != SITE: frappe.throw('MTS setting is restricted to led-mts.localhost')
    before=frappe.db.get_single_value('Stock Settings','auto_indent')
    frappe.db.set_single_value('Stock Settings','auto_indent',0)
    frappe.clear_cache(doctype='Stock Settings')
    return {'auto_indent_before':before,'auto_indent_after':frappe.db.get_single_value('Stock Settings','auto_indent')}


def ensure_native_fixtures():
    """Create only missing standard ERPNext stock entry types on the MTS site."""
    if frappe.local.site != SITE: frappe.throw('MTS setup is restricted to led-mts.localhost')
    purposes=('Material Issue','Material Receipt','Material Transfer','Manufacture','Repack','Disassemble',
              'Send to Subcontractor','Material Transfer for Manufacture','Material Consumption for Manufacture',
              'Receive from Customer','Return Raw Material to Customer','Subcontracting Delivery','Subcontracting Return')
    for purpose in purposes:
        if not frappe.db.exists('Stock Entry Type',purpose):
            frappe.get_doc({'doctype':'Stock Entry Type','name':purpose,'purpose':purpose,'is_standard':1}).insert()
    return {'stock_entry_types':frappe.get_all('Stock Entry Type',pluck='name',order_by='name')}


def audit_tree():
    if frappe.local.site != SITE: frappe.throw('MTS audit is restricted to led-mts.localhost')
    specs={'Territory':'parent_territory','Supplier Group':'parent_supplier_group','Customer Group':'parent_customer_group','Item Group':'parent_item_group'}
    out={}
    for doctype,parent in specs.items():
        rows=frappe.get_all(doctype,fields=['name',parent,'lft','rgt'],limit_page_length=0)
        by_name={x['name']:x for x in rows}; bounds=[v for x in rows for v in (x.lft,x.rgt)]
        valid=sorted(bounds)==list(range(1,len(bounds)+1)) and all(
           not x.get(parent) or (x[parent] in by_name and by_name[x[parent]].lft<x.lft<x.rgt<by_name[x[parent]].rgt) for x in rows)
        out[doctype]={'count':len(rows),'contiguous_and_parented':valid}
    return out


def repair_fixture_tree():
    """Rebuild only fixture trees affected by repeated ERPNext setup inserts."""
    if frappe.local.site != SITE: frappe.throw('MTS repair is restricted to led-mts.localhost')
    from frappe.utils.nestedset import rebuild_tree
    before=audit_tree()
    for doctype in ('Territory','Customer Group'):
        if not before[doctype]['contiguous_and_parented']: rebuild_tree(doctype)
    after=audit_tree()
    return {'before':before,'after':after}


def configure_mts_policies():
    """Configure requested FG/SFG Manufacture and RM Purchase on MTS site only."""
    if frappe.local.site != SITE: frappe.throw('MTS policies restricted to led-mts.localhost')
    import json
    sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'scripts'))
    rows=importlib.import_module('led_manufacturing_p02').MANIFEST['items']
    if all(frappe.db.get_value('Item',r['item_code'],'default_material_request_type') == ('Manufacture' if r['kind'] in ('FG','SFG') else 'Purchase') for r in rows):
        return {'site':SITE,'already_configured':True,'changed':0}
    changes=[]
    for row in rows:
        item=frappe.get_doc('Item',row['item_code'])
        target='Manufacture' if row['kind'] in ('FG','SFG') else 'Purchase'
        before=item.default_material_request_type
        if before!=target:
            item.default_material_request_type=target; item.save(ignore_permissions=True)
        changes.append({'item':item.name,'kind':row['kind'],'before':before,'after':target})
    out={'site':SITE,'changes':changes,'counts':{k:sum(x['kind']==k for x in changes) for k in ('FG','SFG','RM')}}
    return {'site':SITE,'counts':out['counts'],'changed':sum(x['before']!=x['after'] for x in changes)}
