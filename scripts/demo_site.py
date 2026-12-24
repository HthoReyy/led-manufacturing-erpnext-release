"""One isolated demonstration site for the quarterly planning app.

    python scripts/demo_site.py create        a new database, site and Redis; installs the apps and the demo data
    python scripts/demo_site.py seed          the demo data again, from the step that is missing
    python scripts/demo_site.py start | stop  Redis and web server of this site only
    python scripts/demo_site.py migrate       after a change of a DocType, workspace or hook
    python scripts/demo_site.py run CODE      a Python statement inside the site
    python scripts/demo_site.py test          the site tests; each one is rolled back. `test engine`: the calculations, without a site
    python scripts/demo_site.py save NAME | restore NAME
    python scripts/demo_site.py today         the demo data again, made for today
    python scripts/demo_site.py reset --yes   moves the runtime folder aside (with its copies) and drops this site's database, then `create`
    python scripts/demo_site.py serve         the start command of the Docker container: creates the site once, then serves it

It never touches another site or database. Passwords stay in the private runtime folder.

Without settings it uses the Bench beside this repository. The Docker container sets:
    LED_BENCH, LED_RUNTIME                    folders of the Bench and of this site
    LED_DB_HOST, LED_DB_ROOT_PASSWORD         database server
    LED_REDIS                                 host:port of a running Redis; without it a private one is started
    LED_WEB_HOST                              address the web server listens on
    LED_DEMO_PASSWORD                         one password for every demo account; without it they are random
"""
import glob
import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import pymysql
import yaml

ROOT = Path(__file__).resolve().parents[1]
BENCH = Path(os.environ.get("LED_BENCH") or ROOT.parent)
RUNTIME = Path(os.environ.get("LED_RUNTIME") or BENCH / "verification/plan010-runtime")
SITES, SITE, DATABASE = RUNTIME / "sites", "led-plan-demo.localhost", "led_plan_demo_010"
REDIS_PORT, WEB_PORT = 16511, 18511
REDIS, WEB_HOST = os.environ.get("LED_REDIS") or f"127.0.0.1:{REDIS_PORT}", os.environ.get("LED_WEB_HOST") or "127.0.0.1"
PYTHON = BENCH / "env/bin/python"
ENV = {**os.environ, "PYTHONPATH": str(ROOT / "custom_apps/led_planning")}


