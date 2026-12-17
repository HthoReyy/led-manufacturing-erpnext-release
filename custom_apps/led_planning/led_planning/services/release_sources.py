"""Bounded native-source admission. Disabled without a site-bound proof profile.

Locks exclude concurrent source changes for one transaction; they never reserve
physical stock. Candidate execution is private to the authorized isolated harness.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
import hashlib
import json
import time
from pathlib import Path

import frappe

TABLES = (
    "tabBOM",
    "tabBOM Explosion Item",
    "tabBOM Item",
    "tabBOM Operation",
    "tabBOM Secondary Item",
    "tabBin",
    "tabBlock Module",
    "tabCompany",
    "tabCompany Restriction",
    "tabCustom DocPerm",
    "tabCustom Field",
    "tabDefaultValue",
    "tabDelivery Note",
    "tabDelivery Note Item",
    "tabDocField",
    "tabDocPerm",
    "tabDocShare",
    "tabDocType",
    "tabDocType Action",
    "tabDocType Link",
    "tabDocType State",
    "tabGL Entry",
    "tabHas Role",
    "tabInventory Dimension",
    "tabItem",
    "tabItem Barcode",
    "tabItem Customer Detail",
    "tabItem Default",
    "tabItem Group",
    "tabItem Reorder",
    "tabItem Supplier",
    "tabItem Tax",
    "tabItem Variant Attribute",
    "tabItem Wise Tax Detail",
    "tabLED Forecast Version",
    "tabLED Historical Day Evidence",
    "tabLED Historical Demand Dataset",
    "tabLED MRP Run",
    "tabLED MTS Allocation",
    "tabLED Operational Release",
    "tabLED Replenishment Claim",
    "tabMaterial Request",
    "tabMaterial Request Item",
    "tabPacked Item",
    "tabPayment Schedule",
    "tabPermission Type",
    "tabPricing Rule Detail",
    "tabProduction Plan",
    "tabProperty Setter",
    "tabPurchase Order",
    "tabPurchase Order Item",
    "tabPurchase Receipt",
    "tabPurchase Receipt Item",
    "tabPutaway Rule",
    "tabRole",
    "tabRole Profile",
    "tabSales Invoice Item",
    "tabSales Order",
    "tabSales Order Item",
    "tabSales Taxes and Charges",
    "tabSales Team",
    "tabServer Script",
    "tabStock Entry",
    "tabStock Entry Detail",
    "tabStock Ledger Entry",
    "tabStock Reservation Entry",
    "tabUOM",
    "tabUOM Conversion Detail",
    "tabUser",
    "tabUser Permission",
    "tabUser Role Profile",
    "tabWarehouse",
    "tabWork Order",
    "tabWorkflow",
    "tabWorkflow Document State",
    "tabWorkflow Transition",
)
SINGLES_INDEX = "singles_doctype_field_index"
PROFILE = "bounded-source-fence-v1"
ROW_CAP = 20000
TOTAL_CAP = 100000
LOCK_SECONDS = 15
_current = ContextVar("led_operational_proof", default=None)
_candidate = ContextVar("led_candidate_profile", default=None)


class ReleaseUnavailable(frappe.ValidationError):
    pass


def unavailable(reason="Operational release is unavailable; review the validated site configuration."):
    raise ReleaseUnavailable(reason)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def manifest_digest():
    return digest({"tables": TABLES, "singles": SINGLES_INDEX, "row_cap": ROW_CAP,
                   "total_cap": TOTAL_CAP, "profile": PROFILE})


def source_digest():
    root = Path(__file__).resolve().parents[1]
    return digest({str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
                   for p in sorted(root.rglob("*")) if p.is_file()
                   and p.suffix in (".py", ".json", ".js")
                   and not {"tests", "research_data", "__pycache__"}.intersection(p.relative_to(root).parts)})


def hook_payload(value):
    """Frappe merged hooks have tuple keys; preserve both keys and list order."""
    from collections.abc import Mapping
    if isinstance(value, Mapping):
        pairs = [{"key": hook_payload(key), "value": hook_payload(child)} for key, child in value.items()]
        return {"mapping": sorted(pairs, key=lambda pair: canonical(pair["key"]))}
    if isinstance(value, tuple):
        return {"tuple": [hook_payload(child) for child in value]}
    if isinstance(value, list):
        return [hook_payload(child) for child in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if callable(value) and getattr(value, "__module__", None) and getattr(value, "__qualname__", None):
        return {"callable": value.__module__ + "." + value.__qualname__}
    unavailable("Native hooks contain an unsupported dependency.")


def runtime_digest():
    """Pin native implementation and effective hooks, not just version labels.

    A reviewed profile is intentionally site-specific. Additional installed apps
    need a new dependency review rather than inheriting this source manifest.
    This is preflight attestation, performed before acquiring business locks.
    """
    import importlib

    apps = sorted(frappe.get_installed_apps())
    if apps != ["erpnext", "frappe", "led_planning"]:
        unavailable()
    native = {}
    for app in ("frappe", "erpnext"):
        module = importlib.import_module(app)
        root = Path(module.__file__).resolve().parent
        native[app] = {"version": module.__version__, "files": {
            str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(root.rglob("*")) if path.is_file()
            and path.suffix in (".py", ".json", ".js")
            and not {"tests", "__pycache__", "node_modules"}.intersection(path.relative_to(root).parts)}}
    return digest({"apps": apps, "native": native, "hooks": hook_payload(frappe.get_hooks())})


def schema_digest(writer):
    return digest({
        "database_runtime": writer.sql("SELECT VERSION(),@@tx_isolation,@@sql_mode,@@innodb_autoinc_lock_mode,@@lower_case_table_names,@@innodb_page_size"),
        "columns": writer.sql("SELECT TABLE_NAME,COLUMN_NAME,COLUMN_TYPE,IS_NULLABLE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME,ORDINAL_POSITION"),
        "indexes": writer.sql("SELECT TABLE_NAME,INDEX_NAME,NON_UNIQUE,SEQ_IN_INDEX,COLUMN_NAME,SUB_PART,COLLATION,INDEX_TYPE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME,INDEX_NAME,SEQ_IN_INDEX"),
        "engines": writer.sql("SELECT TABLE_NAME,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME"),
    })


def profile():
    test = _candidate.get()
    if test is not None:
        from led_planning.tests.feature003_isolation import assert_isolated_site
        assert_isolated_site()
        return test
    config = frappe.conf.get("led_release_profile") or {}
    if (frappe.conf.get("led_release_enabled") is not True
            or config.get("site") != frappe.local.site
            or config.get("profile") != PROFILE
            or config.get("manifest_digest") != manifest_digest()
            or config.get("source_digest") != source_digest()
            or not config.get("runtime_digest")
            or config.get("runtime_digest") != runtime_digest()
            or not config.get("schema_digest") or not config.get("proof_reference")):
        unavailable()
    return config


@contextmanager
def candidate_profile():
    # No public flag can enter this scope; even import-level use requires the
    # private owner case and an independently verified disposable database.
    from led_planning.tests.feature003_isolation import assert_isolated_site
    assert_isolated_site()
    token = _candidate.set({"candidate": True, "profile": PROFILE})
    try:
        yield
    finally:
        _candidate.reset(token)


def current():
    return _current.get()


def require_creation():
    proof = current()
    if proof is None or proof.reader_open or frappe.local.db is not proof.writer:
        unavailable("New drafts require an active, validated operational release.")
    return proof


@dataclass
class Proof:
    company: str
    writer: object
    metrics: dict = field(default_factory=dict)
    reader: object = None
    reader_open: bool = False
    reader_used: bool = False
    stage: list = field(default_factory=list)
    prepared: dict = field(default_factory=dict)
    held: list = field(default_factory=list)
    cleanups_done: bool = False

    def release(self):
        if self.cleanups_done:
            return
        self.cleanups_done = True
        self.metrics["lock_hold_seconds"] = time.monotonic() - self.metrics["hold_started"]
        for name in reversed(self.held):
            self.writer.sql("SELECT RELEASE_LOCK(%s)", name)
        self.held.clear()
        frappe.local.led_release_used_transaction = False
        if hasattr(frappe.local, "led_replenishment_locks"):
            frappe.local.led_replenishment_locks.clear()


def _clean_writer(writer):
    # A detached fresh reader does not refresh native controllers' later RR reads.
    # Discard only a provably nonmutating preflight view before taking any locks.
    if (getattr(writer, "transaction_writes", 0)
            or getattr(frappe.local, "led_release_used_transaction", False)
            or getattr(frappe.local, "led_replenishment_locks", None)
            or any(getattr(getattr(writer, n, None), "_functions", ())
                   for n in ("before_commit", "after_commit", "before_rollback", "after_rollback"))):
        unavailable("Release must start in a fresh request without staged changes.")
    writer.rollback()  # No business changes, locks or callbacks exist here.
    writer.value_cache.clear()
    frappe.local.document_cache = {}


def fence(proof):
    writer = proof.writer
    settings = writer.sql("SELECT @@tx_isolation, VERSION()") [0]
    if str(settings[0]).upper() != "REPEATABLE-READ" or "MariaDB" not in str(settings[1]):
        unavailable()
    started = time.monotonic()
    budget_started = proof.metrics.get("hold_started", started)
    total = 0
    scans = []
    for table in sorted((*TABLES, "tabSingles")):
        remaining = LOCK_SECONDS - (time.monotonic() - budget_started)
        if remaining < 1:
            unavailable("Operational release lock budget exceeded; retry later.")
        meta = writer.sql("SELECT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s", table)
        if not meta or meta[0][0] != "InnoDB":
            unavailable()
        if table == "tabSingles":
            query = f"SELECT doctype,field FROM `tabSingles` FORCE INDEX (`{SINGLES_INDEX}`) ORDER BY doctype,field LIMIT {ROW_CAP + 1} FOR UPDATE"
        else:
            query = f"SELECT name FROM `{table}` FORCE INDEX(PRIMARY) ORDER BY name LIMIT {ROW_CAP + 1} FOR UPDATE"
        writer.sql("SET SESSION innodb_lock_wait_timeout=%s", int(remaining))
        rows = writer.sql(query)
        if time.monotonic() - budget_started >= LOCK_SECONDS:
            unavailable("Operational release lock budget exceeded; retry later.")
        if len(rows) > ROW_CAP:
            unavailable()
        total += len(rows)
        if total > TOTAL_CAP:
            unavailable()
        scans.append({"table": table, "rows": len(rows)})
    proof.metrics.update(rows_scanned=total, scans=scans, fence_acquisition_seconds=time.monotonic()-started)
    proof.metrics["aggregate_acquisition_seconds"] = time.monotonic() - budget_started


def refresh_authorization():
    """Native role/meta caches must reflect the now-fenced database state."""
    frappe.clear_cache(user=frappe.session.user)
    for table in TABLES:
        frappe.clear_cache(doctype=table[3:])
    frappe.local.role_permissions = {}
    frappe.local.user_perms = None


@contextmanager
def boundary(company, *, lock_keys=()):
    if current() is not None:
        unavailable("Nested operational release is not supported.")
    conf = profile()
    lock_keys = tuple(sorted(set(lock_keys)))
    if len(lock_keys) > ROW_CAP or any(
            not isinstance(key, str) or len(key) != 64 or any(c not in "0123456789abcdef" for c in key)
            for key in lock_keys):
        unavailable("Operational lock identity exceeds the validated profile.")
    writer = frappe.local.db
    _clean_writer(writer)
    proof = Proof(company, writer)
    proof.prepared["lock_keys"] = lock_keys
    proof.metrics["hold_started"] = time.monotonic()
    proof.metrics["request_started"] = proof.metrics["hold_started"]
    token = _current.set(proof)
    try:
        name = "led-release:" + hashlib.sha256(company.encode()).hexdigest()[:48]
        if writer.sql("SELECT GET_LOCK(%s,%s)", (name, LOCK_SECONDS))[0][0] != 1:
            unavailable("Operational release is busy; retry later.")
        proof.held.append(name)
        writer.after_commit.add(proof.release)
        writer.after_rollback.add(proof.release)
        # Existing company purchase workflow lock must belong to original writer.
        from led_planning.services.replenishment import _hash, _lock_obligation
        def remaining_budget():
            remaining = LOCK_SECONDS - (time.monotonic()-proof.metrics["hold_started"])
            if remaining <= 0:
                unavailable("Operational release lock budget exceeded; retry later.")
            return remaining
        _lock_obligation(_hash({"purchase_workflow": company}), timeout=remaining_budget())
        for key in lock_keys:
            _lock_obligation(key, timeout=remaining_budget())
        proof.metrics["named_lock_acquisition_seconds"] = time.monotonic()-proof.metrics["hold_started"]
        old_timeout = writer.sql("SELECT @@innodb_lock_wait_timeout")[0][0]
        writer.sql("SET SESSION innodb_lock_wait_timeout=%s", LOCK_SECONDS)
        try:
            fence(proof)
        finally:
            writer.sql("SET SESSION innodb_lock_wait_timeout=%s", old_timeout)
        if not conf.get("candidate"):
            actual = schema_digest(writer)
            if actual != conf.get("schema_digest"):
                unavailable()
        refresh_authorization()
        yield proof
        proof.metrics["release_body_seconds"] = time.monotonic()-proof.metrics["request_started"]
        # Locks persist beyond this context until the outer transaction finishes.
        frappe.local.led_release_used_transaction = True
    except BaseException:
        writer.rollback()
        proof.release()
        raise
    finally:
        _current.reset(token)


@contextmanager
def fresh_reader(proof):
    if proof.reader_open or proof.reader_used or frappe.local.db is not proof.writer:
        unavailable("Nested proof readers are not supported.")
    proof.reader_used = True
    frappe.connect(set_admin_as_user=False)
    reader = frappe.local.db
    proof.reader = reader
    proof.reader_open = True
    try:
        reader.begin(read_only=True)
        yield
    finally:
        reader.close()
        frappe.local.db = proof.writer
        proof.reader_open = False
        proof.reader = None


def reader_memo(namespace):
    """Positive source checks may be reused only in this immutable reader."""
    proof = current()
    if proof is None or not proof.reader_open or frappe.local.db is not proof.reader:
        return None
    return proof.prepared.setdefault(namespace, {})


def order_visibility(company, user):
    """Allow the original writer to reuse only fenced historical order reads.

    This set is populated on the single read-only connection. No supported
    release action writes certified orders, their Items, Warehouses or grants.
    The writer can only consult the set after successful source comparison.
    Never cache role, MR, Claim, Run, or current stock/supply decisions here.
    """
    proof = current()
    if not proof or proof.cleanups_done or company != proof.company:
        return None
    actor = frappe.session.user
    if (user or actor) != actor:
        return None
    key = ("historical_order_visibility", company, actor)
    if proof.reader_open and frappe.local.db is proof.reader:
        return proof.prepared.setdefault(key, {})
    if (not proof.reader_open and proof.reader_used and frappe.local.db is proof.writer
            and proof.prepared.get("verified_actor") == actor):
        from types import MappingProxyType
        return MappingProxyType(proof.prepared.get(key, {}))
    return None
