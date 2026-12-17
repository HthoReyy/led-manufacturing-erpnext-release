from pathlib import Path
import json,urllib.request,time,base64
from websockets.sync.client import connect
O=Path(__file__).resolve().parent
private=json.loads((O/'private/personas.json').read_text())
tabs=json.load(urllib.request.urlopen('http://127.0.0.1:9417/json'))
ws=connect(tabs[0]['webSocketDebuggerUrl'])
counter=0
def cdp(method,params={}):
 global counter
 counter+=1
 ws.send(json.dumps(dict(id=counter,method=method,params=params)))
 while True:
  msg=json.loads(ws.recv(timeout=20))
  if msg.get('method')=='Page.javascriptDialogOpening':
   ws.send(json.dumps(dict(id=-counter,method='Page.handleJavaScriptDialog',params=dict(accept=True))))
  if msg.get('id')==counter:
   assert 'error' not in msg,msg
   return msg.get('result',{})
def js(expression):
 r=cdp('Runtime.evaluate',dict(expression=expression,awaitPromise=True,returnByValue=True))
 assert not r.get('exceptionDetails'),str(r)[:700]
 return r.get('result',{}).get('value')
def wait(expression,timeout=40):
 until=time.monotonic()+timeout
 while time.monotonic()<until:
  if js(expression):return
  time.sleep(.3)
 raise AssertionError('Browser wait timed out '+expression)
cdp('Page.enable')
results=[]
for role in ('planner','manager','purchasing','warehouse','shopfloor','auditor'):
 cdp('Network.clearBrowserCookies')
 cdp('Page.navigate',dict(url='http://127.0.0.1:8157/login'))
 wait("!!document.querySelector('#login_email')")
 user=private['users'][role]
 js("document.querySelector('#login_email').value="+json.dumps(user)+";document.querySelector('#login_password').value="+json.dumps(private['password'])+";document.querySelector('.form-login button[type=submit]').click();true")
 wait("location.pathname!='/login' && !!window.frappe?.boot")
 actual=js('frappe.session.user')
 assert actual==user,(role,actual)
 status=js("fetch('/api/method/led_planning.api.get_release_status?company=LED%20Manufacturing%20Demo').then(async r=>({status:r.status,body:await r.json()}))")
 results.append(dict(role=role,user=actual,desk=js('location.pathname'),status=status))
 if role in ('planner','manager'):
  name=json.loads((O/'plan.json').read_text())['run']
  js("frappe.set_route('Form','LED MRP Run',"+json.dumps(name)+");true")
  wait("window.cur_frm?.doc?.name=="+json.dumps(name))
  wait("document.body.innerText.includes('Operational') || document.body.innerText.includes('release')")
  text=js('document.body.innerText')
  assert not 'Traceback' in text
  results[-1]['form_loaded']=name
  results[-1]['form_text']=text[:18000]
  shot=cdp('Page.captureScreenshot',dict(format='png'))['data']
  (O/(role+'-desk.png')).write_bytes(base64.b64decode(shot))
(O/'browser.json').write_text(json.dumps(results,indent=2))
print(len(results),'personas authenticated through browser login')
ws.close()
