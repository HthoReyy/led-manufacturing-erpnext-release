from context import *
import frappe
from led_planning.services import forecast_version as f
init()
preview=f.preview('LED Manufacturing Demo',['LED-DOWNLIGHT-12W'],'2026-12-17','2027-01-31','weekday_mean')
result=f.save(preview['preview_token']);frappe.db.commit()
doc=frappe.get_doc('LED Forecast Version',result['version'])
f.approve(doc.name,str(doc.modified));frappe.db.commit()
write('forecast-fixture',dict(forecast=doc.name,origin='2026-12-01',summaries=preview['summaries'],normal_services=True))
print(doc.name)
frappe.destroy()
