"""Company-scoped operational authority, never a physical stock allocation."""
from contextlib import contextmanager
from contextvars import ContextVar
from decimal import Decimal
import json

import frappe
from frappe.core.doctype.user_permission.user_permission import get_user_permissions
from led_planning.engine.material_planning import PURPOSE
from led_planning.services import release_sources as sources

DOCTYPE = "LED Operational Release"
REVIEWERS = ("System Manager", "Manufacturing Manager", "LED Production Manager")
ISSUERS = (*REVIEWERS, "LED Production Planner")
_intent = ContextVar("led_release_write_intent", default=None)
_validation = ContextVar("led_release_validation_run", default=None)


def fail(message):
    frappe.throw("Needs Review: " + message)


def decoded(value, default):
    if value in (None, ""):
        return default
    parsed = json.loads(value) if isinstance(value, str) else value
    if not isinstance(parsed, type(default)):
        fail("Stored release evidence is invalid.")
    return parsed


def normalized(value):
    if isinstance(value, dict):
        return {k: normalized(v) for k, v in sorted(value.items())}
    if isinstance(value, (tuple, list)):
        return sorted((normalized(v) for v in value), key=sources.canonical)
    return str(value) if isinstance(value, Decimal) else value


def material_digest(snapshot):
    return sources.digest(normalized(snapshot))


def obligation_key(company, rec, warehouse):
    return sources.digest({"company": company, "action": rec["action"], "item": rec["item"],
        "warehouse": warehouse, "date": rec["date"], "release_date": rec.get("release_date"),
        "demand": rec.get("demand_id", "")})


def admitted_reader(company=None):
    proof = sources.current()
    run = _validation.get()
    return bool(proof and proof.reader_open and run and
                (company is None or company == run.company == proof.company))


def planner_projection():
    """Reproduce the saved Planner calculation while retaining the real actor."""
    run = _validation.get()
    return bool(admitted_reader() and "lineage_digest" in decoded(run.snapshot_json, {}))


def authorize(run, *, reviewer=False, creating=False):
    frappe.only_for(REVIEWERS if reviewer else ISSUERS)
    run.check_permission("write")
    frappe.has_permission("Company", ptype="read", doc=run.company, throw=True)
    if frappe.session.user != "Administrator" and any(get_user_permissions(frappe.session.user).values()):
        frappe.throw("Operational release requires complete authorized planning scope.", frappe.PermissionError)
    snap = decoded(run.snapshot_json, {})
    if run.mode != "ERPNext" or run.status != "Calculated" or run.is_invalid:
        fail("Select a valid calculated ERPNext run.")
    warehouses = snap.get("warehouses")
    if (not isinstance(warehouses, list) or not warehouses or len(warehouses) > 100
            or any(not isinstance(w, str) or not w for w in warehouses)
            or len(set(warehouses)) != len(warehouses)):
        fail("Planning warehouse scope is invalid.")
    for warehouse in warehouses:
        frappe.has_permission("Warehouse", ptype="read", doc=warehouse, throw=True)
        wh = frappe.db.get_value("Warehouse", warehouse, ["company", "is_group", "disabled"], as_dict=True)
        if not wh or wh.company != run.company or wh.is_group or wh.disabled:
            fail("Planning warehouse scope changed.")
    if creating:
        frappe.has_permission("Material Request", ptype="create", throw=True)
    return snap


def supported(run, snap):
    inputs = decoded(run.input_json, {})
    if (snap.get("purpose") != PURPOSE and not (snap.get("mts") and inputs.get("mts"))):
        fail("This planning mode is available for what-if analysis only.")
    if str(run.as_of_date) != frappe.utils.nowdate():
        fail("Planning date changed; recalculate and renew review.")
    roots = snap.get("material_planning", {}).get("items") if snap.get("purpose") == PURPOSE else [
        row.get("item") for row in snap.get("mts", {}).get("items", [])]
    if roots is not None and (not roots or len(roots) > 3 or len(set(roots)) != len(roots)):
        fail("Operational release supports one to three distinct forecast root items.")


