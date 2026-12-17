from context import *
import frappe,sys
from types import ModuleType
init();frappe.destroy()
src=(R/'custom_apps/led_planning/led_planning/tests/feature003_environment_site.py').read_text()
src=src.replace("OUT=B/'verification/feature003-20261215';SITE='led-f003-test.localhost'","OUT=B/'verification/f003-staging-20261217';SITE='led-f003-stage17.localhost'").replace("frappe.init('led-f003-test.localhost',","frappe.init('led-f003-stage17.localhost',")
m=ModuleType('stage_recovery');m.__file__=str(O/'recovery.py')
exec(compile(src,str(m.__file__),'exec'),m.__dict__)
m.migrate_guarded()
m.recover_guarded('led_f003_recovery_stage17_20261217')
