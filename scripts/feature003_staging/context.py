from pathlib import Path
import json,hashlib,subprocess
B=Path('/workspace/development/lmd-bench');O=B/'verification/f003-staging-20261217';R=B/'feature003-implementation'
SITE='led-f003-stage17.localhost';DB='led_f003_stage17_20261217';OWNER='da6dfc35-1a23-4669-a91c-ca18b32ad211'
def read(p):return json.loads(Path(p).read_text())
def write(n,x):(O/(n+'.json')).write_text(json.dumps(x,indent=2,default=str))
def admit():
 import frappe
 from led_planning.tests import feature003_isolation as guard
 guard.REPLAYS[SITE]=DB
 guard.REPLAY_OWNER=OWNER
 assert (O/'isolation.json').is_file()
 assert subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True)==''
 guard.assert_isolated_site()
 from led_planning.services import release_sources as s
 assert s.source_digest()=='240113ae0ae2dc9ceab205fd301d4ebedf9b90940be75faeb23070a48fc29213'
def init():
 import frappe
 frappe.init(SITE,sites_path=str(B/'sites'));frappe.connect();admit();frappe.set_user('Administrator')