def _snapshot(run):
    inputs = decoded(run.input_json, {})
    saved = decoded(run.snapshot_json, {})
    token = _validation.set(run)
    try:
        if saved.get("purpose") == PURPOSE:
            from led_planning.adapters import material_planning
            snap = material_planning.snapshot(run.company, str(run.as_of_date), inputs)
        else:
            from led_planning.adapters import mts
            snap = mts.snapshot(run.company, str(run.as_of_date), int(run.horizon_days), inputs)
            if "lineage_digest" in saved and "lineage_digest" not in snap:
                mts._publish_planner_evidence(snap)
        return snap
    finally:
        _validation.reset(token)


def _fresh(run, proof, *, reviewer=False, creating=False):
    # A previous request may have issued a different row while we waited.
    # Read its review and manifest together from the fenced writer.
    run.reload()
    entries = _controlled_outputs(run)
    with sources.fresh_reader(proof):
        # Re-load documents after fences; never substitute preflight caches.
        fresh_run = frappe.get_doc("LED MRP Run", run.name)
        if fresh_run.company != proof.company or _lock_keys(fresh_run) != proof.prepared.get("lock_keys"):
            fail("Planning identity or operational lock scope changed.")
        if frappe.session.user != "Administrator" and not frappe.db.get_value("User", frappe.session.user, "enabled"):
            frappe.throw("Operational release requires an enabled user.", frappe.PermissionError)
        saved = authorize(fresh_run, reviewer=reviewer, creating=creating)
        supported(fresh_run, saved)
        from led_planning.services.release_normalization import controlled_outputs
        with controlled_outputs(proof, entries):
            fresh = _snapshot(fresh_run)
        if material_digest(saved) != material_digest(fresh):
            fail("Demand, stock, BOM, supply, reservation, allocation or coverage changed; replan and renew review.")
    proof.prepared["verified_actor"] = frappe.session.user
    run.reload()
    return fresh


def _lock_keys(run):
    """Server-derived whole-run stock/obligation locks, before source fencing."""
    from led_planning.services.replenishment import allocation_scope, base_identity
    saved = frappe.get_doc("LED MRP Run", run.name)
    snapshot = decoded(saved.snapshot_json, {})
    warehouse = (snapshot.get("material_planning", {}).get("purchase_warehouse")
                 if snapshot.get("purpose") == PURPOSE else snapshot.get("mts", {}).get("fg_warehouse"))
    if not warehouse or saved.company != run.company:
        fail("Planning lock scope changed.")
    keys = set()
    for item in snapshot.get("boms", {}):
        for source_warehouse in snapshot.get("warehouses", []):
            keys.add(allocation_scope(saved.company, item, source_warehouse))
    for rec in decoded(saved.result_json, {}).get("recommendations", []):
        keys.add(allocation_scope(saved.company, rec["item"], warehouse))
        keys.add(base_identity(saved.company, rec, warehouse))
    return tuple(sorted(keys))


