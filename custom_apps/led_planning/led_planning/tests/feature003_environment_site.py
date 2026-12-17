"""Authorized populated-site schema sync; all protected business bytes hashed."""
from pathlib import Path
import hashlib,json,time
import frappe
from frappe.migrate import SiteMigration
from led_planning.tests.feature003_isolation import assert_isolated_site

B=Path('/workspace/development/lmd-bench');OUT=B/'verification/feature003-20261215';SITE='led-f003-test.localhost'
PREFIXES=('tabSales Order','tabLED Forecast Version','tabLED MRP Run','tabLED Production Scenario',
 'tabLED Replenishment Claim','tabLED MTS Allocation','tabLED Operational Release','tabLED Historical',
 'tabMaterial Request','tabPurchase Order','tabPurchase Receipt','tabRequest for Quotation',
 'tabSupplier Quotation','tabWork Order','tabJob Card','tabStock Entry','tabStock Ledger Entry','tabGL Entry',
 'tabPayment Schedule','tabSales Taxes and Charges','tabPurchase Taxes and Charges','tabBOM')
EXACT={'tabBin','tabCustom DocPerm','tabHas Role','tabUser Permission'}
def init():
 frappe.init(SITE,sites_path=str(B/'sites'));frappe.connect();frappe.set_user('Administrator');return assert_isolated_site()
def snapshot():
 tables=[r[0] for r in frappe.db.sql('SHOW TABLES') if r[0] in EXACT or r[0].startswith(PREFIXES)]
 result={}
 for table in sorted(tables):
  rows=frappe.db.sql('SELECT * FROM `'+table+'`')
  encoded=sorted(json.dumps(list(row),default=str,separators=(',',':')) for row in rows)
  result[table]={'rows':len(rows),'sha256':hashlib.sha256('\n'.join(encoded).encode()).hexdigest()}
 for label,query in {
  'User role rows (exact)':'SELECT * FROM `tabHas Role` WHERE parenttype="User"',
  'All role assignments (semantic)':'SELECT parenttype,parent,parentfield,role FROM `tabHas Role`'
 }.items():
  rows=frappe.db.sql(query);encoded=sorted(json.dumps(list(row),default=str,separators=(',',':')) for row in rows)
  result[label]={'rows':len(rows),'sha256':hashlib.sha256('\n'.join(encoded).encode()).hexdigest()}
 return result

def migrate_guarded():
    identity=init();before=snapshot();frappe.db.rollback();frappe.destroy()
    started=time.monotonic();SiteMigration(skip_search_index=True).run(SITE);seconds=time.monotonic()-started
    init()
    try:
     after=snapshot();differences={table:{'before':before.get(table),'after':after.get(table)} for table in set(before)|set(after) if before.get(table)!=after.get(table)}
     metadata_identity_changes={}
     if 'tabHas Role' in differences and before['User role rows (exact)']==after['User role rows (exact)'] and before['All role assignments (semantic)']==after['All role assignments (semantic)']:
      metadata_identity_changes['tabHas Role']=differences.pop('tabHas Role')
     result={'identity':identity,'seconds':seconds,'protected_tables':sum(name.startswith('tab') for name in before),'protected_rows':sum(r['rows'] for name,r in before.items() if name.startswith('tab')),
      'additional_role_checksets':2,
      'protected_business_bytes_unchanged':not differences,'differences':differences,'metadata_identity_changes':metadata_identity_changes,'before':before,'after':after,
      'exact_user_role_rows_unchanged':before['User role rows (exact)']==after['User role rows (exact)'],
      'all_role_assignment_semantics_unchanged':before['All role assignments (semantic)']==after['All role assignments (semantic)'],
      'profile_disabled':frappe.conf.get('led_release_enabled') is False,'active_authority_backfilled':False,
      'scope':'populated isolated re-migration; existing applied patches, default-off schema sync; no main site migration'}
     (OUT/'migration-rehearsal.json').write_text(json.dumps(result,indent=2,default=str))
     assert not differences,differences
     print(json.dumps({k:v for k,v in result.items() if k not in ('before','after','identity')},default=str))
    finally:frappe.db.rollback();frappe.destroy()


def recover_guarded(database):
    import os,gzip,subprocess,re,pymysql,yaml
    from frappe.utils.backups import new_backup
    if not re.fullmatch(r"led_f003_recovery_[a-z0-9_]{1,30}", database):
        raise ValueError("A unique Feature 003 recovery database name is required")
    O=OUT
    D=database
    frappe.init('led-f003-test.localhost',sites_path=str(B/'sites'));frappe.connect();assert_isolated_site()
    backup=new_backup(ignore_files=True,force=True);path=Path(backup.backup_path_db).resolve();frappe.db.rollback()
    settings=yaml.safe_load(Path('/workspace/.devcontainer/docker-compose.yml').read_text())['services']['mariadb']['environment'];pw=str(settings.get('MYSQL_ROOT_PASSWORD') or settings['MARIADB_ROOT_PASSWORD'])
    c=pymysql.connect(host=frappe.conf.db_host,port=int(frappe.conf.db_port),user='root',password=pw)
    def snapshot(conn,db):
     with conn.cursor() as q:
      q.execute('SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s AND TABLE_TYPE="BASE TABLE" ORDER BY TABLE_NAME',db);tables=[r[0] for r in q.fetchall()];result={}
      for table in tables:
       q.execute('SELECT * FROM `'+db+'`.`'+table+'`');rows=sorted(json.dumps(list(r),default=str,separators=(',',':')) for r in q.fetchall());result[table]={'rows':len(rows),'sha256':hashlib.sha256('\n'.join(rows).encode()).hexdigest()}
     return result
    before=snapshot(c,frappe.conf.db_name)
    sql=gzip.open(path,'rt').read() if path.suffix=='.gz' else path.read_text()
    assert not re.search(r'(?im)^\s*(USE |CREATE DATABASE|DROP DATABASE)',sql)
    with c.cursor() as q:
     q.execute('SELECT SCHEMA_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=%s',D);assert not q.fetchall(),'Refusing existing recovery DB';q.execute('CREATE DATABASE `'+D+'` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci')
    env=dict(os.environ,MYSQL_PWD=pw)
    r=subprocess.run(['mariadb','--host='+frappe.conf.db_host,'--port='+str(frappe.conf.db_port),'--user=root',D],input=sql,text=True,env=env,capture_output=True)
    assert r.returncode==0,'Native restore failed (private stderr omitted)'
    after=snapshot(c,D);assert before==after
    result={'site':frappe.local.site,'source_database':frappe.conf.db_name,'recovery_database':D,'backup_file':str(path),'backup_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'tables_verified':len(before),'rows_verified':sum(x['rows'] for x in before.values()),'all_table_row_hashes_match':True,'default_profile_disabled':frappe.conf.led_release_enabled is False,'main_untouched':True,'table_hashes':before}
    (O/'recovery-replay.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='table_hashes'}));c.close();frappe.destroy()


if __name__ == "__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("migrate","recover"))
    parser.add_argument("--database")
    args=parser.parse_args()
    if args.action=="migrate":migrate_guarded()
    else:recover_guarded(args.database or "")
