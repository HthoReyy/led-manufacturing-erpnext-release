"""Owner-authorized disposable-site admission, before any Feature 003 test write.

This is a test harness guard, never an operational authorization flag. Secrets
remain in the site's private case; callers receive only identity evidence.
"""
from pathlib import Path
import json

import frappe

SITE = "led-f003-test.localhost"
OWNER_REFERENCE = "d7e92e95-1782-4966-a988-1c81ec63a21f"


REPLAY_OWNER = "d272f54e-b511-498e-81d3-64691c6e4e7d"
REPLAYS = {f"led-f003-{label}.localhost": f"led_f003_{label}_20261216"
           for label in ("replay", "compete", "writers", "faults", "compete2", "repeat")}


REPLAYS.update({f"led-f003-{label}.localhost": f"led_f003_{label}_20261217"
                for label in ("write17", "mt17", "mm17", "fault17", "chain17", "extra17", "race17", "one17", "two17")})


def assert_isolated_site():
    def reject():
        raise RuntimeError("Feature 003 requires the explicitly authorized isolated test site and private identity case.")

    site = getattr(frappe.local, "site", None)
    owner = OWNER_REFERENCE if site == SITE else REPLAY_OWNER
    if site != SITE and site not in REPLAYS:
        reject()
    site_path = Path(frappe.get_site_path()).resolve()
    sites_path = site_path.parent
    case_path = site_path / "private" / "feature003-authorization.json"
    try:
        case = json.loads(case_path.read_text())
        config = json.loads((site_path / "site_config.json").read_text())
    except (OSError, ValueError, TypeError):
        reject()
    if (case.get("site") != site or case.get("owner_reference") != owner
            or config.get("feature003_owner_authorization") != owner
            or site_path.name != site
            or (site in REPLAYS and config.get("db_name") != REPLAYS[site])
            or not case.get("database_absent_before") or not case.get("site_absent_before")
            or case.get("database") != config.get("db_name")
            or case.get("db_host") != config.get("db_host")
            or not config.get("feature003_isolated_test")
            or not config.get("pause_scheduler") or not config.get("mute_emails")
            or config.get("led_release_enabled") is not False):
        reject()
    database = config["db_name"]
    for other in sites_path.glob("*/site_config.json"):
        if other.parent.resolve() == site_path:
            continue
        try:
            other_config = json.loads(other.read_text())
            if other_config.get("db_name") == database or any(
                    config.get(k) in {other_config.get(r) for r in ("redis_cache", "redis_queue", "redis_socketio")}
                    for k in ("redis_cache", "redis_queue", "redis_socketio")):
                reject()
        except (OSError, ValueError, TypeError):
            reject()
    import led_planning
    actual_source = Path(led_planning.__file__).resolve().parent.parent
    if actual_source != Path(case.get("application_source", "")).resolve():
        reject()
    if any(not config.get(key) or config.get(key) != case.get(key) or frappe.conf.get(key) != config[key] for key in ("redis_cache", "redis_queue", "redis_socketio")):
        reject()
    # Connect is read-only admission here; no native/fixture write precedes it.
    rows = frappe.db.sql("SELECT DATABASE()")
    if not rows or rows[0][0] != database:
        reject()
    installed = set(frappe.get_installed_apps())
    if not {"frappe", "erpnext", "led_planning"}.issubset(installed):
        reject()
    return {"site": site, "database": database, "db_host": config["db_host"],
            "application_source": str(actual_source), "owner_reference": owner,
            "notifications_disabled": True, "scheduler_disabled": True,
            "main_database_distinct": True, "private_case": str(case_path)}