def _controlled_outputs(run):
    """Admit only exact unchanged Drafts from this run's current revision."""
    if not frappe.db.table_exists(DOCTYPE) or not frappe.db.exists(DOCTYPE, run.company):
        return []
    domain = _domain(run.company)
    if domain.state != "Active" or domain.active_run != run.name:
        return []
    entries = decoded(domain.issued_manifest_json, [])
    reviews = decoded(run.review_json, {})
    recs = decoded(run.result_json, {}).get("recommendations", [])
    keys, claims, requests = set(), set(), set()
    for entry in entries:
        index = entry.get("recommendation_index")
        if type(index) is not int or not 0 <= index < len(recs):
            fail("Recorded release obligation changed.")
        claim = frappe.get_doc("LED Replenishment Claim", entry["claim"])
        frappe.has_permission("LED Replenishment Claim", ptype="read", doc=claim.name, throw=True)
        key = obligation_key(run.company, recs[index], claim.warehouse)
        review = reviews.get(str(index), {})
        if (entry.get("obligation_key") != key or key in keys or claim.name in claims
                or entry.get("material_request") in requests
                or review.get("status") != "Approved" or review.get("release_revision") != int(domain.revision)
                or review.get("decision_digest") != domain.decision_digest or review.get("obligation_key") != key
                or review.get("draft") != entry.get("material_request")
                or Decimal(str(entry["stock_qty"])) != Decimal(str(recs[index]["qty"]))):
            fail("Controlled release coverage no longer matches its review.")
        _inspect(run, [index], claim.warehouse)
        native = frappe.get_doc("Material Request", entry["material_request"])
        if (native.items[0].name != entry.get("material_request_item")
                or native.items[0].stock_uom != entry.get("stock_uom")):
            fail("Recorded native child or stock unit changed.")
        if frappe.get_all("LED MTS Allocation", filters={"state": "Active"}, limit=1,
                or_filters={"source_claim": claim.name, "source_name": native.name,
                            "source_row": native.items[0].name}, pluck="name"):
            fail("Controlled output has allocation lifecycle changes; replan and review.")
        keys.add(key); claims.add(claim.name); requests.add(native.name)
    return entries


def _domain(company):
    if not frappe.db.table_exists(DOCTYPE):
        sources.unavailable("Operational release schema is not installed.")
    if frappe.db.exists(DOCTYPE, company):
        return frappe.get_doc(DOCTYPE, company)
    return frappe.get_doc({"doctype": DOCTYPE, "company": company, "revision": 0,
        "state": "Inactive", "issued_manifest_json": "[]", "history_json": "[]"})


@contextmanager
def write_intent(doc):
    token = _intent.set((doc, frappe.session.user))
    try:
        yield
    finally:
        _intent.reset(token)


def validate_control(doc):
    if _intent.get() != (doc, frappe.session.user) or sources.current() is None:
        frappe.throw("Release authority is service-managed.", frappe.PermissionError)
    if (not doc.company or int(doc.revision or 0) < 0 or int(doc.revision or 0) > 2147483647
            or doc.state not in ("Inactive", "Active")):
        fail("Invalid operational authority.")
    if doc.state == "Active" and (not doc.active_run or not doc.decision_digest or not doc.activated_by or not doc.activated_at):
        fail("Activation evidence is incomplete.")
    if len(decoded(doc.history_json, [])) > 1000 or len(decoded(doc.issued_manifest_json, [])) > 2000:
        fail("Release evidence capacity reached.")


def _save(doc):
    with write_intent(doc):
        if doc.is_new():
            doc.insert(ignore_permissions=True)  # only authority, after scoped reviewer checks
        else:
            doc.save(ignore_permissions=True)


def _all_issued(domain):
    entries = list(decoded(domain.issued_manifest_json, []))
    for event in decoded(getattr(domain, "history_json", None), []):
        entries.extend(event.get("previous_issued", []))
        if len(entries) > sources.ROW_CAP:
            sources.unavailable("Operational history exceeds the validated source capacity.")
    unique = {}
    for entry in entries:
        identity = entry["claim"], entry["material_request"], entry.get("material_request_item")
        if identity in unique and unique[identity] != entry:
            fail("Historical operational ownership is ambiguous.")
        unique[identity] = entry
    return list(unique.values())


