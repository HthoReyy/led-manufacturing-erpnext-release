"""Actual issuance against staged target with existing terminal history."""
from context import *
import frappe,threading,time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from led_planning.services import release_control as ctl,release_sources as rs
from led_planning.tests.feature003_release_site import commit_request
users=read(O/'private/personas.json')['users']
init()
assert read(O/'final.json')['after']['revision']==2
if not (O/'workload-stock.json').exists():
 frappe.set_user(users['warehouse'])
 received=frappe.get_doc(dict(doctype='Stock Entry',stock_entry_type='Material Receipt',purpose='Material Receipt',company='LED Manufacturing Demo',items=[dict(item_code='RM-LED-PCB-ALUMINUM',qty=10,t_warehouse='Finished Goods - LMD',basic_rate=10000,expense_account='Stock Adjustment - LMD')]))
 received.insert();received.submit();commit_request()
 assert frappe.db.get_value('Bin',dict(item_code='RM-LED-PCB-ALUMINUM',warehouse='Finished Goods - LMD'),'actual_qty')==10
 write('workload-stock',dict(receipt=received.name,item='RM-LED-PCB-ALUMINUM',qty=10))
frappe.set_user(users['planner'])
base=frappe.get_doc('LED MRP Run',read(O/'plan.json')['run'])
inputs=json.loads(base.input_json)
inputs['mts']['default_policy']['safety_stock']['qty']=50
inputs['mts']['default_policy']['lead_days']=15
run=frappe.get_doc(dict(doctype=base.doctype,title='F003 staging concurrent workload',company=base.company,mode='ERPNext',as_of_date=frappe.utils.nowdate(),horizon_days=28,input_json=json.dumps(inputs)))
run.insert();result=run.execute_planning();commit_request()
assert len(result['recommendations'])>=4
name=run.name
frappe.set_user(users['manager'])
with rs.candidate_profile():ctl.activate(name,3)
commit_request()
run=frappe.get_doc(base.doctype,name)
with rs.candidate_profile():ctl.review(run,list(range(len(result['recommendations']))),'Approved',4,lambda:[run._review_recommendation_legacy(i,'Approved') for i in range(len(result['recommendations']))])
commit_request()
outcomes=[]
def reconnect(actor):
 frappe.db.rollback();frappe.db.close();frappe.connect(set_admin_as_user=False);frappe.set_user(actor)
def counts():
 import pymysql
 conf=read(B/'sites'/SITE/'site_config.json')
 with pymysql.connect(host=conf['db_host'],port=conf['db_port'],user=conf['db_user'],password=conf['db_password'],database=DB) as c:
  with c.cursor() as q:
   q.execute('SELECT COUNT(*) FROM `tabMaterial Request`');return q.fetchone()[0]
index=0
for item in ('LED-DOWNLIGHT-12W','LED-INDUSTRIAL-CUSTOM'):
 for order in ('native-first','release-first'):
  reconnect(users['planner'])
  before=counts();go=threading.Event()
  evidence=dict(item=item,order=order,index=index,before=before)
  def worker():
   init();frappe.db.sql('SET SESSION innodb_lock_wait_timeout=1')
   evidence['native_session']=frappe.db.sql('SELECT CONNECTION_ID()')[0][0]
   old=frappe.db.get_value('Item',item,'lead_time_days') or 0
   assert go.wait(30)
   start=time.monotonic()
   try:
    doc=frappe.get_doc('Item',item);doc.lead_time_days=old+1;doc.save();frappe.db.commit()
    evidence['native']='committed'
   except frappe.QueryTimeoutError:
    frappe.db.rollback();evidence['native']='timeout_rollback'
   finally:evidence['native_seconds']=time.monotonic()-start;frappe.destroy()
   return old
  with ThreadPoolExecutor(max_workers=1) as pool:
   future=pool.submit(worker)
   clean=rs._clean_writer;fresh=ctl._fresh;proofs=[]
   def before_clean(writer):
    if order=='native-first':
     go.set();future.result(timeout=30)
    return clean(writer)
   def after_fresh(*a,**kw):
    value=fresh(*a,**kw);proofs.append(a[1])
    if order=='release-first':
     go.set();future.result(timeout=30)
    return value
   start=time.monotonic()
   try:
    with rs.candidate_profile(),patch.object(rs,'_clean_writer',before_clean),patch.object(ctl,'_fresh',after_fresh):
     output=frappe.get_doc('LED MRP Run',name).create_recommendation_draft(index,'Finished Goods - LMD',4)
    frappe.db.commit();evidence.update(issue='committed',draft=output['name'])
    assert not (item=='LED-DOWNLIGHT-12W' and order=='native-first'),'stale success'
    assert counts()==before+1;index+=1
   except frappe.ValidationError as ex:
    assert item=='LED-DOWNLIGHT-12W' and order=='native-first' and 'replan' in str(ex),str(ex)
    frappe.db.rollback();assert counts()==before;evidence.update(issue='rejected',reason=str(ex))
   finally:go.set()
   old=future.result(timeout=30);evidence['request_seconds']=time.monotonic()-start
  if proofs:
   p,=proofs;assert p.cleanups_done and not p.held;evidence['metrics']=p.metrics
  # A fresh native request retries a timed-out write after the issuer commit.
  reconnect('Administrator')
  if evidence['native']=='timeout_rollback':
   doc=frappe.get_doc('Item',item);doc.lead_time_days=old+1;doc.save();frappe.db.commit();evidence['retry']='committed'
  doc=frappe.get_doc('Item',item);doc.lead_time_days=old;doc.save();frappe.db.commit()
  evidence['after']=counts();outcomes.append(evidence);write('workload-progress',outcomes)
write('workload',dict(run=name,revision=4,cases=outcomes,passed=len(outcomes),profile_enabled=frappe.conf.led_release_enabled))
frappe.destroy()
