from context import *
import frappe,threading,time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from led_planning.services import release_control as ctl,release_sources as rs
users=read(O/'private/personas.json')['users']
name=read(O/'workload.json')['run']
gate=threading.Event();done=threading.Event();ready=threading.Barrier(3)
sessions={};results={};proofs={}
fresh=ctl._fresh
def fenced(run,proof,**kw):
 result=fresh(run,proof,**kw)
 proofs[threading.current_thread().name]=proof
 if threading.current_thread().name.endswith('_0'):
  gate.set();assert done.wait(30)
 return result
def worker(label):
 init();frappe.set_user(users['planner']);frappe.db.rollback()
 sessions[label]=frappe.db.sql('SELECT CONNECTION_ID()')[0][0]
 ready.wait(timeout=30)
 if label=='second':assert gate.wait(30)
 start=time.monotonic()
 try:
  with rs.candidate_profile():
   result=frappe.get_doc('LED MRP Run',name).create_recommendation_draft(3,'Finished Goods - LMD',4)
  frappe.db.commit()
  results[label]=dict(result=result,seconds=time.monotonic()-start)
 finally:frappe.db.rollback();frappe.destroy()
init()
with patch.object(ctl,'_fresh',fenced),ThreadPoolExecutor(max_workers=2,thread_name_prefix='stage') as pool:
 a=pool.submit(worker,'first');b=pool.submit(worker,'second')
 ready.wait(timeout=30);assert gate.wait(30)
 until=time.monotonic()+15
 observed=None
 while time.monotonic()<until:
  rows=frappe.db.sql('SHOW FULL PROCESSLIST')
  observed=next((r for r in rows if r[0]==sessions['second'] and 'user lock' in str(r[6]).lower()),None)
  if observed:break
 assert observed,'no observed contention'
 done.set();a.result(timeout=60);b.result(timeout=60)
assert results['first']['result']['name']==results['second']['result']['name']
assert not results['first']['result'].get('existing') and results['second']['result']['existing']
assert all(p.cleanups_done and not p.held for p in proofs.values())
write('competing',dict(sessions=sessions,observer=frappe.db.sql('SELECT CONNECTION_ID()')[0][0],wait_state=observed[6],results=results,metrics={k:v.metrics for k,v in proofs.items()},pass_count=1))
frappe.destroy()
