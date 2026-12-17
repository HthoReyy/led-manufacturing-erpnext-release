from context import *
import frappe
from frappe.migrate import SiteMigration
import time
init()
assert not frappe.db.table_exists('LED Operational Release')
# Only clone-side notification and external integration settings are disabled.
disabled={}
for dt,field in [('Notification','enabled'),('Webhook','enabled'),('Email Account','enable_outgoing'),('Auto Email Report','enabled'),('Server Script','disabled')]:
 if frappe.db.table_exists(dt) and frappe.get_meta(dt).has_field(field):
  rows=frappe.get_all(dt,fields=['name',field]);disabled[dt]=rows
  for row in rows:
   frappe.db.set_value(dt,row.name,field,1 if field=='disabled' else 0)
frappe.db.commit();frappe.destroy()
start=time.monotonic();SiteMigration(skip_search_index=True).run(SITE);elapsed=time.monotonic()-start
init()
from led_planning.services import release_sources as s
profile=read(O/'target-profile.json')
protected={t:h for t,h in profile['tables'].items() if t.startswith(('tabSales Order','tabLED ','tabBOM','tabStock','tabBin','tabMaterial Request','tabPurchase','tabGL Entry','tabCustom DocPerm','tabUser Permission','tabPayment Schedule'))}
changes={}
for t,h in protected.items():
 rows=frappe.db.sql('SELECT * FROM `'+t+'`')
 v=sorted(json.dumps(list(r),default=str,separators=(',',':')) for r in rows)
 if dict(rows=len(v),sha256=hashlib.sha256('\n'.join(v).encode()).hexdigest())!=h:changes[t]='changed'
assert not changes,changes
assert not frappe.db.count('LED Operational Release')
counts={t:frappe.db.sql('SELECT COUNT(*) FROM `'+t+'`')[0][0] for t in (*s.TABLES,'tabSingles')}
assert max(counts.values())<=s.ROW_CAP and sum(counts.values())<=s.TOTAL_CAP
write('migration',dict(seconds=elapsed,protected_tables=len(protected),protected_rows=sum(h['rows'] for h in protected.values()),changes=changes,source=s.source_digest(),runtime=s.runtime_digest(),schema=s.schema_digest(frappe.db),manifest=s.manifest_digest(),counts=counts,total=sum(counts.values()),profile_enabled=frappe.conf.led_release_enabled,integrations_disabled=disabled,authority_backfilled=False))
frappe.db.rollback();frappe.destroy()
print('staging migration and protected bytes passed')
