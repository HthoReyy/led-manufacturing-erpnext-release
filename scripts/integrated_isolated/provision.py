"""Create the one isolated site for the journey of Features 001-009, or save and restore its database.

Usage: provision.py check | create            (creates nothing when one precondition fails)
       provision.py start                     (starts the Redis of this site; stop it with the pid in redis.pid)
       provision.py assets                    (copies the Desk files again, after a change of the stylesheet)
       provision.py save NAME | restore NAME  (database, demo.json and users.json of this site only)

The base is the `masters` snapshot of the accepted 006-008 site: masters and settled history, no Work Order. It is only
read. Building, the account boundary and the protected configurations are the accepted Feature 009 procedure.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys

SCRIPTS = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(f"isolated_{name}", SCRIPTS / "feature009_isolated" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


p, snapshot = load("provision"), load("snapshot")
p.SNAPSHOT, p.SNAPSHOT_SHA = p.BEFORE / "snapshots/masters.sql", "ee6f463ff4ed0736cdee806376809f797f5d713a15e44ee91d901bc8067e11f2"
p.RUNTIME = snapshot.RUNTIME = p.BENCH / "verification/int009-runtime-20261221"
p.SITE, p.DATABASE = snapshot.SITE, snapshot.DATABASE = "led-int009-demo.localhost", "led_int009_demo_20261221"
p.REFERENCE = "Integration of Features 001-009, owner instruction of 2026-12-20"
p.REDIS_PORT, p.WEB_PORT = 16510, 18510
PRIVATE = ("demo.json", "users.json")


def assets():
    """The built Desk files of the Bench, copied; only the link of this application points to this worktree."""
    target = p.RUNTIME / "sites/assets"
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(p.BENCH / "sites/assets", target, symlinks=True)
    (target / "led_planning").unlink()
    (target / "led_planning").symlink_to(p.APP / "led_planning/public")
    # Built files are not in Git, and the map of the Bench still names an older stylesheet. This one is plain CSS.
    style, name = p.APP / "led_planning/public/led_planning.bundle.css", "led_planning.bundle.css"
    built = f"dist/css/led_planning.bundle.{p.sha(style)[:8].upper()}.css"
    (p.APP / "led_planning/public/dist/css").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(style, p.APP / "led_planning/public" / built)
    table = json.loads((target / "assets.json").read_text())
    (target / "assets.json").write_text(json.dumps({**table, name: f"/assets/led_planning/{built}"}, indent=2))


def start():
    """Start the Redis of this site again, for example after a restart of the container. It listens on the loopback address only."""
    subprocess.run([str(p.REDIS), "--bind", "127.0.0.1", "--port", str(p.REDIS_PORT), "--save", "", "--appendonly", "no", "--daemonize", "yes",
                    "--pidfile", str(p.RUNTIME / "redis.pid"), "--logfile", str(p.RUNTIME / "logs/redis.log")], check=True)


def create(source):
    result = p.create(source)
    assets()
    path = p.RUNTIME / "sites" / p.SITE / "site_config.json"
    # The reused suites of 006-008 ask for their own admission flag as well.
    p.private(path, {**json.loads(path.read_text()), "feature006_isolated_test": True})
    return result


def keep(action, name):
    """The snapshot and the two private files belong together; their digests prove a restore."""
    folder = p.RUNTIME / "snapshots"
    if action == "save":
        snapshot.main("save", name)
        for file in PRIVATE:
            shutil.copy2(p.RUNTIME / file, folder / f"{name}-{file}")
        digests = {f: p.sha(folder / f) for f in (f"{name}.sql", *(f"{name}-{x}" for x in PRIVATE))}
        p.private(folder / f"{name}.sha256.json", digests)
        return
    for file, digest in json.loads((folder / f"{name}.sha256.json").read_text()).items():
        assert hashlib.sha256((folder / file).read_bytes()).hexdigest() == digest, f"Damaged snapshot: {file}"
    snapshot.main("restore", name)
    for file in PRIVATE:
        shutil.copy2(folder / f"{name}-{file}", p.RUNTIME / file)


def main():
    action = sys.argv[1]
    if action in ("assets", "start"):
        return {"assets": assets, "start": start}[action]()
    if action in ("save", "restore"):
        return keep(action, sys.argv[2])
    assert action in ("check", "create"), __doc__
    source = json.loads(p.SOURCE.read_text())
    facts = p.check(source)
    # The branch of the accepted Feature 009 is not required here, only its accepted commit.
    facts["application_is_new_worktree"] = p.APP.is_dir() and subprocess.run(
        ["git", "-C", str(p.WORKTREE), "merge-base", "--is-ancestor", "a7052da", "HEAD"]).returncode == 0
    print(json.dumps(facts, indent=1))
    if not all(facts.values()):
        raise SystemExit("A precondition failed. Nothing was created.")
    if action == "create":
        print(json.dumps(create(source), indent=1))


if __name__ == "__main__":
    main()
