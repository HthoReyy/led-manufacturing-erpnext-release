"""Save or restore the database of led-f009-demo.localhost, and of no other site.

It connects with the account of that site, which has no right on another database.
Usage: snapshot.py save|restore NAME
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pymysql

RUNTIME = Path("/workspace/development/lmd-bench/verification/f009-runtime-20261220")
SITE, DATABASE = "led-f009-demo.localhost", "led_f009_demo_20261220"


def main(action, name):
    assert action in ("save", "restore") and re.fullmatch(r"[a-z0-9-]{1,40}", name), "Usage: save|restore NAME"
    cfg = json.loads((RUNTIME / "sites" / SITE / "site_config.json").read_text())
    proof = json.loads((RUNTIME / "attestation.json").read_text())
    assert cfg["db_name"] == cfg["db_user"] == proof["database"] == DATABASE and cfg["feature009_isolated_test"] is True
    folder = RUNTIME / "snapshots"
    folder.mkdir(mode=0o700, exist_ok=True)
    path = folder / f"{name}.sql"
    access = [f"--host={cfg['db_host']}", f"--port={cfg['db_port']}", f"--user={DATABASE}"]
    env = {**os.environ, "MYSQL_PWD": cfg["db_password"]}
    if action == "save":
        assert not path.exists(), "This snapshot exists; choose another name"
        with path.open("wb") as out:
            subprocess.run(["mariadb-dump", *access, "--single-transaction", "--hex-blob", DATABASE], env=env, stdout=out, check=True)
        path.chmod(0o600)
    else:
        assert path.exists(), "Unknown snapshot"
        head = path.open("rb").read(2000).decode(errors="replace")
        assert f"Database: {DATABASE}" in head, "The snapshot belongs to another database"
        with pymysql.connect(host=cfg["db_host"], port=cfg["db_port"], user=DATABASE, password=cfg["db_password"],
                             database=DATABASE) as db, db.cursor() as cursor:
            cursor.execute("SELECT DATABASE()")
            assert cursor.fetchone()[0] == DATABASE
            cursor.execute("SET FOREIGN_KEY_CHECKS=0")
            cursor.execute("SHOW FULL TABLES WHERE Table_type='BASE TABLE'")
            for (table, _) in cursor.fetchall():
                cursor.execute(f"DROP TABLE `{table}`")
        with path.open("rb") as source:
            subprocess.run(["mariadb", *access, DATABASE], env=env, stdin=source, check=True)
        import redis
        for key in ("redis_cache", "redis_queue"):
            redis.from_url(cfg[key]).flushdb()
    print(action, name, path.stat().st_size)


if __name__ == "__main__":
    main(*sys.argv[1:])
