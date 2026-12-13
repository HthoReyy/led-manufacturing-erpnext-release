import copy
import json
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from led_planning.adapters import mts
from led_planning.led_planning.doctype.led_mrp_run.led_mrp_run import LEDMRPRun
from led_planning.led_planning.doctype.led_mrp_run import led_mrp_run as controller
from led_planning.engine.explosion import PlanningError


class ZeroReplenishmentTests(unittest.TestCase):
    def snapshot(self):
        return {'demands':[], 'warehouses':['Stores','SFG','WIP','FG'], 'exceptions':[],
            'forecast_version':{'name':'FORECAST','origin':'2026-11-16'},
            'completed_manufacturing_requests':[{'request':'MR-SFG','completed_qty':'198','additional_supply_qty':'0'}],
            'mts':{'items':[{'item':'LED-DOWNLIGHT-9W','status':'Ready','eligible_on_hand':'198',
                'forecast_demand':'197.351798531471848','new_replenishment_qty':'0',
                'completed_manufacturing_qty':'198','submitted_request_coverage':'0'}]}}

    def test_transfer_calculates_empty_result_without_invalidating_evidence(self):
        snap=self.snapshot(); before=copy.deepcopy(snap)
        inputs={'warehouses':snap['warehouses'],'mts':{'forecast_version':'FORECAST'}}
        created=[]
        def make_doc(values):
            created.append(values)
            doc=SimpleNamespace(**values,name='RUN',is_invalid=0,snapshot_json=None,result_json=None,
                status='Draft',
                check_permission=Mock(),is_new=lambda:False,reload=Mock(),_save_internal=Mock())
            doc.insert=Mock(return_value=doc)
            doc.execute_planning=lambda:LEDMRPRun.execute_planning(doc)
            return doc
        docs=[]
        def get_doc(values):
            doc=make_doc(values);docs.append(doc);return doc
        fake=SimpleNamespace(has_permission=Mock(),get_doc=get_doc)
        with patch.object(mts,'frappe',fake),patch.object(mts,'snapshot',return_value=snap):
            result=mts.create_mrp('C','2026-11-16',28,inputs,mts._digest(snap))
        self.assertEqual(result['recommendations'],0)
        self.assertEqual(docs[0].status,'Calculated');self.assertEqual(docs[0].is_invalid,0)
        saved=json.loads(docs[0].snapshot_json)
        self.assertEqual(saved,before);self.assertEqual(snap,before)
        self.assertEqual(json.loads(docs[0].result_json)['requirements'],[])
        self.assertEqual([d['doctype'] for d in created],['LED MRP Run'])

    def test_genuinely_invalid_runs_still_cannot_review_or_create_documents(self):
        fake=SimpleNamespace(only_for=Mock(),throw=Mock(side_effect=PlanningError('Invalid runs cannot be approved or used to create documents.')))
        for flag,title in [(1,'MTS run'),(0,'INVALID historical fixture')]:
            doc=SimpleNamespace(check_permission=Mock(),is_new=lambda:False,flags=SimpleNamespace(for_update=False),
                reload=Mock(),status='Calculated',mode='ERPNext',is_invalid=flag,title=title)
            with patch.object(controller,'frappe',fake):
                with self.assertRaisesRegex(PlanningError,'Invalid runs cannot'):
                    LEDMRPRun._locked_recommendation(doc,0)

    def test_page_distinguishes_unchecked_flag_from_real_invalidation(self):
        source=Path(__file__).resolve().parents[1]/'led_planning/doctype/led_mrp_run/led_mrp_run.js'
        script=r'''
const fs=require('fs'), vm=require('vm'), assert=require('assert');
let form, roles=[], canCreate=false;
const context={__:s=>s,frappe:{ui:{form:{on:(_,f)=>{form=f;}}},utils:{escape_html:s=>String(s).replaceAll('<','&lt;')},
 session:{user:'test'},user:{has_role:required=>[].concat(required).some(r=>roles.includes(r))},
 model:{can_create:doctype=>doctype==='Material Request' && canCreate}}};
vm.createContext(context); vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),context);
context.render_planning_results=()=>{};
function render(flag,title='MTS inventory planning',recommendations=[],reviews={}) {
 let visible, intro, color, html;
 const wrapper={html(content){html=content;return this;},off(){return this;},on(){return this;}};
 const frm={$wrapper:{addClass(){}},doc:{status:'Calculated',mode:'ERPNext',title,is_invalid:flag,
 review_json:JSON.stringify({...reviews,_invalidation:{reason:'<unsafe>'}}),
 result_json:JSON.stringify({requirements:[],shortages:[],recommendations,mts:{items:[{status:'Ready',new_replenishment_qty:'0'}]}})},
 has_perm:()=>true,is_new:()=>false,remove_custom_button(){},add_custom_button(){},set_df_property(){},
 toggle_display(field,value){if(field==='is_invalid')visible=value;},set_intro(text,c){intro=text;color=c;},fields_dict:{results_view:{$wrapper:wrapper}}};
 form.refresh(frm);
 return {visible,intro,color,actions:context.mrp_line_actions(context.mrp_workflow_permissions(frm,false),reviews[0]||{},2)};
}
for(const flag of [0,'0',null]){const r=render(flag);assert.strictEqual(r.visible,false);assert.match(r.intro,/No replenishment required/);}
for(const flag of [1,'1']){const r=render(flag);assert.strictEqual(r.visible,true);assert.strictEqual(r.color,'red');assert.match(r.intro,/&lt;unsafe>/);}
assert.strictEqual(render(0,'INVALID historical fixture').visible,true);
const recs=[{item:'RM',action:'Purchase',qty:2,date:'2026-11-18'}];
roles=['LED Production Planner'];canCreate=true;
let r=render(0,'MTS',recs);
assert.strictEqual(r.actions.review,false);
assert.strictEqual(r.actions.draft,false);
r=render(0,'MTS',recs,{0:{status:'Approved'}});
assert.strictEqual(r.actions.draft,true);
assert.strictEqual(r.actions.review,false);
roles=['LED Production Manager'];canCreate=false;
r=render(0,'MTS',recs,{0:{status:'Approved'}});
assert.strictEqual(r.actions.review,true);
assert.strictEqual(r.actions.draft,false);
console.log('zero-result, invalid evidence and separation of duties UI regression PASS');
'''
        result=subprocess.run(['node','-e',script,str(source)],text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