def _terminal(domain, snapshot):
    permitted_sources = set()
    def require_source_read(kind, name):
        if (kind, name) not in permitted_sources:
            frappe.has_permission(kind, ptype="read", doc=name, throw=True)
            permitted_sources.add((kind, name))
    from led_planning.adapters.purchase_lineage import reconcile_purchase_request
    from led_planning.adapters.mts_lineage import reconcile_settled_claim
    evidence = []
    for entry in _all_issued(domain):
        require_source_read("Material Request", entry["material_request"])
        claim = frappe.get_doc("LED Replenishment Claim", entry["claim"])
        if (claim.company != domain.company or claim.native_name != entry["material_request"]
                or Decimal(str(claim.covered_qty)) != Decimal(entry["stock_qty"])):
            fail("Prior native obligation ownership changed.")
        if claim.action == "Manufacture":
            trace = reconcile_settled_claim(claim, authorize_source=require_source_read)
        else:
            trace = reconcile_purchase_request(claim.native_name, domain.company, snapshot, set(),
                authorize_source=require_source_read, material_pool=True)
            if Decimal(str(trace.get("unconverted", "0"))) or Decimal(str(trace.get("outstanding", "0"))) or any(
                    Decimal(str(o.get("outstanding", "0"))) for o in trace.get("orders", [])):
                fail("A previous purchase obligation remains open.")
        if (not entry.get("material_request_item") or trace.get("request_item") != entry["material_request_item"]
                or trace.get("claim") != claim.name
                or frappe.get_all("LED MTS Allocation", filters={"state": "Active"},
                    or_filters={"source_claim": claim.name, "source_name": claim.native_name,
                                "source_row": entry["material_request_item"]}, pluck="name", limit=1)):
            fail("Prior native child or allocation remains unresolved.")
        evidence.append({"claim": claim.name, "native": claim.native_name, "proof": sources.digest(trace)})
    return evidence


def status(company):
    frappe.has_permission("Company", ptype="read", doc=company, throw=True)
    available = False
    try:
        sources.profile()
        available = True
    except sources.ReleaseUnavailable:
        pass
    if not frappe.db.table_exists(DOCTYPE) or not frappe.db.exists(DOCTYPE, company):
        return {"state": "Inactive", "revision": 0, "active_run": None, "available": available}
    doc = frappe.get_doc(DOCTYPE, company)
    if doc.active_run:
        frappe.has_permission("LED MRP Run", ptype="read", doc=doc.active_run, throw=True)
    return {"state": doc.state, "revision": int(doc.revision), "active_run": doc.active_run, "available": available}


def activate(run_name, expected_revision, expected_modified=None):
    run = frappe.get_doc("LED MRP Run", run_name)
    saved = authorize(run, reviewer=True)
    supported(run, saved)
    with sources.boundary(run.company, lock_keys=_lock_keys(run)) as proof:
        fresh = _fresh(run, proof, reviewer=True)
        domain = _domain(run.company)
        if int(expected_revision) != int(domain.revision or 0):
            fail("Operational revision changed; reload before selecting a plan.")
        if expected_modified is not None and str(run.modified) != str(expected_modified):
            fail("Planning run changed; reload before activation.")
        dg = material_digest(fresh)
        if domain.active_run == run.name and domain.decision_digest == dg:
            return {"state": "Active", "revision": int(domain.revision), "active_run": run.name, "existing": True}
        conservation = _terminal(domain, fresh)
        # Initial activation also denies unmanaged open native requests in this Company.
        owned = {e["material_request"] for e in _all_issued(domain)}
        for name in frappe.get_all("Material Request", filters={"company": run.company, "docstatus": ["<", 2]}, pluck="name"):
            mr = frappe.get_doc("Material Request", name)
            if name not in owned:
                fail("An unmanaged request requires review before activation.")
        history = decoded(domain.history_json, [])
        history.append({"previous_run": domain.active_run, "previous_revision": int(domain.revision or 0),
            "run": run.name, "revision": int(domain.revision or 0)+1, "actor": frappe.session.user,
            "at": str(frappe.utils.now_datetime()), "conservation": conservation,
            "previous_issued": decoded(domain.issued_manifest_json, [])})
        domain.update({"active_run": run.name, "revision": int(domain.revision or 0)+1, "state": "Active",
            "decision_digest": dg, "scope_json": sources.canonical({"schema": 1,
                "mode": "Material Planning" if fresh.get("purpose") == PURPOSE else "MTS",
                "root_items": sorted(fresh["material_planning"]["items"] if fresh.get("purpose") == PURPOSE
                    else [row["item"] for row in fresh["mts"]["items"]]),
                "warehouses": sorted(fresh["warehouses"]), "profile": sources.PROFILE,
                "demand_digest": sources.digest(normalized(fresh.get("demands", [])))}),
            "issued_manifest_json": "[]", "history_json": sources.canonical(history),
            "activated_by": frappe.session.user, "activated_at": frappe.utils.now_datetime()})
        _save(domain)
        return {"state": domain.state, "revision": int(domain.revision), "active_run": run.name, "existing": False}


