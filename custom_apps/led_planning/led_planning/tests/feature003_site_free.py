"""No-site/no-network/no-write regression runner; frozen experiments excluded."""
import os,sys,pathlib,unittest,json,time
root=pathlib.Path(__file__).resolve().parent
excluded={'test_exp01_integrated','test_exp02_confirmation','test_exp03_stock_flow'}
names=['led_planning.tests.'+p.stem for p in sorted(root.glob('test_*.py')) if p.stem not in excluded]
def guard(event,args):
 if event in ('socket.connect','socket.bind','socket.getaddrinfo'): raise RuntimeError('Site-free verification prohibits networking: '+event)
 if event=='open' and not isinstance(args[0],int):
  mode,flags=args[1],args[2]
  if isinstance(mode,str) and any(k in mode for k in ('w','a','x','+')) or isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):raise RuntimeError('Site-free verification prohibits filesystem writes: '+str(args[0]))
 if event in ('os.remove','os.rename','os.rmdir','os.mkdir','os.system'):raise RuntimeError('Site-free verification prohibits mutation: '+event)
 if event=='subprocess.Popen' and pathlib.Path(args[0]).name!='node':raise RuntimeError('Only inspected node UI read checks permitted')
sys.addaudithook(guard)
import frappe
frappe._ = lambda message, *args, **kwargs: message
frappe.init=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('Site-free verification prohibits site init'))
frappe.connect=lambda *a,**k: (_ for _ in ()).throw(RuntimeError('Site-free verification prohibits site connect'))
print('MODULES',json.dumps(names),flush=True)
suite=unittest.defaultTestLoader.loadTestsFromNames(names)
start=time.perf_counter();result=unittest.TextTestRunner(verbosity=2).run(suite)
print('SITE_FREE_RESULT',json.dumps({'run':result.testsRun,'passed':result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped),'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'seconds':time.perf_counter()-start,'modules':len(names),'excluded':sorted(excluded)}))
raise SystemExit(0 if result.wasSuccessful() else 1)
