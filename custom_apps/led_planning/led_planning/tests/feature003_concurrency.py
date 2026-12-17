"""Historical MariaDB mechanism tests for an admitted disposable site.

For current competition and transaction tests use feature003_compete,
feature003_writers and feature003_faults. The original site is retained
for human review. See the guarded reproduction steps before execution.
"""
from pathlib import Path
import json,time,threading,traceback
import pymysql
import frappe
from led_planning.tests.feature003_isolation import assert_isolated_site

def main():
 ROOT=Path(__file__).resolve().parents[5];OUT=ROOT/'verification/feature003-20261215'
 frappe.init(site='led-f003-test.localhost',sites_path=str(ROOT/'sites'));frappe.connect();identity=assert_isolated_site();frappe.db.rollback()
 cfg=json.loads((ROOT/'sites/led-f003-test.localhost/site_config.json').read_text())
 def connect():
  c=pymysql.connect(host=cfg['db_host'],port=int(cfg.get('db_port',3306)),user=cfg.get('db_user',cfg['db_name']),password=cfg['db_password'],database=cfg['db_name'],autocommit=False)
  with c.cursor() as q:q.execute('SET SESSION innodb_lock_wait_timeout=1');q.execute('SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ')
  return c
 report={'identity':identity,'cases':[],'production_enabled':False,'explanation':'Candidate probe only; no full native chain or complete release proof claimed.'}
 def case(name,fn):
  t=time.monotonic()
  try:
   detail=fn();report['cases'].append({'name':name,'status':'PASS','seconds':time.monotonic()-t,**(detail or {})})
  except Exception as e:report['cases'].append({'name':name,'status':'FAIL','seconds':time.monotonic()-t,'error':str(e),'trace':traceback.format_exc()})
  (OUT/'fence-probe.json').write_text(json.dumps(report,indent=2,default=str))
  print(name,report['cases'][-1]['status'],flush=True)
 def query(c,s,args=None):
  with c.cursor() as q:q.execute(s,args);return q.fetchall()
 def fresh_setup(rows=((10,0),(20,0))):
  c=connect();query(c,'DELETE FROM f003_probe');
  for n,v in rows:query(c,'INSERT INTO f003_probe(name,value) VALUES(%s,%s)',(n,v))
  c.commit();c.close()
 def blocked_attempt(sql,params=None):
  ready=threading.Event();done=threading.Event();out={}
  def run():
   c=connect();ready.set();t=time.monotonic()
   try:query(c,sql,params);c.commit();out['unexpected_commit']=True
   except pymysql.MySQLError as e:out['code']=e.args[0];out['blocked_seconds']=time.monotonic()-t;c.rollback()
   finally:c.close();done.set()
  th=threading.Thread(target=run);th.start();assert ready.wait(5),'worker never ready';assert done.wait(5),'worker did not exit';th.join();assert out.get('code') in (1205,1213),out;return out
 c=connect();query(c,'CREATE TABLE IF NOT EXISTS f003_probe(name INT PRIMARY KEY,value INT NOT NULL) ENGINE=InnoDB');query(c,'CREATE TABLE IF NOT EXISTS f003_singles(doctype VARCHAR(140),field VARCHAR(140),value TEXT,KEY singles_doctype_field_index(doctype,field)) ENGINE=InnoDB');c.commit();c.close()
 def fenced_case(kind):
  fresh_setup(()) if kind=='empty' else fresh_setup()
  c=connect();start=time.monotonic();rows=query(c,'SELECT name FROM f003_probe FORCE INDEX(PRIMARY) ORDER BY name LIMIT 101 FOR UPDATE');acq=time.monotonic()-start
  sql={'empty':'INSERT INTO f003_probe VALUES(1,1)','supremum':'INSERT INTO f003_probe VALUES(99,1)','absent':'INSERT INTO f003_probe VALUES(15,1)','update':'UPDATE f003_probe SET value=1 WHERE name=10','delete':'DELETE FROM f003_probe WHERE name=10'}[kind]
  out=blocked_attempt(sql);hold=time.monotonic()-start;c.rollback();c.close();retry=connect();query(retry,sql);retry.commit();retry.close();return {'rows_scanned':len(rows),'fence_acquisition_seconds':acq,'lock_hold_seconds':hold,'blocked_writer':out,'after_unlock_retry':'committed'}
 for k in ['empty','supremum','absent','update','delete']:case(k,lambda k=k:fenced_case(k))
 def singles_case(empty=False):
  c=connect();query(c,'DELETE FROM f003_singles');
  if not empty:query(c,"INSERT INTO f003_singles VALUES('A','x','0')")
  c.commit();t=time.monotonic();rows=query(c,'SELECT doctype,field FROM f003_singles FORCE INDEX(singles_doctype_field_index) ORDER BY doctype,field LIMIT 101 FOR UPDATE');out=blocked_attempt("INSERT INTO f003_singles VALUES('Z','new','1')");hold=time.monotonic()-t;c.rollback();c.close();return {'rows_scanned':len(rows),'lock_hold_seconds':hold,'blocked_writer':out}
 case('Singles secondary populated',singles_case);case('Singles secondary empty',lambda:singles_case(True))
 def old_rr():
  fresh_setup(((10,0),));a=connect();assert query(a,'SELECT value FROM f003_probe WHERE name=10')==((0,),)
  b=connect();query(b,'UPDATE f003_probe SET value=1 WHERE name=10');b.commit();b.close()
  assert query(a,'SELECT name,value FROM f003_probe FORCE INDEX(PRIMARY) ORDER BY name LIMIT 101 FOR UPDATE')==((10,1),)
  reader=connect();fresh=query(reader,'SELECT value FROM f003_probe WHERE name=10');reader.rollback();reader.close();old=query(a,'SELECT value FROM f003_probe WHERE name=10');assert fresh==((1,),) and old==((0,),),(fresh,old)
  a.rollback();query(a,'SELECT name,value FROM f003_probe FORCE INDEX(PRIMARY) ORDER BY name LIMIT 101 FOR UPDATE');reset=query(a,'SELECT value FROM f003_probe WHERE name=10');assert reset==((1,),),reset;a.rollback();a.close()
  return {'counterexample':'detached fresh reader sees 1 but subsequent old writer plain SELECT sees 0','clean_read_only_rollback_before_fence':'writer subsequently sees 1','effect':'fresh-reader-only design UNSAFE; clean writer admission necessary'}
 case('old RR writer counterexample and clean-view refinement',old_rr)
 def staged():
  fresh_setup(((10,1),));a=connect();query(a,'SELECT name FROM f003_probe FOR UPDATE');query(a,'UPDATE f003_probe SET value=2 WHERE name=10');own=query(a,'SELECT value FROM f003_probe WHERE name=10');b=connect();other=query(b,'SELECT value FROM f003_probe WHERE name=10');assert own==((2,),) and other==((1,),);b.rollback();b.close();a.rollback();a.close();return {'writer_local':2,'fresh_reader':1,'staged_manifest_required':True}
 case('writer local staged visibility',staged)
 def reverse():
  fresh_setup();a=connect();query(a,'UPDATE f003_probe SET value=1 WHERE name=10');out=blocked_attempt('SELECT name FROM f003_probe FORCE INDEX(PRIMARY) ORDER BY name LIMIT 101 FOR UPDATE');a.commit();a.close();b=connect();rows=query(b,'SELECT name,value FROM f003_probe FOR UPDATE');assert (10,1) in rows;b.rollback();b.close();return {'native_first_fence_conflict':out,'after_source_commit':rows}
 case('source writer first ordering',reverse)
 def rollback_cleanup():
  fresh_setup();a=connect();query(a,'SELECT name FROM f003_probe FOR UPDATE');query(a,'UPDATE f003_probe SET value=99 WHERE name=10');a.rollback();a.close();b=connect();assert query(b,'SELECT value FROM f003_probe WHERE name=10')==((0,),);query(b,'UPDATE f003_probe SET value=2 WHERE name=10');b.commit();b.close();return {'rolled_back_write_absent':True,'new_request_after_rollback':'committed'}
 case('rollback releases fences',rollback_cleanup)
 def contention():
  fresh_setup();a=connect();t=time.monotonic();query(a,'SELECT name FROM f003_probe FOR UPDATE');out=blocked_attempt('UPDATE f003_probe SET value=7 WHERE name=20');a.rollback();a.close();return {'Company_A_fence_blocks_Company_B_like_unrelated_row':True,'blocked_writer':out,'lock_hold_seconds':time.monotonic()-t,'restriction':'full-range fence serializes unrelated rows/Companies'}
 case('unrelated row global contention',contention)
 def native_uom():
  from frappe.model.naming import make_autoname
  # An actual native controller insert on independent Frappe connection, not raw stock writes.
  a=connect();t=time.monotonic();rows=query(a,'SELECT name FROM `tabUOM` FORCE INDEX(PRIMARY) ORDER BY name LIMIT 20001 FOR UPDATE');ready=threading.Event();done=threading.Event();out={};name='F003-PROBE-UOM-20261216'
  def work():
   frappe.init(site='led-f003-test.localhost',sites_path=str(ROOT/'sites'));frappe.connect();assert_isolated_site();frappe.db.sql('SET SESSION innodb_lock_wait_timeout=1');ready.set();start=time.monotonic()
   try:frappe.get_doc({'doctype':'UOM','uom_name':name,'must_be_whole_number':0}).insert();frappe.db.commit();out['unexpected_commit']=True
   except Exception as e:out.update(error_type=type(e).__name__,blocked_seconds=time.monotonic()-start);frappe.db.rollback()
   finally:frappe.destroy();done.set()
  th=threading.Thread(target=work);th.start();assert ready.wait(5);assert done.wait(8);th.join();assert not out.get('unexpected_commit'),out;assert out.get('error_type') in ('QueryTimeoutError','OperationalError','QueryDeadlockError'),out;a.rollback();a.close();return {'native_controller':'UOM.insert','rows_scanned':len(rows),'lock_hold_seconds':time.monotonic()-t,'conflict':out}
 case('actual native controller insert conflict',native_uom)
 def deadlock_case():
  fresh_setup();barrier=threading.Barrier(2);out=[]
  def worker(first,second):
   c=connect();start=time.monotonic()
   try:
    query(c,'UPDATE f003_probe SET value=value+1 WHERE name=%s',first);barrier.wait(5);query(c,'UPDATE f003_probe SET value=value+1 WHERE name=%s',second);c.commit();out.append({'status':'committed','seconds':time.monotonic()-start})
   except pymysql.MySQLError as e:c.rollback();out.append({'code':e.args[0],'status':'rolled_back','seconds':time.monotonic()-start})
   finally:c.close()
  ts=[threading.Thread(target=worker,args=(10,20)),threading.Thread(target=worker,args=(20,10))]
  for t in ts:t.start()
  for t in ts:t.join(8);assert not t.is_alive()
  assert len([x for x in out if x.get('code')==1213])==1,out
  assert len([x for x in out if x['status']=='committed'])==1,out
  c=connect();query(c,'SELECT name FROM f003_probe FOR UPDATE');c.rollback();c.close();return {'sessions':out,'subsequent_request_locks':'available'}
 case('deadlock abort and subsequent retry cleanup',deadlock_case)
 def callbacks_case(rollback=False):
  from led_planning.services.release_sources import Proof
  writer=frappe.db;writer.rollback();proof=Proof('F003-test',writer);proof.metrics['hold_started']=time.monotonic();name='led-f003-callback-probe'
  assert writer.sql('SELECT GET_LOCK(%s,0)',name)[0][0]==1
  proof.held.append(name);writer.after_commit.add(proof.release);writer.after_rollback.add(proof.release)
  other=connect();assert query(other,'SELECT GET_LOCK(%s,0)',name)==((0,),)
  # Ending a lexical inner scope did not release the transaction's lock.
  if rollback:writer.rollback()
  else:writer.commit()
  assert query(other,'SELECT GET_LOCK(%s,0)',name)==((1,),);query(other,'SELECT RELEASE_LOCK(%s)',name);other.rollback();other.close()
  return {'outer_action':'rollback' if rollback else 'commit','held_before_outer_finish':True,'released_after_outer_finish':True,'lock_hold_seconds':proof.metrics['lock_hold_seconds']}
 case('actual outer commit callback lifetime',callbacks_case)
 case('actual outer rollback callback lifetime',lambda:callbacks_case(True))
 report['summary']={'passed':sum(x['status']=='PASS' for x in report['cases']),'failed':sum(x['status']=='FAIL' for x in report['cases']),'skipped':0};(OUT/'fence-probe.json').write_text(json.dumps(report,indent=2,default=str));print(json.dumps(report['summary']));frappe.destroy()
 if report['summary']['failed']:
  raise SystemExit(1)

if __name__ == "__main__":
 main()
