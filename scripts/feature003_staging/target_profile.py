from pathlib import Path
import json,hashlib,pymysql,subprocess
B=Path('/workspace/development/lmd-bench'); O=B/'verification/f003-staging-20261217'
def read(p):return json.loads(p.read_text())
conf={**read(B/'sites/common_site_config.json'),**read(B/'sites/lmd.localhost/site_config.json')}
db=conf['db_name']
c=pymysql.connect(host=conf['db_host'],port=int(conf['db_port']),user=conf.get('db_user') or db,password=conf['db_password'],database=db)
with c.cursor() as q:
 q.execute('SET SESSION TRANSACTION READ ONLY');c.begin()
 q.execute('SELECT VERSION(),@@tx_isolation');runtime=q.fetchone()
 q.execute("SHOW FULL TABLES WHERE Table_type='BASE TABLE'");tables=[r[0] for r in q.fetchall()]
 hashes={}
 for t in tables:
  q.execute('SELECT * FROM `'+t+'`')
  rows=sorted(json.dumps(list(r),default=str,separators=(',',':')) for r in q.fetchall())
  hashes[t]={'rows':len(rows),'sha256':hashlib.sha256('\n'.join(rows).encode()).hexdigest()}
 q.execute('SELECT defvalue FROM tabDefaultValue WHERE defkey="installed_apps"');apps=q.fetchall()
 q.execute('SELECT COUNT(*) FROM tabSingles');singles=q.fetchone()[0]
c.rollback();c.close()
from led_planning.services import release_sources as s
profile=dict(site='lmd.localhost',database=db,runtime=runtime,installed_apps=apps,main_config_sha256=hashlib.sha256((B/'sites/lmd.localhost/site_config.json').read_bytes()).hexdigest(),app_mapping=str((B/'apps/led_planning').resolve()),tables=hashes,source_counts={t:hashes[t]['rows'] if t in hashes else None for t in (*s.TABLES,'tabSingles')},feature003_source=s.source_digest())
(O/'target-profile.json').write_text(json.dumps(profile,indent=2))
print(json.dumps({k:v for k,v in profile.items() if k!='tables'}))
