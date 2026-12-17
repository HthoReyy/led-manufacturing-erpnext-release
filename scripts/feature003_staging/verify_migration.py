from context import *
import frappe,pymysql
init()
profile=read(O/'target-profile.json')
conf=read(B/'sites'/SITE/'site_config.json')
conn=pymysql.connect(host=conf['db_host'],port=conf['db_port'],user=conf['db_user'],password=conf['db_password'],database=DB)
protected={t:h for t,h in profile['tables'].items() if t.startswith(('tabSales Order','tabLED ','tabBOM','tabStock','tabBin','tabMaterial Request','tabPurchase','tabGL Entry','tabCustom DocPerm','tabUser Permission','tabPayment Schedule'))}
checks={}
with conn.cursor() as q:
 q.execute('SET SESSION TRANSACTION READ ONLY');conn.begin()
 for t,h in protected.items():
  q.execute('SELECT * FROM `'+t+'`');v=sorted(json.dumps(list(r),default=str,separators=(',',':')) for r in q.fetchall())
  actual=dict(rows=len(v),sha256=hashlib.sha256('\n'.join(v).encode()).hexdigest())
  checks[t]=dict(equal=actual==h,**actual)
conn.rollback();conn.close()
print('differences',[(k,v['rows']) for k,v in checks.items() if not v['equal']])
assert all(v['equal'] for v in checks.values())
from led_planning.services import release_sources as s
assert not frappe.db.count('LED Operational Release')
counts={t:frappe.db.sql('SELECT COUNT(*) FROM `'+t+'`')[0][0] for t in (*s.TABLES,'tabSingles')}
assert max(counts.values())<=s.ROW_CAP and sum(counts.values())<=s.TOTAL_CAP
from led_planning.tools import rbac
roles=rbac.verify()
write('migration',dict(protected_tables=len(checks),protected_rows=sum(h['rows'] for h in protected.values()),checks=checks,comparison='PyMySQL values compared with same driver on both databases',source=s.source_digest(),runtime=s.runtime_digest(),schema=s.schema_digest(frappe.db),manifest=s.manifest_digest(),counts=counts,total=sum(counts.values()),profile_enabled=frappe.conf.led_release_enabled,authority_backfilled=False,rbac=roles))
print('migration verified',sum(counts.values()),roles)
frappe.destroy()
