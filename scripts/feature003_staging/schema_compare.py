from context import *
import frappe
init()
from led_planning.services import release_sources as rs
assert rs.schema_digest(frappe.db)==read(O/'migration.json')['schema']
write('schema-final',dict(schema=rs.schema_digest(frappe.db),matches_migrated_profile=True,source=rs.source_digest(),runtime=rs.runtime_digest(),manifest=rs.manifest_digest()))
frappe.destroy()
