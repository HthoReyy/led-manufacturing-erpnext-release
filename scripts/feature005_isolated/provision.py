"""Create the one isolated Feature 005 test site authorized on 2026-12-19.

Refuses to run when the site, database, account or runtime already exists. The
base data is a read-only dump of the Feature 004 disposable site. No other site,
configuration or database is written. Secrets stay in the private site folder.
"""
import hashlib
import json
import os
import re
import secrets
import socket
import subprocess
from pathlib import Path

import pymysql
import yaml

BENCH = Path("/workspace/development/lmd-bench")
APP = BENCH / "feature005-specification/custom_apps/led_planning"
SOURCE = BENCH / "verification/f004-runtime-20261218/sites/led-f004-test.localhost/site_config.json"
RUNTIME = BENCH / "verification/f005-runtime-20261219"
SITE, DATABASE = "led-f005-test.localhost", "led_f005_test_20261219"
REFERENCE = "Feature 005 technical design approval, 2026-12-19"
REDIS_PORT, WEB_PORT = 16505, 18505
REDIS = Path("/tmp/feature01-debs.lLBcbt/root/usr/bin/redis-server")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def private(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")
    path.chmod(0o600)


def protected():
    configs = {str(p.relative_to(BENCH)): sha(p) for p in sorted((BENCH / "sites").glob("*/site_config.json"))}
    configs[str(SOURCE.relative_to(BENCH))] = sha(SOURCE)
    configs["sites/common_site_config.json"] = sha(BENCH / "sites/common_site_config.json")
    return configs


def main():
    assert not RUNTIME.exists() and not (BENCH / "sites" / SITE).exists(), "The isolated site already exists"
    for port in (REDIS_PORT, WEB_PORT):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", port))
    before = protected()
    source = json.loads(SOURCE.read_text())
    host, port = source["db_host"], int(source["db_port"])
    dump = subprocess.run(["mariadb-dump", f"--host={host}", f"--port={port}", f"--user={source['db_user']}",
        "--single-transaction", "--skip-lock-tables", "--hex-blob", source["db_name"]],
        env={**os.environ, "MYSQL_PWD": source["db_password"]}, capture_output=True, check=False)
    assert dump.returncode == 0, "Read-only dump failed"
    assert not re.search(rb"(?im)^\s*(USE |CREATE DATABASE|DROP DATABASE)", dump.stdout)

    compose = yaml.safe_load(Path("/workspace/.devcontainer/docker-compose.yml").read_text())
    admin = compose["services"]["mariadb"]["environment"]
    root = str(admin.get("MYSQL_ROOT_PASSWORD") or admin["MARIADB_ROOT_PASSWORD"])
    password = secrets.token_urlsafe(32)
    with pymysql.connect(host=host, port=port, user="root", password=root) as db, db.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=%s", DATABASE)
        assert cursor.fetchone()[0] == 0, "Database already exists"
        cursor.execute("SELECT COUNT(*) FROM mysql.user WHERE User=%s", DATABASE)
        assert cursor.fetchone()[0] == 0, "Account already exists"
        cursor.execute(f"CREATE DATABASE `{DATABASE}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute("CREATE USER %s@'%%' IDENTIFIED BY %s", (DATABASE, password))
        escaped = DATABASE.replace("_", "\\_")
        cursor.execute(f"GRANT ALL ON `{escaped}`.* TO '{DATABASE}'@'%'")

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
        "webserver_port": WEB_PORT, "bench_id": "feature005-isolated", "developer_mode": 0, **redis})
    private(site / "site_config.json", {"db_type": "mariadb", "db_host": host, "db_port": port, "db_name": DATABASE,
        "db_user": DATABASE, "db_password": password, "encryption_key": source["encryption_key"],
        "pause_scheduler": 1, "disable_scheduler": 1, "mute_emails": 1, "disable_website_cache": 1,
        "developer_mode": 0, "led_release_enabled": False, "feature005_isolated_test": True,
        "feature005_authorization": REFERENCE, **redis})
    restored = subprocess.run(["mariadb", f"--host={host}", f"--port={port}", f"--user={DATABASE}", DATABASE],
        input=dump.stdout, env={**os.environ, "MYSQL_PWD": password}, capture_output=True, check=False)
    assert restored.returncode == 0, "Restore failed: " + str(re.findall(rb"ERROR \d+", restored.stderr))
    subprocess.run([str(REDIS), "--bind", "127.0.0.1", "--port", str(REDIS_PORT), "--save", "", "--appendonly", "no",
        "--daemonize", "yes", "--pidfile", str(RUNTIME / "redis.pid"), "--logfile", str(RUNTIME / "logs/redis.log")],
        check=True)
    with pymysql.connect(host=host, port=port, user=DATABASE, password=password, database=DATABASE) as db, db.cursor() as cursor:
        cursor.execute("SHOW FULL TABLES WHERE Table_type='BASE TABLE'")
        tables = len(cursor.fetchall())
    assert protected() == before, "A protected configuration changed"
    private(RUNTIME / "attestation.json", {"site": SITE, "database": DATABASE, "authorization": REFERENCE,
        "site_absent_before": True, "database_absent_before": True, "account_absent_before": True,
        "base": "read-only dump of led-f004-test.localhost", "base_sha256": hashlib.sha256(dump.stdout).hexdigest(),
        "restored_tables": tables, "application": str(APP), "redis_port": REDIS_PORT, "web_port": WEB_PORT,
        "main_app_map": str((BENCH / "apps/led_planning").resolve()), "protected_config_sha256": before})
    print(json.dumps({"site": SITE, "database": DATABASE, "tables": tables}))


if __name__ == "__main__":
    main()
