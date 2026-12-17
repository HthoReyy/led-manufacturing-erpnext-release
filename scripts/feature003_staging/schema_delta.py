from context import *
import pymysql
def meta(site):
 cfg={**read(B/'sites/common_site_config.json'),**read(B/'sites'/site/'site_config.json')}
 with pymysql.connect(host=cfg['db_host'],port=cfg['db_port'],user=cfg.get('db_user') or cfg['db_name'],password=cfg['db_password'],database=cfg['db_name']) as c:
  with c.cursor() as q:
   q.execute('SET SESSION TRANSACTION READ ONLY');c.begin()
   q.execute('SELECT TABLE_NAME,COLUMN_NAME,COLUMN_TYPE,IS_NULLABLE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME,ORDINAL_POSITION')
   columns={tuple(r[:2]):r[2:] for r in q.fetchall()}
   q.execute('SELECT TABLE_NAME,INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,SUB_PART,COLLATION,INDEX_TYPE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME,INDEX_NAME,SEQ_IN_INDEX')
   indexes={tuple(r[:2])+(r[3],):r[2:] for r in q.fetchall()}
  c.rollback()
 return columns,indexes
a=meta('led-f003-extra17.localhost');b=meta(SITE)
differences={}
for n,aa,bb in zip(['columns','indexes'],a,b):
 differences[n]=[dict(key=k,completion=aa.get(k),staging=bb.get(k)) for k in aa.keys()|bb.keys() if aa.get(k)!=bb.get(k)]
write('schema-delta',differences)
print({k:len(v) for k,v in differences.items()})