def _active(run, expected_revision):
    domain = _domain(run.company)
    if (domain.state != "Active" or domain.active_run != run.name
            or expected_revision is None or int(expected_revision) != int(domain.revision)):
        fail("This run has no current operational authority.")
    return domain


def review(run, indexes, decision, expected_revision, legacy):
    run.reload()
    authorize(run, reviewer=True)
    with sources.boundary(run.company, lock_keys=_lock_keys(run)) as proof:
        fresh = _fresh(run, proof, reviewer=True)
        domain = _active(run, expected_revision)
        if material_digest(fresh) != domain.decision_digest:
            fail("Operational source changed; replan and renew review.")
        result = legacy()
        reviews = decoded(run.review_json, {})
        recs = decoded(run.result_json, {}).get("recommendations", [])
        snap = decoded(run.snapshot_json, {})
        for index in indexes:
            rec = recs[index]
            warehouse = snap["material_planning"]["purchase_warehouse"] if snap.get("purpose") == PURPOSE else snap["mts"]["fg_warehouse"]
            reviews[str(index)].update(release_revision=int(domain.revision), decision_digest=domain.decision_digest,
                                      obligation_key=obligation_key(run.company, rec, warehouse))
        run.review_json = frappe.as_json(reviews)
        run._save_internal()
        return result


def _indexes(indexes):
    indexes = decoded(indexes, []) if isinstance(indexes, str) else indexes
    if (not isinstance(indexes, list) or not 1 <= len(indexes) <= 50
            or any(type(n) is not int or n < 0 for n in indexes) or len(set(indexes)) != len(indexes)):
        fail("Select 1–50 distinct recommendation rows.")
    return sorted(indexes)


def _recorded_child(run, review, rec, index, claim):
    """A bound review can never downgrade to legacy inspection."""
    bound = any(field in review for field in ("release_revision", "decision_digest", "obligation_key"))
    matches = []
    if frappe.db.table_exists(DOCTYPE) and frappe.db.exists(DOCTYPE, run.company):
        authority = frappe.get_doc(DOCTYPE, run.company)
        epochs = [(getattr(authority, "revision", None), getattr(authority, "active_run", None),
                   decoded(authority.issued_manifest_json, []))]
        for event in decoded(authority.history_json, []):
            epochs.append((event.get("previous_revision"), event.get("previous_run"), event.get("previous_issued", [])))
        matches = [(revision, name, entry) for revision, name, entries in epochs for entry in entries
                   if entry.get("claim") == claim.name or entry.get("material_request") == claim.native_name]
    if not bound and not matches:
        return None
    if len(matches) != 1:
        fail("Recorded native child ownership is ambiguous.")
    revision, name, entry = matches[0]
    child = entry.get("material_request_item")
    if not child or entry.get("claim") != claim.name or entry.get("material_request") != claim.native_name:
        fail("Recorded native child ownership differs from the approved draft.")
    if bound or revision is not None:
        key = obligation_key(run.company, rec, claim.warehouse)
        if (name != run.name or revision != review.get("release_revision") or not review.get("decision_digest")
                or (revision == authority.revision and authority.decision_digest != review["decision_digest"])
                or review.get("obligation_key") != key or entry.get("obligation_key") != key
                or entry.get("recommendation_index") != index
                or Decimal(str(entry["stock_qty"])) != Decimal(str(rec["qty"]))
                or entry.get("stock_uom") != frappe.db.get_value("Material Request Item", child, "stock_uom")):
            fail("Recorded operational review or native ownership changed.")
    return child


