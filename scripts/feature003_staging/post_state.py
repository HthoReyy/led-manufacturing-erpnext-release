from context import *
import frappe
init()
from led_planning.services import release_sources as s
authority=frappe.get_doc('LED Operational Release','LED Manufacturing Demo')
data=dict(site=SITE,database=DB,revision=authority.revision,active_run=authority.active_run,manifest=json.loads(authority.issued_manifest_json),profile_enabled=frappe.conf.led_release_enabled,source=s.source_digest(),schema=s.schema_digest(frappe.db),runtime=s.runtime_digest(),source_rows={t:frappe.db.sql('SELECT COUNT(*) FROM `'+t+'`')[0][0] for t in (*s.TABLES,'tabSingles')},native_counts={t:frappe.db.count(t) for t in ['Material Request','LED Replenishment Claim','Purchase Receipt','Work Order','Job Card','Stock Entry','Stock Ledger Entry','GL Entry']})
assert data['profile_enabled'] is False
for dt,field in [('Notification','enabled'),('Webhook','enabled'),('Email Account','enable_outgoing')]:
 assert not frappe.db.count(dt,{field:1}),dt
data['outbound_integrations_disabled']=True
write('final-state',data)
frappe.destroy()
