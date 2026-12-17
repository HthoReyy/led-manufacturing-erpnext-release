from pathlib import Path
import pymysql,json,hashlib,subprocess,os,secrets,yaml,gzip
B=Path('/workspace/development/lmd-bench');O=B/'verification/f003-staging-20261217';S=B/'sites'
site='led-f003-stage17.localhost';db='led_f003_stage17_20261217';owner='da6dfc35-1a23-4669-a91c-ca18b32ad211'
def read(p):return json.loads(p.read_text())
conf={**read(S/'common_site_config.json'),**read(S/'lmd.localhost/site_config.json')}
profile=read(O/'target-profile.json')
assert hashlib.sha256((S/'lmd.localhost/site_config.json').read_bytes()).hexdigest()==profile['main_config_sha256']
path=S/site
assert not path.exists()
private=O/'private';private.mkdir(mode=0o700,exist_ok=True)
backup=private/'main-before.sql.gz'
assert not backup.exists()
args=['mariadb-dump','--host='+conf['db_host'],'--port='+str(conf['db_port']),'--user='+(conf.get('db_user') or conf['db_name']),'--single-transaction','--skip-lock-tables','--hex-blob',conf['db_name']]
r=subprocess.run(args,env=dict(os.environ,MYSQL_PWD=conf['db_password']),capture_output=True)
assert r.returncode==0, 'read-only dump failed'
sql=r.stdout
import re
assert not re.search(rb'(?im)^\s*(USE |CREATE DATABASE|DROP DATABASE)',sql)
with gzip.open(backup,'wb') as f:f.write(sql)
backup.chmod(0o600)
root=yaml.safe_load(Path('/workspace/.devcontainer/docker-compose.yml').read_text())['services']['mariadb']['environment']
pw=str(root.get('MYSQL_ROOT_PASSWORD') or root['MARIADB_ROOT_PASSWORD'])
c=pymysql.connect(host=conf['db_host'],port=int(conf['db_port']),user='root',password=pw)
password=secrets.token_urlsafe(32)
with c.cursor() as q:
 q.execute('SELECT SCHEMA_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=%s',db);assert not q.fetchall()
 q.execute('SELECT User FROM mysql.user WHERE User=%s',db);assert not q.fetchall()
 q.execute('CREATE DATABASE `'+db+'` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
 q.execute("CREATE USER %s@'%%' IDENTIFIED BY %s",(db,password))
 q.execute("GRANT ALL ON `"+db.replace('_','\\_')+"`.* TO '"+db+"'@'%'")
c.close()
path.mkdir(mode=0o700)
for sub in ('private','private/files','private/backups','public','public/files','logs','locks'):(path/sub).mkdir()
# A separate local Redis process has no worker consuming its queue.
import socket
with socket.socket() as sock:sock.bind(('127.0.0.1',16379))
binary=Path('/tmp/feature01-debs.lLBcbt/root/usr/bin/redis-server')
assert binary.is_file()
subprocess.run([str(binary),'--bind','127.0.0.1','--port','16379','--save','','--appendonly','no','--daemonize','yes','--pidfile',str(private/'redis.pid'),'--logfile',str(private/'redis.log')],check=True)
urls={k:'redis://127.0.0.1:16379/'+str(n) for n,k in enumerate(('redis_cache','redis_queue','redis_socketio'))}
config={k:v for k,v in conf.items() if k in ('encryption_key','db_host','db_port')}
config.update(db_type='mariadb',db_user=db,db_name=db,db_password=password,pause_scheduler=1,disable_scheduler=1,mute_emails=1,disable_website_cache=1,led_release_enabled=False,developer_mode=0,feature003_isolated_test=True,feature003_owner_authorization=owner,**urls)
case=dict(site=site,database=db,db_host=config['db_host'],database_absent_before=True,site_absent_before=True,owner_reference=owner,application_source=str(B/'feature003-implementation/custom_apps/led_planning'),**urls)
for p,x in [(path/'site_config.json',config),(path/'private/feature003-authorization.json',case)]:
 p.write_text(json.dumps(x,indent=2));p.chmod(0o600)
r=subprocess.run(['mariadb','--host='+conf['db_host'],'--port='+str(conf['db_port']),'--user='+db,db],input=sql,env=dict(os.environ,MYSQL_PWD=password),capture_output=True)
assert r.returncode==0,'restore failed, private stderr omitted'
c=pymysql.connect(host=conf['db_host'],port=int(conf['db_port']),user=db,password=password,database=db)
with c.cursor() as q:
 for t,h in profile['tables'].items():
  q.execute('SELECT * FROM `'+t+'`')
  rows=sorted(json.dumps(list(r),default=str,separators=(',',':')) for r in q.fetchall())
  assert dict(rows=len(rows),sha256=hashlib.sha256('\n'.join(rows).encode()).hexdigest())==h,t
c.close()
(O/'isolation.json').write_text(json.dumps({**case,'backup_sha256':hashlib.sha256(backup.read_bytes()).hexdigest(),'restored_tables':len(profile['tables']),'restored_rows':sum(x['rows'] for x in profile['tables'].values()),'redis_separate_process':True,'no_background_workers':True},indent=2))
print('staging restore verified',len(profile['tables']))