def _inspect(run, indexes, warehouse):
    from led_planning.services.replenishment import _native_is_live
    reviews = decoded(run.review_json, {})
    recs = decoded(run.result_json, {}).get("recommendations", [])
    result = []
    for index in indexes:
        if index >= len(recs):
            fail("Recommendation identity changed.")
        rec = recs[index]
        review = reviews.get(str(index), {})
        if not review.get("draft"):
            return None
        frappe.has_permission("Material Request", ptype="read", doc=review["draft"], throw=True)
        if review.get("status") != "Approved":
            fail("Existing draft has no matching approved review evidence.")
        # Prove uniqueness in both directions. Filtering by draft here would
        # hide a second active owner pointing at a different native document.
        claims = frappe.get_all("LED Replenishment Claim", filters={"source_run": run.name,
            "recommendation_index": index, "state": "Active"}, pluck="name", limit=2)
        if len(claims) != 1:
            fail("Existing native ownership is ambiguous.")
        frappe.has_permission("LED Replenishment Claim", ptype="read", doc=claims[0], throw=True)
        owners = frappe.get_all("LED Replenishment Claim", filters={"native_doctype": "Material Request",
            "native_name": review["draft"], "state": "Active"}, pluck="name")
        if owners != claims:
            fail("Existing native ownership is ambiguous.")
        claim = frappe.get_doc("LED Replenishment Claim", claims[0])
        frappe.has_permission("Item", ptype="read", doc=rec["item"], throw=True)
        frappe.has_permission("Warehouse", ptype="read", doc=claim.warehouse, throw=True)
        if (claim.native_name != review["draft"] or claim.company != run.company or claim.item_code != rec["item"] or claim.action != rec["action"]
                or claim.demand_id != rec.get("demand_id", "") or str(claim.requirement_date) != str(rec["date"])
                or Decimal(str(claim.covered_qty)) != Decimal(str(rec["qty"]))
                or (warehouse and claim.warehouse != warehouse)):
            fail("Existing draft no longer covers the reviewed obligation.")
        expected_child = _recorded_child(run, review, rec, index, claim)
        _native_is_live(claim, expected_child=expected_child)
        result.append({"doctype": "Material Request", "name": claim.native_name, "existing": True,
                       "coverage": [{"doctype": "Material Request", "name": claim.native_name, "qty": claim.covered_qty}]})
    return result


