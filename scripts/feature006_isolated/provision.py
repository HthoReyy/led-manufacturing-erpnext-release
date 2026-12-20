"""Create the one isolated Features 006-008 demo site authorized on 2026-12-20.

`check` proves every precondition and changes nothing. `create` repeats the checks,
then builds the site. The base data is a read-only dump of the Feature 005 isolated
site. No other site, configuration or database is written. Secrets are read or
generated at run time and stay in the private site folder; none is printed.
"""
import hashlib
import json
import os
import re
import secrets
import socket
import subprocess
import sys
from pathlib import Path

import pymysql
import yaml

BENCH = Path("/workspace/development/lmd-bench")
WORKTREE = BENCH / "feature006-008-implementation"
APP = WORKTREE / "custom_apps/led_planning"
SOURCE_SITE = "led-f005-test.localhost"
SOURCE = BENCH / f"verification/f005-runtime-20261219/sites/{SOURCE_SITE}/site_config.json"
RUNTIME = BENCH / "verification/f006-runtime-20261221"
SITE, DATABASE = "led-f006-demo.localhost", "led_f006_demo_20261221"
REFERENCE = "Features 006-008 design approval, 2026-12-20"
REDIS_PORT, WEB_PORT = 16506, 18506
REDIS = Path("/tmp/feature01-debs.lLBcbt/root/usr/bin/redis-server")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def private(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")
    path.chmod(0o600)


def protected():
    """Every site configuration that exists now, in the Bench and in earlier runtimes."""
    found = sorted((*(BENCH / "sites").glob("*/site_config.json"),
                    *(BENCH / "verification").glob("*/sites/*/site_config.json")))
    configs = {str(p.relative_to(BENCH)): sha(p) for p in found if RUNTIME not in p.parents}
    configs["sites/common_site_config.json"] = sha(BENCH / "sites/common_site_config.json")
    return configs


def root_connection(source):
    compose = yaml.safe_load(Path("/workspace/.devcontainer/docker-compose.yml").read_text())
    admin = compose["services"]["mariadb"]["environment"]
    return pymysql.connect(host=source["db_host"], port=int(source["db_port"]), user="root",
                           password=str(admin.get("MYSQL_ROOT_PASSWORD") or admin["MARIADB_ROOT_PASSWORD"]))


def check(source):
    facts = {"runtime_absent": not RUNTIME.exists(),
             "site_absent": not (BENCH / "sites" / SITE).exists()
             and not list((BENCH / "verification").glob(f"*/sites/{SITE}")),
             "redis_binary": REDIS.resolve().exists(), "source_release_off": source.get("led_release_enabled") is False,
             "application_is_new_worktree": APP.is_dir() and subprocess.run(["git", "-C", str(WORKTREE), "branch",
                 "--show-current"], capture_output=True, text=True).stdout.strip() == "006-production-execution-journey"}
    for port in (REDIS_PORT, WEB_PORT):
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
                facts[f"port_{port}_free"] = True
            except OSError:
                facts[f"port_{port}_free"] = False
    with root_connection(source) as db, db.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=%s", DATABASE)
        facts["database_absent"] = cursor.fetchone()[0] == 0
        cursor.execute("SELECT COUNT(*) FROM mysql.user WHERE User=%s", DATABASE)
        facts["account_absent"] = cursor.fetchone()[0] == 0
    return facts


def boundary(config, others):
    """The new account must reach its own database and nothing else."""
    result = {}
    with pymysql.connect(host=config["db_host"], port=config["db_port"], user=DATABASE,
                         password=config["db_password"], database=DATABASE) as db, db.cursor() as cursor:
        cursor.execute("SHOW GRANTS")
        grants = [re.sub(r"IDENTIFIED BY.*", "", row[0]).strip() for row in cursor.fetchall()]
        escaped = DATABASE.replace("_", "\\_")
        result["grants_only_own_database"] = (len(grants) == 2 and grants[0].startswith("GRANT USAGE ON *.*")
            and grants[1].startswith(f"GRANT ALL PRIVILEGES ON `{escaped}`.*"))
        cursor.execute("SHOW DATABASES")
        result["visible_databases"] = sorted(row[0] for row in cursor.fetchall())
        refused = 0
        for name in others:
            try:
                cursor.execute(f"SELECT COUNT(*) FROM `{name}`.`tabSingles`")
            except pymysql.err.OperationalError:
                refused += 1
        result["other_databases_refused"] = f"{refused}/{len(others)}"
        assert refused == len(others) and result["grants_only_own_database"], result
        assert set(result["visible_databases"]) == {DATABASE, "information_schema"}, result
    return result


def create(source):
    before = protected()
    host, port = source["db_host"], int(source["db_port"])
    dump = subprocess.run(["mariadb-dump", f"--host={host}", f"--port={port}", f"--user={source['db_user']}",
        "--single-transaction", "--skip-lock-tables", "--hex-blob", source["db_name"]],
        env={**os.environ, "MYSQL_PWD": source["db_password"]}, capture_output=True, check=False)
    assert dump.returncode == 0, "Read-only dump failed"
    assert not re.search(rb"(?im)^\s*(USE |CREATE DATABASE|DROP DATABASE)", dump.stdout)

    password = secrets.token_urlsafe(32)
    with root_connection(source) as db, db.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE `{DATABASE}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute("CREATE USER %s@'%%' IDENTIFIED BY %s", (DATABASE, password))
        escaped = DATABASE.replace("_", "\\_")
        cursor.execute(f"GRANT ALL ON `{escaped}`.* TO '{DATABASE}'@'%'")
        cursor.execute("SELECT TABLE_SCHEMA FROM information_schema.TABLES WHERE TABLE_NAME='tabSingles'")
        others = sorted({row[0] for row in cursor.fetchall()} - {DATABASE})

    site = RUNTIME / "sites" / SITE
    for folder in ("private/files", "private/backups", "public/files", "logs", "locks"):
        (site / folder).mkdir(parents=True)
    for folder in (RUNTIME, RUNTIME / "sites", site):
        folder.chmod(0o700)
    (RUNTIME / "apps").mkdir()
    (RUNTIME / "logs").mkdir()
    for name, target in (("frappe", BENCH / "apps/frappe"), ("erpnext", BENCH / "apps/erpnext"), ("led_planning", APP)):
        (RUNTIME / "apps" / name).symlink_to(target)
    (RUNTIME / "sites/apps.txt").write_text("frappe\nerpnext\nled_planning\n")
    redis = {key: f"redis://127.0.0.1:{REDIS_PORT}/{n}" for n, key in
             enumerate(("redis_cache", "redis_queue", "redis_socketio"))}
    private(RUNTIME / "sites/common_site_config.json", {"serve_default_site": False, "webserver_host": "127.0.0.1",
        "webserver_port": WEB_PORT, "bench_id": "feature006-isolated", "developer_mode": 0, **redis})
    config = {"db_type": "mariadb", "db_host": host, "db_port": port, "db_name": DATABASE,
        "db_user": DATABASE, "db_password": password, "encryption_key": source["encryption_key"],
        "pause_scheduler": 1, "disable_scheduler": 1, "mute_emails": 1, "disable_website_cache": 1,
        "developer_mode": 0, "led_release_enabled": False, "feature006_isolated_test": True,
        "feature006_authorization": REFERENCE, **redis}
    private(site / "site_config.json", config)
    restored = subprocess.run(["mariadb", f"--host={host}", f"--port={port}", f"--user={DATABASE}", DATABASE],
        input=dump.stdout, env={**os.environ, "MYSQL_PWD": password}, capture_output=True, check=False)
    assert restored.returncode == 0, "Restore failed: " + str(re.findall(rb"ERROR \d+", restored.stderr))
    subprocess.run([str(REDIS), "--bind", "127.0.0.1", "--port", str(REDIS_PORT), "--save", "", "--appendonly", "no",
        "--daemonize", "yes", "--pidfile", str(RUNTIME / "redis.pid"), "--logfile", str(RUNTIME / "logs/redis.log")],
        check=True)
    limits = boundary(config, others)
    with pymysql.connect(host=host, port=port, user=DATABASE, password=password, database=DATABASE) as db, db.cursor() as cursor:
        cursor.execute("SHOW FULL TABLES WHERE Table_type='BASE TABLE'")
        tables = len(cursor.fetchall())
    assert protected() == before, "A protected configuration changed"
    private(RUNTIME / "attestation.json", {"site": SITE, "database": DATABASE, "authorization": REFERENCE,
        "site_absent_before": True, "database_absent_before": True, "account_absent_before": True,
        "base": f"read-only dump of {SOURCE_SITE}", "base_sha256": hashlib.sha256(dump.stdout).hexdigest(),
        "restored_tables": tables, "application": str(APP), "redis_port": REDIS_PORT, "web_port": WEB_PORT,
        "account_boundary": limits, "main_app_map": str((BENCH / "apps/led_planning").resolve()),
        "protected_config_sha256": before})
    return {"site": SITE, "database": DATABASE, "tables": tables, "protected_configs_unchanged": len(before), **limits}


def main():
    source = json.loads(SOURCE.read_text())
    facts = check(source)
    print(json.dumps(facts, indent=1))
    if not all(facts.values()):
        raise SystemExit("A precondition failed. Nothing was created.")
    if sys.argv[1:] == ["create"]:
        print(json.dumps(create(source), indent=1))


if __name__ == "__main__":
    main()
