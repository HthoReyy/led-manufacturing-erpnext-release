"""Reuse committed native harness on the migrated main copy.
Only fixture identity, existing-record expectations and output paths adapt.
"""
from context import *
import frappe,sys,fcntl
from led_planning.services import release_control as control,release_sources as sources
from led_planning.tests import feature003_replay as replay
init()
users=read(O/'private/personas.json')['users']
forecast=read(O/'forecast-fixture.json')['forecast']
# Generate a new staging Forecast normally. Copied site-bound versions stay intact.
doc=frappe.get_doc('LED Forecast Version',forecast)
assert doc.status=='Approved' and str(doc.forecast_origin)=='2026-12-01'
replay.out=O;replay.users=users;replay.FORECAST=forecast
actual={k:read(O/'migration.json')[k] for k in ('source','runtime','schema','manifest')}
write('attested',dict(identity=read(O/'isolation.json'),pins=actual,enabled=False))
write('setup',dict(users=users,**actual))
inputs={'warehouses':[replay.WAREHOUSE],'mts':{'forecast_version':forecast,'items':[replay.ITEM],'fg_warehouse':replay.WAREHOUSE,'stale_policy':'drop_past_targets','default_policy':{'review_days':1,'lead_days':14,'order_multiple':1,'safety_stock':{'type':'fixed','qty':0}}}}
run,result=replay.planning_run('F003 main-copy qualification',json.dumps(inputs))
assert len(result['recommendations'])==15
replay.commit_request()
write('plan',dict(run=run.name,forecast=forecast,owner=run.owner,snapshot=json.loads(run.snapshot_json),result=result))
frappe.set_user(users['manager'])
with sources.candidate_profile():control.activate(run.name,0)
replay.commit_request()
# Execute unchanged assertion bodies with current site and evidence identity.
from types import ModuleType
module=ModuleType('stage_faults');module.__file__=str(O/'stage_acceptance.py')
src=(R/'custom_apps/led_planning/led_planning/tests/feature003_faults.py').read_text()
src=src.replace('SITE = "led-f003-fault17.localhost"',f'SITE = "{SITE}"').replace('Path("../verification/f003-finish/fault17")','O')
module.__dict__['O']=O
exec(compile(src,str(module.__file__),'exec'),module.__dict__)
# main() opens its own site connection. Initial review must precede confirm.
frappe.destroy()
sys.argv=['stage_faults','review','confirm','duplicate','permissions','stale','deadlock','timeout','faults','retry','ownership','lifecycle']
module.main()
# Use the resulting fifteen issued rows for the final native chain.
init()
replay.pin=lambda: actual
replay.out=O;replay.users=users;replay.FORECAST=forecast
write('retry',dict(same_native_links=15,origin='final mixed-batch retry acceptance'))
replay.chain()
replay.finish()
frappe.destroy()
print('stage acceptance and native chain complete')