def issue(run, indexes, warehouse=None, expected_revision=None):
    indexes = _indexes(indexes)
    # run_doc_method may construct a document from client JSON. Read-only retry
    # authorization must use persisted scope just as the creating proof does.
    run.reload()
    saved = authorize(run)
    if expected_revision is not None:
        reviews = decoded(run.review_json, {})
        for index in indexes:
            binding = reviews.get(str(index), {})
            if binding.get("draft") and binding.get("release_revision") != int(expected_revision):
                fail("Existing draft belongs to a different reviewed release revision.")
    existing = _inspect(run, indexes, warehouse)
    if existing is not None:
        return existing
    authorize(run, creating=True)
    supported(run, saved)
    with sources.boundary(run.company, lock_keys=_lock_keys(run)) as proof:
        fresh = _fresh(run, proof, creating=True)
        domain = _active(run, expected_revision)
        if material_digest(fresh) != domain.decision_digest:
            fail("Current operational need changed; replan and renew review.")
        recs = decoded(run.result_json, {}).get("recommendations", [])
        reviews = decoded(run.review_json, {})
        manifest = decoded(domain.issued_manifest_json, [])
        outputs = []
        batch_key = sources.digest({"company": run.company, "revision": domain.revision, "indexes": indexes,
                                    "decision_digest": domain.decision_digest})
        for index in indexes:
            if index >= len(recs):
                fail("Recommendation identity changed.")
            rec = recs[index]
            if reviews.get(str(index), {}).get("draft"):
                outputs.extend(_inspect(run, [index], warehouse))
                continue
            wh = fresh["material_planning"]["purchase_warehouse"] if fresh.get("purpose") == PURPOSE else warehouse
            if not wh or wh not in fresh["warehouses"] or rec["action"] not in ("Purchase", "Manufacture"):
                fail("Recommendation action or warehouse is unsupported.")
            if fresh.get("purpose") == PURPOSE and rec["action"] != "Purchase":
                fail("Material Planning releases purchases only.")
            review = reviews.get(str(index), {})
            key = obligation_key(run.company, rec, wh)
            if any(entry.get("obligation_key") == key for entry in manifest):
                fail("This obligation already has recorded native coverage.")
            if (review.get("status") != "Approved" or review.get("release_revision") != int(domain.revision)
                    or review.get("decision_digest") != domain.decision_digest or review.get("obligation_key") != key):
                fail("Renew manager review for this operational revision.")
            frappe.has_permission("Item", ptype="read", doc=rec["item"], throw=True)
            frappe.has_permission("Warehouse", ptype="read", doc=wh, throw=True)
            # Submitted-source delta needs allocation conservation through its
            # existing lifecycle service. It must never fall through to a
            # generic Claim/Draft that omits that evidence.
            from led_planning.led_planning.doctype.led_mrp_run.led_mrp_run import _mts_delta_context
            if _mts_delta_context(fresh, decoded(run.result_json, {}), rec):
                fail("Submitted-source delta release requires verified allocation conservation.")
            out = run._store_recommendation_draft(rec, str(index), reviews, wh,
                    stock_uom=fresh["policies"][rec["item"]]["stock_uom"])
            mr = frappe.get_doc("Material Request", out["name"])
            claim = frappe.db.get_value("LED Replenishment Claim", {"source_run": run.name,
                "recommendation_index": index, "native_name": mr.name}, "name")
            if not claim:
                fail("Native draft has no exact Claim association.")
            entry = {"obligation_key": key, "recommendation_index": index,
                "stock_qty": str(rec["qty"]), "stock_uom": mr.items[0].stock_uom,
                "claim": claim, "material_request": mr.name, "material_request_item": mr.items[0].name,
                "batch_key": batch_key}
            manifest.append(entry)
            proof.stage.append(entry)
            outputs.append(out)
        domain.issued_manifest_json = sources.canonical(manifest)
        _save(domain)
        return outputs


def has_permission(doc, ptype="read", user=None, **kwargs):
    if ptype not in ("read", "select", "print", "report"):
        return False
    try:
        if not frappe.has_permission("Company", "read", doc=doc.company, user=user):
            return False
        if doc.active_run and not frappe.has_permission("LED MRP Run", "read", doc=doc.active_run, user=user):
            return False
        for entry in decoded(doc.issued_manifest_json, []):
            if (not frappe.has_permission("Material Request", "read", doc=entry["material_request"], user=user)
                    or not frappe.has_permission("LED Replenishment Claim", "read", doc=entry["claim"], user=user)):
                return False
        for entry in decoded(doc.history_json, []):
            for issued in entry.get("previous_issued", []):
                if (not frappe.has_permission("Material Request", "read", doc=issued["material_request"], user=user)
                        or not frappe.has_permission("LED Replenishment Claim", "read", doc=issued["claim"], user=user)):
                    return False
            if entry.get("run") and not frappe.has_permission("LED MRP Run", "read", doc=entry["run"], user=user):
                return False
        return True
    except Exception:
        return False


def query_conditions(user=None):
    user = user or frappe.session.user
    allowed = []
    names = frappe.get_all(DOCTYPE, pluck="name", limit_page_length=201)
    if len(names) > 200:
        return "1=0"
    for name in names:
        if len(allowed) >= 200:
            return "1=0"
        if has_permission(frappe.get_doc(DOCTYPE, name), user=user):
            allowed.append(frappe.db.escape(name))
    return "name IN (" + ",".join(allowed) + ")" if allowed else "1=0"
