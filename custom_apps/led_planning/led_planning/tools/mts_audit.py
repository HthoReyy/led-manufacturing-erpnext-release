"""Read-only site inventory for the isolated MTS demo."""
from pathlib import Path
import json
import frappe


def run():
    if frappe.local.site!='led-mts.localhost': frappe.throw('MTS site only')
    items=frappe.get_all('Item',fields=['name','item_group','default_material_request_type','default_bom'],filters={'item_code':['like','LED-%']},limit_page_length=0,order_by='name')
    boms=frappe.get_all('BOM',filters={'company':'LED Manufacturing Demo','docstatus':1,'is_active':1},fields=['name','item'],limit_page_length=0,order_by='name')
    warehouses=frappe.get_all('Warehouse',filters={'company':'LED Manufacturing Demo','is_group':0},fields=['name','warehouse_type'],limit_page_length=0,order_by='name')
    auto=frappe.db.get_single_value('Stock Settings','auto_indent')
    from led_planning.tools.mts_seed import audit_tree
    out={'site':frappe.local.site,'apps':frappe.get_installed_apps(),'company':'LED Manufacturing Demo','items_led':items,
         'item_count':frappe.db.count('Item'),'submitted_boms':boms,'warehouses':warehouses,
         'stock_entry_types':frappe.get_all('Stock Entry Type',pluck='name',order_by='name'),
         'workstations':frappe.get_all('Workstation',pluck='name',order_by='name'),
         'routings':frappe.get_all('Routing',pluck='name',order_by='name'),
         'auto_reorder_enabled':auto,'setup_complete':frappe.is_setup_complete(),'master_tree_audit':audit_tree()}
    from uuid import uuid4
    p=Path.home()/f'led_planning_artifacts/site_inventory_{uuid4().hex[:10]}.json'
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out,indent=2,default=str)+'\n')
    return {'site':out['site'],'apps':out['apps'],'item_count':out['item_count'],'bom_count':len(boms),'setup_complete':out['setup_complete'],'auto_reorder_enabled':auto,'tree':out['master_tree_audit']}