def private(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
    path.chmod(0o600)


def database():
    if os.environ.get("LED_DB_HOST"):
        return os.environ["LED_DB_HOST"], int(os.environ.get("LED_DB_PORT") or 3306)
    base = json.loads((BENCH / "sites/common_site_config.json").read_text())
    return base.get("db_host", "mariadb"), int(base.get("db_port", 3306))


def database_server():
    """A connection as root, to create or drop the database of this site."""
    host, port = database()
    password = os.environ.get("LED_DB_ROOT_PASSWORD")
    if not password:  # The dev container of frappe_docker.
        settings = yaml.safe_load((BENCH.parents[1] / ".devcontainer/docker-compose.yml").read_text())["services"]["mariadb"]["environment"]
        password = settings.get("MYSQL_ROOT_PASSWORD") or settings["MARIADB_ROOT_PASSWORD"]
    return pymysql.connect(host=host, port=port, user="root", password=str(password))


def frappe_command(*args):
    subprocess.run([str(PYTHON), "-m", "frappe.utils.bench_helper", "frappe", *args], cwd=SITES, env=ENV, check=True)


def listening(port):
    with socket.socket() as probe:
        return probe.connect_ex(("127.0.0.1", port)) == 0


def create(passwords=None):
    passwords = passwords or {}
    if RUNTIME.exists() or listening(WEB_PORT) or (not os.environ.get("LED_REDIS") and listening(REDIS_PORT)):
        raise SystemExit("The runtime folder or a port is already in use. Nothing was created.")
    host, port = database()
    password = secrets.token_urlsafe(24)
    with database_server() as db, db.cursor() as cursor:
        cursor.execute("SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME=%s", DATABASE)
        if cursor.fetchone()[0]:
            raise SystemExit("The database already exists. Nothing was created.")
        cursor.execute(f"CREATE DATABASE `{DATABASE}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.execute("CREATE USER %s@'%%' IDENTIFIED BY %s", (DATABASE, password))
        grant = DATABASE.replace("_", "\\_")
        cursor.execute(f"GRANT ALL ON `{grant}`.* TO '{DATABASE}'@'%'")
    for folder in ("apps", "logs", "sites"):
        (RUNTIME / folder).mkdir(parents=True, mode=0o700)
    for name, target in (("frappe", BENCH / "apps/frappe"), ("erpnext", BENCH / "apps/erpnext"), ("led_planning", ROOT / "custom_apps/led_planning")):
        (RUNTIME / "apps" / name).symlink_to(target)
    (SITES / "apps.txt").write_text("frappe\nerpnext\nled_planning\n")
    private(SITES / "common_site_config.json", {"db_host": host, "db_port": port, "webserver_port": WEB_PORT, "serve_default_site": False, "disable_scheduler": 1, "pause_scheduler": 1,
        "mute_emails": 1, **{key: f"redis://{REDIS}/{n}" for n, key in enumerate(("redis_cache", "redis_queue", "redis_socketio"))}})
    assets()
    start_redis()
    shared = os.environ.get("LED_DEMO_PASSWORD")
    admin_password = passwords.get("Administrator") or shared or secrets.token_urlsafe(12)
    people = {address: passwords.get(address) or shared or secrets.token_urlsafe(9) for address in (f"{name}@led.example" for name in ("kehoach", "quanly", "muahang"))}
    private(RUNTIME / "users.json", {"Administrator": admin_password, **people})
    frappe_command("new-site", SITE, "--no-setup-db", "--db-name", DATABASE, "--db-user", DATABASE, "--db-password", password, "--db-host", host, "--db-port", str(port),
                   "--admin-password", admin_password, "--install-app", "erpnext", "--install-app", "led_planning")
    config = SITES / SITE / "site_config.json"
    private(config, {**json.loads(config.read_text()), "led_demo_site": 1})
    seed()
    snapshot("save", "demo")


def drop_database():
    with database_server() as db, db.cursor() as cursor:
        cursor.execute(f"DROP DATABASE IF EXISTS `{DATABASE}`")
        cursor.execute("DROP USER IF EXISTS %s@'%%'", DATABASE)


def reset(confirm=""):
    """A new demonstration site from the code. The old runtime folder, with its saved copies, is kept beside it."""
    if confirm != "--yes":
        raise SystemExit("Add --yes: the database of this demonstration site is dropped. The runtime folder is kept as a backup.")
    stop()
    time.sleep(2)
    passwords = json.loads((RUNTIME / "users.json").read_text()) if (RUNTIME / "users.json").exists() else {}
    drop_database()
    if RUNTIME.exists():
        backup = RUNTIME.with_name(f"{RUNTIME.name}-backup-{time.strftime('%Y%m%d-%H%M%S')}")
        RUNTIME.rename(backup)
        print("Kept", backup)
    create(passwords)


def seed():
    """Demo data and users. It continues where an earlier attempt stopped."""
    load = "from led_planning.demo import seed; "
    run(load + "seed.run('company', 'items', 'suppliers', 'price_breaks', 'machines', 'boms'); seed.sales_history(0, 2000)")
    workers = [subprocess.Popen(command(load + f"seed.sales_history({part}, 3)"), cwd=SITES, env=ENV) for part in range(3)]
    if any([worker.wait() for worker in workers]):
        raise SystemExit("The sales history is not complete. Run `seed` again.")
    if frappe_count("LED Plan") == 0:
        snapshot("save", "history")  # `restore history` and `seed` make the plans again for another day.
    run(load + "seed.run('sales_history', 'plans', 'purchase', 'produce', 'draft_plan')")
    run(f"import json; from led_planning.demo import seed; data = json.load(open({str(RUNTIME / 'users.json')!r})); data.pop('Administrator'); seed.users(data)")


def today():
    """The plans, orders and lots for today: from the sales history that `create` kept. The saved copy `demo` is replaced."""
    snapshot("restore", "history")
    seed()
    snapshot("save", "demo")


def frappe_count(doctype):
    output = subprocess.run(command(f"print('COUNT', frappe.db.count({doctype!r}))"), cwd=SITES, env=ENV, check=True, capture_output=True, text=True).stdout
    return int(output.split("COUNT")[1])


def assets():
    """The built Desk files of the Bench: a copy of its small index files and links to the two public folders."""
    source, target = BENCH / "sites/assets", SITES / "assets"
    if not source.exists():  # The official Docker image keeps them outside the sites volume.
        source = BENCH / "assets"
    target.mkdir(exist_ok=True)
    for entry in source.iterdir():
        copy = target / entry.name
        if entry.name == "led_planning" or copy.exists():
            continue
        if entry.is_symlink():
            copy.symlink_to(entry.resolve())
        elif entry.is_dir():
            shutil.copytree(entry, copy)
        else:
            table = json.loads(entry.read_text())
            copy.write_text(json.dumps({key: value for key, value in table.items() if "led_planning" not in key}, indent=1))


def start_redis():
    if not os.environ.get("LED_REDIS") and not listening(REDIS_PORT):
        found = shutil.which("redis-server") or next(iter(sorted(glob.glob("/tmp/feature01-debs.*/root/usr/bin/redis-server"))), None)
        if not found:
            raise SystemExit("redis-server was not found. Install it, or set LED_REDIS to a running Redis.")
        subprocess.run([found, "--bind", "127.0.0.1", "--port", str(REDIS_PORT), "--save", "", "--appendonly", "no", "--daemonize", "yes",
                        "--pidfile", str(RUNTIME / "redis.pid"), "--logfile", str(RUNTIME / "logs/redis.log")], check=True)
        time.sleep(1)


def start():
    start_redis()
    if listening(WEB_PORT):
        return print("Already running")
    with (RUNTIME / "logs/web.log").open("ab") as log:
        process = subprocess.Popen(web_server(), cwd=SITES, env=ENV, stdout=log, stderr=log, start_new_session=True)
    (RUNTIME / "web.pid").write_text(str(process.pid))
    print(f"http://{SITE}:{WEB_PORT}")


def web_server():
    code = (f"import frappe.app; from werkzeug.serving import run_simple; frappe.app._site={SITE!r}; frappe.app._sites_path='.'; "
            f"run_simple({WEB_HOST!r}, {WEB_PORT}, frappe.app.application_with_statics(), threaded=True)")
    return [str(PYTHON), "-c", code]


def serve():
    """Docker only: wait for the database, create the site the first time, and stay in the foreground."""
    if not os.environ.get("LED_RUNTIME") or not os.environ.get("LED_DEMO_PASSWORD"):
        raise SystemExit("`serve` is the start command of the Docker container. On a Bench use `create` and `start`.")
    for _attempt in range(60):
        try:
            database_server().close()
            break
        except pymysql.err.OperationalError:
            time.sleep(2)
    ready = RUNTIME / "ready"
    if not ready.exists():
        # A first start that was interrupted leaves half a site: begin again.
        drop_database()
        shutil.rmtree(RUNTIME, ignore_errors=True)
        print("Lần chạy đầu: tạo site và nạp dữ liệu demo, mất khoảng 10 phút.", flush=True)
        create()
        ready.touch()
    assets()
    print(f"\nSẵn sàng: http://localhost:{WEB_PORT}\nTài khoản: kehoach@led.example, quanly@led.example, muahang@led.example\n", flush=True)
    os.chdir(SITES)
    os.execve(str(PYTHON), web_server(), ENV)


def stop():
    for name in ("web.pid", "redis.pid"):
        path = RUNTIME / name
        if path.exists():
            try:
                os.kill(int(path.read_text()), signal.SIGTERM)
            except ProcessLookupError:
                pass
            path.unlink(missing_ok=True)


def command(code):
    script = f"import frappe\nfrappe.init({SITE!r}, sites_path='.')\nfrappe.connect()\nfrappe.set_user('Administrator')\n{code}\nfrappe.db.commit()\nfrappe.destroy()\n"
    return [str(PYTHON), "-c", script]


def run(code):
    subprocess.run(command(code), cwd=SITES, env=ENV, check=True)


def test(which="site"):
    if which == "engine":  # Pure calculations, no site needed.
        return subprocess.run([str(PYTHON), "-m", "unittest", "led_planning.tests.test_engine"], cwd=ROOT / "custom_apps/led_planning", env=ENV, check=True)
    run("import sys, unittest; result = unittest.main('led_planning.tests.test_site', argv=['test'], exit=False).result; frappe.db.rollback(); sys.exit(not result.wasSuccessful())")


def snapshot(action, name):
    config = json.loads((SITES / SITE / "site_config.json").read_text())
    host, port = database()
    path = RUNTIME / f"{Path(name).name}.sql"
    access = [f"--host={host}", f"--port={port}", f"--user={DATABASE}"]
    env = {**os.environ, "MYSQL_PWD": config["db_password"]}
    if action == "save":
        with path.open("wb") as out:
            subprocess.run(["mariadb-dump", *access, "--single-transaction", "--hex-blob", DATABASE], env=env, stdout=out, check=True)
        path.chmod(0o600)
    else:
        with path.open("rb") as source:
            subprocess.run(["mariadb", *access, DATABASE], env=env, stdin=source, check=True)
        run("frappe.clear_cache()")


if __name__ == "__main__":
    action, *rest = sys.argv[1:] or [""]
    actions = {"create": create, "reset": reset, "seed": seed, "start": start, "stop": stop, "serve": serve, "today": today, "run": run, "test": test, "assets": assets, "migrate": lambda: frappe_command("--site", SITE, "migrate"), "save": lambda n: snapshot("save", n), "restore": lambda n: snapshot("restore", n)}
    if action not in actions:
        raise SystemExit(__doc__)
    actions[action](*rest)
