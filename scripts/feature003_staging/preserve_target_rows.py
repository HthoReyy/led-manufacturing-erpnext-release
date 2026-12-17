from context import *
import pymysql
init()
def conn(site):
 c={**read(B/'sites/common_site_config.json'),**read(B/'sites'/site/'site_config.json')}
 db=pymysql.connect(host=c['db_host'],port=c['db_port'],user=c.get('db_user') or c['db_name'],password=c['db_password'],database=c['db_name'])
 with db.cursor() as q:q.execute('SET SESSION TRANSACTION READ ONLY')
 db.begin();return db
a=conn('lmd.localhost');b=conn(SITE)
profile=read(O/'target-profile.json')
checks={}
with a.cursor() as q,b.cursor() as s:
 for table in ['tabLED Forecast Version','tabLED MRP Run','tabLED Historical Demand Dataset','tabLED Historical Day Evidence','tabSales Order','tabSales Order Item','tabPayment Schedule','tabBOM','tabBOM Item','tabBOM Operation','tabCustom DocPerm','tabUser Permission']:
  q.execute('SELECT * FROM `'+table+'`');old=q.fetchall()
  def dg(rows):
   return hashlib.sha256('\n'.join(sorted(json.dumps(list(x),default=str,separators=(',',':')) for x in rows)).encode()).hexdigest()
  assert len(old)==profile['tables'][table]['rows'] and dg(old)==profile['tables'][table]['sha256'],table+' main drift'
  if old:
   q.execute('SHOW COLUMNS FROM `'+table+'`');columns=[r[0] for r in q.fetchall()];index=columns.index('name')
   s.execute('SELECT * FROM `'+table+'` WHERE name IN %s',([row[index] for row in old],));actual=s.fetchall()
  else:actual=()
  assert dg(old)==dg(actual),table
  checks[table]=dict(original_rows=len(old),exact_match=True)
 q.execute('SELECT * FROM `tabHas Role` WHERE parenttype="User"');old=q.fetchall()
 s.execute('SELECT * FROM `tabHas Role` WHERE parenttype="User" AND parent IN ("Administrator","Guest","led.planner@local.test")');actual=s.fetchall()
 # Compare original user parents explicitly, including the actual main persona.
 q.execute('SHOW COLUMNS FROM `tabHas Role`');cols=[r[0] for r in q.fetchall()];idx=cols.index('parent')
 parents=list({r[idx] for r in old})
 s.execute('SELECT * FROM `tabHas Role` WHERE parenttype="User" AND parent IN %s',(parents,));actual=s.fetchall()
 assert dg(old)==dg(actual)
 checks['original_user_roles']=dict(original_rows=len(old),exact_match=True)
a.rollback();b.rollback();a.close();b.close()
write('target-row-preservation',checks)
print('protected original rows preserved',sum(x['original_rows'] for x in checks.values()))
import frappe
frappe.destroy()
