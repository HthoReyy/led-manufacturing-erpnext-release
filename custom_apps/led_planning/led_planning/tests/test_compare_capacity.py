"""Read-only adapter regressions for multi-operation, undated Work Orders."""
import copy
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
from unittest.mock import Mock, patch
import unittest
import frappe
from led_planning.adapters import execution


class CompareCapacityTests(unittest.TestCase):
    def setUp(self):
        self.station=SimpleNamespace(disabled=0,total_working_hours=8,production_capacity=1,
            holiday_list=None,working_hours=[SimpleNamespace(enabled=1,hours=8,start_time='08:00',end_time='16:00')])
        self.orders={}
        for name,qty,minutes in [('A',120,720),('B',80,480)]:
            self.orders[name]=SimpleNamespace(name=name,company='C',docstatus=0,status='Draft',produced_qty=0,
                planned_end_date=None,bom_no='BOM-'+name,production_item='FG',qty=qty,
                operations=[SimpleNamespace(operation='Assembly',workstation='Assembly Bench',time_in_mins=30),
                            SimpleNamespace(operation='Electrical Testing',workstation='Electrical Test Bench',time_in_mins=minutes)],
                required_items=[SimpleNamespace(item_code='RM',source_warehouse='Stores',required_qty=qty,transferred_qty=0,consumed_qty=0)])
        self.fixed_time=0
        def get_all(dt,**kwargs):
            if dt=='BOM Operation':return [SimpleNamespace(operation='Electrical Testing',fixed_time=self.fixed_time)]
            return []
        def get_value(dt,*args,**kwargs):
            return {'actual_qty':1000,'reserved_stock':0,'reserved_qty':0,'reserved_qty_for_production':0} if dt=='Bin' else 0
        def fail(message):raise ValueError(message)
        self.fake=SimpleNamespace(only_for=Mock(),has_permission=Mock(),throw=fail,
            get_doc=lambda dt,name:self.station if dt=='Workstation' else self.orders[name],get_all=get_all,
            db=SimpleNamespace(get_value=get_value,sql=Mock(return_value=[])),utils=SimpleNamespace(nowdate=lambda:'2026-11-17'))

    def compare(self,**kwargs):
        with patch.object(execution,'frappe',self.fake):
            return execution.compare_capacity('C','Electrical Test Bench','2026-11-17',['A','B'],**kwargs)

    def test_undated_draft_multi_operation_orders_compare_without_mutation(self):
        before=copy.deepcopy(self.orders)
        result=self.compare(priority='B',split_order='A',split_qty=60)
        self.assertEqual(result['baseline']['metrics']['total_hours'],20)
        self.assertEqual([j['hours'] for j in result['jobs']],['12','8'])
        self.assertTrue(all(j['due'] is None for j in result['jobs']))
        self.assertEqual(result['priority']['rows'][0]['name'],'B')
        self.assertEqual(result['split']['rows'][0]['first_batch_completion'],'2026-11-17')
        self.assertTrue(all(o['status']=='Ready' for o in result['material_actual']['orders']))
        self.assertEqual(self.orders,before)
        for doctype in ('Company','Workstation','Work Order','Warehouse'):
            self.assertTrue(any(call.args[0]==doctype for call in self.fake.has_permission.call_args_list))

    def test_not_started_orders_may_be_undated(self):
        for wo in self.orders.values():wo.docstatus=1;wo.status='Not Started'
        self.assertEqual(self.compare()['baseline']['metrics']['undated_orders'],2)

    def test_existing_due_dates_still_determine_lateness(self):
        self.orders['A'].planned_end_date='2026-11-17 16:00:00'
        result=self.compare()['baseline']
        self.assertEqual(result['rows'][0]['due'],'2026-11-17')
        self.assertEqual(result['rows'][0]['lateness_days'],1)
        self.assertEqual(result['metrics']['lateness_evaluated_orders'],1)

    def test_status_completion_and_company_guards_are_unchanged(self):
        for changes in ({'status':'In Process'},{'produced_qty':1},{'docstatus':2},{'company':'Other'}):
            with self.subTest(changes=changes):
                original=copy.deepcopy(self.orders['A'])
                self.orders['A'].__dict__.update(changes)
                with self.assertRaisesRegex(ValueError,'draft or not-started'):self.compare()
                self.orders['A']=original

    def test_operation_and_workstation_guards_are_unchanged(self):
        self.fixed_time=1
        with self.assertRaisesRegex(ValueError,'quantity-scaled operation'):self.compare()
        self.fixed_time=0;self.orders['A'].operations[-1].time_in_mins=0
        with self.assertRaisesRegex(ValueError,'quantity-scaled operation'):self.compare()
        self.orders['A'].operations[-1].time_in_mins=720;self.station.holiday_list='Holidays'
        with self.assertRaisesRegex(ValueError,'holiday calendar'):self.compare()

    def test_permission_denial_still_stops_comparison(self):
        self.fake.has_permission.side_effect=frappe.PermissionError
        with self.assertRaises(frappe.PermissionError):self.compare()
        self.fake.db.sql.assert_not_called()

    def test_native_batch_and_past_stock_date_guards_are_retained(self):
        self.fake.db.get_value=lambda dt,*a,**kw:1 if dt=='Operation' else {'actual_qty':1000}
        with self.assertRaisesRegex(ValueError,'native operation batch constraints'):
            self.compare(split_order='A',split_qty=60)
        self.fake.utils.nowdate=lambda:'2026-11-18'
        result=self.compare()
        self.assertTrue(all(o['status']=='Needs Review' for o in result['material_actual']['orders']))

    def test_missing_materials_and_transferred_stock_stay_blocked(self):
        self.fake.db.get_value=lambda dt,*a,**kw:None if dt=='Bin' else 0
        result=self.compare()
        self.assertEqual(result['material_schedule']['metrics']['blocked_orders'],2)
        self.assertTrue(all(o['status']=='Shortage' for o in result['material_actual']['orders']))
        self.orders['A'].required_items[0].transferred_qty=1
        self.assertEqual(self.compare()['material_actual']['orders'][0]['status'],'Needs Review')

    def test_frontend_renders_undated_metrics_as_na_and_accepts_dated_metrics(self):
        undated=self.compare()
        for wo in self.orders.values():wo.planned_end_date='2026-11-19'
        dated=self.compare()
        source=Path(execution.__file__).resolve().parents[1]/'led_planning/page/production_control/production_control.js'
        script=r'''
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const samples=JSON.parse(fs.readFileSync(0,'utf8'));
(async()=>{for(const [index,payload] of samples.entries()){
 let click,output='';
 class Element {
  constructor(selector){this.selector=String(selector);}
  appendTo(){return this;}
  html(value){if(this.selector.includes('pc-result'))output=value;return this;}
  empty(){return this;}
  off(){return this;}
  one(){return this;}
  text(){return this;}
  prop(){return this;}
  on(event,callback){if(this.selector.includes('pc-run')&&event==='click')click=callback;return this;}
 }
 const values={company:'C',workstation:'Electrical Test Bench',work_order_a:'A',work_order_b:'B'};
 const createControl=({df})=>({
   get_value:()=>values[df.fieldname]||'',
   set_value(value){values[df.fieldname]=value;df.change?.();}
 });
 const page={main:{},set_primary_action(){}};
 const context={window:{},__:s=>s,$:s=>new Element(s),frappe:{pages:{'production-control':{}},
   session:{user:'Administrator'},user:{has_role:()=>false},require:()=>Promise.resolve(),get_route:()=>['production-control'],ui:{make_app_page:()=>page,form:{make_control:createControl}},
   defaults:{get_default:()=> 'C'},datetime:{get_today:()=> '2026-11-17'},
   utils:{escape_html:s=>String(s)},call:({method})=>Promise.resolve({
     message:method.endsWith('compare_capacity')?payload:null
   })}};
 vm.createContext(context);vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),context);
 context.frappe.pages['production-control'].on_page_load({});
 await new Promise(resolve=>setImmediate(resolve));
 await click();
 assert(output.includes('Capacity-only priority and split'));
 assert(!output.includes('null'));assert(!output.includes('undefined'));
 if(index===0){assert(output.includes('N/A'));assert(output.includes('Undated orders: 2'));}
 else {assert(output.includes('Undated orders: 0'));}
}console.log('Production Control deadline rendering PASS');})().catch(e=>{console.error(e);process.exitCode=1;});
'''
        result=subprocess.run(['node','-e',script,str(source)],input=json.dumps([undated,dated]),text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
