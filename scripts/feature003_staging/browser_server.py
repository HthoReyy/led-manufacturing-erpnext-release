from context import *
import frappe.app
from werkzeug.serving import run_simple
from werkzeug.middleware.shared_data import SharedDataMiddleware
def app(environ,start_response):
 environ['HTTP_HOST']=SITE
 return frappe.app.application(environ,start_response)
app=SharedDataMiddleware(app,{'/assets':str(B/'sites/assets')})
run_simple('127.0.0.1',8157,app,threaded=True,use_reloader=False)
