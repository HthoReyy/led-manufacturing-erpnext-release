from context import *
import frappe,time
from led_planning.tests import feature003_site,feature003_scenario_site
from led_planning.services import release_sources as rs,release_control as control
init()
results={}
for name,suite in [('quantity',feature003_site),('scenario',feature003_scenario_site)]:
 try:results[name]=suite.run()
 finally:frappe.db.rollback()
write('acceptance-native',results)
assert results['quantity']['pass']==14 and results['scenario']['pass']==9
# Create isolated single-role personas only after baseline preservation.
from led_planning.tests.feature003_native import ensure_personas
users=ensure_personas()
from frappe.utils.password import update_password
import secrets
password=secrets.token_urlsafe(24)
for user in users.values():update_password(user,password)
frappe.db.commit()
(O/'private/personas.json').write_text(json.dumps(dict(users=users,password=password)))
(O/'private/personas.json').chmod(0o600)
# Real source admission on target copy. Include current saved records.
frappe.db.close();frappe.connect();frappe.set_user('Administrator')
with rs.candidate_profile(),rs.boundary('LED Manufacturing Demo') as proof:
 with rs.fresh_reader(proof):assert frappe.db.count('Sales Order')==1066
frappe.db.rollback()
write('target-fence',dict(metrics=proof.metrics,profile_enabled=frappe.conf.led_release_enabled,reader_used=proof.reader_used,cleanup=proof.cleanups_done))
print('quantity, scenario and target fence passed')
frappe.destroy()
